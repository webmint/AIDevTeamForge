#!/usr/bin/env python3
"""Bring a project's gate checklists up to the template without touching what the project wrote.

    merge_checklists.py <template dir> <project dir> [--dry-run] [--backup <dir>]

Checklists are project-owned: `/frg:finalize` and `/frg:audit` add items to them and people edit them. So only an item
(or a header line) whose text is still one that the template itself once shipped is brought to the template's current
text, or removed when the template removed it. An item the project changed, or added an origin to, is never removed or
reworded; it is named when the template changed it too. Every other byte of the file stays, line endings included.

A template item the project does not have is added, unless its id is taken. `.delivered` beside the checklists records
the ids already delivered, so an item the project deletes later does not come back; on the first run, without that
record, a deleted item cannot be told from one never delivered, and it is added and named.

"Shipped once" is read from the template repository's git history; without it (an archive, a shallow clone) nothing is
changed. Runs from `update.sh`; not installed into projects. Exit 1 when a file could not be handled; the others are.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

ITEM = re.compile(r"^- \*\*((?:SG|PG-[ASQ]|BG|TR|TL)-?\d+)\*\* (.*)$")
ORIGIN = re.compile(r"^(.*?)(?: — ((?:seed|field|escape|audit)\b[^—]*))?$")
FOLDER = ".claude/checklists"
DELIVERED = ".delivered"


def lines_of(text):
    """The lines without their ends; only a newline ends a line."""
    return [line[:-1] if line.endswith("\r") else line for line in text.split("\n")]


def read(path):
    with open(path, encoding="utf-8", errors="surrogateescape", newline="") as handle:
        return handle.read()


def write(path, text):
    """Replace the file in one step, so that a crash leaves the old one."""
    handle, temp = tempfile.mkstemp(dir=os.path.dirname(path))
    try:
        with os.fdopen(handle, "w", encoding="utf-8", errors="surrogateescape", newline="") as out:
            out.write(text)
        if os.path.exists(path):
            if not os.access(path, os.W_OK):
                raise PermissionError(f"{path} is read-only")
            shutil.copymode(path, temp)
        os.replace(temp, path)
    except BaseException:
        os.unlink(temp)
        raise


def split(text):
    """(body, origin) of an item's text."""
    match = ORIGIN.match(text.strip())
    return match.group(1).strip(), (match.group(2) or "").strip()


def items(text):
    return {m.group(1): split(m.group(2)) for m in map(ITEM.match, lines_of(text)) if m}


def header_key(line):
    """The part of a header line that names it (`**Runs**`, `- Severity`), so a reworded line finds its successor."""
    match = re.match(r"^(\*\*[^*]+\*\*|- \S+(?: \S+)?)", line)
    return match.group(1) if match else line


def headers(text):
    return {header_key(l): l for l in lines_of(text) if l.strip() and not ITEM.match(l) and not l.startswith("**Gate**")}


