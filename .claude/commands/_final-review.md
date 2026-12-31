---
disable-model-invocation: true
user-invocable: false
---
# The Final Review: One Text for Every Path

Read by `/frg:review` and by the light path (`/frg:light`) once the work is built, its checks have passed and it is committed (a new file that git does not track is in no diff, and uncommitted changes make the next pass a full one). `/frg:review-pr` takes Phase 4.7 and the questions of Phase 3 from here. It judges the whole change and fixes nothing.

## Values From the Caller

`<dir>` is the feature's directory in `specs/`.

| Value | `/frg:review` | Light path: `specs/<dir>/light-plan.md` |
|---|---|---|
| `<base>` | its PHASE 1 step 6 | the `**Base**:` line, the commit the work started from (after a rebase: the new one) |
| `<changed>` | the same step | the same command with this `<base>` |
| `<ASKED>` | `spec.md`; `ticket.md`, when it is there | `## Ticket`, `## Task` and `## Answers`, and `ticket.md`, when it is there, which win over the rest of the plan; `## Out of scope` |
| `<CRITERIA>` | the spec's acceptance criteria | `## Acceptance criteria`: `- AC-<n> …` |
| `<PLAN>` | `plan.md`: its decisions, "Runtime", Reuse Map, "Copies and Hubs" | `## Choices` and `## Assumptions`: each design choice with its reason; `copy kept (<count>): <reason>` with the user's answer, or `not a copy: <reason>`; an edit of a hub file with its reason |
| `<PROOF>` | the levels in the Serves column of the plan's Build Order (`AC-7 (manual)`) | `## Tests`: per criterion its test, or how it is checked by hand and why |
| `<NOT TESTED>` | the `Not tested:` lines of the plan and the Completion Notes | the same lines under `## Tests`, `Not tested: none` included |
| `<DOCS>` | the `Docs:` lines of the plan and the tasks | the `Docs:` and `Suppression:` lines under `## Choices` |
| `<KEPT>` | the Completion Notes and `reviews/accepted.md` | `## Answers` and `reviews/accepted.md` |
| `<TASK REVIEWS>` | yes | no: Phase 4.8 runs |

A check that compares with something the caller does not have reports what it finds without that comparison. On the light path that is: the Runtime rows (Phase 3 answers its questions from the code), the Reuse Map and what the per-task reviews searched (4.5 searches every new export itself). These are no skipped phases and need no note.

**A second review**: when `specs/<dir>/review.md` exists, read `.claude/commands/_second-pass.md` now: it says which of the phases below run, and on what.

## How the Phases Run

First run `python3 scripts/forge/code-state.py mark --base <base>`: it prints the code this review sees, the report's **Reviewed** line. Then launch the agents of all phases at once, and run Phase 4.6 yourself while they run. Each agent is launched by its type and each prompt carries only facts (`.claude/rules/forge.md` → "Prompts for Agents"), the line "Report only: change no file. Run no test suite, type check, lint or build: the steps before this review ran them. Of `scripts/forge` run only what this prompt gives you as a command, and what prints a rule or a document: the other checks have their own place in this review." (the **qa-engineer** gets Phase 4's input 6 in place of the second sentence), and its **open claims**. A phase that is skipped or covered another way notes it in the report as the phase says; the report puts that line first in its section. Where a phase says "do it yourself" for a missing agent, the light path launches `general-purpose` with the same prompt: its session wrote the code.

**Open claims** (only when `specs/<dir>/review.md` existed before this run): what the earlier report found is confirmed or refuted by the agent of its area, never by you: security (Phase 2), performance (3), tests (4), adoption (4.5), the code review (4.8, when it runs), comments and any other claim (the **code-reviewer** of 4.7, launched for them even when its list is empty). Which ones: a full review: every Critical, High, Medium and Warning; a second pass: `_second-pass.md` names them. End that agent's prompt with them, each as `<id> <severity> <file:line>: <the finding>` in the earlier report's words, under: "Open claims. Decide each from the code as it is now: `<id>: confirmed`, `<id>: gone` (the defect was there and the code no longer has it) or `<id>: no defect` (it is not what the code does), each with the file:line that shows it." Say nothing else about them: not that a claim was fixed, refused or disputed, nor by whom. `confirmed` keeps id and severity; `gone` and `no defect` go under "Fixed since an earlier review"; a claim without an answer stays open. A claim of Phase 4.6 is decided by its script.

