---
disable-model-invocation: true
user-invocable: false
---
# Approval: the User Approves a Spec or a Plan From Its Reader's Version

Referenced by `/frg:specify` Phase 5, `/frg:plan` Phase 3, `_autonomous-mode.md`, `_independent-gate.md` → "When It Runs" and `/frg:conduct`. It runs at the spec's and the plan's HARD GATE, in both delivery modes, after the gate (`_independent-gate.md`) and its Loop. A spec or a plan is never self-approved: the user approves it by answering its items, one at a time. Below, `<a>` is `spec` or `plan`, and `<dir>` the feature directory.

## 1. The Items

### What Was Added

In every round this runs after the gate and its fixes, before the items are written. A round with unanswered items (no entry in `history.md`, not dropped) is asked again from its items file while the artifact is the one they were written for; after a rewrite, a revision or a gate fix (the artifact is newer than the items file) the items are rebuilt from the same `<before>`, without those already answered whose text still stands.
1. **Compare**: `git diff --no-index <before> <dir>/<a>.md`. `<before>` in a later round, and for a revised spec, is `<dir>/gates/<a>.asked.md`, the copy of the version the last answered round asked about (section 4; a spec approved before 1.80.0 has none: its last commit before the revision). In the first round of a new spec it is the first file `ls -tr <dir>/gates/spec.reviewed-*.md` prints; of a plan, the authoring runner's commit, or without one read the `fixed` lines of the gate reports. None of these (a plan without gate and commit, a gate that is off, a round begun under 1.79.0): start from the present text, and tell the user that earlier additions were not checked.
2. **Find the additions**: for each behaviour, limit, order, condition or security rule the diff adds or changes, name the user's words that say it (the request, or an answer). Without them it is an addition; so is what goes further than the words ("in the order of the list" for the answer "one after another"). A gate finding or a recommendation is not the user's words.
3. **Ask or name**: an addition, or an option that a gate fix took, is a `question` only when it contradicts or changes what the user answered or confirmed, or when `_task-forming.md` section 1 asks it. Everything else is **named**: take the recommended option and add it to the reader's version (section 2, "Chosen without asking you"). A named option is no item later.

### The Kinds

Write them to `<dir>/gates/<a>-items.md` before the reader's version. They are what the user decides, so they are gathered first (this list, with the questions of "What Was Added", is the first round's; a later one: section 4, "Later Rounds"):

- **Plan, reuse and copies**: run `python3 scripts/forge/check-canonical-sources.py --plan <dir>/plan.md`. Each listed line is an item:
  - a Reuse Map row that passes over a registered definition is a `question`. The default is to reuse or extend that definition, naming the extension; the alternative is to keep the decision, with the plan's reason;
  - a Copies and Hubs row that keeps copies is a `copy` item ("Copy Items" below).
- **Open at the gate**: an open Critical (default: fix it now), a repeated deferral, and every choice the artifact records as the user's to make (a value: the next line only).
- **A value only the user knows** (`_specify-checks.md` → "Open, asked"): a `value` item for each Open Question (spec) or row that is the user's to give (plan), with that section's two options and no default; the user types the value.
- **Spec, destructive behaviour**: each behaviour the spec states that deletes, overwrites, unticks or clears what the user entered or saved, or moves money or stock, and that no user answer in `history.md` already decided. The default is the option that loses none of the user's data.
- **Spec, business rules**: each entry of its section Business Rules that `python3 scripts/forge/project-docs.py rules <dir>` calls `a question of its own`, unless an answer in `history.md` settles it in these words: a `question` with both wordings and what the change means for what works today. The options: the new words (or that the rule ends), and to keep the rule of today. An entry for `constitution.md` is always one.
- **Plan, stored data**: each Build Order step that deletes stored data or changes it with no way back (rows, a column, a table, files), also one the spec asks for, unless a user answer in `history.md` already names it. The context says what is lost and what backup the plan takes. The default is the option that keeps the data (leave the column unused, archive the rows).
- **Statements** about the behaviour, one wherever a wrong reading would be costly, no item above asks it and the confirmed task does not say it: a destructive behaviour, money or stock, a reversal of earlier behaviour. A task marked `not confirmed` is always one: the retelling. Each is phrased as a fact ending "…: correct?". A first round with no item of any kind asks one, about the behaviour whose wrong reading would cost most: nothing is approved without the user.

Format, one block per item, keys in English and the text in the user's language:

