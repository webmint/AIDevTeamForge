# /frg:breakdown — Task Breakdown from Specification

Takes an approved specification and breaks it into ordered, atomic tasks with dependencies and agent assignments.

## Usage
```
/frg:breakdown [spec-dir | spec.md | plan.md]
```

## Arguments
- `$ARGUMENTS` — Optional. Any of: the feature directory (`specs/<KEY|NNN>-feature/`), its `spec.md`, or its `plan.md`; all three resolve to the same feature directory. If empty:
  - on a branch `spec/<directory>` (the current branch, `git branch --show-current`) whose directory exists in `specs/`: that directory;
  - otherwise the one directory whose `plan.md` is Approved and that has no `tasks/`. With several, STOP: "Several features are ready for a breakdown: [directories]. Name one: `/frg:breakdown specs/<directory>`." With none, STOP: "No approved plan without tasks: run `/frg:plan` first, or name the feature: `/frg:breakdown specs/<directory>`."
- **Consumes**: `spec.md` and `plan.md` of that directory. **Produces**: `tasks/README.md` and `tasks/NNN-*.md` in the same directory.

## Prerequisites

1. `spec.md` is Approved; otherwise STOP: "Run `/frg:specify` first, then get it approved." A change spec (`**Type**: change`) has no plan and no breakdown: STOP: "Run `/frg:fix specs/<directory>` once the change spec is approved."
2. `plan.md` is Approved; otherwise STOP: "Run `/frg:plan` first, then get it approved."
3. The spec has not changed since the plan: run `python3 scripts/forge/spec_lint.py hash specs/<directory>`; when its hash differs from the plan's `**Spec hash**:` line, STOP: "spec.md changed after the plan was written: run `/frg:plan specs/<directory>` again." A plan without the line passes. Autonomous mode: return `blocked` with `blockers: STOP 6 (spec changed after plan)`.
4. When `tasks/` exists, every task in it is `Pending`; otherwise STOP: "Tasks of `<directory>` have started ([numbers and status]); a new breakdown would discard them. Finish them with `/frg:implement`, or edit the remaining task files by hand." Autonomous mode: return `blocked` with `blockers: STOP 6 (tasks started: <numbers>)`. With every task Pending, a `tasks/README.md` that is not `Rejected` and not older than `plan.md` (interactive only), ask: "A breakdown of `<directory>` exists ([its `**Status**:`, or Approved when it has none]). 1. Keep it (stop here; `/frg:implement` asks to approve a Draft one) 2. Write a new one (the old task files, README and breakdown-gate report are deleted)". Keep: stop. A new one, any other case, or autonomous mode: Phase 4 deletes them before writing.

## PHASE 1: Load Context

Read these files in order:
1. The feature's `spec.md` (the directory resolved under Arguments)
2. The feature's `plan.md` — technical decisions and file impact
3. The feature's supporting docs if they exist: `research.md`, `data-model.md`, `contracts.md`
4. `constitution.md` — architecture rules and constraints
   - **Guard**: If `constitution.md` contains `to populate_`, stop: "⛔ constitution.md has not been populated yet. Run `/frg:constitute` before using `/frg:breakdown`."
5. `.claude/memory/MEMORY.md` — past lessons
6. `CLAUDE.md` — project structure and available agents

## PHASE 2: Deep File Analysis

**Source Root**: If `CLAUDE.md` specifies a Source Root other than `.`, all source file paths are relative to the workspace root (e.g., `SOURCE_ROOT/src/components/...`). Claude artifact paths (`specs/`, `docs/`) remain at the workspace root.

For every file in the plan's File Impact, and every file of the spec's Affected Areas that File Impact omits:
1. **A file that exists**: read it completely; map what it imports and what imports it; find the change points (functions or blocks, never line numbers); estimate the scope (how many lines; a rename or a logic change); check the cascade into files File Impact does not list.
2. **A file to be created**: its directory per the constitution's scaffolding guide; its pattern reference (the constitution's Section 7.2, or the document Section 7 points to); what must exist before it (types, interfaces, modules).
3. **Both**: the verifiable semantics (the exports, interfaces, functions and imports that must exist after the change), the basis of the cross-task contracts; and any directory, config or package the feature needs.

A file the tasks change that File Impact does not list (a spec file it omits included) goes in the README's "Files Outside the Plan", with why; the tests of a task's code, the end-to-end test task's files and the registry row the plan wrote do not count.

