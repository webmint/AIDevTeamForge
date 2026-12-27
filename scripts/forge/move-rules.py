#!/usr/bin/env python3
"""Moves business rules from constitution.md into the documents of their areas, for `/frg:constitute --move-rules`.

The session decides, in a list; this script takes the bytes. It rewrites no sentence.

  python3 scripts/forge/move-rules.py sentences [--all]
      The chapter "Domain Rules" (--all: the whole constitution), each sentence, table row and title with its address, and
      the commit for the first line of the list. constitution.md must be committed.
  python3 scripts/forge/move-rules.py show
      Checks the list and prints, without writing, each rule as it will stand, the counts, what stays of the lines it is
      taken from, what is parted from what it belonged to, and the lines that may say the same: each is read before the
      user is asked. A list by which a word would leave the constitution and stand nowhere is refused.
  python3 scripts/forge/move-rules.py move
      Moves the next document of the list: its lines first, then constitution.md, so that a stop never leaves a rule in
      neither. Run again after a stop it goes on where it was. The next document waits until this one is committed.
  python3 scripts/forge/move-rules.py check [--base <commit>]
      Compares constitution.md and the documents with that commit (HEAD). Everything that left the constitution stands in
      one document, the marked lines there hold nothing else, and no block is left alone. From the list it takes only
      which headings and blocks were decided by `drops:` and `stays:`.

The list, `.move-rules/list.txt` (`sentences` makes the folder, git ignores it):

  from: <commit>
  docs/<area>.md
  <address> [<address> ...] | `<symbol>` (`<path>`)
  <address>[-<address>] ... | stays: <why>
  <address of a heading> | drops: <why>

One line for each rule: the sentences it is made of, then what decides it. Every other sentence of the chapter has its
reason to stay, several with one reason on one line, `1071-1093` for all from line to line. An address without `.n` is every sentence of
that line; a table row has only that one and becomes `<column>: <cell>; ...`. A title goes along with the first of its
rules, the words before a nested list with each of its items. A tag with more than its name follows the rule as
`  Agreed: ...`. Files that decide a rule are added to **Sources**. A title without rules leaves the constitution; when its
number is cited there, a line stays that names the document.

A heading below which nothing is left, and a block that is no sentence (code, a comment, HTML) behind one that goes, are
decided one by one, never by a range. A heading is put in front of its rule and becomes its title, or `stays:`, or
`drops:`, when it is only the name of a place. A block cannot be moved: its sentence stays with it, or it `stays:` alone.

Exit codes: 0 done, 1 the list cannot be carried out or something differs, 2 a usage or git error.
Python 3.9+, standard library only.
"""
from __future__ import annotations

import argparse
import collections
import importlib
import os
import re
import sys
from typing import Dict, List, NamedTuple, Optional, Set, Tuple

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import git_read  # noqa: E402
import quality_profile  # noqa: E402
import rule_text  # noqa: E402
import spec_refs  # noqa: E402
from rule_text import Block, Piece  # noqa: E402

docs = importlib.import_module("project-docs")

FOLDER = ".move-rules"
LIST = f"{FOLDER}/list.txt"
CONSTITUTION, CONFIRMED, AGREED = docs.CONSTITUTION, docs.CONFIRMED, docs.AGREED
CHAPTER = re.compile(r"(?:\d+\.? )?Domain Rules\b", re.I)


class Refused(Exception):
    """The list cannot be carried out; its lines say why."""


class Move(NamedTuple):
    words: str                 # the rule, titles included
    place: str
    lines: List[str]           # as they are written into the document
    pieces: List[Piece]


class Plan(NamedTuple):
    base: str
    text: str                  # of the constitution at that commit
    blocks: List[Block]
    moves: Dict[str, List[Move]]  # by document, in the order of the list
    stays: List[str]           # its lines for what stays or is dropped, with the reasons
    drops: Dict[str, str]      # the headings that go into no document, with the reason


def read(root: str, path: str) -> str:
    """With the line ends as they are."""
    with open(os.path.join(root, path), encoding="utf-8", newline="") as handle:
        try:
            return handle.read()
        except UnicodeDecodeError as error:
            raise Refused(f"{path} holds bytes that are no UTF-8 ({error.reason}, byte {error.start})") from error


def at(root: str, commit: str, path: str) -> Optional[str]:
    """The file at that commit, with the line ends it has in the working tree: git may store them differently."""
    try:
        text = git_read.run(root, "show", f"{commit}:./{path}").decode("utf-8", "replace")
    except git_read.GitError:
        return None
    here = read(root, path) if os.path.isfile(os.path.join(root, path)) else ""
    if _ends(here) == _ends(text):
        return here
    return text.replace("\n", "\r\n") if "\r\n" not in text and here.count("\n") == here.count("\r\n") > 0 else text


def _ends(text: str) -> str:
    return text.replace("\r\n", "\n")


def dirty(root: str, path: str) -> bool:
    return bool(git_read.text(root, "status", "--porcelain", "--", path).strip())


# -- the list

