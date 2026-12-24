#!/usr/bin/env python3
"""Check the code comments a change adds (TR-27 in `.claude/checklists/task-review.md`).

The comment rule: a doc comment goes on exported or public API only, when its name and types do not say everything,
in at most 2 lines (about 6 for a contract or invariant); no ids, `§`, history, dates, branches, runbooks or quoted
dependency internals in any comment. This script checks the mechanical part; the reviewer judges the rest.

Usage:
  python3 scripts/forge/comment_lint.py [--base <rev>] [--head <rev>] [--ratio <percent>] [--profile <path>]
  python3 scripts/forge/comment_lint.py stats [--base <rev>] [--head <rev>] [--profile <path>]

The base defaults to the merge base of HEAD (or `--head`) with `integrationRef` (`.claude/quality-profile.json`); without a profile
or an `integrationRef`, pass `--base`. The change is the working tree against the base (committed, uncommitted and
untracked files); with `--head` (`/frg:review-pr`, whose working tree is not the pull request) it is `<base>..<head>`,
files read at the head. Git runs in the source root (`SOURCE_ROOT` in `.claude/project-config.json`, see
quality_profile.py): in a wrapper project the base is a revision of the nested source repository; paths are relative
to the source root.

Which lines are judged: only comment blocks that hold at least one added line. C1-C3 judge only the added lines of
such a block, so an old id in an untouched line is not reported. C4 applies to a doc comment whose lines are all added;
an edited old doc comment over the limit is A6. A9 judges every line of such a block: a repair that renames one line
number and leaves the next one shows both.

Blocking (a TR-27 Critical, unless the reviewer marks the line `false positive: <reason>`):
  C1  an id in a comment: a label of `.claude/storage-rules.md` "Labels" (`AC-<n>`, `DEC-<n>`, `Q-<n>`, `RISK-<n>`,
      `CRIT-<n>`, `WARN-<n>`, `NOTE-<n>`); after `spec`/`task`: a zero-padded number or one of 1-3 digits that no digit, `.digit` or lower-case word follows
      (not `spec 3.1`, `task 3 times`); a spec tag (`spec-007`,
      `[spec-007]`, `spec-PROJ-1305`); after `plan`, `decision`, `finding` or `escape`: an upper-case id like `K14`,
      `Q11`, `D1-D5` (the cue word in any case, the id upper-case, not a technology such as `S3` or `EC2`); the project's `ISSUE_KEY_PATTERN`
      (`project-config.json`) when it starts with a literal prefix (`PROJ-[0-9]+`; a generic Jira or `#<n>` pattern is
      not used); in wrapper mode only, unlike the other checks, a `specs/` feature folder path
      (`specs/014-data-explorer/review.md`, `specs/PROJ-1305-x`), which does not resolve in the source repository
  C2  `§` in a comment, except next to the name of a standard (`RFC 7231 §6.5`, `§ 203 StGB`); a Forge document name followed by a section, anchor or line number (`spec.md 3.2`,
      `plan.md#4`, `contracts.md section 2`, `tasks/003-x.md:12`) or by `§` and any heading (`review.md § Test
      Assessment`, also bare `constitution §2.1`): the files of `.claude/storage-rules.md` "Directory Structure",
      `review.md`, `summary.md` and `constitution.md`, in lower case; a name or path inside a URL is not judged
  C3  a date next to a provenance word (verified, as of, since, checked, updated, on, until) within 3 words (not
      `@since`; a date after only `on` or `until` counts when it is neither in the future nor before 2023), or a
      branch name (`feature/`, `bugfix/`, `hotfix/` or `release/` with a ticket-like or numbered name, `spec/NNN-`,
      `spec/<KEY>-`)
  C4  a new doc comment of more than 6 description lines (tag lines such as `@param` and the lines after the first
      tag, and docstring sections such as `Args:`, do not count); in a TypeScript file, `@param {...}` with a type
  C5  process text about work still to come: `later`, `follow-up` or `subsequent` before `task`, `spec`, `PR` or
      `ticket`; `later`, `follow-up` or `future` before `work`; `in a later task|spec|PR|change|release` (TR-05); not on a line that speaks of jobs or queues, or of a
      feature removed, deprecated, supported or shipped in a later release
Advisory (the reviewer judges):
  A1  a doc comment of 3-6 description lines: it must state a contract or invariant
  A2  a file whose added lines (at least 20 non-blank) are more than --ratio percent comment lines (default 35,
      provisional)
  A3  history words in a comment (previously, was changed, review round, no longer, refactored)
  A4  a quoted dependency path in a comment (node_modules/, site-packages/, vendor/)
  A5  a plain (non-doc) comment block of more than 6 whole lines
  A6  an edited old doc comment over the C4 limit
  A7  a ticket-like key (`ABC-123`) that is not a known standard name, when no ISSUE_KEY_PATTERN applies
  A8  `§` in a product Markdown file
  A9  a line number of code (`foo.ts:120`, `foo.ts#L120`, `line 45`, `lines 10-20`): the next edit of that code makes it
      false. The text says what to do instead. Not a hit: a URL, a host with a port, a time, a version; a compiler or
      stack-trace or log line (`a.ts:12: ...`, `a.ts:12:5`, `a.ts:12] ...`, `INFO a.ts:12 ...`); a line of more than 1,000 characters; text in double quotes or in a code span that holds more than the
      reference; what follows `e.g.`, `example`, `format`, `prints`, `error at` and the like (`_SAMPLE`); `address line 2`
      and other business lines; `line 80 characters`. `line <n>` below 10 counts only beside a source file's name or
      after `see` (`line 1 of the input` is data). In a test file, only after `see`, `as in`, `mirrors` and the like
Product Markdown (wrapper mode only, where the specs live outside the source repository): every added line of a `.md`
file is judged for C1 without the project key (a product CHANGELOG or README may name tickets), C2 for a document name
with a section number, and A8; nothing else (no length checks). Its lines say they are in a product document. In a
standalone project `.md` is skipped.
SQL `COMMENT ON ... IS '...'` strings are stored documentation and are judged like comments for C1-C3 and C5 (not for
the length checks C4, A1, A5, A6).
Doc comments: `/** */` (JS, TS, Java, Kotlin, PHP, Scala, Dart, Swift, and the `<script>` part of Vue and Svelte),
`///` (C#, Rust, Swift, Dart), `//!` (Rust), a whole-line `//` block on the line directly above a Go `func`, `type`,
`var` or `const`, a Python docstring (the first statement of a module, or of a `def`/`class` body, decorators and
multi-line signatures included). A licence header (the first block of a file, starting in its first 3 lines and
mentioning copyright, license or SPDX) is not checked. An extension the table does not know is skipped and named on
the summary line.
The scan is lexical, not a parser, and reads each language by its own rules (`LANGS`, one table by extension: line and
block openers, whether blocks nest, string forms and their escapes, whether `#` needs a space or the line start before
it). The `#` of a comment must follow whitespace or the line start in YAML, Dockerfile and PowerShell (PowerShell also
`;`, `(`, `{`), and in shell whitespace or one of `; & | (`, in Perl whitespace or one of `; ( {`; elsewhere any
character. Handled: '' "" `` strings with the escapes of their language (none in a standard SQL string, a backslash
in a MySQL one, read so when the file shows a backtick identifier, `ENGINE=` or a `/*!NNNNN` comment; Rust and Swift
raw strings `r#"..."#`, C# verbatim and raw strings, Dart `r'...'`, shell `$'...'`, Go and JS template literals with
`${ }` inside them, where a quote is a string only if its closing quote is on the line), triple-quoted text blocks
(Java, Kotlin, Scala, Swift, Dart, Python, TOML), Rust lifetimes (`'a`), C++ digit separators (`1'000`), heredocs
(shell, Dockerfile, Ruby, Perl, PHP, Terraform; an indented terminator only after `<<-` or `<<~`; PHP code after the
terminator), YAML `|` and `>` block scalars (tags and anchors before them too) and apostrophes in plain scalars,
nested `/* */` comments (Rust, Kotlin, Scala, Swift, Dart), Lua `--[[ ]]`, PowerShell `<# #>`, a `/* */` comment
followed by code on its line, and the `<style>` and `<script>` parts of Vue and Svelte. A JS template still open at the
end of a file is read again without its `${ }`. Not handled: a comment marker inside a regex literal, an apostrophe in
JSX text, a string spanning lines other than the above; such a line can be miscounted. CSS takes `/* */` only.

Output: one line `<path>:<line>: <code> <text>` per finding, then `comment-lint: C<n> A<n> files=<n>` (plus
`skipped=<extensions>`). Exit 1 when there is a C line, 0 otherwise, 2 on a usage or git error.
`stats` prints the measures of a change (added lines, comment lines and share, lines in blocks of 6 or more, C1 lines,
doc blocks), split into source and test files (product Markdown is not measured); it exits 0, or 2 on a usage or
git error.
"""
from __future__ import annotations

