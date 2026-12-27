---
disable-model-invocation: true
user-invocable: false
---
# Plan Checks: What Every Plan Asks Before It Is Written

Referenced by `/frg:plan` ("The /frg:research Report" in Phase 0, "Existing types" in 1.1 and 1.2, "Open Decisions" in 1.5, the other sections in Phase 2), by `_implement-pipeline.md` (for `/frg:implement` and `/frg:fix`), which pastes "Existing types" verbatim into the implementer and code-reviewer prompts, and by `_independent-gate.md` → "Reviewer Prompt", which pastes four sections verbatim into gate prompts: "Runtime", "Reuse wording" and "Existing types" into the plan-gate architect lens's, "CI-unrun tests" into the QA lens's, and "Reuse wording" and "Existing types" into the breakdown-gate's.

## The /frg:research Report

Read in Phase 0, before Step 1.

1. **Which report**: the feature directory's `research-report.md`; otherwise the `research/YYYY-MM-DD-<slug>.md` report the request record names (the source of a `### Request` entry in `history.md`, or an older spec's Request section). None (a spec from before 1.77.0): Phase 0 runs without one.
2. **Fresh or stale**: `git fetch origin`, then `git diff --name-only <Investigated at> <ref> -- <Scoped paths>`, `<ref>` being the first that resolves (`git rev-parse --verify -q`): the binding's `integrationRef` (wrapper mode, in the Source Root: its `sourceIntegrationRef` first), `origin/[DEFAULT_BRANCH]`, `[DEFAULT_BRANCH]` (as `/frg:specify` Phase 1 step 5). A failed fetch is noted in the HARD GATE summary, and the diff runs against the ref as it is. Any output, an error from the diff, or no `**Investigated at**:` line: the report is stale. It is read for leads only; it settles nothing and is not cited.
3. **A fresh report**:
   - Step 1 starts from its Codebase Findings and Definitions and Copies rows (a report older than 1.56.0: its Reuse or Extend rows, whose advice settles nothing). Where they and the spec's "Prior art" disagree, Prior art wins (1.3 step 0).
   - Each Definitions and Copies row whose concept the plan's code uses, changes or copies gets a Reuse Map row (1.3), and its copies a "Copies and Hubs" row decided by 1.3 step 5: the report lists them and decides nothing.
   - A signal it answers (External Research, `checked:` Open Points) is not researched again: its Key Design Decisions row cites and quotes the report in a line or two.
   - A version, API or limit it states is checked again (Context7 first), and so are its Package Checks (a search), because the report may predate a change; a difference goes into `research.md`.
   - `research.md` holds only the signals the report does not answer and those differences. With none, there is no `research.md`, and Supporting Documents lists the report.

## Open Decisions

Run in 1.5, after 1.4 and before Phase 2. `_task-forming.md` section 1 says which open choice is the user's; every other one is the plan's.

**Settled, not asked.** A choice that one of these decides. The spec, `constitution.md`, `CLAUDE.md` and the report decide it only by naming the case (a crash mid-send, a missing file), not by implying it or allowing two readings; a rule of 1.3 or an existing pattern decides it when it applies with one outcome. When the choice has a Key Design Decisions row, the row names the source as its why:
- the spec: its criteria, Out of Scope and Decisions;
- `constitution.md`, `CLAUDE.md`, `.claude/rules/`, `[confirmed]` rules of documents;
- a fresh `/frg:research` report (above);
- an existing pattern in the code (`/frg:plan` Phase 1);
- `plan.md` itself: 1.3 (the owner by Information Expert, the layer directions, no abstraction without a confirmed axis, the extraction threshold, a seam task before a second copy) and 1.4, whose deferral keeps its own question;
- on a re-run, the earlier `specs/[feature-name]/plan.md`'s rows whose why names the user's answer, while its `**Spec hash**:` line equals what `python3 scripts/forge/spec_lint.py hash specs/[feature-name]` prints now (no flag: it prints and writes nothing). They are carried into the new plan unchanged. A different hash, or no such line, asks them again.

`research.md` settles no choice between valid options: its comparison gives the recommended one.

