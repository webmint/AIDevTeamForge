# Building and finishing a feature

This is the second half of a feature's life. The first half ([feature-flow-spec-to-tasks.md](feature-flow-spec-to-tasks.md)) ends with an approved task list in `specs/<KEY|NNN>-feature/tasks/`. This half turns those tasks into code and then checks, documents and packs the result:

```
/frg:implement  ──►  /frg:review  ──►  /frg:verify  ──►  /frg:finalize  ──►  you push and open the PR
 build tasks        experts       criteria +     summary, docs,
 one by one         look at it    verdict        one clean commit
```

| Command | What it writes | Who decides |
|---------|----------------|-------------|
| `/frg:implement` | Code, task status and Completion Notes, a review record per task in `reviews/` | You, only when a review blocks or a checkpoint asks |
| `/frg:review` | `specs/<feature>/review.md` (findings, no verdict) | Nobody: it only reports |
| `/frg:verify` | `specs/<feature>/verification.md`, spec status, memory entries, optional bug files | You answer intent questions and choose whether to file bugs |
| `/frg:finalize` | `summary.md`, `escapes.md`, checklist additions, feature docs, the squashed commit | You confirm the source commit message (wrapper mode only) |

None of these commands pushes or opens a pull request. That stays with you.

---

## /frg:implement: building the tasks

### What to run

| You type | It runs |
|----------|---------|
| `/frg:implement` | The next pending task whose dependencies are done |
| `/frg:implement 3` | Task 3 of the active feature |
| `/frg:implement 001/3` or `user-auth/3` | Task 3 of a named feature |
| `/frg:implement 1,3,5` | These tasks, in this order |
| `/frg:implement 1-5` | Tasks 1 to 5, skipping any already Complete |
| `/frg:implement W2` | The tasks of wave 2, as the "Waves" table in `tasks/README.md` lists them |
| `/frg:implement all` | Every pending task, in dependency order |

The "active feature" is the one whose `spec/` branch is checked out (a conductor runner: the feature it was given; a feature with no tasks yet stops with "run `/frg:breakdown` first"); on another branch, the one feature in `specs/` with unfinished tasks (with several, the command stops and lists them; name the task as `<feature>/<task>` instead). The breakdown must be approved (`**Status**: Approved` in `tasks/README.md`; an older breakdown without that line counts as approved): on a Draft one the command shows the gate result and asks you to approve it first (the approval is committed), a rejected one it refuses, and an autonomous run stops. A task number with no file, an unknown wave, or an argument in no known form stops the command with a message that shows what is available.

### One task, step by step

Every task goes through the same phases, whether it is a one-line change or a new module.

| Phase | What happens |
|-------|--------------|
| 0. Recovery check | If an earlier run crashed, offer to resume or roll back (see "Crashes and recovery" below) |
| 1. Load context | Read the task, spec, plan, constitution, memory and the files to change |
| 2. Pre-flight | Check the task can run on the code as it is now |
| 2.5 Checkpoint | Make a rollback commit and write the crash marker `.claude/wip.md` |
| 3.1 Agent | The task's assigned agent writes the code |
| 3.2 Checks + repair | Type check, lint, tests, done conditions, contracts; up to 3 automatic repairs |
| 3.3 Code review | The code-reviewer agent reviews the diff and writes a review record |
| 4. Complete | Mark the task Complete, write Completion Notes, commit, report |
| 5. Bookkeeping | Memory, session state, context health, then the next task in a batch |

**Loading context.** The command reads the task file and its index, `spec.md`, `plan.md`, `constitution.md` and `.claude/memory/MEMORY.md`. It reads the task's files whole up to about 500 lines in total; beyond that only the functions the task names. It reads only the documentation the task's "Context docs" field lists, because the breakdown already chose them. It also reads the Completion Notes of finished tasks, since they record what earlier tasks actually decided and changed; with ten or more finished tasks it reads only the notes of this task's dependencies and the three most recent ones. If `.claude/session-state.md` belongs to another feature, it is reset.

**Pre-flight checks.** Before any code is written, the command checks that:

- `constitution.md` has been filled in by `/frg:constitute` (otherwise it stops and tells you to run it);
- the change breaks no non-negotiable rule of the constitution, and memory has no warning about similar changes;
- the target files are in the state the breakdown expected, and new directories exist or will be created;
- the types involved make the change type-safe on paper;
- every precondition in the task's "Expects" contract holds in the code. An existence check may use a search; a structural one (the fields of an interface, a signature) means reading the file.

A failed precondition stops the run with a "contract violation" message. If an earlier task that should have produced the missing piece is marked Complete, the message says that task's output may be wrong and should be reviewed. If no task was supposed to produce it, the message says the breakdown may rest on stale assumptions.

**Checkpoint.** The command stops if anything is staged in git: commit or unstage it first, so your own work never ends up in the task's commits. An empty `[checkpoint] Pre-task N` commit gives a clean rollback point. Then `.claude/wip.md` records the task, the phase, the files being changed, the checkpoint hash and the files that were already changed or untracked before the task (the scope check leaves those alone). The command reads it back before it launches the agent; when Claude Code refuses to write it (it protects `.claude/` and asks first; a session that cannot ask refuses), the command stops, because the review record and the final commit need it. This file is gitignored and is never committed.

