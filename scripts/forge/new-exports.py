#!/usr/bin/env python3
"""List the exported symbols a change adds (the reviewer's new-exports check).

The reviewer of a task or spec does not trust the implementer's Reuse check notes: it lists every new exported symbol
of the diff with this script and searches for each one itself. Which declarations count as exports is project data:
`.claude/quality-profile.json` → `newExports.patterns`, one entry per language:

  {"files": ["<glob>", ...], "exclude": ["<glob>", ...], "regex": "<pattern with one capture group: the name>"}
  {"files": ["<glob>", ...], "exclude": [...], "kind": "file"}     # every added file is one export, named by its stem,
                                                                     # or by <directory>/<stem> when the stem repeats

The script ships no patterns (an unset `newExports` is handled as the exit codes below say). Example entries (data
for the binding, not defaults): top-level Python definitions `{"files": ["src/**/*.py"], "exclude": ["**/test_*.py"],
"regex": "^(?:async )?(?:def|class) +([A-Za-z][A-Za-z0-9_]*)"}`; component files `{"files": ["ui/**/*.svelte"],
"kind": "file"}`.

A name is new when an added line of a matching file declares it and no file of the same entry declared it at the base
revision, so a redefinition in its own file or a move is not listed. A name that another file declared at the base and
still declares is a likely copy: it is listed with ` (also in <path>)`. Two exceptions: a `.sql` file (a later migration
redefines an object), and a name that three or more files declared at the base (a convention such as `Props` or `GET`). A definition that
moves between files stays known when the pattern's `regex` is unchanged: the base profile's files for that regex count
too (read with `git show <base>:<profile>`; an absent or unparseable base profile means the branch globs only).

Usage:
  python3 scripts/forge/new-exports.py [--base <rev>] [--profile <path>]

The base defaults to the merge base of HEAD with `integrationRef`; the change is the working tree against the base
(committed and uncommitted). Git runs in the source root (`SOURCE_ROOT`, see quality_profile.py): in a wrapper project
the base and `integrationRef` are revisions of the nested source repository, the globs are relative to it, and the base
profile is not read (branch globs only, since the profile lives in the wrapper repository). Output: one line `<path>:<line>: <name>` per new export, then `new-exports=<n>`.
Exit 0 with the list (it lists, it does not judge), or when `newExports.patterns` is unset: the script then prints
one line saying so and the reviewer lists the new exports from the diff by hand (the manual form). Exit 2 when the
binding file is invalid, or git fails. A missing binding file counts as every key unset: one line (`no .claude/quality-profile.json; run python3
scripts/forge/quality_profile.py init`) and exit 0.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import git_read  # noqa: E402  (sibling module; path set above)
import quality_profile  # noqa: E402



def glob_regex(glob: str) -> re.Pattern[str]:
    """A glob as git's `:(glob)` pathspec reads it: `**/` any directories (or none), `*` and `?` within one name."""
    out = ""
    i = 0
    while i < len(glob):
        if glob.startswith("**/", i):
            out, i = out + "(?:.*/)?", i + 3
        elif glob.startswith("**", i):
            out, i = out + ".*", i + 2
        elif glob[i] == "*":
            out, i = out + "[^/]*", i + 1
        elif glob[i] == "?":
            out, i = out + "[^/]", i + 1
        else:
            out, i = out + re.escape(glob[i]), i + 1
    return re.compile(out + r"\Z")


def matches(path: str, entry: dict) -> bool:
    """True when the path is one of the entry's files and none of its exclusions."""
    return any(glob_regex(g).match(path) for g in entry.get("files", [])) and not any(
        glob_regex(g).match(path) for g in entry.get("exclude", []))


def entry_of(path: str, entries: list[dict]) -> int | None:
    """The index of the first entry that covers the path."""
    return next((i for i, entry in enumerate(entries) if matches(path, entry)), None)


def literal_root(glob: str) -> str:
    """The directories of a glob before its first wildcard (`ls-tree` takes paths, not pathspecs); "." for none."""
    head = re.split(r"[*?\[]", glob, maxsplit=1)[0]
    return head.rsplit("/", 1)[0] if "/" in head else "."