import argparse
import datetime
import functools
import json
import os
import re
import sys
from typing import Dict, List, NamedTuple, Optional, Set, Tuple

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import git_read  # noqa: E402  (sibling module; path set above)
import quality_profile  # noqa: E402

DOC_LIMIT = 6
DOC_SHORT = 2
DEFAULT_RATIO = 35.0
RATIO_MIN_LINES = 20  # A2 needs this many added non-blank lines in the file: a small file is trivially comment-heavy

MARKUP = {"html", "htm", "xml", "svg", "vue", "svelte"}
KNOWN: Set[str] = set()  # filled once `LANGS` is built, below
DOCUMENT = {"md"}  # judged as a whole, in wrapper mode only
TS_EXT = {"ts", "tsx", "mts", "cts"}
SLASH_DOC = {"cs", "rs", "swift", "dart"}
STAR_DOC = {"js", "jsx", "mjs", "cjs", "ts", "tsx", "mts", "cts", "java", "kt", "kts", "scala", "swift", "php", "dart",
            "vue", "svelte"}
LINE_OPENERS = ("//", "///", "//!", "#", "--")

# The labels of `.claude/storage-rules.md` "Labels"
# `31-DEC-2999` (an Oracle or SQL date) is no label:
ID_ALWAYS = re.compile(r"(?<!\d-)\b(?:AC|DEC|Q|RISK|CRIT|WARN|NOTE)-\d+[a-z]?\b")
# A zero-padded number (`task 001`) or 1-3 digits that no digit, `.digit` (`spec 3.1`) or lower-case word (`task 3 times`,
# `spec 10 workers`) follows; `and`, `or` and `to` may follow:
ID_NUMBERED = re.compile(r"\b(?:spec|task)s?\s+#?(?:0\d\d\b|\d{1,3}(?!\d|\.\d|\s+(?!and\b|or\b|to\b)[a-z]))",
                         re.IGNORECASE)
# The spec tag of a test title (`[spec-007]`, `spec-PROJ-1305`); not `ecma-spec-262` or `[spec-lint]`:
SPEC_TAG = re.compile(r"(?<![\w-])spec-(?:\d{1,3}|[A-Z][A-Z0-9]+-\d+)\b")
# A Forge document of `.claude/storage-rules.md` "Directory Structure" (and `/frg:review`, `/frg:finalize`, the constitution)
# followed by a section, anchor or line number, or by `§` and any heading; bare `constitution` only before `§`:
DOC_NAME = (r"(?:(?:research-report|spec|plan|research|data-model|contracts|history|escapes|review|summary|"
            r"constitution|spec-gate|plan-gate(?:-[a-z]+)?|breakdown-gate)\.md|tasks/(?:README|\d{3}-[\w.-]*?)\.md)")
FORGE_DOC = re.compile(r"(?<![\w.-])(?:" + DOC_NAME + r"(?:\s*\(?\s*(?i:sections?|part|step|phase|item)\s+|\s+\(?|#|:)"
                       r"\d+(?:\.\d+)*\b|(?:" + DOC_NAME + r"|constitution)\s*\(?\s*§\s*\w(?:[\w.-]*\w)?)")
# A feature folder of the workspace's `specs/` (`specs/014-data-explorer/review.md`, `../specs/PROJ-1305-user-report`):
# `specs/` at a word start or after `../`, a kebab-case name with no extension. Not a product's own nested `specs/`
# (`cypress/e2e/specs/001-login.cy.ts`) or a numbered file (`specs/001-login.feature`):
SPEC_PATH = re.compile(r"(?:(?<![\w./-])|(?<=\.\./))specs/(?:\d{3}|[A-Z][A-Z0-9]+-\d+)-[a-z0-9][a-z0-9-]*"
                       r"(?=/|\.(?!\w)|[^\w.-]|$)(?:/[\w./-]*\w)?")
URL = re.compile(r"\b[a-z][a-z0-9+.-]*://[^\s)>\]'\"`]+", re.IGNORECASE)
ID_CUED = re.compile(r"\b(?:plan|decision|finding|escape)s?\s+([A-Za-z]{1,2}-?\d+)\b", re.IGNORECASE)
# The cue word may be in any case, but the id after it must be upper-case ("plan K14", not "plan b2"):
CUED_ID = re.compile(r"^[A-Z]{1,2}-?\d+$")
GENERIC_KEY = re.compile(r"\b([A-Z][A-Z0-9]{1,9})-\d{1,6}\b")
# Names of standards and technologies: not a ticket key (A7), not an id after `plan` or `finding` (`finding S3 objects`),
# and a `§` next to one of the longer names cites that standard (`RFC 7231 §6.5`, `§ 203 StGB`):
STANDARD_NAMES = frozenset("SHA UTF ISO RFC CVE ECMA ES TLS SSL HTTP IEEE ASCII UTC GMT IPV X CWE OWASP PEP JSR "
                           "BCP AES RSA MD H W3C WCAG ANSI POSIX JIS GB EN DIN IEC NIST GDPR WHATWG HIPAA StGB BGB HGB "
                           "S3 EC2 MD5 D3 H3 V8 A4 SQS SNS X11 V4 V6 MP3 MP4 H264 H265 RS256 HS256 ES256 ES5 ES6".split())
_LONG_NAMES = r"(?:" + "|".join(sorted((n for n in STANDARD_NAMES if re.fullmatch(r"[A-Za-z]{3,}", n)),
                                       key=len, reverse=True)) + r")\b"
SECTION_AFTER_STANDARD = re.compile(r"\b" + _LONG_NAMES + r"[\w./\- ]{0,24}$")  # `RFC 7231 §`, `POSIX.1 §`, `NIST SP 800-63 §`
SECTION_BEFORE_STANDARD = re.compile(r"^\s*\d+[\w.]*(?:\s+(?:Abs\.|Nr\.|Satz|S\.|\d+[\w.]*)){0,4}\s+" + _LONG_NAMES)  # `§ 203 StGB`
DATE = re.compile(r"\b20\d\d-\d\d-\d\d\b")
PROVENANCE_WORDS = frozenset(("verified", "since", "checked", "updated", "on", "until"))
BRANCH = re.compile(r"\b(?:feature|bugfix|hotfix|release)/[A-Za-z]*-?\d+|\bspec/(?:\d{3}|[A-Z][A-Z0-9]+-\d+)-")
SCHEDULER = re.compile(r"\b(?:queues?|enqueue[ds]?|enqueuing|schedul\w*|celery|dag|pipelines?|workers?|jobs?|retry|retries|"
                       r"cron|webhooks?)\b", re.IGNORECASE)
RELEASE_VERB = re.compile(r"\b(?:removed|deprecated|dropped|supported|supports|available|shipped|ships)\b", re.IGNORECASE)
LATER_RELEASE = re.compile(r"\bin\s+a\s+later\s+(?:release|change)s?\b", re.IGNORECASE)
SINCE_TAG = re.compile(r"@since\b")
DATE_FLOOR = datetime.date(2023, 1, 1)  # an earlier date after `on` or `until` is a fixture or a domain date
FORWARD = re.compile(r"\b(?:later|follow-up|subsequent)\s+(?:tasks?|specs?|PRs?|tickets?)\b|"
                     r"\b(?:later|follow-up|future)\s+work\b|\bin\s+a\s+later\s+(?:task|spec|PR|change|release)s?\b",
                     re.IGNORECASE)
