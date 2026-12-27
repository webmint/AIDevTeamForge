#!/usr/bin/env python3
"""Bring a file that was made from a template (an agent, CLAUDE.md) up to the template, and keep what the project wrote.

    merge_derived.py <template dir> <project dir> <template path> <project path> --config <json> --baseline <file>
                     --new <file> --choices <jsonl file> --backup <dir>
    merge_derived.py --nearest <template dir> <template path> <file>     prints the shipped text most like the file

A three-way merge, line by line: what only the project changed stays, what only the template changed arrives. Where both
changed a place the project's text stays, and the pair goes into `--choices` for the one question at the end of the
update. The same where the template's change would move a project line under another heading or list item. No line is ever
composed of both sides. The frontmatter is judged by key: each stands once, and `tools:` is a key like the others.

The middle of the merge is a text the template really shipped, read from its git history. The saved baseline says which
one and which values stood in the placeholders. It is not used itself: a change made to the whole repository at once
("rename main to dev") also changes baselines, and a project line in it would be taken for Forge's. A project that took
over a later text by hand starts from that version; what such a version has and the file lacks is asked about. So is
everything a file without a saved baseline lacks: it starts from the shipped text nearest to it.

The values of `project-config.json` are merged in a second step. `VALUE|<old line>` is printed for a line that got another.

`lost()` then compares the project's lines before and after. When it finds one missing or moved, nothing is written.
Forge's rules leave CLAUDE.md in the same step (`move_forge_rules.py`). `CHANGED|` is printed when the file got another text,
`OLDER|` when it held an older Forge text than its baseline said.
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


def start(texts, mine, baseline, config):
    """(the shipped text the file started from, the values of then, the baseline is a shipped text, the start is an older
    one than the baseline says, its lines that the file lacks and may never have had)."""
    at = max(range(len(texts)), key=lambda i: (ratio(render(texts[i], old_values(texts[i], baseline, config)), baseline), -i))
    values = old_values(texts[at], baseline, config)
    first = render(texts[at], values)
    # another version whose words the file has: a later one carried over by hand, or an older one, where an updater saved
    # the new baseline and left the file. The line that points to forge.md came a step before and is no sign.
    others = [text for text in texts if any(says(line) and line in mine and move_forge_rules.RULES not in line
                                            for line in set(render(text, values)) - set(first))]
    best = max([texts[at], *others], key=lambda text: ratio(render(text, values), mine))
    known, older = set(first) & set(baseline), texts.index(best) > at
    if older and len(changes(render(best, values), first)) == 1:   # one place: the project may have put the old text back
        best, known, older = texts[at], known & set(render(best, values)), False
    return best, values, first == baseline, older, {line for line in render(best, config) if says(line) and line not in known and line not in mine}


def fields(text):
    """({key: its lines} of the frontmatter, the lines after it); a file without one has no keys."""
    end = text.index("---", 1) if text[0] == "---" and "---" in text[1:] else 0
    out, key = {}, ""
    for line in text[1:end]:
        key = re.match(r"([\w-]*):|", line)[1] or key
        out.setdefault(key, []).append(line)
    return {key: "\n".join(lines) for key, lines in out.items()}, text[end + 1:] if end else text


def listed(text):
    """The entries of a list of tools; `Agent(worker, tester)` is one."""
    return re.findall(r"[\w*][^\s,()\[\]\"']*(?:\([^)]*\))?", (text or "").split(":", 1)[-1])


def tools_note(ours, forges, shipped, body):
    """What a difference between two lists of tools means; "" when ours has all of Forge's and nothing that Forge dropped."""
    lacks, dropped = [one for one in listed(forges) if one not in listed(ours)], [one for one in listed(ours) if one in shipped and one not in listed(forges)]
    used = lambda one: re.search(rf"\b{one.split('__')[1]}\b" if "__" in one else rf"`{re.escape(one)}`|\b{re.escape(one)} tool", body, re.IGNORECASE)
    needs = list(filter(used, lacks))
    return " ".join([f"Forge's list also has {', '.join(lacks)}: recommended, unless it was left out on purpose."] * bool(lacks)
                    + [f"Forge's text of this agent works with {', '.join(needs)}: without it those steps cannot be done."] * bool(needs)
                    + [f"Forge no longer lists {', '.join(dropped)}: taking it out is recommended, unless the project needs it."] * bool(dropped))


