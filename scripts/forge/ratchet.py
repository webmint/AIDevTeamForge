#!/usr/bin/env python3
"""Ratchet baselines: a mechanical check the code base cannot pass yet may not get worse.

Each ratchet is a named metric (a shell command that prints one integer, last line of stdout) and a committed baseline.
The metric may not grow. When it drops, the lower value is committed with `update`, so progress is locked in and legacy
violations stay visible as a number, never as silence. Generic: names, commands and the baseline file live in the
project binding `.claude/quality-profile.json` (`ratchets`, `baselineFile`); this script knows no tool. A count
command may run any tool the project uses, e.g. a clone detector such as jscpd or a lint run counted by a filter.

Usage:
  python3 scripts/forge/ratchet.py check  [name ...] [--added-since <rev>] [--profile <path>]
      # exit 1 on growth, a missing baseline or a command that cannot run. --added-since: the commit the work started from
      # (in a wrapper project one of the source repository). A count above its baseline is then the work's own growth
      # for certain when a counted place (`locationsCommand`) lies on a line added since <rev>, untracked files whole, or when
      # the baseline was measured at <rev>; otherwise somebody has to look. Without it every count above its baseline is `GREW`
  python3 scripts/forge/ratchet.py update [name ...] [--profile <path>]   # lower baselines; set missing ones; never raises one
  python3 scripts/forge/ratchet.py rebase [--profile <path>]
      # wrapper projects: the baselines live in the wrapper, so other people's merges into the source repository move
      # the counts. Measures every ratchet and writes it as the baseline, also a higher one (a `RAISED` line), with the
      # source commit (`sourceSha`, `sourceIntegrationRef`, `sourceIntegrationSha`). Exit 2, and nothing is written,
      # unless the source tree is clean and holds no commit of its own beyond the integration ref: a feature's own
      # growth is never made the baseline
  python3 scripts/forge/ratchet.py report [name ...] [--previous <audit report>] [--locations <n>] [--profile <path>]
      # the measurements of an audit's Structure section: a Markdown table with the count, the baseline, the count in
      # the previous audit's Structure section and the trend, then the top <n> locations of every ratchet with a
      # `locationsCommand`; exit 1 when a command fails
  python3 scripts/forge/ratchet.py copies [name ...] --files <path>... [--min-copies <n>] [--added-since <rev>] [--fail]
      # copy trigger: the copy groups (`groupsCommand` of the clone ratchets) with at least <n> copies
      # (default 2) that have a copy in one of the given files. --added-since keeps only the groups whose copy in a
      # given file overlaps lines added since <rev> (the diff, untracked files whole). --fail exits 1 when any group
      # is listed. A plan runs it on its File Impact files; `/frg:review` and task reviews run it on the diff. The files
      # are relative to the source root (`SOURCE_ROOT`; a `<SOURCE_ROOT>/` prefix is accepted) and the added lines are
      # read with git there; a file in neither the source repository nor its working tree exits 2

Output, one line per ratchet: `<name>=<count> (baseline <n>, delta <d>)` plus `ok`, `LOWER` (commit the new baseline with
`update`) or `GREW`. Raising a baseline is a reviewed edit of the baseline file, never an `update`.
With --added-since a count above its baseline is one of three:
  `GREW on added lines: <file>:<line>, ...`            exit 1
  `GREW since the base, where the baseline was measured; ...`  exit 1: `sourceSha` of the baseline file is <rev>
  `ABOVE BASELINE, none of the counted places on added lines; ...` or `ABOVE BASELINE, place not known (<why>); ...`
      exit 0, and somebody has to look: a function that got longer is reported at its first line, a removed use elsewhere
A `locationsCommand` has to print every counted place, one a line: `<file>:<line>`, `<file>(<line>,<column>)`, `<file> <line>` or
the rows of count-tools.py. A line counts as read when each file it names is found in the source root.
`<name>=NOT MEASURED: <reason>` stands for a command that cannot run: exit 1, since nothing was checked, but no growth. The
other ratchets are measured all the same; `copies` says it too.
When `ratchets` is unset (`[]` or absent), every mode prints one line saying so and exits 0 (the manual form).
Exit codes: 0 all ratchets hold, or `ratchets` unset; 1 a ratchet failed or was not measured; 2 the profile (invalid) or the
baseline file is unusable. A missing binding file counts as every key unset: one line (`no .claude/quality-profile.json; run python3
scripts/forge/quality_profile.py init`) and exit 0.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from typing import Callable

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import git_read  # noqa: E402  (sibling module; path set above)
import quality_profile  # noqa: E402

COMMAND_TIMEOUT_SECONDS = 600
# The audit report section whose measurements table `report` writes and reads back as the previous audit's counts.
STRUCTURE_HEADING = "## Structure"
TABLE_HEADER = "| Ratchet | Count | Baseline | Previous audit | Trend |"
DEFAULT_LOCATIONS = 20
SHOWN = 20  # places in a `GREW` line
# The rows of count-tools.py: `<lines> [<similarity>] <file> <start> <file> <start>`.
PAIR_ROW = re.compile(r"(\d+)(?: \d+(?:\.\d+)?)? (\S.*?) (\d+) (\S.*?) (\d+)$")
PLACE = re.compile(r"([^\s:]*[./][^\s:]*?)(?::(\d+)(?:-(\d+))?|\((\d+)(?:,\d+)*\))(?!\w)")
WHOLE_NAME = re.compile(r"(?:\d+ )?(\S.*?)(?::(\d+)(?:-(\d+))?(?!\w)|\((\d+)(?:,\d+)*\)| (\d+)(?=\s|$))")  # a path with spaces or brackets


class RatchetError(Exception):
    """The profile, the baseline file or a ratchet definition is unusable."""


def repo_of(profile_path: str) -> str:
    """The repository root is the parent of the directory that holds the profile (`.claude/`)."""
    return os.path.dirname(os.path.dirname(os.path.abspath(profile_path)))


def load_ratchets(profile: dict) -> tuple[list[dict], str]:
    """Return the ratchet definitions and the baseline file path (relative to the repo)."""
    ratchets = profile.get("ratchets")
    baseline_file = profile.get("baselineFile")
    if not isinstance(ratchets, list) or not ratchets:
        raise RatchetError("profile has no ratchets")
    if not isinstance(baseline_file, str):
        raise RatchetError("profile has no baselineFile")
    return ratchets, baseline_file


# The one line every mode prints when `ratchets` is unset: no ratchet runs, and the measurements are made by hand.
UNSET = "ratchet: ratchets is unset in the quality profile; no ratchet runs (the manual form: measure by hand)"


def configured_ratchets(profile_path: str) -> tuple[list[dict], str] | None:
    """Load and validate the binding; return the ratchets and the baseline file, or None when `ratchets` is unset.
    Raise ProfileError when the binding is invalid."""
    profile = quality_profile.load_valid(profile_path, "ratchets", "baselineFile")
    if quality_profile.is_unset("ratchets", profile.get("ratchets", [])):
        return None
    return load_ratchets(profile)


def read_baselines(path: str) -> dict[str, int]:
    """Read `{ "baselines": { name: int } }`; a missing file is an empty baseline set."""
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
    except FileNotFoundError:
        return {}
    except json.JSONDecodeError as exc:
        raise RatchetError(f"baseline file is not valid JSON: {path}: {exc}") from exc
    values = data.get("baselines") if isinstance(data, dict) else None
    if not isinstance(values, dict) or not all(isinstance(v, int) and not isinstance(v, bool) for v in values.values()):
        raise RatchetError(f"baseline file must be an object with a 'baselines' map of integers: {path}")
    return dict(values)


def read_stamp(path: str) -> str:
    """The commit at which `rebase` measured the baselines, "" when the file names none."""
    try:
        with open(path, encoding="utf-8") as handle:
            value = json.load(handle).get("sourceSha")
    except FileNotFoundError:
        return ""
    return value if isinstance(value, str) else ""


def write_baselines(path: str, baselines: dict[str, int], stamp: dict[str, str] | None = None) -> None:
    """Write the baselines sorted by name so a diff shows only real changes; what else the file holds stays."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    data: dict = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump({**data, **(stamp or {}), "baselines": dict(sorted(baselines.items()))}, handle, indent=2)
        handle.write("\n")


