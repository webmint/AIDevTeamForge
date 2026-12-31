#!/usr/bin/env python3
"""The rules and the borders of a step of a light task (`/frg:light`), read from its page `light-plan.md` (Forge-owned).

Usage:
  python3 scripts/forge/light-step.py rules specs/<directory> [<step>]
      Writes `.claude/.gate-logs/<directory>-rules.md`: the project's rules for the files of the whole plan (`rules-for.py`), the test
      rules, the implementer rules and "Existing types", in a wrapper project what building needs of the source repository's steps.
      Before the page has its `## Files`: the rules for every file, and a line that says so.
      With a step: the same file, when it holds every rule for the files of that step (always, unless the rules are
      over the limit of `rules-for.py`); otherwise `<directory>-rules-<step>.md`. Prints the path, the size, whether it has
      to be read again, and the line ranges that one call of the Read tool takes. Made anew at every call. The first time it
      also says when no section of the constitution names its files and the rules are more than an agent gets,
      unless the project set FORGE_RULES_TOKENS: then it has decided.
  python3 scripts/forge/light-step.py check specs/<directory>
      Compares what differs from the page's **Base**, committed or not, with the files of the APPROVED plan: the first
      committed page of the last run of commits whose **Status** is `Approved` (with one date) or `Complete`. The history is
      that of the page's present path: after a renaming of the folder the first commit there counts, not the older approval. A later entry under Files is
      an addition; a line under "## Departures" that names it (whole paths, a folder or a pattern) gives its reason. Prints
      `planned: <n> files, changed: <m> files (<p> product files), <k> added lines`, what it compared with, a line for the
      additions of each reason, a line per file outside and per line of Files it cannot read. Not counted: Forge's records
      and scripts, and the files under **Not mine**. A document under `docs/` counts when the plan names it; the others, which the
      close writes, have a line of their own. In a wrapper project the documents of the workspace are read too. Before the page has
      its `## Files`: one line, exit 0. The squash takes the approved page out of the history: run
      it before.

Both first ask what the plan's head says of the request, `**Request**: clear — <what settles it>` or `unclear — <the line>`.
A plan with `Open` has to say it; an approved or complete one without the line is older than the line and passes. With
`unclear`, and whenever the directory has a `ticket.md`, that file has to pass `decomposition.py ticket`, approval included.

`unproven` is what the close still lacks; `wip-commits.py` asks for it before the squash (`status` shows it). No product file may
be left uncommitted, except the files under **Not mine**: the squash would leave it out. Each finding of `review.md` above Info, Low and
Suggestion needs a line under the page's "## Findings", those apart that the report lists as older code, follow-ups, fixed since or left by the user; one
in a form that cannot be read asks for nothing. `review.md` has to cover the product code of HEAD. Of the checks that ran through `gate.sh` one has to have passed on the code as it stands, and the
last run of each name and folder since the task began has to have passed; a run named `red` or `red-...` is a new test that has to
fail first and does not count. What cannot be so, or the user does not want, is said in the committed `summary.md` under
"### Checks not run", in one of three lines, each with its reason: `- Final review: ...`, `- After the review: <files>: ...`,
`- Checks: <names of failed ones>: ...`. It cannot see which checks the project needs, nor whether a reason is true.
`wip-commits.py` asks the same of the checks of a `/frg:fix` (`checks_lack`), whose words stand in its marker.

The plan's files stand under `## Files`, in a plan of several steps below headings `### Step <n>: ...`: `- `, one or more
whole paths with commas between them, `(new | changed)`, ` - ` and what changes. A path may be a folder (`src/x/`), a
pattern (`src/**/*.ts`), a choice (`src/{a,b}.ts`) or hold a part not known yet (`<timestamp>_x.sql`). In a wrapper project
they are written from the workspace or from the source repository.

Exit codes: 0 done; 1 files outside the plan, a line of it that cannot be read, or the request not settled (one line on stderr says what to do); 2 bad input or git failed. Python 3.9+, standard library only.
"""
from __future__ import annotations

import argparse
import importlib
import os
import re
import subprocess
import sys
import time
from typing import Callable, Dict, Iterable, List, NamedTuple, Optional, Tuple

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import git_read  # noqa: E402  (sibling modules; path set above)
import quality_profile  # noqa: E402
import decomposition  # noqa: E402

