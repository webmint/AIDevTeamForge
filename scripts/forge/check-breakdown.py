#!/usr/bin/env python3
"""The mechanical part of the breakdown-gate: do the task files, the task index and the spec's criteria fit together?

Usage: python3 scripts/forge/check-breakdown.py specs/<feature>

Reads `spec.md`, `tasks/README.md` and `tasks/NNN-*.md`, prints one line per result and writes the same text to
`gates/breakdown-check.txt`. `/frg:breakdown` corrects each `FAIL`; the breakdown-gate's reviewer gets the file and decides
each `cannot tell`. Results are named by what they check, items of `.claude/checklists/breakdown-gate.md`:
  index         the Task Index and the task files name the same tasks, agents and dependencies; no number is used twice
  criteria      every criterion of the spec is in some task's `**Spec criteria**`, and no task names one the spec lacks
  dependencies  every dependency exists and has a lower number than its task, so the order has no cycle
  waves         every task is in one wave; a wave holds up to 4 consecutive tasks, and the waves follow the numbers; no
                dependency runs in a later wave; a task with a review checkpoint starts its wave, and so does one that depends on two or more tasks of which none depends on
                another; a High risk task ends its wave; two tasks of a wave name the same file only when one depends on the other
  agents        every task's agent has a file in `.claude/agents/`
It judges no text: whether a Done When proves a criterion, whether Expects and Produces fit, or whether the agent is the
right one stays with the reviewer. What it cannot read for certain (a criterion of which the tasks name only parts, a field in
another form, a task with many files that does not end its wave) is a `cannot tell` line, never a guess.

Exit codes: 0 no FAIL; 1 at least one FAIL; 2 no such feature, or a file cannot be read or written; an earlier result is
removed then too.
Python 3.9+, standard library only.
"""
from __future__ import annotations

import argparse
import glob
import os
import posixpath
import re
import sys
from typing import Dict, List, NamedTuple, Optional, Sequence, Set, Tuple

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import quality_profile  # noqa: E402  (sibling module; path set above)
import spec_lint  # noqa: E402
import spec_refs  # noqa: E402

WAVE_SIZE = 4
TASK_FILES = 3  # more files than this make a task "large" for the wave rule, which a reader decides
DASH = r"\s*(?:-|–|—|\.\.\.?|to)\s*"
TEST_FILE = re.compile(r"(^|/)(tests?|__tests__|e2e|specs?)/|[._-](test|spec)s?\.|(^|/)test_|package(-lock)?\.json$|[.-]lock(\.\w+)?$")


class Task(NamedTuple):
    number: int
    name: str  # the file name
    fields: Dict[str, str]
    files: Optional[Set[str]]  # None: no readable Files table


class Report:
    def __init__(self) -> None:
        self.failed: List[str] = []
        self.open: List[str] = []

    def fail(self, item: str, text: str) -> None:
        self.failed.append(f"FAIL {item} {text}")

    def unsure(self, item: str, text: str) -> None:
        self.open.append(f"cannot tell {item} {text}")


# --- reading ---------------------------------------------------------------------------------------------------------

def plain(text: str) -> str:
    """A cell or field without links, code marks, bold marks and a trailing remark in brackets."""
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    return re.sub(r"\s*\([^()]*\)", "", text.replace("`", "").replace("**", "")).strip().rstrip(".")


def numbers(text: str) -> Optional[List[int]]:
    """The task numbers of `001, 003–005`; [] for none; None when the text says something else."""
    if re.search(r"(?<!\])\([^()]*\d", text):  # `None (task 003 is Complete)`: the remark changes the meaning
        return None
    text = re.sub(r"(?i)\btasks?\b", " ", plain(text)).strip()
    if re.fullmatch(r"(?i)none|-|–|—", text):
        return []
    found: List[int] = []
    for part in re.split(r"\s*(?:,|;|&|\+|\band\b)\s*", text):
        single = re.fullmatch(r"T?(\d+)", part.strip())
        span = re.fullmatch(rf"T?(\d+){DASH}T?(\d+)", part.strip())
        if single:
            found.append(int(single.group(1)))
        elif span and int(span.group(1)) <= int(span.group(2)):
            found += range(int(span.group(1)), int(span.group(2)) + 1)
        else:
            return None
    return found


