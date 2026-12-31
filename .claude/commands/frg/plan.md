# /frg:plan — Technical Implementation Plan

Turns an approved spec into a technical plan: it answers the technical questions the spec left open.

## Usage
```
/frg:plan [spec-file-or-feature-dir]
```

**First**, before anything is read: `python3 scripts/forge/session-tier.py plan`. Exit 1: show its text, stop, wait; then run it again, `--as-is "<their words>"` only when the user says to go on as it is, never by your own decision.

## Arguments
- `$ARGUMENTS` — Path to a spec file or feature directory in `specs/`. If empty:
  - on a branch `spec/<directory>` (`git branch --show-current`) whose directory exists in `specs/`: that directory;
  - otherwise the one directory whose `spec.md` is Approved, is not a change spec, and that has no `plan.md`. With several, STOP: "Several specs are ready for a plan: [directories]. Name one: `/frg:plan specs/<directory>`." With none, STOP: "No approved spec without a plan: run `/frg:specify` first, or name the feature (also to plan one again): `/frg:plan specs/<directory>`."

## Prerequisites

1. A spec must exist with **Status: Approved**; still "Draft": stop and tell the user. A change spec (`**Type**: change`, from before 1.82.0) has no plan: stop: `/frg:light specs/<directory>` builds it
2. Run `python3 scripts/forge/spec_lint.py hash specs/[feature-name] --check`. Its line (whether the spec changed after its last spec-gate review, and any unreviewed changes) goes into the HARD GATE summary; exit 2 (no gate report or no hash, e.g. gate off or a spec gated before 1.37.1) is noted there, not a stop
3. A `plan.md` that exists is written again whole, as Draft, through the plan-gate and approval; a re-run after a breakdown stop (a plan gap, a changed spec, no Build Order: the user's message or the conductor's Inputs) settles each point it names. The old approval and gate report do not carry over.

## PHASE 0: Research Evaluation

**Guard**: Read `constitution.md`. If it contains `to populate_`, stop: "⛔ constitution.md has not been populated yet. Run `/frg:constitute` before using `/frg:plan`."

Read `.claude/commands/_plan-checks.md` → "The /frg:research Report" first. The report's Open Points settle nothing: one that the spec does not answer and that concerns only how the feature is built is a candidate for 1.5, and one marked `check in the plan` is answered in the plan.

**Source Root**: If `CLAUDE.md` specifies a Source Root other than `.`, resolve all source file references relative to that path.

### Step 1: Codebase Research

- Read the source files the spec's Current State and Affected Areas and a fresh report's findings name, and how a similar feature already does what the spec asks (where it lives, when it runs, how it retries and is tested); the reuse search is 1.3
- Greenfield: follow the constitution's scaffolding guide (or the document it points to) for patterns and where things go
- Read `.claude/memory/MEMORY.md` for lessons in this area
- Docs context comes from the spec's "Current State" and "Affected Areas"; do not re-read `docs/` (excepted: the Rules of the documents of the files you will change; 1.3 for a spec without Prior art; the scaffolding guide's document). Stale or missing docs the spec notes become a Risk Assessment row

### Step 2: Signal Scan

Read the spec and check for these signals. **Only flag signals for things NOT already in the project's current stack** (`CLAUDE.md` and the dependency manifests).

| Signal | Example |
|--------|---------|
| External library/package **not in project dependencies** | "use Stripe SDK" (not in package.json) |
| New integration with **unconfigured** third-party service | "connect to payment gateway" (no config) |
| Architectural decision where multiple valid approaches exist (always a signal) | "real-time updates" (polling vs SSE vs WebSocket) |
| Pattern not yet in the codebase (search it first) | first use of caching, first background job |
| Performance constraints that need benchmarking (always a signal) | "handle 10k concurrent users", "< 200ms response" |
| Technology **not in the project's stack** | a protocol or tool the codebase hasn't used |

No signal: go on to Phase 1. One or more: Step 3.

### Step 3: Deep Research (when signals detected)

For each signal, pick the research tool:

**For specific libraries named in the spec:**
- Context7 first (`resolve-library-id` → `query-docs`); WebSearch when it has no docs for the library

**For comparing alternatives or architectural decisions:**
- WebSearch: each alternative a reasonable team would choose here, with pros and cons; for a library, its maintenance, size and adoption

**For every signal:** verify the external API contracts and limits the plan relies on.

### Research output:

Save to `specs/[feature-name]/research.md` as `.claude/commands/_plan-templates.md` → "research.md" says.