def output_lines(kind: str, command: str, repo: str) -> list[str]:
    """Run one of the profile's commands from the repo root; return its non-empty stdout lines."""
    result = subprocess.run(command, shell=True, cwd=repo, capture_output=True, text=True, encoding="utf-8",
                            errors="replace", timeout=COMMAND_TIMEOUT_SECONDS, check=False)
    if result.returncode != 0:
        tail = (result.stderr or result.stdout).strip().splitlines()[-3:]
        if result.returncode == 127:  # the shell's own code for it
            raise RatchetError(f"a tool of the {kind} command is not installed or not on the PATH (exit 127): {command}: {' | '.join(tail)}")
        raise RatchetError(f"{kind} command failed (exit {result.returncode}): {command}: {' | '.join(tail)}")
    return [line.rstrip() for line in result.stdout.splitlines() if line.strip()]


def measure(command: str, repo: str) -> int:
    """Run a count command and parse its last non-empty stdout line as an integer."""
    lines = output_lines("count", command, repo)
    try:
        count = int(lines[-1])
    except (IndexError, ValueError) as exc:
        raise RatchetError(f"count command did not print an integer: {command}") from exc
    if count < 0:
        raise RatchetError(f"count command printed a negative number, which is no count: {command}: {count}")
    return count


def not_measured(name: str, exc: Exception) -> str:
    """The line for a ratchet whose command cannot run."""
    return (f"{name}=NOT MEASURED: {exc}. This is no pass, and no growth is shown: put the tool or the command right and run it again, or name "
            "it as a check that did not run")


