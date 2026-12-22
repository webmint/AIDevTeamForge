#!/usr/bin/env python3
"""List the comments and documents whose claims a change may have made false (`/frg:review` and `/frg:review-pr`).

A comment that names other code (its readers, callers, targets, the rule it follows) goes stale when another task of
the same change edits that code afterwards. The per-task review sees only its own task, so nothing re-reads the comment. This
script lists the blocks to re-read; a reviewer judges each one against the final code. It judges nothing itself.

Which definitions changed: the names on the code lines the change adds or removes (against the base) after
`CREATE [OR REPLACE] FUNCTION|PROCEDURE|VIEW|MATERIALIZED VIEW|TABLE|TRIGGER|TYPE`, `function`, `class`, `interface`,
`type`, `enum`, `const`, `let` or `def`, and the definition git names in a changed hunk's header (an edit inside a
body); a name counts when it looks like an identifier (an underscore inside it or a
lower-case letter followed by a capital) and has at least 5 characters. A schema prefix is dropped
(`private.foo` -> `foo`).

Which blocks are listed: in each file the change touched (outside `specs/` and `.claude/`), every comment block
(`comment_lint.comment_blocks`, SQL `COMMENT ON ... IS '...'` strings included) and every paragraph of a Markdown file
that names a changed definition of ANOTHER file. A block that names only its own file's definitions is left to the
per-task review. Documents the change did not touch are not listed. A text kept in several files (a schema file and
the migration that applies it) is listed once, outside a migrations directory when possible, naming the other places.

Usage:
  python3 scripts/forge/comment-claims.py [--base <rev>] [--head <rev>] [--profile <path>]

The base defaults to the merge base of HEAD with `integrationRef` (`.claude/quality-profile.json`); git runs in the
source root, as in comment_lint.py. The change is the working tree against the base, untracked files included; with
`--head` (`/frg:review-pr`, whose working tree is not the pull request) it is `<base>..<head>`, files read at the head.

Output: per block `<path>:<line>: names <name> (<file>), ...`, then the block's text indented by four spaces; last a
line `comment-claims: <n> blocks in <m> files; <k> changed definitions`. Exit 0, or 2 on a usage or git error.
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from typing import Dict, List, Set, Tuple

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comment_lint  # noqa: E402  (sibling module)
import quality_profile  # noqa: E402

DEFINITION = re.compile(
    r"\bCREATE\s+(?:OR\s+REPLACE\s+)?(?:FUNCTION|PROCEDURE|VIEW|MATERIALIZED\s+VIEW|TABLE|TRIGGER|TYPE)\s+"
    r"(?:IF\s+NOT\s+EXISTS\s+)?([\w\".]+)"
    r"|\b(?:function|class|interface|type|enum)\s+([A-Za-z_$][\w$]*)"
    r"|\b(?:const|let)\s+([A-Za-z_$][\w$]*)\s*[:=]"
    r"|\bdef\s+([A-Za-z_]\w*)", re.IGNORECASE)
IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
COMMENT_START = ("--", "//", "#", "*", "/*", "<!--")
SKIPPED_DIRS = ("specs/", ".claude/")


def identifier_like(name: str) -> bool:
    return len(name) >= 5 and ("_" in name.strip("_") or re.search(r"[a-z][A-Z]", name) is not None)


def definition_names(line: str) -> Set[str]:
    """The identifier-like names a code line defines (none on a comment line or inside a COMMENT ON string)."""
    body = comment_lint.SQL_COMMENT_ON.split(line, 1)[0].strip()
    if not body or body.startswith(COMMENT_START):
        return set()
    names = set()
    for found in DEFINITION.finditer(body):
        name = next(g for g in found.groups() if g).split(".")[-1].strip('"')
        if identifier_like(name):
            names.add(name)
    return names


def changed_definitions(repo: str, base: str, head: str | None = None) -> Dict[str, Set[str]]:
    """Definition name -> the files whose added or removed code lines define it."""
    revs = [base, head] if head else [base]
    diff = comment_lint.git(repo, "diff", "--no-color", "--unified=0", "--no-renames", "--relative", *revs, "--")
    out: Dict[str, Set[str]] = {}
    old = new = None
    for raw in diff.split("\n"):
        if raw.startswith("diff --git "):
            old = new = None
        elif raw.startswith("--- "):
            old = raw[6:] if raw.startswith("--- a/") else None
        elif raw.startswith("+++ "):
            new = comment_lint._diff_path(raw)
        elif raw.startswith("@@"):
            path = new or old  # git's hunk header names the enclosing definition: a body-only edit counts
            parts = raw.split("@@", 2)
            if path and len(parts) == 3 and not path.startswith(SKIPPED_DIRS):
                for name in definition_names(parts[2].strip()):
                    out.setdefault(name, set()).add(path)
        elif raw[:1] in ("+", "-") and not raw.startswith(("+++", "---")):
            path = new if raw[0] == "+" else old
            if path and not path.startswith(SKIPPED_DIRS):
                for name in definition_names(raw[1:]):
                    out.setdefault(name, set()).add(path)
    if head:
        return out
    for rel in comment_lint.git(repo, "ls-files", "-z", "--others", "--exclude-standard").split("\0"):
        if not rel or rel.startswith(SKIPPED_DIRS):
            continue
        text = read(os.path.join(repo, rel))
        for line in text.split("\n"):
            for name in definition_names(line):
                out.setdefault(name, set()).add(rel)
    return out


def changed_files(repo: str, base: str, head: str | None = None) -> List[str]:
    revs = [base, head] if head else [base]
    tracked = comment_lint.git(repo, "diff", "--name-only", "--no-renames", "--relative", *revs, "--").split("\n")
    untracked = [] if head else comment_lint.git(repo, "ls-files", "-z", "--others", "--exclude-standard").split("\0")
    return sorted({p for p in tracked + untracked if p and not p.startswith(SKIPPED_DIRS)})


def read(path: str) -> str:
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            return handle.read()
    except OSError:
        return ""


def paragraphs(text: str) -> List[Tuple[int, str]]:
    """(first line, text) of each blank-line-separated paragraph of a Markdown file."""
    out: List[Tuple[int, str]] = []
    start, current = 0, []
    for number, line in enumerate(text.split("\n"), 1):
        if line.strip():
            if not current:
                start = number
            current.append(line)
        elif current:
            out.append((start, "\n".join(current)))
            current = []
    if current:
        out.append((start, "\n".join(current)))
    return out


def file_blocks(path: str, text: str) -> List[Tuple[int, str]]:
    ext = comment_lint.extension(path)
    if ext == "md":
        return paragraphs(text)
    if ext not in comment_lint.KNOWN:
        return []
    blocks, _ts = comment_lint.comment_blocks(path, text)
    return [(b.start, "\n".join(t.rstrip() for _n, t in b.lines).strip()) for b in blocks]


def content(repo: str, path: str, head: str | None) -> str | None:
    """The file's text in the working tree, or at `head`; None when it is deleted there."""
    if head:
        try:
            return comment_lint.git(repo, "show", f"{head}:{path}")
        except comment_lint.LintError:
            return None
    full = os.path.join(repo, path)
    return read(full) if os.path.isfile(full) else None