def git(template, *args):
    done = subprocess.run(["git", "-C", template, *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return done.returncode, done.stdout.decode("utf-8", "replace")


def history(template, name):
    """Every text this checklist had in the template: ({id: bodies}, {id: origins}, header lines); None when unknown."""
    path = f"{FOLDER}/{name}"
    status, shallow = git(template, "rev-parse", "--is-shallow-repository")
    status_log, log = git(template, "log", "--format=%H", "--", path)
    if status or shallow.strip() != "false" or status_log or not log.strip():
        return None
    bodies, origins, header_lines = {}, {}, set()
    for commit in log.split():
        status, text = git(template, "show", f"{commit}:{path}")
        if status:
            continue
        for key, (body, origin) in items(text).items():
            bodies.setdefault(key, set()).add(body)
            origins.setdefault(key, set()).add(origin)
        header_lines.update(headers(text).values())
    return bodies, origins, header_lines


def merge(current, new, shipped, delivered):
    """(merged text, updated ids, added ids, removed ids, kept ids whose template text differs)."""
    bodies, origins, header_lines = shipped
    wanted, wanted_headers = items(new), headers(new)
    end = "\r" if current.count("\r\n") * 2 > current.count("\n") else ""
    updated, added, removed, kept, out, seen = [], [], [], [], [], set()
    for raw in current.split("\n"):
        line = raw[:-1] if raw.endswith("\r") else raw
        match = ITEM.match(line)
        if not match:
            successor = wanted_headers.get(header_key(line))
            out.append(successor + end if successor and successor != line and line in header_lines else raw)
            continue
        key, (body, origin) = match.group(1), split(match.group(2))
        seen.add(key)
        if key not in bodies:
            out.append(raw)
        elif body not in bodies[key] or (key not in wanted and origin not in origins[key]):
            out.append(raw)
            if key not in wanted or wanted[key][0] != body:
                kept.append(key)
        elif key not in wanted:
            removed.append(key)
        elif wanted[key][0] == body:
            out.append(raw)
        else:
            updated.append(key)
            origin = origin if origin not in origins[key] else wanted[key][1]
            out.append(f"- **{key}** {wanted[key][0]}" + (f" — {origin}" if origin else "") + end)
    previous = None
    for line in lines_of(new):
        match = ITEM.match(line)
        if not match:
            continue
        key = match.group(1)
        if key not in seen and key not in delivered:
            at = next((i for i, l in enumerate(out) if previous and l.startswith(f"- **{previous}** ")), None)
            if at is None:
                at = max((i for i, l in enumerate(out) if ITEM.match(l.rstrip("\r"))), default=len(out) - 1)
            if at == len(out) - 1 and at >= 0 and end and not out[at].endswith("\r"):
                out[at] += end
            out.insert(at + 1, line + end)
            added.append(key)
        previous = key
    text = "\n".join(out)
    return text if text.endswith("\n") or not current.endswith("\n") else text + "\n", updated, added, removed, kept


def main(argv):
    dry = "--dry-run" in argv
    backup = argv[argv.index("--backup") + 1] if "--backup" in argv else None
    template, project = [a for a in argv if not a.startswith("--") and a != backup][:2]
    folder, failed = os.path.join(project, FOLDER), False
    if not os.path.isdir(folder):
        return 0
    record = os.path.join(folder, DELIVERED)
    delivered = set(read(record).split()) if os.path.exists(record) else set()
    now = set(delivered)
    for name in sorted(os.listdir(os.path.join(template, FOLDER))):
        path = os.path.join(folder, name)
        if not name.endswith(".md") or not os.path.exists(path):
            continue
        shipped = history(template, name)
        if shipped is None:
            print("not compared: this copy of Forge has no full git history; see CHANGELOG.md for items to copy")
            return 0
        try:
            current, new = read(path), read(os.path.join(template, FOLDER, name))
            text, updated, added, removed, kept = merge(current, new, shipped, delivered)
            if text != current and not dry:
                if backup:
                    os.makedirs(os.path.join(backup, FOLDER), exist_ok=True)
                    shutil.copy2(path, os.path.join(backup, FOLDER, name))
                write(path, text)
        except (OSError, UnicodeError) as error:
            print(f"{name}: not updated ({error})")
            failed = True
            continue
        # An id the project gave to an item of its own is not delivered: the template's item comes once the id is free.
        taken = {key for key in kept if key not in delivered and key not in added}
        now |= set(items(new)) - taken
        facts = [f"{label} {', '.join(ids)}" for label, ids in
                 (("updated", updated), ("added", added), ("removed", removed),
                  ("yours kept, the template's text differs:", kept),
                  ("an item of your own under an id the template now uses; give yours another id to get the template's:", sorted(taken))) if ids]
        if facts or text != current:
            print(f"{name}: {'; '.join(facts) or 'header lines updated'}")
    if now != delivered and not dry:
        try:
            write(record, "\n".join(sorted(now)) + "\n")
        except OSError as error:
            print(f"{DELIVERED}: not written ({error})")
            failed = True
    return 1 if failed else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")
    sys.exit(main(sys.argv[1:]))
