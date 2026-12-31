#!/usr/bin/env python3
"""Session model note (PreToolUse hook on Bash, Forge-owned).

Claude Code tells the model and the effort of a session only to its hooks. Before a command that runs
`scripts/forge/session-tier.py` this hook writes what it was told into `.claude/.gate-logs/session-model-<session>.json`
(ignored by git, one small file for each session, overwritten each time), where that script reads it:

    {"session": "<id>", "model": "claude-opus-5-6", "effort": "high", "subagent": false, "time": 1767182400}

A field that Claude Code did not send is "". It decides nothing, prints nothing and refuses nothing. With each note it removes
the notes of other sessions, and their answers that session-tier.py keeps there, once they are older than a day.

The project is $CLAUDE_PROJECT_DIR, else the current directory. A session that entered a git worktree works on another copy,
whose script reads beside itself: when the call's `cwd` lies in such a copy, the note is written there too. An error ends it with the traceback: run-hook.sh lets the
command run all the same and says so.
"""
import json
import os
import re
import sys
import time

SCRIPT = "scripts/forge/session-tier.py"
NOTES = os.path.join(".claude", ".gate-logs")
DAY = 86400


def text(value):
    return value if isinstance(value, str) else ""


def seen(payload):
    effort = payload.get("effort")
    return {"session": text(payload.get("session_id")), "model": text(payload.get("model")),
            "effort": text(effort.get("level")) if isinstance(effort, dict) else "",
            "subagent": bool(payload.get("agent_id")), "time": int(time.time())}


def copy_around(cwd):
    """The folder with Forge's script that holds `cwd`, not beyond its git top level; "" when there is none."""
    folder = os.path.abspath(cwd) if cwd else ""
    while folder:
        if os.path.isfile(os.path.join(folder, SCRIPT)):
            return folder
        parent = os.path.dirname(folder)
        if parent == folder or os.path.exists(os.path.join(folder, ".git")):
            return ""
        folder = parent
    return ""


def write(project, name, note):
    folder = os.path.join(project, NOTES)
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, "session-model-%s.json" % name)
    part = "%s.%d" % (path, os.getpid())
    with open(part, "w", encoding="utf-8") as handle:
        json.dump(note, handle)
    os.replace(part, path)  # nobody reads half a file
    try:
        os.utime(os.path.join(folder, "session-as-is-%s.json" % name))  # the answer is in use
    except OSError:
        pass  # none was given
    for other in os.listdir(folder):
        if not other.startswith(("session-model-", "session-as-is-")) or other == "session-as-is-%s.json" % name:
            continue
        try:
            if os.path.getmtime(os.path.join(folder, other)) < note["time"] - DAY:
                os.remove(os.path.join(folder, other))
        except OSError:
            pass  # another session was faster


def main():
    payload = json.loads(sys.stdin.read())
    if SCRIPT not in text((payload.get("tool_input") or {}).get("command")):
        return 0
    note = seen(payload)
    name = re.sub(r"[^A-Za-z0-9_-]", "_", note["session"])[:100]  # session-tier.py builds the same name
    if not name:
        return 0
    project = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    write(project, name, note)
    around = copy_around(text(payload.get("cwd")))
    if around and os.path.realpath(around) != os.path.realpath(project):
        write(around, name, note)
    return 0


if __name__ == "__main__":
    sys.exit(main())
