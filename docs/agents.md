# Agents

Forge does most of its work through specialist agents: separate Claude subagents, each with its own instructions, tools and model. The commands (`/frg:implement`, `/frg:review`, `/frg:plan` and the rest) are the orchestrators. They decide what has to happen, pick an agent, hand it a prompt and check what comes back. The agents do the writing, reviewing and testing.

This page explains what each agent is for, which model it runs on, when `/frg:setup-wizard` creates it, and which commands call it. The commands themselves are described elsewhere: see [setup and configuration](setup-and-configuration.md), [spec to tasks](feature-flow-spec-to-tasks.md), [build to finish](feature-flow-build-to-finish.md), [other commands](other-commands.md) and [autonomous mode](autonomous-mode.md).

## Where agents live

| What | Where (in your project) |
|------|-------------------------|
| The agents Claude Code actually uses | `.claude/agents/<name>.md` |
| The templates they were generated from | `.claude/templates/agents/<name>.template.md` (kept in the project: a re-run of `/frg:setup-wizard` reads them) |
| Baselines for update merges | `.claude/agents/.baseline/<name>.md` |
| The values that were filled into the templates | `.claude/project-config.json` |

An agent file is a template with placeholders (`{{FRAMEWORK}}`, `{{LANGUAGE}}`, `{{PROJECT_PATHS}}`, `{{TYPE_SAFETY_RULES}}`, the model tier and so on) filled in by `/frg:setup-wizard`. The wizard is told to keep the full template content, replace the placeholders, and then *add* what it learned about your project (detected patterns, or framework best practice on a greenfield project). It must never remove template content.

**Why baselines exist.** Right after generating the agents, the wizard saves a second copy of each one: the template with placeholders filled in, but without the project-specific additions. That copy is the baseline. When you later run `update.sh`, it builds the new template version with the same values, finds from the baseline and Forge's git history which shipped text your agent started from, and applies only the template's own changes, so your edits and the wizard's additions survive. What happens when both changed one line, and without a baseline, is in [install, update and files](install-update-files.md#three-way-merge-for-agents-and-claudemd). `update.sh` only merges agents that already exist in `.claude/agents/`; it does not create agents your project never had (re-run `/frg:setup-wizard` for that). See [install, update and files](install-update-files.md).

Source: `.claude/commands/frg/setup-wizard.md` (3.2, 3.2.1), `update.sh`

## Forge's own agents

An agent file marked `# Forge-owned` in its frontmatter belongs to Forge. `install.sh` and `update.sh` copy it to `.claude/agents/`, an update replaces it, and the setup wizard does not tailor it or list it in `CLAUDE.md`. It has no template and no baseline.

