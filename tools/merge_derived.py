#!/usr/bin/env python3
"""Bring a file that was made from a template (an agent, CLAUDE.md) up to the template, and keep what the project wrote.

    merge_derived.py <template dir> <project dir> <template path> <project path> --config <json> --baseline <file>
                     --new <file> [--choices <jsonl file>] [--dry-run]
    merge_derived.py --nearest <template dir> <template path> <file>     prints the shipped text most like the file

`--new` is the template's present text with the project's values in it. The other two sides of the merge are the project's
file and the template text it started from. The saved baseline is not trusted to be that text: a change made to the whole
repository at once ("rename main to dev") also changes baselines, and a project line that stands in the baseline would be
replaced as if it were Forge's. So the start is a text the template really shipped, read from its git history: of the
versions not older than the baseline's, the one most like the project's file. The baseline only says which values stood in
the placeholders. Without a full git history (an archive, a shallow clone) the baseline is all there is.

Where both sides changed, each line is judged by where it comes from:
- a line Forge once shipped goes when the template has dropped or reworded it;
- a line of the project always stays, beside what Forge added;
- one line that both changed takes both changes when they are in different places of the line;
- else the project's line stays, and the pair goes into `--choices`, for the one question at the end of the update.
A line the project deleted stays deleted. No conflict marker is ever written.

Afterwards every project line of the old file is looked for in the new one; a missing one stops the merge. Only a value
that `project-config.json` now gives differently may go, and `VALUE|<old line>` is printed for it.

Runs from `update.sh`; not installed into projects. Exit 0: merged. 1: nothing written, the reason is printed.
"""
import argparse
import difflib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import move_forge_rules  # noqa: E402  (sibling modules; path set above)
from merge_checklists import git, likeness, read, write  # noqa: E402

NUMBER = re.compile(r"^(\s*)(\d+)\. ")
SLOT = re.compile(r"\{\{([A-Z_]+)\}\}")
LABEL = re.compile(r"(?:- |#\. )?\*\*(.+?)\*\*|([A-Za-z][\w-]*):(?= )")   # what a line is about: `**Lint**`, `tools:`
FENCE = re.compile(r"^\s*(```|~~~)")
LIST_FIELD = re.compile(r"^(tools|disallowedTools|skills): (?!\[)(.+)$")
SAME, EDITED = 0.6, 0.45   # likeness() of two wordings with no common origin known, and of a line and its edit


def norm(line):
    """A line without its list number: items move up and down when others come or go."""
    return NUMBER.sub(r"\1#. ", line.rstrip())


def glue(line):
    """A line that says nothing by itself: blank, a fence, a rule, a table's separator."""
    return not re.search(r"\w", line) or bool(FENCE.match(line))


def render(text, values):
    """[(line, 0 all Forge's, 1 Forge's with a value of the project in it, 2 all the project's)] of a template text."""
    out = []
    for line in text.split("\n"):
        filled = SLOT.sub(lambda m: values.get(m.group(1), m.group(0)), line)
        whose = 0 if filled == line else 1 if SLOT.sub("", line).strip() else 2
        out += [(one, whose) for one in filled.split("\n")]
    return out


def lines(pairs):
    return [line for line, _ in pairs]


def ratio(one, other):
    return difflib.SequenceMatcher(None, one, other, autojunk=False).ratio()


def versions(template, path, moved):
    """Every text the template file had, newest first; [] without a full git history."""
    status, shallow = git(template, "rev-parse", "--is-shallow-repository")
    if status or shallow.strip() != "false":
        return []
    texts = []
    for commit in git(template, "log", "--format=%H", "--", path)[1].split():
        status, text = git(template, "show", f"{commit}:{path}")
        text = text.replace("\r\n", "\n")
        if not status and text not in texts:
            texts.append(text)
    return [move_forge_rules.without(text, moved) for text in texts] if moved else texts


def old_values(text, baseline, config):
    """The values that stood in the placeholders when `baseline` was made from the template text `text`."""
    values, source = dict(config), text.split("\n")
    fixed = [(i, line) for i, line in enumerate(source) if not SLOT.search(line)]
    blocks = difflib.SequenceMatcher(None, [line for _, line in fixed], baseline, autojunk=False).get_matching_blocks()
    place = {fixed[a + k][0]: b + k for a, b, size in blocks for k in range(size)}
    for i, line in enumerate(source):
        names = SLOT.findall(line)
        if not names:
            continue
        if line.strip() == "{{%s}}" % names[0]:
            before = next((place[j] for j in range(i - 1, -1, -1) if j in place), None)
            after = next((place[j] for j in range(i + 1, len(source)) if j in place), None)
            near = all(j in place for j in (i - 1, i + 1) if 0 <= j < len(source))
            if near and before is not None and (after is not None or i == len(source) - 1):
                values[names[0]] = "\n".join(baseline[before + 1:after])
            continue
        pattern = re.compile("(.*)".join(re.escape(part) for part in SLOT.split(line)[::2]) + r"\Z")
        found = {m.groups() for m in map(pattern.match, baseline) if m}
        if len(found) == 1 and re.search(r"\w{3}", SLOT.sub("", line)):
            for name, value in zip(names, found.pop()):
                if name not in ("COMMIT_ATTRIBUTION",):
                    values[name] = value
    return values