SQL_COMMENT_ON = re.compile(r"\bCOMMENT\s+ON\b[^;']*?\bIS\s+(?:E?'|\$\w*\$)", re.IGNORECASE)
HISTORY = re.compile(r"\b(?:previously|was changed|review round|no longer|refactored)\b", re.IGNORECASE)
DEPENDENCY = re.compile(r"(?:node_modules|site-packages|vendor)/")
LICENCE = re.compile(r"copyright|licen[cs]e|spdx", re.IGNORECASE)
PY_SECTION = re.compile(r"^(?:Args|Arguments|Parameters|Returns|Return|Yields|Raises|Examples?|Notes?|Attributes|"
                        r"See Also|References)\s*:?\s*$")
# A9. Source extensions of a cited file (Markdown is no code):
_CODE_EXT = (r"(?i:[cm]?[jt]sx?|vue|svelte|py|rb|go|rs|java|kts?|scala|swift|dart|php|cs|c|h|cc|cpp|hpp|m|css|scss|less|sql|lua|sh|"
             r"bash|zsh|pl|r|ps1|tf|toml|ya?ml|html?|json|graphql|gql|proto)")
_RANGE = r"\d+(?:\s?[-\u2013]\s?L?\d+)?"
CODE_LINE = re.compile(r"(?<![\w./@:-])(?P<file>[\w@./()\[\]-]*[\w)\]-]\." + _CODE_EXT + r")(?::L?|#L)" + _RANGE + r"(?![\w:\]]|\.\d)")
LINE_WORD = re.compile(r"(?<![\w-])(?P<before>[A-Za-z]+\s+)?lines?\s+(?P<first>\d+)(?:\s?(?:[-\u2013,&]|to|and)\s?\d+)*(?!\d|\.\d|\w|:\d)",
                       re.IGNORECASE)
CODE_FILE = re.compile(r"[\w)\]-]\." + _CODE_EXT + r"\b")
# `cache.example.pl:6379` is a host: a dotted name with no path whose last part is also a country domain
_HOST = re.compile(r"^[\w-]+(?:\.[\w-]+)+\.(?:pl|rs|py|sh)$", re.IGNORECASE)
_JS_NAME = re.compile(r"^(?:node|vue|next|nuxt|react|express)\.js$", re.IGNORECASE)  # the image `node.js:20`
_SAMPLE = re.compile(r"\be\.g\.|\b(?:for example|examples?|samples?|formats?|formatted|prints?|printed|outputs?|emits?|parses?|"
                     r"yields?|input|fixture|csv)\b|\b(?:errors?|warnings?|exception|failed|failure)(?:\s+(?:at|on|in)\b|:)|[-=]>|"
                     r"(?-i:\b(?:TRACE|DEBUG|INFO|WARN|ERROR|FATAL)\b)",
                     re.IGNORECASE)
_POINTS = re.compile(r"\b(?:see|cf\.?|as in|same as|defined (?:in|at)|copied from|mirrors|matches|like)\s+[^.;]{0,20}$",
                     re.IGNORECASE)
_BUSINESS_LINE = frozenset("address order invoice item cart delivery shipping product credit street phone bus tram metro "
                           "train railway production assembly receipt quote".split())
_LINE_UNIT = re.compile(r"^\s*(?:char(?:acter)?s?|col(?:umn)?s?|px|pt|em|bytes?|words?|times|items?|percent|%|long|or\s)",
                        re.IGNORECASE)
_QUOTED = re.compile(r'"[^"]*"|\u201c[^\u201d]*\u201d')
_SPAN = re.compile(r"`([^`]*)`")
LINE_LIMIT = 1000  # a longer comment line is generated text, and the patterns above take quadratic time on it
LINE_NUMBER_ADVICE = "is a line number of code: name the symbol instead, and clear every line number in this comment"
GO_DECL = re.compile(r"^(?:func|type|var|const)\b")
PY_HEADER = re.compile(r"^(?:async\s+)?(?:def|class)\b")
# A Python test has no title but its docstring, and a test title carries the criterion (`test-lens.md` TL-05).
TEST_TITLE = re.compile(r'^\s*[rRuU]?("""|\'\'\')?\s*AC-\w+ \[spec-[^\]]+\]:')
TEST_PATH = re.compile(r"(?:^|/)(?:tests?|__tests__|spec)/|\.(?:test|spec)\.[a-z]+$|(?:^|/)test_[^/]*\.py$|_test\.go$")


class LintError(Exception):
    """Git or the configuration cannot answer."""


class Block(NamedTuple):
    path: str
    start: int  # 1-based first line
    lines: List[Tuple[int, str]]  # (line number, comment text without markers)
    doc: bool
    whole: bool  # every piece of the block is a comment-only line (no code before or after it)


class Finding(NamedTuple):
    path: str
    line: int
    code: str
    text: str


# ---------------------------------------------------------------------------------------------------------------------
# Comment scanning (lexical)

Piece = List  # [line number, text, whole-line, opener, comment id]; a list, so a later close can clear `whole`


def extension(path: str) -> str:
    base = os.path.basename(path).lower()
    if base == "dockerfile":
        return "dockerfile"
    return base.rsplit(".", 1)[-1] if "." in base else ""


class _Ids:
    def __init__(self) -> None:
        self.value = 0

    def next(self) -> int:
        self.value += 1
        return self.value


def _skip_quoted(line: str, i: int, quote: str) -> int:
    """Index after a one-line string that opens at `i` (backslash escapes honoured); the line's end when unclosed.
    Used by the Python scanner; the other languages read their strings by the table `LANGS`."""
    j = i + 1
    n = len(line)
    while j < n and line[j] != quote:
        j += 2 if line[j] == "\\" else 1
    return min(j + 1, n)


# ---------------------------------------------------------------------------------------------------------------------
# The comment and string rules of each language, in one place (`LANGS`, by extension)

class Str(NamedTuple):
    """A string form: `opener` is a regex; `close` is the closing text as a `re.expand` template over the opener
    match (empty: the opener match is the whole literal, as a Rust character)."""
    opener: str
    close: str = ""
    esc: str = "\\"  # the escape character, empty when the form has none
    multi: bool = False  # the string may span lines
    dq: bool = False  # a doubled closer belongs to the string (C# verbatim)
    ctx: str = ""  # the name in `_CONTEXT` of the test the text before the opener must pass (a YAML quote starts a value)
    interp: bool = False  # `${ }` holds code (JS template literal)


class Lang:
    """`lines`: (label, regex) of the line comment openers; `blocks`: (opener regex, close template); `nest`: a block
    comment holds block comments; `boundary`: a regex the character before a `#` line opener must match (none: any);
    `heredoc`: (regex with the group `id`, the terminator line is the id alone; a group `dash` that matches nothing
    means the terminator may not be indented); `scalars`: YAML `|` and `>` blocks are
    text; `tokens`: regexes of code read whole (a C++ number with `'` separators)."""

    def __init__(self, lines: tuple = (), blocks: tuple = (), nest: bool = False, strings: tuple = (),
                 boundary: str = "", heredoc: Optional[tuple] = None, scalars: bool = False,
                 tokens: tuple = ()) -> None:
        self.nest = nest
        self.boundary = re.compile(boundary) if boundary else None
        self.scalars = scalars
        self.heredoc_strict = bool(heredoc and heredoc[1])
        self.rules: List[tuple] = []  # (kind, compiled opener, rule data)
        for opener, close in blocks:
            self.rules.append(("block", re.compile(opener), close))
        for label, opener in lines:
            self.rules.append(("line", re.compile(opener), label))
        for rule in strings:
            self.rules.append(("string", re.compile(rule.opener), rule))
        if heredoc:
            self.rules.append(("heredoc", re.compile(heredoc[0]), None))
        for token in tokens:
            self.rules.append(("token", re.compile(token), None))
        self.interp = any(rule.interp for rule in strings)
        parts = ["(?P<r%d>%s)" % (k, rule[1].pattern) for k, rule in enumerate(self.rules)]
        self.master = re.compile("|".join(parts))
        # Inside a `${ }` braces, nested templates and quoted strings are read (a quote only where an expression can
        # start, with its closing quote on the line: `/"/g` is a regex)
        inner = [parts[k] for k, rule in enumerate(self.rules)
                 if rule[0] == "string" and (rule[2].interp or (rule[2].close and not rule[2].multi))]
        self.master_expr = re.compile("|".join(inner + [r"(?P<rb>[{}])"])) if self.interp else self.master
        starts = [rule[1].pattern for rule in self.rules if rule[0] in ("block", "line")]
        self.comment_start = re.compile("|".join(starts)) if starts else None


