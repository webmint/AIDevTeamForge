# AIDevTeamForge: Development Status

## What this is

A template for Claude Code that carries a task from request to merged code: normally with one plan page (`light`), or on the full path: research, specify, plan, breakdown, implement, review, verify, finalize. You approve before code is written. Independent reviewers, agents and machine checks keep each step honest. How it works is in [`docs/`](docs/README.md); this page only lists what the template holds.

## What the template holds

### Commands (21 in `.claude/commands/frg/`, run as `/frg:<name>`)
- `setup-wizard` sets up a project: detects the stack or interviews you, writes the config, agents and hooks.
- `constitute` writes the project constitution, from the code or from an interview.
- `onboard` scans an existing codebase and writes `docs/` through the tech-writer agent.
- `light` is the normal way of a task: one plan page, built in the same session or a second one, the whole final review.
- `research` finds what already exists for a request and which points such work leaves open; it decides nothing.
- `specify` writes the feature spec with acceptance criteria and asks the open decisions.
- `plan` writes the technical plan from the spec.
- `breakdown` splits the plan into small tasks, grouped in waves.
- `implement` builds the tasks with the assigned agents, one review per task.
- `review` is the expert review of a finished feature.
- `verify` checks every acceptance criterion and the integration of the tasks.
- `finalize` closes a feature: stops when code changed after the verify, squashes commits, writes feature docs, records what to learn.
- `fix` repairs a bug without a plan.
- `review-pr` reviews a pull request or a local range of commits, without a spec.
- `security` is a security review.
- `audit` is the adversarial audit of the codebase and keeps a findings register.
- `decompose` divides a large intent into parts, each a feature of its own, shows each ticket for approval, and creates them as Jira or GitHub issues.
- `evaluate` sizes the tickets of a backlog before anyone starts them and names what is unclear.
- `conduct` is autonomous delivery: one subagent per phase, run by the user.
- `refresh-docs` updates the docs that went stale since the last change.
- `report-bug` saves a bug for later in `bugs/`.

### Shared parts (42 files `_*.md` in `.claude/commands/`, never run by hand)
- `_agent-assignment` maps a task's files to an agent.
- `_approval` shows the reader's version of a spec or plan and takes the answers one at a time.
- `_autonomous-mode` holds the rules for conductor runs.
- `_code-review` is the code review `fix` and `implement` share, and the repair of its findings.
- `_door` says which way a request for work takes, also when its ticket has a directory already; `_light-plan` holds the form and the check of the light plan, `_light-close` its closing and report.
- `_context-maintenance` writes the session state after a task.
- `_decompose-parts` splits one intent across several repositories; `_decompose-earlier` looks for finished features and open tickets on the same matter; `_decompose-tracker` creates the issues in Jira or GitHub, `_decompose-file` is the form of its file, `_decompose-reader` is what the independent reader checks in a tree.
- `_ticket-form` is the form of a ticket, for `decompose` and for the `ticket.md` of an unclear request.
- `_final-review` holds the phases of the final review for `review` and the light path.
- `_fix-change` holds the steps `fix` uses when a finding asks for different behaviour.
- `_fix-findings` holds the steps `fix` uses for several findings in one run, `_fix-docs` its documentation step, and `_fix-handover` how an approved diagnosis is built in a new session.
- `_implement-pipeline` holds the steps `fix` and `implement` share.
- `_independent-gate` runs the fresh-context review before a gate.
- `_intent-check` compares a change with the user's request.
- `_multi-task-continuation` runs the next task of a wave.
- `_plan-checks` and `_plan-templates` hold what a plan asks and the documents it writes; `_scout` says how the code is read for a request, `_task-forming` how the task is formed with the user, `_research-report` holds the form of the report.
- `_recovery` detects an interrupted session and offers to resume or roll back.
- `_review-pr-config` holds the pull request and issue tracker keys and presets.
- `_review-pr-verdict` holds its bug pass, the verification of its findings, the severities and the verdict.
- `_review-after-pr` runs the independent `review-pr` on a finished feature, before anything is pushed; after the pull request opens only when the keys say so.
- `_review-report` is the form of `review.md` and says which findings are fixed at once.
- `_second-pass` says what a second `review` or `verify` looks at again.
- `_serious-defect` says when a defect that no criterion forbids is asked, and how.
- `_source-repo` holds the extra steps in wrapper mode.
- `_specify-checks` holds what every spec asks before it is saved.
- `_project-docs` is the one structure of every document under `docs/`, where it goes, and how to write in it.
- `_docs-run` is how several agents write documents in one run, and how such a run is continued.
- `_test-rules` states what a test must prove.
- `_verify-issues` presents the issues of a failed `verify` and files the bugs.
- `_writing` holds the rules for documents a person can read.

