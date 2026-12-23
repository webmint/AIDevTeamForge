#!/usr/bin/env python3
"""Canonical sources registry check: every registry row cites evidence that exists.

The registry is a markdown table under a heading of a document (`canonicalSources` in `.claude/quality-profile.json`).
One row per concept that must have a single definition. Required columns (matched by header text, case-insensitive):
  Concept             the concept, in the project's own terms
  Kind                one of KINDS below
  Single definition   repository paths and symbols in backticks, or a cell starting with "none" when the concept has
                      no single definition yet
  Status              single, or the copies and the tracking item (an issue, a planned item); required for a "none" row
Optional columns the check reads when present:
  Actor / axis of change   required for a `variation point` row: the evidence that the axis is confirmed
  Forbidden form           what a bypass of the single definition looks like, as one or more backticked Python
                           regular expressions prefixed `re:` (matched per line; write a pipe as a backslash and a pipe,
                           as in any table cell), optional `in:<glob>` tokens that limit the files searched
                           (`in:packages/ui/src/*.ts`; `*` also crosses `/`) and `in:!<glob>` tokens that leave
                           files out (`in:!*.spec.ts`), and any backticked path where the
                           form is also allowed; empty when the concept has no literal shape. The check compiles
                           every pattern
Every backticked token that looks like a repository path (contains `/`; a trailing `:<line>[-<line>]` or `#<anchor>` is
ignored), or that names an existing file whatever its characters, is a path. It must exist (from the project root or, in a wrapper project, the source root), anywhere in the row; an anchor on a markdown path must match one of its headings. Every other
backticked token in the Single definition cell is a symbol and must occur in at least one of the paths of that cell,
so a rename or a moved definition fails the check. Each row must cite at least one existing path.

Example binding: `"canonicalSources": {"doc": "docs/architecture.md", "heading": "## Canonical sources"}`.

Lookup: per-task agents consult the registry by concept instead of reading the whole document.
`--concepts` prints one line per row (`<concept> | <kind>`); `--rows <regex>` prints, in full, the rows whose concept
matches the regular expression (case-insensitive). Both resolve the registry through the binding, so the agent does
not read the binding itself, and neither runs the check.

Forbidden forms: `--forbidden` greps the files of the search scopes (`searchScopes` minus `generatedDirs`; every file
when unset; tracked and untracked, not ignored) for each row's `re:` patterns, outside the paths of its Single
definition cell and the paths of its Forbidden form cell, and prints `<path>:<line> <concept> | <line text>` per match,
then a count line. `--base <rev>` limits it to the files the working tree changes against that revision (a review or
a CI run of one change), every line of them, and tags each match `added` (a line the change adds) or `kept` (an older
line of a changed file, which the change may have wrapped or generalized). In a wrapper project the nested source
repository is searched too, and `<rev>` is a revision of it, so `--base` compares its files only. Exit 1 when
anything matches; 0 when nothing does or the registry has no Forbidden form column.

When `canonicalSources` is unset (absent or `{}`) there is no registry: the check and both lookups print one line
saying so and exit 0.

Plan rows: `--plan <plan.md>` reads the plan's `## Reuse Map` table and prints `<plan>:<line> <first cell> |
registered <symbol> (<concept>) in the hits; decision: <decision>` for each row whose Hits column names a symbol of a
registry row's Single definition cell (a backticked token that is not a path, 4 characters or more, not one lowercase
word) while its Decision (last cell, plus the Registry row cell when that cell does not decline the row) names neither a symbol
of that row nor its concept, and each row whose Registry row cell names a registered concept together with "not this", "not the same" or
"another concept" (the plan declares the registered definition not this concept), and each row whose Decision names a
registry symbol only to turn it down ("not `X`", "instead of `X`", "`X` is not reused"). It then prints `<plan>:<line> <first
cell> | <n> copies kept; decision: <decision>` for each row of the plan's "Copies and Hubs" table that keeps 2 or more copies
(the Copies cell's first number) in code the plan touches (a Touched by cell other than empty or `—`), is not a hub, and
whose Decision neither starts with a seam (`seam task`, `seam first`, `reuse`, `registration seam`, `consolidated`, `extracted`;
not "reuse not possible" or "extracted later") nor says the plan adds no copy to it (`not extended`, `not edited`, `not a new
copy`, an edit outside the copied lines, copies left unchanged) without also keeping copies (`accept`, `keep`, `by design`,
`deliberate`, `exception`). The count is the cell's `N copies` / `copies=N`, a sum for `a + b`, else its largest number.
A row whose Decision holds the user's answer (`user: <answer>` at a clause start) is skipped in both lists, but only
when the plan's `history.md` records an answer from the plan's HARD GATE (`(/frg:plan HARD GATE,`, or `(/plan HARD GATE,` before 1.64.0). The copy rows need no registry. Then a count line; exit 1 when
a row is listed.

Usage: python3 scripts/forge/check-canonical-sources.py [--profile <path>] [--concepts | --rows <regex> |
       --forbidden [--base <rev>] | --plan <plan.md>]
Exit codes: 0 the registry holds, or `canonicalSources` is unset (lookup: printed, possibly nothing); 1 problems (one
line each), or forbidden-form matches; 2 the profile or the document is unusable, the regex is invalid, or git fails.
A missing binding file counts as every key unset: one line (`no .claude/quality-profile.json; run python3
scripts/forge/quality_profile.py init`) and exit 0.
"""
from __future__ import annotations