class Named(NamedTuple):
    whole: Set[int]
    parts: Dict[int, Set[str]]  # criterion -> what the field says of it: a letter, a remark in brackets, words
    unread: List[str]


def first_word(text: str, words: Sequence[str]) -> Optional[str]:
    """`high` for `High`, `High — data loss`, `High: data`; None when the text does not begin with one of the words."""
    found = re.match(r"\W*([A-Za-z]+)", plain(text))
    word = found.group(1).lower() if found else ""
    return word if word in words else None


def file_path(text: str) -> str:
    """`app/(auth)/a.ts` for `./app/(auth)/a.ts`, `app/(auth)/a.ts:10` and `app/(auth)/a.ts (new)`. Brackets inside a path
    are part of it."""
    text = text.strip().replace("`", "")
    text = re.sub(r"\s+\((?:[^()]|\([^()]*\))*\)$", "", text)  # a remark behind the marks: `**a.ts** (new)`
    text = re.sub(r"^\*\*(.*)\*\*$", r"\1", re.sub(r"^\[(.*)\]\([^()]*\)$", r"\1", text))
    text = re.sub(r"\s+\(.*\)$", "", text)
    return posixpath.normpath(re.sub(r"(:\d+(-\d+)?)+$", "", text))


def named_criteria(text: str) -> Named:
    """What a `**Spec criteria**` value names. `AC-4 (unit level)` and `AC-4a` are a part of AC-4."""
    found = Named(set(), {}, [])
    if re.match(r"(?i)\s*none\b", text):
        return found
    remarks: List[str] = []

    def keep(match: "re.Match[str]") -> str:
        remarks.append(match.group(0))
        return f"\x01{len(remarks) - 1}\x01"

    text = re.sub(r"\([^()]*\)", keep, re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text.replace("`", "").replace("**", "")))
    last: Optional[int] = None
    for part in re.split(r"\s*(?:,|;|/|&|\+|\band\b)\s*", text.strip().rstrip(".")):
        shown = re.sub(r"\x01(\d+)\x01", lambda match: remarks[int(match.group(1))], part).strip()
        if not shown:  # `AC-1, and AC-2`
            continue
        remark = "".join(remarks[int(number)] for number in re.findall(r"\x01(\d+)\x01", part))
        words = re.sub(r"\x01\d+\x01", "", part).strip()
        single = re.fullmatch(r"(?:AC-)?(\d+)([a-z]?)", words)
        span = re.fullmatch(rf"(?:AC-)?(\d+){DASH}(?:AC-)?(\d+)", words)
        ids = [int(number) for number in re.findall(r"\bAC-(\d+)", words)]
        if single and not single.group(2) and not remark:
            found.whole.add(int(single.group(1)))
        elif span and int(span.group(1)) <= int(span.group(2)) and not remark:
            found.whole.update(range(int(span.group(1)), int(span.group(2)) + 1))
        elif single:
            found.parts.setdefault(int(single.group(1)), set()).add((single.group(2) + " " + remark).strip())
        elif not words and remark and last is not None:  # `AC-9 (i), (ii)`
            found.parts.setdefault(last, set()).add(remark)
        elif ids:
            for number in ids:
                found.parts.setdefault(number, set()).add(f"`{shown}`")
        else:
            found.unread.append(shown)
        last = int(single.group(1)) if single else ids[-1] if ids else last
    return found


def section(text: str, title: str) -> str:
    """The lines under a `## ` heading, without fenced blocks."""
    out: List[str] = []
    fence, inside = None, False
    for line in text.splitlines():
        new = spec_refs.fence_update(fence, line)
        fenced, fence = fence is not None or new is not None, new
        if fenced:
            continue
        if re.match(r"#{1,2}\s", line):
            inside = re.fullmatch(rf"##\s+(?:\d+\.\s*)?{re.escape(title)}\s*", line) is not None
        elif inside:
            out.append(line)
    return "\n".join(out)