def places(line: str, files: Callable[[str, bool], list[str]]) -> list[tuple[list[str], int, int]] | None:
    """(the files a name stands for, first line, last line) of each place a line of a `locationsCommand` names; None when it
    names none, or one whose file `files(name, loose)` does not find. `loose`: the name may be one from a folder below."""
    row, group = PAIR_ROW.match(line), parse_group(line)
    if row:
        size = max(int(row.group(1)), 1)
        named = [(files(row.group(at), True), int(row.group(at + 1)), int(row.group(at + 1)) + size - 1) for at in (2, 4)]
    elif group:
        named = [(files(name, True), first, last) for name, first, last in group[2]]
    else:
        named, whole = [], WHOLE_NAME.match(line)
        found = files(whole.group(1), True) if whole else []
        if found:
            first = int(whole.group(2) or whole.group(4) or whole.group(5))
            named, line = [(found, first, int(whole.group(3) or first))], line[whole.end():]
        named += [(files(name, False), int(start or one), int(end or start or one)) for name, start, end, one in PLACE.findall(line)]
    return named if named and all(place[0] for place in named) else None


def finder(source: str, repo: str) -> Callable[[str, bool], list[str]]:
    """What `places` asks: the files of the source root that a name stands for."""
    known: dict[str, list[str]] = {}
    for path in dict.fromkeys(git_read.paths(source, "ls-files") + git_read.untracked(source)):
        known.setdefault(path.rsplit("/", 1)[-1], []).append(path)

    def files(name: str, loose: bool) -> list[str]:
        if os.path.isabs(name):
            name = os.path.relpath(os.path.realpath(name), os.path.realpath(source))
        path = quality_profile.source_path(os.path.normpath(name), repo)
        if path.startswith(".."):
            return []
        same = known.get(path.rsplit("/", 1)[-1], [])
        if path in same or os.path.isfile(os.path.join(source, path)):
            return [path]
        return [one for one in same if one.endswith("/" + path)] if loose else []
    return files


def added_since(source: str, base: str) -> dict[str, set[int]]:
    """Every file with lines added since `base` -> their numbers; of a moved file only what changed in it."""
    added = {path: set(lines) for path, lines in git_read.added(source, base).lines.items() if lines}
    options = ("diff", "-M", "--diff-filter=R", "--relative", "--no-color", "--no-ext-diff", "--no-textconv")
    names = git_read.text(source, *options, "--name-status", "-z", base).split("\0")
    for old, new in zip(names[1::3], names[2::3]):
        hunks = re.findall(r"(?m)^@@ -\S+ \+(\d+)(?:,(\d+))? @@", git_read.text(source, *options, "--unified=0", base, "--", old, new))
        added[new] = {number for first, count in hunks for number in range(int(first), int(first) + int(count or 1))}
    return added