code_state = importlib.import_module("code-state")
delivered = importlib.import_module("delivered-sizes")
rules_for = importlib.import_module("rules-for")
COMMANDS = os.path.join(".claude", "commands")
SHARED = (("_test-rules.md", None), ("_implement-pipeline.md", "Implementer Rules"), ("_plan-checks.md", "Existing types"))
# What building needs of `_source-repo.md`; its other sections are read at their steps.
SOURCE_SHARED = ("Source Root", "WIP Commit", "Isolation")
SOURCE_HEAD = "# In the source repository\n\n`$SOURCE_CHECKPOINT` is the page's **Base**. The other steps stand in `.claude/commands/_source-repo.md`."
DOCUMENT = (".md", ".mdx", ".rst", ".adoc", ".txt")
BESIDES = re.compile(r"(^|/)(migrations?|scripts)/", re.IGNORECASE)  # no product files on the scale of `_door.md`
MARK = re.compile(r"\s\((?:new|changed|deleted|removed|moved|renamed|generated)\b[^)]*\)")
SECOND = re.compile(r"(?:\w\.\w+|/|\*)`?" + MARK.pattern)  # a path with its mark, where only words are expected
PIECE = re.compile(r"`([^`]+)`|((?:\{[^{}]*\}|[^\s,;`{}])+)")
FINDING = re.compile(r"\bREV-(\d+)\W{0,6}(Critical|High|Medium|Warning)(?=\s*(?:[\])*|:]|$)|\s+[-\u2013\u2014]\s)", re.IGNORECASE | re.MULTILINE)
ENTRY = re.compile(r"(?m)^\s*(?:[-*+] |#|\|)")  # where the next entry of a report begins
SETTLED = re.compile(r"(?ims)^## (?:In older code|Follow-ups|Fixed since an earlier review)\b.*?(?=^## |\Z)")
ID_RANGE = re.compile(r"(?i)\bREV-(\d+)(?:[-\u2013\u2014]|\s*(?:\.\.+|\u2026)\s*|\s+to\s+)REV-(\d+)\b")
ID_LIST = re.compile(r"(?i)\bREV-\d+(?:(?:\s*[,/&+]\s*|\s+and\s+)(?:REV-)?\d+)+(?=\s*(?:[:;.)\]*]|\s[-\u2013\u2014]\s|$))", re.MULTILINE)
PART_CHARS = 50000  # one call of Read takes 25,000 tokens
SHOWN = 20  # names of uncommitted files in a message
WORD = re.compile(r"(?i)^(?:\*\*)?(final review|code review|after the review|checks)(?:\*\*)?[ \t]*:(?:\*\*)?(.*)$", re.S)
REQUEST = re.compile(r"(clear|unclear) — (?!<)\S(?:(?!\| *(?:un)?clear —).)*$")
REQUEST_FORM = "`**Request**: clear — <what settles which kinds, places and layers each result covers>` or `**Request**: unclear — <the line, quoted>`"
NO_CHECKS = ("ratchet", "pr-ci", "pr-check")  # names that `gate.sh` gets for something else than a check of this code
FAILS_FIRST = re.compile(r"(?:fix-)?red(?:[-_.]|$)")  # a new test that has to fail before its code is written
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


def not_planned(project: str, directory: str, page: str) -> bool:
    """Whether the page is one from before Step 3: no Files yet, and nobody has approved it."""
    return not (re.search(r"(?m)^## Files(?!\w)", page) or field(page, "Status").startswith(("Approved", "Complete")) or approved(project, directory)[1])


