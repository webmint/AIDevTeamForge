#!/usr/bin/env python3
"""The rules and the borders of a step of a light task (`/frg:light`), read from its page `light-plan.md` (Forge-owned).

Usage:
  python3 scripts/forge/light-step.py rules specs/<directory> [<step>]
      Writes `.claude/.gate-logs/<directory>-rules.md`: the project's rules for the files of the whole plan (`rules-for.py`), the test
      rules, the implementer rules and "Existing types", in a wrapper project the rules for the source repository too.
      With a step: the same file, when it holds every rule for the files of that step (always, unless the rules are
      over the limit of `rules-for.py`); otherwise `<directory>-rules-<step>.md`. Prints the path, the size, whether it has
      to be read again, and the line ranges that one call of the Read tool takes. Made anew at every call. The first time it
      also says when no section of the constitution names its files and the rules are more than an agent gets.
  python3 scripts/forge/light-step.py check specs/<directory>
      Compares what differs from the page's **Base**, committed or not, with the files of the APPROVED plan: the first
      committed page of the last run of commits whose **Status** is `Approved` (with one date) or `Complete`. The history is
      that of the page's present path: after a renaming of the folder the first commit there counts, not the older approval. A later entry under Files is
      an addition; a line under "## Departures" that names it (whole paths, a folder or a pattern) gives its reason. Prints
      `planned: <n> files, changed: <m> files (<p> product files), <k> added lines`, what it compared with, a line for the
      additions of each reason, a line per file outside and per line of Files it cannot read. Not counted: Forge's records
      and scripts, `docs/`, and the files under **Not mine**. The squash takes the approved page out of the history: run
      it before.

`unproven` is what the close still lacks; `wip-commits.py` asks for it before the squash (`status` shows it). `review.md` has to
cover the product code of HEAD, and of the checks that ran through `gate.sh` on the code as it stands at least one, and the last
one of each name, has to have passed. What cannot be so, or the user does not want, is said in the committed `summary.md` under
"### Checks not run", in one of three lines, each with its reason: `- Final review: ...`, `- After the review: <files>: ...`,
`- Checks: <names of failed ones>: ...`. It cannot see which checks the project needs, nor whether a reason is true.

The plan's files stand under `## Files`, in a plan of several steps below headings `### Step <n>: ...`: `- `, one or more
whole paths with commas between them, `(new | changed)`, ` - ` and what changes. A path may be a folder (`src/x/`), a
pattern (`src/**/*.ts`), a choice (`src/{a,b}.ts`) or hold a part not known yet (`<timestamp>_x.sql`). In a wrapper project
they are written from the workspace or from the source repository.

Exit codes: 0 done; 1 files outside the plan, or a line of it that cannot be read; 2 bad input or git failed. Python 3.9+, standard library only.
"""
from __future__ import annotations

import argparse
import importlib
import os
import re
import subprocess
import sys
from typing import Dict, Iterable, List, Optional, Tuple

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import git_read  # noqa: E402  (sibling modules; path set above)
import quality_profile  # noqa: E402

code_state = importlib.import_module("code-state")
delivered = importlib.import_module("delivered-sizes")
rules_for = importlib.import_module("rules-for")
COMMANDS = os.path.join(".claude", "commands")
SHARED = (("_test-rules.md", None), ("_implement-pipeline.md", "Implementer Rules"), ("_plan-checks.md", "Existing types"))
BESIDES = re.compile(r"(^|/)(migrations?|scripts)/", re.IGNORECASE)  # no product files on the scale of `_door.md`
MARK = re.compile(r"\s\((?:new|changed|deleted|removed|moved|renamed|generated)\b[^)]*\)")
SECOND = re.compile(r"(?:\w\.\w+|/|\*)`?" + MARK.pattern)  # a path with its mark, where only words are expected
PIECE = re.compile(r"`([^`]+)`|((?:\{[^{}]*\}|[^\s,;`{}])+)")
PART_CHARS = 50000  # one call of Read takes 25,000 tokens
WORD = re.compile(r"(?i)^(?:\*\*)?(final review|after the review|checks)(?:\*\*)?[ \t]*:(?:\*\*)?(.*)$", re.S)
NO_CHECKS = ("ratchet", "pr-ci", "pr-check")  # names that `gate.sh` gets for something else than a check of this code
TOKEN_CHARS = 2.5  # measured on such a file: 130,000 characters were 51,000 tokens


class Problem(Exception):
    """Bad input; the text says what to do."""


