#!/usr/bin/env python3
"""Bring a file that was made from a template (an agent, CLAUDE.md) up to the template, and keep what the project wrote.

    merge_derived.py <template dir> <project dir> <template path> <project path> --config <json> --baseline <file>
                     --new <file> --choices <jsonl file> --backup <dir>
    merge_derived.py --nearest <template dir> <template path> <file>     prints the shipped text most like the file

A three-way merge, line by line: what only the project changed stays, what only the template changed arrives. Where both
changed a place the project's text stays, and the pair goes into `--choices` for the one question at the end of the
update. The same where the template's change would move a project line under another heading or list item. No line is ever
composed of both sides, but for a list of tools in the frontmatter; that one is named in `--choices` too.

The middle of the merge is a text the template really shipped, read from its git history. The saved baseline says which
one and which values stood in the placeholders. It is not used itself: a change made to the whole repository at once
("rename main to dev") also changes baselines, and a project line in it would be taken for Forge's. A project that took
over a later text by hand starts from that version; what such a version has and the file lacks is asked about. So is
everything a file without a saved baseline lacks: it starts from the shipped text nearest to it.

The values of `project-config.json` are merged in a second step. `VALUE|<old line>` is printed for a line that got another.

`lost()` then compares the project's lines before and after. When it finds one missing or moved, nothing is written.
`CHANGED|` is printed when the file got another text.
Runs from `update.sh`; not installed into projects. Exit 0: merged. 1: nothing written, the reason is printed.
"""
import argparse
import collections
import difflib
import json
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import move_forge_rules  # noqa: E402  (sibling modules; path set above)
from merge_checklists import git, likeness, read, write  # noqa: E402

SLOT = re.compile(r"\{\{([A-Z_]+)\}\}")
LIST_FIELD = re.compile(r"^(tools|disallowedTools): (?!\[)(.+)$")
Change = collections.namedtuple("Change", "start end lines")   # base[start:end] became `lines`


def says(line):
    return bool(re.search(r"\w", line))


def ratio(one, other):
    return difflib.SequenceMatcher(None, one, other, autojunk=False).ratio()


def changes(base, other):
    """What turns `base` into `other`; in a rewritten block each line stands beside the line it rewords."""
    def split(a, b, c, d):
        score, i, j = max(((likeness(base[i], other[j]), i, j) for i in range(a, b) for j in range(c, d)), default=(0, 0, 0))
        if b - a < 2 and d - c < 2 or score < 0.45:
            return [Change(a, b, other[c:d])]
        return split(a, i, c, j) + [Change(i, i + 1, [other[j]])] + split(i + 1, b, j + 1, d)

    codes = difflib.SequenceMatcher(None, base, other, autojunk=False).get_opcodes()
    found = [one for op, a, b, c, d in codes if op != "equal" for one in split(a, b, c, d)]
    return [one for one in found if base[one.start:one.end] != one.lines]


def meet(one, other):
    """Both change the same lines, or one adds inside what the other changes."""
    return one.start < other.end and other.start < one.end


def join(base, ours, theirs):
    """`base` with both lists of changes. At one place Forge's lines come first, but its new headings after our lines."""
    out, at = [], 0
    points = sorted({(one.start, one.end) for one in ours + theirs})
    for start, end in points:
        out += base[at:start]
        forges = [line for one in theirs if one[:2] == (start, end) for line in one.lines]
        mine = [line for one in ours if one[:2] == (start, end) for line in one.lines]
        cut = next((i for i, line in enumerate(forges) if move_forge_rules.HEADING.match(line)), len(forges)) if mine else len(forges)
        while mine and 0 < cut < len(forges) and not forges[cut - 1].strip():
            cut -= 1
        out += forges[:cut] + mine + forges[cut:]
        at = max(at, end)
    return out + base[at:]


def places(text):
    """[(where it stands, line)]: the headings above it, the items it is indented under, the code block around it."""
    out, heads, fence, above = [], [], "", []
    for line in text:
        mark = move_forge_rules.FENCE.match(line)
        if fence:
            where = (*heads, fence)
            if re.fullmatch(r" {0,3}(`{3,}|~{3,})\s*", line) and line.strip()[0] == fence.strip()[0] and len(line.strip()) >= len(re.match(r"\s*([`~]+)", fence)[1]):
                fence = ""
        else:
            title = re.match(r"(#{1,6}) ", line)
            if title:
                heads, above = [one for one in heads if len(one.split(" ")[0]) < len(title[1])], []
            depth = len(line) - len(line.lstrip())
            if line.strip():
                above = [one for one in above if one[0] < depth]
            where = (*heads, *(one for _, one in above)) if line.strip() else ()   # a blank line parts, it stands nowhere
            if title:
                heads.append(line)
            elif line.strip():
                above.append((depth, line))
            if mark:
                fence = line
        out.append((where, line))
    return out


