#!/usr/bin/env python3
"""Task review guard (PreToolUse hook, matcher Bash, Forge-owned).

`/frg:implement` Phase 4.2 commits a finished task as `[WIP] Task <N>: <title> — complete`. This hook refuses that
commit unless the code reviewer's record covers the code being committed: `python3 scripts/forge/task-review.py check`
(the last block of `specs/<feature>/reviews/task-<NNN>.md` holds the current tree hash and a verdict other than
BLOCK). It refuses too when the script cannot check (exit 2, for example an unreadable wip.md or project config) and
passes its reason on. It stops a skipped or stale review, not a hostile agent.

A command is guarded when it runs `git ... commit` and its text holds `[WIP] Task <N>:` followed on the same
line by `— complete` (a dash of its own right before `complete`: not `auto-complete`, nor the earlier `— agent execution
complete` commit). The marker is looked up in the git top level of the command's working directory, then in CLAUDE_PROJECT_DIR. When neither holds `.claude/wip.md`, it refuses (the review cannot be checked: `/frg:implement` 4.2 commits before it deletes the marker). With FORGE_REVIEW_GUARD=0 in the hook's environment, or without `scripts/forge/task-review.py`, the hook allows; when `git` cannot run, it allows (as for any internal error).
A second case, light tasks: while the page of the task lacks the user's yes (light_task.py), a `git commit` is refused when
source files differ from the last commit that the page does not list under **Not mine**: they were written by a shell command,
which runner-guard.py does not see. FORGE_RUNNER_GUARD=0 switches this case off.
Exit 0 allows; exit 2 refuses with one line on stderr. Any internal error of this hook allows.
"""
import importlib
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from forge_config import project_config  # noqa: E402  (sibling modules; path set above)
from light_task import field, missing_yes, open_page  # noqa: E402

COMMIT = re.compile(r"\bgit\b[^\n;&|]*\bcommit\b")
COMPLETE = re.compile(r"\[WIP\]\s+Task\s+\d+:[^\n]*\s[—–-]\s*complete\b")


def code_without_a_yes(cwd, env):
    """The refusal when a light task without the user's yes has changed source files, else ""."""
    project = os.path.realpath(env.get("CLAUDE_PROJECT_DIR") or cwd)
    lacks = missing_yes(project)
    if not lacks or env.get("FORGE_RUNNER_GUARD", "").strip() == "0":
        return ""
    is_source = importlib.import_module("runner-guard").is_source
    config = project_config(env, cwd)
    users = re.split(r"[\s,;`]+", field(open_page(project)[2], "Not mine"))
    root = config.get("SOURCE_ROOT")
    tops = [project] + ([os.path.realpath(os.path.join(project, root))] if isinstance(root, str) and root.strip() not in ("", ".") else [])
    for top in tops:
        listed = subprocess.run(["git", "-C", top, "-c", "core.quotepath=off", "status", "--porcelain", "--no-renames", "-uall"], capture_output=True, text=True, timeout=10)
        for name in (line[3:].strip('"') for line in listed.stdout.splitlines()):
            theirs = any(name == entry or entry.endswith("/") and name.startswith(entry) for entry in users)
            if not theirs and is_source(os.path.join(top, name), project, config):
                return (f"light-guard: commit refused, {name} was changed, and {lacks}. Take your change back; a change of the "
                        "user's goes on the page's **Not mine** line")
    return ""


def decide(raw, env):
    """(exit code, stderr line) for one PreToolUse payload."""
    try:
        data = json.loads(raw)
        command = data["tool_input"]["command"] if data["tool_name"] == "Bash" else ""
        refusal = code_without_a_yes(data.get("cwd") or os.getcwd(), env) if COMMIT.search(command) else ""
    except Exception:  # noqa: BLE001 - the other case is still judged
        refusal = ""
    if refusal:
        return 2, refusal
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
    cwd = data.get("cwd") if isinstance(data.get("cwd"), str) else os.getcwd()
    top = subprocess.run(["git", "-C", cwd, "rev-parse", "--show-toplevel"], capture_output=True, text=True, timeout=5)
    roots = [top.stdout.strip()] if top.returncode == 0 and top.stdout.strip() else []
    roots += [env["CLAUDE_PROJECT_DIR"]] if env.get("CLAUDE_PROJECT_DIR") else []
    roots = roots or [cwd]
    project = next((r for r in roots if os.path.isfile(os.path.join(r, ".claude", "wip.md"))), None)
    if project is None:
        if any(os.path.isfile(os.path.join(r, "scripts", "forge", "task-review.py")) for r in roots):
            return 2, "task-review-guard: commit refused, no .claude/wip.md: the task's review cannot be checked"
        return 0, ""
    wip = os.path.join(project, ".claude", "wip.md")
    script = os.path.join(project, "scripts", "forge", "task-review.py")
    if not os.path.isfile(script):
        return 0, ""
    try:
        done = subprocess.run([sys.executable, script, "check", "--wip", wip], capture_output=True, text=True,
                              cwd=project, timeout=25)
    except subprocess.TimeoutExpired:
        return 2, ("task-review-guard: commit refused, the review check took longer than 25 s; look for a large "
                   "untracked folder that .gitignore should cover (the user can set FORGE_REVIEW_GUARD=0)")
    if done.returncode != 0:
        # 1: the review does not cover the code; 2 or a crash: it could not be checked, and stderr says why.
        said = (done.stdout.strip() or done.stderr.strip()).splitlines()
        reason = (said or ["the task's code review does not cover this code"])[-1]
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
