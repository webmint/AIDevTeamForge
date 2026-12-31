# Setup and configuration

This page explains the one-time setup of a project that has Forge installed, and every place where Forge can be configured afterwards. It covers three commands, run once each and in this order:

| Order | Command | What it gives you | When |
|-------|---------|-------------------|------|
| 1 | `/frg:setup-wizard` | `CLAUDE.md`, the agents, settings, memory, a constitution stub, `docs/` stubs, the project config and the quality profile | Right after `install.sh` |
| 2 | `/frg:constitute` | The real `constitution.md`: the project's rules | After the wizard |
| 3 | `/frg:onboard` | Real documentation of the existing code in `docs/` | Existing projects only, after `/frg:constitute` |

After these three, name a task in a new session (see [the normal way](light-path.md)). How the files get into your project in the first place is in [install, update and files](install-update-files.md).

---

## 1. /frg:setup-wizard

The wizard looks at your project, asks you a set of questions, and writes every configuration file Forge needs. It reads its templates from `.claude/templates/`, fills in the placeholders (`{{FRAMEWORK}}`, `{{MODEL_DO}}` and so on) and writes the results. It never guesses: whatever it cannot detect, it asks.

### 1.1 What it detects before asking anything

**Workspace mode.** First it looks for nested git repositories one level down (ignoring hidden folders and `node_modules`). This decides whether the project is *standalone* (Forge files and source code in one repository) or a *wrapper* (Forge files live in the outer folder, the client's source code is a separate repository in a subfolder). If it finds one nested repository it asks whether this is a wrapper around it; with none it asks whether you want a wrapper anyway; with several it asks which one is the source. The answer becomes the **Source Root**: `.` for standalone, the folder name for a wrapper. All later scanning (by this wizard, `/frg:constitute`, `/frg:onboard` and the agents) looks inside the Source Root, while specs, docs, the constitution and `.claude/` always stay in the outer root.

**Greenfield or existing.** It counts the source files inside the Source Root (build output, `node_modules` and root config files excluded). Five or fewer, or only the boilerplate of a scaffolding tool, means a *greenfield* project; six or more means an *existing* project. The result is stored as `PROJECT_MODE` and changes how much the wizard (and later `/frg:constitute`) asks versus detects. See [greenfield projects](#9-greenfield-projects).

**The stack.** It then silently scans package manifests and config files for: package manager and monorepo tool, framework (web, backend, mobile), TypeScript strictness, test framework, linter, styling, state management, API style, build tool, runtime, Docker, CI, and the language for Go, Rust and Python projects. For existing projects it also reads the folder structure to guess the architecture pattern and samples a few source files to see how errors are handled. It detects the default branch too (from `origin/HEAD`, else the first of `main`, `master`, `develop` that exists, else `main`).

### 1.2 The questions

It shows what it found, then asks the following. Your answers mostly become values in `.claude/project-config.json` and text in the generated files.

| # | Question | Choices (default first or marked) | What the answer changes |
|---|----------|-----------------------------------|-------------------------|
| 1 | Project type | Frontend, backend, full-stack, library | Which agents are created; the `PROJECT_TYPE` everywhere |
| 2 | Framework and language | Confirm or correct the detected stack | `FRAMEWORK`, `LANGUAGE` in `CLAUDE.md`, agents, constitution |
| 3 | Architecture pattern | Clean Architecture, MVC/MVVM, feature-based, flat, other | `ARCHITECTURE`, written into `CLAUDE.md` and the agents |
| 4 | Error handling | Either/Result, typed try/catch, plain try/catch, HTTP codes, mixed | `ERROR_HANDLING`; becomes the starting point of the constitution's error-handling section |
| 5 | Anything else | Free text: conventions, services, deployment | Used as context while generating; there is no dedicated key |
| 6 | AI attribution in commits | **No** (default) or Yes | The commit-attribution rule in `CLAUDE.md`; on No also an `attribution` block in `settings.json` that turns off Claude Code's own trailers |
| 7 | Agent model tiers | Think: opus; Do: sonnet; Verify: sonnet | `MODEL_THINK`, `MODEL_DO`, `MODEL_VERIFY` in every agent's `model:` line. A follow-up, unless you have set it already, concerns the main session: a one-hour prompt cache for who pays per token (`promptCacheTtl`, see [settings](#3-settingsjson-and-environment-variables)) |
| 8 | How acceptance criteria are verified in `/frg:verify` | Auto, Browser only, API only, Off | `AC_VERIFICATION`; whether the `ac-verifier` agent is created and whether the Chrome DevTools server is added. Follow-ups ask for the dev-server URL and the API base URL |
| 9 | Delivery mode | **Conductor** (default) or Manual | `DELIVERY_MODE` (`autonomous` or `interactive`). Conductor asks which points stay interactive, how a finished feature reaches the default branch (pull request, the default on github.com with `gh` logged in, or local squash), whether each finished feature gets an independent review, and whether there is a roadmap file |
| 10 | Pull requests and issue tracker | Proposes the GitHub (`gh`) or GitLab (`glab`) preset from your remote; tracker None (default), Jira, GitHub Issues | The `PR_*`, `ISSUE_*` and `JIRA_*` keys used by `/frg:review-pr`, `/frg:research`, `/frg:decompose` and `/frg:evaluate` |
| 11 | Other repositories | **No** (default) or Yes | `RELATED_WORKSPACES`, used by `/frg:decompose` to split work across a front end and a back end |

A few details worth knowing:

- **Model tiers (question 7).** *Think* is the design tier (`architect`, `api-designer`, `security-reviewer`); *Do* builds code (the engineers, `runtime-debugger`, `performance-analyst`, `design-auditor`); *Verify* reviews and tests (`code-reviewer`, `ac-verifier`, `qa-engineer`). `tech-writer` is outside the tiers: `sonnet` in its template, and the Think model in `/frg:onboard` (see [agents](agents.md#model-tiers)). Each agent's reasoning effort is fixed in its template: `high` for the Think tier, `medium` for everyone else. The Think model is also what your own session is compared with when it plans ([the model and the effort](light-path.md#the-model-and-the-effort)).
- **Acceptance-criteria verification (question 8).** The wizard suggests Auto for front-end and full-stack projects, API only for a back end with endpoints, Off for libraries, command-line tools and Figma plugins. Auto checks criteria against the running app when the Chrome DevTools server is available and falls back to reading code when it is not. Off means criteria are verified by reading code only. `/frg:verify` and the `ac-verifier` agent read this key; `/frg:fix` does not.
- **Autonomous delivery (question 9, "Conductor")** is the wizard's default. The full path, on request and for a roadmap, runs by itself through `/frg:conduct`, one subagent per phase; you still approve every spec, plan and pull request (for the last, see `PR_APPROVAL` below). The push guard hook becomes active and allows pushes only of feature branches. "Manual" keeps every command by hand; a config without `DELIVERY_MODE` means manual. Everything specific to it is in [autonomous mode](autonomous-mode.md).
- **Pull-request commands (question 10).** For a host other than GitHub or GitLab you type the commands yourself, with `<N>` for a PR number and `<KEY>` for an issue key; they stay literal in the config and are filled at run time. API tokens are never written to the config: they stay in environment variables. In a fork workflow the wizard offers `upstream` as the remote that holds the pull requests.
- **Other repositories (question 11).** You name this workspace's roles and, for each other part, its role and the path to its workspace (the folder that holds its `CLAUDE.md`). A part that is not installed yet gets an empty path.

### 1.3 Which agents it creates

The wizard creates only the agents the project needs. Five are always created: `code-reviewer`, `qa-engineer`, `runtime-debugger`, `tech-writer`, `security-reviewer`. The rest depend on what it found:

| Found | Agent added |
|-------|-------------|
| A web front end | `frontend-engineer` (a mobile-only React Native app gets `mobile-engineer` instead) |
| A backend framework | `backend-engineer` |
| A library, or a core without a backend framework, or front end plus back end | `architect` |
| A database library or ORM | `db-engineer` |
| A Dockerfile or CI configuration | `devops-engineer` |
| A front end with a styling framework | `design-auditor` |
| A REST or GraphQL API | `api-designer` |
| A front end or an API | `performance-analyst` |
| Deprecated code or migration work in recent commits | `migration-engineer` |
| A mobile framework | `mobile-engineer` |
| Acceptance-criteria verification not Off | `ac-verifier` |

Each agent file is the full template plus the filled placeholders plus project-specific patterns the wizard found (or framework-idiomatic examples on a greenfield project). Nothing is removed from a template. What each agent does is in [agents](agents.md).

### 1.4 Every file it writes

| File | What is in it |
|------|---------------|
| `CLAUDE.md` | The project's identity, real build/test/lint commands, structure tree, architecture, the list of agents, and the commit convention with the attribution rule: what only this project knows. In wrapper mode it also has a "Wrapper Mode" section. The workflow overview and the rules every session follows are not in it: they are the same in every project and stand in `.claude/rules/forge.md`, which `install.sh` copies and Claude Code loads by itself |
| `.claude/.baseline/CLAUDE.md` | The template with placeholders filled but nothing project-specific. `update.sh` uses it for a three-way merge, so later Forge updates reach your `CLAUDE.md` without wiping your own edits |
| `.claude/agents/<name>.md` | One file per agent (see above) |
| `.claude/agents/.baseline/<name>.md` | The same kind of baseline for each agent |
| `.claude/settings.json` | Permissions, hooks, plugins, optional `env` and `attribution` (see [settings](#3-settingsjson-and-environment-variables)) |
| `.claude/memory/MEMORY.md` | Persistent memory, pre-filled with structure, key paths, workspace mode and patterns found (see [persistent memory](#7-persistent-memory)) |
| `constitution.md` | A stub: header filled in, universal rules already present, project sections waiting for `/frg:constitute` |
| `docs/overview.md`, `docs/architecture.md`, `docs/guides/`, `docs/api/` (API projects only) | Documentation stubs. The document of an area gets its place when it is written (see [below](#5-frgonboard)). If `docs/` already exists in an existing project the wizard leaves it alone |
| `.mcp.json` | Gains the `chrome-devtools` server only when acceptance criteria are checked in the browser (Auto or Browser only) |
| `.gitignore` | Wrapper mode: the inner source folder is ignored by the wrapper repository (`install.sh` has already added Forge's own ignore lines) |
| `.claude/project-config.json` | Every value used during generation (see [the config keys](#2-claudeproject-configjson)) |
| `.claude/quality-profile.json` | The project binding of the quality mechanisms, almost empty at this point (see [the quality profile](#6-the-quality-profile)) |
| `.claude/setup-complete` | A marker with the date, written last, so an interrupted run can be told apart from a finished one |

After writing, the wizard reads every file back to make sure no `{{PLACEHOLDER}}` is left. If `CLAUDE.md`, an agent, `MEMORY.md` or a filled-in `constitution.md` already exists, it asks before overwriting it; a no keeps the file. An existing `settings.json` is merged: your keys stay and the Forge hooks are added, because the push and review guards do not run without them. It keeps `.claude/templates/`, which `/frg:constitute` reads next. Commit the generated files: `/frg:audit` treats code older than the commit that installed Forge as old code, which never blocks.

### Your team's AGENTS.md

By default, Claude Code reads `AGENTS.md` by itself only where no `CLAUDE.md` stands in the working directory or above it ([memory](https://code.claude.com/docs/en/memory.md), "AGENTS.md"). Forge needs a `CLAUDE.md`, so without a line for it the rules in `AGENTS.md` would reach no session. (Whoever sets "Project instructions" to `claude-md-and-agents-md` in their own `/config` gets both files, each once; a project's settings cannot set it for the team.) The file stays the one place of these rules for every tool; `scripts/forge/agents-md.py` names each one that is not loaded, with what loads it, and the wizard writes that (after it has written `project-config.json`: without that file a wrapper's source repository is not known, and the script says so):

| Where the `AGENTS.md` is | What loads it |
|---|---|
| At the top of the project, in its `.claude/`, or above it in the same git repository | The line `@AGENTS.md` (with its path) at the end of `CLAUDE.md`. For one above the project, Claude Code asks once whether it may load a file from outside |
| In a folder below | A `CLAUDE.md` beside it that holds only `@AGENTS.md`; Claude Code loads it when it works in that folder |
| At the top of a wrapper's source repository | The line `@<source>/AGENTS.md` in the wrapper's `CLAUDE.md` |
| In a folder of a wrapper's source repository, where no file of Claude's may be | A rule file in the wrapper's `.claude/rules/` with `paths:` for that folder, which imports it |
| Beside or below a `CLAUDE.md` of the team's own in the source repository | Nothing: Claude Code reads that `CLAUDE.md` there, as it did before Forge |

One that `CLAUDE.md` imports already is left as it is. When `CLAUDE.md` and `AGENTS.md` are one file through a link, the wizard asks, then leaves your text in `AGENTS.md` as a plain file and writes `CLAUDE.md` as another. Where `AGENTS.md` contradicts Forge's rules, the wizard's summary shows both texts and changes neither: Claude may follow either of them until you decide. `/frg:constitute` reads the files as a source of existing rules.

Source: `.claude/commands/frg/setup-wizard.md` (3.8.1), `scripts/forge/agents-md.py`

---

## 2. .claude/project-config.json

This file holds the answers. It has two jobs: commands read their settings from it at run time, and `update.sh` uses it to fill the placeholders when it merges a newer Forge template into your agents and `CLAUDE.md`. Every value is a JSON string. A key that does not apply is `"N/A"`, except the pull-request, tracker and related-workspace keys, where "off" is an empty string `""`. Optional keys that are missing simply take their default, so an older config needs no migration.

### Project description (all required)

These mirror the template placeholders. Commands mostly read them through `CLAUDE.md` (for example, `/frg:implement`, `/frg:fix` and `/frg:verify` take the type-check, lint and build commands from the `CLAUDE.md` fields); `update.sh` reads them from this file.

| Key | Meaning |
|-----|---------|
| `PROJECT_NAME`, `PROJECT_TYPE`, `FRAMEWORK`, `LANGUAGE`, `BUILD_TOOL`, `ARCHITECTURE`, `ERROR_HANDLING`, `API_LAYER`, `STATE_MANAGEMENT`, `STYLING`, `MONOREPO_TOOL`, `TESTING` | The detected or chosen stack |
| `BUILD_COMMAND`, `TYPE_CHECK_COMMAND`, `LINT_COMMAND` | Real commands; in wrapper mode prefixed with `cd <Source Root> &&` |
| `DEV_COMMANDS`, `PROJECT_STRUCTURE`, `PROJECT_PATHS`, `AGENT_LIST` | Multi-line text blocks substituted into `CLAUDE.md` and the agents |
| `TYPE_SAFETY_RULES` | Three to five language-specific type rules, used by `architect`, `code-reviewer`, `frontend-engineer`, `backend-engineer`, `mobile-engineer` |
| `COMMIT_ATTRIBUTION` | The full attribution rule text from question 6 |
| `WRAPPER_MODE_SECTION` | The wrapper section of `CLAUDE.md`, or empty |

### Values commands and scripts read directly

| Key | Meaning | Default | Read by |
|-----|---------|---------|---------|
| `SOURCE_ROOT` | Where the product code is | `.` | Almost every command and the `scripts/forge` checks |
| `PROJECT_MODE` | `greenfield` or `existing` | from the file count | `/frg:constitute`, `/frg:onboard`, `update.sh` |
| `DEFAULT_BRANCH` | The integration branch | detected, else `main` | `/frg:specify`, `/frg:research`, `/frg:review`, `/frg:finalize`, `/frg:audit`, `/frg:conduct`, the push guard, `devops-engineer` |
| `MODEL_THINK` / `MODEL_DO` / `MODEL_VERIFY` | Model per agent tier | `opus` / `sonnet` / `sonnet` | Agent `model:` lines; `/frg:conduct` for its phase runners; `MODEL_THINK` is what a session that plans is compared with, `MODEL_DO` what is recommended for the build of a light plan ([session tier](machine-checks.md#session-tier)) |
| `MODEL_LIGHT` | The light model: the task-wave runners of `/frg:conduct` and the commands' codebase searches | `haiku` when missing | `/frg:conduct`; not asked by the wizard |
| `MODEL_ARCHITECT_LENS` | Model for the architect lens of the plan gate | the `MODEL_DO` value when missing | The independent gate in `/frg:plan`; not asked by the wizard |
| `AC_VERIFICATION` | `auto`, `browser-only`, `api-only` or `off` | Auto for front ends, Off for libraries | `/frg:verify`, `ac-verifier` |
| `AC_VERIFICATION_URL` | Where the dev server serves the app | detected from scripts | `/frg:verify`, `ac-verifier` |
| `AC_VERIFICATION_API_BASE` | Base URL of the API | detected from framework defaults, or empty | `/frg:verify`, `ac-verifier` |
| `DELIVERY_MODE` | `interactive` or `autonomous` | `interactive` (the wizard proposes `autonomous`) | `/frg:conduct`, the conductor start note, the push guard, the hand-back guard |
| `DELIVERY_GATES` | Autonomous points that stay interactive (`<point>=interactive` pairs, or `all`) | none | `/frg:conduct`, autonomous-mode rules |
| `MERGE_MODE` | `local` (squash on the branch, you merge) or `pr` (push and open a PR after your yes; GitHub only; in wrapper mode the wrapper repository's PR, and you push the source branch yourself) | `local` | `/frg:conduct` |
| `PR_APPROVAL` | `ask`, or `auto`: with `MERGE_MODE` `pr`, a clean feature's PR opens without your yes ([when](autonomous-mode.md#opening-the-pull-request-without-a-question)). Not asked by the wizard | `ask` | `/frg:conduct` |
| `REVIEW_BEFORE_PUSH` | `on` or `off`: an independent [`/frg:review-pr`](autonomous-mode.md#the-independent-review) in a separate session reads each finished feature before you push or merge and before its pull request opens | `on` | `/frg:conduct`, `/frg:light` in conductor mode |
| `REVIEW_PR_AFTER_OPEN` | `on`, together with `REVIEW_BEFORE_PUSH` `off`: that review runs after the pull request opened instead (standalone projects with `MERGE_MODE` `pr`). Written as `off` there: no review. Not written by the wizard any more | missing: the review before the push | `/frg:conduct`, `/frg:light` in conductor mode |
| `ROADMAP_FILE` | Markdown table of features in order (`ID`, `Title`, `Depends on`) | empty | `/frg:conduct` |
| `DOCS_LAYOUT` | Where the documents under `docs/` go, when not in the default places: an object from kind (`overview`, `architecture`, `features`, `api`, `guides`) to a path with `<names>` for the parts that vary, for example `{"features": "docs/packages/<package>/<area>.md"}` | Area documents mirror the source tree; the others have [fixed places](#5-frgonboard) | `/frg:onboard`, `/frg:refresh-docs`, `/frg:finalize`, `/frg:fix`, `project-docs.py` |
| `PUSH_REMOTE` | The only remote the push guard allows | `origin` | Push guard, `/frg:conduct`, `/frg:review-pr` |
| `PUSH_BRANCH_PREFIXES` | Branch prefixes that may be pushed: a space-separated string, or a JSON list of strings | `spec/ fix/ refactor/ chore/` (also when blank or malformed) | Push guard |
| `SOURCE_REPO_PUSH` | Wrapper projects: `allow` lets agents push the source repository under the other push rules | `deny` when missing | Push guard |
| `PR_CHECK_COMMAND` | Runs the project's tests on a pull request under review, in a temporary checkout. Executes the author's code | empty: nothing of the PR is executed | `/frg:review-pr` |
| `PR_VIEW_COMMAND`, `PR_DIFF_COMMAND`, `PR_SEARCH_COMMAND`, `PR_HEAD_REF` | How to show a pull request, its diff, search PRs by issue key, and the git ref of its head | the host preset, else empty | `/frg:review-pr`; the first two also in every session that reads a pull request a ticket or a document links to ([what this cannot do](other-commands.md#what-the-project-shows-of-a-pull-request)) |
| `PR_REMOTE` | The remote that holds pull requests (fork workflows) | `PUSH_REMOTE`, else `origin` | `/frg:review-pr` |
| `ISSUE_TRACKER` | `jira`, `github` or `none` | `none` | `/frg:research`, `/frg:review-pr`, `/frg:decompose`, `/frg:evaluate` |
| `ISSUE_KEY_PATTERN` | Regex of an issue key | `[A-Z][A-Z0-9]+-[0-9]+` (Jira), `#[0-9]+` (GitHub) | The same commands, plus the spec and comment lint scripts, which use it to tell a real ticket key from a stray id |
| `JIRA_MCP_SERVER`, `JIRA_SITE` | The Jira MCP server's name in its tool names, and the site when the account has several | `atlassian`, empty | `/frg:research`, `/frg:review-pr`, `/frg:decompose`, `/frg:evaluate` |
| `RELATED_WORKSPACES` | `role=path` pairs separated by `;`, this workspace at `.` | empty (off) | `/frg:decompose` |

Source: `.claude/commands/frg/setup-wizard.md` (section 3.8), `.claude/commands/frg/conduct.md`, `.claude/commands/_independent-gate.md`

---

## 3. settings.json and environment variables

`.claude/settings.json` is generated from `.claude/templates/settings.template.json`. It contains:

- **Permissions**: the usual tools are pre-allowed (edit, write, read, search, shell, agents, web), plus the Chrome DevTools and Context7 tools, so routine work does not stop for prompts. Two exceptions:
  - Claude does not read `.env` and `.env.*` files, in any folder, and so cannot write them either; only names that end in `.example`, `.sample` or `.template` stay open. A further exception is a `Read(!<name>)` line after them in `deny`.
  - A force push (`--force`, `--force-with-lease`, `-f`, `-uf`, `+branch`) asks you first, also in auto mode; `-f` behind other joined letters (`-qf`) does not. In autonomous mode the push guard refuses it.

  These rules match the text of a call and are no security boundary: a script that opens `.env` itself, `grep -r` over its folder, or `sh -c "git push --force"` passes. What must not leak does not belong in the working copy; for a real limit use Claude Code's [sandbox](https://code.claude.com/docs/en/sandboxing).
- **The two MCP servers Forge brings** (`enabledMcpjsonServers`: `context7`, `chrome-devtools`), so they start without a question, and the `claude-code-setup` plugin. When somebody adds another server to `.mcp.json`, Claude Code asks each person once; to spare the team that, add its name to the list. A `claude -p` run cannot ask and starts every server of the file.
- **Forge's own hooks**, copied from `.claude/hooks/forge/settings-hooks.json`: the context guard after every turn with tool calls; when an agent starts, the rules delivery; before a tool runs, the push guard, the task-review guard, the runner guard and the hand-back guard, and the note of the session's model for `session-tier.py`; and at session start the conductor note (it prints something only when `DELIVERY_MODE` is `autonomous`) and the rules check (it warns when `.claude/rules/forge.md` is missing or empty). `update.sh` replaces exactly these entries on each update, so never put your own hooks under `.claude/hooks/forge/`. What each one checks is in [machine checks](machine-checks.md).
- **`attribution`** (only when you answered No to question 6), so Claude Code itself adds no co-author or session lines.
- **`promptCacheTtl`: `"1h"`**, when you said Yes to the cache question. Claude Code keeps the conversation so far in a cache, and reading it from there costs a small part of sending it again. On a subscription within its plan the main session's cache lives one hour. With an API key, a cloud provider (Amazon Bedrock, Google Cloud, Microsoft Foundry) or usage credits it lives five minutes, and a Forge agent usually runs longer than that, so the main session paid for its whole context again after each one. Calculated for one real feature, that was about an eighth of its cost.
  - The key covers the main session only (Claude Code 2.1.242 or later). Subagents stay at five minutes on purpose: their calls follow each other quickly, and a one-hour write costs more. `ENABLE_PROMPT_CACHING_1H=1` would change both.
  - On Bedrock not every model has the one-hour cache. To check, run `claude -p "hello" --output-format json` and look for `ephemeral_1h_input_tokens` above zero under `usage.cache_creation`.
  - The wizard looks at the names of environment variables and settings keys and never prints a value; a variable set to `0` or `false` does not count. It cannot see a sign-in with an Anthropic Console account, which is billed by use too: answer Yes then. It leaves a choice you made yourself alone, and your own `CLAUDE_CODE_PROMPT_CACHE_TTL` (`5m` or `1h`) wins over the project's key.
  - `update.sh` never adds the key. In an existing project, add `"promptCacheTtl": "1h"` to `.claude/settings.json`, or to `~/.claude/settings.json` for all your projects.
- **`autoCompactWindow`: `285000`**: Claude Code, its subagents included, compacts by itself near 250k tokens, and long work goes on without a stop. Without the key Forge stops a session at 212k and asks you to compact, except a light task, which goes on and can grow far beyond that ([machine checks](machine-checks.md#context-guard)). `update.sh` never adds it; it suggests it. Put it into the project's `.claude/settings.json` and commit it: it then holds for this project only, for everybody who works on it, and in each of its git worktrees.
- **`env`**, when needed. `FORGE_CONTEXT_WARN` and `FORGE_CONTEXT_STOP` move the numbers of the context guard (187k and 212k tokens), `FORGE_CONTEXT_WINDOW` moves both; beside `autoCompactWindow` they stop nothing. `FORGE_PUSH_GUARD` and `FORGE_NESTED_WAIT_GUARD` can be forced on (`1`) or off (`0`). `FORGE_REVIEW_GUARD=0` turns the review guard off; it is on otherwise. `FORGE_CONDUCTOR=0` keeps one session from being told to follow `/frg:conduct`. All switches are listed in [machine checks](machine-checks.md#all-switches-in-one-place).

Source: `.claude/templates/settings.template.json`, `.claude/commands/frg/setup-wizard.md` (section 3.3)

---

## 4. /frg:constitute and the constitution

`constitution.md` is the project's rulebook: the non-negotiable architecture rules, quality standards, patterns and anti-patterns, and the few invariants of the product that no ordinary feature changes. New business rules of an area do not go into it: they stand in the area's document ([where a rule goes](#where-a-business-rule-goes)). `.claude/rules/forge.md` calls it law: its rules override everything except your own instructions.

### 4.1 What the wizard leaves and what /frg:constitute fills

The stub from the wizard already contains the **universal rules**, the same for every project. `/frg:constitute` copies them verbatim and never rewrites them. Each is one short rule that a reviewer can hold against a diff; the full text of three (swallowed errors, secrets, guessing) and most of minimal changes and read first is in the "Key Rules" of `.claude/rules/forge.md`, which every session and every project agent loads:

| Section | Universal rule, in short |
|---------|--------------------------|
| Universal code quality (3.5) | No dead code, no debug output, no magic values, one job per function, early returns, short functions, consistent style within a file |
| Design principles (3.6) | SOLID; DRY with a fixed threshold (a business rule gets one definition at its second consumer, repeated structure is extracted at its second copy, nothing is extracted "for the future"); KISS |
| Check before you build (3.7) | Search for an existing utility, component or type before writing a new one |
| Always (4.1) | Handle success and failure, validate at boundaries, name things by what they are |
| Never (4.2) | No silently swallowed errors, no secrets, no TODO that does not say what is missing and what it waits for (and no ticket id in it), no guessing |
| Prefer (4.3) | Explicit, composition, flat, boring, existing patterns, small changes |
| Workflow (6.1 to 6.4) | Minimal changes and none outside the task, except consolidating a copy the change touches; check meaning and every caller before renaming; read first; read the docs a task names, the tech-writer updates `docs/` when a feature or a fix is finished, and doc comments only where name and types do not say enough |

Everything else is **project-specific** and filled by `/frg:constitute`: layer boundaries, file organisation, dependency rules, type safety, error handling, naming, testing requirements, the project's own Always/Never/Prefer lists, product invariants, deprecation handling and project workflow.

### 4.2 How it works

`/frg:constitute` needs the wizard's output. When `constitution.md` is already filled in (a re-run), it first asks whether to update it, and then updates instead of starting over, writing the file only after you approve the changes: rules you wrote, rule ids and the Enforcement Map stay, a rule the code contradicts becomes a question to you, a universal section that differs from the current template is offered in its new form (an update never changes `constitution.md`, so this is how an existing project gets the shorter text), and the review lists every rule added, changed and removed. A re-run also offers to take amendment history out of the file and to replace a list of files, functions, tables or types by the principle behind it; each is a question, and a no keeps the text. It reads `PROJECT_MODE` (or counts files) and runs one of two modes; a greenfield project that has grown to 20 source files is switched to the existing-codebase mode:

- **Existing codebase**: it maps the architecture, reads representative files of each layer and kind until a further one shows no new pattern, to extract naming, imports, error handling, state, API and test patterns, notes what every area keeps, and reads existing lint, TypeScript, pre-commit and CI rules and what the team wrote down in `CONTRIBUTING.md`, a code of conduct or `AGENTS.md`. Every rule must have evidence and is tagged `[extracted]` (with a file reference) or `[recommended]` (not in the code yet, but near-misses suggest it).
- **Greenfield**: it interviews you in rounds, while an answer still changes a rule (architecture, strictness, file organisation, error handling, naming, testing), looks up the framework's current best practices on the web, proposes a directory structure for you to adjust, and tags every rule `[convention]`. It also adds a **Scaffolding Guide** section: first files to create, starter examples per pattern, and when to run `/frg:constitute` again (20+ source files, a replaced layer or technology, or a changed convention).

**The form of a rule.** In a constitution written since 1.85.0 (it says `**Format**: 2` above its first section) each rule of the project is one list item with an id that is never used again, and what belongs to it, an exception, a part, an example, stands indented below it:

```markdown
- **R-57.** [convention] <the rule>
  - <an exception, a case or a part>
```

The id lets the enforcement map, a review and a task name the rule. The files a rule holds for stand in the `Applies to:` line of its section, what enforces it in the enforcement map, why and when it was decided in the commit message. `python3 scripts/forge/rules-for.py check` finds what breaks the form ([machine checks](machine-checks.md#the-form-of-a-rule)). An older constitution keeps its form, reaches the agents as before and is never reported as a problem; new rules there look like those around them, and nothing converts it.

The project sections hold principles for code not yet written, not lists of what exists. A business rule that you name in the interview goes into the planning source, or waits for the spec of its feature.

Agents get at most 16,000 tokens of the constitution when they start. So `/frg:constitute` proposes an `Applies to:` line for each section that holds for some folders only, shows for which folders the rules exceed the limit, and offers what to move out ([machine checks](machine-checks.md#rules-delivery)). Nothing changes without your yes. For an existing constitution `/frg:constitute applies-to` does only this.

The draft then stops at a **hard gate**: you review it, especially the architecture rules and the Never list, and approve or ask for changes.

After approval it links the constitution from memory, tells you what to commit, checks that `CLAUDE.md` references it, and fills part of the quality profile (search scopes, layers, planning sources, and an "Enforcement Map" appendix that says how each rule is enforced: by a lint rule, a test, a gate item, a ratchet or review only). It then runs the profile validator and, when the map is set, the enforcement-map check. For an existing project it tells you to run `/frg:onboard` next.

### 4.3 When the constitution and CLAUDE.md change

Rarely. Most sessions and agents read one or both, so every line is paid for again and again, and a rulebook that grows with every feature stops being read.

`constitution.md` changes only with your yes to the exact wording, when you decide on a rule, when a direction you approved contradicts one, when a rule is confirmed that belongs there ([below](#where-a-business-rule-goes)), when a layer or technology is replaced, or when the same defect escaped in two features and no tool can catch it. A permission for one file, a list of files or a record of what a feature did never goes in: when a feature seems to need one, either the rule is too detailed or the plan breaks it, and `/frg:plan` asks you. `CLAUDE.md` changes only when a project fact changed (a command, the stack, the structure), a scaffolding placeholder is filled, the wizard or `update.sh` runs, or you ask.

A list in the constitution that only describes what exists is an example: a new module that follows the principle behind it is no violation, and no reviewer asks for an amendment. A list that limits ("only", "never", who may write or import) binds as written. A repair after a review never rewords the constitution; such a finding comes to you.

The plan-gate stops a plan that changes either file outside these cases. The full rules are in `.claude/storage-rules.md` → "Constitution and CLAUDE.md".

#### Where a business rule goes

| The sentence | Its place |
|---|---|
| Is true only for now, or is not decided | The ticket, the spec or the planning source: it is no rule |
| Says what exists | The code, `docs/` or the registry: it is no rule |
| Says how code is built, placed, named or tested | `constitution.md` |
| Is something an ordinary next feature would add to, change or end | The Rules section of the area's document |
| Would let code of an area that does not exist yet break the product by ignoring it | `constitution.md`, chapter 5 |
| Belongs to one area | The area's document |

Before an area has a document or code, its rule waits in the spec or the light plan that agrees it; the document is written with the code. A document in free form gives its rules to no agent, so until it is converted (`/frg:refresh-docs --convert`) a confirmed rule of its area stands in the constitution, chapter 5.

**How a rule is confirmed.** The spec, the light plan or the diagnosis of a fix has a section "Business Rules": each rule that the work adds, changes or ends, in the words the document will hold, with the words of today for one that changes. You read them in the message you approve, and your yes confirms them. Only when a rule that was confirmed before changes or ends are you asked about it on its own, before the approval. A line of the constitution that says the same rule in other words changes with it, and is asked too. In autonomous mode no rule is confirmed without your recorded answer. At the end the words go unchanged into the document, marked `[confirmed]`, or into the constitution, unmarked, for a rule that stands there; a script compares them.

**What the mark means.** A `[confirmed]` rule binds like the constitution: a review that finds it broken reports a Critical (`/frg:review-pr` rates [by the effect](other-commands.md#verification-and-severity)). Nobody rewords it outside this way. When the code no longer does what it says, the line stays, the document counts as stale, and you are asked which of the two is right. A rule without the mark says what the code does; nobody has confirmed it.

**Business rules that stand in your constitution** stay there and bind as before; an update changes nothing about them, and there is nothing to do. When a task changes one, you are asked with both wordings, and it changes where it stands; when a task ends one, it goes there. New rules go into the documents.

### 4.4 Rules for how work runs

`.claude/rules/forge.md` holds Forge's own rules: the command flow, the gates, how agents are briefed, the Always and Never list. It is the same in every project, and every update replaces it, so do not edit it. Claude Code (2.0.64 or later) loads every file of `.claude/rules/` without `paths:` frontmatter at the start of a session, as it does `CLAUDE.md`: in subagents, in worktrees, in a subfolder of the project and after a compaction too. The built-in Explore and Plan agents get neither. If the file is ignored by git, a teammate's clone does not have it: commit it.

A process rule of your own (say, who may merge) goes into a file of its own beside it, for example `.claude/rules/team.md`; `update.sh` never touches that one. When it departs from a Forge rule, name the rule it replaces: Claude may follow either of two rules that contradict each other. Keep it short: every session pays for it.

At session start a hook warns you when `forge.md` is missing or empty and gives the command that restores it.

Source: `.claude/rules/forge.md`, `.claude/hooks/forge/rules-check.py`, `.claude/storage-rules.md` ("Constitution and CLAUDE.md")

### 4.5 How the rest of Forge uses it

- **Guard.** `/frg:research`, `/frg:specify`, `/frg:plan`, `/frg:breakdown`, `/frg:implement`, `/frg:review`, `/frg:verify`, `/frg:fix`, `/frg:audit`, `/frg:review-pr`, `/frg:security` and `/frg:conduct` refuse to run while the constitution still contains the "Run /frg:constitute to populate" placeholder.
- **Implementation.** `/frg:implement` gives each implementing agent the constitution's path and the names of the sections that govern the layers the task touches, and the per-task code review checks the diff against every applicable rule. Most agent templates also tell the agent to read it.
- **Review.** In `/frg:review`, a finding from any agent that breaks a constitution rule is Critical. In `/frg:review-pr` the breach alone is a Warning (an Info when it is only about a comment, a name or a wording); a confirmed defect that it causes is Critical ([severity there](other-commands.md#verification-and-severity)).

Source: `.claude/commands/frg/constitute.md`, `.claude/templates/constitution.template.md`, `.claude/storage-rules.md` ("Constitution and CLAUDE.md")

---

## 5. /frg:onboard

`/frg:onboard` is run once in an existing project, after `/frg:constitute`; later `/frg:refresh-docs` keeps the docs current. It turns the code into the documentation that agents read before they change anything. Greenfield projects skip it: their docs grow feature by feature through `/frg:finalize`.

It works in four steps:

1. **Plan.** It condenses `CLAUDE.md`, the constitution and memory into a project brief of about 50 lines, divides the source into areas that a request would name (at most about 100 files each), and plans one document per area, one per API resource, a guide for each starter or template directory, plus the overview and the architecture. A shared library is an area: a package or folder that other areas import through a public entry has its own document, with one row per export. A few loose helpers stay in the architecture document. Documents that exist are updated in place. For documents in free form (written by hand, or by an older Forge) it asks you: convert them to the structure (advised for those an older Forge wrote), keep their form (advised for those written by hand), or leave them alone. You need not delete old documents for a fresh start: what still holds in them is carried over, and documents deleted from `docs/` within a year are read from the git history.
2. **Writing.** Under 50 source files, one `tech-writer` agent writes every document. From 50 files on, each area gets its own agent, at most eight at once, which reads the area's code and writes its documents itself; then their documents are checked and corrected, and one more agent writes `docs/architecture.md` and `docs/overview.md` from their reports and the code. Right after the launch you see one line per document, the number of agents and of source files, and the model; how such a run works and how to continue it is described [below](#a-run-with-several-agents). Every document is researched as described [below](#how-a-new-document-is-written), also one that is updated or converted. Source files are never touched.
3. **Check.** `project-docs.py` checks the structure of every document and that the paths and symbols it names exist; a document that fails goes back to its writer once.
4. **Memory and profile.** Coupling, risky places and departures from the constitution are appended to memory. Then it fills more of the quality profile: an empty "Canonical sources" registry table in `docs/architecture.md`, the search scopes if still empty, the patterns that recognise a new export in each language, and the settings that find "hub files" (files that many recent feature commits touched).

### A run with several agents

From 50 source files on, `/frg:onboard` keeps the run in files, so that the prompts and reports of many agents do not fill your session. The folder is `.docs-run/` at the project root; it ignores itself in git and is deleted when the run is finished.

- `plan.md` holds the whole plan, written once: the project brief, the instructions, and a section for each agent with its documents and the earlier texts about them. An agent's prompt is a few fixed lines that point there.
- `agent-<n>.md` is the report of one agent, written as its last action. Your session gets only what was done, what was not and the path, and reads only two sections of each report: what was not covered, and what belongs in memory and is in none of the documents. The last agent reads the reports itself.

**Compacting.** Once the agents are launched, you can run `/compact` at any time, also while they work, and the command goes on from the files: an agent has finished when its report is there, a running one is left alone, a missing one is launched.

**A new session.** Run the same command again. It finds the unfinished run, says when it started and how many agents have finished, and asks whether to continue it or to start anew. Close the old session first: its agents work only as long as it is open, and two agents must not write the same document.

**Size.** One measured run, in a monorepo of about 2,100 source files: 18 agents, 52 documents, about $50 on Opus. It was made before the run was kept in files. Another measurement, of the main session only: on an invented project of 616 source files, with eight area agents and the last one, its largest context was 163K tokens before the run was kept in files (one run) and 120K to 128K after (three runs). Forge shows no price, because it depends on your plan and model.

`/frg:refresh-docs` works the same way in a batched run: more than 20 files to read.

### How a new document is written

`/frg:onboard`, `/frg:refresh-docs`, `/frg:finalize` and `/frg:fix` create a document in the same way. The agent reads the area's types, entry points, schemas and configuration whole, and the bodies of the functions where a rule, a limit or an error is decided, also outside the area's own folder, and searches for the callers. Then it goes through the earlier documents of the area, deleted ones included: each pitfall, reason and constraint whose code still exists is checked in the code and kept, a false one is dropped, and one that the code neither confirms nor refutes becomes a "Not known" line. For a pinned dependency or a rule switched off it looks for the reason there and in the git history. What it did not read, it names in the document. A new area gets a line in `docs/overview.md`, a shared library also a link from `docs/architecture.md`, and a new API resource a document of its own.

### Where a document goes

The document of an area lies where its code lies: `src/billing/` has `docs/billing.md`, `packages/core/src/auth/` has `docs/packages/core/auth.md`. Code laid out by technical layer has no folder per area, so an area spread over `components/`, `services/` and the like has `docs/features/<area>.md`; so has a shared folder (`src/shared/`: `docs/features/shared.md`). In a Java, Kotlin, Scala or Groovy tree the area starts below `src/main/java/com/acme/`. The plan shows every document with its place before anything is written. The overview, the architecture, `docs/api/<resource>.md` and `docs/guides/<topic>.md` have fixed places.

Documents you already have stay where they are: an area that has one gets no second, and nothing is moved without asking you. For another arrangement set `DOCS_LAYOUT` in [the project config](#2-claudeproject-configjson).

### The structure of a document

Every document Forge writes under `docs/` (overview, architecture, features, API, guides) has the same shape, so that an agent finds the right one and the right section without reading the rest:

- **A header of four lines.** *Covers*: one sentence in the words a request would use. *Sources*: the files and directories it describes, the file that decides each of its rules among them. *Entry points*: the symbols, routes or commands others start from. *Checked*: a date and a hash of the sources, written by the script; when a source changes afterwards, the document counts as stale.
- **Seven sections, always in this order**: Behaviour, Contracts, Rules, Flow, Extend and reuse, Pitfalls, Not here. An empty one says `None found.` "Not here" lists what the code does not do and what the writer could not establish, so look there for questions to answer yourself.

**Rules** holds the business rules of the area, one sentence each with the place in the code that decides it: what must always or never hold, how a figure is calculated, what is refused and when, who may do what. The technical boundaries follow. The writer looks for them in every refusal, constraint, calculation, change of state, permission check and limit, and after a change asks which rule it added, altered or ended. Agents that change or review a file of the area [get this section when they start](machine-checks.md#rules-delivery). A line marked `[confirmed]` has your words ([how](#where-a-business-rule-goes)); any other says what the code does, so read it once: a mistake in the code stands there as a rule.

A document without the header is in free form and stays valid: every command still finds and reads it, by its name, title and the file names in it. `/frg:refresh-docs --convert` rewrites such documents in the structure after asking you which.

### Documents of a wrapper project

The documents lie in the wrapper repository and describe the client's code. Merge the wrapper's pull request after the client has merged the source branch. Merged earlier, the documents describe code that the client's default branch does not have yet; there `project-docs.py index` shows them as `stale`, and agents check in the code.

Source: `.claude/commands/frg/onboard.md`, `.claude/commands/_project-docs.md`, `.claude/commands/_docs-run.md`

---

## 6. The quality profile

`.claude/quality-profile.json` is the "project binding" of Forge's structural-quality mechanisms. The checklists and scripts are generic; every project-specific value they need (which folders to search, which globs, which thresholds, which branch to compare against) lives in this one file. A key with an empty value (`[]`, `{}` or `""`) is *unset*: its mechanism still runs, in a manual form, and the report says so.

| Key | What it binds | Filled by |
|-----|---------------|-----------|
| `integrationRef` | The branch changes are compared against (`origin/<default branch>`). When it does not resolve, the commands fall back to `origin/<default branch>`, then to the local default branch; the scripts that read it (the task-evidence check in `/frg:finalize`, the hub check, the audit gate) still need it to resolve: without a remote, set it to your local default branch | `/frg:setup-wizard` |
| `sourceIntegrationRef` | Wrapper projects only: the same for the source repository, when its branch differs (`origin/develop`). Unset: `integrationRef` is used there too, and you are asked once when that branch does not fit | `/frg:setup-wizard`: the default branch the source repository names, else your answer |
| `auditGate` | When an audit is due: by default after every 3 merged feature specs, plus open critical audit issues that block (a `gh` command; set it to `""` without GitHub). `"mode": "advisory"` prints the reasons and never refuses a spec | `/frg:setup-wizard`, on by default |
| `searchScopes`, `generatedDirs` | Folders agents may search, and generated folders inside them to skip. Written from the project root; in a wrapper project also from the source root; wildcards such as `packages/*/src/` work | `/frg:constitute`, `/frg:onboard` |
| `layers` | Layers, their folders and what each may import | `/frg:constitute` |
| `planningSources` | Documents that declare future variations (roadmap, brief) | `/frg:constitute` |
| `enforcementMap` | Where the rule-to-enforcement table lives | `/frg:constitute` |
| `canonicalSources` | Where the registry of shared single definitions lives | `/frg:onboard` |
| `newExports` | How to recognise a newly added export per language | `/frg:onboard` |
| `hubFiles` | Which commits count as features and how many touches make a hub file | `/frg:onboard` |
| `ratchets`, `baselineFile`, `semanticClones` | Counted rules that may not grow, and a clone detector. A counted rule needs a `locationsCommand` too, one that prints every counted place, so that growth can be placed on the lines of a change ([machine checks](machine-checks.md#ratchetpy-and-count-toolspy)) | By hand, when the project adopts them |
| `decisionRecords` | A frozen decision log plus one fragment file per unit of work | By hand |
| `catalogTests` | Reserved; nothing reads it yet | none |

A key Forge does not know is yours: `validate` names it and nothing else happens, unless it looks like a misspelled Forge key. Each script checks only the keys it reads, so a mistake in one section does not stop the others.

Check it at any time with `python3 scripts/forge/quality_profile.py validate`; `init` writes a fresh skeleton. The binding feeds `/frg:review`'s structural check, the plan checks and `/frg:audit`; those are described in [machine checks](machine-checks.md).

Source: `scripts/forge/quality_profile.py`, `.claude/commands/frg/setup-wizard.md` (section 3.9)

---

## 7. Persistent memory

`.claude/memory/MEMORY.md` is where lessons survive between sessions. `.claude/rules/forge.md` tells every session to check it. The wizard seeds it with the structure, key paths and workspace mode; the remaining sections fill up over time: architecture decisions and naming conventions (from `/frg:constitute`), known pitfalls, what worked, what failed, external API quirks and performance notes.

Commands that append to it follow fixed rules: one dated line per entry in the form "area: observation (feature and task, date)", a search first so a correction rewrites the old entry instead of sitting next to it, entries about a tool carry its version, and no standing rules (those are proposed to you, see [4.3](#43-when-the-constitution-and-claudemd-change)). The budget is 25 KB; when it is exceeded the command says so in its report but does not consolidate on its own.

Separate from memory, `.claude/session-state.md` is a small snapshot of the current feature that `/frg:implement` overwrites after each task, so a new session can pick up where the last one stopped (see [build to finish](feature-flow-build-to-finish.md)).

Source: `.claude/templates/memory.template.md`, `.claude/storage-rules.md` ("Memory Entry Rules")

---

## 8. MCP servers

| Server | Installed | Used for |
|--------|-----------|----------|
| **Context7** | Always: `.mcp.json` runs it with `npx`, in an exact version | Current library documentation. `/frg:research` and `/frg:plan` try it first and fall back to web search; implementing agents use it once per task for the library features they touch |
| **Chrome DevTools** | Only when acceptance criteria are checked in the browser (question 8 Auto or Browser only) | `/frg:verify` and `ac-verifier` drive the running app: navigate, click, fill forms, read console and network |
| **Jira (or another tracker)** | Not installed by Forge; you connect your own | `/frg:research`, `/frg:review-pr`, `/frg:decompose`, `/frg:evaluate` read issues, `/frg:decompose` also creates them, through it when `ISSUE_TRACKER` is `jira` (GitHub issues: through `gh`) |

The Chrome DevTools server starts through `scripts/chrome-devtools-mcp.sh`, which looks for a Chrome or Chromium debugging port (including browsers started by JetBrains IDEs and VS Code) on macOS, Linux and WSL. Set `CHROME_DEBUG_PORT` to point it at a specific port.

Both packages start in an exact version, which only a Forge release raises, so a new version on npm never reaches your sessions by itself. What a package itself depends on is not pinned: npm resolves that at the first start of a version.

Source: `.mcp.json`, `.claude/commands/frg/setup-wizard.md` (question 8), `scripts/chrome-devtools-mcp.sh`

---

## 9. Greenfield projects

A new, nearly empty project gets the same files, but built from intent instead of evidence:

- The wizard skips detecting architecture, error handling and state (nothing to scan), still reads the package and config files, and asks more instead.
- Commands that do not exist yet are filled with sensible framework defaults and marked `<!-- default, update after scaffolding -->`. The same marker goes on planned paths and structure in `project-config.json`, `CLAUDE.md` and the agents. `/frg:finalize` searches for the marker after each feature and replaces every default the feature has made real.
- Agents get framework-idiomatic examples instead of examples from your code.
- `/frg:constitute` interviews you, researches best practices, tags rules `[convention]` and adds the Scaffolding Guide. Run it again once the code matures, so evidence replaces convention.
- `/frg:onboard` is skipped; docs grow with each task.

Source: `.claude/commands/frg/setup-wizard.md` (step 0.5), `.claude/commands/frg/constitute.md`, `.claude/commands/frg/finalize.md` (phase 2.5)

---

## 10. Changing things later

| You want to change | Edit |
|--------------------|------|
| A model tier or one agent's model | The `model:` line of the agent in `.claude/agents/`, and the matching `MODEL_*` value in `project-config.json` so the next update keeps it |
| Effort of an agent | Its `effort:` line |
| Build, lint or type-check command | The field in `CLAUDE.md`, the key in `project-config.json` |
| Acceptance-criteria verification, URLs | `AC_VERIFICATION*` in `project-config.json`; add or remove the `chrome-devtools` entry in `.mcp.json` to match |
| Interactive or autonomous delivery | `DELIVERY_MODE` and the other delivery keys in `project-config.json` |
| Pull-request commands, tracker, related repositories | The `PR_*`, `ISSUE_*`, `JIRA_*`, `RELATED_WORKSPACES` keys |
| A business rule | The task that changes the code: you confirm the words with its spec or plan ([where it goes](#where-a-business-rule-goes)) |
| Any other project rule | `constitution.md` directly, or run `/frg:constitute` again (see [4.3](#43-when-the-constitution-and-claudemd-change)) |
| How work runs here (a process rule of your own) | A file of your own in `.claude/rules/`, never `forge.md` (see [4.4](#44-rules-for-how-work-runs)) |
| An independent gate or its items | `.claude/checklists/<gate>.md`; its `**Gate**: on/off` line switches it. These files are project-owned and never overwritten by updates |
| Context limit | `env` and `autoCompactWindow` in `settings.json` (see [machine checks](machine-checks.md#context-guard)) |
| Quality mechanisms | `.claude/quality-profile.json`, then run the validator |

`project-config.json` matters beyond the moment: on each update, `update.sh` fills the new templates with these values and merges them into your files, so your edits to agents and `CLAUDE.md` survive and template improvements still arrive. A value changed in the config therefore also reaches those files on the next update, unless you had changed it in the file itself.

**Re-running the wizard.** `/frg:setup-wizard` can be run again to regenerate the configuration files (`update.sh` restores `.claude/templates/` if you deleted it). It takes the defaults of its questions from the existing `project-config.json`, asks before overwriting `CLAUDE.md`, the agents you changed, `MEMORY.md` or a filled-in `constitution.md`, merges `settings.json`, keeps `quality-profile.json`, and never overwrites an existing `docs/` folder in an existing project.

Source: `.claude/commands/frg/setup-wizard.md` (step 3, step 4), `update.sh`
