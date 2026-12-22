#!/usr/bin/env python3
"""Bring a project's gate checklists up to the template without touching what the project wrote.

    merge_checklists.py <template dir> <project dir> [--dry-run]

Checklists are project-owned: `/frg:finalize` and `/frg:audit` add items to them and people edit them. So only an item
(or a header line) whose text is still one that the template itself once shipped is brought to the template's current
text, or removed when the template removed it. An item the project changed stays, and is named when the template
changed it too. A new template item is added unless the project already uses its id. Origins the project appended to
an item (`; escape ...`) are kept. "Shipped once" is read from the template repository's git history; without that
history (a downloaded archive) nothing is changed. Runs from `update.sh`; not installed into projects.
"""
import os
import re
import subprocess
import sys

ITEM = re.compile(r"^- \*\*((?:SG|PG-[ASQ]|BG|TR|TL)-?\d+)\*\* (.*)$")
ORIGIN = re.compile(r"^(.*?)(?: — ((?:seed|field|escape|audit)\b[^—]*))?$")
FOLDER = ".claude/checklists"


def split(text):
    """(body, origin) of an item's text."""
    match = ORIGIN.match(text.strip())
    return match.group(1).strip(), (match.group(2) or "").strip()


def items(text):
    return {m.group(1): split(m.group(2)) for m in map(ITEM.match, text.splitlines()) if m}


def header_key(line):
    """The part of a header line that names it (`**Runs**`, `- Severity`), so a reworded line finds its successor."""
    match = re.match(r"^(\*\*[^*]+\*\*|- \S+(?: \S+)?)", line)
    return match.group(1) if match else line


def headers(text):
    return {header_key(l): l for l in text.splitlines() if l.strip() and not ITEM.match(l) and not l.startswith("**Gate**")}


def history(template, name):
    """Every text this checklist had in the template: ({id: bodies}, header lines); None without git history."""
    path = f"{FOLDER}/{name}"
    log = subprocess.run(["git", "-C", template, "log", "--format=%H", "--", path], capture_output=True, text=True)
    if log.returncode or not log.stdout.strip():
        return None
    bodies, lines = {}, set()
    for commit in log.stdout.split():
        show = subprocess.run(["git", "-C", template, "show", f"{commit}:{path}"], capture_output=True, text=True)
        if show.returncode:
            continue
        for key, (body, _) in items(show.stdout).items():
            bodies.setdefault(key, set()).add(body)
        lines.update(headers(show.stdout).values())
    return bodies, lines


def merge(current, new, shipped):
    """(merged text, updated ids, added ids, removed ids, kept ids whose template text differs)."""
    bodies, lines = shipped
    wanted, wanted_headers = items(new), headers(new)
    updated, added, removed, kept, out, seen = [], [], [], [], [], set()
    for line in current.splitlines():
        match = ITEM.match(line)
        if not match:
            successor = wanted_headers.get(header_key(line))
            out.append(successor if successor and line in lines else line)
            continue
        key, (body, origin) = match.group(1), split(match.group(2))
        seen.add(key)
        if key not in bodies:
            out.append(line)
        elif body not in bodies[key]:
            out.append(line)
            if key not in wanted or wanted[key][0] != body:
                kept.append(key)
        elif key not in wanted:
            removed.append(key)
        else:
            if wanted[key][0] != body:
                updated.append(key)
            out.append(f"- **{key}** {wanted[key][0]}" + (f" — {origin or wanted[key][1]}" if origin or wanted[key][1] else ""))
    previous = None
    for line in new.splitlines():
        match = ITEM.match(line)
        if not match:
            continue
        key = match.group(1)
        if key not in seen:
            at = next((i for i, l in enumerate(out) if previous and l.startswith(f"- **{previous}** ")), None)
            if at is None:
                at = max((i for i, l in enumerate(out) if ITEM.match(l)), default=len(out) - 1)
            out.insert(at + 1, line)
            added.append(key)
        previous = key
    return "\n".join(out) + "\n", updated, added, removed, kept


def main(argv):
    dry = "--dry-run" in argv
    template, project = [a for a in argv if not a.startswith("--")][:2]
    folder = os.path.join(project, FOLDER)
    if not os.path.isdir(folder):
        return 0
    for name in sorted(os.listdir(os.path.join(template, FOLDER))):
        path = os.path.join(folder, name)
        if not name.endswith(".md") or not os.path.exists(path):
            continue
        shipped = history(template, name)
        if shipped is None:
            print("checklists: not compared (the template has no git history here); see CHANGELOG.md for items to copy")
            return 0
        with open(path, encoding="utf-8") as handle:
            current = handle.read()
        with open(os.path.join(template, FOLDER, name), encoding="utf-8") as handle:
            text, updated, added, removed, kept = merge(current, handle.read(), shipped)
        if text != current and not dry:
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(text)
        facts = [f"{label} {', '.join(ids)}" for label, ids in
                 (("updated", updated), ("added", added), ("removed", removed),
                  ("yours kept, the template's text differs:", kept)) if ids]
        if facts or text != current:
            print(f"{name}: {'; '.join(facts) or 'header lines updated'}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
