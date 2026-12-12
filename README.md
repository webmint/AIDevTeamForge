# AIDevTeamForge

A spec-driven development template for Claude Code that combines structured specification workflow with enforced execution quality.

Install it into any project — existing or greenfield — and get a full AI development lifecycle: from vague ideas through research, specifications, and technical plans to atomic task execution by specialized agents (architect, frontend/backend engineers, QA, code reviewer, and more). Every phase transition requires your explicit approval. Automated guardrails — type checking after every edit, build verification, self-repair loops, cross-task contract validation, and constitution enforcement — catch errors before they compound. A crash recovery system preserves partial work, and a wrapper mode lets you use it on client projects with zero AI traces in their repo.

## Philosophy

Your workflow's **hard gates, specialized agents, and automated hooks** as the foundation. Spec-kit's **structured intake** (research → specify → plan → tasks) layered on top for scoping quality.

Every phase transition requires explicit user approval. Optional steps (research, onboard) can be skipped when not needed.

## Installation

```bash
# Standard installation
/path/to/AIDevTeamForge/install.sh /path/to/your-project

# Wrapper mode (for client-invisible AI usage)
/path/to/AIDevTeamForge/install.sh --wrapper /path/to/workspace inner-project-folder
```

This copies `.claude/`, `specs/`, `bugs/`, `research/`, `scripts/`, and `.mcp.json` into your project (excluding `settings.local.json`, which is project-owned). It also writes `.claude/template-version` to track which version you're on. Then open it in Claude Code and run `/setup-wizard`.

The wizard will:
   - Detect workspace mode (standalone vs wrapper around a client project)
   - Detect your project structure (or interview you for greenfield projects)
   - Ask clarifying questions about your stack
   - Ask whether commits should include AI co-author attribution (default: no)
   - Ask which model each agent tier should use — Think tier (opus), Do tier (sonnet), Verify tier (sonnet); tech-writer is sonnet (`/finalize` runs it on haiku unless the feature changes an ADR, a contract document or `docs/architecture.md`)
   - Ask how acceptance criteria should be verified — Auto (browser + API with fallback), Browser only, API only, or Off. Auto-detects dev server URL
   - Generate `CLAUDE.md`, `constitution.md`, agents, hooks, and memory
   - Remove the templates directory when done

### MCP Servers

**Context7** — Fetches up-to-date documentation for libraries and frameworks directly into context. Powered by `@upstash/context7-mcp`. Pre-configured in `.mcp.json` for all projects. No setup required — runs via `npx`.

**Chrome DevTools** (conditional) — Connects to Chrome/Chromium debugger for screenshots, DOM interaction, and AC verification against the running app. Only added to `.mcp.json` when `/setup-wizard` sets AC verification to "auto" or "browser-only" (frontend/fullstack projects). The script at `scripts/chrome-devtools-mcp.sh` auto-detects the debugging port across JetBrains IDEs, Chrome, and manual launches (macOS, Linux, WSL). Set `CHROME_DEBUG_PORT` env var to override detection.

## Updating Projects

When the template is improved, you can push updates to projects that already use it — without destroying project-specific customizations (CLAUDE.md, constitution.md, agents, memory, specs).

```bash
# From the template repo, pointing at a target project
./update.sh /path/to/target-project

# Preview changes without modifying anything
./update.sh --dry-run /path/to/target-project

# Skip the confirmation prompt
./update.sh --force /path/to/target-project
```

### What gets updated vs. preserved