def merge_fields(ours, then, base, new, sure, unsure):
    """The frontmatter, key by key: ({key: lines}, [(ours, Forge's, only the value differs)], [values that went])."""
    out, pairs, gone = {}, [], []
    for key, mine in ours.items():
        old, was, now = then.get(key), base.get(key), new.get(key)
        out[key] = mine
        if mine != now and mine in (old, was) and (sure or old == was):
            out[key] = now
            gone += [mine] if old != was else []
        elif mine != now and (mine == old or now != was or set((was or "").split("\n")) & unsure):
            pairs.append((mine, now or "", mine == old))
    order = list(new)
    for key in [key for key in order if key not in ours]:
        if key in base:
            if new[key] != base[key] or set(new[key].split("\n")) & unsure:
                pairs.append(("", new[key], False))
            continue
        after = [one for one in order[:order.index(key)] if one in out]
        at = list(out).index(after[-1]) + 1 if after else 0
        out = dict([*list(out.items())[:at], (key, new[key]), *list(out.items())[at:]])
    return {key: lines for key, lines in out.items() if lines is not None}, pairs, gone


def merge(template, source, target, mine_text, baseline_text, new_text, config):
    """(the merged text, the records for the user, what to print)."""
    clean = lambda text: text.replace("\r\n", "\n").rstrip("\n")
    moved = {name for name, _, _ in move_forge_rules.parts(read(os.path.join(template, move_forge_rules.RULES))) if name} if target == "CLAUDE.md" else ()
    texts = move_forge_rules.versions(template, source, moved)
    if not texts:
        raise ValueError(move_forge_rules.NO_HISTORY)
    mine, end = clean(mine_text).split("\n"), "\r\n" if mine_text.count("\r\n") * 2 > mine_text.count("\n") else "\n"
    baseline = mine if baseline_text is None else move_forge_rules.without(clean(baseline_text), moved).rstrip("\n").split("\n")
    text, values, sure, older, unsure = start(texts, mine, baseline, config)
    if baseline_text is None and ratio(render(text, values), mine) < 0.5:
        raise ValueError("no starting text is saved for it, and it is like none that Forge shipped: if it is your own, there is nothing to do")
    (head, mine), (head_then, then), (head_base, base), (head_new, new) = map(
        fields, (mine, render(text, values), render(text, config), clean(new_text).split("\n")))
    records = []
    def record(kind, yours, forges, **more):
        if (yours, forges) not in [(one["yours"], one["forges"]) for one in records]:
            records.append({"kind": kind, "file": target, "yours": yours, "forges": forges, **more})

    merged, pairs, gone = merge_fields(head, head_then, head_base, head_new, sure, unsure) if head else ({}, [], [])
    for yours, forges, value in pairs:
        note = ""
        if yours and re.match("tools|disallowedTools", forges):
            shipped = {one for text in texts for one in listed(fields(text.split("\n"))[0].get(forges.split(":")[0]))}
            note = tools_note(yours, forges, shipped, "\n".join(new))
            if not note:
                continue   # ours has all of Forge's, and more
        record("value" if value else "line", yours, forges, note=note)
    valued, _ = merge_lines(mine, then, base)
    if not sure:   # the values of then are a guess: the file keeps its own
        for one in changes(mine, valued):
            record("value", "\n".join(mine[one.start:one.end]), "\n".join(one.lines))
        valued = mine
    out, pairs = merge_lines(valued, base, new)
    for one in changes(base, valued):
        missed = [line for line in base[one.start:one.end] if line in unsure and line in new]
        if missed:
            pairs.append(("\n".join(one.lines), "\n".join(missed)))
    config_lines = {line for value in config.values() for line in value.split("\n")}
    for pair in pairs:
        record("value" if pair[1] and set(pair[1].split("\n")) <= config_lines else "line", *pair)
    gone += [line for one in changes(mine, valued) for line in mine[one.start:one.end] if says(line)]
    if head:
        out = ["---", *"\n".join(merged.values()).split("\n"), "---", *out]
    said = ["OLDER|"] * older + [f"VALUE|{line.strip()}" for line in gone]
    if "\n".join(out) == clean(mine_text):
        return mine_text, records, said
    return end.join(out) + mine_text[len(mine_text.rstrip("\r\n")):], records, said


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
    text, moves, said = move_forge_rules.move(args.template, args.project, old, baseline or "") if args.target == "CLAUDE.md" else (old, [], [])
    text, records, more = merge(args.template, args.source, args.target, text, baseline, new, config)
    if "OLDER|" in more:
        records.append({"kind": "older", "file": args.target, "at": os.path.relpath(os.path.join(args.backup, args.target), args.project)})
    with open(args.choices, "a", encoding="utf-8", errors="surrogateescape") as out:
        out.writelines(json.dumps(one) + "\n" for one in moves + records)
    for file, before, after in ((path, old, text), (args.baseline, baseline, new)):
        if before is not None and before != after:
            copy = os.path.join(args.backup, os.path.relpath(file, args.project))
            os.makedirs(os.path.dirname(copy), exist_ok=True)
            shutil.copy2(file, copy)
        if before != after:
            os.makedirs(os.path.dirname(file), exist_ok=True)
            write(file, after)
    if text != old:
        print("CHANGED|")
    print("\n".join(said + more))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")
    try:
        sys.exit(main(sys.argv[1:]))
    except (OSError, UnicodeError, ValueError) as error:
        print(error)
        sys.exit(1)
