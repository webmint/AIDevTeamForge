# /frg:breakdown — Task Breakdown from Specification

Breaks an approved plan into ordered tasks with dependencies and agents.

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
4. `plan.md` has a `## Build Order`; otherwise STOP: "plan.md has no Build Order (a plan written before 1.70.9): run `/frg:plan specs/<directory>` again." Autonomous mode: return `blocked` with `blockers: STOP 6 (plan has no Build Order)`.
5. When `tasks/` exists, every task in it is `Pending`; otherwise STOP: "Tasks of `<directory>` have started ([numbers and status]); a new breakdown would discard them. Finish them with `/frg:implement`, or edit the remaining task files by hand." Autonomous mode: return `blocked` with `blockers: STOP 6 (tasks started: <numbers>)`. With every task Pending, a `tasks/README.md` that is not `Rejected` and not older than `plan.md` (interactive only), ask: "A breakdown of `<directory>` exists ([its `**Status**:`, or Approved when it has none]). 1. Keep it (stop here; `/frg:implement` asks to approve a Draft one) 2. Write a new one (the old task files, README and breakdown-gate report are deleted)". Keep: stop. A new one, any other case, or autonomous mode: Phase 4 deletes them before writing.

## PHASE 1: Load Context

Read these files in order:
1. The feature's `spec.md` (the directory resolved under Arguments)
2. The feature's `plan.md`
3. The feature's supporting docs if they exist: `research.md`, `data-model.md`, `contracts.md`
4. `constitution.md` — architecture rules and constraints
   - **Guard**: If `constitution.md` contains `to populate_`, stop: "⛔ constitution.md has not been populated yet. Run `/frg:constitute` before using `/frg:breakdown`."
5. `.claude/memory/MEMORY.md` — past lessons
6. `CLAUDE.md` — project structure and available agents

## PHASE 2: Deep File Analysis

**Source Root**: If `CLAUDE.md` specifies a Source Root other than `.`, all source file paths are relative to the workspace root (e.g., `SOURCE_ROOT/src/components/...`). Claude artifact paths (`specs/`, `docs/`) remain at the workspace root.

For every file in the plan's File Impact, and every file of the spec's Affected Areas that File Impact omits:
1. **A file that exists**: read it completely; find the change points (functions or blocks, never line numbers); estimate the scope (how many lines; a rename or a logic change).
2. **A file to be created**: its directory per the constitution's scaffolding guide; its pattern reference (the constitution's Section 7.2, or the document Section 7 points to); what must exist before it.
3. **Both**: the verifiable semantics (the exports, interfaces, functions and imports that must exist after the change), the basis of the cross-task contracts; and any directory, config or package the plan names.

**Plan gaps.** The breakdown divides the plan: it reads the files above and does not search the codebase beyond them, edit `plan.md` or its documents, or add a file, an export, a seam, a registry row or a decision the plan does not have (excepted: a missing name and a missing boundary test, below). A plan gap is what a task cannot be written without: a file the work must change that no Build Order step lists (excepted: the tests of a step's code, the registry row the plan wrote), an export a task needs that no step produces and neither the Reuse Map nor a file read above has, a criterion no step serves, a directory, config or package the plan does not name. Collect every gap found here and in Phase 3, then STOP before Phase 4 writes any file: "The plan misses: [each gap, with the step or criterion it blocks]. Run `/frg:plan specs/<directory>` again." Autonomous mode: return `blocked` with `blockers: STOP 6 (plan gap: <gaps>)`.

**A value still open** (`_writing.md` → "A Value Not Given Yet") that a task cannot be written without: STOP at the same point: "[value] is needed for [task]. Give it, or leave the part out: `/frg:specify specs/<directory>`." Autonomous mode: return `blocked` with `blockers: STOP 6 (spec change: <value> is needed)`.

**A missing name.** The plan describes a thing of its own (a map, a helper, a type: what it holds or does, and where) without naming it, and a task or a check must refer to it: no plan gap, name it by the conventions of its file. An import alias, a local or a constant that a task can name itself is left to that task. Still a plan gap: a name that code outside this feature's files will import, a public package API, a contract field, a schema, a route, a stored or configured name, and any open choice of behaviour. Write the names only in Phase 4, just before `tasks/README.md` (one the gate finds: then save the README again), into the plan where it describes the thing (the step's Change, the decision, the Reuse Map row), and into the step's Produces when another file of this feature imports it; change nothing else there: the plan stays Approved. `plan.md` is then committed as the task files are: by a runner, not in a run by hand.

