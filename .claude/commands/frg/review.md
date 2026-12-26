# /frg:review — Expert Code Review

Launches specialist review agents (security, performance, test assessment) and runs the adoption, structural and comment-truth checks on completed feature code. Produces a structured review report for `/frg:verify` to incorporate into its verdict. It renders no overall verdict (`/frg:verify` does) and fixes no code.

## Usage
```
/frg:review [spec-file]
```

## Arguments
- `$ARGUMENTS` — Optional path to a spec file or its feature directory in `specs/`. If empty:
  - on a branch `spec/<directory>` (`git branch --show-current`) whose directory exists in `specs/`: that directory;
  - otherwise the one feature whose tasks are all `Complete` (a change spec, which has none, once `/frg:fix` has built it) and that has no `review.md`. With several, STOP: "Several features are ready for a review: [directories]. Name one: `/frg:review specs/<directory>`." With none, STOP: "No finished feature without a review: name it: `/frg:review specs/<directory>`."

## PHASE 1: Load Context

**Source Root**: Read `CLAUDE.md` and note the Source Root (default: `.`). In wrapper mode (`SOURCE_ROOT != "."`), source files live under the Source Root path and the changed files (step 6) are relative to it — inform agents of this so they read files from the correct location.

1. Read the spec file of the feature resolved under Arguments
2. Read the feature's `plan.md` (architecture decisions and "Runtime" for PHASE 3, the Reuse Map for 4.5, "Copies and Hubs" for 4.6)
3. Read all task files in `specs/<KEY|NNN>-feature/tasks/` — extract:
   - Task titles and completion status
   - Completion Notes (files changed, deviations, findings marked `ask`)
4. Read `constitution.md`
   - **Guard**: If `constitution.md` contains `to populate_`, stop: "⛔ constitution.md has not been populated yet. Run `/frg:constitute` before using `/frg:review`."
5. Read `.claude/memory/MEMORY.md` (for known pitfalls, security patterns, and performance anti-patterns from prior work)
6. `<base>` is `git merge-base HEAD <ref>` (wrapper mode: run in the Source Root, `git -C <Source Root>`, as is the ref check), `<ref>` the first that resolves (`git rev-parse --verify -q`): the binding's `integrationRef` (wrapper mode, in the Source Root: its `sourceIntegrationRef` first), `origin/[DEFAULT_BRANCH]`, `[DEFAULT_BRANCH]` (from `.claude/project-config.json`). Wrapper mode with `sourceIntegrationRef` unset: first `_source-repo.md` → "Base Branch". The changed files: `git diff --name-only <base> -- . ':(exclude)specs' ':(exclude)bugs' ':(exclude)research' ':(exclude)audits' ':(exclude)decompositions' ':(exclude).claude' ':(exclude)CLAUDE.md' ':(exclude)constitution.md'` (wrapper mode: in the Source Root and without the exclusions: Forge's records are not there, and a folder with such a name is the client's code)

7. `python3 scripts/forge/code-state.py mark --base <base>` prints the code this review sees: the report's **Reviewed** line.

**A second review**: when `specs/[feature]/review.md` exists, read `.claude/commands/_second-pass.md` now: it says which of the phases below run, and on what.

**Completeness warning**: Read `specs/[feature]/tasks/README.md`. If any Task Index row has Status other than `Complete`:
```
⚠️ Not all tasks are Complete. Review findings may change after remaining tasks are executed.
Proceeding with review of current state.
```

**Change spec** (`**Type**: change`, built by `/frg:fix`): there is no `plan.md` (its Runtime is "none") and no `tasks/`. Skip steps 2 and 3 and the completeness warning. A check that compares against the plan reports what it finds without that comparison, except copies: the spec's Decisions and its `history.md` answers stand in for the plan's "Copies and Hubs" decision. `/frg:fix` Phase 6 was the code review.