def covers(mine, new):
    """A list field of the project that names everything Forge's names."""
    field = [LIST_FIELD.match(line) for line in (mine, new)]
    return all(field) and set(re.split(r",\s*", field[1].group(2))) <= set(re.split(r",\s*", field[0].group(2)))


def merge_words(mine, base, new):
    """`base` with both changes when they lie apart; None when they meet."""
    field = [LIST_FIELD.match(line) for line in (mine, base, new)]
    if all(field) and len({m.group(1) for m in field}) == 1:
        own, old, now = ([one.strip() for one in m.group(2).split(",")] for m in field)
        kept = [one for one in now if one in own or one not in old]
        return f"{field[0].group(1)}: " + ", ".join(kept + [one for one in own if one not in old and one not in kept])
    words = [re.findall(r"\s+|[^\s]+", line) for line in (mine, base, new)]
    changes = []
    for side in (0, 2):
        codes = difflib.SequenceMatcher(None, words[1], words[side], autojunk=False).get_opcodes()
        changes += [(i1, i2, words[side][j1:j2], side) for op, i1, i2, j1, j2 in codes if op != "equal"]
    changes.sort(key=lambda one: one[:2])
    unique = []
    for one in changes:
        if unique and unique[-1][:3] == one[:3]:
            continue   # the same change on both sides
        if unique and unique[-1][3] != one[3] and one[0] <= unique[-1][1] + 5:   # fewer than three words between them
            return None
        unique.append(one)
    out, at = [], 0
    for i1, i2, text, _ in unique:
        out += words[1][at:i1] + text
        at = i2
    return "".join(out + words[1][at:])


