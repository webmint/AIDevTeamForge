#!/usr/bin/env python3
"""Session model note (PreToolUse hook on Bash, Forge-owned).

Claude Code tells the model and the effort of a session only to its hooks. Before a command that runs
`scripts/forge/session-tier.py` this hook writes what it was told into `.claude/.gate-logs/session-model.json` (ignored by
git, one small file, overwritten each time), where that script reads it:

    {"session": "<id>", "model": "claude-opus-5-6", "effort": "high", "subagent": false, "time": 1767182400}

A field that Claude Code did not send is "". It decides nothing, prints nothing and refuses nothing.

The project is $CLAUDE_PROJECT_DIR, else the current directory. An error ends it with the traceback: run-hook.sh lets the
command run all the same and says so.
"""
import json
import os
import sys
import time

SCRIPT = "scripts/forge/session-tier.py"
NOTE = os.path.join(".claude", ".gate-logs", "session-model.json")


def text(value):
    return value if isinstance(value, str) else ""


def seen(payload):
    effort = payload.get("effort")
    return {"session": text(payload.get("session_id")), "model": text(payload.get("model")),
            "effort": text(effort.get("level")) if isinstance(effort, dict) else "",
            "subagent": bool(payload.get("agent_id")), "time": int(time.time())}


def main():
    payload = json.loads(sys.stdin.read())
    if SCRIPT not in text((payload.get("tool_input") or {}).get("command")):
        return 0
    path = os.path.join(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd(), NOTE)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    part = "%s.%d" % (path, os.getpid())
    with open(part, "w", encoding="utf-8") as handle:
        json.dump(seen(payload), handle)
    os.replace(part, path)  # a second session never reads half a file
    return 0


if __name__ == "__main__":
    sys.exit(main())
