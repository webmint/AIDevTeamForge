#!/usr/bin/env python3
"""The project's documents under `docs/`: which one covers what, which are broken, which are out of date.

The document of an area goes where its code is in the source tree: `src/billing/` has `docs/billing.md`, and
`packages/core/src/auth/` has `docs/packages/core/auth.md`; `place` prints it. A directory of a technical layer
(`services/`, `components/`; `LAYERS` below) is no area: code laid out by layer has `docs/features/<area>.md`, and a file
in a layer of a module belongs to the module (`src/billing/services/invoice.ts`: `docs/billing.md`). A shared library is
an area although its folder has a layer's name: `src/shared/` has `docs/features/shared.md`. In a Java, Kotlin,
Scala or Groovy tree the area starts below `src/main/java/com/acme/`. The
overview, the architecture, `docs/api/<resource>.md` and `docs/guides/<topic>.md` have fixed places. `DOCS_LAYOUT` in
`.claude/project-config.json` replaces the place of a kind (overview, architecture, features, api, guides) by a path
with `<names>` for the parts that vary, for example `{"features": "docs/packages/<package>/<area>.md"}`.

The structure of a document (four header fields, seven sections) is defined in `.claude/commands/_project-docs.md`.
The script looks at the `.md` files of `docs/features/`, `docs/api/` and `docs/guides/` and the other fixed places (or
those of `DOCS_LAYOUT`); and, anywhere under `docs/`, at a file with at least two of the header fields, and at one that
mirrors a source directory or file: its path does (`docs/packages/core/auth.md`: `packages/core/auth/`, with a `src/` at
any position, or `auth.ts` there; names are compared in kebab-case; tests, the files at the top of the source root and the
directories beside its `src/`, such as `infra/`, do not count), and most of the source files and directories its text names
lie there. So a page on how to deploy is not taken for the document of `src/deployment/`. Other `.md` files under `docs/` belong to the project: they are never checked,
only `index` and `place` name them.

Usage:
  python3 scripts/forge/project-docs.py index [--for <path> ...] [--root <dir>]
      One line per document: path, what it covers, sources, entry points, and `stale` when a source changed after the
      document was last checked. With `--for`: only the documents that cover one of the paths (a file or a directory),
      then one `no document: <path>` line per path that none covers, with the documents of areas that have a source file
      in the same directory (`| beside sources of: <doc>, ...`). The project's other documents come last: those whose
      text names one of the paths, or without `--for` only how many there are.
  python3 scripts/forge/project-docs.py changed [<doc> ...] [--since <commit> | --for <path> ...] [--root <dir>]
      The changed source files as a writer needs them: under each document those that changed since it was checked, then
      those in no document (or only in the overview or the architecture), also when the run is limited. The base is the last
      commit that touched `docs/`, in a wrapper project the last source commit before it; a stale document counts from
      its own check, and one that is not stale has been compared with its files already. `--since`: every document, from
      that commit (of the source repository). `--for`: no comparison, every file of these paths. With documents named,
      the others get a line with their number of files. A rename is a deleted and a new file. Lock files, `node_modules/`, `dist/`,
      `build/`, binary files, Markdown and Forge's own folders are only counted, and so are tests in no document: a test
      shows a rule, it decides none. A document that is stale by such files alone says so and names them.
  python3 scripts/forge/project-docs.py answered <list> <report> ... [--root <dir>]
      Compares a saved output of `changed` with the `file:` lines of the writers' reports (`_project-docs.md`, "The
      Report"): the files that go back to the writer (no answer, not read, a line that is not there, a document without
      the file in its Sources, a rule of a document of this run), then the rules for the user, which belong to a
      document outside the run or to none. It sees that a file has an answer, never whether the answer is true.
  python3 scripts/forge/project-docs.py rules [specs/<dir> | <file>] [--base <commit>] [--root <dir>]
      The section "Business Rules" of the spec, the light plan or the file named, against the documents. Without `--base`,
      before the user is asked: each entry can be read, the words of today are a rule of its document (or stand in
      constitution.md), and which entries touch a confirmed rule, so that they need a question of their own. With it, at the
      close: each new rule stands in its document, marked and in the approved words, each old one is gone, and no other
      confirmed rule differs from that commit. Without a file: only the last point.
  python3 scripts/forge/project-docs.py moved [--base <commit>] [--root <dir>]
      Compares constitution.md with that commit (HEAD): each sentence that is no longer in it stands in the Rules of exactly
      one document, or in another document of `docs/`; marked, unless it was `from code, not confirmed`. A tag in square
      brackets and a file reference may stay behind.
  python3 scripts/forge/project-docs.py place <path> ... [--root <dir>]
      Where a new document goes for one area whose sources are these paths (they need not exist yet). A part in `<>` is
      for the caller to name: the paths lie in several places, or name a layer only. Then one line for each document that
      is there already: `exists: <doc>`, the area's document (at that place, or its sources hold all the paths), and
      `the project's own: <doc>`, another document at the area's place; the place printed is then in `docs/features/`.
  python3 scripts/forge/project-docs.py places [--root <dir>]
      Where each kind of document goes, one `<kind>: <path>` line each.
  python3 scripts/forge/project-docs.py removed [--root <dir>]
      The documents deleted from `docs/` within the last year, newest first, each with its title, its length and the
      command that prints its text. Placeholders are left out.
  python3 scripts/forge/project-docs.py check [<doc> ...] [--root <dir>]
      The problems of every document (or of those named), then the stale ones with the source files that changed, and
      the notes on its Rules (information): `no source: `, the file that decides a rule is in no source of the document;
      `rule not read: `, a rule names what a `Not read: ` line of Not here says nobody has read; `rule twice: `, a confirmed
      rule that also stands in constitution.md or in another document, so that agents get it twice.
  python3 scripts/forge/project-docs.py stamp <doc> ... [--root <dir>]
      Checks each document and writes its `**Checked**` line; a document with a problem is not written, and one that is
      not under `docs/` is refused. A link to a document that does not exist is printed and does not hold the line back:
      documents written together link to each other before all of them are there. `check` counts it as a problem.
      A note on the Rules does hold it back: whoever stamps can add the file to Sources, or read it. In `check` it is
      information, so that a document stamped before these notes existed stays valid.

The document of an area is every one with the header except the overview and the architecture; `rules-for.py` delivers
its Rules to the agents that change its sources. A line there ends with what decides the rule, after a dash:
`` — `symbol` (`path`) `` or `` — `path:12` ``. When that file is in no source, neither the delivery nor `stale` would
notice a change of it. What the sentence before the dash names decides nothing.

`- [confirmed] <the rule>`: the user approved these words. The mark is written at the close of the work that agreed the rule,
or when the rule moves out of the constitution; `rules` and `moved` compare. Anywhere else it is a problem.

Problems: a missing, empty or unfilled header field; a missing, repeated, empty or misplaced section; a source that
does not exist or is the whole source root; outside code blocks, a path in backticks that does not exist (a path git
ignores is build output and passes), a line past the end of its file, a symbol written as `` `symbol` (`path`) `` that
the file does not contain, a relative link to a missing file, and a document called "(planned)" that exists.

`**Checked**: <date>, sources <stamp>`: the stamp is a hash of the content of the source files, not a commit: the
commit a document is written on disappears when the feature is squashed. The changed files of a stale document are
those that differ from the commit that last changed its `**Checked**` line.

A document with none of the header fields is in free form (written by hand, or by Forge before this structure). It has no
problems and no stamp: `index` shows its title and first line, and `--for` finds it by the file names in its text, by
the source it mirrors, or in a fixed place by its own name (`docs/features/auth.md` covers a file in a directory
`auth/`; not the overview and the architecture). One with at least two headings of the
formats Forge wrote before is printed as `free form, by an older Forge`; any other counts as written by hand. A placeholder of `/frg:setup-wizard` is printed as `stub, not written yet`.

Paths in a document are relative to the project root. In a wrapper project (`SOURCE_ROOT` in project-config.json) a path
relative to the source root is accepted too, and git runs in the repository the source belongs to.

Exit codes: 0 no problems (stale, notes on Rules and free form are information), 1 problems, 2 a usage or git error.
Python 3.9+, standard library only.
"""
from __future__ import annotations

import argparse
import collections
import datetime
import fnmatch
import functools
import hashlib
import itertools
import json
import os
import re
import shlex
import sys
from typing import Callable, Dict, Iterable, List, NamedTuple, Optional, Pattern, Set, Tuple

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comment_lint  # noqa: E402
import git_read  # noqa: E402
import quality_profile  # noqa: E402  (sibling module; path set above)
import spec_refs  # noqa: E402

FIELDS = ("Covers", "Sources", "Entry points", "Checked")
SECTIONS = ("Behaviour", "Contracts", "Rules", "Flow", "Extend and reuse", "Pitfalls", "Not here")
EMPTY_SECTION = "None found."
CONFIRMED = "[confirmed]"  # before a rule whose words the user approved
CONSTITUTION = "constitution.md"
STRUCTURE = ".claude/commands/_project-docs.md"
LAYOUT = {"overview": "docs/overview.md", "architecture": "docs/architecture.md", "features": "docs/features/<area>.md",
          "api": "docs/api/<resource>.md", "guides": "docs/guides/<topic>.md"}
LAYOUT_KEY = "DOCS_LAYOUT"  # of .claude/project-config.json
AREA = "<area>"
BY_SOURCE = ("where the code is in the source tree, or docs/features/<area>.md for code laid out by layer; "
             "`project-docs.py place <source path> ...` prints it")