## PHASE 3: Generate Task Breakdown

Create atomic tasks following these rules:

### Task Granularity Rules
- **One task = one logical change** that can be verified independently
- A task should touch **1-3 files** maximum (exception: rename/replace across many files)
- Each task must have a clear **done condition**
- Tasks should take **5-30 minutes** to implement (not hours)
- If a task would take longer, break it into sub-tasks

### Task Risk
Rate each task Low, Med or High with one reason (High: a change many tasks build on, possible data loss, security, a public contract). The order, the checkpoints and the waves below use it; the README's Risk Assessment records it.

### Task Ordering Rules
- **Order**: a task comes after every task that produces what it uses (a type, a function, a file, a schema, an installed package) and lists them in Depends on. Where that leaves a choice: infrastructure (directories, packages, config), then types and schema, then logic and data access, then UI, then wiring (DI, routes, registration), then end-to-end tests; within one step, the higher-risk task (Task Risk) first. A structural spec follows the plan's Migration order instead of this layer order (next bullet).
- **Structural specs** (spec **Type** `structural`): follow the plan's "Migration" order — the machine check is the first task, the single definition next, then the consumer migrations (a few per task), and lowering the baselines is the last task. Every task's done conditions include "existing tests pass unchanged". No new end-to-end tests, unless the plan names a gap in the existing ones that the migration needs pinned first.
- **AC-titled tests** — every AC with observable behaviour is covered by at least one test whose title starts with its AC id and carries the spec tag, e.g. `AC-3 [spec-007]: shows the total after a discount`. AC numbers repeat across specs, so the tag keeps a grep unique. A feature with UI gets a dedicated end-to-end test task (agent: `qa-engineer`) unless the project has no end-to-end runner. A task adding or changing behaviour across an external boundary has a done condition for its boundary test: read `.claude/commands/_test-rules.md` → "The real boundary"
- **Tests go with the code under test** — a test task or test file belongs to the agent and the task that changes the code it tests, not to the agent that owns the test directory

### Agent Assignment Rules

Agent assignment is a two-step decision: first determine the task's **nature** (does it involve design decisions, or is it mechanical pattern-following?), then assign based on both nature and file layer. One agent per task; a task that needs two (the table's "architect first, then frontend-engineer" row included) is two tasks, the first one's Produces the second one's Expects.

#### Step 1: Classify Task Nature

For each task, determine whether it is **design-decision** or **mechanical**:

- **Design-decision**: The task requires choosing interfaces, data shapes, algorithms, orchestration logic, or contracts that downstream tasks depend on. There is no existing pattern in the codebase to copy — the implementer must make judgment calls.
- **Mechanical**: The task follows an established pattern already present in the codebase (e.g., wrapping a data source with try/catch error mapping, registering dependencies in a DI container, adding a route entry). The implementer follows an existing example's structure and reuses its shared parts — zero design decisions; logic that the example holds is consumed, never copied.

**Signals a task is mechanical**:
- The codebase already has 1+ examples of the exact same pattern for other features
- The task's output is fully determined by its inputs (e.g., repo impl is determined by the repo interface + data source interface)
- The task file would be <30 lines of boilerplate with no conditional logic
- The task description could be reduced to "do what feature X did, but for feature Y"

#### Step 2: Assign Agent

For **design-decision** tasks, read `.claude/commands/_agent-assignment.md` and assign by file layer using the assignment table.

For **mechanical** tasks, assign to the agent who owns the **nearest dependency** — the upstream producer or the downstream consumer — whichever makes the task a natural extension of work that agent is already doing:

| Mechanical task type | Assign to | Rationale |
|----------------------|-----------|-----------|
| Glue layer between data source and domain (e.g., repository impl that wraps a data source with error mapping) | Same agent as the data source task (typically db-engineer) | The repo impl is tightly coupled to the data source interface; the same agent can produce both |
| DI/service registration following an existing pattern | Same agent as the primary consumer (typically frontend-engineer if wiring UI, architect if wiring domain services) | Registration is a mechanical step in connecting the consumer to its dependencies |
| Route/navigation entry for a new page | frontend-engineer (or mobile-engineer for mobile routes) | Route registration is UI wiring, not architectural design |
| Config/environment additions following existing pattern | devops-engineer | Infrastructure concern regardless of what the config enables |
| State management boilerplate with no business logic (e.g., simple CRUD store, pass-through BLoC) | frontend-engineer | When the state layer has no orchestration logic, it's UI plumbing |

