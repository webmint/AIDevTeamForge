#!/usr/bin/env python3
"""A temporary checkout of the change `/frg:review-pr` reviews, a pull request or a local range: reviewers search it and
read parts of files there, instead of whole files from `git show`, and the project's checks can run in it.

Usage:
  python3 scripts/forge/pr-tree.py add <N> [--ref <ref>] [--root <dir>]
      Checks the PR head out (`--ref`, default `refs/forge/review-pr/<N>`, already fetched) and prints two lines:
      `tree: <dir>`, the PR's version of the source, and `root: <dir>`, what `remove` takes. A project that is a
      folder of its repository gets a third, `project: <dir>`: that folder in the checkout. `tree` stays the repository's
      top, from which git names the changed files; the project's commands run in `project`.
  python3 scripts/forge/pr-tree.py add '<base>...<branch>' [--root <dir>]
      The same for commits that are not pushed. Both sides are commits or branches of the source repository; nothing is
      fetched. Two more lines come first: `base: <commit>`, where the branch left the base, and `head: <commit>`.
  python3 scripts/forge/pr-tree.py remove <root dir> [--root <dir>]
      Removes it with its git metadata. Only a checkout that `add` made for this project: git's record of it, in the
      repository's own `.git/worktrees/`, holds a file `MARKER` with the project's and the checkout's path.
  python3 scripts/forge/pr-tree.py remove --all [--root <dir>]
      Every checkout made for this project: what a review that was cut off left.

The checkout is a detached linked worktree in the system's temporary directory. The project's working tree, index and
branches are not touched. It is never inside the project: Claude Code takes every `CLAUDE.md` and `.claude/rules/` on the way to a
file it reads below its own directory as instructions, and those of a pull request are written by its author.

**The local harness wins.** Where project and source are one repository (`SOURCE_ROOT` is `.` or a folder of it) the PR head has a harness of its own. The
checkout gets the local one in its place: `constitution.md`, `scripts/forge/`, the parts of `.claude/` listed in
`HARNESS_PARTS`, and at every depth what `AGENT_FILES` names (`CLAUDE.md`, `.claude/`, ...), as far as the project tracks
it; the PR's version of all of them is removed. What the PR changes there is still reviewed: the diff comes from git, not
from the checkout, where `git status` and `git diff` show the exchanged files as changes. Forge's own records
(`RECORDS`: the author's spec, plan and reports) are removed too: the review judges without them. In a project that is a
folder of its repository all this happens in that folder; what `AGENT_FILES` names also in the rest.

With a source repository of its own (a wrapper project) the checkout is of that one, left as the PR has it, with the local harness beside it
as in the project, so the scripts run there too.

Safety of an unknown author's files: no git hook runs, no LFS file is downloaded, and a symbolic link is written as a
plain file with its target's name, so reading it never leaves the checkout.

An `add` that fails or is interrupted leaves nothing. It also removes this project's checkouts older than a day, and the
records of those whose directory is gone: a killed review leaves them. Other worktrees of the repository are never touched.
Exit 0, or 2 on a usage or git error.
Python 3.9+, standard library only.
"""
from __future__ import annotations

import argparse
import os
import shutil
import signal
import sys
import tempfile
import time
from typing import List, Optional, Tuple

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import git_read  # noqa: E402
import quality_profile  # noqa: E402

PREFIX = "forge-pr-"
MARKER = "forge-pr-tree"
STALE_SECONDS = 24 * 3600
HARNESS = ("CLAUDE.md", "constitution.md", ".mcp.json", "scripts/forge")
HARNESS_DIR = ".claude"
# What an agent takes as instructions or settings in any directory; compared without case, as macOS and Windows open them.
AGENT_FILES = frozenset(("claude.md", "claude.local.md", "agents.md", ".mcp.json", HARNESS_DIR))
HARNESS_PARTS = ("agents", "commands", "checklists", "hooks", "memory", "rules", "storage-rules.md", "project-config.json",
                 quality_profile.BINDING_NAME, "model-prices.json", "settings.json", "template-version")
# folder -> the files in it, at any depth, that Forge writes about a change; the same list as in `/frg:review-pr` step 5a.
RECORDS = {"specs": (".md", ".txt"), "bugs": (".md",), "research": (".md",), "audits": (".md",), "decompositions": (".md",)}
STOPS = [getattr(signal, name) for name in ("SIGINT", "SIGTERM", "SIGHUP") if hasattr(signal, name)]
_NO_HOOKS = ("-c", f"core.hooksPath={os.devnull}", "-c", "core.symlinks=false")


