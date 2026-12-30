# /frg:implement — Execute Tasks from Breakdown

Picks up one or more tasks from the breakdown, selects the assigned agent for each, and executes them with the full enforced workflow, with automatic self-repair when verification catches errors. Feature docs in `docs/` are written by the tech-writer at `/frg:finalize`.

## Usage
```
/frg:implement                        # next pending task in active feature
/frg:implement 3                      # specific task in active feature
/frg:implement 001/3                  # explicit feature/task (e.g. 001/3 or user-auth/3)
/frg:implement 1,3,5                  # specific tasks, executed sequentially
/frg:implement 1-5                    # range of tasks, executed sequentially
/frg:implement W2                     # a wave from tasks/README.md "Waves"
/frg:implement all                    # all pending tasks in active feature
```

## Arguments
- `$ARGUMENTS` — What to execute. Supports these formats:
  - **Empty**: Execute the next pending task from the active feature.
  - **Single number** (e.g. `3`): Execute that task in the active feature.
  - **Feature/task** (e.g. `001/3` or `user-auth/3`): Execute a specific task in a specific feature.
  - **Comma-separated** (e.g. `1,3,5`): Execute these tasks sequentially in the active feature. Each task gets the full Phase 0–5 treatment.
  - **Range** (e.g. `1-5`): Execute tasks 1 through 5 sequentially.
  - **Wave** (e.g. `W2`): Execute the tasks of that wave, as listed in the feature's `tasks/README.md` "Waves" table.
  - **`all`**: Execute all pending tasks in the active feature, in number order (the breakdown numbers a task after its dependencies).

## Prerequisites

1. Task files must exist in `specs/<KEY|NNN>-feature/tasks/`
2. Each task's dependencies are Complete or come earlier in the same queue (checked in 1.1.1)
3. The breakdown is approved (checked in 1.1)

## Shared Steps