_SLASH = (("//!", "//!"), ("///", "///(?!/)"), ("//", "//"))
_STAR = (("/\\*", "*/"),)
_DQ = Str('"', '"')
_SQ = Str("'", "'")


def _triple(quote: str) -> Str:
    return Str(quote * 3, quote * 3, "", True)


def _yaml_value_start(line: str, pos: int) -> bool:
    """A YAML quote starts a value after `:`, `-`, `,`, `[`, `{`, `?` or the line start, tags (`!!str`, `!Sub`) and
    anchors (`&a`) in between; an apostrophe inside a plain scalar does not. Looks back over a few characters only."""
    j = pos - 1
    for _ in range(4):
        while j >= 0 and line[j] in " \t":
            j -= 1
        if j < 0 or line[j] in ":,[{?" or (line[j] == "-" and (j == 0 or line[j - 1] in " \t")):
            return True
        k = j
        while k >= 0 and line[k] not in " \t":
            k -= 1
        if line[k + 1:k + 2] not in ("!", "&"):
            return False
        j = k
    return False


def _expr_start(line: str, pos: int) -> bool:
    """A string inside a JS `${ }` starts where an expression can: after `(`, `,`, `=`, `:`, `?`, an operator or `{`."""
    j = pos - 1
    while j >= 0 and line[j] in " \t":
        j -= 1
    return j < 0 or line[j] in "(,=:?[{+&|!<>;"


_CONTEXT = {"yaml": _yaml_value_start}
_YAML_VALUE = "yaml"
_SH_HEREDOC = (r"(?<!<)<<(?P<dash>-?)[ \t]*(?P<q>[\"']?)(?P<id>[A-Za-z_]\w*)(?P=q)", True)
_CS_RAW = Str(r'(\$*)("{3,})', r"\2", "", True)
_CS_VERBATIM = Str(r'(?:\$@|@\$|@)"', '"', "", True, True)
_CPP_RAW = Str(r'(?<![\w])(?:u8|u|U|L)?R"([^()\\\s"]{0,16})\(', r')\1"', "", True)
_CPP_NUMBER = r"(?<![\w.])\d[\w.']*"  # `1'000`: the `'` is a digit separator
_LUA_LONG = r"\[(=*)\["

LANGS: Dict[str, Lang] = {}


def _register(extensions: str, lang: Lang) -> None:
    for ext in extensions.split():
        LANGS[ext] = lang


def _c_like(strings: tuple, nest: bool = False, **more) -> Lang:
    return Lang(lines=_SLASH, blocks=_STAR, nest=nest, strings=strings, **more)


_register("js jsx mjs cjs ts tsx mts cts", _c_like((Str("`", "`", "\\", True, False, "", True), _DQ, _SQ)))
_register("java", _c_like((_triple('"'), _DQ, _SQ)))
_register("kt kts scala", _c_like((_triple('"'), _DQ, _SQ), True))
_register("swift", _c_like((Str(r'(#+)"""', r'"""\1', "", True), Str(r'(#+)"', r'"\1', ""), _triple('"'), _DQ), True))
_register("dart", _c_like((Str(r"(?<![\w$])r'''", "'''", "", True), Str(r'(?<![\w$])r"""', '"""', "", True),
                          Str(r"(?<![\w$])r'", "'", ""), Str(r'(?<![\w$])r"', '"', ""),
                          _triple("'"), _triple('"'), _DQ, _SQ), True))
_register("go", _c_like((Str("`", "`", "", True), _DQ, _SQ)))
_register("rs", _c_like((Str(r'(?<![\w])b?r(#*)"', r'"\1', "", True), Str(r"'(?:\\[^']*|[^'\\])'"), _DQ), True))
_register("cs", _c_like((_CS_RAW, _CS_VERBATIM, _DQ, _SQ)))
_register("c h cc cpp hpp m", _c_like((_CPP_RAW, _DQ, _SQ), tokens=(_CPP_NUMBER,)))
_register("php", Lang(lines=_SLASH + (("#", r"#(?!\[)"),), blocks=_STAR,
                      strings=(_DQ, _SQ, Str("`", "`")),
                      heredoc=(r"<<<[ \t]*(?P<q>[\"']?)(?P<id>[A-Za-z_]\w*)(?P=q)", False)))
_register("css", Lang(blocks=_STAR, strings=(_DQ, _SQ)))
_register("scss less", Lang(lines=_SLASH, blocks=_STAR, strings=(_DQ, _SQ)))
_register("sql", Lang(lines=(("--", "--"),), blocks=_STAR,
                      strings=(Str(r"(?<![\w$])[eE]'", "'", "\\", False, True), Str("'", "'", "", False, True),
                                  Str('"', '"', "", False, True), Str("`", "`", ""))))
_register("lua", Lang(lines=(("--", "--"),), blocks=(("--" + _LUA_LONG, r"]\1]"),),
                      strings=(Str(_LUA_LONG, r"]\1]", "", True), _DQ, _SQ)))
_register("sh bash zsh", Lang(lines=(("#", "#"),), strings=(Str(r"\$'", "'", "\\"), Str("'", "'", ""), _DQ, Str("`", "`")),
                              boundary=r"[\s;&|(]", heredoc=_SH_HEREDOC, tokens=(r"\\.",)))  # `\'` is no quote
_register("dockerfile", Lang(lines=(("#", "#"),), strings=(Str("'", "'", ""), _DQ), boundary=r"\s",
                             heredoc=_SH_HEREDOC))
_register("yaml yml", Lang(lines=(("#", "#"),), strings=(Str("'", "'", "", False, True, _YAML_VALUE), Str('"', '"', "\\", False, False, _YAML_VALUE)),
                           boundary=r"\s", scalars=True))
_register("toml", Lang(lines=(("#", "#"),), strings=(_triple('"'), _triple("'"), _DQ, Str("'", "'", ""))))
_register("rb", Lang(lines=(("#", "#"),), strings=(_DQ, _SQ, Str("`", "`")),
                     heredoc=(r"<<(?P<dash>[~-])(?P<q>[\"'`]?)(?P<id>[A-Za-z_]\w*)(?P=q)", True)))
_register("pl", Lang(lines=(("#", "#"),), strings=(_DQ, _SQ), boundary=r"[\s;({]",
                     heredoc=(r"(?<!<)<<(?P<dash>~?)(?P<q>[\"']?)(?P<id>[A-Za-z_]\w*)(?P=q)", True)))
_register("r", Lang(lines=(("#", "#"),), strings=(_DQ, _SQ)))
_register("ps1", Lang(lines=(("#", "#"),), blocks=(("<#", "#>"),), boundary=r"[\s;({]",
                      strings=(Str('@"', '"@', "", True), Str("@'", "'@", "", True), Str('"', '"', "`"), Str("'", "'", "", False, True))))
_register("tf", Lang(lines=(("#", "#"),) + _SLASH[2:], blocks=_STAR, strings=(_DQ,),
                     heredoc=(r"<<(?P<dash>-?)(?P<id>[A-Za-z_]\w*)", True)))
