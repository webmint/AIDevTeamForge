---
disable-model-invocation: true
user-invocable: false
---
# Specify Checks: What Every Spec Asks Before It Is Saved

Referenced by `/frg:specify` Phase 1.6, Phase 2 and Phase 4: "Small Change" runs in Phase 1.6; "Decision Points" runs in Phase 2, and again for the points found later, through Phase 4, before the spec is saved. No section is pasted into a gate prompt.

## Decision Points

A decision point is a choice that changes an acceptance criterion, an Out of Scope line or a Decision.

**What, not how.** A choice that only changes how the feature is built is the plan's and is not asked here: the categories of `_plan-checks.md` → "Open Decisions" (placement, timing, the mechanics of failure handling, sharing, the storage model, contracts, dependencies, test seams). Where a topic is shared, the split is:
- **Failure**: `/frg:specify` owns the outcome bound the user observes (for example "the user gets the result, or it is given up and logged, within N minutes") and whether the user gets a duplicate or a missed result; try counts and the interval between attempts are the plan's (`_plan-checks.md` → "Open Decisions": Failure, and "a value within what the spec allows").
- **Settings**: `/frg:specify` owns whether a setting the user configures exists, whether it is required, and what an unset one does. The default of a technical value (a timeout, the interval between attempts, a batch size) is the plan's. A schedule the user observes (how often a job runs) is a criterion's value.
- **Errors**: `/frg:specify` owns the status or exit code the user observes; `/frg:plan` owns the shape of the error body.
- **Compatibility**: `/frg:specify` owns whether a break of an existing consumer is acceptable; `/frg:plan` owns versioning.
- **Stored records**: `/frg:specify` owns whether existing records are included; `/frg:plan` owns the migration and the storage model.

No choice is asked by both commands.

**Settled, not asked.** A choice that one of these decides. The first three decide it only by naming the case, not by implying it or allowing two readings:
- the whole request record (`_intent-check.md` → "The Request Record", items 1–6): the request and every answer recorded so far;
- `constitution.md`, `CLAUDE.md` and `.claude/rules/`;
- a fresh `/frg:research` report (Phase 1 step 5): its Request block, its `**This part**:` field and `## Split` answer (before 1.82.0), and its Constitution Constraints; its `**Depends on**` field settles the constraints it names. Its Codebase Findings (the Definitions and Copies table included) are facts, as below, and its Open Points settle nothing ("The report's Open Points");
- an existing convention, only for a new instance of itself (the form of a new message, error, exit status or output format: its wording pattern and where it appears, not what a message for a new case names), when it applies with one outcome.

