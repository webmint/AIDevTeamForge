# /frg:setup-wizard — Project Initialization Wizard

You are running the initial setup wizard for AIDevTeamForge. Your job is to analyze the current project, ask the user targeted questions, and generate all configuration files.

## STEP 0: Workspace Mode Detection

Before scanning source code, determine whether this is a standalone project or a wrapper workspace.

### 0.1: Auto-Detect Nested Git Repos

Scan for directories at depth 1 (direct children of the workspace root) that contain a `.git/` directory. Exclude `node_modules`, `.git`, and hidden directories (directories starting with `.`).

### 0.2: Present Finding & Ask

**If exactly one nested `.git` directory is found** (e.g., `client-project/.git`):
Use AskUserQuestion: "I found a nested git repository at `[folder-name]/`. Is this a wrapper workspace where Claude artifacts live here and the actual source code lives in that subfolder?"
- Yes, this is a wrapper around `[folder-name]`
- No, this is a standalone project

**If zero nested `.git` directories are found:**
Use AskUserQuestion: "Is this a standalone project, or a wrapper workspace around a client project folder?"
- Standalone project (default)
- Wrapper workspace (then ask: "Which folder contains the client's source code?")

**If multiple nested `.git` directories are found:**
Use AskUserQuestion: "I found multiple nested git repositories: [list]. Is this a wrapper workspace? If so, which folder is the primary source root?"
- Standalone (default)
- Wrapper around [user picks one]

### 0.3: Set Source Root

Store the result for use in all subsequent steps:
- **Standalone**: `SOURCE_ROOT = "."`
- **Wrapper**: `SOURCE_ROOT = "[folder-name]"` (e.g., `client-project`)

If wrapper mode:
- Inform the user: "Wrapper mode activated. Source root: `[folder-name]/`. All Claude artifacts will live in the wrapper root. I'll scan the source code inside `[folder-name]/`."
- Verify the inner folder exists and contains files

## STEP 0.5: Greenfield Detection

Check if the project is new/empty. **When scanning source files, use the SOURCE_ROOT path** (`.` for standalone, `[folder-name]/` for wrapper).

1. Count source files inside SOURCE_ROOT (exclude `node_modules`, `.git`, `dist`, `build`, config files at root)
2. If **0-5 source files** (or only scaffold boilerplate from `create-vite`, `create-next-app`, `npm init`, etc.), this is a **GREENFIELD PROJECT**
3. If **6+ meaningful source files**, this is an **EXISTING PROJECT**

