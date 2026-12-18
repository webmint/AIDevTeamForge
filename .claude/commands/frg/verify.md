# /frg:verify — Post-Task Verification

Verifies completed tasks against the original specification's acceptance criteria, performs integration checks, and renders a verdict. Incorporates findings from `/frg:review` if available.

## Usage
```
/frg:verify [spec-file]
```

## Arguments
- `$ARGUMENTS` — Optional path to a spec file or its feature directory in `specs/`. If empty, use the most recently modified spec in `specs/`.

## PHASE 1: Load Context

**Source Root**: If `CLAUDE.md` specifies a Source Root other than `.`, run type-checking and linting commands inside that directory.

1. Read the spec file (from `$ARGUMENTS` or most recent feature directory in `specs/`)
2. Read the feature's `plan.md`
3. Read all task files in `specs/<KEY|NNN>-feature/tasks/`
4. Read `constitution.md`
   - **Guard**: If `constitution.md` contains `to populate_`, stop: "⛔ constitution.md has not been populated yet. Run `/frg:constitute` before using `/frg:verify`."
5. Read `.claude/memory/MEMORY.md`

**Change spec** (`**Type**: change`, built by `/frg:fix`): there is no `plan.md` and no `tasks/`. Skip steps 2–3, Phase 4.1 (one change, nothing to cross-check), and every task step below (3.3-fallback's "Identify the task(s)", Phase 6's task cross-check, task README and task files: its issues go to Phase 9). The changed files are `git diff --name-only <base>`, with `<base>` as `/frg:review` Phase 4.5, in the Source Root in wrapper mode. Where a step names `/frg:implement`, `/frg:plan` or `/frg:breakdown` to fix a gap, read `/frg:fix bugs/NNN-*.md` for each issue Phase 9 files (the spec is In Progress, so `/frg:fix specs/<KEY|NNN>-*` no longer applies).

## PHASE 2: Read Review Report

Check if `specs/[feature]/review.md` exists.

- **If found**: read the review report and extract:
  1. **Security findings**: any finding with severity Critical or High → add as a Critical issue in Phase 5's "Issues Found" section. Medium/Info findings → add as Warning/Info respectively.
  2. **Performance findings**: include in the report's "Review Findings" section. High-impact bottlenecks that violate spec criteria → add as Warning issues.
  3. **Test assessment**: include verdict (ADEQUATE/GAPS FOUND) in the report. If GAPS FOUND, add coverage gaps as Warning issues.
  4. **Adoption, Structural Check, Comment and Document Truth** (`/frg:review` 4.5–4.7; written before the fixes, which come before `/frg:verify`): re-run the four commands of 4.6 (steps 1, 2, 3, 5) with the `<base>` of 4.5; for each Critical or Warning listed under Adoption Check or Comment and Document Truth, read its file:line. Still there: the same severity under Issues Found; gone: fixed after review. Follow-ups are not issues.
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
- **Regression**: the full test suites pass unchanged; a test changed by the spec is reviewed for weakened assertions.
- Browser or API verification of ACs (3.0–3.3) is skipped unless an AC names a runtime check; record the skip in the report.

### 3.0: Determine Verification Mode

Read `AC_VERIFICATION` from `.claude/project-config.json`.

- If `"off"`, missing, or file doesn't exist → use **code-reading mode** (skip to 3.3-fallback below)
- If `"auto"`, `"browser-only"`, or `"api-only"` → proceed to 3.1

### 3.1: MCP Availability Check

**Only for `auto` and `browser-only` modes:**

Attempt to call `mcp__chrome-devtools__list_pages` as a lightweight probe.

- **If succeeds** → `CHROME_MCP_AVAILABLE = true`
- **If fails** (MCP server not running, connection refused, error):
  - `CHROME_MCP_AVAILABLE = false`
  - If mode is `"browser-only"`: warn — "Chrome DevTools MCP is not available. AC verification is set to browser-only but the debugger is not running. Falling back to code reading. Start the WebStorm JS debugger and re-run `/frg:verify` for browser-based verification."
  - If mode is `"auto"`: note — "Chrome MCP not available. Frontend AC items will be verified by code reading."

### 3.2: Launch ac-verifier Agent

Check if `.claude/agents/ac-verifier.md` exists. If not, fall back to code-reading mode (3.3-fallback).