def unsettled(project: str, directory: str, page: str) -> str:
    """What keeps the request from being settled, in one line; "" when nothing does."""
    status = field(page, "Status")
    if status.startswith(("Declined", "Full path")):
        return ""
    head = re.split(r"(?m)^## ", page, maxsplit=1)[0]
    said = [line.strip() for line in re.findall(r"(?m)^\*\*Request\*\*:(.*)$", head)]
    found = REQUEST.match(said[0]) if len(said) == 1 else None
    if not said and status.startswith(("Approved", "Complete")):
        kind = ""  # a page from before the line
    elif not said:
        return f"{directory}/light-plan.md has no **Request** line -> write under **Status**: {REQUEST_FORM}"
    elif not found:
        return f"{directory}/light-plan.md: cannot read the **Request** line -> one such line in the head: {REQUEST_FORM}"
    else:
        kind = found.group(1)
    name = f"{directory}/ticket.md"
    path = os.path.join(project, name)
    if not os.path.exists(path):
        approval = f"have it approved by the user: on their yes `python3 scripts/forge/decomposition.py approve {name} 1`"
        if kind != "unclear" and git_read.try_text(project, "log", "-1", "--format=%h", "-G", r"^\*\*Request\*\*: unclear", "--", f"{directory}/light-plan.md"):
            return f"{name} is missing -> the request was unclear, an answer alone does not settle it: write the ticket, and {approval}"
        return f"{name} is missing -> the request is unclear: ask, write the ticket, and {approval}" if kind == "unclear" else ""
    try:
        faults = decomposition.ticket_faults(path, shown=name)
    except (OSError, UnicodeDecodeError) as error:
        return f"cannot read {name}: {type(error).__name__} -> repair the file"
    if not faults:
        return ""
    more = f" (and {len(faults) - 1} more: `python3 scripts/forge/decomposition.py ticket {name}`)" if len(faults) > 1 else ""
    return f"{name}: {faults[0]}{more}"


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
    done = subprocess.run([sys.executable, os.path.join(project, "scripts", "forge", "rules-for.py"), "select", *(["--files", *files] if files else [])],
                          cwd=project, capture_output=True, text=True)
    if done.returncode:
        raise Problem(f"rules-for.py: {done.stderr.strip()}")
    return done.stdout


def rule_lines(block: str) -> "set[str]":
    """The lines from the first section on, without the note above them on what was picked."""
    found = re.search(r"(?m)^#{2,6} (?!Project rules)", block)
    return set(block[found.start():].splitlines()) if found else set()


def write_rules(project: str, directory: str, page: str, step: str) -> str:
    early = not_planned(project, directory, page)
    step = "" if early else step
    whole = selected(project, [] if early else planned(page))
    chosen = selected(project, planned(page, step)) if step else whole
    beyond = rule_lines(chosen) - rule_lines(whole)
    parts = [chosen if beyond else whole]
    for name, title in SHARED:
        text = read(os.path.join(project, COMMANDS, name))
        parts.append(f"## {title}\n{section(text, title)}" if title else text)
    if quality_profile.source_root(project) != project:
        text = read(os.path.join(project, COMMANDS, "_source-repo.md"))
        parts += [SOURCE_HEAD, *(f"## {title}\n{section(text, title)}" for title in SOURCE_SHARED)]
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
    said += "\nthe page has no ## Files yet: these are the rules that hold for every file; run it again once the files are written" if early else ""
    constitution = os.path.join(project, "constitution.md")
    hint = first and "FORGE_RULES_TOKENS" not in os.environ and os.path.isfile(constitution) and rules_for.unscoped(
        rules_for.parse(read(constitution), project), rules_for.token_limit(os.environ))
    return f"{said}\ntell the user once, with your next message: {hint}. Or set FORGE_RULES_TOKENS under `env` in .claude/settings.json (16000 is the default), and this is not said again" if hint else said


def in_parts(text: str) -> List[str]:
    """The line ranges that one call of Read takes each."""
    ranges, start, size, number = [], 1, 0, 0
    for number, line in enumerate(text.splitlines(keepends=True), 1):
        if size and size + len(line) > PART_CHARS:
            ranges.append(f"{start}-{number - 1}")
            start, size = number, 0
        size += len(line)
    return [*ranges, f"{start}-{number}"]


def documents(project: str, repo: str, base: str, directory: str) -> "Tuple[str, set[str]]":
    """(the commit of the workspace to compare with, the documents there that changed since): in a wrapper project all of
    them, otherwise those of `docs/`, which are left out of the product code."""
    if repo == project:
        return base, {*git_read.changed_paths(project, base, "--", "docs"), *git_read.untracked(project, "docs")}
    since = quality_profile.workspace_base(project, base, directory) or "HEAD"
    paths = [".", *(f":(exclude){name}" for name in (*code_state.NOT_CODE, "scripts/forge", os.path.relpath(repo, project)))]
    names = {*git_read.changed_paths(project, since, "--", *paths), *git_read.untracked(project, *paths)}
    return since, {name for name in names if name.startswith("docs/") or name.lower().endswith(DOCUMENT)}


