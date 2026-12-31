#!/usr/bin/env python3
"""Hand-back guard (PreToolUse hook, matcher Agent|SubagentHandback, Forge-owned).

1. `Agent` called inside a subagent with `run_in_background`: refused. Without it several calls in one message still run
   in parallel, and where Claude Code runs them in the foreground there is nothing left to wait for.
2. `SubagentHandback`: refused while work the runner launched is pending: an agent, or a background shell
   (`run_in_background`, or a foreground command that Claude Code moved to the background). After the hand-back nobody
   reads its result, and it may go on writing in the tree the next phase starts in: Claude Code stops the shell of a
   foreground subagent and lets that of a background one run on (code.claude.com/docs/en/tools-reference, "When a
   background command stops").

An agent launched without `run_in_background` may run in the background all the same: in the terminal it usually does, and
its report arrives later as a notification or a message; in print mode the report is the tool result.

Input: the PreToolUse JSON on stdin (`tool_input.message`, `tool_use_id`, `agent_id`, `session_id`, `transcript_path`,
`cwd`, optional `agent_transcript_path`). Exit codes: 0 allow (silent, or one warning line on stderr when the guard
fails open); 2 deny, with the reason on stderr (the model reads it). The message text is never printed back.

How the pending work is found: the calling subagent's own transcript (JSONL) is replayed in order. A launch is an Agent
result with `toolUseResult.agentId` and `isAsync`/`status == "async_launched"`, a shell result with a
`toolUseResult.backgroundTaskId` or, since a subagent's transcript mostly leaves `toolUseResult` out, a result that starts
with the tool's fixed sentence (LAUNCHED_AGENT, LAUNCHED_SHELL). It ends with a task notification of a final status or an
agent's hand-back message, taken only from trusted record shapes (`notification_text`, `peer_handback`), never from tool
output text, which can quote them; or with `TaskStop`/`KillShell`. Every status is final but running, pending, in_progress
and queued, and a notification that says the agent is "waiting on its own background work". `SendMessage` to a finished
agent makes it pending again, one that had run in the foreground too (`resumedAgentId`); a later echo of a launch does not.

A command made only of `sleep`, `echo` and `true` (WAIT_ONLY) is the runner's wait, not work: Claude Code moves it to the
background when a message arrives. It is never pending, and its end is no news that resets the loop guard.

A notification can also never come. So before an agent counts as pending, its own transcript (`agent-<id>.jsonl` beside the
caller's) is read: an agent that ended its turn or handed back, got no message since, and has no unfinished work of its
own, is finished once it has been quiet for a minute (`finished_by_itself`). Until then its report may still be on the way
to the runner, or a notification of its own work may wake it.

Allowed anyway:
  - a real STOP: the message has a `status: blocked` field, a `blockers:` field with a STOP number, and a `nested:`
    field that names every pending id (a bare `status: blocked` plus a vague nested line is not enough). A field is its
    `key:` line plus the continuation lines up to the next `key:` line, and markdown bold or backticks around a key
    (`**status**: blocked`) are tolerated;
  - the loop guard: after LOOP_LIMIT refused hand-backs since the last notification of its work (other tool calls
    between the attempts do not reset the count), the guard lets the call through with a logged warning. After a refused
    hand-back Claude Code asks for the report up to three times when the runner ends its turn, then ends the run without
    a report, so the limit stays below that;
  - fail open: the transcript cannot be found or read, or the hook itself fails. One warning line goes to stderr and a
    line (ids, paths and the reason only) to the guard log, `<git common dir>/forge/nested-wait-guard.log` of the
    project (outside the working tree; no log when the project is not a git repository).

Activation (as the push guard): active only when `.claude/project-config.json` (under $CLAUDE_PROJECT_DIR; when that is
unset, the first one found walking up from the payload's cwd to the git toplevel) has DELIVERY_MODE "autonomous", or
when the environment sets FORGE_NESTED_WAIT_GUARD=1. FORGE_NESTED_WAIT_GUARD=0 forces it off. A missing or invalid
config file counts as interactive (inactive). Inactive = exit 0, silent.

The parser (`scan`) is pure and importable (scripts/forge/nested-pending.py loads it by path).
Python 3.9+, standard library only.
"""
from __future__ import annotations

