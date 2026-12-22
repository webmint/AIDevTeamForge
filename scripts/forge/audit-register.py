#!/usr/bin/env python3
"""Audit findings register: what `/frg:audit` found, kept across audits and developers.

Two kinds of record live in `audits/register/`, split by the age of the code (as "clean as you code" tools do: only
new code may block; old problems are fixed when the code is touched anyway):
- **New code** (the quoted line was written on or after the reference date, by `git blame` author time; an
  uncommitted line is new): one file per Critical or High finding, `<id>.md`, where `<id>` is the first 10 hex digits
  of the SHA-1 of the finding's path, rule and quote. A stable rule id (`rules` lists them) and one path form make
  the same finding found by two developers the same file, as a SARIF fingerprint does.
- **Old code** (debt, a baseline like a static analyser's): one file per source file, `debt-<hash of path>.md`,
  holding a snapshot per audit of the file's old-code Critical and High counts and rules. Debt never blocks.

A file is a header and an event log, one line per event, only ever appended:

    # <id>: <title>                       # debt: <path>
    Severity: High                        File: <path>
    Rule: naming-lie
    File: <path>                          - debt 2026-12-22 audits/2026-12-22-audit.md critical=1 high=2 rules=dead-code
    Quote: <one verbatim line>
    Pattern: <the agent's pattern name>

    - seen 2026-12-22 audits/2026-12-22-audit.md
    - accepted 2027-01-03 manual: <reason>
    - closed 2027-01-15 audits/2027-01-15-audit.md

State is the latest event by date (on one day: seen or debt, then accepted, then closed), never the line order, so
either direction of a merge gives the same answer, and a line a merge repeats counts once. `audits/.gitattributes`
gives the register git's built-in union merge, so appends and additions by several developers merge without
conflicts in local git (a host's web merge may ignore merge attributes: merge the base branch locally). A finding is
open (`seen`), accepted (the team will not fix it: not counted, never reopened, closed when its line goes) or closed.
A closed finding, and a debt file whose last snapshot is zero, stays `RETENTION_DAYS` before `compact` deletes it,
so a concurrent append rarely meets a modify/delete conflict (resolve one with `git rm`), and an audit that finds a
closed finding again in that time reopens it. The number of sightings is information only: it never changes a
severity.

Limits: a quote shorter than `MIN_QUOTE` characters is too common to identify a finding (report only); at most
`MAX_NEW_HIGH` new High findings per audit and `MAX_OPEN_HIGH` open High findings in all, Critical always registered
(the findings are given in rank order, so the strongest come first; the rest stay in the report).

Ages use `git blame -w -M` (whitespace changes and lines moved inside a file keep their age; a project can also
list formatting commits in `.git-blame-ignore-revs` with `blame.ignoreRevsFile`) and UTC days on both sides. The age
is the quoted line's (the longest evidence line), not necessarily the defective one's. A shallow clone is refused
unless `--since` is given. Debt counts are what each audit found: an audit that reads a file and misses its old
problem clears its debt, and the next one that finds it restores it; a second `add` with the same report keeps the
first snapshot.

Paths are tried in the source root first (`.claude/project-config.json` → `SOURCE_ROOT`), then the workspace root.

Usage:
  python3 scripts/forge/audit-register.py rules
      the rule ids a finding's `Rule:` field takes.
  python3 scripts/forge/audit-register.py compact [--date YYYY-MM-DD]
      delete records closed (or debt cleared) more than RETENTION_DAYS ago; keep the first and last 3 events.
  python3 scripts/forge/audit-register.py check --report <report> [--date YYYY-MM-DD]
      each open or accepted finding: its quote still in its file → open ones get `seen`; gone → `closed`.
      A debt file whose source file is gone gets a zero snapshot.
  python3 scripts/forge/audit-register.py add --report <report> --findings <file.json> [--read <file list>]
          [--since YYYY-MM-DD] [--date YYYY-MM-DD]
      the findings (a JSON array in rank order of objects with `severity`, `file`, `evidence`, `rule`, and optionally
      `line`, `title`, `pattern`); only Critical and High are recorded. Prints one JSON object: per finding its
      `age` (new / old / unknown: outside git, recorded as new) and its `id` or the reason it was not registered,
      and the totals. `--read` (a file
      with one path per line: the files this audit read) gives a read file with debt and no old-code finding a zero
      snapshot. `--since` is the reference date; default the day `.claude/template-version` was first committed (the
      Forge install), today when it never was.
  python3 scripts/forge/audit-register.py accept <id> --reason TEXT [--date YYYY-MM-DD]
  python3 scripts/forge/audit-register.py close <id> --reason TEXT [--date YYYY-MM-DD]
  python3 scripts/forge/audit-register.py list [--json | --open]
      the open findings (most severe and oldest first), the accepted count and the debt summary (top 10 files).
The date defaults to the one in the report's file name, else today. Exit codes: 0 done, 2 bad input.
"""
from __future__ import annotations

