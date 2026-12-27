#!/usr/bin/env python3
"""The rules for a set of files: the constitution's code rules, then those of the area documents (Forge-owned).

`constitution.md` and the documents under `docs/` stay the only source; this script copies sections of them, unchanged,
for an agent's context.

    rules-for.py prompt   < an agent's prompt     the block for it
    rules-for.py select --files a.ts b/c.py       the same block for these files
    rules-for.py section 4.2.1 ["Naming" ...]     print whole sections (number or title), subsections included; the path
                                                  of an area document prints its Rules
    rules-for.py index                            number, size, title and patterns of every section
    rules-for.py check                            whether the rules of a constitution in the form below keep it
    rules-for.py scope '3.4=src/**,test/**' ... [--files a.ts] [--write]
                                                  what `Applies to:` lines below these headings would change, per file, and
                                                  which kinds of files a section would not reach; with
                                                  --write it adds them, and nothing else changes by a byte
    rules-for.py sizes [--files a.ts]             tokens the rules of each `Applies to:` pattern need, and what is over
                                                  the limit; first each code block that hides headings

A section that holds a line `Applies to: `apps/api/**`, `packages/db/**`` directly under its heading belongs to those
paths; its subsections inherit the line. Without one a section belongs to every file. Patterns are written from the
project's (in wrapper mode: the source repository's) root: `**` spans folders, `*` and `?` stay inside one name,
`{ts,vue}` lists choices, a pattern without them also names everything under that folder.

Copied: every section with rules. Not copied, only named: chapter 1, the scaffolding chapter, open questions, pending
decisions, sections about the workflow only (commits, branches, releases) without an `Applies to:` line, appendices.

The form of a rule, one list item with its id and, indented below it, what belongs to it:

    - **R-57.** [convention] <the rule>
      - <an exception, a case or a part>

The id is new and never used again; one that exists stays. A constitution written so says it with `**Format**: 2` above its first
section. `check` then finds as a problem: something in a section with rules (all but the `[universal]` ones, chapters 1 and 7 and
the appendices) that belongs to no rule and is no group title (`####`) or opening paragraph, an id that stands twice, one cited
that no rule has, a numbered section of the template that is missing or renamed, a `rulePattern` of the enforcement map that
does not find the ids. Without that line it is in the old form, works as before, and all of this is information. Exit 0, or 1
with problems.

The block holds at most --limit tokens (characters / 4; FORGE_RULES_TOKENS, default 16000). Over it, whole sections are
chosen by priority and each one left out is named.

After them come the `## Rules` sections of the area documents (`project-docs.py`: every document with the header except
the overview and the architecture) whose **Sources** cover one of the files, and of those these sections link to. They
have AREA_TOKENS of their own and what the constitution leaves of its limit; where it does not fit, whole documents are
left out and named, those with fewer of the files first. Files that no such document covers are named too, tests apart.
A project without area documents gets the constitution's block and nothing else.

A line of them marked `[confirmed]` holds the words a user approved and binds like the constitution; the block says so. When
the prompt names a directory of `specs/` whose spec or light plan is approved and not finished, its section "Business
Rules" comes before them: it replaces what it names. Exit 0, or 2 with one line on stderr when the constitution cannot be
read.
"""
import argparse
import importlib
import os
import re
import sys

MARKER = "## Project rules (added by Forge from constitution.md)"
DEFAULT_LIMIT = 16000
AREA_TOKENS = 4000
FIX_MARKER = ".claude/wip.md"  # of /frg:fix
AREA_HEAD = """### Rules of the area documents

"""
AGREED_LINES = """A line marked `[confirmed]` was approved by the user and binds like a rule of the constitution: breaking it is a \
violation of the constitution, unless the approved spec, plan or fix of this work changes it. The other lines are read """
READ_LINES = """from the code when each document was last checked, not confirmed by a person; the code may be newer. They say what \
holds today: where your task does not ask for it, departing from one is a question to the user, not a violation.
"""
PART_CHARS = 9800  # a hook's additionalContext above 10,000 characters is replaced by a file path and a preview
HEADING = re.compile(r"^(#{2,6})\s+(.*?)\s*#*\s*$")
NUMBER = re.compile(r"^(\d+(?:\.\d+)*)\.?\s+(.*)$")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
APPLIES = re.compile(r"^\s*(?:\*\*)?Applies to:(?:\*\*)?\s*(.+?)\s*$", re.IGNORECASE)
OPEN_TITLE = re.compile(r"open questions", re.IGNORECASE)
PENDING_TITLE = re.compile(r"pending .*decisions", re.IGNORECASE)
WORKFLOW_TITLE = re.compile(r"workflow|commit|branch|release|deploy|pull request", re.IGNORECASE)
ASIDE_TITLE = re.compile(r"^(appendix|rule tags|enforcement map|scaffolding|project identity)", re.IGNORECASE)
DATED = re.compile(r"\b\d{4}-\d\d-\d\d\b|(?<!\w)#\d+\b|\bspecs?[ /-]\d{3}\b|\b(?!UTF|ISO|SHA|AES|RFC|WCAG|CVE|OWASP)[A-Z][A-Z0-9]{2,9}-\d+\b")
PLACEHOLDER = re.compile(r"to populate_?\s*$|populated by `/frg:constitute`")
CODE_EXT = (
    "ts tsx mts cts js jsx mjs cjs vue svelte astro py go rs java kt kts scala swift m mm c h cc cpp hpp cs fs rb php "
    "ex exs erl dart lua sh bash ps1 sql psql prisma graphql gql proto css scss sass less html xml json yaml yml toml "
    "ini tf gradle xaml razor cshtml shader"
).split()
OWN_FILES = (".claude/", "specs/", "docs/", "bugs/", "research/", "audits/", "scripts/forge/", "node_modules/")
NAME = r"[\w@.+$\-\[\]()]+"
PATH_TOKEN = re.compile(rf"(?<![\w./$-])((?:\.{{0,2}}/)?[(<]?{NAME}(?:/{NAME})*/?)")
FILE_SECTION = re.compile(r"^##+\s+(?:\d+[a-z]?\.\s+)?(?:Files(?: to Change)?|File Impact|Affected Areas|Changed [Ff]iles|Scope)\b.*$", re.MULTILINE)