Read `.claude/commands/_implement-pipeline.md` now: its "Rules for the Whole Run" hold from here on, and each phase below names the section it runs. Values for it: `<LABEL>` `Task [N]: [title]`; `<GATE>` the task number; `<CHECKPOINT>` `Pre-task [N]: [title]`; `<SCOPE>` the task's "Files"; `<ASKED>` the task file's path, its description and Change Details, the spec criteria it addresses and its decisions (verbatim, as the implementer prompt's `## Acceptance Criteria` and `## Decisions`), and for a task with UI the design source the spec names, if any; `<AGENT>` the task's agent; `<OPEN>` the task's Completion Notes and the task report (4.3); `<RERUN>` `/frg:implement [Feature]/[N]` (the directory name); `<RECORD>` yes.

WIP commits accumulate for `/frg:finalize`; never run `git reset --soft` during `/frg:implement`.

Wrapper mode: read `.claude/commands/_source-repo.md` now as well; its source `[WIP]` commits are squashed by `/frg:finalize` too. After a compaction, read again before the next step: `_implement-pipeline.md`, `_code-review.md`, `_source-repo.md` (wrapper mode).

## PHASE 0: Recovery Check

First, check if a previous task execution was interrupted.

Read `.claude/wip.md`. If it does NOT exist, skip to PHASE 1.

If it exists, read `.claude/commands/_recovery.md` and follow its instructions with `CALLING_COMMAND = implement`.

## PHASE 1: Load Task Context

### 1.1: Resolve Feature Directory and Build Task Queue

First, resolve the **active feature** (used by all formats except `feature/task`):
- A runner: the `Feature:` of its prompt.
- Otherwise, on a branch `spec/<directory>` (the workspace's current branch, `git branch --show-current`, never `-C "$SOURCE_ROOT"`; `/frg:research` names the spec branch after its directory) whose directory exists in `specs/`: that directory; with no `tasks/` in it, STOP: "No tasks yet for `<directory>`: run `/frg:breakdown` first."
- Otherwise the one directory in `specs/` with a task not marked Complete. With several, STOP: "Several features have pending tasks: [directories]. Check out (or create: `git checkout -b spec/<directory>`) the feature's `spec/` branch to run a wave or `all`, or name one task (`/frg:implement <directory>/<task>`)."
- With none, inform the user there are no pending tasks

Then, build the **task queue** based on `$ARGUMENTS`:

**If `$ARGUMENTS` contains a `/`** (e.g. `001/3`, `user-auth/3`):
- Use the part before `/` to match a feature directory in `specs/` (by number prefix or name)
- Task queue = `[part after /]` (single task)

**If `$ARGUMENTS` is `all`**:
- Task queue = all pending tasks in the active feature, sorted by number (dependencies: 1.1.1)

**If `$ARGUMENTS` contains `,`** (e.g. `1,3,5`):
- Parse as comma-separated list of task numbers
- Task queue = those tasks in the given order

**If `$ARGUMENTS` matches the pattern `number-number`** (e.g. `1-5`, `01-10` — both parts must be numeric):
- Parse as range: start number to end number (inclusive)
- Task queue = expanded range in order
- Skip any tasks in the range that are already Complete

**If `$ARGUMENTS` matches `W<number>`** (e.g. `W2`):
- Read the "Waves" table in the active feature's `tasks/README.md` and take that wave's task range
- Task queue = that range in order, skipping tasks already Complete
- If the README has no "Waves" table or no such wave, STOP with: "No wave `W[n]` in tasks/README.md. Use a range instead (e.g. `1-3`)."

**If `$ARGUMENTS` is a single number** (e.g. `3`):
- Task queue = `[that number]` (single task)

**If `$ARGUMENTS` is empty**:
- Task queue = `[next pending task]` (lowest number with all dependencies satisfied)

**If `$ARGUMENTS` matches none of the above patterns**:
- STOP with: "Unrecognized argument format: `[input]`. Expected: a task number (e.g. `3`), range (`1-5`), wave (`W2`), comma list (`1,3,5`), `all`, or feature/task (`001/3`)."

Every form but a single task (a number, `feature/task`, empty) makes a **batch**, even when it resolves to one task: the batch gate runs at its end (5.3).

Then, for the feature the queue belongs to: no `tasks/README.md`: STOP: "The breakdown of `<directory>` is incomplete: run `/frg:breakdown specs/<directory>` again." Otherwise it says `**Status**: Approved`, or has no `**Status**:` header line (a breakdown from before 1.70.8). `Rejected`: STOP: "The breakdown of `<directory>` was rejected: run `/frg:breakdown specs/<directory>` again." `Draft`: ask "The breakdown at `specs/<directory>/tasks/` is not approved ([the gate result in words from `gates/breakdown-gate.md`, as `_independent-gate.md` → "At the HARD GATE" says; or "the breakdown-gate did not run"]). Approve it now?"; yes → set `**Status**: Approved`, add `Approved by user (<date>, at /frg:implement)` under its header, and commit it alone (`git add specs/<directory>/tasks/README.md`, message `[WIP] Docs: <directory> — breakdown approved`); no → stop. Autonomous mode (a conductor breakdown self-approves, so a Draft one did not finish): return `blocked` with `blockers: STOP 6 (breakdown not approved: run /frg:breakdown again)`.

### 1.1.1: Validate Task Queue

Validate every task number in the queue before proceeding:

1. For each task number in the queue, check that a matching task file exists in `specs/<KEY|NNN>-feature/tasks/` (glob `NNN-*.md`, NNN being the task number, zero-padded).
2. If any task number has no matching file, STOP with: "Task [N] does not exist in `specs/[feature]/tasks/`. Available tasks: [list available task numbers and titles]."
3. A task already Complete: a single task stops with "Task [N] is already Complete."; a list drops it and names it under "Tasks skipped/blocked" in the Multi-Task Final Report (a range, a wave and `all` skip it already). "Pending" means not Complete. A task `In Progress` with `Batch gate failed` in its Completion Notes is built: do not execute it again; run the "Batch Gate" of `.claude/commands/_multi-task-continuation.md` over all such tasks first (wrapper mode: after `_source-repo.md` → "Clean Start"). It passes: set them `Complete`, take the line out of their notes, commit ("WIP Commit", `batch gate passed`), drop them from the queue and go on. It fails: stop as its step 4 says and run no other task.
4. Every task in a queued task's "Depends on" is Complete or comes earlier in the queue; otherwise STOP with: "Task [N] is blocked by Task [M], which is not Complete and not earlier in the queue. Run it first or add it to the queue." Autonomous mode: return `blocked` with `blockers: STOP 6 (Task [N] blocked by Task [M])`.
5. Every queued task's "Agent" has a file in `.claude/agents/`; otherwise STOP with: "Task [N] names agent `[name]`, which is not in `.claude/agents/`. Correct the task's Agent field, then run `/frg:implement` with the same arguments again." Autonomous mode: return `blocked` with `blockers: STOP 4 (agent [name] missing)`.
6. If the task queue is empty after filtering (e.g., all tasks in a range are already Complete), inform the user: "No pending tasks match the requested range/selection."
7. In a batch, at the start of the run only (not on the continuation's step d loop back: its step b has shown it): when the queue's first task says `Review checkpoint: Yes` and a task in its "Depends on" is Complete, show the review checkpoint of `.claude/commands/_multi-task-continuation.md` → step b (read it now; the preceding tasks are those in its "Depends on") before Phase 2. Autonomous mode (point `checkpoint`): "Continue".

In a batch the current task is always the first item; after it completes (Phase 4), Phase 5.3 (Multi-Task Continuation) processes the rest.

### 1.2: Load Context

1. Read the Source Root from `CLAUDE.md`: if it is not `.`, this is a wrapper project, with all source code under it.
2. Read `.claude/session-state.md` if it exists.
   - If it does NOT exist, this is a fresh session — proceed normally.
   - If it exists, compare the "Current Feature" field with the feature you're about to execute.
     - **Feature matches** → use the session state as-is.
     - **Feature does NOT match** → reset session-state.md to the empty placeholder: for a new feature, the earlier tracking is stale (a `Batch gate pending:` line: tell the user first which tasks were never built and tested together).
   - **A batch**: write its line `- Run: /frg:implement [the argument as given]` there now (no file: create it), so that it survives a compaction.
   - **Autonomous mode**: a runner skips the reset and the line (`_autonomous-mode.md` → "Session state"); reading the file stays.
3. Read the task index at `specs/<KEY|NNN>-feature/tasks/README.md`
4. Read the specific task file (e.g., `specs/<KEY|NNN>-feature/tasks/001-title.md`)
5. Read the feature's `spec.md` and `plan.md`
6. Read `constitution.md`
7. Read `.claude/memory/MEMORY.md`
8. Read the files in the task's "Files" section: whole up to about 500 lines in all; beyond that, only the functions or blocks the Change Details name.
9. **Read referenced documentation**: the files the task's `Context docs` field lists, if any; of a file listed with sections, only those. Do not search `docs/` broadly: the breakdown already chose the docs relevant to this task.
10. **Read prior task completion notes**: the `## Completion Notes` of each task the index marks Complete: what earlier tasks decided, which files they actually changed, and deviations from the plan. With 10+ completed tasks, read only those of the tasks in this task's "Depends on" field and of the 3 most recently completed.

## PHASE 2: Pre-Flight Check

Before writing code, verify:

1. **Constitution populated**: If `constitution.md` contains `to populate_`, stop immediately and inform the user: "⛔ constitution.md has not been populated yet. Run `/frg:constitute` before using `/frg:implement`."
2. **Type safety**: Read the type definitions involved and verify the change is type-safe on paper. For greenfield, verify the proposed types align with the constitution's patterns
3. **Contract preconditions**: Read the task's `## Contracts → ### Expects` section. For each precondition:
   - Verify each condition holds in the current codebase. Grep suffices for an existence check (an export, a function); for a structural one (an interface's fields, a signature), read the file and verify the whole structure, never Grep alone
   - If a precondition fails:
     - Identify which upstream task should have produced it (check the task's "Depends on" and the upstream task's "Produces")
     - If the upstream task is marked Complete but its postcondition is not met, report: **"Contract violation: Task [N] expects [X] but it's not present. Task [M] (which should have produced it) is marked Complete. Task [M]'s output may be semantically incorrect. Review Task [M]'s code before proceeding."**
     - If the precondition references something that should already exist in the codebase (no upstream task), report: **"Contract violation: Task [N] expects [X] but it's not present in the codebase. The breakdown may be based on stale assumptions."**
     - STOP execution — do not proceed to Phase 3. Autonomous mode: return `blocked` with `blockers: STOP 6 (contract violation: [X])`; the conductor parks the spec.

Wrapper mode: `_source-repo.md` → "Clean Start", then "Work Branch". Then run `_implement-pipeline.md` → "Checkpoint".

### 2.5: WIP Marker Block

The `## Task` block of the WIP marker, and its first phase:
```markdown
## Task
Feature: [<KEY|NNN>-feature-name]
Task: [N] — [title]
Task file: specs/[feature]/tasks/[NNN-title.md]
```
`Phase: 3 (Execute)`

## PHASE 3: Execute

### 3.1: Launch Agent

**MANDATORY**: Use the Agent tool to launch the agent in the task's "Agent" field for every task, even a one-line change, a boilerplate file, or "trivial" work. You are the orchestrator: you delegate, verify, and coordinate; agents write the code.

Add only facts to the prompt (`.claude/rules/forge.md` → "Prompts for Agents").

The agent prompt:

```
You are executing Task [N] from an approved task breakdown.

## Task
Feature: specs/<directory>
[Full task description from breakdown]

## Acceptance Criteria
[The spec's acceptance criteria this task addresses, verbatim; for `Spec criteria: none (…)`, the plan item it names, verbatim]

## Decisions
[Each decision the task's `Decisions` field or its Change Details cite, verbatim with its source: the spec's Decisions item, or the plan's Key Design Decisions row with its Chosen Approach, Why and Alternatives Rejected. Omit this section when the task cites none.]

[A task with UI: `## Design`, the design source the spec names, if any]

## Files to Change
[List from breakdown]

## Change Details
[Specific changes from breakdown]

## Rules
1. Make ONLY the changes described above — nothing more, except consolidation: when your change would add or extend a copy of logic that exists elsewhere, reuse or extract the shared definition (the seam task the plan's "Copies and Hubs" names, or, for a copy the plan missed, the extraction inside this task when it stays within this task's files and their direct consumers); otherwise stop and report the copy
[the "Implementer Rules" block of `_implement-pipeline.md`, rules 2–11, pasted verbatim]

## Reuse
[The task's `Reuse` field: the plan's Reuse Map rows to use and the themes to fix; then as `_implement-pipeline.md` → "Reuse Section" says]

## Documentation Context
[Content from the doc files listed in the task's Context docs field, if any. Omit this section if Context docs is "None".]

## Contract: What This Task Must Produce
[Items from the task's Contracts → Produces section]
These postconditions will be independently verified after you complete.

## Done When
[Done conditions from breakdown]

## Do NOT
- Refactor surrounding code (consolidating a copy your change touches is not refactoring; see rule 1)
- Add features not in the task
- Change files not listed above, except an extraction's direct consumers (rule 1) or a file compilation needs
- Commit (the command commits)
```

After the agent completes, run `_implement-pipeline.md` → "WIP Commit" (`agent execution complete`).

Update `.claude/wip.md` — change Phase to `3.2 (Verification)`.

### 3.2: Post-Agent Verification (with Self-Repair)

Run `_implement-pipeline.md` → "Verify", with these checks of its own:
- **Done conditions met**: check each "Done when" item from the task.
- **Contract postconditions**: read the task's `## Contracts → ### Produces` section. For each postcondition, verify it holds in the codebase. Grep suffices for an existence check; for a structural one (fields, a signature), read the file and verify the whole structure. Track pass/fail for each postcondition. A repair for a failed one gets the exact postcondition and what was found instead (e.g., "Expected export `cartTotals` in CartBLoC.ts but found `getCartTotal`").

### 3.3: Code Review

Update `.claude/wip.md` — change Phase to `3.3 (Code Review)`.

Run `_implement-pipeline.md` → "Code Review".

## PHASE 4: Complete & Report

Update `.claude/wip.md` — change Phase to `4 (Complete)`.

### 4.1: Mark Task Complete

1. In the task file (`specs/<KEY|NNN>-feature/tasks/NNN-title.md`):
   - Change **Status** to `Complete`
   - In the **Done When** section, change every `- [ ]` to `- [x]` for conditions that were verified as met
   - Read `.claude/commands/_writing.md` → "Tasks", then fill in the Completion Notes section:
     ```
     **Completed**: [date/time]
     **Files changed**: [actual files that changed]
     **Contract**: Expects [X/Y verified] | Produces [X/Y verified]
     **Reuse checks**: [the agent's `Reuse check:` lines, one per new exported symbol, or "none"]
     **Suppressions**: [the agents' `Suppression:` lines, or "none"]
     **Not tested**: [the task's and the agents' `Not tested:` lines, or "none"]
     **Docs**: [the agents' `Docs:` lines]
     **Notes**: [as "Tasks" says]
     ```
2. Update the task index (`specs/<KEY|NNN>-feature/tasks/README.md`) — mark this task's status as Complete

### 4.2: Commit & Cleanup

Commit the task files and the review record, with the run's files still uncommitted: run `_implement-pipeline.md` → "WIP Commit" (`complete`). The task-review guard hook refuses it unless the review record covers this code.

`rm .claude/wip.md`, as `_implement-pipeline.md` → "Crash safety" says.

### 4.3: Report

Provide a concise summary to the user:

```
## Task [N] Complete: [Title]

[`_implement-pipeline.md` → "Report Block", with two more Verification lines:]
- Done conditions: [all met / exceptions]
- Contracts: Expects [X/Y] | Produces [X/Y]

**Spec criteria addressed**: [each in a few words, its id in brackets], or none (<plan item>)

**Open findings**: [a value still to be given, with its setting; what went to `<OPEN>`, one line each; a defect in older code with `/frg:report-bug "<what is wrong>" --file <path>`; or "none"]

**Source branch**: [the line of "Work Branch", or omit]

**Next task**: [NNN]-[title] (ready / blocked by [NNN])
```

If this was the feature's last pending task, replace the "Next task" line with:
```
✅ All feature tasks complete. Next: run `/frg:review` → `/frg:verify` → `/frg:finalize`
```

## PHASE 5: Bookkeeping

### 5.1: Memory Update

Run `_implement-pipeline.md` → "Memory".

### 5.2: Context Maintenance

Read `.claude/commands/_context-maintenance.md` and follow its instructions.
Context: the current feature directory, the task number and title just completed.

### 5.3: Multi-Task Continuation

Right after a Phase 0 Resume (once, for the resumed task): build the queue from `$ARGUMENTS` (Phase 1.1), skipping tasks already Complete. Empty arguments, or the resumed task itself: stop. A number or `feature/task` naming another task: run it from Phase 1. A batch: go on below.

Otherwise, only in a batch (Phase 1.1); a single task skips this step.

Read `.claude/commands/_multi-task-continuation.md` and follow its instructions.
Context: the remaining task queue, the current feature directory.