def table(text: str) -> List[Dict[str, str]]:
    """The rows of the first table: header (lower case) -> cell."""
    header: List[str] = []
    rows: List[Dict[str, str]] = []
    for line in text.splitlines():
        if not line.strip().startswith("|"):
            if header:
                break
            continue
        cells = spec_lint._table_cells(line)
        if not header:
            header = [cell.lower() for cell in cells]
        elif not all(re.fullmatch(r":?-+:?", cell) for cell in cells):
            rows.append(dict(zip(header, cells)))
    return rows


def read_task(path: str) -> Task:
    text = spec_lint._read_text(path)
    head = re.split(r"(?m)^## ", text, maxsplit=1)[0]
    found = re.findall(r"(?m)^\*\*([^*]+)\*\*:[ \t]*(.*(?:\n(?!\*\*|#|[ \t]*$).*)*)", head)  # a long value goes on in the next line
    fields = {name.strip().lower(): " ".join(value.split()) for name, value in found}
    rows = table(section(text, "Files"))
    files = {file_path(row["file"]) for row in rows if row.get("file")} if rows else None
    return Task(int(os.path.basename(path).split("-")[0]), os.path.basename(path), fields, files)


# --- the checks ------------------------------------------------------------------------------------------------------

def label(number: int) -> str:
    return f"task {number:03d}"


def check_index(report: Report, tasks: Dict[int, Task], readme: str) -> None:
    rows = table(section(readme, "Task Index"))
    if not rows or "#" not in rows[0]:
        report.fail("index", "tasks/README.md has no Task Index table with a `#` column")
        return
    seen: Set[int] = set()
    for row in rows:
        listed = numbers(row["#"])
        if not listed or len(listed) != 1:
            report.unsure("index", f"row `{row['#']}` of the Task Index names no single task")
            continue
        number = listed[0]
        if number in seen:
            report.fail("index", f"{label(number)} has two rows in the Task Index")
        seen.add(number)
        task = tasks.get(number)
        if task is None:
            report.fail("index", f"{label(number)} is in the Task Index and has no task file")
            continue
        if "agent" in row and plain(row["agent"]) != plain(task.fields.get("agent", "")):
            report.fail("index", f"{label(number)}: agent `{plain(row['agent'])}` in the index, `{plain(task.fields.get('agent', ''))}` in the task file")
        if "depends on" in row:
            one, other = numbers(row["depends on"]), numbers(task.fields.get("depends on", ""))
            if one is not None and other is not None and set(one) != set(other):
                report.fail("index", f"{label(number)}: depends on `{row['depends on']}` in the index, `{task.fields.get('depends on')}` in the task file")
    for number in sorted(set(tasks) - seen):
        report.fail("index", f"{label(number)} has a file and no row in the Task Index")


def check_criteria(report: Report, tasks: Dict[int, Task], spec: str) -> None:
    defined, malformed = spec_lint.criteria(spec)
    for _, line, text in malformed:
        report.unsure("criteria", f"spec.md:{line} {text}")
    known = {int(name.split("-")[1]) for name in defined}
    whole: Set[int] = set()
    parts: Dict[int, Set[str]] = {}
    unread = False
    for number, task in sorted(tasks.items()):
        if not task.fields.get("spec criteria"):
            report.fail("criteria", f"{label(number)} has no `**Spec criteria**`")
            unread = True
            continue
        named = named_criteria(task.fields["spec criteria"])
        for text in named.unread:
            report.unsure("criteria", f"{label(number)}: `**Spec criteria**` also says `{text}`")
            unread = True
        whole |= named.whole
        for criterion, texts in named.parts.items():
            parts.setdefault(criterion, set()).update(f"{text} in {label(number)}" for text in texts)
        for criterion in sorted((named.whole | set(named.parts)) - known):
            if not malformed:
                report.fail("criteria", f"{label(number)} names AC-{criterion}, which spec.md does not define")
    lost = []
    for criterion in sorted(known - whole):
        if criterion in parts:
            report.unsure("criteria", f"AC-{criterion}: the tasks name only parts of it: {', '.join(sorted(parts[criterion]))}")
        elif unread:
            lost.append(f"AC-{criterion}")
        else:
            report.fail("criteria", f"AC-{criterion} is in no task's `**Spec criteria**`")
    if lost:
        report.unsure("criteria", f"{', '.join(lost)}: in no `**Spec criteria**` that could be read whole")