class Section:
    """One heading of the constitution with the text up to the next section."""

    def __init__(self, level, number, chapter, title, heading, order):
        self.level, self.number, self.chapter, self.title = level, number, chapter, title
        self.heading, self.order = heading, order
        self.body = []
        self.own_tags = []
        self.tags = []
        self.parents = []
        self.never = "NEVER" in title

    def ref(self):
        return f"§ {self.number}" if self.number else f'"{self.title}"'

    def label(self):
        return f"§ {self.number} {self.title}" if self.number else f'"{self.title}"'

    def text(self):
        return "\n".join([self.heading] + self.body).strip() + "\n"

    def tokens(self):
        return len(self.text()) // 4 + 1

    def has_rules(self):
        return any(line.strip() and line.strip() != "---" and not (self.own_tags and APPLIES.match(line))
                   and not PLACEHOLDER.search(line) for line in self.body)


def fence_after(line, fence):
    """The open code fence (its characters) after this line, by the CommonMark rules; "" outside one."""
    found = FENCE.match(line)
    if not found:
        return fence
    marks, info = found.group(1), found.group(2)
    if not fence:
        return "" if marks[0] == "`" and "`" in info else marks
    return "" if marks[0] == fence[0] and len(marks) >= len(fence) and not info.strip() else fence


def hidden_headings(text):
    """A line for each code block that is never closed or holds a heading: parse() takes what is inside for example
    text, so rules there reach no agent."""
    lines, fence, start, found = [], "", 0, []

    def close(what):
        inside = "; taken for example text: " + ", ".join(found) if found else ""
        lines.append(f"code block of line {start} {what}{inside}")

    for number, line in enumerate(text.split("\n"), 1):
        after = fence_after(line, fence)
        if after and not fence:
            start, found = number, []
        elif fence and not after and found:
            close("holds a heading")
        elif fence and HEADING.match(line):
            found.append(f"line {number} `{line.strip()}`")
        fence = after
    if fence:
        close("is never closed")
    return lines


def patterns_of(written, root=None):
    """The path patterns of an `Applies to:` line: its backticked spans, else its words with `*` or a trailing `/`,
    or that name an existing path. None found: the line is ordinary text."""
    found = re.findall(r"`([^`]+)`", written)
    if not found:
        found = [w for w in re.split(r"(?:[,;]|\band\b|\s)(?![^{]*\})", written)
                 if "*" in w or w.endswith("/")
                 or (root and re.search(r"/|\w\.\w", w) and os.path.exists(os.path.join(root, w.rstrip(".,;:"))))]
    cleaned = [re.sub(r"^(\./)+", "", p.strip().rstrip(",;:")) for p in found]
    return [p for p in cleaned if p and " " not in p]


def parse(text, root=None):
    """Every section, in document order. A numbered heading starts one; so does an unnumbered heading that is not
    below the section it stands in. Text above the first `##` heading belongs to none."""
    sections, current, fence, chapter = [], None, "", ""
    for line in text.split("\n"):
        heading = None if fence else HEADING.match(line)
        fence = fence_after(line, fence)
        if heading:
            level, title = len(heading.group(1)), heading.group(2)
            numbered = NUMBER.match(title)
            if numbered or not current or level <= current.level:
                number, title = (numbered.group(1), numbered.group(2)) if numbered else ("", title)
                chapter = number.split(".")[0] if numbered else ("" if level == 2 else chapter)
                current = Section(level, number, chapter, title, line, len(sections))
                sections.append(current)
                continue
        if current is not None:
            if not any(x.strip() for x in current.body):
                applies = APPLIES.match(line)
                if applies:
                    current.own_tags = patterns_of(applies.group(1), root)
            current.body.append(line)
    for section in sections:
        number = section.number or section.chapter
        above, level = [], section.level  # by heading level, and by number
        for s in reversed(sections[:section.order]):
            if s.level < level:
                above.append(s)
                level = s.level
        parents = [s for s in sections[:section.order] if s in above or s.number
                   and (number == s.number if not section.number else number.startswith(s.number + "."))]
        section.parents = parents
        section.tags = section.own_tags or next((p.own_tags for p in reversed(parents) if p.own_tags), [])
        section.never = section.never or any(p.never for p in parents)
    return sections


def is_copied(section):
    if not section.has_rules() or OPEN_TITLE.search(section.title) or PENDING_TITLE.search(section.title):
        return False
    if section.tags:
        return True
    if any(ASIDE_TITLE.match(s.title) for s in [section] + section.parents):
        return False
    return section.chapter in ("2", "3", "4", "5") or not WORKFLOW_TITLE.search(section.title)


def under(sections, name):
    """The sections of this number or title, with their subsections."""
    found = [s for s in sections if s.number == name or (not s.number and s.title == name)
             or s.number.startswith(name + ".")]
    return [s for s in sections if s in found or any(p in found for p in s.parents)]


