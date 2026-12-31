# Other commands

The normal way of a task is [`/frg:light`](light-path.md). The full path (`/frg:research` → `/frg:specify` → `/frg:plan` → `/frg:breakdown` → `/frg:implement` → `/frg:review` → `/frg:verify` → `/frg:finalize`) runs when you ask for it or when nobody is there to answer. Everything on this page runs on its own, beside these two. One of these commands changes code (`/frg:fix`), some only read and report (`/frg:security`, `/frg:audit`, `/frg:review-pr`, `/frg:evaluate`), and some only write a file for later (`/frg:report-bug`, `/frg:decompose`, `/frg:refresh-docs`).

## Which command for which situation

| Situation | Command |
|---|---|
| A bug with one cause: one wrong value, a missing check, a null reference | `/frg:fix "what is wrong"` |
| New or changed behaviour, large or small | name it, or `/frg:light "the change"` |
| A bug you noticed but do not want to fix right now | `/frg:report-bug "what is wrong"`, later `/frg:fix bugs/NNN-....md` |
| Code that works but is badly structured (long function, deep nesting, copies), behaviour stays the same | `/frg:light` (`/refactor` was removed) |
| A bug that needs a product, design or architecture decision | `/frg:light` |
| "Is this file / folder / my uncommitted work safe?" | `/frg:security` |
| A periodic second opinion on the whole codebase, or the audit gate says an audit is due | `/frg:audit` or `/frg:audit --since-last` |
| A pull request that was written without Forge (no spec), or local commits before you push them | `/frg:review-pr <number>`, `/frg:review-pr <base>...<branch>` |
| A request too large for one piece of work, to be divided into parts | `/frg:decompose "the intent"` |
| A list of tickets, and you want to know how big each one is before anyone starts | `/frg:evaluate <keys, a filter, a file or a list>` |
| `docs/` has fallen behind the code | `/frg:refresh-docs` |

`/frg:fix` diagnoses first, waits for your approval, hands the code change to an agent, verifies, runs a separate code review and a separate test assessment, asks the tech-writer about docs (not on a feature still being built), and squashes everything into one commit, which is refused while the review or the checks do not cover the code.

---

## /frg:fix: bugs

### When to use it, and when not

`/frg:fix` repairs what does not do what it was built to do, with the project's agents and the constitution's rules. It fits a bug with one cause, in however many files, whose repair needs no design or architecture decision, changes no contract others use, no stored data and no permission, and stays in the module of the cause. It also builds different behaviour that you chose for a finding ("fix now"). A change you ask for in words goes to [`/frg:light`](light-path.md), which `/frg:fix` then starts for you.

The scope is checked twice. Early on, when a bug goes beyond that, `/frg:fix` tells you so, recommends a task of its own instead (`/frg:light`), and asks whether to go on anyway ("not recommended"). It is checked again at the diagnosis gate. A file the fix touched beyond the approved ones is reverted unless compilation needs it. In autonomous mode the run stops too. When only the reach is in question (a contract, stored data, a permission, another module), the conductor asks you and a yes goes on; a larger bug is reported as blocked, with a task of its own as the way (see [autonomous mode](autonomous-mode.md)).

Before it looks for the bug, `/frg:fix` stops if `constitution.md` has not been filled in yet (run `/frg:constitute` first).

### The kinds of input

| You type | What `/frg:fix` treats it as |
|---|---|
| `/frg:fix "the cart total is null when..."` (optionally `--file path`) | A bug described in words |
| `/frg:fix bugs/003-null-cart-total.md` | A bug file (from `/frg:report-bug` or from `/frg:verify`). Its description, expected and actual behaviour, evidence and files are read. Its status goes from Open to In Progress when the fix starts, so a fix you stop at the diagnosis leaves it Open. If the path does not exist, `/frg:fix` stops and lists the open bugs; if the bug is already Fixed, it asks whether it came back |
| `/frg:fix specs/PROJ-123-page-size/review.md` (optionally with ids: `REV-1 REV-4`), or `/frg:fix bugs/003-….md bugs/004-….md` | Several findings in one run: those the review lists under "Fix now", or the ones you name (next section) |
| `/frg:fix "make the default page size 50"` | Different behaviour: `/frg:light` takes over |
| `/frg:fix specs/PROJ-123-page-size` | Stops: a change spec that is not built belongs to `/frg:light`, tasks to `/frg:implement` |

### Step by step, for a bug

1. **Recovery check.** If `.claude/wip.md` exists, a previous `/frg:fix` was interrupted, and you are offered recovery options first (see [build to finish](feature-flow-build-to-finish.md) for recovery).
2. **Load context.** It reads the constitution, the project memory (`.claude/memory/MEMORY.md`) and `CLAUDE.md`. It stops at once if anything is staged in git (or, in wrapper mode, if the source repository has any uncommitted change), so your own work never ends up in the fix's commits; commit, stash or unstage it and run `/frg:fix` again.
3. **Find the code.** Starting from `--file` or from a search on error messages and names, it reads the related files until the cause is shown. It warns (without blocking) if a pending task of some feature targets the same files, because you may get merge conflicts later. It also reads the documents in `docs/` that cover the affected files.
4. **Scope check** (above). It runs again at the diagnosis gate.
5. **Diagnose.** The root cause is found before any code is written. For a runtime error (crash, white screen, failing API call) the runtime-debugger agent investigates in diagnose-only mode. For a logic error the code path is traced by hand. For a build error the type check or build is run and each error traced to its source.
6. **Class sweep.** The defect is named as a class ("a missing null check on API responses"), not just this instance, and the code is searched for siblings of the same class. A guard for the whole class (a constraint, a shared validator, a catalog test) is preferred over patching one call site. The siblings are shown at the diagnosis gate, where you decide which of them this fix covers; the others are named in the report, and it offers bug files for them.
7. **Diagnosis gate.** You see the bug, root cause, files with line numbers, the proposed approach, the test decision (the regression test the fix will add, or none with a reason), which agent will make the fix (chosen by the layer of the file, falling back to `architect`), the risk, the siblings of the same class, and the other copies of the faulty logic with the ones the fix changes. **Nothing is changed until you agree.** In autonomous mode the diagnosis is self-confirmed only when there is evidence (a reproduction, a failing test, or a quoted code path), and the later prompts call it self-confirmed, not approved; a self-confirmed diagnosis decides no copies.

   When the session runs on more than the build needs (`MODEL_DO` at effort `medium`), the same message says that you may also build in a new session. A plain yes builds here. For the new session the approved diagnosis is written whole into the bug's file under `bugs/` (made when there is none), as `## Approved Diagnosis`, uncommitted. `/frg:fix bugs/<file>` there goes on from it: no second diagnosis, no second yes, no question about the model. When one of the files it names has changed since or is not there, a line of it is missing, or the bug is Fixed, it does not count: it is renamed `## Earlier Diagnosis`, and the diagnosis is made again. A fix that crashed after it had begun goes through the recovery instead. The section holds for the same folder; another worktree has it only when you bring the file there. Not for different behaviour, several findings or autonomous mode.