import datetime
import glob
import json
import os
import re
import subprocess
import sys
import time
from typing import Any, NamedTuple

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from forge_config import is_autonomous, project_config  # noqa: E402  (sibling module; path set above)

TOOL_NAME = "SubagentHandback"
ENV_SWITCH = "FORGE_NESTED_WAIT_GUARD"
LOG_NAME = os.path.join("forge", "nested-wait-guard.log")
# Refused hand-backs since the last notification of the runner's work (other tool calls between them do not reset the
# count; a successful hand-back does) after which the guard lets the call through.
LOOP_LIMIT = 2
# Newest subagent transcripts searched for this call's tool_use_id when no direct path is known.
SEARCH_CAP = 32
# An agent that ended without a report in the runner's transcript counts until its own has been unchanged this long.
QUIET_SECONDS = 60
SEARCH_CHUNK = 1 << 20
# The tool that launches an agent: the current name and the legacy one.
AGENT_TOOLS = frozenset({"Agent", "Task"})
SHELL_TOOLS = frozenset({"Bash", "PowerShell"})
# The first sentence of the tool's own result for a launch, anchored at the start: output that quotes it later is not one.
LAUNCHED_AGENT = re.compile(r"\s*(?:Async agent launched successfully|The agent has not finished)\b.{0,600}?\bagentId: ([\w-]+)", re.S)
LAUNCHED_SHELL = re.compile(r"\s*Command (?:running in background with ID: |was manually backgrounded by user with ID: |"
                            r"[^\n]{0,120}?moved to the background \(ID: )"
                            r"([\w-]+)")
# A shell command that only waits: `sleep`, `echo` and `true` with plain arguments, joined by `;`, `&&` or a new line. A
# redirect, a pipe, a single `&`, a substitution, a variable or any other command makes it work.
_ARGUMENT = r"""(?:[^\s;&|<>()$`\\"']|'[^'\n]*'|"[^"$`\\\n]*")+"""
_WAIT_STEP = rf"(?:sleep|echo|true)(?:[ \t]+{_ARGUMENT})*[ \t]*"
WAIT_ONLY = re.compile(rf"\s*{_WAIT_STEP}(?:(?:;|&&|\n)\s*{_WAIT_STEP})*;?\s*")
RESUMED_AGENT = re.compile(r'\s*\{"success":\s*true\b.*?"resumedAgentId":\s*"([\w-]+)"', re.S)
# Notification statuses that mean "not finished yet"; every other status is final.
IN_FLIGHT_STATUSES = frozenset({"running", "pending", "in_progress", "queued"})
WAITING_MARKERS = ("waiting on its own background work", "may resume on its own")
STOP_TOOLS = frozenset({"TaskStop", "KillShell"})
GONE_TASK = re.compile(r"No task found|is not running", re.I)
# A line must hold one of these to be worth decoding (most lines of a long transcript hold none).
PREFILTER = ("tool_result", "tool_use", "task-notification", "handback")
NOTIFICATION_BLOCK = re.compile(r"<task-notification>(.*?)</task-notification>", re.S)
STOP_NUMBER = re.compile(r"STOP\s*\d")
# A result-block field line: `key: value`, with optional list marker and markdown bold/backticks around the key.
# The key has no digits, so a continuation line such as `STOP 3: ...` is not taken for a key.
FIELD_LINE = re.compile(r"^[\s>\-]*[*`_]*([A-Za-z][A-Za-z _-]*?)[*`_]*\s*:[*`_]*\s*(.*)$")
# The keys of a result block (`_autonomous-mode.md` -> "Result block"). Only these start a field, so a continuation
# line such as `- implementer: still running` stays inside the field above it.
RESULT_KEYS = frozenset({"phase", "spec", "status", "artifacts", "gates", "decisions logged", "blockers", "duration",
                         "nested", "next", "follow-ups"})
