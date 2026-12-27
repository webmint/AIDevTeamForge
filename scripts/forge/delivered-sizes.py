#!/usr/bin/env python3
"""The finished tickets of the project with the size of what each one delivered, for `/frg:evaluate`.

A first estimate of a ticket forgets what such work brings with it; the sizes of finished tickets of the same kind hold
it. Size = product files and added product lines, migrations included. Not counted: tests, documents and records (`.md`,
`docs/`, `specs/`, ...), Forge's own scripts and hooks, lock files, generated files and `generatedDirs` of the quality
profile. A moved file counts as added.

A commit on the first-parent history of the ref delivers a ticket when
  - it adds `specs/<directory>/summary.md` (the squash of a Forge feature; not in wrapper mode, where the specs are in
    another repository), or
  - its subject names an issue key (`ISSUE_KEY_PATTERN` of `.claude/project-config.json`; without one, in wrapper mode,
    `PROJ-123`). The number of a pull request (`(#12)` at the end, `Merge pull request #12`) is no issue key.
Commits of one key are one ticket. A merge counts against its first parent; the root commit and merges of a branch
into itself or of the default branch are left out.

Usage:
  python3 scripts/forge/delivered-sizes.py [--ref <ref>] [--limit <n>]
      First a summary line, `delivered-sizes: ...`, then one line per ticket, the newest first: files, lines, date, key,
      subject. `--ref`: default `integrationRef` of the quality profile (wrapper mode: `sourceIntegrationRef`), else the
      default branch, else HEAD. `--limit`: how many tickets are printed (default 200; 0: the summary line alone).
Exit codes: 0 done, also when there is no finished ticket (the line says so); 2 the configuration is invalid or git fails.

Standard library only. Tests: `tests/scripts/forge/test_delivered_sizes.py`.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import statistics
import sys
from typing import Dict, List, NamedTuple, Optional, Set

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import git_read  # noqa: E402  (sibling module; path set above)
import quality_profile  # noqa: E402

MAX_COMMITS = 3000
RECORD = re.compile(r"^(specs|bugs|research|audits|decompositions|docs|scripts/forge|\.claude/hooks/forge|\.claude/memory)/|\.md$")
GENERATED = re.compile(r"(^|[/_.-])lock\b|package-lock|_manifest\.txt|generated|\.g\.|database\.types|\.snap$|\.meta$|\.min\."
                       r"|(^|/)dist/", re.IGNORECASE)
TEST = re.compile(r"(^|/)test_|(^|/)(tests?|__tests__|e2e|pgtap)/|\.(test|spec|cy)\.|_test\.", re.IGNORECASE)
TEST_CLASS = re.compile(r"[a-z0-9]Tests?\.(cs|java|kt|scala|swift|php)$")
SUMMARY = re.compile(r"^specs/([^/]+)/summary\.md$")
DIRECTORY_KEY = re.compile(r"^(?:GH-(\d+)|#(\d+)|([A-Z][A-Z0-9]+-\d+))(?:-|$)")
JIRA_KEY = r"[A-Z][A-Z0-9]+-[0-9]+"
GITHUB_KEY = r"#[0-9]+"
NO_KEY = re.compile(r"^(?:UTF|SHA|ISO|RFC|AES|RSA|MD|CVE|HTTP)-\d+$")
PULL_REQUEST = re.compile(r"\s*\((?:#|!)\d+\)\s*$|^Merge (?:pull|merge) request [#!]\d+")
BRANCH_MERGE = re.compile(r"^Merge (?:remote-tracking )?branch '(?:origin/)?(?:main|master|dev|develop)'")


class Ticket(NamedTuple):
    key: str
    date: str
    subject: str
    files: int
    lines: int


def key_pattern(workspace: str, wrapper: bool) -> Optional[re.Pattern[str]]:
    """The regex of an issue key in a commit subject; None when the project has no tracker to take one from."""
    path = os.path.join(workspace, ".claude", quality_profile.PROJECT_CONFIG_NAME)
    try:
        with open(path, encoding="utf-8") as handle:
            config = json.load(handle)
    except FileNotFoundError:
        config = {}
    except ValueError as exc:
        raise quality_profile.ProfileError(f"project config is not valid JSON: {path}: {exc}") from exc
    tracker, own = config.get("ISSUE_TRACKER"), config.get("ISSUE_KEY_PATTERN")
    if own in (None, "", "N/A") or tracker in (None, "", "N/A", "none"):
        own = {"jira": JIRA_KEY, "github": GITHUB_KEY}.get(tracker) or (JIRA_KEY if wrapper else None)
    try:
        return re.compile(own) if own else None
    except re.error as exc:
        raise quality_profile.ProfileError(f"{path}: ISSUE_KEY_PATTERN is not a valid regex: {exc}") from exc


def is_product(path: str, generated: List[str]) -> bool:
    return not (RECORD.search(path) or GENERATED.search(path) or TEST.search(path) or TEST_CLASS.search(path)
                or any(path == g.rstrip("/") or path.startswith(g.rstrip("/") + "/") for g in generated))


def directory_key(name: str) -> str:
    """The ticket of a feature directory as the tracker writes it; the directory's own name when it has none."""
    match = DIRECTORY_KEY.match(name)
    if not match:
        return name
    number = match.group(1) or match.group(2)
    return f"#{number}" if number else match.group(3)