def check_dependencies(report: Report, tasks: Dict[int, Task]) -> Dict[int, Set[int]]:
    """The direct dependencies that could be read."""
    direct: Dict[int, Set[int]] = {}
    for number, task in sorted(tasks.items()):
        listed = numbers(task.fields.get("depends on", ""))
        if listed is None:
            report.unsure("dependencies", f"{label(number)}: `**Depends on**` reads `{task.fields.get('depends on', '(missing)')}`")
            continue
        direct[number] = set(listed)
        for other in sorted(direct[number]):
            if other not in tasks:
                report.fail("dependencies", f"{label(number)} depends on {label(other)}, which does not exist")
            elif other >= number:
                report.fail("dependencies", f"{label(number)} depends on {label(other)}, which does not come before it")
    return direct


def reaches(direct: Dict[int, Set[int]], start: int, goal: int) -> bool:
    todo, seen = [start], set()
    while todo:
        one = todo.pop()
        if one == goal:
            return True
        if one not in seen:
            seen.add(one)
            todo += direct.get(one, ())
    return False


def check_waves(report: Report, tasks: Dict[int, Task], direct: Dict[int, Set[int]], readme: str) -> None:
    rows = table(section(readme, "Waves"))
    if not rows or "tasks" not in rows[0]:
        report.fail("waves", "tasks/README.md has no Waves table with a `Tasks` column")
        return
    risks: Dict[int, str] = {}
    for row in table(section(readme, "Risk Assessment")):
        cell = row.get("task", "")
        if numbers(cell) == []:  # `none`
            continue
        titled = re.match(r"(?i)\W*(?:tasks?\s+)?T?(\d+)\b(?!\s*(?:,|;|&|\+|-|–|—|\.\.|and\b|to\b)\s*T?\d)", plain(cell))  # `001 types`
        listed = numbers(cell) or ([int(titled.group(1))] if titled else [])
        risk = first_word(row.get("risk", ""), ("high", "medium", "med", "low"))
        if not listed or risk is None:
            report.unsure("waves", f"the Risk Assessment row `{cell}` | `{row.get('risk', '')}` could not be read")
        for number in listed if risk else ():
            risks[number] = "high" if "high" in (risk, risks.get(number)) else risk
    for number, task in sorted(tasks.items()):
        if first_word(task.fields.get("review checkpoint", ""), ("yes", "no")) is None:
            report.unsure("waves", f"{label(number)}: `**Review checkpoint**` reads `{task.fields.get('review checkpoint', '(missing)')}`")
    place: Dict[int, int] = {}
    unread, before = False, 0
    for index, row in enumerate(rows):
        name, wave = plain(row.get("wave", "")) or f"wave {index + 1}", numbers(row["tasks"])
        if not wave:
            report.unsure("waves", f"{name}: the Tasks cell reads `{row['tasks']}`")
            unread = True
            continue
        for number in wave:
            if number not in tasks:
                report.fail("waves", f"{name} holds {label(number)}, which does not exist")
            elif number in place:
                report.fail("waves", f"{label(number)} is in two waves")
            place.setdefault(number, index)
        if min(wave) < before:
            report.fail("waves", f"{name} holds {label(min(wave))}, which comes before {label(before)} of an earlier wave")
        before = max(before, *wave)
        if len(wave) > WAVE_SIZE:
            report.fail("waves", f"{name} holds {len(wave)} tasks, more than {WAVE_SIZE}")
        if wave != list(range(wave[0], wave[0] + len(wave))):
            report.fail("waves", f"{name}: its tasks are not consecutive (`{row['tasks']}`)")
        for number in wave[1:]:
            task = tasks.get(number)
            if task and first_word(task.fields.get("review checkpoint", ""), ("yes", "no")) == "yes":
                report.fail("waves", f"{label(number)} has a review checkpoint and does not start {name}")
            own = {one for one in direct.get(number, ()) if not any(one != two and reaches(direct, two, one) for two in direct[number])}
            if len(own) > 1:
                report.fail("waves", f"{label(number)} brings {' and '.join(label(one) for one in sorted(own))} together and does not start {name}")
        for number in wave[:-1]:
            many = {path for path in (tasks[number].files or ()) if not TEST_FILE.search(path)} if number in tasks else ()
            if risks.get(number) == "high":
                report.fail("waves", f"{label(number)} has a High risk and does not end {name}")
            elif len(many) > TASK_FILES:
                report.unsure("waves", f"{label(number)} names {len(many)} files and does not end {name}: is it a large task?")
        for at, number in enumerate(wave):
            for other in wave[at + 1:]:
                one, two = tasks.get(number), tasks.get(other)
                if one and two and one.files is not None and two.files is not None:
                    shared = sorted(one.files & two.files)
                    if shared and not reaches(direct, other, number) and not reaches(direct, number, other):
                        report.fail("waves", f"{label(number)} and {label(other)} both edit {shared[0]} in {name}, and neither depends on the other")
    for number, task in sorted(tasks.items()):
        if task.files is None:
            report.unsure("waves", f"{label(number)} has no readable Files table: its files were not compared")
        if number not in place:
            (report.unsure if unread else report.fail)("waves", f"{label(number)} is in no wave")
        for other in sorted(direct.get(number, ())):
            if number in place and other in place and place[other] > place[number]:
                report.fail("waves", f"{label(number)} runs in an earlier wave than {label(other)}, on which it depends")


