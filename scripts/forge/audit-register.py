#!/usr/bin/env python3
"""Audit findings register: the open findings of `/frg:audit`, kept across audits and developers.

Layout: `audits/register/<id>.md`, one file per finding. `<id>` is the first 10 hex digits of the SHA-1 of the
finding's path and quote (both whitespace-normalized), so the same finding found by two developers is the same file.
A file holds a header and an event log:

    # <id>: <title>
    Severity: Critical | High
    File: <path, as the audit reported it>
    Quote: <one verbatim line of the evidence>
    Pattern: <pattern name>

    - seen 2026-12-22 audits/2026-12-22-audit.md
    - closed 2027-01-15 audits/2027-01-15-audit.md

The state of a finding is its latest event by date (`closed` wins a tie): `seen` is open, `closed` is closed. A
merge may put the lines in any order, so the order never decides. Events are only appended, and
`audits/.gitattributes` gives the register git's built-in union merge, so two developers who append to the same
file, or add the same finding, merge without a conflict (a host's web merge may ignore merge attributes: merge
locally). When a merge leaves a header field twice, the first wins; an event line repeated by a merge counts once.
A closed finding stays for `RETENTION_DAYS` before `compact` deletes it, so a developer who still appends to it
rarely meets a modify/delete conflict (resolve one with `git rm audits/register/<id>.md`), and an audit that finds
it again in that time reopens it. The number of sightings is information only: it never changes a severity.
A quote shorter than `MIN_QUOTE` characters (`}`, `return null;`) is too common to identify a finding: such a
finding is not registered and stays in the report only.

Paths are tried in the source root first (`.claude/project-config.json` → `SOURCE_ROOT`), then the workspace root,
as `/frg:audit` validates its findings.

Usage:
  python3 scripts/forge/audit-register.py compact [--date YYYY-MM-DD]
      delete the findings closed more than RETENTION_DAYS before the date (default today); keep the first and the
      last 3 events of the others.
  python3 scripts/forge/audit-register.py check --report audits/YYYY-MM-DD-audit.md [--date YYYY-MM-DD]
      each open finding: its quote still in its file → `seen`; the quote or the file gone → `closed`.
  python3 scripts/forge/audit-register.py add --report <report> --findings <file.json> [--date YYYY-MM-DD]
      the findings (a JSON array of objects with `severity`, `file`, `evidence`, and optionally `title`, `pattern`);
      only Critical and High are registered. A finding already registered (the same id, or an open finding of the
      same file whose quote occurs in the evidence) gets one `seen` per report, reopening it when it was closed;
      any other gets a new file.
  python3 scripts/forge/audit-register.py close <id> --reason TEXT [--date YYYY-MM-DD]
      close a finding by hand (a fix that left the quoted line unchanged).
  python3 scripts/forge/audit-register.py list [--json]
      the open findings, most severe and oldest first.
The date defaults to the one in the report's file name, else today. Exit codes: 0 done, 2 bad input.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REGISTER_DIR = os.path.join("audits", "register")
ATTRIBUTES = os.path.join("audits", ".gitattributes")
ATTRIBUTES_LINE = "register/*.md merge=union"
SEVERITIES = ("Critical", "High")
KEEP_LAST = 3
RETENTION_DAYS = 30
MIN_QUOTE = 20
EVENT = re.compile(r"^- (seen|closed) (\d{4}-\d{2}-\d{2}) (.*)$")
FIELD = re.compile(r"^(Severity|File|Quote|Pattern): (.*)$")
DATE_IN_NAME = re.compile(r"(\d{4}-\d{2}-\d{2})")


class InputError(Exception):
    pass


def norm(text: str) -> str:
    return " ".join(text.split())


def finding_id(path: str, quote: str) -> str:
    return hashlib.sha1(f"{norm(path)}\n{norm(quote)}".encode("utf-8")).hexdigest()[:10]


def norm_path(repo: str, path: str) -> str:
    """A finding path in one form: relative, `/`-separated, no `./`; an absolute path under the source root or the
    workspace root is made relative to it."""
    path = norm(path)
    if os.path.isabs(path):
        for base in (source_root(repo), os.path.abspath(repo)):
            rel = os.path.relpath(path, base)
            if not rel.startswith(".."):
                path = rel
                break
    path = os.path.normpath(path).replace(os.sep, "/")
    return path[2:] if path.startswith("./") else path


def pick_quote(evidence: str) -> str:
    """The longest evidence line (normalized); the first of equal length."""
    best = ""
    for line in evidence.splitlines():
        line = norm(line)
        if line and line not in ("```", "...") and len(line) > len(best):
            best = line
    return best


def source_root(repo: str) -> str:
    try:
        with open(os.path.join(repo, ".claude", "project-config.json"), encoding="utf-8") as handle:
            value = json.load(handle).get("SOURCE_ROOT", ".")
    except (OSError, ValueError, AttributeError):
        value = "."
    root = os.path.normpath(os.path.join(repo, value or "."))
    return root if os.path.isdir(root) else repo


def resolve(repo: str, path: str) -> str | None:
    for base in (source_root(repo), repo):
        full = os.path.join(base, path)
        if os.path.isfile(full):
            return full
    return None


class Entry:
    def __init__(self, path: str, text: str):
        self.path = path
        self.id = os.path.splitext(os.path.basename(path))[0]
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
        # A merge may order the lines either way: the date decides, and `closed` wins a tie.
        self.events.sort(key=lambda e: (e[1], e[0] == "closed"))

    @property
    def open(self) -> bool:
        return not self.events or self.events[-1][0] == "seen"

    @property
    def file(self) -> str:
        return self.fields.get("File", "")

    @property
    def quote(self) -> str:
        return self.fields.get("Quote", "")

    def seen_in(self, report: str) -> bool:
        return any(kind == "seen" and where == report for kind, _, where in self.events)

    def append(self, kind: str, date: str, where: str) -> None:
        with open(self.path, "a", encoding="utf-8") as handle:
            handle.write(f"- {kind} {date} {where}\n")
        self.events.append((kind, date, where))


def register_dir(repo: str) -> str:
    return os.path.join(repo, REGISTER_DIR)


def entries(repo: str) -> list[Entry]:
    folder = register_dir(repo)
    if not os.path.isdir(folder):
        return []
    found = []
    for name in sorted(os.listdir(folder)):
        if name.endswith(".md"):
            path = os.path.join(folder, name)
            with open(path, encoding="utf-8") as handle:
                found.append(Entry(path, handle.read()))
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


def report_date(report: str, date: str | None) -> str:
    if date:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
            raise InputError(f"--date must be YYYY-MM-DD, got {date!r}")
        return date
    match = DATE_IN_NAME.search(os.path.basename(report or ""))
    return match.group(1) if match else datetime.date.today().isoformat()


def quote_present(repo: str, entry: Entry) -> bool:
    full = resolve(repo, entry.file)
    if full is None or not entry.quote:
        return False
    with open(full, encoding="utf-8", errors="replace") as handle:
        return any(entry.quote in norm(line) for line in handle)


def cmd_compact(repo: str, date: str) -> list[str]:
    out = []
    today = datetime.date.fromisoformat(date)
    if os.path.isdir(register_dir(repo)):
        ensure_folder(repo)
    for entry in entries(repo):
        if not entry.open:
            closed_on = datetime.date.fromisoformat(entry.events[-1][1])
            if (today - closed_on).days > RETENTION_DAYS:
                os.remove(entry.path)
                out.append(f"removed {entry.id} (closed {entry.events[-1][1]})")
            continue
        if len(entry.events) > KEEP_LAST + 1:
            keep = [entry.events[0]] + entry.events[-KEEP_LAST:]
            with open(entry.path, encoding="utf-8") as handle:
                lines = handle.read().splitlines()
            head = [line for line in lines if not EVENT.match(line)]
            while head and head[-1] == "":
                head.pop()
            body = head + [""] + [f"- {k} {d} {w}" for k, d, w in keep]
            with open(entry.path, "w", encoding="utf-8") as handle:
                handle.write("\n".join(body) + "\n")
            out.append(f"trimmed {entry.id} ({len(entry.events)} -> {len(keep)} events)")
    return out


def cmd_check(repo: str, report: str, date: str) -> dict:
    result = {"seen": [], "closed": []}
    if os.path.isdir(register_dir(repo)):
        ensure_folder(repo)
    for entry in entries(repo):
        if not entry.open:
            continue
        if quote_present(repo, entry):
            if not entry.seen_in(report):
                entry.append("seen", date, report)
            result["seen"].append(entry.id)
        else:
            entry.append("closed", date, report)
            result["closed"].append(entry.id)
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


def cmd_add(repo: str, report: str, date: str, findings: list[dict]) -> dict:
    result = {"new": [], "seen": [], "reopened": [], "skipped": 0, "short": 0}
    known = {entry.id: entry for entry in entries(repo)}
    for item in findings:
        severity = item["severity"].strip()
        if severity not in SEVERITIES:
            result["skipped"] += 1
            continue
        path = norm_path(repo, item["file"])
        evidence_lines = [norm(line) for line in item["evidence"].splitlines()]
        quote = pick_quote(item["evidence"])
        if len(quote) < MIN_QUOTE:
            result["short"] += 1
            continue
        fid = finding_id(path, quote)
        match = known.get(fid)
        if match is None:
            match = next((e for e in known.values() if e.open and norm_path(repo, e.file) == path
                          and len(e.quote) >= MIN_QUOTE and any(e.quote in line for line in evidence_lines)), None)
        if match is not None:
            if match.open:
                if not match.seen_in(report):
                    match.append("seen", date, report)
                if match.id not in result["seen"]:
                    result["seen"].append(match.id)
            else:
                match.append("seen", date, report)
                result["reopened"].append(match.id)
            continue
        ensure_folder(repo)
        title = norm(item.get("title") or item.get("pattern") or quote)[:120]
        lines = [f"# {fid}: {title}", f"Severity: {severity}", f"File: {path}", f"Quote: {quote}"]
        if item.get("pattern"):
            lines.append(f"Pattern: {norm(item['pattern'])}")
        lines += ["", f"- seen {date} {report}"]
        entry_path = os.path.join(register_dir(repo), f"{fid}.md")
        with open(entry_path, "w", encoding="utf-8") as handle:
            handle.write("\n".join(lines) + "\n")
        with open(entry_path, encoding="utf-8") as handle:
            known[fid] = Entry(entry_path, handle.read())
        result["new"].append(fid)
    return result


def cmd_close(repo: str, fid: str, reason: str, date: str) -> str:
    entry = next((e for e in entries(repo) if e.id == fid), None)
    if entry is None:
        raise InputError(f"no register entry {fid}")
    if not entry.open:
        return f"{fid} is already closed"
    entry.append("closed", date, f"manual: {norm(reason)}")
    return f"closed {fid}"


def open_rows(repo: str) -> list[dict]:
    rows = []
    for entry in entries(repo):
        if not entry.open:
            continue
        seen = [d for k, d, _ in entry.events if k == "seen"]
        rows.append({"id": entry.id, "severity": entry.fields.get("Severity", ""), "file": entry.file,
                     "title": entry.title, "first_seen": seen[0] if seen else "",
                     "last_seen": seen[-1] if seen else "", "times_seen": len(seen)})
    rows.sort(key=lambda r: (SEVERITIES.index(r["severity"]) if r["severity"] in SEVERITIES else 9,
                             r["first_seen"], r["id"]))
    return rows


def main(argv: list[str] | None = None, repo: str = REPO) -> int:
    parser = argparse.ArgumentParser(description="Audit findings register (see the module docstring).")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_compact = sub.add_parser("compact")
    p_compact.add_argument("--date")
    p_check = sub.add_parser("check")
    p_check.add_argument("--report", required=True)
    p_check.add_argument("--date")
    p_add = sub.add_parser("add")
    p_add.add_argument("--report", required=True)
    p_add.add_argument("--findings", required=True)
    p_add.add_argument("--date")
    p_close = sub.add_parser("close")
    p_close.add_argument("id")
    p_close.add_argument("--reason", required=True)
    p_close.add_argument("--date")
    p_list = sub.add_parser("list")
    p_list.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.cmd == "compact":
            for line in cmd_compact(repo, report_date("", args.date)):
                print(line)
        elif args.cmd == "check":
            result = cmd_check(repo, args.report, report_date(args.report, args.date))
            print(f"seen again: {len(result['seen'])}; closed: {len(result['closed'])}"
                  + (f" ({', '.join(result['closed'])})" if result["closed"] else ""))
        elif args.cmd == "add":
            result = cmd_add(repo, args.report, report_date(args.report, args.date), load_findings(args.findings))
            print(f"new: {len(result['new'])}; seen again: {len(result['seen'])}; reopened: "
                  f"{len(result['reopened'])}; not registered: {result['skipped']} below High, {result['short']} "
                  f"with a quote under {MIN_QUOTE} characters (report only)")
        elif args.cmd == "close":
            print(cmd_close(repo, args.id, args.reason, report_date("", args.date)))
        elif args.cmd == "list":
            rows = open_rows(repo)
            if args.json:
                print(json.dumps(rows, indent=2))
            else:
                print("| Id | Severity | File | Finding | First seen | Last seen | Times seen |")
                print("|---|---|---|---|---|---|---:|")
                for r in rows:
                    print(f"| {r['id']} | {r['severity']} | {r['file']} | {r['title']} | {r['first_seen']} | "
                          f"{r['last_seen']} | {r['times_seen']} |")
                if not rows:
                    print("| - | - | - | no open findings | - | - | 0 |")
    except InputError as exc:
        print(f"audit-register: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
