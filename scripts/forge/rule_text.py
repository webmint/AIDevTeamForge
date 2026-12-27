#!/usr/bin/env python3
"""The sentences of constitution.md with their places, and how the words of rules are compared; a library, not run directly.

A block is one list item, paragraph, table row or heading, also when it is wrapped over several lines. Its pieces are a
title (`**BR-1 Names** [tag]:`) or, of an item that ends with a colon and has items below it, the words that open them,
and its sentences. A piece knows its bytes, so that it can be taken out without touching another. What is no text of a rule
(a fenced or indented block, a comment, HTML) is one block of the kind `other`, never skipped.
Tags (`[convention - why]`) and the mark `from code, not confirmed` are no words of a rule.
Python 3.9+, standard library only.
"""
from __future__ import annotations

import re
from typing import Iterable, List, NamedTuple, Optional, Tuple

import spec_refs

UNCONFIRMED = re.compile(r"[,;(]?\s*`?from code, not confirmed`?\)?", re.I)
TAG = re.compile(r"\[(?:convention|extracted|enforced|recommended|universal|confirmed|decided|agreed|project-specific|greenfield-only)\b[^\[\]]*\](?!\()", re.I)
FILE_REF = re.compile(r"\(\s*(?:`[\w@.+*\[\]-]*[/.][\w@.+*/\[\]-]*(?::[\d-]+)?`[,;\s]*)+\)")
NUMBER = re.compile(r"(?<![\w-])[A-Z]{1,5}-\d+(?![\w-])")  # what other texts cite a rule by
_END = re.compile(r"(?<=[.!?])[\"\u201d\u00bb)*]*\s+(?=[^\sa-z])")
_ITEM = re.compile(r"(?:[-*+]|\d+[.)])\s+")
_TITLE = re.compile(r"\*\*[^*]+?(?::\*\*|\*\*[\s\0]*:)\s*")
_HEADING = re.compile(r"(#{1,6})\s+")
_CELL = re.compile(r"(?<!\\)\|")
_HTML = re.compile(r"</?(?:table|thead|tbody|tr|td|th|div|details|summary|p|ul|ol|li|dl|pre|img|picture|figure|center|section|hr|h[1-6])(?:[\s>/]|$)", re.I)


def plain(text: str) -> str:
    """Words as they are compared: without bold and code marks, spaces and the punctuation at the end."""
    text = re.sub(r"\s+([.,;:])", r"\1", " ".join(re.sub(r"\*\*|`", "", text.replace("\\|", "|")).split()))
    return text.strip(" .,;:|\u2014\u2013")


def bare(text: str) -> str:
    """The same without tags, the mark of an unconfirmed rule and file references."""
    for pattern in (UNCONFIRMED, TAG, FILE_REF):
        text = pattern.sub(" ", text)
    return plain(text)


def holds(text: str, words: str) -> bool:
    """Whether a compared text has these words, as whole words."""
    return bool(words) and re.search(r"(?<!\w)%s(?!\w)" % re.escape(words), text) is not None


class Piece(NamedTuple):
    address: str              # `<line>.<n>` of a sentence, `<line>` of a row, a title or a heading
    kind: str                 # sentence, row, title, intro, heading, other
    start: int                # its bytes in the text, the space behind it and its tags included
    end: int
    text: str                 # as it is written, on one line, without tags; of a row: `<heading>: <cell>; ...`
    words: str                # as compared
    tags: Tuple[str, ...]


class Block(NamedTuple):
    line: int
    start: int                # of its first line
    body: int                 # of its words
    end: int                  # behind its last line
    indent: int
    kind: str                 # item, text, row, heading, other
    level: int                # of a heading
    pieces: Tuple[Piece, ...]
    owners: Tuple[int, ...]   # the blocks whose title or opening words it stands under, the outermost first
    table: int                # of a row: the offset of the first line of its table
    unconfirmed: bool
    quote: bool = False

    def sentences(self) -> List[Piece]:
        return [piece for piece in self.pieces if piece.kind in ("sentence", "row")]

    def lead(self) -> Optional[Piece]:
        return next((piece for piece in self.pieces if piece.kind in ("title", "intro")), None)