A choice settled by `constitution.md`, `CLAUDE.md`, the report or an existing convention gets no `DEC` line of its own; answers and stated or picked numbers are recorded as "Answers" and "One number, not a range" say. Facts about what exists (the code, Prior art, the report's Codebase Findings) are read, not asked: they state what exists today and never decide an outcome, except an existing convention as above and a business rule as "Rules from the code" says.

**Rules from the code.** A business rule that only the code states (a condition, a limit, a calculation, a permission on the project's own data) is used as it stands for each case it decides, also when the feature reaches it on a new path. The criterion that rests on it gets a `DEC` line whose why is `from code, not confirmed: <file:line>`: the user sees it at approval and can correct it. It is asked only when
- the code contradicts itself: two places decide the same case in two ways;
- a document, an answer, a rule of the constitution or an Open Point of the report contradicts it;
- the request needs another outcome and does not name it, or leaves open which cases its change covers.

The question names both sides, each with its source and what follows from it. A case the rule does not decide is open like any other; so is what the user sees after a lost answer, a repeat or a half-finished action (categories 5 and 6), also when a rule happens to refuse the second try. What a called function does without stating a rule (a default, a fallback, an order) is a fact, not a rule: category 2. A rule that the constitution marks `from code, not confirmed` is used in the same way, `DEC` line included.

**Revision.** When the feature directory already has a `spec.md` (Phase 4, "An existing spec keeps its format"; not a change request at this run's HARD GATE), the scan covers only what the change touches; the rest of the spec stands.

**Open, asked.** Scan each category. A point is scanned once, under the first category under which it is a decision point. A clause of a category that the request's behaviour does not reach is skipped, not asked. A choice that no source settles, with two or more valid outcomes, is asked, even when the run has a default it would pick: the default becomes the recommended option, not the answer. A value only the user knows (an address, an account, the name of a key in each environment) that a criterion or a decision needs is always asked and never gets a default, not even "empty": the user types it, or takes one of the options "Not known yet" (what waits for it) and "Leave it out" (what the feature then does not do); none is recommended.
1. **Scope**: which related areas, consumers or commands are included, or only the named one. An addition the request's words neither name nor need (a new field in an existing response, a list or screen, a status shown to the user, a new restriction on what the user may do such as one draft per order) is not a decision point and is not asked. Needed: the named behaviour cannot work without it; an addition that only makes it easier to reach or use is not needed. A bound or an empty or failing case under category 5 is not an addition, and an addition the request needs is still scanned under categories 3–8.
2. **Existing behaviour**: an existing behaviour the feature reaches on a path it adds or changes, whose outcome there the request contradicts, changes or leaves open, with two or more valid outcomes (for example a default of code the feature calls). Code and Prior art show what exists, not what should be; the Prior art row's Decision column follows the answer. A conflicting case is a case on the path the feature adds or changes whose outcome would differ from what the behaviour does today, or whose outcome the request leaves open. On a path the feature adds, every case of an existing behaviour it reaches is open unless a source names it or a business rule in the code decides it (reusing code alone does not settle it). On a path the feature changes, a case is not left open when each existing behaviour keeps its own outcome on it; an outcome changed only by what the request names keeps the rest as today. A behaviour reused unchanged, with no conflicting case, is not a decision point here; categories 3–8 still apply to its cases.
3. **Inputs and defaults**: each input, option or setting the user gives or configures: whether it exists, required or defaulted, and which default; what a missing, invalid or unset one does. Technical values with no user-facing meaning are the plan's.
4. **What is counted and shown**: what each figure or field means; which records it includes and which it leaves out, and the records at the edge of that rule.
5. **Empty and failing**: what the user sees for an empty result, and when an outside system fails or hangs: whether a message appears and what it must convey (which item, which amount), unless an existing message for the same case names it (a request that says messages work as elsewhere settles their form, not what a message for a new case names), the status or exit code the user observes, and the bound within which the user gets the result or a final failure; how often it runs, when the user observes it.
   Also what the user sees when a **write's result is unknown**: a network error, or a time limit, after the server may have accepted it. One question per kind of write (save, delete, send, pay), not per button. A source that only says "error" ("on an error, roll back") names the server's refusal, not this case. Recommended: a neutral state that says the result is not known yet, and the state is read again; never a blind rollback. The question also covers what is left after the user reloads or leaves the page: when the page forgets the unfinished write and offers it again, a second try may store it twice. An Out of Scope line that leaves this open needs the user's answer and names that risk. How it is read again is the plan's.
6. **Order, repeats and restarts**: the sort key, and its rule for letter case, ties and missing values; whether the user gets a duplicate or a missed result when an action repeats, is retried or stops midway; what the user sees after a restart.
7. **Output**: format, units, labels and presentation (a UI state, a message, a file format, column headers). A choice of format or unit with two or more valid outcomes (plain text or HTML, a currency) is asked unless an existing output of the same kind fixes it. The exact wording and layout (texts, subject lines, the order and labels of fields) follow an existing output of the same kind, else the run drafts them into the acceptance criterion, not a Decision (the shape of an error body is the plan's). The names of new commands, options, settings and fields follow existing patterns, else are drafted into the criterion; they are not asked.
8. **Compatibility**: whether a break of an existing consumer, response or stored record is acceptable.

**The report's Open Points.** The `## Open Points` rows of a fresh report are candidates, never requirements. Take each through "What, not how", "Settled, not asked" and the categories, together with the points the scan finds itself; a point found by both is one point. Each row ends as one of:
- **Asked**: it is open. The question says what the row found in the code, what follows from each option and the source; for a row marked `unverified`, that nothing confirms it (autonomous mode: its `DEC` line says so).
- **Assumed**: it changes a criterion and has one valid outcome, because every other one loses or exposes data or breaks the behaviour the request names. The criterion states it, with a `DEC` line whose why starts with `assumed, not asked:`. Never assumed but asked: what the user sees or loses after a lost answer, a repeat or a half-finished action, and data stored twice (categories 5 and 6); what only the user can know or arrange (an account, a contract, an access), like a value only the user knows, unless the request or an answer says it is there; an `unverified` row.
- **Out of scope**: an addition under category 1. It gets an Out of Scope line and needs no answer.
- **No line in the spec**: a source settles it, the request's behaviour does not reach it, or it is the plan's.

**Stop by coverage.** Rounds continue until every decision point found has a user answer, a source that settles it, a `DEC` line `assumed, not asked`, an Out of Scope line, or an Open Question. An Out of Scope line closes a point only when the request or an answer gives it. An Out of Scope line naming something the request does not ask for (a feature, channel or flow beyond it) is not a decision point; only an area under category 1 that the request's words name or need is. An Open Question stays only when the user chooses so, or for a value only the user knows: the criterion names it by its `Q-N`, and the HARD GATE asks it (`_approval.md`). A request with no open decision point asks nothing and goes to Phase 3.

**Points found later**, in Phase 3 or while drafting the criteria, are asked the same way before the spec is saved, never picked (only a value within a number, range or count word that an answer or the request states is picked, as "One number, not a range" says). Each is recorded as a Phase 2 question (source `/frg:specify Phase 2`).

**One number, not a range.** A value a criterion states (an outcome bound or a limit the user observes) is one number, never a range left to the plan. When an answer or the request states a number, a range or a count word and leaves the exact value open ("within a day", "a few tries"), the run picks one value inside those words and records it as a Decision whose why names the source ("within the answer on retries (Q-3)", or "within the request"); it is not asked again, and Phase 5 shows it. A word that names no quantity ("later", "soon", "eventually") states none: the value is asked under category 5. What a bound counts from (the order, the first attempt) is asked whenever no source names it, even when the bound's number is picked within stated words; it is never picked. A try count or an interval between attempts that the request or an answer states goes into the spec as a Decision whose why names its source the same way, not into a criterion; `/frg:plan` reads it there. A vague count ("a few tries") is picked within its words and recorded the same way. Only a count no one stated, with no count words at all, stays out of the spec.

**The scan** goes to the conversation, before the first round, or before Phase 3 when nothing is open: the open points, the settled points that change a criterion, each with its source, and how each row of the report's Open Points ended. It is not written into the spec (`_writing.md` → "Specs": the spec holds only what each section names) and not into the request record (it is not a request).

**Asking.** `AskUserQuestion`, in rounds of up to 4 questions: the recommended option first, each option with one sentence of what it changes. Questions follow category order; a question whose options depend on another answer waits for it. There is no cap on rounds; the sources are the filter. Every domain counts as unfamiliar: never ask the user whether they know it or one of its rules; the question itself says what follows from each option and names the source (a file, a document, a link, or `unverified`).

**Answers.** Each user answer is reflected in the spec as `_intent-check.md` → "The Request Record" says: in the criterion it decides or the Out of Scope line it gives, with a `DEC` line only when no criterion or Out of Scope line states it. A value picked within an answer's or the request's words, and a stated try count or interval, still get a `DEC` line, as "One number, not a range" says; so does every autonomous answer (Autonomous mode).

**Autonomous mode** (`_autonomous-mode.md`, point `clarify`): answer each open point from the sources of truth (`_autonomous-mode.md` → "Sources of Truth"), the code included. When they do not answer it, take the recommended option; its Decision's why is `recommended, not settled (autonomous)`. A value only the user knows becomes an Open Question. A point under STOP 1 or 2 is a STOP. These answers are Decisions, never request-record entries.

## Small Change

Runs once Prior art is recorded (`/frg:specify` Phase 1.6), before the questions. Skip it when the directory already has a `spec.md`, or when `history.md` already records an answer with source `small-change check`.

The signal holds when all five do, judged from the request, the research report and Prior art:
1. At most 5 source files change (tests, docs, specs, generated files and locale files not counted).
2. No new source file.
3. No new table, endpoint or dependency.
4. The request changes existing behaviour and adds no new part of the product (a page, screen, flow or entity).
5. At most two layers change (the layers of `.claude/storage-rules.md` → "Feature Size": database, API, interface, another module). A change through the database, the API and the interface needs a plan for the contract between them.

When it holds, show the user the five facts with their numbers (the files by path) and ask: "A change spec, built by `/frg:fix` (recommended)" or "A full spec". The user decides. **Autonomous mode** (`_autonomous-mode.md`, point `small-change`): never chosen: return `blocked (user gate small-change)` with the five facts and the two options. Record the options and the answer as a `### Q-N` entry in `history.md`, source `small-change check` (`_intent-check.md` → "The Request Record").

- **Change spec**: `**Type**: change` (`/frg:specify` → "Spec type"). Phase 2 asks its Decision Points as for any spec.
- **Full spec**: the run goes on as before. When the signal does not hold, nothing is asked.