def read(path: str) -> str:
    try:
        with open(path, encoding="utf-8") as handle:
            return handle.read()
    except (OSError, UnicodeDecodeError) as error:
        raise Problem(f"cannot read {path}: {error}") from error


def section(text: str, title: str, level: str = "##") -> str:
    """The section with this heading (a prefix is enough: `Step 2`), without the heading's own line; "" when missing."""
    found = None  # the last one: the ticket's own words stand above the plan and may hold the same heading
    for found in re.finditer(rf"(?m)^{level} {re.escape(title)}(?!\w).*$", text):
        pass
    if not found:
        return ""
    rest = text[found.end():]
    end = re.search(rf"(?m)^#{{1,{len(level)}}} ", rest)
    return rest[:end.start()] if end else rest


def field(text: str, name: str) -> str:
    found = re.search(rf"(?m)^\*\*{name}\*\*:[ \t]*(.*)$", text)
    return found.group(1).strip() if found else ""


def entries(text: str) -> "List[Tuple[str, List[str], str]]":
    """(the line, its paths, what in it is no path) of each item. The paths stand before the dash; a word there that is none, a
    bare name after a whole path, or a second entry after the dash makes the line one that cannot be read whole."""
    items: List[str] = []
    for line in text.splitlines():
        if re.match(r"\s*[-*+] ", line):
            items.append(line.strip()[2:])
        elif items and line.startswith((" ", "\t")) and line.strip():
            items[-1] += " " + line.strip()
        elif re.search(r"\w/[\w*{<]", line) and not line.startswith(("#", "<!--")):
            items.append(line.strip())
    found = []
    for item in items:
        quoted = re.sub(r"`[^`]*`", lambda m: "x" * len(m.group()), item)
        end = re.search(r"\s(?:\u2014|\u2013|-{1,2})\s|:(?=\s|$)", quoted)
        head, tail = (item[:end.start()], item[end.end():]) if end else (item, "")
        pieces = [(m.group(1) or m.group(2).rstrip(":."), bool(m.group(1))) for m in PIECE.finditer(MARK.sub(" ", " " + head))]
        paths, rest = [], ["a second entry"] if SECOND.search(tail) else []
        for piece, in_quotes in pieces:
            looks = "/" in piece or "*" in piece or re.search(r"\w\.\w+$", piece) or in_quotes or len(pieces) == 1
            if looks and piece != "none" and ("/" in piece or not any("/" in path for path in paths)):
                paths += rules_for.expand(re.sub(r"<[^<>/]+>", "*", piece))
            elif piece not in ("and", "&", "+", "none"):
                rest.append(piece)
        if paths or rest:
            found.append((item, paths, " ".join(rest)))
    return found


def files_of(page: str, step: str = "") -> str:
    """The text under Files, or of one step of it."""
    files = section(page, "Files")
    return (section(files, f"Step {step}", "###") or ("" if re.search(r"(?m)^### Step ", files) else files)) if step else files


def planned(page: str, step: str = "") -> List[str]:
    """The paths of the plan, or of one step of it."""
    paths = [path for _, some, _ in entries(files_of(page, step)) for path in some]
    if not paths:
        raise Problem(f"the page names no files for step {step}" if step else "the page names no files under ## Files")
    return paths


def unread(page: str) -> List[str]:
    """What to say about each line of Files that is not read whole."""
    return [f"cannot read under ## Files ({rest}): {line} -> whole paths, then the dash and what changes; one entry a line; "
            "a file of the top folder on a line of its own"
            for line, _, rest in entries(files_of(page)) if rest]


def approved(project: str, directory: str) -> "Tuple[str, str]":
    """(commit, page) of the version the user said yes to: the oldest of the newest run of approved pages with one date. A
    second yes of the same day is seen only when the page was committed as `Open` in between."""
    found, day = ("", ""), ""
    path = f"./{directory}/light-plan.md"
    for commit in git_read.text(project, "log", "--format=%h", "--", path).split():
        page = git_read.try_text(project, "show", f"{commit}:{path}") or ""
        status = field(page, "Status")
        dates = re.findall(r"\d{4}-\d\d-\d\d", status)
        if status.startswith(("Approved", "Complete")) and not (day and dates and dates[-1] != day):
            found, day = (commit, page), day or (dates[-1] if dates else "")
        elif found[0]:
            break
    return found


def in_source(path: str, root: str) -> str:
    """A path of the page, relative to the repository of the code."""
    path = path.removeprefix("./")
    return path.removeprefix(root + "/") if root != "." else path