def stem(path: str) -> str:
    """The file name without its directory and last extension."""
    return os.path.splitext(os.path.basename(path))[0]


def base_pattern_globs(repo: str, base: str, profile_path: str | None, entry: dict) -> list[str]:
    """The file globs of the base profile's pattern with the same `regex` as `entry`, read with `git show`.
    Empty when there is no profile path, the base profile is absent or unparseable, or no pattern matches."""
    if not profile_path or "regex" not in entry:
        return []
    try:
        rel = os.path.relpath(os.path.abspath(profile_path), repo)
        data = json.loads(git_read.text(repo, "show", f"{base}:./{rel}"))
        patterns = data["newExports"]["patterns"]
        return [g for p in patterns if isinstance(p, dict) and p.get("regex") == entry["regex"] for g in p.get("files", [])]
    except (git_read.GitError, ValueError, KeyError, TypeError):
        return []


def base_names(repo: str, base: str, pathspecs: list[str], entries: list[dict],
               profile_path: str | None = None) -> list[dict[str, set[str]]]:
    """Per entry, the names its files declared at the base revision (regex entries) or their stems (file entries), each
    with the files that declared it.
    A regex entry also counts the names that its regex captures in the base files matched by the base profile's
    pattern with the identical regex, so a definition that moves between files keeps its identity. Names have
    `"` dropped, as the names of the added lines do."""
    names: list[dict[str, set[str]]] = [{} for _ in entries]
    old_globs = {i: base_pattern_globs(repo, base, profile_path, e) for i, e in enumerate(entries)}
    roots = sorted({literal_root(spec.removeprefix(":(glob)")) for spec in pathspecs}
                   | {literal_root(g) for globs in old_globs.values() for g in globs})
    listing = git_read.paths(repo, "ls-tree", "-r", "--name-only", base, "--", *roots)
    regex_files: list[tuple[str, int]] = []
    for path in listing:
        index = entry_of(path, entries)
        if index is not None and entries[index].get("kind") == "file":
            names[index].setdefault(stem(path), set()).add(path)
        elif index is not None:
            regex_files.append((path, index))
        regex_files += [(path, i) for i, globs in old_globs.items()
                        if globs and i != index and matches(path, {"files": globs, "exclude": entries[i].get("exclude", [])})]
    if regex_files:
        request = "".join(f"{base}:./{path}\n" for path, _ in regex_files).encode()
        blob = git_read.run(repo, "cat-file", "--batch", data=request)
        offset = 0
        for path, index in regex_files:
            header_end = blob.index(b"\n", offset)
            size = int(blob[offset:header_end].split()[2])
            text = blob[header_end + 1:header_end + 1 + size].decode("utf-8", "replace")
            offset = header_end + 1 + size + 1
            pattern = re.compile(entries[index]["regex"], re.MULTILINE)
            for m in pattern.finditer(text):
                names[index].setdefault(m.group(1).replace('"', ""), set()).add(path)
    return names


CONVENTION = 3  # a name that this many files declared at the base is a convention of the framework, not a definition


def still_declared(repo: str, path: str, entry: dict, name: str) -> bool:
    """Whether the working tree's file still declares the name (a file entry: still exists)."""
    full = os.path.join(repo, path)
    if entry.get("kind") == "file":
        return os.path.isfile(full)
    pattern = re.compile(entry["regex"])
    hits = (pattern.search(line) for line in git_read.file_lines(full) or [])
    return any(hit and hit.group(1).replace('"', "") == name for hit in hits)


def copied_from(repo: str, path: str, entry: dict, name: str, declared: set[str]) -> str | None:
    """The other file that declared the name at the base and still does, so the added one is a copy; None when the name
    is redefined in place, moved, or a convention."""
    if path in declared or path.endswith(".sql") or len(declared) >= CONVENTION:
        return None
    if not all(still_declared(repo, other, entry, name) for other in declared):
        return None
    return min(declared)


