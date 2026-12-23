#!/usr/bin/env python3
"""The one way the scripts here read git; a library, not run directly.

A script that calls git itself has to repeat every rule below, and a missed one makes a check pass on nothing:
  - The developer's own git settings never change what a script reads. `diff.noprefix`, `diff.mnemonicPrefix`, an
    external diff tool, a text conversion, `diff.relative` and `log.showSignature` are
    all overridden; so is `submodule.recurse`, with which a reset would throw away work inside a submodule.
  - Output is decoded as UTF-8 with undecodable bytes replaced, whatever the locale: a changed file in another encoding
    is read, not a crash.
  - Paths come from `-z` listings or go through `unquote`, so a space, a quote or a non-ASCII letter in a name reads as itself.
  - Paths are relative to the directory given as `repo`, also when it is a subdirectory of the repository, so
    `os.path.join(repo, path)` is the file and `<rev>:./<path>` its older content.
  - A git call that fails raises GitError with git's reason; nothing counts as empty because git failed. `try_text` is
    for a question whose answer may be "no" (does this revision exist, does it hold this file).
"""
from __future__ import annotations

import os
import re
import stat
import subprocess
from typing import Dict, Iterator, List, NamedTuple, Optional, Sequence, Set

TIMEOUT = 120  # seconds, for one git call
_CONFIG = ("-c", "core.quotepath=off", "-c", "log.showSignature=false", "-c", "submodule.recurse=false")
_NAMES = ("-z", "--name-only", "--no-renames", "--relative")
_DIFF = ("--no-color", "--no-ext-diff", "--no-textconv", "--no-renames", "--relative", "--unified=0",
         "--src-prefix=a/", "--dst-prefix=b/")
_HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@ ?(.*)$")
# The C-style escapes git uses in a quoted path (`"b/a\"b.ts"`).
_ESCAPES = {"a": 7, "b": 8, "t": 9, "n": 10, "v": 11, "f": 12, "r": 13, '"': 34, "\\": 92}


class GitError(Exception):
    """git could not be run, timed out, or failed. `said`: every line it printed when it failed, a hook's included."""

    said: Sequence[str] = ()


class DiffLine(NamedTuple):
    """One event of a diff, in diff order."""
    kind: str  # "file" (once per file), "@" (a hunk), "+" (an added line) or "-" (a removed line)
    old: Optional[str]  # the path before the change; None for an added file
    new: Optional[str]  # the path after the change; None for a deleted file
    number: int  # the line's number in the new file ("+" only, else 0)
    text: str  # the line without its sign; for "@", the enclosing definition git names in the hunk header


class Added(NamedTuple):
    lines: Dict[str, Dict[int, str]]  # each changed file that still exists -> its added lines by number
    files: Set[str]  # the files that are new, untracked ones included


def run(repo: str, *args: str, data: Optional[bytes] = None, env: Optional[Dict[str, str]] = None,
        timeout: Optional[int] = TIMEOUT) -> bytes:
    """The stdout of one git command run in `repo` (`timeout=None`: a command that runs the project's own hooks)."""
    try:
        done = subprocess.run(["git", "-C", repo, *_CONFIG, *args], input=data, capture_output=True, timeout=timeout,
                              check=False, env=env)
    except subprocess.TimeoutExpired as exc:
        raise GitError(f"git {args[0]}: no answer in {timeout} s in {repo}") from exc
    except (OSError, ValueError) as exc:
        raise GitError(f"git {args[0]}: {exc}") from exc
    if done.returncode != 0:
        said = done.stderr.decode("utf-8", "replace").strip().splitlines()
        reason = next((line for line in said if line.startswith(("fatal:", "error:"))), said[0] if said else f"exit {done.returncode}")
        error = GitError(f"git {' '.join(args)} failed in {repo}: {reason}")
        error.said = [*done.stdout.decode("utf-8", "replace").strip().splitlines(), *said]
        raise error
    return done.stdout


def text(repo: str, *args: str) -> str:
    """The same, decoded."""
    return run(repo, *args).decode("utf-8", "replace")


def try_text(repo: str, *args: str) -> Optional[str]:
    """The same, None when git fails."""
    try:
        return text(repo, *args)
    except GitError:
        return None


def commit(repo: str, ref: str) -> str:
    """The commit a ref of the quality profile names; one that names none is an error that says what to do."""
    found = try_text(repo, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}")
    if found is None:
        raise GitError(f"{ref} does not resolve in {repo}: fetch it, or correct the ref (the default comes from the quality "
                       "profile: integrationRef, for the source repository of a wrapper project sourceIntegrationRef)")
    return found.strip()


def merge_base(repo: str, ref: str, head: str = "HEAD") -> str:
    """The commit where `head` left `ref`; no shared history is an error that says what to do."""
    commit(repo, ref)
    commit(repo, head)
    found = try_text(repo, "merge-base", ref, head)
    if found is None:
        raise GitError(f"{head} and {ref} share no history in {repo}: compare with the branch this one started from, or, in a "
                       "shallow clone, fetch the full history")
    return found.strip()


def blame(repo: str, *args: str) -> Optional[str]:
    """`git blame`, None when it fails. A failure is retried without the developer's global settings:
    `blame.ignoreRevsFile` often names a file this project does not have, and no option makes git drop it
    (needs git 2.32; an older one ignores these two variables)."""
    first = try_text(repo, "blame", *args)
    if first is not None:
        return first
    try:
        bare = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull)
        return run(repo, "blame", *args, env=bare).decode("utf-8", "replace")
    except GitError:
        return None