import argparse
import datetime
import functools
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import git_read  # noqa: E402  (sibling module; path set above)
import quality_profile  # noqa: E402

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REGISTER_DIR = os.path.join("audits", "register")
ATTRIBUTES = os.path.join("audits", ".gitattributes")
ATTRIBUTES_LINE = "register/*.md merge=union"
SEVERITIES = ("Critical", "High")
KEEP_LAST = 3
RETENTION_DAYS = 30
MIN_QUOTE = 20
MAX_NEW_HIGH = 15
MAX_OPEN_HIGH = 60
RULES = {
    # mislogic hunt (code-reviewer and every agent's checklist)
    "naming-lie": "a name promises what the body does not do",
    "comment-lie": "a comment or doc describes behaviour the code does not have",
    "control-flow": "off-by-one, inverted or unreachable condition, skipped cleanup, truthiness or operator mix-up",
    "contradiction": "two files or a config and the code that cannot both be right",
    "config": "self-contradicting config, unused or unset flag, default differing from docs",
    "error-handling": "swallowed error, success-shaped error, lost stack, wrong message",
    "validation": "validation after use, client-only check, inverted allowlist, one-sided sanitizing",
    "dead-code": "never-called code, unused import, unreachable branch, constant parameter",
    "scope-residue": "plumbing of a removed feature, a comment about a removed system",
    # structural lens
    "duplicate-derivation": "a registered concept, rule or figure derived again (S3)",
    "hand-rolled-helper": "a technical helper or idiom written again in several modules (S3)",
    "unadopted-source": "a shared definition exists while code does the same without it (S3)",
    "variation-point": "a closed set or decision spread without one owner (S4)",
    "layer-direction": "an import against the declared layers (S5)",
    "cohesion": "a unit with unrelated responsibilities, or a large unit copied across features (S5)",
    "hub-coupling": "a hub file that registers modules without a compile-time link (S5)",
    "misplaced-logic": "a figure computed away from the module that owns its data, or a bypassed seam (S5)",
    # security and tests
    "security": "a security regression or weakness",
    "untested-branch": "an untested public branch of business logic",
    "constitution": "a constitution rule broken",
    "other": "none of the above",
}
EVENT = re.compile(r"^- (seen|accepted|closed|debt) (\d{4}-\d{2}-\d{2}) (.*)$")
FIELD = re.compile(r"^(Severity|Rule|File|Quote|Pattern): (.*)$")
DATE_IN_NAME = re.compile(r"(\d{4}-\d{2}-\d{2})")
ORDER = {"seen": 0, "debt": 0, "accepted": 1, "closed": 2}
COUNTS = re.compile(r"critical=(\d+) high=(\d+)(?: rules=(\S*))?")


class InputError(Exception):
    pass


def norm(text: str) -> str:
    return " ".join(str(text).split())


def sha(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:10]


def finding_id(path: str, rule: str, quote: str) -> str:
    return sha(f"{path}\n{rule}\n{norm(quote)}")


def pick_quote(evidence: str) -> str:
    """The longest evidence line (normalized); the first of equal length."""
    best = ""
    for line in evidence.splitlines():
        line = norm(line)
        if line and line not in ("```", "...") and len(line) > len(best):
            best = line
    return best


