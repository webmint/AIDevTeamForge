# /frg:finalize — Feature Finalization

Writes the feature summary, generates feature documentation and squashes all WIP commits into a single clean commit. This is the last step before creating a PR.

## Usage
```
/frg:finalize [spec-file]
```

## Arguments
- `$ARGUMENTS` — Optional path to a spec file or its feature directory in `specs/`. If empty:
  - on a branch `spec/<directory>` (`git branch --show-current`) whose directory exists in `specs/`: that directory;
  - otherwise the one feature whose spec is `Complete` and that has no `summary.md`. With several, STOP: "Several features are ready to finalize: [directories]. Name one: `/frg:finalize specs/<directory>`." With none, STOP: "No verified feature without a summary to finalize: name it: `/frg:finalize specs/<directory>`."

## Source Repo (Wrapper Mode)

Skip when `SOURCE_ROOT` is `.`. Otherwise this is a wrapper project: Phase 1 checks both repositories, and Phase 3 squashes the source repository with `.claude/commands/_source-repo.md` → "Squash".

## PHASE 1: Gate Check

1. Read the spec file of the feature resolved under Arguments. Its overview (for Phase 1.4 and the squash messages) is `## 1. Overview`, or `## 1. Summary` in a `**Format**: 2` spec
   - **Guard**: If the spec's status is not "Complete", stop: "⛔ Spec is not marked Complete. Run `/frg:verify` first." Finalize does not verify the code again.
2. Read the feature's `plan.md` (for the tech-writer)
3. **What is there to squash**: `python3 scripts/forge/wip-commits.py status --feature specs/<directory>` prints for the workspace, and in wrapper mode for the source, a state, the squash base (`<feature base>`, `<source base>`) and the commits.
   - Exit 1: show its `problem:` or `busy:` lines and stop: they say what is wrong (staged changes, another branch, a base it cannot determine, commits that belong to other work) and what to do. When they ask for a base, ask the user and run it again with `--base <ref>` or `--source-base <ref>` (`HEAD`: the source is left unsquashed). When they ask whether commits belong to the feature, the same with the option they name. Phase 3 gets the same options. Autonomous mode: STOP 5 with the line.
   - The workspace says `squash` or `pushed`: go on. This is also where a run that stopped before its squash starts again: the phases below overwrite what it wrote.
   - The workspace says `interrupted`, or `none` or `done` while the source has commits to squash: an earlier run stopped inside Phase 3. Go on there; only what is missing is done.
   - The workspace says `done`, the source has nothing to squash: an earlier run stopped after its squash. Go on at Phase 3.5.
   - Nothing anywhere: "Nothing to finalize — no work commits of this feature on this branch." Then stop; this is not an error.