def expand(pattern):
    """`a/{b,c}/*` as `a/b/*` and `a/c/*`."""
    found = re.search(r"\{([^{}]*)\}", pattern)
    if not found:
        return [pattern]
    return [done for choice in found.group(1).split(",")
            for done in expand(pattern[:found.start()] + choice + pattern[found.end():])]


def pattern_regex(pattern):
    alternatives = []
    for one in expand(pattern):
        out = "".join({"**/": "(?:.*/)?", "**": ".*", "*": "[^/]*", "?": "[^/]"}.get(piece, re.escape(piece))
                      for piece in re.split(r"(\*\*/|\*\*|\*|\?)", one) if piece)
        if one.endswith("/"):
            out += ".*"
        elif not re.search(r"[*?]", one):
            out += "(?:/.*)?"
        alternatives.append(out)
    return re.compile("(?:" + "|".join(alternatives) + r")\Z")


def matches(tags, paths):
    regexes = [pattern_regex(tag) for tag in tags]
    return any(regex.match(path) for regex in regexes for path in paths)


def candidate_paths(path, root):
    """The path as written and, when it starts in a nested repository (wrapper mode), from that repository's root."""
    found = [path]
    parts = path.split("/")
    for cut in range(1, len(parts)):
        if os.path.exists(os.path.join(root, *parts[:cut], ".git")):
            found.append("/".join(parts[cut:]))
    return found


def as_file(token, listed, root):
    """The code file a word of a prompt names, or None. A bare name counts in a file list, or when the file is there."""
    path = token.lstrip("<-").rstrip("/.>")
    if path.startswith("(") and ")" not in path.split("/")[0]:
        path = path[1:]
    while path.endswith((")", "]")) and (path.count("(") < path.count(")") or path.count("[") < path.count("]")):
        path = path[:-1]
    path = re.sub(r"\(\d+(,\d+)?$|\(\d+(,\d+)?\)$", "", path)
    if os.path.isabs(path):
        path = os.path.relpath(os.path.realpath(path), os.path.realpath(root))
    path = re.sub(r"^(\./)+|^(.*/)?\.claude/worktrees/[^/]+/", "", path)
    name = path.rsplit("/", 1)[-1]
    if "." not in name or name.rsplit(".", 1)[1].lower() not in CODE_EXT:
        return None
    if path.startswith("..") or path.startswith(OWN_FILES) or "/node_modules/" in path:
        return None
    return path if "/" in path or listed or os.path.isfile(os.path.join(root, path)) else None


def code_files(prompt, root):
    """The code files the prompt names: those of its file-list sections when it has any, else every one."""
    prompt = re.sub(r"\[[^\]\n]*\]\(([^)\s]+)\)", r" \1 ", re.sub(r"\w+://\S+", " ", prompt))
    listed = []
    for found in FILE_SECTION.finditer(prompt):
        rest = prompt[found.end():]
        following = re.search(r"^##\s", rest, re.MULTILINE)
        listed.append(rest[:following.start()] if following else rest)
    files = []
    for text, in_list in ([("\n".join(listed), True)] if listed else []) + [(prompt, False)]:
        spaced = [s for s in re.findall(r"`([^`\n]+/[^`\n]+)`", text)
                  if " " in s and (os.path.isfile(os.path.join(root, s))
                                   or in_list and os.path.isdir(os.path.join(root, os.path.dirname(s))))]
        for token in spaced + PATH_TOKEN.findall(text):
            path = as_file(token, in_list, root)
            if path:
                files += [p for p in candidate_paths(path, root) if p not in files]
        # a list that yields only bare names that are not there (a product's name) does not end the search
        if any("/" in f or os.path.isfile(os.path.join(root, f)) for f in files):
            break
    return files


def spec_files(prompt, root):
    """The code files named by the documents of the spec folders the prompt names."""
    text = ""
    for folder in work_in(prompt):
        base = os.path.join(root, folder)
        tasks = os.path.join(base, "tasks")
        names = sorted(os.listdir(tasks)) if os.path.isdir(tasks) else []
        for path in [os.path.join(base, n) for n in ("spec.md", "plan.md", "light-plan.md")] + [os.path.join(tasks, n) for n in names]:
            if path.endswith(".md") and os.path.isfile(path):
                with open(path, encoding="utf-8", errors="replace") as handle:
                    text += handle.read() + "\n## -\n"
    return code_files(text, root)


def priority(section):
    """Architecture (chapter 2) and the NEVER lists first, then what was picked for these paths, universal text last."""
    if "[universal]" in section.title:
        return 3
    if section.chapter == "2" or section.never:
        return 0
    return 1 if section.tags else 2


def select(sections, paths, limit):
    """(included, left out for the limit, not for these files), each in document order."""
    copied = [s for s in sections if is_copied(s)]
    wanted = [s for s in copied if not s.tags or matches(s.tags, paths)]
    other = [s for s in copied if s not in wanted]

    def weight(section):  # of two sections of one priority, the one more of the files match goes first
        return sum(matches(section.tags, [path]) for path in paths) if section.tags else 0

    included, left = fill(sorted(wanted, key=lambda s: (priority(s), -weight(s), s.order)), limit)
    return sorted(included, key=lambda s: s.order), sorted(left, key=lambda s: s.order), other


def fill(ordered, limit):
    """(whole sections taken in this order while they fit, the rest)."""
    included, used = [], 0
    for section in ordered:
        if used + section.tokens() <= limit:
            included.append(section)
            used += section.tokens()
    return included, [s for s in ordered if s not in included]


def sibling(name):
    """A script beside this one, loaded only where it is needed: a failed import must not cost an agent the constitution."""
    folder = os.path.dirname(os.path.abspath(__file__))
    if folder not in sys.path:
        sys.path.insert(0, folder)
    return importlib.import_module(name)