**If greenfield:**
- Skip auto-detection of architecture patterns, error handling patterns, and state management (there's no code to scan)
- Still check for `package.json`, `tsconfig.json`, and config files (these exist even in scaffolds)
- In Step 2, ask MORE questions since there's less to auto-detect
- In Step 3, use framework best practices for defaults instead of extracted patterns
- When generating CLAUDE.md, use the constitution's scaffolding section for project structure
- When generating agents, use framework-idiomatic patterns instead of project-specific ones

Inform the user: "This appears to be a [new/existing] project. I'll [ask you about your intended stack / analyze your existing codebase] to set things up."

## STEP 1: Auto-Detect Project Structure

**All scanning in this step targets SOURCE_ROOT** (STEP 0.3). Resolve all file paths (`package.json`, `tsconfig.json`, etc.) relative to SOURCE_ROOT.

Silently scan the project to detect as much as possible before asking questions. For greenfield projects, only scan config files. For existing projects, scan everything. Look for:

**Package managers & monorepo:**
- `package.json` → npm/yarn/pnpm, check `workspaces` field
- `pnpm-workspace.yaml` → pnpm workspaces
- `turbo.json` → Turborepo
- `nx.json` → Nx
- `lerna.json` → Lerna

**Frameworks:**
- `vue` or `nuxt` in dependencies → Vue/Nuxt
- `react` or `next` in dependencies → React/Next.js
- `svelte` or `@sveltejs/kit` in dependencies → Svelte/SvelteKit
- `angular` in dependencies → Angular
- `astro` in dependencies → Astro
- `@remix-run/react` in dependencies → Remix
- `express` or `fastify` or `koa` or `hono` in dependencies → Node.js backend
- `nestjs` in dependencies → NestJS
- `django` or `flask` in `requirements.txt` / `pyproject.toml` → Python backend

**Mobile frameworks:**
- `react-native` in dependencies → React Native
- `expo` in dependencies → Expo (React Native)
- `flutter` in `pubspec.yaml` → Flutter
- `.xcodeproj` or `.xcworkspace` presence → iOS native (Swift)
- `build.gradle.kts` with `com.android.application` plugin → Android native (Kotlin)
- `ios/` + `android/` directories → cross-platform mobile

**TypeScript:**
- `tsconfig.json` presence and `strict` setting
- Check if `strict: true` or individual strict flags

**Testing:**
- `vitest` in dependencies → Vitest
- `jest` in dependencies → Jest
- `playwright` or `@playwright/test` → Playwright
- `cypress` → Cypress
- `pytest` in requirements → Pytest

**Linting:**
- `.eslintrc.*` or `eslint.config.*` → ESLint (note config style: flat vs legacy)
- `prettier` in dependencies → Prettier
- `.pylintrc` or `ruff.toml` → Python linting

**Styling:**
- `tailwindcss` in dependencies → Tailwind
- `sass` or `scss` in dependencies → SCSS
- `styled-components` or `@emotion` → CSS-in-JS

**State management:**
- `pinia` → Pinia
- `redux` or `@reduxjs/toolkit` → Redux
- `zustand` → Zustand
- `vuex` → Vuex (legacy)

**API layer:**
- `@apollo/client` or `graphql` → GraphQL
- `axios` or `@tanstack/react-query` → REST
- `trpc` → tRPC

**Build tools:**
- `vite` → Vite
- `webpack` → Webpack
- `esbuild` → esbuild
- `turbopack` → Turbopack

**Architecture patterns** (scan source code structure):
- `src/domain/`, `src/data/`, `src/presentation/` → Clean Architecture
- `src/bloc/` or `BLoC` in filenames → BLoC pattern
- `src/controllers/`, `src/models/`, `src/views/` → MVC
- `src/modules/` with self-contained folders → Modular/Feature-based
- `src/stores/` → Store-based state management
- `src/screens/` or `src/navigation/` → Mobile screen-based architecture

**Error handling patterns** (scan a few source files):
- `Either`, `Left`, `Right` imports → Either/Result pattern (purify-ts, fp-ts, neverthrow)
- Mostly `try/catch` → Traditional error handling

**Runtimes:**
- `deno.json` or `deno.jsonc` → Deno
- `bun.lockb` or `bunfig.toml` → Bun

**Other:**
- `Dockerfile` → Docker
- `.github/workflows/` → GitHub Actions CI/CD
- `Makefile` → Make-based build
- Python `pyproject.toml` / `setup.py` → Python project
- `go.mod` → Go project
- `Cargo.toml` → Rust project

## STEP 2: Present Findings & Ask Questions

Present what you detected in a clear summary, then ask the user to confirm and fill gaps.

Use AskUserQuestion for each category. Batch related questions. Example flow:

### Question 1: Project Type
"I detected [findings]. What type of project is this?"
- Frontend application
- Backend API/service
- Full-stack application
- Library/package
(let user pick or type custom)

### Question 2: Primary Framework & Language
"I found [framework] with [language]. Is this correct?"
- Confirm detected stack
- Correct if wrong
(show what you detected, let them adjust)

### Question 3: Architecture Pattern
**Existing**: "I see [pattern indicators]. Which architecture pattern does this project follow?"
**Greenfield**: "Which architecture pattern do you want to follow?"
- Clean Architecture (layers: data, domain, presentation)
- MVC/MVVM
- Feature-based/Modular
- Simple/Flat structure
- Other (describe)

### Question 4: Error Handling Strategy
**Existing**: "I found [pattern indicators]. How does this project handle errors?"
**Greenfield**: "How should this project handle errors?"
- Either/Result monads (purify-ts, fp-ts, neverthrow)
- Try/catch with custom error types
- Traditional try/catch
- HTTP error codes (backend)
- Mixed

### Question 5: Development Workflow Preferences
"How strict should the enforcement be?"
- Strict: Every phase gate requires approval, all hooks active
- Moderate: Approval for specs and tasks, hooks active, verify is optional
- Light: Approval for specs only, hooks active
(recommend Strict for new users)

### Question 6: Additional Context
"Anything else I should know about this project? (team conventions, external services, special patterns, deployment targets)"
- Free text input

### Question 7: AI Attribution in Commits
"Should commits created by Claude include AI co-author attribution (Co-Authored-By trailer)?"
- No — commits will have no AI/Claude mention (recommended, default)
- Yes — commits will include `Co-Authored-By: Claude <noreply@anthropic.com>`

(Default to "No" if the user skips or doesn't have a preference.)

### Question 8: Agent Model Tiers
"Agents are grouped into three tiers based on the reasoning they require. Which model should each tier use?"

| Tier | Default | Agents | Purpose |
|------|---------|--------|---------|
| **Think** (design & architecture) | opus | `architect`, `api-designer`, `security-reviewer` | Design decisions, interface contracts, security analysis — requires deep reasoning |
| **Do** (implementation) | sonnet | `backend-engineer`, `frontend-engineer`, `mobile-engineer`, `db-engineer`, `devops-engineer`, `migration-engineer`, `runtime-debugger`, `performance-analyst`, `design-auditor` | Building code following established patterns — benefits from speed |
| **Verify** (review & testing) | sonnet | `code-reviewer`, `ac-verifier`, `qa-engineer` | Code review, AC verification, test generation — needs to understand intent but not design from scratch |

- Think tier: opus (default) or sonnet
- Do tier: sonnet (default) or opus
- Verify tier: sonnet (default) or opus

The `tech-writer` agent is hardcoded to `sonnet` regardless of tier choices.

(Default to opus/sonnet/sonnet if the user skips or doesn't have a preference.)

Then ask: "Which context window does your main session use?" — **200k** (default) or **1M**. The context guard hook (`.claude/hooks/forge/context-guard.py`) warns at 75 % and asks for a stop at 85 % of it; with a wrong value it stops a 1M session far too early, or warns a 200k session too late. Recorded in `settings.json` (step 3.3).

### Question 9: Acceptance Criteria Verification
"How should acceptance criteria be verified during `/frg:verify`?"
- **Auto** (recommended for frontend/fullstack) — Verify AC against the running app when Chrome DevTools MCP is available; fall back to code reading when not. Backend AC items verified via API calls when possible.
- **Browser only** — Always verify frontend AC via Chrome MCP. Warns if MCP is not available.
- **API only** — Verify AC via API calls and test runner only. No browser interaction. (recommended for backend-only projects)
- **Off** — Verify AC by reading code only (current behavior). (recommended for libraries, CLI tools, Figma plugins)

**Auto-suggestion logic** (suggest based on detected project type):
- Frontend or fullstack project → suggest **Auto**
- Backend-only project with API endpoints detected → suggest **API only**
- Library/package, CLI tool → suggest **Off**
- Figma plugin (`@figma/plugin-typings` in dependencies) → suggest **Off**

**Conditional follow-up (if Auto or Browser only):**
"What URL does your dev server serve the app on?"
- Auto-detect from `package.json` scripts: look for `--port`, `PORT=`, Vite default `5173`, Next.js default `3000`, webpack-dev-server default `8080`, Angular default `4200`
- Present detected URL and let user confirm or change
- Store in `AC_VERIFICATION_URL`

**Conditional follow-up (if Auto or API only, and backend detected):**
"What is the base URL for API endpoints? (Leave empty if not applicable)"
- Auto-detect from backend framework defaults: Express/NestJS `3000`, FastAPI `8000`, Django `8000`
- Store in `AC_VERIFICATION_API_BASE`

(Default to "Auto" for frontend/fullstack, "Off" for library/CLI if user skips.)

**Conditional: Chrome DevTools MCP** (if Auto or Browser only):
Add the chrome-devtools MCP server to `.mcp.json`:
```json
"chrome-devtools": {
  "command": "./scripts/chrome-devtools-mcp.sh",
  "args": []
}
```
If AC_VERIFICATION is "off" or "api-only", do NOT add chrome-devtools to `.mcp.json` — it would be useless for these projects.

### Question 10: Delivery Mode
"How should features be delivered?"
- **Conductor** (recommended, default) — name a task or a ticket and the session runs the whole spec cycle (`/frg:conduct`, one subagent per phase), research first. You approve each spec, each plan and each pull request before it opens; a breakdown self-approves after a clean independent gate; otherwise you are asked only at STOP conditions (`.claude/commands/_autonomous-mode.md`). The push guard hook then limits pushes to feature branches and denies force pushes, merges and settings writes. Writes `DELIVERY_MODE: "autonomous"`.
- **Manual** — you run each command by hand; every command stops at its gates and questions, and you approve each spec, plan and breakdown. Writes `DELIVERY_MODE: "interactive"`.

**Conditional follow-ups (if Conductor):**
- "Which points stay interactive?" (multi-select, default none; offer **All** first): `breakdown`, `fix`, the other point ids of `_autonomous-mode.md` → "Interactive Points". Store as `DELIVERY_GATES`, space-separated `<point>=interactive` pairs (empty string for none), or `all` when the user picks **All** (every point except `context`).
- "How does a finished feature reach the default branch?" — **Pull request** (the branch is pushed and a PR opened after your yes; you merge; needs an authenticated `gh`) or **Local** (the feature is squashed on its branch; you merge). Default: **Pull request** when `git remote get-url origin` is a `github.com` URL and `gh auth status` succeeds, else **Local** (pull requests are GitHub-only). Store as `MERGE_MODE` (`pr` | `local`).
- Pull request only: "Run an independent /frg:review-pr after each pull request opens?" — **Yes** (default; a separate session, extra cost per PR) or **No**. Store as `REVIEW_PR_AFTER_OPEN` (`on` | `off`).
- "Is there a roadmap file listing the features in order?" (optional): a markdown table with `ID`, `Title`, `Depends on` columns. Store its path as `ROADMAP_FILE`, or an empty string.
- `PUSH_REMOTE` (default `origin`) and `PUSH_BRANCH_PREFIXES` (default `spec/ fix/ refactor/ chore/`) are written with their defaults; mention that they can be edited.

(Default to "Conductor" if the user skips. Manual writes `DELIVERY_MODE: "interactive"` and leaves the other delivery keys out.)

### Question 11: Pull Requests and Issue Tracker
Used by `/frg:review-pr` (review of a PR with no spec), `/frg:research` (reads an issue the topic names) and `/frg:decompose`. In wrapper mode, run its git commands inside the Source Root. Detect the host from `git remote get-url origin` and propose the matching preset from `.claude/commands/frg/review-pr.md` → "Configuration":
- `github.com` in the URL → the GitHub (`gh`) preset; `gitlab` in the URL → the GitLab (`glab`) preset.
- Any other host, or no remote → ask for the commands (`<N>` = PR number, `<KEY>` = issue key), or skip them (`/frg:review-pr` then stops with the keys to set). A host without PR refs uses `refs/heads/<HEAD>` as `PR_HEAD_REF` (`<HEAD>`: the head branch in the view output). Credentials (an API token) stay in the environment, referenced as `$VAR`, never in `project-config.json`.

"Which commands show a pull request?" — show the proposed `PR_VIEW_COMMAND`, `PR_DIFF_COMMAND`, `PR_SEARCH_COMMAND` and `PR_HEAD_REF`; the user accepts, edits any of them, or skips them.

"Which remote holds the pull requests?" — only when `git remote` lists more than `origin` (a fork workflow usually has `upstream`): propose `upstream` when it exists → `PR_REMOTE`; with the GitHub preset, also suggest `gh repo set-default <upstream repo>` so `gh` reads the PRs from the same repository. Otherwise skip it (the default is `PUSH_REMOTE`, else `origin`).

"Which issue tracker does the team use?"
- **None** (default) — `ISSUE_TRACKER: "none"`.
- **Jira** — an MCP server with tools that read one issue by key, its reporter and its comments (the Atlassian server's `getJiraIssue`, `listJiraIssueComments`) and, for `/frg:decompose`, tools that create an issue, list a project's issue types, search issues (an epic's children), create an issue link and list link types. Ask for the server name as it appears in its tool names `mcp__<server>__…` (default `atlassian`; propose a connected server with the read tool) → `JIRA_MCP_SERVER`, and for the site when the account has several (`acme.atlassian.net`) → `JIRA_SITE`. Key pattern default `[A-Z][A-Z0-9]+-[0-9]+`.
- **GitHub Issues** — read with `gh issue view`. Key pattern default `#[0-9]+`; with the GitHub preset, propose `in:title,body` in `PR_SEARCH_COMMAND` (PRs name issues in the description: `Closes #123`).

Show the key pattern default and let the user replace it → `ISSUE_KEY_PATTERN`.

### Question 12: Other Repositories
Used by `/frg:decompose`. "Does work in this workspace span other repositories (a separate front end or back end)?"
- **No** (default) — `RELATED_WORKSPACES: ""`.
- **Yes** — ask for this workspace's role, what it delivers (one or more, for a repository with several), then for each other part its role and its workspace path (the directory that holds its `CLAUDE.md`, absolute or relative to this workspace). Each role is in English, without `=` or `;`, and used once. A part whose workspace is not installed yet gets an empty path. A non-empty path that holds no `CLAUDE.md` is not written: ask again, or take an empty path. Write one string, parts separated by `;`, each `<role>=<path>`, this workspace's roles at `.` → `RELATED_WORKSPACES` (`"backend API=.; web front end=../web-ws; mobile app="`).

## STEP 3: Generate Configuration Files

Based on detection + user answers, generate ALL of the following files. Read each template from `.claude/templates/`, fill in the placeholders, and write the output files.

### 3.1: Generate CLAUDE.md

Read `.claude/templates/CLAUDE.template.md` and generate `CLAUDE.md` at project root.

Replace ALL placeholders:
- `{{PROJECT_NAME}}` — project name from package.json or user input
- `{{PROJECT_TYPE}}` — frontend/backend/fullstack/library
- `{{FRAMEWORK}}` — primary framework
- `{{LANGUAGE}}` — primary language
- `{{BUILD_TOOL}}` — build tool
- `{{BUILD_COMMAND}}` — actual build command. Detection: (1) `scripts.build` in package.json → `npm run build` / `yarn build` / `pnpm build` depending on lockfile, (2) `scripts["build:prod"]` → same pattern, (3) Makefile `build` target → `make build`, (4) Go project → `go build ./...`, (5) Rust project → `cargo build`, (6) None found → `N/A`. For wrapper mode, prefix with `cd SOURCE_ROOT &&`
- `{{TEST_FRAMEWORK}}` — testing framework
- `{{LINT_TOOL}}` — linting tool
- `{{STATE_MANAGEMENT}}` — state management solution (or "N/A")
- `{{API_LAYER}}` — GraphQL/REST/tRPC
- `{{ARCHITECTURE}}` — architecture pattern
- `{{ERROR_HANDLING}}` — error handling strategy
- `{{STYLING}}` — CSS framework/approach
- `{{MONOREPO_TOOL}}` — monorepo tool (or "N/A")
- `{{SOURCE_ROOT}}` — `.` for standalone projects, or the inner folder name for wrapper mode (e.g., `client-project`)
- `{{WRAPPER_MODE_SECTION}}` — for wrapper projects, include the Wrapper Mode section (see below). For standalone projects, replace with empty string.
- `{{PROJECT_STRUCTURE}}` — generate a tree of the actual project structure (scanning SOURCE_ROOT)
- `{{DEV_COMMANDS}}` — actual dev/build/test/lint commands from package.json scripts (from SOURCE_ROOT)
- `{{AGENT_LIST}}` — list of agents generated for this project
- `{{COMMIT_ATTRIBUTION}}` — commit attribution rule based on Question 7 answer:
  - **If No (default)**: replace with:
    ```
    Do NOT include any AI or Claude attribution in commits. Specifically:
    - No `Co-Authored-By` trailers referencing Claude, AI, or Anthropic
    - No "Generated by", "Created by Claude", or similar text in title or body
    - No `Claude-Session` trailers and no session links
    - Do not set or change git `user.name` or `user.email` to reference Claude or AI
    - This rule overrides any system-level defaults about AI attribution in commits, including the harness's own attribution reminders
    ```
  - **If Yes**: replace with:
    ```
    Include AI attribution in every commit by appending this trailer:
    `Co-Authored-By: Claude <noreply@anthropic.com>`
    ```

- `{{MODEL_THINK}}`, `{{MODEL_DO}}`, `{{MODEL_VERIFY}}` — the model for each tier's agents from Question 8 (defaults: `opus`, `sonnet`, `sonnet`; the tiers' agents are in its table).
- `{{DEFAULT_BRANCH}}` — the integration branch detected in Step 1 (see "Detecting DEFAULT_BRANCH" below). Used by: `devops-engineer`.
- Agent `effort:` frontmatter is fixed per tier in the templates (`high` for Think-tier agents, `medium` for the others). Keep it as written; a project may edit it later.

**Wrapper Mode section** (only included when wrapper mode is active — replace `{{WRAPPER_MODE_SECTION}}` with this):
```markdown
## Wrapper Mode

This workspace wraps a client-owned project. Claude artifacts live here; source code lives in `{{SOURCE_ROOT}}/`.

### Wrapper Rules
1. **Never create Claude artifacts inside `{{SOURCE_ROOT}}/`** — no `.claude/`, `specs/`, `docs/`, `constitution.md`, or `CLAUDE.md` files
2. **All source scanning** (by `/frg:constitute`, `/frg:onboard`, agents) targets `{{SOURCE_ROOT}}/` as the base path
3. **Git auto-commits** apply to both repos — wrapper gets workflow commits, source repo gets WIP commits per task that are squashed into one clean commit (format: `[TICKET-ID] - Description`) when `/frg:finalize` runs
4. **File paths** in specs and tasks use workspace-relative paths (e.g., `{{SOURCE_ROOT}}/src/components/Button.tsx`)
```

Fill the commands section with REAL commands from the project's `package.json` scripts (or `Makefile`, `pyproject.toml`, etc.). Do NOT use placeholder commands.

**Greenfield note**: If no scripts exist yet (empty `package.json`), generate sensible defaults based on the chosen framework and build tool (e.g., `vite dev`, `vitest`, `eslint .`). Mark them with a comment: `<!-- default, update after scaffolding -->`. Use this same token on **every** text that describes something the scaffolding feature has not created yet: planned paths and structure in `PROJECT_PATHS` and `PROJECT_STRUCTURE` (in `project-config.json` and wherever they are substituted: `CLAUDE.md`, the agents' Project Paths), and planned commands in `DEV_COMMANDS`. One token everywhere lets `/frg:finalize` find and replace all of them once the scaffolding has landed (Phase 2.5).

### 3.1.1: Save CLAUDE.md Baseline

After generating `CLAUDE.md`, save a baseline for three-way merge support in `update.sh`:
1. Read `.claude/templates/CLAUDE.template.md`
2. Substitute all `{{PLACEHOLDER}}` variables (same values used in 3.1)
3. Save the result to `.claude/.baseline/CLAUDE.md`

Create the `.claude/.baseline/` directory if it doesn't exist. The baseline is the template with placeholders resolved but **without** any project-specific custom sections — it represents what the template alone produces.

### 3.2: Generate Agents

Read agent templates from `.claude/templates/agents/` and generate `.claude/agents/`.

**Decide which agents to create based on project type and detected stack:**

#### Always included (all project types):
| Agent | Why |
|-------|-----|
| `code-reviewer` | Every project needs code review |
| `qa-engineer` | Every project needs tests |
| `runtime-debugger` | Every project has runtime bugs |
| `tech-writer` | Every project needs documentation |
| `security-reviewer` | Every project needs security review — not just auth projects |

#### By project type:
| Condition | Agents |
|-----------|--------|
| Frontend detected (web — has `react-dom`, `vue`, `svelte`, `angular`, etc.) | `frontend-engineer` |
| Mobile-only detected (`react-native` without `react-dom`) | `mobile-engineer` (instead of `frontend-engineer`) |
| Backend framework detected (Express, NestJS, FastAPI, etc.) | `backend-engineer` |
| Core/library without backend framework | `architect` (instead of backend-engineer) |
| Both frontend + backend | `frontend-engineer` + `backend-engineer` + `architect` |
| Library/package | `architect` |

#### By detected stack (conditional):
| Condition | Agent |
|-----------|-------|
| Database detected (prisma, typeorm, sequelize, mongoose, knex, drizzle, SQLAlchemy, etc.) | `db-engineer` |
| Docker/CI detected (Dockerfile, .github/workflows/, .gitlab-ci.yml) | `devops-engineer` |
| Frontend project with styling framework | `design-auditor` |
| API project (REST or GraphQL) | `api-designer` |
| Frontend or API project | `performance-analyst` |
| Existing codebase with deprecated code or migration keywords in recent commits | `migration-engineer` |
| Mobile framework detected (React Native, Expo, Flutter, Swift/Xcode, Kotlin/Android) | `mobile-engineer` |
| AC_VERIFICATION != "off" (Question 9) | `ac-verifier` |

For each agent:
- **Preserve ALL template content** — do NOT condense, simplify, or remove sections from the template
- Replace `{{FRAMEWORK}}`, `{{LANGUAGE}}`, `{{ARCHITECTURE}}`, `{{ERROR_HANDLING}}`, `{{PROJECT_PATHS}}` (the project's source paths), `{{TESTING}}`, `{{LINT_CONFIG}}` (the linting setup) and `{{STYLING}}` with the actual values
- Replace `{{TYPE_SAFETY_RULES}}` with language-appropriate type safety rules. Generate 3-5 bullet points covering: escape-hatch types to avoid, null/optional safety patterns, unsafe cast/assertion patterns, and any language-specific type concerns. Base these on `{{LANGUAGE}}` — use your knowledge of the language's type system. Example for TypeScript: "No `any` types without justification, use optional chaining for nullable access, no unsafe type assertions." Example for Dart: "No `dynamic` without justification, proper null safety with `late`/`required`, avoid `as` casts." For unfamiliar languages, generate generic rules: "Avoid escape-hatch types, handle nullable values explicitly, no unsafe type casts."
- Add project-specific patterns you discovered during detection (existing projects) or framework best-practice patterns (greenfield) — add these as NEW sections or append to existing sections, never replace template content
- Replace `{{MODEL_THINK}}`, `{{MODEL_DO}}`, or `{{MODEL_VERIFY}}` with the model chosen for each tier in Question 8 (defaults: opus/sonnet/sonnet). Each template uses the placeholder for its tier.
- **Greenfield**: Use framework-idiomatic examples in agents since there's no project code to reference yet

**CRITICAL**: The generated agent file = full template content + placeholder replacements + project-specific additions. Never subtract from the template.

### 3.2.1: Save Agent Baselines

After generating all agents, save a **baseline** for each — the template with placeholders substituted but **without** project-specific additions. These baselines enable `update.sh` to three-way merge on the next update (applying only template diffs while preserving project customizations).

For each generated agent:
1. Read the original template from `.claude/templates/agents/[name].template.md`
2. Substitute all `{{PLACEHOLDER}}` variables (same values used in 3.2)
3. Save the result to `.claude/agents/.baseline/[name].md`

Create the `.claude/agents/.baseline/` directory if it doesn't exist.

### 3.3: Generate settings.json

Read `.claude/templates/settings.template.json` and generate `.claude/settings.json`.

Configure PostToolUse hooks based on detected tooling:
- TypeScript project → `tsc --noEmit --pretty 2>&1 | head -20`
- Python project → `python -m py_compile` or `mypy --no-error-summary`
- Go project → `go vet ./...`
- Rust project → `cargo check 2>&1 | head -20`

Adjust the `cd` path in the hook to the actual project directory where the type checker should run. For monorepos, point to the root or the appropriate package.

**Wrapper mode**: Prefix the type-check command with `cd SOURCE_ROOT &&` so the type checker runs in the correct directory. For example: `cd client-project && tsc --noEmit --pretty 2>&1 | head -20`.

**Context window** (Question 8): if the answer is **1M**, add `"env": { "FORGE_CONTEXT_WINDOW": "1000000" }` to `settings.json` (merge into an existing `env` object). For 200k, add nothing.

**Commit attribution** (Question 7): if the answer is **No**, also add this key to `settings.json`, so Claude Code itself stops adding attribution and no longer contradicts the CLAUDE.md rule:
```json
"attribution": { "commit": "", "pr": "", "sessionUrl": false }
```
Empty strings and `sessionUrl: false` work on every Claude Code version that knows `attribution`; do not use the older `includeCoAuthoredBy` key (deprecated). If the answer is **Yes**, leave `attribution` unset.

**Forge hooks**: Read `.claude/hooks/forge/settings-hooks.json`. For each event key under its `hooks` object (e.g. `PreToolUse`), append that event's matcher groups to the same event in the generated `settings.json` (create the event array if missing). Copy the groups verbatim. Their commands point into `.claude/hooks/forge/`, and `update.sh` later replaces exactly those groups on update. If the fragment's `hooks` object is empty, skip this step. Never put project hooks under `.claude/hooks/forge/`: that directory is template-owned and is overwritten on update.

### 3.4: Generate Memory

Read `.claude/templates/memory.template.md` and generate `.claude/memory/MEMORY.md`.

Pre-populate with:
- Project structure summary
- Key file paths
- Architecture pattern notes
- Any patterns you discovered during detection

Replace `{{WORKSPACE_MODE}}` with `standalone` or `wrapper`, and `{{SOURCE_ROOT}}` with `.` or the inner folder name.

### 3.5: Create constitution.md stub

Read `.claude/templates/constitution.template.md` and copy it to `constitution.md` at project root. Replace header placeholders (`{{PROJECT_NAME}}`, `{{DATE}}`, `{{PROJECT_TYPE}}`, `{{FRAMEWORK}}`, `{{LANGUAGE}}`, `{{ERROR_HANDLING}}`, `{{TESTING}}`) with actual values from detection and user answers. Leave all `_Run /frg:constitute to populate_` sections and all `[universal]` sections intact — these are the sentinel strings that other commands check to verify the constitution has been populated.

### 3.6: Create docs/ folder

Create the documentation directory structure:
```
docs/
  overview.md              # Stub with project name and "TODO: populate after /frg:constitute"
  architecture.md          # Stub with "TODO: populate after /frg:constitute"
  features/                # Empty directory (created with .gitkeep)
  api/                     # Empty directory (created with .gitkeep) — only if API project
  guides/                  # Empty directory (created with .gitkeep)
```

For **existing projects**: If a `docs/` directory already exists, do NOT overwrite it. Warn the user and skip this step.

For **greenfield projects**: Create the stubs. The tech-writer agent will populate them as features are built.

### 3.7: Wrapper Mode Setup (wrapper only)

If wrapper mode is active, perform these additional steps:

1. **Add inner folder to .gitignore**: Append `[SOURCE_ROOT]/` to the wrapper's `.gitignore` file (create `.gitignore` if it doesn't exist). This prevents the wrapper repo from tracking the inner project's files.
   ```
   # Inner project (separate git repo)
   [SOURCE_ROOT]/
   ```

2. **Check for inner project's .claude/**: If the inner project already has a `.claude/` directory, warn the user: "The inner project at `[SOURCE_ROOT]/` already has its own `.claude/` directory. This wrapper's `.claude/` will take precedence for Claude Code running in the wrapper root."

### 3.8: Write Project Config

Write `.claude/project-config.json` containing **all** template variable values used during generation. This file is read by `update.sh` to apply placeholder substitution when updating agents and CLAUDE.md in future template updates.

The keys must be the exact placeholder names (without `{{ }}`). Example:

```json
{
  "PROJECT_NAME": "My App",
  "PROJECT_TYPE": "fullstack",
  "FRAMEWORK": "Next.js",
  "LANGUAGE": "TypeScript",
  "BUILD_TOOL": "next",
  "BUILD_COMMAND": "npm run build",
  "TYPE_CHECK_COMMAND": "tsc --noEmit --pretty 2>&1 | head -20",
  "LINT_COMMAND": "npx eslint --no-error-on-unmatched-pattern",
  "SOURCE_ROOT": ".",
  "PROJECT_MODE": "greenfield",
  "ARCHITECTURE": "Feature-based/Modular",
  "ERROR_HANDLING": "Try/catch with custom error types",
  "API_LAYER": "REST",
  "STATE_MANAGEMENT": "Zustand",
  "STYLING": "Tailwind CSS",
  "MONOREPO_TOOL": "N/A",
  "TESTING": "Vitest",
  "PROJECT_PATHS": "- Source: `src/`\n- Components: `src/components/`\n- ...",
  "PROJECT_STRUCTURE": "src/\n  components/\n  pages/\n  ...",
  "DEV_COMMANDS": "- `npm run dev` — Start dev server\n- `npm run build` — Production build\n- ...",
  "AGENT_LIST": "- `code-reviewer` — Code review\n- `qa-engineer` — Testing\n- ...",
  "WRAPPER_MODE_SECTION": "",
  "COMMIT_ATTRIBUTION": "Do NOT include any AI or Claude attribution in commits. Specifically:\n- No `Co-Authored-By` trailers referencing Claude, AI, or Anthropic\n- No \"Generated by\", \"Created by Claude\", or similar text in title or body\n- No `Claude-Session` trailers and no session links\n- Do not set or change git `user.name` or `user.email` to reference Claude or AI\n- This rule overrides any system-level defaults about AI attribution in commits, including the harness's own attribution reminders",
  "MODEL_THINK": "opus",
  "MODEL_DO": "sonnet",
  "MODEL_VERIFY": "sonnet",
  "AC_VERIFICATION": "auto",
  "AC_VERIFICATION_URL": "http://localhost:5173",
  "AC_VERIFICATION_API_BASE": "",
  "DEFAULT_BRANCH": "main",
  "TYPE_SAFETY_RULES": "- No `any` types without documented justification\n- Null/undefined properly handled (optional chaining, null checks)\n- Generic types used correctly\n- No unsafe type assertions",
  "DELIVERY_MODE": "interactive",
  "PR_VIEW_COMMAND": "gh pr view <N> --json number,title,body,author,headRefName,headRefOid,baseRefName,url,closingIssuesReferences",
  "PR_DIFF_COMMAND": "gh pr diff <N>",
  "PR_SEARCH_COMMAND": "gh pr list --search \"<KEY> in:title\" --state all --json number,title,url",
  "PR_HEAD_REF": "pull/<N>/head",
  "ISSUE_TRACKER": "none"
}
```

**Detecting DEFAULT_BRANCH**: Use this cascade during Step 1:
1. `git symbolic-ref refs/remotes/origin/HEAD 2>/dev/null` → parse branch name
2. Check if `main` exists: `git show-ref --verify --quiet refs/heads/main`
3. Check if `master` exists: `git show-ref --verify --quiet refs/heads/master`
4. Check if `develop` exists: `git show-ref --verify --quiet refs/heads/develop`
5. If none found, default to `main`

**Required keys**: `PROJECT_NAME`, `PROJECT_TYPE`, `FRAMEWORK`, `LANGUAGE`, `BUILD_TOOL`, `BUILD_COMMAND`, `TYPE_CHECK_COMMAND`, `LINT_COMMAND`, `SOURCE_ROOT`, `PROJECT_MODE`, `ARCHITECTURE`, `ERROR_HANDLING`, `API_LAYER`, `STATE_MANAGEMENT`, `STYLING`, `MONOREPO_TOOL`, `TESTING`, `PROJECT_PATHS`, `PROJECT_STRUCTURE`, `DEV_COMMANDS`, `AGENT_LIST`, `WRAPPER_MODE_SECTION`, `COMMIT_ATTRIBUTION`, `MODEL_THINK`, `MODEL_DO`, `MODEL_VERIFY`, `AC_VERIFICATION`, `AC_VERIFICATION_URL`, `AC_VERIFICATION_API_BASE`, `DEFAULT_BRANCH`, `TYPE_SAFETY_RULES`.

**Optional delivery keys** (Question 10; a missing key means its default, so older configs need no migration): `DELIVERY_MODE` (`interactive` | `autonomous`; missing = `interactive`), and in autonomous mode `DELIVERY_GATES`, `MERGE_MODE`, `REVIEW_PR_AFTER_OPEN`, `ROADMAP_FILE`, `PUSH_REMOTE`, `PUSH_BRANCH_PREFIXES`. Every value is a JSON string, as for the other keys.

**Optional review keys** (Question 11; a missing key means its default): `PR_VIEW_COMMAND`, `PR_DIFF_COMMAND`, `PR_SEARCH_COMMAND`, `PR_HEAD_REF`, `PR_REMOTE`, `ISSUE_TRACKER` (`jira` | `github` | `none`), `ISSUE_KEY_PATTERN`, and for Jira `JIRA_MCP_SERVER`, `JIRA_SITE`. Write the user's answers as JSON strings; every Question 11 key that is skipped or does not apply is `""`, never `"N/A"` (the rule below is for the other keys). Placeholders `<N>` and `<KEY>` stay literal: commands replace them at run time.

**Optional parts key** (Question 12): `RELATED_WORKSPACES`, written as one string on **Yes** and as `""` on **No**, like the skipped Question 11 keys. `""` and `"N/A"` mean off.

Use the exact same values you substituted into the templates. For multi-line values, use `\n` for newlines in the JSON string. For values that don't apply, use `"N/A"` (not empty string).

### 3.9: Create the Project Binding

Create `.claude/quality-profile.json`, the per-project binding of the generic quality mechanisms: `python3 scripts/forge/quality_profile.py init --integration-ref origin/<DEFAULT_BRANCH>` writes every key present and unset (an empty value; the mechanism then runs in its manual form), except `integrationRef` and `auditGate`. The audit gate is on by default, active from the first feature spec (an audit after every 3 merged feature specs), so a project is audited while its patterns are still cheap to fix. Then run `python3 scripts/forge/quality_profile.py validate`. Fill nothing else here: `/frg:constitute` and `/frg:onboard` fill most keys from the constitution and the codebase; `ratchets`, `baselineFile` and `semanticClones` are filled by hand when the project adopts a clone detector or a counted rule. When `scripts/forge/` is not installed, write the same file by hand: a JSON object with every key of the validator set to `[]`, `{}` or `""`.

## STEP 4: Cleanup & Summary

1. Ask the user: "Setup is complete. Should I remove the `.claude/templates/` directory? (It's no longer needed but can be kept for re-running the wizard.)"
2. If yes, delete `.claude/templates/`
3. Present a summary:

```
## Setup Complete

### Generated Files:
- CLAUDE.md — Project configuration and workflow
- .claude/settings.json — Hooks and plugins
- .claude/agents/[list agents].md — Specialized agents
- .claude/memory/MEMORY.md — Persistent memory (pre-seeded)
- constitution.md — Constitution stub (run /frg:constitute to populate)
- .claude/quality-profile.json — Project binding, audit gate on, other keys unset (/frg:constitute and /frg:onboard fill most; ratchets by hand)
- specs/ — Feature specifications directory
- docs/ — Project documentation directory

### Detected Stack:
- Type: [type]
- Framework: [framework]
- Language: [language]
- Testing: [test framework]
- Linting: [lint tool]
- Architecture: [pattern]

### Workspace Mode:
- Mode: [standalone / wrapper]
- Source Root: [. / folder-name]
[Wrapper only]:
- Inner project added to .gitignore
- Git auto-commits apply to wrapper repo only
- Source code in inner repo is committed manually by the developer

### Next Steps:
1. Review the generated files and adjust if needed
2. Run /frg:constitute to generate your project's constitution (the conductor will not start without it)
3. [Existing projects only] Run /frg:onboard to generate comprehensive codebase documentation
4. Start working: Conductor mode: name your first task or ticket in a new session; Manual mode: /frg:specify "your first feature"
```

4. **Write setup completion marker**: After presenting the summary, write `.claude/setup-complete` with content:
   ```
   Setup completed: [current date and time]
   Generated files: CLAUDE.md, .claude/settings.json, agents, memory, constitution.md stub, specs/, docs/
   ```
   This marker allows other commands to detect whether setup-wizard ran to completion. If the file is missing, setup may have been interrupted mid-generation.

## IMPORTANT RULES

1. **Never guess** — if you can't detect something, ask
2. **Use real paths** — all generated paths must point to actual directories in the project
3. **Use real commands** — all generated commands must come from the project's actual scripts
4. **Preserve existing files** — if `CLAUDE.md` or `.claude/settings.json` already exists, warn the user and ask before overwriting
5. **Validate after generation** — read back each generated file to verify it has no unresolved `{{PLACEHOLDER}}` variables
6. **Wrapper isolation** — in wrapper mode, never create any Claude artifact (`.claude/`, `specs/`, `docs/`, `constitution.md`, `CLAUDE.md`) inside SOURCE_ROOT. All Claude artifacts belong in the wrapper root.