def product_files(project: str, names: "Iterable[str]") -> List[str]:
    """Those of these files that count as product files on the scale of `_door.md`."""
    binding = os.path.join(project, ".claude", quality_profile.BINDING_NAME)
    generated = (quality_profile.load(binding) if os.path.isfile(binding) else {}).get("generatedDirs") or []
    return [name for name in names if delivered.is_product(name, generated) and not BESIDES.search(name)]


def small_build(project: str, page: str, most: int = 2) -> bool:
    """Whether the plan has one step and at most so many product files; False when its files cannot be read or counted."""
    if unread(page) or len(re.findall(r"(?m)^### Step ", files_of(page))) > 1:
        return False
    try:
        paths = set(planned(page))
    except Problem:
        return False
    source = quality_profile.source_root(project)
    root = os.path.relpath(source, project).replace(os.sep, "/")
    if any("*" in path or path.endswith("/") or os.path.isdir(os.path.join(source, in_source(path, root))) for path in paths):
        return False  # a folder or a pattern: nobody knows how many files
    return len(product_files(project, {in_source(path, root) for path in paths})) <= most


def check(project: str, directory: str, page: str) -> int:
    if not_planned(project, directory, page):
        print("the page has no ## Files yet, so there are no borders to compare with: run it again once the plan is written")
        return 0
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
    since, texts = documents(project, repo, base, directory)
    texts -= not_mine(project, page, ".", texts)
    named = {name for name in texts if rules_for.matches([path.removeprefix("./") for path in planned(agreed or page)], [name])}
    unasked = sorted(name for name in texts - named if name.startswith("docs/"))
    texts -= set(unasked)
    more += sorted(texts - named)
    reasons = [(line, [in_source(path, root) for path in paths]) for line, paths, _ in entries(section(page, "Departures"))]
    added: "dict[str, List[str]]" = {}
    for name in more:
        reason = next((line for line, paths in reasons if is_named(line, name, root) or rules_for.matches(paths, [name])), "")
        added.setdefault(reason, []).append(name)
    outside = added.pop("", [])
    product = len(product_files(project, changed))
    print(f"planned: {len(plan)} files, changed: {len(changed) + len(texts)} files ({product} product files), "
          f"{added_lines(repo, base, changed, root) + added_lines(project, since, texts, '.')} added lines")
    print(f"compared with the plan approved in {commit}" if agreed else "no approved plan is committed: compared with the page as it stands")
    for reason, names in added.items():
        print(f"added since the approval: {reason if len(names) == 1 and reason.startswith(names[0]) else ', '.join(names) + ' <- ' + reason}")
    for name in outside:
        print(f"outside the plan: {name}")
    if unasked:
        print(f"documents changed beside the plan, not counted: {', '.join(unasked[:SHOWN])}" + (f" and {len(unasked) - SHOWN} more" if len(unasked) > SHOWN else ""))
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
    return kinds_of(section(git_read.try_text(project, "show", f"HEAD:./{directory}/summary.md") or "", "Checks not run", "###"))


def kinds_of(text: str) -> "Dict[str, List[str]]":
    found: "Dict[str, List[str]]" = {}
    for item in re.split(r"(?m)^[-*+] +", text)[1:]:
        said = WORD.match(item.strip())
        if said and re.search(r"[^\W\d_]{2}", said.group(2)):
            found.setdefault(said.group(1).lower(), []).append(" ".join(said.group(2).split()))
    return found


class Run(NamedTuple):
    passed: bool
    changed: Optional[List[str]]  # the product files changed since; None: cannot be compared
    unread: str                   # why the code it saw could not be read, "" when it could
    recent: bool                  # it ran since the task began


def began(project: str, directory: str) -> str:
    """When the first commit of the task was written, as `gate.sh` writes the time; a rebase keeps it."""
    times = (git_read.try_text(project, "log", "--format=%at", "--", directory) or "").split()
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(min(map(int, times)))) if times else ""