def docs_module():
    return sibling("project-docs")


def work_in(prompt):
    """The directories of `specs/` that a prompt names."""
    return list(dict.fromkeys(re.findall(r"\bspecs/[\w-]+(?:\.[\w-]+)*", prompt)))


def work_rules(root, work):
    """What the approved specs and light plans of these directories, and a fix under way, say about business rules, as one
    text; "" for nothing. The marker of a fix is written only after its approval."""
    texts = []
    for path in [f"{folder}/{name}" for folder in work for name in ("spec.md", "light-plan.md")] + [FIX_MARKER]:
        full = os.path.join(root, path)
        if not os.path.isfile(full):
            continue
        with open(full, encoding="utf-8", errors="replace") as handle:
            text = handle.read()
        if not re.search(r"(?m)^## Fix$" if path == FIX_MARKER else r"(?m)^\*\*Status\*\*: (Approved|In Progress)", text):
            continue
        try:
            section = docs_module().agreed_text(text)
        except Exception as error:  # must not cost an agent the constitution
            section = f"- change, unread ({type(error).__name__}): read the section \"Business Rules\" there yourself."
        if section and re.search(r"(?m)^[-*] (add|change|drop),", section):
            texts.append(f"### Business rules this work adds, changes or ends\n\nApproved by the user, `{path}`. They win over the "
                         f"words they name as today's, below and in constitution.md.\n\n{section}\n")
    return "\n".join(texts)


class Areas:
    """The rules of the area documents: `chosen` for the files, `every` one there is, the files `uncovered`, the
    documents `unread` because they cannot be, and what `failed` for all of them."""

    def __init__(self, chosen=(), every=(), uncovered=(), unread=(), failed=""):
        self.chosen, self.every, self.uncovered = list(chosen), list(every), list(uncovered)
        self.unread, self.failed = list(unread), failed


def areas_for(root, paths):
    """The rules of the area documents for these files. Whatever breaks here must not cost an agent the constitution."""
    if not os.path.isdir(os.path.join(root, "docs")):
        return Areas()
    try:
        return read_areas(docs_module(), root, paths)
    except Exception as error:
        return Areas(failed=f"{type(error).__name__}: {error}")


def read_areas(docs, root, paths):
    project = docs.Project(root)
    try:
        documents, rules, links = project.areas(), {}, {}
        project.source  # a wrong SOURCE_ROOT, also when no document needs it
    except docs.DocsError:
        if project.has_areas():
            raise
        return Areas()
    for doc in documents:
        body = next((s.body for s in docs.spec_refs.split_sections(doc.text) if s.title == "Rules"), [])
        section = Section(4, "", "", doc.path, f"#### {doc.path}", len(rules))
        # A byte that is no UTF-8 becomes a question mark: the block goes through JSON and other programs.
        section.body = [line.rstrip("\r").encode("utf-8", "replace").decode("utf-8") for line in body]
        if section.text().split("\n", 1)[1].strip() not in ("", docs.EMPTY_SECTION):
            rules[doc.path] = section
            links[doc.path] = [os.path.normpath(os.path.join(os.path.dirname(doc.path), target)).replace(os.sep, "/")
                               for line in section.body for target in docs._LINK_RE.findall(line)]
    again = {short for path in paths for short in candidate_paths(path, root)[1:]}  # a file named from both roots
    named = {project.absolute(path): path for path in reversed(paths) if path not in again}
    hits = {doc.path: [p for p in named.values() if project.touches(doc, p)] for doc in documents}
    found = sorted((path for path in rules if hits[path]), key=lambda path: (-len(hits[path]), path))
    found += dict.fromkeys(other for path in found for other in links[path] if other in rules and not hits[other])
    covered = {p for some in hits.values() for p in some}
    uncovered = [p for p in reversed(named.values()) if p not in covered and not p.endswith(".md")
                 and not docs.comment_lint.TEST_PATH.search(p)] if documents else []
    return Areas([rules[path] for path in found], rules.values(), uncovered, project.unread if documents else [])


def named_some(paths, most=20):
    return ", ".join(paths[:most]) + (f" and {len(paths) - most} more" if len(paths) > most else "")


def area_lines(areas, paths, room, root):
    """(the lines on the area documents for the head of the block, the documents whose rules follow the constitution's)."""
    included, left = fill(areas.chosen, room)
    lines = []
    if areas.failed:
        lines += ["", f"The rules of the area documents could not be read ({areas.failed}): look into `docs/` yourself."]
    if areas.unread:
        lines += ["", f"Area documents that could not be read, so their rules are missing here: {named_some(areas.unread)}."]
    if included:
        lines += ["", f"After the constitution's sections: the rules of {', '.join(s.title for s in included)}."]
    if left:
        lines += ["", f"Area documents left out for size. Read the rules of each whose files you change with `{command(root)} <document>`:"]
        lines += [f"- {s.title} (about {s.tokens()} tokens)" for s in left]
    if not paths and areas.every:
        lines += ["", f"Rules of areas are in the documents below. Read those of the files you change with `{command(root)} <document>`: "
                  + ", ".join(s.title for s in areas.every) + "."]
    if areas.uncovered:
        lines += ["", f"In no area document, so look for their rules in the code: {named_some(areas.uncovered)}."]
    return lines, included


def command(root):
    return 'python3 "%s" section' % os.path.join(root, "scripts", "forge", "rules-for.py")


def area_room(sections, paths, limit):
    """The tokens for the area documents: their own, and what the constitution leaves of its limit."""
    return AREA_TOKENS + limit - sum(s.tokens() for s in select(sections, paths, limit)[0])