# Directories that hold one technical layer of many areas, never an area. Not here: names that are as often a product's
# own subject (`templates`, `config`, `jobs`).
LAYERS = frozenset(name for one in (
    "action adapter component composable constant controller decorator directive domain dto enum guard handler helper hook "
    "http interceptor interface lib mapper middleware mixin model page presentation reducer resolver route router schema screen "
    "selector serializer service store type typing util validator view").split() for name in (one, one + "s")) - {"libs"} | frozenset(
    "application common dao daos entity entities infrastructure repository repositories shared utility utilities".split())
# A directory below one of these is a package or a module, whatever its name (`packages/utils/`).
CONTAINERS = frozenset(("apps", "crates", "libs", "modules", "packages", "pkg", "plugins", "projects", "workspaces"))
# Layers whose folder, outside a module, is an area: what it holds is used by all the others.
LIBRARIES = frozenset("common helper helpers shared util utils utility utilities".split())
# File names that say nothing about the area, and the last words of a file name that do not belong to it.
ENTRY_FILES = frozenset(("app", "index", "init", "main", "mod"))
JVM_LANGUAGES = frozenset(("groovy", "java", "kotlin", "scala"))
REVERSE_DOMAINS = frozenset(("app", "com", "dev", "io", "net", "org"))
FILE_ROLES = LAYERS | {"module", "spec", "test"}
NOT_SOURCE = (".claude", "docs", "specs")  # at the top of the source tree
BUILT = frozenset(("node_modules", "dist", "build"))
MAX_SUMMARY = 160
LIST_HEAD = ("Open every file listed here and answer for it, also in a run limited to some documents: the limit says which documents "
             "are edited, not which files are read. The form: `.claude/commands/_project-docs.md`, \"The Report\".")
STUB_LINES = 15  # a longer document with a TODO in it is somebody's text

_FIELD_RE = re.compile(r"^\*\*(%s)\*\*:[ \t]*(.*?)[ \t]*$" % "|".join(FIELDS))
_CHECKED_RE = re.compile(r"^\d{4}-\d{2}-\d{2}, sources ([0-9a-f]{12})$")
_PATH_RE = re.compile(r"^(?P<path>[\w@.+()\[\]-]*(?:/[\w@.+()\[\]-]+)*/?)(?::(?P<start>\d+)(?:-(?P<end>\d+))?)?$")
_EXT_RE = re.compile(r"\.[A-Za-z][A-Za-z0-9]*$")
_SYMBOL_RE = re.compile(r"^(?:[\w$]+(?:\.|::|#))*([A-Za-z_$][\w$]*[?!]?)(?:[(<].*)?$")
_LINK_RE = re.compile(r"\]\(([^)#\s]+)(?:#[^)]*)?\)")
_NAMED_RE = re.compile(r"[\w@+.-]+(?:/[\w@+.-]+)*")  # what may be a path in prose
_NOT_READ_RE = re.compile(r"[ \t]*(?:[-*+] )?\**Not read\b", re.I)  # a line of Not here
# What stands between the code spans at the end of a rule, and what separates them from its sentence.
_GLUE_RE = re.compile(r"[\s,;()+&/]*(?:(?:and|in|or)\b[\s,;()]*)?")
_APART_RE = re.compile(r"(?:^|[—–:;.|]|\s-)[\s(]*$")
_ITEM_RE = re.compile(r"^\s*(?:[-*+]|\d+\.) +(?P<mark>\[confirmed\] +)?(?P<text>\S.*?)\s*$")
_MARK_RE = re.compile(r"\[confirmed\]", re.I)
# A tag of the constitution (`[convention]`, `[confirmed: ...]`) and the mark of a rule nobody has confirmed.
_TAG_RE = re.compile(r"\[(?:convention|extracted|enforced|recommended|universal|confirmed|project-specific|greenfield-only)\b[^\[\]]*\]", re.I)
_UNCONFIRMED_RE = re.compile(r"[,;(]?\s*`?from code, not confirmed`?\)?", re.I)
_FILE_REF_RE = re.compile(r"\(\s*(?:`[\w@.+*\[\]-]*[/.][\w@.+*/\[\]-]*(?::[\d-]+)?`[,;\s]*)+\)")
_SENTENCE_RE = re.compile(r"(?<=[.!?])[\"\u201d\u00bb)]*\s+(?=[^\sa-z])")
_AGREED_RE = re.compile(r"^(#{2,4}) (?:\d+[a-z]?\. )?Business Rules\b.*$", re.M)
_ENTRY_RE = re.compile(r"[-*] (add|change|drop), `?([^`\s]+\.md)`?\s*$")
_WORDS_RE = re.compile(r"\s+[-*] (today|new): (\S.*?)\s*$")
MIN_WORDS = 4  # a shorter piece ("draft", "none") stands in many places by chance
_LOCK_RE = re.compile(r"(?:^|[.-])lock(?:b|file)?(?:\.(?:json|ya?ml|hcl))?$|^go\.sum$|^npm-shrinkwrap\.json$")
_PLANNED_RE = re.compile(r"([\w@+./-]+\.md)[`)\]]* \(planned\b", re.I)


OLD_FORGE_HEADINGS = {
    "What This Project Does", "Module Map", "Cross-Module Dependencies", "Architecture Pattern", "Layer Boundaries",
    "Module Structure", "Key Patterns", "Key Domain Types", "Overview", "Key Components", "How It Works", "Public API",
    "Dependencies", "Key Types", "Business Rules", "Usage", "Configuration", "Related", "Endpoints", "Types", "Notes",
}


class DocsError(Exception):
    """Git or the project config cannot answer."""


class Doc(NamedTuple):
    path: str                # relative to the project root
    text: str
    fields: Dict[str, str]
    sources: List[str]

    @property
    def free_form(self) -> bool:
        return not self.fields


def spans(text: str) -> List[str]:
    """The contents of the code spans of one line."""
    return [content.strip() for _, _, content in spec_refs.code_spans(text)]


def parse(path: str, text: str) -> Doc:
    """The header fields stand between the title and the first section."""
    head = next((s for s in spec_refs.split_sections(text) if not s.title), None)
    fields: Dict[str, str] = {}
    for line in head.body if head else []:
        found = _FIELD_RE.match(line.rstrip("\r"))
        if found:
            fields.setdefault(found.group(1), found.group(2))
    return Doc(path, text, fields, spans(fields.get("Sources", "")))


@functools.lru_cache(maxsize=None)
def kebab(name: str) -> str:
    """A name of the source tree as a document's file name: `UserProfile` and `user_profile` are `user-profile`."""
    split = re.sub(r"([a-z0-9])([A-Z])|([A-Z]{2,})([A-Z][a-z])", r"\1\3-\2\4", name)
    return "-".join(re.findall(r"[^\W_]+", split)).lower()


def trim(parts: List[str]) -> List[str]:
    """A path without what a JVM build puts between `src` and the areas: the source set, the language and the company's
    reversed domain (`src/main/java/com/acme/billing`: `src/billing`)."""
    for i in range(len(parts) - 2):
        if parts[i] == "src" and parts[i + 2] in JVM_LANGUAGES:
            rest = parts[i + 3:]
            return parts[:i + 1] + (rest[2:] if len(rest) > 2 and rest[0] in REVERSE_DOMAINS else rest)
    return parts


def mirror_key(parts: List[str]) -> Tuple[str, ...]:
    """A path as it is compared between `docs/` and the source tree."""
    return tuple(filter(None, (kebab(part) for part in trim(parts) if part != "src")))


def file_area(name: str) -> str:
    """The area a file of a layer is named after: `auth` for `auth.service.ts`, `AuthService.java` and `useAuth.ts`;
    empty when the name says only what kind of file it is (`index.ts`)."""
    words = kebab(os.path.splitext(name)[0]).split("-")
    while words and words[-1] in FILE_ROLES:
        words.pop()
    if len(words) > 1 and words[0] == "use":
        words.pop(0)
    return "" if len(words) == 1 and words[0] in ENTRY_FILES else "-".join(words)


def inside(full: str, sources: Iterable[str]) -> bool:
    """Whether a path is one of the sources or inside one."""
    return any(full == s or full.startswith(s + os.sep) for s in sources)


def overlap(full: str, sources: Iterable[str]) -> bool:
    """The same, or it holds one."""
    sources = list(sources)
    return inside(full, sources) or any(s.startswith(full + os.sep) for s in sources)


def plain(text: str) -> str:
    """Words as they are compared: without bold and code marks, spaces and the punctuation at the end."""
    text = re.sub(r"\s+([.,;:])", r"\1", " ".join(re.sub(r"\*\*|`", "", text).split()))
    return text.strip(" .,;:|\u2014\u2013")


def bare(text: str) -> str:
    """The same without what may stay behind when a rule moves: tags, the mark of an unconfirmed rule, file references."""
    for pattern in (_UNCONFIRMED_RE, _TAG_RE, _FILE_REF_RE):
        text = pattern.sub(" ", text)
    return plain(text.replace("\\|", "|"))


def rule_words(line: str) -> str:
    """The words of a rule, without its item marker, its mark and the place that decides it."""
    item = _ITEM_RE.match(line)
    text = item.group("text") if item else line
    places = deciding(text)
    if places:
        before = text[:spec_refs.code_spans(text)[-len(places)][0]]
        if any(is_place for _, is_place in places) or re.search(r"\s[\u2014\u2013]\s*$", before):
            text = before
    return plain(text)


def holds(text: str, words: str) -> bool:
    """Whether a compared text has these words, as whole words."""
    return re.search(r"(?<!\w)%s(?!\w)" % re.escape(words), text) is not None


class Rule(NamedTuple):
    path: str
    number: int
    marked: bool
    words: str   # as compared
    line: str    # the whole line, as compared
    bare: str    # that without tags and file references


class Entry(NamedTuple):
    """One line of a section "Business Rules" with the words below it, as they are written there."""
    kind: str    # add, change, drop
    path: str
    today: str
    new: str


