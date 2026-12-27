---
disable-model-invocation: true
user-invocable: false
---
# Autonomous Mode: Rules for Conductor Runs

Referenced by `/frg:conduct` and by every command that has an interactive point. Interactive delivery (manual mode) waits for the user at every gate and question; a missing `DELIVERY_MODE` means it. Autonomous delivery (the setup wizard's default, "Conductor"): `/frg:conduct` runs the spec cycle one subagent per phase, the main session is its conductor when work takes the full path (`_door.md`), and the runners decide where the commands would ask, as each step's **Autonomous mode** line and the rules below say. The user approves every spec, plan (`_approval.md`) and, unless `PR_APPROVAL` is `auto`, pull request before it opens, and is otherwise consulted only for STOP conditions and for the points the project keeps interactive.

## When It Applies

All of these hold:
1. `.claude/project-config.json` sets `DELIVERY_MODE` to `autonomous`.
2. The command runs as a conductor runner: its prompt starts with `Forge conductor mode,` (see `/frg:conduct` → "Reference Prompts").
3. The point is not kept interactive. `DELIVERY_GATES` there is a space-separated list of `<point>=interactive` pairs (for example `"breakdown=interactive fix=interactive"`; empty or missing = none; `specify`, `plan` and `pr` pairs are ignored), or `all`: every point except `context` stays interactive (a subagent cannot compact itself, so `context` keeps its autonomous rule), so `/frg:conduct` still runs one runner per phase and each point comes back to the user as `blocked (user gate <point>)`; `all` also covers points added to the table later. The points are the ids in the "Interactive Points" table.

When rule 1 or 2 fails, the command keeps its interactive form, even when the user runs it by hand in an autonomous project. At a point kept interactive (rule 3), the runner stops there: it writes its run report and returns `status: blocked (user gate <point>)` with the summary it would have shown the user.

## STOP Conditions

Stop, report, and wait for the user:
1. A product decision the sources do not answer and that is costly to reverse (scope, money or legal semantics, data loss). DIRECT surfaces the request record does not answer yet and serious defects that no criterion forbids are STOP 1: only the user answers them (points `intent`, `defect`).
2. An irreconcilable conflict between sources of truth, or a needed change to a constitution rule.
3. Credentials, accounts, paid or external services: a push other than the routine one under "Pull Requests", any force push, merging a pull request or any merge into a remote branch, a deploy, a change to repository, CI or cloud settings or secrets. A local fast-forward of the default branch to its remote (`git merge --ff-only`) is routine.
4. A system-level install (a package manager, a runtime, a global tool), or an environment problem the agent cannot fix. Project-local installs justified in `plan.md` or by a boundary done condition are routine.
5. A destructive or irreversible operation outside the spec branch (rewriting the default branch's history, deleting user files).
6. The same blocker after 3 attempts (failing tests, flaky infrastructure, a review BLOCK after repair, a breakdown-gate Critical after its loop; at the spec-gate and plan-gate an open Critical is an approval item); or a blocker confined to the spec that the runner cannot clear (a contract violation, a spec changed after its plan, an answer that changes the spec, started tasks under a new breakdown, a breakdown not approved, a plan gap or a plan without a Build Order at the breakdown, a REJECTED verify).
7. The context guard's stop message in the conductor session, or its `phase boundary` number between phases (`/frg:conduct` → "Context Limit").
8. The audit gate is closed (an audit is due, or its blocking themes are unfixed): an audit and its triage need the user.

Every STOP report gives what is blocked, the options with a recommendation, and the exact resume command.

## Sources of Truth

When sources conflict, earlier entries win:
1. the user's instructions;
2. `constitution.md` and `[confirmed]` rules;
3. the planning sources (`.claude/quality-profile.json` → `planningSources`, when set; otherwise `ROADMAP_FILE` and `docs/`);
4. `docs/architecture.md`;
5. the existing code and docs.

## Decisions

- Record every autonomous decision where it is made: the spec's Decisions or Open Questions closure, the plan's architecture decisions, the fix report.
- When the binding sets `decisionRecords`, also add one row to the unit's own fragment file (`<fragments>/<unit id>.md`: the spec directory name, `fix-<slug>`, `chore-<slug>`); a unit writes only its own fragment. Earlier decisions: `python3 scripts/forge/check-decision-records.py --list --grep '<regex>'`.
- A decision never contradicts a constitution rule. A change to one is STOP 2.

## Interactive Points

A point is autonomous only when "When It Applies" holds; then its behaviour is the text at the place its row names: an `**Autonomous mode**` line, `_approval.md` → "Conductor Mode" for `specify` and `plan`, "Pull Requests" for `pr`. A point kept interactive returns `blocked (user gate <point>)`.

| Point | Where | Gist |
|-------|-------|------|
| `branch` | `/frg:research` Phase 5 item 2 | A new spec branch starts from `DEFAULT_BRANCH` |
| `default-branch` | `/frg:specify` 0.2 | Use `DEFAULT_BRANCH`; never ask |
| `audit-gate` | `/frg:specify` 0.4; `/frg:research` Phase 1 step 10 | Audit due: STOP 8 |
| `spec-type` | `/frg:specify` Phase 1.6 | An unsure spec type: choose, record |
| `ticket` | `.claude/storage-rules.md` → "Feature Directories"; `/frg:research` Phase 1 step 6 | Several ticket keys: `blocked (user gate ticket)` |
| `task` | `_task-forming.md` section 6 (`/frg:research` Phase 5; `clarify`) | A point that is asked is open: `blocked (user gate task)` |
| `scope` | `_task-forming.md` section 6; `.claude/storage-rules.md` → "Feature Size" (`/frg:specify` Phase 4) | Too large: `blocked (user gate scope)` |
| `existing-spec` | `/frg:research` Phase 1 step 7 | Return `blocked (existing spec …)` |
| `jira-site` | `/frg:research` Phase 1 step 8 | Several Jira sites, no `JIRA_SITE`: proceed without the issue |
| `clarify` | `_specify-checks.md` → "Decision Points"; `_plan-checks.md` → "Open Decisions" | Sources of truth first; else `task`, or `assumed, not asked` |
| `specify` | `_approval.md` → "Conductor Mode" (`/frg:specify` Phase 5) | Never self-approved: the user answers the items |
| `plan` | `_approval.md` → "Conductor Mode" (`/frg:plan` Phase 3) | Never self-approved: the user answers the items. A name or boundary test that `/frg:breakdown` adds is no new plan; its run report lists it |
| `pr` | "Pull Requests" below; the closing prompt (`/frg:conduct` → "Reference Prompts") | Always `blocked (user gate pr)`; the conductor asks or, with `PR_APPROVAL` `auto`, opens |
| `breakdown` | `/frg:breakdown` Phase 5 HARD GATE | Self-approval ("Self-Approval at a HARD GATE"); a new dev dependency (Phase 2) is asked |
| `task-review` | `_implement-pipeline.md` → "Code Review" | "Address now" for every Critical and Warning |
| `checkpoint` | `_multi-task-continuation.md` review checkpoint; `/frg:implement` 1.1.1 item 7 (first task of a run) | "Continue" |
| `context` | `_multi-task-continuation.md` context health | Never pauses |
| `recovery` | `_recovery.md` 0.3 | "Resume" its own marker on its own branch; files nobody claimed: the user is asked; else `blocked` |
| `intent` | `_intent-check.md` → "Handling the Result" (`/frg:verify` Phase 3.5) | Unanswered DIRECT surfaces: STOP 1, `blocked (intent: …)` |
| `defect` | `_serious-defect.md` (`/frg:review`, `/frg:verify`, `/frg:fix`) | A serious defect that no criterion forbids: an `ask` line; the user answers |
| `bugs` | `_verify-issues.md` (`/frg:verify` Phase 9) | "Yes": file every Critical issue (Warnings go to `## For the register`); fix no product code |
| `fix-scope` | `/frg:fix` 1.3 | A far-reaching repair: the user is asked; larger: STOP 1 |
| `fix` | `/frg:fix` 2.4; `_fix-change.md` | Self-confirm on evidence (no rule); else STOP 6 |
| `commit` | `_source-repo.md` → "Squash" (`/frg:finalize`, `/frg:fix`, wrapper mode) | Use the proposed message |
| `research-save` | `/frg:research` Phase 2 | Reuse the directory without asking |

## Self-Approval at a HARD GATE

The breakdown's HARD GATE self-approves only after its independent gate (`_independent-gate.md`):
- The gate must run. When its checklist says `**Gate**: off` (or the file is missing), the point is interactive: stop as at a point kept interactive. A breakdown-gate that `_independent-gate.md` skips for a structural spec is not off: the runner checks itself that every copy the plan lists and every Reuse Map row lands in a task, records that in its run report, and self-approves.
- The gate's loop ends with no open Critical. A Critical the author `rejected` stays open unless the fresh re-check reviewer (`_independent-gate.md` → "Loop" step 1) accepts the rejection. A Critical still open after the loop, or a finding that Loop step 2 or 5 sends to the HARD GATE as open, is STOP 6 (the conductor parks the spec).
- Then set the artifact's `**Status**: Approved` (the breakdown: in `tasks/README.md`, with the Edit tool, committed with the breakdown; its task files stay Pending), add `Self-approved (autonomous mode, <date>): <checks performed>; gate <gate> C<n> W<n> N<n>, open Critical: none` under the header, and continue.

## What Every Runner Follows

- **Run the skill**: a phase runner invokes the Forge command its prompt names (Skill tool) and runs it to completion, applying "When It Applies" and, at each interactive point, the text at the place the index names. It launches the command's specialist agents itself.
- **Nested agents in the foreground**: launch every agent without `run_in_background`, so its report comes back as the tool result; parallel agents are several Agent calls in one message. A check that may outlast the Bash timeout gets a longer `timeout`. Before you hand back, no background command of yours still runs: nobody reads its result, and it may go on writing in the tree. Wait for one with a short foreground command (`sleep 170` with the Bash `timeout` 200000, again until its notification has come), never with a loop, a background timer or short polls. `.claude/hooks/forge/nested-wait-guard.py` refuses an agent launched in the background, and a hand-back while something is pending.
- **Check output stays out of context**: run every check (type check, lint, tests, build) through `scripts/forge/gate.sh <name> -- <command>`; read the log only with a targeted search, to diagnose a failure.
- **Searches on the light model**: launch read-only codebase searches as `subagent_type: Explore` with the Agent tool's `model` set to `MODEL_LIGHT` of `.claude/project-config.json` (missing = `haiku`). What the command tells you to read, and what you review or change, you read yourself.
- **Reading budget**: read each file once per run, and only the part you need (`offset`/`limit`, a heading, `grep`) unless you need all of it; re-read it only when it changed since. A Bash command whose output may run past ~50 lines (other than the checks, which go through `gate.sh`) writes to a file that you read with `tail` or `grep`.
- **Permission denied** (by the user, a hook or the permission mode): stop that action. No way around it (undo what you did for that); return `status: blocked (permission denied: <the exact action>)`. Exception: `_recovery.md` → "No Marker". By `runner-guard`: launch the specialist.
- **Claims**: a file and line, a count, "unused", "no test covers it" or how a tool behaves, from an agent or your own memory, goes into a report, a verdict or `MEMORY.md` only after you checked it with one search or run.
- **Repeated repairs**: a repair of the same failed item relaunches the specialist one `effort` level above its definition (`medium` → `high` → `xhigh`; never `max`).
- **Session state**: a runner skips the commands' steps that write or reset `.claude/session-state.md`: parallel runners would overwrite each other's snapshot.
- **Commits**: where you stage yourself, stage by explicit path, never `git add -A` or `.` (`_source-repo.md`'s `stage` excepted): another runner may be writing in the same tree. Commit your run report before you return (with the phase's own commit, or alone as `[WIP] Docs: <feature> — <phase> run report`), so the tree is clean. The closing runner, when HEAD is `/frg:finalize`'s squash and `git branch -r --contains HEAD` is empty, folds it into the squash commit instead (`git commit --amend --no-edit`; wrapper mode: the wrapper repo's commit, the one holding `specs/`) and puts the sha after the amend in `artifacts:`. Otherwise it commits the report as `[WIP]`, says so in the run report, and gives finalize's intended squash subject as the title. Commit every `specs/<KEY|NNN>-*/gates/*` file you wrote (the `scripts/forge/` checks write them too), and `specs/<KEY|NNN>-*/history.md` when you wrote to it, with your phase's commit. A research runner commits only its `research-report.md`, alone, on the spec branch it created.
- **Write refused**: when the harness refuses a runner's Write of `summary.md` (or another report), return its full content with `status: blocked (write refused: <path>)`; the conductor saves it verbatim, commits it, and resumes the runner.
- **Open items**: a finding the unit does not fix (deferred Warning or one whose fix was reverted, a defect in older code, recorded-only finding, follow-up) and each rule left in no document (the rule, its document) goes under `## For the register` in the run report, one line each with its severity. `/frg:finalize` checks them all at the end.

**Run report**: `specs/<KEY|NNN>-*/runs/<phase>[-task-NNN | -W<n> | -<n>].md` (`-<n>`: a `fix`, the next free number) (a research runner: the research report itself). It covers what was done, the gate details, the review findings with their dispositions, and the self-approval notes.

**Result block** — the runner's entire final message, at most 9 lines:
```
phase: <phase>[ task NNN | wave W<n>]
spec: <specs/<KEY|NNN>-slug>
status: done | blocked (<reason>) | failed
artifacts: <paths created or changed; the last commit's short sha>
gates: <name=exit (counts)>, …[; quality: <the line of escapes.md, closing only>]
blockers: <one line each, with its STOP number, finding id, or severity and location; past the line cap, Criticals first, then "+<n> more: <report path>"> | none
nested: all completed (<n>) | none | pending <ids> (a STOP only)
next: <exact next command>
follow-ups: "<request>"; … (older defects) | none
```
- `nested` says how many agents it launched and that all of them completed and no background command of its own still runs. A block without it is unverified. Only a STOP returns while nested work is pending: `status: blocked`, the STOP number on `blockers:` and `nested: pending <every pending id>`; every other return comes after that work has ended.
- The runner that ran a gate (`_independent-gate.md` → "When It Runs") puts each `**Gate**:` line in its run report and `<gate> C<n> W<n> N<n>` in `gates:`.
- `follow-ups` holds defects in older code (`_review-report.md`), each as the user will start it.

## Rebase Runner

Launched by the conductor when its own rebase of the spec branch hit conflicts and was aborted (`/frg:conduct` → "Rebase Points"). No Forge command, never `/frg:fix`.
1. `git rebase <PUSH_REMOTE>/<DEFAULT_BRANCH>`; one already in progress (a dead runner's): continue it. Inputs that say "source repository" (wrapper mode): every git command here is `git -C "$SOURCE_ROOT"`, and the rebase goes onto the `<ref>` given.
2. Resolve each conflict (in source: the specialist) so that both sides keep their intent: the spec's task, and the default branch's commits to that file. When they exclude each other: `git rebase --abort`, `blocked` (STOP 6) with the file and both sides.
3. Before the review (before the plan there is no code): the type check, lint, build and the tests of the conflicted files, through `gate.sh`. What the merge broke, the specialist agent of the file's layer repairs, committed as `[WIP] Rebase: <feature>`.

## Pull Requests

`MERGE_MODE` in `.claude/project-config.json` (missing = `local`):
- `local`: the closing runner ends after `/frg:finalize`; the user merges.
- `pr`: the closing runner stops after `/frg:finalize` and returns `blocked (user gate pr)` with a `## Pull request` section in its run report: the branch, the title (the squash commit's subject), the body path `specs/<KEY|NNN>-*/summary.md`, the review and verify outcome in one line each, its **Clean** line and the open items (both `/frg:finalize` Phase 4). After the user's yes, or unasked (`PR_APPROVAL`), a **pr-open** runner pushes the spec branch by name, without force (`git push -u <PUSH_REMOTE> <branch>`, remote default `origin`), and opens a pull request into `DEFAULT_BRANCH` (`gh pr create --base <DEFAULT_BRANCH> --head <branch> --title "<the title, or the user's>" --body-file <the body path>`). Before the push it runs `gh pr list --head <branch> --state all`: when one exists it opens none and returns its URL and state. No run report, no commit; the PR URL goes into `artifacts:`. Wrapper mode: of the wrapper repository only (`_source-repo.md` → "Push").
- **`PR_APPROVAL`** (`ask` | `auto`; anything else = `ask`; no effect with `MERGE_MODE` `local`): with `auto` the conductor opens a clean feature's pull request without asking (`/frg:finalize` Phase 4, "Clean"); `DELIVERY_GATES` `all` wins over it.
- Only the user merges. An open pull request is never force-pushed.
- **Update** (the default branch moved, red CI, or fixes chosen on the open pull request), by a PR update runner after the `/frg:fix` runners committed on its branch; no run report. First `git fetch <PUSH_REMOTE>`.
  **In the same pull request** when `gh repo view --json squashMergeAllowed -q .squashMergeAllowed` prints `true`:
  1. `git log --format=%s <PUSH_REMOTE>/<branch>..HEAD` prints a `[WIP]`: `python3 scripts/forge/wip-commits.py squash workspace --feature specs/<directory> --base <PUSH_REMOTE>/<branch> --again -m "<what the fixes corrected>"`. It stops at a commit that is not Forge's: again with the `--base` it names.
  2. `git merge -q --no-edit <PUSH_REMOTE>/<DEFAULT_BRANCH>`. A conflict: `git merge --abort`, then "In a new one".
  3. The checks `/frg:verify` ran, through `gate.sh`; a failure is `blocked`.
  4. This update changed the body file: compare `gh pr view <n> --json body -q .body` with `git show <PUSH_REMOTE>/<branch>:<the body path>`, line endings aside.
  5. `git push <PUSH_REMOTE> <branch>`. Step 4 found both equal: `gh pr edit <n> --body-file <the body path>`. Different: the user edited the description: leave it and give them the changed lines. Tell them to merge with "Squash and merge".

  **In a new one** otherwise:
  1. `git switch -c <branch>-r<n>` (the next free `n`); `git rebase -q <PUSH_REMOTE>/<DEFAULT_BRANCH>` (a conflict that is not mechanical: `blocked`).
  2. One commit with the original message: `git reset --soft $(git merge-base HEAD <PUSH_REMOTE>/<DEFAULT_BRANCH>)`, then `git commit -q -C <the old pull request's squashed commit>`.
  3. The checks, as above.
  4. `git push -u <PUSH_REMOTE> <branch>-r<n>`; `gh pr create` as above with `--head <branch>-r<n>`; `gh pr close <old> --comment "Superseded by #<new>"`.
- Branch names start with a prefix of `PUSH_BRANCH_PREFIXES` (default `spec/ fix/ refactor/ chore/`).
- The push guard (`.claude/hooks/forge/push-guard.py`) denies other pushes, `gh pr merge` and other writes to the remote. When it fails it blocks nothing: the rules bind anyway. A denial is final: no alias, other shell, interpreter, script or config edit around it; report the blocked action.
