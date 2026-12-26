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

Flow: `/frg:setup-wizard` → `/frg:constitute` (once each) → `/frg:onboard` (once, existing projects) → `/frg:research` → `/frg:specify` → `/frg:plan` → `/frg:breakdown` → `/frg:implement` (per task) → `/frg:review` → `/frg:verify` → `/frg:finalize` (per feature). A small change: `/frg:specify` offers a change spec, then `/frg:fix specs/<dir>` → `/frg:review` → `/frg:verify` → `/frg:finalize`. Standalone: `/frg:fix` (bugs with one cause, small changes), `/frg:security`, `/frg:audit` (periodic; the audit gate makes it due), `/frg:review-pr` (a pull request without a spec), `/frg:decompose` (a large intent into tracker tickets, each ready for `/frg:research`), `/frg:evaluate` (sizes a backlog before anyone starts it), `/frg:refresh-docs`, `/frg:report-bug`, `/frg:setup-wizard` (re-run to regenerate the config files). Autonomous mode: `/frg:conduct` drives the flow (see "Delivery Mode"). Each command is described in its own file under `.claude/commands/`.

## Available Agents

{{AGENT_LIST}}

**Agent Selection** is automatic in `/frg:implement` based on the task's assigned agent. In manual mode you can also launch agents directly with the Agent tool.

## Enforced Quality Gates

### Hard Gates (block until approved)
- Spec approval → before `/frg:plan` can run
- Plan approval → before `/frg:breakdown` can run
- Task breakdown approval → before `/frg:implement` can start
- Acceptance criteria → verified in `/frg:verify`, which also checks the change against the user's verbatim request (`.claude/commands/_intent-check.md`): only the user's answer excludes a surface the request describes

### Independent Gates (run before each HARD GATE)
- An artifact the next command consumes is reviewed by someone other than its author: a fresh agent works adversarially to `.claude/checklists/<gate>.md` (`.claude/commands/_independent-gate.md`, which sets its model). spec-gate runs in `/frg:specify`, plan-gate (architect, security and qa lenses) in `/frg:plan`, breakdown-gate in `/frg:breakdown`; the findings are shown at the HARD GATE.
- **Test lens**: the per-task code review gets `task-review.md`, `test-lens.md` and `_test-rules.md`, the `/frg:review` qa assessment `test-lens.md`: would each new or changed test fail if the feature were broken?
- **Learning**: `/frg:finalize` records every defect of the feature in `escapes.md`, with the gate that should have caught it, and adds one generic check per escaped defect to that gate's checklist. The `quality:` lines show a gate that catches nothing or whose escapes keep recurring; the project adjusts its checklist, or switches it off on the `**Gate**:` line.