def agreed_text(text: str) -> Optional[str]:
    """The section "Business Rules" of a spec, a light plan or a marker; None without one. The last one counts: a request
    quoted above it may have the same heading."""
    found = None
    for found in _AGREED_RE.finditer(text):
        pass
    if not found:
        return None
    rest = text[found.end():]
    end = re.search(r"^#{1,%d} " % len(found.group(1)), rest, re.M)
    return (rest[:end.start()] if end else rest).strip()


def agreed(text: str) -> Tuple[List[Entry], List[str]]:
    """(the entries of such a section, what is wrong with it)."""
    entries: List[Entry] = []
    wrong: List[str] = []
    for line in text.splitlines():
        head, words = _ENTRY_RE.match(line), _WORDS_RE.match(line)
        if head:
            entries.append(Entry(head.group(1), head.group(2), "", ""))
        elif words and entries and not getattr(entries[-1], words.group(1)):
            entries[-1] = entries[-1]._replace(**{words.group(1): words.group(2)})
        elif line.strip() and not re.fullmatch(r"[-*]?\s*none\.?", line.strip(), re.I):
            wrong.append(f"cannot read: {line.strip()} -> `- add, `<document>``, below it `  - new: <the rule>` on one line; change and drop: `  - today: ` too")
    for entry in entries:
        for name, kinds in (("today", ("change", "drop")), ("new", ("add", "change"))):
            if (entry.kind in kinds) != bool(getattr(entry, name)):
                wrong.append(f"{entry.kind}, {entry.path}: {'no' if entry.kind in kinds else 'has a'} line `{name}:`")
    return entries, wrong


class Sentence(NamedTuple):
    number: int        # its line in the constitution
    words: str         # as compared
    unconfirmed: bool  # the rule carried the mark `from code, not confirmed`


def sentences(text: str) -> Tuple[List[Sentence], List[str]]:
    """(the sentences and table cells of a constitution, the tags and file references that are no words of a rule)."""
    found, tags, fence = [], [], None
    for number, line in enumerate(text.split("\n"), 1):
        before, fence = fence, spec_refs.fence_update(fence, line)
        whole = line.strip()
        if before is None and (fence is not None or whole.startswith("#")) or re.fullmatch(r"[|\s:-]*|None found\.", whole) or "to populate_" in whole:
            continue
        unconfirmed = bool(_UNCONFIRMED_RE.search(line))
        for pattern in (_UNCONFIRMED_RE, _TAG_RE, _FILE_REF_RE):
            tags += [match.group().strip(" ,;") for match in pattern.finditer(line)]
            line = pattern.sub(" ", line)
        line = re.sub(r"^\s*(?:>\s*)?(?:(?:[-*+]|\d+\.)\s+)?", "", line)
        for cell in re.split(r"(?<!\\)\|", line) if whole.startswith("|") else [line]:
            for piece in _SENTENCE_RE.split(cell.replace("\\|", "|")):
                if re.search(r"\w", piece):
                    found.append(Sentence(number, plain(piece), unconfirmed))
    return found, tags


def deciding(line: str) -> List[Tuple[str, bool]]:
    """The code spans that end a rule after a dash or another separator, each with whether it is written as a place:
    in parentheses, after `in`, or with a line number. None when words join the last one to the sentence."""
    code = spec_refs.code_spans(line)
    if not code or line[code[-1][1]:].strip(" \t\r).|"):
        return []
    first = len(code)
    for i in range(len(code) - 1, -1, -1):
        if _APART_RE.search(line[code[i - 1][1] if i else 0:code[i][0]]):
            first = i
        if not i or not _GLUE_RE.fullmatch(line[code[i - 1][1]:code[i][0]]):
            break
    found, depth = [], 0
    for i in range(first, len(code)):
        between = line[code[i - 1][1]:code[i][0]] if i > first else ""
        depth += between.count("(") - between.count(")")
        cited = _PATH_RE.match(code[i][2].strip())
        found.append((code[i][2].strip(), depth > 0 or between.strip() == "in" or bool(cited and cited.group("start"))))
    return found


_LISTED_RE = re.compile(r"- (.+?)(?:: (?:new|changed|deleted|uncommitted)\b.*| \| beside sources of: .*)?$")
_ANSWER_RE = re.compile(r"\s*(?:[-*] )?`?file: (.+?) \| (.+?)`?\s*$")
_BELONGS_RE = re.compile(r"belongs to (no document|\S+\.md)`?(?:\s*\([^)]*\))?(?::\s*(.+))?$")
_CITED_RE = re.compile(r"(\S+\.md):((?:\d+(?:-\d+)?(?:,\s*)?)+)")


def listed(text: str) -> Tuple[List[str], Set[str]]:
    """The files of a saved output of `changed`, and the documents of the run."""
    files: Dict[str, None] = {}
    documents, heading = set(), ""
    for line in text.splitlines():
        if line.startswith("### "):
            heading = line[4:].split(" (")[0]
            documents |= {heading} if heading.endswith(".md") else set()
        found = _LISTED_RE.match(line)
        if found and heading and heading != "Documents out of this run":
            files[found.group(1)] = None
    if not heading:
        raise DocsError("the list is no output of `project-docs.py changed`")
    return list(files), documents


class Changes(NamedTuple):
    about: str                       # what was compared
    files: Dict[str, str]            # absolute path -> `new`, `changed`, `deleted`, `uncommitted, do not edit`
    left_out: Set[str]               # changed files that are no source, absolute


