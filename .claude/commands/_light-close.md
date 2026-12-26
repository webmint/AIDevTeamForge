---
disable-model-invocation: true
user-invocable: false
---
# Closing a Light Task

Read by `/frg:light` Step 6, once every finding has its outcome. Nothing is left running that you started. The rule "After every change" of Step 5 still holds.

## 1. Close

Read `.claude/commands/frg/finalize.md` PHASE 1 steps 3–4 (the changed files), 1.4, 1.6, 2, 2.5, 3 and 3.5 and run them in this order, with the plan file in the place of the spec, the plan and the tasks. Between 2.5 and 3:
1. **Way** says that the user took another way than the recommended one: that line, with the reason, is the first of `summary.md`'s "Key decisions" (the pull request shows it).
2. Something the next task must know: `_implement-pipeline.md` → "Memory", as a `[WIP] Light:` commit.
3. **Status** `Complete`, **Next** `the report and the pull request`; a change spec that this task built: its `**Status**` `Complete` too. Commit both: the squash takes only what is committed.

## 2. Report

From the plan file, `review.md` and the last checks, not from memory:
- **Works**: each criterion and how it was seen: in the application, by which test, or only by reading the code.
- **Look at first**: what is hardest to undo if it is wrong, where it is, and how it was checked.
- **Findings**: every finding of the final review and what became of it.
- **Different from the plan**: every departure and why.
- **Size**, one line: the scout's count beside the product files changed in the end (`python3 scripts/forge/light-step.py check specs/<directory>`).
- **Not checked**: each criterion, case, script and "Not tested" line, with the reason; a check of the plan that did not happen; what changed after the last review; what has to be checked at delivery.
- **Try by hand**: the steps, and what should be seen.
- **Open**: values still to be given, defects in older code, suggestions.

## 3. Hand Over

1. `DELIVERY_MODE` `autonomous`: the independent review, by the same keys and at the same point as on the full path: `.claude/commands/_review-after-pr.md`, with its "On the Light Path".
2. `MERGE_MODE` `pr`, a remote and a signed-in `gh`: ask whether to push the branch and open the pull request, whatever `PR_APPROVAL` says; on yes as `.claude/commands/_autonomous-mode.md` → "Pull Requests" says for the **pr-open** runner, done by you. Otherwise name the branch to merge. Wrapper mode: `_source-repo.md` → "Push".
