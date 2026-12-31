#!/usr/bin/env python3
"""Does this session run on the model and the effort that a command needs? (Forge-owned)

Usage:
  python3 scripts/forge/session-tier.py <command> [specs/<directory>] [--as-is "<the user's words>"]
      <command>: light, decompose, research, specify, plan or fix. They plan, and planning wants the project's `MODEL_THINK`
      (`.claude/project-config.json`, default opus) at effort high. `light` with a directory whose `light-plan.md` is
      `Approved` or `Complete` builds: any model and effort will do. More than what is wanted is always fine.
      Prints one line, for `light` also the line for the plan's head, `**Planned by**: ...` or `**Built by**: ...` (not when
      it stands there already, nor for a finished plan).
      Below: exit 1 and the text for the user, with the two ways to change it. Only the user can say that the work goes on
      as it is: `--as-is` takes their words, puts them into the head line and holds for the rest of the session.
  python3 scripts/forge/session-tier.py light specs/<directory> --handover
      After the approval: recommends a new session for the build when this one runs above `MODEL_DO` (default sonnet) or
      effort medium, else says in one line that the build goes on here.

What runs it reads from `.claude/.gate-logs/session-model.json`, which the hook session-model.py writes before each call.
What cannot be seen (no such file, an old one, one of another session, a missing field, a model whose name holds none of
haiku, sonnet, opus and fable) is said in one line and never stops the work, nor does a difference in a subagent: /frg:conduct chose
its model. A `MODEL_THINK` or `MODEL_DO` without one of these names: only the effort is compared.

Exit codes: 0 go on; 1 below, show the text and wait for the user's answer; 2 a wrong call. Python 3.9+, standard library only.
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import shlex
import sys
import time
from typing import NamedTuple, Tuple

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
COMMANDS = ("light", "decompose", "research", "specify", "plan", "fix")
FAMILIES = ("haiku", "sonnet", "opus", "fable")  # from the smallest to the largest
EFFORTS = ("low", "medium", "high", "xhigh", "max")
NOTES = os.path.join(".claude", ".gate-logs")
MAX_AGE = 3600  # seconds: a permission prompt may stand between the hook and this script
UNKNOWN = "not known"


class Seen(NamedTuple):
    session: str
    model: str
    effort: str
    subagent: bool


def load(project: str, *path: str) -> dict:
    """The JSON object in a file, {} when there is none."""
    try:
        with open(os.path.join(project, *path), encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def tier_model(project: str, key: str, default: str) -> str:
    value = load(project, ".claude", "project-config.json").get(key)
    return value.strip() if isinstance(value, str) and value.strip() else default


def what_runs(project: str) -> Seen:
    """What the hook saw for this session; empty fields when it saw nothing that counts."""
    note, session = load(project, NOTES, "session-model.json"), os.environ.get("CLAUDE_CODE_SESSION_ID", "")
    written = note.get("time")
    if not session or note.get("session") != session or not isinstance(written, (int, float)) or abs(time.time() - written) > MAX_AGE:
        return Seen(session, "", "", False)
    model, effort = note.get("model"), note.get("effort")
    return Seen(session, model if isinstance(model, str) else "", effort if effort in EFFORTS else "", note.get("subagent") is True)


def rank(model: str) -> int:
    """The place of the model's family, -1 when its name holds none."""
    return next((place for place, family in enumerate(FAMILIES) if family in model.lower()), -1)


def compare(seen: Seen, model: str, effort: str) -> Tuple[int, int]:
    """(model, effort) against what is wanted: below 0 less, 0 the same or not comparable, above 0 more."""
    ranks = rank(seen.model), rank(model)
    return (ranks[0] - ranks[1] if min(ranks) >= 0 else 0,
            EFFORTS.index(seen.effort) - EFFORTS.index(effort) if seen.effort else 0)


def unseen(seen: Seen, model: str) -> str:
    """What the comparison lacks, in words; "" when nothing."""
    parts = []
    if not seen.model:
        parts.append("the model")
    elif rank(seen.model) < 0 <= rank(model):
        parts.append(f"how strong the model {seen.model} is")
    if not seen.effort:
        parts.append("the effort")
    return " and ".join(parts)


def start_command(model: str, effort: str) -> str:
    chosen = "" if model == "inherit" else f" --model {shlex.quote(model)}"  # `inherit` is a word of the agents' files only
    return f"`claude{chosen} --effort {effort}`"


def below_text(seen: Seen, model: str, less: Tuple[bool, bool], forced: bool) -> str:
    """The message for the user; it names only what is below."""
    runs, menus = [], []
    if less[0]:
        runs.append(f"- Model: {seen.model} runs, {model} or a stronger one is wanted.")
        menus.append(f"open `/model` and choose {model}")
    if less[1]:
        runs.append(f"- Effort: {seen.effort} runs, high or more is wanted.")
        menus.append("open `/effort` and choose high")
    each = "each with the key `s`: it holds" if len(menus) > 1 else "with the key `s`: it holds"
    ways = [f"1. A new session: {start_command(model, 'high')}, then the same request.",
            f"2. Here: {', then '.join(menus)}. Confirm {each} for this session only. Enter would save it as your default. Then say \"changed\".",
            "3. Go on as it is: that is allowed. Say so, and your words are recorded."]
    if forced and less[1]:
        ways.insert(0, "First take CLAUDE_CODE_EFFORT_LEVEL out of your shell or the `env` of your settings, and start Claude Code anew.")
    return "\n".join(["This step plans, and the plan decides how good the result is. This session runs below what the project plans with:",
                      *runs, "", *ways])


