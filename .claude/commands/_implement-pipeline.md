---
disable-model-invocation: true
user-invocable: false
---
# Implementer Pipeline: the Steps /frg:fix and /frg:implement Share

Read by `/frg:fix` and `/frg:implement` at their start. Each section runs at the phase of the caller that names it; the caller's own steps (the diagnosis or the task queue, its own verify checks, its report headline) stay in the caller.

## Values From the Caller

Each caller gives these once, in its "Shared Steps" section:
- `<LABEL>`: the commit label (`Fix: …` / `Task [N]: …`).
- `<GATE>`: the `gate.sh` name prefix.
- `<CHECKPOINT>`: the checkpoint commit's description.
- `<SCOPE>`: the files the change may touch.
- `<ASKED>`: what the change was asked to do, for the repair agent ("Verify") and the reviewer ("Code Review").
- `<AGENT>`: the implementing agent, which also runs the repairs.
- `<OPEN>`: where findings left unfixed are recorded.
- `<RERUN>`: the command to run again.
- `<RECORD>`: whether the review writes the task review record.
- `<checkpoint>`: the hash in `## Rollback Point` → `Commit:`.

**Wrapper mode**: when `SOURCE_ROOT` is not `.`, git on product files runs in the source repository as `_source-repo.md` → "Source Root" says (`<checkpoint>` there is `$SOURCE_CHECKPOINT`), and each step below names the `_source-repo.md` section it adds. The workspace's own `[WIP]` commits stage workspace files only (`specs/`, `bugs/`, `docs/`).

## Rules for the Whole Run