class Project:
    def __init__(self, root: str):
        self.root = os.path.abspath(root)
        self.unread: List[str] = []  # the documents `areas` could not read
        self._blobs: Dict[str, str] = {}
        self._absolute: Dict[str, str] = {}

    @functools.cached_property
    def source(self) -> str:
        """The absolute source root."""
        try:
            return quality_profile.source_root(self.root)
        except quality_profile.ProfileError as exc:
            raise DocsError(str(exc)) from exc

    # -- where documents are

    def documents(self) -> List[Doc]:
        """The documents of the fixed places, kind by kind, then those found by their header or by the source they
        mirror."""
        return self._scan[0]

    def others(self) -> List[Doc]:
        """The project's own documents: every other one under `docs/`."""
        return self._scan[1]

    def _pages(self) -> List[str]:
        """The `.md` files under `docs/`."""
        found = []
        for folder, dirs, files in os.walk(os.path.join(self.root, "docs")):
            dirs[:] = [d for d in dirs if d != "node_modules" and not d.startswith(".")]
            found += [self.shown(os.path.join(folder, f)) for f in files if f.endswith(".md") and not f.startswith(".")]
        return sorted(found)

    @functools.cached_property
    def _scan(self) -> Tuple[List[Doc], List[Doc]]:
        found = self._pages()
        placed = [path for kind in self.places for path in sorted(found) if self.kind(path) == kind]
        ours, others = [self.read(path) for path in placed], []
        for path in sorted(set(found) - set(placed)):
            doc = self.read(path)
            (ours if len(doc.fields) > 1 or self.about(doc, self.mirrored(path)) else others).append(doc)
        return ours, others

    @functools.cached_property
    def places(self) -> Dict[str, Pattern[str]]:
        """The layout as patterns of paths."""
        return {kind: re.compile("[^/]+".join(map(re.escape, re.split(r"<[^<>/]+>", place))))
                for kind, place in self.layout().items()}

    def kind(self, path: str) -> Optional[str]:
        """The kind of document whose place this path is."""
        return next((kind for kind, place in self.places.items() if place.fullmatch(path)), None)

    @functools.cached_property
    def _listed(self) -> List[str]:
        """The files of the source tree, relative to the source root, without documents."""
        listed = git_read.paths(self.source, "ls-files", "-c", "-o", "--exclude-standard")
        return [path.rstrip("/") for path in listed if not path.endswith(".md")]

    @functools.cached_property
    def _by_name(self) -> Dict[str, Set[str]]:
        """Their absolute paths and those of their directories, by the last part."""
        names: Dict[str, Set[str]] = {}
        for path in self._listed:
            parts = path.split("/")
            for n in range(1, len(parts) + 1):
                names.setdefault(parts[n - 1], set()).add(os.path.join(self.source, *parts[:n]))
        return names

    def about(self, doc: Doc, sources: Set[str]) -> bool:
        """Whether most of the files and directories the text names lie in these sources. A single word is no path:
        `infra/` is as often the subject of a sentence as a place in the code."""
        if not sources:
            return False
        lies_here = []  # per name that exists in the source tree
        for name in {re.sub(r"^(?:\.\.?/)+", "", word).rstrip(".") for word in _NAMED_RE.findall(doc.text)}:
            found = [full for full in self._by_name.get(name.split("/")[-1], ()) if full.endswith("/" + name)]
            if found and ("/" in name or _EXT_RE.search(name)):
                lies_here.append(any(inside(full, sources) for full in found))
        return sum(lies_here) * 2 > len(lies_here)

    @functools.cached_property
    def _tree(self) -> Dict[Tuple[str, ...], Set[str]]:
        """The source directories and files (absolute) by the path of the document that mirrors them, which is without
        `src`. Asked for only when a document outside the fixed places has no header."""
        tree: Dict[Tuple[str, ...], Set[str]] = {}
        folders = set()
        for path in self._listed:
            parts = path.split("/")
            if parts[0] in NOT_SOURCE or parts[0].startswith(".") or comment_lint.TEST_PATH.search(path):
                continue
            folders.update(tuple(parts[:n]) for n in range(1, len(parts)))
            stem = os.path.splitext(parts[-1])[0]
            if len(parts) > 1 and kebab(stem) not in ENTRY_FILES:  # the files at the top are mostly configuration
                tree.setdefault(mirror_key(parts[:-1] + [stem]), set()).add(os.path.join(self.source, *parts))
        if ("src",) in folders:
            folders -= {parts for parts in folders if len(parts) == 1}  # beside it: `infra/`, `scripts/`
        for parts in folders:
            tree.setdefault(mirror_key(parts), set()).add(os.path.join(self.source, *parts))
        return tree

    def mirrored(self, path: str) -> Set[str]:
        """What a document outside the fixed places mirrors."""
        if path in (LAYOUT["overview"], LAYOUT["architecture"]):
            return set()
        key = mirror_key(path[len("docs/"):-len(".md")].split("/"))
        return self._tree.get(key, set()) if key else set()

    def place(self, paths: List[str]) -> str:
        """Where the document of the area with these sources goes."""
        own = self.own_layout().get("features")
        if own:
            return own
        places = [self._place(path) for path in paths]
        first = min(places, key=len)
        if any(place[:len(first)] != first for place in places):  # else one is the module, the others are inside it
            first = os.path.commonprefix([place[:-1] for place in places]) + [AREA]
        return f"docs/{'/'.join(first)}.md"

    def placed(self, paths: List[str]) -> List[str]:
        """The place, then what is there already."""
        place, lines = self.place(paths), []
        if place in [doc.path for doc in self.others()]:
            lines = [f"the project's own: {place}"]
            place = f"docs/features/{os.path.basename(place)}"
        full = [self.absolute(path) for path in paths]
        exists = [f"exists: {doc.path}" for doc in self.documents() if self.kind(doc.path) in (None, "features")
                  and (doc.path == place or all(self.covers(doc, one, inside) for one in full))]
        return [place, *exists, *lines]

    def _place(self, path: str) -> List[str]:
        """The place of one source, as the names below `docs/`."""
        full = self.absolute(path)
        if full != self.root and not full.startswith(self.root + os.sep):
            raise DocsError(f"not in the project: {path}")
        base = self.repository(full)
        parts = [] if full == base else trim(os.path.relpath(full, base).split(os.sep))
        planned = not os.path.exists(full) and not path.endswith("/") and _EXT_RE.search(path)
        stem = file_area(parts.pop()) if parts and (os.path.isfile(full) or planned) else ""
        found: List[Tuple[str, bool]] = []  # each name, and whether it is a layer
        module = False  # inside a module; a package with a `src/` of its own, or `app/`, is a source tree
        for i, part in enumerate(parts):
            name = kebab(part)
            package = (i > 0 and parts[i - 1] in CONTAINERS) or parts[i + 1:i + 2] == ["src"]
            if name and part != "src":
                layer = name in LAYERS and not package
                found.append((name, layer))
                module = module if layer else name not in ENTRY_FILES and parts[i + 1:i + 2] != ["src"]
        if stem and (not found or found[-1][1] and not module):
            found.append((stem, False))
        if not found:
            return [AREA]
        before = [name for name, _ in itertools.takewhile(lambda item: not item[1], found)]
        rest = found[len(before):]
        place = before + [name for name, layer in rest if not layer][:1]
        if rest and place == before and not module:
            in_lib = not before and len(rest) > 1 and rest[-2][0] == "lib"  # `lib/` holds libraries: `src/lib/http/`
            place += [rest[-1][0]] if rest[-1][0] in LIBRARIES or in_lib else []
        other_kind = self.kind(f"docs/{'/'.join(place)}.md") not in (None, "features") or place[:1] in (["api"], ["guides"])
        return place if before and not other_kind else ["features", *(place[-1:] or [AREA])]

    # -- documents that are gone

    def removed(self) -> List[Tuple[Doc, str]]:
        """The documents deleted from `docs/` within a year, newest first, each with the revision that still has it.
        No repository or no commit: nothing was removed."""
        if git_read.try_text(self.root, "rev-parse", "--verify", "--quiet", "HEAD") is None:
            return []
        log = git_read.text(self.root, "log", "--since=1.year", "--diff-filter=D", "-M", "--name-only", "--relative",
                            "--format=%x01%P", "-z", "--", "docs")
        found: Dict[str, Tuple[Doc, str]] = {}
        for entry in log.split("\x01")[1:]:
            parents, *names = (part.strip("\n") for part in entry.split("\0"))
            for path in names:
                if not path.endswith(".md") or path in found:
                    continue
                parent = parents.split()[0]
                text = git_read.try_text(self.root, "show", f"{parent}:./{path}")
                if text:
                    found[path] = parse(path, text), parent[:12]
        return [(doc, parent) for doc, parent in found.values() if not form(doc).startswith("stub")]

    def own_layout(self) -> Dict[str, str]:
        """The project's DOCS_LAYOUT."""
        path = os.path.join(self.root, ".claude", "project-config.json")
        try:
            with open(path, encoding="utf-8") as handle:
                data = json.load(handle)
        except FileNotFoundError:
            data = {}
        except (OSError, ValueError) as exc:
            raise DocsError(f"cannot read .claude/project-config.json: {exc}") from exc
        own = data.get(LAYOUT_KEY) if isinstance(data, dict) else None
        if own is None:
            return {}
        if not isinstance(own, dict) or not own:
            raise DocsError(f"{LAYOUT_KEY} must be an object such as {{\"features\": \"{LAYOUT['features']}\"}}")
        for kind, place in own.items():
            if kind not in LAYOUT:
                raise DocsError(f"{LAYOUT_KEY}: unknown kind {kind!r} (one of {', '.join(LAYOUT)})")
            if not isinstance(place, str) or not re.fullmatch(r"docs/(?:[^/]+/)*[^/]+\.md", place) or ".." in place:
                raise DocsError(f"{LAYOUT_KEY}.{kind}: a path under docs/ that ends in .md, with <names> for the parts that vary")
        return own

    def layout(self) -> Dict[str, str]:
        """The fixed places: the default ones, with those the project's DOCS_LAYOUT names replaced."""
        return {**LAYOUT, **self.own_layout()}

    # -- files

    def read(self, path: str) -> Doc:
        full = path if os.path.isabs(path) else os.path.join(self.root, path)
        try:
            with open(full, encoding="utf-8", errors="surrogateescape", newline="") as handle:
                text = handle.read()
        except OSError as exc:
            raise DocsError(f"cannot read {path}: {exc.strerror}") from exc
        return parse(os.path.relpath(full, self.root).replace(os.sep, "/"), text)

    def locate(self, path: str) -> Optional[str]:
        """The absolute path of a cited file or directory inside the project, or None."""
        for base in (self.root, self.source):
            full = os.path.normpath(os.path.join(base, path))
            if (full == self.root or full.startswith(self.root + os.sep)) and os.path.exists(full):
                return full
        return None

    def absolute(self, path: str) -> str:
        """As `locate`; a path that does not exist (a deleted file) is taken from the base that still has the longest
        part of it, the project root when both have none."""
        if path not in self._absolute:
            self._absolute[path] = self.locate(path) or self._planned(path)
        return self._absolute[path]

    def _planned(self, path: str) -> str:
        def known(base: str) -> int:
            parts = os.path.normpath(path).split(os.sep)
            return max((n for n in range(len(parts)) if n and os.path.isdir(os.path.join(base, *parts[:n]))), default=0)
        base = self.source if known(self.source) > known(self.root) else self.root
        return os.path.normpath(os.path.join(base, path))

    def shown(self, full: str) -> str:
        return os.path.relpath(full, self.root).replace(os.sep, "/")

    def repository(self, full: str) -> str:
        inside = full == self.source or full.startswith(self.source + os.sep)
        return self.source if inside else self.root

    def ignored(self, path: str) -> bool:
        full = self.absolute(path)
        repo = self.repository(full)
        try:
            git_read.run(repo, "check-ignore", "-q", os.path.relpath(full, repo) + ("/" if path.endswith("/") else ""))
        except git_read.GitError:
            return False
        return True

    # -- source files and their stamp

    def source_files(self, doc: Doc) -> List[str]:
        """The files of the document's sources that git tracks or would track, absolute, sorted."""
        files = set()
        for path in doc.sources:
            full = self.locate(path)
            if full:
                repo = self.repository(full)
                listed = git_read.paths(repo, "ls-files", "-c", "-o", "--exclude-standard", "--", os.path.relpath(full, repo))
                files.update(f for f in (os.path.join(repo, rel) for rel in listed)
                             if os.path.isfile(f))
        return sorted(files)

    def stamp(self, doc: Doc) -> str:
        files = self.source_files(doc)
        for repo in {self.repository(f) for f in files}:
            wanted = [f for f in files if self.repository(f) == repo and f not in self._blobs]
            if wanted:
                blobs = git_read.blobs(repo, [os.path.relpath(f, repo) for f in wanted])
                self._blobs.update({f: blobs[os.path.relpath(f, repo)] for f in wanted})
        digest = hashlib.sha256()
        for f in files:
            digest.update(f"{self.shown(f)}\0{self._blobs[f]}\n".encode("utf-8", "surrogateescape"))
        return digest.hexdigest()[:12]

    def stale(self, doc: Doc) -> bool:
        found = _CHECKED_RE.match(doc.fields.get("Checked", ""))
        return found is None or found.group(1) != self.stamp(doc)

    def changed_files(self, doc: Doc) -> Optional[List[str]]:
        """The files of its sources that changed since its check, as shown to the user; None as below."""
        changed = self.changed_since_check(doc)
        return None if changed is None else sorted(map(self.shown, changed))

    def changed_since_check(self, doc: Doc) -> Optional[Dict[str, bool]]:
        """The files of its sources, absolute, that differ from the commit that last changed the `**Checked**` line, each
        with whether it is one somebody writes; None when there is no such commit. A wrapper's source repository is
        compared from its last commit before that one."""
        last = git_read.text(self.root, "log", "-1", "--format=%H %cI", r"-G^\*\*Checked\*\*", "--", doc.path).split()
        if not last:
            return None
        changed: Dict[str, bool] = {}
        for path in doc.sources:
            full = self.absolute(path)
            repo = self.repository(full)
            base = last[0] if repo == self.root else git_read.text(repo, "rev-list", "-1", f"--before={last[1]}", "HEAD").strip()
            if not base:
                return None
            rel = os.path.relpath(full, repo)
            changed.update((os.path.join(repo, name), repo != self.source or self._is_source(name, base))
                           for name in git_read.changed_paths(repo, base, "--", rel) + git_read.untracked(repo, rel))
        return changed

    # -- what changed

    def changes(self, since: Optional[str]) -> Changes:
        """The source files that differ from the base, uncommitted and untracked ones included."""
        repo, shared = self.source, self._toplevel(self.root) == self._toplevel(self.source)
        last = (git_read.try_text(self.root, "log", "-1", "--format=%H %cI", "--", "docs") or "").split()
        if since:
            base, why = git_read.commit(repo, since), "the commit given"
        elif not last:
            base, why = "", "no commit has touched docs/"
        elif shared:
            base, why = last[0], "the last commit that touched docs/"
        else:
            base = git_read.text(repo, "rev-list", "-1", f"--before={last[1]}", "HEAD").strip()
            why = f"{'the last' if base else 'no'} commit of {self.shown(repo)}/ before {last[0][:12]}, which touched docs/ last"
        if base:
            about = f"base: {base[:12]} ({git_read.text(repo, 'log', '-1', '--format=%cs', base).strip()}), {why}"
        else:
            base = git_read.run(repo, "hash-object", "-t", "tree", "--stdin", data=b"").decode().strip()  # the empty tree
            about = f"base: none, {why}: every file is new"
        before = set(git_read.paths(repo, "ls-tree", "-r", "--name-only", base))
        untracked = git_read.untracked(repo)
        listed = set(git_read.changed_paths(repo, base) + untracked)
        sources = {path for path in listed if self._is_source(path, base)}
        files = {os.path.join(repo, path): "new" if path not in before else
                 "changed" if os.path.lexists(os.path.join(repo, path)) else "deleted" for path in sources}
        return Changes(about, files, {os.path.join(repo, path) for path in listed - sources})

    def _toplevel(self, folder: str) -> str:
        return (git_read.try_text(folder, "rev-parse", "--show-toplevel") or folder).strip()

    def uncommitted(self) -> Set[str]:
        """The files with unfinished work of the user, absolute."""
        return {os.path.join(repo, path) for repo in {self.root, self.source} if git_read.try_text(repo, "rev-parse", "--verify", "HEAD")
                for path in git_read.changed_paths(repo, "HEAD") + git_read.untracked(repo)}

    def _is_source(self, path: str, base: str = "") -> bool:
        """Whether a file of the source tree (relative to its root) is one somebody writes; a deleted one is read in `base`."""
        parts = path.split("/")
        if parts[0] in NOT_SOURCE or parts[:2] == ["scripts", "forge"] or BUILT & set(parts[:-1]) or path.endswith(".md") or _LOCK_RE.search(parts[-1]):
            return False
        full = os.path.join(self.source, path)
        if os.path.lexists(full):
            return git_read.file_lines(full) is not None
        return b"\0" not in git_read.run(self.source, "show", f"{base}:./{path}")[:8000]

    def files_of(self, paths: List[str]) -> List[str]:
        """The source files at these paths, absolute."""
        found = []
        for path in paths:
            full = self.locate(path)
            if not full:
                raise DocsError(f"no such file or directory: {path}")
            repo = self.repository(full)
            found += [os.path.join(repo, rel) for rel in git_read.paths(repo, "ls-files", "-c", "-o", "--exclude-standard", "--", os.path.relpath(full, repo))
                      if os.path.lexists(os.path.join(repo, rel)) and (repo != self.source or self._is_source(rel))]
        return found

    # -- documents of areas and their rules

    def is_area(self, doc: Doc) -> bool:
        kind = self.kind(doc.path)
        return len(doc.fields) > (0 if kind else 1) and bool(doc.sources) and kind not in ("overview", "architecture")

    def areas(self) -> List[Doc]:
        """The documents of areas, by path; one that cannot be read goes to `unread`. Runs no git: the rules delivery
        calls it in a hook."""
        return [doc for doc in self._readable() if self.is_area(doc)]

    def _readable(self) -> List[Doc]:
        found, self.unread = [], []
        for path in self._pages():
            try:
                found.append(self.read(path))
            except DocsError:
                self.unread.append(path)
        return found

    def has_areas(self) -> bool:
        """Whether a document of an area is there, asked when the project's configuration cannot be read."""
        return any(len(doc.fields) > 1 and doc.sources and doc.path not in (LAYOUT["overview"], LAYOUT["architecture"])
                   for doc in self._readable())

    def touches(self, doc: Doc, path: str) -> bool:
        """Whether work on this path is work on the document's sources: a file must be one of them or lie in one; a folder
        or a pattern (`src/**/*.ts`), as a plan may name them, may also hold one."""
        fixed = re.split(r"[*?{]", path)[0]
        full = self.absolute(path if fixed == path else os.path.dirname(fixed) or ".")
        sources = [self.absolute(source) for source in doc.sources]
        if inside(full, sources):
            return True
        if fixed == path:
            return os.path.isdir(full) and overlap(full, sources)
        ending = path[len(os.path.dirname(fixed)):].lstrip("/").replace("**/", "*")
        return any(source.startswith(full + os.sep) and (os.path.isdir(source) or fnmatch.fnmatch(source[len(full) + 1:], ending))
                   for source in sources)

    def beside(self, full: str) -> List[str]:
        """The documents of areas with a source file in the directory of this one."""
        return [doc.path for doc in self.documents() if self.is_area(doc) and any(
            os.path.isfile(source) and os.path.dirname(source) == os.path.dirname(full) for source in map(self.absolute, doc.sources))]

    def rule_notes(self, doc: Doc) -> List[str]:
        """A line for each file that decides a rule and is in no source of the document, and for each thing that decides
        a rule and that Not here calls not read."""
        if not self.is_area(doc):
            return []
        lines = {s.title: range(s.first, s.first + len(s.body)) for s in spec_refs.split_sections(doc.text)}
        sources = [self.absolute(source) for source in doc.sources]
        found: Dict[str, str] = {}
        named: Dict[str, int] = {}
        for number, line in self._prose(doc):
            if number in lines.get("Not here", ()) and _NOT_READ_RE.match(line):
                for name in spans(line):
                    if name in named:
                        found.setdefault(name, f"{doc.path}:{number}: rule not read: {name} is not read, but the rule in line "
                                               f"{named[name]} names it; read it and say there what it decides")
            if number not in lines.get("Rules", ()):
                continue
            for content, is_place in deciding(line):
                if not content.endswith("/"):
                    named.setdefault(content, number)
                cited = _PATH_RE.match(content)
                path = cited.group("path") if cited else ""
                if not is_place or not path or path.endswith(".md"):
                    continue
                full = self.locate(path)
                files = {full} if full else self._by_name.get(path, set())  # a name without its folder: any file called so
                files = [file for file in files if os.path.isfile(file)]
                if files and not any(inside(file, sources) for file in files):
                    found.setdefault(path, f"{doc.path}:{number}: no source: {path} decides a rule; add it to **Sources**")
        return list(found.values())

    # -- confirmed rules

    def rules_in(self, doc: Doc) -> List[Rule]:
        """The rules of a document of an area, one per list item."""
        lines = {s.title: range(s.first, s.first + len(s.body)) for s in spec_refs.split_sections(doc.text)}.get("Rules", ())
        items = [(number, line, _ITEM_RE.match(line)) for number, line in self._prose(doc) if number in lines]
        return [Rule(doc.path, number, bool(item.group("mark")), rule_words(line), plain(item.group("text")), bare(item.group("text"))) for number, line, item in items if item]

    @functools.cached_property
    def rules(self) -> List[Rule]:
        """Those of every document of an area."""
        return [rule for doc in self.areas() for rule in self.rules_in(doc)]

    @functools.cached_property
    def constitution(self) -> List[str]:
        """Its lines as compared, without tags."""
        full = os.path.join(self.root, CONSTITUTION)
        return [bare(line) for line in (spec_refs.read_lines(full) or [])]

    def in_constitution(self, words: str) -> int:
        """The first line there that has these words, 0 when none has."""
        return next((number for number, line in enumerate(self.constitution, 1) if holds(line, words)), 0)

    def confirmed_at(self, base: str) -> Dict[str, str]:
        """The confirmed rules of that commit: the words, each with its document."""
        found = git_read.try_text(self.root, "grep", "-l", "-F", CONFIRMED, base, "--", "docs") or ""
        docs = [parse(path, git_read.text(self.root, "show", f"{base}:./{path}")) for path in (line.split(":", 1)[1] for line in found.splitlines())]
        return {rule.words: rule.path for doc in docs if self.is_area(doc) for rule in self.rules_in(doc) if rule.marked}

    def _mark_problems(self, doc: Doc) -> List[Tuple[int, str]]:
        marked = {rule.number for rule in self.rules_in(doc) if rule.marked} if self.is_area(doc) else set()
        return [(number, f"the mark stands only as `- {CONFIRMED} <the rule>` in the Rules of an area's document")
                for number, line in self._prose(doc) if CONFIRMED in line.lower()
                and len(_MARK_RE.findall(re.sub(r"`[^`]*`", "", line))) > (number in marked)]

    def doubles(self, doc: Doc) -> List[str]:
        """A line for each confirmed rule that agents get from another place too."""
        found = []
        for rule in self.rules_in(doc) if self.is_area(doc) else ():
            if rule.marked and len(rule.words.split()) >= MIN_WORDS:
                line = self.in_constitution(rule.words)
                places = [f"{CONSTITUTION}:{line}"] if line else []
                places += [f"{other.path}:{other.number}" for other in self.rules if other.words == rule.words and (other.path, other.number) != (doc.path, rule.number)]
                if places:
                    found.append(f"{doc.path}:{rule.number}: rule twice: also in {', '.join(places)}")
        return found

    # -- what a document covers

    def covers(self, doc: Doc, full: str, relation: Callable[[str, Iterable[str]], bool] = overlap) -> bool:
        """Whether the document is about this path; `relation` is the one the path must have to its sources."""
        if not doc.free_form:
            return relation(full, [self.absolute(p) for p in doc.sources])
        kind = self.kind(doc.path)
        if self.names(doc, full) or kind is None:
            return self.names(doc, full) or relation(full, self.mirrored(doc.path))
        stem = os.path.splitext(os.path.basename(doc.path))[0]
        return kind not in ("overview", "architecture") and stem in self.shown(full).split("/")

    @staticmethod
    def names(doc: Doc, full: str) -> bool:
        name = os.path.basename(full)
        return "." in name and re.search(r"(?<![\w.-])%s(?![\w-])" % re.escape(name), doc.text) is not None

    # -- problems

    def problems(self, doc: Doc) -> List[str]:
        if doc.free_form:
            return []
        found: List[Tuple[int, str]] = []
        for field in FIELDS[:3]:
            value = doc.fields.get(field, "")
            if not value or value.startswith("["):
                found.append((0, f"header field **{field}** is missing or not filled in"))
        if doc.fields.get("Sources") and not doc.sources:
            found.append((0, "**Sources** names no path in backticks"))
        for path in doc.sources:
            full = self.locate(path)
            if not full:
                found.append((0, f"source not found: {path}"))
            elif full in (self.root, self.source):
                found.append((0, f"source is the whole source root: {path}; name the files that can make this wrong"))
        found += self._section_problems(doc)
        found += self._claim_problems(doc)
        found += self._mark_problems(doc)
        return [f"{doc.path}{':%d' % line if line else ''}: {text}" for line, text in found]

    def unwritten(self, doc: Doc) -> List[str]:
        """The links to documents that are not there (yet)."""
        return [] if doc.free_form else [f"{doc.path}:{number}: link to a missing file: {target}"
                                         for number, target in self._dead_links(doc) if self._is_document(doc, target)]

    def _is_document(self, doc: Doc, target: str) -> bool:
        path = os.path.normpath(os.path.join(os.path.dirname(doc.path), target))
        return path.startswith("docs" + os.sep) and path.endswith(".md")

    def _dead_links(self, doc: Doc) -> Iterable[Tuple[int, str]]:
        for number, line in self._prose(doc):
            for target in _LINK_RE.findall(line):
                full = os.path.join(self.root, os.path.dirname(doc.path), target)
                if not re.match(r"[a-z][a-z0-9+.-]*:|/", target) and not os.path.exists(full):
                    yield number, target

    @staticmethod
    def _prose(doc: Doc) -> Iterable[Tuple[int, str]]:
        """The lines that make claims, by number: not a code block, nor the two header fields checked on their own."""
        fence = None
        for number, line in enumerate(doc.text.split("\n"), 1):
            line = line.rstrip("\r")
            before, fence = fence, spec_refs.fence_update(fence, line)
            field = _FIELD_RE.match(line)
            if before is None and fence is None and not (field and field.group(1) in ("Sources", "Checked")):
                yield number, line

    def _section_problems(self, doc: Doc) -> List[Tuple[int, str]]:
        sections = [s for s in spec_refs.split_sections(doc.text) if s.title]
        titles = [s.title for s in sections]
        found = [(0, f"section missing: {title}") for title in SECTIONS if title not in titles]
        if not found and titles[:len(SECTIONS)] != list(SECTIONS):
            found.append((0, "sections repeated or out of order; the order is: " + ", ".join(SECTIONS)))
        for section in sections:
            if section.title in SECTIONS and not any(line.strip() for line in section.body):
                found.append((section.line, f"section {section.title} is empty; write `{EMPTY_SECTION}`"))
        return found

    def _claim_problems(self, doc: Doc) -> List[Tuple[int, str]]:
        found: List[Tuple[int, str]] = [(number, f"link to a missing file: {target}")
                                        for number, target in self._dead_links(doc) if not self._is_document(doc, target)]
        for number, line in self._prose(doc):
            code = spec_refs.code_spans(line)
            for i, (_, end, content) in enumerate(code):
                follows = code[i + 1] if i + 1 < len(code) else None
                if follows and line[end:follows[0]] == " (" and line[follows[1]:follows[1] + 1] == ")":
                    found += [(number, p) for p in self._symbol(content.strip(), follows[2].strip())]
                found += [(number, p) for p in self._path(content.strip())]
            for name in _PLANNED_RE.findall(line):
                if any(os.path.isfile(os.path.join(self.root, base, name)) for base in ("", os.path.dirname(doc.path))):
                    found.append((number, f"called planned, but it exists; link to it: {name}"))
        return sorted(found)

    def _path(self, text: str) -> List[str]:
        cited = _PATH_RE.match(text)
        path = cited.group("path") if cited else ""
        if "/" not in path or path.startswith(("/", "@")) or not (path.endswith("/") or _EXT_RE.search(path)):
            return []
        full = self.locate(path)
        if not full:
            return [] if self.ignored(path) else [f"path not found: {path}"]
        if cited and cited.group("start") and os.path.isfile(full):
            lines = spec_refs.read_lines(full) or []
            end = cited.group("end")
            if spec_refs.check_lines(len(lines), int(cited.group("start")), int(end) if end else None):
                return [f"no such line: {text} ({len(lines)} lines)"]
        return []

    def _symbol(self, symbol: str, place: str) -> List[str]:
        name, cited = _SYMBOL_RE.match(symbol), _PATH_RE.match(place)
        full = self.locate(cited.group("path")) if name and cited and cited.group("path") else None
        if not full or not os.path.isfile(full):
            return []
        text = "\n".join(spec_refs.read_lines(full) or [])
        if re.search(r"(?<![\w$])%s(?![\w$])" % re.escape(name.group(1)), text):
            return []
        return [f"symbol {name.group(1)} is not in {cited.group('path')}"]