- **`runner`** runs a whole command or phase for `/frg:conduct`: it launches the specialists, the checks and the reviews, writes specs, reports and records, and reports back. It changes no source file; a hook refuses that (see [machine checks](machine-checks.md#runner-guard)). It has every tool a subagent can have, and takes the model and effort the conductor passes.

- **`spec-reviewer`** is the independent reviewer of the spec-gate, the breakdown-gate and the light plan, and the reader of a [tree of tickets](other-commands.md#step-by-step-single-repository). It checks the document against the project's rules and the checklist its prompt names, and reports. It has no tool to edit a file or to start an agent; that it writes no other file is an instruction (it keeps the tool that writes its report, and the shell). The command that starts it chooses its model.

- **`scout`** reads the code for a request for [`/frg:light`](light-path.md) and `/frg:research`: what exists, what is missing and what builds on it, what must change with counted places, what the request leaves open, what is needed from outside. It proposes nothing, writes only the task's `research-report.md`, has no tool to edit or to start an agent, and runs with the session's model and effort (its file says `model: inherit`), in a context of its own, so the session stays small.

**Your project has an agent of that name.** Only one agent can have a name, so yours stays and Forge's is not installed; the installer and the updater say so. When you add yours later, the next update backs Forge's file up and removes it; until then Claude Code may take either. The commands use a `general-purpose` agent in its place. Rename yours and run `update.sh` to get Forge's.

**A session that was open during the update** may not find the new agent. Claude Code picks up new agent files by itself in most sessions, but not in all (`claude -p` did not in our check). A session that does not find it uses `general-purpose` and tells you; restart it.

Source: `.claude/agents/`, `.claude/hooks/forge/own_agent.py`, `install.sh`, `update.sh`

## How a command launches an agent

Every command launches an agent by its name, so Claude Code uses the agent's own frontmatter: its model, its effort and its `tools:` list. The agent's file is its system prompt and is never pasted into the prompt. The one exception to the model is named under "Model tiers" below.

**What goes into the prompt.** The command that launches an agent writes the agent's prompt, and the session running the command fills it in. The rule for that is written once, in `.claude/rules/forge.md` → "Prompts for Agents", and each agent launch in the commands points to it with one line. The fixed text of the prompt, every `Instruction: "…"` line and every section the command says to paste go in unchanged and whole, never replaced by a path. The parts the command asks the session to fill (a bracketed part, a listed input, a brief or a note it names) get exactly that. Beyond that, the session adds only facts, each with its source: file lists, script outputs, decisions quoted from the spec, the diagnosis or `history.md`, your words quoted, and on a re-review the earlier findings. It may add a line on how to work that the command's own steps need (do not commit, because the command commits; the report format the next step reads), but no other instruction and no judgement of its own, such as "note it as Info" or "do not flag missing tests". If it disagrees with a finding, it says so after the agent reports.

**The project's rules.** An agent of yours that writes or reviews code starts with the sections of `constitution.md` that govern the files its prompt names; a hook adds them ([machine checks](machine-checks.md#rules-delivery)).

**Missing agents.** Not every project gets every agent, so the commands are written to cope. A review phase whose agent is missing is skipped and the report says so (`/frg:review` hands the performance questions to the code-reviewer instead when there is no performance-analyst). `/frg:audit` runs with whichever of its four agents exist and stops only when none do. A gate reviewer without its agent runs as a general-purpose agent with the same prompt. Task assignment falls back to `architect`.

**Tool lists.** Every template has a `tools:` line. Most agents get Read, Edit, Write, Bash, Agent and the context7 documentation server. The exceptions: the code-reviewer has no Edit, the ac-verifier has neither Edit nor Write (verification is read-only), the tech-writer has neither Agent nor context7, and the four browser agents (ac-verifier, design-auditor, frontend-engineer, runtime-debugger) also get ToolSearch and the Chrome DevTools server. Glob, Grep, WebFetch, WebSearch and other MCP servers (a Figma server, for example) are not in any list; a project that needs one adds it to the agent's `tools:` line.

## Model tiers

`/frg:setup-wizard` (Question 7) groups the agents into three tiers by how much reasoning their work needs, and asks which model each tier should use.

| Tier | Default | Choice | Agents | Why |
|------|---------|--------|--------|-----|
| **Think** (design) | opus | opus or sonnet | architect, api-designer, security-reviewer | Design decisions, interface contracts and security analysis need deep reasoning |
| **Do** (implementation) | sonnet | sonnet or opus | backend-engineer, frontend-engineer, mobile-engineer, db-engineer, devops-engineer, migration-engineer, runtime-debugger, performance-analyst, design-auditor | Building code along established patterns benefits from speed |
| **Verify** (review and tests) | sonnet | sonnet or opus | code-reviewer, ac-verifier, qa-engineer | Needs to understand intent, not design from scratch |

The tech-writer is outside the tiers: its template says `sonnet`, whatever you choose. `/frg:onboard` overrides that (see below).

The answers are stored as `MODEL_THINK`, `MODEL_DO` and `MODEL_VERIFY` in `.claude/project-config.json` and written into each agent's `model:` line. Effort is fixed in the templates: `high` for the Think tier, `medium` for everyone else. A project may edit either later.

**The session itself** has a tier too. The commands that plan (`/frg:light` up to the approval, `/frg:decompose`, `/frg:research`, `/frg:specify`, `/frg:plan`, and `/frg:fix` while the cause is not known) want `MODEL_THINK` at effort `high` and ask you when the session runs below that; for the build of an approved light plan `MODEL_DO` at `medium` is enough ([the model and the effort](light-path.md#the-model-and-the-effort)). `CLAUDE_CODE_EFFORT_LEVEL` in your environment overrides the effort of the session and of every agent.

Some commands override an agent's model for one call:

- **The plan-gate architect lens** runs on `MODEL_ARCHITECT_LENS` from `.claude/project-config.json`, whichever agent runs it. When the key is missing it uses the `MODEL_DO` value, so by default the architect lens is a Sonnet review even though the architect agent itself is Think tier. Set the key to the `MODEL_THINK` value to turn this off. The security and QA lenses keep their own models.
- **The light model** (`MODEL_LIGHT`, missing = `haiku`) is used by `/frg:conduct` for the wave runner, the subagent that runs `/frg:implement` for one wave and only orchestrates. It also does the codebase searches of the commands. The implementing agents and reviewers it launches keep their own models. A relaunch after a failed or blocked wave runs on `MODEL_DO`. See [autonomous mode](autonomous-mode.md).
- **The tech-writer in `/frg:onboard`** runs on `MODEL_THINK` (missing = `opus`): it writes the documents once and every later command reads them. In `/frg:finalize`, `/frg:fix` and `/frg:refresh-docs` it keeps its own model, `sonnet`.
- **The bug pass and the verification of `/frg:review-pr`** are `general-purpose` agents on `opus`. The [independent review](autonomous-mode.md#the-independent-review) starts its session on `sonnet`; the review agents keep their own models.
- **Repair agents in `/frg:implement`** (the agent that fixes code-review findings) run one effort level above the agent's own (`medium` to `high` to `xhigh`, never `max`).

Neither `MODEL_ARCHITECT_LENS` nor `MODEL_LIGHT` is asked by the wizard; you add them to `project-config.json` by hand if you want a non-default value.

Source: `.claude/commands/frg/setup-wizard.md` (Question 7, 3.1), `.claude/commands/_independent-gate.md`, `.claude/commands/frg/conduct.md`, `.claude/commands/frg/finalize.md`, `.claude/commands/frg/implement.md` (3.3)

## Which agents your project gets

`/frg:setup-wizard` decides from the project type and the stack it detected.

| Condition | Agents created |
|-----------|----------------|
| Always | code-reviewer, qa-engineer, runtime-debugger, tech-writer, security-reviewer |
| Web frontend detected (react-dom, vue, svelte, angular, ...) | frontend-engineer |
| Mobile only (react-native without react-dom) | mobile-engineer instead of frontend-engineer |
| Backend framework (Express, NestJS, FastAPI, ...) | backend-engineer |
| Core or library code without a backend framework | architect instead of backend-engineer |
| Frontend and backend | frontend-engineer, backend-engineer and architect |
| Library or package | architect |
| Database layer (Prisma, TypeORM, Sequelize, Mongoose, Knex, Drizzle, SQLAlchemy, ...) | db-engineer |
| Docker or CI (Dockerfile, `.github/workflows/`, `.gitlab-ci.yml`) | devops-engineer |
| Frontend with a styling framework | design-auditor |
| REST or GraphQL API | api-designer |
| Frontend or API project | performance-analyst |
| Existing code with deprecated code or migration keywords in recent commits | migration-engineer |
| Mobile framework (React Native, Expo, Flutter, Swift/Xcode, Kotlin/Android) | mobile-engineer |
| Acceptance-criteria verification not switched off (Question 8) | ac-verifier |

Source: `.claude/commands/frg/setup-wizard.md` (3.2)

## How tasks are assigned to agents

`/frg:breakdown` and `/frg:fix` choose the implementing agent from one table, `.claude/commands/_agent-assignment.md`, by looking at which files the change touches:

| Files in... | Agent |
|-------------|-------|
| Domain models, interfaces of repositories and use cases, contracts, architectural decisions; state management that carries business rules | architect |
| API endpoints, controllers, middleware, services, server-side logic; implementations of use cases and repositories (in an app: the specialist of its layer) | backend-engineer |
| UI components, styles, routes, composables, stores | frontend-engineer |
| Mobile screens, navigation, native modules, platform code, app lifecycle | mobile-engineer |
| Core and UI changed together, tightly coupled | architect first, then frontend-engineer |
| Bug investigation with runtime symptoms | runtime-debugger |
| Performance-critical path or optimisation | performance-analyst |
| Auth, secrets, input validation, security hardening | security-reviewer |
| Database schemas, migrations, queries, seed data | db-engineer |
| API contract design, OpenAPI specs, endpoint structure | api-designer |
| CI/CD, Docker, deployment config, infrastructure | devops-engineer |
| Data migration scripts, backward-compatibility layers | migration-engineer |
| Accessibility, design system compliance, UI audit | design-auditor |
| Shared utilities, type definitions, cross-cutting code | the Do-tier specialist of the layer the files sit in (architect when there is none) |
| Unclear or mixed | the Do-tier specialist of the layer holding most of the files (architect when there is none) |

Three rules sit around the table. If the chosen agent does not exist in `.claude/agents/`, the command uses the implementing specialist of the layer the files sit in (`backend-engineer`, `frontend-engineer`, `mobile-engineer`), else `architect`; when none of them exists, `/frg:fix` launches a `general-purpose` agent with the chosen row's role, while `/frg:breakdown` stops ("no agent fits task N: add one"), and `/frg:implement` refuses a task whose agent has no file in `.claude/agents/`. A task that needs two agents is two tasks. Tests are written by the agent that changes the code under test, in the same task; only a dedicated end-to-end test task goes to the qa-engineer. And a project may add rows for *isolated* directories (generated code, a held-out test set) that only one agent may touch; every other agent treats them as read-only.

`/frg:breakdown` adds a nuance for *mechanical* tasks (boilerplate whose output is fully determined by its inputs): see [which agent gets a task](feature-flow-spec-to-tasks.md#which-agent-gets-a-task). The performance-analyst and security-reviewer get individual tasks only when the task itself is mainly performance or security work, because both review every change in `/frg:review` anyway.

Source: `.claude/commands/_agent-assignment.md`, `.claude/commands/frg/breakdown.md`

## What all implementing agents share

A generic Claude asked to "add an endpoint" will happily write a fresh helper next to an existing one. Forge's implementing agents (architect, api-designer, backend, frontend, mobile, db) are built to resist that.

- **Reuse check.** Before writing any new exported symbol (function, type, constant map, component, database function or view), the agent searches the source by name, by signature and by meaning, and reuses or extends what exists. It never writes the second copy of a block: it uses or extracts the shared definition when that stays within the task's files and their direct consumers, and otherwise stops and reports the copy. A stop is not a failed check: the command shows you the reason and asks (a runner returns it as a blocker), instead of sending a repair agent after it. With the full rule, before copying a neighbour's pattern it counts that pattern's copies (`scripts/forge/ratchet.py copies`, or a text search when ratchets are not set up). A copy the user's answer keeps stays. It reports one `Reuse check:` line per new export, stating what it searched, what it found and what it decided. The code-reviewer does not trust these lines and repeats the search (see [machine checks](machine-checks.md)).
- **Comment rule.** A doc comment only on public API whose name and types do not already say it all, one or two lines; inline comments only for a reason, an invariant, a non-obvious decision or a file that must stay in step. Never ticket, spec, AC, task or phase ids, dates or history in a comment. The devops-engineer and migration-engineer carry the same rule.
- **Test rules.** Tests follow `.claude/commands/_test-rules.md`.
- **Library documentation.** In a run of `/frg:implement` or `/frg:fix` the agent reads the documentation of each library feature whose behaviour at run time its change relies on, in the installed version, once per task, and reports the source. What the plan already settled is not looked up again.
- **The machine is the user's.** Every agent, reviewers included, reads this rule in `.claude/rules/forge.md`: no random fuzzing, load or stress test unless you asked for it. A probe with damaged or foreign input is a few chosen cases, one after another, with a limit on time and memory; more is proposed in the report.
- **Scope.** Read before editing, check `constitution.md` and `.claude/memory/MEMORY.md` first, change only what the task needs (consolidating a copy the change touches is allowed), run the type checker and linter afterwards.

The agent files carry a short form of the reuse and comment rules. The full form, with the count of copies and the report line, is in the prompt that `/frg:implement` and `/frg:fix` paste (`_implement-pipeline.md` → "Implementer Rules"), and replaces the short one. The short form is what a repair agent works by, and an agent you launch directly.

When `/frg:implement` launches one of them it adds its own rules on top: the task's files, change details, criteria and the decisions it cites (verbatim, with their source), the constitution sections that govern those layers, the search scopes and registry for the reuse check, the "Existing types" rules pasted verbatim, and "make only the changes described". See [build to finish](feature-flow-build-to-finish.md).

## Summary

| Agent | Job in one line | Tier | Created when | Called by |
|-------|-----------------|------|--------------|-----------|
| architect | Core and domain layer design and code; structural reviewer | Think | Core/library, library, or frontend+backend | `/frg:implement`, `/frg:fix` (assigned or fallback); `/frg:plan` plan-gate architect lens; `/frg:audit` |
| api-designer | Contract-first API and schema design | Think | REST or GraphQL API | Assigned tasks only (`/frg:implement`, `/frg:fix`) |
| backend-engineer | Endpoints, services, middleware, server logic | Do | Backend framework | Assigned tasks only |
| frontend-engineer | Components, styling, routes, client state | Do | Web frontend | Assigned tasks only |
| mobile-engineer | Screens, navigation, native modules, builds | Do | Mobile framework | Assigned tasks only |
| db-engineer | Schema, migrations, queries, indexes | Do | Database layer | Assigned tasks only |
| devops-engineer | CI/CD, Docker, environments, build speed | Do | Docker or CI | Assigned tasks only |
| migration-engineer | Breaking changes via expand-contract | Do | Migration signals in history | Assigned tasks only |
| runtime-debugger | Traces runtime errors to their source | Do | Always | `/frg:fix` (diagnosis of runtime bugs); assigned tasks |
| performance-analyst | Measures and removes bottlenecks | Do | Frontend or API | `/frg:review`, `/frg:review-pr`; assigned tasks |
| design-auditor | Design match, accessibility, responsiveness | Do | Frontend with styling framework | Assigned tasks only |
| code-reviewer | Reviews changed code against constitution and patterns | Verify | Always | `/frg:implement` (every task), `/frg:review`, `/frg:review-pr`, `/frg:fix`, `/frg:audit` |
| ac-verifier | Checks acceptance criteria against the running app | Verify | AC verification on | `/frg:verify` |
| qa-engineer | Tests, coverage gaps, test strength | Verify | Always | `/frg:plan` plan-gate QA lens, `/frg:review`, `/frg:review-pr`, `/frg:fix`, `/frg:audit`; end-to-end test tasks |
| security-reviewer | Security review with CWE ids | Think | Always | `/frg:plan` plan-gate security lens, `/frg:review`, `/frg:review-pr`, `/frg:security`, `/frg:audit`; security tasks |
| tech-writer | Maintains the project's `docs/` folder | sonnet (`MODEL_THINK` in `/frg:onboard`, see "Model tiers") | Always | `/frg:finalize`, `/frg:onboard`, `/frg:refresh-docs`, `/frg:fix` |

"Assigned tasks" means the agent runs only when the task-assignment table picks it: through the task's Agent field in `/frg:implement`, or the agent `/frg:fix` selects.

## The agents

### architect

The designer of the core: domain models, the interfaces of repositories and use cases, state with business rules, module boundaries and the types that form domain contracts. Building behind those interfaces is the engineers' work. Its template is built around SOLID and the layers your constitution sets (in a project with a domain layer: presentation and data both depend on the domain, never the reverse, and presentation does not orchestrate use cases), no abstraction without a present need, plus the project's error-handling pattern. It runs the shared reuse check and comment rule, and for a design question its report has an "Architecture Decision" shape (context, decision, components, dependencies, trade-offs); for an implementation task it reports as the task prompt asks.

It has a second life as a reviewer. In `/frg:plan` it is the architect lens of the plan-gate, checking traceability from ACs to plan items, module boundaries, responsibility placement, contracts, reuse decisions, variation points and copies (the architect section of `.claude/checklists/plan-gate.md`), on the `MODEL_ARCHITECT_LENS` model. In `/frg:audit` it hunts cross-module contradictions ("two files that can't both be right") and runs the structural lens that measures duplication and single sources. It is also the fallback whenever the assignment table names an agent the project does not have.

Source: `.claude/templates/agents/architect.template.md`

### api-designer

Designs APIs contract-first: resource naming and status codes for REST, types and input types and Relay pagination for GraphQL, versioning, a standard error shape (machine code, human message, details the client can act on, never internals). These are defaults for a new API: your existing API, the feature's `contracts.md` and the constitution win. Its rules: reuse existing contracts, payloads and error codes; define the schema before implementing; document every error case; never break existing consumers without versioning; implement an approved `contracts.md` as written, and report a change it needs. No command calls it by name; it works on tasks the assignment table gives it (API contract design, OpenAPI specs, endpoint structure).

Source: `.claude/templates/agents/api-designer.template.md`

### backend-engineer

Builds server-side code; the template draws the line itself: "this agent builds, architect designs". It validates all external input at the boundary, keeps business logic in services rather than controllers, uses parameterised queries and transactions, never exposes internal errors or stack traces, distinguishes client from server errors, and never hardcodes secrets. Shared reuse check, comment rule and test rules apply.

Source: `.claude/templates/agents/backend-engineer.template.md`

### frontend-engineer

Builds UI components, styling, routes and client state along SOLID, DRY and KISS. Its styling rules are specific: edit styles on the targeted component, and on a parent or wrapper only when the cause is there and its file is in scope; look for specificity conflicts before reaching for `!important`; confirm in a browser screenshot that a style change took effect. It checks components in loading, error, empty and populated states. It is one of the browser agents (Chrome DevTools tools).

Source: `.claude/templates/agents/frontend-engineer.template.md`

### mobile-engineer

The mobile counterpart: typed navigation and deep links, native modules, app lifecycle, permission requests that degrade gracefully, a defined behaviour without a network (offline data where the spec asks for it), 60 fps rendering, iOS and Android build configuration. It runs the app on a simulator only when the task asks for it, since the command builds the project itself, and never writes platform-specific logic without a platform guard. Created instead of the frontend-engineer for mobile-only projects.

Source: `.claude/templates/agents/mobile-engineer.template.md`

### db-engineer

Schema design (3NF unless a performance reason is documented, NOT NULL by default, real data types, constraints in the database rather than only in code), migrations and query optimisation. Its migration rules: one logical change per migration, an applied migration is never edited, a down migration unless the project is forward-only, never mix data and schema changes, run only against a local or test database, and never delete data unless the task records the user's approval; without it the step is left out and reported as "needs approval". An index is added where it pays, with the query it serves.

Source: `.claude/templates/agents/db-engineer.template.md`

### devops-engineer

Dockerfiles (multi-stage, pinned base images, non-root, health checks), CI pipelines on every PR and push to your default branch (cheapest checks first, cached dependencies), environment and secret handling, build speed, and mobile CI (Fastlane, signing, store uploads). These are defaults: the project's own pipelines win. It never commits or prints secrets, pins versions (by commit SHA beside a secret), never deploys or changes cloud, repository or CI settings, and lists in its report what only the first pipeline run can confirm. It reuses existing scripts and jobs but has no formal reuse-check line.

Source: `.claude/templates/agents/devops-engineer.template.md`

### migration-engineer

For breaking changes and data migrations done safely. Everything follows expand-contract: add the new path alongside the old, move consumers over, and only then remove the old. A change whose consumers all sit in the repository and move in the same task is made directly. Each step is reversible or waits for your recorded approval, data migrations get a named backup, a dry-run mode and batching, run only on a local or test database, and deprecations get usage logging and a timeline that you or the plan set. Its report is a migration plan with risk and rollback per step.

Source: `.claude/templates/agents/migration-engineer.template.md`

### runtime-debugger

On its own, this agent runs a fixed loop: observe (screenshot, browser console, server logs), then for each error trace the stack to file and line, find the root cause, apply the smallest fix, wait until the change is live and check again. It works on the errors you asked about and reports others. A fix that does not remove the error is undone (its own edit only) before the next attempt, with at most three attempts per error before it stops and reports. It finishes with a type check, a lint pass and a debugging report; launched directly, it notes a recurring pattern in `.claude/memory/MEMORY.md`.

In `/frg:fix` it is used more narrowly: when the bug is a runtime error, `/frg:fix` launches it to *diagnose only* (exact error, root-cause file and line, why it happens, suggested minimal fix) and to change no file, memory included. The fix itself is made later by the agent the assignment table picks, after you approve the diagnosis.

Source: `.claude/templates/agents/runtime-debugger.template.md`, `.claude/commands/frg/fix.md` (2.1)

### performance-analyst

Measures before and after and fixes the biggest bottleneck first: bundle size and code splitting, N+1 queries, independent remote calls made one after another, caching, Core Web Vitals, and mobile startup, memory, battery and frame rate. It stops when targets are met. In a review it reads code only: it measures nothing and changes no file. In `/frg:review` it receives the plan's "Runtime" section and a fixed list of scale questions (N+1 queries, sequential independent calls, write paths with no Runtime row, what happens on a retry) and rates findings High, Medium or Low. `/frg:review-pr` gives it the same questions. Without a performance-analyst, `/frg:review` and `/frg:review-pr` give the questions to the code-reviewer instead.

Source: `.claude/templates/agents/performance-analyst.template.md`, `.claude/commands/_final-review.md` (Phase 3), `.claude/commands/frg/review-pr.md` (Phase 4)

### design-auditor

Compares the implementation with a design reference (a Figma screenshot or design spec it is given), audits accessibility against WCAG 2.1 (semantic HTML, ARIA, keyboard navigation, contrast ratios, labels), checks responsiveness at 320, 768, 1024 and 1440 px, and checks native mobile UI against platform conventions. In an audit it documents issues and suggests fixes and changes no file; in a task it makes the fix. What it could not check is marked so, never passed; a failure that keeps someone from using the feature is critical. No command calls it by name.

Source: `.claude/templates/agents/design-auditor.template.md`

### code-reviewer

The reviewer every change passes through. Its checklist: constitution first (a violation is always critical, never downgraded, and test files count as code; a PREFER line or a guideline is advice, and a checklist item that names a rule's severity, as the one on needless doc comments does, keeps it); architecture and patterns; type safety; security basics; code quality; known pitfalls in MEMORY.md. Two things make it stricter than a generic review:

- **Duplication is critical**, except inside test files, where it is a warning unless a rule of your project that names test code is stricter (the general rule against second copies does not count). A semantic duplicate of existing code (same behaviour, other name or signature) is critical. It checks each new export against the implementer's `Reuse check:` lines, searches for itself and names the search it ran. Repeating a neighbour's pattern a second time without the shared definition breaks the constitution's extraction rule.
- **Comments are checked mechanically.** It runs `scripts/forge/comment_lint.py`; each flagged line is critical unless it reports it as a false positive with a reason. What the script cannot see (restating comments, doc comments on private code) it judges itself.

Its verdict is APPROVE, WARNINGS or BLOCK, set by the findings (any Critical is BLOCK, any Warning is WARNINGS), with findings sorted into Critical, Warning, Suggestion and Info. Each finding names the checklist item or rule that failed and quotes the code; the report also lists the search run for each new export and the lines it judged false positives. It has no Edit tool: it reports, it does not fix.

Where it runs: in `/frg:implement` after every task, with the task-review and test-lens checklists, the list of new exports, the copy count and the comment-lint output, ending with `scripts/forge/task-review.py record`, which writes the review record the hooks check; in `/frg:review` for the adoption check (does the code go through the registered single definitions?), the comment-truth check, and the performance questions when there is no performance-analyst; in `/frg:review-pr` at maximum strictness, where the command sets the severities itself after a verification; in `/frg:fix` on every change, with the same inputs as the task review; its record goes into `.claude/wip.md` (it may never replace the review with a self-review); and in `/frg:audit` as the main mislogic hunter.

Source: `.claude/templates/agents/code-reviewer.template.md`, `.claude/commands/frg/implement.md` (3.3)

### ac-verifier

Proves the spec's acceptance criteria by observing the running application rather than by reading code. It works in phases:

1. **Tests first.** It looks for tests whose title starts with the AC id and the spec tag (for example `AC-3 [spec-007]:`) and runs them by name. Tests that really ran and passed make the AC `PASS (tests)`; a skipped one proves nothing, and the AC is checked another way; browser and API checks are only for what tests do not cover, since they cost far more.
2. **Classify** each remaining AC as frontend (browser), backend (API call) or manual (needs an account nobody gave it, a device, a screen reader, or a write in a production or shared environment). A sign-in, an account or a check that you hand over makes the criterion checkable. If the browser tools or the API base URL are unavailable, or the mode rules them out, those items become code-reading checks.
3. **Verify** one AC at a time: navigate, set up preconditions through the app itself, act, wait, snapshot, check the console and network; or call the endpoint and confirm side effects with a follow-up read.
4. **Report** a table with a status and concrete evidence for every AC. Code-reading results are marked `(code)` so you can tell them apart.

It never modifies source code, respects the configured mode (`auto`, `browser-only`, `api-only`), and when a tool fails mid-run it falls back to code reading for the rest rather than aborting. Only `/frg:verify` calls it; without it, `/frg:verify` reads the code itself.

Source: `.claude/templates/agents/ac-verifier.template.md`, `.claude/commands/frg/verify.md` (3.2)

### qa-engineer

Writes and judges tests. Its philosophy: test behaviour, not implementation; what a break would lose decides which behaviours get a test and how deep; one shape gets one test, not one per value; mock external dependencies, not your own modules, and give boundary-crossing behaviour a real boundary test. Its stricter rules: assertions a wrong value would fail (never compare a table with a literal copy of itself; pick the proof that would kill a plausible mutant); mocks and fixtures typed from the source types; a test that proves an AC starts its title with the AC id and spec tag so the ac-verifier can find it; tests must be run, since unrun tests do not count; never weaken an assertion to make a test pass.

What it does depends on the caller. In `/frg:plan` it is the QA lens of the plan-gate (every AC has a verification level that can actually observe it, deterministic tests for concurrency, correct counts). In `/frg:review` and `/frg:review-pr` it only assesses: coverage gaps, untested ACs, behaviours with no test, guard or reason, test strength, against the test rules and the test-lens checklist; it rates each gap, says "gaps found" when any is Critical or a Warning, and writes no tests. In `/frg:fix` it checks the fix's own tests independently (would the regression test fail without the fix, does an old test still assert the changed behaviour) and writes a test only for a gap it names. In `/frg:audit` it reports untested public business logic as blind spots. It writes tests as an implementer only for dedicated end-to-end test tasks.

Source: `.claude/templates/agents/qa-engineer.template.md`

### security-reviewer

Reviews for exploitable vulnerabilities: injection, authentication and authorisation, sensitive data in code, logs or responses, vulnerable dependencies, configuration (CORS, security headers, rate limiting), input validation, client-side storage of secrets, and unsafe patterns such as `eval` or path traversal. Every critical or high finding names an exploit path and carries a CWE id and a remediation; a hardening gap without such a path is medium or info. It checks that a client-supplied id belongs to the caller, and runs the ecosystem's dependency audit when a manifest or lockfile is under review. It is told to avoid false positives, not to flag protections the framework already provides, and to skip checks that do not apply to the project type. It proves a flaw by reading the code; a fuzz or load test is a proposal in the finding, never a run.

It runs in `/frg:plan` as the security lens of the plan-gate (server-side access control for every new resource, privileged code, secrets never reaching a client, ownership checks on client-supplied ids), in `/frg:review` on every changed file (a finding that breaks a constitution rule is critical), in `/frg:review-pr`, in `/frg:security` for on-demand scans (one per module on larger codebases, report only), and in `/frg:audit` as a drift scan of code no recent feature touched. The assignment table also gives it implementation tasks about auth, secrets and hardening.

Source: `.claude/templates/agents/security-reviewer.template.md`

### tech-writer

Owns the project's `docs/` folder (overview, architecture, features, API, guides). It does not own source comments: those belong to the implementer and the code-reviewer, and the tech-writer only corrects a doc comment the change made wrong, never adds one. Its principles: document only what is implemented, read only what the prompt lists, the area of a document it creates, the files that decide a rule, and a caller or test of what it documents, update an existing file before creating a new one, wrong docs are worse than none. Every document it writes has the same [structure](setup-and-configuration.md#the-structure-of-a-document), and every new one is [researched the same way](setup-and-configuration.md#how-a-new-document-is-written), whichever command asked for it. It skips docs for internal refactors, bug fixes that restore expected behaviour, and type-only or test-only changes.

It has three modes, chosen by its prompt:

| Mode | Called by | What it does |
|------|-----------|--------------|
| Normal | `/frg:finalize`, `/frg:fix` | Documents one finished feature from its spec, plan and changed files, or one fix from its cause and changed files |
| Onboarding | `/frg:onboard` | Reads one area of the codebase and writes its documents, or the overview and architecture (it never touches source files in this mode) |
| Refresh | `/frg:refresh-docs` | Updates docs for source files changed since the docs were last updated, including removed APIs, and creates the planned documents for new areas |

`/frg:refresh-docs` checks afterwards that the tech-writer changed no logic (type check and lint) and reverts it if it did.

Source: `.claude/templates/agents/tech-writer.template.md`, `.claude/commands/_project-docs.md`, `.claude/commands/frg/finalize.md`, `.claude/commands/frg/onboard.md`, `.claude/commands/frg/refresh-docs.md`

## Changing agents in your project

The generated agents are yours. You can add project rules to any of them, change a model or effort, or add a tool such as a Figma server to a `tools:` line. Keep the baselines in `.claude/agents/.baseline/` untouched: they are what lets `update.sh` bring in new template rules without overwriting your edits. During `/frg:implement`, a review finding whose fix would reword an agent file, `CLAUDE.md` or `project-config.json` is reported to you rather than fixed automatically.