TOP_LIST_ITEM = re.compile(r"[-*>+]\s")


class Pending(NamedTuple):
    """One unit of launched work: an agent or a background shell."""

    kind: str  # "agent" | "shell"
    id: str
    label: str  # agent type for an agent, tool name for a shell
    launched: str  # timestamp of the launch (or of the last resume), as written in the transcript


class Scan(NamedTuple):
    """Result of replaying a transcript."""

    pending: list[Pending]  # launched and not finished, in launch order
    launched: list[Pending]  # everything put in the background, in launch order (finished or not)
    denials: int  # refused hand-backs since the last notification of launched work, or since a successful one


def decode_lines(lines) -> list[dict[str, Any]]:
    """Decode JSONL lines into dict records; undecodable lines are skipped individually."""
    records: list[dict[str, Any]] = []
    for line in lines:
        if not isinstance(line, str):
            line = line.decode("utf-8", errors="replace")
        if not any(marker in line for marker in PREFILTER):
            continue
        try:
            record = json.loads(line)
        except ValueError:
            continue
        if isinstance(record, dict):
            records.append(record)
    return records


def message_blocks(record: dict[str, Any]) -> list[dict[str, Any]]:
    """The content blocks of a record's message (empty when it has none)."""
    message = record.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    return [block for block in content if isinstance(block, dict)] if isinstance(content, list) else []


def message_texts(record: dict[str, Any]) -> list[str]:
    """Every text of a record's message: its string content, or all of its text blocks."""
    message = record.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    if isinstance(content, str):
        return [content]
    return [block["text"] for block in message_blocks(record)
            if block.get("type") == "text" and isinstance(block.get("text"), str)]


def notification_text(record: dict[str, Any]) -> str | None:
    """The `<task-notification>` text of a record (all its text blocks joined) when it comes from a trusted shape, else
    None."""
    origin = record.get("origin")
    kind = origin.get("kind") if isinstance(origin, dict) else None
    attachment = record.get("attachment")
    if record.get("type") == "attachment" and isinstance(attachment, dict):
        if attachment.get("type") == "queued_command" and attachment.get("commandMode") == "task-notification":
            prompt = attachment.get("prompt")
            return prompt if isinstance(prompt, str) else ""
        return None
    if record.get("type") != "user":
        return None
    texts = message_texts(record)
    if kind == "task-notification":
        return "\n".join(texts)
    if record.get("isMeta") is True and any(text.lstrip().startswith("<task-notification>") for text in texts):
        return "\n".join(texts)
    return None


def tag(block: str, name: str) -> str:
    """The text inside `<name>...</name>` of a notification block (empty when absent)."""
    match = re.search(rf"<{name}>(.*?)</{name}>", block, re.S)
    return match.group(1).strip() if match else ""


def is_final(block: str) -> bool:
    """Whether a notification block ends its item. It does not when the status is still in flight, or the summary or note
    says that the agent stopped with background work of its own; every other status is final."""
    if re.sub(r"[\s-]+", "_", tag(block, "status").lower()) in IN_FLIGHT_STATUSES:
        return False
    text = (tag(block, "summary") + " " + tag(block, "note")).lower()
    return not any(marker in text for marker in WAITING_MARKERS)


def result_text(block: dict[str, Any]) -> str:
    """The text of a tool_result block (a string, or the text parts of a list)."""
    content = block.get("content")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return " ".join(part.get("text", "") for part in content
                        if isinstance(part, dict) and isinstance(part.get("text"), str))
    return ""


def peer_handback(record: dict[str, Any]) -> str | None:
    """The id of the agent whose hand-back message this record delivers, else None."""
    attachment = record.get("attachment")
    if record.get("type") == "attachment" and isinstance(attachment, dict) and attachment.get("type") == "queued_command":
        origin = attachment.get("origin")
    else:
        origin = record.get("origin") if record.get("type") == "user" else None
    if not isinstance(origin, dict) or origin.get("kind") != "peer" or not origin.get("handback"):
        return None
    sender = origin.get("from") or origin.get("senderTaskId")
    return sender if isinstance(sender, str) and sender else None


