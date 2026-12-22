# CLAUDE.md

This file provides guidance to Claude Code when working with code in this repository.

## Project Overview

**Name**: {{PROJECT_NAME}}
**Type**: {{PROJECT_TYPE}}
**Framework**: {{FRAMEWORK}}
**Language**: {{LANGUAGE}}
**Build Tool**: {{BUILD_TOOL}}
**Build Command**: {{BUILD_COMMAND}}
**Type Check Command**: {{TYPE_CHECK_COMMAND}}
**Lint Command**: {{LINT_COMMAND}}
**Source Root**: {{SOURCE_ROOT}}

{{WRAPPER_MODE_SECTION}}

## Project Structure

{{PROJECT_STRUCTURE}}

## Development Commands

{{DEV_COMMANDS}}

## Architecture

**Pattern**: {{ARCHITECTURE}}
**Error Handling**: {{ERROR_HANDLING}}
**API Layer**: {{API_LAYER}}
**State Management**: {{STATE_MANAGEMENT}}
**Styling**: {{STYLING}}
**Monorepo**: {{MONOREPO_TOOL}}

## Workflow Commands

Flow: `/frg:setup-wizard` → `/frg:constitute` (once each) → `/frg:onboard` (once, existing projects) → `/frg:research` (optional) → `/frg:specify` → `/frg:plan` → `/frg:breakdown` → `/frg:implement` (per task) → `/frg:review` → `/frg:verify` → `/frg:finalize` (per feature). A small change: `/frg:specify` offers a change spec, then `/frg:fix specs/<dir>` → `/frg:review` → `/frg:verify` → `/frg:finalize`. Standalone: `/frg:fix` (small bugs and small changes, 1–5 files), `/frg:security`, `/frg:audit` (periodic; the audit gate makes it due), `/frg:review-pr` (a pull request without a spec), `/frg:decompose` (a large intent into tracker tickets, each ready for `/frg:research`), `/frg:refresh-docs`, `/frg:report-bug`, `/frg:setup-wizard` (re-run to regenerate the config files). Autonomous mode: `/frg:conduct` drives the flow (see "Delivery Mode"). Each command is described in its own file under `.claude/commands/`.

## Available Agents

{{AGENT_LIST}}

**Agent Selection** is automatic in `/frg:implement` based on the task's assigned agent. You can also launch agents directly using the Agent tool.

## Enforced Quality Gates

### Hard Gates (block until approved)
- Spec approval → before `/frg:plan` can run
- Plan approval → before `/frg:breakdown` can run
- Task breakdown approval → before `/frg:implement` can start
- Acceptance criteria → verified in `/frg:verify`, which also checks the change against the user's verbatim request (`.claude/commands/_intent-check.md`): only the user's answer excludes a surface the request describes

### Independent Gates (run before each HARD GATE)
- An artifact the next command consumes is reviewed by someone other than its author: a fresh agent works adversarially to `.claude/checklists/<gate>.md` (`.claude/commands/_independent-gate.md`, which sets its model). spec-gate runs in `/frg:specify`, plan-gate (architect, security and qa lenses) in `/frg:plan`, breakdown-gate in `/frg:breakdown`; the findings are shown at the HARD GATE.
- **Test lens**: the per-task code review gets `task-review.md`, `test-lens.md` and `_test-rules.md`, the `/frg:review` qa assessment `test-lens.md`: would each new or changed test fail if the feature were broken?
- **Learning**: `/frg:finalize` records every defect of the feature in `escapes.md`, with the gate that should have caught it, and adds one generic check per escaped defect to that gate's checklist.
- **Usefulness**: a gate that catches nothing for 3 consecutive features may be lightened (fewer items, a cheaper model) or switched off on its checklist's `**Gate**:` line; a gate whose escapes keep recurring is strengthened. The `quality:` lines in `escapes.md` are the evidence.

