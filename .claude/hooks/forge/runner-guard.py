#!/usr/bin/env python3
"""Runner guard (PreToolUse hook, matcher Edit|Write|NotebookEdit, Forge-owned).

It runs before every edit of every agent and leaves at once unless Forge's own agent `runner` makes the edit. A runner
runs a whole Forge command and has every change of source code made by the specialist of its layer: the project's rules
for code are not in its context. This hook refuses its edits of source files and names the specialist as the way to go.

Source is every file of the project, in any of its git worktrees, except:
  - Forge's records and documents: `specs/`, `bugs/`, `research/`, `audits/`, `decompositions/`, `.claude/`, `docs/` and
    Markdown (Markdown and `docs/` inside a `searchScopes` folder of `.claude/quality-profile.json` are source;
    `CLAUDE.md` never is);
  - what git ignores, and git's own folder.
In a wrapper project (`SOURCE_ROOT` of `.claude/project-config.json` other than `.`) every file of the source repository
that git does not ignore is source, and the workspace around it holds none. Files outside the project are not judged.

Exit 0 allows; exit 2 refuses, with the reason on stderr. Only a subagent of the type `runner` is judged, and only when
`.claude/agents/runner.md` is Forge's: a project's own agent of that name is left alone. It stands in settings.json and
not in the agent's file: Claude Code skips the hooks of an agent file in a folder whose trust dialog nobody accepted.
FORGE_RUNNER_GUARD=0 in the hook's environment switches it off. An error of the hook allows the edit and says so to the
user and the runner. A file written by a shell command is not seen. Python 3.9+, standard library only.
"""
from __future__ import annotations

import sys

RAW = b""
if __name__ == "__main__":
    RAW = sys.stdin.buffer.read()
    if b'"runner"' not in RAW:  # nearly every call: nothing more is imported for it
        sys.exit(0)

import json  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
import subprocess  # noqa: E402
from typing import NamedTuple, Optional  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from forge_config import project_config  # noqa: E402  (sibling module; path set above)

PATH_FIELDS = {"Edit": "file_path", "Write": "file_path", "NotebookEdit": "notebook_path"}
# The folders of NOT_CODE in scripts/forge/code-state.py; a test keeps them equal.
RECORDS = ("specs", "bugs", "research", "audits", "decompositions", ".claude")
REFUSED = ("[runner-guard] Refused: {path} is a source file, and a runner changes none, also not a comment: the project's "
           "rules for code are not in its context. Launch the specialist of the file's layer "
           "(`.claude/commands/_agent-assignment.md`; a document: `tech-writer`) with this change in its prompt. "
           "Do not write the file by a shell command.")


class Repository(NamedTuple):
    top: str
    common: str  # the git folder that all worktrees of one repository share


def git(folder: str, *args: str) -> "subprocess.CompletedProcess[str]":
    return subprocess.run(["git", "-C", folder, *args], capture_output=True, text=True, timeout=5)


def repository(path: str) -> Optional[Repository]:
    """The repository that holds `path`, which need not exist yet."""
    while not os.path.isdir(path):
        path = os.path.dirname(path)
    found = git(path, "rev-parse", "--show-toplevel", "--git-common-dir")
    lines = found.stdout.splitlines()
    if found.returncode or len(lines) != 2:
        return None
    return Repository(os.path.realpath(lines[0]), os.path.realpath(os.path.join(path, lines[1])))


def below(path: str, folder: str) -> Optional[str]:
    """`path` relative to `folder` with forward slashes, None when it is not inside."""
    relative = os.path.relpath(path, folder).replace(os.sep, "/")
    return None if relative == ".." or relative.startswith("../") else relative


def in_search_scope(name: str, project: str) -> bool:
    try:
        with open(os.path.join(project, ".claude", "quality-profile.json"), encoding="utf-8") as handle:
            scopes = json.load(handle).get("searchScopes") or []
    except (OSError, ValueError, AttributeError):
        return False
    for scope in scopes if isinstance(scopes, list) else []:
        scope = scope.removeprefix("./") if isinstance(scope, str) else ""
        pattern = re.escape(scope).replace(r"\*\*", ".*").replace(r"\*", "[^/]*")
        if scope not in ("", ".", "docs", "docs/") and re.match(pattern.rstrip("/") + "/", name):
            return True
    return False


def is_document(name: str, project: str) -> bool:
    """Whether a file of a standalone project, named from its root, is a record of Forge or a document."""
    if name.split("/")[0] in RECORDS or os.path.basename(name) == "CLAUDE.md":
        return True
    return (name.startswith("docs/") or name.lower().endswith(".md")) and not in_search_scope(name, project)


def is_source(path: str, project: str, config: dict) -> bool:
    if ".git" in path.split(os.sep):
        return False
    repo, home = repository(path), repository(project)
    root = config.get("SOURCE_ROOT")
    source = os.path.realpath(os.path.join(project, root)) if isinstance(root, str) and root.strip() else project
    if source != project:
        source_repo = repository(source)
        own = source_repo is not None and (home is None or source_repo.common != home.common)
        if below(path, source) is None and not (own and repo is not None and repo.common == source_repo.common):
            return False
    else:
        if repo is not None and home is not None and repo.common == home.common:
            # The same place in another worktree is the same file; a file beside the project's folder has no place in it.
            inner = below(project, home.top)
            name = below(path, os.path.join(repo.top, inner)) if inner else None
        else:
            name = below(path, project)
            if name is None:
                return False
        if name is not None and is_document(name, project):
            return False
    return repo is None or git(repo.top, "check-ignore", "-q", "--", path).returncode != 0


def is_forges(project: str) -> bool:
    """Whether the agent `runner` of this project is the one Forge ships (tools/own_agent.py reads the same mark)."""
    try:
        with open(os.path.join(project, ".claude", "agents", "runner.md"), encoding="utf-8") as handle:
            return "# Forge-owned" in handle.read().split("\n---", 1)[0]
    except FileNotFoundError:
        return False


def decide(raw: bytes, env: dict) -> str:
    """The refusal for one PreToolUse payload, or an empty string."""
    if env.get("FORGE_RUNNER_GUARD", "").strip() == "0":
        return ""
    data = json.loads(raw)
    if data.get("agent_type") != "runner" or not data.get("agent_id") or data.get("tool_name") not in PATH_FIELDS:
        return ""
    cwd = data.get("cwd") or os.getcwd()
    given = data["tool_input"][PATH_FIELDS[data["tool_name"]]]
    project = os.path.realpath(env.get("CLAUDE_PROJECT_DIR") or cwd)
    if not is_forges(project):
        return ""
    path = os.path.realpath(os.path.join(cwd, given))
    return REFUSED.format(path=given) if is_source(path, project, project_config(env, cwd)) else ""


def main() -> int:
    try:
        refusal = decide(RAW, dict(os.environ))
    except Exception as error:  # noqa: BLE001 - a guard must not break the runner it guards
        note = f"[runner-guard] failed ({type(error).__name__}: {error}): this edit was not checked"
        print(json.dumps({"systemMessage": note, "hookSpecificOutput": {
            "hookEventName": "PreToolUse", "additionalContext": f"{note}; say so in your report."}}))
        return 0
    if refusal:
        print(refusal, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