def on_added_lines(entry: dict, repo: str, files: Callable[[str, bool], list[str]], added: dict[str, set[int]]) -> tuple[list[str], str]:
    """(the counted places of a ratchet that lie on added lines, why not every place is known; "" when all are)."""
    command = entry.get("locationsCommand")
    if not command:
        return [], "no locationsCommand"
    try:
        lines = output_lines("locations", command, repo)
    except (RatchetError, subprocess.TimeoutExpired) as exc:
        return [], str(exc)
    hits: list[str] = []
    unread = 0
    for line in lines:
        found = places(line.strip(), files)
        unread += found is None
        for names, first, last in found or []:
            for name in names:
                number = min((n for n in added.get(name, ()) if first <= n <= last), default=0)
                if number:
                    hits.append(f"{name}:{number}")
    why = "the locationsCommand prints nothing" if not lines else \
        f"{unread} of {len(lines)} lines of the locationsCommand name no line of a file in the source root" if unread else ""
    return list(dict.fromkeys(hits)), why


def above(hits: list[str], why: str, at_base: bool, stamp: str) -> tuple[str, bool]:
    """(what to say about a count above its baseline, whether the work since the base made it grow). Growth can lie away from
    every added line (a function that got longer, a use that was removed), so no place there proves nothing."""
    if hits:
        return f"GREW on added lines: {', '.join(hits[:SHOWN])}" + (f" and {len(hits) - SHOWN} more" if len(hits) > SHOWN else ""), True
    where = f"place not known ({why})" if why else "none of the counted places on added lines"
    look = "look at the added lines, and at what the change removed or made longer"
    if at_base:
        return f"GREW since the base, where the baseline was measured; {where}: {look}", True
    age = f"the baseline was measured at another commit ({stamp[:10]})" if stamp else "at which commit the baseline was measured is not known"
    return f"ABOVE BASELINE, {where}; {age}: {look}", False


def previous_counts(report_text: str) -> dict[str, int]:
    """The counts of the measurements table in a report's Structure section; empty when the report has none."""
    counts: dict[str, int] = {}
    inside = in_table = False
    for line in report_text.splitlines():
        stripped = line.strip()
        if stripped.startswith("## "):
            inside = stripped == STRUCTURE_HEADING
            in_table = False
            continue
        if not inside:
            continue
        if not stripped.startswith("|"):
            in_table = False
            continue
        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        if cells and cells[0] == "Ratchet":
            in_table = True
        elif in_table and len(cells) >= 2 and cells[1].isdigit():
            counts[cells[0].strip("`")] = int(cells[1])
    return counts


def trend(count: int, previous: int | None) -> str:
    """The trend of one count against the previous audit: first measurement, unchanged, fixed, grown, shrinking."""
    if previous is None:
        return "first measurement"
    if count == previous:
        return "unchanged"
    if count == 0:
        return f"fixed (-{previous})"
    return f"grown (+{count - previous})" if count > previous else f"shrinking ({count - previous})"


def report(names: list[str], profile_path: str, previous_path: str | None, top: int) -> int:
    """Print the Structure measurements of an audit; return the process exit code."""
    try:
        loaded = configured_ratchets(profile_path)
        if loaded is None:
            print(UNSET)
            return 0
        ratchets, baseline_file = loaded
        repo = repo_of(profile_path)
        baselines = read_baselines(os.path.join(repo, baseline_file))
        previous: dict[str, int] = {}
        if previous_path:
            with open(previous_path, encoding="utf-8") as handle:
                previous = previous_counts(handle.read())
    except quality_profile.MissingProfile:
        print(f"ratchet: {quality_profile.MISSING}")
        return 0
    except (quality_profile.ProfileError, RatchetError, OSError) as exc:
        print(f"ratchet: {exc}", file=sys.stderr)
        return 2
    unknown = [name for name in names if name not in {entry["name"] for entry in ratchets}]
    if unknown:
        print(f"ratchet: unknown ratchet: {', '.join(unknown)}", file=sys.stderr)
        return 2

    failed = False
    rows: list[str] = [TABLE_HEADER, "|---|---:|---:|---:|---|"]
    sections: list[str] = []
    for entry in ratchets:
        name = entry["name"]
        if names and name not in names:
            continue
        baseline = baselines.get(name)
        before = previous.get(name)
        try:
            count = measure(entry["countCommand"], repo)
        except (RatchetError, subprocess.TimeoutExpired) as exc:
            rows.append(f"| {name} | ERROR | {baseline if baseline is not None else '-'} | "
                        f"{before if before is not None else '-'} | {exc} |")
            failed = True
            continue
        rows.append(f"| {name} | {count} | {baseline if baseline is not None else '-'} | "
                    f"{before if before is not None else '-'} | {trend(count, before)} |")
        command = entry.get("locationsCommand")
        if not command:
            continue
        try:
            locations = output_lines("locations", command, repo)
        except (RatchetError, subprocess.TimeoutExpired) as exc:
            sections.append(f"Locations of {name}: ERROR {exc}")
            failed = True
            continue
        shown = locations[:top]
        sections.append("\n".join([f"Locations of {name} (top {len(shown)} of {len(locations)}):",
                                    *(f"- {line}" for line in shown)]))
    print("\n\n".join(["\n".join(rows), *sections]))
    return 1 if failed else 0