class Merge:
    """One file's merge. `known`: lines Forge shipped; `values`: those that can differ from Forge's text only
    in a value of the project."""

    def __init__(self, known, values):
        self.known, self.values, self.choices, self.combined = known, values, [], set()

    def own(self, line):
        return not glue(line) and norm(line) not in self.known

    def best(self, line, others, least):
        """The index in `others` ({index: line}) of the line most like this one; one with the same label comes first."""
        label = lambda text: (LABEL.match(norm(text)) or [""])[0]
        scored = [(likeness(norm(line), norm(other)) + (label(line) != "" and label(line) == label(other)), -at)
                  for at, other in others.items() if not glue(other)]
        score, at = max(scored, default=(0, 0))
        return -at if score >= least else None

    def hunk(self, mine, base, new):
        changed = [line for one, other in ((base, new), (new, base)) for line in one if line not in other and not glue(line)]
        if changed and all(norm(line) in self.values for line in changed):
            return mine   # only the project's values differ, and the file holds the project's later words
        in_mine, in_new = {norm(l) for l in mine}, {norm(l): i for i, l in enumerate(new) if not glue(l)}
        in_base = {norm(l) for l in base}
        is_own = [self.own(l) and norm(l) not in in_new and norm(l) not in in_base for l in mine]
        from_base = {i + k for i, _, size in difflib.SequenceMatcher(None, mine, base, autojunk=False).get_matching_blocks() for k in range(size)}
        for i, line in enumerate(mine):   # a fence or a table's separator that the project added belongs to its lines around it
            if glue(line) and line.strip() and i not in from_base:
                is_own[i] = any(0 <= j < len(mine) and is_own[j] and mine[j].strip() for j in (i - 1, i + 1))
        # What became of each line of the base in the new text
        became, free = {}, {i: l for i, l in enumerate(new) if norm(l) not in in_base}
        for i, line in enumerate(base):
            if norm(line) in in_new:
                became[i] = in_new[norm(line)]
        for i, line in enumerate(base):
            if i not in became and not glue(line):
                at = self.best(line, free, EDITED)
                if at is not None:
                    became[i] = at
                    free.pop(at)

        def after_base(i):
            """Where a line that follows line i of the base goes: behind everything that stands in its place now."""
            if i in became:
                return became[i]
            at = min((became[j] for j in became if j > i), default=len(new)) - 1
            while at >= 0 and not new[at].strip():
                at -= 1
            return at

        # Which line of the base, or of the new text, each project line rewords
        place = {norm(l): i for i, l in enumerate(base) if not glue(l)}
        slots, dropped, after = {i: [line] for i, line in enumerate(new)}, set(), {}
        gone = {i: l for i, l in enumerate(base) if norm(l) not in in_mine and not glue(l)}
        anchor, blanks = -1, []
        old_forge = [l for i, l in enumerate(mine) if not is_own[i] and not glue(l) and norm(l) not in in_new]
        for i, line in enumerate(mine):
            if not is_own[i]:
                if not line.strip():
                    blanks.append(line)
                    continue
                if blanks and is_own[i - len(blanks) - 1] and i > len(blanks) and after.get(anchor):
                    after[anchor] += blanks[:1]
                blanks = []
                at = in_new.get(norm(line))
                if at is None and norm(line) in place:
                    at = after_base(place[norm(line)])
                elif at is None and not glue(line):
                    at = self.best(line, dict(enumerate(new)), EDITED)
                anchor = anchor if at is None else at
                continue
            source = self.best(line, gone, EDITED) if not glue(line) else None
            at = None
            if source is not None:
                old = gone.pop(source)
                at = became.get(source)
                if at is not None and norm(new[at]) != norm(old):
                    both = merge_words(NUMBER.sub(r"\1", line), NUMBER.sub(r"\1", old), NUMBER.sub(r"\1", new[at]))
                    if both is not None:
                        self.combined.add(norm(line))
                        number = NUMBER.match(line)
                        line = (number.group(0) if number else "") + (both[len(number.group(1)):] if number else both)
                    elif norm(new[at]) not in self.values:
                        self.choices.append((line, new[at]))
            elif not glue(line):
                at = self.best(line, free, SAME)
                if at is not None:
                    free.pop(at)
                    if norm(new[at]) not in self.values and not covers(line, new[at]):
                        self.choices.append((line, new[at]))
            if at is not None:
                slots[at] = [line]
                anchor, blanks = at, []
            else:
                if i == len(blanks) or not is_own[i - 1 - len(blanks)]:   # behind what Forge has added at this place
                    while anchor + 1 < len(new) and anchor + 1 in free and new[anchor + 1].strip():
                        anchor += 1
                after.setdefault(anchor, []).extend(blanks + [line])
                blanks = []
        for line in old_forge:   # another version's wording of a line, so that line was not deleted
            if gone and norm(line) not in place:
                at = self.best(line, gone, EDITED)
                gone.pop(next(iter(gone)) if at is None else at)
        dropped.update(became[i] for i in gone if i in became)   # deleted by the project
        out = list(after.get(-1, []))
        for i in range(len(new)):
            out += ([] if i in dropped else slots[i]) + after.get(i, [])
        return out

    def run(self, mine, base, new):
        out = []
        for part in chunks(mine, base, new):
            ours, old, now = part
            forges = any(not self.own(line) and not glue(line) and line not in old for line in ours)   # of another version
            out += now if ours == old else ours if now == ours or now == old and not forges else self.hunk(*part)
        return out


def chunks(mine, base, new):
    """The three texts cut where all of them agree: [(mine, base, new)]. Agreement on blank lines and fences alone cuts
    nothing: such a line is no sign that the texts around it belong together."""
    at = [{}, {}]
    for side, text in enumerate((mine, new)):
        for i, j, size in difflib.SequenceMatcher(None, base, text, autojunk=False).get_matching_blocks():
            at[side].update({i + k: j + k for k in range(size)})
    agreed = [(at[0][i], i, at[1][i]) for i in range(len(base)) if i in at[0] and i in at[1]] + [(len(mine), len(base), len(new))]
    runs_of, last = [], None
    for one in agreed:
        if last and all(b == a + 1 for a, b in zip(last, one)):
            runs_of[-1].append(one)
        else:
            runs_of.append([one])
        last = one
    out, start = [], (0, 0, 0)
    for run in runs_of:
        if run[-1][1] < len(base) and all(glue(base[i]) for _, i, _ in run):
            continue
        out.append(tuple(text[a:b] for text, a, b in zip((mine, base, new), start, run[0])))
        same = [base[i] for _, i, _ in run if i < len(base)]
        out.append((same, same, same))
        start = tuple(i + 1 for i in run[-1])
    return [part for part in out if any(part)]


def runs(text):
    """The numbered lists: [[index of each item's line]]; text between two items that is not indented ends a list."""
    out, current, fenced = [], [], False
    for i, line in enumerate(text):
        fenced ^= bool(FENCE.match(line))
        if fenced:
            continue
        if re.match(r"\d+\. ", line):
            current.append(i)
        elif line.strip() and not line[0].isspace() or not line.strip() and not re.match(r"\s|\d+\. ", "".join(text[i + 1:i + 2])):
            out, current = out + [current], []
    return [one for one in out + [current] if one]


