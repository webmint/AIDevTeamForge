#!/usr/bin/env python3
"""Does this session run on the model and the effort that a command needs? (Forge-owned)

Usage:
  python3 scripts/forge/session-tier.py <command> [specs/<directory> | <ticket key>] [--as-is='<the user's words>']
      <command>: light, decompose, research, specify, plan or fix. They plan, and planning wants the project's `MODEL_THINK`
      (`.claude/project-config.json`, default opus) at effort high. `light` with a directory whose `light-plan.md` is
      `Approved` or `Complete` builds: any model and effort will do; so does one that waits only for the user's yes (`Open`,
      **Next** `Step 3.6: the user's approval`). More than what is wanted is always fine. The directory may also be its bare
      name, an absolute path or the path of its light-plan.md.
      Prints one line, for `light` also the line for the plan's head, `**Planned by**: ...` or `**Built by**: ...` (not when
      it stands there already, nor for a plan that is finished or waits for the yes).
      The model or the effort is below: exit 1 and the text for the user, with the two ways to change it. Only the user can say that the work goes on
      as it is: `--as-is` takes their words, puts them into the head line and holds for the rest of the session (a day without a call ends it).
  python3 scripts/forge/session-tier.py light specs/<directory> --handover
      After the approval: recommends a new session for the build when this one runs above `MODEL_DO` (default sonnet) or
      effort medium, else says in one line that the build goes on here. So it does for a plan of one step and at most two
      product files, where a new session saves nothing.
  python3 scripts/forge/session-tier.py fix [bugs/<file>] --handover
      Beside a diagnosis that waits for the yes: names both places for the build, here and a new session, and recommends none.
      Prints nothing when a new session would gain nothing, and for a subagent.

What runs it reads from `.claude/.gate-logs/session-model-<session>.json`, which the hook session-model.py writes before each call.
What cannot be seen (no such file, an old one, a missing field, a model whose name holds none of haiku, sonnet, opus and fable)
is said and is no reason to stop, nor is a difference in a subagent: /frg:conduct chose its model. A `MODEL_THINK` or `MODEL_DO`
without one of these names: only the effort is compared; `best` and `opusplan` count as opus.

Exit codes: 0 go on; 1 below, show the text and wait for the user's answer; 2 a wrong call, also `--handover` without an approved plan or with a bug file that is not there. Python 3.9+, standard library only.
"""
from __future__ import annotations

import argparse
import datetime
import importlib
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
# The one form of **Next** that /frg:light writes while only the user's yes is missing; anything beside it is work on the plan.
WAITS = re.compile(r"\W*(?:step\W+3\.6\W+)?(?:the\s+)?(?:user['\u2019]?s\s+)?(?:approval(?: of the plan)?|yes)\W*", re.IGNORECASE)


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
    model = value.strip() if isinstance(value, str) and value.strip() else default
    return re.sub(r"(?i)^(?:best|opusplan)(?=\[|$)", "opus", model)  # aliases of Claude Code that plan on Opus


def note_path(kind: str, session: str) -> str:
    """The file of one session; session-model.py builds the same name."""
    return os.path.join(NOTES, f"session-{kind}-{re.sub(r'[^A-Za-z0-9_-]', '_', session)[:100]}.json")


def begun_plans(project: str, key: str) -> list[str]:
    """The directories of a ticket whose light plan is neither finished nor declined."""
    try:
        names = sorted(os.listdir(os.path.join(project, "specs")))
    except OSError:
        return []
    found = [os.path.join("specs", name) for name in names if name.lower().startswith(key.lower() + "-")]
    plans = ((directory, read_plan(project, directory)) for directory in found)
    return [directory for directory, plan in plans if plan and not field(plan, "Status").startswith(("Complete", "Declined"))]


def plan_directory(project: str, given: str) -> str:
    """`specs/<directory>` for every way to name it, a ticket's key too; a path outside the project stays as it is."""
    path = re.sub(r"^#(?=\d+$)", "GH-", given)  # as storage-rules.md writes it in names
    if os.path.isabs(path):
        path = os.path.relpath(os.path.realpath(path), os.path.realpath(project))
        if path.startswith(os.pardir):
            path = given
    path = os.path.normpath(path)
    if os.path.basename(path) == "light-plan.md":
        path = os.path.dirname(path)
    if os.path.dirname(path):
        return path
    if not os.path.isdir(os.path.join(project, "specs", path)):
        begun = begun_plans(project, path)
        if len(begun) == 1:
            return begun[0]
    return os.path.join("specs", path)


def what_runs(project: str) -> Seen:
    """What the hook saw for this session; empty fields when it saw nothing that counts."""
    session = os.environ.get("CLAUDE_CODE_SESSION_ID", "")
    note = load(project, note_path("model", session))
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


def field(plan: str, name: str) -> str:
    found = re.search(rf"(?m)^\*\*{name}\*\*:[ \t]*(.*)$", plan)
    return found.group(1).strip() if found else ""


def start_command(model: str, effort: str) -> str:
    chosen = "" if model == "inherit" else f" --model {shlex.quote(model)}"  # `inherit` is a word of the agents' files only
    return f"`claude{chosen} --effort {effort}`"


def below_text(seen: Seen, model: str, less: Tuple[bool, bool], forced: bool) -> str:
    """The message for the user; the way to change it names only what is below."""
    runs, menus = [], []
    if less[0]:
        runs.append(f"- Model: {seen.model} runs, {model} or a stronger one is wanted.")
        menus.append(f"open `/model` and choose {model}")
    elif not seen.model:
        runs.append("- Model: could not be seen.")
    elif rank(seen.model) < 0 <= rank(model):
        runs.append(f"- Model: {seen.model} runs; how strong it is, is not known.")
    if less[1]:
        runs.append(f"- Effort: {seen.effort} runs, high or more is wanted.")
        menus.append("open `/effort` and choose high")
    elif not seen.effort:
        runs.append("- Effort: could not be seen.")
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
    path = os.path.join(project, note_path("as-is", session))
    if not given:
        kept = load(project, path)
        words = kept.get("words")
        return words if session and kept.get("session") == session and isinstance(words, str) else ""
    if not session:
        return given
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