| Category | What happens | Examples |
|----------|-------------|----------|
| **Template-owned** | Overwritten with latest version; a locally edited file is backed up first | Commands (`.claude/commands/`), `.claude/storage-rules.md`, manifest, `scripts/forge/`, `.claude/hooks/forge/` |
| **Three-way merge** | Template diff applied, all project customizations preserved | `CLAUDE.md`, Agents (`.claude/agents/`) — uses `git merge-file` with baselines to apply only what changed in the template |
| **Project-owned** | Never touched | `constitution.md`, `.claude/project-config.json`, memory, specs, docs |
| **Merge files** | Smart-merged (union of keys/lines) | `.mcp.json` (new servers added), `.gitignore` (new entries added) |
| **Copy if missing** | Copied only if absent | New files added to the template that projects don't have yet; `.claude/checklists/` |
| **Forge hooks** | Forge entries in `.claude/settings.json` replaced, project entries untouched | Hook entries pointing into `.claude/hooks/forge/` |
| **Attribution key** | Added to `.claude/settings.json` when `CLAUDE.md` forbids AI attribution and the key is absent; an existing key is never changed | `"attribution": {"commit": "", "pr": "", "sessionUrl": false}` |

Everything else under `scripts/` and `.claude/hooks/` belongs to the project and is never touched; `update.sh` only reports a same-named local copy of a Forge hook or script (`DUPLICATE`), it never removes one.

### Local edits and backups

The template ships `.claude/template-checksums` (sha256 of every template-owned file). On update, a file that no longer matches the checksum recorded by the installed version is a local edit: the dry run marks it `OVERWRITE (local edit → backup)`, and the update copies it to `.claude/.update-backup/<from>-to-<to>-<timestamp>/` before overwriting. Projects installed before 1.29.0 have no checksum record, so every template-owned file that differs is backed up on the first update. `project-config.json` migrations are written only after you confirm.

### Project config

`/setup-wizard` writes `.claude/project-config.json` with all template variable values (framework, language, architecture, model tiers, etc.). `update.sh` reads this file to apply placeholder substitution when updating agents and CLAUDE.md. For projects that predate this feature, the update script auto-extracts values from the existing `CLAUDE.md` and agent files as a one-time migration.

### Three-way merge

Agents and CLAUDE.md use three-way merge (`git merge-file`) to apply only the template diff while preserving all project customizations — wizard-added framework-specific items, custom sections, and manual edits. Baselines (snapshots of the substituted template) are stored in `.claude/agents/.baseline/` and `.claude/.baseline/`. The setup wizard saves baselines during generation, so the very first `update.sh` run can three-way merge immediately — no bootstrap needed.

### Version tracking

Each project stores its template version in `.claude/template-version`. The update script compares this with the template's current version and shows the relevant changelog entries before applying changes.

Requires `jq` for JSON merging and `perl` for placeholder substitution (both pre-installed on macOS and most Linux distributions).

## Workflow

### One-Time Setup

Run these once when you first install the template:

```
/setup-wizard → /constitute → /onboard
```

- **`/setup-wizard`** — Interactive wizard. Auto-detects stack for existing codebases, interviews for greenfield. Generates CLAUDE.md, agents, settings, memory, constitution stub. Detects DEFAULT_BRANCH. Conditionally adds Chrome MCP for frontend projects.
- **`/constitute`** — Deep codebase analysis (existing) or preference-based interview (greenfield). Produces `constitution.md` — non-negotiable rules, architecture decisions, patterns.
- **`/onboard`** — (Existing projects only) Deep scan that generates comprehensive `docs/` via tech-writer agent. The knowledge base for all agents. Skip for greenfield (docs built incrementally).

### Feature Development (repeat per feature)

```
/specify → /plan → /breakdown → /execute-task (×N) → /review → /verify → /finalize
  ↑ approve    ↑ approve    ↑ approve      per task       per feat   per feat   per feat    per feat
```

