# Feature flow, part 1: from a request to approved tasks

This page explains the first half of building a feature with Forge: how a request becomes a researched, specified, planned and broken-down piece of work that you have approved. The second half (building, reviewing, verifying and finishing) is in [feature-flow-build-to-finish.md](feature-flow-build-to-finish.md).

## The flow at a glance

```
 request: "add CSV export to the orders page" (ticket PROJ-123)
    │
    ▼
 /frg:research ── report in the console ── size check ── save it? ─► specs/PROJ-123-csv-export/research-report.md
    │                                                    + branch spec/PROJ-123-csv-export
    ▼
 /frg:specify ── prior art ── small change? ──yes, change spec──► /frg:fix builds it (no plan, no tasks)
    │                         │ no
    │                         ▼
    │        questions to you ── spec.md ── size check (divide?)
    ▼
 spec-gate: a fresh reviewer checks spec.md against a checklist; Claude fixes what it finds
    ▼
 YOU approve the spec: read the reader's version, answer the items one at a time
    ▼
 /frg:plan ── design questions to you ── plan.md (+ research.md, data-model.md, contracts.md)
    ▼
 plan-gate: three fresh reviewers (architect, security, QA) in parallel; fix loop
    ▼
 YOU approve the plan: reader's version + items, one at a time
    ▼
 /frg:breakdown ── tasks/001-….md … + tasks/README.md (dependencies, waves, review checkpoints)
    ▼
 breakdown-gate: a fresh reviewer checks the tasks; fix loop
    ▼
 YOU approve the tasks ──► /frg:implement (part 2)
```

Each command stops at a **HARD GATE**: nothing moves to the next command until you approve. Before three of those stops an **independent gate** runs: a reviewer that did not write the document checks it first, so you approve against an outside finding list rather than the author's own opinion of its work.

## The feature directory and its branch

Everything a feature produces lives in one directory under `specs/`, and work happens on a matching branch.

**Name.** The directory is `<KEY|NNN>-feature-name`. When the request carries a ticket key (matched with `ISSUE_KEY_PATTERN` from `.claude/project-config.json`, when an issue tracker is set; a name such as `SHA-256` or `UTF-8` that the pattern also matches is not a key), the key comes first: `specs/PROJ-123-csv-export/`. Without a key, Forge takes the highest number already used in `specs/` plus one: `specs/007-csv-export/`. The name part is 2–4 words in lowercase kebab-case. A GitHub key `#123` is written `GH-123` in directory and branch names, because `#` starts a comment in a shell; in text (specs, commit messages) it keeps its `#123` form.

**One ticket, one feature.** If the request holds several ticket keys, Forge asks which one names the feature; a request to fix audit themes takes the first issue it names, without a question. If a directory for the same ticket already exists, it is reused instead of creating a second one.

**Branch.** The spec branch is always `spec/<directory name>`, so branch and directory share a name. `/frg:research` creates both when you save its report.

**What ends up in the directory** during this half of the flow:

| File | Written by | What it is |
|------|-----------|------------|
| `research-report.md` | `/frg:research` (when saved) | What already exists for the request |
| `spec.md` | `/frg:specify` | What must be built: acceptance criteria, scope, decisions |
| `history.md` | `/frg:specify`, later `/frg:verify` | Your request and every answer you gave, word for word; only appended to |
| `plan.md` | `/frg:plan` | How it will be built |
| `research.md`, `data-model.md`, `contracts.md` | `/frg:plan`, only when needed | External research, data entities, API contracts |
| `tasks/README.md`, `tasks/NNN-*.md` | `/frg:breakdown` | The task index and one file per task |
| `gates/` | the gates and approvals | Gate reports, reader's versions, approval items, check outputs |

Source: `.claude/storage-rules.md` ("Feature Directories", "File Lifecycle")

## /frg:research: find what already exists

`/frg:research "topic"` is the first step of every spec, because its search is what stops a new spec from re-implementing something that is already there. Its job is narrow: find all the code a request touches, and report what exists and which points such work leaves open. It deliberately **decides nothing**. It gives no recommendation, no "reuse this", no preferred approach (the one exception is which split of a too-large request to take first); `/frg:specify` decides what must be done and `/frg:plan` decides how.

**Where it stops at once.** In a directory with no git commit, and in a project whose constitution `/frg:constitute` has never filled in: no spec could follow.

**What it reads first.** The constitution, project memory, `CLAUDE.md`, `docs/architecture.md` and the documents whose index line touches the request (`project-docs.py index`); then your request, word for word, and a file it names (a bug file, an audit report). It settles the ticket. Then it checks the names of existing `specs/` directories: if a spec already covers the request, it tells you and asks whether to continue or work with that spec (a folder of the same ticket that holds only an earlier research report is not a spec; saving reuses it). When an issue tracker (Jira or GitHub) is configured and the request has a ticket, it reads that issue and folds it into the topic; with several Jira sites and no `JIRA_SITE` it asks which site. It also reads the issues listed in the ticket's "Depends on:" section, at most five, one hop only; those are treated as constraints the work must meet, never as extra scope.

