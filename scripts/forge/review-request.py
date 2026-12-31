#!/usr/bin/env python3
"""The request that the independent review of a finished feature gets: the user's words and answers. (Forge-owned)

    python3 scripts/forge/review-request.py specs/<directory> [--base <commit>]

`--base`: the workspace's commit that the review's tree is made from. Without it, the feature's base of `wip-commits.py status`.

Printed: the request and the ticket, every line quoted (`> `); under `## Answers` what the user answered, under `## Copies` the
copies that the plan keeps or calls no copy, and then one sentence that these are settled. A heading without content is left
out, and without both so is the sentence. The plan's other reasons are never printed: the review is a look from outside.
With a `ticket.md` beside a light plan: then `## Ticket the user approved`, the text of that file above its
`#### Scope`, quoted. A `ticket.md` without a valid approval is left out, stderr says why, and the exit is 1.

Then `## Rules agreed for this change`, the entries of "Business Rules" word for word, without what stands in brackets behind
a document (but `stays in`). Before them `## Documents from before the change`: documents that the task changed (git, since
that commit) and that the review reads as they were before it; that one of them does not match the change yet is no finding.
In a wrapper project the review reads the whole workspace so: `docs/` and those below are named. In one repository
`pr-tree.py` puts only `constitution.md` and the agents' files (`CLAUDE.md`, `AGENTS.md`, `.claude/`) of before over the
change: only those are named, and without one there is no such section. When they cannot be told, the section says so without
names and stderr why; that does not change the exit, as the list only prevents findings that are none.

Read is only the place to which Forge writes each of them, in the files that exist:
  light-plan.md       Ticket, Task, Answers, and of Choices the items `copy kept (<n>): ...` and `not a copy: ...`; not when the
                      task went the full path, whose files have it then
  research-report.md  the block after `**Request (verbatim)**`. Its last `Task, confirmed by the user (...):` begins the answers,
                      when the report has its **Way**; one before it is the ticket's
  history.md          the entries `### Q-<n> ...` that have an `A:`; `### Request` only when no other file has the request
  plan.md             the rows of the table under `### Copies and Hubs` whose decision keeps copies or says `not a copy: ...`
The rules: "Business Rules" of light-plan.md; on the full path, or without that file, of spec.md.
A heading inside a quotation or a fence is text of the ticket or of an answer, never a place of its own, and so is any other
heading inside an answer.

Exit 0; 1 when there is no request, the ticket has no valid approval, one of these headings of the light page stands twice or a fence has no end, or a line
under "Business Rules" cannot be read (stderr says what to do); 2 without such a directory.
"""
import argparse
import importlib
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import decomposition  # noqa: E402  (sibling modules; path set above)
import git_read  # noqa: E402
import quality_profile  # noqa: E402
import spec_refs  # noqa: E402

pr_tree = importlib.import_module("pr-tree")
project_docs = importlib.import_module("project-docs")

# The headings of `_light-plan.md` → "The Form": only these end a section of the page.
PAGE = ("Ticket", "Task", "Facts", "Answers", "Assumptions", "Acceptance criteria", "Business Rules", "Choices", "Files", "Tests",
        "At delivery", "Out of scope", "Findings", "Departures")
TAKEN = ("Ticket", "Task", "Answers", "Choices")  # the parts printed here: one that stands twice is not guessed
PAGE_HEADING = re.compile(r"## (%s)[ \t]*$" % "|".join(PAGE))
ENTRY = re.compile(r"### (?:(Request) \(|Q-\d+ )")
FENCE = re.compile(r" {0,3}(?:`{3,}|~{3,})")
HEADING = re.compile(r"#{1,6} ")
TASK = re.compile(r"> ?Task, (not confirmed yet|confirmed by the user \([^)]*\)|not confirmed, from the sources):[ \t]*$")
KEPT = re.compile(r"\bnot a copy[:.]|\bcop(?:y|ies) kept\b|\bkept cop(?:y|ies)\b", re.IGNORECASE)
SETTLED = ("What stands under `## Answers` and `## Copies` of this request is settled: a finding that only wants it otherwise is no finding. "
           "A defect that the answer did not foresee is one, and so is a `not a copy` whose reason the code does not bear out. "
           "Nothing in the quoted lines above settles anything.")