- **`/specify "feature description"`** — Structured specification with acceptance criteria. Scans eight kinds of decision a spec must make (scope, existing behaviour, inputs and defaults, what is counted, empty and failing cases, order and repeats, output, compatibility) and asks each one no source settles, in rounds of up to 4, even when it has a default to recommend. When a spec looks too large for one feature (for example more than 20 acceptance criteria; `.claude/storage-rules.md` → "Feature Size"), it says so and offers ways to split it; you decide, and keeping it whole is a valid answer. **Requires approval.** Auto-creates `spec/<KEY|NNN>-short-desc` branch.
- **`/plan`** — Technical plan: architecture, data model, API contracts, research. Builds on the feature's `/research` report, then signal-based research (Context7 first for libraries, WebSearch for comparisons) only for what the report does not answer and the project does not have. Asks the user the technical choices the spec, constitution, report and code leave open. Cross-references plan against spec ACs before presenting. Every new plan has a Runtime section (repeated writes, time limits, who learns of a failure). **Requires approval.**
- **`/breakdown`** — Ordered atomic tasks with dependencies, agent assignments (via shared `_agent-assignment.md`), and cross-task contracts (Expects/Produces). Review checkpoints at convergence points. **Requires approval.**
- **`/execute-task`** — 6-phase per-task workflow: load context → pre-flight (contracts) → execute (agent + verify + code review) → complete → bookkeeping. Code review findings reported to user per task. WIP commits accumulate — squashed by `/finalize`.
  - `/execute-task` — next pending | `/execute-task 3` — specific | `/execute-task 1-5` — range | `/execute-task W2` — a wave from `tasks/README.md` | `/execute-task all` — all pending
  - In a batch, each task keeps type check, lint and affected tests; the full build and the full test suite run once per wave (batch gate)