def load(project) -> Plan:
    root = project.root
    if not os.path.isfile(os.path.join(root, LIST)):
        raise Refused(f"no {LIST}: `sentences` prints the addresses for it")
    rows = [line.strip() for line in read(root, LIST).splitlines() if line.strip() and not line.startswith("#")]
    head = re.fullmatch(r"from: *([0-9a-f]{7,40})", rows[0]) if rows else None
    if not head:
        raise Refused(f"{LIST}: the first line is `from: <commit>`, as `sentences` prints it")
    text = at(root, git_read.commit(root, head.group(1)), CONSTITUTION)
    if text is None:
        raise Refused(f"{CONSTITUTION} is not in {head.group(1)}")
    found = rule_text.blocks(text)
    where = {piece.address: (i, [piece]) for i, block in enumerate(found) for piece in block.sentences()}
    where.update({str(block.line): (i, block.sentences()) for i, block in enumerate(found) if block.sentences()})
    single = {str(block.line): (i, list(block.pieces)) for i, block in enumerate(found) if block.kind == "heading" and block.level > 2 or block.kind == "other"}
    wrong: List[str] = []
    wanted: Dict[str, List[Tuple[List[Tuple[int, Piece]], str]]] = {}
    taken: Set[str] = set()
    staying: Set[str] = set()
    stays: List[str] = []
    drops: Dict[str, str] = {}
    path = ""
    for row in rows[1:]:
        if "|" not in row:
            path = row.strip("`")
            if path in wanted:
                wrong.append(f"{path} stands twice in the list")
            wanted[path] = []
            if not os.path.isfile(os.path.join(root, path)):
                wrong.append(f"{path}: no such document")
            elif not project.is_area(project.read(path)):
                wrong.append(f"{path}: no document of an area in the structure, so its rules reach no agent")
            continue
        addresses, place = (part.strip() for part in row.split("|", 1))
        if place.startswith("drops:"):
            for one in addresses.split():
                if one not in single or found[single[one][0]].kind != "heading" or not place[6:].strip():
                    wrong.append(f"{one}: only a heading below the chapters is dropped, with the reason behind `drops:`")
                drops[one] = place[6:].strip()
            stays.append(row)
            continue
        if place.startswith("stays:"):
            for one in addresses.split():
                ends = re.fullmatch(r"(\d+(?:\.\d+)?)-(\d+(?:\.\d+)?)", one)
                some = [a for a in where if ends and _order(ends.group(1)) <= _order(a) <= _order(ends.group(2), 9999)] or \
                    [piece.address for piece in (where.get(one) or single.get(one) or (0, []))[1]]
                if not some or not place[6:].strip():
                    wrong.append(f"{one}: no sentence there, or no reason behind `stays:`")
                staying.update(some)
            stays.append(row)
            continue
        if not path:
            wrong.append(f"no document above: {row}")
            continue
        pieces = []
        for address in addresses.split():
            if address in single and found[single[address][0]].kind == "other":
                wrong.append(f"{address} cannot be moved, it is no sentence: {single[address][1][0].text[:60]}")
                continue
            if address not in where and address not in single:
                wrong.append(f"{address}: no sentence or row there; a title goes along by itself")
                continue
            block, some = where.get(address) or single[address]
            pieces += [(block, piece) for piece in some]
        wrong += [f"{piece.address} is taken twice" for _, piece in pieces if piece.address in taken]
        taken |= {piece.address for _, piece in pieces}
        if len({found[block].unconfirmed for block, piece in pieces if piece.kind != "heading"}) > 1:
            wrong.append(f"{addresses}: one part is `from code, not confirmed`, the other is not: two rules")
        cited = [docs._PATH_RE.match(name).group("path") for name, is_place in docs.deciding(f"x \u2014 {place}")
                 if is_place and docs._PATH_RE.match(name)]
        if not any(project.locate(one) and os.path.isfile(project.locate(one)) for one in cited):
            wrong.append(f"{addresses}: what decides it is written `symbol` (`path from the project root`): {place or 'nothing there'}")
        if pieces:
            wanted[path].append((pieces, place))
    wrong += [f"{address} is moved and stays" for address in sorted(taken & staying, key=_order)]
    wrong += [f"{address} is dropped and also moved or stays" for address in sorted(set(drops) & (taken | staying), key=_order)]
    open_ = [piece.address for block in chapter(found) for piece in block.sentences() if piece.address not in taken | staying]
    if open_:
        wrong.append(f"not decided, sentence by sentence: {' '.join(open_)}")
    wrong += [f"{name}: no rule below it" for name, rules in wanted.items() if not rules]
    group = {piece.address: (name, n) for name, rules in wanted.items() for n, (pieces, _) in enumerate(rules) for _, piece in pieces}
    wrong += parted(found, group, staying)[0]
    notes = {number: block.line for block in found if block.kind == "text" for number in re.findall(r"^\[([^\]]+)\]:", text[block.body:block.end])}
    for block in found:
        for piece in block.sentences():
            for number in re.findall(r"\[(\^?[^\[\]]+)\]", text[piece.start:piece.end]) if piece.address in taken else ():
                if number in notes:
                    wrong.append(f"{piece.address} needs [{number}], which line {notes[number]} explains and a document does not have: it stays")
    if wrong or not wanted:
        raise Refused("\n".join(wrong) or f"{LIST}: no document in it")
    plan = Plan(head.group(1), text, found, {name: rendered(root, head.group(1), name, found, rules) for name, rules in wanted.items()}, stays, drops)
    left = emptied(plan)
    wrong += [f"{address} is a heading that nothing is left below: {found[single[address][0]].pieces[0].text}. Put {address} in front of the rule it is the "
              f"title of; or `{address} | stays: <why>`; or, only the name of a place, `{address} | drops: <why>`"
              for address in left if address not in taken | staying | set(drops)]
    wrong += [f"{address} is dropped, but something below it stays" for address in drops if address not in left]
    wrong += lost(plan, at(root, head.group(1), CONSTITUTION) or "", [at(root, head.group(1), name) or "" for name in wanted]) if not wrong else []
    for name in wanted:
        now = project.read(name).text
        after = docs.parse(name, inserted(project, name, now, plan.moves[name]))
        before = {line.split(": ", 1)[1] for line in project.problems(project.read(name))}
        wrong += [f"after the move: {line}" for line in project.problems(after) if line.split(": ", 1)[1] not in before]
    if wrong:
        raise Refused("\n".join(wrong))
    return plan