`release.md` in `.claude/commands/` is for this repository only.

### Agents (16 templates in `.claude/templates/agents/`; the wizard creates the ones a project needs)
- Always: `code-reviewer`, `qa-engineer`, `runtime-debugger`, `tech-writer`, `security-reviewer`.
- By project type: `frontend-engineer`, `backend-engineer`, `architect`, `mobile-engineer`.
- By detected stack: `db-engineer`, `devops-engineer`, `design-auditor`, `api-designer`, `performance-analyst`, `migration-engineer`.
- By setting: `ac-verifier`, when acceptance-criteria verification is not off.

Forge's own agents (`.claude/agents/`, replaced by an update, not tailored by the wizard):
- `runner` runs a whole command for `/frg:conduct`.
- `spec-reviewer` reviews the spec and the breakdown at their gates.
- `scout` reads the code for `/frg:light` and `/frg:research` before anything is planned.

Models and effort: [docs/agents.md](docs/agents.md), section "Model tiers".

### Other templates
- `.claude/templates/CLAUDE.template.md`: the project's own facts.
- `.claude/rules/forge.md`: Forge's rules, the same in every project; installed as it is. This repository's own `.claude/settings.json` (never installed) keeps it out of sessions that work on Forge.
- `.claude/templates/constitution.template.md`: universal rules plus project placeholders.
- `.claude/templates/memory.template.md`: the lessons file.
- `.claude/templates/settings.template.json`: default permissions.
- `.claude/storage-rules.md`: where every file is saved, and the memory entry rules.

### Scripts (`scripts/forge/`) and the helper in `tools/`
- `gate.sh` runs a check and keeps its output out of the agent's context.
- `rules-for.py` picks the constitution's sections and the rules of the area documents for a set of files; `rules-arrived.py` shows from a transcript whether an agent got them. `rules-for.py check` looks at the form of the rules in a constitution with `**Format**: 2`; `rules-for.py scope` adds `Applies to:` lines and nothing else.
- `light-step.py` writes the rules for a light task's files and compares the changed files with the plan as it was approved; the squash asks it whether the final review and the checks cover the code, for a fix whether the checks do.
- `session-tier.py` compares the session's model and effort with what planning needs, stops a planning command below it until the user has answered, and recommends a session for the build.
- `code-state.py` names what changed in the code since a review or verify report.
- `quality_profile.py` loads and validates `.claude/quality-profile.json`; `git_read.py` is the one way the scripts read git.
- Checks of specs and plans: `spec_lint.py`, `spec_paths.py`, `spec_refs.py`, `verify_citations.py`; of a breakdown: `check-breakdown.py`.
- Code quality: `ratchet.py`, `count-tools.py`, `hub-files.py`, `new-exports.py`, `check-canonical-sources.py`, `check-enforcement-map.py`, `check-decision-records.py`.
- Comments and documents: `comment_lint.py`, `comment-claims.py`.
- Reviews and evidence: `task-review.py` records the code review of a task or a fix, `check-task-evidence.py` asks for it at the end of a feature.
- Project documents: `project-docs.py` finds the document that covers a file, says where a new one goes, lists deleted ones, checks and stamps documents, and compares their confirmed business rules with the words the user approved; `rule_text.py` reads the sentences for it.
- Work commits: `wip-commits.py` rolls an interrupted run back and squashes a run's or a feature's commits, in both repositories of a wrapper project; a light task or a fix without its review and checks is refused.
- Pull requests: `pr-tree.py` checks a pull request's head or a local branch out into a temporary directory for its review; `review-request.py` prints the user's words and answers, the business rules agreed for the change and the documents read in their old form for the independent one.
- Sizing: `delivered-sizes.py` lists the finished tickets with what each one delivered.
- Tickets: `decomposition.py` checks the form of a decomposition file and binds the user's approval of each ticket to its text, also of the `ticket.md` of an unclear request, without which `light-step.py` gives no rules.
- Audit: `audit-gate.py`, `audit-register.py`.
- Autonomous mode: `wave-preflight.py`, `nested-pending.py`.
- Cost: `spec-cost.py`, with `model-prices.json`.
- `agents-md.py` names the `AGENTS.md` files that no session reads beside a `CLAUDE.md`, with what loads each.
- `tools/claude-version.sh` names a Claude Code older than Forge supports; `install.sh` and `update.sh` call it.
- `tools/mcp_answers.py` starts an MCP server once for a release and checks that it answers with the tools Forge uses.
- `tools/merge_checklists.py` is called by `update.sh` to bring gate checklists up to the template.
- `tools/merge_derived.py` merges agents and `CLAUDE.md`, `tools/move_forge_rules.py` takes Forge's rules out of an older project's `CLAUDE.md`, and `tools/finish_update.py` writes what an update leaves to a person; all are called by `update.sh`.