If it exists, launch the **ac-verifier** agent with:
1. The full acceptance criteria section from the spec
2. `CHROME_MCP_AVAILABLE` status (`true`/`false`)
3. `AC_VERIFICATION_URL` from `.claude/project-config.json`
4. `AC_VERIFICATION_API_BASE` from `.claude/project-config.json`
5. `AC_VERIFICATION` mode (`auto`/`browser-only`/`api-only`)
6. The list of changed files across all tasks (for code-reading fallback on items that cannot be browser/API verified)
7. Instruction: "Verify each AC item. For items you cannot verify via browser/API, fall back to reading the changed files listed below."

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

For MANUAL and SKIPPED items, append a note explaining why automated verification was not possible.

### 3.3-fallback: Code-Reading Mode

If AC verification is off, the agent doesn't exist, or MCP probe failed in browser-only mode — use the original code-reading approach:

For EACH acceptance criterion (AC-N) in the spec:
1. **Identify the task(s)** that addressed this criterion
2. **Read the changed files** and verify the criterion is actually satisfied
3. **Mark status**: PASS / FAIL / PARTIAL

Generate the same checklist table (without the Category column), and record why code reading was used in the report's `**Verified by**:` line.

### 3.4: Handle Failures

If ANY criterion is FAIL or PARTIAL:
- Identify what's missing
- Suggest which task needs to be re-executed or a new task to address the gap
- Do NOT attempt to fix it in this command — that's what `/frg:implement` is for

## PHASE 3.5: Intent Check

The ACs above come from the spec; this phase checks the change against the user's own request, which the spec may have narrowed. Read `.claude/commands/_intent-check.md` and follow its "Running the Check" and "Handling the Result". An included DIRECT surface is a Critical issue in "Issues Found" and makes the verdict NEEDS WORK (when covering it is more than a small fix, the next step is a spec revision with `/frg:specify`, not `/frg:fix`); a surface the user excludes is closed.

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

Run these on ALL changed files across all tasks. Run each command check through `scripts/forge/gate.sh verify-<check> -- <command>` and bypass build caches (see `_implement-pipeline.md` → "Verify", "Build caches"):
- **Type checker**: Run the Type Check Command from CLAUDE.md and report result
- **Linter**: Run the Lint Command from CLAUDE.md on all changed files and report result
- **Build** (if Build Command is specified in CLAUDE.md): Run the build command and report result. For wrapper mode projects, run inside the Source Root directory. Skip if no Build Command is configured
- **Scope creep**: Compare changed files against the spec's scope boundaries — flag files outside scope. Files changed to cover a surface the user included (an Include answer in the request record, `_intent-check.md` → "The Request Record") are in scope
- **Leftover artifacts**: Check for debug logs, bare TODOs, commented-out code across all changed files

## PHASE 5: Generate Verification Report

Read `.claude/commands/_writing.md` → "Reports" first, then save the report to `specs/[feature]/verification.md` (a rerun overwrites it):

```markdown
## Verification Report

**Feature**: [<KEY|NNN>-feature-name]
**Spec**: [spec file path]
**Tasks**: [task directory path]
**Date**: [date/time]

### Acceptance Criteria
| AC | Status |
|----|--------|
| AC-1 | PASS/FAIL |
| AC-2 | PASS/FAIL |
...

**Result**: [ALL PASS / X of Y PASS]
**Verified by**: [the ac-verifier agent, in a browser or via the API | the ac-verifier agent; frontend criteria by code reading, Chrome MCP not available | commands (structural spec) | code reading — AC verification switched off in this project / no ac-verifier agent configured / Chrome MCP not available in browser-only mode]

### Intent Check
[From Phase 3.5, as `_intent-check.md` → "Handling the Result" (Report) lays out: readings, the reading implemented, DIRECT surfaces with their outcome, BROADER as Info; or its skip or could-not-run line]

### Code Quality
- Type checker: PASS/FAIL
- Linter: PASS/FAIL
- Build: PASS/FAIL/SKIP [SKIP: no Build Command]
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
[List any issues, categorized by severity]

#### Critical (must fix before merge)
- [issue description, file, suggested fix]

#### Warning (should fix, not blocking)
- [issue description, file, suggested fix]

#### Info (nice to have)
- [observation]

### Overall Verdict
[APPROVED / NEEDS WORK / REJECTED]

[If NEEDS WORK: specific tasks that need re-execution or new tasks needed]
[If APPROVED: ready for finalize]
```

Commit the verification report:
```
git add specs/[feature]/verification.md && git diff --cached --quiet || git commit -m "[WIP] Verification report: [feature-name]"
```

## PHASE 6: Update Spec Status