def lost(mine, base, taken, out):
    """The first line of the project that `out` no longer has as often, in the same order and at the same place; or None.
    Only what a change of Forge's in `taken` removes may be fewer."""
    here = places(mine)
    after = iter(places(out))
    for _, _, start, end in (code[1:] for code in difflib.SequenceMatcher(None, base, mine, autojunk=False).get_opcodes() if code[0] != "equal"):
        for one in here[start:end]:
            if not any(one == other for other in after):
                return one[1]
    count = collections.Counter
    dropped = count(line for one in taken for line in base[one.start:one.end]) - count(line for one in taken for line in one.lines)
    return next(iter(count(mine) - dropped - count(out)), None)


def merge_lines(mine, base, new):
    """(the merged lines, [(ours, Forge's)] of the places that stay as the project has them)."""
    ours, open_places, taken = changes(base, mine), [], []
    own = collections.Counter(mine) - collections.Counter(base)
    for one in changes(base, new):
        met = [other for other in ours if meet(one, other) or one[:2] == other[:2]]
        added = [line for line in one.lines if says(line)]
        if one in met or one.start == one.end and added and all(own[line] for line in added):
            continue   # the project has it already
        repeats = one.start == one.end and any(line in other.lines for other in met for line in added)
        if any(meet(one, other) for other in met) or repeats or lost(mine, base, [one], join(base, ours, [one])) is not None:
            open_places.append((min([one.start, *(o.start for o in met)]), max([one.end, *(o.end for o in met)])))
        else:
            taken.append(one)
    pairs = []
    for start, end in sorted(set(open_places)):
        inside = lambda side: [Change(o.start - start, o.end - start, o.lines) for o in side if start <= o.start and o.end <= end]
        pair = tuple("\n".join(join(base[start:end], inside(side), [])).strip("\n") for side in (ours, changes(base, new)))
        if pair[0] != pair[1] and any(map(says, pair)):
            pairs.append(pair)
    out = join(base, ours, taken)
    gone = lost(mine, base, taken, out)
    if gone is not None:
        raise ValueError(f"a line of yours would be lost or moved: {gone.strip()[:120]!r}")
    return out, pairs


def render(text, values):
    return SLOT.sub(lambda m: values.get(m.group(1), m.group(0)), text).split("\n")


def old_values(text, baseline, config):
    """The values that stood in the placeholders when `baseline` was made from the template text `text`."""
    values, source = dict(config), text.split("\n")
    blocks = difflib.SequenceMatcher(None, source, baseline, autojunk=False).get_matching_blocks()
    place = {a + k: b + k for a, b, size in blocks for k in range(size)}
    place.update({-1: -1, len(source): len(baseline)})
    for i, line in enumerate(source):
        names = SLOT.findall(line)
        if names and line.strip() == "{{%s}}" % names[0]:
            if i - 1 in place and i + 1 in place:
                values[names[0]] = "\n".join(baseline[place[i - 1] + 1:place[i + 1]])
        elif names:
            pattern = re.compile("(.*)".join(re.escape(part) for part in SLOT.split(line)[::2]) + r"\Z")
            found = {m.groups() for m in map(pattern.match, baseline) if m}
            if len(found) == 1 and says(SLOT.sub("", line)):
                values.update(zip(names, found.pop()))
    return values


def versions(template, path, moved=()):
    """Every text the template file had, newest first; none when the history is cut off (a shallow clone, an archive)."""
    texts = []
    if git(template, "rev-parse", "--is-shallow-repository")[1].strip() != "false":
        return texts
    for commit in git(template, "log", "--format=%H", "--", path)[1].split():
        status, text = git(template, "show", f"{commit}:{path}")
        text = move_forge_rules.without(text.replace("\r\n", "\n"), moved).rstrip("\n")
        if not status and text not in texts:
            texts.append(text)
    return texts


def start(texts, mine, baseline, config):
    """(the shipped text the file started from, the values of then, the baseline is that text, its lines that the file
    lacks and may never have had)."""
    at = max(range(len(texts)), key=lambda i: (ratio(render(texts[i], old_values(texts[i], baseline, config)), baseline), -i))
    values = old_values(texts[at], baseline, config)
    first = render(texts[at], values)
    # the line that points to forge.md came a step before, and is no sign of a later version
    later = [text for text in texts[:at] if any(says(line) and line in mine and move_forge_rules.RULES not in line
                                                for line in set(render(text, values)) - set(first))]
    best = max([texts[at], *later], key=lambda text: ratio(render(text, values), mine))
    known = set(first) & set(baseline)
    return best, values, first == baseline, {line for line in render(best, config) if says(line) and line not in known
                                             and (line not in mine or LIST_FIELD.match(line) and line not in first)}


def tools_line(mine, base, new):
    """The project's line with the list of tools, with Forge's changes to that list in it; (index, line), or None."""
    found = [next(((i, LIST_FIELD.match(line)) for i, line in enumerate(text[:20]) if LIST_FIELD.match(line)), None) for text in (mine, base, new)]
    if not found[0] or not found[2] or found[0][1][1] != found[2][1][1]:
        return None
    ours, old, now = ([one.strip() for one in one[1][2].split(",")] if one else [] for one in found)
    if set(old) in (set(ours), set(now)):
        return None
    both = [one for one in ours if one in now or one not in old] + [one for one in now if one not in old and one not in ours]
    return found[0][0], f"{found[0][1][1]}: {', '.join(both)}" if both != ours else mine[found[0][0]]


