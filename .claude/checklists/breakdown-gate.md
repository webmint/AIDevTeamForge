# Checklist: breakdown-gate

**Gate**: on — set to `off` to skip this gate (the file is project-owned; deleting it does not work, `update.sh` restores missing checklists).
**Runs**: in `/frg:breakdown`, after the task files are written and before its HARD GATE · **Reviewer**: `general-purpose` on `sonnet` (`_independent-gate.md` → "Model"); a fresh context.
**Inputs**: `specs/<KEY|NNN>-*/gates/breakdown-check.txt`; `specs/<KEY|NNN>-*/tasks/README.md` and every task file; `plan.md`; `contracts.md`, `data-model.md` and `history.md` if present; `spec.md`; `CLAUDE.md`; `constitution.md` if present; `.claude/commands/_agent-assignment.md`; the neighbour files a task points at.

**How to use**:
- `scripts/forge/check-breakdown.py` has checked the mechanical part of four items (criteria: every AC in a task's Spec criteria; dependencies: existing, earlier, acyclic; waves; agents: the agent's file), and its FAIL lines are fixed. Decide its `cannot tell` lines, and judge the rest of these items: whether the Done When proves the AC, whether a dependency is missing, whether the agent fits.
- Check every item against the artifact and its sources; report each failed item by id with evidence quoted from both sides.
- Severity is Critical, Warning or Note. Critical when an AC has no task, a dependency or wave order would break a build, or a task contradicts a contract. A task that omits or contradicts an AC's literal wording or a contract behaviour, or a test outside the task of its code (the end-to-end test task excepted), is at least a Warning and is fixed, never deferred (`_independent-gate.md` → "Loop").
- Defects outside the list are reported too, as `new`.

**Origin**: `seed` = shipped with Forge; `field` = generalized from defects that escaped earlier gates in field use; `escape <KEY|NNN>/E<n>` = added by this project's /frg:finalize learning step; `audit <date>/<theme>` = added by /frg:audit. New items take the next free id below 900 (from 900 on: Forge items whose number this project had given to its own); ids are never reused. An escape that an existing item already covers adds its origin to that item instead of a new item.

## Items

- **BG-01** Every AC maps to at least one task whose Done when proves it; no AC is missing from every task's Spec criteria, and no lettered part of an AC from every task that names it. — seed
- **BG-02** Every AC with observable behaviour is covered by a test whose title starts with its AC id and spec tag, in the task that changes its code (an AC the plan's Serves proves by hand or by a command: by the command in a Done When, or "the user checks at `/frg:verify`" in the Description); a feature with UI has an end-to-end test task (`qa-engineer`) unless the project has no end-to-end runner. — seed
- **BG-03** Dependencies are acyclic and complete: a task depends on every task that produces what its Expects needs, and every Expects holds after all the tasks that run before it: produced by one of them, or true in the codebase now and still true after them. The tasks that run before it are all those with a lower number, its wave's too (a wave runs its tasks one after another). An earlier task whose Files table lists the file of an Expects about today's code is a reason to read that task's Change Details, not a finding: only a change that makes the Expects false is Critical (`/frg:implement` stops there). The order follows the plan's Build Order. — seed
- **BG-04** Waves group up to 4 consecutive tasks in dependency order; a new wave starts at a dependency fan-in, after a large task, after 4 tasks or before a review checkpoint. Tasks in one wave do not edit the same file unless one depends on the other. — seed
- **BG-05** Names, signatures, error codes and file paths in the task files match `plan.md` and `contracts.md` exactly. — seed
- **BG-06** Agent assignment follows `.claude/commands/_agent-assignment.md` (its missing-agent and mechanical-task rules included) and the file-layer table of `CLAUDE.md`, when it has one; every task's agent has a file in `.claude/agents/`; each test sits in the task that changes the code it tests, the end-to-end test task excepted. — seed
- **BG-07** Every plan item (decision, file, contract) lands in a task, and nothing in the tasks lies outside the plan (the tests of a step's code and the registry rows the plan wrote excepted). A task whose boundary test needs a dev dependency that the package holding the test does not declare (being in the monorepo root's manifest does not count) lists that package's manifest and the lockfile in its Files. — seed
- **BG-08** When one task composes parts that other tasks build, its Done when covers the composed result with its optional inputs, not only each part alone. — seed
- **BG-09** Every control, anchor and action that the spec names has an owning task, found by searching the task files for each name, not only by reading the AC table. — field
- **BG-10** Every reuse decision in the plan (reuse, extend or new) lands in the task that writes the consumer or creates the new definition. A task that creates an exported symbol that neither the Reuse Map nor its step's Produces lists (a test helper's excepted) is Critical. — seed
- **BG-11** A task's Done When meets the restatement rule pasted into this prompt; a failure there is reported under this id. — field
- **BG-12** A task that points the implementer at a neighbour's block meets the copy rule pasted into this prompt; a failure there is reported under this id. — field
- **BG-13** Every reuse, extend or new decision of a task's `Reuse` field meets `_plan-checks.md` → "Reuse wording" (pasted into this prompt); a failure there is reported under this id, once with the item on the copy rule for the same block. — field
- **BG-14** A task that deletes stored data carries `user approved: Q-N — <the answer>` in its Change Details, and `history.md` holds that answer to that deletion; a task without it is Critical. — seed