If all acceptance criteria pass, code quality checks pass and no included intent surface is open (Phase 3.5):
1. **Task completion cross-check**: Before marking spec Complete, verify all task files in `specs/<KEY|NNN>-feature/tasks/` (excluding README.md) have `Status: Complete`. If any task is not Complete, keep spec as "In Progress" and report: "Spec cannot be marked Complete — Task [N] is still [status]."
2. Update the spec file status to "Complete"
   - In the spec, change `- [ ]` to `- [x]` for every AC that passed verification
3. Update the task index README.md with a completion summary

If issues found:
1. Keep spec status as "In Progress"
2. Add issues to the relevant task files
3. Suggest next steps

## PHASE 7: Memory Update

Update `.claude/memory/MEMORY.md` with lessons learned from this feature:

- **What went well**: Patterns that worked, good decisions in the spec
- **What went wrong**: Issues discovered during verification, things that should have been caught earlier
- **New patterns**: Any new code patterns introduced that should be followed in future work
- **Pitfalls**: Gotchas discovered that should be avoided in similar work

Follow the **Memory Entry Rules** in `.claude/storage-rules.md` (format with date, search before appending, size budget). Add entries under the matching section in MEMORY.md (Known Pitfalls, What Worked, What Failed, External API Quirks, etc.).

Keep memory entries concise (1-2 lines each). Link to specific files if relevant.

## PHASE 8: Present Results

Show the user the verification report and recommend next action, in words (`CLAUDE.md` → "Talking to the User"):

- If APPROVED: "All acceptance criteria are met and integration checks pass. Next: run `/frg:finalize` to write the feature summary, generate docs and squash."
- If NEEDS WORK: "Found [N] issues. Details in the verification report above." Then proceed to Phase 9.
- If REJECTED: "Critical issues found that require revisiting the spec. [Describe the fundamental problem]. To address: revise the spec with `/frg:specify`, then re-run `/frg:plan` and `/frg:breakdown`. The current task breakdown should not be re-executed as-is."

## PHASE 9: Issue Report (if NEEDS WORK)

If the verdict is NEEDS WORK and the report contains Critical or Warning issues, present them to the user with actionable guidance. If the verdict is APPROVED or REJECTED, skip this phase entirely.

### 9.1: Present Issues

List each Critical and Warning issue from the verification report with a sequential number. For each issue, indicate the type and suggested action:

```
## Issues Found

### Code Issues
1. [Critical] [file path] — [issue description]
   → Run `/frg:fix "[description]"` to address
2. [Warning] [file path] — [issue description]
   → Run `/frg:fix "[description]"` to address

### Documentation Gaps
3. [Warning] [file path] — [public API lacking docs]
   → Run `/frg:refresh-docs` to address documentation gaps

### Info (no action needed)
- [observation]
```

### 9.2: Failure-Count Guidance

Based on the number of Critical + Warning issues, add context-aware guidance:

**1-3 issues:**
```
[N] issues found. You can run `/frg:fix` for each in the current session.
```

**4-6 issues:**
```
[N] issues found. Run `/frg:fix` for each, but consider `/compact` after every 2-3 fixes to manage context.
```

**7+ issues:**
```
[N] issues found. This many failures may indicate deeper issues with the implementation.
Consider re-running `/frg:implement` for the affected tasks rather than fixing individually.
```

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

**Autonomous mode** (`_autonomous-mode.md`, point `bugs`): "Yes" — file every issue; this run never fixes product code.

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

## IMPORTANT RULES

1. **Verify against spec, not assumptions** — the spec is the contract. If the code does something useful but the spec didn't ask for it, that's scope creep. The one exception is the intent check (Phase 3.5), which checks the change against the user's verbatim request: there, only the user's answer excludes a surface, never the spec's Out of Scope
2. **Be specific about failures** — "AC-2 fails because `orderState.soldToParty` is null when ShippingTypeEnum is SoldTo, but it should return the party data" not "AC-2 fails"
3. **Verification does not fix code** — /frg:verify does not modify source code or invoke /frg:fix. It verifies, reports findings, and renders a verdict. The user decides next steps. Docs and squashing are handled by `/frg:finalize`
4. **Memory updates are mandatory** — even if everything passed, record what you learned
5. **Constitution violations are always critical** — never downgrade a constitution violation to "warning"
6. **Review findings inform the verdict** — if a review report exists, Critical/High security findings become Critical issues in the verdict. Missing review report does not block verification but weakens the verdict. For production-ready features, always run `/frg:review` before `/frg:verify` to catch security and performance issues
