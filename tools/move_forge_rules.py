#!/usr/bin/env python3
"""Take Forge's rules out of a project's CLAUDE.md; they are in `.claude/rules/forge.md` now.

    move_forge_rules.py <template dir> <project dir> [--dry-run] [--backup <dir>]

The sections that moved are the `##` headings of the template's `forge.md`. CLAUDE.md is judged part by part: the text
under a `##` heading, and each `###` part. One line is printed for each part that is Forge's:

    MOVED|<part>    its text is one the template once shipped: it leaves CLAUDE.md
    KEPT|<part>     the project changed it, or Forge's rules stand in it under another heading: it stays whole
    MISSING|<part>  the baseline has it, CLAUDE.md does not: deleted by the project, and forge.md brings it back
    NOTE|<path>     KEPT and MISSING in full, with what to do, written into the backup folder

A section of the project's own that only shares a name with Forge's is passed over. "Once shipped" is read from the git
history of CLAUDE.template.md; without a full one, the project's baseline stands in for it. The parts leave the baseline
in any case, so the three-way merge that follows takes what stays for the project's own text, and a MISSING part is
named once. A KEPT part is named by every update for as long as a rule of Forge stands in it.

Runs from `update.sh`; not installed into projects. Exit 1 on an error; run it again then.
"""
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from merge_checklists import git, read, write  # noqa: E402  (sibling module; path set above)

TEMPLATE = ".claude/templates/CLAUDE.template.md"
RULES = ".claude/rules/forge.md"
HEADING = re.compile(r"^(##|###) (.+?)\s*$")
FENCE = re.compile(r"^ {0,3}(?:(`{3,})[^`]*|(~{3,}).*)$")   # CommonMark: no backtick after an opening backtick fence
SOURCE_ROOT = re.compile(r"NOT inside `[^`]*`")   # the only project value the moved sections ever had
RULE_LENGTH = 40   # a shorter line of an old template ("docs/", "This file is:") is no sign of Forge's text
NOTE = "claude-md-to-finish.md"
INTRO = f"""# CLAUDE.md: finish moving Forge's rules

Forge's rules used to be in this project's `CLAUDE.md`. They are now in `{RULES}`, which every update replaces: never edit
it. The parts below were not in Forge's own words, so the update left the decision to you. Until it is made, Claude may
follow either of two copies that contradict each other.

1. For each part, compare it with `{RULES}` and with the rest of `CLAUDE.md`. Ask the user, one at a time, whether each
   line that is theirs, that they changed or that they had deleted still holds. No: it goes. Said elsewhere already: it
   goes. Yes: a rule goes into `.claude/rules/project.md`, and where it replaces or drops a rule of Forge it names that
   rule; a fact about the project goes into the fitting section of `CLAUDE.md`.
2. Delete each part that is still in `CLAUDE.md` whole, Forge's old lines and an emptied `##` heading included.
3. Search the project's own files for texts that look for one of Forge's rules in `CLAUDE.md`, by section name or by
   number, and point them to `{RULES}`.

`CLAUDE.md` as it was before the move is beside this file or in an older folder next to it.
"""


def parts(text):
    """[(section, sub, [raw lines])]: `sub` is "" for the text under a `##` heading; the first section is ""."""
    out, fence = [("", "", [])], ""
    for raw in text.split("\n"):
        line = raw.rstrip()
        heading = None if fence else HEADING.match(line)
        if fence:
            if re.fullmatch(rf" {{0,3}}{re.escape(fence[0])}{{{len(fence)},}}", line):
                fence = ""
        elif FENCE.match(line):
            fence = FENCE.match(line)[1] or FENCE.match(line)[2]
        if heading:
            out.append((heading[2], "", []) if heading[1] == "##" else (out[-1][0], heading[2], []))
        out[-1][2].append(raw)
    return out


def body(lines):
    """The lines that carry text, without the heading, spelled so that copies compare equal."""
    lines = [SOURCE_ROOT.sub("NOT inside `.`", line.rstrip()) for line in lines if line.strip()]
    return tuple(lines[1:] if lines and HEADING.match(lines[0]) else lines)


def shipped(template):
    """Every text CLAUDE.template.md had; [] without a full git history."""
    status, shallow = git(template, "rev-parse", "--is-shallow-repository")
    if status or shallow.strip() != "false":
        return []
    texts = [git(template, "show", f"{commit}:{TEMPLATE}") for commit in git(template, "log", "--format=%H", "--", TEMPLATE)[1].split()]
    return [text for status, text in texts if not status]


