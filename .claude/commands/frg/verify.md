# /frg:verify — Post-Task Verification

Verifies completed tasks against the original specification's acceptance criteria, performs integration checks, and renders a verdict. Incorporates findings from `/frg:review` if available. It fixes no source code and starts no other command (not `/frg:fix`): the user decides what follows; docs and the squash are `/frg:finalize`'s.

## Usage
```
/frg:verify [spec-file]
```

## Arguments
- `$ARGUMENTS` — Optional path to a spec file or its feature directory in `specs/`. If empty:
  - on a branch `spec/<directory>` (`git branch --show-current`) whose directory exists in `specs/`: that directory;
  - otherwise the one feature whose spec is not `Complete` and whose tasks are all `Complete` (a change spec, which has none, once `/frg:fix` has built it). With several, STOP: "Several features are ready to verify: [directories]. Name one: `/frg:verify specs/<directory>`." With none, STOP: "No built feature to verify: name it: `/frg:verify specs/<directory>`."

## PHASE 1: Load Context

**Source Root**: If `CLAUDE.md` specifies a Source Root other than `.`, run the type check, lint, build and test commands inside that directory.

1. Read the spec file of the feature resolved under Arguments
2. Read the feature's `plan.md`
3. Read all task files in `specs/<KEY|NNN>-feature/tasks/`
   - **Guard**: If a task file (excluding README.md) is not `Status: Complete`, stop: "⛔ Task [N] is [status]. Run `/frg:implement` first."
4. Read `constitution.md`
   - **Guard**: If `constitution.md` contains `to populate_`, stop: "⛔ constitution.md has not been populated yet. Run `/frg:constitute` before using `/frg:verify`."
5. Read `.claude/memory/MEMORY.md`
6. The changed files: `/frg:review` Phase 1 step 6 (its `<base>` and exclusions; in the Source Root in wrapper mode)

