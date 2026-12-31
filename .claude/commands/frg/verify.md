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

## PHASE 0: Long Checks First

These take the longest and need no document, so they run while your context is small. Resolve the feature (Arguments), then, before you read anything else of it:

1. **Guard**: `grep -L "^\*\*Status\*\*: Complete" specs/<directory>/tasks/[0-9]*.md` names a task: stop: "⛔ Task [N] is [status]. Run `/frg:implement` first."
2. The commands of CLAUDE.md, one after another in **one** call (in the Source Root, Bash timeout 600000), each as `scripts/forge/gate.sh verify-<check> -- <command>`, past build caches (`_implement-pipeline.md` → "Verify", "Build caches"). The full set runs every time, whatever passed before this command:
   - **type checker**, **linter** and **build** (no Build Command: skip the build);
   - **tests**: the full suite, as `_multi-task-continuation.md` → "Batch Gate" step 2 finds it: fixes and a rebase came after the last wave's run.
   A failed check does not stop you: it is an issue (3.4). `NOT MEASURED: no test ran` is no failed check: SKIP in the report, no issue. Known to take longer than 10 minutes: start the call in the background, go on with Phase 1, and read its lines before Phase 4.2; still running then: wait with `sleep 170` (Bash `timeout` 200000), never with short polls.

## PHASE 1: Load Context

**Source Root**: If `CLAUDE.md` specifies a Source Root other than `.`, run the type check, lint, build and test commands inside that directory.

1. Read the spec file of the feature resolved under Arguments
2. Read the feature's `plan.md`
3. Read all task files in `specs/<KEY|NNN>-feature/tasks/`
4. Read `constitution.md`, and the Rules of the documents of the changed files (`project-docs.py index --for <files>` names them)
   - **Guard**: If `constitution.md` contains `to populate_`, stop: "⛔ constitution.md has not been populated yet. Run `/frg:constitute` before using `/frg:verify`."
5. Read `.claude/memory/MEMORY.md`
6. The changed files: `/frg:review` Phase 1 step 6 (its `<base>` and exclusions; in the Source Root in wrapper mode)
7. `python3 scripts/forge/code-state.py mark --base <base>`: the code this run sees, the report's **Verified** line

**A second verify**: when `specs/[feature]/verification.md` exists, read `.claude/commands/_second-pass.md` now: it says what is checked again and what is carried over.

