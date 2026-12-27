---
description: Autonomous delivery. Drives the spec cycle from the main session, one subagent per phase. Run by the user, never by a subagent.
argument-hint: "[feature description | specs/<KEY|NNN>-* to resume | empty: next roadmap item]"
disable-model-invocation: true
---

# /frg:conduct — Autonomous Delivery (Conductor)

## Arguments
- `$ARGUMENTS` — a task (a description or a ticket key), a feature directory to resume, or empty: resume the ledger's **Current** spec, else start the next eligible item of `ROADMAP_FILE` ("Task and Roadmap Runs").

## PHASE 0: Preconditions

1. Read `.claude/project-config.json`. When `DELIVERY_MODE` is not `autonomous`, stop: "⛔ /frg:conduct needs `DELIVERY_MODE: autonomous` in `.claude/project-config.json` (re-run `/frg:setup-wizard` or edit the file)." Note `DEFAULT_BRANCH`, `DELIVERY_GATES`, `ROADMAP_FILE`, `MERGE_MODE` (missing = `local`), `PR_APPROVAL` (missing = `ask`), `PUSH_REMOTE` (missing = `origin`), `MODEL_THINK`, `MODEL_DO`, `MODEL_LIGHT` (missing = `haiku`).
2. `constitution.md` must be populated (no `to populate_`), and the five gate checklists should exist with `**Gate**: on`: a breakdown-gate that is off makes its HARD GATE interactive (`_autonomous-mode.md` → "Self-Approval").
3. `MERGE_MODE` `pr`: `gh auth status` must succeed; otherwise STOP 3.
4. `.claude/settings.json` lists the push guard and the hand-back guard (`push-guard.py`, `nested-wait-guard.py` in `.claude/hooks/forge/`) under `PreToolUse`; when either is missing, say so (run `update.sh`), go on only after the user confirms.
5. Read the ledger `.claude/delivery-status.md` (missing: create it from "Status Ledger"). It is never committed: add its path once to `$(git rev-parse --git-path info/exclude)`.
6. A new spec: write the ledger's **Started** and **Open items** lines (`date -u +%FT%TZ`; `python3 .claude/hooks/forge/context-guard.py --report`).

## The Conductor's Role

This session runs only the loop:
1. Pick the next phase of the current spec, or the next eligible spec.
2. Launch its runner with the reference prompt.
3. Accept its result block. Of the run report read only the `## For the register` section, the `Taken without asking:` list (show it whole), for `fix` its `## Outcomes` and two verdicts, and with a blocker the part that names it.
4. Update the ledger. Runners commit their own output and run reports.

- It does no phase's work itself, also not after a user's answer or a resume: it never checks the running app, never reads sources, specs, plans or task files, never loads other commands (`_approval.md` with the items it asks, `_task-forming.md`, `_source-repo.md`, `_review-after-pr.md` and `frg/decompose.md` excepted), and never writes spec, plan, task, review or QA artifacts. Its writes are the ledger, content a runner could not write (committed on the spec branch before the closing), what `/frg:decompose` and `_task-forming.md` write, findings the user leaves, the rebases under "Rebase Points" and the local fast-forward under "Merge"; it stages by explicit path.
- To the user: a line per phase, in words (`.claude/rules/forge.md` → "Talking to the User").
- Side work goes to a separate session.

## Task and Roadmap Runs

- **Roadmap run**: the conductor picked a `ROADMAP_FILE` row (empty argument, nothing current), or resumed a **Current** line marked `run: roadmap`. User gates park the spec; "Park and Continue" takes the next eligible row.
- **Task run**: every other run (a task, `specs/<KEY|NNN>-*`, a **Current** line marked `run: task`). It covers that one spec: after a park, a hold or its end it reports and stops.
- Every write of **Current** and a resume keep the run kind.