**Audit gate.** Before the search it runs the same [audit gate](other-commands.md#the-audit-gate) check as `/frg:specify`, so a closed gate stops new work before you pay for the research.

**The points of such work.** Before it opens any code, it writes down what work of this kind always brings with it: what has to be set up or change together, the forms it comes in, what is often forgotten (a part succeeds, an action is repeated, the answer never comes), what somebody has to decide. A point is on the list when leaving it out could change the result, the size of the work or what somebody has to arrange. After the search each point is marked: exists in the code, differs from the usual way, missing, or not concerned. What is left open goes into the report's **Open Points**, with what follows from each variant. When the code does it in another way than Claude knows it, the point stays open and names both.

**The investigation.** It starts from the terms of the request and of these points whose code could change the result, adding one whenever the search finds a concept they missed, and searches the code and `docs/`, staying inside the project's search scopes when `.claude/quality-profile.json` defines them. The search covers the code the request's behaviour lives in, its direct callers and callees, and the code a new piece would sit beside or copy. For every concept it finds (a rule, a calculation, a check, a query) it looks for the registered definition and every copy. It also counts **repeated blocks**: the same few statements doing the same logic in several functions of a file the feature will sit next to, with no shared definition. There is no file limit; the search stops when every concept has its definition and copies located, or a "none found" together with the searches that found nothing. For each package the request touches it notes the test runner, whether CI runs its tests, and the lint rules already switched off there. When the request concerns them, it also says what leaving or reloading the page, the end of the session or a sign-out, and build-time variables do today; a topic that does not matter gets one line with the reason. What a document says about a touched file is reported once the code confirms it. These facts may lie outside the search scopes; a later change of such a document marks the report as stale. It then lists which architecture and non-negotiable rules of the constitution apply.

**Web research only on signals.** It searches outside the codebase only when the request involves something the project does not have yet: a new library, a new third-party service, an architectural pattern not present in the code, an unfamiliar technology, or a performance technique that needs benchmarks; and when a claim that a decision will rest on comes from Claude's knowledge and not from the code (a rule of a trade or of law, how an outside service behaves). Such a claim is looked up in the primary source: confirmed, the report cites it; refuted, the point is corrected or dropped; with no source it is marked `unverified`. For a new library or pattern it lists the alternatives a reasonable team would choose here, with facts about each, still without picking one.

**The report** is printed in the console: the request word for word, a summary, existing related code, patterns, a "Definitions and Copies" table, the package checks, page, session and build facts, gaps, the open points, the constitution constraints, and external research when it ran. It records the commit it investigated (`Investigated at`) and the paths it searched, so later commands can tell whether the code has changed since.

**Size check.** After the report it runs the size check (see [Feature size](#feature-size-and-dividing) below), on the items your request lists, or its behaviours when it lists none. When a signal fires you choose between dividing the request with `/frg:decompose` and keeping it whole. Your answer is added to the report as a `## Size` section. "Divide" saves the report without asking again and starts `/frg:decompose specs/<directory>`, which takes over what was found.

**Saving.** It asks: "Save this research as feature `specs/<directory>/`?" It recommends Yes, because `/frg:specify` starts only from a saved report. Yes creates the feature directory, creates or checks out `spec/<directory>` (on a branch that is neither the default nor this feature's, it asks whether to start from the default branch, recommended, or from the current one), writes `research-report.md` and commits it alone (`[WIP] Research: <directory>`). No leaves the report in the console only; you can still ask to save it. After Yes it ends with the next command to paste: `/frg:specify specs/<directory>`.

Its only writes are that report, its directory, its branch and that one commit.

Source: `.claude/commands/frg/research.md`, `.claude/commands/_research-report.md`

## /frg:specify: decide what must be built

`/frg:specify specs/PROJ-123-csv-export` starts from the saved research report and produces `spec.md`: what the feature must do, as numbered acceptance criteria. It says *what*, never *how*.

### Before any writing

**The research report.** Every new spec needs a finished one: a feature, a structural or a change spec, a remediation spec from the audit, a ticket from `/frg:decompose`, a bug too large for `/frg:fix`. Finished means that it quotes the request and that its Summary, Codebase Findings and Constitution Constraints are filled in. Given your request instead of a directory, the command looks for the saved report that covers it. When there is none, it stops before it asks or writes anything and prints the `/frg:research` command to run. A feature that already has a `spec.md` goes on without a report.

**Branch.** It takes the default branch from the config (`DEFAULT_BRANCH`), detecting it only when the key is missing, and checks out the feature's spec branch. When you are on the branch of a feature that has a spec and describe something in words, it asks whether you are revising that spec; for a new feature, it needs that feature's report.

**Audit gate.** The check of `/frg:research` runs again, since time has passed. When the project uses an audit gate (`auditGate` in the quality profile), a script checks whether a periodic `/frg:audit` is due or blocking issues are open. If it is blocked, you choose: run `/frg:audit` first, or start anyway, and your reason is written into the spec header. Where the project runs `check-pr` in CI, a spec started anyway fails it until the gate opens; the question says so. With `auditGate.mode: advisory`, the reasons are printed and no spec is refused. The gate's rules are in [other commands](other-commands.md#the-audit-gate).

**Reading.** It reads the constitution (and stops if `/frg:constitute` has never filled it in), memory, `CLAUDE.md`, `docs/architecture.md` and the documents related to the request, picked from the docs index. It checks that the research report is still fresh: it compares the investigated commit with the current integration branch on the scoped paths. If anything there changed, the report's findings are not used (its request still is), and you are asked to re-run `/frg:research` (a conductor runner notes it and goes on with the request alone).

**Prior art.** Before asking you anything, it checks whether the product already does this, or something that overlaps or contradicts it. It picks the candidates the request needs, extends or may contradict (from the research report, the feature docs and a search), reads only those, and records each in the spec's "Prior art" section with a decision: reuse the behaviour, extend it, build new, or unrelated after reading. This exists because a spec that re-specifies an existing capability as new, or contradicts it without saying so, is one of the defects Forge is built to prevent.

### The small-change offer

Right after prior art, `/frg:specify` checks whether the request is small enough to skip planning. The signal holds only when all five facts hold:

1. at most 5 source files change (tests, docs, generated and locale files not counted);
2. no new source file;
3. no new table, endpoint or dependency;
4. it changes existing behaviour and adds no new page, screen, flow or entity;
5. at most two layers change (database, API, interface, another module).

When it holds, you see the five facts with their numbers and the files by path, and choose between **a change spec, built by `/frg:fix`** (recommended) and **a full spec**. A change spec is short: its Current State quotes the code as it is now, its criteria say how it should be after, and it lists the files. It has no independent gate, no `/frg:plan`, no `/frg:breakdown` and no size check. Once you approve it, you run `/frg:fix specs/<directory>`, then `/frg:review`, `/frg:verify` and `/frg:finalize` as for any spec. When the signal does not hold, nothing is asked. Your choice is recorded in `history.md`.

The spec's type is set here too, before any question: feature, structural or change (the table below). When it is unclear you are asked; a conductor runner picks structural only when the request names no behaviour change. Once the criteria are written, a structural spec whose criteria change behaviour becomes a feature spec, or is split.

Source: `.claude/commands/_specify-checks.md` ("Small Change"), `.claude/commands/frg/specify.md` (Phase 1.6)

### Questions to you

`/frg:specify` asks you every **decision point**: a choice that would change an acceptance criterion, an Out of Scope line or a decision. It does not ask about *how* to build (placement, timing, retries, storage model, dependencies, test seams); those belong to `/frg:plan`, and no choice is asked by both. Where a topic is shared, the split is by what the user observes: `/frg:specify` asks whether you accept a duplicate result or what status code you see; `/frg:plan` decides the retry count or the error body shape.

A choice is **not asked** when a source already settles it by naming the case: your request and earlier answers, the constitution and `CLAUDE.md`, a fresh research report, or an existing convention applied to a new instance of itself (for example the wording pattern of one more error message, though not what a message for a new case names). Facts about the code are read, not asked.

A business rule that only the code states (a limit, a condition, a calculation, a permission) is used as it stands and marked `from code, not confirmed`, with its place: you see it at approval and can correct it. It is asked only when the code contradicts itself, when a document, an answer, the constitution or an open point contradicts it, or when your request needs another outcome and leaves open which. It never answers what the user sees after a lost answer or a repeated action: that is asked.

Everything else is scanned in eight categories, in order: scope; existing behaviour the feature reaches and would change; inputs and defaults; what is counted and shown; empty and failing results; order, repeats and restarts; output format; compatibility with existing consumers. The Open Points of the research report go through the same scan. Each is asked, assumed when only one outcome keeps the data and the requested behaviour intact (you see it at approval as "assumed, not asked"), put out of scope, or left to the plan; none becomes a requirement by itself, and some are never assumed: what you see or lose when an answer is lost, data stored twice, what only you can know or arrange (an account, a contract, an access), and anything marked `unverified`. Before the first round you see the scan (open points, the settled points that change a criterion, each with its source, and how each Open Point ended).

Questions come in rounds of up to four, with the recommended option first and one sentence per option on what it changes. You are never asked whether you know a domain or one of its rules: the question says what follows from each option and names its source, or says `unverified`. Additions your request neither names nor needs (a status field, a list screen) are not asked. There is no cap on rounds; the sources are the filter. Questions found later, while analysing code or drafting criteria, are asked the same way before the spec is saved, never silently picked. Four details worth knowing:

- **One number, not a range.** A limit you observe is always one number. If your answer leaves a number open ("a few retries"), Forge picks one inside your words, records it as a decision citing your answer, and shows it to you at approval. A word with no quantity ("later") is asked instead, and so is what a limit counts from.
- **A value only you know** (an address, an account, the name of a key in each environment) never gets a default, not even "empty", and no option is recommended. You type it, say that it is not known yet, or leave it out of scope. Not known yet: it stays an Open Question, the criterion names it, and you are asked again at the approval. When you still do not know it, the work goes on: the value becomes a required setting whose absence is an error at start, nothing is invented, and `/frg:finalize` lists it in the summary and the pull request. Only when the code cannot be written without it does the plan ask again, and the breakdown stops until you give it or leave the part out with `/frg:specify`.
- **A write whose result is unknown.** A network error or a time limit can come after the server has accepted a save, a payment or a deletion. You are asked what the user sees then, once per kind of write. Recommended is a neutral state, with the state read again, instead of rolling back something that may have happened. The question also covers what is left after a reload or leaving the page, where a second try could store the same thing twice. A request that only says "on an error, roll back" does not answer this. `/frg:plan` decides how the state is read again.
- **Every question and answer** goes word for word into `history.md`. The spec then reflects each answer as a criterion, an Out of Scope line or a decision.

Source: `.claude/commands/_specify-checks.md` ("Decision Points"), `.claude/commands/_intent-check.md` ("The Request Record")

### The spec itself

After a codebase analysis (guided by the docs when they exist, then the code, its dependencies and the pitfalls memory records; for a new project, by the constitution's scaffolding guide), the spec is written. There are three kinds:

| Type | When | What changes downstream |
|------|------|-------------------------|
| **feature** | everything that is not one of the other two | the full flow |
| **structural** | preserves behaviour: extracts a single definition, adds a seam or a machine check | criteria are invariants with the check that proves them (one definition of a concept; a ratchet lowered from n to m; existing tests pass unchanged); the plan-gate runs only the architect lens (plus security when access control is touched); no breakdown-gate |
| **change** | you chose it at the small-change offer | no gate, no plan, no breakdown; built by `/frg:fix` |

A new spec has these sections: a plain summary for people (no ids or paths), Current State with `file:line` facts, Prior art, behaviour groups each followed by acceptance criteria (`AC-1`, `AC-2`, …), Affected Areas, Out of Scope, Technical Constraints, Decisions (`DEC-1` …, each with one sentence of why), Open Questions and Risks. Open Questions stay open only if you choose so, or when they wait for a value only you know. Every criterion must be testable ("the modal closes after a successful save", not "improved UX"). A spec that already exists is edited in place and keeps its older format.

Source: `.claude/commands/frg/specify.md`, `.claude/commands/_writing.md` ("Specs")

### Feature size and dividing

A request that is too large should be noticed before any path starts. The size check is the net for one that was not. There are no word limits and no hard stop; there is a **signal**:

| Spec type | The signal fires when |
|-----------|----------------------|
| feature | 3 or more parts that can be delivered and checked separately, or more than 20 acceptance criteria |
| structural | more than 15 rows in Affected Areas, or 3 or more layers at once |
| change | never (it already passed the small-change check) |

A script counts criteria and rows (`spec_lint.py scope`); Claude judges parts and layers. `/frg:research` runs the check on its estimate after showing its report; `/frg:specify` runs it once the criteria are written. A part is something you can use and see work on its own (a document you can create and save, not only create); a failure case, a limit or a check joins the part it constrains.

When a signal fires you see which, with the numbers, and choose: divide with `/frg:decompose`, or keep it whole. Dividing is recommended when the work does not fit into one session or its parts wait for different things outside. Keeping it whole is a normal answer. With fewer than two parts there is nothing to divide and you are only told the numbers. "Divide" starts `/frg:decompose` from the report, the spec and your answers. The request counts as divided only once you accept the parts (`**Scope**: divided` in the spec or the report). From then on it is finished here and its parts are the work: research, specify and the conductor name the parts and stop. When you keep it whole, cancel or there is only one part, that is recorded (`**Scope**: whole`) and the work goes on where it stopped. A choice already recorded is not asked again. Reports and specs from before 1.82.0 may still cover one part of a split (`**This part**:`, `**Scope**: part 1 of <m>`); they go on as they are.

Source: `.claude/storage-rules.md` ("Feature Size")

### Gate and approval

The spec then goes through the spec-gate (see [Independent gates](#independent-gates)) and the approval dialog (see [How you approve](#how-you-approve-a-spec-or-a-plan)). At approval you are also told the spec's summary and every value Forge picked inside one of your answers (with the answer it came from). Once approved, the next command is `/frg:plan` (for a change spec, `/frg:fix`).

Source: `.claude/commands/frg/specify.md` (Phases 4.5 and 5)

## /frg:plan: decide how to build it

With no argument it takes the feature of the checked-out `spec/<directory>` branch, otherwise the one approved spec that has no plan yet; with several or none it stops and asks for a name.

`/frg:plan specs/<directory>` takes an approved spec and produces `plan.md`. It refuses a spec still in Draft, and a change spec, which has no plan (`/frg:fix` builds it). It also checks the spec's recorded hash and tells you whether the spec changed after its last gate review. A `plan.md` that already exists is written again whole, as a Draft, and goes through the plan-gate and your approval again; the old approval and gate report do not carry over. This is also how a stop from `/frg:breakdown` (a plan gap, a changed spec, a plan with no Build Order) is settled: the re-run answers each point it names.

### Research and design

**Research.** If there is a research report, `/frg:plan` checks it is fresh the same way `/frg:specify` does; a stale one is used only for leads. It reads the relevant source files, then scans for signals that need outside research (a library not in the project, an unconfigured service, an architectural choice with several valid approaches, a performance target, technology new to the project). For each signal it researches with library docs or a web search, compares the alternatives a reasonable team would choose here, and verifies the external limits the plan relies on. Findings go to `research.md`, only for what the research report did not already answer. `research.md` marks one alternative recommended but decides nothing: a choice between valid options is settled by a source that names the case, or asked as an open decision (below).

**Facts from outside.** A fact about a library, a service or a platform that a decision rests on is never taken from memory, also when the thing is already in the project. It is read in the documentation for the installed version or shown by a harmless try, and stands in the plan as one line: `Docs: <feature> @ <version> - <source> - <what it settles>`. When the source says otherwise, the approach changes. When nothing is found, the line says `unverified` and what goes wrong if the fact is wrong; you see it before you approve.

**Design.** It writes, when needed, `data-model.md` (entities, relationships, validation) and `contracts.md` (each endpoint's input, output and errors). For existing code it documents only what is new or changed. A type whose shape already exists (a generated type, a shared one) is named or derived from it, never spelled out again. A layer's own type is no copy where the project keeps its layers apart and one place converts between the two types; within one layer the rule holds in full.

**Reuse map.** Every plan has one, whatever the spec type. Each new operation, helper, type or seam gets a row: the search done (by name, signature and meaning), the hits, the registry row it matches, and the decision: reuse, extend, or new with a reason. It starts from the spec's Prior art. The plan also names who owns each use case and derived figure, lists the variation points the spec touches with the seam each goes through, and writes a contract for each new seam. A structural spec additionally gets a "Migration" section: every copy of the concept, the owning module, and the order (machine check first, then the single definition, then consumer migrations, then lowering baselines).

**Copies and hubs.** Two scripts run on the files the plan touches: one lists groups of duplicated code with a copy in those files, the other lists "hub" files that most feature changes edit. If the plan would add a second copy of some logic, it must put a seam task (extract or reuse a shared definition) before the copying task, or explain why it is not really a copy. A hub file edited to register the feature should go through a registration seam, or the plan says why not.

**Open themes touched.** If the last `/frg:audit` left open themes in files this plan touches, the plan must either fix them in place (they become tasks) or defer them with a reason. A deferral holds only once: the next spec that touches the same files fixes it, or you decide.

Source: `.claude/commands/frg/plan.md` (Phases 0–1), `.claude/commands/_plan-checks.md` ("The /frg:research Report", "Existing types"), `.claude/commands/_plan-templates.md`

### Design questions to you

Before writing, `/frg:plan` asks you each design choice that two runs could take two different ways and no source settles: where new behaviour lives, when it runs (in the request, after it, in a background job), whether failures are retried and when they are given up, and what a crash mid-way does, how the state is read again after a write whose result is unknown, shared helper or local code, the storage model, compatibility and error contracts, new dependency or own code, how tests replace an outside service or a clock, and how behaviour across an external boundary is tested for real (the form of the test and a new dev dependency), when no existing suite shows it. The same rules as in `/frg:specify` apply: rounds of up to four, recommended option first, no cap. Values within what the spec allows (a timeout, the pause between retries, a batch size) are not asked; the plan picks them and gives the reason. Neither is the text of a new error message when existing messages give its pattern, nor the test seam when the constitution or an existing test already shows it. A design that works only when a constitution rule changes is asked too, with another design recommended.

Your answers become rows of the plan's Key Design Decisions table, citing you. They hold: a later gate fix that would overturn one comes back to you. On a re-run, rows whose answer came from you are carried into the new plan unchanged while the spec's recorded hash is the same; a changed spec asks them again. If an answer would change what the spec says (a criterion, scope, a new flow), it is not a plan decision: `/frg:plan` stops, lists the answers given so far, and you revise the spec with `/frg:specify` first.

Source: `.claude/commands/_plan-checks.md` ("Open Decisions")

### The plan document

`plan.md` holds a plain summary, the technical context, a constitution compliance check, a layer map, Key Design Decisions (each `DEC-N` continuing the spec's numbering, with the alternatives rejected and why), Outside Facts, File Impact, the Reuse Map, Copies and Hubs, Responsibilities and Variation Points, Seams and Contracts, Open Themes Touched, the Build Order (numbered steps: one logical change each, its files, the new names it exports, what it serves and which earlier steps it needs; `/frg:breakdown` makes each step a task), Runtime, Risk Assessment and Dependencies.

The **Runtime** section exists because failures in production often come from retries and time limits nobody wrote down. For server-side work it has a row per write path (what can run it twice, what a second attempt sees after the first took effect, what redelivers a failed send, who learns of a failure) and a row per entry point (the platform time limit, the worst case, the scale it was computed at; a scale that is only an estimate is a Note when the plan gives its assumption and why it cannot be measured now, nothing contradicts it and the worst case stays under half the limit, else a Warning). A client feature lists, per write, whether the user can trigger it twice, what they see when it fails, or hangs with no time limit, and, when the result is unknown, what they see until the state is read again and how that happens. Rolling back or sending again before that read is a Warning at the gate, unless you chose it. A feature with none of this says "No runtime paths."

**What stays untested.** Below the Build Order the plan lists each behaviour that is left without a test and a guard for a reason, as `Not tested: <behaviour> - <reason>`; a harmless one whose break you would see at once is not listed. You see the list before you approve.

**Proof of each criterion.** The Build Order names, per criterion, the level of its proof. A step whose behaviour crosses an external boundary names its boundary test, the dev dependency, and the manifest and lockfile of the package that holds the test. A criterion is left to a person (`manual`) only with a source: a project rule, your answer, or a search that found no test of that kind. A comment in an old test is no source; without one the test is planned and the implementer tries it, and stops with the error when it cannot be made to run.

Before the gate, `/frg:plan` cross-checks: every criterion has a path in the plan, every new symbol has a reuse row, every touched theme and copy group has a decision, every File Impact file and every criterion is in a Build Order step, and a label check (`spec_lint.py labels`) passes. Then come the plan-gate and the approval dialog; once approved, you run `/frg:breakdown`.

The plan also states, when it has them, what the gate would otherwise have to ask for: every path that can write a store and where the rules hold on it, the bounds of numeric inputs, the write boundary of a command that changes files, caps on shared resources, the shared places the feature must be registered in and the check that notices a missing entry.

Source: `.claude/commands/frg/plan.md` (Phases 2–3), `.claude/commands/_plan-checks.md` ("Runtime", "What the Gate Also Asks")

## How you approve a spec or a plan

A spec or plan is **never self-approved**, not even in autonomous mode. You approve it by answering its items one at a time, after reading a version written for you.

**1. The items** are gathered first, into `gates/<spec|plan>-items.md`. They are what you actually decide:

- **Questions** about reuse: a Reuse Map row that passes over a definition the project has registered. The default is to reuse or extend it.
- **Copy items**: the plan keeps two or more copies of one rule or block. You see both options with their cost (copies now and later, what a change would cost; or where one definition would live and the work to get there). The default follows the *axis of change*: one definition when the copies change together for one reason, separate copies only when each changes for its own reason, with evidence.
- **Anything still open at the gate**: an open Critical finding (default: fix it now), a repeated deferral, any choice recorded as "recommended, not settled (autonomous)" or as yours to make.
- **A value only you know** that is still open. It has no recommended option: you type it, or answer that it is not known yet or is left out.
- **Destructive behaviour** in a spec: anything that deletes, overwrites, unticks or clears what a user entered, or moves money or stock, that you have not already decided. The default is the option that loses no data.
- **Stored data** in a plan: each step that deletes data or changes it with no way back (rows, a column, a table). The question says what is lost and which backup is taken; the default keeps the data. Your answer goes into the plan and the task, and the agent deletes nothing without it.
- **Statements** about the behaviour where a misreading would be costly and no other item asks, each phrased as a fact ending "…: correct?". Only the first round has them, and it always asks something: with no other item, one statement about the behaviour whose misreading would cost most.

Before each round the document is compared with what you were last asked about (`gates/<spec|plan>.asked.md`; in the first round with the version the gate first reviewed; where there is none, you are told that earlier additions were not checked). So it finds what gate fixes and applied answers added; what the first draft itself added is not checked this way. An addition that your own words do not say, or an option a gate fix took, is asked only when it contradicts or changes what you answered or confirmed, changes what is stored, deletes or overwrites stored data or what someone entered, moves money or stock, or changes who has access. In the first round every choice recorded as "recommended, not settled" is still asked. Everything else is named to you in one numbered list, "Chosen without asking you", with the alternative for each and what you would notice then. It stands in the reader's version, and the message that reports the approval repeats it whole; you need not answer, and can change any of them by its number, also later: the approval is then open again, and a task list written since must be made anew (when a task has already started, the change stops and you are told).

Each item stands on its own, with its context, so you can answer without the document open.

**2. The reader's version** (`gates/<spec|plan>-reader.md`) is the whole document rewritten for a person, in the language you write in. Nothing is dropped for being technical; it is explained instead. Nothing is added either. Ids like `AC-3` appear only in brackets after the words they stand for, and there are no `file:line` references. Each decision says what was chosen, what else was possible and why. A spec's version is organised by what a user can do, screen by screen or flow by flow, with a separate list of dangerous actions; a plan's by the shape of the change, what is reused and new, kept copies, decisions, order of work, what stays without a test and why, and risks. A script (`spec_lint.py reader`) checks the reader's version and the items before you see them.

**3. Asking.** You are told the gate result in words, where the reader's version is, and how many items follow. Then each item is one question, the next only after you answer. Statements offer "Correct" and "Not quite" (with a free-text correction). There is no "accept all defaults" shortcut. Nothing changes and nothing new is asked before the last answer of the round; an item that an earlier answer makes pointless is dropped. A round that was interrupted is asked again with its unanswered items, or with new ones when the document was changed since. Every answer goes word for word into `history.md`.

**4. Your answers are the approval.** A correction, an answer other than the document's current choice, or a default that changes the design is a change request: it is applied, the gate re-runs on the changed parts, and a further round asks only what those parts raise. A changed part is the sentence or table cell that changed, not the criterion around it. What you answered or confirmed comes again only when something else changed its text, and your own answer comes back only when it can be read two ways or contradicts the code or another answer. An open Critical comes back until it is closed or you accept it. At the plan, an answer that changes what the spec says (a value for a criterion, or leaving it out) goes to `/frg:specify` first, and the plan is written again. When every item is answered and nothing is pending, the status becomes `Approved` with a line "Approved by user (date): n answers in history.md". A plan row you answered is marked with your answer so it is not asked again.

In a `/frg:conduct` run the conductor asks you these items itself: at once in a task run, or when you resume a feature a roadmap run parked; see [autonomous-mode.md](autonomous-mode.md).

**The task list is approved differently.** `/frg:breakdown` does not use the item dialog: it shows a summary and you approve, ask for changes, or reject (see below). In autonomous mode the task list is self-approved; the spec and plan never are.

Source: `.claude/commands/_approval.md`

## Independent gates

An independent gate is a review by someone other than the author, run right before the spec, plan or task list is shown to you. A **fresh agent**, with none of the author's context, reads the primary sources (the document, `CLAUDE.md`, the constitution, the docs and the actual source files it names) and works through a checklist adversarially. You still approve; the gate gives you a finding list that does not come from the author.

| Gate | Runs in | Reviewer | Model |
|------|---------|----------|-------|
| spec-gate | `/frg:specify` | `spec-reviewer`, one of [Forge's own agents](agents.md#forges-own-agents) | a different model from your session where possible (Sonnet if you run Opus, and the reverse); the difference is the point |
| plan-gate | `/frg:plan` | three lenses in parallel: `architect`, `security-reviewer`, `qa-engineer` | the architect lens uses `MODEL_ARCHITECT_LENS` from `project-config.json` (default: the `MODEL_DO` value); the other two keep their own model |
| breakdown-gate | `/frg:breakdown` | `spec-reviewer` | always Sonnet |

A reviewer whose agent your project or your session does not have runs as a general-purpose agent with the same prompt, and its report says so.

**What the reviewer does.** It may change no file except its report, written to `gates/<gate>.md` (plan-gate: one per lens). Each finding has a severity (Critical; Warning when something built from the document would be wrong or could be built two ways; Note for the rest), the checklist item or "new", what is wrong, where, what to do, and evidence quoted from both the document and the source. It returns a one-line count to the session (`C1 W7 N2`) plus one line per Critical and Warning, so the author's context stays small.

**The fix loop.**

1. **Critical**: the author fixes the document and records a disposition per finding (fixed, or rejected with a reason). A **new** fresh reviewer then re-checks only those findings and the rejections. That is one loop; a Critical still open after it goes to you as open.
2. **Warning**: fixed in the same pass when cheap, otherwise deferred with a reason. One exception: a task that omits or contradicts a criterion's exact wording or a contract, or a test that is not in the task of its code, is always fixed, never deferred; when only a change to the plan fixes it, the breakdown stops with a plan gap.
3. **Note**: recorded only.
4. A finding the author thinks is wrong is rejected with a reason you can see. No finding is dropped silently.
5. A finding may not be "fixed" by turning a criterion into an untested exception (moving it to manual testing or out of scope). If that is the only fix, it reaches you as an open Critical.

For the plan-gate, findings from different lenses about the same defect at the same place are merged first.

**Extra machine checks at the spec-gate.** Around each review round, scripts run: a spec linter (blocking findings are fixed before the reviewer sees the spec), a script that prepares the list of files the reviewer must verify plus a security focus, and a citation checker. Every spec-gate finding must quote the code or spec with a `path:line` reference, and the checker confirms the quote really is there. A finding whose quote cannot be verified, even after going back to the reviewer once, is marked unverified and not acted on (an unverified Critical still reaches you as open). Findings about authorisation, access scope, path or key construction, or personal data are at least Warning and tagged as a security floor; they can only be deferred or rejected with a disposition that quotes the code. Finally the spec's hash is recorded, which is how `/frg:plan` later knows whether the spec changed after review. See [machine-checks.md](machine-checks.md) for the scripts.

**What you see.** The result in one sentence of words, for example: "spec-gate: 1 critical, 7 warnings, 2 notes; 6 fixed; left for later: the export's date format is not named, because the spec allows both; still open: archived rows are not exported; report: specs/PROJ-123-csv-export/gates/spec-gate.md". Every finding the author deferred or rejected is named with the reason. For the spec-gate also whether the spec changed since review, the linter's count and any unverified citations. An open Critical is your decision: fix it now, accept it (recorded in the report), or stop. If your answers at approval change the substance (a criterion, a design decision, a contract, a task), the gate re-runs on the changed parts and on fixes no review has covered yet, reporting Warning and above only, and adds to its report; the earlier findings stay for `/frg:finalize`.

**Turning a gate off.** Each checklist starts with a `**Gate**: on` line; set it to `off` in your project's copy. Deleting the checklist does not work, because `update.sh` restores missing checklists. With the gate off, the approval summary says "Gate spec-gate: off" (or plan-gate, breakdown-gate). Structural specs skip the breakdown-gate and run only the architect lens of the plan-gate (plus security when relevant); change specs skip the gates entirely.

**Afterwards.** `/frg:finalize` reads the gate reports: every gate finding that needed a fix is an "escape" record in its analysis of what each gate caught or missed.

Source: `.claude/commands/_independent-gate.md`

### What the checklists cover

The checklists live in `.claude/checklists/` and belong to your project once installed. Each item has an origin: `seed` (shipped with Forge), `field` (generalised from defects that escaped earlier gates in real use), `escape <feature>/E<n>` (added by your own `/frg:finalize` learning step) or `audit <date>/<theme>` (added by `/frg:audit`). Item ids are never reused.

**spec-gate** (`spec-gate.md`, 27 items). Critical when the spec breaks a project rule, leaves a criterion untestable, leaves open a question a criterion depends on, or lets a criterion be read two ways. The items check that each criterion has exact expected values that a test, a command or a person can decide; no vague words ("should", "appropriate", "etc."); negative paths (invalid input, permission denied, not found, conflict, offline, empty, a write whose result is unknown); every question closed (a value only you know waits for your approval round, without a default) and every recorded answer reflected in the spec; every deliverable of the request in scope or explicitly deferred, and every exclusion backed by your request or an answer rather than a guess at intent; existing features reused or contradicted are named (the reviewer searches independently); and a set of field-learned traps: test anchors on the right element, checks that prove the outcome rather than a proxy, ordering with tie-breaks, layout arithmetic, role permissions, rules stated twice with different values, and identifiers normalised differently on the access check and the data access.

**plan-gate** (`plan-gate.md`, three sections, one per lens). Critical when the design breaks a project rule or the spec, exposes data or secrets, or leaves a criterion unverifiable at the planned level. A choice the plan puts to you with its facts and the cost of each option waits for your approval and is no finding; a wrong or missing fact in it is one, and a breach of the constitution, lost or exposed data or missing access control always is. The gate also reads the answers you gave (`history.md`). The **architect** lens checks traceability from criteria to plan, module and layer boundaries, named responsibilities, contracts matching the spec and data model, verified library behaviour, the reuse searches (it repeats one search per "new" decision), seams for variation points, no speculative abstraction, registration points, duplicated code, the Runtime section, reuse wording, the Build Order, the Migration section of a structural plan, steps that delete stored data, changes to `constitution.md` or `CLAUDE.md` that their rules do not allow, and an alternative that avoids a wrong or lost value, a dead end, a second place to edit or a call too slow for the stated scale to which the plan's choice leads (the finding names that consequence and what shows it; an alternative that is only different is none). The **security** lens checks server-side access control for every new resource and role, privileged code, minimal permissions, no secret reaching a client bundle or log, session expiry and multi-tab behaviour, pinned third-party code, ownership checks on client-supplied ids, rules enforced on every write path, and numeric bounds. The **QA** lens checks that every criterion has a verification level that can actually observe it, end-to-end coverage for UI criteria (where the project has a runner) with the criterion id and spec tag in the test title, deterministic concurrency tests, test data isolation, visual checks in a real browser (where the project can run one), counts in the plan re-run at the base, the existing tests a change breaks, that each proving test is actually run by CI, that each boundary has its planned test with the files its dev dependency changes, and that a criterion left to a person has a source for it.

**breakdown-gate** (`breakdown-gate.md`, 14 items; `check-breakdown.py` has already checked the mechanical part). Critical when a criterion has no task, a dependency or wave order would break the build, or a task contradicts a contract. It checks that every criterion and sub-item maps to a task whose "done when" proves it; end-to-end tasks for UI criteria; acyclic, complete dependencies in the Build Order's order; preconditions that still hold after the earlier tasks; wave rules; names and signatures matching the plan exactly; agent assignment; every plan item landing in a task and nothing outside the plan; every reuse decision landing in the right task; the recorded approval of every task that deletes stored data; and that no task tells the implementer to copy a block of logic that already has a copy.

Source: `.claude/checklists/spec-gate.md`, `.claude/checklists/plan-gate.md`, `.claude/checklists/breakdown-gate.md`

## /frg:breakdown: turn the plan into tasks

`/frg:breakdown specs/<directory>` needs both the spec and the plan approved; a change spec is refused (it has no plan or tasks; `/frg:fix` builds it). With no argument it takes the feature of the checked-out `spec/<directory>` branch, else the one feature with an approved plan and no tasks (with several it asks you to name one). It stops when the spec changed after the plan was written (the plan's recorded spec hash no longer matches: run `/frg:plan` again), when the plan has no Build Order (an older plan: run `/frg:plan` again), and when the feature already has tasks that have started; with every old task still pending, it asks whether to keep the existing breakdown or write a new one (a rejected one is rewritten without asking). It reads them with the supporting documents, the constitution, memory and `CLAUDE.md`, then goes through **every file** in the plan's File Impact (and any spec file it omits). A file that exists is read completely: exactly which functions change, how big the change is, and which names must exist afterwards (the basis for contracts). For a file to be created: its directory by the constitution's layout, the pattern to follow, and what must exist first.

The breakdown only divides the plan. It does not search the codebase beyond those files or add a file, an export, a seam, a registry row or a decision the plan does not have. When a task cannot be written without one (a file no step lists, an export no step produces and the code does not have, a criterion no step serves, a gate finding that needs a plan change), it collects these plan gaps and stops: run `/frg:plan` again.

**A missing name is not a plan gap.** When the plan describes a separate thing (a map, a helper, a type) without naming it, and a task or a check must refer to it, the breakdown names it by the project's conventions, writes the name into the plan at the place that describes the thing, and lists it in its summary. Import aliases, locals and constants are left to the task that writes them. Nothing else in the plan changes, and your approval of it holds. A name used only between the files of this feature may be added this way. A name that other code will import, a public package API, a contract field, a schema, a route, and a stored or configured name stay plan gaps, and so does any open choice of behaviour.

**Neither is a missing boundary test.** When the plan leaves out the test at an external boundary, its dev dependency, or the manifest and lockfile of the package that holds the test, the breakdown adds them to the task and to the plan and lists them in its summary; your approval holds. A dev dependency that neither the plan nor that package's manifest has is your decision: the breakdown asks before it writes a task: add it, use a form of the test that needs none, or go without a test at the real boundary. One declared only in the root of a monorepo counts as new for the package. In a conductor run the question comes back as `blocked (user gate breakdown)`.

### Tasks

A task is **one logical change** that can be verified on its own: 1–3 files, tests, manifests and lockfiles not counted (a rename across many files is still one task), 5–30 minutes of work, with a clear "done when". Each task is rated Low, Med or High risk with one reason; the order, review checkpoints and waves use that rating. Each step of the plan's Build Order becomes a task in that order; a step too large for one task, or needing two agents, splits along its code files, and two steps never share a task. In a structural spec every task must keep the existing tests passing unchanged.

Tests travel with the code: the task that changes some code also writes its tests, also when a step is split into several tasks. Every criterion with observable behaviour gets at least one test whose title starts with the criterion id and spec tag (for example `AC-3 [spec-007]: shows the total after a discount`), so a search finds it; a criterion the plan proves by hand or by a command gets that check as a done condition instead. The plan's end-to-end step becomes an end-to-end test task for `qa-engineer`; a feature with a UI whose plan has none, in a project with an end-to-end runner, is a plan gap.

Each task file (`tasks/NNN-short-title.md`) holds: the agent; status; what it depends on; the criteria and decisions it covers (a task no criterion needs, such as a seam or a theme fix, names the plan item it serves instead); whether it has a review checkpoint; the context docs it would go wrong without; a **Reuse** field naming the plan's reuse rows and audit themes it acts on; a file table; a description of what and why; change details carrying every name, signature and value from the plan (the implementer gets the task, its criteria and the decisions it cites, not the plan); contracts; and "done when" conditions, always including the type checker and linter on changed files, no debug leftovers and no new secrets.

Source: `.claude/commands/frg/breakdown.md` (Phases 1–3), `.claude/storage-rules.md` ("Task File Format"), `.claude/commands/_writing.md` ("Tasks")

### Which agent gets a task

Assignment is two steps. First, is the task a **design decision** (choosing interfaces, data shapes, algorithms or contracts others depend on, with no pattern to copy) or **mechanical** (following an example the plan or the constitution names, fully determined by its inputs)? Design tasks go by file layer; the table and the fallbacks when your project lacks an agent are in [agents](agents.md#how-tasks-are-assigned-to-agents). When no agent fits, the breakdown stops and asks you to add one. A task that would need two agents (core and UI together) is split into two tasks. Mechanical tasks go to whoever owns the nearest dependency (for example a repository wrapper to the same agent as its data source, a route entry to the frontend engineer). The performance and security agents run on every change during `/frg:review`, so tasks are assigned to them only when the task itself is about performance or security. Each agent is described in [agents.md](agents.md).

Source: `.claude/commands/frg/breakdown.md` ("Agent Assignment Rules"), `.claude/commands/_agent-assignment.md`

### Contracts: expects and produces

Each task has a **Contracts** section with two lists of what the task cannot start, or is not done, without:

- **Expects**: what must be true in the code after every task that runs before this one: something an earlier task produces, or a fact about today's code that no earlier task changes. If an earlier task does change it (two files are identical today, and that task edits one of them), the item says what that task leaves; otherwise `/frg:implement` would stop at a check that could never pass. An earlier task that only edits the same file, and leaves the fact true, is no problem.
- **Produces**: what must be true after it. `/frg:implement` checks these by reading the files.

Contracts name literal things that appear in source (export, function, interface, field and class names), never line numbers, which shift as earlier tasks edit files, and never vague outcomes. Good: "`src/types/Cart.ts` exports interface `CartTotals` with fields `subtotal: number`, `total: number`". Bad: "cart totals work correctly". After all tasks are written, the chain is checked: every Produces item is used by a later Expects or maps to a criterion, and every Expects item is produced upstream, or already true and left alone by the earlier tasks. A gap is fixed, not only reported: an Expects with no source gets its task or dependency, a criterion with no task gets a task; a Produces nothing uses is dropped or listed as an orphan in the summary.

Source: `.claude/commands/frg/breakdown.md` ("Contract Generation Rules", "Contract Consistency Check")

### Review checkpoints and waves

A task gets a **review checkpoint** when it is a convergence point (it depends on two or more tasks), the first presentation task after domain or data work, or rated High risk. You can add or remove checkpoints when approving; the task, the index and the wave split change with it.

Tasks are grouped into **waves**: runs of consecutive tasks in dependency order, run together with `/frg:implement W1`. Each task in a wave still gets its own verification, code review and commits; only the full build and full test suite move to the end of the wave. A new wave starts at a dependency fan-in, after a large or high-risk task, after four tasks, and before a task with a review checkpoint. Tasks in one wave do not edit the same file unless one depends on the other. A single-task wave is allowed; unrelated tasks are not merged just to fill one. Note that tasks in a wave may depend on earlier tasks of the same wave: a wave is a batch for the build and test run, not a set of independent tasks.

`tasks/README.md` is the index: its status (Draft, Approved or Rejected), a dependency graph, a task table (number, title, agent, dependencies, status), the waves with why each ends where it does, a risk table and the review checkpoints.

Source: `.claude/commands/frg/breakdown.md` ("Review Checkpoint Placement", "Wave Rules", Phase 4), `.claude/storage-rules.md` ("Task Index Format")

### Gate and approval

First `check-breakdown.py` checks the mechanical part: every criterion has a task, dependencies exist and run in order, the wave rules hold, every agent has a file, the index matches the files. What it finds is fixed; what it cannot decide goes to the reviewer. Then the breakdown-gate runs on the task files (skipped for structural specs) and judges the rest. Then you see a summary: each task in one line with its agent and dependencies, the dependency chain, the riskiest tasks and why, the review checkpoints, any contract orphans, and the gate result in words. You can approve, request changes, or reject (marked Rejected; run `/frg:plan` again, then `/frg:breakdown`). The names and boundary tests the breakdown added to the plan are listed too. A change the plan does not have is a plan gap, not a task edit: run `/frg:plan` again. The same holds for a breakdown-gate Critical that needs more from the plan than a name or a boundary test: the breakdown is marked Rejected and stops. The breakdown is saved as `Draft`; your answer is recorded in `tasks/README.md` (`**Status**:`, with `Approved by user (date)` on approval), and `/frg:implement` checks it: on a Draft breakdown it shows the gate result and asks you to approve it first; a rejected one it refuses. After approval the build starts with `/frg:implement`; that half of the flow is in [feature-flow-build-to-finish.md](feature-flow-build-to-finish.md).

Source: `.claude/commands/frg/breakdown.md` (Phases 4.5 and 5)
