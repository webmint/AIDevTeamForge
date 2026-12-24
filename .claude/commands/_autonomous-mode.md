---
disable-model-invocation: true
user-invocable: false
---
# Autonomous Mode: Rules for Conductor Runs

Referenced by `/frg:conduct` and by every command that has an interactive point. Interactive delivery (manual mode) waits for the user at every gate and question; a missing `DELIVERY_MODE` means it. Autonomous delivery (the setup wizard's default, "Conductor"): `/frg:conduct` runs the spec cycle one subagent per phase, the main session acts as its conductor when the user asks for work (`.claude/hooks/forge/conductor-start.py`), and the runners decide where the commands would ask, as each step's **Autonomous mode** line and the rules below say. The user approves every spec, plan (`_approval.md`) and, unless `PR_APPROVAL` is `auto`, pull request before it opens, and is otherwise consulted only for STOP conditions and for the points the project keeps interactive.

## When It Applies

All of these hold:
1. `.claude/project-config.json` sets `DELIVERY_MODE` to `autonomous` (a missing key means `interactive`).
2. The command runs as a conductor runner: its prompt starts with `Forge conductor mode,` (see `/frg:conduct` → "Reference Prompts").
3. The point is not kept interactive. `DELIVERY_GATES` in the same file is a space-separated list of `<point>=interactive` pairs (for example `"breakdown=interactive fix=interactive"`; empty or missing = none; `specify`, `plan` and `pr` pairs are ignored), or `all`: every point except `context` stays interactive (a subagent cannot compact itself, so `context` keeps its autonomous rule), so `/frg:conduct` still runs one runner per phase and each point comes back to the user as `blocked (user gate <point>)`; `all` also covers points added to the table later. The points are the ids in the "Interactive Points" table.

When rule 1 or 2 fails, the command keeps its interactive form, even when the user runs it by hand in an autonomous project. At a point kept interactive (rule 3), the runner stops there: it writes its run report and returns `status: blocked (user gate <point>)` with the summary it would have shown the user.

## STOP Conditions

Stop, report, and wait for the user:
1. A product decision the sources do not answer and that is costly to reverse (scope, money or legal semantics, data loss). DIRECT surfaces the request record does not answer yet are STOP 1: only the user answers them (point `intent`).
2. An irreconcilable conflict between sources of truth, or a needed change to a constitution rule.
3. Credentials, accounts, paid or external services: a push other than the routine one under "Pull Requests", any force push, merging a pull request or any merge into a remote branch, a deploy, a change to repository, CI or cloud settings or secrets. A local fast-forward of the default branch to its remote (`git merge --ff-only`) is routine.
4. A system-level install (a package manager, a runtime, a global tool), or an environment problem the agent cannot fix. Project-local installs justified in `plan.md` or by a task's boundary done condition are routine.
5. A destructive or irreversible operation outside the spec branch (rewriting the default branch's history, deleting user files).
6. The same blocker after 3 attempts (failing tests, flaky infrastructure, a review BLOCK after repair, a breakdown-gate Critical after its loop; at the spec-gate and plan-gate an open Critical is an approval item); or a blocker confined to the spec that the runner cannot clear (a contract violation, a spec changed after its plan, started tasks under a new breakdown, a breakdown not approved, a plan gap or a plan without a Build Order at the breakdown, a REJECTED verify).
7. The context guard's stop message in the conductor session, or its phase-boundary `--report` above ~250k tokens (`/frg:conduct` → "Context Limit").
8. The audit gate is closed (an audit is due, or its blocking themes are unfixed): an audit and its triage need the user.

Every STOP report gives what is blocked, the options with a recommendation, and the exact resume command.

## Sources of Truth

When sources conflict, earlier entries win:
1. the user's instructions;
2. `constitution.md`;
3. the planning sources (`.claude/quality-profile.json` → `planningSources`, when set; otherwise `ROADMAP_FILE` and `docs/`);
4. `docs/architecture.md`;
5. the existing code and docs.

## Decisions

- Record every autonomous decision where it is made: the spec's Decisions or Open Questions closure, the plan's architecture decisions, the fix report.
- When the binding sets `decisionRecords`, also add one row to the unit's own fragment file (`<fragments>/<unit id>.md`: the spec directory name, `fix-<slug>`, `chore-<slug>`); a unit writes only its own fragment. Look up earlier decisions with `python3 scripts/forge/check-decision-records.py --list --grep '<regex>'`.
- A decision never contradicts a constitution rule. A change to one is STOP 2.

## Interactive Points

A point is autonomous only when "When It Applies" holds; then its behaviour is the text at the place its row names: an `**Autonomous mode**` line, `_approval.md` → "Conductor Mode" for `specify` and `plan`, "Pull Requests" for `pr`. A point kept interactive returns `blocked (user gate <point>)`.

| Point | Where | Gist |
|-------|-------|------|
| `branch` | `/frg:research` Phase 5 "If yes" item 2 | A new spec branch starts from `DEFAULT_BRANCH` |
| `default-branch` | `/frg:specify` 0.2 | Use `DEFAULT_BRANCH`; never ask |
| `audit-gate` | `/frg:specify` 0.4; `/frg:research` Phase 1 step 10 | Audit due: STOP 8 |
| `spec-type` | `/frg:specify` Phase 1.6 | An unsure spec type: choose, record |
| `ticket` | `.claude/storage-rules.md` → "Feature Directories"; `/frg:research` Phase 1 step 6 | Several ticket keys: `blocked (user gate ticket)` |
| `scope` | `.claude/storage-rules.md` → "Feature Size"; `/frg:research` Phase 4 Size Check; `/frg:specify` Phase 4 Size Check | A size signal fires: `blocked (user gate scope)` |
| `small-change` | `_specify-checks.md` → "Small Change" | Signal holds: `blocked (user gate small-change)` |
| `existing-spec` | `/frg:research` Phase 1 step 7 | Return `blocked (existing spec …)` |
| `jira-site` | `/frg:research` Phase 1 step 8 | Several Jira sites, no `JIRA_SITE`: proceed without the issue |
| `clarify` | `_specify-checks.md` → "Decision Points"; `_plan-checks.md` → "Open Decisions" | Sources of truth first, else the recommended option |
| `specify` | `_approval.md` → "Conductor Mode" (`/frg:specify` Phase 5) | Never self-approved: the user answers the items |
| `plan` | `_approval.md` → "Conductor Mode" (`/frg:plan` Phase 3) | Never self-approved: the user answers the items. A name that `/frg:breakdown` adds is no new plan; its run report lists it |
| `pr` | "Pull Requests" below; the closing prompt (`/frg:conduct` → "Reference Prompts") | Always `blocked (user gate pr)`; the conductor asks or, with `PR_APPROVAL` `auto`, opens |
| `breakdown` | `/frg:breakdown` Phase 5 HARD GATE | Self-approval ("Self-Approval at a HARD GATE") |
| `task-review` | `_implement-pipeline.md` → "Code Review" | "Address now" for every Critical and Warning |
| `checkpoint` | `_multi-task-continuation.md` review checkpoint; `/frg:implement` 1.1.1 item 7 (first task of a run) | "Continue" |
| `context` | `_multi-task-continuation.md` context health | Never pauses |
| `recovery` | `_recovery.md` 0.3 | "Resume" its own marker on its own branch; files nobody claimed: the user is asked; else `blocked` |
| `intent` | `_intent-check.md` → "Handling the Result" (`/frg:verify` Phase 3.5) | Unanswered DIRECT surfaces: STOP 1, `blocked (intent: …)` |
| `bugs` | `/frg:verify` 9.3 | "Yes": file every Critical issue (Warnings go to `## For the register`); fix no product code |
| `fix-scope` | `/frg:fix` 1.3 | STOP 1: `blocked`, recommend `/frg:research` |
| `fix` | `/frg:fix` 2.4 HARD GATE; `_fix-change.md` (a change spec) | Self-confirm on evidence; else STOP 6 |
| `commit` | `_source-repo.md` → "Squash" (`/frg:finalize`, `/frg:fix`, wrapper mode) | Use the proposed message |
| `research-save` | `/frg:research` Phase 5 | Save without asking |

## Self-Approval at a HARD GATE

The breakdown's HARD GATE self-approves only after its independent gate (`_independent-gate.md`):
- The gate must run. When its checklist says `**Gate**: off` (or the file is missing), the point is interactive: stop as at a point kept interactive. A breakdown-gate that `_independent-gate.md` skips for a structural spec is not off: the runner checks itself that every copy the plan lists and every Reuse Map row lands in a task, records that in its run report, and self-approves.
- The gate's loop ends with no open Critical. A Critical the author `rejected` stays open unless the fresh re-check reviewer (`_independent-gate.md` → "Loop" step 1) accepts the rejection. A Critical still open after the loop, or a finding that Loop step 2 or 5 sends to the HARD GATE as open, is STOP 6 (the conductor parks the spec).
- Then set the artifact's `**Status**: Approved` (the breakdown: in `tasks/README.md`, with the Edit tool, committed with the breakdown; its task files stay Pending), add `Self-approved (autonomous mode, <date>): <checks performed>; gate <gate> C<n> W<n> N<n>, open Critical: none` under the header, and continue.

An artifact that the user never saw is approved on evidence, not on trust: the gate is what makes self-approval acceptable.

## What Every Runner Follows

- **Run the skill**: a phase runner invokes the Forge command its prompt names (Skill tool) and runs it to completion, applying "When It Applies" and, at each interactive point, the text at the place the index names. It launches the command's specialist agents itself.
- **Nested agents in the foreground**: launch every agent without `run_in_background`, so its report comes back as the tool result; parallel agents are several Agent calls in one message. A check that may outlast the Bash timeout gets a longer `timeout`. Before you hand back, no background command of yours still runs: Claude Code stops it at the hand-back and its result is lost. Wait for one with a short foreground command (`sleep 90`, again until its notification has come), never with a loop or a background timer. `.claude/hooks/forge/nested-wait-guard.py` refuses an agent launched in the background, and a hand-back while something is pending.
- **Check output stays out of context**: run every check (type check, lint, tests, build) through `scripts/forge/gate.sh <name> -- <command>`; read the log only with a targeted search, to diagnose a failure.
- **Searches on the light model**: launch read-only codebase searches as `subagent_type: Explore` with the Agent tool's `model` set to `MODEL_LIGHT` of `.claude/project-config.json` (missing = `haiku`). A long file you only need to locate something in: the same. What the command tells you to read, and what you review or change, you read yourself.
- **Reading budget**: read each file once per run, and only the part you need (`offset`/`limit`, a heading, `grep`) unless you need all of it; re-read it only when it changed since. A Bash command whose output may run past ~50 lines (other than the checks, which go through `gate.sh`) writes to a file that you read with `tail` or `grep`.
- **Permission denied** (by the user, a hook or the permission mode): stop that action. No other way around it; revert what you did only to get around it, and return `status: blocked (permission denied: <the exact action>)`.
- **Claims**: a file and line, a count, "unused", "no test covers it" or how a tool behaves, from an agent or your own memory, goes into a report, a verdict or `MEMORY.md` only after you checked it with one search or run.
- **Repeated repairs**: a repair of the same failed item relaunches the specialist one `effort` level above its definition (`medium` → `high` → `xhigh`; never `max`).
- **Session state**: a runner skips the commands' steps that write or reset `.claude/session-state.md` (reading it is fine): parallel runners would overwrite each other's snapshot. The conductor's ledger is the resume source.
- **Commits**: where you stage yourself, stage by explicit path, never `git add -A` or `.` (`_source-repo.md`'s `stage` excepted): another runner may be writing in the same tree. Commit your run report before you return (with the phase's own commit, or alone as `[WIP] Docs: <feature> — <phase> run report`), so the tree is clean. The closing runner, when HEAD is `/frg:finalize`'s squash and `git branch -r --contains HEAD` is empty, folds it into the squash commit instead (`git commit --amend --no-edit`; wrapper mode: the wrapper repo's commit, the one holding `specs/`), so the branch stays one commit, and puts the sha after the amend in `artifacts:`. Otherwise it commits the report as `[WIP]`, says so in the run report, and gives finalize's intended squash subject as the title. Commit every `specs/<KEY|NNN>-*/gates/*` file you wrote (the `scripts/forge/` checks write them too), and `specs/<KEY|NNN>-*/history.md` when you wrote to it, with your phase's commit. A research runner commits only its `research-report.md`, alone, on the spec branch it created.
- **Write refused**: when the harness refuses a runner's Write of `summary.md` (or another report), return its full content with `status: blocked (write refused: <path>)`; the conductor saves it verbatim, commits it, and resumes the runner.
- **Open items**: a finding the unit does not fix (deferred Warning or one whose fix was reverted, a real defect in code outside the change, recorded-only finding, follow-up) goes under `## For the register` in the run report, one line each with its severity. `/frg:finalize` checks them all at the end.

**Run report**: `specs/<KEY|NNN>-*/runs/<phase>[-task-NNN | -W<n> | -<n>].md` (`-<n>`: a `fix`, the next free number) (a research runner: the research report itself). It covers what was done, the gate details, the review findings with their dispositions, the self-approval notes, and one line `binding: <keys of .claude/quality-profile.json the phase read; "(unset)" after a key that fell back> | none`.

**Result block** — the runner's entire final message, at most 11 lines:
```
phase: <phase>[ task NNN | wave W<n>]
spec: <specs/<KEY|NNN>-slug>
status: done | blocked (<reason>) | failed
artifacts: <paths created or changed; the last commit's short sha>
gates: <name=exit (counts)>, …[; quality: <the line of escapes.md, closing only>]
decisions logged: <n> in <file> | none
blockers: <one line each, with its STOP number, finding id, or severity and location; past the line cap, Criticals first, then "+<n> more: <report path>"> | none
duration: <h:mm>
nested: all completed (<n>) | none | pending <ids> (a STOP only)
next: <exact next command>
follow-ups: "<request>"; … (the other requests of a split, point `scope`) | none
```
- `duration` is the runner's own wall time (`date -u` at its start and before it returns).
- `nested` says how many agents it launched and that all of them completed and no background command of its own still runs. A block without it is unverified: the conductor runs the pre-wave check before it starts anything in that tree. Only a STOP returns while nested work is pending: `status: blocked`, the STOP number on `blockers:` and `nested: pending <every pending id>`; every other return (`done`, `blocked (user gate …)`, `blocked (write refused …)`) comes after that work has ended.
- The breakdown-gate runs inside `/frg:breakdown`; the spec-gate and the plan-gate run in their own phase runner (`_independent-gate.md` → "When It Runs"). Their reviewers return the gate's own lines, and the runner that ran the gate puts each `**Gate**:` line in its run report and `<gate> C<n> W<n> N<n>` in `gates:`.
- `follow-ups` holds only the other requests of a split, each written as the user will start it; open items go under `## For the register`.
- What reaches the user (a user-gate summary, a `blockers:` line, a STOP report) is in words: `CLAUDE.md` → "Talking to the User".

## Rebase Runner

Launched by the conductor when its own rebase of the spec branch hit conflicts and was aborted (`/frg:conduct` → "Rebase Points"). No Forge command, never `/frg:fix`.
1. `git rebase <PUSH_REMOTE>/<DEFAULT_BRANCH>`; one already in progress (a dead runner's): continue it. Inputs that say "source repository" (wrapper mode): every git command here is `git -C "$SOURCE_ROOT"`, and the rebase goes onto the `<ref>` given.
2. Resolve each conflict so that both sides keep their intent: the spec's task, and the default branch's commits to that file. When they exclude each other: `git rebase --abort`, `blocked` (STOP 6) with the file and both sides.
3. Before the review (before the plan there is no code): the type check, lint, build and the tests of the conflicted files, through `gate.sh`. What the merge broke, the specialist agent of the file's layer repairs, committed as `[WIP] Rebase: <feature>`.

## Pull Requests

`MERGE_MODE` in `.claude/project-config.json` (missing = `local`):
- `local`: the closing runner ends after `/frg:finalize`; the user merges.
- `pr`: the closing runner stops after `/frg:finalize` and returns `blocked (user gate pr)` with a `## Pull request` section in its run report: the branch, the squash commit's subject (the title), the body path `specs/<KEY|NNN>-*/summary.md`, the review and verify outcome in one line each, its **Clean** line and the open items (both `/frg:finalize` Phase 4). After the user's yes, or unasked (`PR_APPROVAL`), a **pr-open** runner pushes the spec branch by name, without force (`git push -u <PUSH_REMOTE> <branch>`, remote default `origin`), and opens a pull request into `DEFAULT_BRANCH` (`gh pr create --base <DEFAULT_BRANCH> --head <branch> --title "<the squash commit's subject, or the user's title>" --body-file specs/<KEY|NNN>-*/summary.md`). Before the push it runs `gh pr list --head <branch> --state all`: when one exists it opens none and returns its URL and state. It writes no run report and commits nothing; the PR URL goes into `artifacts:`. Wrapper mode: this is the wrapper repository's pull request only; the user pushes the source branch (`_source-repo.md` → "Push").
- **`PR_APPROVAL`** (`ask` | `auto`; anything else = `ask`; no effect with `MERGE_MODE` `local`): with `auto` the conductor opens a clean feature's pull request without asking (`/frg:finalize` Phase 4, "Clean"); `DELIVERY_GATES` `all` wins over it.
- Only the user merges. An open pull request is never force-pushed and gets no new commit.
- **Update** (a rebase because the default branch moved, a fix after red CI, or fixes chosen after the pull request's review), run by a PR update runner after any `/frg:fix` runner landed its commits on the spec branch:
  1. `git fetch <PUSH_REMOTE>`; `git switch -c <branch>-r<n>` (the next free `n`); `git rebase -q <PUSH_REMOTE>/<DEFAULT_BRANCH>` when it moved (a conflict that is not mechanical: `blocked`).
  2. Squash to one commit with the original message: `git reset --soft $(git merge-base HEAD <PUSH_REMOTE>/<DEFAULT_BRANCH>)`, then `git commit -q -C <the old pull request's squashed commit>`.
  3. Re-run the checks `/frg:verify` ran (through `gate.sh`); a failure is `blocked`.
  4. `git push -u <PUSH_REMOTE> <branch>-r<n>`; `gh pr create` as above with `--head <branch>-r<n>`; `gh pr close <old> --comment "Superseded by #<new>"`.
- Branch names start with a prefix of `PUSH_BRANCH_PREFIXES` (space-separated; default `spec/ fix/ refactor/ chore/`).
- The push guard (`.claude/hooks/forge/push-guard.py`) denies other pushes, force pushes, tags, remote deletions, `gh pr merge`, `gh api` writes, settings and secret writes, and workflow dispatches. It stops accidents, is no security boundary and passes a command when it fails: the rules above bind whether or not it fires. A denial is final: no alias, other shell, interpreter, script or config edit around it; report the blocked action instead.