class TreeError(Exception):
    """The checkout cannot be made or removed."""


def temporary() -> str:
    return os.path.realpath(tempfile.gettempdir())


def drop(path: str) -> None:
    if os.path.isdir(path) and not os.path.islink(path):
        shutil.rmtree(path)
    elif os.path.lexists(path):
        os.remove(path)


def copy(source: str, target: str) -> None:
    """Copy a file or a directory of the local harness; a missing one is skipped."""
    parent = os.path.dirname(target)
    if os.path.lexists(parent) and not os.path.isdir(parent):
        os.remove(parent)  # the PR has a file where the harness has a directory
    if os.path.isdir(source):
        shutil.copytree(source, target, symlinks=True, ignore=shutil.ignore_patterns("__pycache__"))
    elif os.path.isfile(source):
        os.makedirs(parent, exist_ok=True)
        shutil.copy2(source, target)


def strip(top: str) -> None:
    """Remove what agents take as instructions or settings, at every depth."""
    for folder, dirs, files in os.walk(top):
        for name in [name for name in dirs + files if name.casefold() in AGENT_FILES]:
            drop(os.path.join(folder, name))
        dirs[:] = [name for name in dirs if name.casefold() not in AGENT_FILES]


def drop_records(top: str) -> None:
    """Remove Forge's records of this and of earlier work; code in folders of those names stays."""
    for name, endings in RECORDS.items():
        for folder, _, files in os.walk(os.path.join(top, name)):
            for file in files:
                if file.endswith(endings):
                    os.remove(os.path.join(folder, file))


def overlay(project: str, top: str) -> None:
    """Put the local harness into `top` in place of any that is there."""
    drop(os.path.join(top, HARNESS_DIR))
    for name in HARNESS:
        drop(os.path.join(top, *name.split("/")))
    for name in HARNESS + tuple(f"{HARNESS_DIR}/{part}" for part in HARNESS_PARTS):
        parts = name.split("/")
        copy(os.path.join(project, *parts), os.path.join(top, *parts))


def restore(project: str, top: str) -> None:
    """Add the project's tracked files of the kind `strip` removed, where the checkout has their directory."""
    for path in git_read.paths(project, "ls-files"):
        parts = path.split("/")
        depth = next((n for n, part in enumerate(parts) if part.casefold() in AGENT_FILES), None)
        target = os.path.join(top, *parts)
        if depth is not None and os.path.isdir(os.path.join(top, *parts[:depth])) and not os.path.lexists(target):
            copy(os.path.join(project, *parts), target)


def toplevel(folder: str) -> str:
    return (git_read.try_text(folder, "rev-parse", "--show-toplevel") or folder).rstrip("\n")


def places(project: str, top: str) -> Tuple[str, str]:
    """(the source repository, the checkout's directory in `top`): `top` itself when project and source are one repository."""
    source = quality_profile.source_root(project)
    inner = os.path.relpath(source, project)
    if inner.startswith(os.pardir):
        raise TreeError(f"SOURCE_ROOT is outside the project: {source}")
    if toplevel(source) == toplevel(project):
        return source, top
    return source, os.path.normpath(os.path.join(top, inner))


def discard(source: str, top: str, tree: str) -> None:
    """Remove the checkout, then git's record of it alone; `git worktree prune` would drop the user's own ones too."""
    if os.path.isdir(top):
        shutil.rmtree(top)
    git_read.try_text(source, "worktree", "remove", "--force", "--force", tree)


def mark(project: str, top: str) -> str:
    return f"{project}\n{top}\n"


def checkouts(project: str) -> List[str]:
    """The directories of the checkouts this script made for this project, by the marks in git's records."""
    source, _ = places(project, temporary())
    records = os.path.join(git_read.text(source, "rev-parse", "--git-common-dir").strip(), "worktrees")
    records = os.path.join(source, records)
    found = []
    for name in sorted(os.listdir(records)) if os.path.isdir(records) else []:
        try:
            with open(os.path.join(records, name, MARKER), encoding="utf-8", errors="surrogateescape") as handle:
                text = handle.read()
        except OSError:
            continue
        top = text.split("\n")[1] if text.count("\n") == 2 else ""
        if top and text == mark(project, top):
            found.append(top)
    return found


def sweep(project: str) -> None:
    """Remove this project's old checkouts; another project's are left to it."""
    for top in checkouts(project):
        if not os.path.isdir(top) or time.time() - os.path.getmtime(top) > STALE_SECONDS:
            source, tree = places(project, top)
            discard(source, top, tree)