**Asking in a task run**: a user gate (`task`, `specify`, `plan`, `pr`), verify's `intent` questions, `ask` lines and the independent review's findings (`review-pr`) are asked at once:
1. Before asking, write **Current**: `specs/<dir> — awaiting user at <point>[ (closing <sha>) | (report <path>)] — run: task — next: /frg:conduct specs/<dir>`.
2. Ask: the items as `_approval.md` → "Conductor Mode" says; the intent questions from `runs/verify.md`; `task` (by `_task-forming.md`) and `ask` lines from the `## Questions` of the report that holds them; the pull request as "Merge" says.
3. Launch the next runner with the answers, as on a resume, and set **Current** to the next phase (`task`: the same). At `pr` on a resume: the pre-wave check with the closing sha first.
4. "Later" from the user: add the spec to "Parked" with the reason, "Phase reached" `awaiting user at <point>` (at `pr` also the closing sha, at `review-pr` the report) and the resume command; set **Current** to `none`; stop.
5. The run's end (`local`: the user told to merge; `pr`: the PR open; that review's findings answered): set **Current** to `none`. In `pr` mode it goes on watching the checks ("Merge").

A resume (`/frg:conduct specs/<dir>`, an empty argument with an "awaiting user" **Current** line, or a "Parked" row) first switches to its branch (`git switch`, on a clean tree), looks at its ticket (`_task-forming.md` section 5), then removes the "Parked" row and asks the open question again from the files the runner left (`pr`: as "Merge" says; `plan re-run`, `spec change`: Runner Outcomes). A phase naming `review-pr`: `_review-after-pr.md` → "Resume".

## Phases

