---
disable-model-invocation: true
user-invocable: false
---
# The Code Review of a Task or a Fix

Read by `_implement-pipeline.md` → "Code Review"; its values (`<checkpoint>`, `<ASKED>`, `<SCOPE>`, `<AGENT>`, `<OPEN>`, `<RECORD>`, `<RERUN>`) hold here.

## The Review

Launch the **code-reviewer** agent on all changed files (only facts: `.claude/rules/forge.md` → "Prompts for Agents"), with "Report only; edit no file. Run no tests, type check, lint or build: they passed on this code: [the result lines of "Verify"]." (`<RECORD>` yes: its first sentence is "Report only; edit no file but item 10's record.") and:
1. The list of changed files (`git diff --name-only <checkpoint> HEAD`: the run's commits), and the agents' `Suppression:`, `Not tested:` and `Docs:` lines, or "none". Instruction: "A decision of the diff that rests on how a library or service behaves at run time, with no `Docs:` line or one marked `unverified` is a Warning that names what goes wrong when it behaves otherwise; so is one that its line contradicts. The task's own `Docs:` lines count."
2. `<ASKED>`.
3. The path `constitution.md`, with: "Check the diff against every applicable rule: those under `## Project rules` in your context, and the sections it names as left out or not copied that the diff touches. With no such block, read the file whole."
4. Relevant entries from `.claude/memory/MEMORY.md`.
5. The checklists `.claude/checklists/task-review.md` and `.claude/checklists/test-lens.md`, each when it exists and its `**Gate**:` line does not say `off`, and, when `test-lens.md` is on, `.claude/commands/_test-rules.md`. Instruction: "Report every failed item by its id and every failed rule by its name. For `/frg:fix`, checklist items about a task file, its contracts or its Completion Notes do not apply. For `/frg:implement`, the task's Status, Done When ticks, Completion Notes and final commit come after this review: do not report them missing."
6. **New exports**: the output of `python3 scripts/forge/new-exports.py --base <checkpoint>`, which reads `.claude/quality-profile.json` → `newExports` (when unset, list the new exported symbols of the diff by hand), together with the implementer's `Reuse check:` lines and the `## Reuse` section of the implementer's prompt (search scopes, registry lookup). Instruction: "Do not trust the Reuse check lines. For each new export, search the scopes yourself by name, signature and meaning. A semantic duplicate of existing code, or another derivation of a registered concept, is Critical. A new shared export without a registry row, or without a Reuse check line saying why it is new, is a Warning. Repetition whose copies all lie in test files (tests, their setup, fakes and fixtures) is at most a Warning, an exported test helper included."
7. **Types**: the generated type files from the implementer's `## Reuse` section, and the "Existing types" section, pasted whole as in Implementer Rule 9, never a pointer. Instruction: "Check every type the diff adds against that section, inline included (a field, a parameter, a union), not only new exports."
8. **Copies** (only when `ratchets` sets `groupsCommand`; else skip this item and rely on item 6's search): the output of `python3 scripts/forge/ratchet.py copies --files <changed files> --min-copies 2 --added-since <checkpoint>`; for `/frg:fix`, with the copies listed in a diagnosis, change spec or change Gate that the user approved (none from a `self-confirmed (autonomous)` diagnosis or from the implementer's report). Instruction: "Each listed group is logic with two or more copies that this change added to or changed. It is Critical unless the task file or the plan's 'Copies and Hubs' decides it (a seam task, `not a copy: <reason>` that the code bears out, or the user's answer), or the copies listed with this input. Repetition whose copies all lie in test files (tests, their setup, fakes and fixtures) is at most a Warning."
9. **Comments**: the output of `python3 scripts/forge/comment_lint.py --base <checkpoint>`; each `C` line is a Critical, decided by the script, unless the reviewer marks it `false positive: <reason>`; record each in `<OPEN>`. `not checked`: the reviewer reads the added comments itself.
10. **Record** (only when `<RECORD>` is yes): "End the review with `python3 scripts/forge/task-review.py record --verdict <verdict>`, the verdict by the rule: [the paragraph "The verdict" below, pasted whole]." It writes `reviews/task-<NNN>.md` with a hash of the reviewed code.

**The verdict** comes from the findings: one that blocks → **BLOCK**; else any Critical or Warning → **WARNINGS**; else **APPROVE**. Suggestion and Info never change it. In the first review every Critical blocks. In the re-review only these block: a Critical (a security finding: also a High) about behaviour or security; a constitution violation; a copy in product code; a hand-written type; a criterion's only test that cannot fail. In neither does a Critical that a script decides (a `C` line of the comment lint, a suppression count that `GREW`), nor a defect in lines this run did not touch, unless the run makes it reachable or worse.

Check the agent's verdict against that paragraph. **APPROVE** → the next phase. A **script's Critical** is always repaired, also in the re-review and with **Continue**: in the run that repairs the Warnings, confirmed by running the script again, without a review.
**WARNINGS**, **BLOCK** → show the findings and the options below; the user chooses. Autonomous mode: "Address now".

```
⚠️ Code review found issues:
Critical (blocks completion): [file:line] — [description]
Warning (should fix): [file:line] — [description]
Options: 1. Address now (fix, then re-review) · 2. Continue (WARNINGS only: the Warnings go to <OPEN>) · 3. Stop (keep WIP state)
```

**Autonomous mode** (`_autonomous-mode.md`, point `task-review`): "Address now" for every Critical and every Warning, also one you think is wrong. The only exception: a Warning that contradicts a decision recorded with its source (the user's answer, the spec, `history.md`, or the copies list of a diagnosis the user approved) goes to `<OPEN>`, quoting the decision and its source; when that is only the spec and the defect is serious (`_serious-defect.md`), with the word `ask` and the consequence. Nothing else is deferred ("Instruction and config files" below excepted). One repair run covers all the Warnings and starts after any Critical repair has passed its re-review. When the "Verify" checks fail after the Warning repair run, return to the commit that run started from (`git revert` its commits, restore its uncommitted changes, delete the files it created; wrapper mode: in the Source Root repository too) and record those Warnings in `<OPEN>`; this is not a STOP, and the 3-attempt loop does not apply.

**Repetition in test files** never starts a repair on its own: when nothing else is to be repaired, it goes to `<OPEN>` and the run goes on; otherwise the same repair run takes it along.

Whatever the size of a fix, the repair agent makes it. You change no source file yourself, also not a comment: the project's rules for code are not in your context.

Wait for the user's response:
- **Address now**: launch a repair agent (`<AGENT>`) with the findings verbatim, `<ASKED>`, `<SCOPE>`, the implementer prompt's `## Reuse` section, the `Docs:` lines of input 1 and the "Implementer Rules" 2–11, and: "Fix these findings and nothing else. A finding that names a copy is fixed by extracting the shared definition, also in its direct consumers outside the listed files (they join `<SCOPE>`). Do not commit."; each repair runs "WIP Commit" (`review repair`). Review effort follows severity:
  - **Critical**: when the repair agent is done, write `Re-review pending: since <the commit the first review saw; wrapper mode: the Source Root's>` under the marker's `## Started`. Re-run the "Verify" checks, in `/frg:fix` then its test assessment (Phase 7), and then the **one re-review**: the code-reviewer once more, over the repair and every test file added or changed since that commit, with "This is the re-review" and "The verdict" in its prompt. There is no second one, whoever adds a test later. What it reports and does not block goes to `<OPEN>`. No BLOCK: take the line out. Without a marker (the batch gate's review of its repairs) that line is neither written nor taken out, and no `.claude/wip.md` is made for it.
  - **Still open**: a finding that blocks after the re-review, or a script's Critical that its repair did not remove, is a person's to decide: STOP, keep the marker with its line, and report "Code review issues persist after repair. Address manually and re-run `<RERUN>`." (autonomous mode: STOP 6). In the batch gate its step 4 applies instead.
  - **Warning** (no Critical left that blocks): the fix is confirmed by re-running the "Verify" checks (type check, lint, tests), without another review; then, when `<RECORD>` is yes, run `python3 scripts/forge/task-review.py repair`.
  - **Suggestion / Info**: record in the report; do not fix. A defect in code this run did not touch (older code, `_review-report.md` → "Whose Code", or another task's), whatever its severity, goes to `<OPEN>` and gets no repair.
  - **Repair effort**: the Agent tool's `effort` one level above the agent's own (`medium` → `high` → `xhigh`; never `max`).
  - **Instruction and config files**: a finding whose fix would reword `CLAUDE.md`, `.claude/rules/*.md`, `.claude/agents/*.md`, `.claude/commands/**/*.md` or `.claude/project-config.json` beyond an acceptance criterion is reported to the user (a runner: under `## For the register`, `_autonomous-mode.md` → "Open items"), not fixed. So is one whose fix would change `constitution.md`, whatever the criterion; a repair only restores the wording the user approved.
- **Continue**: only with no BLOCK. The Warnings go to `<OPEN>`.
- **Stop**: keep the WIP marker and commits; report the state.
