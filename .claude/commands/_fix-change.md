---
disable-model-invocation: true
user-invocable: false
---
# /frg:fix for a Change: the Steps That Replace the Bug Steps

Read by `/frg:fix` when its input is a change (`frg/fix.md` 1.0), and by `_recovery.md` when a change is resumed. A change asks for different behaviour; a bug restores intended behaviour. Each section below replaces the `fix.md` step its heading names; the one-line cases are the **Change:** lines in `fix.md`; every other step runs as written. Two kinds:
- **Change spec**: the argument is a spec directory whose `spec.md` says `**Type**: change` (written by `/frg:specify`, approved by the user). Its Current State is Now, its acceptance criteria are After.
- **Direct change**: the user asks for different behaviour in words, or gives a bug file that asks for it.

## What Changes (replaces fix.md "Choose Diagnosis Strategy" and "Class Sweep")

- **Change spec**: its `**Status**` must be `Approved`. `In Progress`: it is built already; say so and ask whether to build it again (autonomous: change nothing, return `done`); for a defect in it, describe the bug. Anything else: stop: "⛔ The change spec is not approved. Finish `/frg:specify` first." Now, After (the criteria), the files (Affected Areas) and the user's answers (`history.md`) come from the spec; an answer that approves deleting stored data goes into the agent's prompt as `user approved: Q-N — <the answer>`. Read the code they name. A reading of the request that the spec does not settle and that leads to different code is a spec gap: stop, name it, and recommend `/frg:specify specs/<KEY|NNN>-*` to revise the spec (autonomous: STOP 1, return `blocked (spec gap: <the reading>)`).
- **Direct change**: state Now (the current behaviour, with the code path quoted), After, and the files. **The user's answer is the approved After**: for a finding or bug file from an Include or "fix now" answer (a bug file's Evidence names the `Q-N`), After is that answer, read in the request record (`_intent-check.md`; without a feature: in the bug file). List the defensible readings of the request (as `_intent-check.md` uses the term) that lead to different code and that no recorded answer of the user settles, and ask each one, one at a time, with a recommended option. Autonomous mode, a single bug file (several findings: `_fix-findings.md`): with a reading left open, change nothing and return `done` with `blockers: ask <bug file>: <Now, After and the readings>`. A behaviour that deletes, overwrites, unticks or clears what the user entered or saved, or moves money or stock, is asked as such, with the option that loses none of the user's data as the default. When the answers open a product decision beyond the request, stop and recommend `/frg:research`, then `/frg:specify`.
- **Copies** (replaces prompt rule 1's consolidation sentence): when the logic being changed is copied elsewhere (`python3 scripts/forge/ratchet.py copies --files <the file> --min-copies 2`; a search when `ratchets` has no `groupsCommand`), the spec decides which copies change; for a direct change, ask it as a reading, recommended "every copy that implements the same rule". When every copy changes, the two forms of `fix.md` rule 1's consolidation sentence apply, the spec's decision or the Gate's **Answers** standing for the diagnosis's **Copies** line.
- No class sweep: it searches for a defect class.

## Gate (replaces "Present Diagnosis")

```
## Change

**Now**: [current behaviour, code path]
**After**: [the behaviour after the change, or the spec's criteria by id]
**File(s)**: [paths]
**Approach**: [what changes, 1-3 sentences; a value the user has not given: as `_writing.md` → "A Value Not Given Yet" says]
**Test**: [the tests asserting Now that change, and After's test, or "none" with the reason (that it cannot be tested: only as `_test-rules.md` → "Cannot be tested" says)]
**Agent**: [selected agent]
**Risk**: [what could go wrong]
**Answers**: [each reading with the user's answer, or "the spec"]
```

When **File(s)** (tests aside) lists more than 5 files, run `fix.md` 1.3's scope check first.

- **Direct change**: HARD GATE: the user's confirmation is the approval. Autonomous mode, After from the user's answer with no reading left open: self-confirm (point `fix`) and record it in the report.
- **Change spec**: the spec is approved; the gate confirms File(s), Approach, Agent and Risk. Autonomous point `fix`: self-confirm and record it in the report.

## WIP Marker (replaces the `## Fix` block of "WIP Marker Block")

```markdown
## Fix
Change: [After, one line]
Bug file: [bugs/NNN-*.md | none]
Type: change
Spec: [specs/<KEY|NNN>-* | none]
Now: [one line]
Answers: [each reading and answer, or "the spec"]
Approach: …
Test: …
Agent: …
```

## Agent Prompt (replaces "Launch Fix Agent"'s opening line, Diagnosis, Approved Fix Approach, the first sentence of rule 1 and the Do NOT line "Add features not related to the bug")

Open with "You are making an approved change." Give `## Now`, `## After` (the criteria verbatim for a change spec) and `## Approved Approach`. Rule 1's first sentence: "Make the smallest change that delivers After: no behaviour beyond After, no refactoring of surrounding code, no "while I'm here" improvements." The Do NOT line: "Add behaviour beyond After". The consolidation sentence of rule 1 is replaced by "Copies" above. `## Test` carries the Gate's **Test** line; a test's title starts with the criterion it proves and the spec's tag, `AC-3 [spec-007]: …` (change spec), or names the After behaviour (direct change).

## Commit and Close (replaces "Final Commit", "Source Repo Squash", "Update Bug File")

- **Change spec**: no squash: the WIP commits stay for `/frg:finalize` Phase 3, as `/frg:implement` leaves them. Set the spec's **Status** to `In Progress`, run `_implement-pipeline.md` → "WIP Commit" (`complete`, with the label `Fix: <feature>`), and delete the WIP marker (8.2).
- **Direct change**: squash as 8.1 says, with `feat([area]): [After]` (a changed default or text is `feat` too); the source repo squash (`_source-repo.md` → "Squash") takes its description from After. A bug file used as input gets Status Fixed, the date, Now, After, the files and the commit, and is committed alone as fix.md 8.1.5 step 4 says.