def merge(template, source, target, mine_text, baseline_text, new_text, config):
    """(the merged text, the records for the user, [lines that got another value])."""
    clean = lambda text: text.replace("\r\n", "\n").rstrip("\n")
    moved = {name for name, _, _ in move_forge_rules.parts(read(os.path.join(template, move_forge_rules.RULES))) if name} if target == "CLAUDE.md" else ()
    texts = versions(template, source, moved)
    if not texts:
        raise ValueError("this copy of Forge has no full git history (an archive or a shallow clone): use a full clone")
    mine, end = clean(mine_text).split("\n"), "\r\n" if mine_text.count("\r\n") * 2 > mine_text.count("\n") else "\n"
    baseline = mine if baseline_text is None else move_forge_rules.without(clean(baseline_text), moved).rstrip("\n").split("\n")
    text, values, sure, unsure = start(texts, mine, baseline, config)
    if baseline_text is None and ratio(render(text, values), mine) < 0.5:
        raise ValueError("no starting text is saved for it, and it is like none that Forge shipped")
    then, base, new = render(text, values), render(text, config), clean(new_text).split("\n")
    records = []
    record = lambda kind, yours, forges: records.append({"kind": kind, "file": target, "yours": yours, "forges": forges})
    tools = tools_line(mine, base, new)
    if tools:
        at, line = tools
        if line != mine[at]:
            record("combined", mine[at], line)
        mine = mine[:at] + [line] + mine[at + 1:]
        base, new = ([line if LIST_FIELD.match(one) else one for one in text] for text in (base, new))
    valued, _ = merge_lines(mine, then, base)
    if not sure:   # the values of then are a guess: the file keeps its own
        for one in changes(mine, valued):
            record("value", "\n".join(mine[one.start:one.end]), "\n".join(one.lines))
        valued = mine
    out, pairs = merge_lines(valued, base, new)
    for one in changes(base, valued):
        missed = [line for line in base[one.start:one.end] if line in unsure and line in new and not LIST_FIELD.match(line)]
        if missed:
            pairs.append(("\n".join(one.lines), "\n".join(missed)))
    if any(map(LIST_FIELD.match, unsure)):   # the project wrote its list before Forge had one: an entry Forge dropped may be either's
        listed = lambda line: set(re.split(r", *", LIST_FIELD.match(line)[2])) if LIST_FIELD.match(line) else set()
        ours, now = (next(filter(listed, text[:20]), "") for text in (out, new))
        if (listed(ours) - listed(now)) & {one for text in texts for line in text.split("\n")[:20] for one in listed(line)}:
            pairs.append((ours, now))
    config_lines = {line for value in config.values() for line in value.split("\n")}
    for pair in pairs:
        if pair not in [(one["yours"], one["forges"]) for one in records]:
            record("value" if pair[1] and set(pair[1].split("\n")) <= config_lines else "line", *pair)
    values_gone = [line for one in changes(mine, valued) for line in mine[one.start:one.end] if says(line)]
    if "\n".join(out) == clean(mine_text):
        return mine_text, records, values_gone
    return end.join(out) + mine_text[len(mine_text.rstrip("\r\n")):], records, values_gone


def main(argv):
    if argv[:1] == ["--nearest"]:
        template, source, saved = argv[1:]
        text = read(saved)
        shipped = [git(template, "show", f"{one}:{source}")[1] for one in git(template, "log", "--format=%H", "--", source)[1].split()]
        sys.stdout.write(max(shipped, key=lambda one: ratio(one.split("\n"), text.split("\n")), default=text))
        return 0
    parser = argparse.ArgumentParser()
    for name in ("template", "project", "source", "target"):
        parser.add_argument(name)
    for name in ("--config", "--baseline", "--new", "--choices", "--backup"):
        parser.add_argument(name, required=True)
    args = parser.parse_args(argv)
    path = os.path.join(args.project, args.target)
    config = {key: value if isinstance(value, str) else json.dumps(value) for key, value in json.loads(read(args.config) or "{}").items()}
    old = read(path)
    baseline, new = read(args.baseline) if os.path.exists(args.baseline) else None, read(args.new)
    text, records, values_gone = merge(args.template, args.source, args.target, old, baseline, new, config)
    with open(args.choices, "a", encoding="utf-8", errors="surrogateescape") as out:
        out.writelines(json.dumps(one) + "\n" for one in records)
    for file, before, after in ((path, old, text), (args.baseline, baseline, new)):
        if before is not None and before != after:
            copy = os.path.join(args.backup, os.path.relpath(file, args.project))
            os.makedirs(os.path.dirname(copy), exist_ok=True)
            if not os.path.exists(copy):   # the step before may have saved it already
                shutil.copy2(file, copy)
        if before != after:
            os.makedirs(os.path.dirname(file), exist_ok=True)
            write(file, after)
    if text != old:
        print("CHANGED|")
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
