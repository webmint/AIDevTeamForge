#!/usr/bin/env python3
"""Task review guard (PreToolUse hook, matcher Bash, Forge-owned).

`/frg:implement` Phase 4.2 commits a finished task as `[WIP] Task <N>: <title> — complete`. This hook refuses that
commit unless the code reviewer's record covers the code being committed: `python3 scripts/forge/task-review.py check`
(the last block of `specs/<feature>/reviews/task-<NNN>.md` holds the current tree hash and a verdict other than
BLOCK). It stops a skipped or stale review, not a hostile agent.

A command is guarded when it runs `git ... commit` and its text holds `Task <N>:` followed on the same line by
`— complete` (a dash right before `complete`: not the earlier `— agent execution complete` commit). Without `.claude/wip.md` (no `/frg:implement` in progress) or with FORGE_REVIEW_GUARD=0 the hook allows.
Exit 0 allows; exit 2 refuses with one line on stderr. Any internal error allows.
"""
import json
import os
import re
import subprocess
import sys

COMMIT = re.compile(r"\bgit\b[^\n;&|]*\bcommit\b")
COMPLETE = re.compile(r"\bTask\s+\d+:[^\n]*[—-]\s*complete\b")


def decide(raw, env):
    """(exit code, stderr line) for one PreToolUse payload."""
    if env.get("FORGE_REVIEW_GUARD") == "0":
        return 0, ""
    try:
        data = json.loads(raw)
    except ValueError:
        return 0, ""
    if not isinstance(data, dict) or data.get("tool_name") != "Bash":
        return 0, ""
    tool_input = data.get("tool_input")
    command = tool_input.get("command") if isinstance(tool_input, dict) else None
    if not isinstance(command, str) or not COMMIT.search(command) or not COMPLETE.search(command):
        return 0, ""
    project = env.get("CLAUDE_PROJECT_DIR") or (data.get("cwd") if isinstance(data.get("cwd"), str) else os.getcwd())
    wip = os.path.join(project, ".claude", "wip.md")
    script = os.path.join(project, "scripts", "forge", "task-review.py")
    if not os.path.isfile(wip) or not os.path.isfile(script):
        return 0, ""
    done = subprocess.run([sys.executable, script, "check", "--wip", wip], capture_output=True, text=True,
                          cwd=project, timeout=8)
    if done.returncode == 1:
        reason = (done.stdout.strip().splitlines() or ["the task's code review does not cover this code"])[-1]
        return 2, f"task-review-guard: commit refused, {reason.removeprefix('task-review: ')}"
    return 0, ""


def main():
    try:
        code, line = decide(sys.stdin.read(), os.environ)
    except Exception:  # a bug in the guard must never block the tool call
        return 0
    if code:
        sys.stderr.write(line + "\n")
    return code


if __name__ == "__main__":
    sys.exit(main())
