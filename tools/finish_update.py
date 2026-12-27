#!/usr/bin/env python3
"""Write down what an update leaves to somebody who can read, in one file with one question.

    finish_update.py <template dir> <project dir> <backup dir> <jsonl file>

The jsonl file holds what the update's other steps could not settle, one record per line, told apart by `kind`:
`line`, `rule`, `item` (a text of the project's and Forge's text on the same thing; the project's stands), `value` (the same,
where the other text is a value of project-config.json), `back` (a rule
the project had deleted), `replaced` (a Forge file the project had edited), `hook` (the same for an entry of
settings.json), `setting` (an advice), `conflict` and `unmerged` (a file of `.claude/forge-local-edits`), `name` and `path`
(a command Forge renamed or removed: `old`, `new`), `moved` (a heading that left CLAUDE.md for `forge.md`), `map` (what the
enforcement map check said before the update). A record
that a stopped update left and the next one wrote again counts once. Other kinds are `update.sh`'s own.

Looks itself for the places where the project's own files still use an old name, and for gates of the enforcement map that
no longer exist. These are listed, never changed: the text is the project's. Records of finished work (specs, bugs,
audits, decisions, change logs, `.claude/memory/`) keep the names of their time.

Prints `LEFT|<number of pairs>|<number of files to repair>|<path of the file>|<the files the question is about>`, or nothing
when nothing is left, and `UNREAD|<file>: <reason>` for a file it could not search. Runs from `update.sh`; not installed into projects.
"""
import fnmatch
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from merge_checklists import DELIVERED, FOLDER, git, likeness, read, write  # noqa: E402  (sibling module; path set above)

FILE = "to-finish.md"
TEXT = (".md", ".json", ".yml", ".yaml", ".toml", ".sh", ".py", ".js", ".mjs", ".ts", ".txt")
FINISHED = re.compile(r"(^|/)(specs|bugs|audits|decompositions|decisions|adrs?|research|node_modules|\.baseline|\.update-backup|\.gate-logs|worktrees)/"
                      r"|(^|/)([^/]*[^a-z/])?(change|history|escapes)[^/]*(\.md|/)|^\.claude/(project-config\.json|delivery-status\.md|session-state\.md|wip\.md|memory/)",
                      re.IGNORECASE)
INTRO = """# Finish the Forge update

The update is in place and works. Every text of the project's own stayed as it was. What is below needs somebody who reads:
do the parts in order. Write to the user in their language and in plain words: what a rule or check does, never its id,
heading or file alone. Ask only what this file tells you to ask. At the end say in one or two sentences what you changed, and
delete this file: the next update names one that is still there.
"""


def project_files(project, owned):
    """(name, lines) of each file to search; lines is an error for one that cannot be read."""
    status, listed = git(project, "ls-files", "-coz", "--exclude-standard")
    names = listed.split("\0")
    if status:
        names = []
        for at, folders, found in os.walk(project):   # a folder with its own repository is another project: a wrapper's client
            folders[:] = [one for one in folders if not os.path.exists(os.path.join(at, one, ".git"))]
            names += [os.path.relpath(os.path.join(at, name), project) for name in found]
    for name in sorted(set(names)):
        path = os.path.join(project, name)
        if name.endswith(TEXT) and not FINISHED.search(name) and not any(fnmatch.fnmatch(name, one) for one in owned) \
                and os.path.isfile(path) and os.path.getsize(path) < 1_000_000:
            try:
                yield name, read(path).split("\n")
            except OSError as error:
                yield name, error


def old_places(project, owned, renamed):
    """({file: [(old name, new name or "", [line numbers])]}, [files Claude works by that name a command without its prefix],
    [files that cannot be read])."""
    found, plain, unread = {}, set(), []
    moved = "|".join(re.escape(one["name"]) for one in renamed if one["kind"] == "moved")
    by_heading = re.compile(rf"CLAUDE\.md`?[ (→:,\"'“]{{1,6}}({moved})\b") if moved else None
    names = {one["old"]: one["new"] for one in renamed if one["kind"] == "name"}
    paths = [one for one in renamed if one["kind"] == "path"]
    every = "|".join(re.escape(old) for old in sorted(names, key=len, reverse=True))
    by_name = re.compile(rf"(?<![A-Za-z0-9._/:-])/({every})(?![A-Za-z0-9_/-]|\.\w)") if names else None
    for file, lines in project_files(project, owned):
        if isinstance(lines, OSError):
            unread.append(f"{file}: {lines.strerror}")
            continue
        for number, line in enumerate(lines, 1):
            for match in by_name.finditer(line) if by_name and file.endswith(".md") else ():
                old, new = match.group(1), names[match.group(1)]
                if new.split(":")[-1] != old:
                    found.setdefault((file, "/" + old, new), []).append(number)
                elif file == "CLAUDE.md" or file.startswith(".claude/"):
                    plain.add(file)
            for match in by_heading.finditer(line) if by_heading else ():
                found.setdefault((file, f"CLAUDE.md → {match.group(1)}", f".claude/rules/forge.md → {match.group(1)}"), []).append(number)
            for one in paths:
                if one["old"] in line:
                    found.setdefault((file, one["old"], one["new"]), []).append(number)
    by_file = {}
    for (file, old, new), numbers in found.items():
        by_file.setdefault(file, []).append((old, new, sorted(set(numbers))))
    return by_file, sorted(plain), unread


