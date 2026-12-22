#!/usr/bin/env python3
"""A temporary checkout of a pull request's head, for `/frg:review-pr`: reviewers search it and read parts of files there,
instead of whole files from `git show`, and the project's checks can run in it.

Usage:
  python3 scripts/forge/pr-tree.py add <N> [--ref <ref>] [--root <dir>]
      Checks the PR head out (`--ref`, default `refs/forge/review-pr/<N>`, already fetched) and prints two lines:
      `tree: <dir>`, the PR's version of the source, and `root: <dir>`, what `remove` takes.
  python3 scripts/forge/pr-tree.py remove <root dir> [--root <dir>]
      Removes it with its git metadata.

The checkout is a detached linked worktree in the system's temporary directory. The project's working tree, index and
branches are not touched. It is never inside the project: Claude Code takes every `CLAUDE.md` on the way to a file it
reads below its own directory as instructions, and those of a pull request are written by its author.

**The local harness wins.** In a standalone project (`SOURCE_ROOT` is `.`) the PR head has a harness of its own. The
checkout gets the local one in its place: `CLAUDE.md`, `constitution.md`, `.mcp.json`, `scripts/forge/` and the parts of
`.claude/` listed in `HARNESS_PARTS`; the PR's version of them is removed. What the PR changes there is still reviewed: the diff comes from
git, not from the checkout. In a wrapper project the checkout is of the source repository, left as the PR has it, with the
local harness beside it as in the project, so the scripts run there too.

Safety of an unknown author's files: no git hook runs, no LFS file is downloaded, and a symbolic link is written as a
plain file with its target's name, so reading it never leaves the checkout.

`add` also removes checkouts older than a day that a stopped review left. Exit 0, or 2 on a usage or git error.
Python 3.9+, standard library only.
"""
from __future__ import annotations

import argparse
import os
import shutil
import sys
import tempfile
import time
from typing import Optional, Tuple

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import git_read  # noqa: E402
import quality_profile  # noqa: E402

PREFIX = "forge-pr-"
STALE_SECONDS = 24 * 3600
HARNESS = ("CLAUDE.md", "constitution.md", ".mcp.json", "scripts/forge")
HARNESS_DIR = ".claude"
HARNESS_PARTS = ("agents", "commands", "checklists", "hooks", "memory", "storage-rules.md", "project-config.json",
                 quality_profile.BINDING_NAME, "model-prices.json", "settings.json", "template-version")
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


def overlay(project: str, top: str) -> None:
    """Put the local harness into `top` in place of any that is there."""
    drop(os.path.join(top, HARNESS_DIR))
    for name in HARNESS:
        drop(os.path.join(top, *name.split("/")))
    for name in HARNESS + tuple(f"{HARNESS_DIR}/{part}" for part in HARNESS_PARTS):
        parts = name.split("/")
        copy(os.path.join(project, *parts), os.path.join(top, *parts))


def places(project: str, top: str) -> Tuple[str, str]:
    """(the source repository, the checkout's directory in `top`)."""
    source = quality_profile.source_root(project)
    inner = os.path.relpath(source, project)
    if inner.startswith(os.pardir):
        raise TreeError(f"SOURCE_ROOT is outside the project: {source}")
    return source, os.path.normpath(os.path.join(top, inner))


def discard(project: str, top: str) -> None:
    source, tree = places(project, top)
    git_read.try_text(source, "worktree", "remove", "--force", tree)
    if os.path.isdir(top):
        shutil.rmtree(top)
    git_read.run(source, "worktree", "prune")


def sweep(project: str) -> None:
    """Remove this project's old checkouts; another project's are left to it."""
    source, _ = places(project, temporary())
    for line in (git_read.try_text(source, "worktree", "list", "--porcelain") or "").splitlines():
        path = line[len("worktree "):] if line.startswith("worktree ") else ""
        inside = os.path.relpath(os.path.realpath(path), temporary()) if path else os.pardir
        name = inside.split(os.sep)[0]
        top = os.path.join(temporary(), name)
        if name.startswith(PREFIX) and os.path.isdir(top) and time.time() - os.path.getmtime(top) > STALE_SECONDS:
            discard(project, top)


def add(project: str, number: str, ref: Optional[str]) -> int:
    if not number.isdigit():
        raise TreeError(f"not a PR number: {number}")
    if os.path.commonpath([temporary(), project]) == project:
        raise TreeError(f"the temporary directory {temporary()} is inside the project; set TMPDIR to one outside it")
    sweep(project)
    top = os.path.realpath(tempfile.mkdtemp(prefix=f"{PREFIX}{number}-"))
    try:
        source, tree = places(project, top)
        commit = git_read.text(source, "rev-parse", "--verify", f"{ref or f'refs/forge/review-pr/{number}'}^{{commit}}").strip()
        env = {**os.environ, "GIT_LFS_SKIP_SMUDGE": "1"}
        git_read.run(source, *_NO_HOOKS, "worktree", "add", "--detach", tree, commit, env=env)
        overlay(project, top)
    except (OSError, git_read.GitError, TreeError, quality_profile.ProfileError):
        shutil.rmtree(top, ignore_errors=True)
        git_read.try_text(quality_profile.source_root(project), "worktree", "prune")
        raise
    print(f"tree: {tree}\nroot: {top}")
    return 0


def remove(project: str, top: str) -> int:
    full = os.path.realpath(top)
    if os.path.dirname(full) != temporary() or not os.path.basename(full).startswith(PREFIX):
        raise TreeError(f"not a checkout of this script: {top}")
    discard(project, full)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="A temporary checkout of a pull request's head.")
    verbs = parser.add_subparsers(dest="verb", required=True)
    one = verbs.add_parser("add")
    one.add_argument("number")
    one.add_argument("--ref")
    two = verbs.add_parser("remove")
    two.add_argument("path")
    for verb in (one, two):
        verb.add_argument("--root", default=os.getcwd())
    args = parser.parse_args()
    project = os.path.realpath(args.root)
    try:
        return add(project, args.number, args.ref) if args.verb == "add" else remove(project, args.path)
    except (OSError, git_read.GitError, TreeError, quality_profile.ProfileError) as exc:
        print(f"pr-tree: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