def launched_item(name: str, tool_input: dict[str, Any], result: Any, text: str, timestamp: str) -> Pending | None:
    """The background work that a tool result reports as launched, else None. A command that only waits is no work."""
    result = result if isinstance(result, dict) else {}
    if name in AGENT_TOOLS:
        in_background = result.get("isAsync") is True or result.get("status") == "async_launched"
        kind, work_id, launch = "agent", result.get("agentId") if in_background else None, LAUNCHED_AGENT.match(text)
        label = str(tool_input.get("subagent_type") or "unspecified")
    elif name in SHELL_TOOLS and not WAIT_ONLY.fullmatch(str(tool_input.get("command") or "")):
        kind, work_id, launch, label = "shell", result.get("backgroundTaskId"), LAUNCHED_SHELL.match(text), name
    else:
        return None
    work_id = work_id or (launch.group(1) if launch else "")
    return Pending(kind, str(work_id), label, timestamp) if work_id else None


def scan(records: list[dict[str, Any]]) -> Scan:
    """Replay decoded transcript records in order: the pending work, all launches and the denial count."""
    uses: dict[str, tuple[str, dict[str, Any]]] = {}  # tool_use id -> (tool name, input)
    items: dict[str, Pending] = {}
    aliases: dict[str, str] = {}  # the launching tool_use id and an agent's name -> work id
    ended: set[str] = set()  # also when the notification came before the launch record
    denials = 0
    for record in records:
        for block in NOTIFICATION_BLOCK.findall(notification_text(record) or ""):
            work_id = tag(block, "task-id")
            if work_id not in items:
                work_id = aliases.get(tag(block, "tool-use-id"), work_id)
            if work_id in items:
                denials = 0  # news about work this runner launched; events of other ids (Monitor) do not count
            if is_final(block):
                ended.add(work_id)
        sender = peer_handback(record)
        if sender in items:
            denials = 0
            ended.add(sender)
        for block in message_blocks(record):
            tool_input = block.get("input")
            if record.get("type") == "assistant" and block.get("type") == "tool_use":
                uses[str(block.get("id"))] = (str(block.get("name")), tool_input if isinstance(tool_input, dict) else {})
            if record.get("type") != "user" or block.get("type") != "tool_result":
                continue
            use_id = str(block.get("tool_use_id"))
            name, tool_input = uses.get(use_id, ("", {}))
            failed, text, timestamp = block.get("is_error") is True, result_text(block), str(record.get("timestamp") or "")
            if name == TOOL_NAME:
                # Other tool calls between refusals do not reset the count: a runner trapped by a false pending
                # usually does other work between its attempts, and the guard must still release it.
                denials = denials + 1 if failed else 0
            elif name in STOP_TOOLS and (not failed or GONE_TASK.search(text)):
                stopped = str(tool_input.get("task_id") or tool_input.get("shell_id"))
                ended.add(aliases.get(stopped, stopped))
            elif name == "SendMessage" and not failed:
                target = str(tool_input.get("to"))
                target = aliases.get(target, target)
                result, resumed = record.get("toolUseResult"), RESUMED_AGENT.match(text)
                resumed_id = (result.get("resumedAgentId") if isinstance(result, dict) else None) or (resumed and resumed.group(1))
                if resumed_id and resumed_id not in items:  # it had run in the foreground, so its launch is no item
                    items[resumed_id] = Pending("agent", resumed_id, "resumed", timestamp)
                    ended.discard(resumed_id)
                target = resumed_id or target
                if target in ended and target in items and items[target].kind == "agent":
                    ended.discard(target)
                    items[target] = items[target]._replace(launched=timestamp)
            item = None if failed else launched_item(name, tool_input, record.get("toolUseResult"), text, timestamp)
            if item:
                items.setdefault(item.id, item)
                aliases[use_id] = item.id
                if item.kind == "agent" and tool_input.get("name"):
                    aliases[str(tool_input["name"])] = item.id
    return Scan([item for item in items.values() if item.id not in ended], list(items.values()), denials)