def own_folder(project: str, repo: str, folder: str) -> bool:
    """Whether a check ran in this checkout: in the project or its source repository, not in another worktree of them. The
    folder may be gone."""
    tops = {os.path.realpath(git_read.text(place, "rev-parse", "--show-toplevel").strip()) for place in (project, repo)}
    trees = {os.path.realpath(line[9:]) for top in tops for line in git_read.text(top, "worktree", "list", "--porcelain").splitlines() if line.startswith("worktree ")}
    holds = [top for top in tops | trees if os.path.commonpath([top, folder]) == top]
    return bool(holds) and max(holds, key=len) in tops


def of_this_work(repo: str, base: str, commit: str) -> bool:
    """Whether a run on this commit, or on uncommitted code above it, can be one of the task: it holds the task's base and is not
    of another branch alone. A squash leaves the task's own old commits on no branch."""
    if base and git_read.try_text(repo, "merge-base", "--is-ancestor", base, commit) is None:
        return False
    return git_read.try_text(repo, "merge-base", "--is-ancestor", commit, "HEAD") is not None \
        or not (git_read.try_text(repo, "for-each-ref", "--contains", commit, "refs/heads") or "").strip()


def run_log(project: str) -> str:
    """The file in which `gate.sh` writes down each run."""
    return os.path.join(os.environ.get("FORGE_LOG_DIR") or os.path.join(project, ".claude", ".gate-logs"), "gate-timing.tsv")


def last_runs(project: str, base: str, start: str) -> "Dict[str, Run]":
    """check, with its folder -> its last run, of the runs in this checkout that belong to the task."""
    repo, seen, runs = quality_profile.source_root(project), {}, {}
    try:
        with open(run_log(project), encoding="utf-8", errors="replace") as handle:
            rows = [line.rstrip("\n").split("\t") for line in handle]
    except OSError:
        return {}
    asked: "Dict[Tuple[str, str], bool]" = {}  # one answer per folder and per commit: the log holds many runs

    def ours(row: List[str]) -> bool:
        folder, commit = ("folder", os.path.realpath(row[1])), ("commit", row[7])
        if folder not in asked:
            asked[folder] = own_folder(project, repo, folder[1])
        if commit not in asked:
            known = row[7] != "-" and git_read.try_text(repo, "rev-parse", "--verify", "--quiet", f"{row[7]}^{{commit}}") is not None
            asked[commit] = not known or of_this_work(repo, base, row[7])
            gone.update(() if known else (row[7],))
        return asked[folder] and asked[commit] and (row[7] not in gone or row[0] >= start)

    gone: "set[str]" = set()  # `-`, and commits that are not here any more: only the time says whether they are of the task
    for row in rows:
        if len(row) == 9 and row[2] not in NO_CHECKS and not FAILS_FIRST.match(row[2]) and ours(row):
            folder = os.path.relpath(os.path.realpath(row[1]), os.path.realpath(project)).replace(os.sep, "/")
            runs[row[2] + ("" if folder == "." else f" in {folder}")] = row
    found = {}
    for name, row in runs.items():
        key = (row[7], row[8])
        if row[7] == "-":
            found[name] = Run(row[6] == "0", None, "no reason is known" if row[8] == "-" else row[8], True)
            continue
        if key not in seen:
            seen[key] = code_state.changed_since_snapshot(project, *key)
        found[name] = Run(row[6] == "0", seen[key], "", row[0] >= start)
    return found


def unread_code(project: str) -> str:
    """Why `code-state.py mark` cannot tell the code of now; "" when it can."""
    try:
        code_state.state(project)
    except code_state.Unknown as exc:
        return str(exc)
    return ""


def unnamed(names: List[str], texts: List[str], root: str) -> List[str]:
    """Those of these files that no line `After the review:` names."""
    for text in texts:
        some = [in_source(path, root) for _, paths, _ in entries("- " + text) for path in paths]
        names = [name for name in names if not is_named(text, name, root) and not (some and rules_for.matches(some, [name]))]
    return names