**The agent writes the code.** The command never writes product code itself, even for a trivial task: it launches the agent named in the task's "Agent" field and acts as the orchestrator. The agent's prompt carries the task text, the files, the change details, the decisions it cites (with the rejected alternatives), the "Produces" contract (which will be checked independently), the done conditions, the relevant memory warnings, and the names of the constitution sections that govern the layers being touched. Its rules say, in short:

- change only what the task describes. The one allowed extra is consolidation: if the change would add a second copy of existing logic, reuse or extract the shared version, or stop and report the copy;
- pass the project's type checker and linter;
- write comments only where they add something: short doc comments on public API whose name and types do not say it all, inline comments only for a reason or an invariant, and never ticket ids, task numbers, dates or history;
- before adding any new exported symbol, search the project for an existing one and report one "Reuse check" line per symbol (what was searched, what was found, and whether it was reused, extended or why it is new). Before copying a neighbour's pattern, count its copies; the second copy should become a shared helper instead;
- follow the test rules (see "What a test must prove" below);
- read the documentation of each library feature whose behaviour at run time the change relies on, once per task and for the installed version, also when the types compile; what a `Docs:` line of the plan settles comes with the task and is not looked up again: types confirm names, the documentation settles what happens at run time. The report has one line per feature, `Docs: <feature> @ <version> - <source> - <what it settles>`; when nothing was found the source is `unverified`, the reviewer reports a decision that rests on it as a Warning, and the final review report lists what goes wrong if the assumption is wrong;
- add no option, parameter, wrapper or helper that no criterion, done condition or existing caller needs; input checks, protection against data loss and the tests asked for stay;
- use existing types instead of spelling the same shape again (a layer's own type that one place converts is allowed where the project keeps its layers apart).

The search scopes and the project's register of shared definitions (the "canonical sources" in `.claude/quality-profile.json`) are written into the prompt, so the agent does not have to read the configuration. As soon as the agent finishes, its work is saved in a `[WIP] Task N: … — agent execution complete` commit.

**Checks after the agent.** The command then checks the result itself:

1. the changed files match the task's file list (files changed before the task do not count; an extra file is investigated and reported);
2. the type checker passes;
3. the linter passes on the changed files;
4. the build passes, if the project has a build command (in a batch this moves to the batch gate);
5. every "Done when" condition is met;
6. every postcondition in the "Produces" contract holds;
7. the tests in the directories of the changed files pass;
8. in wrapper mode, no Forge files (`.claude/`, `specs/`, `CLAUDE.md` and so on) appeared inside the client's repository.

An agent may also stop with a reason instead of finishing: it would have to write a second copy, delete data nobody approved, or change an agreed contract, or a planned test cannot be made to run. Then no check and no repair runs: you see the reason, answer, and the agent goes on with your answer.

Each command check runs through `scripts/forge/gate.sh`, which keeps the full output in a log and shows only the result and the first error lines. When the project uses a build cache (Turborepo, Nx, Gradle and similar) and the task changed code other packages import, the checks bypass the cache, because a cache hit can report green without re-checking the changed code.

**The repair loop.** If any check fails, a repair agent (the task's own agent) gets the exact errors (for a contract failure, what was expected and what was found) and is told to fix only those, inside the same files. Each attempt is committed and every check runs again. After three failed attempts the command stops completely, including any tasks still queued, keeps the commits and the marker for you to inspect, and suggests re-running the task after a manual fix.

**Code review.** When the checks pass, the code-reviewer agent reviews every file the task changed. It receives the task, its criteria and decisions, the implementer's `Docs:` lines, the constitution's rules for the changed files (they [arrive with the agent](machine-checks.md#rules-delivery); otherwise it reads the file whole), memory entries, and the two review checklists (`task-review.md` and `test-lens.md`, each unless switched off) together with the test rules. Several machine outputs go with it so it does not rely on the implementer's word:

- a list of the new exports in the diff. The reviewer is told not to trust the implementer's "Reuse check" lines and to search for duplicates itself; a duplicate of existing code is Critical;
- the "Existing types" rules, so it checks every type the diff adds, inline ones included;
- the groups of copied logic the task added or changed. Each is Critical unless the plan decided it, or a Warning when all the copies lie in test files and no rule of your project that names test code is stricter;
- one line for each suppression (a lint disable, a type ignore) the task keeps, with the error the check gives without it. A suppression with no such line is a Warning ([machine checks](machine-checks.md#ratchetpy-and-count-toolspy));
- the comment lint output. Each blocking line is Critical unless the reviewer marks it a false positive with a reason, which goes into the Completion Notes.

**What happens with the review result.** The verdict follows the findings: any Critical is BLOCK, any Warning is WARNINGS, otherwise APPROVE. An approval lets the task continue. WARNINGS and BLOCK are shown to you with three choices: fix now, continue (WARNINGS only; the warnings go into the Completion Notes and the task report), or stop and keep the work in progress. In autonomous mode every finding is fixed; the one exception is a Warning that contradicts a decision recorded with its source (your answer, the spec, `history.md`), which goes to the open items with that source quoted; when only the spec speaks against it and the defect is serious, `/frg:review` asks you about it. When you choose to fix, a repair agent runs at one effort level above the original agent's. A Critical fix is reviewed again once; if the second review still blocks, the command stops. A Warning fix is confirmed by re-running the type check, lint and tests, without another review. Suggestions are only recorded. A finding whose fix would reword `CLAUDE.md`, an agent file or `.claude/project-config.json` is reported to you, never fixed by the command.

**Which checks run when.** The agents run only the tests for what they changed; the command runs the checks. Within one session it does not repeat a check that has just passed when nothing has changed since. A new session or phase always runs its checks, and `/frg:verify` always runs the full set.

**The review record.** The reviewer ends with `scripts/forge/task-review.py record`, which writes `specs/<feature>/reviews/task-<NNN>.md` with the verdict and a hash of the reviewed code. A Warning fix that was confirmed only by the checks appends a "repair" block. When the task's final commit is made, a hook (`task-review-guard.py`) refuses it unless the record's hash matches the code being committed and its verdict is not blocking. It also refuses when it finds no `.claude/wip.md` (the review cannot then be checked). This catches a skipped review, or a review of code that changed afterwards. Files under `specs/` are left out of the hash, so editing the task file after the review does not invalidate it.

**Completing the task.** The task file's status becomes Complete, every verified "Done when" box is ticked, and the Completion Notes get the date, the files actually changed, the contract counts (for example "Expects 3/3, Produces 4/4"), the agent's reuse-check lines and short notes on deviations. The task index is updated, everything is committed as `[WIP] Task N: … — complete`, and `wip.md` is deleted. You get a short report: the changes, each check's result, the review outcome, the acceptance criteria covered, and the next task. After the feature's last task it tells you to run `/frg:review`, `/frg:verify` and `/frg:finalize`.

**Bookkeeping.** If something unexpected happened (a gotcha, a near-mistake), a dated entry goes into `.claude/memory/MEMORY.md`, following the memory rules in `storage-rules.md`: search first, rewrite a superseded entry instead of adding a correction, no standing rules, and a 25 KB budget. Then `.claude/session-state.md` is fully overwritten (never appended, at most about 40 lines) with the current feature, the argument of a batch, the last and next task, the last three decisions and recent files. When the context guard has said to wind down or to stop, it recommends a `/compact` with ready-made "preserve" instructions after a single task. It is only advice.

Source: `.claude/commands/frg/implement.md`, `.claude/commands/_implement-pipeline.md`, `.claude/commands/_code-review.md`, `.claude/commands/_context-maintenance.md`

### Several tasks in one run

With a range, a list, a wave or `all`, each task gets the full treatment above, and the command does four more things.

**Dependency check.** Before the first task, every queued task's dependencies must be Complete or earlier in the queue; otherwise the run stops before it starts and names the blocking task. A task already Complete is skipped (a single task named that way stops).

**Review checkpoints.** The breakdown can mark a task `Review checkpoint: Yes`, usually where a risky part starts. Before such a task, also when it is the first task of a wave, range or list (a wave starts at it), the run pauses and lists the preceding tasks with their contract counts. You can continue, look at the diff of those tasks first, or pause (the batch gate runs over the finished tasks) and resume later with the command it shows (the same wave, range or `all`; a list's remaining tasks).

**The batch gate.** Every run but a single task is a batch (a wave, a range, a list, `all`), even when only one task is left in it. In a batch, the per-task build is skipped (the tests of the changed directories still run). Instead the full build and the full test suite run once at the end of every wave, so a run over several waves is still checked at each wave boundary; without a Waves table, at the end of the queue. The gate also runs when the batch stops early between tasks, over the tasks finished so far; when a task stopped halfway, its unfinished code is still there, so the gate is noted as pending instead. A failure goes to the same three-attempt repair loop, and what the repairs changed gets a code review of its own. If it still fails, the tasks it covers are set back to In Progress with a note in their Completion Notes: a task must not stay Complete on code that does not build or pass its tests. Running such a task again runs the gate, not the task; when it passes, the tasks become Complete.

**Context.** A long batch fills Claude's context. With a compaction window set, as new installs have it, Claude Code compacts it by itself; the run does not pause and asks you for nothing. `session-state.md` holds the run's argument from the start, and after each task the last and next task and, in a "Batch gate pending" line, the tasks that the next batch gate covers. After a compaction the rule "After a Compaction" in `.claude/rules/forge.md` has Claude re-read it, what the current step uses (its shared parts, checklists, `wip.md`) and, when the command's own text did not come back, the command itself, then continue at the same step. Shortly before, the [context guard](machine-checks.md#context-guard) tells Claude to write down what stands only in the conversation.

Without a window, or with compaction switched off, the run pauses. When the guard says to wind down, it finishes the current task, runs the batch gate and shows a `/compact` command with what to preserve and the command to resume with (the same wave, range or `all`; for a list, its remaining tasks). When the guard says to stop, it stops at the nearest safe point and leaves the batch gate pending; a task cut short resumes from `wip.md`.

At the end you get a batch report: tasks done, tasks skipped or blocked with the reason, how many repairs were needed, the batch gate result and the feature's progress.

Source: `.claude/commands/_multi-task-continuation.md`

### Commits during the build, and crashes

`/frg:implement` commits often, so that no work is lost and every step can be rolled back. All of these are local `[WIP]` or `[checkpoint]` commits that `/frg:finalize` later squashes into one. The command never squashes them itself.

| Commit | When |
|--------|------|
| `[checkpoint] Pre-task N: …` (empty) | Before any change, as the rollback point |
| `[WIP] Task N: … — agent execution complete` | Right after the agent finishes |
| `[WIP] Task N: … — repair attempt M/3` | After each repair |
| `[WIP] Task N: … — complete` | Code, task file and review record together (guarded by the review hook) |
| `[WIP] Batch gate: repair attempt M/3`, `batch gate failed`, `batch gate passed` | After a batch-gate repair; when the gate gives up; when a later run passes it |

**Wrapper mode.** When Forge lives in a workspace around a client's repository, that repository must be clean when a task starts: with uncommitted changes there the command stops and asks you to commit or stash them. When its base branch is checked out, the task first makes a branch for the work and names it in the report ([details](install-update-files.md#wrapper-mode-end-to-end)). Its current commit is recorded as the checkpoint (no extra commit), and it gets a `[WIP]` commit with the same message every time the workspace does, so repairs and test or doc edits are committed as they happen. These pile up across tasks too and are squashed by `/frg:finalize`.

**Crash recovery.** If a session dies in the middle of a task, `.claude/wip.md` is still there. The next `/frg:implement` (and also `/frg:fix`, which uses the same marker) notices it first. If the marker belongs to another command, it tells you to finish that command or delete the file. Otherwise it shows the interrupted task and phase, any uncommitted changes and the work-in-progress commits, and offers four options. Uncommitted files that neither the task, the marker nor the run's commits name, such as an edit you made after the crash, are listed first, in either repository and in autonomous mode too: you say whether they are yours or the run's. Yours stay uncommitted and untouched to the end.

| Option | What it does |
|--------|--------------|
| Resume | First the branch must be the run's, in both repositories in wrapper mode, and commits made since that are not the run's are shown to you (autonomous mode stops). Re-runs type check, lint and build on the files in the marker. If they pass, it resumes at the recorded phase, which may not have finished (an interrupted code review runs again); after the implementing phase it moves to the checks. If they fail, the repair loop finishes what the interruption left; only when it cannot, rolling back is recommended. A crash during completion finishes the task file and the commit if they are missing, then goes to bookkeeping. |
| Rollback and retry | Checks first (see below). Puts uncommitted changes, the files the run created included, into a stash named `forge rollback <date> <checkpoint>`, resets to the commit before the checkpoint, so the empty checkpoint goes too (in wrapper mode the client repository gets the same stash and is reset to its checkpoint), puts your own edits from before the run back and names those it could not separate, deletes the marker and runs the task again from the start, then the rest of the batch or the other task you named |
| Rollback and skip | The same reset, then the task is set to Pending and you decide what to do next |
| Keep changes, mark manual | Deletes only the marker; git is left as it is and you finish the task by hand |

A rollback only undoes its own run (`scripts/forge/wip-commits.py rollback`). The marker records the branch of each repository (in one written before 1.73.1 the branch is the one that holds the checkpoint; when several do, you are asked to add the line). When another branch is checked out, when the checkpoint is missing or no longer in the branch's history, or when there are commits since that the run did not make, nothing is touched in either repository; you see what differs and what to do, for example a tag that keeps your commit. Commits of the run that are already on a remote go back only after your yes. It tells you the commit each branch was at, so nothing it undoes is out of reach.

Source: `scripts/forge/wip-commits.py`, `.claude/commands/_recovery.md`, `.claude/commands/_source-repo.md`

### What a test must prove

The implementing agents and the reviewers follow a short set of test rules. Each rule has a name, and a reviewer reports a broken rule by that name.

- **Purpose.** Every test names in its title the acceptance criterion it proves, or, if it proves none, the failure it guards against. A test that names neither is not written.
- **What gets a test.** Decided per behaviour, not by a number: what is lost when it breaks unnoticed (data, money, access and contracts are guarded even when a break is unlikely, with their failing, repeated and concurrent cases; a break that loses nothing only when it is likely), whether a type, a constraint, a lint rule or an existing test already guards it, and the lowest level at which it can really break. A rule kept in two places gets a check that fails when one side changes alone. A test that could only fail together with an existing one is not written. A harmless behaviour whose break you would see at once needs nothing. Any other one left without either stands as `Not tested: <behaviour> - <reason>`: you see these lines when you approve the plan, in each task's report and in the review report.
- **Cannot be tested.** That needs a source: a project rule, your answer, or a search that found no test of that kind. A comment in an old test is none. Otherwise the implementer tries, and stops with the error when the test cannot be made to run.
- **The real boundary.** When a criterion's behaviour crosses an external boundary (a database, an HTTP API, a mail or queue service, a file another system reads), at least one test must reach something real: a dry run, a test instance, a dev instance (for reads and dry runs only, never writes to shared data), a local server started by the test, the real client against a recorded real response, or the other system's own parser or schema. A stub of the project's own wrapper does not count. The plan names the test and its dev dependency, the breakdown adds what the plan left out and writes the test as a "Done when" condition, so it is checked in the build phase like any other; if the session lacks the credentials, the condition asks only that the test exists, is collected and skips itself, and tells you the command to run.
- **Contract, not text.** A request is checked against the documented contract (limits, required headers, fields). Query or template text is checked by the engine itself, never by matching strings in a unit test. Text that comes out differently each time is tested for what it must and must not hold, not for its exact wording.
- **One per shape, not one per value.** Each case the spec, contract or checklist lists is covered as "What gets a test" says, by a test of its own or a shared one; more values of the same case get none. A sweep over every route or entry is one looping test. Expected values come from the spec or design, never from repeating the code's own expression.
- **Not tests.** No copies of constants or tables, no tests of the framework or a library, no assertion only on what a mock received when the test set that up itself, no markup or class assertions where the criterion states no style.
- **Types from the source.** Mocks, fixtures and factories use the project's generated or shared types (or a narrower type derived from them), never a hand-written overlapping type. A breach here is always Critical.

For each behaviour the change touches, the reviewer names one realistic wrong change and the test or guard that would fail on it. When there is none, and no reason stands in its place (a `Not tested` line, or a "Test: none" you approved), that is a Warning, never a mere suggestion, and `/frg:review` puts it on the list to fix now.

The project's constitution wins over these rules where they conflict. A rule that bans the real service in tests just means using the forms that stay on the machine.

Source: `.claude/commands/_test-rules.md`

### The two review checklists

The per-task review uses two checklists in `.claude/checklists/`. Both belong to your project: each has a `**Gate**: on | off` line at the top, `update.sh` never touches an item you wrote or changed (it updates the ones still in the template's words, and restores a deleted file), and you can add items.

- **`task-review.md`** checks the code. Its items cover constitution compliance, error paths that are swallowed, user-visible text and ordering against the spec, comments and docs that state the real values, scope (nothing outside the task, nothing from the spec's Out of Scope), plan decisions followed, style, accessibility and markup against the design, async races, values traced from the control to the request, null handling, numeric edge cases, file-system and command-line safety, the reviewer's own duplicate search for new exports, copies, layer rules, the comment rules, and an alternative that would avoid a named consequence of the change. A size the diff does not show is a Warning whose fix is a test that measures it. The task's own evidence (notes, review record, commit) comes after this review, so `/frg:finalize` checks it by script. `/frg:review-pr` uses this checklist too.
- **`test-lens.md`** checks the tests, with one question for every test: *would it fail if the feature were broken?* Its items ask for a named mutation each test kills, assertions scoped to the right element with exact values, the criterion's id and spec tag in the test title, cover for every failure the caller can see and every branch that must refuse, edge inputs, waits that poll instead of sleeping, ordering tests with unsorted input, stubs that are shown to be hit, expected values taken from the spec, no change-detector tests, test setups that are shared rather than copied, and proof that a new test is actually collected. It also runs in `/frg:review` and `/frg:review-pr`, through the qa-engineer agent.

Each item records where it came from: shipped with Forge, generalised from defects seen in real use, added by `/frg:audit`, or added by this project's own `/frg:finalize` escape analysis (see below). That is how the checklists learn.

Source: `.claude/checklists/task-review.md`, `.claude/checklists/test-lens.md`, `.claude/storage-rules.md` → "Checklist Rules"

---

## /frg:review: the expert look at the whole feature

Each task was reviewed on its own. `/frg:review` looks at the feature as a whole, after all tasks are done (it warns, but goes on, if some are not). It finds problems and rates them; it does not fix anything and does not give a verdict. That is `/frg:verify`'s job. Running it again looks at the fixes only: the diff since the reviewed commit and what it touches, with the security review on it, and the structural and comment checks on the whole change. When the code has not changed at all, the structural and comment scripts still run, and the adoption and comment agents are asked only about open claims and what did not run before. The other findings stay, each with its id (`REV-3`), and what is gone keeps one line, so the escape analysis still sees it. It reviews everything again when a fix changed a public contract, stored data or access, when a rebase changed the reviewed code, or when unchanged code is now compared with another base. With no argument it takes the feature of the checked-out `spec/<directory>` branch, else the one feature with every task done and no review yet (with several it asks you to name one).

The agent reviews run in parallel, and the command runs the mechanical structural check itself while they work:

| Part | Who | What it looks for | Severity |
|------|-----|-------------------|----------|
| Security | security-reviewer agent | Security problems in all changed files; anything that breaks a constitution rule is always Critical | Critical / High / Medium / Info |
| Performance | performance-analyst agent, or the code-reviewer if there is none | N+1 queries, remote calls made one after another, and the plan's "Runtime" rows: what happens when a write runs twice, a retry after a timeout, redelivery, who learns of a failure, worst case against platform limits | High / Medium / Low |
| Test assessment | qa-engineer agent, with the test rules and the test-lens checklist | Which acceptance criteria have tests, behaviours nothing protects, coverage gaps, missing edge cases, weak tests. Report only, it writes no tests | Critical / Warning / Suggestion / Info per gap, and adequate / gaps found |
| Adoption check | code-reviewer agent | Whether the feature uses the project's shared definitions (the canonical sources register and the plan's Reuse Map) or derives the same thing again; also whether another place, structure or reuse would avoid a consequence the finished change leads to, named with what shows it | A bypass in this feature's code is Critical; one in older code becomes a single follow-up per concept |
| Structural check | the command itself | Ratchets that grew (duplication, suppressions, layer breaches), copied blocks the feature added, edits to "hub" files the plan did not decide, the comment lint | Growth on the feature's own lines and undecided copies are Critical; a count that is only above an older baseline is a Warning to look at; undecided hub edits are Warnings that `/frg:verify` checks again |
| Comment and document truth | code-reviewer agent, separately | Comments and Markdown in changed files that describe code another task later changed, read against the final code | Each false sentence is a Warning |

The report goes to `specs/<feature>/review.md` and is committed as a `[WIP]` commit. Its header names the findings to **fix now**: every Critical, every High and Medium security finding, every false sentence in comments and docs, and every Warning about behaviour the user sees, about data, or about a criterion no test would fail for. The summary's next step fixes them in one run: `/frg:fix specs/<feature>/review.md`. The other Warnings are open items. What the review of a fix accepted (a false positive of the comment check, a copy you keep) is not reported again. In autonomous mode the conductor starts that run; Warnings get one round.

**Older code.** A defect in code that the feature neither added nor changed (git decides, not a guess) stands under "In older code" with its severity. It blocks nothing and is named to you in the closing message, unless the feature makes it reachable or worse, or needs that code for a criterion: then it counts as the feature's.

**An earlier finding is never settled by the session itself.** On a rerun the agent of its area gets it as an open claim and confirms or refutes it from the code, without being told whether a fix refused it.

**A serious defect that no criterion forbids** (data lost or doubled, a wrong state shown, a dead end) is not closed because "the spec asks for it". You are asked once, with the consequence in plain words: fix it now, leave it (known, and named in the feature summary and the pull request), or make it its own feature. `/frg:verify` and `/frg:fix` do the same. Nothing smaller is asked, and nothing you already decided.

Undecided hub edits stay Warnings and go to the follow-ups. No check is skipped silently: a part that did not run, or that another agent covered, gets a one-line note in the report, and `/frg:finalize` later carries those notes into the feature summary.

For a change spec (from before 1.82.0, built by `/frg:fix` without a plan or tasks), `/frg:review` skips the parts that need tasks; for every feature it takes the changed files from git (the diff against the merge base, without Forge's own files).

**One text for every path.** The phases above stand in `_final-review.md`. `/frg:review` gives it the spec, the plan and the tasks as its inputs; the light path (one page, `light-plan.md`) gives it that page instead and adds a code review of the whole change, because its work had no review per task.

Source: `.claude/commands/frg/review.md`, `.claude/commands/_final-review.md`, `.claude/commands/_review-report.md`, `.claude/commands/_second-pass.md`, `.claude/commands/_serious-defect.md`

---

## /frg:verify: does the feature do what was asked?

`/frg:verify` checks the finished feature against its spec and against your original request, runs the integration checks, and gives a verdict. It never changes source code and never calls `/frg:fix`; you decide what happens next. With no argument it takes the feature of the checked-out `spec/<directory>` branch, else the one built feature whose spec is not yet complete.

**The long checks come first**: type checker, linter, build and the full test suite run before any document is read (bypassing build caches), because fixes and a rebase came after the last wave's run. **A second run is narrow**: it checks again what failed, the criteria whose code the fixes touched, those proven by a command, and the automated checks; the other rows are carried over from the earlier report and say so. It is full again under the same conditions as a second review.

**Review findings.** If `review.md` exists and the code changed since, each finding's code is read as it is now, and one that is gone is noted as fixed after review. Of the rest, Critical and High security findings become Critical issues, Medium becomes Warning, High performance findings become Warnings, and test gaps that are still there keep their severity (Critical when a criterion's only test cannot fail, or when it has no test and the plan names no other proof). For the adoption, structural and comment-truth sections, `/frg:verify` always re-runs the structural commands, also when the code is unchanged, since the plan or your accepted answers may have changed. Without a review report, `/frg:verify` warns and goes on, but the verdict is weaker.

**Acceptance criteria.** How each criterion is checked depends on the `AC_VERIFICATION` setting in `.claude/project-config.json`:

| Setting | How criteria are checked |
|---------|--------------------------|
| `off` or missing | Code reading: for each criterion, find the task that addressed it, read the code, mark PASS, FAIL or PARTIAL |
| `auto` | The ac-verifier agent checks frontend criteria in a real browser through the Chrome DevTools connection (if it answers) and backend criteria through the API, falling back to code reading where neither works |
| `browser-only` | Browser only; if the Chrome connection is not running, a warning and code reading |
| `api-only` | API calls against the configured base URL |

A criterion that waits for a value you have still to give is left to you too (`MANUAL`), with the value named; the app is started with a test value for the rest, and not starting without the real one is no bug. A criterion left to you can be handed back: sign in or start the server, tell the session, and the ac-verifier checks it. In a conductor run this also works after `/frg:finalize`: see [autonomous mode](autonomous-mode.md).

The report records how the criteria were actually checked, so a code-reading result is never mistaken for a browser test. A structural spec (one that reorganises code without new behaviour) is checked by commands instead: the search that proves one definition, the ratchet counts against their bounds, and the full test suites passing unchanged. A failed or partial criterion is a Critical issue: the report says what is missing and where. `/frg:verify` does not fix it; the issue goes to `/frg:fix` (see "Issues and bug files" below).

**Intent check.** All other checks compare the code with the spec, so a spec that quietly narrowed your request would pass them all. The intent check closes that gap. Forge keeps your request word for word (the request record, in `history.md` for current specs, or a "Request (verbatim)" section in older ones), together with every question you answered. `/frg:verify` writes the feature's code diff to a file inside the git directory and gives it to a fresh auditor agent, on a different model where possible. The auditor sees only your request and the code, never the spec, plan or tasks. It lists the possible readings of the request, says which one the diff implements, and names the user-facing places the request describes that the change leaves as before:

- a place the request's own words describe ("direct"). You are asked, one at a time: include it in this change, or leave it as it is. Include makes it a Critical issue and the verdict "needs work"; if covering it needs new behaviour or new acceptance criteria, the verdict is REJECTED instead and the rework is a new feature (see the verdict table). Exclude closes it. Either answer is appended to the request record with the date, so it is never asked again. Only your answer can close such an item: the spec's Out of Scope list is not a reason;
- a place only a wider reading would reach ("broader"). This is recorded as information, without a question.

The check is skipped only for old specs that never recorded the request. An empty diff is recorded as a non-blocking warning.

**Integration check.** Per-task reviews cannot see how tasks fit together, so `/frg:verify` reads the joints: shared types used consistently, imports that connect, callers and providers that agree on signatures, data flowing correctly between layers built by different tasks. Any mismatch is Critical. It also looks for files outside the spec's scope (files you included through the intent check count as in scope) and for leftovers: debug logs, bare TODOs, commented-out code.

**The report and the verdict.** Everything goes into `specs/<feature>/verification.md`, which is committed as a `[WIP]` commit together with the spec's status, the ticked criteria and the memory entries:

| Verdict | Meaning | Next step |
|---------|---------|-----------|
| APPROVED | All criteria pass, no Critical issue, the checks pass, no included intent item is open; Warnings stay open items | `/frg:finalize` |
| NEEDS WORK | Fixable issues | Fix them (see below), then `/frg:verify` again |
| REJECTED | A fundamental problem with the spec itself, or an included intent surface that needs new behaviour or new ACs | Start the rework as a new task with `/frg:light`, naming this one and its verification report; this feature's tasks are done and are not re-run |

`/frg:verify` stops at the start if a task is not Complete. On approval the spec's status becomes Complete and its passed criteria are ticked. Otherwise the spec's status is left as it is (`Approved` for a feature, `In Progress` for a built change spec), and each issue not filed as a bug (below) is added to its task file. Either way, `/frg:verify` adds lessons to `MEMORY.md`, even when everything passed.

**Issues and bug files.** With "needs work", the issues are listed with a suggested action each (`/frg:fix`). With seven or more, it asks you to check whether the spec or the plan was wrong first. You can then file all, some or none of the issues as bug files. Each file in `bugs/` gets the next free number (checked across all worktrees) and holds the acceptance criterion, the expected and actual behaviour, the files by area rather than line number, the evidence, and the other bugs filed in the same batch. That is enough context for a fresh session, and one `/frg:fix` with all the files fixes them together.

Source: `.claude/commands/frg/verify.md`, `.claude/commands/_verify-issues.md`, `.claude/commands/_second-pass.md`, `.claude/commands/_intent-check.md`, `.claude/storage-rules.md` → "Bug Report Rules"

---

## /frg:finalize: packing the feature for a pull request

`/frg:finalize` does not check the code again; it relies on `/frg:verify`, and stops when its verdict is not APPROVED or the code changed since. It writes the record of the feature, teaches the checklists, writes the docs, and squashes the work-in-progress commits into one.

**Gate check.** With no argument it takes the feature of the checked-out `spec/<directory>` branch, else the one Complete feature without a summary (with several it asks you to name one). It stops if the spec is not Complete, if any task is not Complete, if the last verify did not approve the feature (also when an earlier one did), or if product code changed after the verify: then you verify again, or say that it goes on without, and [your words stand in the summary](machine-checks.md#the-verdict-of-the-full-path). The changed files come from git (the diff against the merge base, as `/frg:review` takes them), so the fixes made after the tasks are included. When the project sets an integration branch in `.claude/quality-profile.json`, `check-task-evidence.py` also checks that every newly completed task has real Completion Notes, a review record that does not block, and its own commit. Projects that keep one decision file per unit of work also run the decision-record check. If there are no `[WIP]` or `[checkpoint]` commits of this feature, there is nothing to finalize and it says so. An earlier run that was interrupted is continued where it stopped, also inside a squash or between the two repositories.

**Feature summary.** `specs/<feature>/summary.md` is the record of the feature, ready to paste into a PR: what was built (in user-facing words), one line per task, the files changed grouped by area, the key decisions, the deviations from the plan, the acceptance criteria, the values you have still to give (with the setting that reads each), the serious defects you chose to leave, the structural follow-ups (hub edits and copies the plan did not decide), and a "Checks not run" section. That section lists every review, verification or gate check that did not run or was covered by another agent, collected from `review.md`, `verification.md` (tests or a build that were skipped among it) and the gate reports, so a skipped check is visible in the PR. The summary is written before the squash because it reads the work-in-progress history. The audit gate counts finished features by these files (see [setup and configuration](setup-and-configuration.md#6-the-quality-profile)).

**Escape analysis.** Every defect found during the feature is listed in `specs/<feature>/escapes.md`: gate findings that needed a fix, Critical findings from the task reviews, review findings that needed a fix, bugs filed against this spec, and defects you reported in the session. For each one it records where the defect was introduced (spec, plan, breakdown, code, test, config), where it was found, and the earliest gate that should have caught it. A one-line summary counts the defects caught at each stage. For every defect that slipped past the gate that should have caught it, one general, reusable check is added to that gate's checklist, worded as a check rather than as the specific bug, or the origin is added to an existing item that already covers it. This is how your checklists grow from your own project's misses. The phase is skipped when the project has no checklists. When defects of two features meet in one check, finalize tells you that a constitution rule may be due; you decide ([when the constitution changes](setup-and-configuration.md#43-when-the-constitution-and-claudemd-change)).

**Structural hand-off.** When the project uses ratchets, any count the feature lowered gets its baseline lowered and committed, so the gain cannot be lost later. The hub edits and copies that `/frg:review` left undecided are in the summary's structural follow-ups.

**Feature documentation.** The tech-writer agent brings the documents that cover the changed files in line with the feature, or writes one for a new area, in the [document structure](setup-and-configuration.md#the-structure-of-a-document); a script checks the result. It does not add comments to source files; a doc comment the feature made wrong is corrected, checked and committed with the docs. It documents the whole feature, with the fixes made on the way; `/frg:fix` writes no docs before this point. It runs on its own model (`sonnet`); the model choices are in [agents](agents.md#model-tiers). If it decides no docs are needed (an internal refactoring, for example), that is accepted. If it fails, finalize warns and goes on. For every rule agreed in the spec and your answers it says which line of a document now holds it; a rule that ends up in none is named to you at the end, with the reason and the document it belongs to.

**Pre-scaffolding notes.** On a new project, setup leaves placeholder text marked "update after scaffolding" in `CLAUDE.md`, the config and the agents. If this feature created what a placeholder describes (a real command, a real path), the placeholder is replaced with the real value; the rest are listed in the final report.

**The squash.** All `[WIP]` and `[checkpoint]` commits become one commit. On the feature's `spec/` branch the base is where the branch left the default branch, local or remote, whichever is later (after a rebase the local one is behind). On any other branch, and in the client repository, it is the commit before the feature's first work commit, so older commits stay as they are, a client's own old `[WIP]` commit included. When the base is not certain (no base branch resolves, another branch or another feature holds some of the commits), it asks. The message follows the commit convention in `CLAUDE.md`. If any commit to squash is already on the remote branch, the squash is skipped with a warning, so shared history is never rewritten. A commit that a git hook of the project refuses is undone, with the `[WIP]` commits back in place. In wrapper mode the client repository is squashed too: the ticket key is taken from its branch name, the description from the spec overview (without Forge ids the client repository cannot resolve), and you confirm or edit the proposed message. That commit has no AI attribution and no conventional-commit prefix.

**Closing the session state.** `session-state.md` is overwritten with a "no active feature" snapshot: the final commit hashes, the reminder that nothing was pushed and no PR was created, and the open follow-ups the next session must know, from the feature's own files. Later sessions (a fix, a question) then do not mistake the finished feature's last task for current work.

The final report shows the commit, the size of the change, the docs result, the escape-analysis counts, checklist items added, ratchets lowered, structural follow-ups, and "Feature is ready for PR". Finalize does not start any other command.

Source: `.claude/commands/frg/finalize.md`

---

## Machine checks used in this half

These scripts and hooks run as code, not as instructions Claude might forget. Details are in [machine-checks.md](machine-checks.md).

| Check | Where it runs |
|-------|---------------|
| `scripts/forge/gate.sh` | Every type check, lint, build and test run: keeps the full output in a log, shows only the result and first errors |
| `scripts/forge/task-review.py` + hook `task-review-guard.py` | Writes the per-task review record and refuses the task's final commit without a matching one |
| Hook `context-guard.py` | Before Claude Code compacts, has Claude write its state into the files; without a compaction window, pauses the batch |
| `scripts/forge/new-exports.py`, `ratchet.py`, `comment_lint.py` | Inputs to the per-task review and to `/frg:review` |
| `check-canonical-sources.py`, `hub-files.py`, `comment-claims.py` | `/frg:review`'s adoption, structural and comment-truth parts |
| `check-task-evidence.py`, `check-decision-records.py` | `/frg:finalize`'s gate check |
| `audit-gate.py` | Counts features finalized since the last audit |

In autonomous mode (`/frg:conduct`) the questions in this half get fixed answers: review findings are always fixed, checkpoints continue, recovery resumes only its own task, and every Critical `/frg:verify` issue is filed as a bug (Warnings go to the feature's open items). Unanswered intent questions are the exception: they stop the run and come back to you. See [autonomous-mode.md](autonomous-mode.md).