def claims(repo: str, base: str, head: str | None = None) -> Tuple[List[Tuple[str, int, List[Tuple[str, str]], str]], int]:
    """(listed blocks as (path, line, [(name, defining file)], text), number of changed definitions)."""
    defined = changed_definitions(repo, base, head)
    listed = []
    for path in changed_files(repo, base, head):
        text_now = content(repo, path, head)
        if text_now is None:
            continue
        for line, text in file_blocks(path, text_now):
            named = []
            for name in sorted(set(IDENT.findall(text))):
                elsewhere = sorted(defined.get(name, set()) - {path}, key=lambda f: ("migration" in f, f))
                if elsewhere:
                    named.append((name, elsewhere[0]))
            if named:
                listed.append((path, line, named, text))
    return merge_copies(listed), len(defined)


def merge_copies(listed):
    """One entry per block text: a text kept in several files (a schema file and its migration) is listed once, at
    the path outside a migrations directory when there is one, with the other places appended to its names."""
    groups: Dict[str, list] = {}
    for entry in listed:
        groups.setdefault(re.sub(r"\s+", " ", entry[3]).strip(), []).append(entry)
    out = []
    for entries in groups.values():
        entries.sort(key=lambda e: ("migration" in e[0], e[0], e[1]))
        path, line, named, text = entries[0]
        also = [f"{p}:{n}" for p, n, _named, _t in entries[1:]]
        out.append((path, line, named + ([("same text also in", ", ".join(also))] if also else []), text))
    return sorted(out, key=lambda e: (e[0], e[1]))


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="comment-claims.py", description=__doc__.split("\n", 1)[0])
    parser.add_argument("--base", help="the base revision (default: merge base of HEAD with integrationRef)")
    parser.add_argument("--head", help="read the change as <base>..<head> instead of the working tree")
    parser.add_argument("--profile", default=quality_profile.DEFAULT_PROFILE)
    try:
        args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    except SystemExit as exc:
        return 2 if exc.code else 0
    try:
        repo, base, _workspace = comment_lint._resolve(args.base, args.profile, args.head)
        if args.head:
            comment_lint.git(repo, "rev-parse", "--verify", args.head + "^{commit}")
        listed, count = claims(repo, base, args.head)
    except (comment_lint.LintError, quality_profile.ProfileError) as exc:
        print(f"comment-claims: {exc}", file=sys.stderr)
        return 2
    for path, line, named, text in listed:
        names = [f"{n} ({f})" for n, f in named if n != "same text also in"]
        also = [f for n, f in named if n == "same text also in"]
        print(f"{path}:{line}: names " + ", ".join(names) + (f"; same text also in {also[0]}" if also else ""))
        print("\n".join("    " + row for row in text.split("\n")))
    files = len({path for path, _l, _n, _t in listed})
    print(f"comment-claims: {len(listed)} blocks in {files} files; {count} changed definitions")
    return 0


if __name__ == "__main__":
    sys.exit(main())