# MySQL and MariaDB dumps escape a quote with a backslash (`'it\\'s'`); a file is read so when it shows a backtick
# identifier, `ENGINE=` or a `/*!NNNNN` comment
MYSQL = Lang(lines=(("--", "--"),), blocks=_STAR, strings=(Str("'", "'", "\\", False, True), Str('"', '"', "\\", False, True),
                                                           Str("`", "`", "")))
MYSQL_HINT = re.compile(r"`|\bENGINE\s*=|/\*!\d{5}", re.IGNORECASE)
PYTHON = {"py"}  # scanned by `_scan_python`: its docstrings need the logical lines
KNOWN.update(LANGS, PYTHON, MARKUP)


@functools.lru_cache(maxsize=None)
def _close_pattern(closer: str, esc: str, dq: bool, interp: bool) -> "re.Pattern[str]":
    alts = []
    if esc:
        alts.append("(?P<e>" + re.escape(esc) + ".)")
    if dq:
        alts.append("(?P<d>" + re.escape(closer * 2) + ")")
    alts.append("(?P<c>" + re.escape(closer) + ")")
    if interp:
        alts.append(r"(?P<i>\$\{)")
    return re.compile("|".join(alts))


def _find_close(line: str, i: int, closer: str, rule: Str, flat: bool = False) -> "Optional[re.Match[str]]":
    """The match of the closer (or of a `${` in a template literal, unless `flat`) of a string whose body starts at
    `i`, else None."""
    for found in _close_pattern(closer, rule.esc, rule.dq, rule.interp and not flat).finditer(line, i):
        if found.lastgroup in ("c", "i"):
            return found
    return None


def _block_end(line: str, i: int, closer: str, depth: int, nest: bool) -> Tuple[int, int]:
    """(index after the comment's close, or -1; the nesting depth reached) for a block comment read from `i`."""
    if not nest:
        close = line.find(closer, i)
        return (close + len(closer) if close >= 0 else -1), depth
    for m in _NEST.finditer(line, i):
        depth += 1 if m.group() == "/*" else -1
        if depth == 0:
            return m.end(), 0
    return -1, depth


_HEADER_END = frozenset("|>+-0123456789")
_NEST = re.compile(r"/\*|\*/")
_YAML_HEADER = re.compile(r"^(?:-\s+)*(?:(?:\"[^\"]*\"|'[^']*'|[^\s#][^#]*?):\s+)?(?:[!&]\S*\s+)*[|>][+\-0-9]*$")


def _scan_code(lines: List[str], lang: Lang, ids: _Ids, start: int = 0, stop: Optional[int] = None) -> List[Piece]:
    """Comment pieces of a language of the table: one piece per line of a block comment (one comment id), one per
    line comment; text of a string, a heredoc or a YAML block scalar is no comment. A JS template literal still open
    at the end means a `${ }` was misread: the region is read again with `${ }` left unread (the template runs to
    its closing backtick), so that one misreading does not hide every comment after it."""
    pieces, unfinished = _scan_run(lines, lang, ids, start, stop, False)
    if unfinished:
        pieces, _ = _scan_run(lines, lang, ids, start, stop, True)
    return pieces


def _scan_run(lines: List[str], lang: Lang, ids: _Ids, start: int, stop: Optional[int], flat: bool
              ) -> Tuple[List[Piece], bool]:
    pieces: List[Piece] = []
    blk: Optional[list] = None  # [closer, depth, label, comment id] while inside a block comment
    in_str: Optional[Tuple[Str, str]] = None
    frames: List[list] = []  # [brace depth, the template to return to] of each `${ }` open inside a template literal
    heredoc_end = -1  # the line of the last heredoc terminator
    heredoc_col = -1  # where the code after that terminator starts (-1: the whole line is text)
    no_terminator: Set[str] = set()  # heredoc ids with no terminator line below: not searched for again
    scalar_base: Optional[int] = None
    end = len(lines) if stop is None else stop
    for idx in range(start, end):
        line = lines[idx]
        number = idx + 1
        resume = 0
        if idx < heredoc_end or (idx == heredoc_end and heredoc_col < 0):
            continue
        if idx == heredoc_end:
            resume = heredoc_col
        if scalar_base is not None:
            if not line.strip() or len(line) - len(line.lstrip()) > scalar_base:
                continue
            scalar_base = None
        i, n = resume, len(line)
        code_before = resume > 0
        cut = n
        if blk and n == 0:
            pieces.append([number, "", True, blk[2], blk[3]])  # a blank line inside a block comment
        while i < n:
            if blk:
                after, blk[1] = _block_end(line, i, blk[0], blk[1], lang.nest)
                pieces.append([number, line[i:after - len(blk[0]) if after >= 0 else n], not code_before, blk[2], blk[3]])
                if after < 0:
                    i = n
                    break
                blk, i = None, after
                rest = line[i:].strip()
                if rest and not (lang.comment_start and lang.comment_start.match(rest)):
                    pieces[-1][2] = False  # code follows the comment on its line
                continue
            if in_str:
                rule, closer = in_str
                found = _find_close(line, i, closer, rule, flat)
                if found is None:
                    if not rule.multi:
                        in_str = None
                    i, code_before = n, True
                    break
                i, code_before = found.end(), True
                if found.lastgroup == "i" and not flat:
                    frames.append([0, in_str])
                in_str = None
                continue
            m = (lang.master_expr if frames else lang.master).search(line, i)
            if m is None:
                if line[i:].strip():
                    code_before = True
                break
            if line[i:m.start()].strip():
                code_before = True
            pos = m.start()
            if m.lastgroup == "rb":
                code_before = True
                if line[pos] == "{":
                    frames[-1][0] += 1
                elif frames[-1][0] == 0:
                    in_str = frames.pop()[1]
                else:
                    frames[-1][0] -= 1
                i = pos + 1
                continue
            kind, rx, data = lang.rules[int(m.lastgroup[1:])]
            if kind == "block":
                got = rx.match(line, pos)
                label, i = "/*", got.end()
                if got.group() == "/*" and line.startswith("/**", pos) and not line.startswith("/**/", pos):
                    label, i = "/**", pos + 3
                blk = [got.expand(data), 1, label, ids.next()]
                if i >= n:
                    pieces.append([number, "", not code_before, label, blk[3]])
                continue
            if kind == "line":
                if data == "#" and lang.boundary and pos and not lang.boundary.match(line[pos - 1]):
                    i, code_before = pos + 1, True  # a `#` inside a word is no comment
                    continue
                pieces.append([number, line[m.end():], not code_before, data, ids.next()])
                cut = pos
                break
            code_before = True
            got = rx.match(line, pos)
            if kind == "string":
                if data.ctx and not _CONTEXT[data.ctx](line, pos):
                    i = pos + 1  # an apostrophe inside a plain YAML scalar
                    continue
                i = got.end()
                if frames and not data.interp and data.close and not (
                        _expr_start(line, pos) and _find_close(line, i, got.expand(data.close), data)):
                    continue  # in a `${ }` a quote nothing closes, or after a `/`, is a regex or a stray
                if data.close:
                    in_str = (data, got.expand(data.close))
                continue
            i = got.end()
            if kind == "heredoc":
                term = got.group("id")
                if term in no_terminator:
                    continue
                indent = r"\s*" if "dash" not in got.groupdict() or got.group("dash") else ""
                done = re.compile(indent + re.escape(term) + (r"\s*$" if lang.heredoc_strict else r"\b"))
                for k in range(max(idx, heredoc_end) + 1, end):
                    found_end = done.match(lines[k])
                    if found_end:
                        heredoc_end = k
                        heredoc_col = -1 if lang.heredoc_strict else found_end.end()
                        break
                else:
                    no_terminator.add(term)
        if in_str and not in_str[0].multi:
            in_str = None  # an unclosed one-line string ends with its line
        if lang.scalars and line[:cut].rstrip()[-1:] in _HEADER_END and _YAML_HEADER.match(line[:cut].strip()):
            body = line.lstrip()
            dashes = re.match(r"(?:-\s+)*", body).group()
            scalar_base = len(line) - len(body) + (len(dashes) if body[len(dashes):len(dashes) + 1] not in "|>" else 0)
    return pieces, bool(frames) or (in_str is not None and in_str[0].interp)