import argparse
import fnmatch
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import git_read  # noqa: E402  (sibling module; path set above)
import quality_profile  # noqa: E402

# The kinds of concept the registry holds. Generic vocabulary, the same on every project.
KINDS = ("derived figure", "business rule", "shared helper", "closed set", "cross-cutting seam", "variation point")
TOKEN = re.compile(r"`([^`]+)`")
PATH = re.compile(r"^[\w.@-]+(?:/[\w.@\[\]-]+)+/?$")
SUFFIX = re.compile(r"(?::\d+(?:-\d+)?|#[\w-]+)$")


def parse_table(lines: list[str], heading: str) -> tuple[list[str], list[list[str]]]:
    """Return `(header cells, data rows)` of the first table under `heading`.

    Raises ValueError when the heading is missing or no table follows it.
    """
    try:
        start = next(i for i, line in enumerate(lines) if line.strip() == heading)
    except StopIteration as exc:
        raise ValueError(f"heading not found: {heading}") from exc
    table: list[list[str]] = []
    for line in lines[start + 1 :]:
        text = line.strip()
        if text.startswith("#") and not table:
            break
        if not text.startswith("|"):
            if table:
                break
            continue
        table.append([cell.strip().replace("\\|", "|") for cell in re.split(r"(?<!\\)\|", text.strip("|"))])
    if len(table) < 2:
        raise ValueError(f"no registry table under: {heading}")
    header, rows = table[0], [row for row in table[1:] if not set("".join(row)) <= set("-: ")]
    return header, rows


def slug(heading: str) -> str:
    """Return the anchor a markdown renderer gives a heading (lowercase, punctuation dropped, spaces to hyphens)."""
    text = re.sub(r"[^\w\s-]", "", heading.strip().lower())
    return re.sub(r"\s", "-", text)


def anchors(path: str) -> set[str]:
    """Return the heading anchors of a markdown file."""
    with open(path, encoding="utf-8") as handle:
        return {slug(m.group(1)) for m in re.finditer(r"^#{1,6}\s+(.+?)\s*$", handle.read(), re.MULTILINE)}


def path_of(token: str, repo: str | None = None) -> str | None:
    """Return the repository path a backticked token names, or None when it is a symbol. With `repo`, a token of another
    shape (`src/my page/view.ts`, `app/(shop)/page.tsx`) is a path when it exists there."""
    candidate = SUFFIX.sub("", token.strip())
    if PATH.match(candidate):
        return candidate
    odd = repo is not None and "/" in candidate and candidate[0] not in "/." and not re.search(r"[*?]", candidate)
    return candidate if odd and located(repo, candidate) else None


def located(repo: str, path: str) -> str | None:
    """The full path of a registry path, written from the workspace or, in a wrapper project, from the source root."""
    found = quality_profile.workspace_paths(path, repo)
    return os.path.join(repo, found[0]) if found else None


