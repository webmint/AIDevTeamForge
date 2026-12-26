#!/usr/bin/env python3
"""Runner guard (PreToolUse hook, matcher Edit|Write|NotebookEdit, Forge-owned).

It runs before every edit of every agent and leaves at once unless one of its two cases holds.

A light task without the user's yes: the branch is `spec/<directory>` and the page `light-plan.md` of that directory is
`Open` or names no way (light_task.py). Nobody, the main session included, edits a source file then.

Forge's own agent `runner` makes the edit. A runner
runs a whole Forge command and has every change of source code made by the specialist of its layer: the project's rules
for code are not in its context. This hook refuses its edits of source files and names the specialist as the way to go.

Source is every file of the project, in any of its git worktrees, except:
  - Forge's records and documents: `specs/`, `bugs/`, `research/`, `audits/`, `decompositions/`, `.claude/`, `docs/` and
    Markdown (Markdown and `docs/` inside a `searchScopes` folder of `.claude/quality-profile.json` are source;
    `CLAUDE.md` never is);
  - the records that profile names, wherever they lie: `baselineFile`, the documents of `canonicalSources` and
    `enforcementMap`, the `fragments` of `decisionRecords`;
  - what git ignores, and git's own folder.
In a wrapper project (`SOURCE_ROOT` of `.claude/project-config.json` other than `.`) every file of the source repository
that git does not ignore is source, and the workspace around it holds none. A project that is a folder of a larger
repository: the files beside it are judged too. Files of other repositories outside the project are not.

Exit 0 allows; exit 2 refuses, with the reason on stderr. A subagent of the type `runner` is judged only when
Forge's is the only agent of that name: a project's own is left alone. It stands in settings.json and
not in the agent's file: Claude Code skips the hooks of an agent file in a folder whose trust dialog nobody accepted.
FORGE_RUNNER_GUARD=0 in the hook's environment switches it off. An error of the hook allows the edit and says so to the
user and the agent. A file written by a shell command is not seen; for a light task task-review-guard.py refuses the
commit that would hold it. Python 3.9+, standard library only.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from light_task import missing_yes  # noqa: E402  (sibling module; path set above; imports only os)

RAW = b""
if __name__ == "__main__":
    RAW = sys.stdin.buffer.read()
    # nearly every call: nothing more is imported for it
    if b'"runner"' not in RAW and not missing_yes(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()):
        sys.exit(0)

import functools  # noqa: E402
import json  # noqa: E402
import re  # noqa: E402
import subprocess  # noqa: E402
from typing import NamedTuple, Optional  # noqa: E402

from forge_config import project_config  # noqa: E402
from own_agent import own_agent  # noqa: E402

PATH_FIELDS = {"Edit": "file_path", "Write": "file_path", "NotebookEdit": "notebook_path"}
# The folders of NOT_CODE in scripts/forge/code-state.py; a test keeps them equal.
RECORDS = ("specs", "bugs", "research", "audits", "decompositions", ".claude")
REFUSED = ("[runner-guard] Refused: {path} is a source file, and a runner changes none, also not a comment: the project's "
           "rules for code are not in its context. Launch the specialist of the file's layer "
           "(`.claude/commands/_agent-assignment.md`; a document: `tech-writer`) with this change in its prompt. "
           "Do not write the file by a shell command.")
NOT_YET = ("[light-guard] Refused: {path} is a source file, and {lacks}. In a light task no code is written before the user has "
           "seen the plan and said yes: go on with `/frg:light` at the page's **Next**. Do not write the file by a shell "
           "command. Work that is not this task belongs on another branch.")


class Repository(NamedTuple):
    top: str
    common: str  # the git folder that all worktrees of one repository share


def git(folder: str, *args: str) -> "subprocess.CompletedProcess[str]":
    return subprocess.run(["git", "-C", folder, *args], capture_output=True, text=True, timeout=5)


def repository(path: str) -> Optional[Repository]:
    """The repository that holds `path`, which need not exist yet."""
    while not os.path.isdir(path):
        path = os.path.dirname(path)
    return repository_of(path)


@functools.lru_cache(maxsize=None)  # the commit check asks for many files of a few folders
def repository_of(path: str) -> Optional[Repository]:
    found = git(path, "rev-parse", "--show-toplevel", "--git-common-dir")
    lines = found.stdout.splitlines()
    if found.returncode or len(lines) != 2:
        return None
    return Repository(os.path.realpath(lines[0]), os.path.realpath(os.path.join(path, lines[1])))


def below(path: str, folder: str) -> Optional[str]:
    """`path` relative to `folder` with forward slashes, None when it is not inside."""
    relative = os.path.relpath(path, folder).replace(os.sep, "/")
    return None if relative == ".." or relative.startswith("../") else relative


def binding(project: str) -> dict:
    """The project's quality profile, {} when there is none that can be read."""
    try:
        with open(os.path.join(project, ".claude", "quality-profile.json"), encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def is_record(name: str, profile: dict) -> bool:
    """Whether the binding names this file as a record that a command has the runner write."""
    def value(section: str, key: str) -> object:
        return profile[section].get(key) if isinstance(profile.get(section), dict) else None
    files = [profile.get("baselineFile"), value("canonicalSources", "doc"), value("enforcementMap", "doc"),
             value("enforcementMap", "rulesDoc")]
    folder = value("decisionRecords", "fragments")
    return (name in [os.path.normpath(entry) for entry in files if isinstance(entry, str) and entry]
            or isinstance(folder, str) and folder.strip("./") != "" and name.startswith(os.path.normpath(folder) + "/"))


def in_search_scope(name: str, profile: dict) -> bool:
    scopes = profile.get("searchScopes")
    for scope in scopes if isinstance(scopes, list) else []:
        scope = scope.removeprefix("./") if isinstance(scope, str) else ""
        pattern = re.escape(scope).replace(r"\*\*", ".*").replace(r"\*", "[^/]*")
        if scope not in ("", ".", "docs", "docs/") and re.match(pattern.rstrip("/") + "/", name):
            return True
    return False


def is_document(name: str, profile: dict) -> bool:
    """Whether a file of a standalone project, named from its root, is a record of Forge or a document."""
    if name.split("/")[0] in RECORDS or os.path.basename(name) == "CLAUDE.md":
        return True
    return (name.startswith("docs/") or name.lower().endswith(".md")) and not in_search_scope(name, profile)


def is_ignored(path: str, repo: Optional[Repository]) -> bool:
    return repo is not None and git(repo.top, "check-ignore", "-q", "--", path).returncode == 0


def is_source(path: str, project: str, config: dict) -> bool:
    if ".git" in path.split(os.sep):
        return False
    repo, home = repository(path), repository(project)
    here = path  # the same place in the project's own checkout, for a file in another worktree of its repository
    same = repo is not None and home is not None and repo.common == home.common
    if same:
        here = os.path.join(home.top, below(path, repo.top) or "")
    profile, name = binding(project), below(here, project)
    if name is not None and is_record(name, profile):
        return False
    root = config.get("SOURCE_ROOT")
    source = os.path.realpath(os.path.join(project, root)) if isinstance(root, str) and root.strip() else project
    owner = home
    if source != project:
        owner = repository(source)
        own = owner is not None and (home is None or owner.common != home.common)
        if below(here, source) is None and not (own and repo is not None and repo.common == owner.common):
            return False
    elif name is not None:
        if is_document(name, profile):
            return False
    elif not same or is_document(below(here, home.top) or "", {}):  # beside a project that is a folder of its repository
        return False
    if is_ignored(path, repo):
        return False
    # A repository of its own inside a folder that the project ignores.
    return repo is None or owner is None or repo.common == owner.common or not is_ignored(path, owner)


def in_own_checkout(path: str, project: str, config: dict) -> bool:
    """Whether the file lies in the checkout whose branch was read, not in another worktree with a branch of its own."""
    root = config.get("SOURCE_ROOT")
    places = [project, os.path.join(project, root) if isinstance(root, str) else project]
    return repository(path) in [repository(place) for place in places]


def is_forges(project: str) -> bool:
    """Whether Forge's `runner` is the only agent of that name here: the input does not say which one Claude Code took."""
    agents = os.path.join(project, ".claude", "agents")
    return os.path.isfile(os.path.join(agents, "runner.md")) and not own_agent(agents, "runner")


def decide(raw: bytes, env: dict) -> str:
    """The refusal for one PreToolUse payload, or an empty string."""
    if env.get("FORGE_RUNNER_GUARD", "").strip() == "0":
        return ""
    data = json.loads(raw)
    cwd = data.get("cwd") or os.getcwd()
    lacks = missing_yes(env.get("CLAUDE_PROJECT_DIR") or cwd)
    runner = data.get("agent_type") == "runner" and data.get("agent_id")
    if not (runner or lacks) or data.get("tool_name") not in PATH_FIELDS:
        return ""
    given = data["tool_input"][PATH_FIELDS[data["tool_name"]]]
    project = os.path.realpath(env.get("CLAUDE_PROJECT_DIR") or cwd)
    path, config = os.path.realpath(os.path.join(cwd, given)), project_config(env, cwd)
    lacks = lacks if lacks and in_own_checkout(path, project, config) else ""
    if not lacks and not (runner and is_forges(project)) or not is_source(path, project, config):
        return ""
    return NOT_YET.format(path=given, lacks=lacks) if lacks else REFUSED.format(path=given)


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