def area_head(documents):
    """What weight the lines below have."""
    marked = any(re.match(r"\s*(?:[-*+]|\d+\.) +\[confirmed\] ", line) for s in documents for line in s.body)
    return AREA_HEAD + (AGREED_LINES if marked else "Read ") + READ_LINES


def render(sections, paths, limit, root, areas=None, room=None, work=()):
    areas = areas_for(root, paths) if areas is None else areas
    told, documents = area_lines(areas, paths, area_room(sections, paths, limit) if room is None else room, root)
    agreed = work_rules(root, work)
    rules = ([agreed] if agreed else []) + ([area_head(documents)] + [s.text() for s in documents] if documents else [])
    included, left, other = select(sections, paths, limit)
    if not included and not left and not (other and not paths):
        return "\n".join([MARKER, *told, "", *rules]).rstrip() + "\n" if told or rules else ""
    total = len(included) + len(left) + len(other)
    about = "copied for the files of this task" if paths else "the general ones: the task names no code file"
    lines = [MARKER, "",
             f"The constitution's own words, {about}. Included: {len(included)} of {total} sections with rules "
             f"({', '.join(s.ref() for s in included) or 'none'})."]
    if paths:
        lines += ["", f"Picked for: {named_some(paths)}."]
    if left:
        lines += ["", f"Left out for size. Read each one that your change touches with `{command(root)} <number>`:"]
        lines += [f"- {s.label()} (about {s.tokens()} tokens)" for s in left]
    if other and paths:
        lines += ["", "Left out because no file above matches them: " + ", ".join(s.ref() for s in other) + "."]
    elif other:
        lines += ["", f"Rules for particular folders. Read those of the files you change with `{command(root)} <number>`:"]
        lines += [f"- {s.label()}: {', '.join(s.tags)}" for s in other]
    skipped = [s for s in sections if s.has_rules() and not is_copied(s) and not PENDING_TITLE.search(s.title)]
    if skipped:
        lines += ["", "Not copied, read them in constitution.md when your task touches them: "
                  + ", ".join(s.label() for s in skipped) + "."]
    pending = [s for s in sections if PENDING_TITLE.search(s.title) and s.has_rules()]
    if pending:
        lines += ["", "Pending decisions are in constitution.md, " + ", ".join(s.label() for s in pending)
                  + " (not copied): read them before you decide something they may cover."]
    lines += told + ["", ""] + [s.text() for s in included] + rules
    return "\n".join(lines).rstrip() + "\n"


def split_parts(block, size=PART_CHARS):
    """The block cut into texts of at most `size` characters, between rules (a heading, a list item, a blank line;
    never inside a code block that fits)."""
    if not block:
        return []
    room = size - 200  # the header each part gets
    units, fence = [], ""
    for line in block.split("\n")[1:]:  # without the marker line: every part gets its own
        starts = not fence and (not line or line.startswith(("#", "- ", "* ", "|", "```", "~~~"))
                                or re.match(r"\d+\. ", line))
        if not units or starts:
            units.append(line)
        else:
            units[-1] += "\n" + line
        fence = fence_after(line, fence)
    parts, current, heading = [], "", ""
    for unit in units:
        if HEADING.match(unit.split("\n")[0]):
            heading, title = unit.split("\n")[0], True
        else:
            title = False
        while unit:
            piece, unit = unit[:room], unit[room:]  # a single rule longer than a part is the only thing cut
            if current and len(current) + len(piece) + 1 > room:
                parts.append(current)
                current = f"({heading.lstrip('# ')}, continued)\n" if heading and not title else ""
            current += piece + "\n"
    parts.append(current)
    return [f"{MARKER}, part {i} of {len(parts)}\n{part}" for i, part in enumerate(parts, 1)]


def parts_for(sections, paths, limit, root, count, work=()):
    """The block in at most `count` parts: a limit larger than they carry is lowered until it fits, first the room of the
    area documents, then the constitution's."""
    areas = areas_for(root, paths)
    room = area_room(sections, paths, limit) if areas.chosen else 0
    parts = split_parts(render(sections, paths, limit, root, areas, room, work))
    while len(parts) > count and (room or limit > 1000):
        if room:
            room = max(0, room - 1000)
        else:
            limit -= 1000
        parts = split_parts(render(sections, paths, limit, root, areas, room, work))
    if len(parts) > count:
        parts = parts[:count]
        parts[-1] += "(The rest did not fit: read `constitution.md`.)\n"
    return parts


def sizes(sections, paths, limit, areas=Areas()):
    """Lines saying what the rules need: per pattern, or for the given files, and what the limit leaves out."""
    groups = [("these files", paths)] if paths else [("every file", [])]
    if not paths:
        tags = []
        for section in sections:
            tags += [t for t in section.tags if t not in tags and is_copied(section)]
        groups += [(tag, tag) for tag in tags]
    lines = [f"limit {limit} tokens"]
    for name, group in groups:
        if isinstance(group, str):
            wanted = [s for s in sections if is_copied(s) and (not s.tags or group in s.tags)]
            need = sum(s.tokens() for s in wanted)
            left = fill(sorted(wanted, key=lambda s: (priority(s), s.order)), limit)[1]
        else:
            included, left, _ = select(sections, group, limit)
            need = sum(s.tokens() for s in included + left)
        over = f"over by {need - limit}; left out: {', '.join(s.ref() for s in left)}" if left else "fits"
        lines.append(f"{name}: {need} tokens, {over}")
    largest = sorted((s for s in sections if is_copied(s)), key=lambda s: -s.tokens())[:10]
    lines.append("largest: " + ", ".join(f"{s.ref()} {s.tokens()}" for s in largest))
    if areas.failed or areas.unread:
        lines.append(f"area documents: cannot be read: {areas.failed or ', '.join(areas.unread)}")
    shown = areas.chosen if paths else sorted(areas.every, key=lambda s: -s.tokens())[:10]
    if shown:
        room = area_room(sections, paths, limit)
        left = fill(shown, room)[1] if paths else [s for s in shown if s.tokens() > room]
        lines.append(f"area documents, room {room}: " + ", ".join(f"{s.title} {s.tokens()}" for s in shown)
                     + (f"; left out: {', '.join(s.title for s in left)}" if left else ""))
    return lines


