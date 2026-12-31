---
disable-model-invocation: true
user-invocable: false
---
# Implementer Pipeline: the Steps /frg:fix and /frg:implement Share

Read by `/frg:fix` and `/frg:implement` at their start; `/frg:light` takes "Implementer Rules" from here.

## Values From the Caller

From its "Shared Steps" section:
- `<LABEL>`: the commit label (`Fix: …` / `Task [N]: …`).
- `<GATE>`: the `gate.sh` name prefix.
- `<CHECKPOINT>`: the checkpoint's description.
- `<SCOPE>`: the files the change may touch.
- `<ASKED>`: what the change was asked to do, for the repair agent ("Verify") and the reviewer ("Code Review").
- `<AGENT>`: the implementing agent, which also runs the repairs.
- `<OPEN>`: where findings left unfixed are recorded.
- `<RERUN>`: the command to run again.
- `<RECORD>`: whether the review writes the review record.
- `<checkpoint>`: the hash in `## Rollback Point` → `Commit:`.

**Wrapper mode**: when `SOURCE_ROOT` is not `.`, git on product files runs in the source repository as `_source-repo.md` → "Source Root" says (`<checkpoint>` there is `$SOURCE_CHECKPOINT`), and each step below names the `_source-repo.md` section it adds.

## Rules for the Whole Run