### Delivery Mode
- **Manual** (`DELIVERY_MODE: interactive`, or the key missing): every command stops at its gates and questions.
- **Conductor** (`DELIVERY_MODE: autonomous`, the setup wizard's default): a request for work in the main session runs `/frg:conduct` (a start hook, `.claude/hooks/forge/conductor-start.py`, says so); it runs the commands as subagents; their interactive points follow `.claude/commands/_autonomous-mode.md` and each step's **Autonomous mode** line (the user approves each spec and plan by answering its items, `.claude/commands/_approval.md`, and each pull request before it opens unless `PR_APPROVAL` is `auto`; the breakdown self-approves after a clean independent gate; decisions recorded, STOP conditions; `DELIVERY_GATES` in `.claude/project-config.json` keeps chosen points interactive). The push guard (`.claude/hooks/forge/push-guard.py`) then allows only pushes of `PUSH_BRANCH_PREFIXES` branches to `PUSH_REMOTE`, and denies force pushes, tags, remote deletions, merges and settings writes. A command the user runs by hand stays interactive.

### Checks and Guards
- **After each task and fix** the command itself runs the type check, the lint and the tests of the changed files (`.claude/commands/_implement-pipeline.md` → "Verify"). The build runs with them for a single task or a fix; in a batch the build and the full test suite run once, at the end of each wave.
- **An agent** runs the tests for what it changed, once, after its last edit; the full suite is the command's to run, not the agent's. It still sees a new test fail first, and runs again what a repair, a flaky failure or its task itself needs.
- **Hooks** (`.claude/hooks/forge/`): the push guard and the hand-back guard (autonomous mode), the task-review guard (a finished task's commit needs a review record of the same code) and the context guard.

### Structural Checks
- The project binding `.claude/quality-profile.json` (search scopes, ratchets, hubs, audit gate; empty keys run in their manual form) feeds `/frg:review`'s Structural Check: a grown ratchet or a copy the plan did not decide is Critical.

## Talking to the User

This file reaches the main session and every subagent. The rules here are for whoever writes to the user: the main session, and a runner for the text it returns to be shown. A runner's result block, a run report and a gate reviewer's return line are read by the conductor or a command and keep their ids and counts. Every message to the user (a summary, a HARD GATE, a question, a report, a relayed result) follows these rules:
- **Words first**: say the thing; a label may follow in brackets: "exports run nightly (DEC-2)", never "DEC-2" alone. Labels: `.claude/storage-rules.md` → "Labels".
- **Constitution sections by name**: "the error-handling rule (§ 3.2)", never "§ 3.2" alone.
- **Counts in words**: "1 critical, 7 warnings, no notes", never `C1 W7 N0`.
- **Forge's machine ids** (`.claude/storage-rules.md` → "Labels") stay in files; a message says what they mean.

## Prompts for Agents

When a Forge command gives an agent's prompt, fill it as written: its fixed text, each `Instruction: "…"` and each section it says to paste, unchanged and whole (never a path or pointer in its place). Fill each part it asks you to fill (a bracketed part, a listed input, a label, brief or note it names) with exactly that. Beyond that, add only these facts, each with its source: file lists, script outputs, decisions quoted with their source (the spec, the diagnosis, `history.md`), the user's words quoted, and on a re-review the previous findings quoted. A line on how to work that the command's own steps need is allowed (do not commit: the command commits; the report format its next step reads); never one on what to check or skip, or how severe something is. Add no other instruction, and no judgement, severity or verdict of your own, and never turn a fact into what the agent should skip or how severe something is: no "note it as Info", no "do not flag …", no "the tests come later". If you disagree with a finding, say so after the agent reports (a runner: in its run report), not in the prompt.

## Key Rules

### Always
1. **Constitution is law** — `constitution.md` rules override everything except user instructions. It holds the rules in full (sections 2–6): read the ones that govern a change before you write or judge code; what follows is the short form. A list in it that only describes what exists is an example: a new file, module or consumer that follows the principle behind it is no violation and needs no amendment. A list that limits ("only", "never", "exactly one", who may write or import) binds as written
2. **Read and search first** — before you change a file, read it and the files that import or use what you change; before writing anything reusable, search the codebase for a helper, component or type that already does it. `python3 scripts/forge/project-docs.py index --for <path>` names the documents about a file or folder
3. **Minimal changes, except consolidation** — a bug fix changes the bug, a feature adds the feature, nothing more; a copy is never the minimal change. When a task touches or adds a copy of logic that already exists elsewhere, it reuses or extracts the shared definition when that stays within the task's files and their direct consumers; otherwise it reports the copy so the plan gets a consolidation task
4. **Handle both paths, validate at boundaries** — every fallible operation handles success and error; external input (user input, API responses, env vars) is validated, internal code is trusted
5. **Doc comments only where needed** — on exported or public API, and only when its name and types do not say it all
6. **Lint everything** — linting must pass on all changed files before task completion
7. **Specs are contracts** — once approved, implementation must satisfy every acceptance criterion; tasks run one at a time, in dependency order
8. **Memory is persistent** — check `.claude/memory/MEMORY.md` for lessons about the area you work in, unless your prompt already gives them
9. **Check output stays out of context** — run type checks, lint, builds and tests through `scripts/forge/gate.sh <name> -- <command>` (a check that runs in another directory, such as the Source Root of a wrapper project, adds `-C <dir>`: relative to the project root, never to the current directory). Pass the bare command: `cd <dir> && <command>` becomes `-C <dir> -- <command>` (the shell would run what follows `&&` outside the gate), a compound one `-- bash -c '<commands>'`, and a trailing `| head` is dropped (it hides the exit code). It prints `<name>=<exit>` plus a few summary or error lines and writes the full output to `.claude/.gate-logs/<name>.log`; read a log only with a targeted grep, to diagnose a failure
10. **Resume an agent cut off by an error** — when an agent you launched ends on an API error (timeout, server error) before it reports, first resume it with `SendMessage`: "resume where you stopped; check `git status` and what you already wrote first". Launch a fresh agent only when the resume fails. Before trusting either, check the tree for what actually landed. A repair or a re-review is not a resume: it is a new agent, unless the command says to go back to the same one.
11. **Reading budget** — a search for where something is, across more than ~5 files or ~30k tokens, goes to Explore subagents (the Agent tool's `model`: `MODEL_LIGHT` of `.claude/project-config.json`, missing = `haiku`), in parallel, each with a precise question and a `file:line` answer format. What your command or prompt tells you to read, and every file you change or review, you read yourself: a digest never stands in for it. A generated directory is never read as the definition of what it generates.

### Never
1. **Never swallow errors** — no empty `catch` block, nor one with only a comment: handle the error, re-throw it, or log it with the reason it is suppressed
2. **Never commit secrets or debug artifacts** — no API key, password, token, private key or credential in code, comments or tests, not even temporarily (environment variables or a secret store hold them); no console.log, debugger, print() left behind
3. **Never leave bare TODOs** — a TODO says what is missing and what it waits for, without a ticket or task id (no ids in comments)
4. **Never modify outside scope** — do not "fix", refactor or clean up unrelated code you happen to see, nor add types to functions you did not change; report it, unless the user asked (a copy your task touches: Always 3)
5. **Never guess** — if unsure how code works, or a change relies on "X should already be Y", read the code; if unsure what the user wants, ask. A subagent cannot ask: it stops and reports the question (a conductor runner: `.claude/commands/_autonomous-mode.md` says what it decides itself)
6. **Never touch a change you cannot attribute** — an uncommitted change that is neither yours nor your run's is the user's: do not discard, revert, commit or leave it in a stash; stop and ask, or hand the list to your caller
7. **Never strain the user's machine** — no random fuzzing, load test or stress test unless the user asked for it. A probe of your own with damaged or foreign input is a few chosen cases, one after another, each with a time limit and stopped when its memory passes 2 GB (check it from outside: macOS enforces no memory limit). Propose more than that in your report. The project's own test suite is no probe
8. **Never change `constitution.md` or this file on your own** — both change rarely, and only in the cases of `.claude/storage-rules.md` → "Constitution and CLAUDE.md". A review finding is no such case: repair the code, the plan or the spec, or report it

## Commit Convention

### Format
Wrapper mode: these forms are for the workspace repository; the source repository's final commit follows "Wrapper Mode" above, without a type prefix.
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

Features live in `specs/<KEY|NNN>-kebab-name/` (`<KEY|NNN>`: the ticket key, or a number when there is none; `research-report.md`, `spec.md`, `history.md` (Format 2 specs: the request and the user's answers), `plan.md`, optional `research.md`, `data-model.md`, `contracts.md`, `tasks/` with `README.md` and `NNN-short-title.md`, `reviews/`, `review.md`, `verification.md`, `summary.md`, `gates/`, `escapes.md`); docs in `docs/` (`overview.md`, `architecture.md`, `api/`, `guides/`, and one document per area where its code lies in the source tree, see `.claude/commands/_project-docs.md`). Full conventions: `.claude/storage-rules.md`. **Wrapper mode**: all artifacts (`specs/`, `docs/`, `constitution.md`) live in the wrapper root, NOT inside `{{SOURCE_ROOT}}`.

## Session Continuity

For the main session in manual mode; a subagent reads this file only when its command says so. At the start of a session, read `.claude/session-state.md` if it exists: a snapshot of the last completed task (the current feature, its progress, the last 3 decisions, the files of the last 3 tasks), at most ~40 lines and always overwritten whole. It lets the next `/frg:implement` go on after a `/clear` or a compaction.

The commands keep it: `/frg:implement` after each task, `/frg:fix` at its end, `/frg:finalize` closes it ("no active feature"), `/frg:specify` clears it for the next feature. In autonomous mode nobody keeps it: the conductor resumes from its ledger, `.claude/delivery-status.md`. History lives in the task completion notes (`specs/`) and in `MEMORY.md`.

### After a Compaction

This applies while a Forge command is still running; a command that stopped and told the user how to resume waits for that command. A compaction replaces what you read with a summary. Before the next step:
- re-read the files that step tells you to read (its `_*.md` parts, checklists, `.claude/storage-rules.md`); a phase runner also re-reads `.claude/commands/_autonomous-mode.md`;
- running `/frg:implement` or `/frg:fix`: re-read `.claude/wip.md` if it exists; a marker that names another command is not yours, leave it (`_recovery.md`);
- unless the command's full text appears after the summary, re-read it from `.claude/commands/frg/<name>.md` at the project root and continue at the step you were at, not from its start.

### Context Guard

For the main session only: the `.claude/hooks/forge/context-guard.py` hook (PostToolUse) measures its context and stays silent in subagents. At 187k tokens it asks you to wind down (finish the current task, start nothing new); at 212k it asks you to stop at the nearest safe point and have the user run `/compact` (the conductor: `/clear`, then resume from its ledger). A project's own `FORGE_CONTEXT_*` values in the `env` block of `.claude/settings.json` win. `python3 .claude/hooks/forge/context-guard.py --report` prints the current size.

### Crash Recovery

When `/frg:implement` or `/frg:fix` is interrupted (power loss, terminal crash, network drop), `.claude/wip.md` stays. The same command, run again, finds it and offers: resume, roll back and retry, roll back and stop there, or keep the changes for manual handling. The other of the two commands stops and names the interrupted one. A `[checkpoint]` commit before the run and a `[WIP]` commit after each step keep the partial work; `/frg:finalize` squashes a feature's and a change spec's, `/frg:fix` its own.

## References

- [Constitution](constitution.md) — Project rules and patterns
- [Specs](specs/) — Feature specifications, plans, and tasks
- [Memory](.claude/memory/MEMORY.md) — Persistent learnings