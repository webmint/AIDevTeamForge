#!/usr/bin/env python3
"""Task review guard (PreToolUse hook, matcher Bash, Forge-owned).

`/frg:implement` Phase 4.2 commits a finished task as `[WIP] Task <N>: <title> — complete`. This hook refuses that
commit unless the code reviewer's record covers the code being committed: `python3 scripts/forge/task-review.py check`
(the last block of `specs/<feature>/reviews/task-<NNN>.md` holds the current tree hash and a verdict other than
BLOCK). It refuses too when the script cannot check (exit 2, for example an unreadable wip.md or project config) and
passes its reason on. It stops a skipped or stale review, not a hostile agent.

A command is guarded when it runs `git ... commit` and its text holds `[WIP] Task <N>:` followed on the same
line by `— complete` (a dash of its own right before `complete`: not `auto-complete`, nor the earlier `— agent execution
complete` commit). The marker is looked up in the git top level of the command's working directory, then in CLAUDE_PROJECT_DIR. When neither holds `.claude/wip.md`, it refuses (the review cannot be checked: `/frg:implement` 4.2 commits before it deletes the marker). With FORGE_REVIEW_GUARD=0 in the hook's environment, or without `scripts/forge/task-review.py`, the hook allows; when `git` cannot run, it allows (as for any internal error, below).
A second case, light tasks: while the page of the task lacks the user's yes (light_task.py), a `git commit` is refused when
source files differ from the last commit that the page does not list under **Not mine**: they were written by a shell command,
which runner-guard.py does not see. FORGE_RUNNER_GUARD=0 switches this case off.
Exit 0 allows; exit 2 refuses with one line on stderr. An internal error ends it with the traceback, after
the other case was judged: run-hook.sh allows the call and says once that commits are not checked.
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

VALUE = r"""(?:"[^"]*"|'[^']*'|[^\s;&|]+)"""
# `commit` as git's own command, after git's options; the first group holds the options
GIT_COMMIT = re.compile(rf"\bgit((?:\s+(?:-[Cc]|--git-dir|--work-tree|--namespace)\s+{VALUE}|\s+-{VALUE})*)\s+commit(?=[\s;&|)]|$)([^;&|\n]*)")
COMMIT = re.compile(r"\bgit\b[^\n;&|]*\bcommit\b")
COMPLETE = re.compile(r"\[WIP\]\s+Task\s+\d+:[^\n]*\s[—–-]\s*complete\b")


def committed_in(command, cwd):
    """The folders in which the command commits: that of `git -C`, else of the last `cd` before it, else `cwd`."""
    command, folders = command.replace("\\\n", " "), []
    for found in GIT_COMMIT.finditer(command):
        if "--dry-run" in found.group(2):
            continue
        folder, before = cwd, command[:found.start()]
        while before != (before := re.sub(r"\([^()]*\)", " ", before)):  # a closed subshell moved nobody
            pass
        moves = re.findall(rf"(?:^|[;&|(\n])\s*cd\s+({VALUE})", before) + re.findall(rf"\s-C\s+({VALUE})", found.group(1))
        for move in moves:
            folder = os.path.join(folder, os.path.expanduser(move.strip("\"'")))
        folders.append(folder)
    return folders


def git_lines(folder, *args):
    done = subprocess.run(["git", "-C", folder, "-c", "core.quotepath=off", *args], capture_output=True, text=True, timeout=10)
    return done.stdout.splitlines() if done.returncode == 0 else []


def is_listed(line, name):
    """Whether the page's line names this file as a whole, or a folder (`src/x/`) that holds it."""
    if re.search(rf"(?:^|[\s,;`\"']){re.escape(name)}(?=[\s,;`\"']|$)", line):
        return True
    entries = re.findall(r"[\"`]([^\"`]+/)[\"`]|([^\s,;`\"']+/)(?=[\s,;`\"']|$)", line)
    return any(name.startswith(quoted or plain) for quoted, plain in entries)


def code_without_a_yes(folders, env, cwd):
    """The refusal when a light task without the user's yes has changed source files, else "". `folders`: where the
    command commits; another repository, or another worktree with a branch of its own, is not judged; a folder nobody can name here
    (a variable, `cd -`) counts as the project."""
    project = os.path.realpath(env.get("CLAUDE_PROJECT_DIR") or cwd)
    lacks = missing_yes(project)
    if not lacks or env.get("FORGE_RUNNER_GUARD", "").strip() == "0":
        return ""
    is_source = importlib.import_module("runner-guard").is_source
    config = project_config(env, cwd)
    users, root = field(open_page(project)[2], "Not mine"), config.get("SOURCE_ROOT")
    places = [project] + ([os.path.realpath(os.path.join(project, root))] if isinstance(root, str) and root.strip() not in ("", ".") else [])
    tops = {place: "".join(git_lines(place, "rev-parse", "--show-toplevel")) for place in places}
    if not any("".join(git_lines(folder, "rev-parse", "--show-toplevel")) in ("", *tops.values()) for folder in folders):
        return ""
    for place in places:
        for line in git_lines(place, "status", "--porcelain", "--no-renames", "-uall", "--", "."):
            if line.endswith("/"):  # a repository of its own inside: the source has its own turn
                continue
            path = os.path.realpath(os.path.join(tops[place], line[3:].strip('"')))  # git names it from its top
            names = [os.path.relpath(path, base).replace(os.sep, "/") for base in (project, place, tops[place])]
            if not any(is_listed(users, name) for name in names) and is_source(path, project, config):
                return (f"light-guard: commit refused, {names[0]} was changed, and {lacks}. Take your change back; a change of the "
                        "user's goes on the page's **Not mine** line")
    return ""


def decide(raw, env):
    """(exit code, stderr line) for one PreToolUse payload."""
    try:
        data = json.loads(raw)
        command = data["tool_input"]["command"] if data["tool_name"] == "Bash" else ""
        cwd = data.get("cwd") or os.getcwd()
        folders = committed_in(command, cwd)
        refusal = code_without_a_yes(folders, env, cwd) if folders else ""
    except Exception:  # noqa: BLE001 - the other case is still judged
        code, line = without_review(raw, env)
        if code:
            return code, line
        raise
    return (2, refusal) if refusal else without_review(raw, env)


def without_review(raw, env):
    """decide() for the complete commit of a task whose review does not cover its code."""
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
    code, line = decide(sys.stdin.read(), os.environ)
    if code:
        sys.stderr.write(line + "\n")
    return code


if __name__ == "__main__":
    sys.exit(main())