## PHASE 2: Security Review

If `.claude/agents/security-reviewer.md` exists, launch the **security-reviewer** agent on `<changed>`.

Provide the agent with:
1. `<changed>`
2. `<ASKED>` (for context on what was built)
3. The constitution's security-related rules (if any)
4. Relevant entries from MEMORY.md (known security pitfalls, past incidents)

Instruct the agent: "If any finding involves a constitution rule violation, mark it Critical regardless of other severity factors."

If the agent doesn't exist, skip this phase and note in the report: _Skipped — no security-reviewer agent configured._

## PHASE 3: Performance Review

If `.claude/agents/performance-analyst.md` exists, launch the **performance-analyst** agent on `<changed>`.

Provide the agent with:
1. `<changed>`
2. `<ASKED>` and `<CRITERIA>`, the performance-related ones above all
3. The architecture decisions of `<PLAN>` and its "Runtime" section, for the expected data flow; without one: say so
4. Relevant entries from MEMORY.md (known performance anti-patterns)
5. The scale questions: "For each entry point and write path the changed files add or change: N+1 queries; independent remote calls made one after another; a write path or entry point with no Runtime row. Check the code against each Runtime row: every layer that can run a write twice, what a second attempt returns after the first took effect (committed or sent, also past a deadline the caller saw fail), what delivers a failed delivery again, who learns of a failure without polling, and the worst case against the platform limit at the row's scale. Without a Runtime section, answer the same questions from the code for each such path; a missing row is then not a finding. Rate each finding High, Medium or Low."

If the agent doesn't exist, launch the **code-reviewer** agent instead, with the same five items and "Answer only the scale questions"; its `### Performance` findings fill the report's "Performance Review", which notes: _Covered by the code reviewer; no performance-analyst agent configured._ If neither agent exists, skip this phase and note in the report: _Skipped — no performance-analyst or code-reviewer agent configured._

## PHASE 4: Test Assessment

If `.claude/agents/qa-engineer.md` exists, launch the **qa-engineer** agent.

Provide the agent with:
1. `<changed>`
2. `<CRITERIA>` (for AC-to-test traceability)
3. The test files among them
4. `.claude/commands/_test-rules.md` and the checklist `.claude/checklists/test-lens.md`, when it exists and its `**Gate**:` line does not say `off`: the agent reports every failed item by its id (otherwise note in the report: _Skipped — test-lens checklist off or missing._)
5. `<PROOF>` and `<NOT TESTED>`
6. "Judge by reading. In doubt whether a test can fail, run that one test file with `[the project's test command for one file, written out]`; never the full suite, never a coverage run."

The agent assesses: test coverage gaps for changed code, untested AC items, missing edge case tests, and test strength (would each test fail if the feature were broken; scoped, exact assertions). Instruct it: "Rate each gap and weak test Critical, Warning, Suggestion or Info, on this scale: a test that cannot fail for a plausible break is a Warning, and Critical when it is a criterion's only proof; a behaviour with no test, guard or reason (input 4, "Enough") is a Warning; a criterion that no test proves is Critical too, unless input 5 verifies it another way (a command, a manual check), or gives no level and no automated test could observe it: then Info."

If the agent doesn't exist, skip this phase and note in the report: _Skipped — no qa-engineer agent configured._

## PHASE 4.5: Adoption Check

A shared source helps only when it is consumed. This phase reads the project binding `.claude/quality-profile.json`: the canonical sources registry (`canonicalSources`), the search scopes (`searchScopes` minus `generatedDirs`, printed by `python3 scripts/forge/quality_profile.py scopes`; the source directories when unset) and the export patterns (`newExports`). When the registry is unset, skip the registry part (item 1 but its Reuse Map, the forbidden forms of item 2 and the registry sentences of item 4) and note in the report: _Skipped — registry checks: no canonical sources registry set._