def run(mode: str, names: list[str], profile_path: str, since: str | None = None) -> int:
    """Check or update the selected ratchets (all when `names` is empty); return the process exit code. `since`: check only,
    the commit the work started from."""
    try:
        loaded = configured_ratchets(profile_path)
        if loaded is None:
            print(UNSET)
            return 0
        ratchets, baseline_file = loaded
        repo = repo_of(profile_path)
        baseline_path = os.path.join(repo, baseline_file)
        baselines = read_baselines(baseline_path)
        source = quality_profile.source_root(repo)
        base = (git_read.try_text(source, "rev-parse", "--verify", "--quiet", f"{since}^{{commit}}") or "").strip() if since else ""
        if since and not base:
            raise RatchetError(f"--added-since {since} is no commit of {source}: give the one the work started from in that repository")
        stamp = read_stamp(baseline_path) if since else ""
    except quality_profile.MissingProfile:
        print(f"ratchet: {quality_profile.MISSING}")
        return 0
    except (quality_profile.ProfileError, RatchetError) as exc:
        print(f"ratchet: {exc}", file=sys.stderr)
        return 2

    known = {entry["name"] for entry in ratchets}
    unknown = [name for name in names if name not in known]
    if unknown:
        print(f"ratchet: unknown ratchet: {', '.join(unknown)}", file=sys.stderr)
        return 2

    failed = False
    changed = False
    added: dict[str, set[int]] | None = None  # read once, and only when a count is above its baseline
    at_base = bool(stamp) and (git_read.try_text(source, "rev-parse", "--verify", "--quiet", f"{stamp}^{{commit}}") or "").strip() == base
    for entry in ratchets:
        name = entry["name"]
        if names and name not in names:
            continue
        try:
            count = measure(entry["countCommand"], repo)
        except (RatchetError, subprocess.TimeoutExpired) as exc:
            print(not_measured(name, exc))
            failed = True
            continue
        baseline = baselines.get(name)
        if baseline is None:
            if mode == "update":
                baselines[name] = count
                changed = True
                print(f"{name}={count} (baseline set)")
            else:
                print(f"{name}={count} (no baseline) MISSING: run `python3 scripts/forge/ratchet.py update {name}`")
                failed = True
            continue
        delta = count - baseline
        if delta > 0 and since:
            if added is None:
                try:
                    added, files = added_since(source, base), finder(source, repo)
                except git_read.GitError as exc:
                    print(f"ratchet: {exc}", file=sys.stderr)
                    return 2
            said, grew = above(*on_added_lines(entry, repo, files, added), at_base, stamp)
            print(f"{name}={count} (baseline {baseline}, delta +{delta}) {said}")
            failed = failed or grew
        elif delta > 0:
            print(f"{name}={count} (baseline {baseline}, delta +{delta}) GREW")
            failed = True
        elif delta < 0:
            if mode == "update":
                baselines[name] = count
                changed = True
                print(f"{name}={count} (baseline {baseline} -> {count}) LOWERED")
            else:
                print(f"{name}={count} (baseline {baseline}, delta {delta}) LOWER: commit it with `python3 scripts/forge/ratchet.py update {name}`")
        else:
            print(f"{name}={count} (baseline {baseline}, delta 0) ok")

    # The file records exactly what was printed: every LOWERED and `baseline set` entry is written even when another
    # ratchet grew or failed (that one keeps its baseline, so nothing is ever raised).
    if mode == "update" and changed:
        write_baselines(baseline_path, baselines)
    return 1 if failed else 0


