#!/usr/bin/env python3
"""The form of tickets and the owner's approval of each: of a decomposition file (`/frg:decompose`) and of the one ticket
of a task, `specs/<directory>/ticket.md` (`/frg:light`, `/frg:specify`). Forge-owned.

Usage:
  python3 scripts/forge/decomposition.py check <file> --for reader
      "## Added by the session", the tree against the issues, and the sections of every issue not created yet.
  python3 scripts/forge/decomposition.py check <file> --for owner [<n>]
      The same, and the notes of every issue (`#### Scope` of a leaf, `#### Reader`); with <n>, the sections and notes of that issue only.
  python3 scripts/forge/decomposition.py check <file> --for create [<n>]
      The same with a valid approval, for every issue not created yet; with <n>, for that issue and the containers above it
      that are not created. What it depends on, directly or through others, is created or approved too. A created or existing <n> is refused: it is never created again.
  python3 scripts/forge/decomposition.py approve <file> <n>
      Refuses as `check --for owner <n>` does, and a leaf with an open check (`Check: open, <who> decides`): it waits, and
      nothing is created that depends on it. Else writes `**Approved**: <date> · <checksum>` as the last line of the
      issue's notes, prints it, and changes no other line. The checksum covers the heading and the sections; in a file of
      one ticket everything but the approval, the scope table too.
  python3 scripts/forge/decomposition.py ticket <file> [--for owner]
      A file of one ticket: the heading `### 1. Ticket: <title>`, its sections, `#### Scope` and the approval line, nothing
      else; with `--for owner` without the approval. `approve <file> 1` works on it and refuses what `--for owner` refuses.
  python3 scripts/forge/decomposition.py status <file>
      One line for each issue: existing, created, approved, changed since the approval, not approved.

Which of the two a file is, is told by its content: a decomposition file has `## Tree` or `## Issues`, or begins with
`# Decomposition`. The one kind given to a command of the other is a fault.

A heading, a label or `####` in a fenced block or a quotation is no structure. An issue with a key in "## Tree" is created:
its text is the text sent, and nothing is asked of it.

Exit codes: 0 done (`check`: "ok"); 1 one line for each fault; 2 a wrong call, or a file that cannot be read or written.
Python 3.9+, standard library only.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import os
import re
import shutil
import sys
import tempfile
from typing import Dict, List, NamedTuple, Optional, Tuple

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spec_refs  # noqa: E402  (sibling module; path set above)

ADDED, STATE, TREE, ISSUES = "Added by the session", "Current State", "Tree", "Issues"
LEAF = ("Context", "Outcome", "Stays separate", "Already true", "Decided", "Out of scope", "Depends on", "Open questions")
CONTAINER = ("Intent", "Outcome", "Split into", "Depends on")
LABEL = re.compile(rf"^({'|'.join(dict.fromkeys(LEAF + CONTAINER))}):(.*)$")
LEVELS = {"Epic": 0, "Ticket": 1, "Subtask": 2}
TABLE_HEADER = ["Outcome", "Place", "State", "Proof or answer"]
KEY = r"(?:#\d+|[A-Za-z][A-Za-z0-9_]*-\d+)"
TREE_LINE = re.compile(r"^(\s*)(?:[-*+]\s+)?(\d+)\.\s+(Epic|Ticket|Subtask):\s+(\S.*)$")
TREE_PART = re.compile(rf"^(?:depends on: (?:none|\d+(?: \((?:not )?linked\))?(?:, ?\d+(?: \((?:not )?linked\))?)*)"
                       rf"|key: (?:—|{KEY})|parent: \d+(?: \((?:not )?linked\))?|existing)$")
PART_NAME = re.compile(r"^part(?: unknown|: \S.*)$")  # of an existing issue only
ISSUE_HEADING = re.compile(r"^###[ \t]+(\d+)\.\s+(Epic|Ticket|Subtask):[ \t]*(\S.*)$")
APPROVED = re.compile(r"^\*\*Approved\*\*: (\d{4}-\d\d-\d\d) · ([0-9a-f]{12})$")
ANSWER = re.compile(r"^\*\*Owner's answer\*\* \((\d{4}-\d\d-\d\d)\):$")
NOTHING = "Nothing added; the owner's words that hold every leaf:"
FINDING = re.compile(r"\S.*?\s—\s+(?:fixed|asked|left):\s*\S|\S.*?\s—\s+not true:\s*\S")
NOT_TRUE = re.compile(r"\s—\s+not true:(.*)$")
FILE_LINE = re.compile(r"`(?=[^`]*[A-Za-z_])[^`\s](?:[^`\n]*[^`\s])?`:\d+|`(?=[^`]*[A-Za-z_])[^`\s]+:\d+`|(?<![\w/.-])(?!//)(?=[^\s`|:,;]*[A-Za-z_])(?:[^\s`|:,;]*[./][^\s`|:,;]*|Makefile|Dockerfile):\d+")
QUOTED = re.compile(r"\"[^\"]*\w[^\"]*\"|“[^”]*\w[^”]*”|«[^»]*\w[^»]*»|„[^“”]*\w[^“”]*[“”]")


class Node(NamedTuple):
    number: int
    level: str
    title: str
    key: str
    existing: bool
    depends: Tuple[int, ...]


class File:
    """The file as read: its lines, which of them are structure, the tree and the block of each issue. A file of one
    ticket has a tree and a block of that one."""

    def __init__(self, raw: str, ticket: bool = False):
        self.raw = raw.split("\n")
        self.lines = [line.rstrip("\r") for line in self.raw]
        self.lines[0] = self.lines[0].lstrip("\ufeff")
        self.faults: List[str] = []
        self.hidden: List[bool] = []
        self.fenced: List[bool] = []
        fence, opened = None, 0
        for number, line in enumerate(self.lines):
            new = spec_refs.fence_update(fence, line)
            inside = fence is not None or new is not None
            opened = number if fence is None else opened
            fence = new
            self.fenced.append(inside)
            self.hidden.append(inside or line.lstrip().startswith(">"))
        if fence is not None:
            self.faults.append(f"the code block of line {opened + 1} is never closed -> close it")
        self.ticket = ticket
        if ticket:
            self._one_ticket()
            return
        self.parts = self._parts()
        self.tree = self._tree()
        self.blocks = self._blocks()
        self._pair()
        self.faults += self.empty_epics()

    def decomposition(self) -> bool:
        first = next((line for line in self.lines if line.strip()), "")
        return first.startswith("# Decomposition") or any(self.heading(n, 2) in (TREE, ISSUES) for n in range(len(self.lines)))

    def ticket_like(self) -> bool:
        return not self.decomposition() and any(self.heading(n, 3) is not None for n in range(len(self.lines)))

    def _one_ticket(self) -> None:
        self.parts, self.tree, self.blocks = {}, [], {}
        heads = [n for n in range(len(self.lines)) if self.heading(n, 3) is not None]
        if not heads:
            self.faults.append("no `### 1. Ticket: <title>` heading -> write the ticket under it")
            return
        start = heads[0]
        found = ISSUE_HEADING.match(self.lines[start].strip())
        if not found or found.group(1, 2) != ("1", "Ticket"):
            self.faults.append(f"the heading is `{self.lines[start].strip()}` -> `### 1. Ticket: <title>`")
        above = next((line.strip() for line in self.lines[:start] if line.strip()), "")
        if above:
            self.faults.append(f"`{above}` stands above the heading -> nothing else belongs in the file")
        self.faults += [f"`{self.lines[n].strip()}`: a second heading of a ticket -> one ticket a file" for n in heads[1:]]
        self.faults += [f"`{self.lines[n].strip()}` is no heading of a ticket file -> take it out" for n in range(start, len(self.lines))
                        if self.heading(n, 1) is not None or self.heading(n, 2) is not None]
        title = found.group(3).strip() if found else ""
        self.tree = [Node(1, "Ticket", title, "", False, ())]
        self.blocks = {1: (start, len(self.lines), "Ticket", title)}

    def heading(self, number: int, level: int) -> Optional[str]:
        if self.hidden[number]:
            return None
        found = re.match(rf"^ {{0,3}}#{{{level}}}(?!#)(?:[ \t]+(.*))?$", self.lines[number])
        return (found.group(1) or "").strip() if found else None

    def _parts(self) -> "Dict[str, Tuple[int, int]]":
        """title of a `## ` section -> (its heading's line, the line after its last)."""
        starts = [(n, title) for n in range(len(self.lines)) for title in [self.heading(n, 2)] if title is not None]
        parts: Dict[str, Tuple[int, int]] = {}
        for index, (start, title) in enumerate(starts):
            if title in parts and title in (ADDED, STATE, TREE, ISSUES):
                self.faults.append(f"`## {title}` stands twice -> keep one")
            parts[title] = (start, starts[index + 1][0] if index + 1 < len(starts) else len(self.lines))
        for title in (TREE, ISSUES):
            if title not in parts:
                self.faults.append(f"`## {title}` is missing -> add it")
        if ISSUES in parts:
            self.faults += [f"`## {title}` stands after `## {ISSUES}` -> nothing but the issues belongs there"
                            for start, title in starts if start > parts[ISSUES][0] and title != ISSUES]
        return parts

    def _tree(self) -> "List[Node]":
        nodes: List[Node] = []
        start, end = self.parts.get(TREE, (0, 0))
        for n in range(start + 1, end):
            line = self.lines[n].strip()
            if self.fenced[n]:
                if TREE_LINE.match(line):
                    self.faults.append(f"`## {TREE}`: `{line}` stands in a code block -> write the tree as plain lines")
                continue
            if not line or self.hidden[n] or line.startswith("Capability:"):
                continue
            found = TREE_LINE.match(line)
            if not found:
                self.faults.append(f"`## {TREE}`: cannot read `{line}` -> `<n>. <level>: <title> · depends on: <numbers | none>`")
                continue
            number, level = int(found.group(2)), found.group(3)
            title, *rest = [part.strip() for part in found.group(4).split(" · ")]
            known = [TREE_PART]
            if "existing" in rest:
                known.append(PART_NAME)
                first = next(index for index, part in enumerate(rest) if TREE_PART.match(part) or PART_NAME.match(part))
                title, rest = " · ".join([title, *rest[:first]]), rest[first:]
            unknown = [part for part in rest if not any(each.match(part) for each in known)]
            if unknown:
                self.faults.append(f"`## {TREE}`, issue {number}: cannot read `{' · '.join(unknown)}` -> depends on:, key: <KEY | —>, parent: or existing")
            kinds = [part.split(":")[0].replace("part unknown", "part") for part in rest]
            if len(kinds) != len(set(kinds)):
                self.faults.append(f"`## {TREE}`, issue {number}: a part of the line stands twice -> keep one")
            key = next((part[5:] for part in rest if part.startswith("key: ") and part != "key: —"), "")
            existing = "existing" in rest
            if existing and not re.match(rf"{KEY}(?=\s|$)", title):
                self.faults.append(f"`## {TREE}`, issue {number}: an existing issue starts with its key -> `<n>. <level>: <KEY> <title> · existing`")
            if any(node.number == number for node in nodes):
                self.faults.append(f"`## {TREE}`: number {number} stands twice -> give each issue its own")
            depends = tuple(int(each) for part in rest if part.startswith("depends on:") for each in re.findall(r"\d+", part))
            nodes.append(Node(number, level, title, key, existing, depends))
        if TREE in self.parts and not nodes:
            self.faults.append(f"`## {TREE}` names no issue -> add one line for each")
        elif nodes and all(node.existing for node in nodes):
            self.faults.append(f"`## {TREE}` holds no issue to create, only existing ones -> add the new issues")
        numbers, above = {node.number for node in nodes}, []
        for node in nodes:
            for other in node.depends:
                if other == node.number:
                    self.faults.append(f"`## {TREE}`, issue {node.number}: depends on itself -> take the number out")
                elif other not in numbers:
                    self.faults.append(f"`## {TREE}`, issue {node.number}: depends on {other}, which the tree does not have -> name a number of the tree")
            above = [each for each in above if LEVELS[each] < LEVELS[node.level]]
            if node.level == "Subtask" and above[-1:] != ["Ticket"]:
                self.faults.append(f"issue {node.number}: a subtask with no ticket above it in `## {TREE}` -> put its ticket's line before it")
            above.append(node.level)
        return nodes

    def _blocks(self) -> "Dict[int, Tuple[int, int, str, str]]":
        """number -> (heading line, line after the block, level, title)."""
        if ISSUES not in self.parts:
            return {}
        start, end = self.parts[ISSUES]
        heads = [n for n in range(start + 1, end) if self.heading(n, 3) is not None]
        stray = next((n for n in range(start + 1, heads[0] if heads else end) if self.lines[n].strip()), None)
        if stray is not None:
            self.faults.append(f"`## {ISSUES}`: stray line `{self.lines[stray].strip()}` before the first issue -> remove it")
        blocks: Dict[int, Tuple[int, int, str, str]] = {}
        made = {node.number for node in self.tree if node.key}
        for index, n in enumerate(heads):
            found = ISSUE_HEADING.match(self.lines[n].strip())
            if not found:
                previous = next((number for number, block in blocks.items() if block[1] > n), None)
                if previous not in made:
                    self.faults.append(f"`## {ISSUES}`: cannot read `{self.lines[n].strip()}` -> `### <n>. <Epic | Ticket | Subtask>: <title>`")
                continue
            number = int(found.group(1))
            if number in blocks:
                self.faults.append(f"issue {number}: stands twice under `## {ISSUES}` -> give each issue its own number")
            later = next((head for head in heads[index + 1:] if ISSUE_HEADING.match(self.lines[head].strip())), end)
            blocks[number] = (n, later, found.group(2), found.group(3).strip())
        return blocks

    def _pair(self) -> None:
        if ISSUES not in self.parts or TREE not in self.parts:
            return
        for node in self.tree:
            block = self.blocks.get(node.number)
            if node.existing:
                if block:
                    self.faults.append(f"issue {node.number}: an existing issue has a text under `## {ISSUES}` -> remove the text, or the word `existing`")
            elif not block:
                self.faults.append(f"issue {node.number}: in `## {TREE}`, but no text under `## {ISSUES}` -> write it, or take the line out")
            elif block[2] != node.level:
                self.faults.append(f"issue {node.number}: {node.level} in `## {TREE}`, {block[2]} in its heading -> make them the same")
            elif not node.key and plain(block[3]) != plain(node.title):
                self.faults.append(f"issue {node.number}: another title in `## {TREE}` than in its heading -> make them the same")
        numbers = {node.number for node in self.tree}
        self.faults += [f"issue {number}: a text under `## {ISSUES}`, but no line in `## {TREE}` -> add it, or remove the text"
                        for number in self.blocks if number not in numbers]

    def empty_epics(self) -> "List[str]":
        return [f"issue {node.number}: a new epic with no ticket under it in `## {TREE}` -> add its tickets, or take it out"
                for index, node in enumerate(self.tree) if node.level == "Epic" and not node.existing and not node.key
                and (index + 1 == len(self.tree) or self.tree[index + 1].level == "Epic")]

    def node(self, number: int) -> Optional[Node]:
        return next((node for node in self.tree if node.number == number), None)

    def is_container(self, node: Node) -> bool:
        following = self.tree[self.tree.index(node) + 1:]
        return node.level == "Epic" or (node.level == "Ticket" and bool(following) and following[0].level == "Subtask")

    def with_containers(self, number: int) -> "List[Node]":
        """The containers above the issue and the issue, those that are still to be created."""
        index = self.tree.index(self.node(number))
        found, level = [self.tree[index]], LEVELS[self.tree[index].level]
        for node in reversed(self.tree[:index]):
            if LEVELS[node.level] < level:
                found.insert(0, node)
                level = LEVELS[node.level]
        return [node for node in found if not node.key and not node.existing]

    def leaned_on(self, node: Node) -> "List[Node]":
        """What the issue depends on, directly or through others, and is still to be created."""
        found: "List[Node]" = []
        waiting = list(node.depends)
        while waiting:
            other = self.node(waiting.pop())
            if other and other is not node and other not in found and not other.key and not other.existing and other.number in self.blocks:
                found.append(other)
                waiting += other.depends
        return found

    def notes_start(self, number: int) -> int:
        start, end = self.blocks[number][:2]
        return next((n for n in range(start + 1, end) if self.heading(n, 4) is not None
                     or (not self.hidden[n] and self.lines[n].startswith("**Approved**:"))), end)

    def approvals(self, number: int) -> "List[int]":
        start, end = self.blocks[number][:2]
        return [n for n in range(start + 1, end) if not self.hidden[n] and self.lines[n].startswith("**Approved**:")]

    def checksum(self, number: int) -> str:
        start, end = self.blocks[number][:2]
        approvals = self.approvals(number) if self.ticket else []  # the table is the scope of the one ticket
        end = end if self.ticket else self.notes_start(number)
        covered = [self.lines[n].rstrip(" \t\r") for n in range(start, end) if n not in approvals]
        while covered and not covered[-1]:
            covered.pop()
        return hashlib.sha256("\n".join(covered).encode("utf-8")).hexdigest()[:12]

    def state(self, number: int) -> str:
        """`approved`, `changed since the approval`, `not approved` or `twice`."""
        found = self.approvals(number)
        if len(found) != 1:
            return "twice" if found else "not approved"
        line = APPROVED.match(self.lines[found[0]].rstrip())
        if not line or not is_date(line.group(1)):
            return "not approved"
        after = any(text.strip() for text in self.lines[found[0] + 1:self.blocks[number][1]])
        return "changed since the approval" if after or line.group(2) != self.checksum(number) else "approved"


def plain(title: str) -> str:
    return " ".join(title.split()).rstrip(".")


def is_date(text: str) -> bool:
    try:
        datetime.date.fromisoformat(text)
    except ValueError:
        return False
    return True


def added_faults(file: File) -> "List[str]":
    where = f"`## {ADDED}`"
    if ADDED not in file.parts:
        return [f"{where} is missing -> add it between the head and `## {STATE}`"]
    start, end = file.parts[ADDED]
    if STATE not in file.parts or file.parts[STATE][0] < start or (TREE in file.parts and file.parts[TREE][0] < start):
        return [f"{where} has to stand before `## {STATE}` and `## {TREE}`"]
    faults: List[str] = []
    items, nothing, answers = 0, 0, 0
    quoted: List[int] = []  # the quoted lines under each answer header
    for n in range(start + 1, end):
        line = file.lines[n].rstrip()
        answer = ANSWER.match(line)
        item = re.match(r"^\d+\. (.*)$", line)
        if not line:
            continue
        if line.startswith(">") and not file.fenced[n]:
            if nothing or answers:
                quoted[-1] += bool(line.lstrip("> \t"))
                continue
        elif not file.hidden[n]:
            if line == NOTHING:
                nothing += 1
                quoted.append(0)
                continue
            if answer and is_date(answer.group(1)) and items:
                answers += 1
                quoted.append(0)
                continue
            if item and not answers:
                items += 1
                if not re.match(r"\S.*?\s— follows:\s*[^\s—]", item.group(1)):
                    faults.append(f"{where}: `{line}` lacks what follows -> `<n>. <what> — follows: <what follows from it>`")
                continue
        faults.append(f"{where}: cannot read `{line}` -> numbered items of one line, `**Owner's answer** (<YYYY-MM-DD>):` and the words after `> `, "
                      f"or `{NOTHING}` and quoted words")
    if nothing and (items or answers or nothing > 1):
        faults.append(f"{where}: both items and `Nothing added` -> keep one of the two")
    elif not nothing and not (items and answers):
        faults.append(f"{where}: needs numbered items and an `**Owner's answer** (<YYYY-MM-DD>):`, or `{NOTHING}`")
    elif not all(quoted):
        faults.append(f"{where}: no quoted words -> quote the owner's words, each line after `> `")
    return faults


def form_faults(file: File, node: Node, final: bool = False) -> "List[str]":
    """The heading and the sections of one issue. `final`: a check that is still open is a fault too."""
    expected = CONTAINER if file.is_container(node) else LEAF
    number, issue = node.number, f"issue {node.number}"
    faults: List[str] = []
    found: List[Tuple[str, str, List[int]]] = []
    for n in range(file.blocks[number][0] + 1, file.notes_start(number)):
        line = file.lines[n]
        label = None if file.hidden[n] else LABEL.match(line)
        if label:
            found.append((label.group(1), label.group(2).strip(), []))
        elif not line.strip():
            continue
        elif found and (file.hidden[n] or line.startswith((" ", "\t", "- "))):
            found[-1][2].append(n)
        else:
            where = f"{issue}, {found[-1][0]}" if found else issue
            faults.append(f"{where}: `{line.strip()}` is outside the form -> a label of the form, a `- ` item or an indented line")
    names = [name for name, _, _ in found]
    faults += [f"{issue}, {name}: missing -> add the line `{name}:`; an empty one holds `—`, `Outcome:` never"
               for name in expected if name not in names]
    faults += [f"{issue}, {name}: twice -> keep one" for name in dict.fromkeys(names) if names.count(name) > 1]
    faults += [f"{issue}, {name}: not a section of a {'container' if expected == CONTAINER else 'leaf'} -> move what it says"
               for name in dict.fromkeys(names) if name not in expected]
    order = [name for name in names if name in expected]
    if order != sorted(order, key=expected.index):
        faults.append(f"{issue}: sections out of order -> {', '.join(expected)}")
    for name, inline, body in found:
        if name == "Outcome":
            faults += outcome_faults(file, node, inline, body, final)
        elif not inline and not body:
            faults.append(f"{issue}, {name}: empty -> write it, or `—`")
    return faults


def outcome_items(file: File, inline: str, body: "List[int]") -> "Tuple[List[List[int]], List[int]]":
    """(the lines of each item below the label, the lines before the first item)."""
    items: List[List[int]] = [[]] if inline else []
    before: List[int] = []
    for n in body:
        if not file.hidden[n] and file.lines[n].startswith("- "):
            items.append([n])
        else:
            (items[-1] if items else before).append(n)
    return items, before


def outcome_faults(file: File, node: Node, inline: str, body: "List[int]", final: bool) -> "List[str]":
    where = f"issue {node.number}, Outcome"
    items, before = outcome_items(file, inline, body)
    if (not items and not before) or inline in ("—", "–", "-"):
        return [f"{where}: empty -> say what works after this issue"]
    if inline and len(items) > 1:
        return [f"{where}: an item on the label's line and items below -> put every outcome on a `- ` line below"]
    faults = [f"{where}: `{file.lines[n].strip()}` is no item -> start each outcome with `- `" for n in before]
    if file.is_container(node):
        return faults
    for index, lines in enumerate(items):
        said, fence = [inline[2:] if inline.startswith("- ") else inline] if inline else [], None
        code = any(file.fenced[n] for n in lines)
        for n in lines:
            text = file.lines[n].strip()
            new = spec_refs.fence_update(fence, text)
            if not (file.hidden[n] or fence or new):
                said.append(text[2:] if text.startswith("- ") else text)
            fence = new
        # a backtick after a letter is an apostrophe, not the start of a code span
        joined = re.sub(r"(?<![\w`])`[^`]*`", "x", re.sub(r"<!--.*?(?:-->|$)", " ", " ".join(said)))
        result, mark, check = joined.partition("Check:")
        if mark and code and not re.search(r"\w", check):
            faults.append(f"{where}: the check of item {index + 1} is only a code block -> say in words what shows the result")
        elif not mark or not re.search(r"\w", check):
            faults.append(f"{where}: item {index + 1} has no `Check:` -> add `Check: <what shows it>`")
        elif final and re.match(r"(?i)\s*open\s*(?:[,.:;—–-]|$)", check):
            faults.append(f"{where}: the check of item {index + 1} is open -> the ticket waits for who decides it")
        elif not re.search(r"\w", result):
            faults.append(f"{where}: item {index + 1} names no result before `Check:` -> say what works")
    return faults


def outcome_count(file: File, number: int) -> int:
    start, stop = file.blocks[number][0], file.notes_start(number)
    inline, body, inside = "", [], False
    for n in range(start + 1, stop):
        label = None if file.hidden[n] else LABEL.match(file.lines[n])
        if label:
            inside = label.group(1) == "Outcome"
            inline = label.group(2).strip() if inside else inline
        elif inside and file.lines[n].strip():
            body.append(n)
    return len(outcome_items(file, inline, body)[0])


def notes_faults(file: File, node: Node) -> "List[str]":
    """`#### Scope` of a leaf and `#### Reader`."""
    issue, leaf = f"issue {node.number}", not file.is_container(node)
    wanted = ("Scope",) if file.ticket else ("Scope", "Reader") if leaf else ("Reader",)
    faults: List[str] = []
    found: Dict[str, List[int]] = {}
    current = None
    for n in range(file.notes_start(node.number), file.blocks[node.number][1]):
        title = file.heading(n, 4)
        if title is not None:
            current = title
            if title not in wanted:
                faults.append(f"{issue}: `#### {title}` is no note of this issue -> only {' and '.join('`#### ' + name + '`' for name in wanted)}")
            elif title in found:
                faults.append(f"{issue}, #### {title}: twice -> keep one")
            found.setdefault(title, [])
        elif file.lines[n].strip() and not file.lines[n].startswith("**Approved**:"):
            if current is None:
                faults.append(f"{issue}: `{file.lines[n].strip()}` stands after the `**Approved**` line -> move it above")
            else:
                found[current].append(n)
    missing = {"Scope": "add its table after the sections",
               "Reader": "run the reader on the tree (PHASE 4) and write here what became of its findings"}
    faults += [f"{issue}, #### {name}: missing -> {missing[name]}" for name in wanted if name not in found]
    if leaf and "Scope" in found:
        faults += scope_faults(file, node.number, found["Scope"])
    if "Reader" in found:
        faults += reader_faults(file, node.number, found["Reader"])
    return faults


def cells(line: str) -> "Optional[List[str]]":
    parts = re.split(r"(?<!\\)\|", line.strip())
    return [part.strip() for part in parts[1:-1]] if len(parts) > 2 and not parts[0] and not parts[-1] else None


def scope_faults(file: File, number: int, lines: "List[int]") -> "List[str]":
    where = f"issue {number}, #### Scope"
    header = f"| {' | '.join(TABLE_HEADER)} |"
    faults = [f"{where}: `{file.lines[n].strip()}` is no line of the table -> the table only"
              for n in lines if file.hidden[n] or cells(file.lines[n]) is None]
    rows = [cells(file.lines[n]) for n in lines if not file.hidden[n] and cells(file.lines[n]) is not None]
    if len(rows) < 2 or rows[0] != TABLE_HEADER or not all(re.match(r":?-+:?$", cell) for cell in rows[1]):
        return faults + [f"{where}: no table with the header `{header}` and its `|---|` line -> write it so"]
    count, covered, seen = outcome_count(file, number), set(), set()
    for row in rows[2:]:
        shown = f"row `| {' | '.join(row)} |`"
        if len(row) != 4:
            faults.append(f"{where}: {shown} has {len(row)} cells -> four; write a `|` inside a cell as `\\|`")
            continue
        outcome, place, state, proof = row
        item = int(outcome.rstrip(".")) if re.match(r"\d+\.?$", outcome) else 0
        if not 1 <= item <= count:
            faults.append(f"{where}: {shown} there is no outcome {outcome or 'without a number'} -> the number of an item, 1 to {count}")
        covered.add(item)
        if not re.search(r"\w", place):
            faults.append(f"{where}: {shown} names no place -> one place a row")
        elif (item, place) in seen:
            faults.append(f"{where}: two rows for outcome {item} and {place} -> keep one")
        seen.add((item, place))
        if state == "there already":
            if not FILE_LINE.search(proof):
                faults.append(f"{where}: {shown} is there already without a file:line -> name the line that shows it")
        elif state == "not done":
            date = re.search(r"\d{4}-\d\d-\d\d", QUOTED.sub(" ", proof))
            if not QUOTED.search(proof) or not date or not is_date(date.group()):
                faults.append(f"{where}: {shown} is not done without the owner's answer -> quote it and give its date; no answer yet: ask")
        elif state != "do":
            faults.append(f"{where}: {shown} has the state `{state}` -> do, there already or not done")
    faults += [f"{where}: no row for outcome {item} -> one row for each place it concerns"
               for item in range(1, count + 1) if item not in covered]
    return faults


def reader_faults(file: File, number: int, lines: "List[int]") -> "List[str]":
    where = f"issue {number}, #### Reader"
    findings: List[str] = []
    none, faults = 0, []
    for n in lines:
        line = file.lines[n].rstrip()
        if not file.hidden[n] and line in ("none", "- none"):
            none += 1
        elif not file.hidden[n] and line.startswith("- "):
            findings.append(line[2:])
        elif findings and line.startswith((" ", "\t")):
            findings[-1] += " " + line.strip()
        else:
            faults.append(f"{where}: cannot read `{line}` -> one `- ` line a finding, or `none`")
    if none and findings:
        faults.append(f"{where}: `none` and findings -> keep one of the two")
    elif not none and not findings:
        faults.append(f"{where}: empty -> one line a finding, or `none`")
    for finding in findings:
        untrue = NOT_TRUE.search(finding)
        if not FINDING.search(finding):
            faults.append(f"{where}: `{finding}` does not say what became of it -> ` — fixed: how`, `asked: the answer`, "
                          "`not true: file:line` or `left: reason`")
        elif untrue and not FILE_LINE.search(untrue.group(1)):
            faults.append(f"{where}: `{finding}` is not true without a file:line -> name the line that shows it")
    return faults


def approval_faults(file: File, number: int) -> "List[str]":
    state = file.state(number)
    again = f"show it to the owner and, on their yes, run `approve <file> {number}`"
    if state == "approved":
        return []
    if state == "twice":
        return [f"issue {number}: `**Approved**` stands twice -> {again}"]
    found = file.approvals(number)
    if found and any(line.strip() for line in file.lines[found[0] + 1:file.blocks[number][1]]):
        return [f"issue {number}: changed since the approval, text stands after the `**Approved**` line -> move it above; {again}"]
    return [f"issue {number}: {state} -> {again}"]


def never_created(node: Node) -> str:
    what = "existing" if node.existing else f"created already ({node.key})"
    return f"issue {node.number}: {what} -> do not create or approve it"


def lean_fault(file: File, other: Node) -> str:
    """Why an issue that depends on `other` cannot be created yet, "" when nothing stands in the way."""
    if file.state(other.number) != "approved":
        return f"is {file.state(other.number)}"
    return "has an open check" if form_faults(file, other, final=True) != form_faults(file, other) else ""


def check(file: File, who: str, number: Optional[int]) -> "List[str]":
    """`who`: reader, owner, create, or approve, which asks what owner does and that no check is open."""
    faults = [*file.faults, *added_faults(file)]
    open_nodes = [node for node in file.tree if not node.key and not node.existing and node.number in file.blocks]
    target = None if number is None else file.node(number)
    if target and (target.key or target.existing):
        faults.append(never_created(target))
    chosen = open_nodes if number is None else [node for node in open_nodes if node.number == number]
    if who == "create":
        if target:
            above = [node.number for node in file.with_containers(number)]
            chosen = [node for node in open_nodes if node.number in above]
    for node in chosen:
        faults += form_faults(file, node, final=who in ("approve", "create"))
    if who != "reader":
        for node in chosen:
            faults += notes_faults(file, node)
    if who == "create":
        for node in chosen:
            faults += approval_faults(file, node.number)
            faults += [f"issue {node.number}: depends on {other.number}, which {lean_fault(file, other)} -> it waits for that one"
                       for other in file.leaned_on(node) if lean_fault(file, other)]
    return list(dict.fromkeys(faults))


def checked_ticket(file: File, path: str, approval: bool) -> "List[str]":
    faults = list(file.faults)
    for node in file.tree:
        faults += form_faults(file, node, final=True) + notes_faults(file, node) + (approval_faults(file, node.number) if approval else [])
    return list(dict.fromkeys(re.sub(r"^issue 1\b", "ticket", fault).replace("<file>", path) for fault in faults))


def read_text(path: str) -> str:
    with open(path, "rb") as handle:
        return handle.read().decode("utf-8")


def ticket_faults(path: str, approval: bool = True, shown: str = "") -> "List[str]":
    """What is wrong with a file of one ticket, `[]` when nothing is; `shown` is the path that the lines name. Raises OSError
    or UnicodeDecodeError when the file cannot be read."""
    raw = read_text(path)
    if File(raw).decomposition():
        return [f"{shown or path} is a decomposition file -> `check {shown or path} --for owner | create`"]
    return checked_ticket(File(raw, ticket=True), shown or path, approval)


def approve(path: str, file: File, number: int) -> int:
    # `check` refuses a created or existing issue too
    faults = checked_ticket(file, path, False) if file.ticket else check(file, "approve", number)
    if faults:
        print(*faults, sep="\n")
        return 1
    start, end = file.blocks[number][:2]
    line = f"**Approved**: {datetime.date.today().isoformat()} · {file.checksum(number)}"
    eol = "\r" if file.raw[start].endswith("\r") else ""
    old = file.approvals(number)
    lines = list(file.raw)
    last = max(n for n in range(start, end) if file.lines[n].strip())
    if old == [last]:
        lines[last] = line + ("\r" if lines[last].endswith("\r") else "")
    else:
        for n in reversed(old):
            del lines[n]
        end -= len(old)
        last = max(n for n in range(start, end) if lines[n].strip())
        if last == len(lines) - 1:
            lines[last] += eol
            lines.append("")
        at = last + 1
        if at < end and at < len(lines) - 1 and not lines[at].strip():
            at += 1
        lines.insert(at, line + eol)
    write(path, "\n".join(lines).encode("utf-8"))
    print(line)
    return 0


def write(path: str, data: bytes) -> None:
    """In place of the file in one step, with its mode; a link stays a link."""
    target = os.path.realpath(path)
    handle, temporary = tempfile.mkstemp(dir=os.path.dirname(target), prefix=".decomposition-")
    try:
        with os.fdopen(handle, "wb") as stream:
            stream.write(data)
        shutil.copymode(target, temporary)
        os.replace(temporary, target)
    finally:
        if os.path.exists(temporary):
            os.remove(temporary)


def status(file: File) -> int:
    if file.faults:
        print(*file.faults, sep="\n")
        return 1
    for node in file.tree:
        state = "existing" if node.existing else f"created ({node.key})" if node.key else file.state(node.number)
        print(f"{node.number}. {node.level}: {node.title}: {'not approved' if state == 'twice' else state}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="The tickets of a decomposition file and their approval.")
    commands = parser.add_subparsers(dest="what", required=True)
    checking = commands.add_parser("check")
    checking.add_argument("file")
    checking.add_argument("--for", dest="who", nargs="+", required=True, metavar="WHO", help="reader, owner [n] or create [n]")
    approving = commands.add_parser("approve")
    approving.add_argument("file")
    approving.add_argument("number", type=int)
    commands.add_parser("status").add_argument("file")
    single = commands.add_parser("ticket")
    single.add_argument("file")
    single.add_argument("--for", dest="owner", choices=("owner",))
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    who, number = "", getattr(args, "number", None)
    if args.what == "check":
        who, rest = args.who[0], args.who[1:]
        if who not in ("reader", "owner", "create") or len(rest) > (who != "reader") or not all(each.isdecimal() for each in rest):
            parser.error("--for takes: reader | owner [n] | create [n]")
        number = int(rest[0]) if rest else None
    try:
        if args.what == "ticket":
            faults = ticket_faults(args.file, approval=not args.owner)
            print(*(faults or ["ok"]), sep="\n")
            return 1 if faults else 0
        raw = read_text(args.file)
        file = File(raw)
        if file.ticket_like():
            if args.what != "approve":
                print(f"{args.file} is a ticket file (no `## {ISSUES}`) -> `ticket {args.file}`")
                return 1
            file = File(raw, ticket=True)
        if number is not None and file.node(number) is None:
            if file.faults and not file.ticket:
                print(*file.faults, sep="\n")
                return 1
            print(f"decomposition: {args.file} has no issue {number}", file=sys.stderr)
            return 2
        if args.what == "status":
            return status(file)
        if args.what == "approve":
            return approve(args.file, file, number)
        faults = check(file, who, number)
        print(*(faults or ["ok"]), sep="\n")
        return 1 if faults else 0
    except Exception as error:  # a traceback tells the caller nothing
        print(f"decomposition: cannot read or write {args.file}: {type(error).__name__}: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