**Open, asked.** Scan each category. A choice in it that no source settles, with two or more valid options, is asked when that section asks it. Any other takes the recommended option; its row's why is `assumed, not asked: <reason>`:
1. **Placement**: which module or layer holds new behaviour, when two existing ones could.
2. **Timing**: in the request, after the response, or in a background or scheduled job.
3. **Failure**: whether a failed attempt is retried, and whether it is given up after a count, a deadline or never; what a crash mid-way, a repeat or a second instance does; for a client's write whose result is unknown ("Runtime"), how the state is read again, and what the user sees, when the spec leaves it open (one that only says "error" does). The pause between attempts and the count or deadline are values (below), within the outside service's limits.
4. **Sharing**: a shared helper or local code, where the extraction threshold does not decide.
5. **Data**: the storage model (a field on an existing record, or a new collection or table) and what happens to existing records.
6. **Contracts**: a choice that changes compatibility or errors: a breaking change or a new version, the error contract of a new endpoint or message. Names and types of fields and the texts a user sees follow the existing ones; with none to follow, the plan words them and the reader's version shows them.
7. **Dependencies**: a new library or code of the project's own, where the constitution does not decide.
8. **Tests**: the seam through which tests replace an outside service, a clock or a store. A `constitution.md` rule on test doubles settles it even when it does not name this dependency, as does an existing test that replaces another outside service, the clock or the same store with one outcome.
   Also the form of the boundary test (read `_test-rules.md` → "The real boundary" and offer only its forms) and its dev dependency, for behaviour across an external boundary: an existing suite in one of those forms settles it, a rule on test doubles does not.

**A rule in the way.** A plan that works only when a rule of `constitution.md` changes is asked too: another design (Recommended), or the changed rule in its exact words, as `.claude/storage-rules.md` → "Constitution and CLAUDE.md" allows (never an exception for one file). A yes is a Key Design Decisions row, and File Impact names the file and the allowed case (a planned change of `CLAUDE.md`: the same).

A value within what the spec allows (a timeout, an interval, the pause between retries, a batch size) is not a choice to ask: the plan picks it, names it (a constant, or a configuration default where the project configures such values) and gives its reason. A value only the user knows (`_specify-checks.md` → "Open, asked") is never picked: ask it as that section says; unanswered, its row says so and it becomes an item at the HARD GATE. One that the user left at "Not known yet" in the spec is asked again only when the code cannot be written without it; otherwise it gets no row and no item: plan it as `_writing.md` → "A Value Not Given Yet" says.

**Asking.** `AskUserQuestion`, in rounds of up to 4 questions: the recommended option first, each option with one sentence of what it changes. A question whose options depend on another answer waits for it. There is no cap; the sources are the filter.

**Answers.**
- Each is a Key Design Decisions row whose why names the user's answer: a `DEC` row in a `**Format**: 2` plan (`_writing.md` → "Plans"), a row without an id in an older one. It is not a request-record entry.
- One that picks an option `research.md` did not recommend leaves its comparison as is; the row names the option it overrides. One that changes `data-model.md` or `contracts.md` updates them; one that changes File Impact re-runs 1.3 step 5 and 1.4 for the changed files.
- One that changes what a criterion, a business rule, an Out of Scope line or a spec decision says, or adds what the request did not ask for (a new feature, channel or flow), is not a plan decision. Filling a case the criteria leave open (an error message, the behaviour on an edge case) is. For one that is not a plan decision, say so, list the other answers given so far in the stop message for the re-run, and stop before Phase 2; `/frg:plan` runs again after `/frg:specify` revises the spec; that run rewrites the files this one saved.
- **They hold.** A plan-gate fix or a HARD GATE change that would overturn one goes back to the user, never into the fix loop.

**Autonomous mode** (`_autonomous-mode.md`, point `clarify`): answer each open choice from the sources of truth (`_autonomous-mode.md` → "Sources of Truth"). What is still to be asked goes back to the user (never for a value only the user knows, an item at the HARD GATE): `blocked (user gate task)`, the questions in the run report's `## Questions`. A needed constitution change is STOP 2.

## Runtime

Every new plan writes a `## Runtime` section, whatever the spec's format. It applies when the feature adds or changes a write, background or scheduled work, or an entry point (a server handler, a job, a scheduled task, a queue consumer). Otherwise the section is one line: "No runtime paths."

