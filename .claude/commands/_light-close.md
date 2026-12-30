---
disable-model-invocation: true
user-invocable: false
---
# Closing a Light Task

Read by `/frg:light` Step 6, once every finding has its outcome. Nothing is left running that you started. The rule "After every change" of Step 5 still holds.

## 1. Close

In this order. Each step that changes a file ends with a `[WIP] Light:` commit. `<base>` is the one step 1 prints; wrapper mode: it prints one for each repository, the source's goes with `git -C "$SOURCE_ROOT"` and `ratchet.py`, the workspace's with its own `git` and `project-docs.py`.

1. `python3 scripts/forge/wip-commits.py status --feature specs/<directory>`. It says `squash`: go on. Each line `before the squash:` is something that step 9 refuses: do it now; only where that line allows it, its words go under step 3's "Checks not run" instead. Anything else: `.claude/commands/frg/finalize.md` PHASE 1 step 3 says what it means.
2. `python3 scripts/forge/light-step.py check specs/<directory>`: keep its lines for `summary.md` and the report. The squash takes the approved plan out of the history, so afterwards it shows no additions.
3. `specs/<directory>/summary.md`, by `_writing.md` → "Reports", for the reader of the pull request. `## Feature Summary: <directory> — <title>`, then these headings, one left out only when it would be empty:
   - `### What was built`: what the user gets.
   - `### Changes`: a line per step of the plan. `### Files changed`: by area, with the total of `git diff --stat <base>` (wrapper mode: of the source too).
   - `### Key decisions`: first the user's reason when **Way** says that the user took another way than the recommended one; then what a reader must know of Answers and Choices.
   - `### Deviations from plan`: each departure and each file added since the approval, with the reason.
   - `### Acceptance criteria`: `- [x] AC-n: <short>`; one that is not met or not checked: `[ ]` and why.
   - `### Values still to be given`: the value, the setting that reads it, what does not work without it.
   - `### Known and left`: each finding that is still open, whatever its severity, and what it means for the user.
   - `### Structural follow-ups`: from `review.md`.
   - `### Checks not run`: each one in words, with the reason; a second review that did not take place too.
4. Something the next task must know: `_implement-pipeline.md` → "Memory".
5. `.claude/quality-profile.json` sets `ratchets`: `python3 scripts/forge/ratchet.py check --added-since <base>`. `LOWER`: run the command it prints. Above its baseline: `frg/finalize.md` PHASE 1.6.
6. The documents: `python3 scripts/forge/project-docs.py index --for <the changed files>`. Launch `tech-writer` (not installed: `general-purpose`, `model: sonnet`) with the plan file, the changed files, that output and: "Read `.claude/commands/_project-docs.md` whole first. The change was agreed in the plan's Answers, Assumptions and Acceptance criteria; the words under Business Rules go into the documents unchanged, marked. Bring these documents in line with the change, as its section "An Update After a Change" says, and create one for an area that has none, as "A New Document" says. In source files correct only a doc comment that the change made wrong. Answer for each agreed rule as "The Report" says." With its rule lines do what that section says under "What the session does" (`rules specs/<directory> --base <base>`). Then `python3 scripts/forge/project-docs.py check <the documents it changed>`; what that prints, except `free form`, goes back to it once. It failed: a line under "Checks not run".
7. `grep -rl "default, update after scaffolding" CLAUDE.md .claude/project-config.json .claude/agents` finds something: `frg/finalize.md` PHASE 2.5.
8. **Status** `Complete`, **Next** `the report and the pull request`; a change spec that this task built: its `**Status**` `Complete` too. Commit both: the squash takes only what is committed.
9. The squash, never by hand: `python3 scripts/forge/wip-commits.py squash workspace --feature specs/<directory> -m "feat(<name>): <what it does>"`, the message by the Commit Convention of `CLAUDE.md`. `pushed`: the commits stay as they are; tell the user. `cannot be closed yet`: do what the lines under it say, then again. Other `problem:` lines, alone or beside these, are the user's to decide: show them and stop. Exit 2: the same. Wrapper mode: then read `.claude/commands/_source-repo.md` → "Squash" and do it.
10. `.claude/session-state.md` exists: `frg/finalize.md` PHASE 3.5.

## 2. Report

From the plan file, `review.md` and the last checks, not from memory:
- **Works**: each criterion and how it was seen: in the application, by which test, or only by reading the code.
- **Look at first**: what is hardest to undo if it is wrong, where it is, and how it was checked.
- **Findings**: every finding of the final review and what became of it; one that two checks pull apart, with both.
- **Different from the plan**: every departure and why; every file added since the approval, by the script's lines.
- **Size**, one line: the files the scout named beside the product files changed in the end (the script's first line).
- **Not checked**: every line of "Checks not run"; each criterion, case, script and "Not tested" line, with the reason; a check of the plan that did not happen; what changed after the last review; what has to be checked at delivery.
- **Try by hand**: the steps, and what should be seen.
- **Rules in no document**: as the documents' step left them; none: leave it out.
- **Open**: values still to be given, defects in older code, suggestions.

## 3. Hand Over

1. `DELIVERY_MODE` `autonomous`: the independent review, by the same keys and at the same point as on the full path, normally before the question of step 2: `.claude/commands/_review-after-pr.md`, with its "On the Light Path".
2. `MERGE_MODE` `pr`, a remote and a signed-in `gh`: ask whether to push the branch and open the pull request, whatever `PR_APPROVAL` says; on yes as `.claude/commands/_autonomous-mode.md` → "Pull Requests" says for the **pr-open** runner, done by you. Otherwise name the branch to merge. Wrapper mode: read `.claude/commands/_source-repo.md` → "Push" and do it.
