# Storage Rules — Specs, Plans, Tasks, and Docs

These rules define how all development artifacts are organized. All commands MUST follow them.

## Directory Structure

```
bugs/
  NNN-short-description.md           # Bug reports (/frg:report-bug or /frg:verify triage)

research/
  YYYY-MM-DD-[topic-slug].md          # Research reports saved before Forge 1.39.0 (still accepted by /frg:specify)

audits/
  YYYY-MM-DD-audit.md                  # Adversarial codebase audits (/frg:audit) — periodic, dated, not auto-committed
  .gitignore                           # Auto-created on first /frg:audit run (excludes .tmp-* files)
  .gitattributes                       # register/*.md merge=union (created with the register)
  register/<id>.md                     # Findings register: one new-code Critical or High finding per file, an append-only
                                       # log of sightings; kept by scripts/forge/audit-register.py, committed with the report
  register/debt-<hash>.md              # Old-code debt of one source file (counts per audit); never blocks

decompositions/
  YYYY-MM-DD-[slug].md                 # A large intent as a tree of tickets (/frg:decompose) — dated, not auto-committed;
                                       # what the session added, and below each ticket its scope table, the reader's findings
                                       # and the user's approval (written by scripts/forge/decomposition.py), never sent on
  YYYY-MM-DD-evaluation.md             # Sizes and likely paths of a backlog (/frg:evaluate) — dated, not auto-committed

specs/
  <KEY|NNN>-feature-name/          # One directory per feature: PROJ-1305-feature-name or 001-feature-name
    light-plan.md                  # The light path (/frg:light): request, answers, plan, progress and outcome in one file; then only research-report.md, ticket.md, review.md, reviews/ and summary.md
    research-report.md             # What the code says about the request, by the agent scout (/frg:light, /frg:research)
    ticket.md                      # Only for an unclear request: what the user approved, each result with its check and its places (`_ticket-form.md`; /frg:light, /frg:research)
    spec.md                        # Feature specification (/frg:specify)
    history.md                     # Request and the user's answers, word for word (Format 2 specs; /frg:specify, /frg:verify); append-only
    plan.md                        # Technical implementation plan (/frg:plan)
    research.md                    # Research findings (/frg:plan) — optional
    data-model.md                  # Entity definitions (/frg:plan) — optional
    contracts.md                   # API contracts (/frg:plan) — optional
    tasks/                         # Task breakdown (/frg:breakdown)
      README.md                    # Task index: status, dependencies, waves
      001-short-task-title.md      # Individual task files
      002-short-task-title.md
      003-short-task-title.md
    reviews/                       # task-<NNN>.md: code review record per task (scripts/forge/task-review.py);
                                   # accepted.md: what /frg:fix's review accepted (comment-lint false positives, kept copies and suppressions) and which findings it found not true
                                   # and the independent review's findings the user left, with the reason
    review.md                      # Review findings: security, performance, tests (/frg:review)
    verification.md                # Verify report (/frg:verify)
    summary.md                     # Feature summary (/frg:finalize)
    gates/                         # Independent gate reports: spec-gate.md, plan-gate-<lens>.md, breakdown-gate.md;
                                   # breakdown-check.txt (scripts/forge/check-breakdown.py);
                                   # approval: <spec|plan>-reader.md, -items.md and .asked.md (`_approval.md`)
    escapes.md                     # Escape analysis (/frg:finalize): every defect, the gate that should have caught it
    runs/                          # Run reports of conductor runners (autonomous mode only): <phase>[-task-NNN | -W<n> | -<n>].md

docs/
  overview.md                      # What the product does and its areas
  architecture.md                  # What holds across areas: layers, boundaries, shared types
  features/                        # One file per area of behaviour
    [feature-name].md
  api/                             # API docs (one file per resource/domain)
    [resource-name].md
  guides/                          # Repeated procedures
    [topic].md
```

## Naming Rules