**A missing boundary test.** A step adds or changes behaviour across an external boundary (read `.claude/commands/_test-rules.md` → "The real boundary" now), and the plan leaves out its boundary test, the test's dev dependency, or the manifest and lockfile of the package that holds the test: no plan gap. Add it to the task and, with the missing names, to the plan (the step's Change and Files, File Impact, Dependencies).

**A new dev dependency**, in neither the plan nor that package's manifest (the monorepo root's does not count), is the user's decision. After Phase 3, before Phase 4 writes any file, ask: "The boundary test of task [N] needs [dependency] in [manifest]; the plan does not name it. 1. Add it (Recommended) 2. [a form that needs none, when there is one] 3. Do not add it: [the lower test] proves the criterion, nothing proves it at the real boundary". A plan-gap stop names it instead. Record the answer in the plan as `_plan-checks.md` → "Open Decisions", **Answers**, says. Autonomous mode: return `blocked (user gate breakdown)` with the question; its answer settles only this, and the run goes on from here.

## PHASE 3: Generate Task Breakdown

### Task Granularity Rules
- **One task = one logical change** that can be verified independently, with a clear **done condition**
- At most **1-3 files** (tests, manifests and lockfiles not counted; a rename may touch more)
- A task takes **5-30 minutes** to implement; a longer one is split (Order, below)

### Task Risk
Rate each task Low, Med or High with one reason (High: a change many tasks build on, possible data loss, security, a public contract); the README's Risk Assessment records it.

### Task Ordering Rules
- **Order**: each step of the plan's `## Build Order` becomes a task, in step order, and Depends on names the tasks made from the steps its After lists (the last task of each). A step too large for one task or needing two agents splits along its code files into tasks that depend on each other in order (where neither part uses the other, the higher-risk part first); a step with one code file stays one task; two steps never share a task.
- **A test stays with the code it tests**: same task, same agent, also when a step is split; a test of several parts goes to the last of them.
- **Structural specs** (spec **Type** `structural`): every task's done conditions include "existing tests pass unchanged". No new end-to-end tests, unless the plan names a gap in the existing ones that the migration needs pinned first.
- **AC-titled tests** — every AC with observable behaviour is covered by at least one test whose title starts with its AC id and carries the spec tag, e.g. `AC-3 [spec-007]: shows the total after a discount`. The tag: `.claude/storage-rules.md` → "Labels". Except an AC the plan's Serves proves by a command (it is a done condition of its task instead) or by hand (its task's Description says "the user checks at `/frg:verify`: …", never a done condition: no session can meet it). The plan's end-to-end test step becomes the end-to-end task (agent: `qa-engineer`); a feature with UI whose plan has none, in a project with an end-to-end runner, is a plan gap. A task adding or changing behaviour across an external boundary has the done condition of `_test-rules.md` → "The real boundary"

### Agent Assignment Rules

Two steps: the task's **nature**, then the agent by nature and file layer. One agent per task; a task that needs two (the table's "architect first, then frontend-engineer" row included) is two tasks of its step, the first one's Produces the second one's Expects.

#### 1. Classify Task Nature

- **Design-decision**: The task chooses interfaces, data shapes, algorithms, orchestration logic or contracts that later tasks depend on. The codebase has no pattern to follow.
- **Mechanical**: The task follows an example in the codebase: its structure is followed, its logic is called, never copied.

**Signals of a mechanical task**:
- The plan or the constitution names the example (a `reuse` or `extend` Reuse Map row, the step's Change, the constitution's pattern reference)
- The task's output is fully determined by its inputs
- The task is <30 lines of boilerplate with no conditional logic

#### 2. Assign Agent

For **design-decision** tasks, read `.claude/commands/_agent-assignment.md` and assign by file layer using the assignment table.