def check(header: list[str], rows: list[list[str]], repo: str) -> list[str]:
    """Return one message per problem in the registry."""
    columns = {name.lower(): index for index, name in enumerate(header)}
    problems: list[str] = []
    for required in ("concept", "kind", "single definition", "status"):
        if required not in columns:
            problems.append(f"missing column: {required}")
    if problems:
        return problems
    axis = next((i for name, i in columns.items() if name.startswith("actor")), None)
    seen: set[str] = set()
    for row in rows:
        cell = lambda index: row[index] if index is not None and index < len(row) else ""  # noqa: E731
        concept = cell(columns["concept"]) or "<empty concept>"
        if concept in seen:
            problems.append(f"{concept}: listed twice")
        seen.add(concept)
        kind = cell(columns["kind"]).strip("` ").lower()
        if kind not in KINDS:
            problems.append(f"{concept}: unknown kind `{kind}` (use one of: {', '.join(KINDS)})")
        if kind == "variation point" and axis is not None and not cell(axis).strip(" -—"):
            problems.append(f"{concept}: a variation point names its confirmed axis of change")

        existing: list[str] = []
        for token in TOKEN.findall(" | ".join(row)):
            path = path_of(token, repo)
            if path is None:
                continue
            full = located(repo, path)
            if full:
                existing.append(path)
                anchor = token.strip().partition("#")[2]
                if anchor and path.endswith(".md") and anchor not in anchors(full):
                    problems.append(f"{concept}: anchor `#{anchor}` not found in {path}")
            else:
                problems.append(f"{concept}: path `{path}` does not exist")
        if not existing:
            problems.append(f"{concept}: no existing path cited as evidence")

        for pattern in forbidden_patterns(cell(forbidden_column(columns))):
            try:
                re.compile(pattern)
            except re.error as exc:
                problems.append(f"{concept}: forbidden form `re:{pattern}` is not a valid regex: {exc}")

        definition = cell(columns["single definition"])
        if definition.lower().startswith("none"):
            if not cell(columns["status"]).strip(" -—"):
                problems.append(f"{concept}: no single definition and no status naming where it will come from")
            continue
        tokens = TOKEN.findall(definition)
        paths = [p for p in (path_of(t, repo) for t in tokens) if p and os.path.isfile(located(repo, p) or "")]
        if not paths:
            problems.append(f"{concept}: the single definition cites no existing file")
            continue
        texts = []
        for path in paths:
            with open(located(repo, path), encoding="utf-8") as handle:
                texts.append(handle.read())
        for token in tokens:
            if path_of(token, repo) is not None:
                continue
            symbol = token.strip().rstrip("()")
            if not any(symbol in text for text in texts):
                problems.append(f"{concept}: symbol `{symbol}` not found in {', '.join(paths)}")
    return problems


def forbidden_column(columns: dict[str, int]) -> int | None:
    return next((i for name, i in columns.items() if name.startswith("forbidden")), None)


def forbidden_patterns(cell: str, prefix: str = "re:") -> list[str]:
    """The `re:` patterns (or, with `prefix="in:"`, the file globs) of a Forbidden form cell."""
    return [t.strip()[len(prefix):] for t in TOKEN.findall(cell) if t.strip().startswith(prefix)]


def under_source(pathspecs: list[str], prefix: str) -> list[str] | None:
    """The workspace pathspecs as pathspecs of the source repository at `prefix`; None when they leave it out."""
    scopes, excludes = [], []
    for spec in pathspecs:
        exclude = spec.startswith(":(exclude)")
        path = os.path.normpath(spec.removeprefix(":(exclude)")).replace(os.sep, "/")
        if path == "." or (prefix + "/").startswith(path + "/"):
            inner = "."
        elif path.startswith(prefix + "/"):
            inner = path[len(prefix) + 1:]
        else:
            continue
        if exclude and inner == ".":
            return None
        (excludes if exclude else scopes).append((":(exclude)" if exclude else "") + inner)
    if pathspecs and not scopes:
        return None
    return scopes + excludes


def searched(repo: str, pathspecs: list[str], base: str | None) -> tuple[list[str], dict[str, set[int]] | None]:
    """The files of the search scopes, workspace-relative, and with `base` the added line numbers of each file changed
    since it. In a wrapper project the product code is in a repository of its own: it is searched too, and `base` is a
    revision of that repository, so then only its files are compared."""
    def one(root: str, specs: list[str], prefix: str) -> tuple[list[str], dict[str, set[int]] | None]:
        files = [prefix + p for p in git_read.paths(root, "ls-files", "--cached", "--others", "--exclude-standard",
                                                    "--", *specs)]
        if base is None:
            return files, None
        return files, {prefix + p: set(lines) for p, lines in git_read.added(root, base, pathspecs=specs).lines.items()}

    source = quality_profile.source_root(repo)
    tops = [git_read.text(where, "rev-parse", "--show-toplevel").strip() for where in (repo, source)]
    if tops[0] == tops[1]:
        return one(repo, pathspecs, "")
    prefix = os.path.relpath(source, repo).replace(os.sep, "/")
    inner = under_source(pathspecs, prefix)
    files, scope = one(source, inner, prefix + "/") if inner is not None else ([], {} if base else None)
    if base is None:
        files += one(repo, pathspecs, "")[0]
    return files, scope