Every task, design or mechanical, names an agent that has a file in `.claude/agents/`: when the chosen one has none, apply `_agent-assignment.md`'s missing-agent rule (its intro). When that rule ends at `general-purpose`, STOP: "No agent in `.claude/agents/` fits task [N] ([the table row]): add one, then run `/frg:breakdown` again." Autonomous mode: return `blocked` with `blockers: STOP 4 (no agent for task [N])`.

#### Step 3: Consider Bundling Mechanical Tasks

After assignment, check whether any mechanical task should be **bundled into its dependency** rather than standing alone:

- **Bundle when**: The mechanical task is <30 lines, has exactly one dependency, and is assigned to the same agent as that dependency. Keeping it separate adds an execution wave and agent launch for trivial work.
- **Keep separate when**: The mechanical task touches files in a different layer than its dependency, has multiple dependents that need its output as a checkpoint, or the combined task would exceed the 1-3 file limit.

When bundling, merge the mechanical task's files, contracts and Done When into the parent task, then renumber so the numbers stay consecutive (`/frg:implement` ranges need every number); the dependencies, the README graph and index follow.

### Task Format

For each task, generate (read `.claude/commands/_writing.md` → "Tasks" first) the fields and sections of `.claude/storage-rules.md` → "Task File Format"; Phase 4 writes each task to its file. The breakdown-gate checks two more rules, so meet them now: a Done When that restates a rule of `constitution.md` or `contracts.md` cites it (file and section); a task that tells the implementer to repeat a neighbour's block counts that block's copies first (`_independent-gate.md` → "Reviewer Prompt", the line "A task that tells the implementer to repeat a block…").

### Reuse Rules

- Every row of the plan's Reuse Map lands in the `Reuse` field of at least one task: a `reuse` or `extend` row in every task that writes a consumer of it, a `new` row in the task that creates the shared source (that task also adds the registry row the plan wrote). A seam task from the plan's "Copies and Hubs" is ordered before the task that would add the copy.
- Every theme the plan's "Open Themes Touched" fixes in place gets a task (or a part of the task that touches its files) whose `Reuse` field says `fixes #n in <paths>` and whose Done When proves the fix.
- A task that creates a new exported symbol the Reuse Map does not list is a breakdown gap: add the row to the plan (with its search) or drop the symbol.
- The `Reuse` fields meet `.claude/commands/_plan-checks.md` → "Reuse wording" and "Existing types" (read them now). Before Phase 4.5, run `python3 scripts/forge/spec_lint.py reuse specs/<directory> --tasks-only` and fix each line it prints.

### Contract Generation Rules

For each task, generate a `## Contracts` section with `### Expects` and `### Produces` subsections:

- **Expects (preconditions)**: What must be true in the codebase before this task can execute correctly. For the first task in a chain, these describe existing codebase state. For downstream tasks, these should match an upstream task's "Produces".
- **Produces (postconditions)**: What must be true in the codebase after this task completes. These are independently verified by `/frg:implement` via grep/read.

**Rules**:
- 2-5 items per section. Keep them concrete and code-verifiable (verifiable by reading the source file).
- Reference **semantic identifiers** (function names, export names, interface names, field names) — never line numbers. Line numbers shift as earlier tasks modify files.
- Examples of good contracts:
  - `src/types/Cart.ts` exports interface `CartTotals` with fields `subtotal: number`, `total: number`
  - `CartBLoC.ts` has a public getter named `cartTotals` returning `CartTotals`
  - `CartSummary.vue` imports `CartBLoC` from `src/domain/cart/`
- Contracts must reference **literal strings that appear in source code** — export names, function names, interface names, field names, class names. Avoid referencing abstract concepts (e.g., "has a getter") — reference the literal declaration pattern instead (e.g., "`get cartTotals()`" appears in `CartBLoC.ts`).
- Examples of bad contracts:
  - "Cart totals work correctly" (not verifiable)
  - "Line 45 of CartBLoC.ts returns the right value" (line numbers shift)
  - "Performance is acceptable" (not code-verifiable)

### Doc Reference Rules