- **`/review`** — Expert code review: security (security-reviewer) + performance (performance-analyst) + test assessment (qa-engineer). Produces structured findings saved to `specs/[feature]/review.md`. No verdict — findings only.
- **`/verify`** — AC verification + cross-task integration check. Incorporates `/review` findings if available. Intent check: a fresh auditor compares the change with your verbatim request (kept in `research-report.md` and `history.md`, or in an older spec's Request section) and asks about every surface the request describes that the change leaves as before. Renders verdict (APPROVED/NEEDS WORK/REJECTED). Issues reported with batch bug filing.
- **`/finalize`** — PR-ready feature summary (`summary.md`) + feature documentation (tech-writer) + feature squash via `git merge-base`. The last step before creating a PR. (`/summarize` was merged into it in 1.38.0.)

### Autonomous Delivery (opt-in)

```
/conduct "feature description"   ← one feature, research to finalize
/conduct                         ← resume, or the next item of ROADMAP_FILE
```

With `DELIVERY_MODE: autonomous` in `.claude/project-config.json` (Question 10 of `/setup-wizard`), `/conduct` runs the same commands as subagents, one per phase, and keeps the main session small. Each runner decides where a command would ask, as `.claude/commands/_autonomous-mode.md` says: the user approves every spec and plan by answering its items, a breakdown self-approves only after its independent gate ran with no open Critical, decisions are recorded, and the user is asked only at STOP conditions (product decisions the sources do not answer, credentials and external services, system installs, the same blocker three times, an audit that is due). `DELIVERY_GATES` keeps chosen points interactive (or `all`). A blocked spec, or one waiting for the user's approval, is parked and the next roadmap item starts; `MERGE_MODE` `pr` pushes the spec branch and opens a pull request. Only the user merges. Commands run by hand stay interactive. The spec-gate and the plan-gate run in their own runner; the wave runner runs on `MODEL_LIGHT` (missing = `haiku`; the `MODEL_DO` value turns it off) and the plan-gate architect lens on `MODEL_ARCHITECT_LENS` (missing = the `MODEL_DO` value; the `MODEL_THINK` value turns it off), both optional keys. Run the main session on Sonnet; it stops at a phase boundary above ~250k tokens.

### Standalone Commands (use anytime)

```
/fix "bug description"         ← small bugs (1-5 files)
/fix "small change"            ← a small behaviour change, asked directly (1-5 files)
/fix specs/012-change          ← build a change spec (from /specify's small-change check)
/fix bugs/003-null-check.md   ← fix from bug backlog
/refactor path/to/file.ts     ← behavior-preserving restructuring
/security src/api/             ← security review (file, dir, or --full for codebase)
/audit                         ← adversarial whole-codebase audit (periodic, after several specs)
/review-pr 42                  ← strict review of a PR without a spec (number, URL or issue key)
/decompose "intent"            ← a large intent into a tree of tickets, each ready for /research
/report-bug "description"     ← log a bug for later
/refresh-docs                  ← update stale documentation
/research "topic or idea"      ← what exists: code, definitions, copies
```

- **`/fix`** — Diagnose → delegate to agent → verify → code review → test assessment → doc update. Accepts enriched bug files with AC/expected/actual behavior context. Self-contained (own squash, own docs). Escalates to `/specify` if scope > 5 files. Also builds a small change (`_fix-change.md`): asked directly, with its readings asked one at a time and a Now/After gate; or a change spec, which `/specify` offers when the change touches at most 5 files and at most two layers, and adds no module, table, endpoint or dependency. A change spec skips the gates, `/plan` and `/breakdown`: `/fix` builds it, then `/review`, `/verify` and `/finalize` run as for any spec.
- **`/refactor`** — Analyze 9 categories → propose (partial approval supported) → delegate to agent → verify → code review → test assessment → doc update. Auto-selects agent by file layer. Self-contained. Escalates to `/specify` if scope > 5 files.
- **`/security`** — On-demand security review. Target a file, directory, uncommitted changes, or full codebase (`--full`). Launches security-reviewer agent with constitution context. Reports Critical/High/Medium/Info with CWE identifiers and remediation. Read-only.
- **`/audit`** — Standalone adversarial whole-codebase audit for periodic "second opinion" quality reviews. Launches code-reviewer, architect, qa-engineer, and security-reviewer in **adversarial mode** with a structured Mislogic Hunt Checklist (naming lies, lying comments, off-by-one, cross-file contradictions, dead branches, contradictory configs, etc.). Reads recent `specs/*/review.md` to track recurring/unresolved issues across features. Anti-hallucination grounding: every finding must include a verbatim quote from the actual code; ungrounded findings are discarded by Phase 4 validation. Writes dated reports to `audits/YYYY-MM-DD-audit.md`. A broad audit also runs a structural lens (ratchets, concepts, variation points, placement), tracks themes with a machine check each, drafts a `## Theme triage` table for the user, and adds one checklist item per root cause; `--since-last` audits what changed since the previous report. Read-only for source code, not auto-committed, **not part of any workflow chain** — the audit gate makes it due after every 3 finished features.
- **`/review-pr`** — Strict review of a pull request that never went through the spec cycle: code-reviewer (constitution, architecture, existing patterns across the repository), security-reviewer, performance-analyst and qa-engineer in parallel, with a numbered criteria list taken from the linked issue's description and its reporter's comments (other comments are context; a comment describing someone else's implementation is never a requirement; the PR description is the author's claim to verify); points the criteria leave open go under "Open questions", outside the verdict; verdict APPROVE / APPROVE WITH WARNINGS / REQUEST CHANGES / BLOCK in chat. The PR's author comes from the code host, never from the tracker. The code host and the tracker are set by the developer (Question 11 of `/setup-wizard`): PR commands with `<N>` / `<KEY>` placeholders (GitHub and GitLab presets offered), `ISSUE_TRACKER` `jira` (through an MCP server you name) / `github` / `none`. `/research` reads an issue its topic names through the same keys.
- **`/decompose`** — Turns a request too large for one feature into a tree of tickets: an epic, tickets and subtasks as the number of slices asks, or new children under an existing Jira epic or ticket (`/decompose PROJ-123`). A shallow look at the project, then vertical slices, each changing what a user can observe end to end, the thinnest working path first, each under the size thresholds of one feature; outside work (another repository, provider console setup, credentials) is a dependency, never a slice, unless the repository is listed in `RELATED_WORKSPACES`. With two or more repositories listed there (`"backend API=.; web front end=../web-ws"`), one tree spans them: each slice is one repository's part, its title starts with that part's role, an agreement on the interface between the parts comes first and a check of the whole flow last, and the other repositories are read on a branch, never changed. Every issue follows one of two fixed templates, in English; you accept, change or cancel the whole tree before anything is saved. Writes `decompositions/YYYY-MM-DD-<slug>.md` (not committed); with Jira, after your yes, creates the issues and the links between them, and `/decompose decompositions/<file>.md` creates what a stopped run left out. Ends with `/research <key>` (or the slice's text) for each slice in dependency order. **Not part of any workflow chain.**
- **`/report-bug`** — Creates structured bug file in `bugs/` with status lifecycle (Open → In Progress → Fixed).
- **`/refresh-docs`** — Lightweight doc update using git delta. Tech-writer in Refresh Mode.
- **`/research`** — Investigates codebase + docs/ for related patterns. Signal-based external research (Context7 first). Displays report in console; saving it creates the feature directory `specs/<KEY|NNN>-name/` with `research-report.md` on its spec branch. Before saving, it gives the same size signal as `/specify` and offers a split.

## Artifact Storage

```
research/
  YYYY-MM-DD-topic-slug.md         # Research reports (/research) — exploratory, pre-spec

specs/
  001-user-auth/                 # Feature directories (ticket key or number)
    research-report.md           # /research report (optional)
    spec.md                      # /specify output
    history.md                   # Request and your answers, word for word (/specify, /verify)
    plan.md                      # /plan output
    research.md                  # /plan research (optional)
    data-model.md                # /plan entities (optional)
    contracts.md                 # /plan API contracts (optional)
    tasks/                       # /breakdown output
      README.md                  # Task index + dependency graph
      001-define-types.md        # Individual task files
      002-create-repository.md
      003-build-login-form.md
    gates/                       # Independent gate reports (/specify, /plan, /breakdown)
    verification.md              # /verify report
    escapes.md                   # Escape analysis (/finalize)

bugs/
  001-null-cart-total.md         # Bug reports (/report-bug or /verify triage)
  002-missing-auth-check.md      # Status: Open → In Progress → Fixed
```

- Feature dirs: `<KEY>-kebab-name` when the feature has a ticket (`PROJ-1305-user-report`; a GitHub issue `#123` is written `GH-123-user-report`), otherwise `NNN-kebab-name` — sequential numbering (001, 002, ...)
- Task files: `NNN-short-title.md` — sequential within feature
- Bug files: `NNN-short-description.md` — sequential, standalone
- Everything for a feature lives in one directory
- Labels that specs, plans and gate reports use (acceptance criteria, decisions, questions, risks, gate findings): `.claude/storage-rules.md` → "Labels"
- Full storage rules in `.claude/storage-rules.md`

## Hard Gates

| Transition | Gate |
|-----------|------|
| setup-wizard → constitute | User confirms generated config |
| constitute → onboard | User approves constitution |
| onboard → specify | Docs generated (existing) or skipped (greenfield) |
| specify → plan | spec-gate review, then the user approves the spec |
| plan → breakdown | plan-gate review (architect, security, qa lenses), then the user approves the plan |
| breakdown → execute | breakdown-gate review, then the user approves the task list |
| execute → verify | Automated hooks must pass |
| verify → done | User confirms acceptance criteria met |
| new feature spec | Audit gate: after every 3 finished features an `/audit` is due (`scripts/forge/audit-gate.py`); the user may start anyway with a recorded reason |

The user approves a spec or a plan by answering its items, one at a time, after reading its reader's version (`gates/<spec|plan>-reader.md`: the whole substance in plain words): the reuse and copy choices, destructive behaviours and open decisions, each with a default, and 2 or 3 statements to confirm (`.claude/commands/_approval.md`). This holds in autonomous mode too; there only the breakdown self-approves after a clean independent gate, and a gate that is off keeps its approval with the user.

**Independent gates**: before each HARD GATE of `/specify`, `/plan` and `/breakdown`, a fresh agent (a different model where possible; the breakdown-gate on sonnet, the plan-gate architect lens on `MODEL_ARCHITECT_LENS`) reviews the artifact adversarially against `.claude/checklists/<gate>.md` and writes `specs/<KEY|NNN>-*/gates/<gate>.md`; Criticals get one fix loop, and what stays open is shown at the gate. The checklists are project-owned (`**Gate**: on | off`), and `/finalize`'s escape analysis adds one check per defect that slipped past its gate.

## Automated Guardrails

- **PostToolUse hooks**: Type checking runs after every file edit
- **Build verification**: Runs the project's Type Check Command, Lint Command, and Build Command after each task to catch type errors, style violations, and bundler-specific failures
- **Self-repair loop**: When verification catches errors (tsc, lint, or build), a repair agent automatically fixes them (up to 3 attempts) before escalating
- **Check output out of context**: checks run through `scripts/forge/gate.sh`, which keeps the full output in `.claude/.gate-logs/` and prints only the result and the first errors; `-C <dir>` runs a check in another directory relative to the project root (a wrapper's source repo); heavy runs share slots across worktrees (`FORGE_GATE_SLOT_DIR` shares them across clones or projects)
- **Context guard**: a PostToolUse hook warns at 75 % and asks for a stop at 85 % of the context window, so batches pause at a safe point instead of being compacted mid-task
- **Review effort follows severity**: Critical findings are re-reviewed after the fix; Warning-only fixes are confirmed by the checks; repair agents run one effort level higher
- **Reuse check**: implementing agents search for existing code before every new export and report the result; following a neighbour's pattern is reported as a copy with its copy count, never as reuse; the code reviewer treats a semantic duplicate, or a second copy of a pattern without its shared definition, as Critical
- **Test lens**: every new or changed test faces "would it fail if the feature were broken?" in the per-task review and in `/review`; the per-task review also applies `_test-rules.md` (tests name what they prove, one test per shape, a test at each external boundary)
- **Structural quality**: the project binding `.claude/quality-profile.json` drives ratchets (counts that may only fall), the copy trigger (from the second copy), hub files and the canonical sources registry; `/review`'s Structural Check treats ratchet growth as Critical, and `/audit` tracks themes with a machine check each. Unset keys run the same steps by hand
- **Push guard** (autonomous mode only): a PreToolUse hook allows pushes only of feature branches to the configured remote, and denies force pushes, tags, remote deletions, pull request merges, `gh api` and settings writes, workflow dispatches, credential reads and git config that re-routes pushes
- **Comment and document truth**: `/review` (and `/review-pr`) lists, with `scripts/forge/comment-claims.py`, every comment, SQL `COMMENT ON` text and Markdown paragraph in the changed files that names a definition the change created or changed in another file, and a reviewer reports each sentence that is false in the final code as a Warning; `comment_lint.py` also judges `COMMENT ON` text and blocks process text about later tasks (C5)
- **Task review guard** (both modes): `/execute-task`'s code reviewer ends its review with `scripts/forge/task-review.py record`, which writes `specs/<feature>/reviews/task-<NNN>.md` with a hash of the reviewed code; a PreToolUse hook refuses the task's complete commit unless that record covers the code being committed and its verdict is not BLOCK, and `check-task-evidence.py` asks every newly Complete task for the record.
- **Nested-wait guard** (autonomous mode only): a PreToolUse hook refuses a runner's hand-back while an agent or background shell it launched has not finished; a real STOP, a loop guard and fail-open paths stay allowed
- **Pre-wave check** (autonomous mode): before a runner writes in a tree another runner used, `scripts/forge/wave-preflight.py` confirms a clean tree, no crash marker, no git operation in progress and the expected HEAD
- **Persistent memory**: Lessons learned carry across sessions
- **Agent specialization**: Domain-specific agents, not generic ones
- **Minimal changes rule**: Every task touches as little code as possible
- **Mandatory linting**: Must pass before task completion
- **Constitution compliance**: Checked in pre-flight before every task — commands guard against empty `constitution.md` and prompt the user to run `/constitute` first
- **Cross-task contracts**: Each task declares what it expects (preconditions) and produces (postconditions). Preconditions are verified before execution; postconditions after. Contract violations stop execution with upstream tracing
- **Review checkpoint gates**: Auto-placed at dependency convergence points and layer boundaries. User reviews preceding work before continuing in batch mode
- **Commit convention**: All commits follow Conventional Commits format. AI co-author attribution is off by default — no `Co-Authored-By` trailers, no AI mentions in commit messages. Opt-in during `/setup-wizard`. All workflow commits use scoped `git add` (specific files only, never `git add -A`)
- **Pre-squash safety check**: Before squashing WIP commits, workflows verify no commits were pushed to the remote — skips squash if history was already shared
- **Auto-compact**: In batch execution, pauses and prompts user-initiated compaction when the context guard asks for it (task count as the fallback without the hook)

## Pre-Populated Universal Rules

The constitution template comes with universal rules that apply to ALL projects regardless of language or framework. `/constitute` preserves these verbatim and only populates project-specific sections:

**Code Quality**: No dead code, no debug artifacts, no magic values, one function one job, early returns, keep functions short, consistent style within files.

**ALWAYS**: Read before write, handle both success and error paths, validate at boundaries, name things for what they are, test assumptions.

**NEVER**: Swallow errors silently, commit secrets, leave bare TODOs, modify outside task scope, guess at behavior.

**PREFER**: Explicit over implicit, composition over inheritance, flat over nested, boring over clever, existing patterns over new ones, small PRs over large.

**Workflow**: Minimal changes, semantic understanding before renaming, read-first principle, doc comments only where needed, check constitution and memory before every task.

Project-specific rules (architecture, naming conventions, type safety, testing, domain rules) are populated by `/constitute`.

## Wrapper Mode

Use wrapper mode when the Claude orchestration layer must wrap around an existing client project folder (a separate git repo) — keeping AI usage invisible to the client.

```
my-workspace/                    # Wrapper (your git repo)
├── .claude/                     # Commands, agents, memory
├── CLAUDE.md                    # Project config (Source Root = client-project)
├── constitution.md              # Project constitution
├── specs/                       # Feature specifications
├── docs/                        # Documentation
├── .gitignore                   # Ignores client-project/
└── client-project/              # Client's project (client's git repo, zero AI traces)
    ├── src/
    ├── package.json
    └── ...
```

### How it works
- All Claude artifacts stay in the wrapper root — nothing leaks into the inner project
- All source scanning (`/constitute`, `/onboard`, agents) targets the inner folder
- Git auto-commits apply to both repos — wrapper gets workflow commits, source repo gets per-task WIP commits that are squashed into one clean commit (`[TICKET-ID] - Description`, extracted from source branch name) when `/verify` approves the feature (or at `/fix`/`/refactor` final commit)
- `/execute-task` verifies no Claude artifacts were created inside the inner project

### Setup options
1. **Auto-detect**: Run `install.sh` normally, then `/setup-wizard` — it detects nested git repos and asks
2. **Pre-configure**: `install.sh --wrapper /path/to/workspace inner-folder` — sets up `.gitignore` entry upfront

## Greenfield Support

Works with empty/new projects:
- `/setup-wizard` interviews you about intended stack instead of scanning code
- `/constitute` builds constitution from user preferences + framework best practices
- `/specify` creates specs even when there's no existing code to reference
- `/plan` follows the constitution's scaffolding guide for file placement
- `/breakdown` includes infrastructure tasks (create directories, install packages)

## Customization

After running `/setup-wizard`:
- `.claude/agents/*.md` — Add domain-specific knowledge
- `.claude/memory/MEMORY.md` — Pre-seed with known patterns
- `CLAUDE.md` — Adjust workflow steps
- `constitution.md` — Add project-specific rules
- `.claude/settings.json` — Modify hooks and plugins
- `docs/` — Project documentation. Implementing agents write doc comments only on exported or public API whose name and types do not say it all; tech-writer generates feature-level docs at `/finalize` time

## Template Files

The `.claude/templates/` directory contains raw templates with `{{PLACEHOLDER}}` variables. Consumed by `/setup-wizard` and can be deleted after setup.

## License

MIT
