"""Take Forge's rules out of a project's CLAUDE.md; they are in `.claude/rules/forge.md` now.

`move()` changes the text only; `merge_derived.py` calls it and writes the result, merged, with the baseline: a file that
cannot be merged keeps its rules.

The sections that moved are the `##` headings of the template's `forge.md`. CLAUDE.md is judged part by part: the text
under a `##` heading, and each `###` part. One line is to be printed for each part that is Forge's:

    MOVED|<part>   its text is one the template once shipped: it leaves CLAUDE.md
    KEPT|<part>    the project has lines of its own in it: they stay under its heading, Forge's lines leave
    BACK|<part>    the project had deleted rules of it from CLAUDE.md, and forge.md has them

Two things only the user can settle become records, for the one question at the end of the update: a line that stays
although forge.md has a rule on the same thing (Claude would read both), and a rule in forge.md that the project had
deleted. A line of the project's own that forge.md says nothing about is no question.

A section of the project's own that only shares a name with Forge's is passed over. "Once shipped" is read from the git
history of CLAUDE.template.md; without a full one nothing is changed, for the project's baseline may hold its own words
too. The baseline stays: the merge that follows leaves these parts out of it.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from merge_checklists import git, likeness, read, write  # noqa: E402  (sibling module; path set above)

TEMPLATE = ".claude/templates/CLAUDE.template.md"
RULES = ".claude/rules/forge.md"
HEADING = re.compile(r"^(##|###) (.+?)\s*$")
FENCE = re.compile(r"^ {0,3}(?:(`{3,})[^`]*|(~{3,}).*)$")   # CommonMark: no backtick after an opening backtick fence
SOURCE_ROOT = re.compile(r"NOT inside `[^`]*`")   # the only project value the moved sections ever had
NO_HISTORY = "this copy of Forge has no full git history (an archive or a shallow clone): use a full clone"
RULE_LENGTH = 40   # a shorter line of an old template ("docs/", "This file is:") is no sign of Forge's text
ALIKE = 0.45   # likeness() from which two rules are about the same thing
SAME_RULE = 0.6   # the same, in a part that Forge never wrote as it stands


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


def versions(template, path, moved=()):
    """Every text the template file had, newest first; none when the history is cut off (a shallow clone, an archive)."""
    texts = []
    if git(template, "rev-parse", "--is-shallow-repository")[1].strip() != "false":
        return texts
    for commit in git(template, "log", "--format=%H", "--", path)[1].split():
        status, text = git(template, "show", f"{commit}:{path}")
        text = without(text.replace("\r\n", "\n"), moved).rstrip("\n")
        if not status and text not in texts:
            texts.append(text)
    return texts


def title(section, sub):
    return f"{section} → {sub}" if sub else section or "the top of the file"


def lead(line):
    """The bold name a rule starts with ("" when it has none)."""
    match = re.match(r"\s*(?:\d+\.|[-*])\s+\*\*(.+?)\*\*", line)
    return match.group(1).lower() if match else ""


def twin(line, rules):
    """The rule of forge.md on the same thing as this line, or None."""
    named = [rule for rule in rules if lead(rule) and lead(rule) == lead(line)]
    if named:
        return named[0]
    score, rule = max(((likeness(line, rule), rule) for rule in rules), default=(0, None))
    return rule if score >= ALIKE else None


def own_lines(lines, forges):
    """A part without Forge's lines. A line that an own one hangs on stays: the item above it, the code block around it."""
    keep = [bool(line.strip()) and SOURCE_ROOT.sub("NOT inside `.`", line.rstrip()) not in forges for line in lines]
    keep[0] = True
    fence, start = "", 0
    for i, line in enumerate(line.rstrip() for line in lines):
        if fence and re.fullmatch(rf" {{0,3}}{re.escape(fence[0])}{{{len(fence)},}}", line):
            inside = any(keep[start + 1:i])
            keep[start:i + 1] = [inside] * (i + 1 - start)
            fence = ""
        elif not fence and FENCE.match(line):
            fence, start = FENCE.match(line)[1] or FENCE.match(line)[2], i
    depth = lambda line: len(line) - len(line.lstrip())
    for i in range(len(lines) - 1, 0, -1):
        if keep[i] and depth(lines[i]):
            above = next((j for j in range(i - 1, 0, -1) if lines[j].strip() and depth(lines[j]) < depth(lines[i])), None)
            if above is not None:
                keep[above] = True
    out = []
    for i, line in enumerate(lines):
        if keep[i] or not line.strip() and out and out[-1].strip():
            out.append(line)
    return out if any(keep[1:]) else []


