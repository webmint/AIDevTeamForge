# /frg:fix — Small Bug Fix or Small Change

Lightweight workflow for diagnosing and fixing small bugs, and for building small changes. Uses the project's agents and enforces all constitution rules, without the full spec→plan→breakdown pipeline.

## Usage
```
/frg:fix "description of the bug"
/frg:fix "description" --file path/to/suspected/file.ts
/frg:fix bugs/NNN-short-description.md
/frg:fix specs/<KEY|NNN>-*          (a change spec)
/frg:fix "a small change"
```

## Arguments
- `$ARGUMENTS` — A path to a bug file in `bugs/` (e.g., `bugs/003-null-check.md`), a change spec directory, or a description of the bug or change with an optional `--file` flag. If empty, ask the user to describe the bug.

## When to Use /frg:fix vs /frg:specify

Use `/frg:fix` when:
- The bug is small and localized (1-5 files affected)
- The root cause is likely a single mistake (wrong value, missing check, typo, null reference)
- No architectural changes are needed
- Or a small change: different behaviour, at most 5 files and two layers, no new module, table, endpoint or dependency

Use `/frg:specify` instead when:
- A change larger than that, or one whose request leaves a product decision open
- Multiple components need coordinated changes
- The fix requires architectural decisions or trade-offs

## Shared Steps

Read `.claude/commands/_implement-pipeline.md` now: its "Rules for the Whole Run" hold from here on, and each phase below names the section it runs. Values for it: `<LABEL>` `Fix: [short description]`; `<GATE>` `fix`; `<CHECKPOINT>` `Pre-fix: [short description]`; `<SCOPE>` the diagnosis's File(s) and the test files of its **Test** line; `<ASKED>` the bug, its root cause, the approved approach and the test decision (2.4), or for a change Phase 6's **Change:** line; `<AGENT>` the agent 2.3 selected; `<OPEN>` the report's **Open findings** line (8.3), and for a fix that belongs to a spec what its review accepted (comment-lint false positives, copies the user keeps) also in `specs/<dir>/reviews/accepted.md`; `<RERUN>` `/frg:fix`; `<RECORD>` no. Every agent prompt below carries only facts (`CLAUDE.md` → "Prompts for Agents").

Wrapper mode: read `.claude/commands/_source-repo.md` now as well; 8.1.1 squashes the source repository with its "Squash". After a compaction, read both parts again (`_source-repo.md` in wrapper mode only) before the next step.

## PHASE 0: Recovery Check

Read `.claude/wip.md`. If it does NOT exist, skip to PHASE 1.

If it exists, read `.claude/commands/_recovery.md` and follow its instructions with `CALLING_COMMAND = fix`.

## PHASE 1: Load Context

### 1.0: Input Detection

**The kind.** A **bug** restores intended behaviour. A **change** asks for different behaviour: a spec directory whose `spec.md` says `**Type**: change`, or a request or bug file asking for it. For a change, read `.claude/commands/_fix-change.md` now: its sections replace the steps they name by heading; the **Change:** lines below are the rest. A conductor runner's input is a bug (a file, a finding or a CI failure) or a change spec.

**Change:** for a change spec, the description is the spec's Summary, 1.2's files are its Affected Areas, and 1.3 counts them.

**If `$ARGUMENTS` matches a path to an existing file in `bugs/`** (e.g., `bugs/003-null-check.md`):
1. Read the bug file
2. The bug description is its **Description**, with **Expected Behavior** (what correct means), **Actual Behavior** and **Evidence** when it has them; the files of its **File(s)** table are the `--file` targets (none when "(not specified)")
3. Status `Fixed`: say so and ask whether the bug came back; go on only on yes (autonomous: change nothing, return `done`)
4. Its **Status** becomes "In Progress" in Phase 3, not before: a fix stopped at the scope check or the diagnosis leaves it `Open`

**A `bugs/` path that does not exist**: stop: "Bug file not found: [path]", with the open bugs in `bugs/`. (Autonomous: this stop and the next are `blocked (wrong input: <path>)`.)

**A spec directory whose `spec.md` is missing or not `**Type**: change`**: stop: "This is not a change spec. Its tasks are built with `/frg:implement`; for a bug in it, describe the bug."

**Anything else**: parse the description and the optional `--file` flag.

### 1.1: Read Project Rules

1. Read `constitution.md`. If it contains `to populate_`, stop: "⛔ constitution.md has not been populated yet. Run `/frg:constitute` before using `/frg:fix`."
2. Read `.claude/memory/MEMORY.md`
3. Read `CLAUDE.md` — note the Source Root (if not `.`, this is a wrapper project)
4. Run `_implement-pipeline.md` → "Checkpoint", its **Clean start** paragraph only, now, so a staged change or a dirty source repository stops the run before the diagnosis; Phase 3 runs it again.