def ends(source: str, span: str) -> Tuple[str, str]:
    """(where the branch left the base, the branch's commit) of `<base>...<branch>`."""
    sides = span.split("...")
    if len(sides) != 2 or not all(sides) or any(side.startswith(("-", "^")) for side in sides):
        raise TreeError(f"not a range <base>...<branch>: {span}")
    # The branch first: git itself takes a tag of the same name.
    found = [next((commit for name in (f"refs/heads/{side}", side)
                   if (commit := git_read.try_text(source, "rev-parse", "--verify", "--quiet", f"{name}^{{commit}}"))), None)
             for side in sides]
    missing = [side for side, commit in zip(sides, found) if commit is None]
    if missing:
        raise TreeError(f"no such commit or branch in {source}: {', '.join(missing)}")
    base, head = (str(commit).strip() for commit in found)
    base = git_read.merge_base(source, base, head)
    if base == head:
        raise TreeError(f"nothing to review: {sides[1]} has no commit that {sides[0]} lacks")
    return base, head


def add(project: str, change: str, ref: Optional[str]) -> int:
    local = "..." in change
    if not local and not change.isdigit():
        raise TreeError(f"neither a PR number nor a range <base>...<branch>: {change}")
    if os.path.commonpath([temporary(), project]) == project:
        raise TreeError(f"the temporary directory {temporary()} is inside the project; set TMPDIR to one outside it")
    base, head = ends(places(project, temporary())[0], change) if local else ("", ref or f"refs/forge/review-pr/{change}")
    sweep(project)
    top = os.path.realpath(tempfile.mkdtemp(prefix=f"{PREFIX}{'range' if local else change}-"))
    source, tree = places(project, top)
    try:
        commit = git_read.text(source, "rev-parse", "--verify", f"{head}^{{commit}}").strip()
        env = {**os.environ, "GIT_LFS_SKIP_SMUDGE": "1"}
        # Marked before the files are written, so that a checkout killed on the way is found again.
        git_read.run(source, *_NO_HOOKS, "worktree", "add", "--no-checkout", "--detach", tree, commit)
        record = git_read.text(tree, "rev-parse", "--absolute-git-dir").strip()
        with open(os.path.join(record, MARKER), "w", encoding="utf-8", errors="surrogateescape") as handle:
            handle.write(mark(project, top))
        git_read.run(tree, *_NO_HOOKS, "reset", "--hard", "--quiet", "--no-recurse-submodules", env=env)
        place = top
        if tree == top:
            place = os.path.normpath(os.path.join(top, git_read.text(project, "rev-parse", "--show-prefix").rstrip("\n")))
            strip(top)
            for folder in {top, place}:
                drop_records(folder)
        overlay(project, place)
        if tree == top:
            restore(toplevel(project), top)
    except BaseException:  # an interrupt too
        discard(source, top, tree)
        raise
    print((f"base: {base}\nhead: {commit}\n" if local else "") + f"tree: {tree}\nroot: {top}" + (f"\nproject: {place}" if place != top else ""))
    return 0


def remove(project: str, path: Optional[str]) -> int:
    """Remove one checkout, or, without a path, every one of this project."""
    found = checkouts(project)
    if path is not None and os.path.realpath(path) not in found:
        raise TreeError(f"not a checkout of this script for this project: {path}")
    for top in found if path is None else [os.path.realpath(path)]:
        source, tree = places(project, top)
        discard(source, top, tree)
    return 0


def stop(number: int, _frame: object) -> None:
    """End through the clean-up of `add`; a second signal does not cut that short."""
    for name in STOPS:
        signal.signal(name, signal.SIG_IGN)
    sys.exit(128 + number)


def main() -> int:
    parser = argparse.ArgumentParser(description="A temporary checkout of a pull request's head or of a local branch.")
    verbs = parser.add_subparsers(dest="verb", required=True)
    one = verbs.add_parser("add")
    one.add_argument("change", help="a PR number, or <base>...<branch>")
    one.add_argument("--ref")
    two = verbs.add_parser("remove")
    what = two.add_mutually_exclusive_group(required=True)
    what.add_argument("path", nargs="?")
    what.add_argument("--all", action="store_true")
    for verb in (one, two):
        verb.add_argument("--root", default=os.getcwd())
    args = parser.parse_args()
    project = os.path.realpath(args.root)
    for name in STOPS:
        signal.signal(name, stop)
    try:
        return add(project, args.change, args.ref) if args.verb == "add" else remove(project, args.path)
    except (OSError, git_read.GitError, TreeError, quality_profile.ProfileError) as exc:
        print(f"pr-tree: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