def not_committed(project: str, theirs: "Callable[[List[str]], set[str]]", claim: str, folder: str = "") -> List[str]:
    """What the close lacks when product files are not committed: the checks ran with them, the commit would not hold them. `theirs`:
    which of these files are the user's; `claim`: how a file is said to be; `folder`: what stands before a name there."""
    names = code_state.uncommitted(project)
    names = sorted(set(names) - theirs(names))
    shown = ", ".join(folder + name for name in names[:SHOWN]) + (f" and {len(names) - SHOWN} more" if len(names) > SHOWN else "")
    return [f"changed, but not committed: {shown}. The squash leaves them out, while the checks run with them. Part of the work: commit them. "
            f"Made by a check or a tool: take them back, or have .gitignore cover them. The user's, or you do not know: ask; theirs: {claim}"] if names else []


def without_outcome(report: str, page: str) -> List[str]:
    """The findings of a review report above Info, Low and Suggestion that have no line under the page's Findings."""
    found: "Dict[str, str]" = {}
    report = SETTLED.sub("", report)
    for finding in FINDING.finditer(report):
        end = ENTRY.search(report, finding.end())
        entry = report[report.rfind("\n", 0, finding.start()) + 1:end.start() if end else len(report)]
        if "known, left by the user" not in entry.lower():
            found.setdefault(finding.group(1), finding.group(2).capitalize())
    lines = section(page, "Findings")
    known = set(re.findall(r"(?i)\bREV-(\d+)", lines))
    for some in ID_LIST.findall(lines):
        known.update(re.findall(r"\d+", some))
    ranges = [(int(first), int(last)) for first, last in ID_RANGE.findall(lines)]
    return [f"REV-{number} ({severity})" for number, severity in sorted(found.items(), key=lambda item: int(item[0]))
            if number not in known and not any(first <= int(number) <= last for first, last in ranges)]


def unproven(project: str, directory: str) -> "Tuple[List[str], List[str]]":
    """(what the close still lacks, what to know about the checks) of a light task."""
    page = read(os.path.join(project, directory, "light-plan.md"))
    repo = quality_profile.source_root(project)
    root = os.path.relpath(repo, project).replace(os.sep, "/")
    base = field(page, "Base").strip("`").split(" ")[0]
    base = base if base and git_read.try_text(repo, "rev-parse", "--verify", "--quiet", f"{base}^{{commit}}") is not None else ""
    said = words(project, directory)

    def theirs(names: List[str]) -> "set[str]":
        return not_mine(project, page, root, names)

    lacks = not_committed(project, theirs, f"add them to **Not mine** of {directory}/light-plan.md")
    place = f'under "### Checks not run" of {directory}/summary.md'
    review = os.path.join(project, directory, "review.md")
    if "final review" not in said:
        why, names = code_state.changed_after_review(project, review, base) if os.path.isfile(review) else ("there is no review.md", [])
        names = unnamed(names, said.get("after the review", []), root)
        blind = unread_code(project) if why and os.path.isfile(review) else ""
        if blind:
            lacks.append(f"which code the final review saw cannot be read: {blind}. Remove the reason and run it again, or, when it did run on the code as "
                         f"it stands: `- Final review: ran; the code it saw cannot be read: {blind}` {place}")
        elif why:
            lacks.append(f"the final review does not cover this code: {why}. Run it (`/frg:light` Step 5). Only when it cannot run, or the user said "
                         f"that it is not wanted: `- Final review: <not run, and why>` {place}")
        elif names:
            lacks.append(f"changed after the final review: {', '.join(names)}. `/frg:light` Step 5 says when the review runs once more. No review is "
                         f"due any more: `- After the review: <these files>: <what changed; nobody else has read it>` {place}")
    left = without_outcome(read(review), page) if os.path.isfile(review) else []
    if left:
        lacks.append(f"findings of the final review with no line under \"## Findings\" of {directory}/light-plan.md: {', '.join(left)}. Open the code of each, "
                     "repair it or say why not, and write there: `- REV-" + left[0].split(" ")[0][4:] + ": <what> \u2014 <fixed: how | not true: file:line | left: reason>`")
    more, notes = checks_lack(project, base, began(project, directory), theirs, said, place, "`/frg:light` Step 4")
    return lacks + more, notes