### 1.2: Locate Affected Code

Based on the bug description (and `--file` flag if provided):

1. **If `--file` is provided** (or a bug file lists files): read them as the starting point
2. **If no file specified**: Grep and Glob for code related to the bug description: error messages, function or component names, etc.
3. Read all files that appear related (up to 10 in the first scan)
4. **Task overlap check**: Scan `specs/*/tasks/*.md` for any Pending or In Progress tasks that list the same files in their Files section. If found, warn the user, never block: "Note: Task [N] in feature [X] also targets [file]. Your fix may cause merge conflicts during future task execution."
5. **Read related documentation**: up to 2 documents that `python3 scripts/forge/project-docs.py index --for <affected files>` prints: what the code did when each was checked. What is correct comes from the bug report, the spec and the tests: a document may describe the bug; `stale`: trust the code. None: skip.

### 1.3: Scope Check

Estimate the scope of the bug: how many files it likely affects, and whether it requires architectural changes. If more than 5 files or architectural changes:
```
This bug appears larger than expected:
- Estimated files affected: [N]
- Reason: [why it's complex]

Recommend running `/frg:specify "[bug description]"` instead for proper planning.
Proceed with /frg:fix anyway? (not recommended)
```

Wait for the user's decision.

Test files the fix adds or updates (its **Test** line) do not count toward the 5-file limit.

**Change:** the prompt also fires when the change adds a module (a new source file), a table, an endpoint or a dependency, or changes more than two layers (database, API, interface, another module). Same prompt, same autonomous point.

**Autonomous mode** (`_autonomous-mode.md`, point `fix-scope`): STOP 1: return `blocked` with the scope estimate and the recommendation to run `/frg:specify`; never proceed.

## PHASE 2: Diagnose

### 2.1: Choose Diagnosis Strategy

**If the bug is a runtime error** (console errors, crashes, white screens, API failures, rendering issues):
- Launch the **runtime-debugger** agent with the bug description (not installed: trace the error yourself)
- It takes screenshots (if a browser is available), checks console/logs, traces the error to source code and reports the root cause; it fixes nothing yet. Its prompt includes: "Diagnose only. Do NOT apply any fixes. Report: (1) exact error, (2) root cause file and line, (3) why it happens, (4) suggested minimal fix."

**If the bug is a logic error** (wrong behavior, incorrect calculations, missing validation, data issues):
- Trace the code path manually (Read, Grep), following the data flow from input to output
- Identify where the actual behavior diverges from expected behavior
- Check type definitions for mismatches

**If the bug is a build/compilation error** (type errors, import issues, dependency problems):
- Run the build/type-check command and read the error output
- Trace each error to its source file
- Check for recent changes that may have caused the regression (`git log --oneline -10`)

### 2.2: Class Sweep

Name the class of the defect (the kind of mistake, not this instance) and search the scopes (`.claude/quality-profile.json` → `searchScopes`, via `python3 scripts/forge/quality_profile.py scopes`; the source directories when unset) for siblings of the same class; prefer a class-level guard (a constraint, a shared validator, a catalog test) over a call-site patch. The siblings go into the diagnosis's **Class** line, where the user decides which the fix covers; those it does not cover stay named in the report (offer a bug file for them, `/frg:report-bug`; autonomous: under `## For the register`).

### 2.3: Select Fix Agent

Read `.claude/commands/_agent-assignment.md` and select the agent based on the affected file's layer. If the selected agent doesn't exist, use that file's fallback.

### 2.4: Present Diagnosis

```
## Diagnosis

**Bug**: [user's description]
**Root cause**: [what's actually wrong and why]
**File(s)**: [affected file paths with line numbers]
**Fix approach**: [what needs to change — 1-3 sentences]
**Copies**: [the copies of the faulty logic (4.1 rule 1's command or search) and which of them the fix changes, their files in **File(s)**, or "none"]
**Class**: [the class; the count of its siblings, the first 10 (file:line) and which of them this fix covers, their files in **File(s)**, or "no siblings"]
**Test**: [the regression test the fix adds (file; the behaviour it proves; it fails without the fix) and the existing tests whose assertions the fix changes, or "none" with the reason; constitution 3.4 says when a test is required]
**Fix agent**: [selected agent name]
**Risk**: [what could go wrong with this fix]
```

When **File(s)** (tests aside) now lists more than 5 files, run 1.3's scope check again first.

Present this to the user. **HARD GATE**: apply no fix until the user agrees with the diagnosis.

