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
import json
import os
import sys

CONFIG_FILE = os.path.join(".claude", "project-config.json")

NOTE = """Forge conductor mode is on in this project (DELIVERY_MODE autonomous).
- When the user asks for work to be built, changed or fixed (a ticket key, an issue link, or a described task), this session is the conductor: read .claude/commands/frg/conduct.md and follow it, with the user's words as its argument. When it stops at its preconditions, tell the user its message and stop.
- Commands the user types (/frg:decompose, /frg:audit, /frg:review-pr, /frg:fix, any other) run as usual. Questions: answer as usual when no conductor run is active; during a run, answer briefly without reading sources, or suggest a separate session.
- When it is unclear whether the user wants work started, ask once.
- When this session's own instructions give it another role (for example a coordinator that dispatches tickets to other sessions), that role wins and this note does not apply."""


def load_config(project_dir):
    """The parsed config of project_dir when it is a JSON object, else None."""
    try:
        with open(os.path.join(project_dir, CONFIG_FILE), encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def find_config(start):
    """The project config found walking up from start to the git toplevel, or None."""
    d = os.path.abspath(start)
    while True:
        if os.path.isfile(os.path.join(d, CONFIG_FILE)):
            return load_config(d)
        parent = os.path.dirname(d)
        if os.path.exists(os.path.join(d, ".git")) or parent == d:
            return None
        d = parent


def note(env, cwd):
    """The note to print, or an empty string."""
    if env.get("FORGE_CONDUCTOR", "").strip() == "0":
        return ""
    project = env.get("CLAUDE_PROJECT_DIR")
    data = (load_config(project) if project else find_config(cwd)) or {}
    mode = data.get("DELIVERY_MODE")
    if isinstance(mode, str) and mode.strip().lower() == "autonomous":
        return NOTE
    return ""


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