def small_build(project: str, plan: str) -> bool:
    """As light-step.py counts; False when it cannot say."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    try:
        return importlib.import_module("light-step").small_build(project, plan)
    except Exception:  # an advice: whatever is wrong with the plan or the project stops nobody here
        return False


def handover(project: str, directory: str, plan: str, seen: Seen) -> str:
    """Where to build an approved plan."""
    model = tier_model(project, "MODEL_DO", "sonnet")
    if max(compare(seen, model, "medium")) <= 0:
        return "The build goes on in this session."
    if small_build(project, plan):
        return "The build goes on in this session: for so small a plan a new one costs about the same."
    return (f"The plan is approved and holds all that the build needs. Recommended: build in a new session, {start_command(model, 'medium')}, "
            f"with the request `/frg:light {directory}`. It costs less, and nothing is asked again. Or say \"go on here\": that is just as fine.")


def fix_handover(project: str, bug: str, seen: Seen) -> str:
    """Where a diagnosed fix can be built, "" when there is nothing to choose."""
    model = tier_model(project, "MODEL_DO", "sonnet")
    if seen.subagent or max(compare(seen, model, "medium")) <= 0:
        return ""
    return (f"The fix can be built here, or in a new session, {start_command(model, 'medium')}, with the request `/frg:fix {bug or 'bugs/<the file of this bug>'}`; "
            "the approved diagnosis is then written into that file. Both are fine; a plain yes means here.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Does this session run on the model and the effort that a command needs?")
    parser.add_argument("command", choices=COMMANDS)
    parser.add_argument("directory", nargs="?", default="", help="specs/<directory>; for `fix --handover` bugs/<file>")
    parser.add_argument("--as-is", metavar="'WORDS'", help="the user's words that the work goes on as it is; never your own decision")
    parser.add_argument("--handover", action="store_true", help="where to build an approved light plan or a diagnosed fix")
    parser.add_argument("--project", default=REPO, help=argparse.SUPPRESS)
    args = parser.parse_args()
    given = " ".join((args.as_is or "").replace('"', "'").split())
    if args.as_is is not None and not given:
        parser.error("--as-is needs the user's own words")
    if args.handover and args.command != "fix" and (args.command != "light" or not args.directory):
        parser.error("--handover goes with `light specs/<directory>` or `fix [bugs/<file>]`")
    project, light = os.path.abspath(args.project), args.command == "light"
    seen = what_runs(project)
    if args.handover and args.command == "fix":
        if args.directory and not os.path.isfile(os.path.join(project, args.directory)):
            parser.error(f"no such bug file: {args.directory}")
        offer = fix_handover(project, args.directory, seen)
        print(offer, end="\n" if offer else "")
        return 0
    directory = plan_directory(project, args.directory) if light and args.directory else ""
    plan = read_plan(project, directory) if directory else ""
    state = field(plan, "Status")
    if args.handover:
        if not state.startswith("Approved"):
            parser.error(f"no approved plan in {directory}: " + (f"its **Status** is `{state}`" if plan else "no light-plan.md there"))
        print(handover(project, directory, plan, seen))
        return 0
    if state.startswith("Open") and WAITS.fullmatch(field(plan, "Next")):
        print(f"{directory} waits only for the user's yes, and any model will do for that. A change of the plan first goes into its **Next**, "
              "in place of the approval; then make this call again.")
        return 0

    builds = state.startswith(("Approved", "Complete"))
    model = tier_model(project, "MODEL_THINK", "opus")
    less_model, less_effort = (False, False) if builds else (part < 0 for part in compare(seen, model, "high"))
    missing = unseen(seen, model)
    forced = forced_effort(less_effort)
    words = users_words(project, seen.session, given)
    runs = f"{seen.model or UNKNOWN}, effort {seen.effort or UNKNOWN}"
    below = less_model or less_effort

    absent = f"No light-plan.md in {directory}: taken as new work." if directory and not plan else ""
    several = begun_plans(project, os.path.basename(directory)) if absent else []
    if several:
        absent = f"Several plans are begun for it: {', '.join(several)}. Make this call again with the right one."
    if below and not seen.subagent and not words:
        print(below_text(seen, model, (less_model, less_effort), bool(forced)))
        if forced:
            print(f"\n{forced}")
        if absent:
            print(f"\n{absent}")
        return 1
    if builds:
        line = (f"{directory} is {'finished' if state.startswith('Complete') else 'being built'}, any model and effort will do: {runs}. "
                "Other work, also on the same ticket: make this call again without the directory.")
    elif missing and not below:
        line = f"Planning wants {model}, effort high; {missing} could not be seen. The work goes on."
    elif seen.subagent and below:
        line = f"Planning wants {model}, effort high; this agent runs on {runs}. It goes on, its launcher chose that."
    elif below:
        line = f"Below planning ({model}, effort high), and the user said \"{words}\": {runs}."
    else:
        line = f"Fine for planning: {runs}."
    print(line)
    if absent:
        print(absent)
    if forced:
        print(forced)
    if light and not state.startswith("Complete"):
        head = head_line("Built" if builds else "Planned", seen, words if given or below else "")
        print("The plan's head has the line of this session already." if head in plan.splitlines() else head)
    return 0


if __name__ == "__main__":
    sys.exit(main())