def norm_path(repo: str, path: str) -> str:
    """One path form: relative, `/`-separated, no `./`; an absolute path under the source root or the workspace root
    is made relative to it."""
    path = norm(path)
    if os.path.isabs(path):
        for base in (quality_profile.source_root(repo), os.path.abspath(repo)):
            rel = os.path.relpath(path, base)
            if not rel.startswith(".."):
                path = rel
                break
    path = os.path.normpath(path).replace(os.sep, "/")
    # `<SOURCE_ROOT>/src/a` and `src/a` are one file, so one finding.
    return quality_profile.source_path(path, repo)


def resolve(repo: str, path: str) -> str | None:
    for base in (quality_profile.source_root(repo), repo):
        full = os.path.join(base, path)
        if os.path.isfile(full):
            return full
    return None


def utc_day(stamp: int) -> str:
    return datetime.datetime.fromtimestamp(stamp, datetime.timezone.utc).date().isoformat()


def install_date(repo: str) -> str:
    """The UTC day `.claude/template-version` was first committed (the Forge install); today when it never was or
    the workspace is not a git repository (then only uncommitted lines are new)."""
    out = git_read.try_text(repo, "log", "--diff-filter=A", "--format=%at", "--", ".claude/template-version")
    stamps = [int(token) for token in (out or "").split() if token.isdigit()]
    return utc_day(min(stamps)) if stamps else datetime.date.today().isoformat()


@functools.lru_cache(maxsize=None)
def renames(repo: str) -> tuple[tuple[str, str], ...]:
    """(old, new) of every rename in the source repository's newest 2,000 commits that rename, oldest first."""
    out = git_read.try_text(quality_profile.source_root(repo), "log", "-M", "--diff-filter=R", "--name-status", "--format=",
                            "--relative", "-n", "2000") or ""
    moves = [line.split("\t") for line in reversed(out.splitlines()) if line.startswith("R")]
    return tuple((git_read.unquote(move[1]), git_read.unquote(move[2])) for move in moves if len(move) == 3)


def renamed_to(repo: str, path: str) -> str | None:
    """Where the file at `path` lives now, when git recorded it as renamed (also more than once); None otherwise."""
    current = path
    for old, new in renames(repo):
        if old == current:
            current = new
    return current if current != path and resolve(repo, current) else None


def shallow(repo: str) -> bool:
    for where in {repo, quality_profile.source_root(repo)}:
        if (git_read.try_text(where, "rev-parse", "--is-shallow-repository") or "").strip() == "true":
            return True
    return False


def quote_line(full: str, quote: str, hint: int | None) -> int | None:
    with open(full, encoding="utf-8", errors="replace") as handle:
        hits = [n for n, line in enumerate(handle, 1) if quote in norm(line)]
    if not hits:
        return None
    return min(hits, key=lambda n: abs(n - hint)) if hint else hits[0]


def line_age(full: str, quote: str, hint: int | None, since: str) -> str:
    """new / old / unknown: the author date of the quoted line (git blame) against `since`."""
    number = quote_line(full, quote, hint)
    if number is None:
        return "unknown"
    where, name = os.path.split(full)
    out = git_read.blame(where, "--porcelain", "-w", "-M", "-L", f"{number},{number}", "--", name)
    if out is None:  # an untracked file in a work tree is new code; otherwise (outside git, a failed blame) unknown
        inside = (git_read.try_text(where, "rev-parse", "--is-inside-work-tree") or "").strip() == "true"
        tracked = git_read.try_text(where, "ls-files", "--error-unmatch", "--", name) is not None
        return "new" if inside and not tracked else "unknown"
    first = out.split("\n", 1)[0].split()
    if first and set(first[0]) == {"0"}:
        return "new"
    match = re.search(r"^author-time (\d+)$", out, re.M)
    if not match:
        return "unknown"
    return "new" if utc_day(int(match.group(1))) >= since else "old"