def finished_by_itself(folder: str, agent_id: str, depth: int = 0) -> bool:
    """Whether the agent's own transcript shows that it has ended: its last message ends a turn or is a hand-back that
    went through, it has been quiet for QUIET_SECONDS, and what it launched itself has ended too. False when the
    transcript is missing or unreadable. Asked only about an agent whose report the runner's transcript does not hold."""
    path = os.path.join(folder, f"agent-{agent_id}.jsonl")
    if depth > 4 or not re.fullmatch(r"[\w-]+", agent_id):
        return False
    last: dict[str, Any] = {}
    handed_back: set[str] = set()
    ended = False
    try:
        if time.time() - os.path.getmtime(path) < QUIET_SECONDS:
            return False
        with open(path, "rb") as handle:
            for line in handle:
                if b'"type":"user"' not in line and b'"type":"assistant"' not in line and b'"type": "' not in line:
                    continue
                try:
                    record = json.loads(line.decode("utf-8", errors="replace"))
                except ValueError:
                    continue
                if not isinstance(record, dict) or record.get("type") not in ("user", "assistant"):
                    continue
                last = record
                blocks = message_blocks(record)
                if record["type"] == "assistant":
                    handed_back |= {str(b.get("id")) for b in blocks if b.get("type") == "tool_use" and b.get("name") == TOOL_NAME}
                    message = record.get("message") if isinstance(record.get("message"), dict) else {}
                    ended = message.get("stop_reason") in ("end_turn", "stop_sequence") and not any(
                        b.get("type") == "tool_use" for b in blocks)
                else:  # a user record after the end is a new message to the agent, except the result of its hand-back
                    ended = any(b.get("type") == "tool_result" and b.get("is_error") is not True
                                and str(b.get("tool_use_id")) in handed_back for b in blocks)
        if not last or not ended:
            return False
        own = scan(load_records(path)).pending
    except OSError:
        return False
    return all(item.kind == "agent" and finished_by_itself(folder, item.id, depth + 1) for item in own)


def still_running(pending: list[Pending], folder: str) -> list[Pending]:
    """The pending items without the agents whose own transcript, in `folder`, shows that they have finished."""
    return [item for item in pending if item.kind != "agent" or not finished_by_itself(folder, item.id)]


def describe(item: Pending) -> str:
    """One pending item as `agent <id> (<type>, launched <ts>)` or `shell <id> (<tool>, launched <ts>)`."""
    return f"{item.kind} {item.id} ({item.label}, launched {item.launched or 'unknown'})"


def message_fields(message: str) -> list[tuple[str, str]]:
    """The `key: value` fields of a result block as (lowercase key, text). A field's text is its first line's value plus
    the continuation lines up to the next field line: a result-block key (RESULT_KEYS) anywhere, or any other key on an
    unindented line that is not a list item."""
    fields: list[tuple[str, list[str]]] = []
    for line in message.splitlines():
        match = FIELD_LINE.match(line)
        # A known key starts a field anywhere; another key only on an unindented line that is no list item, so
        # `- implementer: still running a1` stays a continuation while a top-level `notes: ...` ends the field above.
        top_level = not line[:1].isspace() and not TOP_LIST_ITEM.match(line)
        if match and (match.group(1).strip().lower() in RESULT_KEYS or top_level):
            fields.append((match.group(1).strip().lower(), [match.group(2)]))
        elif fields:
            fields[-1][1].append(line)
    return [(key, "\n".join(parts)) for key, parts in fields]