def broken_gates(project, before):
    """What the enforcement map check says now and did not say before the update, with the nearest text there is."""
    script = os.path.join(project, "scripts/forge/check-enforcement-map.py")
    if not os.path.isfile(script):
        return []
    done = subprocess.run([sys.executable, "-B", script], cwd=project, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    out = []
    for line in done.stdout.decode("utf-8", "replace").splitlines() if done.returncode else []:
        if line in before:
            continue
        line = line.split("enforcement-map: ", 1)[-1]
        missing = re.search(r"gate text `(.+)` is not in", line)
        if missing:
            commands = os.path.join(project, ".claude/commands")
            headings = {one.strip() for at, _, names in os.walk(commands) for name in names if name.endswith(".md")
                        and os.access(os.path.join(at, name), os.R_OK)
                        for one in read(os.path.join(at, name)).split("\n") if re.match(r"#{2,5} ", one)}
            words = lambda text: re.sub(r"[\d.:#]+", " ", text)
            score, near = max(((likeness(words(missing.group(1)), words(one)), one) for one in headings), default=(0, ""))
            if score >= 0.75:
                line += f"; the heading is now `{near}`"
        out.append(line)
    return out


def shipped_before(template, file, backup):
    """The backed-up file is a text Forge once shipped, so nobody edited it."""
    status, blob = git(template, "hash-object", "--no-filters", os.path.abspath(backup))
    return not status and blob.strip() in git(template, "log", "--format=", "--raw", "--no-abbrev", "--no-renames", "--", file)[1]


def compose(records, places, plain, gates):
    """(the text of the file, the number of pairs)."""
    some = lambda *kinds: [one for one in records if one["kind"] in kinds]
    out, part = [INTRO], 0

    def heading(text):
        nonlocal part
        part += 1
        out.append(f"\n## {part}. {text}\n")

    if places or plain or gates:
        heading("Repair, without a question")
        if places:
            out.append("Names that Forge changed, still in the project's own files. Read each place and put the new name; leave a quotation or a"
                       "\nrecord of the past. Where a command is gone, take the mention out or name what does the work now"
                       "\n(`.claude/rules/forge.md`). A file or heading that is gone: see that what the place cites is still said there.\n")
            for file, found in places.items():
                out.append(f"- `{file}`: " + "; ".join(f"`{old}` → " + (f"`{new}`" if new else "gone")
                           + (" (line " if len(numbers) == 1 else " (lines ") + ", ".join(map(str, numbers)) + ")" for old, new, numbers in found))
        if plain:
            out.append("\nThe commands now begin with `/frg:` (`/plan` is `/frg:plan`). In these files, which Claude works by, write them so:\n"
                       + ", ".join(f"`{file}`" for file in plain) + ". Other documents may keep the short names.")
        if gates:
            out.append("\nThe project's enforcement map names checks that Forge's files no longer have under that text. Put the present text there,"
                       "\nthen run `python3 scripts/forge/check-enforcement-map.py`:\n")
            out += [f"- {line}" for line in gates]
    held = some("conflict", "unmerged")
    if held:
        heading("Files of Forge that the project keeps edited, not updated yet")
        for one in held:
            merged = ("in each marked place keep our text (the `project` side) and take the template's change where they do not contradict"
                      if one["kind"] == "conflict" else "carry our edit into the new text; which text it started from is not known")
            out.append(f"- `{one['file']}`: from `{one['at']}`: {merged}. Write the result to the same path in the project, with no line"
                       f"\n  `<<<<<<<`, `=======` or `>>>>>>>` left, then copy `{one['at']}.baseline` to `.claude/.baseline/{one['file']}`"
                       + (f" and delete `.claude/.baseline/{one['file']}.unmerged`." if one["kind"] == "unmerged" else "."))
    pairs, back = some("rule", "line", "value", "item"), some("back")
    lost, settings = some("replaced", "hook"), some("setting")
    if pairs or back or lost or settings:
        heading("One question")
        out.append("Ours stands in every pair below. Read all of it, then drop what needs no decision: both say the same, ours asks for more,"
                   "\nor the difference has no effect in this project. Ask about the rest in one message, as one list: what Forge's text asks for"
                   "\nthat ours does not, or where the two contradict (first those: Claude reads both), each with your recommendation."
                   "\nOnly texts at the same place are paired: read each kept text against the new text of its whole file too, for a rule elsewhere"
                   "\nthat contradicts it."
                   "\nEnd with one question: which of these to take over; no answer means none. Nothing left to ask: say so.\n"
                   "\nTaken over: add what is missing to our text, or replace it; its id and the words after its last dash stay.")
    items = some("item")
    for title, these in (("Rules: `CLAUDE.md` and Forge's `.claude/rules/forge.md`", some("rule")), ("Lines of files made from Forge's templates", some("line")),
                         ("Lines that `.claude/project-config.json` has in other words: correct the side that is out of date", some("value")),
                         ("Checklist items", items)):
        if these:
            out.append(f"\n### {title}\n")
            for one in these:
                ours, forges = (one[side].strip("\n") or "(deleted)" for side in ("yours", "forges"))
                out.append(f"`{one['file']}`\n- ours: {ours}\n- {"the config's" if one["kind"] == "value" else "Forge's"}: {forges}\n" + (f"- {one['note']}\n" if one.get("note") else ""))
    if some("rule"):
        out.append("`forge.md` belongs to Forge: never edit it. A rule of ours that stays and contradicts it goes into `.claude/rules/project.md`"
                   "\nand names the rule it replaces; one that is not needed any more leaves `CLAUDE.md`.")
    if items:
        out.append(f"After the answer add these lines to `{FOLDER}/{DELIVERED}`, or the next update asks again. An item of Forge's that the user wants"
                   "\nbeside ours, not in it: add it to the same checklist as it stands, and write its line as given in brackets.\n\n```")
        out += [f"{one['key']} {one['at']}" for one in items]
        out.append("```\n\nBeside ours: " + ", ".join(f"`{one['key']}`" if one["key"] == one["new_id"] else f"`{one['key']} {one['new_id']}`" for one in items))
    if back:
        out.append("\n### Rules the project had deleted from `CLAUDE.md`, and Forge's rules file has\n")
        out += [f"- {one['forges'].strip()}" for one in back]
        out.append("\nOne that must not hold here: `.claude/rules/project.md` says so and names it.")
    if lost:
        out.append("\n### Edits of ours in Forge's own files, replaced by the update\n\nCompare the copy with the file. Still needed: a project's own"
                   " rule goes into `.claude/rules/project.md`;\nan edit that must stay in the file is carried over, and the path goes into"
                   " `.claude/forge-local-edits`.\n")
        out += [f"- `{one['file']}`" + (f", our copy: `{one['at']}`" if one["kind"] == "replaced" else f": {one['text']}") for one in lost]
    if settings:
        out.append("\n### Settings\n\nThey no longer fit, or new projects have other ones. Say what each would change, and change only what the user wants.\n")
        out += [f"- {one['text']}" for one in settings]
    return "\n".join(out) + "\n", len(pairs) + len(back) + len(lost) + len(settings)


def main(argv):
    template, project, backup, bus = argv
    records = [json.loads(line) for line in read(bus).split("\n") if line.strip()]
    records = [one for i, one in enumerate(records) if one["kind"] not in ("undone", "sessions", "older") and one not in records[:i]]
    records = [one for one in records if one["kind"] != "replaced" or not shipped_before(template, one.get("old", one["file"]), os.path.join(project, one["at"]))]
    owned = json.loads(read(os.path.join(template, ".claude/template-manifest.json")))["templateOwned"]["patterns"]
    renamed = [one for one in records if one["kind"] in ("name", "path", "moved")]
    places, plain, unread = old_places(project, owned, renamed) if renamed else ({}, [], [])
    for one in unread:
        print(f"UNREAD|{one}")
    gates = broken_gates(project, {one["text"] for one in records if one["kind"] == "map"})
    if not places and not plain and not gates and all(one["kind"] in ("name", "path", "moved", "map") for one in records):
        return 0
    text, pairs = compose(records, places, plain, gates)
    os.makedirs(backup, exist_ok=True)
    path = os.path.join(backup, FILE)
    write(path, text)
    about = dict.fromkeys(one["file"] for one in records if one["kind"] in ("rule", "line", "value", "item", "replaced", "hook"))
    print(f"LEFT|{pairs}|{len(set(places) | set(plain)) + len(gates)}|{os.path.relpath(path, project)}|{', '.join(about)}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")
    sys.exit(main(sys.argv[1:]))