class Record:
    def __init__(self, path: str, text: str):
        self.path = path
        self.id = os.path.splitext(os.path.basename(path))[0]
        self.debt = self.id.startswith("debt-")
        self.title = ""
        self.fields: dict[str, str] = {}
        self.events: list[tuple[str, str, str]] = []
        for line in text.splitlines():
            if line.startswith("# ") and not self.title:
                self.title = line[2:].split(": ", 1)[-1].strip()
            match = FIELD.match(line)
            if match and match.group(1) not in self.fields:
                self.fields[match.group(1)] = match.group(2).strip()
            match = EVENT.match(line)
            if match and match.groups() not in self.events:
                self.events.append(match.groups())
        self.events.sort(key=lambda e: (e[1], ORDER[e[0]], e[2]))

    @property
    def state(self) -> str:
        if self.debt:
            counts = self.counts()
            return "debt" if counts and (counts[0] or counts[1]) else "cleared"
        if not self.events:
            return "open"
        kind = self.events[-1][0]
        return {"seen": "open", "accepted": "accepted", "closed": "closed"}[kind] if kind != "debt" else "open"

    def counts(self) -> tuple[int, int, str] | None:
        for kind, _, rest in reversed(self.events):
            if kind == "debt":
                match = COUNTS.search(rest)
                if match:
                    return int(match.group(1)), int(match.group(2)), match.group(3) or ""
        return None

    @property
    def file(self) -> str:
        return self.fields.get("File", "")

    @property
    def quote(self) -> str:
        return self.fields.get("Quote", "")

    def has(self, kind: str, report: str) -> bool:
        return any(k == kind and rest.split(" ", 1)[0] == report for k, _, rest in self.events)

    def append(self, kind: str, date: str, rest: str) -> None:
        with open(self.path, "a", encoding="utf-8") as handle:
            handle.write(f"- {kind} {date} {rest}\n")
        self.events.append((kind, date, rest))
        self.events.sort(key=lambda e: (e[1], ORDER[e[0]], e[2]))

    def move(self, path: str) -> None:
        """Point the record at the file's new path; its id, and so its history, stays."""
        with open(self.path, encoding="utf-8") as handle:
            text = handle.read()
        with open(self.path, "w", encoding="utf-8") as handle:
            handle.write(re.sub(r"(?m)^File: .*$", lambda _m: f"File: {path}", text, count=1))
        self.fields["File"] = path

    def reopen(self, date: str, report: str) -> None:
        """A `seen` after the last `closed`: on the same day the close would win (events sort by day), so one day later."""
        closed = max((d for k, d, _r in self.events if k == "closed"), default="")
        if date <= closed:
            date = (datetime.date.fromisoformat(closed) + datetime.timedelta(days=1)).isoformat()
        self.append("seen", date, report)


def register_dir(repo: str) -> str:
    return os.path.join(repo, REGISTER_DIR)


def records(repo: str) -> list[Record]:
    folder = register_dir(repo)
    if not os.path.isdir(folder):
        return []
    found = []
    for name in sorted(os.listdir(folder)):
        if name.endswith(".md"):
            path = os.path.join(folder, name)
            with open(path, encoding="utf-8") as handle:
                found.append(Record(path, handle.read()))
    return found


def ensure_folder(repo: str) -> None:
    os.makedirs(register_dir(repo), exist_ok=True)
    path = os.path.join(repo, ATTRIBUTES)
    lines = []
    if os.path.exists(path):
        with open(path, encoding="utf-8") as handle:
            lines = handle.read().splitlines()
    if ATTRIBUTES_LINE not in lines:
        with open(path, "a", encoding="utf-8") as handle:
            if lines and lines[-1] != "":
                handle.write("\n")
            handle.write(ATTRIBUTES_LINE + "\n")


def write_new(repo: str, name: str, lines: list[str]) -> Record:
    ensure_folder(repo)
    path = os.path.join(register_dir(repo), f"{name}.md")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")
    with open(path, encoding="utf-8") as handle:
        return Record(path, handle.read())


def check_date(date: str | None) -> str | None:
    if date is not None and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
        raise InputError(f"a date must be YYYY-MM-DD, got {date!r}")
    return date


def report_date(report: str, date: str | None) -> str:
    if check_date(date):
        return date
    match = DATE_IN_NAME.search(os.path.basename(report or ""))
    return match.group(1) if match else datetime.date.today().isoformat()


def quote_present(repo: str, record: Record) -> bool:
    full = resolve(repo, record.file)
    return bool(full and record.quote) and quote_line(full, record.quote, None) is not None