### Feature Directories
- **Format**: `<KEY|NNN>-feature-name`. `<KEY|NNN>` is the feature's ticket key when it has one, in the form "The key in names" gives (`PROJ-1305-user-report`, `GH-123-user-report`); otherwise a zero-padded sequential number (`001-user-auth`). Every `<KEY|NNN>` in the commands means this.
- **The ticket**: the key of the request (the arguments, or the roadmap row in autonomous mode), matched with `ISSUE_KEY_PATTERN` from `.claude/project-config.json` when it is set and `ISSUE_TRACKER` is not `none`. A match that names a standard, an algorithm or an encoding (`SHA-256`, `UTF-8`, `ISO-8601`), that the tracker does not know, that only names a built feature to rework, or that stands only inside a file the request names or in its path, is not a key. One feature has exactly one ticket: when the request holds several keys, ask which one names the feature; a remediation request (`/frg:specify` 0.4) takes the first issue it names, unasked. **Autonomous mode** (`_autonomous-mode.md`, point `ticket`): for any other request never chosen: return `blocked (user gate ticket)` with the keys found, before creating anything. No key: the number form.
- **The key in names**: in directory and branch names a GitHub key `#123` is written `GH-123` (`specs/GH-123-user-report/`): a `#` in a path starts a shell comment. Every other key is written as the tracker writes it. Text keeps the tracker's form (`#123` in a spec, a commit message, a PR description).
- **The spec branch** is `spec/<directory name>`.
- **Created by** `/frg:light`, or by `/frg:research` when it saves its report. An existing directory of the same ticket (its name starts with `<KEY>-` in the form above, or, for a directory made before 1.47.0, with the GitHub key as written: `#123-`) is that feature: reuse it, unless it is finished (a `summary.md`): then a new request gets a directory of its own beside it, with another feature name, and names the old one in its request.
- Existing directories keep their names; both forms are valid everywhere.
- Feature name part: lowercase kebab-case, 2-4 words

### Task Files
- **Format**: `NNN-short-task-title.md` where NNN is a zero-padded sequential number within the feature
- Numbers are sequential within the feature: 001, 002, 003...
- Title part: lowercase kebab-case, concise description of the task
- Examples: `001-define-types.md`, `002-create-repository.md`, `003-build-form-component.md`

### How to Determine Next Feature Number (features without a ticket)
1. List all directories in `specs/`
2. Extract the highest NNN prefix (ticket-named directories do not count)
3. Next feature = highest + 1 (or 001 if empty)

## Feature Size

The net of `/frg:specify` for a request that came through too large. Before that the way is chosen while the task is formed (`_task-forming.md` section 3), with the same record. No word limits, no hard stop: a signal leads to one question.

| Kind of spec (`**Type**:`) | Signal |
|---|---|
| Feature | `SCOPE_MIN_PARTS` (3) or more parts that can be delivered and checked separately, or more than `SCOPE_MAX_CRITERIA` (20) acceptance criteria |
| Structural | more than `SCOPE_MAX_AREA_ROWS` (15) rows in "Affected Areas" (a row naming many files counts once), or `SCOPE_MIN_LAYERS` (3) or more layers at once (database, API, interface, another module) |

The thresholds are constants in `scripts/forge/spec_lint.py`. The script counts criteria and rows; the agent judges parts and layers.

