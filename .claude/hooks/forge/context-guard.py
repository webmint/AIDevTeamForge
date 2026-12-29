#!/usr/bin/env python3
"""Context guard (PostToolBatch hook, Forge-owned): runs once per turn, however many tools it called in parallel.

Reads the hook payload from stdin, finds the latest main-session (non-sidechain)
assistant message in the transcript, and estimates the current context size from
its usage (input + cache creation + cache read + output tokens).

Main session only: a call made inside a subagent (the payload has an `agent_id`) is ignored. Its
size would be the main session's, and Claude Code compacts a subagent by itself.

Where Claude Code compacts by itself and a compaction window is set (compaction_window), nothing is stopped. From the stop
threshold on, but at least COMPACTION_MARGIN below that window, it says: write what stands only in this conversation into the
files the work goes on from, and work on. Said once per STEP tokens.

Everywhere else nothing would keep the session near Forge's window, or compact it at all. There, after every turn with tool calls:
- >= warn (default 75 % of the window): wind down: finish the current task or command, start nothing new
  (.claude/commands/_multi-task-continuation.md, step c, "Context health");
- >= stop (default 85 %): stop at the nearest safe point.

A light task (`/frg:light`, light_task.py) needs no window: its state stands in its page. From the stop threshold on it is told
to bring the page up to date and to go on, unless the page was written in the last ten minutes. Without a compaction window it
is told that too, and once per session, however fresh the page, the line for the user that sets one. Only where compaction is
switched off (DISABLE_COMPACT, DISABLE_AUTO_COMPACT, `autoCompactEnabled`) does it get the wind-down and the stop.

Configuration (environment, e.g. the "env" block of .claude/settings.json):
- FORGE_CONTEXT_WINDOW  window in tokens (default 250000, whatever the model
  could hold).
- FORGE_CONTEXT_WARN / FORGE_CONTEXT_STOP  absolute token thresholds; they
  override the window. With only one set, the other keeps its proportion to it.
A value may end in k or M (400k, 1M).

An error ends it with the traceback: run-hook.sh lets the work go on and says once that this guard does not work. It also runs at
the start of a session, where it measures nothing: a guard that is broken is named there.

Report mode:
    python3 .claude/hooks/forge/context-guard.py --report
prints the context size of this session (`CLAUDE_CODE_SESSION_ID`, which Claude Code sets for its
shell commands), else of the newest transcript of this project,
and exits 1 when no transcript or usage entry is found.
"""
import glob
import json
import os
import re
import sys
import time
from typing import Callable, List, Optional, Tuple

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from light_task import open_page  # noqa: E402  (sibling module; path set above)

TAIL_BYTES = 8 * 1024 * 1024
DEFAULT_WINDOW = 250_000
PHASE_BOUNDARY = 250_000
WARN_SHARE = 0.75
STOP_SHARE = 0.85
PAGE_FRESH_SECONDS = 600
STEP = 10_000
COMPACTION_MARGIN = 50_000  # Claude Code compacts about 33k below its window; the note has to come before that


def _env_int(name: str) -> Optional[int]:
    match = re.fullmatch(r"(\d+)([km]?)", os.environ.get(name, "").strip().lower().replace("_", "").replace(",", ""))
    return int(match.group(1)) * {"": 1, "k": 1_000, "m": 1_000_000}[match.group(2)] if match else None


def thresholds() -> Tuple[int, int]:
    """Return the (warn, stop) token thresholds."""
    window = _env_int("FORGE_CONTEXT_WINDOW") or DEFAULT_WINDOW
    warn, stop = _env_int("FORGE_CONTEXT_WARN"), _env_int("FORGE_CONTEXT_STOP")
    if not warn:
        warn = int(stop * WARN_SHARE / STOP_SHARE) if stop else int(window * WARN_SHARE)
        stop = stop or int(window * STOP_SHARE)
    return warn, stop or int(warn * STOP_SHARE / WARN_SHARE)


def phase_boundary() -> int:
    """Return the size at which a conductor that is stopped starts no further phase.

    The warn threshold, but never above 250k for a window alone: older setup wizards wrote a 1M window.
    """
    warn = thresholds()[0]
    own = _env_int("FORGE_CONTEXT_WARN") or _env_int("FORGE_CONTEXT_STOP")
    return warn if own else min(warn, PHASE_BOUNDARY)


def tail(transcript_path: str) -> List[bytes]:
    """The last lines of the transcript, newest first."""
    size = os.path.getsize(transcript_path)
    with open(transcript_path, "rb") as f:
        f.seek(max(0, size - TAIL_BYTES))
        return f.read().splitlines()[::-1]