def cmd_compact(repo: str, date: str) -> list[str]:
    out = []
    today = datetime.date.fromisoformat(date)
    if os.path.isdir(register_dir(repo)):
        ensure_folder(repo)
    for record in records(repo):
        if not record.events:
            continue
        if record.state in ("closed", "cleared"):
            if (today - datetime.date.fromisoformat(record.events[-1][1])).days > RETENTION_DAYS:
                os.remove(record.path)
                out.append(f"removed {record.id} ({record.state} {record.events[-1][1]})")
            continue
        if len(record.events) > KEEP_LAST + 1:
            keep = [record.events[0]] + record.events[-KEEP_LAST:]
            with open(record.path, encoding="utf-8") as handle:
                head = [line for line in handle.read().splitlines() if not EVENT.match(line)]
            while head and head[-1] == "":
                head.pop()
            with open(record.path, "w", encoding="utf-8") as handle:
                handle.write("\n".join(head + [""] + [f"- {k} {d} {w}" for k, d, w in keep]) + "\n")
            out.append(f"trimmed {record.id} ({len(record.events)} -> {len(keep)} events)")
    return out


def cmd_check(repo: str, report: str, date: str) -> dict:
    result = {"seen": [], "closed": [], "debt_cleared": []}
    if os.path.isdir(register_dir(repo)):
        ensure_folder(repo)
    for record in records(repo):
        if record.debt:
            if record.state == "debt" and resolve(repo, record.file) is None:
                record.append("debt", date, f"{report} critical=0 high=0 rules= file removed")
                result["debt_cleared"].append(record.id)
            continue
        if record.state not in ("open", "accepted"):
            continue
        if resolve(repo, record.file) is None:
            moved = renamed_to(repo, norm_path(repo, record.file))
            if moved:
                record.move(moved)
        if quote_present(repo, record):
            if record.state == "open" and not record.has("seen", report):
                record.append("seen", date, report)
            if record.state == "open":
                result["seen"].append(record.id)
        else:
            record.append("closed", date, report)
            result["closed"].append(record.id)
    return result


def load_findings(path: str) -> list[dict]:
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError) as exc:
        raise InputError(f"cannot read findings {path}: {exc}") from exc
    if not isinstance(data, list) or not all(isinstance(item, dict) for item in data):
        raise InputError("findings must be a JSON array of objects")
    for item in data:
        for key in ("severity", "file", "evidence"):
            if not isinstance(item.get(key), str) or not item[key].strip():
                raise InputError(f"a finding lacks {key!r}: {json.dumps(item)[:120]}")
    return data