def unscoped(sections, limit):
    """A line when no section says which files it is for and the rules are more than an agent gets by default; else "".
    A project that raised the limit has the same cost, so the default counts."""
    need = sum(s.tokens() for s in sections if is_copied(s))
    if need <= min(limit, DEFAULT_LIMIT) or any(s.tags for s in sections):
        return ""
    left = select(sections, [], limit)[1]
    return (f"no section of constitution.md says for which files it is (`Applies to:`), so every agent and step gets the same rules, "
            f"about {need} tokens" + (f"; over the limit of {limit}, so none gets {', '.join(s.ref() for s in left)}" if left else "")
            + ". `/frg:constitute applies-to` proposes these lines; it changes no word of a rule")


def whole_lines(text):
    """The lines as parse() counts them, each with its end."""
    return re.findall(r"[^\n]*\n|[^\n]+", text)


def with_scopes(text, wanted):
    """(the text with these `Applies to:` lines, the numbers of the lines added, what is wrong). `wanted`: section -> patterns."""
    lines, sections, starts, fence, wrong = whole_lines(text), parse(text), [], "", []
    for number, line in enumerate(lines):
        before, fence = fence, fence_after(line, fence)
        if not before and not fence and len(starts) < len(sections) and line.rstrip("\r\n") == sections[len(starts)].heading.rstrip("\r"):
            starts.append(number)
    places = {}
    for name, tags in wanted.items():
        found = [s for s in sections if s.number == name or (not s.number and s.title == name)]
        if len(found) != 1:
            wrong.append(f"{name}: {'no section' if not found else f'{len(found)} sections'} of this number or title")
        elif found[0].own_tags:
            wrong.append(f"{name}: has a line already ({', '.join(found[0].own_tags)}); it is changed by hand")
        elif not tags:
            wrong.append(f"{name}: no pattern")
        else:
            places[starts[found[0].order]] = tags
    out, added = [], []
    for number, line in enumerate(lines):
        end = "\r\n" if line.endswith("\r\n") else "\n"
        out.append(line)
        if number in places:
            following = lines[number + 1] if number + 1 < len(lines) else end
            if not line.endswith("\n"):
                wrong.append("a heading that ends the file has no rules")
            for new in [end, "Applies to: " + ", ".join(f"`{tag}`" for tag in places[number]) + end] + ([end] if following.strip() else []):
                added.append(len(out))
                out.append(new)
    return "".join(out), added, wrong


def scope(path, root, asked, files, limit, write):
    with open(path, encoding="utf-8", newline="") as handle:
        text = handle.read()
    wanted = {}
    for one in asked:
        name, _, tags = one.rpartition("=")
        wanted[name.strip()] = [tag.strip().strip("`") for tag in re.split(r",(?![^{]*\})", tags) if tag.strip()]
    new, added, wrong = with_scopes(text, wanted)
    old_sections, sections = parse(text, root), parse(new, root)
    if not wrong:
        wrong = [f"{s.ref()}: the line is not read as patterns" for s in sections
                 if (s.number or s.title) in wanted and s.own_tags != wanted[s.number or s.title]]
    if wrong or not wanted:
        print("\n".join(wrong or ["name a section and its patterns: '3.4=src/**,test/**'"]) + "\nNothing was written.")
        return 1
    print(*unmatched(sections, root), sep="\n", end="\n" if unmatched(sections, root) else "")
    for file in files or [""]:
        paths = candidate_paths(file, root) if file else []
        had, cut_before, _ = select(old_sections, paths, limit)
        has, cut, _ = select(sections, paths, limit)
        need = [sum(s.tokens() for s in one) for one in (had + cut_before, has + cut)]
        got = [{s.order for s in one} for one in (had, has)]
        said = [f"{file or 'no code file named'}: rules for it {need[0]} -> {need[1]} tokens, delivered {sum(s.tokens() for s in had)} -> {sum(s.tokens() for s in has)}"]
        for title, names in (("no longer gets", [s.label() for s in sections if s.order in got[0] - got[1]]),
                             ("gets now", [s.label() for s in sections if s.order in got[1] - got[0]]),
                             ("over the limit, not delivered", [s.label() for s in cut])):
            said += [f"  {title}: {'; '.join(names)}"] if names else []
        print("\n".join(said))
    if not write:
        files = project_files(root)
        print(*(outside(s, files) for s in sections if (s.number or s.title) in wanted), sep="\n")
        print("Nothing was written: --write adds the lines.")
        return 0
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write(new)
    with open(path, encoding="utf-8", newline="") as handle:
        kept = "".join(line for number, line in enumerate(whole_lines(handle.read())) if number not in added)
    if kept != text:
        with open(path, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)
        print("rules-for: the file without the new lines is not the old one; the old one is back")
        return 1
    print(f"Written: {len(wanted)} `Applies to:` lines. Without them the file equals the old one, byte for byte.")
    return 0