def rendered(root: str, base: str, path: str, found: List[Block], rules) -> List[Move]:
    """The lines of a document, the same at every call: the titles that stood there at the start are not repeated."""
    before = at(root, base, path) or ""
    used = {rule_text.plain(match) for match in re.findall(r"\*\*[^*\n]+\*\*", before)}
    given = " ".join(rule_text.plain(line) for line in before.splitlines() if line.strip().startswith(AGREED))
    moves = []
    for pieces, place in rules:
        leads, tags = [], []  # type: List[str], List[str]
        for block, piece in pieces:
            if piece.kind == "heading":
                leads.append(piece.text if len(pieces) == 1 else f"**{piece.text.replace('**', '').rstrip(' :')}**:")
            for lead in filter(None, (found[owner].lead() for owner in (*found[block].owners, block))):
                if lead.kind == "title" and lead.words in used:  # it stands there; what was agreed about it goes along once
                    more = [tag for tag in lead.tags if rule_text.plain(tag) not in given]
                    given += " ".join(map(rule_text.plain, more))
                    tags += more
                if lead.kind == "intro" and lead.text not in leads or lead.kind == "title" and lead.words not in used:
                    leads.append(lead.text)
                    used.add(lead.words)
                    given += " ".join(map(rule_text.plain, lead.tags))
                    tags += lead.tags
            tags += piece.tags
        words = " ".join(leads + [piece.text for _, piece in pieces if piece.kind != "heading"])
        mark = "" if found[pieces[-1][0]].unconfirmed else CONFIRMED + " "
        said = " ".join(dict.fromkeys(tag for tag in tags if not re.fullmatch(r"\[[\w-]+\]", tag)))
        moves.append(Move(words, place, [f"- {mark}{words} \u2014 {place}"] + ([f"  {AGREED} {said}"] if said else []), [piece for _, piece in pieces]))
    return moves


def _order(address: str, last: int = 0) -> Tuple[int, int]:
    line, _, number = address.partition(".")
    return int(line), int(number or last)


def chapter(found: List[Block]) -> List[Block]:
    """The blocks below "Domain Rules", its headings included."""
    inside, level, some = False, 0, []
    for block in found:
        if block.kind == "heading" and (not inside or block.level <= level):
            inside, level = bool(CHAPTER.match(block.pieces[0].words)), block.level
        if inside:
            some.append(block)
    return some


# -- the accounting: what goes, and what it belonged to

def belongs(found: List[Block]) -> Dict[int, int]:
    """For each block the one before it that it belongs to: what it is nested in; for a table, a quote and what is no text the
    block in front of it; for a list, table or paragraph the words with a colon that open it."""
    up: Dict[int, int] = {}
    first = 0
    for i, block in enumerate(found):
        if block.kind == "heading":
            first = i + 1
            continue
        if i == first:
            continue
        before = found[i - 1]
        near = next((j for j in range(i - 1, first - 1, -1) if found[j].kind != "other"), None)
        inner = next((j for j in range(i - 1, first - 1, -1) if found[j].kind == "item" and found[j].indent < block.indent), None)
        opened = near is not None and found[near].kind != "row" and found[near].indent <= block.indent and any(
            p.text.endswith(":") for p in found[near].pieces[-1:] if p.kind == "sentence")
        if block.kind == "row" and before.kind == "row" and before.table == block.table:
            parent = up.get(i - 1)
        elif opened:
            parent = near
        elif near is not None and (block.kind in ("other", "row") or block.kind == "text" and block.quote) and (
                found[near].indent < block.indent or found[near].indent == block.indent and (not block.indent or found[near].kind != "item")):
            parent = near
        elif inner is not None:
            parent = inner
        else:
            like = next((j for j in range(i - 1, first - 1, -1) if found[j].kind != "item" or found[j].indent <= block.indent), None)
            parent = up.get(like) if block.kind == "item" and like is not None and found[like].kind == "item" and found[like].indent == block.indent else None
        while parent is not None and not found[parent].sentences():
            parent = up.get(parent)
        if parent is not None:
            up[i] = parent
    return up