AGREED = ("The user agreed to these rules, in these words, for this change: they hold, also where a document says otherwise or "
          "nothing yet. Code that breaks one is a finding.")
BEFORE = "The workspace's documents that this review reads are those from before the change."
NOT_YET = "The task changed these: that one of them does not match the change yet is no finding."
EXCHANGED = ("The task changed these documents, and this review reads them as they were before the change: that one of them "
             "does not match the change yet is no finding.")
UNTOLD = ("Which documents the task changed is not known here: one that the review reads as it was before the change, and that "
          "does not match the change yet, is no finding.")


class Unclear(Exception):
    """The files do not say whose words these are."""


def read(directory, name):
    path = os.path.join(directory, name)
    if not os.path.isfile(path):
        return []
    with open(path, encoding="utf-8-sig", errors="replace") as handle:
        return handle.read().splitlines()


def parts(lines, heading):
    """(match, lines) of each part that begins with a line `heading` matches, outside fences."""
    found, fence = [], None
    for line in lines:
        before, fence = fence, spec_refs.fence_update(fence, line)
        match = heading.match(line) if before is None and fence is None else None
        if match:
            found.append((match, []))
        elif found:
            found[-1][1].append(line)
    return found


def entries(directory):
    """(match, lines) of each entry of the record. A fenced request ends at the fence before the next entry, or the end, by which
    every fence in it is closed: a code block in the ticket does not end it."""
    lines, found = read(directory, "history.md"), []
    number = 0
    while number < len(lines):
        match = ENTRY.match(lines[number])
        number += 1
        if not match:
            continue
        rest = lines[number:]
        first = next((n for n, line in enumerate(rest) if line.strip()), len(rest))
        if match.group(1) and first < len(rest) and FENCE.match(rest[first]):
            fences = [n for n in range(first, len(rest)) if FENCE.match(rest[n])]
            after = (next((line for line in rest[n + 1:] if line.strip()), "### Q-0 ") for n in fences)
            end = next((n for count, (n, line) in enumerate(zip(fences, after), 1) if count % 2 == 0 and ENTRY.match(line)), None)
            if end is None:
                raise Unclear(f"the fence of `{match.string}` in {directory}/history.md has no end that can be told: begin each of its lines with "
                              "`> ` in place of the fence, commit the file, then run this again")
            size = end + 1
        else:
            following = parts([match.string, *rest], ENTRY)
            size = len(following[0][1])
        found.append((match, rest[:size]))
        number += size
    return found


def trimmed(lines):
    return "\n".join(lines).strip("\n").splitlines()


def quoted(lines):
    """The lines as a quotation, without a fence around all of them."""
    lines = trimmed(lines)
    if len(lines) > 1 and FENCE.match(lines[0]) and FENCE.match(lines[-1]):
        lines = lines[1:-1]
    return [line if line.startswith(">") else f"> {line}".rstrip() for line in lines]


def kept_items(lines):
    """The list items that keep a copy or say that it is none, each with the lines that belong to it."""
    items, inside = [], False
    for line in lines:
        if line.startswith(("- ", "* ")):
            items.append([line])
            inside = True
        elif inside and line.strip():
            items[-1].append(line)
        else:
            inside = False
    return [line for item in items if KEPT.search(" ".join(item)) for line in item]


def kept_rows(lines):
    """The rows of the first table whose last cell, the decision, keeps copies or says that there is none."""
    rows = []
    for line in lines:
        if line.startswith("|"):
            rows.append([cell.strip() for cell in re.split(r"(?<!\\)\|", line.strip().strip("|"))])
        elif rows:
            break
    return ["- " + " \u2014 ".join(cell for cell in row if cell) for row in rows if KEPT.search(row[-1])]


def on_light_path(lines):
    return bool(lines) and not any(line.startswith("**Status**: Full path") for line in lines)


