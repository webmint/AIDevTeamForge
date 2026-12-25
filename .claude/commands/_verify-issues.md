---
disable-model-invocation: true
user-invocable: false
---
# /frg:verify: The Issue Report and the Bug Files

Read by `/frg:verify` at Phase 9, when the verdict is NEEDS WORK.

## 1. Present Issues

Show the user each Critical and Warning issue of the report, numbered, with its suggested action:

```
## Issues Found

### Code Issues
1. [Critical] [file path] — [issue description]
   → [suggested action]
2. [Warning] [file path] — [issue description]
   → [suggested action]

### Info (no action needed)
- [observation]
```

7 or more Critical and Warning issues: add "This many may mean the spec or the plan was wrong: check that before you fix them."

## 2. Offer Batch Bug Filing

Then offer to create bug files:

```
Create bug files for all [N] issues? Each file will contain the AC reference,
expected/actual behavior, and affected files — enough context for a fresh
`/frg:fix` session, which fixes them together.
  1. Yes — create bug files for all issues
  2. Select — create bug files for specific issues (provide numbers)
  3. No — I'll handle these manually
```

Wait for user response.

**Autonomous mode** (`_autonomous-mode.md`, point `bugs`): "Yes" for every Critical issue; this run never fixes product code. Warnings are not filed: they go under `## For the register` in the run report.

## 3. Create Bug Files (if requested)

**Determine next bug number**: Scan `bugs/` for existing `.md` files in this tree and in every other worktree (`git worktree list`), find the highest NNN prefix across all of them, and assign numbers sequentially from there. Do this ONCE before creating any files.

For each issue being filed, create a bug file in `bugs/` following the format in `.claude/storage-rules.md`:
1. Write `bugs/NNN-short-description.md`
2. Populate all fields:
   - **Status**: Open
   - **Source**: verify
   - **Severity**: from the verification report
   - **Feature**: path to the feature's spec.md
   - **AC**: the acceptance criterion that failed (e.g., AC-2), or N/A
   - **Expected Behavior**: what the AC says should happen (from the spec); for an intent issue, the request's words the surface rests on
   - **Actual Behavior**: what verification observed (from the report evidence)
   - **File(s)**: affected files with area/function references (not line numbers)
   - **Evidence**: verification method and specific output; for a finding of `review.md`, its id (`REV-N`); for an Include or "fix now" answer, its `Q-N`
   - **Related Issues**: list of other bug files created in this batch

Present the created files:

```
Bug files created:
- bugs/NNN-xxx.md — [short title]
- bugs/NNN-yyy.md — [short title]
- bugs/NNN-zzz.md — [short title]

To fix them all in one run: `/frg:fix bugs/NNN-xxx.md bugs/NNN-yyy.md bugs/NNN-zzz.md`.
After fixes, run `/frg:verify` to confirm.
```

## 4. Task Files

After the user's answer (and the bug files), add each issue not filed as a bug to the task file whose code it concerns, as a note under its Completion Notes; the task's `Status` stays Complete. Commit the bug files and the notes by path (`[WIP] Verification: [feature-name] — issues`).