def parted(found: List[Block], group: Dict[str, Tuple[str, int]], decided: Set[str]) -> Tuple[List[str], List[str]]:
    """(what the list may not part, what it parts and the reader looks at)."""
    wrong, seen = [], collections.defaultdict(list)  # type: List[str], Dict[Tuple[int, str], List[int]]
    for i, parent in belongs(found).items():
        block, owner = found[i], found[parent]
        own = [group.get(piece.address) for piece in owner.sentences()]
        mine = [group.get(piece.address) for piece in block.sentences()]
        opens = owner.sentences()[-1].text.endswith(":")
        if block.kind == "other":
            if own[-1] and str(block.line) not in decided:
                wrong.append(f"{block.line} belongs to {owner.line}, which goes, and cannot be moved: {block.pieces[0].text[:60]}. "
                             f"{owner.line} stays too, or `{block.line} | stays: <why it makes sense alone>`")
        elif mine and opens and own[-1] and mine != [own[-1]] * len(mine):
            wrong.append(f"{owner.line} ends with a colon and opens {block.line}: both in one rule, or both stay")
        elif mine and all(own) and not all(mine) and not owner.lead() and block.indent > owner.indent and owner.kind == "item":
            wrong.append(f"{block.line} is nested below {owner.line}, which goes: take both or none")
        elif mine and own[-1] and not all(mine):
            seen[owner.line, "belongs to {}, which goes, and stays"].append(block.line)
        elif mine and not own[-1] and any(mine):
            seen[owner.line, "goes, {}, to which it belongs, does not"].append(block.line)
        elif mine and own[-1] and mine[0][0] != own[-1][0]:
            seen[owner.line, "belongs to {}, which goes to another document"].append(block.line)
    return wrong, [f"{CONSTITUTION}:{', '.join(map(str, lines))} " + said.format(f"{CONSTITUTION}:{line}") for (line, said), lines in seen.items()]


def _count(text: str) -> collections.Counter:
    return collections.Counter(re.findall(r"\w+", text))


def lost(plan: Plan, old: str, documents: List[str]) -> List[str]:
    """The last net, which knows no kinds of text: each word of the constitution is afterwards there, in a line of a document,
    or in what is dropped by name."""
    documents = [rule_text.plain(text) for text in documents]
    where = _count(without(plan, list(plan.moves)))
    for moves in plan.moves.values():
        for one in moves:
            where += _count(" ".join(one.lines))
    for block in plan.blocks:
        if block.kind == "heading" and str(block.line) in plan.drops:
            where += _count(plan.text[block.start:block.end])
        elif block.lead():  # a title that stands in the document already
            title = block.lead()
            where += _count(title.text) if any(title.words in text for text in documents) else {}
            where += _count(" ".join(tag for tag in title.tags if any(rule_text.plain(tag) in text for text in documents)))
        elif block.kind == "row" and not block.pieces:  # the head of a table is in each of its rows
            where += _count(plan.text[block.start:block.end])
    names = re.compile(r"\[[\w-]+\]")  # a tag that is only its name says nothing about the rule
    gone = _count(rule_text.UNCONFIRMED.sub(" ", names.sub(lambda m: " " if rule_text.TAG.fullmatch(m.group()) else m.group(), old)))
    gone -= where
    return [f"these words would stand nowhere, so the script cannot carry this list out: {' '.join(gone)}"] if gone else []


def emptied(plan: Plan) -> List[str]:
    """The headings below which the list leaves nothing."""
    every = {str(block.line): "" for block in plan.blocks if block.kind == "heading" and block.level > 2}
    return _without(plan._replace(drops=every), list(plan.moves))[1]


# -- the two files

def inserted(project, path: str, text: str, moves: List[Move]) -> str:
    """The document with the lines behind its confirmed rules, or before its first rule, and their files in Sources."""
    end = "\r\n" if "\r\n" in text else "\n"
    there = [rule for rule in project.rules_in(docs.parse(path, text))]
    missing = []
    for move in moves:  # what a run before a stop has written is not written again
        mine = next((rule for rule in there if rule.words == docs.rule_words(move.lines[0]) and rule.marked == move.lines[0].startswith(f"- {CONFIRMED}")), None)
        if mine is None:
            missing.append(move)
            continue
        there.remove(mine)
        if len(move.lines) > 1 and move.lines[1].strip() not in map(str.strip, text.splitlines()):
            item = next(one for one in rule_text.blocks(text) if one.line == mine.number)
            text = text[:item.end] + ("" if text[item.end - 1] == "\n" else end) + move.lines[1] + end + text[item.end:]
            there = [rule._replace(number=rule.number + (rule.number > mine.number)) for rule in there]
    if not missing:
        return text
    moves = missing
    new = end.join(line for move in moves for line in move.lines) + end
    parts = rule_text.blocks(text)
    first = next((i for i, one in enumerate(parts) if one.kind == "heading" and one.level == 2 and one.pieces[0].words == "Rules"), None)
    if first is None:
        raise Refused(f"{path}: no section Rules")
    section: List[Block] = []
    for one in parts[first + 1:]:
        if one.kind == "heading" and one.level <= 2:
            break
        section.append(one)
    items = [one for one in section if one.kind == "item"]
    marked = [i for i, one in enumerate(section) if one.kind == "item" and text[one.body:].startswith(CONFIRMED)]
    if marked:
        last = marked[-1]
        while last + 1 < len(section) and section[last + 1].kind != "heading" and section[last + 1].indent > section[marked[-1]].indent:
            last += 1
        spot, stop = section[last].end, section[last].end
    elif items:
        spot = stop = items[0].start
    elif section and text[section[0].start:section[0].end].strip() == docs.EMPTY_SECTION:
        spot, stop = section[0].start, section[0].end
    else:
        spot = stop = section[-1].end if section else parts[first].end
        new = end + new
    if spot and text[spot - 1] != "\n":
        new = end + new
    text = text[:spot] + new + text[stop:]
    doc = docs.parse(path, text)
    sources = [project.absolute(one) for one in doc.sources]
    files = [docs._PATH_RE.match(name).group("path") for move in moves for name, is_place in docs.deciding(move.lines[0])
             if is_place and docs._PATH_RE.match(name)]
    more = [one for one in dict.fromkeys(files) if project.locate(one) and not docs.inside(project.locate(one), sources)]
    if more:
        text = re.sub(r"(?m)^(\*\*Sources\*\*:[^\r\n]*?)[ \t]*(?=\r?$)", lambda m: m.group(1) + "".join(f", `{one}`" for one in more), text, count=1)
    return text