def judge(text, base, moved, texts, now):
    """(text without Forge's parts, moved names, {kept name: [(own line, forge.md's on the same thing)]},
    {part: rules the project had deleted, in forge.md's words}). `now`: the rules of forge.md."""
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
    out, gone, kept, back, seen, held = [], [], {}, {}, set(), []   # held: a `##` heading that stays only when a part under it does

    def deleted(key):
        lacks = [line for line in had.get(key, ()) if line not in all_lines and len(line) >= RULE_LENGTH]
        found = [rule for rule in (twin(line, now) for line in lacks) if rule and rule not in {one for pairs in kept.values() for _, one in pairs}]
        if found:
            back[title(*key)] = list(dict.fromkeys(found))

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
            shipped_here = rules | {line for one in known.get(key, ()) for line in one}
            lines = own_lines(lines, shipped_here)
            if lines:
                kept[title(*key)] = [(line.strip(), twin(line, now)) for line in lines[1:] if (len(line.strip()) >= RULE_LENGTH or lead(line))
                                     and SOURCE_ROOT.sub("NOT inside `.`", line.rstrip()) not in shipped_here]
            else:
                gone.append(title(*key))
            deleted(key)
            if not lines:
                held = held if sub else [f"## {section}", ""]
                continue
        elif section in moved and had:   # the project's own wording throughout; named in the update that moves the rules
            pairs = [(line.strip(), rule) for line, rule in ((line, twin(line, now)) for line in own) if rule and likeness(line, rule) >= SAME_RULE]
            if pairs:
                kept[title(*key)] = pairs
        out, held = out + held + lines, []
    for key, lines in had.items():
        if key not in seen and not rules & set(lines) & all_lines:
            deleted(key)
    return "\n".join(out), gone, kept, back


def without(text, moved):
    return "\n".join(line for section, _, lines in parts(text) if section not in moved for line in lines)


def point(text, line, after):
    """`text` with the paragraph that points to forge.md, below the line the template has it under, else the first line."""
    if RULES in text:
        return text
    lines = text.split("\n")
    at = next((i for i, one in enumerate(lines) if one.rstrip() == after), 0)
    return "\n".join(lines[:at + 1] + ["", line] + lines[at + 1:])


def move(template, project, text, base):
    """(CLAUDE.md without Forge's rules, the records for the user, what to print). `base`: its saved baseline, or ""."""
    if not (os.path.isfile(os.path.join(project, RULES)) and read(os.path.join(project, RULES)).strip()):
        raise ValueError(f"{RULES} is not in the project")
    texts = versions(template, TEMPLATE)
    if not texts:
        raise ValueError(NO_HISTORY)
    if RULES in text:   # moved before; a baseline that still has the rules missed that, and none of them counts as deleted
        base = ""
    forge_md = parts(read(os.path.join(template, RULES)))
    moved = {section for section, _, _ in forge_md if section}
    now = [line for _, _, lines in forge_md for line in body(lines) if len(line) >= RULE_LENGTH or lead(line)]
    fresh = [line for line in read(os.path.join(template, TEMPLATE)).split("\n") if line.strip()]
    at = next(i for i, line in enumerate(fresh) if RULES in line)
    new, gone, kept, back = judge(text, base, moved, texts, now)
    if base or gone:
        new = point(new, fresh[at], fresh[at - 1])
    records = [{"kind": "rule", "file": "CLAUDE.md", "part": part, "yours": line, "forges": rule}
               for part, pairs in kept.items() for line, rule in pairs if rule]
    records += [{"kind": "back", "part": part, "forges": rule} for part, rules in back.items() for rule in rules]
    records += [{"kind": "moved", "name": name} for name in sorted({name for part in [*gone, *kept] for name in part.split(" → ")})]
    return new, records, [f"{label}|{name}" for label, names in (("MOVED", gone), ("KEPT", kept), ("BACK", back)) for name in names]