# ---------------------------------------------------------------------------
# Verbs
# ---------------------------------------------------------------------------

def summary(doc: Doc) -> str:
    """The title and the first line of prose of a free-form document."""
    lines = [line.strip() for line in doc.text.splitlines()]
    title = next((line.lstrip("# ") for line in lines if line.startswith("# ")), "(no title)")
    prose = next((line for line in lines if re.match(r"[A-Za-z*_`]", line)), "")
    text = f"{title}: {prose}" if prose else title
    return text if len(text) <= MAX_SUMMARY else text[:MAX_SUMMARY - 1] + "…"


def form(doc: Doc) -> str:
    """How a free-form document is printed: who most likely wrote it decides whether converting it is advised."""
    if "TODO: populate" in doc.text and len(doc.text.splitlines()) <= STUB_LINES:
        return "stub, not written yet"
    headings = set(re.findall(r"^## (.+?)\s*$", doc.text, re.M))
    return "free form, by an older Forge" if len(headings & OLD_FORGE_HEADINGS) >= 2 else "free form"


def index(project: Project, wanted: List[str]) -> int:
    documents = project.documents()
    targets = {path: project.absolute(path) for path in wanted}
    for doc in documents:
        if targets and not any(project.covers(doc, full) for full in targets.values()):
            continue
        if doc.free_form:
            print(f"{doc.path} | {summary(doc)} | {form(doc)}")
            continue
        parts = [doc.path, doc.fields.get("Covers", ""), "sources: " + ", ".join(doc.sources),
                 "entry points: " + doc.fields.get("Entry points", "").replace("`", "")]
        print(" | ".join(parts + (["stale"] if project.stale(doc) else [])))
    for path, full in targets.items():
        if not any(project.covers(doc, full) for doc in documents):
            beside = project.beside(full)
            print(f"no document: {path}" + (f" | beside sources of: {', '.join(beside)}" if beside else ""))
    others = project.others()
    for doc in others if targets else []:
        if any(project.names(doc, full) for full in targets.values()):
            print(f"{doc.path} | {summary(doc)} | the project's own")
    if others and not targets:
        print(f"and {len(others)} of the project's own documents elsewhere under docs/, not listed: search their text")
    if not documents and not others:
        print("project-docs: no documents under docs/")
    return 0