def _scan_python(lines: List[str], ids: _Ids) -> List[Piece]:
    """`#` comments outside strings; a Python docstring is a piece with the triple-quote opener. Python logical lines
    (bracket depth, decorators, multi-line signatures) decide whether a triple-quoted string is a docstring."""
    pieces: List[Piece] = []
    in_triple: Optional[str] = None
    triple_doc = False
    cid = 0
    depth = 0
    logical: List[str] = []  # code text (strings and comments dropped) of the current logical line
    last_logical = ""  # the last complete logical line
    seen_statement = False
    for idx, line in enumerate(lines):
        number = idx + 1
        stripped = line.strip()
        if in_triple:
            close = line.find(in_triple)
            if triple_doc:
                pieces.append([number, line[:close] if close >= 0 else line, True, '"""', cid])
            if close < 0:
                continue
            in_triple = None
            line = line[close + 3:]
            stripped = line.strip()
            if not stripped:
                continue
        if depth == 0:
            m = re.match(r"^[rRuUbBfF]{0,2}(\"\"\"|''')", stripped)
            if m:
                quote = m.group(1)
                is_doc = (not seen_statement) or bool(PY_HEADER.match(last_logical) and last_logical.endswith(":"))
                rest = stripped[m.end():]
                close = rest.find(quote)
                cid = ids.next()
                if is_doc:
                    pieces.append([number, rest[:close] if close >= 0 else rest, True, '"""', cid])
                if close < 0:
                    in_triple, triple_doc = quote, is_doc
                seen_statement = True
                last_logical = "<string>"
                continue
        i, n = 0, len(line)
        code_before = False
        code: List[str] = []
        while i < n:
            ch = line[i]
            if ch in "'\"":
                if line.startswith(ch * 3, i):
                    close = line.find(ch * 3, i + 3)
                    if close < 0:
                        in_triple, triple_doc = ch * 3, False
                        i = n
                        break
                    i, code_before = close + 3, True
                    code.append("s")
                    continue
                i, code_before = _skip_quoted(line, i, ch), True
                code.append("s")
                continue
            if ch == "#":
                pieces.append([number, line[i + 1:], not code_before, "#", ids.next()])
                break
            if ch in "([{":
                depth += 1
            elif ch in ")]}":
                depth = max(0, depth - 1)
            if not ch.isspace():
                code_before = True
            code.append(ch)
            i += 1
        if code_before:
            logical.append("".join(code).strip())
            if depth == 0 and not line.rstrip().endswith("\\"):
                joined = " ".join(logical).strip()
                if not joined.startswith("@"):
                    last_logical = joined
                    seen_statement = True
                logical = []
    return pieces


def _scan_markup(lines: List[str], ext: str, ids: _Ids) -> Tuple[List[Piece], bool]:
    """`<!-- -->` comments; in a Vue or Svelte file a `<script>` part is scanned as JS or TS and a `<style>` part as CSS
    (SCSS or Less with a `lang`). Returns the pieces and
    whether a `<script lang="ts">` part was seen."""
    pieces: List[Piece] = []
    in_comment = False
    ts = False
    cid = 0
    idx = 0
    while idx < len(lines):
        line = lines[idx]
        if not in_comment and ext in ("vue", "svelte") and re.match(r"^\s*<script\b", line):
            ts = ts or bool(re.search(r"lang=[\"'](?:ts|tsx)[\"']", line))
            if "</script>" in line:  # a one-line script (`<script src=…></script>`)
                idx += 1
                continue
            stop = next((j for j in range(idx + 1, len(lines)) if re.match(r"^\s*</script>", lines[j])), len(lines))
            pieces.extend(_scan_code(lines, LANGS["ts" if ts else "js"], ids, idx + 1, stop))
            idx = stop + 1
            continue
        if not in_comment and ext in ("vue", "svelte") and re.match(r"^\s*<style\b", line):
            if "</style>" in line:
                idx += 1
                continue
            stop = next((j for j in range(idx + 1, len(lines)) if re.match(r"^\s*</style>", lines[j])), len(lines))
            sheet = "scss" if re.search(r"lang=[\"'](?:scss|sass|less|stylus)[\"']", line) else "css"
            pieces.extend(_scan_code(lines, LANGS[sheet], ids, idx + 1, stop))
            idx = stop + 1
            continue
        i, n = 0, len(line)
        code_before = False
        if in_comment and n == 0:
            pieces.append([idx + 1, "", True, "<!--", cid])
        while i < n:
            if in_comment:
                close = line.find("-->", i)
                pieces.append([idx + 1, line[i:close if close >= 0 else n], not code_before, "<!--", cid])
                if close < 0:
                    i = n
                    break
                in_comment, i = False, close + 3
                if line[i:].strip():
                    pieces[-1][2] = False
                continue
            if line.startswith("<!--", i):
                in_comment, i, cid = True, i + 4, ids.next()
                if i >= n:
                    pieces.append([idx + 1, "", not code_before, "<!--", cid])
                continue
            if not line[i].isspace():
                code_before = True
            i += 1
        idx += 1
    return pieces, ts


def comment_blocks(path: str, text: str) -> Tuple[List[Block], bool]:
    """The comment blocks of a file (extension in KNOWN), and whether its doc comments follow TypeScript rules. The
    pieces of one comment form one block; consecutive whole-line line comments with the same opener join it."""
    ext = extension(path)
    lines = text.split("\n")
    ts = ext in TS_EXT
    ids = _Ids()
    if ext in LANGS:
        pieces = _scan_code(lines, MYSQL if ext == "sql" and MYSQL_HINT.search(text) else LANGS[ext], ids)
    elif ext in PYTHON:
        pieces = _scan_python(lines, ids)
    else:
        pieces, ts_script = _scan_markup(lines, ext, ids)
        ts = ts or ts_script
    blocks: List[Block] = []
    current: List[Piece] = []

    def flush() -> None:
        if not current:
            return
        opener = current[0][3]
        whole = all(p[2] for p in current)
        doc = opener in ('"""', "//!") or (opener == "/**" and ext in STAR_DOC) or (opener == "///" and ext in SLASH_DOC)
        if ext == "go" and opener == "//":
            last = current[-1][0]
            following = lines[last].strip() if last < len(lines) else ""
            doc = whole and bool(GO_DECL.match(following))
        blocks.append(Block(path, current[0][0], [(p[0], p[1]) for p in current], doc, whole))
        current.clear()

    for piece in pieces:
        if current:
            prev = current[-1]
            joined = piece[4] == prev[4] or (piece[3] in LINE_OPENERS and piece[3] == prev[3] and piece[2] and prev[2]
                                             and piece[0] == prev[0] + 1)
            if not joined:
                flush()
        current.append(piece)
    flush()
    if ext == "sql":
        blocks.extend(sql_comment_strings(path, text))
        blocks.sort(key=lambda b: b.start)
    return blocks, ts


def sql_comment_strings(path: str, text: str) -> List[Block]:
    """The `COMMENT ON ... IS '...'` strings of a SQL file (`E'...'` and `$tag$...$tag$` too), one block each (not doc,
    not whole: no length checks)."""
    out: List[Block] = []
    for found in SQL_COMMENT_ON.finditer(text):
        i = j = found.end()
        opener = found.group()
        if opener.endswith("$"):
            tag = opener[opener.rindex("$", 0, -1):]  # `$$` or `$tag$`
            j = text.find(tag, i)
            j = len(text) if j < 0 else j
        else:
            backslash = opener[-2] in "eE"
            while j < len(text):
                if backslash and text[j] == "\\":
                    j += 2
                    continue
                if text[j] == "'":
                    if text.startswith("''", j):
                        j += 2
                        continue
                    break
                j += 1
        start = text.count("\n", 0, i) + 1
        body = text[i:j] if opener.endswith("$") else text[i:j].replace("''", "'")
        lines = [(start + k, segment) for k, segment in enumerate(body.split("\n"))]
        out.append(Block(path, start, lines, False, False))
    return out