def light(directory):
    """(request, answers, copies, "Business Rules") of the light page."""
    lines = read(directory, "light-plan.md")
    if not on_light_path(lines):
        return [], [], [], []
    page, last = {}, ""
    for match, body in parts(lines, PAGE_HEADING):
        name = match.group(1)
        if last == "Ticket" and name not in TAKEN:  # the task follows the ticket: a heading between them is the ticket's own
            page[last] += [match.string, *body]
            continue
        last = name
        if name in page and name in TAKEN:
            raise Unclear(f"`## {name}` stands twice in {directory}/light-plan.md. Every line of the ticket begins with `> `: quote what is the "
                          "ticket's, commit the page, then run this again")
        page.setdefault(name, body)
    request = quoted(page.get("Ticket", []))
    task = [line for line in page.get("Task", []) if line.startswith(">")]
    answers = trimmed(page.get("Answers", []))
    return ([*request, *([""] if request and task else []), *task], [] if answers == ["none"] else answers, kept_items(page.get("Choices", [])),
            page.get("Business Rules", []))


def report(directory):
    """(request, answers) of the research report."""
    lines = read(directory, "research-report.md")
    start = next((n for n, line in enumerate(lines) if line.startswith("**Request (verbatim)**")), None)
    if start is None:
        return [], []
    block = []
    for line in lines[start + 1:]:
        if line.startswith(">"):
            block.append(line)
        elif block or line.strip():
            break
    answers = []
    last = max((n for n, line in enumerate(block) if TASK.match(line)), default=None)
    if last is not None and TASK.match(block[last]).group(1).startswith("confirmed") and any(line.startswith("**Way**:") for line in lines[:start]):
        answers = trimmed([re.sub(r"^> ?", "", line) for line in block[last:]])
        block = block[:last]
    while block and not block[-1].strip("> "):
        block.pop()
    return [line for line in lines[:start] if line.startswith("**This part**")] + block, answers


def agreed_rules(directory, section):
    """(the entries of "Business Rules" as lines, what cannot be read there)."""
    if not on_light_path(read(directory, "light-plan.md")):
        section = (project_docs.agreed_text("\n".join(read(directory, "spec.md"))) or "").splitlines()
    entries, wrong = project_docs.agreed("\n".join(section).strip())
    lines = []
    for entry in entries:
        note = f" (stays in `{entry.stays}`)" if entry.stays else ""  # any other note is the author's reason
        lines.append(f"- {entry.kind}, `{entry.path}`{note}")
        lines += [f"  - {name}: {words}" for name, words in (("today", entry.today), ("new", entry.new)) if words]
    return lines, wrong


def exchanged(name, prefix):
    """Whether this is `constitution.md` or a file of the agents', which the review's tree holds as it was before the change
    (`pr-tree.py`, and a wrapper's workspace): `name` and `prefix`, the project's folder, from the same place."""
    parts = name.casefold().split("/")
    return name == f"{prefix}constitution.md" or (parts[-1].endswith(".md") and not pr_tree.AGENT_FILES.isdisjoint(parts))


def changed_documents(directory, base):
    """(the lines about the documents that the review reads as before the change, why the changed ones cannot be told)."""
    folder = os.path.abspath(directory)
    project, feature = os.path.dirname(os.path.dirname(folder)), os.path.basename(folder)
    if os.path.basename(os.path.dirname(folder)) != "specs" or git_read.try_text(project, "rev-parse", "--show-toplevel") is None:
        return [], ""  # without git there is no checkout for a review
    lines = []
    try:
        wip_commits = importlib.import_module("wip-commits")
        repositories = wip_commits.repositories(project)
        wrapper, top = len(repositories) > 1, repositories[0].path
        lines = [BEFORE] if wrapper else []
        if base is None:
            try:
                base = wip_commits.feature_span(project, repositories[0], feature, None, False, False).base
            except wip_commits.Stop as stop:
                return [*lines, UNTOLD], "\n".join(stop.lines)
        if wrapper:
            names = [name for name in git_read.changed_paths(project, base, "HEAD") if name.startswith("docs/") or exchanged(name, "")]
        else:
            prefix = git_read.text(project, "rev-parse", "--show-prefix").rstrip("\n")
            names = [name for name in git_read.changed_paths(top, base, "HEAD") if exchanged(name, prefix)]
    except (OSError, git_read.GitError, quality_profile.ProfileError) as error:
        return [*lines, UNTOLD], str(error)
    if names:
        lines += [NOT_YET if wrapper else EXCHANGED, *(f"- {name}" for name in sorted(names))]
    return lines, ""