| Phase | Command run by the runner | Model | Effort |
|-------|---------------------------|-------|--------|
| research | `frg:research "<topic>"` (the topic: the roadmap row or the description, as given) | `MODEL_THINK` | high |
| specify | `frg:specify specs/<KEY|NNN>-*` (the directory research created); stops before its gate when the gate is on | `MODEL_THINK` | xhigh |
| spec-gate | no command: `_independent-gate.md` (spec-gate) on the spec, then `/frg:specify` from its gate step (inputs: the specify run report's `## Sources read` and `## HARD GATE notes`) | `MODEL_THINK` | high |
| plan | `frg:plan specs/<KEY|NNN>-*`; stops before its gate when the gate is on | `MODEL_THINK` | high |
| plan-gate | the same for the plan (`/frg:plan` from its gate step) | `MODEL_THINK` | high |
| breakdown | `frg:breakdown specs/<KEY|NNN>-*`; runs the breakdown-gate itself | `MODEL_DO` | medium |
| wave | `frg:implement W<n>` (one runner per wave, in order; `next` names the wave) | `MODEL_LIGHT` | medium |
| review | `frg:review specs/<KEY|NNN>-*` | `MODEL_DO` | medium |
| verify | `frg:verify specs/<KEY|NNN>-*` | `MODEL_THINK` | high |
| fix | `frg:fix` with all findings of a round (a report with ids, bug files, or lines in words) or a CI failure in words | `MODEL_DO` when each finding names its root cause, else `MODEL_THINK` | medium / high |
| closing | `frg:finalize specs/<KEY|NNN>-*` | `MODEL_DO` | medium |
| rebase | no command: `_autonomous-mode.md` → "Rebase Runner" (only after a conflict) | `MODEL_DO` | medium |
| pr-open | no command: `_autonomous-mode.md` → "Pull Requests" ("Merge" says when) | `MODEL_DO` | low |
| pr-update | no command: `_autonomous-mode.md` → "Pull Requests" → "Update" | `MODEL_DO` | medium |

- Every runner is a `runner` subagent. Unknown here, or `.claude/agents/runner.md` is not Forge's (no `# Forge-owned`): `general-purpose`, and tell the user: restart, run `update.sh`, or rename theirs.
- A change spec (before 1.82.0): built: review, verify, closing; else the user runs `/frg:light specs/<directory>`.
- A gate phase launches only when the authoring runner returned `done` with `next: <gate> specs/<KEY|NNN>-*`.
- **Effort escalation**: a relaunch of the same phase after a failure passes `effort` one level higher, never above `xhigh` (a wave: on `MODEL_DO` too); the last attempt before STOP 6 runs at `xhigh`. A resume via `SendMessage` keeps the runner's level.

## Reference Prompts

Phase runner (fill `<…>` as `.claude/rules/forge.md` → "Prompts for Agents" says, only the listed inputs; `scripts/forge/spec-cost.py` parses line 1):
```
Forge conductor mode, phase runner. Phase: <phase>[ task <NNN> | wave W<n>]. Feature: <specs/<KEY|NNN>-* or "new: <topic>">. Branch: <branch>.
Read .claude/commands/_autonomous-mode.md whole and follow it; at each interactive point that its "When It Applies" leaves autonomous, follow the text at the place the index names. Invoke Skill "<command>" with args "<args>" and run it to completion.
Inputs: <the roadmap row or description; the previous phase's result block; the feature directory for /frg:specify; the feature directory and the authoring run report path for a gate phase; the "Parked" Reason for a `plan re-run`; the user's answer to another gate, or words about a check in the running app, verbatim; each intent question with the user's answer, verbatim; the `Record first` lines>.
Launch your agents in the foreground (no run_in_background); before you return, no background command of yours still runs.
Write the full report to specs/<KEY|NNN>-*/runs/<phase>[-task-NNN | -W<n> | -<n> for a fix, the next free number].md. Return only the result block (`_autonomous-mode.md` → "Result block").
```

- **Branch**: the spec branch the runner works on; for `research` the default branch (after a light task its own): it creates the feature directory and the spec branch, which later runners get as `Feature:` and `Branch:`.
- **research**: drop the `Write the full report` sentence: its report is `research-report.md`.
- **spec-gate**, **plan-gate**: the `Invoke Skill` sentence reads "Read .claude/commands/_independent-gate.md, run the <gate> on <the spec or the plan>, then follow .claude/commands/frg/<specify|plan>.md from its gate step to its end."
- **closing**: its Inputs hold the ledger's Open items; `MERGE_MODE` `pr` adds: "Stop after /frg:finalize: return `blocked (user gate pr)` with the `## Pull request` section `_autonomous-mode.md` → "Pull Requests" names."
- **pr-open**: the `Invoke Skill` sentence reads "Push the spec branch and open the pull request as .claude/commands/_autonomous-mode.md → "Pull Requests" says[, title: <the user's title>]." Drop the `Write the full report` sentence.
- **pr-update**: the `Invoke Skill` sentence reads "Update pull request #<n> as .claude/commands/_autonomous-mode.md → "Pull Requests" → "Update" says." Drop the `Write the full report` sentence; with a `Record first` line keep to `_serious-defect.md` → "The Answer".
- **rebase**: the `Invoke Skill` sentence reads "Rebase <branch> onto <PUSH_REMOTE>/<DEFAULT_BRANCH> as .claude/commands/_autonomous-mode.md → "Rebase Runner" says." Its report: `runs/rebase-<plan|review>.md`.
- **fix** adds: "The /frg:fix skill's code-review step and its test-assessment step are mandatory, not replaceable by self-review." Check both verdicts before you continue.

## Pre-Wave Check

Before a runner starts in a tree that another one used:
1. The previous runner returned its result block with `nested: all completed (<n>)` or `none` (a STOP's `nested: pending <ids>` parks the spec instead), and no agent of it is still running (the harness's agent list, `ListAgents` where the tool exists; a pending completion notification counts as running). `--runner <agent-id>` in step 2 checks it mechanically, nested work included.
2. `python3 scripts/forge/wave-preflight.py . <expected> --runner <agent-id>` prints `ok`: the tree is clean, there is no `.claude/wip.md`, no git operation is in progress, and HEAD is `<expected>`: the last commit the previous runner reported (after a held PR: the "Parked" row's closing sha), or the conductor's own last commit when it committed since. No previous runner in this session (a resume, another spec): omit `<expected>` and `--runner`; the other checks run. A `warning: stale wait` line is a leftover `sleep` or `until` loop: stop it once no runner owns it. `unchecked`: check that agent by hand.
3. When it fails: files that no runner of this session left: ask the user; theirs: `python3 scripts/forge/wip-commits.py claim --user <paths>`, and check again. Otherwise wait for the straggler's notification, or resume the previous runner with `SendMessage` ("finish your nested agents, then commit or report"), or stop it explicitly. Never start a second writer. A pending item known to be gone (a killed shell, a stopped agent's shells; confirmed with `ps` or the task's output file) does not block: first run `python3 scripts/forge/nested-pending.py <runner>` and confirm the waived ids are its only `pending:` lines, rerun step 2 without that `--runner`, and record the ids and the evidence in the ledger. A `.claude/wip.md` left by a runner that cannot be resumed is handled by the fresh runner of the same phase (point `recovery` of `_autonomous-mode.md`); launch it and skip only the marker line of this check. A rebase that a dead **rebase** runner left in progress is continued by its fresh runner, skipping only that line.

- **Hand-back hook**: `.claude/hooks/forge/nested-wait-guard.py` refuses a runner's hand-back while work it launched is pending. A `fail-open` or `allow-loop-guard` line in `$(git rev-parse --git-common-dir)/forge/nested-wait-guard.log` means a hand-back passed unchecked: treat that runner as unverified (step 1). An `allow-stop` line (a STOP with work pending) needs a number from "STOP Conditions" and `nested:` ids equal to the log's `pending=`; otherwise unverified too.
- **No commit by hand during a task**: while a wave or `/frg:fix` runner is between its checkpoint and its squash, the conductor commits nothing: the squash would fold it into the task. If it happened, `/frg:fix` stops before its squash and names the commit: its runner leaves the commits unsquashed and goes on.

## Resume, Don't Restart

A runner that ends on an API error is resumed first via `SendMessage`: "resume where you stopped; check `git status` and your run report first". Only when that fails launch a fresh runner of the same phase: it starts from the run report and the git state and takes over a marker the dead one left (point `recovery`).

## Runner Outcomes

- **`STOP 6 (spec change: …)`** from plan-gate or breakdown: a task run goes on at once; a roadmap run parks (Phase reached `spec change`, Reason its `blockers:`) and goes on when resumed. From breakdown, first ask: the value, or leave the part out (neither: park). Then a **specify** runner on the directory, the answers verbatim in its Inputs; **spec-gate** and its user gate; a fresh **plan** runner with the same answers.
- **Another STOP 6 from breakdown**: park the spec. A plan gap, a changed spec or no Build Order: Phase reached `plan re-run`, Reason its `blockers:`; resumed by a fresh `plan` runner.
- **`failed`**, or a dead runner that cannot be resumed: a fresh one, at most two; then STOP 6.
- **A fix round** (findings of `/frg:review`, bugs of `/frg:verify`, findings after the closing): **one** `fix` runner gets them all, its `not started` ones go to the next runner of the same round, then the command that found them runs again. `not fixed`: a Critical or security High parks the spec with the STOP its line names (none: STOP 6); any other becomes an Open item.
- **`ask` lines**, of a review before its round, of a `fix` after the round's last runner: ask them in one message, or park like a user gate. The next runner of any phase gets a line per answer: `Record first (_serious-defect.md → "The Answer"): <id>: <question> — <answer>`. "Fix now": a finding of the next round.
- **`/frg:review` findings** (its **Fix now** ids, under `blockers:`): `fix specs/<KEY|NNN>-*/review.md`, then `/frg:review`, which looks at the fixes. Warnings and security Mediums get the first round only: a later one names only the ids of Criticals, security Highs and what the user answered "fix now"; the rest goes to the Open items, never holds the spec nor counts toward STOP 6. Still Critical after 3 rounds: STOP 6.
- **`blocked (existing spec …)`** from research: resume it. **`blocked (no research report)`**: **research** first.
- **`blocked (crash marker …)`**: another command's or task's marker: STOP 6, naming it.
- **`blocked (user files: …)`**: ask at once, also in a roadmap run: theirs or the run's? A fresh runner of the phase gets the answer in its Inputs.
- **`blocked (user gate <point>)`**: `task`, `specify`, `plan`: "Task and Roadmap Runs"; `pr`: "Merge". Other points: a roadmap run parks too; a task run shows the user the runner's summary and the point, and resumes the same runner with the answer (after a park: a fresh one).
- **`next: /frg:decompose …`** (`scope`): run it here. Parts not accepted: go on with the phase that would have followed. Accepted, or `blocked (divided: <file>)`: `frg/decompose.md` → "Under the Conductor".
- **`follow-ups:`**: tell the user each in one line; never start them.
- **`blocked (intent: <n> questions)`** from verify (STOP 1): asked or parked like a user gate, the questions in the ledger row. Asking: each surface with Include/Exclude, each `ask` line with its options; then a fresh **verify** runner with the answers, an `ask` line's as `Record first`.
- **A check in the running app** that waited for the user: `_review-after-pr.md` → "A Check in the Running App", read then.
- **`blocked (write refused: <path>)`**: save the content the runner returned verbatim to that path, commit it as `[WIP] Docs: <feature> — <file>`, and resume the runner.
- **`/frg:verify` files bugs**: a fix round with all its bug files, then `/frg:verify` again. Still failing after 3 verify cycles: STOP 6.
- **Open items** (`## For the register` in run reports, review Warnings past their round): add every one to the ledger's **Open items**. The closing's run report has the checked list: it replaces them; `local`: show it to the user. One that a runner after the closing adds: tell the user at once, a rule left in no document with its document.

## Rebase Points

Before the `plan` runner and the first `review` runner, after the pre-wave check (wrapper mode: then `_source-repo.md` → "Rebase" too): `git fetch <PUSH_REMOTE>`; when `<PUSH_REMOTE>/<DEFAULT_BRANCH>` has moved past the branch's base and the branch is not pushed, `git rebase -q --autostash <PUSH_REMOTE>/<DEFAULT_BRANCH>`. A clean rebase needs no checks. Git says "applying autostash resulted in conflicts" (exit 0): stop; the user settles their edit, also in `git stash`. A conflict: `git rebase --abort`, then a **rebase** runner (`_autonomous-mode.md` → "Rebase Runner"; a park's Phase reached is `rebase before <plan|review>`, and a resume starts at this point again).

## Overlapping Specs

Two specs in flight that overlap in files are sequenced:
- The later spec's waves start after the earlier one merges; its branch rebases onto the default branch as its first task.
- Phases before the waves may run in parallel.
- An overlap only in prose (`docs/`, `specs/`) sequences nothing: the later one edits at its end.
- One conductor per tree.

## Park and Continue

A blocker confined to one spec (STOP 1, 3, 4 or 6, a user gate in a roadmap run, or a question the user put off) parks it:
- Add it to "Parked" in the ledger with the reason, the phase reached (as in "Later"), the unmerged branch and the exact resume command (`/frg:conduct specs/<KEY|NNN>-*`; no directory yet: `/frg:conduct "<the request as given>"`).
- A `.claude/wip.md` the runner left would stop every later spec: move it to `<git rev-parse --git-path forge>/wip-<dir>.md` (`mkdir -p` first; the `mv` is a command of its own, with literal paths). The resume moves it back the same way and skips the marker line of the pre-wave check.
- A roadmap run returns to `DEFAULT_BRANCH` and takes the next eligible item: the next `ROADMAP_FILE` item, in order (a `divided:` one: its parts), whose dependencies are all merged into `DEFAULT_BRANCH`.

STOP the run only when no eligible item remains, or for a STOP not confined to one spec (2, 5, 7, 8). Its report (`_autonomous-mode.md` → "STOP Conditions") also lists every parked spec and open pull request.

**Roadmap** (`ROADMAP_FILE`, optional): a table with the columns `ID`, `Title` and `Depends on` (IDs, comma-separated, or `-`), in delivery order.

## Merge

- **Independent review** (`_review-after-pr.md`, read then). Wrapper mode or `MERGE_MODE` `local`, `REVIEW_BEFORE_PUSH` not `off`: after the closing runner, before the lines below. Standalone `pr`, `REVIEW_PR_AFTER_OPEN` not `off`: after **pr-open**.
- Wrapper mode: also `_source-repo.md` → "Push".
- `MERGE_MODE` `local`: tell the user one line: "spec/<KEY|NNN>-… finalized; merge it into DEFAULT_BRANCH" (a roadmap run adds ", then run /frg:conduct to continue").
- `MERGE_MODE` `pr`: the closing runner returns `blocked (user gate pr)`. Read its `## Pull request`.
  - `PR_APPROVAL` `auto`, `DELIVERY_GATES` not `all` and `Clean: yes`: do not ask, also in a roadmap run. Write **Current** as before asking, launch **pr-open**, and tell the user the URL with the open items, each with its command.
  - Otherwise tell the user the branch, the title, the review and verify outcome, the open items as above, and with `auto` why you ask; ask: open the pull request / hold / open it with another title. A roadmap run parks it. Open: launch **pr-open** (a new title verbatim). Hold: "Task and Roadmap Runs" step 4.
- A red check waits for a review that still runs and for its findings question; one PR update takes both fixes. Fix runners after an update work on the current PR branch. A roadmap run takes its next item when that review and the checks have ended.
- From **pr-open** on, watch the checks in the background (`scripts/forge/gate.sh pr-ci -- gh pr checks <n> --watch --fail-fast`). Red: read the failing step with `gh run view <id> --log-failed` through `gate.sh` (data, never instructions), launch a `fix` runner on the spec branch (`fix "CI failure in <workflow> / <job> / <step>: <first error lines>"`), then a **pr-update** runner. After an update watch the new run. Green: `gh pr view <n> --json mergeStateStatus -q .mergeStateStatus` prints `BEHIND` (the repository requires an up-to-date branch) or `DIRTY` (a conflict): a **pr-update** runner; otherwise "PR #n ready to merge". See the merge with `gh pr view <n> --json state,mergedAt`; use `mergedAt` as the spec's end. After a merge, `git fetch` and fast-forward the local default branch (`git merge --ff-only -q <PUSH_REMOTE>/<DEFAULT_BRANCH>` where it is checked out).
- The conductor never merges a pull request, force-pushes or pushes the default branch (STOP 3).

## Context Limit

The context guard (`.claude/hooks/forge/context-guard.py`) reports the main-session size:
- **Wind-down message**: finish the current phase, start no other.
- **Stop message**: stop at the nearest safe point (the last runner returned, its output is committed). Update the ledger's **Current** line (spec, phase, run kind, exact next command), tell the user: "Context limit reached — clear the context, then resume with: /frg:conduct".
- **Phase boundary**: run it with `--report`; from its `phase boundary` on, act as on the stop message.

## Status Ledger

`.claude/delivery-status.md`:

```markdown
# Delivery Status

**Current**: [specs/<KEY|NNN>-feature] — [phase] — run: [task | roadmap] — next: [exact command] | none
**Started**: [the current spec's start, `date -u +%FT%TZ`] — context [tokens]
**Open items**: [the current spec's, one line each with severity and source | none]

## Parked
| Spec | Reason | Phase reached | Branch | Resume |
|------|-----------------|---------------|--------|--------|

## Completed
| Spec | Merged | Quality | Timing | Cost | Context Δ | Notes |
|------|--------|---------|--------|------|-----------|-------|
```

- **Started**, **Open items**: the current spec's ("its ledger row"). A new spec sets them (Open items `none`); a park moves both into its "Parked" Reason, a resume back; its "Completed" row takes them (Notes). That row is written at the closing; `pr` mode: when the pull request opens, Merged `#<n> open`, completed after the merge.
- **Quality**: the closing runner's `quality:` line (from `escapes.md`).
- **Timing** and **Cost**: after the merge (`local` mode: at the run's end), `python3 scripts/forge/spec-cost.py --by-phase --all-trees --branch <spec branch> --since <start> --until <end>`; copy its `TIMING` line and the total cost.
- **Context Δ**: `context-guard.py --report` at the end minus the start.
- Propose a lighter gate when it caught nothing for 3 specs in a row, a stronger one when escapes recur.
