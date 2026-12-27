---
disable-model-invocation: true
user-invocable: false
---
# /frg:fix for Different Behaviour: the Steps That Replace the Bug Steps

Read by `/frg:fix` when a finding or a bug file asks for behaviour that the spec or the code does not intend today (`frg/fix.md` 1.0, `_fix-findings.md`), and by `_recovery.md` when such a run is resumed. Each section below replaces the `fix.md` step its heading names; the one-line cases are the **Change:** lines in `fix.md`; every other step runs as written.

## What Changes (replaces fix.md "Choose Diagnosis Strategy" and "Class Sweep")

- **Now and After**: state Now (the current behaviour, with the code path quoted), After, and the files. **The user's answer is the approved After**: for a finding or bug file from an Include or "fix now" answer (a bug file's Evidence names the `Q-N`), After is that answer, read in the request record (`_intent-check.md`; without a feature: in the bug file). List the defensible readings of the request (as `_intent-check.md` uses the term) that lead to different code and that no recorded answer of the user settles, and ask each one, one at a time, with a recommended option. Autonomous mode, a single bug file (several findings: `_fix-findings.md`): with a reading left open, change nothing and return `done` with `blockers: ask <bug file>: <Now, After and the readings>`. A behaviour that deletes, overwrites, unticks or clears what the user entered or saved, or moves money or stock, is asked as such, with the option that loses none of the user's data as the default. When the answers open a decision beyond the finding, stop and recommend `/frg:light "<the request>"`.
- **Copies** (replaces prompt rule 1's consolidation sentence): when the logic being changed is copied elsewhere (`python3 scripts/forge/ratchet.py copies --files <the file> --min-copies 2`; a search when `ratchets` has no `groupsCommand`), ask which copies change as a reading, recommended "every copy that implements the same rule". When every copy changes, the two forms of `fix.md` rule 1's consolidation sentence apply, the Gate's **Answers** standing for the diagnosis's **Copies** line.
- No class sweep: it searches for a defect class.

## Business Rules First

After the readings and before the Gate, each in its own message: write the entries by `_writing.md` → "Business Rules" with the words you propose, and check them; no file holds them yet, so they go in on stdin: `python3 scripts/forge/project-docs.py rules - <<'EOF'`, the entries, `EOF`. Repair what it calls wrong. Then ask about those that it calls `a question of its own`, in a message without the Gate and without any other question; the Gate follows the answer. An answer that already has these words is not asked again.

**The rule stands only in "Business Rules" of the unfinished feature's `spec.md` or `light-plan.md`**: no document has it yet, so the fix changes that entry instead of adding one beside it. An `add` keeps its kind and gets the new words, or goes when the rule ends; a `change` or `drop` keeps its `today:`. Check the entry in this form, and ask with the words approved in the feature and the new ones, whatever the script calls it.

## Gate (replaces "Present Diagnosis")

```
## Change

**Now**: [current behaviour, code path]
**After**: [the behaviour after the change]
**File(s)**: [paths]
**Approach**: [what changes, and how; a value the user has not given: as `_writing.md` → "A Value Not Given Yet" says]
**Test**: [the tests asserting Now that change, and After's test, or "none" with the reason (that it cannot be tested: only as `_test-rules.md` → "Cannot be tested" says)]
**Agent**: [selected agent]
**Risk**: [what could go wrong]
**Business rules**: [the entries, as "Business Rules First" settled them, or "none"; the user's confirmation is the yes to them]
**Answers**: [each reading with the user's answer]
```

HARD GATE: the user's confirmation is the approval. Autonomous mode, After from the user's answer with no reading left open: self-confirm (point `fix`) and record it in the report. **Business rules** are never self-confirmed: an entry holds only when a recorded answer of the user has its exact words; otherwise change nothing and return the finding as `ask`, with the words of today and the new ones.

## WIP Marker (replaces the `## Fix` block of "WIP Marker Block")

```markdown
## Fix
Change: [After, one line]
Bug file: [bugs/NNN-*.md | none]
Type: change
Now: [one line]
Answers: [each reading and answer]
Approach: …
Test: …
Agent: …
### Business Rules
[the entries in the words the user confirmed, or none; several findings: one such section for all, last under `## Fix`]
```

Where `fix.md` PHASE 7.5 is skipped (it says when: the feature is not finished), put these entries into "Business Rules" of the feature's `spec.md` or `light-plan.md` as well, right after the marker is written and before an agent starts: one that changes an entry there replaces it, any other is added. The marker is deleted, and the close of the feature writes only what stands there.

## Agent Prompt (replaces "Launch Fix Agent"'s opening line, Diagnosis, Approved Fix Approach, the first sentence of rule 1 and the Do NOT line "Add features not related to the bug")

Open with "You are making an approved change." Give `## Now`, `## After` and `## Approved Approach`. Rule 1's first sentence: "Make the smallest change that delivers After: no behaviour beyond After, no refactoring of surrounding code, no "while I'm here" improvements." The Do NOT line: "Add behaviour beyond After". The consolidation sentence of rule 1 is replaced by "Copies" above. `## Test` carries the Gate's **Test** line; a test's title names the After behaviour.

## Commit and Close (replaces "Final Commit", "Source Repo Squash", "Update Bug File")

Squash as 8.1 says, with `feat([area]): [After]` (a changed default or text is `feat` too); the source repo squash (`_source-repo.md` → "Squash") takes its description from After. A bug file used as input gets Status Fixed, the date, Now, After, the files and the commit, and is committed alone as fix.md 8.1.5 step 4 says.