def changed(project: Project, names: List[str], since: Optional[str], paths: List[str]) -> int:
    documents = {doc.path: doc for doc in project.documents()}
    chosen = [os.path.relpath(os.path.join(project.root, name), project.root).replace(os.sep, "/") for name in names]
    for name in chosen:
        if name not in documents:
            raise DocsError(f"no document of an area, nor the overview or the architecture: {name}")
    what = "changed source files"
    if paths:
        files = dict.fromkeys(project.files_of(paths), "")
        about, what, left_out = f"files of: {', '.join(paths)}", "source files", set()
    else:
        about, files, left_out = project.changes(since)
    unfinished = project.uncommitted()
    general = {path for path in documents if project.kind(path) in ("overview", "architecture")}
    covering = {full: [path for path, doc in documents.items() if project.covers(doc, full)] for full in files}

    def line(full: str) -> str:
        said = files.get(full, "changed" if os.path.lexists(full) else "deleted")
        return f"- {project.shown(full)}" + "".join(
            f"{': ' if i == 0 else ', '}{word}" for i, word in enumerate(filter(None, (said, "uncommitted, do not edit" if full in unfinished else ""))))

    groups: Dict[str, Tuple[str, List[str]]] = {}
    for path, doc in documents.items():
        state = form(doc) if doc.free_form else "stale" if project.stale(doc) else "current"
        ours = [full for full in files if path in covering[full]]
        if not since and not paths and not doc.free_form:  # its own check says what it has been compared with
            theirs = (project.changed_since_check(doc) or {}) if state == "stale" else {}
            ours = [full for full, is_source in theirs.items() if is_source]
            others = sorted(set(theirs) - set(ours))
            left_out.update(others)
            if theirs and not ours:
                state = f"stale, changed are only files that need no answer: {', '.join(map(project.shown, others))}"
            elif state == "stale" and not ours:
                state, ours = "stale, changed files unknown: compare it with every source", project.source_files(doc)
        if ours or path in chosen or state.startswith("stale, "):
            groups[path] = state, sorted(ours)
    uncovered = sorted(full for full in files if not set(covering[full]) - general)
    count = len({*uncovered, *(full for _, ours in groups.values() for full in ours)})
    print(f"{about}\n{count} {what}" + (f", {len(left_out)} left out: locks, built, binary, Markdown or Forge's own" if left_out else ""))
    if uncovered or groups:
        print(LIST_HEAD)
    for path, (state, ours) in groups.items():
        if not chosen or path in chosen:
            print("\n".join(["", f"### {path} ({state})", *(map(line, ours) if ours else ["none"])]))
    print("\n### In no document")
    tests = [full for full in uncovered if comment_lint.TEST_PATH.search(project.shown(full))]
    uncovered = [full for full in uncovered if full not in tests]
    for full in uncovered:
        beside = project.beside(full)
        print(line(full) + (f" | beside sources of: {', '.join(beside)}" if beside else ""))
    if not uncovered:
        print("none")
    if tests:
        print(f"and {len(tests)} test files, not listed: they need no answer")
    others = [path for path in groups if chosen and path not in chosen]
    if others:
        print("\n### Documents out of this run")
        print("\n".join(f"- {path} ({groups[path][0].split(',')[0]}): {len(groups[path][1])} files" for path in others))
    return 0