def without(plan: Plan, paths: List[str]) -> str:
    """The constitution once the rules of these documents have left it."""
    return _without(plan, paths)[0]


def _without(plan: Plan, paths: List[str]) -> Tuple[str, List[str]]:
    """(that text, the headings that left it because nothing was below them any more)."""
    text, found = plan.text, plan.blocks
    home = {piece.address: path for path in paths for move in plan.moves[path] for piece in move.pieces}
    below = collections.defaultdict(list)
    for i, block in enumerate(found):
        for owner in block.owners if block.pieces else ():
            below[owner].append(i)
    empty = {i for i, block in enumerate(found) if block.sentences() and all(p.address in home for p in block.sentences())}
    went = {i for i in range(len(found)) if (i in empty or found[i].lead() and not found[i].sentences() and below[i])
            and all(j in empty or found[j].lead() and not found[j].sentences() for j in below[i]) and any(j in empty for j in [i, *below[i]])}
    edits: List[Tuple[int, int, str]] = []
    for i, block in enumerate(found):
        some = [p for p in block.sentences() if p.address in home]
        if i in went:
            edits.append((block.start, block.end, ""))
        elif some:
            body, start = "", block.body
            for piece in some:
                body, start = body + text[start:piece.start], piece.end
            tail = text[block.start:block.end]
            edits.append((block.body, block.end, (body + text[start:block.end]).rstrip() + tail[len(tail.rstrip()):]))
    for table in {found[i].table for i in went if found[i].kind == "row"}:
        rows = [i for i, one in enumerate(found) if one.kind == "row" and one.table == table]
        if all(i in went or not found[i].pieces for i in rows):
            edits = [edit for edit in edits if not table <= edit[0] < found[rows[-1]].end] + [(table, found[rows[-1]].end, "")]
    rest = applied(text, edits)
    for i in went:  # a cited number keeps a line that says where the rule is
        lead = found[i].lead()
        number = rule_text.NUMBER.search(lead.text) if lead else None
        if number and re.search(r"(?<![\w-])%s(?![\w-])" % re.escape(number.group()), rest):
            homes = dict.fromkeys(home[p.address] for j in [i, *below[i]] for p in found[j].sentences())
            line = text[found[i].start:found[i].body] + f"{lead.text} now in {' and '.join(f'`{one}`' for one in homes)}.\n"
            edits = [edit for edit in edits if edit[0] != found[i].start] + [(found[i].start, found[i].end, line)]
    left = []
    for i in reversed(range(len(found))):
        address = str(found[i].line)
        if found[i].kind == "heading" and found[i].level > 2 and (address in home or address in plan.drops):
            last = next((j for j in range(i + 1, len(found)) if found[j].kind == "heading" and found[j].level <= found[i].level), len(found))
            while last > i + 1 and re.fullmatch(r"\s*([-*_])(?:\s*\1){2,}\s*", text[found[last - 1].start:found[last - 1].end]):
                last -= 1  # a line between two chapters
            stop = found[last].start if last < len(found) else len(text)
            inner = [edit for edit in edits if found[i].end <= edit[0] < stop]
            if (inner or address in home) and not applied(text[:stop], inner)[found[i].end:].strip():
                edits = [edit for edit in edits if edit not in inner]
                number = rule_text.NUMBER.search(found[i].pieces[0].text)
                homes = dict.fromkeys(home[p.address] for one in found[i:last] for p in one.pieces if p.address in home)
                if number and homes and re.search(r"(?<![\w-])%s(?![\w-])" % re.escape(number.group()), applied(text, edits + [(found[i].start, stop, "")])):
                    edits.append((found[i].end, stop, f"\nNow in {' and '.join(f'`{one}`' for one in homes)}.\n\n"))
                else:
                    edits.append((found[i].start, stop, ""))
                    left.append(address)
    return applied(text, edits), left


def applied(text: str, edits: List[Tuple[int, int, str]]) -> str:
    out, at_ = "", 0
    for start, end, new in sorted(edits):
        out += text[at_:start]
        at_ = end
        if new or not (out.endswith(("\n\n", "\n\r\n")) or not out):
            out += new
        else:  # no second blank line where something went
            blank = re.match(r"(?:[ \t]*\r?\n)+", text[at_:])
            at_ += blank.end() if blank else 0
    return out + text[at_:]


# -- verbs