4. The changed files: `/frg:review` Phase 1 step 6 with those values (its `<base>`, from the binding's `integrationRef` and `DEFAULT_BRANCH`, and its exclusions; in the Source Root in wrapper mode); they include the `/frg:fix` runs after the tasks, which no task's Completion Notes list. Read all task files in `specs/<KEY|NNN>-feature/tasks/` for their Completion Notes (deviations)
   - **Task cross-check**: Verify all task files (excluding README.md) have `Status: Complete`. If any task is not Complete, stop: "⛔ Not all tasks are complete. Task [N] is [status]. Run `/frg:implement` to complete it first."
   - **Evidence check**: run `python3 scripts/forge/check-task-evidence.py`: a Complete task without filled Completion Notes, a review record or a task commit stops finalize with the script's lines. Exit 2 (nothing could be checked): show its line and stop until the ref or the file it names is fixed. When the binding sets `decisionRecords` (the project keeps one decision file per unit of work), also run `python3 scripts/forge/check-decision-records.py` and stop on its problems.
   - **Change spec** (`**Type**: change`, built by `/frg:fix`): no `plan.md` and no `tasks/`: skip step 2 and step 4's task files. In Phase 1.4 its key decisions come from the spec's Decisions, "Changes" has one line for the change, there is no "Deviations from plan", and the gates read `skipped (change spec)`.

## PHASE 1.4: Feature Summary

Writes `specs/[feature]/summary.md`, the PR-ready record of the feature (the audit gate counts finished features by it, `auditGate.mergedSpecMarker`). It runs before the squash, which needs the `[WIP]` history. An existing `summary.md` is overwritten.

1. **Change data**: `git diff --stat <feature base>..HEAD` and `git log --oneline <feature base>..HEAD`; in wrapper mode also `git -C "$SOURCE_ROOT" diff --stat <source base>` and `git -C "$SOURCE_ROOT" log --oneline <source base>..HEAD` (skip these when the source has nothing to squash). The changed files are Phase 1 step 4's.
2. **Write** (read `.claude/commands/_writing.md` → "Reports" first) in this format, each section only what its reader must learn; omit an empty one:
   ```markdown
   ## Feature Summary: [<KEY|NNN> — feature name]

   ### What was built
   [what the user gets, not implementation details]

   ### Changes
   - Task 1: [title] — [1-line what it did]

   ### Files changed
   - `src/components/` — N files modified
   [Total: X files changed, Y insertions, Z deletions]

   ### Key decisions
   - [Decision area]: [what was decided and why, from plan.md: those a pull request reader must know]

   ### Deviations from plan
   - Task [N]: [what deviated and why — only from Completion Notes]

   ### Acceptance criteria
   - [x] AC-1: [short description]

   ### Values still to be given
   - [each open question of the spec, or plan row, that is the user's to give: the value, the setting that reads it, what does not work without it]

   ### Known and left
   - [each serious defect the user left or made its own feature (source `serious defect` in `history.md` or an older spec's Request section); the latter with its `/frg:light`]

   ### Structural follow-ups
   - [from `review.md`: the Warning and follow-up items of "Structural Check" and every item of "Follow-ups", seam first]

   ### Checks not run
   [Omit the section when every check ran.]
   - [the check, in words]: [why] ("performance: covered by the code reviewer; no performance agent configured")
   ```
   Describe behaviour and outcomes in user-facing language, group files by area, and state only what the spec, plan, task files and git history say. "Structural follow-ups" is one exception (read from `review.md`); "Checks not run" is the other: one line per review, verification or gate check that did not run or that another agent covered, each check once, in words and without Forge ids. Its sources:
   - `review.md`: its `_Skipped …_` and `_Covered by …_` lines, an older report's included;
   - `verification.md`: the `**Verified by**:` line when it says code reading, AC rows marked MANUAL, the Warnings an APPROVED verdict left open, and the intent check's skip or could-not-run line;
   - `runs/{spec-gate,plan-gate,breakdown,review,verify}.md`, when present: each `**Gate**:` line and `## HARD GATE notes`;
   - the gate reports in `gates/`: a first line `(general-purpose; …)` and `Not run: …` lines. For the spec-gate, each plan-gate lens and the breakdown-gate, a missing report gives a line only when that gate's checklist `**Gate**:` line is on and `_independent-gate.md` → "When It Runs" runs it for this spec type; a gate switched off gives "<the gate, in words, e.g. the plan review>: switched off in this project". No `gates/` folder: one line, "independent gates: none recorded" (light path: none).
3. **Commit** (follow the **Commit Convention** section in CLAUDE.md): `git add specs/[feature]/summary.md && git commit -m "[WIP] Feature summary: <KEY|NNN>-feature-name"`; skip the commit when `summary.md` is unchanged (a rerun)

## PHASE 1.5: Escape Analysis

Records where each defect of this feature came from and which gate should have stopped it, and teaches that gate's checklist. Skip this phase when `.claude/checklists/` does not exist.

1. **Collect** every defect found during this feature:
   - gate findings that required a fix (`specs/<KEY|NNN>-*/gates/*.md`, Dispositions `fixed`);
   - code-review Critical findings in the task Completion Notes;
   - `review.md` findings that required a fix, those under its `## Fixed since an earlier review` too (not `no defect`);
   - bug files in `bugs/` whose `**Feature**:` points at this spec (the `/frg:verify` triage);
   - any defect the user reported in this session.
2. **Record** each one in `specs/<KEY|NNN>-*/escapes.md`:

   ```markdown
   # Escapes: [feature-name]

   | Id | Introduced | Detected | Should have been caught by | Escaped | Description |
   |----|------------|----------|----------------------------|---------|-------------|
   | E1 | spec / plan / breakdown / code / test / config | [gate or phase that found it: spec-gate, plan-gate, breakdown-gate, task-review, review, verify, user] | [earliest gate whose lens covers it] | yes / no | [one line: the wrong behaviour, not the code] |

   quality: caught: spec-gate n / plan-gate n / breakdown-gate n / task-review n / review n / verify n / user n; escaped past gate: n
   ```

   - The earliest gate: a spec gap → spec-gate; a design gap → plan-gate (name the lens); a coverage, order or contract gap in the tasks → breakdown-gate; a wrong implementation of a correct plan → task-review; a missing or weak test → test-lens.
   - Escaped: `yes` when the defect was detected after that gate.
   - The `quality:` line counts each record once, at the gate or phase that detected it. With no defects, write the table header, `No defects recorded.` and the line with zeros.
3. **Learning step**: for every record with Escaped `yes`, append ONE generic, reusable check to that gate's checklist (`.claude/checklists/<gate>.md`; the test-lens record goes to `test-lens.md`):
   - worded as a check, not as the specific bug;
   - with the next free id below 900, origin `escape <KEY|NNN>/E<n>`;
   - deduplicated: when an existing item already covers the failure mode, add the origin to that item instead. Escapes of two features: a rule may be due, an open item (`storage-rules.md` → "Constitution and CLAUDE.md").
4. Commit by path:
   ```
   git add specs/[<KEY|NNN>-feature]/escapes.md .claude/checklists/ && git commit -m "[WIP] Escape analysis: [feature-name]"
   ```

## PHASE 1.6: Structural Hand-off

Skip when `.claude/quality-profile.json` does not set `ratchets`.

**Baselines** (a catch-up: a structural spec lowers its own in its last task; any feature may lower one): when the binding sets `ratchets`, run `python3 scripts/forge/ratchet.py check`; for each ratchet it reports `LOWER`, run `python3 scripts/forge/ratchet.py update <name>`. For each `GREW` that `review.md` lists as kept by the user's answer or as repetition in test files that no shared helper takes out, write the new count into the baseline file by hand (no script raises one) and name the reason in the commit message. When any baseline changed, commit the baseline file (the binding's `baselineFile`) by path: `git add [baselineFile] && git commit -m "[WIP] Ratchet baselines: [feature-name]"`.