For each task, determine if the agent needs documentation context beyond what's in the task description:
- **Integration tasks** (wiring into existing features): Reference the neighboring feature's doc (e.g., `docs/features/checkout.md`)
- **Tasks extending existing patterns**: Reference `docs/architecture.md` if the pattern is documented there
- **API tasks touching existing endpoints**: Reference the relevant `docs/api/*.md` file
- **Self-contained tasks** (new types, isolated logic): No doc reference needed — the task description is sufficient
- **Maximum 2 doc references per task** — if more context is needed, name its section (path and heading) in the task description

### Review Checkpoint Placement

Set each task's `**Review checkpoint**:` header to `Yes` at:

1. **Convergence points** — task depends on 2+ other tasks
2. **Layer boundary crossings** — first presentation-layer task after domain/data-layer tasks
3. **High-risk tasks** — any task rated High (Task Risk)

All other tasks get `No`. A checkpoint the user adds or removes at approval changes the task's header, the README's Review Checkpoints table and the wave split (a wave starts at a checkpoint task).

### Contract Consistency Check

After generating all tasks, verify contract chain integrity:
- Every "Produces" item must be consumed by at least one downstream task's "Expects" OR directly map to a spec acceptance criterion
- Every "Expects" item must either already be true in the current codebase OR be produced by an upstream task's "Produces"
- Every AC maps to at least one task, and every task to an AC or, in `**Spec criteria**`, to the plan item it serves: `none (<plan item>)` (a seam from Copies and Hubs, a theme fix, a structural spec's machine check)
- Fix what fails: an Expects with no source gets its producing task or dependency; an AC with no task gets a task; a Produces no task expects and no AC needs is dropped, or kept and listed under "Contract orphans" in the summary

### Wave Rules

Group the tasks into **waves**: runs of up to 4 consecutive tasks in dependency order, executed together with `/frg:implement W<n>`; the full build and test suite run once at the wave's end.

- A wave contains only tasks whose dependencies are completed by earlier waves or by earlier tasks of the same wave. Tasks in one wave do not edit the same file unless one depends on the other.
- Start a new wave:
  - at a dependency fan-in (a task that depends on two or more tasks);
  - after a large task (many files, or High in Task Risk);
  - after 4 tasks;
  - before a task that has a review checkpoint.
- A task that runs the full end-to-end suite may be a wave on its own.
- A single-task wave is fine; do not merge unrelated tasks to fill a wave.

## PHASE 4: Save the Breakdown

Save each task as its own file `specs/<KEY|NNN>-feature/tasks/NNN-short-title.md` (`.claude/storage-rules.md` → "Task File Format"), and the index `tasks/README.md` (read `.claude/storage-rules.md` → "Task Index Format" now) with `**Status**: Draft`. A new breakdown over an old one (Prerequisites item 4) first deletes the old task files, README and `gates/breakdown-gate.md` (its findings cite the old numbers).

## PHASE 4.5: Independent Gate (breakdown-gate)

Read `.claude/commands/_independent-gate.md` and run the **breakdown-gate** on `specs/[<KEY|NNN>-feature]/tasks/`. Apply its loop before presenting the breakdown.

## PHASE 5: User Approval

**HARD GATE**: The task breakdown MUST be approved before execution begins.

**Autonomous mode** (`_autonomous-mode.md`, point `breakdown`): self-approve as that file's "Self-Approval at a HARD GATE" says, instead of waiting, and put the summary below in the run report.

Present a summary (`CLAUDE.md` → "Talking to the User"):

"I've broken down the spec into **[N] tasks** at `specs/[<KEY|NNN>-feature]/tasks/`:

[List each task: number, title, agent, and dependency info — one line each]

Dependency chain: [simplified graph]

Riskiest tasks: [list high-risk tasks and why]

Review checkpoints: [count] (before tasks [list])
Contract orphans: [any Produces items not consumed by downstream Expects, or 'none']

[the gate result from `_independent-gate.md` → "At the HARD GATE"]

Please review the task files. You can:
1. Approve → I record the approval; then run `/frg:implement W1`
2. Request changes → I'll update the tasks
3. Reject → I mark it Rejected; run `/frg:plan` again, then `/frg:breakdown`

Tasks should be executed in order (dependencies are marked)."

On "Approve", set `**Status**: Approved` in `tasks/README.md` and add `Approved by user (<date>)` under its header (with the Edit tool); the task files stay `Pending`. On "Reject", set `**Status**: Rejected`. Requested changes leave it Draft.