def sentences(project, whole: bool) -> int:
    if dirty(project.root, CONSTITUTION):
        raise Refused(f"{CONSTITUTION} has uncommitted changes; the user commits them first")
    text = read(project.root, CONSTITUTION)
    shown, found = 0, rule_text.blocks(text)
    for block in found if whole else chapter(found):
        if block.kind == "heading":
            print(f"\n{block.line} heading | {'#' * block.level} {' '.join([block.pieces[0].text, *block.pieces[0].tags])}")
            continue
        if block.kind == "other":
            print(f"{block.line} block | {block.pieces[0].text[:90]} | cannot be moved")
            continue
        for piece in block.pieces:
            shown += piece.kind in ("sentence", "row")
            note = " | `from code, not confirmed`" if block.unconfirmed else ""
            print(f"{'  ' * len(block.owners)}{piece.address}{'' if piece.kind == 'sentence' else ' ' + piece.kind} | {piece.text}{note}"
                  + "".join(f" {tag}" for tag in piece.tags))
    if not shown:
        raise Refused(f'no chapter "Domain Rules" with a sentence in {CONSTITUTION}; --all prints the others')
    folder = os.path.join(project.root, FOLDER)
    os.makedirs(folder, exist_ok=True)
    spec_refs.atomic_write(os.path.join(folder, ".gitignore"), "*\n")
    print(f"\n{shown} sentences. The first line of {LIST}:\nfrom: {git_read.commit(project.root, 'HEAD')}")
    return 0


def done(project, plan: Plan) -> int:
    """How many documents of the list have left the constitution."""
    now, paths = read(project.root, CONSTITUTION), list(plan.moves)
    for count in range(len(paths), -1, -1):
        if _ends(without(plan, paths[:count])) == _ends(now):
            return count
    raise Refused(f"{CONSTITUTION} is neither as in {plan.base} nor as this list leaves it: somebody changed it. Commit that, then "
                  "`sentences` and a new list for what is left")


def counts(moves: List[Move]) -> str:
    pieces = sum(max(1, sum(piece.kind != "heading" for piece in move.pieces)) for move in moves)
    return f"{len(moves)} rule{'s' * (len(moves) != 1)} from {pieces} sentence{'s' * (pieces != 1)}"


def show(project, plan: Plan) -> int:
    count = done(project, plan)
    paths = list(plan.moves)
    every = [move for path in paths[count:] for move in plan.moves[path]]
    taken = {piece.address for move in every for piece in move.pieces}
    lines = [(block.line, " ".join(p.words for p in block.pieces)) for block in plan.blocks
             if block.kind not in ("heading", "other") and block.pieces and not all(p.address in taken for p in block.sentences())]
    for path in paths[count:]:
        print(f"\n{path}: {counts(plan.moves[path])}")
        own = [rule for rule in project.rules if rule.path == path and not rule.marked]
        text = project.read(path).text.split("\n")
        for move in plan.moves[path]:
            print("\n".join(move.lines))
            names = {name for name, place in docs.deciding(move.lines[0]) if not place}
            same = [rule.number for rule in own if names & {name for name, place in docs.deciding(text[rule.number - 1]) if not place}
                    or rule_text.alike(move.words, [(0, rule.words)])]
            for where, numbers in ((path, same), (CONSTITUTION, rule_text.alike(rule_text.plain(move.words), lines))):
                if numbers:
                    print(f"    read whether it says the same or the opposite: {where}:{', '.join(map(str, numbers))}")
    print("\nWhat stays of the lines they are taken from; each sentence must still make sense alone:")
    after = without(plan, paths)
    for i, block in enumerate(plan.blocks):
        rest = [p for p in block.sentences() if p.address not in taken]
        if rest and len(rest) < len(block.sentences()):
            print(f"- {CONSTITUTION}:{block.line}: {block.lead().text + ' ' if block.lead() else ''}{' '.join(p.text for p in rest)}")
            for before, piece in zip(block.sentences(), block.sentences()[1:]):
                if piece in rest and before.address in taken:
                    print(f"    {piece.address} loses the sentence in front of it. Does it point back to it (\"it\", \"the same\", \"this\")? Then both stay")
    group = {piece.address: (path, n) for path, moves in plan.moves.items() for n, move in enumerate(moves) for piece in move.pieces}
    for line in parted(plan.blocks, group, set())[1]:
        print(f"- {line}: does each still say the same without the other?")
    for block in plan.blocks:
        if block.kind == "heading" and str(block.line) in plan.drops:
            print(f"- a heading leaves and stands nowhere, {CONSTITUTION}:{block.line}: {' '.join([block.pieces[0].text, *block.pieces[0].tags])} ({plan.drops[str(block.line)]})")
    names = collections.Counter(tag for move in every for piece in move.pieces for tag in piece.tags if re.fullmatch(r"\[[\w-]+\]", tag))
    if names:
        print("- tags that are only a name are not taken over: " + ", ".join(f"{tag} {count}x" for tag, count in names.items()))
    titles = rule_text.content(" ".join(re.findall(r"\*\*([^*]+)\*\*", " ".join(move.words for move in every))))
    terms = [str(block.line) for block in chapter(plan.blocks) if block.kind == "row" and block.pieces and block.pieces[0].address not in taken
             and titles & rule_text.content(block.pieces[0].text.split(";")[0].split(": ", 1)[-1])]
    if terms:
        print(f"- the term of a moved rule in a table, {CONSTITUTION}:{', '.join(terms)}: read each; the opposite, or the same in other words, is named to the user")
    print("\n".join(f"- {line.strip()}" for line in after.splitlines() if re.search(r"(?:: n|^N)ow in `docs/", line) and line not in plan.text))
    print(f"\n{counts(every)}: " + ", ".join(f"{len(plan.moves[path])} to {path}" for path in paths[count:])
          + (f"; {count} documents are done" if count else ""))
    return 0