def cmd_add(repo: str, report: str, date: str, findings: list[dict], since: str,
            read: list[str] | None = None) -> dict:
    known = {r.id: r for r in records(repo)}
    out = {"findings": [], "new": 0, "seen": 0, "reopened": 0, "accepted": 0, "debt_files": 0,
           "not_registered": {"below High": 0, "short quote": 0, "limit": 0, "file not found": 0}}
    new_high = sum(1 for r in known.values() if not r.debt and r.fields.get("Severity") == "High"
                   and r.events and r.events[0][0] == "seen" and r.events[0][2] == report)
    open_high = sum(1 for r in known.values() if not r.debt and r.state == "open"
                    and r.fields.get("Severity") == "High")
    debt: dict[str, list[int | set]] = {}
    for item in findings:
        severity = item["severity"].strip()
        row: dict = {"file": item["file"]}
        out["findings"].append(row)
        if severity not in SEVERITIES:
            row["not_registered"] = "below High"
            out["not_registered"]["below High"] += 1
            continue
        path = norm_path(repo, item["file"])
        rule = norm(item.get("rule") or "other").lower()
        rule = rule if rule in RULES else "other"
        quote = pick_quote(item["evidence"])
        full = resolve(repo, path)
        if full is None:
            row["not_registered"] = "file not found"
            out["not_registered"]["file not found"] += 1
            continue
        hint = item.get("line") if isinstance(item.get("line"), int) else None
        age = line_age(full, quote, hint, since) if quote else "unknown"
        row["age"] = age
        if age == "old":
            counts = debt.setdefault(path, [0, 0, set()])
            counts[0 if severity == "Critical" else 1] += 1
            counts[2].add(rule)
            row["id"] = f"debt-{sha(path)}"
            continue
        if len(quote) < MIN_QUOTE:
            row["not_registered"] = "short quote"
            out["not_registered"]["short quote"] += 1
            continue
        fid = finding_id(path, rule, quote)
        match = known.get(fid) or next((r for r in known.values() if not r.debt and norm_path(repo, r.file) == path
                                        and r.fields.get("Rule") == rule and r.quote == norm(quote)), None)
        if match is None:
            evidence = [norm(line) for line in item["evidence"].splitlines()]
            match = next((r for r in known.values() if not r.debt and r.state in ("open", "accepted") and norm_path(repo, r.file) == path
                          and r.fields.get("Rule") == rule and len(r.quote) >= MIN_QUOTE
                          and any(r.quote in line for line in evidence)), None)
        if match is not None:
            row["id"] = match.id
            if match.state == "accepted":
                out["accepted"] += 1
            elif match.state == "closed":
                match.reopen(date, report)
                out["reopened"] += 1
                if match.fields.get("Severity") == "High":
                    open_high += 1
            else:
                if not match.has("seen", report):
                    match.append("seen", date, report)
                out["seen"] += 1
            continue
        if severity == "High" and (new_high >= MAX_NEW_HIGH or open_high >= MAX_OPEN_HIGH):
            row["not_registered"] = "limit"
            out["not_registered"]["limit"] += 1
            continue
        title = norm(item.get("title") or item.get("pattern") or quote)[:120]
        lines = [f"# {fid}: {title}", f"Severity: {severity}", f"Rule: {rule}", f"File: {path}", f"Quote: {quote}"]
        if item.get("pattern"):
            lines.append(f"Pattern: {norm(item['pattern'])}")
        known[fid] = write_new(repo, fid, lines + ["", f"- seen {date} {report}"])
        row["id"] = fid
        out["new"] += 1
        if severity == "High":
            new_high += 1
            open_high += 1
    for path in sorted(set(debt) | {norm_path(repo, p) for p in (read or []) if p.strip()}):
        name = f"debt-{sha(path)}"
        record = known.get(name)
        critical, high, rules = debt.get(path, [0, 0, set()])
        if record is None and not (critical or high):
            continue
        if record is None:
            record = write_new(repo, name, [f"# debt: {path}", f"File: {path}"])
        if record.has("debt", report):
            continue
        if not (critical or high) and record.state == "cleared":
            continue
        record.append("debt", date, f"{report} critical={critical} high={high} rules={','.join(sorted(rules))}")
        out["debt_files"] += 1
    return out


def set_state(repo: str, fid: str, kind: str, reason: str, date: str) -> str:
    record = next((r for r in records(repo) if r.id == fid and not r.debt), None)
    if record is None:
        raise InputError(f"no register finding {fid}")
    if record.state in ("closed", kind):
        return f"{fid} is already {record.state}"
    record.append(kind, date, f"manual: {norm(reason)}")
    return f"{kind} {fid}"


def summary(repo: str) -> dict:
    rows, accepted, debt = [], 0, []
    for record in records(repo):
        if record.debt:
            counts = record.counts()
            if record.state == "debt" and counts:
                debt.append({"file": record.file, "critical": counts[0], "high": counts[1],
                             "rules": counts[2], "as_of": record.events[-1][1]})
            continue
        if record.state == "accepted":
            accepted += 1
        if record.state != "open":
            continue
        seen = [d for k, d, _ in record.events if k == "seen"]
        rows.append({"id": record.id, "severity": record.fields.get("Severity", ""), "rule": record.fields.get("Rule", ""),
                     "file": record.file, "title": record.title, "first_seen": seen[0] if seen else "",
                     "last_seen": seen[-1] if seen else "", "times_seen": len(seen)})
    rows.sort(key=lambda r: (SEVERITIES.index(r["severity"]) if r["severity"] in SEVERITIES else 9,
                             r["first_seen"], r["id"]))
    debt.sort(key=lambda d: (-d["critical"], -d["high"], d["file"]))
    return {"open": rows, "accepted": accepted,
            "debt": {"files": len(debt), "critical": sum(d["critical"] for d in debt),
                     "high": sum(d["high"] for d in debt), "top": debt[:10]}}