## PHASE 1: Technical Design

Map the feature onto the project's architecture: reference actual file paths and existing patterns, and propose no new pattern where an existing one works. Each choice of how the feature maps onto layers and patterns is a Key Design Decisions row.

A fact about a library, service or platform that a decision rests on, also of one already in the stack, is never taken from memory: read the documentation of the installed version, or make a harmless try. Refuted: the approach changes. Nothing found: `unverified`. Each gets its `Docs:` line ("Outside Facts").

### 1.1: Data Model

Define the feature's data entities, if any, in `specs/[feature-name]/data-model.md`, as `.claude/commands/_plan-templates.md` → "data-model.md" says.

### 1.2: API Contracts

Define the contracts of the feature's API calls (REST, GraphQL, etc.), if any, in `specs/[feature-name]/contracts.md`, as `.claude/commands/_plan-templates.md` → "contracts.md" says.

Both are drafts until 1.5: an answer there updates them (`_plan-checks.md` → "Open Decisions"). For existing codebases, 1.1 and 1.2 reference the existing types, queries and endpoints and document only NEW or CHANGED ones; `_plan-checks.md` → "Existing types".

### 1.3: Reuse Map, Responsibilities and Seams

Every plan, feature or structural, has a Reuse Map: no later gate asks "does this already exist?" unless the plan does. From `.claude/quality-profile.json`: the search scopes (`searchScopes` minus `generatedDirs`, printed by `python3 scripts/forge/quality_profile.py scopes`; the source directories when unset), the canonical sources registry (`canonicalSources`; when unset, the plan says so and the map rests on the searches alone), the planning sources (`planningSources`) and the layer directions (`layers`).