def rebase(profile_path: str) -> int:
    """Take the counts of the source repository's integration state as the baselines; return the exit code."""
    repo = repo_of(profile_path)
    try:
        loaded = configured_ratchets(profile_path)
        if loaded is None:
            print(UNSET)
            return 0
        ratchets, baseline_file = loaded
        path = os.path.join(repo, baseline_file)
        baselines = read_baselines(path)
        source = quality_profile.source_root(repo)
        ref = quality_profile.source_ref(quality_profile.load(profile_path), repo)
        if not ref:
            raise RatchetError("rebase needs sourceIntegrationRef or integrationRef in the quality profile")
        head = git_read.text(source, "rev-parse", "HEAD").strip()
        tip = git_read.commit(source, ref)
        if git_read.text(source, "status", "--porcelain").strip():
            raise RatchetError(f"rebase: {source} has uncommitted changes")
        if git_read.text(source, "rev-list", "--count", f"{ref}..HEAD").strip() != "0":
            raise RatchetError(f"rebase: {source} has commits that are not on {ref}; their growth must not become the baseline")
        if head != tip:
            raise RatchetError(f"rebase: {source} is behind {ref}; bring it up to date first")
        counts = {entry["name"]: measure(entry["countCommand"], repo) for entry in ratchets}
    except quality_profile.MissingProfile:
        print(f"ratchet: {quality_profile.MISSING}")
        return 0
    except (quality_profile.ProfileError, RatchetError, git_read.GitError, subprocess.TimeoutExpired) as exc:
        print(f"ratchet: {exc}", file=sys.stderr)
        return 2
    for name, count in counts.items():
        old = baselines.get(name)
        word = "NEW" if old is None else "RAISED" if count > old else "LOWERED" if count < old else "same"
        print(f"{name}={count} (baseline {'-' if old is None else old}) {word}")
    if counts != baselines:
        write_baselines(path, {**baselines, **counts}, {"sourceSha": head, "sourceIntegrationRef": ref, "sourceIntegrationSha": tip})
    return 0


def added_lines(source: str, rev: str, path: str) -> set[int]:
    """Line numbers of `path` (relative to the source root `source`) added since `rev`, read with git in the source
    root: an untracked file has every line added, a file deleted since `rev` none. Raise RatchetError when the path is
    neither in the source repository nor in its working tree, GitError when the diff fails."""
    if git_read.try_text(source, "ls-files", "--error-unmatch", "--", path) is not None:
        return set(git_read.added(source, rev, pathspecs=[path]).lines.get(os.path.normpath(path), {}))
    full = os.path.join(source, path)
    if os.path.isfile(full):
        return set(range(1, len(git_read.file_lines(full) or []) + 1))
    if git_read.try_text(source, "cat-file", "-e", f"{rev}:./{path}") is not None:
        return set()
    raise RatchetError(f"{path}: not in the source repository {source} at {rev} nor in its working tree")


def known_file(source: str, path: str, rev: str | None) -> bool:
    """Whether `path` is in the working tree of the source root, in its index, or at `rev` (default HEAD)."""
    return (os.path.lexists(os.path.join(source, path))
            or git_read.try_text(source, "ls-files", "--error-unmatch", "--", path) is not None
            or git_read.try_text(source, "cat-file", "-e", f"{rev or 'HEAD'}:./{path}") is not None)


def parse_group(line: str) -> tuple[int, int, list[tuple[str, int, int]]] | None:
    """`<copies> <lines> <file>:<start>-<end> ...` as (copies, lines, regions); None for a line of another shape."""
    parts = line.split()
    if len(parts) < 3 or not parts[0].isdigit() or not parts[1].isdigit():
        return None
    regions = []
    for token in parts[2:]:
        name, _, span = token.rpartition(":")
        first, _, last = span.partition("-")
        if not name or not first.isdigit() or not last.isdigit():
            return None
        regions.append((name, int(first), int(last)))
    return int(parts[0]), int(parts[1]), regions