def finished(repo: str, ref: str, pattern: Optional[re.Pattern[str]], generated: List[str]) -> List[Ticket]:
    """The finished tickets in the history of `ref`, the newest first."""
    git_read.commit(repo, ref)
    log = git_read.text(repo, "log", "--first-parent", "-m", f"--max-count={MAX_COMMITS}", "--raw", "--numstat", "--no-renames",
                        "--no-ext-diff", "--no-textconv", "--relative", "--format=%x1e%P%x1f%cs%x1f%s", ref)
    names: Dict[str, Set[str]] = {}
    lines: Dict[str, int] = {}
    shown: Dict[str, tuple] = {}
    for record in log.split("\x1e")[1:]:
        head, _, body = record.partition("\n")
        parents, date, subject = head.split("\x1f", 2)
        if not parents or BRANCH_MERGE.search(subject):
            continue
        files, added, keys = set(), 0, []
        for row in body.splitlines():
            columns = row.split("\t")
            if row.startswith(":"):
                summary = SUMMARY.match(git_read.unquote(columns[-1]))
                if summary and columns[0].endswith(" A"):
                    keys.append(directory_key(summary.group(1)))
            elif len(columns) == 3 and columns[0] != "-":
                path = git_read.unquote(columns[2])
                if is_product(path, generated):
                    files.add(path)
                    added += int(columns[0])
        if not keys and pattern:
            words = PULL_REQUEST.sub("", subject)
            if pattern.fullmatch("#1"):  # a branch name in a merge subject writes the key as GH-12
                words = re.sub(r"\bGH-(\d+)", r"#\1", words)
            found = (m.group(0) for m in pattern.finditer(words))
            keys = [key for key in dict.fromkeys(found) if not NO_KEY.match(key)]
        if not keys or not files:
            continue
        ticket = " ".join(sorted(keys))
        names.setdefault(ticket, set()).update(files)
        lines[ticket] = lines.get(ticket, 0) + added
        if ticket not in shown or added > shown[ticket][2]:
            shown[ticket] = (shown[ticket][0] if ticket in shown else date, subject, added)
    return [Ticket(key, date, subject, len(names[key]), lines[key]) for key, (date, subject, _added) in shown.items()]


def main(argv: List[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--profile", default=quality_profile.DEFAULT_PROFILE)
    parser.add_argument("--ref")
    parser.add_argument("--limit", type=int, default=200)
    args = parser.parse_args(argv)
    workspace = os.path.dirname(os.path.dirname(os.path.abspath(args.profile)))
    try:
        try:
            profile = quality_profile.load_valid(args.profile, "integrationRef", "sourceIntegrationRef", "generatedDirs")
        except quality_profile.MissingProfile:
            profile = {}
        repo = quality_profile.source_root(workspace)
        wrapper = repo != workspace
        ref = args.ref or quality_profile.source_ref(profile, workspace) or quality_profile.default_ref(profile, repo) or "HEAD"
        generated = [quality_profile.source_path(entry, workspace) for entry in profile.get("generatedDirs") or []]
        tickets = finished(repo, ref, key_pattern(workspace, wrapper), generated)
    except (quality_profile.ProfileError, git_read.GitError) as exc:
        print(f"delivered-sizes: {exc}", file=sys.stderr)
        return 2
    if not tickets:
        print(f"delivered-sizes: no finished ticket on {ref}: a size has nothing to compare with")
        return 0
    print(f"delivered-sizes: {len(tickets)} finished ticket(s) on {ref}, median {statistics.median_high(t.files for t in tickets)} "
          f"files and {statistics.median_high(t.lines for t in tickets)} lines"
          + (f"; the newest {args.limit} shown" if 0 < args.limit < len(tickets) else ""))
    for t in tickets[:max(args.limit, 0)]:
        print(f"{t.files:4} files {t.lines:6} lines  {t.date}  {t.key}  {t.subject[:100]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