def bound_map(root):
    """(what is wrong with the profile, the pattern that finds a rule's id, the ids of a map outside constitution.md)."""
    profiles, checker = sibling("quality_profile"), sibling("check-enforcement-map")
    try:
        bound = profiles.load(os.path.join(root, ".claude", profiles.BINDING_NAME)).get("enforcementMap") or {}
        pattern = re.compile(bound["rulePattern"]) if bound.get("rulePattern") else None
        rows = []
        if pattern and bound.get("doc") not in (None, "constitution.md"):
            with open(os.path.join(root, bound["doc"]), encoding="utf-8") as handle:
                rows = checker.parse_map(handle.read().splitlines(), bound["heading"])
        return "", pattern, {name for name, _ in rows}
    except profiles.MissingProfile:
        return "", None, set()
    except (profiles.ProfileError, OSError, ValueError, KeyError, re.error) as error:
        return f"the enforcement map cannot be read: {error}", None, set()


def renamed(sections, root):
    """The numbered sections of the template that are missing here or have another title: commands cite them by number."""
    try:
        with open(os.path.join(root, ".claude", "templates", "constitution.template.md"), encoding="utf-8") as handle:
            wanted = parse(handle.read())
    except (OSError, UnicodeDecodeError):
        return []

    def name(title):
        return re.sub(r"\[[^\]]*\]|\([^)]*\)", "", title).strip().lower()

    titles = {s.number: name(s.title) for s in sections if s.number}
    return [s.label() for s in wanted if s.number and "greenfield-only" not in s.title and titles.get(s.number) != name(s.title)]


def project_files(root):
    git_read, profiles = sibling("git_read"), sibling("quality_profile")
    try:
        return git_read.paths(profiles.source_root(root), "ls-files", "--cached", "--others", "--exclude-standard")
    except (git_read.GitError, profiles.ProfileError):
        return []


def outside(section, files):
    """The kinds of files a section would not reach: a rare one and one at the root by name, the others by extension with the
    top folders that hold them."""
    kinds = {}
    for file in files:
        if not file.startswith((".claude/", "scripts/forge/", "specs/")) and not matches(section.tags, [file]):
            name = os.path.basename(file)
            kinds.setdefault(name if "/" not in file else "*" + (os.path.splitext(name)[1] or name), []).append(file)
    said = []
    for kind, held in sorted(kinds.items(), key=lambda one: (-len(one[1]), one[0])):
        folders = sorted({file.split("/")[0] + "/" for file in held if "/" in file})
        said.append(", ".join(held) if len(held) < 3 else f"{kind} ({len(held)}: {', '.join(folders)})")
    return f"{section.ref()} would not reach: " + ("; ".join(said) or "nothing")


def unmatched(sections, root):
    """A line for each `Applies to:` pattern that matches no file."""
    files = project_files(root)
    if not files:
        return []
    return [f"{s.ref()}: `Applies to:` {tag} matches no file" for s in sections for tag in s.own_tags if not matches([tag], files)]


def said_in(section, lines, starts, found):
    """(number, block) of what a section says, without headings, its paths, quotations, comments and placeholders."""
    first = starts[section.order]
    last = starts[section.order + 1] if section.order + 1 < len(starts) else len(lines) + 1
    for i, block in enumerate(found):
        line = lines[block.line - 1].strip()
        silent = line.startswith((">", "<!--")) or not line.strip("-*_ ") or line.strip("._*") == "None found" \
            or PLACEHOLDER.search(line) or section.own_tags and APPLIES.match(line)
        if first < block.line < last and block.kind != "heading" and not silent:
            yield i, block


def in_form(text):
    """Whether this constitution says that its rules stand in the form."""
    return re.search(r"(?m)^\*\*Format\*\*: 2\s*$", re.split(r"(?m)^## ", text)[0]) is not None