### Hooks (`.claude/hooks/forge/`)
- `context-guard.py` has the session write its state into files from 212k tokens on (85 % of a 250k window) when a compaction window is set; without one, or with compaction switched off, it warns at 187k and stops at 212k.
- `task-review-guard.py` refuses a task's completing commit without a review of its final code, and a light task's commit of code before the user's yes.
- `push-guard.py` limits pushes in autonomous mode; when it fails there, the command is refused.
- `nested-wait-guard.py`, the hand-back guard, refuses an agent that a runner starts in the background, and a runner's hand-back while an agent or a background command of its own runs; a command that only waits does not count.
- `runner-guard.py` refuses a runner's edits of source files, and everybody's in a light task without the user's yes.
- `session-model.py` writes the model and the effort Claude Code reports down for `session-tier.py`; it refuses nothing.
- `conductor-start.py` tells an autonomous session to follow `/frg:conduct`.
- `rules-inject.py` gives writing and reviewing agents the rules of the constitution and of the area documents for their files when they start.
- `rules-check.py` warns at session start when `.claude/rules/forge.md` is missing or empty; after a compaction it tells a light task to read its page and rules again.
- `forge_config.py` reads the project config for the others, `light_task.py` the page of the light task under way, and `own_agent.py` finds a project's own agent with the name of one of Forge's; they are no hooks.
- `run-hook.sh` starts these hooks, except the push guard and the parts of the rules delivery that run when an agent starts or ends, and says once when one of them does not work; it is no hook.
- `settings-hooks.json` lists the hook entries merged into `settings.json`.

### Checklists (`.claude/checklists/`, project-owned)
`spec-gate`, `plan-gate`, `breakdown-gate`, `task-review`, `test-lens`. On update an item still in the template's words is updated, new items are added, and an item the project wrote or changed is never touched.

## The update system

`update.sh` is manifest-driven: Forge-owned files are replaced, agents and `CLAUDE.md` are merged three ways from the text Forge shipped, and where both sides changed a place the project's text stays and the pair is put to the user, project files are never touched, and a file listed in `.claude/forge-local-edits` is merged instead of replaced. Every change is shown before it is made, and a file with local edits is backed up first. Details: [docs/install-update-files.md](docs/install-update-files.md), section "Updating with `update.sh`".

Three command files are over the 20,000-byte budget and may not grow: `audit`, `setup-wizard` and `conduct`. The ceilings are in `tests/installer/test_install_update.sh`.

## Design decisions that still hold