def stop_exempt(message: str, pending: list[Pending]) -> bool:
    """Whether a hand-back message is a real STOP report: a `status: blocked` field, a STOP number in a `blockers:`
    field, and a `nested:` field naming every pending id."""
    if not isinstance(message, str):
        return False
    fields = message_fields(message)
    blocked = any(key == "status" and re.match(r"\W*blocked\b", text, re.I) for key, text in fields)
    stop_number = any(key == "blockers" and STOP_NUMBER.search(text) for key, text in fields)
    names_all = any(key == "nested" and all(item.id in text for item in pending) for key, text in fields)
    return blocked and stop_number and names_all


def deny_reason(pending: list[Pending]) -> str:
    """The text the model reads when the hand-back is refused. It names ids, kinds and timestamps only."""
    listing = "; ".join(describe(item) for item in pending)
    return (f"[nested-wait-guard] Hand-back refused: work you launched has not ended yet: "
            f"{listing}. Its report or notification reaches you with your next tool results. Do not end your turn: after a "
            f"refused hand-back that can end your run without a report. Wait with a short foreground command "
            f"(`sleep 170`, Bash timeout 200000), again until every one has come, or stop work you no longer need with TaskStop; read the "
            f"result, then hand back.")


LAUNCH_REFUSED = ("[nested-wait-guard] Launch refused: a runner does not ask for the background. Call Agent again "
                  "without run_in_background; for parallel agents, put several Agent calls in one message. A report is "
                  "the tool result or reaches you later as a notification: hand back only when every one is in.")


def background_launch(payload: dict[str, Any]) -> bool:
    """Whether the call is a subagent starting an agent in the background."""
    tool_input = payload.get("tool_input")
    wanted = tool_input.get("run_in_background") if isinstance(tool_input, dict) else None
    return bool(payload.get("agent_id")) and str(wanted).lower() == "true"


def is_active(env, cwd: str) -> bool:
    """Whether the guard runs: FORGE_NESTED_WAIT_GUARD=0 forces it off, =1 on; otherwise DELIVERY_MODE autonomous."""
    force = env.get(ENV_SWITCH, "").strip()
    if force == "0":
        return False
    if force == "1":
        return True
    return is_autonomous(project_config(env, cwd))