**Change spec** (`**Type**: change`, built by `/frg:fix`): there is no `plan.md` and no `tasks/`. Skip steps 2–3, Phase 4.1 (one change, nothing to cross-check), and every task step below (3.3-fallback's "Identify the task(s)", Phase 6's task README, 9.5's task files: its issues are filed as bugs in Phase 9).

## PHASE 2: Read Review Report

Check if `specs/[feature]/review.md` exists.

- **If found**: read the review report and extract:
  The report was written before the fixes: read each finding's code as it is now first. Gone: "fixed after review", not an issue. Its `## Fixed since an earlier review` is history.
  1. **Security findings**: Critical or High → a Critical issue in Phase 5's "Issues Found"; Medium → Warning, Info → Info.
  2. **Performance findings**: in the report's "Review Findings". High → a Warning issue.
  3. **Test assessment**: include verdict (ADEQUATE/GAPS FOUND) in the report. Keep each gap's severity (Suggestion as Info; none given: Warning), after reading the test as it is now: a gap that is closed (the criterion has a test that would fail) is fixed after review.
  4. **Adoption, Structural Check, Comment and Document Truth** (`/frg:review` 4.5–4.7): re-run the four commands of 4.6 (steps 1, 2, 3, 5) with the `<base>` of `/frg:review` Phase 1 step 6; for each Critical or Warning listed under Adoption Check or Comment and Document Truth, read its file:line. Still there: the same severity under Issues Found (none for what the report lists as accepted or kept by the user's answer); gone: fixed after review. Follow-ups are not issues.
- **If not found**: warn and proceed:
  ```
  ⚠️ No review report found. Run `/frg:review` first for a complete verdict.
  Proceeding with AC and integration checks only.
  ```

## PHASE 3: Acceptance Criteria Check

### Structural specs (spec **Type** `structural`)

A structural spec has no new behaviour, so its ACs are invariants proven by commands, not by the running app:
- **One definition**: run the search the AC names over the search scopes (`python3 scripts/forge/quality_profile.py scopes`: `searchScopes` minus `generatedDirs` in `.claude/quality-profile.json`; the source directories when unset) and record the hits; any derivation outside the single definition fails the AC.
- **Ratchet**: run `scripts/forge/gate.sh ratchet -- python3 scripts/forge/ratchet.py check` (or the AC's counting command when `ratchets` is unset) and record each count against the AC's bound; a count that dropped is lowered in the baseline by the spec's last task (the plan's Migration order); `/frg:finalize` Phase 1.6 lowers any it missed, never left for later.
- **Regression**: the full test suites pass unchanged (4.2's run); a test changed by the spec is reviewed for weakened assertions.
- Browser or API verification of ACs (3.0–3.3) is skipped unless an AC names a runtime check; record the skip in the report.

### 3.0: Determine Verification Mode

Read `AC_VERIFICATION` from `.claude/project-config.json`.

- If `"off"`, missing, or file doesn't exist → use **code-reading mode** (skip to 3.3-fallback below)
- If `"auto"`, `"browser-only"`, or `"api-only"` → proceed to 3.1

### 3.1: MCP Availability Check

**Only for `auto` and `browser-only` modes:**

Attempt to call `mcp__chrome-devtools__list_pages`.

- **If succeeds** → `CHROME_MCP_AVAILABLE = true`
- **If fails** (MCP server not running, connection refused, error):
  - `CHROME_MCP_AVAILABLE = false`
  - If mode is `"browser-only"`: warn — "Chrome DevTools MCP is not available. AC verification is set to browser-only but the debugger is not running. Falling back to code reading. Start the WebStorm JS debugger and re-run `/frg:verify` for browser-based verification."
  - If mode is `"auto"`: note — "Chrome MCP not available. Frontend AC items will be verified by code reading."

### 3.2: Launch ac-verifier Agent

No `.claude/agents/ac-verifier.md`: code-reading mode (3.3-fallback). Otherwise launch the **ac-verifier** agent with:
1. The full acceptance criteria section from the spec
2. `CHROME_MCP_AVAILABLE` status (`true`/`false`)
3. `AC_VERIFICATION_URL` from `.claude/project-config.json`
4. `AC_VERIFICATION_API_BASE` from `.claude/project-config.json`
5. `AC_VERIFICATION` mode (`auto`/`browser-only`/`api-only`)
6. The changed files (Phase 1 step 6; for code-reading fallback on items that cannot be browser/API verified)
7. The spec's tag as its test titles carry it (`.claude/storage-rules.md` → "Labels": `[spec-007]`), and the criteria the plan's Serves (a change spec: its test decision) proves by hand: they are MANUAL, whatever a screenshot shows, unless the user hands the check to you (item 8)
8. What the user made ready or handed over (their message; a runner's Inputs), verbatim: a sign-in, an account, a running server, "you check it". A runner resumed for this repeats 3.2–3.4 for those criteria, then goes on from Phase 5
9. Instruction: "Verify each AC item. For items you cannot verify via browser/API, fall back to reading the changed files listed below."

Add only facts to the prompt (`CLAUDE.md` → "Prompts for Agents").

### 3.3: Merge Results

Use the agent's structured report to populate the AC verification checklist:

```markdown
## Acceptance Criteria Verification

| AC | Description | Task(s) | Category | Status | Evidence |
|----|-------------|---------|----------|--------|----------|
| AC-1 | [description] | Task [N] | frontend | PASS | [snapshot/screenshot/explanation] |
| AC-2 | [description] | Task [N] | backend | FAIL | [expected vs actual] |
| AC-3 | [description] | Task [N] | manual | MANUAL | [reason cannot automate] |
...
```

### 3.3-fallback: Code-Reading Mode

If AC verification is off, the agent doesn't exist, or MCP probe failed in browser-only mode — read the code. A check handed over (3.2 item 8) is still done in the app, with your own tools:

For EACH acceptance criterion (AC-N) in the spec:
1. **Identify the task(s)** that addressed this criterion
2. **Read the changed files** and verify the criterion is actually satisfied
3. **Mark status**: PASS / FAIL / PARTIAL / MANUAL (a check only a person can make)

Generate the same checklist table (without the Category column), and record why code reading was used in the report's `**Verified by**:` line.

### 3.4: Handle Failures

A criterion that is FAIL or PARTIAL, and a failed type check, lint, build or test (4.2), is a Critical issue: name what is missing and where; Phase 9 files it for `/frg:fix`.

## PHASE 3.5: Intent Check

The ACs above come from the spec; this phase checks the change against the user's own request, which the spec may have narrowed. Read `.claude/commands/_intent-check.md` and follow its "Running the Check" and "Handling the Result". An included DIRECT surface is a Critical issue in "Issues Found" and makes the verdict NEEDS WORK; when covering it needs new behaviour or new ACs, the verdict is REJECTED and the surface goes into the rework's request (Phase 8). A surface the user excludes is closed.

## PHASE 4: Integration Check

Individual code quality was reviewed per-task during `/frg:implement` Phase 3.3. This phase checks what only the epic-level view can see: cross-task integration and overall consistency.

### 4.1: Cross-Task Consistency

Read the key integration points between components built by different tasks:
- Shared types/interfaces: are they used consistently across all consumers?
- Import chains: do the pieces connect correctly?
- API contracts: do callers and providers agree on signatures and behavior?
- State flow: does data move correctly between layers built by different tasks?

Flag any inconsistencies as Critical issues.

### 4.2: Automated Checks

Run these on the changed files (Phase 1 step 6). Run each command check through `scripts/forge/gate.sh verify-<check> -- <command>` and bypass build caches (see `_implement-pipeline.md` → "Verify", "Build caches"):
- **Type checker**: Run the Type Check Command from CLAUDE.md and report result
- **Linter**: Run the Lint Command from CLAUDE.md and report result
- **Build** (if Build Command is specified in CLAUDE.md): Run the build command and report result. Skip if no Build Command is configured
- **Tests**: the full test suite, as `_multi-task-continuation.md` → "Batch Gate" step 2 finds it: fixes and a rebase came after the last wave's run
- **Scope creep**: Compare changed files against the spec's scope boundaries — flag files outside scope. Files changed to cover a surface the user included (an Include answer in the request record, `_intent-check.md` → "The Request Record") are in scope. Behaviour that neither the spec nor an Include answer asked for, even useful, is scope creep too
- **Leftover artifacts**: Check for debug logs, bare TODOs, commented-out code

## PHASE 5: Generate Verification Report

**The verdict**:
- **APPROVED**: every criterion PASS (MANUAL rows listed for the user), no Critical issue, the type check, lint, build and tests pass, and no included intent surface is open. Warnings do not change it: they stay in the report as open items (Phase 8 names them; `/frg:finalize` lists them).
- **NEEDS WORK**: a Critical issue (a FAIL or PARTIAL criterion and a failed check are Critical: 3.4).
- **REJECTED**: the spec itself is wrong (the request cannot be met as specified, or meeting it needs another design), or an included intent surface needs new behaviour or new ACs (Phase 3.5); the rework is a new feature (Phase 8).

Read `.claude/commands/_writing.md` → "Reports" first, then save the report to `specs/[feature]/verification.md` (a rerun overwrites it):

```markdown
## Verification Report

**Feature**: [<KEY|NNN>-feature-name]
**Spec**: [spec file path]
**Tasks**: [task directory path]
**Date**: [date/time]

### Acceptance Criteria
[The table of 3.3 (or 3.3-fallback), with its evidence and notes; for a structural spec, one row per AC with its command result: hits or count]

**Result**: [ALL PASS / X of Y PASS][; M manual]
**Verified by**: [the ac-verifier agent, in a browser or via the API | the ac-verifier agent; [frontend / backend] criteria by code reading, [Chrome MCP not available / no API base set / no test account / mode] | commands (structural spec) | code reading — AC verification switched off in this project / no ac-verifier agent configured / Chrome MCP not available in browser-only mode]

### Intent Check
[From Phase 3.5, as `_intent-check.md` → "Handling the Result" (Report) lays out: readings, the reading implemented, DIRECT surfaces with their outcome, BROADER as Info; or its skip or could-not-run line]

### Code Quality
- Type checker: PASS/FAIL
- Linter: PASS/FAIL
- Build: PASS/FAIL/SKIP [SKIP: no Build Command]
- Tests: PASS/FAIL/SKIP [SKIP: no test runner]
- Cross-task consistency: PASS/FAIL [details if fail]
- No scope creep: PASS/FAIL [details if fail]
- No leftover artifacts: PASS/FAIL [details if fail]

### Review Findings
[Include if review.md was found, otherwise: "No review report available — run `/frg:review` for security, performance, and test coverage analysis."]

**Security**: Critical: [N] | High: [N] | Medium: [N] | Info: [N] [or "skipped"]
**Performance**: High: [N] | Medium: [N] | Low: [N] [or "not reviewed" / "skipped"; "covered by the code reviewer" when review.md says so]
**Test Coverage**: [ADEQUATE / GAPS FOUND / "not reviewed" / "skipped"]
**Adoption / Structure / Comments**: [N open, M fixed after review] [or "skipped"]

[List Critical/High findings that affect the verdict]

### Issues Found
[List any issues, categorized by severity; a constitution violation is always Critical]

#### Critical (must fix before merge)
- [issue description, file, suggested fix]

#### Warning (not blocking: open items)
- [issue description, file, suggested fix]

#### Info (nice to have)
- [observation]

### Overall Verdict
[APPROVED / NEEDS WORK / REJECTED]

[If NEEDS WORK: the number of Critical issues (listed above)]
[If APPROVED: ready for finalize; the Warnings left open]
```

Phase 7 commits it.

## PHASE 6: Update Spec Status

If the verdict is APPROVED (Warnings left open do not hold the spec):
1. Update the spec file status to "Complete"
   - In the spec, change `- [ ]` to `- [x]` for every AC that passed verification
2. Update the task index README.md with a completion summary

If the verdict is NEEDS WORK or REJECTED:
1. Leave the spec's status as it is
2. Suggest next steps (Phase 8); Phase 9.5 adds the issues it files no bug for to their task files

## PHASE 7: Memory Update

Update `.claude/memory/MEMORY.md` with lessons learned from this feature (always, even when everything passed):

- **What went well**: Patterns that worked, good decisions in the spec
- **What went wrong**: Issues discovered during verification, things that should have been caught earlier
- **New patterns**: Any new code patterns introduced that should be followed in future work
- **Pitfalls**: Gotchas discovered that should be avoided in similar work

Follow the **Memory Entry Rules** in `.claude/storage-rules.md` (format with date, search before appending, size budget). Add entries under the matching section in MEMORY.md (Known Pitfalls, What Worked, What Failed, External API Quirks, etc.).

Keep memory entries concise (1-2 lines each). Link to specific files if relevant.

**Commit** what this run wrote so far, by path, so the squash of `/frg:finalize` takes it:
```
git add specs/[feature]/verification.md specs/[feature]/spec.md [specs/[feature]/tasks/README.md] [specs/[feature]/history.md] .claude/memory/MEMORY.md && git diff --cached --quiet || git commit -m "[WIP] Verification: [feature-name]"
```

## PHASE 8: Present Results

Show the user the verification report and recommend next action, in words (`CLAUDE.md` → "Talking to the User"):

- If APPROVED: "All acceptance criteria are met and integration checks pass. Next: run `/frg:finalize` to write the feature summary, generate docs and squash." Name each Warning left open and each MANUAL criterion ("check by hand: …"), one line each. Autonomous mode: put each under `## For the register` in the run report, with its severity.
- If NEEDS WORK: "Found [N] issues. Details in the verification report above." Then proceed to Phase 9.
- If REJECTED: "The spec itself needs revisiting: [the fundamental problem, or the included intent surface the spec does not cover]. This feature stays as built and its report says why. Start the rework as a new feature: `/frg:research` with a request that names this feature and `specs/<directory>/verification.md`." Its tasks are done, so `/frg:plan` and `/frg:breakdown` are not re-run here. Autonomous mode: return `blocked` with `blockers: STOP 6 (verify rejected: <the problem>)`.

## PHASE 9: Issue Report (if NEEDS WORK)

Present the report's Critical and Warning issues to the user with actionable guidance.

### 9.1: Present Issues

List each Critical and Warning issue from the verification report with a sequential number. For each issue, indicate the type and suggested action:

```
## Issues Found

### Code Issues
1. [Critical] [file path] — [issue description]
   → Run `/frg:fix "[description]"` to address
2. [Warning] [file path] — [issue description]
   → Run `/frg:fix "[description]"` to address

### Info (no action needed)
- [observation]
```

### 9.2: Failure-Count Guidance

Based on the number of Critical + Warning issues, add context-aware guidance:

- **1-3**: "[N] issues found. You can run `/frg:fix` for each in the current session."
- **4-6**: "[N] issues found. Run `/frg:fix` for each, but consider `/compact` after every 2-3 fixes to manage context."
- **7+**: "[N] issues found. This many failures may mean the spec or the plan was wrong: check that before fixing them one by one."

### 9.3: Offer Batch Bug Filing

After presenting issues and guidance, offer to create bug files:

```
Create bug files for all [N] issues? Each file will contain the AC reference,
expected/actual behavior, and affected files — enough context for a fresh
`/frg:fix` session.
  1. Yes — create bug files for all issues
  2. Select — create bug files for specific issues (provide numbers)
  3. No — I'll handle these manually
```

Wait for user response.

**Autonomous mode** (`_autonomous-mode.md`, point `bugs`): "Yes" for every Critical issue; this run never fixes product code. Warnings are not filed: they go under `## For the register` in the run report.

### 9.4: Create Bug Files (if requested)

**Determine next bug number**: Scan `bugs/` for existing `.md` files in this tree and in every other worktree (`git worktree list`), find the highest NNN prefix across all of them, and assign numbers sequentially from there. Do this ONCE before creating any files.

For each issue being filed, create a bug file in `bugs/` following the format in `.claude/storage-rules.md`:
1. Write `bugs/NNN-short-description.md`
2. Populate all fields:
   - **Status**: Open
   - **Source**: verify
   - **Severity**: from the verification report
   - **Feature**: path to the feature's spec.md
   - **AC**: the acceptance criterion that failed (e.g., AC-2), or N/A
   - **Expected Behavior**: what the AC says should happen (from the spec); for an intent issue, the request's words the surface rests on
   - **Actual Behavior**: what verification observed (from the report evidence)
   - **File(s)**: affected files with area/function references (not line numbers)
   - **Evidence**: verification method and specific output
   - **Related Issues**: list of other bug files created in this batch

Present the created files:

```
Bug files created:
- bugs/NNN-xxx.md — [short title]
- bugs/NNN-yyy.md — [short title]
- bugs/NNN-zzz.md — [short title]

To fix: run `/frg:fix bugs/NNN-xxx.md` for each issue.
After fixes, run `/frg:verify` to confirm.
```

### 9.5: Task Files

After 9.3's answer (and 9.4 when it ran), add each issue not filed as a bug to the task file whose code it concerns, as a note under its Completion Notes; the task's `Status` stays Complete. Commit the bug files and the notes by path (`[WIP] Verification: [feature-name] — issues`).