def is_named(text: str, name: str, root: str) -> bool:
    """Whether the text names this file as a whole; in a wrapper project from the workspace or from the source."""
    names = [name] if root == "." else [name, f"{root}/{name}"]
    return any(re.search(rf"(?:^|[\s,;`\"'(]){re.escape(each)}(?=[.:)]*(?:[\s,;`\"']|$))", text) for each in names)


def selected(project: str, files: List[str]) -> str:
    """The rules of the constitution and of the area documents for these files."""
    done = subprocess.run([sys.executable, os.path.join(project, "scripts", "forge", "rules-for.py"), "select", "--files", *files],
                          cwd=project, capture_output=True, text=True)
    if done.returncode:
        raise Problem(f"rules-for.py: {done.stderr.strip()}")
    return done.stdout


def rule_lines(block: str) -> "set[str]":
    """The lines from the first section on, without the note above them on what was picked."""
    found = re.search(r"(?m)^#{2,6} (?!Project rules)", block)
    return set(block[found.start():].splitlines()) if found else set()


def write_rules(project: str, directory: str, page: str, step: str) -> str:
    whole = selected(project, planned(page))
    chosen = selected(project, planned(page, step)) if step else whole
    beyond = rule_lines(chosen) - rule_lines(whole)
    parts = [chosen if beyond else whole]
    for name, title in SHARED:
        text = read(os.path.join(project, COMMANDS, name))
        parts.append(f"## {title}\n{section(text, title)}" if title else text)
    if quality_profile.source_root(project) != project:
        parts.append(read(os.path.join(project, COMMANDS, "_source-repo.md")))
    folder = os.path.join(".claude", ".gate-logs")
    os.makedirs(os.path.join(project, folder), exist_ok=True)
    target = os.path.join(folder, f"{os.path.basename(directory)}-rules{'-' + step if beyond else ''}.md")
    path = os.path.join(project, target)
    first = not any(name.startswith(f"{os.path.basename(directory)}-rules") for name in os.listdir(os.path.dirname(path)))
    before = rule_lines(read(path)) if os.path.isfile(path) else set()
    text = "\n\n".join(part.strip() for part in parts) + "\n"
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)
    end = "read it to its end"
    if step and not beyond:
        end = f"it holds every rule for step {step}" + (f" and has new ones: {end}" if rule_lines(text) - before else
              f": {end}, unless you have done so in this session since the last compaction")
    said = f"{target}: {text.count(chr(10))} lines, about {round(len(text) / TOKEN_CHARS / 1000)}k tokens; {end}"
    ranges = in_parts(text)
    said += "" if len(ranges) == 1 else f"\nin parts, by line: {', '.join(ranges)}"
    constitution = os.path.join(project, "constitution.md")
    hint = first and os.path.isfile(constitution) and rules_for.unscoped(
        rules_for.parse(read(constitution), project), rules_for.token_limit(os.environ))
    return f"{said}\ntell the user once, with your next message: {hint}" if hint else said


def in_parts(text: str) -> List[str]:
    """The line ranges that one call of Read takes each."""
    ranges, start, size, number = [], 1, 0, 0
    for number, line in enumerate(text.splitlines(keepends=True), 1):
        if size and size + len(line) > PART_CHARS:
            ranges.append(f"{start}-{number - 1}")
            start, size = number, 0
        size += len(line)
    return [*ranges, f"{start}-{number}"]