def renumber(text, before):
    """Number a list anew when the merge left a gap or a double; one the project itself numbers so stays."""
    numbers = lambda text, run: [int(text[i].split(".")[0]) for i in run]
    known = [numbers(before, run) for run in runs(before)]
    for run in runs(text):
        have = numbers(text, run)
        if have != list(range(have[0], have[0] + len(have))) and have not in known:
            for number, i in enumerate(run, have[0]):
                text[i] = re.sub(r"^\d+", str(number), text[i])
    return text


def tidy(text, *sources):
    """Where the merge put lines together that stood so in no source: one blank line, and one before a heading."""
    together = {pair for source in sources for pair in zip(source, source[1:])}
    out = []
    for line in text:
        before = out[-1] if out else ""
        if out and (before, line) not in together:
            if not line.strip() and not before.strip():
                continue
            if re.match(r"#{2,4} ", line) and before.strip():
                out.append("")
        out.append(line)
    return out


def start(texts, mine, baseline, config):
    """(the template text the project's file started from, rendered; the values of then; its lines as shipped)."""
    if not texts:
        return baseline, dict(config), []
    scores = [(ratio(lines(render(text, config)), baseline), -i) for i, text in enumerate(texts)]
    oldest = -max(scores)[1]
    values = old_values(texts[oldest], baseline, config)
    near = max((ratio(lines(render(text, values)), mine), -(oldest - i)) for i, text in enumerate(texts[:oldest + 1]))
    text = texts[oldest + near[1]]
    return lines(render(text, values)), values, text.split("\n")


def merge(template, source, project_name, mine_text, baseline_text, new_text, config):
    """(the merged text, [(the project's line, Forge's)], [lines whose value project-config.json changed])."""
    clean = lambda text: text.replace("\r\n", "\n").rstrip("\n").split("\n")
    mine, baseline, new = clean(mine_text), clean(baseline_text), clean(new_text)
    moved = set()
    if project_name == "CLAUDE.md":
        moved = {name for name, _, _ in move_forge_rules.parts(read(os.path.join(template, move_forge_rules.RULES))) if name}
    texts = versions(template, source, moved)
    base, values, shipped = start(texts, mine, baseline, config)
    present = read(os.path.join(template, source)).replace("\r\n", "\n").split("\n")
    sets = known, mixed, whole = set(), set(), set()
    for text in texts + ["\n".join(present)]:
        for filled in (values, config):
            for line, whose in render(text, filled):
                sets[whose].add(norm(line))
    if not texts:
        known.update({norm(line) for line in baseline} - mixed - whole)
    for raw in set(shipped) & set(present):   # Forge has not touched the line, only a value in it can differ
        whole.update(norm(line) for filled in (values, config) for line, whose in render(raw, filled) if whose)
    work = Merge(known | mixed, whole - known)
    out = tidy(renumber(work.run(mine, base, new), mine), mine, new)
    have, values_gone = {norm(line) for line in out}, []
    changed = {norm(line) for one in present for line, is_value in render(one, values) if is_value and render(one, config) != render(one, values)}
    for line in mine:
        if glue(line) or norm(line) in have | known | work.combined:
            continue
        if norm(line) in changed:
            values_gone.append(line)
        elif norm(line) not in mixed:
            raise ValueError(f"a line of yours would be lost: {line.strip()[:120]}")
    end = "\r\n" if mine_text.count("\r\n") * 2 > mine_text.count("\n") else "\n"
    return end.join(out) + (end if mine_text.endswith("\n") else ""), work.choices, values_gone


def main(argv):
    if argv[:1] == ["--nearest"]:
        template, source, saved = argv[1:]
        text = read(saved)
        texts = versions(template, source, set())
        sys.stdout.write(max(texts, key=lambda one: ratio(one.split("\n"), text.split("\n"))) if texts else text)
        return 0
    parser = argparse.ArgumentParser()
    for name in ("template", "project", "source", "target"):
        parser.add_argument(name)
    for name in ("--config", "--baseline", "--new"):
        parser.add_argument(name, required=True)
    parser.add_argument("--choices")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    path = os.path.join(args.project, args.target)
    config = json.loads(read(args.config) or "{}")
    config = {key: value if isinstance(value, str) else json.dumps(value) for key, value in config.items()}
    old = read(path)
    text, choices, values_gone = merge(args.template, args.source, args.target, old, read(args.baseline), read(args.new), config)
    if not args.dry_run:
        if text != old:
            write(path, text)
        write(args.baseline, read(args.new))
        if args.choices:
            with open(args.choices, "a", encoding="utf-8", errors="surrogateescape") as out:
                for yours, forges in choices:
                    out.write(json.dumps({"kind": "line", "file": args.target, "yours": yours, "forges": forges}) + "\n")
    print(f"CHOICES|{len(choices)}")
    for line in values_gone:
        print(f"VALUE|{line.strip()}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")
    try:
        sys.exit(main(sys.argv[1:]))
    except (OSError, UnicodeError, ValueError) as error:
        print(error)
        sys.exit(1)