```
## Item 1
Kind: question | copy | value | statement
Context: <what happens, to what, and why it is asked; the reader's version section in brackets>
Axis: <copy items only: the axis of change and its evidence>
Ask: <the question, or the statement>
- <the default> (Recommended; not in a `value` item)
- <the alternative, with its cost>
```

Each item stands on its own: the user answers it without the reader's version open. Every `question` and `copy` item has a default and two to four options (the dialog's limit). Items are numbered `Item 1`, `Item 2`…; the numbers stay fixed until the items are rebuilt.

### Copy Items

A plan that creates or keeps copies of one rule, figure, operation or block (2 or more) puts the choice to the user:
- **Both options with their cost.** The copies: how many now; how many the planning sources' items add later (`planningSources`, the roadmap), and what a change of the shared logic then costs (places to edit, tests). One definition: where it lives; the seam task it needs (files, size); what stands in the way (a layer guard, a different signature) and the work that removes it.
- **The default follows the axis of change.** One definition when the copies change together for one reason (the same rule, contract or order of steps; copies that differ only by the kind or type they serve, where a new kind adds a copy). The copies when each changes for its own reason and only the shape is shared. The evidence is the spec's and the planning sources' own words; without evidence of independent change, the default is one definition.

## 2. The Reader's Version

Write `<dir>/gates/<a>-reader.md`, in the language the user writes in. It is what the user reads, so it holds the artifact's whole substance, for a person rather than for the next agent:

- **Complete**: every acceptance criterion, decision and the option not taken, exclusion, risk and kept copy. Nothing is left out because it is technical; it is explained instead.
- **Words first**: an item's code (`AC-3`, `DEC-14`) comes only in brackets after the words it stands for. No `file:line`; a code name only where the reader needs it to recognise the thing, after a word saying what it is. Each term the reader may not know is explained once.
- **Why with what**: each decision says what was chosen, what else was possible, and why.
- **Spec sections**: what a user can do after this; every behaviour, grouped by screen or flow; what it does not do; dangerous actions (every behaviour that deletes anything or that the item "Spec, destructive behaviour" describes, decided or not; one line each, with its consequence); the business rules that are added, changed or ended, word for word, with the words of today beside; decisions and choices (the user's earlier answers marked as theirs, a decision `assumed, not asked`, `from code, not confirmed` or `unverified` marked as that); risks.
- **Plan sections**: the shape of the change (the modules and how they connect); what is reused and what is new, and why; the copies it keeps, with their count; every design decision with the option not taken; the order of the work (the Build Order); what stays without a test and why (every `Not tested:` line); each outside fact marked `unverified`, with what goes wrong when it is not so; risks.
- **Nothing more**: it states no behaviour, order or limit that the artifact does not state.
- **Chosen without asking you**: the choices recorded as `assumed, not asked` (before 1.82.0: `recommended, not settled`) and the named options of every round that still hold, one numbered list, each keeping its number: `<n>. <the option>; instead of: <the alternative>`, with what the user would notice then when the effect differs. It ends with one sentence: the user can change any of them by its number, and need not answer. No named option: no such section.
- **No list of questions**: the items are asked in the dialog (section 3). The last line says how many items follow.

Run `python3 scripts/forge/spec_lint.py reader <dir> <a>` (a later round: with `--later-round`) and fix the reader's version and the items until it exits 0 (exit 2: note the message in the HARD GATE summary and go on).

## 3. Asking

Tell the user, in words: the gate result (`_independent-gate.md` → "At the HARD GATE"), the reader's version's path, the number of items and, for a spec, its business rules (`_writing.md` → "Business Rules", **The yes**). Then ask the items **one at a time**: one `AskUserQuestion` call per item, the next only after its answer, the item's `Context` and `Ask` as the question, its options in order with the default first. A statement's options are "Correct" and "Not quite"; the free-text option takes a correction. There is no "all defaults" shortcut.

Change nothing in the artifact and ask nothing new before the round's last answer. An answer that makes a later item of the round pointless drops that item; one that raises a new question leaves it to the next round.

Record each answer verbatim in `history.md`, in the request record's form (`_intent-check.md` → "`history.md` entries"): `### Q-N <Ask> (/frg:specify HARD GATE, <date>)` or `(/frg:plan HARD GATE, <date>)`, then `A: <answer>`. Append entries with the Edit tool after reading the file, never with a shell command (`cat >>`, a heredoc, a script): a shell write asks for permission, and under the conductor it is denied. A confirmation, or an answer that keeps the artifact's choice, adds the id of the line it confirms (`A: Correct — AC-9`): that line is its reflection in the artifact.

## 4. The Answers Are the Approval

With the round's last answer, before any change, keep the version it asked about: `cp <dir>/<a>.md <dir>/gates/<a>.asked.md`.

- **A change request** is a correction to a statement, an answer that is not the artifact's current choice, or a default that changes the design (reuse or extend a definition, one definition instead of copies). After the round's last answer apply them all. Then re-run the gate on the changed parts as `_independent-gate.md` → "At the HARD GATE" says, and ask the next round ("Later Rounds").
- **At the plan's HARD GATE**, an answer that changes what the spec says (a value for a criterion that names the question, or "Leave it out" for one) is no plan change: the plan stays Draft, and `_plan-checks.md` → "Open Decisions", **Answers**, applies (`/frg:specify` revises the spec, then `/frg:plan` runs again). A runner records the answers and returns `blocked` with `blockers: STOP 6 (spec change: <the answers>)`; the conductor starts `/frg:specify` with them.
- **A step that deletes stored data** gets `user approved: Q-N` in its Change cell; the agent that runs it deletes nothing without that note.
- **A plan row the user answered** gets `user: <answer> (<date>)` in its Decision cell, so `--plan` no longer lists it (it honours the marker only once `history.md` holds a `/frg:plan HARD GATE` answer). Only this step writes the marker; an author or a fix never does.
- **When every item is answered or dropped** and no change is pending, set `**Status**: Approved` and add `Approved by user (<date>): <n> answers in history.md` under the header. Never before: an artifact with an unanswered item or an open Critical the user has not accepted is not approved. The message that reports the approval carries the list "Chosen without asking you" whole, copied from the reader's version with its alternatives and its closing sentence; no reply is awaited. An option the user changes by its number, also after the approval, is a change request: record it like an answer, set the status back to Draft and drop the `Approved by user` line. When `tasks/` exists: with every task Pending, set `**Status**: Rejected` in `tasks/README.md`, so `/frg:implement` waits for a new `/frg:breakdown`; with a task started, change nothing, stop and tell the user which ones.

### Later Rounds

A changed part is the sentence or table cell that an answer or a fix changed, never the whole criterion, row or section around it. Bring the reader's version up to date and write the items file anew, with everything the changed parts raise in one round:
- **The kinds of section 1**, without its statements. An answered item or a confirmed statement comes again only when something other than that answer changed the text it was about. An open Critical always comes back, also after "fix it now", until a re-check closes it or the user accepts it.
- **An applied answer** is no item. It comes back as a statement only when it can be read two ways, or contradicts the code or another answer; the context names both sides.
- **A fix that no review has covered** is no item for that reason; the gate result names it.

No item left: write `No items.` into the file and approve.

## 5. Conductor Mode

In a `/frg:conduct` run (`_autonomous-mode.md`), the user is asked by the conductor, not by a runner (point `specify`; point `plan`):
- **The spec-gate or plan-gate runner**, after the Loop, writes the items and the reader's version, runs the check, commits the artifact, the gate reports, the items, the reader's version and its run report, and returns `status: blocked (user gate <specify|plan>)` with both paths. It never sets `**Status**: Approved`. When the gate is off, the authoring runner does the same at its HARD GATE.
- **Chosen without asking**: the runner that approves copies the reader's list of that name, whole, under `Taken without asking:` in the `## HARD GATE notes` of its run report; the conductor copies it whole into one message, at the end of the turn that launches the next runner. An option the user then changes goes to a fresh runner of that gate as an answer; a plan and a breakdown written since are made again (tasks started: as section 4 says, `STOP 6 (tasks started: <numbers>)`).
- **The conductor** asks at once in a task run and parks the spec in a roadmap run (`/frg:conduct` → "Task and Roadmap Runs"). When it asks (at once or on resume), it tells the user the reader's version's path, reads `gates/<a>-items.md`, asks the items as section 3 says, and launches a fresh `spec-gate` or `plan-gate` runner (also when the gate is off) whose Inputs carry `User answers at the HARD GATE:` and each item number with its Ask and answer, verbatim (a dropped one: `dropped`, with the item that made it pointless).
- **That runner** does not run the gate first. It records the answers in `history.md` and applies section 4, re-gating only what the answers change (nothing when the gate is off). It then approves and commits (the copy too), or commits and returns `blocked (user gate <specify|plan>)` again with the next round's items (an answer that changes the spec: as section 4 says).
