---
disable-model-invocation: true
user-invocable: false
---
# The Form of a Ticket

Read by `/frg:decompose` PHASE 4 for each issue, and by `/frg:light`, `/frg:research` and `/frg:specify` (`_task-forming.md` section 2) for an unclear request. Who builds a ticket reads only the ticket: what it leaves open is decided anew, and differently, by everyone who starts it.

## The Leaf

Every section is there, in this order, its label at the start of a line; its text follows on the same line or as `- ` items below it. An empty one holds `—`; `Outcome:` is never empty. Nothing stands outside the sections.

```
### <n>. <Ticket | Subtask>: <the outcome: one sentence of what a person can observe>

Context: <one line on the whole intent>; part of <the parent's title, when there is one>
Outcome: <an item for each result: `- <the result, its kinds and places by name>. Check: <what shows it>`>
Stays separate: <what looks the same or lies beside it and is left as it is, with what follows from that>
Already true: <what the code does today that the outcome leans on>
Decided: <each answer and settled fact that binds this leaf, in full, also when another leaf holds the same one>
Out of scope: <what this leaf leaves to which other leaf>
Depends on: <other leaves; outside work>
Open questions: <what the requester or the client must decide; not questions for the developer>
```

- **`Outcome:`** Two people who both meet a line deliver the same. "All", "every", "the same" and a number name their members. A line that makes something one, shared or the same says what it holds, part by part; a part left as it is stands under `Stays separate:`. A check says how somebody sees the result, never how it is built; nobody can say it yet: `Check: open, <who> decides`, and the ticket waits. The lines are not acceptance criteria: those are the plan's or the spec's.
- **A promise about later work** (one more of a kind will be easy to add): which kinds and layers it covers is the user's to say, and the line names them; the check counts the places that a new one touches, and that number is yours to set.
- **`Already true:`** holds only what you have opened in the code. The `file:line` stands under Current State of the decomposition file, Facts of the light plan or the report of the full path, never in the ticket.

## The Container

```
### <n>. <Epic | Ticket>: <the capability as a whole>

Intent: <the intent, in English>
Outcome: <what works when all its parts are done>
Split into: <the titles of its children, in dependency order>
Depends on: <the outside work of its leaves, listed for the reader>
```

## The Ticket of a Request

`specs/<directory>/ticket.md`: one leaf and its scope table; nothing else stands in the file but the approval line, which the script writes below.

```
### 1. Ticket: <title>

<the sections of a leaf>

#### Scope
| Outcome | Place | State | Proof or answer |
|---|---|---|---|
| <number of the `Outcome:` line> | <place> | <do | there already | not done> | <— | `file:line` | "<the answer>" (<date>)> |
```

The table makes a loose answer exact: a row for each result and each place it concerns, a place of the same kind that the answer did not name too. `there already` has the line you opened, each place by itself; `not done` the user's words. What nobody has settled stays an empty state.

## The Text

- **Each leaf stands on its own.** Who starts it reads only the leaf's summary and description, and those of the first five issues its `Depends on:` names, so the most needed come first, one hop (never the issues those name); never the parent.
- **Other issues by title**, never by their number in the file: it means nothing outside. An existing parent or child is named by key and title (`PROJ-123 <title>`).
- **Names that people use** for kinds and places (a screen, a type of document, an endpoint).
- **No design** and no implementation steps.
- **No Forge traces**: no command names, no `decompositions/` paths, no `file:line` into the workspace. People outside this workspace read the tracker; in wrapper mode, the client does. No `@name`: it notifies that person.
- **English** in both files and in the tracker, whatever the intent's language. Quoted source text (the intent, the parent's text, the answers) stays word for word in its own language.