# ---------------------------------------------------------------------------------------------------------------------
# Checks

def description_lines(block: Block) -> List[Tuple[int, str]]:
    """The doc comment's description lines: non-blank text before the first tag (`@...`) or docstring section."""
    out: List[Tuple[int, str]] = []
    for number, text in block.lines:
        body = text.strip().lstrip("*").strip()
        if not body or body in ("/**", "*/", '"""', "'''"):
            continue
        if body.startswith("@") or PY_SECTION.match(body):
            break
        out.append((number, body))
    return out


def issue_key_regex(pattern: str) -> Optional[re.Pattern]:
    """The project key pattern, used only when it starts with a literal prefix such as `PROJ-`."""
    if not pattern or not re.match(r"^[A-Za-z][A-Za-z0-9]*-", pattern):
        return None
    try:
        return re.compile(r"(?<![A-Za-z0-9])(?:" + pattern + r")(?![0-9])")
    except re.error:
        return None


def _provenance_date(text: str, today: Optional[datetime.date] = None) -> Optional[str]:
    """The first date with a provenance word among the 3 words before it, else None. `@since` is no provenance; a
    date after only `on` or `until` is one only when it is neither in the future (`today`, by default the day of the
    run) nor before 2023: those are expiry and fixture dates."""
    for m in DATE.finditer(text):
        before = re.findall(r"[A-Za-z]+", SINCE_TAG.sub(" ", text[:m.start()]).lower())[-3:]
        if "as of" in " ".join(before) or PROVENANCE_WORDS.difference(("on", "until")).intersection(before):
            return m.group(0)
        if PROVENANCE_WORDS.intersection(before):
            try:
                when = datetime.date(int(m.group(0)[:4]), int(m.group(0)[5:7]), int(m.group(0)[8:]))
            except ValueError:
                return m.group(0)
            if DATE_FLOOR <= when <= (today or datetime.date.today()):
                return m.group(0)
    return None


def _cued_id(text: str) -> Optional[str]:
    for m in ID_CUED.finditer(text):
        if CUED_ID.match(m.group(1)) and m.group(1) not in STANDARD_NAMES:
            return m.group(0)
    return None


def forge_id(text: str) -> Optional[str]:
    """The first label, spec or task number, spec tag or cued id in the text (C1 without the project key), else None."""
    found = ID_ALWAYS.search(text) or ID_NUMBERED.search(text) or SPEC_TAG.search(text)
    return found.group(0) if found else _cued_id(text)


def spec_path(text: str) -> Optional[str]:
    """The first `specs/` feature folder path outside URLs, else None."""
    found = SPEC_PATH.search(URL.sub(" ", text))
    return found.group(0) if found else None


def forge_doc_citation(text: str) -> Optional[str]:
    """The first Forge document name followed by a section number, outside URLs, else None."""
    found = FORGE_DOC.search(URL.sub(" ", text))
    return found.group(0) if found else None


def _bare_section(text: str) -> bool:
    """Whether a `§` of the text cites no standard: no longer name of STANDARD_NAMES right before it (`RFC 7231 §`) or
    after its number (`§ 203 StGB`)."""
    for found in re.finditer("§", text):
        before = text[max(0, found.start() - 45):found.start()].rsplit("§", 1)[-1].rstrip()
        if not (SECTION_AFTER_STANDARD.search(before) or SECTION_BEFORE_STANDARD.match(text[found.end():found.end() + 40])):
            return True
    return False


def _forward(text: str) -> Optional[str]:
    """The first C5 phrase of the line, unless the line speaks of jobs or queues, or of a feature removed, deprecated,
    supported or shipped in a later release."""
    if SCHEDULER.search(text):
        return None
    for found in FORWARD.finditer(text):
        if not (LATER_RELEASE.fullmatch(found.group(0)) and RELEASE_VERB.search(text)):
            return found.group(0)
    return None


def _unsampled(text: str) -> str:
    """The text without URLs, double-quoted samples and code spans that hold more than one reference (same length)."""
    def blank(found: "re.Match[str]") -> str:
        return " " * len(found.group(0))

    def span(found: "re.Match[str]") -> str:
        inner = found.group(1)
        return f" {inner} " if CODE_FILE.search(inner) and not re.search(r"\s", inner) else blank(found)

    return _SPAN.sub(span, _QUOTED.sub(blank, URL.sub(blank, text)))


def line_reference(text: str, in_test: bool = False) -> Optional[str]:
    """The first line number of code the comment line refers to (A9), else None."""
    if len(text) > LINE_LIMIT:
        return None
    body = _unsampled(text)

    def points(at: int) -> bool:
        before = body[:at]
        return not _SAMPLE.search(before) and (not in_test or _POINTS.search(before) is not None)

    for found in CODE_LINE.finditer(body):
        name = found.group("file")
        if not (_HOST.match(name) or _JS_NAME.match(name)) and points(found.start()):
            return found.group(0)
    for found in LINE_WORD.finditer(body):
        before = (found.group("before") or "").strip().lower()
        if before in _BUSINESS_LINE or _LINE_UNIT.match(body[found.end():]):
            continue
        near = before == "see" or CODE_FILE.search(body) is not None
        start = found.end("before") if before else found.start()
        if (int(found.group("first")) >= 10 or near) and points(start):
            return body[start:found.end()]
    return None


def line_findings(text: str, key: Optional[re.Pattern], wrapper: bool = False, today: Optional[datetime.date] = None
                  ) -> Tuple[List[Tuple[str, str]], List[Tuple[str, str]]]:
    """(blocking, advisory) findings of one added comment line: (code, matched text). `wrapper`: the specs live
    outside the source repository, so a `specs/` path does not resolve. `today`: the day C3 compares dates with
    (default: the day of the run)."""
    blocking: List[Tuple[str, str]] = []
    advisory: List[Tuple[str, str]] = []
    match = forge_id(text) or (spec_path(text) if wrapper else None)
    if match is None and key is not None:
        keyed = key.search(text)
        match = keyed.group(0) if keyed else None
    if match is not None:
        blocking.append(("C1", match))
    cited = forge_doc_citation(text)
    if cited or ("§" in text and _bare_section(text)):
        blocking.append(("C2", cited or "§"))
    dated = _provenance_date(text, today)
    if dated:
        blocking.append(("C3", dated))
    else:
        branch = BRANCH.search(text)
        if branch:
            blocking.append(("C3", branch.group(0)))
    forward = _forward(text)
    if forward:
        blocking.append(("C5", forward))
    history = HISTORY.search(text)
    if history:
        advisory.append(("A3", history.group(0)))
    dependency = DEPENDENCY.search(text)
    if dependency:
        advisory.append(("A4", dependency.group(0)))
    if key is None and match is None:
        for m in GENERIC_KEY.finditer(text):
            if m.group(1) not in STANDARD_NAMES:
                advisory.append(("A7", m.group(0)))
                break
    return blocking, advisory