def form(text, root):
    """(problems, notes, information) on the form of the rules."""
    rule_text = sibling("rule_text")
    found, sections, lines = rule_text.blocks(text), parse(text, root), text.split("\n")
    rules = rule_text.rules(text, found)
    inside = {i for rule in rules for i in range(rule.first, rule.last + 1)}
    starts, outside, fence = [], {}, ""  # the line of each section's heading; the lines that are no example, without code spans
    for number, line in enumerate(lines, 1):
        before, fence = fence, fence_after(line, fence)
        if not before and not fence:
            outside[number] = re.sub(r"`[^`]*`", "", line)
            if len(starts) < len(sections) and line == sections[len(starts)].heading:
                starts.append(number)
    problems, notes, old = [], unmatched(sections, root), []
    for section in sections:
        if "[universal]" in section.title or OPEN_TITLE.search(section.title) or PENDING_TITLE.search(section.title) \
                or any(ASIDE_TITLE.match(s.title) for s in [section] + section.parents):
            continue
        held, begun = list(said_in(section, lines, starts, found)), False
        body = lines[starts[section.order]:starts[section.order + 1] - 1 if section.order + 1 < len(starts) else len(lines)]
        empty = any(line.strip().strip("._*") == "None found" or PLACEHOLDER.search(line) for line in body)
        if all(block.kind == "text" for _, block in held) and (empty or any(section in s.parents for s in sections)):
            continue  # an opening, of a chapter or of a section that has no rule
        if held and not any(i in inside for i, _ in held):
            old.append(section.ref())
            problems.append(f"{section.ref()}: no rule in it has an id")
            continue
        problems += [f"line {block.line}, {section.ref()}: `Applies to:` counts only as the first line below the heading"
                     for _, block in held if APPLIES.match(lines[block.line - 1]) and not section.own_tags]
        for i, block in held:
            begun = begun or i in inside
            if i not in inside and (begun or block.kind != "text"):
                old += [section.ref()] if section.ref() not in old else []
                problems.append(f"line {block.line}, {section.ref()}: belongs to no rule: {' '.join(lines[block.line - 1].split())[:80]}")
    if problems:
        problems.append("  a rule is one list item with its id; an exception, a part, an example or a table is indented below its rule")
    seen, cited = {}, {}
    for rule in rules:
        if rule.id in seen:
            problems.append(f"line {rule.line}: {rule.id} is the id of line {seen[rule.id]} too: the newer rule gets the next free number")
        seen.setdefault(rule.id, rule.line)
    wrong, pattern, mapped = bound_map(root)
    problems += [wrong] if wrong else []
    missed = [rule.id for rule in rules if pattern and (pattern.search(lines[rule.line - 1]) or [None, None])[1] != rule.id]
    if missed:
        problems.append(f"`rulePattern` of the enforcement map does not find {named_some(missed, 5)}: `^- \\*\\*([A-Z]{{1,4}}-\\d+)\\.\\*\\*` does")
    prefixes = {rule.id.split("-")[0] for rule in rules}
    for where, words in [*((f"line {number}", line) for number, line in outside.items()), ("the enforcement map", " ".join(sorted(mapped)))]:
        for hit in re.finditer(r"(?<![\w-])([A-Z]{1,4})-\d+(?![\w-])", words):
            if hit.group(1) in prefixes:
                cited.setdefault(hit.group(), where)
    problems += [f"{where}: {name} is no rule" for name, where in cited.items() if name not in seen]
    problems += hidden_headings(text)
    gone = renamed(sections, root)
    if gone:
        problems.append(f"commands cite the template's sections by number, and these are missing or have another title: {', '.join(gone)}")
    told = []
    if rules:
        longest = sorted(rules, key=lambda rule: rule.start - rule.end)[:3]
        told.append(f"{len(rules)} rules with an id; the longest: " + ", ".join(f"{rule.id} {rule.end - rule.start} characters" for rule in longest))
    if not in_form(text):
        kept = [line for line in problems if "belongs to no rule" not in line and "counts only" not in line and "has an id" not in line and not line.startswith(" ")]
        sort = f"old form, {len(old)} sections: {', '.join(old)}; " if old else "old form; "
        return [], notes, [sort + "their rules hold and are delivered as they stand", *kept, *told]
    for rule in rules:
        words = " ".join(outside.get(n, "") for n in range(rule.line, rule.line + text[rule.start:rule.end].count("\n") + 1))
        dated = DATED.search(words.replace(rule.id, "", 1))
        if dated and dated.group() not in seen:
            notes.append(f"line {rule.line}: {rule.id} names a date, a ticket or a spec ({dated.group()}): that belongs into the commit message")
    return problems, notes, told


def check(text, root):
    problems, notes, told = form(text, root)
    told += [line for line in [unscoped(parse(text, root), token_limit(os.environ))] if line]
    count = sum(not line.startswith(" ") for line in problems)
    print("\n".join([line if line.startswith(" ") else f"- {line}" for line in problems] + [f"note: {line}" for line in notes]
                    + [f"information: {line}" for line in told]
                    + [f"rules-for: {count} problems in the form. It cannot see whether a rule is true, stands in the right place or "
                       "contradicts another, nor one that hides in an opening paragraph."]))
    return 1 if problems else 0


def token_limit(env):
    try:
        value = int(env.get("FORGE_RULES_TOKENS", ""))
    except ValueError:
        return DEFAULT_LIMIT
    return value if value > 0 else DEFAULT_LIMIT


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("mode", choices=("prompt", "select", "section", "index", "sizes", "check", "scope"))
    parser.add_argument("numbers", nargs="*")
    parser.add_argument("--files", nargs="+", default=[])
    parser.add_argument("--root", default=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--write", action="store_true", help="scope: add the lines")
    args = parser.parse_args(argv)
    root = os.path.abspath(args.root)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")  # a name or a document may hold what this output cannot encode
    try:
        with open(os.path.join(root, "constitution.md"), encoding="utf-8") as handle:
            text = handle.read()
    except (OSError, UnicodeDecodeError) as error:
        print(f"rules-for: constitution.md cannot be read: {error}", file=sys.stderr)
        return 2
    if args.mode == "check":
        return check(text, root)
    limit = args.limit or token_limit(os.environ)
    if args.mode == "scope":
        return scope(os.path.join(root, "constitution.md"), root, args.numbers, args.files, limit, args.write)
    sections = parse(text, root)
    paths = [p for f in args.files for p in candidate_paths(f, root)]
    if args.mode == "index":
        for section in sections:
            print(f"{section.ref()}\t{section.tokens()}\t{section.title}\t{', '.join(section.tags)}")
    elif args.mode == "sizes":
        print("\n".join(hidden_headings(text) + sizes(sections, paths, limit, areas_for(root, paths))))
    elif args.mode == "section":
        areas = areas_for(root, []) if any(n.endswith(".md") for n in args.numbers) else Areas()
        found = [s for n in args.numbers for s in under(sections, n) + [s for s in areas.every if s.title == n]]
        if not found:
            print(f"rules-for: no section {' '.join(args.numbers)}; see `rules-for.py index`"
                  + (f"; area documents: {areas.failed}" if areas.failed else ""), file=sys.stderr)
            return 2
        print("\n".join(s.text() for s in found), end="")
    else:
        work = []
        if args.mode == "prompt":
            prompt = sys.stdin.read()
            paths, work = code_files(prompt, root), work_in(prompt)
        print(render(sections, paths, limit, root, work=work), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