0. **Start from the spec's "Prior art"** (written by `/frg:specify` from the feature docs and a search). Each candidate decided `reuse` or `extend` becomes a row of the map, with the search that confirms its entry symbol and callers; a candidate decided `unrelated` needs no row. A spec without a "Prior art" section gets that read here (the docs of the touched area, `python3 scripts/forge/project-docs.py index --for <paths>`, plus a search in the search scopes), and the plan says so.
1. **Entries**: one row for each new operation, derived value, helper, type, closed-set member or seam the plan introduces (a type that only types a planned row's parameter or result is named in its Build Order step instead, 1.6):
   - the search done: the query (name, signature and meaning: what it computes, not only what it is called) and the scope, with the hits as file:line, or "none";
   - the registry row it matches, if any;
   - the decision: `reuse <X>` · `extend <X>` · `new, because <reason>`. A `new` shared source adds its registry row in this plan (the registry's columns: a Kind from `check-canonical-sources.py`'s list, repo-root paths, its expected consumers).
   - **Extraction threshold**: the project's DRY rule, if any. A copy found by the search is moved to the shared layer by this spec only when this spec adds a consumer of it.
2. **Responsibilities** (GRASP, named at the decision): for each use case the controller (the layer that orchestrates it; presentation code never orchestrates or calls the data layer, per the layer directions); for each derived figure or operation its owner (the module that holds the data it needs, *Information Expert*), or the reason for another owner.
3. **Variation points**: read the upcoming items of the planning sources (`planningSources`) and list every variation point the spec consumes: a concept with evidence that it will vary (a planning source declares variants, a second implementation exists, a clone ratchet flags the same derivation in several places, a branch on a kind, type or status grows, an audit or escape traced a defect to scattered reads). Each gets its seam: `reuse <seam>` or `new seam <X>` with the planning item ids. Consumers never read the varying data directly. The first spec that consumes a known variation point creates its seam, even before the variation ships.
4. **Seams and contracts** (SOLID, only on a confirmed axis):
   - every new seam has a written contract (preconditions, postconditions, invariants, in the domain's terms) and one shared contract test suite that every implementation runs unchanged; a new implementation of an existing seam runs that seam's suite (the registry row's "contract" column names it);
   - no abstraction without a confirmed axis (config for constants, plugin points, strategy hierarchies for fixed rules): that is soft-coding; a deliberate exception is named and justified in "Key Design Decisions";
   - a client (a screen, a role, a caller) gets only the operations it may use, not the whole entity API; one security mode per operation family;
   - business and application code depend on contracts named in the domain's language; infrastructure SDKs, ORMs and transport clients stay in the layers the layer directions allow.
5. **Copies and Hubs on the touched files** (the ratchets `/frg:audit` reads), from `.claude/quality-profile.json`: the clone ratchets' `groupsCommand` (`ratchets`) and the hub list (`hubFiles`). Run, on the existing files of File Impact:
   - `python3 scripts/forge/ratchet.py copies --files <files> --min-copies 2`: every copy group (exact, renamed or similar clones) with a copy in a touched file;
   - `python3 scripts/forge/hub-files.py check --files <files>`: every touched file that most feature changes edit (`hub`) or that this plan makes one (`new-hub`).

   For each listed group whose logic the plan extends, changes or copies again: a group that would reach its second copy (or has more) gets a **seam task** ordered before the step that would add the copy (extract the shared definition or reuse it: the consolidation exception in `/frg:implement` 3.1), or the row says `not a copy: <reason>` (the same tokens, different concepts), or, when keeping them is sound too, `<N> copies kept, the user decides: …` with both costs. For each `hub` or `new-hub` the plan edits to register a feature (a route, a menu entry, a composition-root line, a seed block): the entry goes through a registration seam (a self-registering manifest of the module, a compile-time link), or the row records why the hub edit stays. When `ratchets` has no `groupsCommand` or `hubFiles` is unset, run the clone detector and `git log` by hand on the touched files and say so in the plan.

6. **Structural spec**: when the spec's **Type** is `structural`, the plan adds a section "Migration" after "Implementation Approach":
   - **Copies**: every derivation of the concept, found by searching the search scopes by name, by signature and by meaning, each with file:line. Cite the concept's row in the canonical sources registry (`canonicalSources`), or write the row this plan adds: concept, kind, owner, single definition, how to consume, consumers.
   - **Owner**: the module that holds the data the concept needs (Information Expert), and why; the layer that consumers reach it from.
   - **Order**: the machine check first (a lint rule, a catalog test, or a ratchet with its baseline), then the single definition, then the consumer migrations (a few per step), then lowering the baselines. The existing tests stay green after every step.
   - **Seam**: when the spec adds a seam for a concept that varies, list the planned variations from the planning sources (`planningSources`) with their item ids, and the seam's contract (preconditions, postconditions, invariants). Add a seam only on a confirmed axis; nothing is abstracted for the future.
   - **Behaviour**: state that the change preserves behaviour and name the existing tests that pin it. A step that would change behaviour is a blocker: the spec goes back to `/frg:specify` (split it, or make it a feature spec).

   "Migration" is the reuse map of the concept it extracts; steps 0–5 cover every other new symbol.

### 1.4: Open Themes Touched (touch rule)

Audit themes are fixed by the next spec that touches their code. List the open theme issues: the rows of the last audit's theme triage (`.claude/quality-profile.json` → `auditGate`: the newest report matching `auditReports`, its `triageHeading` table; read only that section, e.g. `sed -n '/^<triageHeading>/,/^## /p' <report>`, never the whole report) whose issue is still open (without an issue tracker: the rows with Blocks `yes` or disposition `touch-rule` that no later change has fixed), and the registry rows whose status names an open issue. When `auditGate` is unset, use the open theme issues the last `/frg:audit` report lists, if any. For each theme whose files intersect this plan's File Impact:
- **fix in place**: add the theme's fix for the touched files to File Impact (the breakdown gives it a task, and the pull request says `Fixes #n` when the theme is then fully fixed, `Refs #n` otherwise; without an issue tracker, name the triage theme id, e.g. `Fixes T1`); or
- **defer**: when the fix exceeds about a quarter of this spec's tasks or needs a decision this spec cannot take, record the deferral with the issue number and the reason; the theme then gets its own chore.

A plan that touches a theme's files and records neither is incomplete. A copy group of 1.3 step 5 is an open theme too, but you never defer it yourself: it gets its seam, or the user keeps it (a copy item, `_approval.md`).

**A deferral holds once**: a theme or copy group that an earlier spec already deferred is fixed in place by the next spec that touches its files, whatever its size. When that is impossible, the plan says so and you tell the user, who decides: raise the theme to blocking (its issue gets the blocking labels, or, without a tracker, its triage row says Blocks `yes`; the audit gate then holds new feature specs until the seam lands), or defer again with the reason recorded in "Open Themes Touched".

### 1.5: Open Decisions

Read `.claude/commands/_plan-checks.md` → "Open Decisions" and settle each open choice by it, before the plan is written.

### 1.6: Build Order

The plan orders the work; `/frg:breakdown` turns each step into a task. List the steps in order, numbered 1, 2, … (cited as "step 2"):
- **A step** is one logical change that can be verified on its own, in 1–3 files (tests, manifests and lockfiles not counted; a rename across many files is one step). Every File Impact row is in a step; a file may be in several. Tests go in the step of the code they test; `_test-rules.md` → "What gets a test" (read it now) decides which, and a rule the plan keeps in two places names its check. What stays without one gets its `Not tested:` line under the table. A step that adds or changes behaviour across an external boundary names its boundary test in its Change (the form and the dev dependency, 1.5) and in its Files, with the manifest of the package that holds the test and the lockfile when that package does not declare the dependency yet (being in the monorepo root's manifest does not count). A feature with UI gets an end-to-end test step unless the project has no end-to-end runner or the spec is structural. Documentation is no step: `/frg:finalize` writes it.
- **Order**: a step comes after every step that produces what it uses. Where that leaves a choice: infrastructure (directories, packages, config), then types and schema, then logic and data access, then UI, then wiring (DI, routes, registration), then end-to-end tests. A seam task of Copies and Hubs is a step before the step that would add the copy; a theme fixed in place (1.4) is in the step that touches its files, or its own. A structural spec's steps follow its Migration order (1.3 step 6).
- **Serves**: what the step delivers; an AC carries the level of its proof in brackets, `AC-3 (unit)`, `AC-5 (end-to-end)`, `AC-7 (manual)`, at the step whose test or check proves it. `(manual)` needs a source, named in the step's Change (read `_test-rules.md` → "Cannot be tested").
- **Produces**: every new exported name the step adds (a function, a type, a table, a file). A name that is a new concept has its Reuse Map row; a type that only types a planned row's parameter or result needs none.

## PHASE 2: Write the Plan

Save to `specs/[feature-name]/plan.md`. Read `.claude/commands/_writing.md` → "Rules" and "Plans" (the Summary; what an older spec's plan leaves out: the Format line, the Id columns). Read `.claude/commands/_plan-checks.md` → "Runtime", "What the Gate Also Asks" and "CI-unrun tests" and write what they ask for. Read `.claude/commands/_plan-templates.md` → "plan.md" now and write the plan in that form.

## PHASE 2.5: Plan-Spec Cross-Reference Check

Before presenting the plan:

1. Read every AC of the spec
2. For each AC, verify the plan addresses it: files or components in "Layer Map" and "File Impact", approach decisions in "Key Design Decisions"
3. If any AC has no clear implementation path in the plan:
   - Revise the plan to add the missing coverage
   - If you find none, add it to the plan's Risk Assessment as: "AC-[N] has no clear implementation path", and ask it as an Open Decision (1.5): the breakdown stops on a criterion no step serves
4. Check the reverse: a File Impact file NOT in the spec's Affected Areas gets a note in File Impact as an addition discovered during planning.
5. Every new symbol or concept in File Impact, the data model and the contracts has a Reuse Map row with its search (a type that only types a planned row's parameter or result: in its step's Produces instead); every "Prior art" candidate of the spec decided `reuse` or `extend` has its row (1.3 step 0); every theme of 1.4 whose files the plan touches has a decision in "Open Themes Touched".
6. Every copy group and hub that 1.3 step 5 listed for a touched file has a row in "Copies and Hubs", and every group the plan would bring to a second copy has a seam task before the copy, or a copy item (`_approval.md`).
7. Every File Impact row is in a Build Order step, every AC is served by a step, and a step's After names only earlier steps.
8. Every Key Design Decisions row with an Alternatives Rejected entry names as its why the source that rules them out, the user's answer, or `assumed, not asked` (1.5).
9. Run `python3 scripts/forge/spec_lint.py labels specs/[feature-name]/plan.md` and fix its blocking findings.

## PHASE 2.6: Independent Gate (plan-gate)

Read `.claude/commands/_independent-gate.md` and run the **plan-gate** on the plan and its supporting documents. Apply its loop before presenting the plan.

## PHASE 3: User Approval

**HARD GATE**: The plan MUST be approved before `/frg:breakdown` can generate tasks.

Read `.claude/commands/_approval.md` and run it: the user approves the plan by answering its items, one at a time, in both delivery modes (a `/frg:conduct` runner: its "Conductor Mode"). With the gate result, tell the user in words the plan's path, the supporting documents written, and whether the spec changed since its review (Prerequisites step 2). Once approved, the user runs `/frg:breakdown`.