def check(project: str, directory: str, page: str) -> int:
    repo = quality_profile.source_root(project)
    root = os.path.relpath(repo, project).replace(os.sep, "/")
    base = field(page, "Base").strip("`").split(" ")[0]
    if not base or git_read.try_text(repo, "rev-parse", "--verify", "--quiet", f"{base}^{{commit}}") is None:
        raise Problem(f"**Base** of the page is no commit of {root}: {base or 'missing'}")
    paths = code_state.code_paths(project, repo)
    if repo == project:
        paths += [":(exclude)docs", ":(exclude)scripts/forge"]
    names = {*git_read.changed_paths(repo, base, "--", *paths), *git_read.untracked(repo, *paths)}
    changed = {in_source(name, root) for name in names}
    changed |= beside(repo, base) if repo == project else set()
    changed -= not_mine(project, page, root, changed)
    commit, agreed = approved(project, directory)
    plan = [in_source(path, root) for path in planned(agreed or page)]
    more = sorted(name for name in changed if not rules_for.matches(plan, [name]))
    reasons = [(line, [in_source(path, root) for path in paths]) for line, paths, _ in entries(section(page, "Departures"))]
    added: "dict[str, List[str]]" = {}
    for name in more:
        reason = next((line for line, paths in reasons if is_named(line, name, root) or rules_for.matches(paths, [name])), "")
        added.setdefault(reason, []).append(name)
    outside = added.pop("", [])
    binding = os.path.join(project, ".claude", quality_profile.BINDING_NAME)
    generated = (quality_profile.load(binding) if os.path.isfile(binding) else {}).get("generatedDirs") or []
    product = sum(delivered.is_product(name, generated) and not BESIDES.search(name) for name in changed)
    print(f"planned: {len(plan)} files, changed: {len(changed)} files ({product} product files), {added_lines(repo, base, changed, root)} added lines")
    print(f"compared with the plan approved in {commit}" if agreed else "no approved plan is committed: compared with the page as it stands")
    for reason, names in added.items():
        print(f"added since the approval: {reason if len(names) == 1 and reason.startswith(names[0]) else ', '.join(names) + ' <- ' + reason}")
    for name in outside:
        print(f"outside the plan: {name}")
    lines = unread(page)
    print(*lines, sep="\n", end="\n" if lines else "")
    return 1 if outside or lines else 0


def not_mine(project: str, page: str, root: str, changed: "Iterable[str]") -> "set[str]":
    """Those of these files that the page calls the user's: named from the project, or from the top of the repository as
    `git status` does."""
    theirs, inside, found = field(page, "Not mine"), git_read.text(project, "rev-parse", "--show-prefix").strip(), set()
    folders = [in_source(quoted or plain, root) for quoted, plain in re.findall(r"[\"`]([^\"`]+/)[\"`]|([^\s,;`\"']+/)(?=[\s,;`\"']|$)", theirs)]
    for name in changed:
        names = {name, os.path.normpath(os.path.join(inside, name)).replace(os.sep, "/")} if inside else {name}
        if any(is_named(theirs, each, root) or each.startswith(tuple(folders)) for each in names):
            found.add(name)
    return found


def is_light(project: str, directory: str) -> bool:
    """Whether the directory is a task that `/frg:light` closes: not handed over to the full path, declined or divided."""
    folder = os.path.join(project, directory)
    if not os.path.isfile(os.path.join(folder, "light-plan.md")) or os.path.exists(os.path.join(folder, "tasks")):
        return False
    page = read(os.path.join(folder, "light-plan.md"))
    return not field(page, "Status").startswith(("Full path", "Declined")) and not field(page, "Scope").startswith("divided")


def words(project: str, directory: str) -> "Dict[str, List[str]]":
    """What the committed summary says about checks that did not run: the kind of line -> what follows its colon."""
    path = f"{directory}/summary.md"
    text = git_read.try_text(project, "show", f"HEAD:./{path}") or ""
    found: "Dict[str, List[str]]" = {}
    for item in re.split(r"(?m)^[-*+] +", section(text, "Checks not run", "###"))[1:]:
        said = WORD.match(item.strip())
        if said and re.search(r"[^\W\d_]{2}", said.group(2)):
            found.setdefault(said.group(1).lower(), []).append(" ".join(said.group(2).split()))
    return found


def last_runs(project: str, base: str) -> "Dict[str, Tuple[bool, Optional[List[str]]]]":
    """name of a check -> (its last run passed, the product files changed since; None: unknown), of the runs since `base`."""
    repo, seen, runs = quality_profile.source_root(project), {}, {}
    try:
        with open(os.path.join(os.environ.get("FORGE_LOG_DIR") or os.path.join(project, ".claude", ".gate-logs"), "gate-timing.tsv"),
                  encoding="utf-8", errors="replace") as handle:
            rows = [line.rstrip("\n").split("\t") for line in handle]
    except OSError:
        return {}
    for row in rows:
        if len(row) == 9 and row[7] != "-" and row[2] not in NO_CHECKS:
            runs[row[2]] = row
    found = {}
    for name, row in runs.items():
        if base and git_read.try_text(repo, "merge-base", "--is-ancestor", base, row[7]) is None:
            continue
        key = (row[7], row[8])
        if key not in seen:
            seen[key] = code_state.changed_since_snapshot(project, *key)
        found[name] = (row[6] == "0", seen[key])
    return found