def named(text: str, files: List[str]) -> List[str]:
    """The paths of a `file:` line. One that is on the list may hold `, ` itself: the longest that is there wins."""
    parts, found = text.split(", "), []
    while parts:
        size = next((n for n in range(len(parts), 1, -1) if ", ".join(parts[:n]).strip(" `") in files), 1)
        found.append(", ".join(parts[:size]).strip(" `"))
        parts = parts[size:]
    return found


def answered(project: Project, source: str, reports: List[str]) -> int:
    texts = [project.read(name).text for name in (source, *reports)]
    files, documents = listed(texts[0])
    answers: Dict[str, List[str]] = {}
    for line in "\n".join(texts[1:]).splitlines():
        found = _ANSWER_RE.match(line)
        for name in named(found.group(1), files) if found else ():
            meant = [name] if name in files else [file for file in files if file.endswith("/" + name)]
            if len(meant) == 1:  # a shortened path counts when only one file of the list ends so
                answers.setdefault(meant[0], []).append(found.group(2).strip())
    back: List[str] = []
    rules: Dict[str, List[str]] = {}  # one line per rule, however many files it comes from
    for path in files:
        given = [answer for answer in answers.get(path, ()) if not answer.startswith("not read")] or answers.get(path, ["no answer"])
        for answer in given:
            belongs = _BELONGS_RE.match(answer)
            if belongs and belongs.group(2) and belongs.group(1) not in documents:
                rules.setdefault(f"- {belongs.group(2)} (belongs to {belongs.group(1)})", []).append(path)
            elif belongs and belongs.group(2):
                if any(re.match(re.escape(belongs.group(1)) + r":\d", other.lstrip("`")) for other in given):
                    continue  # the writer of that document has answered
                back.append(f"- {path}: belongs to {belongs.group(1)}, a document of this run: {belongs.group(2)}")
            elif belongs:
                back.append(f"- {path}: the rule is missing: {answer}")
            elif _CITED_RE.match(answer.lstrip("`")):
                back += [f"- {path}: {problem}" for problem in wrong_places(project, path, answer)]
            elif answer.startswith(("no answer", "not read")):
                back.append(f"- {path}: {answer}")
            elif not re.match(r"nothing\b", answer):
                back.append(f"- {path}: unclear answer: {answer}")
    for_user = [f"{rule}: {', '.join(paths)}" for rule, paths in rules.items()]
    for title, lines in (("Back to the writer:", back), ("For the user:", for_user)):
        if lines:
            print("\n".join([title, *lines]))
    print(f"project-docs: {len(files)} files, {len(back)} to go back, {len(for_user)} for the user; whether an answer is true is not checked")
    return 1 if back else 0


def wrong_places(project: Project, path: str, answer: str) -> List[str]:
    """What is wrong with the lines of documents an answer names for this file."""
    found = []
    for name, numbers in _CITED_RE.findall(answer.replace("`", "")):
        if not os.path.isfile(os.path.join(project.root, name)):
            found.append(f"{name} does not exist")
            continue
        doc = project.read(name)
        lines = doc.text.split("\n")
        for number in map(int, re.findall(r"\d+", numbers)):
            if not (0 < number <= len(lines) and lines[number - 1].strip()):
                found.append(f"{name}:{number} is no line with text")
        full = project.locate(path)
        if full and project.is_area(doc) and not project.covers(doc, full, inside):
            found.append(f"in no Sources of {name}")
    return found


def rules(project: Project, name: str, base: str) -> int:
    entries: List[Entry] = []
    if name:
        folder = os.path.join(project.root, name)
        path = next((one for one in (f"{name}/spec.md", f"{name}/light-plan.md") if os.path.isfile(os.path.join(project.root, one))), name) \
            if os.path.isdir(folder) else name
        section = agreed_text(project.read(path).text)
        if section is None and not base:
            print(f"{path}: no section Business Rules; write it, `none` when the work adds, changes and ends no rule")
            return 1
        entries, wrong = agreed(section or "none")
        if wrong:
            print("\n".join(f"- {line}" for line in wrong))
            return 1
    if base:
        return built(project, entries, git_read.commit(project.root, base))
    if not entries:
        print("project-docs: no business rule is added, changed or ended")
        return 0
    problems = 0
    for entry in entries:
        said, wrong_place = standing(project, entry)
        problems += wrong_place
        print("\n".join([f"- {entry.kind}, {entry.path}: {said}", *(f"  {label}: {words}" for label, words in (("today", entry.today), ("new", entry.new)) if words)]))
    return 1 if problems else 0


def standing(project: Project, entry: Entry) -> Tuple[str, bool]:
    """(what to say about the place of an entry before the user is asked, whether it is a problem)."""
    if entry.path == CONSTITUTION:
        if entry.today and not project.in_constitution(plain(entry.today)):
            return "no rule there has these words", True
        return "confirmed before, so it needs a question of its own" if entry.today else "a new rule there needs a question of its own", False
    path = os.path.normpath(entry.path)
    if not path.startswith("docs" + os.sep):
        return "no document under docs/, nor constitution.md", True
    if project.kind(entry.path) in ("overview", "architecture"):
        return "gives no rules of an area to the agents; name the document of the area", True
    if not os.path.isfile(os.path.join(project.root, path)):
        return ("no such document, so no rule there", True) if entry.today else ("a new document", False)
    if not project.is_area(project.read(entry.path)):
        return "in free form, so its rules reach no agent; convert it first (`/frg:refresh-docs --convert`), or name constitution.md", True
    there = [rule for rule in project.rules if rule.path == entry.path]
    if entry.today:
        rule = next((rule for rule in there if plain(entry.today) in (rule.words, rule.line)), None)
        if not rule:
            return "no rule there has these words; copy the line as it stands", True
        return ("confirmed before, so it needs a question of its own" if rule.marked else "read from the code, not confirmed"), False
    return "a new rule", False


def built(project: Project, entries: List[Entry], base: str) -> int:
    """The close: do the documents hold the approved words, and is every other confirmed rule as it was?"""
    lines, approved, ended = [], set(), set()
    for entry in entries:
        new, today = plain(entry.new), plain(entry.today)
        approved.add(new)
        ended.add(today)
        if entry.path == CONSTITUTION:
            if new and not project.in_constitution(new):
                lines.append(f"{entry.path}: {entry.kind}: not there: {entry.new}")
            if today and not holds(new, today) and project.in_constitution(today):
                lines.append(f"{entry.path}: {entry.kind}: the old rule still stands in line {project.in_constitution(today)}")
            continue
        there = [rule for rule in project.rules if rule.path == entry.path]
        same = [rule for rule in there if new and new in (rule.words, rule.line)]
        if new and not same:
            lines.append(f"{entry.path}: {entry.kind}: not in the document: {entry.new}")
        elif new and not any(rule.marked for rule in same):
            lines.append(f"{entry.path}: {entry.kind}: in line {same[0].number} without the mark {CONFIRMED}: {entry.new}")
        lines += [f"{entry.path}: {entry.kind}: the old rule still stands in line {rule.number}: {entry.today}"
                  for rule in there if today and today != new and today in (rule.words, rule.line)]
    before, now = project.confirmed_at(base), {rule.words for rule in project.rules if rule.marked}
    ended |= {rule_words(entry.today) for entry in entries}
    lines += [f"{path}: confirmed before, now gone or in other words: {words}" for words, path in before.items() if words not in now | ended]
    old = sentences(git_read.try_text(project.root, "show", f"{base}:./{CONSTITUTION}") or "")[0]
    lines += [f"{rule.path}:{rule.number}: marked, but nobody approved these words: {rule.words}" for rule in project.rules
              if rule.marked and not {rule.words, rule.line} & (approved | set(before)) and not was_there(rule, old)]
    if lines:
        print("\n".join(f"- {line}" for line in lines))
    print(f"project-docs: {len(entries)} agreed, {len(now)} confirmed rules in the documents, {len(lines)} to repair")
    return 1 if lines else 0