def move(project, plan: Plan) -> int:
    root, paths, count = project.root, list(plan.moves), done(project, plan)
    if count and not committed(project, plan, paths[:count]):
        return finish(project, plan, paths[count - 1], len(paths) - count)
    if count == len(paths):
        print(f"All {len(paths)} documents of the list are moved and committed. What stays, with the reasons, for the report to the user:")
        print("\n".join(f"- {line}" for line in plan.stays))
        return 0
    path = paths[count]
    text = read(root, path)
    new = inserted(project, path, text, plan.moves[path])
    if new != text:
        if dirty(root, path):
            raise Refused(f"{path} has uncommitted changes that are not from this move; they are committed first")
        spec_refs.atomic_write(os.path.join(root, path), new)
    spec_refs.atomic_write(os.path.join(root, CONSTITUTION), without(plan, paths[:count + 1]))
    return finish(docs.Project(root), plan, path, len(paths) - count - 1)


def committed(project, plan: Plan, paths: List[str]) -> bool:
    """Whether the last of these moves is in HEAD; what somebody changes in its document after that is not part of it."""
    there = at(project.root, "HEAD", paths[-1]) or ""
    return _ends(at(project.root, "HEAD", CONSTITUTION) or "") == _ends(without(plan, paths)) and inserted(project, paths[-1], there, plan.moves[paths[-1]]) == there


def finish(project, plan: Plan, path: str, left: int) -> int:
    print(f"{path}: {counts(plan.moves[path])} moved, not committed yet. Now:")
    for line in same_place(project, "HEAD", path):
        print(f"- {line}")
    old = docs.parse(path, at(project.root, "HEAD", path) or "")
    print(f"- python3 scripts/forge/project-docs.py {'check' if project.stale(old) else 'stamp'} {path}"
          + (" (it was stale before, so it is not stamped)" if project.stale(old) else ""))
    print(f'- git commit -m "docs: move {counts(plan.moves[path]).split(" from")[0]} from the constitution to {path}" -- {CONSTITUTION} {path}')
    print(f"- then `move` again: {left} more documents" if left else "- then it is the end: no document is left in the list")
    return 0


# -- the check, without the list

def same_place(project, base: str, only: str = "") -> List[str]:
    """The unmarked rules that the code of a new confirmed one decides too: only a reader sees whether they say the same."""
    before, found = project.confirmed_at(base), []
    for path in dict.fromkeys(rule.path for rule in project.rules if rule.marked and rule.words not in before and only in ("", rule.path)):
        lines, new = project.read(path).text.split("\n"), {}  # type: List[str], Dict[str, int]
        own = [rule for rule in project.rules if rule.path == path]
        for rule in own:
            if rule.marked and rule.words not in before:
                new.update((name, rule.number) for name, place in docs.deciding(lines[rule.number - 1]) if not place)
        for rule in own:
            match = next((new[name] for name, place in docs.deciding(lines[rule.number - 1]) if not place and name in new), None)
            if match and not rule.marked:
                found.append(f"decided in the same place as the confirmed {path}:{match}, does it say the same? {path}:{rule.number}: {rule.words[:160]}")
    return found


def decided(project, before: str) -> Tuple[Set[str], Set[str]]:
    """(the headings that the list drops, the blocks that it lets stand alone), by their words; without a list of this text none."""
    try:
        plan = load(project)
    except Refused:
        return set(), set()
    if plan.text != before:
        return set(), set()
    alone = {one for line in plan.stays if line.split("|", 1)[1].strip().startswith("stays:") for one in line.split("|")[0].split()}
    return tuple({block.pieces[0].words for block in plan.blocks if block.kind == kind and str(block.line) in some}
                 for kind, some in (("heading", plan.drops), ("other", alone)))