For **mechanical** tasks, assign to the agent who owns the **nearest dependency**, the upstream producer or the downstream consumer:

| Mechanical task type | Assign to |
|----------------------|-----------|
| Glue layer between data source and domain (a repository implementation that maps a data source's errors) | Same agent as the data source task (typically db-engineer) |
| DI/service registration following an existing pattern | Same agent as the primary consumer (typically frontend-engineer if wiring UI, architect if wiring domain services) |
| Route/navigation entry for a new page | frontend-engineer (or mobile-engineer for mobile routes) |
| Config/environment additions following existing pattern | devops-engineer |
| State management boilerplate with no business logic (a simple CRUD store) | frontend-engineer |

Every task, design or mechanical, names an agent that has a file in `.claude/agents/`: when the chosen one has none, apply `_agent-assignment.md`'s missing-agent rule (its intro). When that rule ends at `general-purpose`, STOP: "No agent in `.claude/agents/` fits task [N] ([the table row]): add one, then run `/frg:breakdown` again." Autonomous mode: return `blocked` with `blockers: STOP 4 (no agent for task [N])`.

### Task Format

For each task, generate (read `.claude/commands/_writing.md` → "Tasks" first) the fields and sections of `.claude/storage-rules.md` → "Task File Format"; Phase 4 writes each task to its file. A task that deletes stored data says in its Change Details `user approved: Q-N — <the answer>`: the step's note, or else the answer in `history.md` that names the deletion; neither exists: a plan gap (Phase 2).

### Reuse Rules

- Every row of the plan's Reuse Map lands in the `Reuse` field of at least one task: a `reuse` or `extend` row in every task that writes a consumer of it, a `new` row in the task that creates the shared source (that task also adds the registry row the plan wrote).
- Every theme the plan's "Open Themes Touched" fixes in place gets a task (or a part of the task that touches its files) whose `Reuse` field says `fixes #n in <paths>` and whose Done When proves the fix.
- A task creates no exported symbol that neither its step's Produces nor the Reuse Map lists (a test helper's excepted); one it cannot do without: Phase 2, "Plan gaps" and "A missing name".

### Contract Generation Rules

For each task, generate a `## Contracts` section with `### Expects` and `### Produces` subsections:

- **Expects (preconditions)**: What must be true in the codebase after every task that runs before this one (all with a lower number, its wave's too: they run one after another): an earlier task's "Produces", or a fact about today's code that no earlier task changes. A fact that one does change ("file B is identical to file A", when an earlier task edits A) is written as the state after that task.
- **Produces (postconditions)**: What must be true in the codebase after this task completes. `/frg:implement` checks them.

**Rules**:
- 2-5 items per section, each verifiable by reading the source file.
- Reference **identifiers that appear literally in the source** (`get cartTotals()`, not "has a getter"), never line numbers.
- Good contracts:
  - `src/types/Cart.ts` exports interface `CartTotals` with fields `subtotal: number`, `total: number`
- Bad: "Cart totals work correctly" (not code-verifiable)

### Doc Reference Rules

Context docs (what the agent needs beyond the task description) come from the paths the plan, the spec, the constitution or `CLAUDE.md` name (a neighbouring feature's doc, `docs/architecture.md` for a documented pattern, a `docs/api/*.md` file for an endpoint), or from `python3 scripts/forge/project-docs.py index --for <the task's files>` (one marked `stale` is named with that word: the code wins); a self-contained task (new types, isolated logic) needs none.
- **Maximum 2 doc references per task**, each with the sections the task needs (`docs/features/auth.md` (Contracts, Rules)) or whole; a further one (path and heading) goes in the task description

### Review Checkpoint Placement

Set each task's `**Review checkpoint**:` header to `Yes` at:

1. **Convergence points** — task depends on 2+ other tasks
2. **Layer boundary crossings** — first presentation-layer task after domain/data-layer tasks
3. **High-risk tasks** — any task rated High (Task Risk)

All other tasks get `No`. A checkpoint the user adds or removes at approval changes the task's header, the README's table and the wave split.

### Contract Consistency Check

After generating all tasks, verify contract chain integrity:
- Every "Produces" item must be consumed by at least one downstream task's "Expects" OR directly map to a spec acceptance criterion
- Every "Expects" item is produced by an upstream task's "Produces", OR is true in a file read in Phase 2 or a Reuse Map row's source and still true after every earlier task. When the Files table of one lists its file, read that task's Change Details: only a change that makes the item false counts
- Every task maps to an AC or, in `**Spec criteria**`, to the plan item it serves: `none (<plan item>)` (a seam from Copies and Hubs, a theme fix, a structural spec's machine check)
- Fix what fails: an Expects that an earlier task breaks states what that task leaves, with a dependency on it; a task that needs the old state goes first when both are parts of one step, else it is a plan gap; an Expects with no source gets a dependency on the producing task when its step comes earlier; an Expects produced only later or by no task, and an AC with no task, is a plan gap (Phase 2); a task's `### Produces` item that no task expects and no AC needs is kept when its step's Produces lists it, else dropped or kept and listed under "Contract orphans" in the summary

### Wave Rules

Group the tasks into **waves** of up to 4 consecutive, related tasks, executed together with `/frg:implement W<n>`; the full build and test suite run once at the wave's end.

- Tasks in one wave do not edit the same file unless one depends on the other.
- Start a new wave:
  - at a dependency fan-in (a task that depends on two or more tasks, none of which depends on another);
  - after a large task (many files, or High in Task Risk);
  - before a task that has a review checkpoint.
- A task that runs the full end-to-end suite may be a wave on its own.

## PHASE 4: Save the Breakdown

Save each task as its own file `specs/<KEY|NNN>-feature/tasks/NNN-short-title.md` (`.claude/storage-rules.md` → "Task File Format"), and the index `tasks/README.md` (its "Task Index Format", read it now) with `**Status**: Draft`. A new breakdown over an old one (Prerequisites item 5) first deletes the old task files, README and `gates/breakdown-gate.md`.

**Mechanical check** (also without a gate): `python3 scripts/forge/check-breakdown.py specs/<KEY|NNN>-feature` writes `gates/breakdown-check.txt`. Fix each `FAIL` and run it again after every change of the tasks; one that needs the plan changed is a plan gap (Phase 2). `cannot tell` lines are the gate reviewer's; without a gate, yours.

## PHASE 4.5: Independent Gate (breakdown-gate)

Read `.claude/commands/_independent-gate.md` and run the **breakdown-gate** on `specs/[<KEY|NNN>-feature]/tasks/`. Apply its loop before presenting the breakdown. A Critical, or a Warning its Loop never defers, that needs more from the plan than a missing name or boundary test (Phase 2; a new dev dependency is asked) is a plan gap: record it under Dispositions as `plan gap — <what>`, set the README `**Status**: Rejected`, then STOP as Phase 2 says.

## PHASE 5: User Approval

**HARD GATE**: The task breakdown MUST be approved before execution begins.

**Autonomous mode** (`_autonomous-mode.md`, point `breakdown`): self-approve as that file's "Self-Approval at a HARD GATE" says, instead of waiting, and put the summary below in the run report.

Present (`CLAUDE.md` → "Talking to the User"):

"I've broken down the spec into **[N] tasks** at `specs/[<KEY|NNN>-feature]/tasks/`:

[each task on one line: number, title, agent, dependencies]

Dependency chain: [simplified graph]

Riskiest tasks: [each High task and why]

Review checkpoints: [count] (before tasks [list])
Contract orphans: [each, or 'none']
Names I added to the plan: [each name, what it is and its file, or 'none']
Boundary tests I added to the plan: [each test, its dev dependency and manifest, or 'none']

[the gate result from `_independent-gate.md` → "At the HARD GATE"]

Please review the task files. You can:
1. Approve → I record the approval; then run `/frg:implement W1`
2. Request changes → I'll update the tasks (a change the plan lacks is a plan gap: run `/frg:plan` again)
3. Reject → I mark it Rejected; run `/frg:plan` again, then `/frg:breakdown`"

On "Approve", set `**Status**: Approved` in `tasks/README.md` and add `Approved by user (<date>)` under its header (with the Edit tool); the task files stay `Pending`. On "Reject", set `**Status**: Rejected`. Requested changes leave it Draft.