def forbidden(header: list[str], rows: list[list[str]], repo: str, pathspecs: list[str],
              base: str | None) -> list[str]:
    """One line per match of a row's Forbidden form outside its allowed paths."""
    columns = {name.lower(): index for index, name in enumerate(header)}
    column = forbidden_column(columns)
    if column is None:
        return []
    files, scope = searched(repo, pathspecs, base)
    source = os.path.relpath(quality_profile.source_root(repo), repo).replace(os.sep, "/") + "/"
    out: list[str] = []
    for row in rows:
        cell = row[column] if column < len(row) else ""
        patterns = [re.compile(p) for p in forbidden_patterns(cell)]
        if not patterns:
            continue
        concept = row[columns["concept"]] if columns.get("concept", 0) < len(row) else "<empty concept>"
        definition = row[columns["single definition"]] if columns.get("single definition", 0) < len(row) else ""
        allowed = [p.rstrip("/") for p in (path_of(t, repo) for t in TOKEN.findall(definition + " " + cell)) if p]
        globs = forbidden_patterns(cell, "in:")
        for rel in sorted(set(files)):
            names = (rel, rel.removeprefix(source))  # a path or glob may leave out the wrapper prefix
            if any(n == a or n.startswith(a + "/") for a in allowed for n in names):
                continue
            keep = [g for g in globs if not g.startswith("!")]
            if keep and not any(fnmatch.fnmatch(n, g) for g in keep for n in names):
                continue
            if any(fnmatch.fnmatch(n, g[1:]) for g in globs if g.startswith("!") for n in names):
                continue
            if scope is not None and rel not in scope:
                continue
            for number, line in enumerate(git_read.file_lines(os.path.join(repo, rel)) or [], 1):
                if any(p.search(line) for p in patterns):
                    tag = ""
                    if scope is not None:
                        tag = "added " if number in scope[rel] else "kept "
                    out.append(f"{rel}:{number} {tag}{concept} | {line.strip()[:160]}")
    return out


def registry_symbols(header: list[str], rows: list[list[str]]) -> dict[str, tuple[str, set[str]]]:
    """Each symbol of a Single definition cell (a backticked token that is not a path, at least 4 characters) with its
    concept and all the symbols of that concept."""
    columns = {name.lower(): index for index, name in enumerate(header)}
    out: dict[str, tuple[str, set[str]]] = {}
    if "concept" not in columns or "single definition" not in columns:
        return out
    for row in rows:
        if columns["single definition"] >= len(row):
            continue
        concept = row[columns["concept"]].strip()
        symbols = {t.strip().rstrip("()") for t in TOKEN.findall(row[columns["single definition"]])
                   if path_of(t) is None and len(t.strip().rstrip("()")) >= 4
                   and not re.fullmatch(r"[a-z]+", t.strip().rstrip("()"))}  # a plain word (`order`) is no symbol
        for symbol in symbols:
            out.setdefault(symbol, (concept, symbols))
    return out