def print_open(data: dict) -> None:
    print("| Id | Severity | Rule | File | Finding |\n|---|---|---|---|---|")
    for r in data["open"]:
        print(f"| {r['id']} | {r['severity']} | {r['rule']} | {r['file']} | {r['title']} |")


def print_summary(data: dict) -> None:
    print("| Id | Severity | Rule | File | Finding | First seen | Last seen | Times seen |")
    print("|---|---|---|---|---|---|---|---:|")
    for r in data["open"]:
        print(f"| {r['id']} | {r['severity']} | {r['rule']} | {r['file']} | {r['title']} | {r['first_seen']} | "
              f"{r['last_seen']} | {r['times_seen']} |")
    if not data["open"]:
        print("| - | - | - | - | no open findings | - | - | 0 |")
    d = data["debt"]
    print(f"\nAccepted: {data['accepted']}. Old-code debt: {d['critical']} Critical, {d['high']} High in "
          f"{d['files']} files (never blocks).")
    if d["top"]:
        print("\n| File | Critical | High | Rules | As of |\n|---|---:|---:|---|---|")
        for t in d["top"]:
            print(f"| {t['file']} | {t['critical']} | {t['high']} | {t['rules']} | {t['as_of']} |")


def main(argv: list[str] | None = None, repo: str = REPO) -> int:
    parser = argparse.ArgumentParser(description="Audit findings register (see the module docstring).")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("rules")
    p = sub.add_parser("compact")
    p.add_argument("--date")
    p = sub.add_parser("check")
    p.add_argument("--report", required=True)
    p.add_argument("--date")
    p = sub.add_parser("add")
    p.add_argument("--report", required=True)
    p.add_argument("--findings", required=True)
    p.add_argument("--read")
    p.add_argument("--since")
    p.add_argument("--date")
    for name in ("accept", "close"):
        p = sub.add_parser(name)
        p.add_argument("id")
        p.add_argument("--reason", required=True)
        p.add_argument("--date")
    p = sub.add_parser("list")
    p.add_argument("--json", action="store_true")
    p.add_argument("--open", action="store_true", help="the open findings only (the agents' known list)")
    args = parser.parse_args(argv)
    try:
        if args.cmd == "rules":
            for rule, meaning in RULES.items():
                print(f"{rule}: {meaning}")
        elif args.cmd == "compact":
            for line in cmd_compact(repo, report_date("", args.date)):
                print(line)
        elif args.cmd == "check":
            result = cmd_check(repo, args.report, report_date(args.report, args.date))
            print(f"seen again: {len(result['seen'])}; closed: {len(result['closed'])}"
                  + (f" ({', '.join(result['closed'])})" if result["closed"] else "")
                  + f"; debt files cleared: {len(result['debt_cleared'])}")
        elif args.cmd == "add":
            read = None
            if args.read:
                try:
                    with open(args.read, encoding="utf-8") as handle:
                        read = handle.read().splitlines()
                except OSError as exc:
                    raise InputError(f"cannot read {args.read}: {exc}") from exc
            since = check_date(args.since)
            if since is None:
                if shallow(repo):
                    raise InputError("a shallow clone dates every old line at its boundary commit: run "
                                     "`git fetch --unshallow`, or pass --since YYYY-MM-DD")
                since = install_date(repo)
                if git_read.try_text(repo, "log", "-1", "--format=%H", "--", ".claude/template-version") in (None, "", "\n"):
                    print("audit-register: the install is not in this repository's history, so only lines not committed "
                          f"before today ({since}) count as new code; pass --since YYYY-MM-DD for another day", file=sys.stderr)
            print(json.dumps(cmd_add(repo, args.report, report_date(args.report, args.date),
                                     load_findings(args.findings), since, read), indent=1))
        elif args.cmd in ("accept", "close"):
            kind = "accepted" if args.cmd == "accept" else "closed"
            print(set_state(repo, args.id, kind, args.reason, report_date("", args.date)))
        elif args.cmd == "list":
            data = summary(repo)
            if args.json:
                print(json.dumps(data, indent=1))
            elif args.open:
                print_open(data)
            else:
                print_summary(data)
    except (InputError, quality_profile.ProfileError) as exc:
        print(f"audit-register: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
