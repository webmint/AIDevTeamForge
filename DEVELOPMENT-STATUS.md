# AIDevTeamForge — Development Status

## What This Is

A reusable spec-driven development template for Claude Code. Combines a structured intake flow (research → specify → plan → breakdown → execute → review → verify → finalize) with enforced quality gates, specialized agents, and automated hooks.

## What's Built

### Commands (19 commands in `.claude/commands/frg/`, run as `/frg:<name>` since 1.64.0; 15 shared partials and `release.md` in `.claude/commands/`)
- `setup-wizard.md` — Interactive project setup, auto-detects stack or interviews for greenfield; saves baselines for three-way merge on first run; detects DEFAULT_BRANCH; conditionally adds Chrome MCP based on AC_VERIFICATION setting
- `constitute.md` — Generates constitution from codebase analysis (existing) or interview (greenfield)
- `onboard.md` — Deep codebase scan for existing projects, generates comprehensive `docs/` via tech-writer agent
- `research.md` — Finds what exists for a request and decides nothing (1.56.0: no verdict, no recommended approach; a Definitions and Copies table with each concept's registered definition and copy count); investigates codebase and docs/ for related patterns, signal-based external research (Context7 first for libraries, WebSearch for comparisons), displays the full report in console and, on yes, saves it as `specs/<KEY|NNN>-*/research-report.md` on the spec branch; the report keeps the request (and a named issue's text) verbatim, and the next step is `/frg:specify specs/<directory>` (1.36.0; directory 1.39.0). 1.71.0: ticket and existing-spec checks before the issue is read, a Size Check after the report with one split option recommended (the base part now, the rest as one request), no Complexity Assessment
- `specify.md` — Creates feature specs with acceptance criteria; since 1.45.0 Phase 2 scans the decision points of `_specify-checks.md` and asks each open one in rounds of up to 4 questions; auto-creates `spec/NNN-short-desc` branch when on default branch; keeps the user's request verbatim (1.36.0): since 1.40.0 a new spec (`**Format**: 2`) has no Request section: the request stays in the feature's `research-report.md` or is copied to `history.md`, which also holds the user's answers; an older spec keeps its `## Request (verbatim)` section; since 1.57.0 Phase 1.6 offers a change spec (`**Type**: change`: no gates, no `/frg:plan`, no `/frg:breakdown`; `/frg:fix` builds it) when the small-change signal of `_specify-checks.md` holds
- `plan.md` — Technical plan between spec and breakdown (architecture, data model, contracts); signal-based research with tightened triggers (not-in-project qualifier); Context7 first for library docs; Phase 2.5 cross-references plan against spec ACs before presenting to user; since 1.41.0 every new plan has a Runtime section (write paths and time budget, `_plan-checks.md`); since 1.44.0 Phase 0 builds on a fresh `/frg:research` report, 1.7 asks the open design choices, and the plan header records the spec hash
- `breakdown.md` — Splits plan into sequential atomic tasks in individual files; generates cross-task contracts (Expects/Produces) and auto-places review checkpoints; references shared `_agent-assignment.md` for agent selection
- `implement.md` (`/frg:implement`, `execute-task.md` before 1.64.0) — 6-phase workflow: load context → pre-flight (contracts) → execute (agent → verify → code review) → complete & report → bookkeeping (memory + context + multi-task). Per-task code review reports findings to user. No per-task squash — WIP commits deferred to /frg:finalize. Since 1.67.0 its shared steps come from `_implement-pipeline.md`
- `review.md` — Expert code review: launches specialist agents (security-reviewer, performance-analyst, qa-engineer) on all changed files. Produces structured review report saved to `specs/[feature]/review.md`. No verdict — findings only
- `verify.md` — Validates all tasks against spec acceptance criteria; cross-task integration check (not full code review — done per-task); incorporates `/frg:review` findings if available; renders verdict (APPROVED/NEEDS WORK/REJECTED); Phase 9 presents issues with batch bug filing — does not invoke /frg:fix; Phase 3.5 intent check (1.36.0, `_intent-check.md`): a fresh auditor sees only the verbatim request, the code diff and the code, never the spec, and each surface the request describes that the change leaves as before is a question to the user
- `finalize.md` — Feature documentation via tech-writer + feature squash using `git merge-base`; closes `session-state.md` after the squash (1.34.0). Gate-checked: spec must be Complete. The last step before creating a PR
- `fix.md` — Lightweight bug-fix workflow, and since 1.57.0 the build step of a small change (`_fix-change.md`: a change spec from `/frg:specify`, or a change asked directly): diagnose → delegate to agent → verify → code review → test → doc update, with runtime-debugger, code-reviewer, qa-engineer, and tech-writer agents; accepts enriched bug file paths from `bugs/`; agent selection via shared `_agent-assignment.md`; since 1.67.0 the steps it shares with `/frg:implement` (checkpoint, verify with the affected tests, the full code review, repair agents) come from `_implement-pipeline.md`
- `report-bug.md` — Creates structured bug report files in `bugs/` for later fixing via `/frg:fix` or `/frg:specify`
- `/summarize` (merged into `/frg:finalize` Phase 1.4 in 1.38.0) and `/refactor` (removed in 1.62.0): their stubs were deleted in 1.64.0, and `update.sh` removes them from projects
- `refresh-docs.md` — Lightweight documentation refresh using git delta; invokes tech-writer in Refresh Mode on changed files only
- `security.md` — On-demand security review: targeted (file, directory, uncommitted changes) or full codebase (`--full`). Launches security-reviewer agent with constitution context. Module-based subagents for large codebases. Read-only
- `audit.md` — Standalone adversarial whole-codebase audit for periodic "second opinion" reviews. Launches code-reviewer + architect + qa-engineer + security-reviewer in adversarial mode with a structured Mislogic Hunt Checklist; reads recent `specs/*/review.md` for recurring-issue tracking. Anti-hallucination grounding via verbatim Evidence requirement + Phase 4 validation that re-reads cited files and discards ungrounded findings. Algorithmic-only cross-agent and recurring merging (no LLM similarity judgment). Writes dated reports to `audits/YYYY-MM-DD-audit.md`. Read-only, not auto-committed, NOT part of any workflow chain — invoke manually
- `review-pr.md` (1.32.0) — strict review of a pull request without a spec: code-reviewer constitution/architecture pass plus the `/frg:review` agents, a numbered criteria list from the linked issue's description and its reporter's comments (1.58.0: other comments are context, another developer's implementation comment is never a requirement, the PR description is the author's claim, the PR's author comes from the code host; open points go under "Open questions", outside the verdict); code host commands and issue tracker set by the developer in `project-config.json` (Question 11); PR head read from fetched refs, never the working tree; read-only, report in chat
- `conduct.md` (1.31.0) — autonomous delivery: the main session drives the spec cycle, one subagent per phase, reads only result blocks, keeps a local ledger; since 1.65.0 the setup wizard's default ("Conductor"), started by naming a task (the `conductor-start.py` note), a task run covers one spec and asks the user in the session (spec, plan, intent, the pull request before it opens), a roadmap run parks and continues, closing is `/frg:finalize` only and a `pr-open` runner opens the PR, then an independent `/frg:review-pr` runs in a separate session off the PR branch (`_review-after-pr.md`, `REVIEW_PR_AFTER_OPEN`); `disable-model-invocation: true`; since 1.37.0 the spec-gate and the plan-gate run in their own runner, `/summarize` is its own phase on haiku, and the wave runner runs on `MODEL_LIGHT` (missing = `haiku`)
- `decompose.md` (1.42.0) — a request too large for one feature into a tree of tickets (epic, tickets, subtasks, or children of an existing Jira epic or ticket), each slice vertical and ready for `/frg:research`; two fixed English templates; writes `decompositions/YYYY-MM-DD-<slug>.md` (not committed); with Jira, creates the issues and blocking links after the user's yes and resumes from the file; `disable-model-invocation: true`, not in the workflow chain; across several repositories with `RELATED_WORKSPACES` (1.43.0, `_decompose-parts.md`)
- `release.md` — Meta-command for the template repo itself: automates version bump, changelog, and documentation updates after making changes

Shared partials (`_`-prefixed, loaded on-demand by parent commands; hidden from the `/` menu and the model's skill listing by `disable-model-invocation` + `user-invocable: false` since 1.35.1):
- `_recovery.md` — Phase 0 crash recovery with deterministic hash-based rollback, shared by implement and fix
- `_context-maintenance.md` — Phase 5.2 session state and context health (implement)
- `_multi-task-continuation.md` — Phase 5.3 batch queue management (implement multi-task mode)
- `_tech-writer-onboarding.md` — Full onboarding scan instructions Section A (onboard)
- `_agent-assignment.md` — Shared file-layer→agent mapping table, referenced by breakdown and fix
- `_autonomous-mode.md` (1.31.0) — rules for conductor runners: the index of interactive points (since 1.68.0 each point's autonomous behaviour is the **Autonomous mode** line at its step), the breakdown's self-approval after a clean gate (the user approves specs and plans, 1.53.0), STOP conditions, runner rules, result block, pull requests
- `_intent-check.md` (1.36.0) — the Request record rules (where the request is kept: `research-report.md` and `history.md` for a Format 2 spec, the spec's Request section for an older one) and `/frg:verify`'s intent check: auditor prompt, DIRECT/BROADER handling, autonomous STOP 1 and resume with the user's answers
- `_independent-gate.md` (1.30.0) — fresh-context gate reviewer before the HARD GATE of specify (spec-gate), plan (plan-gate, three lenses) and breakdown (breakdown-gate); one fix loop on Criticals, open ones shown at the gate
- `_writing.md` (1.40.0) — shared writing rules for specs, plans, tasks and reports, read by the commands that write them
- `_plan-checks.md` (1.41.0) — what every new plan asks before it is written: the `/frg:research` report (1.44.0, Phase 0), open decisions (1.44.0, 1.7), Runtime, the CI-unrun tests check, Reuse wording (1.51.0) and Existing types (1.61.0); the plan gate pastes Runtime, Reuse wording and Existing types into the architect lens and CI-unrun tests into the QA lens, the breakdown-gate pastes Reuse wording and Existing types, and the implementer and code-reviewer prompts of `/frg:implement` and `/frg:fix` paste Existing types
- `_approval.md` (1.53.0) — how the user approves a spec or a plan, in both delivery modes: the items (reuse and copy choices from `check-canonical-sources.py --plan`, destructive behaviours, open decisions, each with a default; a copy item shows both options with their cost and takes its default from the axis of change; 2 or 3 statements), a reader's version with the whole substance in plain words, checked by `spec_lint.py reader`; the items are asked one at a time and the answers are the approval; in a `/frg:conduct` run the spec is parked until the user answers
- `_specify-checks.md` (1.45.0) — the decision points every spec asks before it is saved: eight categories, what settles a choice, the split with `/frg:plan` (what the user observes against the mechanism), stop by coverage, one number instead of a range; read by `/frg:specify` Phase 2 and Phase 4, not pasted into a gate
- `_test-rules.md` (1.46.0) — six rules a test can fail, reported by name: Purpose (the title names the criterion or the failure it guards), The real boundary (a criterion crossing an external boundary gets a test in a listed real form — dry run, test or dev instance, local protocol server, real client on a recorded response, the reader's own parser; never a stub of the project's wrapper; `/frg:breakdown` writes it as a done condition), Contract, not text, One per shape, not one per value, Not tests, Types from the source (1.59.0: mocks, fixtures and factory parameters typed from the generated or shared types, never an overlapping hand-written type; Critical on every scale); read by the `/frg:implement` implementer and task review and by the test-writing agents; yields to the constitution
- `_decompose-parts.md` (1.43.0) — `/frg:decompose` across the repositories `RELATED_WORKSPACES` lists: a look at each part's branch, a leaf per part per capability with its role prefix, an agreement leaf first and a check of the whole flow last, Next Steps by part; read only with two or more parts
- `_fix-change.md` (1.57.0) — `/frg:fix` for a small change: the steps that replace the bug steps (Now/After instead of a root cause, readings asked one at a time for a change asked directly, a change spec's criteria as After, no squash for a change spec: `/frg:finalize` squashes it)
- `_implement-pipeline.md` (1.67.0) — the steps `/frg:fix` and `/frg:implement` share: checkpoint with a clean start, WIP commits, the implementer rules pasted into the prompt, the reuse section, verify with self-repair, the code review (verdict by findings), the report block, memory
- `_source-repo.md` (1.67.0) — wrapper mode's source repository: clean start, the checkpoint as the recorded HEAD, a commit with every workspace `[WIP]` commit, scope, isolation, rollback with a named stash, the resume check, the squash; read by `/frg:fix`, `/frg:implement`, `/frg:finalize` and `_recovery.md`

Structural-quality layer (1.30.0): `/frg:research` Reuse or Extend; `/frg:specify` audit gate start line, Prior Art, spec type `feature | structural`; `/frg:plan` 1.4–1.6 (Migration, Reuse Map, seams, Copies and Hubs, open themes); `/frg:breakdown` `**Reuse**:` field; `/frg:implement` Reuse check, New exports and Copies review inputs; `/frg:fix` Class Sweep; `/frg:review` 4.5 Adoption Check and 4.6 Structural Check; `/frg:finalize` 1.5 escape analysis and 1.6 structural hand-off; `/frg:audit` `--since-last`, structural lens, themes, triage and learning step

### Agent Templates (16 files in `.claude/templates/agents/`)
Each has a `tools:` line (1.37.0), which applies when the agent is launched by its type.
Always included: `code-reviewer`, `qa-engineer`, `runtime-debugger`, `tech-writer`, `security-reviewer`
By project type: `frontend-engineer`, `backend-engineer`, `architect`, `mobile-engineer`
By detected stack: `db-engineer`, `devops-engineer`, `design-auditor`, `api-designer`, `performance-analyst`, `migration-engineer`
By config: `ac-verifier` (when `AC_VERIFICATION != "off"`)

Setup wizard decides which agents to generate based on detected stack and user preferences (including AC verification mode).

### Supporting Templates (in `.claude/templates/`)
- `CLAUDE.template.md` — Main project config (including Type Check Command and Lint Command fields), workflow commands, key rules (Always/Never lists), commit convention (format + attribution)
- `constitution.template.md` — Pre-populated universal rules + project-specific placeholders; `/frg:constitute` copies `[universal]` sections verbatim
- `settings.template.json` — PostToolUse type-checking hook + default permissions (Edit, Write, Bash, Agent, read tools, task tools, MCP tools)
- `spec.template.md` — Feature spec template with 10 sections
- `memory.template.md` — Persistent memory with universal categories
- `.claude/storage-rules.md` (moved out of `templates/` in 1.29.0; template-owned) — Full storage conventions for specs, tasks (with contracts and review checkpoint fields), bugs, docs, and the Memory Entry Rules

### Update System
- `update.sh` — Manifest-driven update script with 4 strategies: overwrite (template-owned), three-way merge via `git merge-file` (agents + CLAUDE.md), smart merge (JSON/text), copy-if-missing
- **Three-way merge**: stores baseline snapshots of substituted templates in `.claude/agents/.baseline/` and `.claude/.baseline/`. On update, computes diff (baseline → new template) and applies it to current file — preserves all project customizations while propagating template improvements
- **Placeholder validation**: after substitution, checks for remaining `{{...}}` patterns; skips file if found (prevents destroying agents with broken config values)
- `.claude/project-config.json` — Machine-readable config written by `/frg:setup-wizard`, stores all template variable values (including `TYPE_CHECK_COMMAND`, `LINT_COMMAND`, `COMMIT_ATTRIBUTION`, `MODEL_THINK`, `MODEL_DO`, `MODEL_VERIFY`) for `update.sh` placeholder substitution
- `.claude/template-manifest.json` — Defines file ownership categories and update strategies; self-updates (template-owned)
- One-time migration: extracts config from existing `CLAUDE.md` and agent files when `project-config.json` is missing. Config migrations (extraction, `AGENT_MODEL`, `DEFAULT_BRANCH`) edit a working copy written only after confirmation
- **Template checksums** (1.29.0): `.claude/template-checksums` records the sha256 of every template-owned file (`./update.sh --write-checksums`, last step of `/release`). Each file gets a status (ADD / UPDATE / UNCHANGED / LOCAL / UNKNOWN); LOCAL and UNKNOWN files are backed up to `.claude/.update-backup/<from>-to-<to>-<timestamp>/` before overwrite
- **Removed files** (1.64.0): the manifest's `removed` list (path, `removedBy`, `movedTo`). `update.sh` removes only listed files, once (only when the project's version is older than `removedBy`), an edited or unrecorded one after a backup, after the new files are copied; a pattern, `..`, an absolute path or a path another list keeps stops the update. For moved commands it also renames them in a wrapper install's `WRAPPER_MODE_SECTION` and in `quality-profile.json`'s `enforcementMap` paths, and lists the renamed commands at the end
- **Forge-owned namespaces** (1.29.0): Forge ships scripts only under `scripts/forge/` and hooks only under `.claude/hooks/forge/`; the rest of `scripts/` and `.claude/hooks/` is project-owned. Hook entries ship as `.claude/hooks/forge/settings-hooks.json` and are merged into `settings.json` per entry (`hookFragments` in the manifest)
- **Installer tests**: `tests/installer/test_install_update.sh`, `tests/scripts/test_gate.sh`, `tests/hooks/test_context_guard.py`, `tests/scripts/forge/` (repo-only)
- **Command size budget** (test in `tests/installer/test_install_update.sh`): a file in `.claude/commands/` or `.claude/commands/frg/` stays within 20,000 bytes: the Claude Code docs say that after a compaction only the first 5,000 tokens of an invoked command come back. Measured on 2.1.352 (2026-12-17) commands came back whole, so the budget is a margin for when the documented cap applies; what a compaction does lose (the parts a command read, the whole command when it was read with Read or the session was resumed first) the `CLAUDE.md` rule "After a Compaction" re-reads (1.66.0). The files already over it (`audit`, `setup-wizard`, `plan`, `conduct` since 1.64.0, `_autonomous-mode` from 1.65.0 to 1.68.0; `refactor` left the list in 1.62.0, `implement` and `fix` in 1.67.0, when their shared steps moved to `_implement-pipeline.md`, `_autonomous-mode` in 1.68.0, when each point's behaviour moved to its step) have ceilings at their 1.35.1 size and may not grow (1.64.0 raised them by the 4 bytes each `frg:` adds; 1.65.0 raised `conduct`, `_autonomous-mode` and `setup-wizard` to their measured sizes for the conductor-by-default work, recorded in the plan; 1.68.0 lowered `conduct` to 23,970 and raised `audit` by 139 bytes to 51,841 for the two "Prompts for Agents" lines at its agent launches); lower a ceiling when its file shrinks

### Forge Scripts and Hooks (1.29.0–1.35.0)
- `scripts/forge/gate.sh` — runs a check with its output in `.claude/.gate-logs/`, prints only the result and first errors; `-C <dir>` relative to the project root (1.34.0); machine-wide slots for heavy runs, `FORGE_GATE_SLOT_DIR` to share them across clones
- `.claude/hooks/forge/context-guard.py` — PostToolUse hook; wind-down at 75 %, stop at 85 % of `FORGE_CONTEXT_WINDOW`
- Quality scripts (1.30.0, Python 3.9+, stdlib): `quality_profile.py` (loader/validator of `.claude/quality-profile.json`; `init`, `validate`, `consumers`, `scopes`), `ratchet.py`, `count-tools.py`, `audit-gate.py`, `hub-files.py`, `new-exports.py`, `check-canonical-sources.py`, `check-enforcement-map.py`, `check-task-evidence.py`, `check-decision-records.py`. Unset or missing binding = the command's manual form (one line, exit 0); wrapper mode inspects the Source Root repository. Tests in `tests/scripts/forge/`
- Autonomous delivery (1.31.0): `.claude/hooks/forge/push-guard.py` (PreToolUse, G1–G7, active only with `DELIVERY_MODE: autonomous`), `scripts/forge/wave-preflight.py` (pre-wave check), `scripts/forge/spec-cost.py` + `model-prices.json` (tokens, cost, wall time per spec and phase; subagent runs attributed by their prompt's `Branch:` field since 1.35.0). Tests in `tests/hooks/` and `tests/scripts/forge/`
- Conductor start note (1.65.0): `.claude/hooks/forge/conductor-start.py` (SessionStart, no matcher, autonomous mode only, `FORGE_CONDUCTOR=0` opts a session out) tells the main session to follow `/frg:conduct` when the user asks for work; never blocks.
- Nested-wait guard (1.33.0): `.claude/hooks/forge/nested-wait-guard.py` (PreToolUse `SubagentHandback`, autonomous mode only) refuses a runner's hand-back while its launched work is pending; `scripts/forge/nested-pending.py` and `wave-preflight.py --runner` give the conductor the same check
- Task review guard (1.54.0): `scripts/forge/task-review.py` (record, repair, check, hash; a review record per task with the tree hash of the reviewed code) and `.claude/hooks/forge/task-review-guard.py` (PreToolUse Bash, both modes) refuse `/frg:implement`'s complete commit without a review of the final code; `check-task-evidence.py` requires the record
- Comment and document truth (1.55.0): `scripts/forge/comment-claims.py` (lists the comments, SQL `COMMENT ON` texts and Markdown paragraphs of the changed files that name a definition changed in another file; `--head` for a pull request) feeds `/frg:review` PHASE 4.7 and `/frg:review-pr` PHASE 2.5; `comment_lint.py` judges `COMMENT ON` text (C1-C3, C5) and adds C5 (process text about later tasks)
- `.claude/checklists/` (1.30.0, copy-if-missing, project-owned) — spec-gate, plan-gate, breakdown-gate, task-review, test-lens; `**Gate**: on | off`; grown by `/frg:finalize` and `/frg:audit` learning steps; field items added in 1.35.0 reach existing installs only by hand

### Other
- `README.md` — Full documentation with installation, workflow, pre-populated rules section
- `specs/` — Empty specs directory with .gitkeep
- `bugs/` — Empty bugs directory with .gitkeep (bug backlog for `/frg:report-bug` and `/frg:verify` triage)
- `.gitignore` lines — Forge's ignore lines (wip.md, session-state.md, backups, gate logs) added to the project's `.gitignore` (1.63.0); `research/` is no longer installed (legacy reports are still read)

### Wrapper Mode
- Setup wizard detects nested git repos at depth 1 and offers wrapper mode
- `SOURCE_ROOT` variable propagated through CLAUDE.md → all commands read it
- All commands scope source scanning to the Source Root path
- Git auto-commits apply to both repos — wrapper gets workflow commits, source repo gets per-task WIP commits squashed into one clean commit (`[TICKET-ID] - Description`) at `/frg:finalize` (or at `/frg:fix`'s final commit)
- `/frg:implement` Phase 3.3 verifies no Claude artifacts leak into the inner project
- `install.sh --wrapper` pre-configures the `.gitignore` entry for the inner folder
- CLAUDE.md template has conditional `{{WRAPPER_MODE_SECTION}}` (omitted for standalone)
- Memory template tracks `{{WORKSPACE_MODE}}` (standalone/wrapper) and `{{SOURCE_ROOT}}`

## Key Design Decisions

1. **User's workflow is primary** — spec-kit ideas adapted to serve hard gates + agents, not replace them
2. **Hard gates at every phase transition** — spec, plan, breakdown all require explicit user approval
3. **Per-feature storage** — everything in `specs/NNN-feature-name/` with tasks as individual numbered files in `tasks/` subfolder
4. **Sequential numbering** — features: 001, 002...; tasks within feature: 001, 002...
5. **All agents as templates, wizard selects** — 14 templates, setup wizard conditionally generates based on project
6. **Universal constitution rules pre-populated** — SOLID, DRY, KISS, error handling, code quality, workflow rules all built-in; `/frg:constitute` preserves these `[universal]` sections verbatim and only populates `[project-specific]` sections
7. **Two-layer documentation** — implementing agents write a doc comment only on exported or public API whose name and types do not say it all (1.38.0); code-reviewer checks comments per task (TR-27, TR-28); tech-writer generates feature-level docs in `docs/` at `/frg:finalize` time (once per feature, not per task). `/frg:fix` runs tech-writer per command. `/frg:refresh-docs` catches stale docs via git delta
8. **Greenfield support** — all commands work for empty/new projects
9. **Check before build** — must search codebase for existing utilities before creating new ones
10. **Onboarding for existing projects** — `/frg:onboard` generates comprehensive docs as the knowledge base for all agents
11. **Wrapper mode for client-invisible AI** — template wraps around existing project folder; zero Claude traces in the client's repo
12. **Cross-task contracts prevent silent drift** — each task declares Expects/Produces; preconditions catch upstream semantic errors before they compound, postconditions verify the task delivered what downstream tasks need
13. **Configurable AI attribution** — commits default to no Claude/AI mention; opt-in via setup wizard. Rule stored in CLAUDE.md and enforced by all commit-creating commands
14. **Tiered agent models** — agents use 3 model tiers: Think (opus — architect, api-designer, security-reviewer), Do (sonnet — implementation agents), Verify (sonnet — review/test agents). Configurable via setup wizard (`MODEL_THINK`, `MODEL_DO`, `MODEL_VERIFY` in project-config.json)
15. **Three-way merge for updates** — `update.sh` uses `git merge-file` with baselines to apply only template diffs, preserving all project customizations (wizard-added items, custom sections, manual edits)
16. **AC verification is opt-in and project-conditional** — setup wizard asks if AC should be verified via browser (Chrome MCP), API calls, or code reading. Chrome MCP only installed for auto/browser-only projects. `/frg:verify` Phase 2 launches the ac-verifier agent when enabled, with graceful fallback to code reading
17. **Per-task code review, integration check at epic level** — code-reviewer runs after each `/frg:implement` task (findings reported to user: address/continue/stop). `/frg:verify` does cross-task integration check only — not full code review. `/frg:fix` also reports review findings to user (consistent across all commands)
18. **Language-agnostic agent templates** — type safety rules use `{{TYPE_SAFETY_RULES}}` placeholder generated by setup wizard based on detected language. No hardcoded TypeScript-specific items. Agent templates use `Inline docs` not `JSDoc`
19. **Pipeline vs standalone command lifecycle** — pipeline commands (implement) defer squash and feature docs to the pipeline end (/frg:finalize). Standalone commands (fix) are self-contained — handle their own squash, docs, and cleanup. Different lifecycle patterns, both correct for their context
20. **Waves and a batch gate instead of a full build per task** (1.29.0) — `/frg:breakdown` groups tasks into waves of 2–4; in a batch each task keeps type check, lint and affected tests, and the full build plus the full test suite run once per wave. A failed batch gate puts the covered tasks back to In Progress
21. **Consolidation over minimal change** (1.29.0) — a copy is never the minimal change: a change that touches copied logic reuses or extracts the shared definition; agents record a Reuse check per new export and the code reviewer treats semantic duplicates as Critical; since 1.48.0 a followed neighbour pattern is recorded as `copied`, with its copy count found by search when ratchets are unset, and a task that changes the canonical sources registry runs its check; since 1.49.0 the breakdown-gate counts the copies a task tells the implementer to make (a third copy without a shared definition is Critical, fixed by a seam task and a "Copies and Hubs" row); since 1.50.0 `/frg:research` names a block the feature would copy a third time, with its count, as a "Reuse or Extend" row (since 1.56.0 a "Definitions and Copies" row without advice, which `/frg:plan` carries into its Reuse Map); since 1.51.0 the plan-gate and the breakdown-gate count the copies behind a reuse decision worded as a copy ("the pattern of X", "like X"), listed by `spec_lint.py reuse`, and `/frg:review`'s adoption check reads every registry concept against the spec's diff (a changed line that uses a local copy is a bypass in the spec); a registry row may carry a Forbidden form (`re:` patterns) that `check-canonical-sources.py --forbidden` greps for, written from a found bypass
22. **Field changes from a testbed project** (1.29.0) — 1.29.0 is the first of three releases (1.29 foundation and fixes, 1.30 independent gates and structural quality, 1.31 opt-in autonomous delivery) that upstream generic harness changes proven in a real project; project-specific parts stay out
23. **Independent gates before user approval** (1.30.0) — the author never reviews its own artifact: a fresh agent (a different model where possible; since 1.37.0 the breakdown-gate on sonnet and the plan-gate architect lens on `MODEL_ARCHITECT_LENS`) works to a project-owned checklist before each HARD GATE; the user still approves. Checklists learn from escapes (`/frg:finalize`) and audit root causes (`/frg:audit`)
24. **One project binding, manual form when unset** (1.30.0) — every project-specific value of the structural mechanisms lives in `.claude/quality-profile.json`; commands and scripts name concepts only, and an empty key runs the same step by hand, so the mechanisms install on any stack and grow with the project
25. **Audit gate on by default** (1.30.0) — an audit is due after every 3 finished features, while patterns are still cheap to fix; the user may start a spec anyway with a recorded reason. The issue tracker is optional
26. **Autonomy is earned per gate** (1.31.0) — interactive delivery was the default until 1.65.0, when the wizard's default became the conductor (a missing `DELIVERY_MODE` still means interactive); `/frg:conduct` self-approves a breakdown only after its independent gate ran clean, and keeps the user for spec and plan approval (1.53.0: `_approval.md`, a reader's version and items answered one at a time), STOP conditions and merges. The push guard is the safety net that makes this acceptable
27. **A thin conductor** (1.31.0) — the main session never reads sources or artifacts; one subagent per phase, result blocks only, a local ledger that is never committed (it would otherwise land in squashes and open pull requests)
28. **Hosts and trackers are configuration, not code** (1.32.0) — `/frg:review-pr` and `/frg:research` name no host or tracker in their steps: the developer supplies the PR commands (presets for GitHub and GitLab) and the tracker (`jira` via a named MCP server, `github`, `none`); an unset key stops the command or skips the step and says so, never falls back to a guess
29. **A runner rule that failed as text becomes a hook** (1.33.0) — "wait for nested agents" was written down and still broken in field use; the nested-wait guard checks it from the runner's own transcript, fails open, and leaves the real STOP and a loop guard as exits

### Onboarding System (`/frg:onboard`)
- Runs after `/frg:constitute` for existing projects — uses constitution + CLAUDE.md + memory as input
- Delegates ALL scanning and documentation to the tech-writer agent in onboarding mode
- Context-safe scanning via size-based strategies:
  - < 50 files: single agent, direct scan
  - 50-200 files: one subagent per module, parallel
  - 200-1000 files: one subagent per module, as 50-200
  - 1000+ files: sample-based (entry points + types + 2-3 representative files per module)
- Smart extraction: types read fully, implementation files read signatures only, tests read names only
- Fixed-size output contract: each subagent returns max 50 lines per module
- Generates: `docs/overview.md`, `docs/architecture.md`, `docs/features/*.md`, `docs/api/*.md`
- Enriches memory with module boundaries, dependency warnings, and complexity areas
- Docs serve as the primary knowledge base, consumed by `/frg:specify` and flowed to agents through the spec → breakdown → task reference chain

### Context Maintenance (Phase 5.2)
- `/frg:implement` includes Phase 5.2: Context Maintenance after each task
- Writes a fixed-size (~40 line) sliding window to `.claude/session-state.md` with current progress, recent decisions, and modified files
- Three-tier context health check: light (no action), moderate (optional /compact), heavy (strongly recommend /compact)
- Session state is gitignored — it's a runtime artifact, not project state
- CLAUDE.template.md updated with rule 13 (session state) and Session Continuity section

### Crash Recovery (Phase 0 + WIP Checkpoints)
- `/frg:implement` and `/frg:fix` create a WIP marker (`.claude/wip.md`) and git checkpoint commits during execution
- Phase 0: Recovery Check (shared via `_recovery.md`) detects interrupted sessions and offers 4 options: resume, rollback+retry, rollback+skip, keep manual. WIP markers include a `Command` field (implement/fix; an old `execute-task` marker recovers as implement, an old refactor marker as a fix) to prevent cross-command recovery confusion. Resume restarts the recorded phase, which is recorded when it starts (1.63.0)
- Git `[WIP]` commits preserve partial work at each phase. For implement: WIP commits accumulate across tasks and are squashed by `/frg:finalize` using `git merge-base`. For fix: squashed per-command (with pre-squash safety check — skips if commits already pushed), except a change spec's `/frg:fix`, whose commits `/frg:finalize` squashes
- All workflow commits use scoped `git add` (specific files only, never `git add -A`) to prevent accidentally committing secrets or unwanted files
- `wip.md` is gitignored — only exists during active task execution
- In wrapper mode, WIP marker includes `## Source Repo Checkpoint` section; Phase 0 recovery also rolls back source repo WIP commits

## What's Left / Potential Enhancements

- Test the full flow end-to-end on an actual project
- The `docs/` folder structure might need adjustment per project type
- Consider adding a `/commit` command that summarizes changes
- Consider a `/status` command to show current feature progress
- The setup wizard could detect more frameworks/tools
- ~~Agent templates use `{{PLACEHOLDER}}` variables — wizard must replace all of them~~ **FIXED: `update.sh` now applies placeholder substitution using `.claude/project-config.json`**
- ~~`constitution.md` stub generation (step 3.5 in wizard) — template content TBD~~ **FIXED: wizard copies template with resolved headers, preserves sentinel strings**
- ~~`/clarify` command overlap with `/frg:specify`~~ **RESOLVED: `/clarify` removed, clarification absorbed into `/frg:specify` Phase 2**
- Consider spec validation agents (R1 from competitive analysis) — plan-spec cross-reference already added, spec validation is lower priority with per-task code review as safety net
- ~~Consider if tech-writer should also update inline code docs (JSDoc/docstrings) or just `docs/` folder~~ **DECIDED: both. Tech-writer updates inline docs (JSDoc/docstrings) AND `docs/` folder.** Superseded in 1.38.0: the tech-writer adds no doc comments and only corrects one the change made wrong.