**Autonomous mode** (`_autonomous-mode.md`, point `fix`): self-confirm the diagnosis once the evidence shows the root cause (a reproduction, a failing test or a quoted code path), and record it in the fix report. Without such evidence after 3 attempts: STOP 6. Where a later step says approved (the fix agent's approach and **Test** line, `<ASKED>`), write `self-confirmed (autonomous)` instead: nobody approved it; the **Copies** line lists the copies found and ends `none decided (self-confirmed)`, the **Class** line lists the siblings and covers none; the copies' files still go into **File(s)** (an extraction changes them) and count in 2.4's re-check. The code-review and test-assessment steps stay mandatory.

## PHASE 3: Pre-Flight Check

Before writing any code, run `_implement-pipeline.md` → "Checkpoint". A bug file given as input: set its **Status** to "In Progress" now.

### 3.1: WIP Marker Block

The `## Fix` block of the WIP marker, and its first phase. After a crash the approved diagnosis exists only here, so each line holds it whole:
```markdown
## Fix
Bug: [the bug description, one line]
Bug file: [bugs/NNN-*.md | none]
Type: bugfix
Root cause: …
Fix approach: …
Copies: …
Class: …
Test: …
Fix agent: …
```
`Phase: 4 (Apply Fix)`

## PHASE 4: Apply Fix

### 4.1: Launch Fix Agent

Use the Agent tool to launch the agent selected in Phase 2.3. You are the orchestrator — delegate the fix, do not write implementation code yourself.

Provide the agent with all context (it reads only `constitution.md` itself; everything else comes from this prompt):

```
You are fixing a diagnosed bug.

## Diagnosis
[Full diagnosis from Phase 2.4 — bug description, root cause, affected files, line numbers, why it happens]

## Approved Fix Approach
[The fix approach the user approved]

## Test
[The approved **Test** line.] Update the existing tests whose assertions the fix changes, and write the regression test it names: the smallest test that fails without the fix and passes with it, in the project's existing test patterns. With "none", write no test.

## Files to Change
[The diagnosis's File(s) and the **Test** line's files]

## File Contents
[Content of the affected source files — already read in Phase 1.2]

## Documentation Context
[Content from related docs/ files found in Phase 1.2 step 5, if any. Describes intended behavior for this area. Omit if no docs were found.]

## Reuse
[As `_implement-pipeline.md` → "Reuse Section" says]

## Rules
1. Make the smallest possible change that fixes the bug: no refactoring of surrounding code, no feature additions, no "while I'm here" improvements. Consolidation: when the faulty logic is copied elsewhere (`python3 scripts/forge/ratchet.py copies --files <the file> --min-copies 2`; search the codebase for the copies when `ratchets` has no `groupsCommand`), either extract the shared definition and fix it once (within the 5-file limit) or fix every copy the diagnosis's **Copies** line lists as changed and list them in your report; a copy that line does not list: extract the shared definition, or stop and report it; a fix in one copy only leaves the defect in the others. Fix also every sibling the **Class** line says this fix covers
[the "Implementer Rules" block of `_implement-pipeline.md`, rules 2–9, pasted verbatim]
10. Early returns over deep nesting; named constants, no magic values; no debug artifacts (console.log, debugger, etc.); handle both success and error paths

## Do NOT
- Refactor surrounding code
- Add features not related to the bug
- Change files not listed above, except a shared definition rule 1 extracts (within the 5-file limit) or a file compilation needs
- Commit (the command commits)
```

Then run `_implement-pipeline.md` → "WIP Commit" (`fix applied`).

Update `.claude/wip.md` — change Phase to `5 (Verify)`.

## PHASE 5: Verify (with Self-Repair)

Run `_implement-pipeline.md` → "Verify", with these checks of its own: the root cause found in 2.4 is addressed; the obvious happy path still works. **Change:** each After criterion holds in the changed code.

## PHASE 6: Code Review

Update `.claude/wip.md` — change Phase to `6 (Code Review)`.

Run `_implement-pipeline.md` → "Code Review"; input 2 is `<ASKED>`. **Change:** it is the spec's criteria (change spec) or the request with Now and After (direct change). Phase 6 runs for both kinds: `/frg:review` has no general code review.

## PHASE 7: Test Assessment

Update `.claude/wip.md` — change Phase to `7 (Test Assessment)`.

Launch the **qa-engineer** agent as an independent check of the fix's tests. It runs as a separate agent every time, never a self-review.

Provide the agent with: the changed files (the fix's tests among them), the diagnosis with its **Test** line, the existing test files related to the changed code (find them via Grep/Glob), and `.claude/commands/_test-rules.md`.

The agent checks that the regression test would fail without the fix (read against the root cause), that no existing test still asserts the behaviour the fix changed, and that a "none" decision leaves the root cause guarded. It writes a test only for a gap it names, under `_test-rules.md`, commits nothing and never rewrites the fix's tests; otherwise it reports "no gap" with the reason.

If it added or changed a test: add those files to `<SCOPE>`, run `_implement-pipeline.md` → "WIP Commit" (`tests`) and the "Verify" checks, then "Code Review" with inputs 1, 2, 3 and 5 only (items 6–10 skipped), input 1 being those files: Instruction: "Review only these test files, added by the test assessment after the fix's review."

**Change:** it also checks that the tests asserting Now were updated and that After's test names the criterion it proves (change spec) or the After behaviour (direct change).

## PHASE 7.5: Documentation Update (MANDATORY)

Update `.claude/wip.md` — change Phase to `7.5 (Documentation)`.

### 7.5.1: Launch Tech-Writer

Launch the **tech-writer** agent (not installed: a `general-purpose` agent) with this prompt:

```
A bug fix changed these files. Evaluate whether documentation needs updating.

## Bug Context
[Bug description and root cause from Phase 2.4]

## Files Changed
[List of changed files]

## Existing Docs
[Output of `project-docs.py index --for <changed files>`]

## Instructions
1. Read each changed file and determine if any public API signatures, documented behavior, or user-facing output changed
2. If so: fix doc comments it made wrong (add none) and the document, as `.claude/commands/_project-docs.md` says (read it first; stamp the document last)
3. If the fix only restores previously-documented behavior or is purely internal: report "No doc update needed" with justification, and stamp the documents above that still hold

Use the document-when/skip-when criteria from the tech-writer workflow.
```

### 7.5.2: Commit

If the tech-writer made changes, run `_implement-pipeline.md` → "WIP Commit" (`doc update`). If it changed a source file (a doc comment), run the type check and lint of "Verify" (checks 2 and 3) on it first; a failure goes to its self-repair loop.

## PHASE 8: Report & Clean Up

Update `.claude/wip.md` — change Phase to `8 (Report & Clean Up)`.

### 8.1: Final Commit

Commit a changed `reviews/accepted.md` ("WIP Commit", `accepted`), then squash all `[WIP]` and `[checkpoint]` commits of this fix into one.

First, check that none of the commits to squash is on a remote (as `_source-repo.md` → "Squash" step 1): compare `git rev-list --count <base>..HEAD --not --remotes` with `git rev-list --count <base>..HEAD`.
- Equal counts (also no remote, or no upstream) → the commits are **local only** → safe to squash, to the checkpoint's base (`_implement-pipeline.md` → "Checkpoint"):
  ```
  git reset --soft <base>
  git diff --cached --quiet || git commit -q -m "fix([area]): [concise description of what was fixed]"
  ```
- A lower first count → some were already pushed (as last fetched) → **skip squashing** and keep commits as-is.

Follow the **Commit Convention** section in CLAUDE.md (format and attribution rules).

### 8.1.1: Source Repo Squash

Skip when `SOURCE_ROOT` is `.`. Run `_source-repo.md` → "Squash" with the source base (its "Checkpoint") and the bug description (2.4) as the description.

### 8.1.5: Update Bug File (if applicable)

If the input was a bug file (1.0) that is not `Fixed` yet:
1. Update the bug file's **Status** to "Fixed"
2. Fill in the **Fixed** date with today's date (YYYY-MM-DD)
3. Fill in the **Fix Notes** section with:
   - The root cause from Phase 2.4
   - A 1-2 sentence summary of what was changed
   - The commit reference from Phase 8.1 (wrapper mode: the source commit of 8.1.1, or the source HEAD)
4. Commit it alone, following the **Commit Convention** in CLAUDE.md: `git add <bug file> && git commit -m "docs: bug — <bug title>"` (the form of the Memory commit, `_implement-pipeline.md` → "Memory")

### 8.2: Delete WIP Marker

Delete `.claude/wip.md`.

### 8.3: Present Report

```
## Bug Fix Complete

**Bug**: [user's description]
**Root cause**: [what was wrong]
**Fix**: [what was changed, 1-2 sentences]
**Class**: [class — siblings found n, fixed n; the rest: file:line each, and their bug files when filed]

[`_implement-pipeline.md` → "Report Block": Changes and Verification]

**Open findings**: [Warnings continued or reverted, comment-lint false positives, or "none"]

**Tests**: [the fix's test in [file] / none — [reason]; qa: no gap / added [file]]

**Documentation**: [updated docs/features/X.md / no doc update needed — justification]

**Commit**: `fix([area]): [description]`
```

A bug file whose **Feature** is a spec: end with `Next: /frg:verify specs/<KEY|NNN>-*`.

**Change:** `**Now**`, `**After**`, `**Answers**` (or the spec path) replace Root cause, Fix and Class. The commit line is `feat(...)` (direct change) or "WIP, squashed at /frg:finalize" (change spec). A change spec's report ends with: `Next: /frg:review specs/<KEY|NNN>-*`, then `/frg:verify`, then `/frg:finalize`.

## PHASE 9: Memory Update

Run `_implement-pipeline.md` → "Memory".

## PHASE 10: Session State Update

Read `.claude/commands/_context-maintenance.md` and follow "After /frg:fix".