def title(section, sub):
    return f"{section} → {sub}" if sub else section or "the top of the file"


def judge(text, base, moved, texts):
    """(text without Forge's parts, moved names, {kept name: (own lines, Forge's lines it lacks)}, {missing name: lines})."""
    known, rules, others = {}, set(), set()
    for section, sub, lines in (part for one in texts for part in parts(one)):
        if section in moved:
            known.setdefault((section, sub), set()).add(body(lines))
            rules.update(line for line in body(lines) if len(line) >= RULE_LENGTH)
        else:
            others.update(body(lines))
    rules -= others
    had = {(section, sub): body(lines) for section, sub, lines in parts(base) if section in moved and body(lines)}
    all_lines = {line for _, _, lines in parts(text) for line in body(lines)}
    out, gone, kept, seen, held = [], [], {}, set(), []   # held: a `##` heading that stays only when a part under it does
    for section, sub, lines in parts(text):
        own, key = body(lines), (section, sub)
        held = held if sub else []
        if section in moved and not sub and not own:
            held = lines
            continue
        seen.add(key)
        if own in known.get(key, ()):
            gone.append(title(*key))
            held = held if sub else lines[:1] + [""]
            continue
        if key in had or rules & set(own):
            kept[title(*key)] = ([line for line in own if line not in rules], [line for line in had.get(key, ()) if line not in all_lines])
        out, held = out + held + lines, []
    missing = {title(*key): lines for key, lines in had.items() if key not in seen and not rules & set(lines) & all_lines}
    return "\n".join(out), gone, kept, missing


def without(text, moved):
    return "\n".join(line for section, _, lines in parts(text) if section not in moved for line in lines)


def point(text, line, after):
    """`text` with the paragraph that points to forge.md, below the line the template has it under, else the first line."""
    if RULES in text:
        return text
    lines = text.split("\n")
    at = next((i for i, one in enumerate(lines) if one.rstrip() == after), 0)
    return "\n".join(lines[:at + 1] + ["", line] + lines[at + 1:])


def note(kept, missing):
    listed = lambda label, lines: [f"\n{label}\n"] + [f"    {line}" for line in lines] if lines else []
    out = [INTRO]
    for name, (own, lacks) in kept.items():
        out += [f"\n## Still in CLAUDE.md: {name}"] + listed("Yours, or changed by you:", own) + listed("Forge's, changed or deleted by you (deleted ones are back in forge.md):", lacks)
    for name, lines in missing.items():
        out += [f"\n## Not in CLAUDE.md any more: {name}"] + listed("Forge had it there, and has it in forge.md now:", lines)
    return "\n".join(out) + "\n"


def main(argv):
    dry = "--dry-run" in argv
    backup = argv[argv.index("--backup") + 1] if "--backup" in argv else None
    template, project = [a for a in argv if not a.startswith("--") and a != backup][:2]
    path = os.path.join(project, "CLAUDE.md")
    base_path = os.path.join(project, ".claude", ".baseline", "CLAUDE.md")
    if not os.path.isfile(path):
        return 0
    if not dry and not (os.path.isfile(os.path.join(project, RULES)) and read(os.path.join(project, RULES)).strip()):
        print(f"{RULES} is not in the project")
        return 1
    moved = {section for section, _, _ in parts(read(os.path.join(template, RULES))) if section}
    fresh = [line for line in read(os.path.join(template, TEMPLATE)).split("\n") if line.strip()]
    at = next(i for i, line in enumerate(fresh) if RULES in line)
    text, base = read(path), read(base_path) if os.path.isfile(base_path) else ""
    new, gone, kept, missing = judge(text, base, moved, shipped(template) or [base])
    if base or gone:
        new = point(new, fresh[at], fresh[at - 1])
    if not dry:
        if backup and (new != text or kept or missing):
            os.makedirs(backup, exist_ok=True)
        if new != text:
            if backup:
                shutil.copy2(path, os.path.join(backup, "CLAUDE.md"))
            write(path, new)
        stripped = point(without(base, moved), fresh[at], fresh[at - 1])
        if base and stripped != base:
            write(base_path, stripped)
        if backup and (kept or missing):
            write(os.path.join(backup, NOTE), note(kept, missing))
            print(f"NOTE|{os.path.relpath(os.path.join(backup, NOTE), project)}")
    for label, names in (("MOVED", gone), ("KEPT", kept), ("MISSING", missing)):
        for name in names:
            print(f"{label}|{name}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")
    try:
        sys.exit(main(sys.argv[1:]))
    except (OSError, UnicodeError) as error:
        print(error)
        sys.exit(1)
