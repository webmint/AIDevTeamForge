#!/usr/bin/env python3
"""What changed in the code since a report was written.

`/frg:review` and `/frg:verify` write into their reports which code they saw (`mark`). A later run asks `since` and
looks only at what changed.

Usage:
  python3 scripts/forge/code-state.py mark [--base <ref>]
      Prints `commit <hash>, base <hash>, code <hash>[, uncommitted changes in <files>]` for the repository that holds the
      product code (in a wrapper project the source repository). `--base`: the commit the feature is compared with (default: the merge
      base with the binding's ref or the default branch); `none` when there is none. `uncommitted changes`: these files
      differ from the commit, untracked ones included, so a later `since` cannot tell what changed; it names them.
  python3 scripts/forge/code-state.py since <report> [--base <ref>]
      Reads the first `**Reviewed**:` or `**Verified**:` line of the report. Prints one of:
        `same: ...`                          the code is byte for byte what the report saw, and with `--base` it is compared
                                             with the same commit as then;
        `changed since <commit>: <n> files`  then one path per line, relative to the repository of the product code, without
                                             Forge's own folders; `git diff <commit>` there is the change. After a rebase
                                             <commit> is the one that holds the same changes as the reviewed one;
        `full: <reason>`                     nothing can be said for certain: look at everything (an older report without the
                                             line, uncommitted changes when it was written, a commit that is gone, a rebase
                                             that changed the reviewed changes, a state that cannot be read, a change
                                             outside the listed files, unchanged code with another `--base` commit).
  python3 scripts/forge/code-state.py snapshot
      The product code as it stands, for a comparison later: `<commit>`, a tab, and as JSON each file that differs from it,
      with its blob. `gate.sh` writes it beside each run. Product code is what `since` lists, without documents (`docs/`,
      `*.md`), Forge's scripts and the ratchets' baseline.

The code hash covers every file of the workspace and, in a wrapper project, of the source repository: path, mode and
content, committed or not, untracked files included, whoever changed them. It leaves out what Forge itself writes between two
runs: `specs/`, `bugs/`, `.claude/memory/` and the session files in `.claude/`; and an untracked repository inside (a
worktree, the source repository of a wrapper project, which is judged by its own state).
The state cannot be read (`unknown`) when git is told to ignore changes of a file (`assume-unchanged`, `skip-worktree`) or
a submodule has changes.

Exit codes: 0 done; 1 `mark`, `snapshot`: unknown; 2 bad input or git failed.
Python 3.9+, standard library only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import stat
import sys
from typing import Dict, List, Optional, Sequence, Tuple

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import git_read  # noqa: E402  (sibling module; path set above)
import quality_profile  # noqa: E402

RECORDS = ("specs/", "bugs/", ".claude/memory/", ".claude/session-state.md", ".claude/wip.md", ".claude/delivery-status.md")
# As `/frg:review` PHASE 1 step 6 leaves them out of a standalone project's changed files.
NOT_CODE = ("specs", "bugs", "research", "audits", "decompositions", ".claude", "CLAUDE.md", "constitution.md")
LINE = re.compile(r"(?m)^\*\*(?:Reviewed|Verified)\*\*:.*?commit ([0-9a-f]{7,64}), base ([0-9a-f]{7,64}|none), code ([0-9a-f]{16})\b(?:, uncommitted changes in (.+))?")
MAX_COMMITS = 200
SHOWN = 3  # names of uncommitted files in the line
MAX_DIRTY = 1000  # files that differ from the commit; more are build output that nobody ignores


class Unknown(Exception):
    """The state cannot be told for certain; the text says why."""


# --- hashes ----------------------------------------------------------------------------------------------------------

def entries(top: str) -> Tuple[Dict[str, str], Dict[str, str]]:
    """path -> `<mode> <blob>` of every file of the repository: in HEAD, and as it is on disk now."""
    for line in git_read.run(top, "ls-files", "-v", "-z").split(b"\0"):
        if line[:1] == b"S" or line[:1].islower():
            raise Unknown(f"git is told to ignore changes of {os.fsdecode(line[2:])}")
    head = {}
    for entry in git_read.run(top, "ls-tree", "-r", "-z", "--full-tree", "HEAD").split(b"\0"):
        if entry:
            meta, _, name = entry.partition(b"\t")
            mode, _, blob = meta.decode().split()
            head[os.fsdecode(name)] = f"{mode} {blob}"
    found, files = dict(head), []
    # --ignore-submodules=none: neither .gitmodules nor the user's git config hides a change of a submodule.
    out = git_read.run(top, "status", "--porcelain=v1", "-z", "--untracked-files=all", "--no-renames", "--ignore-submodules=none")
    for entry in out.split(b"\0"):
        name = os.fsdecode(entry[3:])
        full = os.path.join(top, name)
        if not entry or (entry[:2] == b"??" and name.endswith("/")):  # a repository of its own
            continue
        if os.path.islink(full):
            blob = git_read.run(top, "hash-object", "--stdin", data=os.fsencode(os.readlink(full))).decode().strip()
            found[name] = f"120000 {blob}"
        elif os.path.isfile(full):
            files.append(name)
        elif os.path.exists(full):
            raise Unknown(f"the submodule {name} has changes")
        else:
            found.pop(name, None)
    for name, blob in git_read.blobs(top, files).items():
        mode = "100755" if os.stat(os.path.join(top, name)).st_mode & stat.S_IXUSR else "100644"
        found[name] = f"{mode} {blob}"
    return head, found


def repositories(project: str) -> List[Tuple[str, Tuple[str, ...]]]:
    """(top folder, the prefixes that are Forge's records there) of the workspace and, in a wrapper project, the source."""
    top = git_read.text(project, "rev-parse", "--show-toplevel").strip()
    prefix = git_read.text(project, "rev-parse", "--show-prefix").strip()
    found = [(top, tuple(prefix + name for name in RECORDS))]
    source = git_read.text(quality_profile.source_root(project), "rev-parse", "--show-toplevel").strip()
    return found if source == top else [*found, (source, ())]


def state(project: str) -> Tuple[str, List[str]]:
    """The hash of the code (everything but Forge's records), and the files that differ from the commits."""
    digest, dirty = hashlib.sha256(), []
    for top, records in repositories(project):
        head, now = ({name: value for name, value in files.items() if not (records and name.startswith(records))} for files in entries(top))
        dirty += sorted(name for name in {*head, *now} if head.get(name) != now.get(name))
        for name, value in sorted(now.items()):
            digest.update(f"{value} {name}\n".encode("utf-8", "surrogateescape"))
        digest.update(b"--\n")
    return digest.hexdigest()[:16], dirty


# --- a report's code and the code now --------------------------------------------------------------------------------

def base_commit(project: str, repo: str, ref: Optional[str]) -> Optional[str]:
    """The commit the feature starts from; None when no ref is given and none resolves."""
    if ref is None:
        profile_path = os.path.join(project, ".claude", quality_profile.BINDING_NAME)
        profile = quality_profile.load(profile_path) if os.path.isfile(profile_path) else {}
        for name in (quality_profile.source_ref(profile, project), quality_profile.default_ref({}, project)):
            if name and git_read.try_text(repo, "rev-parse", "--verify", "--quiet", f"{name}^{{commit}}") is not None:
                ref = name
                break
        else:
            return None
    return git_read.merge_base(repo, ref)


def code_paths(project: str, repo: str) -> List[str]:
    """The pathspecs of the product code, as `/frg:review` takes them."""
    return [".", *(f":(exclude){name}" for name in NOT_CODE)] if os.path.samefile(repo, project) else ["."]


def patch(repo: str, old: str, new: str, paths: Sequence[str]) -> str:
    """The change between two commits without the line numbers and blob names, which a rebase moves."""
    out = git_read.text(repo, "diff", "--no-color", "--no-ext-diff", "--no-textconv", "--no-renames", "--binary", old, new, "--", *paths)
    return "\n".join("@@" if line.startswith("@@ ") else line for line in out.split("\n") if not line.startswith("index "))


def rebased(repo: str, old: str, old_base: str, base: str, paths: Sequence[str]) -> Optional[str]:
    """The newest commit since `base` that holds the same changes as `old` held since `old_base`."""
    wanted = patch(repo, old_base, old, paths)
    if not wanted:
        return None
    for commit in git_read.text(repo, "rev-list", f"--max-count={MAX_COMMITS}", f"{base}..HEAD").split():
        if patch(repo, base, commit, paths) == wanted:
            return commit
    return None


def since(project: str, report: str, ref: Optional[str]) -> List[str]:
    with open(report, encoding="utf-8") as handle:
        found = LINE.search(handle.read())
    if not found:
        return ["full: the report does not say which code it saw"]
    commit, old_base, code, dirty = found.groups()
    try:
        unchanged = state(project)[0] == code
    except Unknown as exc:
        return [f"full: {exc}"]
    if unchanged:
        # Without --base the default ref may not be the one `mark` was given, so the bases are not compared.
        if ref is not None:
            repo = quality_profile.source_root(project)
            before = git_read.try_text(repo, "rev-parse", "--verify", "--quiet", f"{old_base}^{{commit}}")
            if before is None or before.strip() != base_commit(project, repo, ref):
                return ["full: the code is what the report saw, but it is compared with another base now"]
        return [f"same: the code is what the report saw ({commit})"]
    if dirty:
        return [f"full: the report saw uncommitted changes in {dirty} on top of {commit}"]
    repo = quality_profile.source_root(project)
    known = [git_read.try_text(repo, "rev-parse", "--verify", "--quiet", f"{name}^{{commit}}") for name in (commit, old_base)]
    if known[0] is None:
        return [f"full: the commit {commit} is not in this repository"]
    start, note, paths = known[0].strip(), "", code_paths(project, repo)
    if git_read.try_text(repo, "merge-base", "--is-ancestor", start, "HEAD") is None:
        base = base_commit(project, repo, ref)
        same = rebased(repo, start, known[1].strip(), base, paths) if known[1] and base else None
        if same is None:
            return [f"full: {commit} is no longer in the history of this branch, and no commit holds the same changes"]
        start, note = same, f" (after a rebase; it holds the same changes as {commit})"
    names = sorted({*git_read.changed_paths(repo, start, "--", *paths), *(name for name in git_read.untracked(repo, *paths) if not name.endswith("/"))})
    if not names:
        return [f"full: the code changed since {start[:12]}, but in none of the files compared"]
    return [f"changed since {start[:12]}: {len(names)} files{note}", *names]


# --- product code alone: what a check run and a review saw ----------------------------------------------------------

def product_paths(project: str, repo: str) -> List[str]:
    """The pathspecs of the product code without documents, Forge's scripts and the ratchets' baseline."""
    profile_path = os.path.join(project, ".claude", quality_profile.BINDING_NAME)
    baseline = (quality_profile.load(profile_path) if os.path.isfile(profile_path) else {}).get("baselineFile")
    out = ["*.md", *(["docs", "scripts/forge"] if os.path.samefile(repo, project) else []), *([baseline] if baseline else [])]
    return [*code_paths(project, repo), *(f":(exclude){name}" for name in out)]


def contents(repo: str, names: Sequence[str]) -> Dict[str, str]:
    """name -> its blob as it is on disk now, "" when there is no such file."""
    full = {name: os.path.join(repo, name) for name in names}
    found = {name: "" for name in names}
    found.update(git_read.blobs(repo, [name for name in names if os.path.isfile(full[name]) and not os.path.islink(full[name])]))
    for name in names:
        if os.path.islink(full[name]):
            found[name] = hashlib.sha1(os.fsencode(os.readlink(full[name]))).hexdigest()
    return found


def snapshot(project: str) -> str:
    repo = quality_profile.source_root(project)
    paths = product_paths(project, repo)
    names = {*git_read.changed_paths(repo, "HEAD", "--", *paths), *git_read.untracked(repo, *paths)}
    names = sorted(name for name in names if not name.endswith("/"))
    if len(names) > MAX_DIRTY:
        raise Unknown(f"{len(names)} files differ from the commit")
    return f"{git_read.text(repo, 'rev-parse', 'HEAD').strip()}\t{json.dumps(contents(repo, names))}"


def changed_since_snapshot(project: str, commit: str, dirty: str) -> Optional[List[str]]:
    """The product files that git tracks and that differ from a snapshot; None when it cannot be compared."""
    repo = quality_profile.source_root(project)
    if git_read.try_text(repo, "rev-parse", "--verify", "--quiet", f"{commit}^{{commit}}") is None:
        return None
    then = json.loads(dirty)
    differ = set(git_read.changed_paths(repo, commit, "--", *product_paths(project, repo)))
    known = {name for name in git_read.paths(repo, "ls-files") if name in then} | (differ & set(then))
    now = contents(repo, sorted(known))
    return sorted((differ - known) | {name for name in known if now[name] != then[name]})


def uncommitted(project: str) -> List[str]:
    """The product files that differ from HEAD, new ones included; not what .gitignore covers."""
    repo = quality_profile.source_root(project)
    paths = product_paths(project, repo)
    names = {*git_read.changed_paths(repo, "--ignore-submodules=dirty", "HEAD", "--", *paths), *git_read.untracked(repo, *paths)}
    return sorted(name for name in names if not name.endswith("/"))


def changed_after_review(project: str, report: str, start: Optional[str]) -> Tuple[str, List[str]]:
    """(why it cannot be told, the product files whose change is another one in HEAD than the report saw). `start`: the commit
    the work starts from now. What a rebase or a merge brings in is no change of the work."""
    with open(report, encoding="utf-8") as handle:
        found = LINE.search(handle.read())
    if not found:
        return "it does not say which code it saw", []
    repo, paths = quality_profile.source_root(project), product_paths(project, quality_profile.source_root(project))
    seen, base = (git_read.try_text(repo, "rev-parse", "--verify", "--quiet", f"{name}^{{commit}}") for name in found.groups()[:2])
    if seen is None:
        return f"the commit it saw, {found.group(1)}, is not in this repository", []
    differ, seen = git_read.changed_paths(repo, seen.strip(), "HEAD", "--", *paths), seen.strip()
    try:
        left = base_commit(project, repo, None)  # behind what was merged in since
    except git_read.GitError:
        left = None
    # The default branch may hold the work itself (made on it, or merged into it): then it says nothing about what is foreign.
    if left and (left == git_read.commit(repo, "HEAD") or git_read.try_text(repo, "merge-base", "--is-ancestor", seen, left) is not None):
        left = None
    if left and (not start or git_read.try_text(repo, "merge-base", "--is-ancestor", start, left) is not None):
        start = left
    if not differ or not base or not start:
        return "", differ
    base = base.strip()
    work = {*git_read.changed_paths(repo, base, seen, "--", *paths), *git_read.changed_paths(repo, start, "HEAD", "--", *paths)}
    return "", [name for name in differ if name in work
                and patch(repo, base, seen, [f":(literal){name}"]) != patch(repo, start, "HEAD", [f":(literal){name}"])]


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("--project", default=quality_profile.REPO, help="default: the project this script is in")
    verbs = parser.add_subparsers(dest="verb", required=True)
    verbs.add_parser("mark").add_argument("--base")
    verbs.add_parser("snapshot")
    changed = verbs.add_parser("since")
    changed.add_argument("report")
    changed.add_argument("--base")
    args = parser.parse_args(argv)
    project = os.path.abspath(args.project)
    try:
        if args.verb == "mark":
            repo = quality_profile.source_root(project)
            base = base_commit(project, repo, args.base)
            head = git_read.text(repo, "rev-parse", "HEAD").strip()
            code, dirty = state(project)
            shown = [" ".join(name.split()) for name in dirty[:SHOWN]] + ([f"and {len(dirty) - SHOWN} more"] if len(dirty) > SHOWN else [])
            print(f"commit {head[:12]}, base {base[:12] if base else 'none'}, code {code}{', uncommitted changes in ' + '; '.join(shown) if dirty else ''}")
        elif args.verb == "snapshot":
            print(snapshot(project))
        else:
            print("\n".join(since(project, args.report, args.base)))
        return 0
    except Unknown as exc:
        print(f"unknown: {exc}")
        return 1
    except (git_read.GitError, quality_profile.ProfileError, OSError, ValueError) as exc:
        print(f"code-state: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