def cut(text: str, start: int, end: int, tags: List[Tuple[int, int]]) -> str:
    """The bytes from start to end without the tags, on one line."""
    out = ""
    for a, b in [t for t in tags if t[0] >= start and t[1] <= end] + [(end, end)]:
        part = text[start:a]
        out = out.rstrip() + part if part[:1] in (".", ",", ";", ":") else out + part
        start = b
    return " ".join(out.split())


def _raw(text: str) -> Iterable[Tuple[str, int, int, int, int, int]]:
    """(kind, line, start, body, end, indent) of each block, in order."""
    fence, offset, listed = None, 0, False
    now: Optional[Tuple] = None  # the block that the next line may go on
    other = ""                   # what kind of `other` it is: fence, comment, html, alone
    for number, line in enumerate(text.splitlines(keepends=True), 1):
        start, offset = offset, offset + len(line)
        before, fence = fence, spec_refs.fence_update(fence, line.rstrip("\r\n")) if other != "comment" else None
        words, indent = line.strip(), len(line) - len(line.lstrip())
        if other == "fence" and before is not None or other == "comment" or other == "html" and words:
            now = (*now[:4], offset, now[5])
            if other == "fence" and fence is None or other == "comment" and "-->" in words:
                yield now
                now, other = None, ""
            continue
        item, heading, sort = _ITEM.match(words), _HEADING.match(line), ""
        if fence is not None:
            sort = "fence"
        elif words.startswith("<!--"):
            sort = "comment"
        elif _HTML.match(words):
            sort = "html"
        elif "to populate_" in words or words and indent >= 4 and not now and not listed and not item:
            sort = "alone"
        if sort or not words:
            kind = "other" if sort else ""
        elif heading:
            kind, item = "heading", heading
        elif words.startswith("|"):
            kind = "row"
        elif item:
            kind = "item"
        elif now and not other and not words.startswith(">"):
            now = (*now[:4], offset, now[5])
            continue
        else:
            kind = "text"
        if now:
            yield now
        now, other = None, sort
        if kind:
            listed = kind == "item" or listed and (indent > 0 or kind == "other")
        if kind == "other":
            now = (kind, number, start, start + indent, offset, indent)
            if sort == "comment" and "-->" in words:
                yield now
                now, other = None, ""
        elif kind in ("item", "text"):
            quote = re.match(r">\s*", words) if kind == "text" else None
            now = (kind, number, start, start + indent + len((item or quote).group() if item or quote else ""), offset, indent)
        elif kind:
            yield (kind, number, start, start + (item.end() if kind == "heading" else indent), offset, indent)
    if now:
        yield now