## PHASE 2: Feature Documentation

Launch the **tech-writer** agent to bring `docs/` in line with the feature.

Not installed: launch a `general-purpose` agent with the same prompt. The tech-writer runs on its own model; launch the substitute with the Agent tool's `model: sonnet`.

Provide the agent with:
1. The feature spec
2. The feature's `plan.md` (architecture decisions and data flow; a change spec has none)
3. The changed files (Phase 1 step 4)
4. The documents that cover them: the output of `python3 scripts/forge/project-docs.py index --for <changed files>` (wrapper mode: each path with its `SOURCE_ROOT/` prefix)
5. Instruction: "Read `.claude/commands/_project-docs.md` whole first: it defines the structure of a document and how to finish one. Bring these documents in line with the feature ('An Update After a Change') and create one for an area without ('A New Document'). Do not add doc comments to source files (correct one only if the feature made it wrong). Use the document-when/skip-when criteria from your workflow."

Add only facts to the prompt (`.claude/rules/forge.md` → "Prompts for Agents").

It may justify that no document is needed; those it stamped are still committed.

If it and a resume (`.claude/rules/forge.md` → "Key Rules") fail, or it hits its context limit:
```
⚠️ Tech-writer failed: [error]. Feature docs may be incomplete.
Going on with the squash: check the docs by hand after the PR.
```

If documentation was created, updated or only stamped, run `python3 scripts/forge/project-docs.py check <the changed documents>`; what it prints, except `free form`, goes back to the tech-writer once. Then commit. A source file whose doc comment the agent corrected goes with it: run the Type Check and Lint Commands on it first (a failure: revert that file and say so), then add it by path; wrapper mode: `_source-repo.md` → "WIP Commit" with the same message.
```
git add docs/ [corrected source files] && git commit -m "[WIP] Feature docs: [feature-name]"
```

## PHASE 2.5: Pre-Scaffolding Notes

Greenfield projects only. Search `CLAUDE.md`, `.claude/project-config.json` and `.claude/agents/*.md` for the token `<!-- default, update after scaffolding -->`. No hits: skip this phase.

For each hit, check whether this feature created what the text describes (the command now exists, the planned path now exists):
- **Created**: replace the default text with the real value (the real command from `package.json` or the build file, the real path) and remove the token. Update `project-config.json` with the same value, so the next `update.sh` substitutes it into the agents and `CLAUDE.md` too.
- **Not created yet**: leave the text and the token.

If anything was replaced, commit the edited files by path:
```
git add CLAUDE.md .claude/project-config.json [edited agent files] && git commit -m "[WIP] Pre-scaffolding notes: [feature-name]"
```
List the remaining hits in the Phase 4 summary under "Pre-scaffolding notes left".

## PHASE 3: Feature Squash