What the section holds follows what the feature does, not the project type:
- **Server-side work** (a handler, a job, a queue consumer, background or scheduled work): both tables below, under `### Write paths` and `### Time budget`.
- **A client feature that calls a write**: one line per write call, with three answers: can the user trigger it twice; what the user sees when it fails, or hangs with no time limit; and, when its result is unknown (a network error, or a time limit after the server may have accepted it), what the user sees until the state is read again, which read that is and what starts it. An answer that rolls back or sends the write again before that read is a Warning, unless the spec or the user's answer chose it for this case. No time-budget table: the limit belongs to the server.
- **A client feature with no writes**: "No runtime paths."

### Write paths

One row per write path (a route, a job, a scheduled run, a queue consumer):

| Write path | Runs it twice | Second attempt after the first took effect | Redelivery | Who learns of a failure |
|---|---|---|---|---|

- **Runs it twice**: every layer that can, found by search: the project's retry wrapper, SDK retries, gateway or scheduler retries, a job's retry setting, the user acting twice; searched in code and in infrastructure and workflow config.
- **Second attempt after the first took effect**: what the repeat sees and returns when the first already committed or sent, including when the caller saw it fail on a deadline while it ran on.
- **Redelivery**: what delivers a failed delivery again, and whether that path still has something to send once the change is stored, and accepts this data. A send made only when the data changes is lost when that one send fails.
- **Who learns of a failure** without polling: an alert, a metric, a stored pending state a job retries, or "accepted blind spot" with who accepted it. Work no user watches never answers "the response says so".

### Time budget

One row per entry point the feature adds or changes, reads included:

| Entry point | Platform limit (where set) | Worst case | Scale |
|---|---|---|---|

- **Platform limit**: the gateway deadline or its default, the function or service timeout, the scheduler's attempt deadline, a workflow step's timeout; with the file or setting that sets it.
- **Worst case**: the sequential remote calls times their latency, plus the retry budget.
- **Scale**: the figure the worst case is computed at. It is measured where the project allows (the base, a fixture, a recorded count), with the command. Without access it is an estimate, with its assumption and why the figure cannot be measured or read now.

### How the rows are judged

- A worst case at or above half the limit is a Warning; one over the limit is Critical.
- A scale that is an estimate, with its assumption, the reason why it cannot be measured or read now, and a worst case under half the limit, is a Note. One of them missing, a reason that does not hold, or code, spec or data that contradicts the assumption: a Warning. It is never a stop.
- A missing table, row, column or answer for a path this section covers is a Warning. The reviewer repeats the "Runs it twice" search; a layer the plan missed is a Warning.

## What the Gate Also Asks

The plan gate looks for these; write each only when the plan has the thing, in one line, in the section named (a plan without `contracts.md`: in "Risk Assessment"). Write nothing for the others, no "n/a".
- **Who can write each store** ("Runtime", one line per store under the Write paths table; that table is about retries, this is about access): every way a role can write it (an operation, a direct write, a job, an operator), and where the plan's rules hold on each, or how it is closed.
- **Numeric inputs** (`contracts.md`): the bounds of each, and the named error for a value outside them or not finite.
- **An id the client supplies** (`contracts.md`): whose records it may name, checked before the record is read, changed or revealed.
- **A command that writes or deletes files** (`contracts.md`): the allowed root, the protected paths, what a root argument or another letter case does, the dry-run default.
- **A per-request cap on something shared** (connections, locks, memory; "Risk Assessment"): the cap times the callers, against the system's limit, with the deployment setting that holds it.
- **A committed artifact made from sensitive data** (a hash, a mask; "Risk Assessment"): whether it can be reversed.
- **Registration** ("Copies and Hubs", a line under the table): every shared place the feature must be added to (a route list, a composition root, a message catalog, a per-kind map), and the check that fails when the entry is missing.
- **A closed set two or more modules use** (Reuse Map): its one typed registry, with the exhaustiveness check.

## CI-unrun tests

The QA lens checks the test the plan names as each criterion's proof against the project's CI configuration: the workflow, pipeline and job files of the repository the tests live in (under the Source Root in wrapper mode), followed through the commands they call to the test runner's include and exclude patterns.