def blocks(text: str) -> List[Block]:
    raw = list(_raw(text))
    found: List[Block] = []
    owners: List[int] = []
    table, titles, last_row = 0, [], -1  # type: int, List[str], int
    for i, (kind, line, start, body, end, indent) in enumerate(raw):
        tags = sorted({m.span() for pattern in (UNCONFIRMED, TAG) for m in pattern.finditer(text, body, end)})
        masked = list(text[body:end])
        for a, b in tags + [(body + s, body + e) for s, e, _ in spec_refs.code_spans(text[body:end].replace("\n", " "))]:
            masked[a - body:b - body] = "\0" * (b - a)
        flat, pieces, level = "".join(masked), [], 0

        def piece(address, sort, a, b):
            words = cut(text, a, b, tags)
            named = tuple(text[s:e] for s, e in tags if s >= a and e <= b and TAG.fullmatch(text[s:e]))
            return Piece(address, sort, a, b, words, plain(words), tuple(" ".join(one.split()) for one in named))

        if kind == "heading":
            level = len(_HEADING.match(text[start:end]).group(1))
            owners = []
        while owners and kind != "other" and (found[owners[-1]].indent > indent or found[owners[-1]].indent == indent and (kind == "text" or found[owners[-1]].kind != "text")):
            owners.pop()
        if kind == "other":
            words = " ".join(text[start:end].split())
            pieces = [Piece(str(line), "other", start, end, words, plain(words), ())]
        elif kind == "heading":
            pieces = [piece(str(line), "heading", body, end)]
        elif kind == "row":
            cells = [cut(text, body + a, body + b, tags) for a, b in _cells(flat)]
            if last_row != line - 1:
                table, titles = start, cells
            elif not re.fullmatch(r"[|\s:-]+", text[start:end]):
                pairs = [f"{title}: {cell}" if title else cell for title, cell in zip(titles + [""] * len(cells), cells)]
                whole = piece(str(line), "row", start, end)
                pieces = [whole._replace(text="; ".join(pairs), words=plain("; ".join(pairs)))]
            last_row = line
        else:
            follows = raw[i + 1] if i + 1 < len(raw) else None
            title = _TITLE.match(flat)
            at = body
            if title:
                pieces.append(piece(str(line), "title", body, body + title.end()))
                at = body + title.end()
            elif kind == "item" and flat.rstrip(" \r\n\0").endswith(":") and follows and follows[0] == "item" and follows[5] > indent:
                pieces.append(piece(str(line), "intro", body, end))
                at = end
            stops = [at] + [body + m.end() for m in _END.finditer(flat, at - body)] + [end]
            for a, b in zip(stops, stops[1:]):
                one = piece(f"{line}.{sum(p.kind == 'sentence' for p in pieces) + 1}", "sentence", a, b)
                if re.search(r"\w", one.words) and one.words != "None found":
                    pieces.append(one)
                elif pieces and one.tags:  # a tag behind the last sentence belongs to it
                    pieces[-1] = pieces[-1]._replace(end=b, tags=pieces[-1].tags + one.tags)
        found.append(Block(line, start, body, end, indent, kind, level, tuple(pieces), tuple(owners), table,
                           bool(UNCONFIRMED.search(text, body, end)) or any(found[o].unconfirmed and not found[o].sentences() for o in owners),
                           kind == "text" and text[start:end].lstrip().startswith(">")))
        if any(p.kind in ("title", "intro") for p in pieces):
            owners = owners + [len(found) - 1]
    return found


def _cells(flat: str) -> List[Tuple[int, int]]:
    edges = [m.start() for m in _CELL.finditer(flat)]
    if not flat.rstrip().endswith("|"):
        edges.append(len(flat))
    return [(a + 1, b) for a, b in zip(edges, edges[1:])]


def whole(found: List[Block], i: int) -> List[str]:
    """What stands whole in a block, bare: its sentences and title, the cells of a row and their sentences; last, what a title
    or opening words above it say."""
    block, own = found[i], []
    for piece in block.pieces if block.kind != "other" else ():
        own.append(piece.text)
        if piece.kind == "row":
            for cell in piece.text.split("; "):
                cell = cell.split(": ", 1)[-1]
                own += [cell, *re.split(_END, cell)]
    return [bare(one) for one in own + [found[o].lead().text for o in block.owners]]


def cover(words: str, pool: Iterable[str]) -> Tuple[str, List[str]]:
    """(what of the words is in none of the pool, the ones of the pool found in it, the longest first)."""
    used = []
    for one in sorted(set(pool) - {""}, key=lambda each: (-len(each), each)):
        words, count = re.subn(r"(?<!\w)%s(?!\w)" % re.escape(one), "\0", words)
        used += [one] * count
    return (words if re.search(r"\w", words) else ""), used


def content(words: str) -> set:
    """The beginnings of its longer words, so that `payment` and `payments` are one."""
    return {word.lower().rstrip("s")[:6] for word in re.findall(r"[^\W\d_]{4,}", words)}


def alike(words: str, others: Iterable[Tuple[int, str]]) -> List[int]:
    """The five lines that share most of the longer words, at least half: a reader must see whether they say the same."""
    mine = content(words)
    shared = sorted((-len(mine & content(other)), line) for line, other in others)
    return sorted(line for count, line in shared[:5] if -count >= max(4, len(mine) / 2))