8. **Pre-flight and checkpoint.** It checks the fix against the non-negotiable constitution rules and memory warnings, checks that the target files are clean in git and that nothing is staged, then makes an empty checkpoint commit and writes `.claude/wip.md` (the crash-recovery marker; it is gitignored and never committed). The marker holds the approved diagnosis and the bug file, so a session that resumes after a crash fixes what you approved and closes the right bug. It also lists the files that were already changed or untracked before the fix, so the scope check later leaves them alone. The fixing agent starts only when the marker is there. When Claude Code refuses to write it, the fix goes on: you are told that it cannot be resumed after a crash and which commit is its checkpoint, and the `[WIP]` commits and the empty checkpoint commit stay: nothing squashes them later, except `/frg:finalize` on a feature's branch. In wrapper mode the fix stops instead when the source repository holds uncommitted files of yours.
9. **Apply the fix.** The selected agent makes the change. `/frg:fix` itself does not write the code; it orchestrates. The agent gets the diagnosis, the approved test decision (it writes the regression test with the fix), the file contents, related docs, where to search before adding anything new, the project's existing types, and the same rules `/frg:implement`'s agents get (constitution sections, type checker and linter, the comment rule, a `Reuse check:` line per new export, the test rules), plus its own: smallest possible change, no refactoring, no "while I'm here" improvements, fix every copy the approved diagnosis lists, no debug leftovers.
10. **Verify, with self-repair.** The same checks as `/frg:implement`: the changed files against the diagnosis's files (an out-of-scope file the fix changed is reverted unless compilation needs it), type check, lint, build (when a build command is configured) and the tests next to the changed files, all through `scripts/forge/gate.sh`, which keeps only the result and the first errors in the conversation. It also checks that the root cause is really addressed and the happy path still works. If something fails, a repair agent (the same agent that made the fix) gets up to 3 attempts; after the third failure it stops and keeps the work-in-progress for you to inspect.
11. **Code review.** The code-reviewer agent reviews every changed file, the fix's test included, with the same inputs as `/frg:implement`'s task review: the review checklists, the new exports, the existing types, copies of logic and the comment check. The verdict follows the findings: any Critical is BLOCK, any Warning is WARNINGS, otherwise APPROVE. On BLOCK or WARNINGS you choose: address now, continue (WARNINGS only; the Warnings go to the report's open findings), or stop. The reviewer records its verdict and the commit it saw in `.claude/wip.md`; the squash asks for it. A Critical fix gets one more review, together with tests added since; repeated lines in test files are a Warning and start no repair of their own, unless a rule of your project that names test code is stricter; a Warning fix is confirmed by re-running the checks. In autonomous mode every finding is addressed, except a Warning that contradicts a decision recorded with its source (your answer, the spec, an approved diagnosis), which goes to the open findings with that source quoted. Findings whose fix would reword `CLAUDE.md`, an agent file or the project config are reported to you, not changed.
12. **Test assessment.** The qa-engineer agent checks the fix's tests independently: would the regression test fail without the fix, does an old test still assert the changed behaviour, does the reason of a "no test" decision hold. It writes a test only for a gap it names (by the project's test rules, `_test-rules.md`), and such a test gets the checks and is part of that one further review.
13. **Documentation.** Not on the branch of a feature still being built: there `/frg:finalize` documents the fix with the feature. Any other fix is documented here. The tech-writer agent decides whether docs or doc comments are now wrong. Restoring behaviour that was already documented is a valid "no update needed". When it corrects a doc comment in a source file, the type check and lint run again. It answers for each rule the diagnosis agreed: which line of a document says it now. One that is in no document is named in the report, with the document it belongs to.
14. **Commit and clean up.** All the work-in-progress commits, and the empty checkpoint, are squashed into one commit `fix(<area>): <description>`, unless they were already pushed, in which case they are left as they are. A commit among them that the fix did not make stops the squash and is shown to you. The squash is also refused, with nothing changed, unless the last code review covers the code as it stands and does not block, the last checks on it passed, and no code but your own is left uncommitted; it says what is missing and what to do. What could not run, or what you did not want, passes with a stated reason, which the report repeats under **Not checked** (see [machine checks](machine-checks.md#the-close-of-a-fix)). A bug file gets status Fixed, the date and fix notes (root cause, what changed, the commit), committed on its own; a bug that belongs to a feature ends with the next step, `/frg:verify`. `wip.md` is deleted by a command of its own (Claude Code refuses it inside a longer one) and a report is printed, with an open-findings line for Warnings you chose to continue past.
15. **Memory and session state.** A pattern likely to recur goes into project memory; routine fixes do not. If `.claude/session-state.md` exists it is updated.

The code review (step 11) and the test assessment (step 12) always run as separate agents, even when the change looks trivial.

**Copied logic.** When the faulty logic is copied elsewhere in the codebase (found with `scripts/forge/ratchet.py copies` or by search), fixing only one copy leaves the bug in the others. The fix either extracts one shared definition and fixes it once, when that stays within the affected files and their direct consumers, or fixes every copy the diagnosis you approved (for different behaviour, your answers) lists (their files count as the fix's files) and lists them in the report. A copy the diagnosis does not list is extracted or reported, never kept by the fix on its own; a self-confirmed diagnosis (autonomous mode) decides none.

### Several findings in one run

One run takes up to six findings, the most severe first; for more, the report prints the command that takes the rest. You see all diagnoses in one message and answer once. Findings with one cause become one fix. Each fix gets its own agent, its own failing-first test and a quick check; then the whole change, not each fix, gets the full check, the code review, the test assessment and one commit. A repaired Critical or a test added late gets one more review, never a third.

One bad finding does not stop the others. Each ends with an outcome of its own: **fixed**; **not true**, with the code that shows it (its bug file closes as "not a defect"); **not fixed**, with the reason: too large for `/frg:fix`, it excludes another fix, your uncommitted edit is in its file, or it still failed after three attempts and was taken back; or **not started**. After a crash the run goes on with the findings that have no outcome yet; for a report named without ids these are the ones the run had started with. When every fix was taken back but the records changed, they become one `docs(...)` commit.

A serious defect that the spec asks for or does not mention (data lost or doubled, a wrong state shown, a dead end) is put to you as a question instead of being closed. A finding that needs different behaviour is fixed in the same run once you have said what it should do. What you already answered (an Include or "fix now" answer) is not asked again, also for a single bug file.

### When a finding asks for different behaviour

`/frg:fix` then reads an extra file (`_fix-change.md`) that replaces a few steps. Everything else above runs as written.

Instead of a diagnosis, `/frg:fix` states **Now** (the current behaviour, with the code path quoted), **After** (the behaviour you chose) and the files. It then lists each reasonable reading of it that would lead to different code and asks you about each one, one at a time, with a recommended answer. Anything that would delete, overwrite, untick or clear what a user entered or saved, or move money or stock, is asked explicitly, with the option that loses no data as the default. If your answers open a decision bigger than the finding, it stops and recommends `/frg:light`. When the logic being changed exists in several copies, it asks which copies change (recommended: every copy that implements the same rule). There is no class sweep, since that is a search for defects.

When the change alters or ends a business rule that you confirmed before, or one of the constitution, you are asked about it in a message of its own, with the words of today and the new ones, after a script has checked them ([where a business rule goes](setup-and-configuration.md#where-a-business-rule-goes)).

The gate then shows Now, After, files, approach, agent, risk, the business rules and your answers; **your confirmation is the approval**. The agent is told "make the smallest change that delivers After" and "no behaviour beyond After". Verification checks that After holds. The test decision is part of the gate: tests that assert the old behaviour are updated and After gets its test, both written by the agent with the change. At the end, the commits are squashed into `feat(<area>): <After>` (a changed default or text counts as `feat` too). A bug file used as input gets Now, After, the files and the commit.

### What it writes and commits

| Output | When |
|---|---|
| One commit `fix(...)` or `feat(...)` | Bug or different behaviour (squashed from the work-in-progress commits, unless already pushed) |
| Bug file updated (In Progress, then Fixed with notes) | Input was a bug file |
| `docs/` changes, regression tests | When the tech-writer or qa-engineer decided they were needed; included in the commit |
| Project memory entry | Only for a pattern worth remembering |

In wrapper mode (Forge in its own folder next to the real repository; see [install and files](install-update-files.md)), `/frg:fix` needs the source repository clean at the start, names in the diagnosis the branch the code goes to, a new one when the base branch is checked out there ([the branch in the source repository](install-update-files.md#wrapper-mode-end-to-end)), records its current commit as the checkpoint (no extra commit), commits there with every work-in-progress commit, and at the end proposes a source commit message in the form `[PROJ-123] - Description` (the key comes from the bug's feature, else from the source branch name) and asks you to confirm it. Source commits carry no AI attribution, no conventional prefixes and no Forge ids.

Source: `.claude/commands/frg/fix.md`, `.claude/commands/_fix-findings.md`, `.claude/commands/_fix-docs.md`, `.claude/commands/_fix-change.md`, `.claude/commands/_fix-handover.md`, `.claude/commands/_serious-defect.md`, `.claude/commands/_implement-pipeline.md`, `.claude/commands/_source-repo.md`

---

## /frg:report-bug: write a bug down for later

`/frg:report-bug` only records a bug; it does not diagnose or fix anything. Use it when you notice something mid-task and do not want to switch context.

You give a description, and optionally `--file` (the suspected file; a missing file only produces a warning) and `--severity` (Critical, Warning or Info; default Warning, Critical only when you say so or core functionality is broken). It finds the next free number by scanning `bugs/` in this folder **and in every other git worktree** of the repository, so bugs filed in parallel worktrees do not collide on merge. It then writes `bugs/NNN-short-slug.md` with status Open, source `manual`, today's date, the description, the file table and any evidence you mentioned. Several bugs in one message become several files. When an open bug already describes the same defect, it asks whether to add your report to that one. It does not commit.

It ends by printing the two ways forward: `/frg:fix bugs/NNN-....md` for a small bug, or a `/frg:light` line that names the bug file for a large one.

**The bug file.** Bug files have a status lifecycle of Open → In Progress (while `/frg:fix` works on it) → Fixed. Besides `/frg:report-bug`, `/frg:verify` can create them in a batch for problems found during verification; those files also carry the feature, the acceptance criterion, expected and actual behaviour, and links to the other bugs of the same batch. The file table should name the area or function rather than line numbers, because lines shift once other fixes land. You can also set the status by hand if you fix a bug outside the workflow.

Source: `.claude/commands/frg/report-bug.md`, `.claude/storage-rules.md` (Bug Report Rules)

---

## /frg:security: a read-only security review

`/frg:security` runs the security-reviewer agent on a target and prints a report. It never edits, fixes or commits anything.

| Argument | What is reviewed |
|---|---|
| (empty) | Your uncommitted changes, new files included, without Forge's own files (in wrapper mode, those of the source repository); above 20 files, chosen as for a directory. If there are none, it says so and stops |
| A file, optionally with a line range | That file, or the findings in those lines, plus the callers that bring outside input into it and the code it hands data to; beyond 20 the riskiest are read and the rest listed as not checked |
| A directory | Its source files; above 20, the ones handling user input, auth, API calls, storage and files come first |
| `--full` | The whole codebase: one agent under 50 files, one agent per top-level module for 50 to 200, and above 200 a sample of the riskiest files (entry points, auth, API handlers, data access, configuration, input handling, file operations) per module |

A full scan stays inside the project's search scopes and runs up to four agents at once. The agent gets the constitution's security-related rules (project rules override generic advice) and the security pitfalls from memory. The report groups findings as Critical (exploit risk), High, Medium and Info, each with file and line, a CWE id for Critical and High, and a concrete fix. It always ends with a **Not Checked** section (dependency vulnerabilities, runtime behaviour, infrastructure, cryptography correctness), because this is code review and not a penetration test; it also counts the files in scope that were not read and names each module whose agent gave no report. Nothing is saved: take a finding to `/frg:fix`, or keep it with `/frg:report-bug`.

Note the default: empty means uncommitted changes here, while for `/frg:audit` empty means the whole codebase.

Source: `.claude/commands/frg/security.md`

---

## /frg:audit: an adversarial second opinion on the codebase

`/frg:audit` is a periodic, whole-codebase quality audit. Per-feature `/frg:review` looks at one feature; `/frg:audit` looks across features for drift, contradictions and copied logic. It never changes source code. It writes a dated report and, in broad mode, a few checklist items, and leaves both uncommitted. No other command ever runs it.

### Modes

| Argument | Mode |
|---|---|
| (empty) or `--full` | Broad: the whole codebase |
| `--since-last` | Broad, but only over the files changed since the previous audit (the commit that added its report; without one, or in wrapper mode, the report's date), plus the files that the previous audit's open themes cite (so a theme is re-measured even where nothing changed). Falls back to `--full` when there is no previous audit |
| A file, a directory, or `--uncommitted` (new untracked files included) | Narrow: a deep dive on one target |

Narrow mode is simpler: no look at past reviews, no splitting by module, a Top 5 instead of a Top 10, and no structural lens, themes or triage (a single target cannot show cross-module structure).

### Adversarial mode

Up to four agents run, whichever are installed: code-reviewer, architect, qa-engineer and security-reviewer (if none is installed, the audit stops and points to `/frg:setup-wizard`). Each gets its normal instructions plus an **adversarial preamble**: argue with the code, question every assumption, treat every comment as a claim to check and every name as a contract, assume the bug the team missed exists. Each also gets a **mislogic checklist** of examples (names that lie, comments that lie, off-by-one and inverted conditions, two files encoding the same rule differently, configuration that contradicts itself, swallowed errors, validation after use, dead code, leftovers of cut features). Each agent has its own focus:

- **code-reviewer**: naming-versus-behaviour mismatches, lying comments, dead branches, copy-paste bugs.
- **architect**: cross-module contradictions and layering drift ("two files that can't both be right").
- **qa-engineer**: untested public functions in business-logic modules, reported as logic blind spots. It writes no tests.
- **security-reviewer**: security drift in old code that recent features did not touch.

The prompt ends with a reminder that adversarial mode is in force, so the latest instruction wins over the agents' usual polite tone. The agents run in batches (code-reviewer and architect, then qa-engineer and security-reviewer, then, in broad mode, the structural lens), and, when the scan is split by module (50–200 source files; above that it samples the riskiest files), one module at a time, to avoid filling the context.

### The grounding rule

Adversarial mode invites invented findings, so every finding must carry a **verbatim quote** from the file plus a confidence level (Certain, Likely, Speculative). The prompt draws the line explicitly: a grounded false positive is acceptable, a fabrication is forbidden. An agent reports at most 30 findings, by severity, then confidence, in temporary files with a fixed format. What a limit left out (findings, clusters, concepts) is counted in the report under "Not Audited", with a line for each Critical or High.

`/frg:audit` then checks every finding mechanically before accepting it: the file must exist, the line number must be inside the file, the quoted evidence must appear literally near that line (whitespace aside), and the evidence and pattern fields must not be empty. A failing finding is discarded and counted; a high count of quote failures in the report means the agents are hallucinating. Merging is also mechanical: two agents reporting the same file, line and pattern become one finding marked as cross-agent consensus, one severity level higher. Differently worded findings are never merged by judgement. A fixed formula (severity × confidence × a cross-agent bonus) then picks the Top 10. Constitution violations are always Critical.

### The structural lens (broad mode only)

The mislogic hunt reads file by file and cannot see that one rule is written in five places. The structural lens is one extra pass by the architect agent over the whole search scope (never split by module) that measures structure:

1. **Measurements**: the counts of the project's ratchets (counted rules such as clone counts, run through `scripts/forge/ratchet.py`) against their baseline and the previous audit. Optionally, a semantic clone detector looks for code that does the same thing written differently; this runs locally and only when the project enabled it.
2. **Concept inventory**: the things that must have exactly one definition, such as derived figures, business rules, closed sets (kinds, statuses, roles), cross-cutting helpers, shared exports and families of near-identical operations. The project's canonical sources registry, if it has one, is the starting point.
3. **Derivations**: for each concept, every other place that computes it, searched by name, signature and meaning. Copies that differ are Critical, since they have already drifted.
4. **Variation points**: concepts that will gain variants (from a planning document, a second implementation, or branching on a closed set outside one registry) and have no seam to isolate them. A missing abstraction is never reported without such a signal.
5. **Responsibility placement**: imports against the declared layers, the largest units of each layer, hub files that register modules by string, figures computed away from the module that owns the data, and existing seams that are bypassed.
6. **Themes**: findings grouped by root cause, one concept or one missing seam per theme.

Which scopes, layers, registry and ratchets are used comes from `.claude/quality-profile.json`; when a key is unset, the lens falls back to its own searches and the constitution (see [setup and configuration](setup-and-configuration.md)).

### Report, themes and learning

The report goes to `audits/YYYY-MM-DD-audit.md` at the workspace root (never inside the source folder, even in wrapper mode; a second run on the same day adds `-2`). On the first run `audits/.gitignore` is created to keep the temporary agent files out of git.

**The findings register.** A broad audit keeps what it finds in `audits/register/`, so the next audit, by you or a colleague, starts from it instead of re-reading old reviews. It follows the "clean as you code" practice of tools such as SonarQube: only new code may block. `scripts/forge/audit-register.py` runs `git blame` on each finding's quoted line (ignoring whitespace changes and lines moved inside the file) and compares its date with the day Forge was installed (the first commit of `.claude/template-version`). A shallow clone is refused, since it dates every old line at its boundary commit: run `git fetch --unshallow` first. A workspace that is not in git counts only uncommitted lines as new:

- **New code**: one small file per Critical or High finding. Its name is a hash of the file, the rule and the quoted line (its longest evidence line). Every finding carries a rule id from a fixed list (`audit-register.py rules`: `naming-lie`, `dead-code`, `duplicate-derivation`, `security`…), so the same finding found by two people is the same file, as a SARIF fingerprint makes it in code scanning. A known finding only gets another "seen" line, and the agents get the open list with "do not report these again". At most 15 new High findings per audit and 60 open High findings in all are registered (Critical always); the rest stay in the report.
- **Old code** is debt: one file per source file with that file's Critical and High counts and rules as of each audit, like a static analyser's baseline. It never blocks: a theme whose findings are all old code is drafted as `touch-rule` (fix it when a change touches the file) and is never escalated. When an audit reads the file and finds no old-code problem there, the debt is cleared (an audit whose agents miss a problem clears it; the next one that finds it restores it). On a legacy project the first audit therefore reports "old-code debt: N findings in M files" with the ten worst files, not hundreds of blocking items.

At the start of an audit each open finding is checked mechanically: its quoted line still in the file means seen again, gone means closed (a closed finding is dropped 30 days later; found again before that, it reopens). `audit-register.py accept <id> --reason "..."` records a finding the team will not fix: it is not counted, never reopens, and closes when its line goes; `close <id> --reason` closes one whose fix left the line unchanged. Severity never rises with the number of sightings. Lines are only appended and `audits/.gitattributes` gives the folder git's built-in union merge; a finding's state comes from the dates of its lines, so either merge direction gives the same answer. Some hosts' web merge ignores merge attributes: if a pull request shows a conflict in `audits/register/`, merge the base branch locally; a record deleted on one side and appended to on the other is a modify/delete conflict: `git rm` it. A narrow audit does not touch the register.

The **learning step** names, for each root cause, the earliest gate that should have caught it (spec, plan, breakdown, task review, test lens, or a machine check) and adds at most one generic item to that gate's checklist in `.claude/checklists/` (the same checklists `/frg:finalize`'s learning step writes). The item is worded as a check, never as this project's instance.

### The audit gate

When the project's quality profile sets `auditGate` (the setup wizard turns it on by default), audits become part of the rhythm rather than something you remember to do:

- An audit is **due after every 3 merged feature specs** (the threshold is `auditGate.every`, 3 by default). A feature counts once `/frg:finalize` has written its `summary.md` and it has landed on the integration branch. Remediation specs that fix audit themes do not count.
- An audit counts only when a commit on the integration branch adds its report, so after `/frg:audit` you **triage** the table (confirm or change dispositions, blocking flags and machine checks), file one issue per blocking theme and put its number in the row, then commit and merge the report. Without an issue tracker, the triage table itself is the record and blocking rows carry `-`.
- While an audit is due, untriaged, or a blocking issue is still open, `/frg:light` asks before it goes on, `/frg:research` stops before its search, and `/frg:specify` before a new feature spec (time passes between them), shows the reason and asks: run `/frg:audit` first, or start anyway (the spec header then records your reason; `/frg:specify` asks again only when a new reason has come up). Autonomous mode always stops. A remediation spec that names the blocking issues (or theme ids) it fixes may start while the gate is closed, but never while the last audit is untriaged.
- With `auditGate.mode` set to `advisory`, the gate never refuses a feature spec: the reasons are printed and the spec starts. The default is `blocking`. In autonomous mode an advisory gate never causes STOP 8.
- `python3 scripts/forge/audit-gate.py status` shows whether the gate is open; `triage-check --report audits/<file>` validates your triage before you commit.

`/frg:audit --since-last` is the audit for this cadence; a full audit runs whenever you ask for one. The script's verbs and exit codes are in [machine checks](machine-checks.md#audit-gatepy).

Source: `.claude/commands/frg/audit.md`, `scripts/forge/audit-gate.py`

---

## /frg:review-pr: a strict review of a pull request without a spec

`/frg:review-pr` reviews a pull request from the outside, without a spec: mostly one that never went through Forge, with no per-task reviews and no constitution checks along the way. It runs the same agents as `/frg:review` plus a constitution and architecture pass and a bug pass. The author's skill level is unknown, so nothing gets the benefit of the doubt: every claim is checked in the code. Severities follow the effect, so a broken rule alone does not block here, as it does in `/frg:review`. To review a feature against its spec, use `/frg:review` instead. The conductor starts this review itself on every finished feature, as a separate session; see [the independent review](autonomous-mode.md#the-independent-review).

You pass a PR number, a PR URL of this repository, or an issue key (which is resolved to a PR by search; with several matches you pick one, with none it stops, it never guesses).

Or you pass a **local range**, `/frg:review-pr main...feature/cart`, for commits that are not pushed: the review reads them from git and needs no host and none of the `PR_*` commands. In a wrapper project both sides are branches or commits of the source repository. The ticket key comes from the branch name or the commit messages. Text after the range (or after the PR number) is your request in your own words: it is a source of criteria, and the main one when no ticket is found. Without either, the commit messages are, marked as the author's claim. A range that does not resolve, or in which the branch has nothing new, stops the command with the reason.

### Configuration

Everything comes from `.claude/project-config.json`, set by `/frg:setup-wizard` (the pull requests and issue tracker question) or by hand:

| Key | What it is |
|---|---|
| `PR_VIEW_COMMAND`, `PR_DIFF_COMMAND` | Required. Commands that print the PR's details and its diff (`<N>` is the PR number). The wizard has presets for GitHub (`gh`) and GitLab (`glab`); any host works with its own commands |
| `PR_SEARCH_COMMAND` | Optional. Finds PRs that mention an issue key, so you can pass a key instead of a number |
| `PR_HEAD_REF`, `PR_REMOTE` | Optional. Where to fetch the PR's head commit, so agents can read the changed files as they are in the PR rather than only the diff |
| `PR_CHECK_COMMAND` | Optional, off by default. One command that runs the project's tests on the PR, in a temporary checkout. It executes code the PR's author wrote, so set it only where you trust the authors |
| `ISSUE_TRACKER` | `jira`, `github` or `none` (default) |
| `ISSUE_KEY_PATTERN` | The shape of an issue key; defaults depend on the tracker |
| `JIRA_MCP_SERVER`, `JIRA_SITE` | Which MCP server and site serve Jira |

Without the two required commands a pull request review stops and says what to set. It only ever uses the configured commands and tracker; it never falls back to another host.

#### What the project shows of a pull request

A pull request of this repository that a ticket or a document links to is read with `PR_VIEW_COMMAND` and `PR_DIFF_COMMAND` in every session, not only in a review: a sentence in `.claude/rules/forge.md` says so. A project whose commands leave something out therefore needs no such sentence in its tickets. Sessions and the project's agents load that file; the built-in Explore and Plan do not ([subagents](https://code.claude.com/docs/en/sub-agents)). `/frg:review-pr` goes on reading the changes through git.

It is a text, so it hides nothing for certain, and the local git history shows the same files. A file that must stay hidden needs a `Read(...)` rule under `permissions.deny` in the settings, which subagents inherit. That rule covers the file tools and the shell commands Claude Code recognises, not a script that opens the file itself ([permissions](https://code.claude.com/docs/en/permissions)).

### Where the criteria come from

The review judges the code against a numbered list of criteria, and it is careful about who said what. When the linked issue can be read, the criteria are the issue's summary and description plus the **reporter's** comments that answer or settle a point. The parent, the subtasks and the linked issues are read the same way (at most five), and a decision there that settles a point of this issue counts too. Other comments are context only. A comment describing an implementation is, from the PR's author, a claim to check against the code, and from anyone else, never a requirement. Anything marked provisional ("temporary", "until ... is answered") is an open question. The PR description is the author's claim to verify, not a criterion. With no tracker, or when no issue can be found, the criteria come from the PR description. A PR that names no issue at all, in a project with a tracker, gets a traceability warning.

Every agent is told that a defect against a requirement needs a criterion the code contradicts. Points the criteria do not settle, or criteria that disagree, go into a separate **Open questions** list with each side quoted (author and date) and what the code does. Open questions do not count toward the verdict.

When the session cannot reach the tracker, hand the ticket in yourself: paste its key, description, comments and related tickets after the first argument, or give them on standard input in print mode (`claude -p "/frg:review-pr 42" < ticket.md`). The review takes from it what it holds and asks the tracker only for what is missing (the reporter, comments, related tickets). It never takes a ticket from a file of the reviewed repository, which the author could have written.

### What runs

The PR head and base are fetched into temporary refs, and the head is checked out into a temporary directory outside the project (`scripts/forge/pr-tree.py`); both are removed before the command ends, and your working tree and branch are not touched. The agents search that checkout and read the parts they need. In a standalone project it holds your local `CLAUDE.md`, constitution, agents and scripts instead of the PR's, and none of the PR's `CLAUDE.md`, `AGENTS.md`, `.mcp.json` or `.claude/` in any folder, so an author cannot change the rules of the review; what the PR changes in those files is still reviewed from the diff. Each agent reads the diff from git itself, so a large pull request does not fill the session; `PR_DIFF_COMMAND` is the fallback when they cannot be fetched. When the view command cannot run (no `gh`, or a session that denies it), the review still reads the fetched commit and says what it does not know: title, author, description, issue. Forge's own records in the change (the `.md` files under `specs/`, `bugs/`, `research/`, `audits/`, `decompositions/`, and `.txt` under `specs/`) are left out of the diff and of the checkout, and the report says so; the reviewers are told not to open them anywhere, so the author's spec does not steer the review; code in folders with those names is reviewed. In a project that is a subfolder of its repository, the files of the change outside that folder are not reviewed either, and the report names each one. A PR with nothing else in it gets APPROVE with "no code changed". Then, in parallel and whatever the size of the diff: the code-reviewer at maximum strictness (constitution, architecture, and a search of the whole repository for existing patterns, so a new way of doing something the repository already does is a finding, and so is a hand-written type that overlaps a generated or shared one), a check that comments and docs in the PR tell the truth (only when the PR head could be fetched), the security-reviewer, the performance-analyst (or, without one, the code-reviewer answering the scale questions), the qa-engineer for test coverage and strength, and a **bug pass**: an agent on Opus that runs Claude Code's built-in `/code-review` on the same commits, without your constitution and checklists (`/code-review` itself follows `CLAUDE.md`, and the `REVIEW.md` on `origin`'s default branch). When that skill is switched off or fails, the report says that the bug pass did not run and the review goes on. A project skill of your own named `code-review` replaces the built-in one here too. The comment lint runs on the PR's commit, not on your working tree. Every check that did not run (an agent that is not installed, a checklist that is off) is listed under "Not reviewed". A tracker that cannot be read is listed there too; only a PR that names no issue gets the traceability warning.

### Verification and severity

Findings that name one defect are merged. Then a fresh agent on Opus, which knows neither who found what nor how it was rated, tries to refute each one that claims wrong behaviour, lost data, a security hole or a result not reached, and any other that was rated Critical or High; findings only about a comment, a name or a wording are not sent to it. It answers confirmed, refuted or unproven, and whether the base behaves the same. Only then the severity is set:

| Severity | When |
|---|---|
| Critical | Confirmed, and nothing in the code prevents it: users get wrong behaviour, data is lost or a security hole opens, new or worse than before; or the change does not reach a result it claims or attempts, also when it was like that before. An assumption about your data is named, it does not lower the severity. Also failed tests of `PR_CHECK_COMMAND` |
| Warning | Everything else: such a defect that needs an unlucky timing or is unproven; a part of the request that the change does not attempt; a slowdown at a realistic scale; a security weakness without a shown hole; a broken constitution rule, a duplicate, a departure from a pattern, a weak test; a comment or document that says something false |
| Info | Other comments, names, wording, also when the constitution has a rule for them; wrong behaviour that harms nobody |
| Pre-existing | A defect the base already has and the change was not asked to remove: listed apart, does not count |

Refuted findings are left out and counted in one line. A part of the ticket that a related ticket takes over is no defect. When the ticket cannot be read, a part that seems to be missing is an open question. `/frg:review`, `/frg:light` and `/frg:fix` keep their own severities.

The output is a report in chat only (nothing written to `specs/`, no comments posted on the PR) ending with a verdict: BLOCK for any Critical or a confirmed High security finding, REQUEST CHANGES for cheap-to-fix warnings, APPROVE WITH WARNINGS when the rest can be follow-up issues, or APPROVE. Under a BLOCK each blocking finding says which fact would lift it; whether it holds is for a person to decide, never the review. The review holds for the head commit it names; a new push needs a new run.

Source: `.claude/commands/frg/review-pr.md`, `.claude/commands/_review-pr-verdict.md`, `.claude/commands/_review-pr-config.md`

---

## /frg:decompose: divide a large request into parts

`/frg:decompose` turns a request too big for one piece of work into a tree of tickets. A **leaf** is one vertical slice the size of one feature, started on its own. A **container** (an epic, or a ticket with subtasks) only groups leaves. It reads code but never changes it.

**When.** The work is very large and [a foundation is missing](light-path.md#what-happens), or its parts wait for different things outside: an access, a decision, another team. Forge recommends, you decide, and "keep it whole" is a normal answer.

**Who starts it.** You, by typing it, or the session: when you choose to divide while the task is formed, or when the size check of `/frg:specify` fires. It then takes over what was already found and asked and does not ask it again. It runs in the main session only, because it talks with you.

Input can be an intent in words, a Jira key (build under an existing epic or ticket), a GitHub issue (`#42`, the new issues go under it), a feature directory (`specs/<directory>`, its report and answers are the input, its ticket the parent), or the path of an earlier `decompositions/` file (to create what a stopped run left out).

### Step by step, single repository

1. **Context.** It reads the tracker settings (the same keys as `/frg:review-pr`) and, under an existing parent, the parent and its children. A Jira parent's level comes from the issue type's hierarchy level, never from its name, and it builds only under an epic or a ticket. After the look at the code it forms the task with you as the [light path](light-path.md#what-happens) does, unless that has happened already, and asks what decides the tree: which parts there are, their order, what each waits for.
2. **A shallow look**, inside the source folder and the configured search scopes: what already exists, where the seams are, what depends on what. It stops when that is known; how a part will be built is not looked up. When nothing exists yet, that absence is recorded as a finding. If the technology is unfamiliar enough that the slices cannot be named, it recommends `/frg:research` on the whole intent first. Last it looks for earlier work, one search for each area: finished features (`specs/*/summary.md`) and open tickets outside the parent, in the tracker the project uses. What exists already is opened in the code, stands in the file with its `file:line`, and in the ticket in words. An open ticket on the same matter becomes a dependency or a question to you, never one of the existing children. How something existing is used or extended is not decided here. Where there is nothing to search with, one line says so.
3. **Slice.** Each leaf must be observable end to end by a user or a consumer (a screen, an endpoint, a CLI), never cut by layer. In a restructuring, where nobody sees a difference, a leaf is a piece after which everything still works and that is worth keeping by itself. Work outside this workspace is named in the leaf's `Depends on:`, never made a leaf; what waits for different outside things goes into different leaves. The first leaf is the thinnest path that works end to end. Each leaf is at most large by [the scale](light-path.md#the-scale). Leaves name their dependencies and what they leave to other leaves; existing children are kept and not duplicated.
4. **Shape.** Without a parent: one leaf is not a decomposition (you start the whole request and it stops); two or three leaves are tickets; four or more get an epic. Under an epic or a GitHub issue the leaves are tickets; under a Jira ticket every leaf is a subtask.
5. **What the session added.** Before you see a leaf, a message of its own names what the tree rests on that your words do not hold: groups of work, limits, defaults, the order, each with what follows from it. What decides which parts there are, their order or a promise to other work is asked there. Your answer stands in the file, word for word. When nothing was added, it quotes the words that hold every leaf.
6. **Write the issues**, each in [a fixed form](#the-form-of-a-ticket). What readers of the tracker should not learn (about people, customers, money, an open weakness) stays in the file. Texts are in English, contain no design, and carry no Forge traces (no command names, paths or `file:line`), because people outside the workspace read the tracker.
7. **An independent reader.** One agent (`spec-reviewer`, on Sonnet) reads the whole tree, the linked issues and the code: statements about the code that are not so, results that two people would build differently, scope that nobody settled, gaps and contradictions between tickets, and what is called decided although you never said it. The session opens the source of each finding, then corrects the ticket, asks you, or says why the finding is not true. There is no second round.
8. **Review: the tree.** You see the task told back in your words (when you have not confirmed it yet; accepting confirms it), the current state and the tree, one line per ticket, then accept, change, keep it whole or cancel. This settles the cut and the order, no ticket yet.
9. **Review: each ticket**, in a message of its own, containers too, also when an agent wrote it: its full text; the scope table (each result by the places it concerns: to do, there already with the line of code that shows it, or not done with your answer); what the reader found and what became of it. What is still open in it is asked first. You approve, change or drop it, or let it wait when you cannot decide it now; nothing is recommended. A ticket that waits holds up itself and what depends on it (a container also its children): the file names who decides, the other tickets are created, and a later run on the file with the answer takes it up. An approval holds for the text you saw: after an edit the ticket is shown again. The request counts as divided once every ticket left is approved or waits for a named decision; from a feature directory each outcome is recorded there, so that you are not asked again.

Everything stands in `decompositions/YYYY-MM-DD-<slug>.md` at the workspace root, uncommitted. Your answers stand there from the first one on; with "keep it whole" the file stays with the task and your answers.

At the end you get the next steps: the leaves in dependency order, each with how to start it, marking which can start in parallel and saying plainly when everything waits on one leaf.

A script (`decomposition.py`, [machine checks](machine-checks.md#decompositionpy)) refuses a file in which a section, an answer or a valid approval is missing: before the reader, before the tree is shown, and before each issue is created. It sees that an approval stands there, not that somebody read the text. The approval covers the ticket's title and sections, not the notes below it nor its line in the tree: its place in the order may change without a new approval.

### The form of a ticket

| Section | Holds |
|---|---|
| Context | One line on the whole request |
| Outcome | Each result with the check that shows it, the kinds and places it covers by name |
| Stays separate | What looks the same or lies beside it and is left as it is |
| Already true | What the code does today that the outcome leans on; each line was opened in the code |
| Decided | The answers and settled facts that bind this ticket, in full; one that holds for several stands in each, because a ticket is read alone |
| Out of scope, Depends on, Open questions | What another ticket does, what has to come first, what somebody still has to decide |

A container has Intent, Outcome, Split into and Depends on. A check says how somebody sees the result, never how it is built. A promise that one more of a kind will be easy to add names the kinds and layers it covers, and its check counts the places a new one touches. Work without a visible difference goes into the first ticket that needs it, unless several need it first or "everything works as before" is itself the aim.

### Creating the issues

With `ISSUE_TRACKER` set to `jira` or `github`, the issues are created **only after your yes**. The confirmation shows the project or repository (GitHub: and whether it is public) and the number of issues and links, and which tickets wait and why; the texts you have approved already. Only a ticket's text is sent, never the scope table, the findings or the approval below it. Containers are created first, then leaves in dependency order, each with the keys of already-created issues written into its text. Each key and link state is written into the file as it happens. No issue's text is ever edited, none is deleted, and a failed call is not retried: the run stops, and `/frg:decompose decompositions/<file>.md` later creates only what is missing; tickets that are not approved, or changed since, are shown first, also in a file of an earlier version. Before creating anything it looks for an earlier decomposition of the same source, the existing children of its ticket and, on such a later run, issues with the same title, and asks you about each hit.

- **Jira.** You give the project key (or it is the parent's) and pick the issue type for each level from the project's own types; dependencies become links of the site's "blocks / is blocked by" type.
- **GitHub.** The issues go into the repository of the checkout (wrapper project: of the source folder), through `gh issue create`. Sub-issues and "blocked by" need a `gh` whose `gh issue create --help` lists `--parent` and `--blocked-by`; with an older one these relations stay in the text, the file records them as not linked, and a later run on the file with a newer `gh` sets them.
- **No tracker.** The file is the output.

### Several repositories

When `RELATED_WORKSPACES` in the project config lists two or more parts (for example `"backend API=.; web front end=../web-ws; mobile app="`, set by the setup wizard), the run can span repositories:

- It looks into each part's workspace, reading the other parts from their integration branch rather than their working tree, without fetching or writing anything there. A part with no path (not installed yet, or not yet created) is judged from its role.
- If the intent touches only one other part, it stops and tells you which workspace to run `/frg:decompose` in. If it touches only this workspace, the run is single-repository.
- A leaf is one part's piece of one capability, end to end for that part's consumer; the part that provides blocks the part that consumes. Every leaf's title starts with its part's role.
- An **agreement leaf** ("the interface between ... is agreed") comes first whenever parts pass something to each other. Its `/frg:research` in the providing workspace drafts the interface; the owners of the consuming parts amend and accept it, and the agreed text is put into the issue by hand. It goes to no `/frg:specify`.
- A **check of the whole flow** comes last, depending on every other leaf: it confirms each capability works on the shared environment.
- The shape is always an epic with tickets, all in one Jira project. Next steps list the leaves per part, with the workspace to run each in, and give the request in words instead of a key where a part's tracker settings cannot read the key. With GitHub the file is the output here, because `#42` means an issue of one repository only.

Under an existing ticket the list of parts is ignored (a subtask has no workspace across repositories).

Source: `.claude/commands/frg/decompose.md`, `.claude/commands/_ticket-form.md`, `.claude/commands/_decompose-file.md`, `.claude/commands/_decompose-reader.md`, `.claude/commands/_decompose-parts.md`, `.claude/commands/_decompose-earlier.md`, `.claude/commands/_decompose-tracker.md`, `scripts/forge/decomposition.py`

---

## /frg:evaluate: size a backlog before anyone starts

`/frg:evaluate` takes tickets (issue keys, a filter such as "open issues with the label next", a file, or a typed list) and says for each one how much work is left, why, which path it will likely take, what is unclear and what it depends on. It changes no code and writes nothing to the tracker. The result is an estimate: the path is settled when the ticket is started, after its questions.

1. **The tickets.** The session collects keys and titles only. Over 30 tickets it asks which ones to size. It also asks `delivered-sizes.py` how many finished tickets there are; with none, the report says that the sizes have nothing to compare with.
2. **The agents.** Groups of up to 8 tickets go to agents that change nothing, up to 4 at the same time; tickets about the same part of the product stay together. Each agent reads the ticket and the records it refers to, counts the places in the code, leaves out what is already done, makes a first estimate and corrects it by the finished tickets of the same kind.
3. **The whole list.** The session puts the tickets in order by their dependencies and names those that change the same files, duplicates, and tickets worth a `/frg:decompose` with their parts.
4. **The result.** You see a table and the questions, and `decompositions/YYYY-MM-DD-evaluation.md` holds everything. The file is not committed; commit it when you want to compare the sizes later with what was delivered. Questions you answer at once are written into it, and a ticket that had no size is then sized.

| Size | Product code, tests and documents apart |
|---|---|
| S | up to 5 files |
| M | up to 25 |
| L | up to 60 |
| XL | more |
| none | the text leaves the size open |

The files choose the size and the likely path ([where the numbers come from](light-path.md#the-scale)); the lines are information. The likely path is what the door will say (see [the normal way](light-path.md)): `directly` for text, colour or spacing and for a question; `/frg:fix` for something broken; for all other work `/frg:light`, from XL on the full path, or `/frg:decompose` when what the work builds on does not exist yet; `open` when the text is too open. It is settled when the ticket is started and the code has been read for it.

**How far to trust it.** About half of the sizes lie within a factor of two of what is delivered later, and large tickets are missed more often than small ones are called large. A short text hides work: an estimate made on it comes out too small. That is why a ticket whose text leaves open what belongs to it gets questions and no size.

Source: `.claude/commands/frg/evaluate.md`, `scripts/forge/delivered-sizes.py`

---

## /frg:refresh-docs: bring docs/ back in line with the code

`/frg:refresh-docs` updates only the documentation affected by code that changed since it was last checked. It is the light alternative to re-running `/frg:onboard`, and it needs an existing `docs/` folder (otherwise it tells you to run `/frg:onboard` first). It stops when something is staged or `docs/` has uncommitted changes, so your edits never end up in its commit.

| Argument | Scope |
|---|---|
| (empty) | The documents whose sources changed after their `Checked` line was written, and the source files changed since the last commit that touched `docs/`, plus uncommitted changes and new files. In wrapper mode the source repository is compared from its last commit before that docs commit |
| `--since <commit>` | Source files changed since that commit |
| `--module <name>` | Every source file in that module, regardless of history |
| `--convert` | Documents in free form: asks which to rewrite in the [document structure](setup-and-configuration.md#the-structure-of-a-document). Statements the code bears out move to their section; passages that are not about the code stay word for word |
| `--all` | Hands over to `/frg:onboard`, which rescans everything and keeps existing docs; do not delete them first |

A script groups the changed files by the document that covers them and lists those in none, also when you limit the run to some documents (`project-docs.py changed`). The command then plans the new documents: one for an area that has none (a very small one gets a line in the overview or the architecture instead), one for a new API resource, a guide for a new starter directory. It shows you the scope (base commit, documents with their files, the new ones with their place), then **waits for your confirmation**. Up to 20 files to read go to one tech-writer run; for an area that gets a new document all its files count, not only the changed ones. More get one run per document (up to 3 in parallel), then a last one for the overview and the architecture. Such a run is kept in files and can be continued after `/compact` or in a new session, [as in `/frg:onboard`](setup-and-configuration.md#a-run-with-several-agents); the scope then also names the number of agents and the model. Above 50 changed files it recommends `--all` and you decide, unless you limited the run to some documents. Such a limit says which documents are edited; every changed file in no document is read all the same.

The tech-writer, in refresh mode, documents new public APIs, updates changed ones, removes deleted ones, may correct a doc comment only where the change made it wrong (it adds none), and updates `docs/architecture.md` if cross-module patterns moved. For a document that exists it reads only what changed and the files that decide a rule the change touches. A new file beside the sources of a document goes to that document when it works for its area. A new one is [researched and written as in `/frg:onboard`](setup-and-configuration.md#how-a-new-document-is-written), from the whole area, and gets its line in `docs/overview.md`.

Afterwards the type check and lint are re-run on any touched source file to prove no logic changed (a failure reverts the file it is in). A source file that already had uncommitted changes, whatever the argument, is only read: it is never edited or reverted, and a wrong doc comment in it is reported to you. `project-docs.py` checks the documents: structure, and that the paths, symbols and links in them exist. A document whose sources changed in files outside the scope you chose stays stale and is named in the report, and so is each rule that belongs to a document outside that scope, in one sentence with its file and that document. The writers answer for every changed file; a script compares the list with their answers, and a file nobody answered for goes back once and is then named to you. It cannot tell whether an answer is true. It then commits only the documentation files and the corrected source files as `docs: refresh documentation for <modules>` (in wrapper mode the corrected source files are committed in the source repository, with its own message form), and reports what was updated, created and skipped, with reasons.

Source: `.claude/commands/frg/refresh-docs.md`, `.claude/commands/_docs-run.md`, `scripts/forge/project-docs.py`