**Change spec** (`**Type**: change`, built by `/frg:fix`): there is no `plan.md` and no `tasks/`. Skip the guard of Phase 0, steps 2–3, Phase 4.1 (one change, nothing to cross-check), and every task step below (3.3-fallback's "Identify the task(s)", Phase 6's task README, Phase 9's task files: its issues are filed as bugs).

## PHASE 2: Read Review Report

Check if `specs/[feature]/review.md` exists.

- **If found**: read the review report and extract:
  `python3 scripts/forge/code-state.py since specs/[feature]/review.md --base <base>`: `same`: its findings hold as written, except as item 4 says. Otherwise read each finding's code as it is now first. Gone: "fixed after review", not an issue. Its `## Fixed since an earlier review` is history. A finding that `reviews/accepted.md` calls not true and that still stands in the report was checked by nobody yet: give it to the **code-reviewer** as an open claim (`_final-review.md` → "Open claims"; `confirmed` stays an issue); never decide it yourself. One `known, left by the user` is no issue, nor is what stands under "In older code".
  1. **Security findings**: Critical or High → a Critical issue in Phase 5's "Issues Found"; Medium → Warning, Info → Info.
  2. **Performance findings**: in the report's "Review Findings". High → a Warning issue.
  3. **Test assessment**: include verdict (ADEQUATE/GAPS FOUND) in the report. Keep each gap's severity (Suggestion as Info; none given: Warning), after reading the test as it is now: a gap that is closed (the criterion has a test that would fail) is fixed after review.
  4. **Adoption, Structural Check, Comment and Document Truth** (`_final-review.md` 4.5–4.7): re-run the four commands of 4.6 (steps 1, 2, 3, 5) with its `<base>`, also with `same`: `plan.md` or `accepted.md` may have changed. Their result now counts, not the report's: rate it as 4.6 does. One that says its key is unset or `not checked` decides nothing: the report's findings of that step stand (with `same` as written; otherwise read at file:line, as below). For each Critical or Warning listed under Adoption Check or Comment and Document Truth, unless `same`, read its file:line; gone: fixed after review. The others: the same severity under Issues Found, none for what the report or `accepted.md` now lists as accepted or kept by the user's answer. Follow-ups are not issues.
- **If not found**: warn and proceed:
  ```
  ⚠️ No review report found. Run `/frg:review` first for a complete verdict.
  Proceeding with AC and integration checks only.
  ```

## PHASE 3: Acceptance Criteria Check

### Structural specs (spec **Type** `structural`)

A structural spec has no new behaviour, so its ACs are invariants proven by commands, not by the running app:
- **One definition**: run the search the AC names over the search scopes (`python3 scripts/forge/quality_profile.py scopes`: `searchScopes` minus `generatedDirs` in `.claude/quality-profile.json`; the source directories when unset) and record the hits; any derivation outside the single definition fails the AC.
- **Ratchet**: run `scripts/forge/gate.sh ratchet -- python3 scripts/forge/ratchet.py check --added-since <base>` (wrapper mode: the source's commit; or the AC's counting command when `ratchets` is unset) and record each count against the AC's bound; a count that dropped is lowered in the baseline by the spec's last task (the plan's Migration order); `/frg:finalize` Phase 1.6 lowers any it missed, never left for later.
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
- **If fails**:
  - `CHROME_MCP_AVAILABLE = false`
  - If mode is `"browser-only"`: warn — "Chrome DevTools MCP is not available: the criteria are checked by reading the code. Start it and run `/frg:verify` again for a check in the browser."
  - If mode is `"auto"`: note — "Chrome MCP not available. Frontend AC items will be verified by code reading."

### 3.2: Launch ac-verifier Agent

No `.claude/agents/ac-verifier.md`: code-reading mode (3.3-fallback). Otherwise launch the **ac-verifier** agent with:
1. The full acceptance criteria section from the spec
2. `CHROME_MCP_AVAILABLE` status (`true`/`false`)
3. `AC_VERIFICATION_URL` from `.claude/project-config.json`
4. `AC_VERIFICATION_API_BASE` from `.claude/project-config.json`
5. `AC_VERIFICATION` mode (`auto`/`browser-only`/`api-only`)
6. The changed files (Phase 1 step 6; for code-reading fallback on items that cannot be browser/API verified)
7. The spec's tag as its test titles carry it (`.claude/storage-rules.md` → "Labels": `[spec-007]`), and the criteria the plan's Serves (a change spec: its test decision) proves by hand: they are MANUAL, whatever a screenshot shows, unless the user hands the check to you (item 8). So are those that wait for a value still to be given (below)
8. What the user made ready or handed over (their message; a runner's Inputs), verbatim: a sign-in, an account, a running server, "you check it"
9. Instruction: "Verify each AC item. For items you cannot verify via browser/API, fall back to reading the changed files listed below."

Add only facts to the prompt (`.claude/rules/forge.md` → "Prompts for Agents").

**A value still to be given** (an open question of the spec, or a plan row, that is the user's to give): a criterion that needs the value itself is MANUAL, its reason the value and its setting. An app that does not start without it is no bug: start it with a test value, for the check only, and check the other criteria so.

**A runner launched for item 8**: resumed, it repeats 3.0–3.4 for those criteria and goes on from Phase 5; fresh, it runs this command from Phase 0. When it is told "after the closing", it runs only 3.0–3.3 for those criteria (fresh: Phase 1 first): it writes no file and no run report, files no bug and commits nothing. It returns each result on `gates:` (`AC-3=PASS`), a failed one also on `blockers:` with what was expected and observed.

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
3. **Mark status**: PASS / FAIL / PARTIAL / MANUAL (a check only a person can make, or a value still to be given)

Generate the same checklist table (without the Category column), and record why code reading was used in the report's `**Verified by**:` line.

### 3.4: Handle Failures

A criterion that is FAIL or PARTIAL, and a failed type check, lint, build or test (4.2), is a Critical issue: name what is missing and where; Phase 9 files it for `/frg:fix`.

## PHASE 3.5: Intent Check

The ACs above come from the spec; this phase checks the change against the user's own request, which the spec may have narrowed. Read `.claude/commands/_intent-check.md` and follow its "Running the Check" and "Handling the Result". An included DIRECT surface is a Critical issue in "Issues Found" and makes the verdict NEEDS WORK; when covering it needs new behaviour or new ACs, the verdict is REJECTED and the surface goes into the rework's request (Phase 8). A surface the user excludes is closed.

**Older code**: a defect you find yourself is an issue only when it is the feature's (`_review-report.md` → "Whose Code"); any other goes into the report's Info as `in older code`, with its severity, and never changes the verdict.

**Serious defects**: an issue you found, or a finding on the **Ask** line of review.md that has no answer yet, that you would close or leave open because the spec asks for the behaviour or does not mention it: read `.claude/commands/_serious-defect.md`; a serious one is asked, in one message with the questions of this phase, and handled like them. "Fix now" makes it a Critical issue.

## PHASE 4: Integration Check

### 4.1: Cross-Task Consistency

Read the key integration points between components built by different tasks:
- Shared types: do all consumers use them the same way?
- Imports: do the pieces connect?
- API contracts: do callers and providers agree on signatures and behavior?
- State: does data move correctly between the layers?

Flag any inconsistencies as Critical issues.

### 4.2: Automated Checks

The results of Phase 0: type checker, linter, build, tests. Then, on the changed files (Phase 1 step 6):
- **Scope creep**: Compare changed files against the spec's scope boundaries — flag files outside scope. Files changed to cover a surface the user included (an Include answer in the request record, `_intent-check.md` → "The Request Record") are in scope. Behaviour that neither the spec nor an Include answer asked for, even useful, is scope creep too
- **Leftover artifacts**: Check for debug logs, bare TODOs, commented-out code

## PHASE 5: Generate Verification Report

**The verdict**, once every question of Phase 3.5 is answered (a runner with open ones: `_intent-check.md` → "Handling the Result", **Autonomous mode**: no verdict, and Phases 6, 8 and 9 do not run):
- **APPROVED**: every criterion PASS (MANUAL rows listed for the user), no Critical issue, the type check, lint, build and tests pass, and no included intent surface or "fix now" answer is open. Warnings do not change it: they stay in the report as open items (Phase 8 names them; `/frg:finalize` lists them).
- **NEEDS WORK**: a Critical issue (a FAIL or PARTIAL criterion and a failed check are Critical: 3.4).
- **REJECTED**: the spec itself is wrong (the request cannot be met as specified, or meeting it needs another design), or an included intent surface needs new behaviour or new ACs (Phase 3.5); the rework is a new feature (Phase 8).

Read `.claude/commands/_writing.md` → "Reports" first, then save the report to `specs/[feature]/verification.md` (a rerun overwrites it):

```markdown
## Verification Report

**Feature**: [<KEY|NNN>-feature-name]
**Spec**: [spec file path]
**Tasks**: [task directory path]
**Date**: [date/time]
**Verified**: [the line of Phase 1 step 7: `commit …, base …, code …`, whole]
**Scope**: [full | what `_second-pass.md` says]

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
- Tests: PASS/FAIL/SKIP [SKIP: no test runner / no test ran; all skipped: say so]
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
- Set the spec's status to "Complete", and in the spec change `- [ ]` to `- [x]` for every AC that passed.

If the verdict is NEEDS WORK or REJECTED:
- Leave the spec's status as it is, and suggest next steps (Phase 8).

## PHASE 7: Memory Update

Update `.claude/memory/MEMORY.md` with lessons learned from this feature (always, even when everything passed):

- **What went well**: Patterns that worked, good decisions in the spec
- **What went wrong**: Issues discovered during verification, things that should have been caught earlier
- **New patterns**: Any new code patterns introduced that should be followed in future work
- **Pitfalls**: Gotchas discovered that should be avoided in similar work

Follow the **Memory Entry Rules** in `.claude/storage-rules.md` (format with date, search before appending, size budget). Add entries under the matching section in MEMORY.md (Known Pitfalls, What Worked, What Failed, External API Quirks, etc.).

An entry has 1-2 lines and links to its files if relevant.

**Commit** what this run wrote so far, by path, so the squash of `/frg:finalize` takes it:
```
git add specs/[feature]/verification.md specs/[feature]/spec.md [specs/[feature]/history.md] .claude/memory/MEMORY.md && git diff --cached --quiet || git commit -m "[WIP] Verification: [feature-name]"
```

## PHASE 8: Present Results

Show the user the verification report and recommend next action, in words (`.claude/rules/forge.md` → "Talking to the User"):

- If APPROVED: "All acceptance criteria are met and integration checks pass. Next: run `/frg:finalize` to write the feature summary, generate docs and squash." Name each defect in older code (security and data first), each Warning left open and each MANUAL criterion ("check by hand: …"), one line each. Autonomous mode: put each under `## For the register` in the run report, with its severity.
- If NEEDS WORK: "Found [N] issues. Details in the verification report above." Then proceed to Phase 9.
- If REJECTED: "The spec itself needs revisiting: [the fundamental problem, or the included intent surface the spec does not cover]. This feature stays as built and its report says why. Start the rework as a new task: `/frg:light` with a request that names this feature and `specs/<directory>/verification.md`." Its tasks are done, so `/frg:plan` and `/frg:breakdown` are not re-run here. Autonomous mode: return `blocked` with `blockers: STOP 6 (verify rejected: <the problem>)`.

## PHASE 9: Issue Report (if NEEDS WORK)

Read `.claude/commands/_verify-issues.md` and follow it: it shows the issues and files the bugs.
