---
disable-model-invocation: true
user-invocable: false
---
# Decompose: The Form of the File

Read by `/frg:decompose` PHASE 6. `scripts/forge/decomposition.py` and a later run on the file read it: headings and labels stay as they are.

```markdown
# Decomposition: <the capability, in English>

**Date**: <YYYY-MM-DD>
**Tracker**: <`ISSUE_TRACKER` at this run: jira | github | none>
<With a tracker, the lines that `_decompose-tracker.md` names, each once it is chosen.>
**Intent (verbatim)**:
> <the intent, word for word; every line prefixed `> `, a blank line as `>`>

**Task**: <the retelling as confirmed, with the date>

<With a parent instead: **Parent**: <KEY> — <summary> (<issue type>), its description quoted the same way, then **Existing children**: <KEY> <summary> (<type>), one per line, none, or not checked. From a feature directory also: **From**: specs/<directory>.>

<**Answers**: each question about the intent and the user's answer, word for word, those from before this command too; omit when there is none.>

<**Waits**: <n>. <title> — <who decides>: <the question>; a line for each ticket that waits (PHASE 5), taken out once it is approved.>

## Added by the session

1. <what the tree rests on that the owner's words do not hold> — follows: <what follows from it; all on one line>

**Owner's answer** (<YYYY-MM-DD>):
> <the answers, word for word; a later answer: a block like this below, with its own date>

<Nothing added, instead: `Nothing added; the owner's words that hold every leaf:`, below it the words, each line after `> `.>

## Current State

<A few lines on what exists in the touched areas, with `file:line`; those of the `Already true:` lines too; the absence finding when nothing exists.>

## Tree

<The tree of PHASE 5. With a tracker, each new issue's line ends with `· key: <KEY | —>`, and each number after `depends on:` carries its link's state, `(linked)` or `(not linked)`; with GitHub, so does a child: `· parent: <n> (linked)`.>

## Issues

<Each new issue's text, in tree order; once the issue is created, the text sent (PHASE 7). Below each its notes, for this file only:>

#### Scope
| Outcome | Place | State | Proof or answer |
|---|---|---|---|
| <number of the `Outcome:` line> | <place> | <do | there already | not done> | <— | `file:line` | "<the answer>" (<date>)> |

#### Reader
- <the finding> — <fixed: how | asked: the answer | not true: file:line | left: reason>
<or `none`>

<The `**Approved**` line is written by the script alone. A container has no Scope.>
```
