#!/usr/bin/env python3
"""Rules check (SessionStart hook, Forge-owned).

Forge's rules are in `.claude/rules/forge.md`, which Claude Code loads by itself. When the file is missing or empty, a
session runs without them and nothing else says so. This hook then warns the user (`systemMessage`) with the command that
restores the file, and tells Claude (`additionalContext`).

After a compaction (`source` is `compact`) files read before are gone from the context: a session with a light task under
way is told to read its page, and the project's rules for it, again. Otherwise it prints nothing.

The project is $CLAUDE_PROJECT_DIR, else the current directory. Always exits 0: a session is never blocked by this hook.
"""
import json
import os
import re
import shlex
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import light_task  # noqa: E402  (sibling module; path set above)

RULES = ".claude/rules/forge.md"


def lacks_rules(project):
    """Whether the rules file is missing or has no text."""
    try:
        with open(os.path.join(project, RULES), encoding="utf-8", errors="replace") as handle:
            return not handle.read().strip()
    except (FileNotFoundError, NotADirectoryError):
        return True


def restore_command(project):
    """`git checkout` when the last commit has the file with text, else the Forge update."""
    try:
        done = subprocess.run(["git", "-C", project, "show", f"HEAD:./{RULES}"], capture_output=True, timeout=5)
        if done.returncode == 0 and done.stdout.strip():
            return f"git -C {shlex.quote(project)} checkout HEAD -- {RULES}"
    except (OSError, subprocess.SubprocessError):
        pass
    return f"./update.sh {shlex.quote(project)}   (in your clone of Forge, at the version this project is on or newer)"


def after_compaction(project, payload):
    """What a session with a light task under way has to read again, "" when nothing."""
    page = light_task.open_page(project) if payload.get("source") == "compact" else None
    if page is None:
        return ""
    name, _, text = page
    steps = [f"read specs/{name}/light-plan.md to its end"]
    if re.search(r"(?m)^## Files\n(?:(?!## ).*\n)*?\s*- ", text):  # planned: the rules for its files are read from here on
        steps.append(f"run `python3 scripts/forge/light-step.py rules specs/{name} <the step under way; none while planning>` and "
                     "read the file it names to its end")
    steps.append("read what the step at its **Next** line names")
    return (f"The compaction dropped every file you had read for the light task in specs/{name}, the project's rules among "
            "them; a summary of them does not replace them. Before anything else, a small repair included: "
            + "; ".join(f"{number}. {step}" for number, step in enumerate(steps, 1)) + ".")


def main():
    try:
        project = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
        try:
            payload = json.loads(sys.stdin.read() or "{}")
        except ValueError:
            payload = {}
        told, out = [after_compaction(project, payload)], {}
        if lacks_rules(project):
            command = restore_command(project)
            out["systemMessage"] = (f"Forge's rules are not loaded: {RULES} is missing or empty. Restore it, then start a new "
                                    f"session:\n{command}")
            told.append(f"Forge's rules file {RULES} is missing or empty, so this session has no Forge rules. Before you start "
                        f"any work, tell the user so and give this command: {command}")
        if any(told):
            out["hookSpecificOutput"] = {"hookEventName": "SessionStart", "additionalContext": "\n".join(filter(None, told))}
            print(json.dumps(out))
    except Exception:  # noqa: BLE001 - a start hook must never fail a session
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