def checks_lack(project: str, base: str, start: str, theirs: "Callable[[List[str]], set[str]]", said: "Dict[str, List[str]]", place: str,
                step: str) -> "Tuple[List[str], List[str]]":
    """(what the close lacks in checks, what to know about them) of the work that began at `start` on the commit `base` of the product
    code. `theirs`: which of these files are the user's; `said`: the words about checks that did not run, which stand at `place`;
    `step`: where the checks are described."""
    repo, lacks, notes = quality_profile.source_root(project), [], []
    runs = last_runs(project, base, start)
    fresh = {name for name, run in runs.items() if run.changed is not None and not set(run.changed) - theirs(run.changed)}
    checks = " ".join(said.get("checks", []))
    several = {name for name in runs if sum(other.split(" in ")[0] == name.split(" in ")[0] for other in runs) > 1}

    def named(check: str) -> bool:
        """Whether the summary names it: with its folder when another folder has a check of this name."""
        text = check if check in several else check.split(" in ")[0]
        return re.search(rf"(?<![\w-]){re.escape(text)}(?![\w/-]{'| in ' if check in several and ' in ' not in check else ''})", checks) is not None

    open_ones = [name for name, run in runs.items() if not run.passed and (name in fresh or run.recent) and not named(name)]
    kinds: "Dict[str, List[str]]" = {}
    for name in open_ones:
        kinds.setdefault("failed on the code as it stands" if name in fresh else f"failed, on code that cannot be read ({runs[name].unread})" if runs[name].unread
                         else "failed on earlier code and did not run again", []).append(name)
    for kind, names in kinds.items():
        do = "Run it again under the same name, after a repair if it still fails" if kind.startswith("failed on earlier") else "Repair it and run it again under the same name"
        lacks.append(f"{kind}: {', '.join(names)}. {do}; it cannot pass, for a reason outside this change, or no "
                     f"test ran (`NOT MEASURED` in its output: nothing to repair): `- Checks: {', '.join(names)}: <why>` "
                     f"{place}; renamed, given up or its folder is gone: `- Checks: {', '.join(names)}: <replaced by which, or why it is no longer run>` there")
    touched = git_read.changed_paths(repo, base, "HEAD", "--", *code_state.product_paths(project, repo)) if base else True
    passed = [name for name in runs if name in fresh and runs[name].passed]
    if touched and not open_ones and not passed and not checks:
        blind_runs = {name: run.unread for name, run in runs.items() if run.unread}
        if blind_runs:
            names = ", ".join(blind_runs)
            lacks.append(f"the code that these checks saw cannot be read ({'; '.join(dict.fromkeys(blind_runs.values()))}): {names}. Remove the reason and run them "
                         f"again, or, when they ran on the code as it stands: `- Checks: {names}: passed; the code it saw cannot be read: <why>` {place}")
        else:
            log = run_log(project)
            shown = os.path.relpath(log, project) if os.path.abspath(log).startswith(project + os.sep) else log
            where = f"Read: {shown}{'' if os.path.isfile(log) else ', which does not exist'}; FORGE_LOG_DIR " \
                    f"{'names this folder' if os.environ.get('FORGE_LOG_DIR') else 'is not set'}"
            lacks.append(f"no check has passed on the code as it stands. {where}. Run those of {step} through `scripts/forge/gate.sh`. They ran, but a script of the "
                         f"project's own or another FORGE_LOG_DIR wrote their logs somewhere else: run this again with FORGE_LOG_DIR set to that folder. The project has "
                         f"none, or they cannot run here: `- Checks: <why none ran>` {place}")
    stale = [f"{name} ({'passed' if run.passed else 'failed'})" for name, run in runs.items() if name not in fresh]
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
        refusal = unsettled(project, args.directory.rstrip("/"), page)
        if refusal:
            print(f"light-step: {refusal}", file=sys.stderr)
            return 1
        if args.what == "check":
            return check(project, args.directory.rstrip("/"), page)
        print(write_rules(project, args.directory.rstrip("/"), page, args.step), *unread(page), sep="\n")
        return 0
    except (Problem, git_read.GitError, quality_profile.ProfileError) as error:
        print(f"light-step: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