- **Where**: `/frg:specify`, once the criteria of a `**Format**: 2` spec are written, with `python3 scripts/forge/spec_lint.py scope specs/<KEY|NNN>-*`. A choice already recorded ("The record") is not asked again.
- **The parts**: each command says where its parts come from. A part can be delivered and checked alone: a user can use it and see it work on its own (a document a user can create and save, not only create), never one step of a flow. A behaviour that constrains another (a failure case, a limit, a check, what happens when something is down) is not a part: it joins the part it constrains; any other item that cannot be delivered alone joins the part it builds on, or the earliest part when it builds on none. For a Structural spec whose signal is its layers, the parts are its layers.
- **When a signal fires**: say which, with the numbers. With two or more parts, ask with `AskUserQuestion`: "divide it with `/frg:decompose`", naming the parts, or "keep it whole", each with what it brings and risks. Dividing is (Recommended) when `/frg:decompose` → "When to divide" holds, else keeping it whole; give the reason. The user decides. With fewer than two parts: say so with the signals, record "whole" and go on.
- **Autonomous mode** (`_autonomous-mode.md`, point `scope`), two or more parts: never chosen: return `blocked (user gate scope)` with the signals that fired, their numbers and the options, the (Recommended) mark and its reason kept.
- **Recording the answer**: the options as offered, then the user's answer in the user's words, as a `### Q-N` entry in `history.md`, source `size check` (`_intent-check.md` → "The Request Record").
- **The record** is one line, in the header of the spec or the light plan, or of the report while there is no spec; `/frg:specify` copies it from the report. Without this line nothing is decided:
  - `**Scope**: whole, <reason>`: the request goes on.
  - `**Scope**: divided, <date>, decompositions/<file>.md`: written by `/frg:decompose` alone, once the user has accepted the parts and each ticket is approved or waits for a named decision.
  - `**Scope**: part 1 of <m>`: from before 1.82.0, also when that report's "Split" section holds the answer; the part goes on.
- **"Divide"** decides nothing yet. `/frg:specify` stops before its gate, and `/frg:decompose specs/<directory>` starts with everything found and answered there as its input; an autonomous runner commits and returns `done` with that command as `next:`, and the conductor starts it. The parts accepted, each ticket approved or waiting for a named decision: divided. Kept whole, cancelled or one part only: it writes `whole` with that reason, and the work goes on where it stopped (cancelled: when the user takes it up again).
- **A divided item is finished here; its parts are the work.** No command goes on with it: name the file and its parts, and stop (an autonomous runner returns `blocked (divided: <file>)`). A request for one of its parts is that part's own work. Only the user takes a division back: the line then says `whole`.

## Task File Format

Each task file (`specs/<KEY|NNN>-feature/tasks/NNN-title.md`) contains:

```markdown
# Task NNN: [Title]

**Feature**: [feature directory name]
**Agent**: [assigned agent name]
**Status**: Pending | In Progress | Complete
**Depends on**: [task numbers] or None
**Spec criteria**: AC-[numbers], or none (<the plan item it serves>)
**Decisions**: DEC-[numbers] or None
**Review checkpoint**: Yes/No
**Context docs**: [doc file paths, each with the sections the task needs: `docs/features/auth.md` (Contracts, Rules)] or None
**Reuse**: [plan Reuse Map rows: `reuse <X> at <path>` / `extend <X> at <path>` / `new <X> (registry row: <concept>)`; `fixes #n in <paths>` (no issue tracker: `fixes T1 in <paths>`)] or none (no new symbol)

## Files

| File | Action | Description |
|------|--------|-------------|
| [path] | Create/Modify | [what changes] |

## Description

[What this task changes and why]

## Change Details

- In `path/to/file.ts`:
  - [specific change]
- In `path/to/other.ts`:
  - [specific change]

## Contracts

### Expects (checked before execution)
- [precondition: what is true in the codebase after the tasks that run before this one]

### Produces (checked after execution)
- [postcondition: what must be true in the codebase after this task completes]

## Done When

- [ ] [Testable condition specific to this task]
- [ ] [Another task-specific condition]
- [ ] No debug artifacts (console.log, debugger, etc.) in changed files
- [ ] Type checker passes on changed files (see Type Check Command in CLAUDE.md)
- [ ] Linter passes on changed files (see Lint Command in CLAUDE.md)
- [ ] No new secrets or credentials in code

## Completion Notes