def check(project, base: str) -> int:
    commit = git_read.commit(project.root, base)
    before = at(project.root, commit, CONSTITUTION)
    if before is None:
        raise docs.DocsError(f"{CONSTITUTION} is not in {base}")
    old, now = rule_text.blocks(before), rule_text.blocks(read(project.root, CONSTITUTION))
    every = [(i, block, piece) for i, block in enumerate(old) for piece in block.pieces if piece.kind != "other"]
    stands = collections.Counter(piece.words for block in now for piece in block.pieces if piece.kind != "other")
    was = collections.Counter(piece.words for _, _, piece in every)
    gone = {words: count - stands[words] for words, count in was.items() if count > stands[words]}
    opening = {piece.words for _, _, piece in every if piece.kind in ("title", "intro", "heading")}
    unconfirmed = {piece.words for _, block, piece in every if block.unconfirmed}
    confirmed = {piece.words for _, block, piece in every if not block.unconfirmed}
    known = collections.Counter()
    for path in git_read.text(project.root, "ls-tree", "-r", "-z", "--name-only", commit, "--", "docs").split("\0"):
        if path.endswith(".md"):
            doc = docs.parse(path, git_read.text(project.root, "show", f"{commit}:./{path}"))
            known.update((path, rule.words, rule.marked) for rule in (project.rules_in(doc) if project.is_area(doc) else ()))
    problems, notes = [], []  # type: List[str], List[str]
    found: Dict[str, List[str]] = collections.defaultdict(list)
    stood = collections.Counter()  # a confirmed rule may have stood in its document before
    for rule in project.rules:
        key = (rule.path, rule.words, rule.marked)
        if known[key]:
            known[key] -= 1
            if rule.marked and rule_text.cover(rule.words, was)[0] == "":
                stood.update(rule_text.cover(rule.words, was)[1])
            continue
        place = f"{rule.path}:{rule.number}"
        rest, used = min((rule_text.cover(words, was) for words in (rule.words, rule.line, rule.bare)), key=lambda one: len(one[0]))
        if rest and rule.marked:
            problems.append(f"marked, but not only words of the constitution: {place}: {' ... '.join(' '.join(part.split()) for part in rest.split(chr(0)) if re.search(r'[^\W_]', part))}")
        if rest and not rule.marked:
            continue
        for words in used:
            if words in opening:
                found[words].append("")
                continue
            found[words].append(place)
            if rule.marked and words in unconfirmed - confirmed:
                problems.append(f"marked, but it was `from code, not confirmed`: {place}")
            elif not rule.marked and words in confirmed - unconfirmed and words in gone:
                problems.append(f"without the mark: {place}: {words}")
    pages = {path: [rule_text.bare(line) for line in project.read(path).text.split("\n")] for path in project._pages()}
    in_rules, left = {(rule.path, rule.number) for rule in project.rules}, 0
    titled = {rule_text.plain(match) for rule in project.rules for match in re.findall(r"\*\*[^*]+\*\*", project.read(rule.path).text.split("\n")[rule.number - 1])}
    dropped, alone = decided(project, before)
    for words, count in gone.items():
        places = found.get(words, [])
        left += count if words not in opening else 0
        if len(places) + stood[words] >= count or words in opening and (places or words in titled or words in dropped):
            continue
        i, block, piece = next(one for one in every if one[2].words == words)
        if piece.kind == "heading" and CHAPTER.match(words):
            continue
        elsewhere = [f"{path}:{number}" for path, lines in pages.items() for number, line in enumerate(lines, 1) if (path, number) not in in_rules and rule_text.holds(line, words)
                     and not rule_text.holds(rule_text.bare(git_read.try_text(project.root, "show", f"{commit}:./{path}") or ""), words)]
        if elsewhere:
            notes.append(f"outside Rules: {words}: {', '.join(elsewhere[:3])}")
        else:
            problems.append(f"in no document{f' ({len(places)} of {count})' if places else ''}: {words} ({CONSTITUTION}:{block.line} before)")
    for words, places in found.items():
        if words not in opening and len(places) > gone.get(words, 0):
            problems.append(f"twice: {words}: " + ", ".join(([CONSTITUTION] if stands[words] else []) + places))
    blocks_now = collections.Counter(block.pieces[0].words for block in now if block.kind == "other")
    up = belongs(old)
    for i, block in enumerate(old):
        if block.kind != "other":
            continue
        words = block.pieces[0].words
        blocks_now[words] -= 1
        if blocks_now[words] < 0:
            if not any(words in rule_text.plain(project.read(path).text) for path in project._pages()):
                problems.append(f"in no document: {block.pieces[0].text[:90]} ({CONSTITUTION}:{block.line} before)")
        elif i in up and old[up[i]].sentences()[-1].words in gone and words not in alone:
            problems.append(f"left alone: {CONSTITUTION}:{block.line} before, the sentence in front of it went: {block.pieces[0].text[:60]}")
    notes += [f"new in {CONSTITUTION}: {words}" for words in (stands - was) if not re.match(r"now in docs/", words, re.I)]
    told = " ".join(rule_text.plain(line) for path in project._pages() for line in project.read(path).text.split("\n") if line.strip().startswith(AGREED))
    tags = [collections.Counter(tag for block in side for piece in block.pieces for tag in piece.tags) for side in (old, now)]
    problems += [f"a tag is gone: {tag}" for tag in tags[0] - tags[1] if not re.fullmatch(r"\[[\w-]+\]", tag) and rule_text.plain(tag) not in told]
    if not left and not problems:
        print(f"move-rules: no sentence left {CONSTITUTION}")
        return 0
    for line in problems + notes + same_place(project, base):
        print(f"- {line}")
    into = collections.Counter(place.split(":")[0] for words, places in found.items() if words in gone for place in places if place)
    print(f"move-rules: {left} sentences left {CONSTITUTION}; " + "".join(f"{path}: {count}, " for path, count in into.items())
          + f"{sum(note.startswith('outside') for note in notes)} outside Rules, {len(problems)} to repair")
    return 1 if problems else 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("verb", choices=("sentences", "show", "move", "check"))
    parser.add_argument("--all", action="store_true", help="sentences: the whole constitution")
    parser.add_argument("--base", metavar="COMMIT", default="", help="check: compare with this commit instead of HEAD")
    parser.add_argument("--root", default=quality_profile.REPO, help="project root (default: this script's project)")
    args = parser.parse_args(argv)
    if args.all and args.verb != "sentences" or args.base and args.verb != "check":
        parser.error("--all goes with sentences, --base with check")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    try:
        project = docs.Project(args.root)
        if not os.path.isfile(os.path.join(project.root, CONSTITUTION)):
            raise docs.DocsError(f"no {CONSTITUTION}")
        if args.verb == "sentences":
            return sentences(project, args.all)
        if args.verb == "check":
            return check(project, args.base or "HEAD")
        return (show if args.verb == "show" else move)(project, load(project))
    except Refused as exc:
        print("move-rules: nothing was changed\n" + "\n".join(f"- {line}" for line in str(exc).splitlines()))
        return 1
    except (docs.DocsError, git_read.GitError, OSError) as exc:
        print(f"move-rules: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
