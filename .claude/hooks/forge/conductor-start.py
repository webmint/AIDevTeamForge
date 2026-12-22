#!/usr/bin/env python3
"""Conductor start note (SessionStart hook, Forge-owned).

In a project whose `.claude/project-config.json` sets DELIVERY_MODE "autonomous" (the setup
wizard's "Conductor" answer), the main session is the conductor by default: when the user asks
for work to be built, changed or fixed, it follows `.claude/commands/frg/conduct.md` without the
user typing the command. This hook says so by printing a short note, which Claude Code adds to
the session's context at startup, resume, clear and compact. SessionStart runs for the main
session only, never for subagents, so phase runners never see the note.

Activation: the config is a JSON object whose DELIVERY_MODE is the string "autonomous" (any
case), and the environment does not set FORGE_CONDUCTOR=0 (a launcher that wants a plain
session, such as the review session /frg:conduct starts after it opens a pull request). The
project is $CLAUDE_PROJECT_DIR; when that is unset, the first config found walking up from the
current directory to the git toplevel. Anything else, or any error: print nothing.

Always exits 0: a session is never blocked by this hook.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from forge_config import is_autonomous, project_config  # noqa: E402  (sibling module; path set above)

NOTE = """Forge conductor mode is on in this project (DELIVERY_MODE autonomous).
- When the user asks for work to be built, changed or fixed (a ticket key, an issue link, or a described task), this session is the conductor: read .claude/commands/frg/conduct.md and follow it, with the user's words as its argument. When it stops at its preconditions, tell the user its message and stop.
- Commands the user types (/frg:decompose, /frg:audit, /frg:review-pr, /frg:fix, any other) run as usual. Questions: answer as usual when no conductor run is active; during a run, answer briefly without reading sources, or suggest a separate session.
- When it is unclear whether the user wants work started, ask once.
- When this session's own instructions give it another role (for example a coordinator that dispatches tickets to other sessions), that role wins and this note does not apply."""


def note(env, cwd):
    """The note to print, or an empty string."""
    if env.get("FORGE_CONDUCTOR", "").strip() == "0":
        return ""
    return NOTE if is_autonomous(project_config(env, cwd)) else ""


def main():
    try:
        text = note(os.environ, os.getcwd())
    except Exception:  # noqa: BLE001 - a start hook must never fail a session
        text = ""
    if text:
        sys.stdout.write(text + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