def context_tokens(transcript_path: str) -> int:
    """Return the context size of the latest main-session assistant turn, or 0 (also when none followed a compaction)."""
    for raw in tail(transcript_path):
        try:
            entry = json.loads(raw)
        except ValueError:
            continue
        if entry.get("subtype") == "compact_boundary" and not entry.get("isSidechain"):
            return 0
        message = entry.get("message")
        if entry.get("type") != "assistant" or entry.get("isSidechain") or not isinstance(message, dict):
            continue
        usage = message.get("usage")
        if not isinstance(usage, dict):
            continue
        keys = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")
        return sum(int(usage.get(k) or 0) for k in keys)
    return 0


def last_note(transcript_path: str) -> int:
    """The size that the last note since the last compaction named, 0 without one. Claude Code records in the transcript
    what a hook added. The size one turn before would not do: the transcript can lag a turn behind the hook."""
    for raw in tail(transcript_path):
        if b"compact_boundary" not in raw and b"CONTEXT GUARD" not in raw:
            continue
        try:
            entry = json.loads(raw)
        except ValueError:
            continue
        if entry.get("subtype") == "compact_boundary" and not entry.get("isSidechain"):
            return 0
        attachment = entry.get("attachment")
        if isinstance(attachment, dict) and attachment.get("type") == "hook_additional_context":
            named = re.search(r"CONTEXT GUARD: main-session context ~(\d+)k", str(attachment.get("content")))
            if named:
                return int(named.group(1)) * 1000
    return 0


def window_named(transcript_path: str) -> bool:
    """Whether an earlier note of this session, also one from before a compaction, held the line for the user."""
    with open(transcript_path, "rb") as f:
        for raw in f:
            if b"CONTEXT GUARD" not in raw or b"autoCompactWindow" not in raw:
                continue
            try:
                attachment = json.loads(raw).get("attachment")
            except (ValueError, AttributeError):
                continue
            if isinstance(attachment, dict) and attachment.get("type") == "hook_additional_context":
                return True
    return False