def new_exports(repo: str, base: str, entries: list[dict], profile_path: str | None = None) -> list[tuple[str, int, str]]:
    """The new exports of the working tree against the base: (path, line, name), in diff order, each name once."""
    pathspecs = [f":(glob){g}" for entry in entries for g in entry.get("files", [])]
    added = git_read.added(repo, base, pathspecs=pathspecs)
    known = base_names(repo, base, pathspecs, entries, profile_path)
    found: list[tuple[str, int, str]] = []
    seen: set[tuple[int, str]] = set()
    for path in sorted(added.files):
        index = entry_of(path, entries)
        if index is not None and entries[index].get("kind") == "file":
            name, declared = stem(path), known[index].get(stem(path), set())
            if len(declared) >= CONVENTION:
                continue  # `page`, `route`: every directory has one
            if declared or (index, name) in seen:
                # `index`, `page`: the directory names the export. A file whose namesake is gone was moved.
                if path in declared or not all(still_declared(repo, other, entries[index], name) for other in declared):
                    continue
                name = f"{os.path.basename(os.path.dirname(path)) or '.'}/{name}"
            if (index, name) not in seen:
                seen.add((index, name))
                found.append((path, 1, name))
    patterns = [re.compile(e["regex"]) if e.get("kind") != "file" else None for e in entries]
    for path, number, text in ((p, n, t) for p, lines in added.lines.items() for n, t in lines.items()):
        index = entry_of(path, entries)
        if index is None or patterns[index] is None:
            continue
        hit = patterns[index].search(text)
        name = hit.group(1).replace('"', "") if hit else ""
        if not hit or (index, name) in seen:
            continue
        other = None
        if name in known[index]:
            other = copied_from(repo, path, entries[index], name, known[index][name])
            if other is None:
                continue
        seen.add((index, name))
        found.append((path, number, f"{name} (also in {other})" if other else name))
    return found


def run(base: str | None, profile_path: str) -> int:
    """Print the new exports; return the exit code."""
    workspace = os.path.dirname(os.path.dirname(os.path.abspath(profile_path)))
    try:
        section = quality_profile.load(profile_path).get("newExports")
        entries = section.get("patterns") if isinstance(section, dict) else section
        misspelled = quality_profile.foreign_keys({"newExports": section})[0]
        if entries in (None, [], {}) and not misspelled:
            print("new-exports: newExports.patterns is unset; list the new exports from the diff by hand")
            return 0
        profile = quality_profile.load_valid(profile_path, "newExports", "integrationRef", "sourceIntegrationRef")
    except quality_profile.MissingProfile:
        print(f"new-exports: {quality_profile.MISSING}")
        return 0
    except quality_profile.ProfileError as exc:
        print(f"new-exports: {exc}", file=sys.stderr)
        return 2
    try:
        # Product code lives in the source root (wrapper mode: a nested repository); the globs are relative to it.
        repo = quality_profile.source_root(workspace)
        entries = [dict(e, **{k: [quality_profile.source_path(g, workspace) for g in e[k]]
                              for k in ("files", "exclude") if k in e}) for e in entries]
        # The base profile is read from the base revision, which is a revision of the repository holding the profile.
        base_profile = profile_path if repo == workspace else None
        if base is None:
            ref = quality_profile.source_ref(profile, workspace) or "HEAD"
            base = git_read.text(repo, "merge-base", "HEAD", ref).strip()
        found = new_exports(repo, base, entries, base_profile)
    except (git_read.GitError, quality_profile.ProfileError, ValueError, IndexError) as exc:
        print(f"new-exports: {exc}", file=sys.stderr)
        return 2
    for path, number, name in found:
        print(f"{path}:{number}: {name}")
    print(f"new-exports={len(found)}")
    return 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base", help="the base revision (default: merge base of HEAD with integrationRef)")
    parser.add_argument("--profile", default=quality_profile.DEFAULT_PROFILE)
    args = parser.parse_args(argv)
    return run(args.base, args.profile)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
