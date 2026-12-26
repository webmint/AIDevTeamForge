#!/usr/bin/env python3
"""Bring a project's gate checklists up to the template without touching what the project wrote.

    merge_checklists.py <template dir> <project dir> [--dry-run] [--backup <dir>]

Checklists are project-owned: `/frg:finalize` and `/frg:audit` add items to them and people edit them. So only an item
(or a header line) whose text is still one that the template itself once shipped is brought to the template's current
text, or removed when the template removed it. An item the project changed, or added an origin to, is never removed or
reworded, nor is one whose origin is the project's alone (no `seed` or `field`); it is named when the template changed it too. Every other byte of the file stays, line endings included.

A template item the project does not have is added. When the project has given its id to an item of its own, it comes under
an id in the 900s (`TR-31` as `TR-931`) and the project's item keeps its id. `.delivered` beside the checklists records
each delivered item: its template id, and after it the project's id when that is another. Later updates find it by that
record, and one the project deletes does not come back. An item not in the record is looked for by its words, since a
project may hold it under a number of its own; one that only resembles an item of the project is not added: both texts go
into a note in the backup folder (`NOTE|<path>` is printed), and the answer is a line in `.delivered`. On that first run a
deleted item cannot be told from one never delivered, and it is added and named.

"Shipped once" is read from the template repository's git history; without it (an archive, a shallow clone) nothing is
changed. Runs from `update.sh`; not installed into projects. Exit 1 when a file could not be handled; the others are.
"""
import difflib
import os
import re
import shutil
import subprocess
import sys
import tempfile

ID = re.compile(r"^(?:SG|PG-[ASQ]|BG|TR|TL)-?\d+$")
ITEM = re.compile(r"^- \*\*((?:SG|PG-[ASQ]|BG|TR|TL)-?\d+)\*\* (.*)$")
ORIGIN = re.compile(r"^(.*?)(?: — ((?:seed|field|escape|audit)\b[^—]*))?$")
FOLDER = ".claude/checklists"
DELIVERED = ".delivered"
OWN_RANGE = 900  # a template item whose number the project has given away; the project's own items stay below
# likeness() from which an unrecorded item is the template's in other words: under its id, and under another id, where
# only the words speak for it. From CLOSE on it only resembles it, and the user decides.
SAME_ID, OTHER_ID, CLOSE = 0.4, 0.75, 0.3
NOTE = "checklists-to-finish.md"
INTRO = f"""# Checklists: finish the update

Each item of Forge below resembles an item this project wrote. The update added none of them and left the decision to you.

Compare the two texts of each pair, choose one of the three answers, and show the user all of them as one list, with what
the item would check that the other does not. Write only what the user confirms:

- **The same thing**: yours stays as it is.
- **Yours lacks something**: add what is missing to your item; its id and its origin stay.
- **Different**: add Forge's line, as it stands below, to the same checklist, beside the items with the same letters.

For each answer add the line named under the pair to `{FOLDER}/{DELIVERED}`, one per line, in any order. A pair without its
line is named again by the next update. Commit the checklists and `{DELIVERED}` together.
"""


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


def lens(key):
    return re.sub(r"-?\d+$", "", key)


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


def likeness(one, other):
    """How much of the two texts is the same words in the same order, 0 to 1."""
    words = [re.findall(r"[\w'-]+", text.lower()) for text in (one, other)]
    return difflib.SequenceMatcher(None, *words, autojunk=False).ratio()


def place(mine, wanted, bodies, record):
    """({template id: id in the project}, {template id: the item of the project's own that it resembles}).

    The record decides first, then the template's own words, then words close to them; each project item stands for one
    template item only.
    """
    held = {key: at for key, at in record.items() if at in mine}
    used, open_ids = set(held.values()), [key for key in wanted if key not in record]
    pairs = []
    for key in open_ids:
        shipped = bodies.get(key, set()) | {wanted[key][0]}
        for at, (body, _origin) in mine.items():
            score = 1.0 if body in shipped else max(likeness(body, text) for text in shipped)
            pairs.append((score, key == at, key, at))
    pairs.sort(key=lambda pair: pair[:2], reverse=True)
    for score, same_id, key, at in pairs:
        if key not in held and at not in used and score >= (SAME_ID if same_id else OTHER_ID):
            held[key] = at
            used.add(at)
    close = {}
    for score, _, key, at in pairs:
        forges = at in used or mine[at][0] in bodies.get(at, ())   # another item of Forge's, a removed one included
        if key not in held and not forges and score >= CLOSE:
            close.setdefault(key, at)
    return held, close


def free_id(key, taken):
    """The template's number, or when the project has given it away the same one in the 900s, or the next free there."""
    if key not in taken:
        return key
    stem, number = re.match(r"^(.*?)(\d+)$", key).groups()
    number = int(number) + OWN_RANGE
    while f"{stem}{number}" in taken:
        number += 1
    return f"{stem}{number}"