[Filled in by /frg:implement after completion]
**Completed**: [date/time]
**Files changed**: [actual files]
**Contract**: Expects [X/Y verified] | Produces [X/Y verified]
**Reuse checks**: [the agent's `Reuse check:` lines, one per new exported symbol, or "none"]
**Suppressions**: [the agents' `Suppression:` lines, or "none"]
**Not tested**: [the task's and the agents' `Not tested:` lines, or "none"]
**Docs**: [the agents' `Docs:` lines]
**Notes**: [as `.claude/commands/_writing.md` → "Tasks" says]
```

## Task Index Format

`/frg:breakdown` writes `specs/<KEY|NNN>-feature/tasks/README.md` with `**Status**: Draft`; its approval sets `Approved` and adds the approval line under the header, a rejection sets `Rejected`. A README with no `**Status**:` header line (a breakdown from before 1.70.8) counts as Approved.

````markdown
# Tasks: [Feature Name]

**Spec**: [path to spec.md]
**Plan**: [path to plan.md]
**Status**: Draft
**Generated**: [date and time]
**Total tasks**: [count]

## Dependency Graph

```
001 (types) ──→ 002 (core) ──→ 004 (UI)
             ──→ 003 (core) ──→ 004 (UI)
                             ──→ 005 (cleanup)
```

## Task Index

| # | Title | Agent | Depends on | Status |
|---|-------|-------|-----------|--------|
| 001 | [title] | [agent] | None | Pending |
| 002 | [title] | [agent] | 001 | Pending |
| ... | ... | ... | ... | ... |

## Waves

| Wave | Tasks | Why it ends here |
|------|-------|------------------|
| W1 | 001–003 | [fan-in at 004 / large task / 4 tasks / checkpoint at 004] |
| W2 | 004–005 | [...] |

Run a wave with `/frg:implement W1`. The batch gate (full build + full test suite) runs once at the end of each wave.

## Risk Assessment

| Task | Risk | Reason |
|------|------|--------|
| 001 | Low/Med/High | [why] |

## Review Checkpoints

| Before Task | Reason | What to Review |
|-------------|--------|----------------|
| [NNN] | [convergence / layer crossing / high risk] | [what to verify before proceeding] |
````

## File Lifecycle

```
/frg:light    → creates specs/<KEY|NNN>-name/ with light-plan.md, research-report.md and its spec branch; writes review.md, reviews/accepted.md and summary.md there, docs/, and squashes its commits
/frg:research  → forms the task with the user on its report (`/frg:specify` needs it), creates specs/<KEY|NNN>-name/ and its spec branch and commits specs/<KEY|NNN>-name/research-report.md
/frg:specify  → creates specs/<KEY|NNN>-name/spec.md (+ gates/spec-gate.md, spec-reader.md, spec-items.md; history.md for a Format 2 spec)
/frg:plan     → creates specs/<KEY|NNN>-name/plan.md (+ research.md, data-model.md, contracts.md if needed; gates/plan-gate-<lens>.md, plan-reader.md, plan-items.md)
/frg:breakdown    → creates specs/<KEY|NNN>-name/tasks/README.md, 001-xxx.md, 002-xxx.md, ... (+ gates/breakdown-check.txt, breakdown-gate.md)
/frg:implement → updates the task file (status, completion notes) and its row in tasks/README.md; writes reviews/task-<NNN>.md
/frg:review   → creates specs/<KEY|NNN>-name/review.md (security, performance, test findings)
/frg:verify   → writes and commits specs/<KEY|NNN>-name/verification.md (the verify report); updates and commits spec.md's status and MEMORY.md; appends intent-check answers to the request record (history.md for a Format 2 spec); Phase 9 triage may create bugs/NNN-xxx.md
/frg:finalize  → writes specs/<KEY|NNN>-name/summary.md (PR-ready feature summary, Phase 1.4) and specs/<KEY|NNN>-name/escapes.md and appends learned items to .claude/checklists/; squashes WIP commits, generates feature docs in docs/
/frg:report-bug   → creates bugs/NNN-description.md
/frg:fix      → updates bugs/NNN-description.md status to Fixed (each bug file it was given)
/frg:audit    → creates audits/YYYY-MM-DD-audit.md (dated, not overwritten; standalone, not in workflow chain); broad mode updates audits/register/
/frg:decompose    → creates decompositions/YYYY-MM-DD-<slug>.md (not committed); each ticket approved by itself; with a tracker, creates the issues and their links after confirmation
/frg:evaluate     → creates decompositions/YYYY-MM-DD-evaluation.md (not committed; standalone, not in workflow chain); changes nothing in the tracker
/frg:conduct  → autonomous mode only: runs the commands above as subagents; keeps the local ledger .claude/delivery-status.md (never committed); each runner writes specs/<KEY|NNN>-name/runs/<phase>.md
```

## Status Tracking

### Spec Status (in spec.md header)
- `Draft` — initial creation, not yet approved
- `Approved` — user approved, ready for /frg:plan
- `In Progress` — a change spec (`**Type**: change`, from before 1.82.0) that `/frg:fix` has built and `/frg:verify` has not yet accepted; the spec of a feature with tasks stays `Approved` until then, and its task index shows the progress
- `Complete` — all acceptance criteria verified

### Light Plan Status (in light-plan.md header)
- `Open` — being read, asked or planned; `Approved by user (<date>)` — may be built; `Complete` — reviewed and closed, never written over; `Declined (<date>): <reason>` — the user said no; `Full path (<date>)` — `/frg:research` took it over. What follows from each: `.claude/commands/_door.md`. The `**Next**:` line names the step

### Plan Status (in plan.md header)
- `Draft` — written or rewritten by /frg:plan, not yet approved
- `Approved` — user approved, ready for /frg:breakdown

### Task Index Status (in tasks/README.md header)
- `Draft` — written by /frg:breakdown, not yet approved
- `Approved` — approved, ready for /frg:implement (no `**Status**:` header line: a breakdown from before 1.70.8, treated as Approved)
- `Rejected` — rejected at approval; /frg:implement refuses it, /frg:breakdown writes a new one

### Task Status (in each task file header)
- `Pending` — not yet started
- `In Progress` — built, but the batch gate over it failed (`Batch gate failed` in its Completion Notes); the next run repeats the gate, not the task
- `Complete` — done and verified

## Labels

The ids that specs, plans, tasks and gate reports define and cite.

| Label | Meaning | Numbered |
|---|---|---|
| `AC-3` | acceptance criterion | in the spec |
| `DEC-2` | decision | one sequence per feature: the spec's Decisions section starts it; the rows of the plan's "Key Design Decisions" table continue it; tasks cite it |
| `Q-1` | question for the user, open or answered | one sequence per feature |
| `RISK-1` | risk | the spec's Risks table; the plan continues it when it adds one |
| `REV-1` | finding of `/frg:review` | one sequence in the feature's `review.md`; a finding keeps its id over the reruns |
| `R-1` | rule of the project | one sequence in `constitution.md` (its "Rule Tags" shows the form); ids of another shape that stand there stay |
| `CRIT-1`, `WARN-1`, `NOTE-1` | gate finding: critical, warning, note | in each gate file |
| `[spec-007]`, `[spec-PROJ-123]` | spec tag in a test title, `AC-3 [spec-007]: …` | the number or ticket key that starts the feature's directory name |

- **Defining a label**: a list item that opens with the bold id (`- **DEC-1** <title>: <text>`), a heading that opens with the id (`### Q-1 <question>`), or the first cell of a table row.
- **Gate files** use the sections `## Critical`, `## Warning`, `## Note`; the one-line count a gate returns is `C<n> W<n> N<n>`. A gate file keeps the id form it was started with: an older one keeps its `C-1`, `W-1`, `S-1` ids, `## Suggestion` and `S<n>`, and the scripts accept both forms.
- **Other names stay as they are**: task 003; wave `W2` (`/frg:implement W2`); tickets as the tracker writes them.
- **Forge's machine ids stay inside files** and are never shown to the user without words: checklist ids (`SG-26`), lint codes (`B3-9`, `C1`), escape ids (`E<n>`), audit theme and finding ids (`T1`, `F-3`), STOP numbers, the `**Gate**:` count line.
- **Standard names** (`UTF-8`, `S3`, `EC2`) are not labels.
- **Citing an old document**: a new document cites an old document's label only with its source: "spec 001 D-3".
- **Nothing else** shaped like a label (capitals, an optional hyphen, then digits: `KD-2`, `D1`, `OQ-3`) is used.

## Cross-Referencing

- Every plan.md MUST reference its spec
- Every task file MUST reference which acceptance criteria (AC-N) it addresses, or `none (<plan item>)` for a task no criterion needs (a seam, a theme fix, a machine check)
- Task dependencies reference other task numbers within the same feature
- The /frg:verify command reads the spec and all task files to cross-check

## Documentation Rules

- **Structure**: every document has the same header and sections, defined in `.claude/commands/_project-docs.md` with the rules for writing one. A document without that header is in free form (written by hand or by an older Forge); it stays valid, and `/frg:refresh-docs --convert` rewrites it after asking.
- **Finding one**: `python3 scripts/forge/project-docs.py index` prints what each document covers; with `--for <paths>`, only the documents of those files.
- **Placing one**: the document of an area mirrors the place of its code; `python3 scripts/forge/project-docs.py place <source paths>` prints it. With `DOCS_LAYOUT` in `.claude/project-config.json`, every Forge text that names `docs/architecture.md`, `docs/overview.md`, `docs/api/` or `docs/guides/` means the place that `project-docs.py places` prints.
- **When docs are updated**: at `/frg:finalize`, for the whole feature, from its spec, plan and changed files; also at the end of a `/frg:fix` that belongs to no feature still being built, on `/frg:onboard` and on `/frg:refresh-docs`. Internal refactoring, a fix that restores the described behaviour and test-only changes are skipped.
- **Run files**: `.docs-run/` at the project root holds the plan and the reports of an unfinished batched run of `/frg:onboard` or `/frg:refresh-docs` (`.claude/commands/_docs-run.md`). It is never committed, and only that run deletes it or a user who starts anew.
- **Update before create**: a new file only for an area no document covers, never one per task. A document is moved only when the user agreed.

## Bug Report Rules

### Directory
- Location: `bugs/` at project root (parallel to `specs/` and `docs/`)
- Each bug is a single file: `NNN-short-description.md`

### Naming
- **Format**: `NNN-short-description.md` where NNN is a zero-padded sequential number
- Scan existing `bugs/` files, in this tree and every other worktree (`git worktree list`), to determine the next number
- Description part: lowercase kebab-case, 2-4 words
- Examples: `001-null-cart-total.md`, `002-missing-auth-check.md`, `003-broken-date-format.md`

### Status Lifecycle
- `Open` — reported, not yet being fixed
- `In Progress` — currently being fixed via `/frg:fix`
- `Fixed` — fix applied and verified, or found not to be a defect (the Fix Notes say so)

### Bug File Format

```markdown
# Bug NNN: [Short Title]

**Status**: Open | In Progress | Fixed
**Severity**: Critical | Warning | Info
**Source**: verify | manual
**Feature**: [spec path, e.g. specs/001-feature/spec.md — or N/A for standalone bugs]
**AC**: [AC-N — or N/A if not tied to an acceptance criterion]
**Reported**: [YYYY-MM-DD]
**Fixed**: [YYYY-MM-DD or empty]

## Description

[What is wrong. Use behavioral description, not line numbers.]

## Expected Behavior

[What should happen — from the spec's acceptance criterion. Omit for manual bugs where this isn't known.]

## Actual Behavior

[What actually happens — from verification evidence or user observation. Omit for manual bugs where this isn't known.]

## File(s)

| File | Detail |
|------|--------|
| [path/to/file.ts] | [area or function — not line numbers, they shift after other fixes] |

## Evidence

[How this was discovered — error message, verification report excerpt, user observation]

## Related Issues

[Other bugs filed in the same batch, if any. Omit if standalone.]
- bugs/NNN-xxx.md — [short title]

## Fix Notes

[Filled in by /frg:fix after resolution — root cause, what was changed, commit reference]
```

**Field notes:**
- `Feature` and `AC` are populated by `/frg:verify`. `/frg:report-bug` sets them to N/A.
- `Expected Behavior` and `Actual Behavior` are populated by `/frg:verify` (from spec + verification evidence). `/frg:report-bug` may omit them if unknown.
- `## Approved Diagnosis`, above Fix Notes: written by `/frg:fix` when the build goes to a new session (`_fix-handover.md`).
- `Related Issues` is populated when multiple bugs are filed in the same batch. Helps `/frg:fix` know what else is being addressed.
- `File(s)` should use area/function references, not line numbers — line numbers shift after other fixes are applied.

### How Bug Files Are Created
- `/frg:verify` Phase 9 — user requests batch bug filing for verification issues
- `/frg:report-bug` — standalone manual bug reporting

### How Bug Files Are Resolved
- `/frg:fix bugs/NNN-xxx.md` — reads the bug file, fixes the issue, updates status to Fixed; several bug files in one run too
- Manual: user can edit the status directly if fixing outside the workflow

## Constitution and CLAUDE.md

Every run pays for both files, so they change rarely; an ordinary feature changes neither: its business rules go into the documents of their areas.

**`constitution.md`** holds principles a reader applies to code not yet written, never an inventory of what exists. It changes only when:
1. the user decides that a rule is added, changed or dropped (also on `/frg:constitute`);
2. an approved direction contradicts a rule: the user chooses between changing the rule and changing the plan (autonomous mode: STOP 2);
3. a business rule is confirmed, by the user or by a binding source (law, contract), that "Where a Rule Goes" sends here, or whose area has only a document in free form so far;
4. a layer, a technology or a structural decision of the project is replaced;
5. the same defect has escaped in two or more features and no lint rule, type, test or script can catch it: propose the rule to the user.

- **Wording**: always with the user's yes to the exact text. Reword the existing rule instead of adding one beside it; its id stays, and its Enforcement Map row follows.
- **Never for**: a permission for one file; a list of files, functions, tables or types; a record of what a feature did; history, dates, ticket or spec ids; what a tool already checks (the Enforcement Map names the tool); general advice.
- **An ordinary feature seems to need an amendment**: either the rule is too detailed (propose the principle behind it) or the plan breaks it (the user decides).
- **Reason and date** go into the feature's `history.md`, when it has one, and the commit message, not into the constitution.

### Where a Rule Goes

Ask of the sentence, not of its subject, in this order; the first yes decides.
1. Is it true only for now, or not decided yet? It is no rule: the ticket, the spec or the planning source has it.
2. Does it say what exists? It is no rule: the code, `docs/` or the registry has it.
3. Does it say how code is built, placed, named or tested, whatever the product does? `constitution.md`.
4. Would an ordinary next feature add to it, change it or end it? It is a business rule: the Rules section of the document of the area that decides it (`.claude/commands/_project-docs.md`).
5. Would code of an area that does not exist yet break the product by ignoring it? It is an invariant of the product: `constitution.md`, chapter 5.
6. Otherwise it belongs to one area: its document.

That every entry checks the caller's right is an invariant; who has which right is a business rule.

- **The area has no document, or no code yet**: the rule stands in the spec or the light plan that agrees it, and the close writes the document together with the code. Agreed before any ticket: the planning source. No empty document, and not the constitution. A document in free form gives its rules to no agent: until it is converted (`/frg:refresh-docs --convert`), a confirmed rule of its area stands in `constitution.md`, chapter 5.
- **A business rule that stands in `constitution.md`** (older projects have many in chapter 5) stays there and binds as before. It changes or ends where it stands, with the user's yes to the words; it is not carried into a document on the way. A new rule beside it goes into its document.
- **How one changes**: `.claude/commands/_writing.md` → "Business Rules".

**`CLAUDE.md`** holds the facts that only this project knows and every session needs. It changes only when:
1. such a fact changed: the name, the stack, a build, test, lint or type-check command, the source root, the top-level structure (`.claude/project-config.json` gets the same value where it has the key);
2. a placeholder left for "after scaffolding" can be filled (`/frg:finalize`);
3. `/frg:setup-wizard` runs again, or `update.sh` merges a change of its template (Forge's rules are not in it: they are in `.claude/rules/forge.md`);
4. the user asks for it.

The team's rules for every AI tool stay in `AGENTS.md`, and `CLAUDE.md` imports that file (`@AGENTS.md`): beside a `CLAUDE.md`, Claude Code does not read it by itself. `python3 scripts/forge/agents-md.py` names each one that no session gets.

Never for: a lesson (`MEMORY.md`), a code rule (`constitution.md`), how Forge works (`.claude/rules/forge.md`), a process rule (below), a feature's result or history (`specs/`, `docs/`).

**`.claude/rules/`** reaches every session and most agents as `CLAUDE.md` does, so it is paid for in the same way.
- `forge.md` belongs to Forge: `update.sh` replaces it, nobody edits it.
- A process rule of the project's own (how work runs here, not how code is written) goes, when the user asks for it, into a file of its own there, `.claude/rules/<topic>.md`; `update.sh` never touches that file. It adds to Forge's rules. Where it departs from one, it names the rule it replaces: Claude may follow either of two rules that contradict each other.
- A rule for some files only starts with `paths:` frontmatter and loads when such a file is read or edited.

## Memory Entry Rules

`.claude/memory/MEMORY.md` is read by most commands and many agents, so every byte in it is paid on every read. Commands that append to it follow these rules.

- **Format**: `- **[AREA]**: [observation] _(Feature <KEY|NNN> / Task N, YYYY-MM-DD)_`. Use `Bug NNN` in place of `Feature <KEY|NNN> / Task N` when there is no feature.
- **Tool-bound entries** start with the tool and the version they were observed on, e.g. `- **Forms**: Vue 3.5.13: ...`. After an upgrade, the version shows the entry may be stale.
- **Search before appending**: look for an entry on the same area and subject.
  - If the new observation corrects or supersedes it, rewrite that entry in place, with a new date. Never append a separate "Correction:" entry next to the old one.
  - If it repeats it, do not add it.
- **No standing rules**: memory holds lessons, pitfalls and quirks. A rule that every run must follow is proposed to the user, when "Constitution and CLAUDE.md" allows it.
- **Size budget**: 25 KB. If the file is over budget after the append, say so in the command's final report: `MEMORY.md is N KB (budget 25 KB) — consolidate: merge duplicates, fold corrections, take standing rules to the user`. Do not consolidate it unasked.

## Checklist Rules

- **Location**: `.claude/checklists/{spec-gate,plan-gate,breakdown-gate,task-review,test-lens}.md`. Installed once, then project-owned: `update.sh` restores a missing one, and brings an item or header line up to date only when its text is still the template's; an item the project wrote or changed is never touched.
- **Switch**: the header line `**Gate**: on | off`. `off` skips that gate (`.claude/commands/_independent-gate.md`) or that review input.
- **Item format**: `- **<ID>** <check, worded as a check> — <origin>[; <origin>…]`. Ids are never reused. New items take the next free id below 900: `update.sh` puts a Forge item whose number the project has given to its own item into the 900s, and `.claude/checklists/.delivered` records which one it is.
- **Origins**: `seed` / `field` (shipped with Forge), `escape <KEY|NNN>/E<n>` (`/frg:finalize` learning step), `audit YYYY-MM-DD/<theme>` (`/frg:audit`). A new escape that an existing item covers adds its origin to that item.

## Cleanup Rules

- Do NOT delete feature directories after completion — they serve as documentation
- Do NOT modify completed specs unless explicitly asked
- Task files are permanent records of what was done and why