1. **The user's workflow is primary.** Hard gates and agents come first; borrowed ideas serve them.
2. **Every phase transition needs approval.** Spec, plan and breakdown are approved by the user; on the light path the one plan page; of a divided request each ticket by itself.
3. **One folder per feature.** Everything lives in `specs/<KEY|NNN>-name/`, tasks as numbered files.
4. **Agents are templates and the wizard picks them.** A project gets only the agents its stack needs.
5. **Universal rules are built in.** `/frg:constitute` keeps the universal sections verbatim and fills only the project-specific ones.
6. **Check before build.** Search for an existing definition before writing a new one; a copy is never the minimal change.
7. **Tasks declare contracts.** Each task states what it expects and produces, so drift is caught early.
8. **Independent gates before approval.** A fresh agent reviews each artifact against a project-owned checklist; checklists learn from escapes and audit findings.
9. **One project binding.** Every project-specific value of the structural checks lives in `.claude/quality-profile.json`; an empty key means the step runs by hand.
10. **Wrapper mode keeps the client's repository clean.** Forge lives around the project; no AI files reach it.
11. **AI attribution is opt-in.** Commits carry none unless the wizard turned it on.
12. **Three model tiers.** Think, Do and Verify are set in the wizard.
13. **Merges, not overwrites.** Updates apply only the template's changes to a project's edited files.
14. **Per-task review, integration check at the end.** On the full path the code reviewer runs after each task and `verify` checks the whole; a light task gets one code review of the whole change. The final review is one text for both paths.
15. **Waves and a batch gate.** The full build and tests run once per wave, not once per task.
16. **Hosts and trackers are configuration.** Commands name no host or tracker; an unset key stops the step and says so.
17. **Autonomy is earned per gate.** `conduct` self-approves a breakdown only after its independent gate ran clean; spec, plan and pull request stay with the user (a project may let a clean feature's pull request open unasked: `PR_APPROVAL`).
18. **A thin conductor.** The main session reads no sources; one subagent per phase, result blocks only, a local ledger that is never committed.
19. **A rule that fails as text becomes a hook.** The guards check from the transcript or the tree what an instruction could not make certain.
20. **Pipeline commands defer, standalone commands finish.** `implement` leaves squash and feature docs to `finalize`; `fix` does its own, but on a feature still being built it leaves the docs to `finalize`.
21. **The task is formed first, then the way is chosen.** Intent and what is costly to get wrong are the user's. The number of product files decides the way (`_door.md`, "The Scale"); no command holds a rule of its own.
22. **The user confirms business rules word for word.** A new one goes into the document of its area, marked `[confirmed]`; one that stands in `constitution.md` changes or ends there. Nothing else rewords either.

## Open list

- The latest releases are not yet compared with the earlier 1.59 on real features (recorded answers replayed through both).
- `/frg:light`: one finished run of nearly the released text ($45, 142 minutes, closed under a budget ceiling with open findings); the repairs that followed it have no finished run. Two reviewers who did not know the makers compared the results on that ticket: a short text of one page ($25, 105 minutes) came first, this command a close second, the delivered work of the full cycle third; no serious defect in any. On an earlier ticket the short text and an earlier long one were level. So for a well-described ticket the extra cost is not yet justified by better code; the trial project decides which parts stay. Limits: one run each, and the runs did not get identical answers. Four more finished runs used earlier drafts. Not tried live: light in a wrapper project, `/frg:decompose` creating GitHub issues, `/frg:evaluate` as a whole command.
- `/frg:review-pr` has a bug pass, a verification and severities by effect; `/frg:review`, `/frg:light` and `/frg:fix` do not yet. Also open there: starting the security agent only when it is relevant.
- The close of a fix ran live on small standalone projects, not in a wrapper project, with a blocking review or with several findings.
- Business rules of older projects stay in the constitution, in whatever form they were written. Moving them into the documents waits until the constitution has one form for a rule.
- The questions and the close of business rules ran live on the light path and in `/frg:fix`, not in `/frg:specify`, `/frg:finalize`, `/frg:onboard` and `/frg:constitute`.
- No end-to-end run of the whole flow is recorded for each project type.