def plan_rows(plan_path: str, title: str = "reuse map") -> list[tuple[int, list[str], list[str]]]:
    """(line, header cells, cells) of the rows of the plan's table under the heading `title` (header and separator skipped)."""
    with open(plan_path, encoding="utf-8") as handle:
        lines = handle.read().splitlines()
    out: list[tuple[int, list[str], list[str]]] = []
    inside, header = False, None
    for number, line in enumerate(lines, 1):
        text = line.strip()
        if text.startswith("#"):
            if inside and (header is not None or text.startswith("## ")):
                break
            inside = text.lstrip("#").strip().lower().startswith(title)
            continue
        if not inside or not text.startswith("|"):
            continue
        cells = [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", text.strip("|"))]
        if header is None:
            header = cells
        elif not set("".join(cells)) <= set("-: "):
            out.append((number, header, cells))
    return out


USER_ANSWER = re.compile(r"(?i)(?:^|[.;]\s*)user:\s*\S")
SEAM_DECISION = re.compile(r"(?i)^[\s`*_]*(?:seam task|seam first|reuse|registration seam|consolidated|extracted)\b"
                           r"(?![^.;]*\b(?:not possible|impossible|later|follow-up)\b)")
NOT_EXTENDED = re.compile(r"(?i)\bnot (?:extended|edited|copied|touched)\b|\bnot a new copy\b|\bno new copy\b"
                          r"|\boutside the cop(?:y|ied) lines\b|\b(?:leaves|left|stays?) [^;.]*\bunchanged\b")
KEPT = re.compile(r"(?i)\baccept|\bkeep|\bkept\b|\bby design\b|\bdeliberate\b|\bexception\b")
NUMBER_WORDS = {w: n for n, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve".split())}


def user_answered(plan_path: str) -> bool:
    """True when the plan's `history.md` records an answer given at the plan's HARD GATE (`_approval.md`)."""
    history = os.path.join(os.path.dirname(os.path.abspath(plan_path)), "history.md")
    try:
        with open(history, encoding="utf-8") as handle:
            return re.search(r"\(/(?:frg:)?plan HARD GATE,", handle.read()) is not None
    except OSError:
        return False


def copy_count(cell: str) -> int:
    """The copies a Copies cell states: `N copies` or `copies=N` first, a sum for `a + b`, else its largest number."""
    stated = re.search(r"(?i)\b(\d+|" + "|".join(NUMBER_WORDS) + r")\s+(?:\w+\s+)?cop(?:y|ies)\b|copies=(\d+)", cell)
    if stated:
        token = (stated.group(1) or stated.group(2)).lower()
        return int(token) if token.isdigit() else NUMBER_WORDS[token]
    numbers = [int(n) for n in re.findall(r"\d+", cell)] + [NUMBER_WORDS[w] for w in re.findall(
        r"(?i)\b(" + "|".join(NUMBER_WORDS) + r")\b", cell.lower())]
    if re.search(r"\d+\s*\w*\s*\+\s*\d+", cell):
        return sum(int(n) for n in re.findall(r"\d+", cell))
    return max(numbers, default=0)


def copies_kept(plan_path: str) -> list[str]:
    """One line per "Copies and Hubs" row that keeps 2 or more copies the plan touches without a seam or a user's answer."""
    answered = user_answered(plan_path)
    out: list[str] = []
    for number, head, cells in plan_rows(plan_path, "copies and hubs"):
        names = [h.lower() for h in head]
        count_i = next((i for i, h in enumerate(names) if h.startswith("copies")), None)
        touched_i = next((i for i, h in enumerate(names) if h.startswith("touched")), None)
        if count_i is None or count_i >= len(cells) or len(cells) < 2:
            continue
        decision = cells[-1]
        count = copy_count(cells[count_i])
        touched = cells[touched_i].strip(" `*") if touched_i is not None and touched_i < len(cells) else ""
        untouched = NOT_EXTENDED.search(decision) and not KEPT.search(decision)
        if re.match(r"(?i)[\s`*]*(?:new-)?hub\b", cells[0]) or count < 2 or touched in ("", "-", "—") \
                or SEAM_DECISION.match(decision) or untouched or (answered and USER_ANSWER.search(decision)):
            continue
        out.append(f"{os.path.relpath(plan_path)}:{number} {cells[0][:80]} | {count} copies kept; "
                   f"decision: {' '.join(decision.split())[:160]}")
    return out


def rejects(decision: str, symbol: str) -> bool:
    """True when every mention of `symbol` in `decision` turns it down ("not `X`", "instead of `X`", "`X` is not reused")."""
    sym = r"`?" + re.escape(symbol) + r"(?:\(\))?`?"
    mentions = list(re.finditer(r"(?<![\w.])" + sym + r"(?![\w])", decision))
    if not mentions:
        return False
    before = re.compile(r"(?i)\b(?:not|instead of|rather than|without)\s+(?:the\s+|a\s+)?$")
    after = re.compile(r"(?i)^\s*(?:is|are|was)\s+(?:not|rejected|declined)\b")
    return all(before.search(decision[:m.start()]) or after.search(decision[m.end():]) for m in mentions)


def plan_passes(header: list[str], rows: list[list[str]], plan_path: str) -> list[str]:
    """One line per Reuse Map row whose Hits name a registered symbol that its Decision does not use."""
    symbols = registry_symbols(header, rows)
    answered = user_answered(plan_path)
    concepts = sorted({concept for concept, _family in symbols.values()}, key=len, reverse=True)
    out: list[str] = []
    for number, head, cells in plan_rows(plan_path):
        names = [h.lower() for h in head]
        hits_i = next((i for i, h in enumerate(names) if h.startswith("hits")), None)
        if hits_i is None or hits_i >= len(cells):
            continue
        decision = cells[-1]
        if answered and USER_ANSWER.search(decision):
            continue  # the user answered this row at the HARD GATE
        hits = cells[hits_i]
        reg_i = next((i for i, h in enumerate(names) if "registry" in h), None)
        reg = cells[reg_i] if reg_i is not None and reg_i < len(cells) - 1 else ""
        if reg and re.search(r"(?i)\bnot (?:this|the same|that)\b|\b(?:another|different|other) concept\b", reg):
            named = [c for c in concepts if c.lower() in reg.lower()]
            if named:  # the plan names a registered concept and declares it not this one
                out.append(f"{os.path.relpath(plan_path)}:{number} {cells[0][:80]} | registered concept ({named[0]}) "
                           f"named as not this one: {' '.join(reg.split())[:80]}; decision: {' '.join(decision.split())[:120]}")
                continue
        elif reg:
            decision = decision + " " + reg  # the row extends the registry row it names
        rejected = next(((symbol, concept) for symbol, (concept, _family) in sorted(symbols.items())
                         if rejects(cells[-1], symbol)), None)
        if rejected:  # the decision names a registered definition only to turn it down
            out.append(f"{os.path.relpath(plan_path)}:{number} {cells[0][:80]} | registered `{rejected[0]}` ({rejected[1]}) "
                       f"turned down; decision: {' '.join(cells[-1].split())[:160]}")
            continue
        for symbol, (concept, family) in sorted(symbols.items()):
            if not re.search(r"(?<![\w.])" + re.escape(symbol) + r"(?![\w])", hits):
                continue
            if any(re.search(r"(?<![\w.])" + re.escape(f) + r"(?![\w])", decision) for f in family) \
                    or concept.lower() in decision.lower():
                continue
            out.append(f"{os.path.relpath(plan_path)}:{number} {cells[0][:80]} | registered `{symbol}` ({concept}) "
                       f"in the hits; decision: {' '.join(decision.split())[:160]}")
            break
    return out


def lookup(header: list[str], rows: list[list[str]], pattern: str | None) -> list[str]:
    """Return the lookup lines: `<concept> | <kind>` per row when `pattern` is None, else the matching rows in full.

    Raises re.error when `pattern` is not a valid regular expression.
    """
    names = [name.lower() for name in header]
    concept = names.index("concept") if "concept" in names else 0
    kind = names.index("kind") if "kind" in names else None
    if pattern is None:
        return [f"{row[concept]} | {row[kind] if kind is not None and kind < len(row) else ''}".rstrip(" |")
                for row in rows if concept < len(row)]
    wanted = re.compile(pattern, re.IGNORECASE)
    head = "| " + " | ".join(header) + " |"
    hits = ["| " + " | ".join(row) + " |" for row in rows if concept < len(row) and wanted.search(row[concept])]
    return [head, *hits] if hits else []


def run_plan(profile_path: str, plan: str) -> int:
    """`--plan`: the Reuse Map rows that pass over a registered definition, then the copy rows; exit 1 when any is listed."""
    if not os.path.isfile(plan):
        print(f"canonical-sources: no plan at {plan}", file=sys.stderr)
        return 2
    header: list[str] = []
    rows: list[list[str]] = []
    note = ""
    try:
        profile = quality_profile.load_valid(profile_path, "canonicalSources", "searchScopes", "generatedDirs")
        section = profile.get("canonicalSources")
        if section is None or quality_profile.is_unset("canonicalSources", section):
            note = "; no registry (canonicalSources is unset)"
        else:
            repo = os.path.dirname(os.path.dirname(os.path.abspath(profile_path)))
            with open(os.path.join(repo, section["doc"]), encoding="utf-8") as handle:
                header, rows = parse_table(handle.read().splitlines(), section["heading"])
    except quality_profile.MissingProfile:
        note = "; no registry (no quality profile)"
    except (quality_profile.ProfileError, OSError, ValueError, KeyError) as exc:
        print(f"canonical-sources: {exc}", file=sys.stderr)
        return 2
    passes = plan_passes(header, rows, plan) if rows else []
    copies = copies_kept(plan)
    for line in passes + copies:
        print(line)
    found = len(plan_rows(plan))
    tail = "" if found else "; the plan has no Reuse Map table"
    print(f"canonical-sources: {len(passes)} Reuse Map row(s) of {found} pass over a registered definition{note}{tail}; "
          f"{len(copies)} Copies and Hubs row(s) keep copies")
    return 1 if passes or copies else 0


def run(profile_path: str, concepts: bool = False, pattern: str | None = None, forbid: bool = False,
        base: str | None = None, plan: str | None = None) -> int:
    """Check the registry named by the profile, or print a lookup (`concepts`, `pattern`); return the exit code."""
    if plan is not None:
        return run_plan(profile_path, plan)
    try:
        profile = quality_profile.load_valid(profile_path, "canonicalSources", "searchScopes", "generatedDirs")
        section = profile.get("canonicalSources")
        if section is None or quality_profile.is_unset("canonicalSources", section):
            print("canonical-sources: canonicalSources is unset in the binding; no registry to check or look up")
            return 0
        repo = os.path.dirname(os.path.dirname(os.path.abspath(profile_path)))
        with open(os.path.join(repo, section["doc"]), encoding="utf-8") as handle:
            header, rows = parse_table(handle.read().splitlines(), section["heading"])
    except quality_profile.MissingProfile:
        print(f"canonical-sources: {quality_profile.MISSING}")
        return 0
    except (quality_profile.ProfileError, OSError, ValueError, KeyError) as exc:
        print(f"canonical-sources: {exc}", file=sys.stderr)
        return 2
    if forbid:
        try:
            lines = forbidden(header, rows, repo, quality_profile.search_pathspecs(profile, repo), base)
        except re.error as exc:
            print(f"canonical-sources: invalid forbidden form: {exc}", file=sys.stderr)
            return 2
        except (git_read.GitError, quality_profile.ProfileError, OSError) as exc:
            print(f"canonical-sources: {exc}", file=sys.stderr)
            return 2
        for line in lines:
            print(line)
        with_form = 0
        column = forbidden_column({name.lower(): i for i, name in enumerate(header)})
        if column is not None:
            with_form = sum(1 for row in rows if column < len(row) and forbidden_patterns(row[column]))
        where = f" in the files changed since {base}" if base else ""
        print(f"canonical-sources: forbidden forms: {len(lines)} match(es){where}; {with_form} of {len(rows)} rows have a form")
        return 1 if lines else 0
    if concepts or pattern is not None:
        try:
            lines = lookup(header, rows, pattern)
        except re.error as exc:
            print(f"canonical-sources: invalid regex: {exc}", file=sys.stderr)
            return 2
        print("\n".join(lines) if lines else "canonical-sources: no matching row")
        return 0
    problems = check(header, rows, repo)
    for problem in problems:
        print(f"canonical-sources: {problem}")
    if problems:
        return 1
    kinds = {kind: 0 for kind in KINDS}
    for row in rows:
        kinds[row[[h.lower() for h in header].index("kind")].strip("` ").lower()] += 1
    summary = ", ".join(f"{kind} {count}" for kind, count in kinds.items() if count) or "empty registry, rows come on evidence"
    print(f"canonical-sources: ok ({len(rows)} rows: {summary})")
    return 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--profile", default=quality_profile.DEFAULT_PROFILE)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--concepts", action="store_true", help="print `<concept> | <kind>` per row")
    mode.add_argument("--rows", metavar="REGEX", help="print the rows whose concept matches (case-insensitive)")
    mode.add_argument("--forbidden", action="store_true", help="grep the search scopes for the rows' Forbidden forms")
    mode.add_argument("--plan", metavar="PLAN", help="list the plan's Reuse Map rows that pass over a registered "
                      "definition and its Copies and Hubs rows that keep copies")
    parser.add_argument("--base", metavar="REV", help="with --forbidden: only the lines added since REV")
    args = parser.parse_args(argv)
    if args.base and not args.forbidden:
        parser.error("--base needs --forbidden")
    return run(args.profile, concepts=args.concepts, pattern=args.rows, forbid=args.forbidden, base=args.base,
               plan=args.plan)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
