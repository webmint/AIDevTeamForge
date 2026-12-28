#!/usr/bin/env python3
"""Review record: proof that the code reviewer saw the final code of a task or a fix.

`/frg:implement` Phase 3.3 has the code reviewer end its review with `record`; a Warning fix that is confirmed by the
Phase 3.2 checks alone, without a new review, is followed by `repair`. The hook
`.claude/hooks/forge/task-review-guard.py` runs `check` before the task's complete commit, and
`check-task-evidence.py` asks every newly Complete task for its record.

The record is `specs/<feature>/reviews/task-<NNN>.md`, one block per review or repair:

  ## Review 1 (2026-11-30T12:00:00Z)          or  ## Repair 1 (...)
  **Verdict**: APPROVE | WARNINGS | BLOCK      (a repair block repeats the last review's verdict)
  **Base**: <the task's rollback commit, or the source checkpoint in wrapper mode>
  **Branch**: <the branch the code is on; wip-commits.py finds the feature's source commits by it>
  **Tree**: sha256:<hex>

The feature, the task number and the base come from `.claude/wip.md` (`Feature:`, `Task:`, `## Rollback Point` →
`Commit:`, `## Source Repo Checkpoint` → `Commit:`). The tree hash is SHA-256 over the sorted lines
`<path>\\t<blob hash or deleted>` of every path that differs from the base, tracked or untracked (`git diff
--name-only <base>` and `git ls-files --others --exclude-standard`), leaving out `specs/`, `.claude/wip.md` and the files the user had changed before the run (`## Changed Before the Run`,
unless the task modifies them; they are files of the workspace, so the source repository leaves none out). With
a source root other than `.` (`--source-root`, default `SOURCE_ROOT` of `.claude/project-config.json`), the hash is
computed in that repository against the source checkpoint.

A run of `/frg:fix` (the marker's `## Command`) has no feature: `record` and `repair` append the same blocks to the marker itself,
with `**Commit**: <HEAD of the repository of the product code>` in place of the tree: what changed after it can be named, and
documents may still change. `wip-commits.py squash --wip` reads them; `check` and `hash` are for tasks.

Usage:
  python3 scripts/forge/task-review.py record --verdict APPROVE|WARNINGS|BLOCK [--wip <path>] [--source-root <dir>]
  python3 scripts/forge/task-review.py repair [--wip <path>] [--source-root <dir>]
  python3 scripts/forge/task-review.py check [--wip <path>] [--source-root <dir>]
  python3 scripts/forge/task-review.py hash [--wip <path>] [--source-root <dir>]

Exit codes: 0 done (check: the last block's tree is the current tree and its verdict is not BLOCK); 1 check failed
(one line saying why); 2 bad input (no wip.md, no task in it, no base, git failed).
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import git_read  # noqa: E402  (sibling module; path set above)
import quality_profile  # noqa: E402

VERDICTS = ("APPROVE", "WARNINGS", "BLOCK")
EXCLUDED = ("specs/", ".claude/wip.md")


class ReviewError(Exception):
    """Bad input: the exit code is 2."""


def read_wip(path: str) -> dict:
    """Feature, task number and the two checkpoint commits from `.claude/wip.md`."""
    try:
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
    except OSError as exc:
        raise ReviewError(f"no work-in-progress file at {path}") from exc
    command = re.search(r"(?m)^## Command[ \t]*\n+\[?(\w+)", text)
    fix = command is not None and command.group(1) in ("fix", "refactor")
    feature = re.search(r"(?m)^Feature:\s*\[?([^\]\n]+?)\]?\s*$", text)
    task = re.search(r"(?m)^Task:\s*\[?(\d+)", text)
    if not fix and (not feature or not task):
        raise ReviewError(f"{path} names no Feature or Task")

    def commit(section: str) -> str:
        found = re.search(r"(?ms)^## " + section + r"\s*$.*?^Commit:\s*\[?([0-9a-fA-F]{7,40})", text)
        return found.group(1) if found else ""

    def section(name: str) -> str:
        found = re.search(r"(?ms)^## " + name + r"\s*$(.*?)(?=^## |\Z)", text)
        return found.group(1) if found else ""

    scope = section("Files Being Modified")
    before = [git_read.unquote(line[3:].split(" -> ")[-1]) for line in section("Changed Before the Run").splitlines()
              if re.match(r"^[ MADRCU?!]{2} \S", line)]
    return {"users": [path for path in before if path not in scope], "fix": fix,
            "feature": "" if fix else feature.group(1).strip().removeprefix("specs/").strip("/"), "task": "" if fix else task.group(1),
            "base": commit("Rollback Point"), "source_base": commit("Source Repo Checkpoint")}


def tree_hash(repo: str, base: str, users: list[str] = ()) -> str:
    """SHA-256 of the paths changed since `base` (tracked or untracked) with their blob hashes; specs/ and `users`, the
    files the user had changed before the run, left out."""
    changed = {*git_read.changed_paths(repo, base), *git_read.untracked(repo)}
    paths = sorted(p for p in changed if not p.startswith(EXCLUDED) and p not in users)
    files = [p for p in paths if os.path.isfile(os.path.join(repo, p))]
    blobs = git_read.blobs(repo, files)  # in one process: one per file takes longer than the commit guard waits
    for path in set(paths) - set(files):  # a submodule is a directory: its commit stands for it
        full = os.path.join(repo, path)
        head = git_read.try_text(full, "rev-parse", "HEAD") if os.path.isdir(full) else None
        blobs[path] = (head or "deleted").strip()
    lines = "\n".join(f"{path}\t{blobs[path]}" for path in paths)
    return "sha256:" + hashlib.sha256(lines.encode("utf-8", "surrogateescape")).hexdigest()


def context(args: argparse.Namespace) -> tuple[dict, str, str, str]:
    """(wip fields, the record path, the repository to hash, its base commit)."""
    wip = read_wip(args.wip)
    folder = os.path.dirname(os.path.abspath(args.wip))
    if os.path.basename(folder) == ".claude":  # the project, also when it is a folder of a larger repository
        top = os.path.dirname(folder)
    else:
        top = git_read.text(folder, "rev-parse", "--show-toplevel").strip()
    source = os.path.join(top, args.source_root) if args.source_root is not None else quality_profile.source_root(top)
    if os.path.normpath(source) != os.path.normpath(top):
        repo, base = source, wip["source_base"] or (wip["base"] if wip["fix"] else "")
    else:
        repo, base = top, wip["base"]
    if not base:
        raise ReviewError(f"{args.wip} has no checkpoint commit for {'the source repo' if repo != top else 'the task'}")
    record = os.path.abspath(args.wip) if wip["fix"] else os.path.join(top, "specs", wip["feature"], "reviews", f"task-{int(wip['task']):03d}.md")
    if repo != top:
        inside = os.path.relpath(os.path.realpath(repo), os.path.realpath(top)).replace(os.sep, "/") + "/"
        wip["users"] = [path[len(inside):] for path in wip["users"] if path.startswith(inside)]
    return wip, record, repo, base


def blocks(record: str) -> list[dict[str, str]]:
    """The record's blocks in order: kind (Review or Repair), verdict, tree, for a fix the commit."""
    try:
        with open(record, encoding="utf-8") as handle:
            text = handle.read()
    except OSError:
        return []
    out = []
    for part in re.split(r"(?m)^## (?=(?:Review|Repair) \d)", text)[1:]:
        part = re.split(r"(?m)^## ", part)[0]
        verdict = re.search(r"(?m)^\*\*Verdict\*\*:\s*(\S+)", part)
        tree = re.search(r"(?m)^\*\*Tree\*\*:\s*(sha256:[0-9a-f]{64})", part)
        commit = re.search(r"(?m)^\*\*Commit\*\*:\s*([0-9a-f]{7,64})", part)
        out.append({"kind": part.split()[0], "verdict": verdict.group(1) if verdict else "", "commit": commit.group(1) if commit else "",
                    "tree": tree.group(1) if tree else ""})
    return out