- A test that is a criterion's only proof and that no CI job runs is a Warning. The finding names the criterion, the test, and the CI file and command that leave it out.
- A standing project decision that CI runs only some suites (a constitution rule, or a recorded decision) does not lift this Warning; the finding cites the decision.
- A repository with no CI configuration is one Note that says so, not a Warning per test.

## Reuse wording

Run `python3 scripts/forge/spec_lint.py reuse` with the feature folder (`specs/<name>`); at the breakdown-gate add `--tasks-only`. Each line it prints is a decision worded as a copy. Reuse means calling the named definition; "the pattern of X", "X's shape", "like X" and "following X" mean writing a block of X again.

- For every `undecided` and every `stated` line, find the block the new code would repeat (the logic, not only the declaration around it) and count its copies: `python3 scripts/forge/ratchet.py copies --min-copies 2 --files` followed by X's file, or, when that lists no group for it, a search for the block's most distinctive line. A `stated` count or `not a copy` reason that the code does not bear out is `undecided`.
- When the new code would be a second or later copy and no shared definition exists, the line is Critical (all copies in test files: a Warning, unless a project rule that names test code is stricter; the general extraction rule does not count). The fix is a "Copies and Hubs" row with a seam task ordered before the copying task, a Reuse Map row for the shared definition, and File Impact rows for the copies the seam moves; or a row that puts the copies to the user (`copies kept`, below). A fix that would overturn the user's answer on sharing goes back to the user ("Open Decisions" → "They hold").
- A `not a copy:` reason holds only for a declaration with no logic (a type, a table), unless "Existing types" applies. Blocks of logic that differ only by the kind or type they serve are copies.
- A line the script got wrong (the copy word is not about the code) is rejected with the reason. A block that the breakdown-gate copy rule finds too is reported once.
- At the plan-gate: run `python3 scripts/forge/check-canonical-sources.py --plan` followed by the plan's path. Each line is a Reuse Map row whose search found a registered definition that the decision does not use, that declares a registered concept "not this one", or whose decision names a registered definition only to turn it down. The decision stands only when the plan names a concrete input or case that the registered definition, extended (a new preset, entry or parameter), still could not serve; a case that only its current entries reject does not count, and "another concept" or "it parses typed text" without such a case is Critical. The fix reuses or extends the registered definition, with a Reuse Map row that says how. A line where the decision does use the definition under another name is rejected with the reason. A `copies kept` line is a Copies and Hubs row that keeps 2 or more copies: check the count, the cost of both options and the evidence that the copies change apart (`_approval.md` → "Copy Items"). All there and true: the user's choice, an approval item and no finding. One wrong or missing is Critical.
- At the plan-gate: a canonical sources row the plan adds or changes whose "How to consume" forbids a literal form ("never X", "no other module spells Y") writes that form in the row's Forbidden form as `re:` patterns, and the plan records what `python3 scripts/forge/check-canonical-sources.py --forbidden` lists for them: the copies the plan migrates, or nothing. A missing pattern is a Warning.

## Existing types

A type written anywhere (a declaration, a field, a parameter, a union, in `data-model.md`, `contracts.md`, the plan, a task or the code) whose shape an existing type already describes (a generated type, a shared one, or one the same plan adds to a generated source: a schema, a migration, a codegen input) is named or derived from it (`Pick`, `Omit`, `Extract`, an indexed access), never spelled again. A literal union of values that a generated enum holds, or will hold once the plan's own schema or migration change lands, is `Extract` of that enum. A field-table row whose shape exists gives the type's name as its Type. The search for an existing type includes the project's generated type files wherever they live: `generatedDirs` in `.claude/quality-profile.json` lists them when set, otherwise the codegen config names them. The plan's own statement of its schema, migration or codegen change is the source of that type, not a copy; only a restatement of it elsewhere (another table, a contract, a task, the code) counts. At the plan-gate and the breakdown-gate a spelled shape that such a type describes is Critical; for types this rule decides the severity.

No copy: a layer's own type, where the project keeps that layer apart from the one that holds the existing type (`constitution.md`, `docs/architecture.md` or the profile's `layers`) and one place converts between the two types; the plan, the task or the code names that place. An import that the layer rules forbid is never asked for: the finding asks for that place. Within one layer nothing changes, for generated types and literal unions too.