def unproven(project: str, directory: str) -> "Tuple[List[str], List[str]]":
    """(what the close still lacks, what to know about the checks) of a light task."""
    page = read(os.path.join(project, directory, "light-plan.md"))
    repo = quality_profile.source_root(project)
    root = os.path.relpath(repo, project).replace(os.sep, "/")
    base = field(page, "Base").strip("`").split(" ")[0]
    base = base if base and git_read.try_text(repo, "rev-parse", "--verify", "--quiet", f"{base}^{{commit}}") is not None else ""
    said, lacks, notes = words(project, directory), [], []
    place = f'under "### Checks not run" of {directory}/summary.md'
    review = os.path.join(project, directory, "review.md")
    if "final review" not in said:
        why, names = code_state.changed_after_review(project, review, base) if os.path.isfile(review) else ("there is no review.md", [])
        for text in said.get("after the review", []):
            some = [in_source(path, root) for _, paths, _ in entries("- " + text) for path in paths]
            names = [name for name in names if not is_named(text, name, root) and not (some and rules_for.matches(some, [name]))]
        if why:
            lacks.append(f"the final review does not cover this code: {why}. Run it (`/frg:light` Step 5). Only when it cannot run, or the user said "
                         f"that it is not wanted: `- Final review: <not run, and why>` {place}")
        elif names:
            lacks.append(f"changed after the final review: {', '.join(names)}. `/frg:light` Step 5 says when the review runs once more. No review is "
                         f"due any more: `- After the review: <these files>: <what changed; nobody else has read it>` {place}")
    runs = last_runs(project, base)
    fresh = {name: passed for name, (passed, changed) in runs.items()
             if changed is not None and not set(changed) - not_mine(project, page, root, changed)}
    stale = [f"{name} ({'passed' if passed else 'failed'})" for name, (passed, _) in runs.items() if name not in fresh]
    checks = " ".join(said.get("checks", []))
    failed = [name for name, passed in fresh.items() if not passed and not re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", checks)]
    touched = git_read.changed_paths(repo, base, "HEAD", "--", *code_state.product_paths(project, repo)) if base else True
    if failed:
        lacks.append(f"failed on the code as it stands: {', '.join(failed)}. Repair it and run it again under the same name; it cannot pass, for a "
                     f"reason outside this change: `- Checks: {', '.join(failed)}: <why>` {place}")
    elif touched and not any(fresh.values()) and not checks:
        lacks.append("no check has passed on the code as it stands. Run those of `/frg:light` Step 4 through `scripts/forge/gate.sh`. The project has "
                     f"none, or they cannot run here: `- Checks: <why none ran>` {place}")
    passed = [name for name, good in fresh.items() if good]
    if passed or stale:
        notes.append(f"checks on the code as it stands: {', '.join(passed) or 'none'} passed" + (f"; last run on earlier code: {', '.join(stale)}" if stale else ""))
    return lacks, notes


def beside(project: str, base: str) -> "set[str]":
    """Changed files of a larger repository beside the folder that holds the project."""
    inside = git_read.text(project, "rev-parse", "--show-prefix").strip()
    if not inside:
        return set()
    top = os.path.normpath(os.path.join(project, *[".."] * inside.rstrip("/").count("/"), ".."))
    names = {*git_read.changed_paths(top, base), *git_read.untracked(top)}
    return {os.path.relpath(os.path.join(top, name), project).replace(os.sep, "/") for name in names if not name.startswith(inside)}


def added_lines(repo: str, base: str, names: "set[str]", root: str) -> int:
    count = 0
    for line in git_read.text(repo, "-c", "core.quotepath=off", "diff", "--no-renames", "--numstat", base).splitlines():
        added, _, name = line.split("\t", 2)
        count += int(added) if in_source(name, root) in names and added.isdigit() else 0
    for name in git_read.untracked(repo):
        if in_source(name, root) in names:
            count += len(git_read.file_lines(os.path.join(repo, name)) or [])
    return count


def main() -> int:
    parser = argparse.ArgumentParser(description="Rules and borders of a step of a light task.")
    parser.add_argument("what", choices=("rules", "check"))
    parser.add_argument("directory", help="specs/<directory>")
    parser.add_argument("step", nargs="?", default="")
    parser.add_argument("--project", default=quality_profile.REPO, help=argparse.SUPPRESS)
    args = parser.parse_args()
    try:
        project = os.path.abspath(args.project)
        page = read(os.path.join(project, args.directory.rstrip("/"), "light-plan.md"))
        if args.what == "check":
            return check(project, args.directory.rstrip("/"), page)
        print(write_rules(project, args.directory.rstrip("/"), page, args.step), *unread(page), sep="\n")
        return 0
    except (Problem, git_read.GitError, quality_profile.ProfileError) as error:
        print(f"light-step: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