def append(record: str, kind: str, verdict: str, base: str, branch: str, seen: str) -> None:
    """`seen`: the line that says which code it was."""
    os.makedirs(os.path.dirname(record), exist_ok=True)
    number = sum(1 for b in blocks(record) if b["kind"] == kind) + 1
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    gap = "\n\n" if os.path.basename(record) == "wip.md" else ""  # the marker may end without a line end
    with open(record, "a", encoding="utf-8") as handle:
        handle.write(f"{gap}## {kind} {number} ({stamp})\n**Verdict**: {verdict}\n**Base**: {base}\n**Branch**: {branch}\n{seen}\n\n")


def check(record: str, current: str) -> str:
    """Empty when the record covers the current tree with a verdict other than BLOCK; else the reason."""
    found = blocks(record)
    if not any(b["kind"] == "Review" for b in found):
        return f"no code review recorded for this task ({os.path.relpath(record)}): run the code reviewer (Phase 3.3)"
    last = found[-1]
    if last["verdict"] == "BLOCK":
        return "the last review is BLOCK: fix the Critical findings and review again (Phase 3.3)"
    if last["tree"] != current:
        return ("the code changed after its last review: review it again, or run `task-review.py repair` after a "
                "Warning fix confirmed by the Phase 3.2 checks")
    return ""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("verb", choices=("record", "repair", "check", "hash"))
    parser.add_argument("--verdict", choices=VERDICTS)
    parser.add_argument("--wip", default=os.path.join(quality_profile.REPO, ".claude", "wip.md"),
                        help="default: the marker of the project this script is in")
    parser.add_argument("--source-root", default=None, help="the source root (default: SOURCE_ROOT of .claude/project-config.json)")
    args = parser.parse_args(argv)
    try:
        if args.verb == "record" and not args.verdict:
            raise ReviewError("record needs --verdict")
        wip, record, repo, base = context(args)
        if wip["fix"] and args.verb in ("check", "hash"):
            raise ReviewError(f"{args.verb} is for a task; the review of a fix is checked by `wip-commits.py squash --wip`")
        current = git_read.commit(repo, "HEAD") if wip["fix"] else tree_hash(repo, base, wip["users"])
        seen = f"**{'Commit' if wip['fix'] else 'Tree'}**: {current}"
        branch = git_read.text(repo, "branch", "--show-current").strip() or "(none)"
        if args.verb == "hash":
            print(current)
        elif args.verb == "record":
            append(record, "Review", args.verdict, base, branch, seen)
            print(f"task-review: recorded {args.verdict} for {current} in {os.path.relpath(record)}")
        elif args.verb == "repair":
            reviews = [b for b in blocks(record) if b["kind"] == "Review"]
            if not reviews:
                raise ReviewError(f"no review to repair in {record}")
            append(record, "Repair", reviews[-1]["verdict"], base, branch, seen)
            print(f"task-review: recorded a repair for {current} in {os.path.relpath(record)}")
        else:
            reason = check(record, current)
            print(f"task-review: {reason or 'the last review covers the current code'}")
            return 1 if reason else 0
        return 0
    except (ReviewError, git_read.GitError, quality_profile.ProfileError) as exc:
        print(f"task-review: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