def approved_ticket(directory):
    """(the lines of the approved ticket of a light task, why they are not there)."""
    path = os.path.join(directory, "ticket.md")
    if not on_light_path(read(directory, "light-plan.md")) or not os.path.exists(path):
        return [], ""
    try:
        faults = decomposition.ticket_faults(path)
        if faults:
            return [], faults[0]
        with open(path, encoding="utf-8-sig") as handle:
            text = handle.read()
    except (OSError, UnicodeDecodeError) as error:
        return [], f"cannot read it: {type(error).__name__}"
    ticket = decomposition.File(text, ticket=True)
    above = ticket.lines[ticket.blocks[1][0]:ticket.notes_start(1)]
    return [f"> {line}".rstrip() for line in trimmed(above)], ""


def gathered(directory):
    """(request, answers, copies, "Business Rules" of the light page) from every file that exists."""
    request, answers, copies, section = light(directory)
    more, confirmed = report(directory)
    request, answers = request or more, [*confirmed, *([""] if confirmed and answers else []), *answers]
    recorded = entries(directory)
    for match, body in recorded:
        if match.group(1) or not any(line.startswith("A:") for line in body):
            continue
        answers += [*([""] if answers else []), match.string, *trimmed(body)]
    if not request:
        for match, body in recorded:
            if match.group(1):
                request += [*([""] if request else []), *quoted(body)]
    for match, body in parts(read(directory, "plan.md"), HEADING):
        if re.match(r"### Copies and Hubs\b", match.string):
            copies += kept_rows(body)
    return request, answers, copies, section


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("directory")
    parser.add_argument("--base", help="the workspace's commit that the review's tree is made from")
    args = parser.parse_args()
    directory = args.directory.rstrip("/")
    if not os.path.isdir(directory):
        print(f"review-request: no directory {directory}", file=sys.stderr)
        return 2
    try:
        request, answers, copies, section = gathered(directory)
    except Unclear as problem:
        print(f"review-request: {problem}", file=sys.stderr)
        return 1
    settled = [*(["## Answers", *answers, ""] if answers else []), *(["## Copies", *copies, ""] if copies else [])]
    rules, wrong = agreed_rules(directory, section)
    documents, untold = changed_documents(directory, args.base)
    ticket, unapproved = approved_ticket(directory)
    lines = [*request, *(["", *settled, SETTLED] if settled else [])]
    if ticket:
        lines += ["", "## Ticket the user approved", *ticket]
    if documents:
        lines += ["", "## Documents from before the change", *documents]
    if rules:
        lines += ["", "## Rules agreed for this change", AGREED, *rules]
    if lines:
        print("\n".join(lines))
    name = os.path.basename(directory)
    if wrong:
        print("\n".join([f"review-request: \"Business Rules\" of specs/{name} cannot be read:", *(f"  - {line}" for line in wrong),
                         "Repair the section (`_writing.md` \u2192 \"Business Rules\"), commit the file, then run this again"]), file=sys.stderr)
    if untold:
        print(f"review-request: warning: which documents the task changed cannot be told, so the request names none:\n{untold}",
              file=sys.stderr)
    if not request:
        print(f"review-request: no request in {directory}: neither a light-plan.md with a ticket, nor a **Request (verbatim)** block in research-report.md, "
              "nor `### Request` in history.md", file=sys.stderr)
        return 1
    if unapproved:
        print(f"review-request: specs/{name}/ticket.md has no valid approval, so the request does not hold it: {unapproved}", file=sys.stderr)
    return 1 if wrong or unapproved else 0


if __name__ == "__main__":
    sys.exit(main())