Phases 2–4.7 run together, with the `<base>` of step 6: launch the agents of Phases 2, 3, 4, 4.5 and 4.7 at once, and run Phase 4.6 yourself while they run. Each agent is launched by its type and each prompt carries only facts (`.claude/rules/forge.md` → "Prompts for Agents"), the line "Report only: change no file. Run no test suite, type check, lint or build: the commands before this review ran them." (the **qa-engineer** gets Phase 4's input 6 instead), and its **open claims**. A phase that is skipped or covered another way notes it in the report as the phase says; the report puts that line first in its section.

**Open claims** (only when `specs/[feature]/review.md` existed before this run): what the earlier report found is confirmed or refuted by the agent of its area, never by you: security (Phase 2), performance (3), tests (4), adoption (4.5), comments and any other claim (the **code-reviewer** of 4.7, launched for them even when its list is empty). Which ones: a full review: every Critical, High, Medium and Warning; a second pass: `_second-pass.md` names them. End that agent's prompt with them, each as `<id> <severity> <file:line>: <the finding>` in the earlier report's words, under: "Open claims. Decide each from the code as it is now: `<id>: confirmed`, `<id>: gone` (the defect was there and the code no longer has it) or `<id>: no defect` (it is not what the code does), each with the file:line that shows it." Say nothing else about them: not that a claim was fixed, refused or disputed, nor by whom. `confirmed` keeps id and severity; `gone` and `no defect` go under "Fixed since an earlier review"; a claim without an answer stays open. A claim of Phase 4.6 is decided by its script.

## PHASE 2: Security Review

If `.claude/agents/security-reviewer.md` exists, launch the **security-reviewer** agent on the changed files (PHASE 1 step 6).

Provide the agent with:
1. The list of all changed files (PHASE 1 step 6)
2. The feature spec (for context on what was built)
3. The constitution's security-related rules (if any)
4. Relevant entries from MEMORY.md (known security pitfalls, past incidents)

Instruct the agent: "If any finding involves a constitution rule violation, mark it Critical regardless of other severity factors."

If the agent doesn't exist, skip this phase and note in the report: _Skipped — no security-reviewer agent configured._

## PHASE 3: Performance Review

If `.claude/agents/performance-analyst.md` exists, launch the **performance-analyst** agent on the changed files (PHASE 1 step 6).

Provide the agent with:
1. The list of all changed files (PHASE 1 step 6)
2. The feature spec (especially any performance-related acceptance criteria)
3. The plan's architecture decisions and its "Runtime" section (from `plan.md`, for context on expected data flow; a plan with no "Runtime" section (older plans): say so)
4. Relevant entries from MEMORY.md (known performance anti-patterns)
5. The scale questions: "For each entry point and write path the changed files add or change: N+1 queries; independent remote calls made one after another; a write path or entry point with no Runtime row. Check the code against each Runtime row: every layer that can run a write twice, what a second attempt returns after the first took effect (committed or sent, also past a deadline the caller saw fail), what delivers a failed delivery again, who learns of a failure without polling, and the worst case against the platform limit at the row's scale. Without a Runtime section, answer the same questions from the code for each such path; a missing row is then not a finding. Rate each finding High, Medium or Low."

If the agent doesn't exist, launch the **code-reviewer** agent instead, with the same five items and "Answer only the scale questions"; its `### Performance` findings fill the report's "Performance Review", which notes: _Covered by the code reviewer; no performance-analyst agent configured._ If neither agent exists, skip this phase and note in the report: _Skipped — no performance-analyst or code-reviewer agent configured._

## PHASE 4: Test Assessment

If `.claude/agents/qa-engineer.md` exists, launch the **qa-engineer** agent.

Provide the agent with:
1. The list of all changed files (PHASE 1 step 6)
2. The spec's acceptance criteria (for AC-to-test traceability)
3. The test files among the changed files
4. `.claude/commands/_test-rules.md` and the checklist `.claude/checklists/test-lens.md`, when it exists and its `**Gate**:` line does not say `off`: the agent reports every failed item by its id (otherwise note in the report: _Skipped — test-lens checklist off or missing._)
5. How each criterion is proven: the levels in the Serves column of the plan's Build Order (`AC-7 (manual)`); a change spec: the test decision in its criteria or its Decisions; and every `Not tested:` line of the plan and the Completion Notes
6. "Judge by reading. In doubt whether a test can fail, run that one test file with `[the project's test command for one file, written out]`; never the full suite, never a coverage run."

The agent assesses: test coverage gaps for changed code, untested AC items, missing edge case tests, and test strength (would each test fail if the feature were broken; scoped, exact assertions). Instruct it: "Rate each gap and weak test Critical, Warning, Suggestion or Info, on this scale: a test that cannot fail for a plausible break is a Warning, and Critical when it is a criterion's only proof; a behaviour that no test or guard protects and no `Not tested:` line covers is a Warning; a criterion that no test proves is Critical too, unless input 5 verifies it another way (a command, a manual check), or gives no level and no automated test could observe it: then Info."

If the agent doesn't exist, skip this phase and note in the report: _Skipped — no qa-engineer agent configured._

## PHASE 4.5: Adoption Check

A shared source helps only when it is consumed. This phase reads the project binding `.claude/quality-profile.json`: the canonical sources registry (`canonicalSources`), the search scopes (`searchScopes` minus `generatedDirs`, printed by `python3 scripts/forge/quality_profile.py scopes`; the source directories when unset) and the export patterns (`newExports`). When the registry is unset, skip the registry part (item 1 but its Reuse Map, the forbidden forms of item 2 and the registry sentences of item 4) and note in the report: _Skipped — registry checks: no canonical sources registry set._

Launch the **code-reviewer** agent (or, when it does not exist, do it yourself and note in the report: _Covered by the main session; no code-reviewer agent configured._) with:
1. The registry's concepts, one line each: `python3 scripts/forge/check-canonical-sources.py --concepts`; the registry rows this spec added or changed (diff of the registry document against `<base>`); and the plan's Reuse Map, when it has one.
2. The spec's new exports: `python3 scripts/forge/new-exports.py --base <base>`, and the registry's forbidden forms in the files the spec changes: `python3 scripts/forge/check-canonical-sources.py --forbidden --base <base>` (an `added` line is a bypass in this spec, and so is a `kept` line inside code the spec changed or wraps; another `kept` line is older code; any line may be shown not to be that concept).
3. TR-31 and the project's own items (origin neither `seed` nor `field`) of `.claude/checklists/task-review.md`, pasted whole, unless its `**Gate**:` line says `off`: "Check the spec's diff against each item too; report each failed one by its id, with the severity it names, else by the effect of the defect. TR-31: the recorded decisions are in the spec, `plan.md` and `history.md`."
4. Instruction: "Read the spec's diff (`git diff <base>` over the search scopes). For every registry concept that the diff's added or changed lines compute, decide, enumerate, bound or format, in exported and file-local code alike, read its row (`python3 scripts/forge/check-canonical-sources.py --rows '<concept>'`) and confirm that code goes through the row's single definition; another derivation, a redeclared constant or literal, or a copy of its rule is a bypass. A line the diff adds or changes is this spec's code, also when it extends, generalizes or keeps using older code: a changed line that calls a local copy of a registered helper, or reads a local copy of a registered constant, is a bypass in this spec, not in older code. List the concepts you matched to the diff. For every registry row the spec added or changed, also search the scopes by name, signature and meaning for other derivations of the same concept, outside its single definition. For every `reuse` or `extend` row of the Reuse Map, confirm the code consumes the named source. Where the per-task code reviews already searched a new export (their new-exports check), reuse that result; search the rest. Report each hit with file:line and whether the hit is in this spec's changed files or in older code."

Findings:
- A bypass in this spec's code (a derivation outside the single definition, a Reuse Map `reuse` row the code does not follow, a new export that duplicates an older source): **Critical**, fixed before `/frg:verify`.
- A bypass in older code: one follow-up per concept (seam first, for a later spec), never one per site.
- A bypass with a literal shape (a literal, a name, one call) of a row with no Forbidden form, or a forbidden-form line that is not the concept: the fix also writes or narrows the row's `re:` pattern, and `--forbidden` lists that bypass before the fix and no false line after it.
- Record the counts in the report: concepts matched to the diff, rows checked, bypasses in this spec, bypasses in older code.

## PHASE 4.6: Structural Check

The gates above measure correctness, and a copied block looks clean in a per-task diff. This phase reads the same ratchets as `/frg:audit`, so the spec cannot add what the next audit would flag. It is mechanical: run it yourself (no agent) while the agents run, with the `<base>` of PHASE 1 step 6. It reads the project binding: `ratchets` (counts and the clone ratchets' `groupsCommand`) and `hubFiles`.

1. **Ratchets**: `scripts/forge/gate.sh ratchet -- python3 scripts/forge/ratchet.py check`. A `GREW` line is **Critical** (the spec added duplication, a suppression or a layer breach), except growth that is only copies (step 2), only repetition in test files (a Warning, listed by name) or suppressions the user keeps, with the answer where step 2 finds it: "kept by the user's answer", for `/frg:finalize` to raise the baseline. For other suppressions, name each one the spec added; the fix is `_implement-pipeline.md` → "Implementer Rules" 5. A `LOWER` line is recorded for `/frg:finalize`'s baseline update.
2. **Copies**: `python3 scripts/forge/ratchet.py copies --files <changed files> --min-copies 2 --added-since <base>`. Each listed group is a block of logic with two or more copies to which this spec added or changed lines. It is **Critical** unless the plan's "Copies and Hubs" decided it (`not a copy: <reason>` that the code bears out, or the user's answer) or a task's Completion Notes or `specs/[feature]/reviews/accepted.md` hold the user's answer that keeps it; copies that all lie in test files are a **Warning**; a seam task that landed leaves no such group. This also covers logic that is not a new export (a copied body inside an existing function).
3. **Hubs**: `python3 scripts/forge/hub-files.py check --base <base>`. Each `hub` or `new-hub` file the spec edited is checked against the plan's "Copies and Hubs" decision: an edit the plan did not decide is a **Warning** that `/frg:verify` checks again (not a blocker here); a `new-hub` that no decision covers is a seam-first follow-up.
4. **Placement and layers**: the layer and file-placement checks of the lint (the binding's `layers`) ran in the task gates; a suppression they added shows in step 1.
5. **Comments**: `python3 scripts/forge/comment_lint.py --base <base>`. A `C` line is **Critical** (TR-27 in `.claude/checklists/task-review.md`), except a line recorded as `false positive: <reason>` in a task's Completion Notes or in `specs/[feature]/reviews/accepted.md` (written by `/frg:fix`): list it with that reason. `A` lines are not reported. `not checked`: read the added comments by hand and say so.

When a key is unset, run the step by hand (the clone detector on the changed files, `git log` on the hub candidates) and note in the report: _Covered by hand — <step>: <key> unset._ Record the counts in the report: ratchets grown, copies, hub edits decided / undecided, comment-lint `C` lines.

## PHASE 4.7: Comment and Document Truth

A comment that names other code (its readers, callers, targets, the rule it follows) is true when its task writes it and goes false when a later task changes that code; the per-task review saw only its own task. Run `python3 scripts/forge/comment-claims.py --base <base>` (the `<base>` of PHASE 1 step 6). It lists, in the files the spec changed, each comment, SQL `COMMENT ON` text and Markdown paragraph that names a definition the spec created or changed in another file. When it lists none, record 0 and skip the launch.

Launch the **code-reviewer** agent separately from PHASE 4.5 (or, when it does not exist, do it yourself and note in the report: _Covered by the main session; no code-reviewer agent configured._), with only the list (over about 20 KB: the command that prints it, which the agent runs and reads in parts), "Report only: change no file." and this instruction: "The code in this checkout is the final code. For each listed block, read the definitions it names in their final form (the current definition, not an old migration) and decide whether every sentence about them is true now: reader, caller or target lists, counts, rules, conditions, orders, what a figure includes. Do not judge style, length or ids. Report each false sentence as `<path>:<line>: FALSE: <the claim, quoted briefly> | TRUE: <what the code does, with the file that shows it>`, then `checked <n> blocks, <k> false sentences`."

Each false sentence is a **Warning**, fixed before `/frg:verify` (the fix is the true statement). Record the counts: blocks listed, false sentences.

## PHASE 5: Write Review Report

Read `.claude/commands/_review-report.md` and `.claude/commands/_writing.md` → "Reports", then save the report to `specs/[feature]/review.md` in that form (a rerun overwrites it, but first moves each claim answered `gone` or `no defect`, and the lines of the old report's last section, into the new one's last section: the escape analysis reads them).

Commit the review report:
```
git add specs/[feature]/review.md && git diff --cached --quiet || git commit -m "[WIP] Review report: [feature-name]"
```

**Autonomous mode**: a conductor runner lists every finding of **Fix now** under `blockers:`, with its id, severity and location (status `done`), and each of **Ask** as `_serious-defect.md` says; it fixes nothing.

## PHASE 6: Present Summary

Display a concise summary of findings, in words (`.claude/rules/forge.md` → "Talking to the User"):

```
## Review Complete

**Security**: [N] Critical, [N] High, [N] Medium, [N] Info
**Performance**: [summary, "covered by the code reviewer", or "skipped"]
**Test Coverage**: [verdict, with its Critical and Warning counts, or "skipped"]
**Adoption**: [bypasses in this spec / in older code, or "skipped (no registry)"]
**Structure**: [ratchets grown / copies added / hub edits undecided]
**Comments and documents**: [false sentences] of [blocks listed]
**In older code** (blocks nothing): [each defect in one line with its severity, security and data first, or "none"]

Full report: specs/[feature]/review.md

Next: [when **Fix now** names any: "`/frg:fix specs/[feature]/review.md` fixes the [N] findings to fix now, up to six in a run (its report prints the command for the rest); then `/frg:review` looks at the fixes; then"] run `/frg:verify` to validate acceptance criteria and render verdict.
```