def newest_transcript() -> Optional[str]:
    """Return the main-session transcript of this session, else the newest of this project, or None.

    Transcripts live in <config dir>/projects/<project path with non-alphanumerics as '-'>/*.jsonl;
    subagent transcripts sit in per-session subdirectories, so a top-level glob sees main sessions only.
    """
    project_dir = os.environ.get("CLAUDE_PROJECT_DIR") or os.path.dirname(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    config_dir = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude")
    slug = re.sub(r"[^A-Za-z0-9]", "-", project_dir)
    folder = os.path.join(config_dir, "projects", slug)
    own = os.path.join(folder, "%s.jsonl" % os.environ.get("CLAUDE_CODE_SESSION_ID", ""))
    if os.path.isfile(own):
        return own
    files = glob.glob(os.path.join(folder, "*.jsonl"))
    return max(files, key=os.path.getmtime) if files else None


def report() -> int:
    """Print the main-session context size of the newest transcript; return the exit code."""
    path = newest_transcript()
    if not path:
        print("context-guard: no transcript found for this project")
        return 1
    tokens = context_tokens(path)
    if not tokens:
        print("context-guard: no usage entry in %s (a new session, or one just compacted)" % os.path.basename(path))
        return 1
    warn, stop = thresholds()
    window = compaction_window()
    limits = ("no stop, Claude Code compacts by itself; note from %dk" % (note_from(window) // 1000) if window
              else "warn %dk, stop %dk; phase boundary %dk" % (warn // 1000, stop // 1000, phase_boundary() // 1000))
    print("main-session context ~%dk tokens (%s) - transcript %s; %s"
          % (round(tokens / 1000), format(tokens, ","), os.path.basename(path), limits))
    return 0


def setting(name: str, valid: Callable[[object], bool]) -> object:
    """The value of a Claude Code setting in the highest settings file that has a valid one (local, project, user), or None.

    Managed settings, `--settings`, `--autocompact` and `modelSettings` (where `/autocompact` saves) are not seen.
    """
    project = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    user = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    for path in (os.path.join(project, ".claude", "settings.local.json"), os.path.join(project, ".claude", "settings.json"),
                 os.path.join(user, "settings.json")):
        try:
            with open(path, encoding="utf-8") as handle:
                value = json.load(handle).get(name)
        except (OSError, ValueError, AttributeError):
            continue
        if valid(value):
            return value
    return None


def compacts_by_itself() -> bool:
    """Whether Claude Code compacts on its own: neither a variable nor `autoCompactEnabled` switches it off."""
    off = any(os.environ.get(name, "").strip().lower() in ("1", "true", "yes", "on") for name in ("DISABLE_COMPACT", "DISABLE_AUTO_COMPACT"))
    return not off and setting("autoCompactEnabled", lambda value: isinstance(value, bool)) is not False


def compaction_window() -> int:
    """The window that Claude Code was told to compact by, 0 when there is none or it does not compact by itself."""
    if not compacts_by_itself():
        return 0
    own = _env_int("CLAUDE_CODE_AUTO_COMPACT_WINDOW")
    if own:
        return max(own, 100_000)  # what Claude Code makes of a smaller number
    return int(setting("autoCompactWindow", lambda value: isinstance(value, (int, float)) and value >= 100_000) or 0)


def note_from(window: int) -> int:
    """The size from which on a session that is not stopped is told to write its state down."""
    return min(thresholds()[1], window - COMPACTION_MARGIN)


def state_message(tokens: int, page: Optional[Tuple[str, str, str]] = None, window: int = 0, told: bool = False) -> dict:
    """What a session is told that is not stopped; `page`: the light task under way; `window`: compaction_window(); `told`:
    window_named()."""
    soon, line = "; Claude Code compacts it by itself soon.", ""
    if window and tokens < window - COMPACTION_MARGIN:
        soon = "; Claude Code compacts it by itself a little below its window of %dk." % (window // 1000)
    if page:
        write = ("Bring specs/%s/light-plan.md up to date now (**Next** with what is half done, Answers, Departures, Findings), commit, "
                 "and work on." % page[0])
    else:
        write = ("What stands only in this conversation (answers, decisions, what is half done, the next step) belongs now in the files "
                 "the work goes on from: a conductor's ledger .claude/delivery-status.md, .claude/session-state.md in an /frg:implement "
                 "run, the documents of any other command. Without a command under way there is nothing to write. Then work on.")
    if not window:
        soon = ". Forge finds no compaction window in the settings, so Claude Code may let this session grow far beyond this size."
        line = "" if told else (" Tell the user once, with your next message: Forge finds no compaction window in the settings, and every turn costs more as "
                                "it grows; `\"autoCompactWindow\": 285000` in this project's .claude/settings.json sets one, for this project only.")
    text = ("CONTEXT GUARD: main-session context ~%dk tokens now (void after a compaction)%s %s "
            "Do not stop, and do not ask the user for /compact or a new session.%s" % (round(tokens / 1000), soon, write, line))
    return {"hookSpecificOutput": {"hookEventName": "PostToolBatch", "additionalContext": text}}


def message_for(tokens: int, page: Optional[Tuple[str, str, str]] = None, noted: int = 0, window: int = 0,
                told: bool = False) -> Optional[dict]:
    """The hook output for this context size, or None. `page`: the light task under way, when Claude Code compacts by itself;
    `noted`: last_note(); `window`: compaction_window(); `told`: window_named()."""
    warn, stop = thresholds()
    if page:
        fresh = time.time() - os.path.getmtime(page[1]) < PAGE_FRESH_SECONDS
        quiet = "\n**Status**: Complete" in page[2] or fresh and bool(window or told)  # Complete: all is committed
        return state_message(tokens, page, window, told) if tokens >= stop and not quiet else None
    if window:
        return state_message(tokens, window=window) if tokens >= note_from(window) and tokens // STEP > noted // STEP else None
    if tokens < min(warn, stop):
        return None
    k = round(tokens / 1000)
    if tokens >= stop:
        text = ("CONTEXT GUARD: main-session context ~%dk tokens (stop at %dk). "
                "STOP at the nearest safe point: finish only the current atomic step, leave the tree "
                "consistent (WIP commit or checkpoint), update .claude/session-state.md (a conductor: "
                "its ledger, .claude/delivery-status.md), then stop and "
                "tell the user to run /compact (or /clear) and resume. Do not start a new task or command." % (k, stop // 1000))
        return {"systemMessage": "Context ~%dk tokens - stop requested (limit %dk)." % (k, stop // 1000),
                "hookSpecificOutput": {"hookEventName": "PostToolBatch", "additionalContext": text}}
    text = ("CONTEXT GUARD: main-session context ~%dk tokens (stop at %dk). "
            "Wind down: finish the current task or command, do not start a new one, then follow "
            "step c, \"Context health\" in .claude/commands/_multi-task-continuation.md."
            % (k, stop // 1000))
    return {"hookSpecificOutput": {"hookEventName": "PostToolBatch", "additionalContext": text}}


def main() -> None:
    payload = json.load(sys.stdin)
    if payload.get("agent_id") or payload.get("hook_event_name") == "SessionStart":
        return
    path = payload.get("transcript_path")
    if not path or not os.path.isfile(path):
        return
    tokens = context_tokens(path)
    project = os.environ.get("CLAUDE_PROJECT_DIR") or payload.get("cwd") or os.getcwd()
    page = open_page(project, ("Open", "Approved", "Complete")) if compacts_by_itself() else None
    window = compaction_window()
    told = bool(page) and not window and tokens >= thresholds()[1] and window_named(path)
    out = message_for(tokens, page, last_note(path) if window else 0, window, told)
    if out:
        print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    if "--report" in sys.argv[1:]:
        sys.exit(report())
    main()