Launch the **code-reviewer** agent (or, when it does not exist, do it yourself and note in the report: _Covered by the main session; no code-reviewer agent configured._) with:
1. The registry's concepts, one line each: `python3 scripts/forge/check-canonical-sources.py --concepts`; the registry rows the change added or edited (diff of the registry document against `<base>`); and the Reuse Map of `<PLAN>`, when it has one.
2. The spec's new exports: `python3 scripts/forge/new-exports.py --base <base>`, and the registry's forbidden forms in the files the spec changes: `python3 scripts/forge/check-canonical-sources.py --forbidden --base <base>` (an `added` line is a bypass in this spec, and so is a `kept` line inside code the spec changed or wraps; another `kept` line is older code; any line may be shown not to be that concept).
3. "A Better Alternative" of `.claude/commands/_review-report.md` and, unless its `**Gate**:` line says `off`, the project's own items (origin neither `seed` nor `field`) of `.claude/checklists/task-review.md`, both pasted whole: "Check the spec's diff against these too; report each failed item by its id, with the severity it names, else by the effect of the defect."
4. Instruction: "Read the spec's diff (`git diff <base>` over the search scopes). For every registry concept that the diff's added or changed lines compute, decide, enumerate, bound or format, in exported and file-local code alike, read its row (`python3 scripts/forge/check-canonical-sources.py --rows '<concept>'`) and confirm that code goes through the row's single definition; another derivation, a redeclared constant or literal, or a copy of its rule is a bypass. A line the diff adds or changes is this spec's code, also when it extends, generalizes or keeps using older code: a changed line that calls a local copy of a registered helper, or reads a local copy of a registered constant, is a bypass in this spec, not in older code. List the concepts you matched to the diff. For every registry row the spec added or changed, also search the scopes by name, signature and meaning for other derivations of the same concept, outside its single definition. For every `reuse` or `extend` row of the Reuse Map, confirm the code consumes the named source. Where the per-task code reviews already searched a new export (their new-exports check), reuse that result; search the rest. Report each hit with file:line and whether the hit is in this spec's changed files or in older code."

Findings:
- A bypass in this spec's code (a derivation outside the single definition, a Reuse Map `reuse` row the code does not follow, a new export that duplicates an older source): **Critical**.
- A bypass in older code: one follow-up per concept (seam first, for a later spec), never one per site.
- A bypass with a literal shape (a literal, a name, one call) of a row with no Forbidden form, or a forbidden-form line that is not the concept: the fix also writes or narrows the row's `re:` pattern, and `--forbidden` lists that bypass before the fix and no false line after it.
- Record the counts in the report: concepts matched to the diff, rows checked, bypasses in this spec, bypasses in older code.

## PHASE 4.6: Structural Check