def merge(current, new, shipped, record):
    """(merged text, the new record, {what was done: ids}, [pairs left to the user, as `note` takes them])."""
    bodies, origins, header_lines = shipped
    wanted, wanted_headers, mine = items(new), headers(new), items(current)
    held, close = place(mine, wanted, bodies, record)
    template_id = {}
    for key, at in held.items():   # an item kept for a second one of the template still follows the one whose words it has
        if at not in template_id or mine[at][0] in bodies.get(key, ()):
            template_id[at] = key
    end = "\r" if current.count("\r\n") * 2 > current.count("\n") else ""
    done = {what: [] for what in ("updated", "added", "removed", "kept", "elsewhere")}
    out = []
    name = lambda key, at: at if key == at else f"{key} as {at}"
    for raw in current.split("\n"):
        line = raw[:-1] if raw.endswith("\r") else raw
        match = ITEM.match(line)
        if not match:
            successor = wanted_headers.get(header_key(line))
            out.append(successor + end if successor and successor != line and line in header_lines else raw)
            continue
        at, (body, origin) = match.group(1), split(match.group(2))
        key = template_id.get(at)
        if key is None and at not in wanted and any(likeness(body, text) >= SAME_ID for text in bodies.get(at, ())):
            key = at  # an item the template no longer has
        if key not in bodies:
            out.append(raw)
            continue
        if key != at and key not in record:
            done["elsewhere"].append(name(key, at))
        own = origin and not re.search(r"\b(seed|field)\b", origin)  # the project wrote it, also when Forge took the words over
        if body not in bodies[key] or own or (key not in wanted and origin not in origins[key]):
            out.append(raw)
            if key not in wanted or wanted[key][0] != body:
                done["kept"].append(name(key, at))
        elif key not in wanted:
            done["removed"].append(name(key, at))
        elif wanted[key][0] == body:
            out.append(raw)
        else:
            done["updated"].append(name(key, at))
            origin = origin if origin not in origins[key] else wanted[key][1]
            out.append(f"- **{at}** {wanted[key][0]}" + (f" — {origin}" if origin else "") + end)
    now, previous = {**record, **held}, None
    for key, (body, origin) in wanted.items():
        if key in close:
            continue
        if key not in now:
            now[key] = free_id(key, set(mine) | set(now.values()))
            ids = [(i, m.group(1)) for i, m in enumerate(ITEM.match(l.rstrip("\r")) for l in out) if m]
            after = next((i for i, at in ids if at == previous), None)
            if after is None:
                after = max((i for i, at in ids if lens(at) == lens(key)), default=max((i for i, _ in ids), default=len(out) - 1))
            if after == len(out) - 1 and after >= 0 and end and not out[after].endswith("\r"):
                out[after] += end
            out.insert(after + 1, f"- **{now[key]}** {body}" + (f" — {origin}" if origin else "") + end)
            done["added"].append(name(key, now[key]))
        previous = now[key]
    pairs, taken = [], set(mine) | set(now.values())
    for key, at in close.items():
        new_id = free_id(key, taken)
        taken.add(new_id)
        pairs.append((key, at, new_id, *(f"- **{one}** {body}" + (f" — {origin}" if origin else "")
                                         for one, (body, origin) in ((at, mine[at]), (new_id, wanted[key])))))
    text = "\n".join(out)
    return text if text.endswith("\n") or not current.endswith("\n") else text + "\n", now, done, pairs


def note(open_pairs):
    """The text of NOTE from {file name: pairs}."""
    out = [INTRO]
    for name, pairs in open_pairs.items():
        for key, at, new_id, yours, forges in pairs:
            out += [f"\n## {name}: your {at}, Forge's {key}\n", f"Yours:\n\n    {yours}\n", f"Forge's:\n\n    {forges}\n",
                    f"Record: the same or extended `{key} {at}`; different `{key if key == new_id else f'{key} {new_id}'}`"]
    return "\n".join(out) + "\n"


def read_record(text):
    """{template id: id in the project}; a line with one id, as older versions wrote them, means the same id."""
    pairs = (line.split() for line in text.splitlines())
    return {pair[0]: pair[-1] for pair in pairs if len(pair) in (1, 2) and all(ID.match(one) for one in pair)}


def main(argv):
    dry = "--dry-run" in argv
    backup = argv[argv.index("--backup") + 1] if "--backup" in argv else None
    template, project = [a for a in argv if not a.startswith("--") and a != backup][:2]
    folder, failed = os.path.join(project, FOLDER), False
    if not os.path.isdir(folder):
        return 0
    path_of_record = os.path.join(folder, DELIVERED)
    old_text = read(path_of_record) if os.path.exists(path_of_record) else ""
    record, open_pairs = read_record(old_text), {}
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
            text, now, done, pairs = merge(current, new, shipped, record)
            if text != current and not dry:
                if backup:
                    os.makedirs(os.path.join(backup, FOLDER), exist_ok=True)
                    shutil.copy2(path, os.path.join(backup, FOLDER, name))
                write(path, text)
        except (OSError, UnicodeError) as error:
            print(f"{name}: not updated ({error})")
            failed = True
            continue
        record = now
        if pairs:
            open_pairs[name] = pairs
        facts = [f"{label} {', '.join(done[what])}" for label, what in
                 (("updated", "updated"), ("added", "added"), ("removed", "removed"),
                  ("yours kept, the template's text differs:", "kept"),
                  ("you already have, under another id:", "elsewhere")) if done[what]]
        if pairs:
            facts.append(f"not added, resemble yours: {len(pairs)}")
        if facts or text != current:
            print(f"{name}: {'; '.join(facts) or 'header lines updated'}")
    new_text = "".join(f"{key}\n" if key == at else f"{key} {at}\n" for key, at in sorted(record.items()))
    if new_text != old_text and not dry:
        try:
            write(path_of_record, new_text)
        except OSError as error:
            print(f"{DELIVERED}: not written ({error})")
            failed = True
    if open_pairs and backup and not dry:
        path = os.path.join(backup, NOTE)
        try:
            os.makedirs(backup, exist_ok=True)
            write(path, note(open_pairs))
            print(f"NOTE|{os.path.relpath(path, project)}")
        except OSError as error:
            print(f"{NOTE}: not written ({error})")
            failed = True
    return 1 if failed else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")
    sys.exit(main(sys.argv[1:]))