1. **Always delegate**: you orchestrate; agents write the product code (the implementer, a repair agent). About to edit a source file yourself instead of delegating? Stop: that is a rule violation.
2. **Review agents are not optional**: the code review (and `/frg:fix`'s test assessment) runs as a separate agent every time, never replaced by a self-review, even when the change looks trivial. The report states each verdict.
3. **Self-repair before escalation**: a failed check gets up to 3 repair attempts ("Verify"); review findings follow "Code Review": the user chooses in interactive mode, autonomous mode repairs them.
4. **Crash safety**: write `.claude/wip.md` before the first change and delete it only after the final commit; when it exists at the start, the command's Phase 0 recovers. `.claude/wip.md` is gitignored: never stage it and never force-add it (`git add -f`); it stays a local file.
5. **Fresh agents**: every repair and every re-review is a new agent launched with the Agent tool (review repairs at the effort "Repair effort" sets), never a message (SendMessage) to an implementer or reviewer launched earlier.

## Checkpoint

Before writing any code, after the caller's own checks:

1. **Constitution compliance**: does the planned change violate any NON-NEGOTIABLE rule?
2. **Memory check**: does MEMORY.md warn about similar changes or this area?
3. **File state check**: are the target files clean (`git status`) and in the expected state (for a task: no unexpected changes since the breakdown was created)? For a new file: does its directory exist, or does this change or an earlier task create it?

If any check fails, stop and tell the user the specifics.

**Clean start**: nothing staged in the workspace (`git diff --cached --quiet`); wrapper mode: also `_source-repo.md` → "Clean Start". Otherwise stop: "Staged changes found: [files]. Commit or unstage them, then run `<RERUN>` again." Autonomous mode: STOP 5, since a dirty shared tree is outside any one spec and going on could commit or delete the user's files: return `blocked` with `blockers: STOP 5 (staged changes: <files>)`.

Then:
1. **Snapshot** (standalone mode only): keep the output of `git status --porcelain --untracked-files=all` for the WIP marker's last section, `## Changed Before the Run` (the lines as printed, or `none`).
2. **Checkpoint commit**: `git commit --only --allow-empty -m "[checkpoint] <CHECKPOINT>"`. Wrapper mode: then `_source-repo.md` → "Checkpoint".
3. Write `.claude/wip.md`:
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

   ## Source Repo Checkpoint
   Commit: [$SOURCE_CHECKPOINT or N/A for standalone]
   Branch: [source branch or N/A]
   [wrapper mode: Clean start: yes]

   [standalone mode only; wrapper mode writes no such section:]
   ## Changed Before the Run
   [the snapshot's lines, or none]
   ```

**The checkpoint's base**: the squash and a rollback reset to `<checkpoint>^` when the checkpoint commit is empty (`git diff --quiet <checkpoint>^ <checkpoint>` exits 0), else to `<checkpoint>` (a checkpoint made before 1.67.0 holds whatever was staged then). The source repository's base: `_source-repo.md` → "Checkpoint".

## WIP Commit

Commit after each step that can change files, with the caller's `<step>` (`fix applied`, `agent execution complete`, `repair attempt [M]/3`, `review repair`, `scope revert`, `tests`, `doc update`, `complete`, `memory`):
```
git add -- <the files the step changed, by path> && (git diff --cached --quiet || git commit -m "[WIP] <LABEL> — <step>")
```
Wrapper mode: the workspace part stages only workspace files (`specs/`, `bugs/`, `docs/`; a source path there fails, since the workspace ignores the source repository); then run `_source-repo.md` → "WIP Commit" as written, with the same message.

## Implementer Rules

Pasted verbatim into the implementer prompt's `## Rules`, after the caller's rule 1. Fill the caller's prompt template as written: its fixed text and this block unchanged, the bracketed parts with facts; add no rule, permission or judgement of your own. Add only facts to the prompt (`CLAUDE.md` → "Prompts for Agents").
```
2. Read `constitution.md` → [the sections that govern the layers this change touches] and follow them
3. Known pitfalls for this area: [from MEMORY.md]
4. Every file you change must pass the project's type checker (see Type Check Command in CLAUDE.md)
5. Every file you change must pass the project's linter (see Lint Command in CLAUDE.md)
6. Comments: a doc comment only on exported or public API whose name and types do not say it all, 1–2 lines (about 6 for a contract or invariant); JS keeps typed `@param`/`@returns`, TS puts no types in JSDoc; none on private helpers, constants, fields or constructors; inline comments only for a why, an invariant, a non-obvious decision or a keep-in-step file; never ids (ticket, spec, AC, plan, decision, task, phase), `§`, history, dates, branches, runbooks or dependency internals in a comment; no restating comments or banners; test titles keep AC ids
7. Reuse check before every new exported symbol: search the scopes under `## Reuse` by name, signature and meaning; consult the registry by concept, never whole; a symbol that a `Reuse` field in your prompt decides keeps that decision. Report one line per new exported symbol: `Reuse check: <symbol> — searched <query / scope>, found <X | nothing> → reused X | extended X | copied <neighbour>'s pattern, <n> copies | new because <reason>`; `reused` means calling X, never repeating its shape. Before you copy a neighbour's pattern (a function, a block, a test setup), count its copies (`python3 scripts/forge/ratchet.py copies --files <the neighbour file> --min-copies 2`; ratchets unset: a search for its most distinctive line); when your code would be the second copy, use or create the seam instead, unless your prompt keeps it by the user's answer (rule 1)
8. Tests: follow `.claude/commands/_test-rules.md`
9. Types: [the "Existing types" section of `.claude/commands/_plan-checks.md`, pasted verbatim]. When your change would spell a shape that an existing type describes, use the existing type and say so in your report; when a `Reuse` field in your prompt decided `new` for that type, stop and report instead
```

## Reuse Section

How you write the prompt's `## Reuse` section (after the task's `Reuse` field, for a task): the search scopes: resolve `.claude/quality-profile.json` → `searchScopes` minus `generatedDirs` (`python3 scripts/forge/quality_profile.py scopes`; when unset: the source directories), and the generated type files: the `generatedDirs` entries, or "none listed: find them from the codegen config". Write both here, so the agent does not read the binding. The registry: when `canonicalSources` is set, write "registry lookup: `python3 scripts/forge/check-canonical-sources.py --concepts`, then `--rows '<regex>'`"; when unset, "no registry".

## Verify

After the caller lists its own checks, run these. Run each command check (type check, lint, build, tests) through `scripts/forge/gate.sh <GATE>-<check> -- <command>`, so only its result and first error lines enter the context:

1. **Files changed match the scope**: the files the run changed, against `<SCOPE>`. Standalone: `git diff --name-only <checkpoint>` and the untracked files (`git status --porcelain --untracked-files=all`), minus every path in `## Changed Before the Run` and the run's own records (the bug file being fixed; this task's task file and `tasks/README.md`; `specs/<feature>/reviews/` and `runs/`; `.claude/wip.md`, `.claude/session-state.md`, `.claude/memory/MEMORY.md`): a file changed or untracked before the run is never judged and never reverted; everything else under `specs/` and `.claude/` is judged. Wrapper mode: the list comes from `_source-repo.md` → "Scope". A rename counts as one file, its new path. A file outside the scope: `/frg:implement` investigates why and says it in the report; `/frg:fix` reverts a file the run changed that is not needed for compilation (`git checkout <checkpoint> -- <path>`, or delete it when the run created it), runs "WIP Commit" (`scope revert`) and says so in the report; a file kept for compilation is accepted.
2. **Type checker passes**: run the Type Check Command from CLAUDE.md, even when the PostToolUse hook ran it.
3. **Linter passes**: run the Lint Command from CLAUDE.md on all changed files; a change to the registry document (`canonicalSources` → `doc`) also runs `python3 scripts/forge/check-canonical-sources.py`.
4. **Project builds** (if Build Command is specified in CLAUDE.md): run the build command; wrapper mode: inside the Source Root. `/frg:implement` only: **Batch mode** (`/frg:implement` 1.1: every argument form but a single task): skip the build here; it runs in the batch gate at the end of each wave (`_multi-task-continuation.md` → "Batch Gate"). **Single-task mode**: if `.claude/session-state.md` has a `Batch gate pending:` line, this build and the full test suite cover those tasks too; remove the line when both pass.
5. **Affected tests pass** (also in batch mode; the full suite runs in the batch gate): run the tests of the changed files, found by the repository's test-file conventions (constitution 3.4 and the existing tests: beside the code or in a `tests/` tree; `*.test.*`, `*.spec.*`, `test_*.py`, `*_test.go` and the like), with the Test Command from CLAUDE.md (or one detected from package.json scripts or the build file); with no such files or no runner, skip this check. A test failure is a verification failure like the others.
6. Wrapper mode: `_source-repo.md` → "Isolation".

**Build caches**: if the build or type-check tool caches results (Turborepo, Nx, Gradle, Bazel and similar), run these checks with its cache-bypass flag (e.g. `--force`, `--skip-nx-cache`, `--rerun-tasks`) whenever the change touched code that other packages import. A cache hit can report green without re-checking the code that changed.

**If all checks pass** → the caller's next phase.

**If any check fails** → the self-repair loop (max 3 attempts). For each attempt:
1. Collect all error output (type-check errors, lint errors, build errors, test failures, the caller's failed checks).
2. Launch a **repair agent** with the Agent tool: the agent `<AGENT>`, with `<ASKED>`; `<SCOPE>`; the full error output; the files changed so far; the caller's repair inputs; and the instruction: **"Fix ONLY these errors. Do not add features, refactor, or change scope. Stay within the files listed. Do not commit."** Add only facts to the prompt (`CLAUDE.md` → "Prompts for Agents").
3. Run "WIP Commit" (`repair attempt [M]/3`).
4. Re-run ALL the checks.

**After 3 failed attempts** → STOP: report the remaining errors; keep the WIP marker and commits for inspection; `/frg:implement` does not continue its queue. Suggest: "Run `<RERUN>` again after fixing by hand, or use the recovery options."

## Code Review

Add only facts to the prompt (`CLAUDE.md` → "Prompts for Agents").

Launch the **code-reviewer** agent on all changed files, with "Report only; edit no file but item 10's record." and:
1. The list of changed files (`git diff --name-only <checkpoint> HEAD`: the run's commits).
2. `<ASKED>`.
3. The path `constitution.md` (read it whole; check the diff against every applicable rule).
4. Relevant entries from `.claude/memory/MEMORY.md`.
5. The checklists `.claude/checklists/task-review.md` and `.claude/checklists/test-lens.md`, each when it exists and its `**Gate**:` line does not say `off`, and, when `test-lens.md` is on, `.claude/commands/_test-rules.md`. Instruction: "Report every failed item by its id and every failed rule by its name. For `/frg:fix`, checklist items about a task file, its contracts or its Completion Notes do not apply. For `/frg:implement`, the task's Status, its Done When ticks and its Completion Notes are written, and its final commit made, after this review: do not report them missing."
6. **New exports** (the reviewer's independent reuse check): the output of `python3 scripts/forge/new-exports.py --base <checkpoint>`, which reads `.claude/quality-profile.json` → `newExports` (when unset, list the new exported symbols of the diff by hand), together with the implementer's `Reuse check:` lines and the `## Reuse` section of the implementer's prompt (search scopes, registry lookup). Instruction: "Do not trust the Reuse check lines. For each new export, search the scopes yourself by name, signature and meaning. A semantic duplicate of existing code, or another derivation of a registered concept, is Critical. A new shared export without a registry row, or without a Reuse check line saying why it is new, is a Warning. Report the count of new exports and of duplicates found."
7. **Types**: the generated type files from the implementer's `## Reuse` section, and the "Existing types" section, pasted verbatim as in Implementer Rule 9: paste the section whole into the prompt; never a path or pointer. Instruction: "Check every type the diff adds against that section, inline included (a field, a parameter, a union), not only new exports."
8. **Copies** (only when `ratchets` sets `groupsCommand`; else skip this item and rely on item 6's search): the output of `python3 scripts/forge/ratchet.py copies --files <changed files> --min-copies 2 --added-since <checkpoint>`; for `/frg:fix`, with the copies listed in a diagnosis, change spec or change Gate that the user approved (none from a `self-confirmed (autonomous)` diagnosis or from the implementer's report). Instruction: "Each listed group is logic with two or more copies that this change added to or changed. It is Critical unless the task file or the plan's 'Copies and Hubs' decides it (a seam task, `not a copy: <reason>` that the code bears out, or the user's answer), or the copies listed with this input."
9. **Comments**: the output of `python3 scripts/forge/comment_lint.py --base <checkpoint>`; each `C` line is a Critical (TR-27) unless the reviewer marks it `false positive: <reason>`; record each such line in `<OPEN>`.
10. **Record** (only when `<RECORD>` is yes): "End the review with `python3 scripts/forge/task-review.py record --verdict <the verdict your findings give: any Critical → BLOCK, else any Warning → WARNINGS, else APPROVE>`." It writes `reviews/task-<NNN>.md` with a hash of the reviewed code.

Classify the review by its findings, not by the verdict word: any Critical → **BLOCK**; else any Warning → **WARNINGS**; else **APPROVE**. Suggestion and Info never change it.
**APPROVE** → the next phase.
**WARNINGS** → interactive: show the findings and the options below; the user chooses. Autonomous mode: "Address now".
**BLOCK** → show the findings and the options below; "Continue" is not offered.

```
⚠️ Code review found issues:
Critical (blocks completion): [file:line] — [description]
Warning (should fix): [file:line] — [description]
Options: 1. Address now (fix, then re-review) · 2. Continue (WARNINGS only: the Warnings go to <OPEN>) · 3. Stop (keep WIP state)
```

**Autonomous mode** (`_autonomous-mode.md`, point `task-review`): "Address now" for every Critical and every Warning, also one you think is wrong. The only exception: a Warning that contradicts a decision recorded with its source (the user's answer, the spec, `history.md`, or the copies list of a diagnosis the user approved) goes to `<OPEN>`, quoting the decision and its source. Nothing else is deferred ("Instruction and config files" below excepted). Still BLOCK after the one re-review is STOP 6. One repair run covers all the Warnings and starts after any Critical repair has passed its re-review, never folded into it. When the "Verify" checks fail after the Warning repair run, return to the commit that run started from (`git revert` its commits, restore its uncommitted changes, delete the files it created; wrapper mode: in the Source Root repository too) and record those Warnings in `<OPEN>`; this is not a STOP, and neither the 3-attempt self-repair loop nor the stop after 3 attempts applies.

Wait for the user's response:
- **Address now**: launch a repair agent to fix the review issues, with "Do not commit."; each repair runs "WIP Commit" (`review repair`). Review effort follows severity:
  - **Critical**: after the fix, re-run the code-reviewer once. If still BLOCK after this second review, STOP and report: "Code review issues persist after repair. Address manually and re-run `<RERUN>`."
  - **Warning** (no Critical left): the fix is confirmed by re-running the "Verify" checks (type check, lint, tests), without another review; then, when `<RECORD>` is yes, run `python3 scripts/forge/task-review.py repair`.
  - **Suggestion / Info**: record in the report; do not fix.
  - **Repair effort**: launch the repair agent with the Agent tool's `effort` one level above the agent's own (`medium` → `high` → `xhigh`; never `max`).
  - **Instruction and config files**: a finding whose fix would reword `CLAUDE.md`, `.claude/agents/*.md`, `.claude/commands/**/*.md` or `.claude/project-config.json` beyond an acceptance criterion is reported to the user (a runner: under `## For the register`, `_autonomous-mode.md` → "Open items"), not fixed.
- **Continue**: only with no Critical issues. Go on with the Warnings in `<OPEN>`.
- **Stop**: keep the WIP marker and commits. Report the state for manual handling.

## Report Block

```
**Changes**:
- [file]: [what changed, 1 line]

**Verification**:
- Type checker: PASS
- Linter: PASS
- Build: PASS [or SKIP: no build command / batch mode]
- Affected tests: PASS [or SKIP: none found / no runner]
- Code review: [APPROVE / WARNINGS: (list) / addressed after review]
```

## Memory

If anything noteworthy happened (a gotcha, a pattern likely to recur, a root cause that shows a systemic issue, a non-obvious technique, a near-mistake), update `.claude/memory/MEMORY.md`; routine work is not recorded. Follow the **Memory Entry Rules** in `.claude/storage-rules.md` (format with date, search before appending, size budget). Add entries under the matching section in MEMORY.md (Known Pitfalls, What Worked, What Failed, External API Quirks, etc.). Commit the entry alone: `/frg:implement` with "WIP Commit" (`memory`), squashed later by `/frg:finalize`; `/frg:fix`, whose squash already ran, with `git add .claude/memory/MEMORY.md && git commit -m "docs: memory — <entry title>"`, following the **Commit Convention** in CLAUDE.md as 8.1 does.