def forced_effort(less: bool) -> str:
    """The line on the variable that overrides every effort, "" when it is not set."""
    value = os.environ.get("CLAUDE_CODE_EFFORT_LEVEL", "").strip()
    if not value:
        return ""
    return (f"CLAUDE_CODE_EFFORT_LEVEL is set ({value}): it overrides the effort of this session and of every agent"
            + ("; `/effort` and `--effort` change nothing while it is." if less else "."))


def users_words(project: str, session: str, given: str) -> str:
    """The words of `--as-is`, kept for the session; without new ones those it kept."""
    path = os.path.join(project, NOTES, "session-as-is.json")
    if not given:
        kept = load(project, NOTES, "session-as-is.json")
        words = kept.get("words")
        return words if session and kept.get("session") == session and isinstance(words, str) else ""
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            json.dump({"session": session, "words": given}, handle)
    except OSError as error:
        print(f"session-tier: the answer holds for this call only, it could not be kept: {error}", file=sys.stderr)
    return given


def read_plan(project: str, directory: str) -> str:
    try:
        with open(os.path.join(project, directory, "light-plan.md"), encoding="utf-8", errors="replace") as handle:
            return handle.read()
    except OSError:
        return ""


def head_line(what: str, seen: Seen, words: str) -> str:
    runs = UNKNOWN if not seen.model and not seen.effort else f"{seen.model or UNKNOWN}, {seen.effort or UNKNOWN}"
    return f"**{what} by**: {runs}, {datetime.date.today().isoformat()}" + (f', as it is: "{words}"' if words else "")


def handover(project: str, directory: str, seen: Seen) -> str:
    model = tier_model(project, "MODEL_DO", "sonnet")
    if max(compare(seen, model, "medium")) <= 0:
        return "The build goes on in this session."
    return (f"The plan is approved and holds all that the build needs. Recommended: build in a new session, {start_command(model, 'medium')}, "
            f"with the request `/frg:light {directory}`. It costs less, and nothing is asked again. Or say \"go on here\": that is just as fine.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Does this session run on the model and the effort that a command needs?")
    parser.add_argument("command", choices=COMMANDS)
    parser.add_argument("directory", nargs="?", default="", help="specs/<directory>")
    parser.add_argument("--as-is", metavar="WORDS", help="the user's words that the work goes on as it is; never your own decision")
    parser.add_argument("--handover", action="store_true", help="after the approval of a light plan: where to build")
    parser.add_argument("--project", default=REPO, help=argparse.SUPPRESS)
    args = parser.parse_args()
    given = " ".join((args.as_is or "").replace('"', "'").split())
    if args.as_is is not None and not given:
        parser.error("--as-is needs the user's own words")
    directory = args.directory.rstrip("/")
    if args.handover and (args.command != "light" or not directory):
        parser.error("--handover goes with `light specs/<directory>`")
    project, light = os.path.abspath(args.project), args.command == "light"
    seen = what_runs(project)
    if args.handover:
        print(handover(project, directory, seen))
        return 0

    plan = read_plan(project, directory) if light and directory else ""
    status = re.search(r"(?m)^\*\*Status\*\*:[ \t]*(.*)$", plan)
    state = status.group(1) if status else ""
    builds = state.startswith(("Approved", "Complete"))
    model = tier_model(project, "MODEL_THINK", "opus")
    less_model, less_effort = (False, False) if builds else (part < 0 for part in compare(seen, model, "high"))
    missing = unseen(seen, model)
    forced = forced_effort(less_effort)
    words = users_words(project, seen.session, given)
    runs = f"{seen.model or UNKNOWN}, effort {seen.effort or UNKNOWN}"
    below = less_model or less_effort

    if below and not missing and not seen.subagent and not words:
        print(below_text(seen, model, (less_model, less_effort), bool(forced)))
        if forced:
            print(f"\n{forced}")
        return 1
    if builds:
        line = f"Building, any model and effort will do: {runs}."
    elif missing:
        line = f"Planning wants {model}, effort high; {missing} could not be seen"
        line += f", and what was seen is below it: {runs}. Tell the user." if below else ". The work goes on."
    elif seen.subagent and below:
        line = f"Planning wants {model}, effort high; this agent runs on {runs}. It goes on, its launcher chose that."
    elif below:
        line = f"Below planning ({model}, effort high), and the user said \"{words}\": {runs}."
    else:
        line = f"Fine for planning: {runs}."
    print(line)
    if forced:
        print(forced)
    if light and not state.startswith("Complete"):
        head = head_line("Built" if builds else "Planned", seen, words if given or below else "")
        print("The plan's head has the line of this session already." if head in plan.splitlines() else head)
    return 0


if __name__ == "__main__":
    sys.exit(main())