def was_there(rule: Rule, old: List[Sentence]) -> bool:
    """Whether a rule is made of sentences of the constitution of that time, and of nothing else."""
    rest = rule.words
    for sentence in sorted(old, key=lambda one: -len(one.words)):
        rest = re.sub(r"(?<!\w)%s(?!\w)" % re.escape(sentence.words), " ", rest)
    return not re.search(r"\w", rest)


def same_place(project: Project, base: str) -> List[str]:
    """The unmarked rules that the code of a new confirmed one decides too: only a reader sees whether they say the same."""
    before, found = project.confirmed_at(base), []
    for path in dict.fromkeys(rule.path for rule in project.rules if rule.marked and rule.words not in before):
        lines, new = project.read(path).text.split("\n"), {}  # type: List[str], Dict[str, int]
        own = [rule for rule in project.rules if rule.path == path]
        for rule in own:
            if rule.marked and rule.words not in before:
                new.update((name, rule.number) for name, place in deciding(lines[rule.number - 1]) if not place)
        for rule in own:
            match = next((new[name] for name, place in deciding(lines[rule.number - 1]) if not place and name in new), None)
            if match and not rule.marked:
                found.append(f"decided in the same place as the confirmed {path}:{match}, does it say the same? {path}:{rule.number}")
    return found


def moved(project: Project, base: str) -> int:
    before = git_read.try_text(project.root, "show", f"{git_read.commit(project.root, base)}:./{CONSTITUTION}")
    if before is None:
        raise DocsError(f"{CONSTITUTION} is not in {base}")
    old, tags = sentences(before)
    now, now_tags = sentences(project.read(CONSTITUTION).text)
    there, was = collections.Counter(one.words for one in now), collections.Counter(one.words for one in old)
    kept = {one for one in old if one.words in there or project.in_constitution(one.words)}
    left_tags = [tag for tag in dict.fromkeys(tags) if tags.count(tag) > now_tags.count(tag)]
    pages = {path: [bare(line) for line in project.read(path).text.split("\n")] for path in project._pages()}
    problems, notes, counts = [], [], {}  # type: List[str], List[str], Dict[str, int]
    for one in dict.fromkeys(old):
        hits = [rule for rule in project.rules if holds(rule.line, one.words) or holds(rule.bare, one.words)]
        long = len(one.words.split()) >= MIN_WORDS
        if one in kept:
            hits = [rule for rule in hits if rule.marked]
            if long and len(hits) > max(0, was[one.words] - max(1, there[one.words])):  # it may have stood there more than once
                problems.append(f"twice: {one.words}: {CONSTITUTION}, " + ", ".join(f"{rule.path}:{rule.number}" for rule in hits))
            continue
        for rule in hits if long else ():
            if rule.marked and one.unconfirmed:
                problems.append(f"marked, but it was `from code, not confirmed`: {rule.path}:{rule.number}")
            elif not rule.marked and not one.unconfirmed:
                problems.append(f"without the mark: {rule.path}:{rule.number}: {one.words}")
        if hits:
            if len(hits) > 1 and long:
                problems.append(f"twice: {one.words}: " + ", ".join(f"{rule.path}:{rule.number}" for rule in hits))
            counts[hits[0].path] = counts.get(hits[0].path, 0) + 1
            continue
        elsewhere = [f"{path}:{number}" for path, lines in pages.items() for number, line in enumerate(lines, 1) if holds(line, one.words)]
        if elsewhere:
            notes.append(f"outside Rules: {one.words}: {', '.join(elsewhere[:3])}")
        else:
            problems.append(f"in no document: {one.words} ({CONSTITUTION}:{one.number} before)")
    if len(kept) == len(set(old)) and not problems:
        print(f"project-docs: no sentence left {CONSTITUTION}")
        return 0
    for line in problems + notes + same_place(project, base) + [f"left behind, a tag: {tag}" for tag in left_tags]:
        print(f"- {line}")
    print(f"project-docs: {len(set(old)) - len(kept)} sentences left {CONSTITUTION}; "
          + "".join(f"{path}: {count}, " for path, count in counts.items()) + f"{len(notes)} outside Rules, {len(problems)} to repair")
    return 1 if problems else 0


def removed(project: Project) -> int:
    documents = project.removed()
    for doc, parent in documents:
        print(f"{doc.path} | {summary(doc)} | {len(doc.text.splitlines())} lines | git show {shlex.quote(f'{parent}:./{doc.path}')}")
    if not documents:
        print("project-docs: no document was removed within the last year")
    return 0


def check(project: Project, names: List[str]) -> int:
    documents = [project.read(name) for name in names] if names else project.documents()
    problems = stale = free = 0
    for doc in documents:
        if doc.free_form:
            free += 1
            print(f"{doc.path}: {form(doc)}")
            continue
        for line in project.problems(doc) + project.unwritten(doc):
            problems += 1
            print(line)
        for line in project.rule_notes(doc) + project.doubles(doc):
            print(line)
        if project.stale(doc):
            stale += 1
            changed = project.changed_files(doc)
            print(f"{doc.path}: stale: " + (", ".join(changed) if changed else "changed files unknown, check it whole"))
    print(f"project-docs: {len(documents)} documents, {problems} problems, {stale} stale, {free} free form")
    if problems:
        print(f"The structure is defined in {STRUCTURE}")
    return 1 if problems else 0


def stamp(project: Project, names: List[str]) -> int:
    for name in names:
        if not inside(os.path.normpath(os.path.join(project.root, name)), [os.path.join(project.root, "docs")]):
            raise DocsError(f"not under docs/ of this project: {name}")
    code = 0
    for name in names:
        doc = project.read(name)
        problems = [f"{doc.path}: free form, not stamped"] if doc.free_form else project.problems(doc) + project.rule_notes(doc)
        if problems:
            code = 1
            print("\n".join(problems))
            continue
        for line in project.unwritten(doc):
            print(line)
        if not project.stale(doc):
            print(f"{doc.path}: unchanged")
            continue
        line = f"**Checked**: {datetime.date.today().isoformat()}, sources {project.stamp(doc)}"
        if "Checked" in doc.fields:
            text = re.sub(r"(?m)^\*\*Checked\*\*:[^\r\n]*", line, doc.text, count=1)
        else:
            text = re.sub(r"(?m)^(\*\*Entry points\*\*:[^\r\n]*)(\r?\n)", rf"\g<1>\g<2>{line}\g<2>", doc.text, count=1)
        with open(os.path.join(project.root, doc.path), "w", encoding="utf-8", errors="surrogateescape",
                  newline="") as handle:
            handle.write(text)
        print(f"{doc.path}: checked")
    if code:
        print(f"The structure is defined in {STRUCTURE}")
    return code


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("verb", choices=("index", "changed", "answered", "place", "places", "removed", "rules", "moved", "check", "stamp"))
    parser.add_argument("docs", nargs="*", help="documents (check, stamp, changed), a list and its reports (answered), or the sources of one area (place)")
    parser.add_argument("--for", dest="paths", nargs="+", default=[], metavar="PATH",
                        help="index: only what covers these; changed: these instead of what changed")
    parser.add_argument("--since", metavar="COMMIT", help="changed: compare with this commit")
    parser.add_argument("--base", metavar="COMMIT", help="rules, moved: compare with this commit")
    parser.add_argument("--root", default=quality_profile.REPO, help="project root (default: this script's project)")
    args = parser.parse_args(argv)
    if args.verb == "answered" and len(args.docs) < 2:
        parser.error("answered needs the saved list and a report")
    if args.verb in ("stamp", "place") and not args.docs:
        parser.error("stamp needs a document, place a source path")
    if args.verb in ("index", "places", "removed") and args.docs:
        parser.error("index takes paths with --for, places and removed take none")
    if args.paths and args.verb not in ("index", "changed"):
        parser.error("--for goes with index and changed")
    if args.since and (args.verb != "changed" or args.paths):
        parser.error("--since goes with changed, without --for")
    if args.base and args.verb not in ("rules", "moved") or args.verb == "moved" and args.docs:
        parser.error("--base goes with rules and moved; moved takes no document")
    if args.verb == "rules" and (len(args.docs) > 1 or not args.docs and not args.base):
        parser.error("rules takes specs/<directory> or a file, --base <commit>, or both")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")  # a document may hold bytes that are no text
    try:
        project = Project(args.root)
        if args.verb == "places":
            places = {**LAYOUT, "features": BY_SOURCE, **project.own_layout()}
            print("\n".join(f"{kind}: {place}" for kind, place in places.items()))
            return 0
        if args.verb == "changed":
            return changed(project, args.docs, args.since, args.paths)
        if args.verb == "answered":
            return answered(project, args.docs[0], args.docs[1:])
        if args.verb == "rules":
            return rules(project, args.docs[0].rstrip("/") if args.docs else "", args.base or "")
        if args.verb == "moved":
            return moved(project, args.base or "HEAD")
        if args.verb == "removed":
            return removed(project)
        if args.verb == "place":
            print("\n".join(project.placed(args.docs)))
            return 0
        if args.verb == "index":
            return index(project, args.paths)
        return check(project, args.docs) if args.verb == "check" else stamp(project, args.docs)
    except (DocsError, git_read.GitError) as exc:
        print(f"project-docs: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