def paths(repo: str, command: str, *args: str) -> List[str]:
    """The paths a listing command prints (`ls-files`, `ls-tree --name-only`, ...)."""
    return [os.fsdecode(name) for name in run(repo, command, "-z", *args).split(b"\0") if name]


def changed_paths(repo: str, *args: str) -> List[str]:
    """The paths `git diff <args>` changes (revisions, `--diff-filter`, `-- <pathspec>`)."""
    return [os.fsdecode(name) for name in run(repo, "diff", *_NAMES, *args).split(b"\0") if name]


def untracked(repo: str, *pathspecs: str) -> List[str]:
    """The untracked files that .gitignore does not cover."""
    return paths(repo, "ls-files", "--others", "--exclude-standard", "--", *pathspecs)


def blobs(repo: str, files: Sequence[str]) -> Dict[str, str]:
    """The blob id of each file (paths relative to `repo`), computed in one git process."""
    # --stdin-paths reads the names from the top folder, and unquotes one that starts with a quote.
    prefix = text(repo, "rev-parse", "--show-prefix").strip()
    listed = [name for name in files if "\n" not in name and not name.startswith('"')]
    out = run(repo, "hash-object", "--stdin-paths", data=os.fsencode("".join(f"{prefix}{name}\n" for name in listed)))
    found = dict(zip(listed, out.decode().split()))
    for name in set(files) - set(listed):
        found[name] = text(repo, "hash-object", "--", name).strip()
    return found


def unquote(name: str) -> str:
    """A path as a diff header prints it: without the tab git adds after a name with a space, and unquoted when git
    quoted it (C-style escapes, octal bytes decoded as UTF-8)."""
    name = name.rstrip("\t")
    if not (len(name) >= 2 and name.startswith('"') and name.endswith('"')):
        return name
    raw, body, i = bytearray(), name[1:-1], 0
    while i < len(body):
        char = body[i]
        if char == "\\" and i + 1 < len(body):
            nxt = body[i + 1]
            if re.match(r"[0-7]{3}", body[i + 1:i + 4]):
                raw.append(int(body[i + 1:i + 4], 8))
                i += 4
                continue
            raw.extend(bytes([_ESCAPES[nxt]]) if nxt in _ESCAPES else nxt.encode("utf-8"))
            i += 2
            continue
        raw.extend(char.encode("utf-8"))
        i += 1
    return raw.decode("utf-8", "replace")


def _side(header: str, prefix: str) -> Optional[str]:
    """The path of a `--- ` or `+++ ` header line; None for /dev/null."""
    name = unquote(header[4:])
    return name[len(prefix):] if name.startswith(prefix) else None


def diff(repo: str, base: str, head: Optional[str] = None, pathspecs: Sequence[str] = ()) -> Iterator[DiffLine]:
    """The change from `base` to `head` (default: the working tree, without untracked files), line by line."""
    out = text(repo, "diff", *_DIFF, *([base, head] if head else [base]), "--", *pathspecs)
    old: Optional[str] = None
    new: Optional[str] = None
    number = 0
    in_header = False  # between `diff --git` and the first hunk: only there are `--- ` and `+++ ` file headers
    for raw in out.split("\n"):
        if raw.startswith("diff --git "):
            old, new, in_header = None, None, True
        elif in_header and raw.startswith("--- "):
            old = _side(raw, "a/")
        elif in_header and raw.startswith("+++ "):
            new = _side(raw, "b/")
            yield DiffLine("file", old, new, 0, "")
        elif raw.startswith("@@"):
            in_header = False
            found = _HUNK.match(raw)
            number = int(found.group(1)) if found else 0
            yield DiffLine("@", old, new, 0, found.group(2) if found else "")
        elif not in_header and raw.startswith("+"):
            yield DiffLine("+", old, new, number, raw[1:].rstrip("\r"))
            number += 1
        elif not in_header and raw.startswith("-"):
            yield DiffLine("-", old, new, 0, raw[1:].rstrip("\r"))


def file_lines(full: str) -> Optional[List[str]]:
    """The lines of a file as git counts them; None when it is not a readable regular file
    (a symlink, a submodule) or it is binary."""
    try:
        if not stat.S_ISREG(os.lstat(full).st_mode):
            return None
        with open(full, "rb") as handle:
            content = handle.read()
    except OSError:
        return None
    if b"\0" in content[:8000]:  # git's own test
        return None
    lines = content.decode("utf-8", "replace").split("\n")
    if lines[-1] == "":
        lines.pop()
    return [line.rstrip("\r") for line in lines]


def added(repo: str, base: str, head: Optional[str] = None, pathspecs: Sequence[str] = ()) -> Added:
    """What `head` adds to `base`; without `head`, the working tree with every line of its untracked files."""
    result = Added({}, set())
    for line in diff(repo, base, head, pathspecs):
        if line.new is None:
            continue
        if line.kind == "file":
            result.lines.setdefault(line.new, {})
        elif line.kind == "+":
            result.lines.setdefault(line.new, {})[line.number] = line.text
    revisions = [base, head] if head else [base]
    # Not from the diff text: a new empty file has no `+++ ` header there.
    result.files.update(changed_paths(repo, "--diff-filter=A", *revisions, "--", *pathspecs))
    for path in result.files:
        result.lines.setdefault(path, {})
    if head is None:
        for path in untracked(repo, *pathspecs):
            full = os.path.join(repo, path)
            if os.path.isfile(full) and not os.path.islink(full):
                result.lines[path] = dict(enumerate(file_lines(full) or [], 1))
                result.files.add(path)
    return result