def lint_file(path: str, text: str, added: Set[int], key: Optional[re.Pattern], ratio: float, wrapper: bool = False
              ) -> Tuple[List[Finding], Dict[str, int]]:
    """Findings of one file (extension in KNOWN) and its measures."""
    blocks, ts = comment_blocks(path, text)
    findings: List[Finding] = []
    lines = text.split("\n")
    added_nonblank = sum(1 for n in added if 0 < n <= len(lines) and lines[n - 1].strip())
    comment_lines: Set[int] = set()
    measures = {"added": added_nonblank, "comment": 0, "in_long_blocks": 0, "id_lines": 0, "doc_blocks": 0}
    for index, block in enumerate(blocks):
        numbers = sorted({n for n, _t in block.lines})
        touched = [n for n in numbers if n in added]
        if not touched:
            continue
        if index == 0 and block.start <= 3 and any(LICENCE.search(t) for _n, t in block.lines):
            continue
        comment_lines.update(n for n in touched if lines[n - 1].strip())
        if len(numbers) >= DOC_LIMIT:
            measures["in_long_blocks"] += len(touched)
        if block.doc:
            measures["doc_blocks"] += 1
        for number, ctext in block.lines:
            reference = line_reference(ctext, TEST_PATH.search(path) is not None)
            if reference:
                findings.append(Finding(path, number, "A9", f"`{reference}` {LINE_NUMBER_ADVICE}"))
            if number not in added:
                continue
            if path.endswith(".py") and TEST_PATH.search(path) and TEST_TITLE.match(lines[number - 1]):
                continue
            blocking, advisory = line_findings(ctext, key, wrapper)
            if any(code == "C1" for code, _t in blocking):
                measures["id_lines"] += 1
            for code, match in blocking + advisory:
                findings.append(Finding(path, number, code, match))
            if ts and block.doc and re.search(r"@param\s*\{", ctext):
                findings.append(Finding(path, number, "C4", "@param with a type in TypeScript"))
        if block.doc:
            size = len(description_lines(block))
            if size > DOC_LIMIT:
                code = "C4" if all(n in added for n in numbers) else "A6"
                findings.append(Finding(path, block.start, code, f"doc comment of {size} description lines"))
            elif size > DOC_SHORT:
                findings.append(Finding(path, block.start, "A1", f"doc comment of {size} description lines"))
        elif block.whole and len(numbers) > DOC_LIMIT:
            findings.append(Finding(path, block.start, "A5", f"comment block of {len(numbers)} lines"))
    measures["comment"] = len(comment_lines)
    if added_nonblank >= RATIO_MIN_LINES and 100.0 * len(comment_lines) / added_nonblank > ratio:
        share = 100.0 * len(comment_lines) / added_nonblank
        findings.append(Finding(path, min(added), "A2", f"{share:.0f}% of the added lines are comments"))
    return findings, measures


def lint_document(path: str, text: str, added: Set[int]) -> List[Finding]:
    """Findings of a Markdown file of the product repository (wrapper mode): every added line is judged."""
    findings: List[Finding] = []
    for number, line in enumerate(text.split("\n"), 1):
        if number not in added:
            continue
        match = forge_id(line) or spec_path(line)
        if match is not None:
            findings.append(Finding(path, number, "C1", f"{match} (in a product document)"))
        cited = forge_doc_citation(line)
        if cited:
            findings.append(Finding(path, number, "C2", f"{cited} (in a product document)"))
        elif "§" in line:
            findings.append(Finding(path, number, "A8", "§ in a product document: blocks if it cites a Forge document"))
    return findings


# ---------------------------------------------------------------------------------------------------------------------
# CLI

def project_key(root: str) -> Optional["re.Pattern[str]"]:
    """`ISSUE_KEY_PATTERN` of `<root>/.claude/project-config.json` when it starts with a literal prefix, else None."""
    try:
        with open(os.path.join(root, ".claude", "project-config.json"), encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return None
    value = data.get("ISSUE_KEY_PATTERN", "") if isinstance(data, dict) else ""
    return issue_key_regex(value) if isinstance(value, str) else None


def _resolve(base: Optional[str], profile_path: str, head: Optional[str] = None) -> Tuple[str, str, str]:
    """(source repo, base commit, workspace); the default base is the merge base of `head` (or HEAD) with the ref."""
    workspace = os.path.dirname(os.path.dirname(os.path.abspath(profile_path)))
    repo = quality_profile.source_root(workspace)
    if base is None:
        try:
            profile = quality_profile.load(profile_path)
        except quality_profile.MissingProfile:
            raise LintError(f"{quality_profile.MISSING}; or pass --base")
        ref = quality_profile.source_ref(profile, workspace)
        if not isinstance(ref, str) or not ref:
            raise LintError("integrationRef is unset in the quality profile; pass --base")
        base = git_read.merge_base(repo, ref, head or "HEAD")
    if not base or base.startswith("-"):
        raise LintError(f"not a revision: {base!r}")
    try:
        commit = git_read.text(repo, "rev-parse", "--verify", base + "^{commit}").strip()
    except git_read.GitError as exc:
        raise LintError(f"not a revision: {base!r} ({exc})") from exc
    return repo, commit, workspace


def _content(repo: str, path: str, head: Optional[str]) -> Optional[str]:
    """The file's text at `head`, or in the working tree; None when it is not a readable file there."""
    if head:
        try:
            return git_read.text(repo, "show", f"{head}:./{path}")
        except git_read.GitError:
            return None
    full = os.path.join(repo, path)
    if not os.path.isfile(full):
        return None
    try:
        with open(full, encoding="utf-8", errors="replace") as handle:
            return handle.read()
    except OSError:
        return None


def run(argv: List[str]) -> int:
    stats_mode = bool(argv) and argv[0] == "stats"
    parser = argparse.ArgumentParser(prog="comment_lint.py", description="Check the code comments a change adds.")
    parser.add_argument("--base", help="the base revision (default: merge base of HEAD with integrationRef)")
    parser.add_argument("--head", help="read the change as <base>..<head> instead of the working tree")
    parser.add_argument("--ratio", type=float, default=DEFAULT_RATIO, help="A2 threshold in percent (default 35)")
    parser.add_argument("--profile", default=quality_profile.DEFAULT_PROFILE)
    try:
        args = parser.parse_args(argv[1:] if stats_mode else argv)
    except SystemExit as exc:
        return 2 if exc.code else 0
    try:
        if args.head is not None and (not args.head or args.head.startswith("-")):
            raise LintError(f"not a revision: {args.head!r}")
        repo, base, workspace = _resolve(args.base, args.profile, args.head)
        head = None
        if args.head is not None:
            head = git_read.text(repo, "rev-parse", "--verify", args.head + "^{commit}").strip()
        added = {path: set(lines) for path, lines in git_read.added(repo, base, head).lines.items() if lines}
    except (LintError, git_read.GitError, quality_profile.ProfileError) as exc:
        print("comment-lint: not checked, see the error")  # on stdout too: no output would read as a clean result
        print(f"comment-lint: {exc}", file=sys.stderr)
        return 2
    key = project_key(workspace)
    wrapper = os.path.normpath(repo) != os.path.normpath(workspace)
    findings: List[Finding] = []
    skipped: Set[str] = set()
    totals = {kind: {"added": 0, "comment": 0, "in_long_blocks": 0, "id_lines": 0, "doc_blocks": 0}
              for kind in ("source", "test")}
    files = 0
    for path in sorted(added):
        ext = extension(path)
        document = wrapper and ext in DOCUMENT
        if ext not in KNOWN and not document:
            if ext:
                skipped.add(ext)
            continue
        text = _content(repo, path, head)
        if text is None:
            continue
        files += 1
        if document:
            findings.extend(lint_document(path, text, added[path]))
            continue
        file_findings, measures = lint_file(path, text, added[path], key, args.ratio, wrapper)
        findings.extend(file_findings)
        kind = "test" if TEST_PATH.search(path) else "source"
        for name, value in measures.items():
            totals[kind][name] += value
    tail = f" files={files}" + (f" skipped={','.join(sorted(skipped))}" if skipped else "")
    if stats_mode:
        for kind in ("source", "test"):
            t = totals[kind]
            share = 100.0 * t["comment"] / t["added"] if t["added"] else 0.0
            print(f"{kind}: added={t['added']} comment={t['comment']} share={share:.0f}% "
                  f"in_blocks_6plus={t['in_long_blocks']} id_lines={t['id_lines']} doc_blocks={t['doc_blocks']}")
        print(tail.strip())
        return 0
    findings.sort(key=lambda f: (f.path, f.line, f.code))
    for f in findings:
        print(f"{f.path}:{f.line}: {f.code} {f.text}")
    blocking = sum(1 for f in findings if f.code.startswith("C"))
    print(f"comment-lint: C{blocking} A{len(findings) - blocking}{tail}")
    return 1 if blocking else 0


def main(argv: Optional[List[str]] = None) -> int:
    return run(sys.argv[1:] if argv is None else argv)


if __name__ == "__main__":
    sys.exit(main())