def copies(names: list[str], profile_path: str, files: list[str], minimum: int, since: str | None,
           fail: bool) -> int:
    """List the copy groups with at least `minimum` copies that have a copy in one of `files` (see the usage)."""
    try:
        loaded = configured_ratchets(profile_path)
        if loaded is None:
            print(UNSET)
            return 0
        ratchets, _ = loaded
    except quality_profile.MissingProfile:
        print(f"ratchet: {quality_profile.MISSING}")
        return 0
    except (quality_profile.ProfileError, RatchetError) as exc:
        print(f"ratchet: {exc}", file=sys.stderr)
        return 2
    repo = repo_of(profile_path)
    try:
        source = quality_profile.source_root(repo)
        # The given files are relative to the source root (a `<SOURCE_ROOT>/` prefix is accepted).
        wanted = [quality_profile.source_path(os.path.normpath(f), repo) for f in files]
    except quality_profile.ProfileError as exc:
        print(f"ratchet: {exc}", file=sys.stderr)
        return 2
    unknown = [path for path in wanted if not known_file(source, path, since)]
    if unknown:
        print(f"ratchet: not in the source repository {source} nor in its working tree: {', '.join(unknown)}; "
              "correct the path, or leave out a file that does not exist yet", file=sys.stderr)
        return 2
    selected = [e for e in ratchets if e.get("groupsCommand") and (not names or e["name"] in names)]
    if not selected:
        print("ratchet: no ratchet with a groupsCommand selected", file=sys.stderr)
        return 2
    added_cache: dict[str, set[int]] = {}
    listed = 0
    missed: list[str] = []
    for entry in selected:
        try:
            lines = output_lines("groups", entry["groupsCommand"], repo)
        except (RatchetError, subprocess.TimeoutExpired) as exc:
            print(not_measured(entry["name"], exc))
            missed.append(entry["name"])
            continue
        for line in lines:
            group = parse_group(line)
            if group is None or group[0] < minimum:
                continue
            hits = [(path, first, last) for name, first, last in group[2]
                    for path in wanted if path == name or path.endswith("/" + name) or name.endswith("/" + path)]
            if not hits:
                continue
            marker = ""
            if since:
                fresh = False
                for path, first, last in hits:
                    if path not in added_cache:
                        try:
                            added_cache[path] = added_lines(source, since, path)
                        except (RatchetError, git_read.GitError) as exc:
                            print(f"ratchet: {exc}", file=sys.stderr)
                            return 2
                    known = added_cache[path]
                    fresh = fresh or any(first <= n <= last for n in known)
                if not fresh:
                    continue
                marker = " added"
            listed += 1
            print(f"{entry['name']} copies={group[0]} lines={group[1]}{marker} "
                  + " ".join(f"{n}:{a}-{b}" for n, a, b in group[2]))
    scope = f"; lines added since {since}" if since else ""
    print(f"copies: {listed} group(s) with >= {minimum} copies in the {len(wanted)} given file(s){scope}"
          + (f"; not measured: {', '.join(missed)}" if missed else ""))
    return 1 if missed or fail and listed else 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("mode", choices=["check", "update", "rebase", "report", "copies"])
    parser.add_argument("names", nargs="*", help="ratchet names (default: all)")
    parser.add_argument("--profile", default=quality_profile.DEFAULT_PROFILE)
    parser.add_argument("--previous", help="report: the previous audit report, whose Structure section holds the counts")
    parser.add_argument("--locations", type=int, default=DEFAULT_LOCATIONS, help="report: locations shown per ratchet")
    parser.add_argument("--files", nargs="+", default=[], help="copies: the files a plan or a diff touches")
    parser.add_argument("--min-copies", type=int, default=2, help="copies: the smallest group listed (default 2)")
    parser.add_argument("--added-since", help="check: hold a count above its baseline against the lines added since this revision; "
                        "copies: keep the groups whose copy in a given file has lines added since it")
    parser.add_argument("--fail", action="store_true", help="copies: exit 1 when any group is listed")
    args = parser.parse_args(argv)
    if args.mode == "copies":
        if not args.files:
            parser.error("copies needs --files")
        return copies(args.names, args.profile, args.files, max(args.min_copies, 2), args.added_since, args.fail)
    if args.files or args.fail:
        parser.error("--files and --fail are valid only with copies")
    if args.added_since is not None and args.mode != "check":
        parser.error("--added-since is valid only with check and copies")
    if args.added_since == "":  # a variable that is empty, not an option left out
        parser.error("--added-since needs a commit")
    if args.mode == "report":
        return report(args.names, args.profile, args.previous, max(args.locations, 0))
    if args.previous:
        parser.error("--previous is valid only with report")
    if args.mode == "rebase":
        if args.names:
            parser.error("rebase takes every ratchet")
        return rebase(args.profile)
    return run(args.mode, args.names, args.profile, args.added_since)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