```
python3 scripts/forge/wip-commits.py squash workspace --feature specs/<directory> -m "feat([feature-name]): [spec title — what it does, from the spec overview]"
```
The message follows the **Commit Convention** section in CLAUDE.md (format and attribution rules). With the options of Phase 1, if any.
- `pushed`: some of the commits are on a remote, as last fetched; they stay as they are. Warn the user: "WIP commits are pushed already: no squash, to keep shared history. Consider an interactive rebase before the PR."
- Exit 1: nothing was changed; show its lines (a hook's refusal among them) and stop. Exit 2: git failed; show its message and stop. Run again, `/frg:finalize` goes on from here.

**Source repo squash** (wrapper mode only): read `.claude/commands/_source-repo.md` and run its "Squash" with `--feature specs/<directory>` and what it does, from the spec overview (Phase 1 step 1), as the description.

## PHASE 3.5: Close Session State

Skip if `.claude/session-state.md` does not exist.

**Autonomous mode**: a runner skips this phase (`_autonomous-mode.md` → "Session state": parallel runners would overwrite each other's snapshot; the conductor's ledger is the resume source).

After the squash, the snapshot of the feature's last task is stale for every later session (fixes, research, questions) until `/frg:specify` resets it for the next feature. FULLY OVERWRITE `.claude/session-state.md` with this closed-feature template (never append):

```
<!-- This file is a fixed-size sliding window. Always fully overwritten, never appended. Max ~40 lines. -->
# Session State
Last updated after /frg:finalize of [<KEY|NNN>-feature-name] ([YYYY-MM-DD])

## Current Feature
None active. Last finalized: [<KEY|NNN>-feature-name]

## Session Stats
Tasks completed this session: 0

## Progress
- Finalized: `[short hash]` [commit message] (wrapper mode: wrapper `[short hash]` [message]; source `[short hash]` [message], or "no source changes")
- Pushed: [no (finalize never pushes) / WIP commits were already pushed, squash skipped]; PR: not created
- Next: push the branch(es) and open the PR; then any deploy or runtime check that `summary.md` or `verification.md` lists as pending

## Open Follow-ups
- [what summary.md / verification.md / review.md mark deferred or open and the next session must know, each with its file pointer; "None" if there are none]

## Active Constraints
- [the constraints that outlive this feature; omit the section if there are none]
```

Write only facts read in this run (the Phase 3 commit hashes, the follow-ups from the feature's own files). Do not carry over the previous snapshot's decisions, file lists or task counters. Never stage the file (the template's `.gitignore` lists it): Phase 3 has already committed, and this write belongs to no commit. A later `/frg:fix` keeps the "Open Follow-ups" section while Current Feature is "None active".

## PHASE 4: Present Results

**Open items**: collect them from the `## For the register` sections of `specs/<directory>/runs/*.md`, the tasks' Completion Notes, `review.md`, `verification.md`, Phase 1.5, summary.md's "Values still to be given" and, for a runner, its Inputs. Check each against the code and documents as they are now and drop what a later step fixed or made untrue; one line for the same item named twice. Drop nothing else, whatever its severity. A defect in older code ends with its command: `/frg:report-bug "<what is wrong>" --file <path>`, unless a file in `bugs/` already has it. A runner writes the list into its run report too.

**Clean** (a runner with `MERGE_MODE` `pr`): write `Clean: yes` or `Clean: no: <each reason>` into its report's `## Pull request` section. Clean is all of these; in doubt it is not:
- `verification.md` says APPROVED, and `review.md` exists and its **Fix now** line is `none` (a report without the line: no Critical, no High security finding, no false sentence), and so is its **Ask** line.
- This command finished: the work commits of every repository are squashed, the documentation is written or not needed.
- Every check of `/frg:review`, `/frg:verify` and this command that the project has set up ran to its end. An agent that failed, a denied command, tests skipped or criteria only read in code because something was not reachable: not clean. A check the project has not set up, or switched off, is no obstacle.
- No open item needs the user's decision or a value from the user. The others (Warnings, Info, a check by hand, a defect in older code, a rule that may be due) are no obstacle.

In words (`.claude/rules/forge.md` → "Talking to the User"):

```
## Feature Finalized

**Commit**: [short hash] [commit message]
**Files**: [N] changed, [n] insertions, [n] deletions
**Docs**: [updated / skipped — reason]
**Summary**: [written by Phase 1.4, included in squash]
**Quality**: [the `quality:` line from escapes.md, or "escape analysis skipped — no checklists"]
**Checklists**: [items added / origins added per checklist, or "no escapes"]
**Ratchets lowered**: [names, or "none"]
**Structural follow-ups**: [summary.md's "Structural follow-ups", seam first, or "none"]
**Open items**: [one line each, defects in older code first, security and data before others, or none]
**Session state**: [closed (no active feature) / skipped (no file) / skipped (autonomous runner)]
**Pre-scaffolding notes left**: [the hits Phase 2.5 left, or omit the line]

Feature is ready for PR.
```

Wrapper mode, when `docs/` changed, add: "The documents describe the client's code with this feature. Merge the wrapper's pull request after the client has merged the source branch: until then they describe code that the client's default branch does not have."

Start no other command.