### Delivery Mode
- **Manual** (`DELIVERY_MODE: interactive`, or the key missing): every command stops at its gates and questions.
- **Conductor** (`DELIVERY_MODE: autonomous`, the setup wizard's default): a request for work in the main session runs `/frg:conduct` (a start hook, `.claude/hooks/forge/conductor-start.py`, says so); it runs the commands as subagents; their interactive points follow `.claude/commands/_autonomous-mode.md` and each step's **Autonomous mode** line (the user approves each spec and plan by answering its items, `.claude/commands/_approval.md`, and each pull request before it opens; the breakdown self-approves after a clean independent gate; decisions recorded, STOP conditions; `DELIVERY_GATES` in `.claude/project-config.json` keeps chosen points interactive). The push guard (`.claude/hooks/forge/push-guard.py`) then allows only pushes of `PUSH_BRANCH_PREFIXES` branches to `PUSH_REMOTE`, and denies force pushes, tags, remote deletions, merges and settings writes. A command the user runs by hand stays interactive.

### Checks and Guards
- **After each task and fix** the command itself runs the type check, the lint and the tests of the changed files (`.claude/commands/_implement-pipeline.md` → "Verify"). The build runs with them for a single task or a fix; in a batch the build and the full test suite run once, at the end of each wave. Nothing runs after a single edit.
- **Hooks** (`.claude/hooks/forge/`): the push guard and the hand-back guard (autonomous mode), the task-review guard (a finished task's commit needs a review record of the same code) and the context guard.

### Structural Checks
- The project binding `.claude/quality-profile.json` (search scopes, ratchets, hubs, audit gate; empty keys run in their manual form) feeds `/frg:review`'s Structural Check: a grown ratchet or a copy the plan did not decide is Critical.

## Talking to the User

Every message to the user (a summary, a HARD GATE, a question, a report, a relayed result) follows these rules:
- **Words first**: say the thing; a label may follow in brackets: "exports run nightly (DEC-2)", never "DEC-2" alone. Labels: `.claude/storage-rules.md` → "Labels".
- **Constitution sections by name**: "the error-handling rule (§ 2.2)", never "§ 2.2" alone.
- **Counts in words**: "1 critical, 7 warnings, no notes", never `C1 W7 N0`.
- **Forge's machine ids** (`.claude/storage-rules.md` → "Labels") stay in files; a message says what they mean.

## Prompts for Agents

When a Forge command gives an agent's prompt, fill it as written: its fixed text, each `Instruction: "…"` and each section it says to paste, unchanged and whole (never a path or pointer in its place). Fill each part it asks you to fill (a bracketed part, a listed input, a label, brief or note it names) with exactly that. Beyond that, add only these facts, each with its source: file lists, script outputs, decisions quoted with their source (the spec, the diagnosis, `history.md`), the user's words quoted, and on a re-review the previous findings quoted. A line on how to work that the command's own steps need is allowed (do not commit: the command commits; the report format its next step reads); never one on what to check or skip, or how severe something is. Add no other instruction, and no judgement, severity or verdict of your own, and never turn a fact into what the agent should skip or how severe something is: no "note it as Info", no "do not flag …", no "the tests come later". If you disagree with a finding, say so after the agent reports (a runner: in its run report), not in the prompt.

## Key Rules

The short form; where `constitution.md` says more, it holds.

### Always
1. **Read before write** — always read files before modifying them
2. **Constitution is law** — `constitution.md` rules override everything except user instructions
3. **Minimal changes, except consolidation** — every change should impact as little code as possible, and a copy is never the minimal change. When a task touches or adds a copy of logic that already exists elsewhere, it reuses or extracts the shared definition when that stays within the task's files and their direct consumers; otherwise it reports the copy so the plan gets a consolidation task
4. **Memory is persistent** — check `.claude/memory/MEMORY.md` for lessons from past sessions
5. **Specs are contracts** — once approved, implementation must satisfy every acceptance criterion
6. **One task at a time** — execute tasks sequentially following the dependency graph
7. **Doc comments only where needed** — a doc comment on exported or public API only when its name and types do not say it all; none on private helpers, constants, fields or constructors (the constitution's documentation rule)
8. **Lint everything** — linting must pass on all changed files before task completion
9. **Handle both paths** — every fallible operation must handle success AND error cases
10. **Validate at boundaries** — validate external input (user input, API responses, env vars); trust internal code
11. **SOLID, DRY, KISS** — single responsibility, no copied logic (any logic at its second copy, constitution §3.6; see Always 3), keep it simple
12. **Search before building** — before writing anything generic/reusable, search the codebase for existing utilities, helpers, or components that already do it
13. **Session state** — at session start, read `.claude/session-state.md` if it exists ("Session Continuity" below)
14. **Crash recovery** — a `.claude/wip.md` means an interrupted `/frg:implement` or `/frg:fix`; running that command again offers the recovery options ("Crash Recovery" below)
15. **Check output stays out of context** — run type checks, lint, builds and tests through `scripts/forge/gate.sh <name> -- <command>` (a check that runs in another directory, such as the Source Root of a wrapper project, adds `-C <dir>`: relative to the project root, never to the current directory). Pass the bare command: `cd <dir> && <command>` becomes `-C <dir> -- <command>` (the shell would run what follows `&&` outside the gate), a compound one `-- bash -c '<commands>'`, and a trailing `| head` is dropped (it hides the exit code). It prints `<name>=<exit>` plus a few summary or error lines and writes the full output to `.claude/.gate-logs/<name>.log`; read a log only with a targeted grep, to diagnose a failure
16. **Resume agents, don't restart them** — when an agent you launched ends on an API error (timeout, server error) before it reports, first resume it with `SendMessage`: "resume where you stopped; check `git status` and what you already wrote first". Launch a fresh agent only when the resume fails. Before trusting either, check the tree for what actually landed.
17. **Reading budget** — a survey of more than ~5 files or ~30k tokens goes to Explore subagents (the Agent tool's `model: haiku`), in parallel, each with a precise question and a `file:line` answer format. Read directly only what you quote or what a contract relies on. A generated directory is never read as the definition of what it generates.

### Never
1. **Never swallow errors** — empty catch blocks are forbidden; handle, re-throw, or log with reason
2. **Never commit secrets** — no API keys, tokens, or credentials in code
3. **Never commit debug artifacts** — no console.log, debugger, print() left behind
4. **Never leave bare TODOs** — a TODO says what is missing and what it waits for, without a ticket or task id (no ids in comments)
5. **Never modify outside scope** — do not "fix" unrelated code you happen to see. A copy of the logic your task touches is not unrelated: it falls under the consolidation exception (Always 3)
6. **Never guess** — if unsure how code works, read it; if unsure what user wants, ask

## Commit Convention

### Format
- **Final commits**: Conventional Commits — `type(scope): description`
  - `feat(scope):` — new feature
  - `fix(scope):` — bug fix
  - `refactor(scope):` — behavior-preserving restructuring
  - `docs:` — documentation only
- **WIP commits**: `[WIP] Task N: title — step`, `[WIP] Fix: description — step`, `[WIP] <document>: feature` (squashed into the final commit)
- **Checkpoint commits**: `[checkpoint] Pre-task N: title`, `[checkpoint] Pre-fix: description` (squashed into the final commit)

### Attribution
{{COMMIT_ATTRIBUTION}}

### Rules
- Keep commit title under 72 characters
- No period at end of title
- Body is optional; use for non-obvious "why"
- One logical change per final commit (WIP commits get squashed)

## Artifact Storage

Features live in `specs/<KEY|NNN>-kebab-name/` (`<KEY|NNN>`: the ticket key, or a number when there is none; `research-report.md`, `spec.md`, `history.md` (Format 2 specs: the request and the user's answers), `plan.md`, optional `research.md`, `data-model.md`, `contracts.md`, `tasks/` with `README.md` and `NNN-short-title.md`, `reviews/`, `review.md`, `verification.md`, `summary.md`, `gates/`, `escapes.md`); docs by topic in `docs/` (`overview.md`, `architecture.md`, `features/`, `api/`, `guides/`). Full conventions: `.claude/storage-rules.md`. **Wrapper mode**: all artifacts (`specs/`, `docs/`, `constitution.md`) live in the wrapper root, NOT inside `{{SOURCE_ROOT}}`.

## Session Continuity

At the start of each session, read `.claude/session-state.md` if it exists: a snapshot of the last completed task (the current feature, its progress, the last 3 decisions, the files of the last 3 tasks), at most ~40 lines and always overwritten whole. It lets the next `/frg:implement` go on after a `/clear` or a compaction.

The commands keep it: `/frg:implement` after each task, `/frg:fix` at its end, `/frg:finalize` closes it ("no active feature"), `/frg:specify` clears it for the next feature. In autonomous mode runners leave it alone, and the conductor resumes from its ledger `.claude/delivery-status.md`. History lives in the task completion notes (`specs/`) and in `MEMORY.md`.

### After a Compaction

This applies while a Forge command is still running; a command that stopped and told the user how to resume waits for that command. A compaction replaces what you read with a summary. Before the next step:
- re-read the files that step tells you to read (its `_*.md` parts, checklists, `.claude/storage-rules.md`); a phase runner also re-reads `.claude/commands/_autonomous-mode.md`;
- running `/frg:implement` or `/frg:fix`: re-read `.claude/wip.md` if it exists; a marker that names another command is not yours, leave it (`_recovery.md`);
- unless the command's full text appears after the summary, re-read it from `.claude/commands/frg/<name>.md` at the project root and continue at the step you were at, not from its start.

### Context Guard

The `.claude/hooks/forge/context-guard.py` hook (PostToolUse) measures the main-session context. At 75 % of the window it asks you to wind down (finish the current task, start nothing new); at 85 % it asks you to stop at the nearest safe point and have the user run `/compact`. The window defaults to 200k tokens; set `FORGE_CONTEXT_WINDOW` (or absolute `FORGE_CONTEXT_WARN` / `FORGE_CONTEXT_STOP`) in the `env` block of `.claude/settings.json` to change it. `python3 .claude/hooks/forge/context-guard.py --report` prints the current size. Subagents ignore its messages.

### Crash Recovery

When `/frg:implement` or `/frg:fix` is interrupted (power loss, terminal crash, network drop), `.claude/wip.md` stays. The same command, run again, finds it and offers: resume, roll back and retry, roll back and stop there, or keep the changes for manual handling. The other of the two commands stops and names the interrupted one. A `[checkpoint]` commit before the run and a `[WIP]` commit after each step keep the partial work; `/frg:finalize` squashes a feature's and a change spec's, `/frg:fix` its own.

## References

- [Constitution](constitution.md) — Project rules and patterns
- [Specs](specs/) — Feature specifications, plans, and tasks
- [Memory](/.claude/memory/MEMORY.md) — Persistent learnings