def log_path(root: str) -> str | None:
    """The guard log of the repository at ``root``: `<git common dir>/forge/nested-wait-guard.log`, or None when
    ``root`` is not inside a git repository."""
    try:
        result = subprocess.run(["git", "-C", root, "rev-parse", "--git-common-dir"], capture_output=True, text=True,
                                timeout=5, check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    common = result.stdout.strip()
    if result.returncode != 0 or not common:
        return None
    return os.path.join(root, common, LOG_NAME)


def log_event(root: str, event: str, **fields: str) -> None:
    """Append one line to the guard log, best effort; never raises, never writes transcript text."""
    try:
        path = log_path(root)
        if not path:
            return
        os.makedirs(os.path.dirname(path), exist_ok=True)
        stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        details = " ".join(f"{key}={value}" for key, value in fields.items() if value)
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(f"{stamp} {event} {details}\n")
    except Exception:  # noqa: BLE001 - logging is best effort
        return


def fail_open(root: str, reason: str, **fields: str) -> int:
    """Allow the call, with a one-line warning on stderr and a log line."""
    print(f"[nested-wait-guard] warning: {reason}; hand-back allowed unchecked", file=sys.stderr)
    log_event(root, "fail-open", reason=reason, **fields)
    return 0


def find_transcript(payload: dict[str, Any]) -> str | None:
    """The calling subagent's own transcript path, or None. Tries the payload path, then the path built from the ids,
    then a search of the newest subagent transcripts of the session for this call's tool_use_id."""
    direct = payload.get("agent_transcript_path")
    if isinstance(direct, str) and os.path.isfile(direct):
        return direct
    main_path = payload.get("transcript_path")
    session = payload.get("session_id")
    if not (isinstance(main_path, str) and main_path and isinstance(session, str) and session):
        return None
    folder = os.path.join(os.path.dirname(main_path), session, "subagents")
    agent_id = payload.get("agent_id")
    if isinstance(agent_id, str) and agent_id:
        candidate = os.path.join(folder, f"agent-{agent_id}.jsonl")
        if os.path.isfile(candidate):
            return candidate
    use_id = payload.get("tool_use_id")
    if not (isinstance(use_id, str) and use_id):
        return None
    files = sorted(glob.glob(os.path.join(folder, "*.jsonl")), key=os.path.getmtime, reverse=True)[:SEARCH_CAP]
    needle = use_id.encode("utf-8")
    for path in files:
        if file_contains(path, needle):
            return path
    return None


def file_contains(path: str, needle: bytes) -> bool:
    """Whether the file holds ``needle``, streamed in chunks (an overlap of len(needle) - 1 bytes joins the chunks) and
    stopped at the first hit; an unreadable file holds nothing."""
    keep = len(needle) - 1
    tail = b""
    try:
        with open(path, "rb") as handle:
            while True:
                chunk = handle.read(SEARCH_CHUNK)
                if not chunk:
                    return False
                window = tail + chunk
                if needle in window:
                    return True
                tail = window[-keep:] if keep > 0 else b""
    except OSError:
        return False


def load_records(path: str) -> list[dict[str, Any]]:
    """Decode the transcript at ``path``; raises OSError when it cannot be read."""
    with open(path, "rb") as handle:
        return decode_lines(handle)


def check(payload: Any, root: str) -> int:
    """The guard on one parsed payload (the guard is active): 0 allow, 2 deny."""
    if not isinstance(payload, dict):
        return fail_open(root, "payload is not a JSON object")
    if payload.get("tool_name") in AGENT_TOOLS:
        if background_launch(payload):
            print(LAUNCH_REFUSED, file=sys.stderr)
            return 2
        return 0
    if payload.get("tool_name") not in (None, TOOL_NAME):
        return 0
    ids = {"agent": str(payload.get("agent_id") or ""), "session": str(payload.get("session_id") or "")}
    path = find_transcript(payload)
    if not path:
        return fail_open(root, "subagent transcript not found", **ids)
    try:
        records = load_records(path)
    except OSError as error:
        return fail_open(root, f"transcript unreadable ({error.__class__.__name__})", path=path, **ids)
    result = scan(records)
    result = result._replace(pending=still_running(result.pending, os.path.dirname(path)))
    if not result.pending:
        return 0
    tool_input = payload.get("tool_input")
    message = tool_input.get("message") if isinstance(tool_input, dict) else ""
    if stop_exempt(message, result.pending):
        log_event(root, "allow-stop", path=path, pending=",".join(item.id for item in result.pending), **ids)
        return 0
    if result.denials >= LOOP_LIMIT:
        print(f"[nested-wait-guard] warning: {result.denials} refusals without a notification; hand-back allowed",
              file=sys.stderr)
        log_event(root, "allow-loop-guard", path=path, pending=",".join(item.id for item in result.pending), **ids)
        return 0
    log_event(root, "deny", path=path, pending=",".join(item.id for item in result.pending), **ids)
    print(deny_reason(result.pending), file=sys.stderr)
    return 2


def main() -> int:
    """Entry point: inactive = 0; the hook never crashes the session, any unexpected error fails open."""
    root = os.environ.get("CLAUDE_PROJECT_DIR") or "."
    try:
        root = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
        try:
            payload = json.loads(sys.stdin.read())
        except ValueError:
            payload = None
        cwd = payload.get("cwd") if isinstance(payload, dict) else None
        cwd = cwd if isinstance(cwd, str) and cwd else os.getcwd()
        root = os.environ.get("CLAUDE_PROJECT_DIR") or cwd
        if not is_active(os.environ, cwd):
            return 0
        if payload is None:
            return fail_open(root, "payload is not JSON")
        return check(payload, root)
    except Exception as error:  # noqa: BLE001 - a guard must not break the runner it guards
        return fail_open(root, f"unexpected {error.__class__.__name__}")


if __name__ == "__main__":
    sys.exit(main())
