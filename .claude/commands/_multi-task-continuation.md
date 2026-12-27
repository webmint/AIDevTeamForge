---
disable-model-invocation: true
user-invocable: false
---
# Multi-Task Continuation

This file is read by `/frg:implement` for a batch (Phase 1.1: every argument form but a single task). Read this after Phase 5.2 (context maintenance) completes for the current task.

Context from the caller: the remaining task queue, the current feature directory.

## Queue Processing

**The run's argument** (for a resume): a wave, a range or `all` as given (each skips tasks already Complete); a list: its remaining task ids.

After Phase 5.2 completes for the current task:

1. Remove the completed task from the queue
2. A `CONTEXT GUARD` **stop** message appeared: go to step 3c, whatever is left. If the queue is empty → run the **Batch Gate** below, then report the Multi-Task Final Report.
3. If the queue has remaining tasks:
   a. **Wave boundary**: if the task just completed is the last task of its wave and more tasks remain in the queue, run the **Batch Gate** now (before the next wave starts).
   b. **Review checkpoint gate**: Read the next task's header. If `Review checkpoint: Yes`:
      ```
      ⏸️ REVIEW CHECKPOINT before Task [N]: [title]

      Preceding tasks completed:
      - Task [X]: [1-line summary] — Contract: Expects [A/B] | Produces [C/D]
      - Task [Y]: [1-line summary] — Contract: Expects [A/B] | Produces [C/D]

      Options:
      1. **Continue** — contracts pass, proceed to Task [N]
      2. **Review** — show git diff from preceding tasks before continuing
      3. **Pause** — stop execution here, resume later with /frg:implement [the run's argument]
      ```
      **Autonomous mode** (`_autonomous-mode.md`, point `checkpoint`): "Continue".
      Wait for user response:
      - **Continue**: proceed to step c.
      - **Review**: show `git diff` for the preceding tasks' commits. After user reviews, ask again: Continue or Pause.
      - **Pause**: run the **Batch Gate** over the tasks completed so far, stop execution. Report completed tasks so far.
   c. **Context health**: The context guard hook (`.claude/hooks/forge/context-guard.py`) adds a `CONTEXT GUARD` message to a tool result when the main-session context passes its thresholds (wind down at 187k tokens, stop at 212k, unless the project sets its own).
      **Autonomous mode** (`_autonomous-mode.md`, point `context`): a runner skips this step and never pauses: the guard watches the main session only, and Claude Code compacts a subagent by itself (then `.claude/rules/forge.md` → "After a Compaction").
      - If a `CONTEXT GUARD` **stop** message appeared since the current task started: do not run the Batch Gate; record `Batch gate pending:` as "Batch Gate" says, then **pause execution** and present the compaction command below.
      - If a `CONTEXT GUARD` **wind-down** message appeared, **or** — when the guard is not installed — the "Tasks completed this session" count in session-state.md is 6 or more: run the **Batch Gate** over the tasks completed so far, then **pause execution** and present the compaction command:
        ```
        🔴 CONTEXT HEALTH PAUSE — [the guard's message in a few words, or: N tasks completed this session].
        Strongly recommended: Run /compact before continuing.

        [the compaction command of `_context-maintenance.md` → "Compaction Command"]

        Then resume with: /frg:implement [the run's argument]
        ```
        Stop execution here. Do NOT continue to the next task without user-initiated compaction.
      - Otherwise: continue without compaction.
   d. **Loop back** to Phase 1 for the next task in the queue. The task queue carries over — do not re-parse `$ARGUMENTS`.

## Batch Gate

**When it runs**:
- after the last task of each wave in the queue (the "Waves" table in `tasks/README.md`), so a queue that spans several waves (`all`, a long range) is still checked at every wave boundary; without a Waves table, after the last task of the queue;
- when execution stops early (a contract violation, wind-down, a Pause at a review checkpoint), over the tasks completed so far; not when the stopped task left a `.claude/wip.md` (a failed check, a Critical, a stopped agent): its unfinished code would fail the gate for them. Record `Batch gate pending:` as below instead (a runner need not: the resumed wave's gate builds and tests everything);
- **not** after a context-guard STOP: stop at the nearest safe point, as the message says (a task cut short resumes from its `wip.md`), with `Batch gate pending: [the tasks completed since the last passing gate]` in `.claude/session-state.md`. The next batch gate (or the build of the next single-task run) covers those tasks too; remove the line once a gate has passed.

**Covers**: every task completed since the last passing batch gate, including tasks listed in a `Batch gate pending:` line of session-state.md. A gate that covers no task (one just passed at the wave boundary) is skipped.

**Steps** (`_implement-pipeline.md` → "Verify", "Not twice in a row" holds here too):

1. Run the Build Command from CLAUDE.md through `scripts/forge/gate.sh batch-build -- <command>` (skip if none is configured), with the cache-bypass flag when a build cache is in use (`_implement-pipeline.md` → "Verify", "Build caches").
2. Run the project's full test suite through `scripts/forge/gate.sh batch-test -- <command>` (the test command from CLAUDE.md's Development Commands, or the test script detected from package.json / the build file). Skip if the project has no test runner.
3. If either fails, enter the self-repair loop of `_implement-pipeline.md` → "Verify" (max 3 attempts), each repair committed with its "WIP Commit" (`<LABEL>` `Batch gate`, step `repair attempt [M]/3`). In the batch gate: the agent of the last task, the batch's files as scope, the failing output; each attempt re-runs the build and the full suite; after 3 failures, step 4 below. Repaired: these changes came after the tasks' reviews, so run `_implement-pipeline.md` → "Code Review" on the files the repairs changed, inputs 1–5 only (`<checkpoint>`: the commit before the first repair, in wrapper mode the Source Root's; `<ASKED>`: the failing output; `<OPEN>`: the Final Report; `<RECORD>` no; checklist items about a task file do not apply). Still BLOCK after its second review: step 4.
4. Failed, STOP. Set **Status** back to `In Progress` in the task files of the tasks this gate covers (and in `tasks/README.md`), add `Batch gate failed: [summary]` to their Completion Notes, commit that ("WIP Commit", step `batch gate failed`), and report the failure in the Final Report. Tasks must not stay `Complete` on code that does not build or pass its tests. Running them again runs this gate, not the tasks (`/frg:implement` 1.1.1). **Autonomous mode**: return `blocked` with `blockers: STOP 6 (batch gate: <summary>)`.

## Multi-Task Final Report

When all queued tasks are complete (or execution stops early):

```
## Batch Execution Complete

**Tasks completed**: [list with status]
**Tasks skipped/blocked**: [list with reason, if any]
**Total verification**: [all passed / N repair cycles needed]
**Batch gate**: [build + full tests passed / repaired in N attempts / FAILED: summary]

**Feature progress**: [X of Y tasks complete]
**Next pending**: Task [N] — [title] (ready / blocked by [M])

**Next steps**: [every task of the feature Complete: `/frg:review` → `/frg:verify` → `/frg:finalize`; otherwise `/frg:implement` with the next wave or task]
```