1. **Always delegate**: you never edit a source file yourself.
2. **Review agents are not optional**: the code review (and `/frg:fix`'s test assessment) is a separate agent every time, never a self-review. The report states each verdict.
3. **Crash safety**: `.claude/wip.md` is there before any agent changes a file ("Checkpoint" step 3, with its one exception) and is deleted only after the final commit, by `rm .claude/wip.md`, always a command of its own (Claude Code refuses it inside a longer one); refused: report it and try no other way. Never `git add -f` it.
4. **Fresh agents**: every repair and every re-review is a new agent with only facts in its prompt, never a SendMessage to an earlier one.

## Checkpoint

Before writing any code, after the caller's own checks:

1. **Constitution compliance**: does the planned change violate any NON-NEGOTIABLE rule?
2. **Memory check**: does MEMORY.md warn about this area?
3. **File state check**: are the target files clean (`git status`) and in the expected state (for a task: no unexpected changes since the breakdown was created)? For a new file: does its directory exist, or does this change or an earlier task create it?

If one fails, stop.

**Clean start**: nothing staged (`git diff --cached --quiet`); wrapper mode: also `_source-repo.md` → "Clean Start". Otherwise stop: "Staged changes found: [files]. Commit or unstage them, then run `<RERUN>` again." Autonomous mode: return `blocked` with `blockers: STOP 5 (staged changes: <files>)`.

Then:
0. **The feature's records**: uncommitted files of the task's feature under its `specs/<feature>/` (hand-run commands commit none): commit them by path, `[WIP] Docs: <feature>`. A rollback then keeps them.
1. **Snapshot**: keep the output of `git status --porcelain --untracked-files=all` for the WIP marker's last section, `## Changed Before the Run` (the lines as printed, or `none`).
2. **Checkpoint commit**: `git commit --only --allow-empty -m "[checkpoint] <CHECKPOINT>"`; HEAD already is an empty `[checkpoint]` commit (a run died before its marker): use that one. Wrapper mode: then `_source-repo.md` → "Checkpoint".
3. Write `.claude/wip.md` and read it back. Only in a later response launch the agent. Refused, or not there: `_recovery.md` → "No Marker" says how to go on. The file:
   ```markdown
   # Work In Progress

   ## Command
   [fix | implement]

   [the caller's `## Fix` or `## Task` block]

   ## Started
   Phase: [the caller's first phase]

   ## Files Being Modified
   - [<SCOPE>]

   ## Rollback Point
   Commit: [hash of the checkpoint commit]
   Branch: [`git branch --show-current`]

   ## Source Repo Checkpoint
   Commit: [$SOURCE_CHECKPOINT or N/A for standalone]
   Branch: [source branch or N/A]
   [wrapper mode: Clean start: yes]

   ## Changed Before the Run
   [the snapshot's lines, or none]
   ```

A squash and a rollback go through `scripts/forge/wip-commits.py`, which reads this marker: never `git reset` by hand.

## WIP Commit

Commit after each step that can change files, with the caller's `<step>` (`fix applied`, `agent execution complete`, `repair attempt [M]/3`, `review repair`, `scope revert`, `tests`, `doc update`, `complete`, `memory`):
```
git add -- <the files the step changed, by path; none of `## Changed Before the Run`> && (git diff --cached --quiet || git commit -m "[WIP] <LABEL> — <step>")
```
Wrapper mode: the workspace part stages only workspace files (`specs/`, `bugs/`, `docs/`; a source path there fails, since the workspace ignores the source repository); then run `_source-repo.md` → "WIP Commit" as written, with the same message.

## Implementer Rules

Pasted verbatim into the implementer prompt's `## Rules`, after the caller's rule 1. Fill the caller's template as `.claude/rules/forge.md` → "Prompts for Agents" says: add no rule, permission or judgement of your own.
```
2. Follow the rules under `## Project rules` in your context, and read the sections and documents it names as left out or not copied that your change touches, with the command it prints; with no such block, read `constitution.md` → the sections that govern the layers this change touches. Never change that file, except to the wording your prompt quotes as approved by the user
3. Known pitfalls for this area: [from MEMORY.md]
4. Every file you change must pass the project's type checker and linter (commands: CLAUDE.md)
5. A comment or annotation that switches a check off (lint, types) is tried before it is kept: take out each one you added, run that check on the file, put one back only for an error it then reports (no such command: none). Report each: `Suppression: <file:line> — without it: <the error line>`. Unless the user's answer in your prompt keeps it, also run `python3 scripts/forge/ratchet.py check --added-since [<checkpoint>, written out (wrapper mode: `$SOURCE_CHECKPOINT`); `/frg:light`: the plan's **Base**]`: when a count of suppressions `GREW`, or is `ABOVE BASELINE` and counts one you added, stop and report the line
6. Comments: a doc comment only on exported or public API whose name and types do not say it all, 1–2 lines (about 6 for a contract or invariant); JS keeps typed `@param`/`@returns`, TS puts no types in JSDoc; none on private helpers, constants, fields or constructors; inline comments only for a why, an invariant, a non-obvious decision or a keep-in-step file; never ids (ticket, spec, AC, plan, decision, task, phase), `§`, history, dates, branches, runbooks, dependency internals or line numbers of code (name the symbol; a repair clears every one in the comment); no restating comments or banners; test titles keep AC ids
7. Reuse check before every new exported symbol: search the scopes under `## Reuse` by name, signature and meaning; consult the registry by concept, never whole; a symbol that a `Reuse` field in your prompt decides keeps that decision. Report one line per new exported symbol: `Reuse check: <symbol> — searched <query / scope>, found <X | nothing> → reused X | extended X | copied <neighbour>'s pattern, <n> copies | new because <reason>`; `reused` means calling X, never repeating its shape. Before you copy a neighbour's pattern (a function, a block, a test setup), count its copies (`python3 scripts/forge/ratchet.py copies --files <the neighbour file> --min-copies 2`; ratchets unset: a search for its most distinctive line); when your code would be the second copy, use or create the seam instead, unless your prompt keeps it by the user's answer (rule 1)
8. Tests: follow `.claude/commands/_test-rules.md`, first "What gets a test"; report each behaviour you close with a reason, unless your prompt already lists or decides it: `Not tested: <behaviour> - <reason>`. Run only this command: `[the test command of "Verify" item 5, written out for the test files of the files listed for this change; none there: the project's command for one test file, for the one you add; no such command or no test runner: "none"]`, extended by a test file you add; a repair also runs the failing test files that its error output names. "none": run no test and say so in your report. Run it once, after your last edit. Before that only to see a new test fail ("Proof"); after it only when you edited again or it fails or is flaky. Never the full suite: the command that launched you runs it (only a Done When that names the full suite is an exception)
9. Types: [the "Existing types" section of `.claude/commands/_plan-checks.md`, pasted verbatim]. When your change would spell a shape that an existing type describes, use the existing type and say so in your report; when a `Reuse` field in your prompt decided `new` for that type, stop and report instead
10. Library documentation: once per task, for each feature of a library, framework or outside service whose behaviour at run time your change relies on, read what its documentation says for the installed version (the lockfile or manifest names it; a service without versions: the date read; Context7, the library's own site, or the documentation in the installed package). Types confirm names and parameters; the documentation settles what happens at run time (defaults, errors, order, limits). Not for one that a `Docs:` line in your prompt settles (`unverified` settles nothing); a repair: only for one it adds or a finding names. It contradicts your approach: change the approach. Report one line per feature: `Docs: <feature> @ <version> - <source> - <what it settles>`; nothing found: the source is `unverified`, and the line ends with what goes wrong when it is not so. No such feature: `Docs: none`
11. Add no option, parameter, wrapper or helper that no criterion, Done When or existing caller needs. Input checks, protection against data loss and the tests asked for stay
```

## Reuse Section

How you write the prompt's `## Reuse` section (after the task's `Reuse` field, for a task): the search scopes: resolve `.claude/quality-profile.json` → `searchScopes` minus `generatedDirs` (`python3 scripts/forge/quality_profile.py scopes`; when unset: the source directories), and the generated type files: the `generatedDirs` entries, or "none listed: find them from the codegen config". Write both here, so the agent does not read the binding. The registry: when `canonicalSources` is set, write "registry lookup: `python3 scripts/forge/check-canonical-sources.py --concepts`, then `--rows '<regex>'`"; when unset, "no registry".

## Verify

**The agent stopped.** Read the report of the implementing or repairing agent first. When it says that it stopped, left a step out or needs an answer (a copy it may not make, a suppression that grows a ratchet, a type decided otherwise, stored data it may not delete, a contract it would have to change), run no check and no repair. Write `Stopped: <reason>` under the marker's `## Started`. Show the reason, ask how to go on, add the answer verbatim to `<ASKED>` and `<OPEN>` (for stored data as `user approved: Q-N — <the answer>`, recorded in `history.md`), take the line out and relaunch the agent. Autonomous mode: keep the marker and return `blocked` with `blockers: STOP 1 (<what needs the user's approval>)`, or `STOP 6 (<agent> stopped: <reason>)` for a gap in the plan or the task.

After the caller's own checks run these, each through `scripts/forge/gate.sh <GATE>-<check> -- <command>`.

**Not twice in a row**: a check that has just passed in this session is not run again while nothing changes: no edit, no agent that may write, no command that changes files, dependencies or git state. In doubt, run it. A new session, runner or phase always runs its checks. A test that must be seen failing always runs.

1. **Files changed match the scope**: the files the run changed, against `<SCOPE>`. Standalone: `git diff --name-only <checkpoint>` and the untracked files (`git status --porcelain --untracked-files=all`), minus every path in `## Changed Before the Run` and the run's own records (the bug file being fixed; this task's task file and `tasks/README.md`; `specs/<feature>/reviews/` and `runs/`; `.claude/wip.md`, `.claude/session-state.md`, `.claude/memory/MEMORY.md`): a file changed or untracked before the run is never judged and never reverted; everything else under `specs/` and `.claude/` is judged. Wrapper mode: the list comes from `_source-repo.md` → "Scope". A rename counts as one file, its new path. A file outside the scope: `/frg:implement` investigates why and says it in the report; `/frg:fix` reverts a file the run changed that is not needed for compilation (`git checkout <checkpoint> -- <path>`, or delete it when the run created it), runs "WIP Commit" (`scope revert`) and says so in the report; a file kept for compilation is accepted.
2. **Type checker passes**: run the Type Check Command from CLAUDE.md.
3. **Linter passes**: run the Lint Command from CLAUDE.md on all changed files; a change to the registry document (`canonicalSources` → `doc`) also runs `python3 scripts/forge/check-canonical-sources.py`.
4. **Project builds** (if Build Command is specified in CLAUDE.md): run the build command; wrapper mode: inside the Source Root. `/frg:implement` only: **Batch mode** (1.1: any form but a single task): skip the build here; it runs in the batch gate at the end of each wave (`_multi-task-continuation.md` → "Batch Gate"). **Single-task mode**: with a `Batch gate pending:` line in `.claude/session-state.md`, also run the full test suite here; remove the line when both pass.
5. **Affected tests pass** (also in batch mode; the full suite runs in the batch gate): run the tests of the changed files, found by the repository's conventions (constitution 3.4, the existing tests), with the test command of CLAUDE.md (or one from package.json or the build file); no such files or no runner: skip.
6. Wrapper mode: `_source-repo.md` → "Isolation".

**`NOT MEASURED: no test ran`** (from any run of tests here): as without a test runner: SKIP, named in the report with the runner's words, no repair attempt. `all <n> tests skipped` is a pass, named there too.

**Build caches**: when the build or type-check tool caches results (Turborepo, Nx, Gradle, Bazel), use its cache-bypass flag (`--force`, `--skip-nx-cache`, `--rerun-tasks`) when the change touched code other packages import: a cache hit can be green on unchecked code.

All pass → the caller's next phase. **Any fails** → the self-repair loop (max 3 attempts). You change no source file yourself, also not a comment: the project's rules for code are not in your context. For each attempt:
1. Collect the error output of every failed check.
2. Launch a **repair agent**: `<AGENT>`, with `<ASKED>`; `<SCOPE>`; that output; the files changed so far; "Implementer Rules" 5 and 8; the caller's repair inputs; and: **"Fix ONLY these errors. Add no feature, no refactoring. Stay within the files listed. Do not commit."**
3. Run "WIP Commit" (`repair attempt [M]/3`).
4. Re-run ALL the checks.

**After 3 failed attempts** → STOP: report the errors; marker and commits stay; `/frg:implement` ends its queue. Suggest fixing by hand and running `<RERUN>` again.

## Code Review

Read `.claude/commands/_code-review.md` now and follow it: the inputs of the **code-reviewer**, what its verdict means and how findings are repaired.

## Report Block

```
**Changes**:
- [file]: [what changed, 1 line]

**Verification**:
- Type checker: PASS
- Linter: PASS
- Build: PASS [or SKIP: no build command / batch mode]
- Affected tests: PASS [or SKIP: none found / no runner / no test ran]
- Code review: [APPROVE / WARNINGS: (list) / addressed after review]

**Not tested**: [the task's and the agents' `Not tested:` lines, or "none"]
**Docs**: [the agents' `Docs:` lines, those marked `unverified` first]
```

## Memory

Something noteworthy (a gotcha, a recurring root cause) goes into `.claude/memory/MEMORY.md`, by the **Memory Entry Rules** of `.claude/storage-rules.md`. Commit the entry alone: `/frg:implement` with "WIP Commit" (`memory`), squashed later by `/frg:finalize`; `/frg:fix`, whose squash already ran, with `git add .claude/memory/MEMORY.md && git commit -m "docs: memory — <entry title>"`, following the **Commit Convention** in CLAUDE.md.