def check_agents(report: Report, tasks: Dict[int, Task], project: str) -> None:
    folder = os.path.join(project, ".claude", "agents")
    if not os.path.isdir(folder):
        report.unsure("agents", "there is no .claude/agents/ folder")
        return
    for number, task in sorted(tasks.items()):
        agent = plain(task.fields.get("agent", ""))
        if not agent:
            report.fail("agents", f"{label(number)} names no agent")
        elif not os.path.isfile(os.path.join(folder, f"{agent}.md")):
            report.fail("agents", f"{label(number)} names the agent `{agent}`, which has no file in .claude/agents/")
        else:
            with open(os.path.join(folder, f"{agent}.md"), encoding="utf-8", errors="replace") as handle:
                if handle.read().startswith("---\n# Forge-owned"):
                    report.fail("agents", f"{label(number)} names the agent `{agent}`, which is Forge's own and changes no code")


def check(project: str, feature: str) -> Report:
    report = Report()
    tasks: Dict[int, Task] = {}
    for path in sorted(glob.glob(os.path.join(glob.escape(feature), "tasks", "[0-9]*-*.md"))):
        if not re.match(r"\d+-", os.path.basename(path)):
            continue
        task = read_task(path)
        if task.number in tasks:
            report.fail("index", f"{task.name} and {tasks[task.number].name} have the same number")
        tasks.setdefault(task.number, task)
    if not tasks:
        raise spec_lint.SpecError(f"no task files in {feature}/tasks/")
    readme = spec_lint._read_text(os.path.join(feature, "tasks", "README.md"))
    check_index(report, tasks, readme)
    check_criteria(report, tasks, spec_lint._read_text(os.path.join(feature, "spec.md")))
    direct = check_dependencies(report, tasks)
    check_waves(report, tasks, direct, readme)
    check_agents(report, tasks, project)
    return report


def render(report: Report) -> str:
    lines = report.failed + report.open
    clean = [item for item in ("index", "criteria", "dependencies", "waves", "agents") if not any(f" {item} " in line for line in lines)]
    if clean:
        lines = lines + [f"ok {' '.join(clean)}"]
    return "\n".join([*lines, f"breakdown-check: {len(report.failed)} failed, {len(report.open)} cannot tell"]) + "\n"


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("feature", help="specs/<feature>")
    parser.add_argument("--project", default=quality_profile.REPO, help="default: the project this script is in")
    args = parser.parse_args(argv)
    project = os.path.abspath(args.project)
    feature = os.path.join(project, args.feature)
    kept = os.path.join(feature, "gates", "breakdown-check.txt")
    try:
        if os.path.exists(kept):  # the reviewer must not read the result of an earlier breakdown
            os.remove(kept)
        report = check(project, feature)
        text = render(report)
        spec_lint._atomic_write(kept, text)
    except (spec_lint.SpecError, OSError) as err:
        print(f"check-breakdown: {err}", file=sys.stderr)
        return 2
    sys.stdout.write(text)
    return 1 if report.failed else 0


if __name__ == "__main__":
    sys.exit(main())