The gates above measure correctness, and a copied block looks clean in a per-task diff. This phase reads the same ratchets as `/frg:audit`, so the spec cannot add what the next audit would flag. It is mechanical: run it yourself (no agent) while the agents run, with `<base>`. It reads the project binding: `ratchets` (counts and the clone ratchets' `groupsCommand`) and `hubFiles`.

1. **Ratchets**: `scripts/forge/gate.sh ratchet -- python3 scripts/forge/ratchet.py check --added-since <base>`. A `GREW` line is **Critical** (the spec added duplication, a suppression or a layer breach), except growth that is only copies (step 2), only repetition in test files (a Warning, listed by name with whether one shared helper takes it out; step 2 has the exception) or suppressions the user keeps, with the answer where step 2 finds it: "kept by the user's answer", for `/frg:finalize` to raise the baseline. For other suppressions, name each one the spec added; the fix is `_implement-pipeline.md` → "Implementer Rules" 5. An `ABOVE BASELINE` line is a **Warning** to settle at once: look for what it counts on the lines the spec added, and at what it removed or made longer. The spec did not cause it: drop it with the reason. It did: the exceptions of `GREW` hold here too, and without one it goes on **Fix now**. A `LOWER` line is recorded for `/frg:finalize`'s baseline update. A `NOT MEASURED` line, here and in step 2, is no finding: the report names it as a check that did not run, with its reason, and the summary under "Checks not run".
2. **Copies**: `python3 scripts/forge/ratchet.py copies --files <changed files> --min-copies 2 --added-since <base>`. Each listed group is a block of logic with two or more copies to which this spec added or changed lines. It is **Critical** unless `<PLAN>` decided it (`not a copy: <reason>` that the code bears out, or the user's answer) or `<KEPT>` holds the user's answer that keeps it; copies that all lie in test files are a **Warning**, unless a project rule that names test code is stricter (the general extraction rule does not count); a seam task that landed leaves no such group. This also covers logic that is not a new export (a copied body inside an existing function).
3. **Hubs**: `python3 scripts/forge/hub-files.py check --base <base>`. Each `hub` or `new-hub` file the spec edited is checked against the decision in `<PLAN>`: an edit it did not decide is a **Warning** that `/frg:verify` checks again (not a blocker here); a `new-hub` that no decision covers is a seam-first follow-up.
4. **Placement and layers**: the layer and file-placement checks of the lint (the binding's `layers`) ran in the task gates; a suppression they added shows in step 1.
5. **Comments**: `python3 scripts/forge/comment_lint.py --base <base>`. A `C` line is **Critical** (the script decides), except a line recorded as `false positive: <reason>` in `<KEPT>`: list it with that reason. `A` lines are not reported. `not checked`: read the added comments by hand and say so.

When a key is unset, run the step by hand (the clone detector on the changed files, `git log` on the hub candidates) and note in the report: _Covered by hand — <step>: <key> unset._ Record the counts in the report: ratchets grown, copies, hub edits decided / undecided, comment-lint `C` lines.

## PHASE 4.7: Comment and Document Truth

A comment that names other code (its readers, callers, targets, the rule it follows) is true when its task writes it and goes false when a later task changes that code; the per-task review saw only its own task. Run `python3 scripts/forge/comment-claims.py --base <base>`. It lists, in the files the spec changed, each comment, SQL `COMMENT ON` text and Markdown paragraph that names a definition the spec created or changed in another file. When it lists none, record 0 and skip the launch.

Launch the **code-reviewer** agent separately from PHASE 4.5 (or, when it does not exist, do it yourself and note in the report: _Covered by the main session; no code-reviewer agent configured._), with only the list (over about 20 KB: the command that prints it, which the agent runs and reads in parts), "Report only: change no file." and this instruction: "The code in this checkout is the final code. For each listed block, read the definitions it names in their final form (the current definition, not an old migration) and decide whether every sentence about them is true now: reader, caller or target lists, counts, rules, conditions, orders, what a figure includes. Do not judge style, length or ids. Report each false sentence as `<path>:<line>: FALSE: <the claim, quoted briefly> | TRUE: <what the code does, with the file that shows it>`, then `checked <n> blocks, <k> false sentences`."

Each false sentence is a **Warning** (the fix is the true statement). Record the counts: blocks listed, false sentences.

## PHASE 4.8: Code Review of the Whole Change

Only when `<TASK REVIEWS>` is no: nobody has read this code yet. Launch the **code-reviewer** agent as `.claude/commands/_code-review.md` → "The Review" says, with its inputs 1–4, 5 (of `task-review.md` the `seed` and `field` items; Phase 4 has the tests, 4.5 the project's own items) and 7 (the generated type files that `.claude/quality-profile.json` or `CLAUDE.md` names); `<checkpoint>` is `<base>`, `<RECORD>` is no, and the lines of input 1 are `<NOT TESTED>` and `<DOCS>`. Add: "Checked elsewhere in this review, so skip only what a checklist item asks about these: the new exports that `new-exports.py` lists, the copy groups that `ratchet.py copies` lists, the lines of `comment_lint.py`. All else is yours, also new code that is not exported and does what existing code does in other words. Also report: a criterion or an answer with no code that does it; behaviour that nobody asked for; a caller that now behaves differently without a word in the plan; and for each write and each wait, what the user sees and what is lost or doubled when its answer is lost, it runs twice, it is interrupted or it never ends, also when the plan asks for that or is silent." Take only its findings, with their severities: the rest of that file (verdict, repair) is not for here. `ratchets` without `groupsCommand`: leave the copy groups out of that sentence.

## The Report

Read `.claude/commands/_review-report.md` and `.claude/commands/_writing.md` → "Reports", then save the report to `specs/<dir>/review.md` in that form (a rerun overwrites it, but first moves each claim answered `gone` or `no defect`, and the lines of the old report's last section, into the new one's last section: the escape analysis reads them).
