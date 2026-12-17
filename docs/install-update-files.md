# Installing, updating, wrapper mode, and where files live

This page covers how Forge gets into a project (`install.sh`), how a project moves to a newer Forge version (`update.sh`), how wrapper mode keeps a client's repository free of Forge files, and where every artifact Forge writes is stored.

## Installing

Forge is installed from a clone of the Forge repository into an existing project folder:

```
./install.sh ~/Projects/my-app                          # standalone project
./install.sh --wrapper ~/Projects/my-workspace client-app   # wrapper workspace around client-app/
```

The target folder must already exist. In wrapper mode the inner folder must exist too; if it has no `.git/`, the script warns and continues.

**What it copies into the target:**

| Copied | Notes |
|--------|-------|
| `.claude/` | Commands, shared command parts, checklists, Forge hooks (`.claude/hooks/forge/`), agent and file templates (`.claude/templates/`), `storage-rules.md`, the update manifest and the checksum file |
| `scripts/` | Forge's check scripts under `scripts/forge/`, plus `scripts/chrome-devtools-mcp.sh` |
| `specs/`, `bugs/` | Empty folders (each holds only a `.gitkeep`) |
| `.gitignore` | Forge's ignore lines (`wip.md`, `session-state.md`, update backups, gate logs, Python caches) are added to the project's `.gitignore`, created if missing; lines already there are not repeated |
| `.mcp.json` | The MCP server list |
| `.claude/template-version` | The installed Forge version, written for later updates |

**What it removes or leaves out:** the Forge repository's own `.claude/settings.local.json`, the maintainer-only `/release` command, the Forge repository's own memory folder (an empty `.claude/memory/` is created instead), and Python cache folders. Nothing project-specific is created yet: no `CLAUDE.md`, no `constitution.md`, no `docs/`, no agents, no `settings.json`, no `project-config.json`. `install.sh` also does not copy Forge's `.gitignore`; that file reaches a project only through `update.sh` (see "Merged files" below).

`install.sh` copies over whatever is there, so it is meant for a project without Forge. To move an installed project to a newer version, use `update.sh`.

In wrapper mode the script also adds the inner folder to the wrapper's `.gitignore` (if it is not listed yet).

**Next step:** open the project in Claude Code and run `/setup-wizard`. The wizard generates `CLAUDE.md`, the agents your stack needs, `.claude/settings.json` (including the Forge hooks), `.claude/memory/MEMORY.md`, a `constitution.md` stub, a `docs/` skeleton, `.claude/project-config.json` and `.claude/quality-profile.json`. It also saves the baselines that `update.sh` later needs for merging. At the end it offers to delete `.claude/templates/`, which is only needed for re-running the wizard. See [setup and configuration](setup-and-configuration.md).

Source: `install.sh`, `.claude/commands/setup-wizard.md` (Step 3)

## Wrapper mode, end to end

Some projects belong to a client whose repository must contain only their code: no `.claude/`, no specs, no AI traces in commits. Wrapper mode handles this with two repositories:

```
my-workspace/            ← the wrapper: your repository, holds all Forge files
  .claude/  specs/  bugs/  docs/  CLAUDE.md  constitution.md
  .gitignore             ← lists client-app/
  client-app/            ← the source root: the client's own repository
    src/ …
```

**Setting it up.** Install with `--wrapper`, or let `/setup-wizard` detect it: at its first step it looks for nested git repositories and asks whether this is a wrapper workspace and which folder holds the source. The answer becomes `SOURCE_ROOT` (`.` for a standalone project, the folder name for a wrapper). All scanning by `/constitute`, `/onboard` and the agents targets the source root, and paths in specs and tasks are written relative to the workspace, for example `client-app/src/components/Button.tsx`. The type-check hook is prefixed with `cd client-app &&`. If the inner project already has its own `.claude/`, the wizard warns that the wrapper's one takes precedence.

**The rules** (written into the generated `CLAUDE.md`): never create Forge files inside the source root; scan the source root for code; commit to both repositories as described below; use workspace-relative paths.

**Who commits where.** Each repository gets its own commits:

| Moment | Wrapper repository | Source repository (client) |
|--------|--------------------|----------------------------|
| `/execute-task` starts a task | `[checkpoint] Pre-task N` (empty) | `[WIP] checkpoint` (empty), after warning you if the source repo already has uncommitted changes |
| The task's checks pass | Task file, review record, docs, as `[WIP]` commits | `[WIP] source changes` with all source edits |
| Across tasks | Accumulate | Accumulate; not squashed per task |
| `/finalize` | Squashed into one `feat(<feature>): …` commit following your commit convention | Squashed into one commit `[PROJ-123] - Description` |
| `/fix` | Its own checkpoint and squash | Its own checkpoint, `[WIP]` commits and squash, with a message proposed from the bug or the change |

For the source squash, `/finalize` takes the ticket key from the source branch name (the first match of letters, a hyphen and digits, such as `PROJ-123`), and the description from the first one or two sentences of the spec overview, with no spec paths or Forge ids, because the client's repository cannot resolve them. It shows you the proposed message to confirm or edit (an autonomous runner uses it as proposed). Source commits never carry a `Co-Authored-By` line, AI traces or conventional-commit prefixes. If the WIP commits were already pushed, the squash is skipped with a warning, because rewriting shared history is not safe.

**How the client repository stays clean:**

- The wrapper's `.gitignore` lists the source folder, so the wrapper never tracks client files, and all Forge files live in the wrapper.
- After each task, `/execute-task` scans the source root for Forge files (`.claude/`, `specs/`, `docs/overview.md`, `docs/architecture.md`, `constitution.md`, `CLAUDE.md`, `bugs/`, `research/`, `.mcp.json`). Any hit fails the task's verification.
- Check logs from `scripts/forge/gate.sh` go to the wrapper's `.claude/.gate-logs/`, never into the source repository, even when a check runs inside it.
- Task review records and their tree hashes are computed against the source checkpoint but stored in the wrapper's `specs/`.
- The client sees one squashed commit per feature or fix, named with the ticket key.
- Recovery after a crash resets both repositories to their checkpoints; the source checkpoint is stored in the crash marker `.claude/wip.md`.
- In autonomous mode, the pre-wave check inspects the source repository's tree as well as the wrapper's.

Forge never pushes the source repository. After `/finalize`, pushing and opening the pull request is yours.

Source: `.claude/commands/setup-wizard.md` (Step 0, "Wrapper Mode", 3.7), `.claude/commands/execute-task.md` ("Source Repo Auto-Commit"), `.claude/commands/finalize.md` ("Source Repo Auto-Commit"), `.claude/commands/fix.md`

## Updating with `update.sh`

```
./update.sh --dry-run /path/to/project    # show what would change, touch nothing
./update.sh /path/to/project              # show the plan, ask, then apply
./update.sh --force /path/to/project      # apply without asking
```

Run it from a clone of the newer Forge version. It needs `jq` and `perl`, and refuses a target that has no `.claude/` folder.

### What it shows before changing anything

1. **Versions.** The Forge version (from the manifest), the project's version (from `.claude/template-version`) and the path. If they are equal, it asks whether to continue anyway.
2. **Changelog.** The `CHANGELOG.md` entries between the project's version and the new one, newest first, so you can read what changes.
3. **Config migrations** (below), if any apply.
4. **The plan**: one line per file with what will happen to it (added, overwritten, overwritten with backup, merged, three-way merged, skipped).

With `--dry-run` it stops here and changes nothing. Otherwise it asks "Apply these changes?" (unless `--force`).

### Config migrations

`update.sh` keeps older `project-config.json` files working. Migrations are prepared on a working copy and written only after you confirm, never on a dry run.

- **No `project-config.json` at all** (very old installs): it extracts the values from `CLAUDE.md` (name, type, framework, commands, structure, agent list, the commit attribution section), the model tiers from the existing agents' frontmatter, and guesses greenfield or existing from the number of source files. Review the values afterwards. Without a `CLAUDE.md` it cannot do this and tells you to re-run `/setup-wizard`; agents and `CLAUDE.md` are then not updated.
- **The old single `AGENT_MODEL` key** becomes the three tier keys `MODEL_THINK` (the old value), `MODEL_DO` and `MODEL_VERIFY` (both `sonnet`).
- **A missing `DEFAULT_BRANCH`** is detected from the remote's default branch, else from local `main`, `master` or `develop`, else set to `main`.
- **Values that still contain `{{PLACEHOLDER}}` text** are reported, because they would not substitute correctly.

Keys added in later versions that have a default (the delivery keys, the pull request keys) need no migration: a missing key means its default.

### What happens to each kind of file

The manifest `.claude/template-manifest.json` sorts every file into a category:

| Category | Examples | What `update.sh` does |
|----------|----------|------------------------|
| **Forge-owned** | Every command in `.claude/commands/`, `.claude/storage-rules.md`, the manifest, the checksum file, everything under `.claude/hooks/forge/` and `scripts/forge/`, `scripts/chrome-devtools-mcp.sh` | Overwritten with the new version (backed up first if you edited it, see below); added if missing |
| **Derived from templates** | The agents in `.claude/agents/`, `CLAUDE.md` | Three-way merged, keeping your additions (see below). Only agents the project already has are updated; new agent templates are not added. To add one, copy `.claude/templates/agents/<name>.template.md` from the Forge clone to `.claude/agents/<name>.md` and fill its placeholders from `.claude/project-config.json` |
| **Forge hooks in settings** | The Forge entries in `.claude/settings.json` | Every hook entry whose command points into `.claude/hooks/forge/` is removed and the current Forge set is added; your own hooks stay untouched. Skipped when `settings.json` does not exist yet (the wizard does the first merge) |
| **Merged files** | `.mcp.json`, `.gitignore` | `.mcp.json`: new MCP servers are added, your existing ones win on any conflict. `.gitignore`: lines missing from yours are appended. If the file does not exist, it is copied |
| **Copied if missing** | `.claude/checklists/*`, `specs/.gitkeep`, `bugs/.gitkeep` | Copied only when absent. Checklists are yours after install: never overwritten, but a deleted one is restored |
| **Project-owned** | `constitution.md`, `project-config.json`, `settings.json`, memory, `specs/`, `bugs/`, `docs/`, baselines, backups, `session-state.md`, `wip.md`, `quality-profile.json`, `delivery-status.md`, `setup-complete`, gate logs, `audits/`, `decompositions/` | Never touched (except the targeted settings and config changes above). The plan only reports how many it skipped |
| **Forge repository only** | `install.sh`, `update.sh`, `/release`, `tests/`, internal audit notes | Never copied to projects |

Because Forge ships its own scripts and hooks only under `scripts/forge/` and `.claude/hooks/forge/`, anything else under `scripts/` and `.claude/hooks/` belongs to your project. Never put your own hooks into `.claude/hooks/forge/`: that folder is replaced on update.

**Duplicate warnings.** If your `settings.json` runs a hook script with the same file name as one Forge now ships, or `scripts/` holds a script with the same name as one in `scripts/forge/` (typically a copy ported by hand before Forge shipped it), `update.sh` warns you. It never removes them.

### Checksums and backups

Overwriting Forge-owned files would silently destroy a local edit. To tell a local edit apart from an older Forge version, every release ships `.claude/template-checksums`: one SHA-256 line per Forge-owned file. The project keeps the copy from the version it was installed or last updated from.

For each Forge-owned file, `update.sh` decides:

- **Missing** in the project: added.
- **Identical** to the new version: left alone.
- **Matches its recorded checksum**: you did not edit it, so it is simply overwritten.
- **Differs from its recorded checksum**: you edited it. It is copied to `.claude/.update-backup/<old>-to-<new>-<timestamp>/` first, then overwritten.
- **No checksum recorded** (installed before 1.29.0) and different: treated like an edit, backed up, then overwritten.

The plan lists how many files will be backed up. Your edits to Forge-owned files do not survive an update; the backup is there so you can re-apply them.

### Three-way merge for agents and `CLAUDE.md`

Agents and `CLAUDE.md` are generated from templates and then extended for your project, so they cannot simply be overwritten. Instead `update.sh` uses a three-way merge with a **baseline**: the template as it was when the file was generated, with your config values filled in but without project additions. Baselines live in `.claude/agents/.baseline/<agent>.md` and `.claude/.baseline/CLAUDE.md`; `/setup-wizard` writes the first ones.

For each derived file:

1. It fills the new template with the values from `project-config.json`. If any `{{PLACEHOLDER}}` remains unfilled, the file is skipped with a warning.
2. **With a baseline:** it applies the difference between the old baseline and the new template to your current file (`git merge-file`), so the template changes arrive and your additions stay. On success the baseline becomes the new template. On a conflict, both your file and the baseline stay unchanged, and you are told to review the template changes by hand; the next update tries again.
3. **Without a baseline:** it saves the new template as the baseline and leaves your file unchanged. From the next update on, merges work.

### Attribution setting

If your `CLAUDE.md` says commits must carry no AI attribution, `settings.json` also needs Claude Code's own `attribution` key switched off, or Claude Code keeps adding its trailers. The wizard writes this key on a "No" answer; older installs lack it. `update.sh` adds `"attribution": {"commit": "", "pr": "", "sessionUrl": false}` when the `CLAUDE.md` attribution section forbids attribution and `settings.json` has no `attribution` key. An existing key is never changed.

### Finishing

Last, `update.sh` writes the new version into `.claude/template-version`, reports the version change, and tells you to review everything with `git diff`. On a major version jump it reminds you to check `CHANGELOG.md` for breaking changes.

Source: `update.sh`, `.claude/template-manifest.json`, `.claude/template-checksums`

## Where everything lives

All paths are relative to the project root (the wrapper root in wrapper mode). The source code itself is the only thing that lives in the source root.

### Project files at the root

| Path | Written by | Committed |
|------|------------|-----------|
| `CLAUDE.md` | `/setup-wizard`; merged by `update.sh` | Yes |
| `constitution.md` | Stub from `/setup-wizard`, filled by `/constitute` | Yes |
| `.mcp.json` | `install.sh`; merged by `update.sh` | Yes |
| `docs/overview.md`, `docs/architecture.md`, `docs/features/`, `docs/api/`, `docs/guides/` | Skeleton from `/setup-wizard`; kept current by the tech-writer during `/finalize`, `/fix`, `/onboard` and `/refresh-docs` | Yes |

### One folder per feature: `specs/<KEY|NNN>-feature-name/`

| File or folder | Written by | What it is |
|----------------|------------|------------|
| `research-report.md` | `/research` when you save it | What exists in the code for the request; creating this also creates the folder and its spec branch |
| `spec.md` | `/specify` | The specification and its status |
| `history.md` | `/specify`, `/verify` | Your request and your answers, word for word; append-only |
| `plan.md` | `/plan` | The technical plan |
| `research.md`, `data-model.md`, `contracts.md` | `/plan`, when needed | Plan supplements |
| `tasks/README.md`, `tasks/NNN-title.md` | `/breakdown`; updated by `/execute-task` | The task index (status, dependencies, waves) and one file per task |
| `reviews/task-NNN.md` | The code reviewer through `scripts/forge/task-review.py` | Proof that the reviewer saw the task's final code |
| `gates/` | The independent gates and the approval step | `spec-gate.md`, `plan-gate-<lens>.md`, `breakdown-gate.md`; for approval, `spec-reader.md` / `plan-reader.md` (the reader's version) and `spec-items.md` / `plan-items.md` (the questions you answer); some check scripts write here too |
| `review.md` | `/review` | The review report; a rerun overwrites it |
| `verification.md` | `/verify` | The verification report; a rerun overwrites it |
| `summary.md` | `/finalize` | The pull-request-ready summary; the audit gate counts finished features by this file |
| `escapes.md` | `/finalize` | Every defect found late and the gate that should have caught it |
| `runs/<phase>.md` | Autonomous runners only | One run report per phase, with `-task-NNN` or `-W<n>` for task and wave runners |

Feature folders are kept after completion as documentation, and completed specs are not edited unless you ask.

### Other folders

| Path | Written by | Notes |
|------|------------|-------|
| `bugs/NNN-short-description.md` | `/report-bug`, or `/verify` when you file its findings | Status goes Open, In Progress, Fixed; `/fix` updates it |
| `audits/YYYY-MM-DD-audit.md` | `/audit` | Dated, never overwritten, not committed automatically. `/audit` creates `audits/.gitignore` on its first run |
| `decompositions/YYYY-MM-DD-<slug>.md` | `/decompose` | A large request as a tree of tickets; not committed automatically |
| `research/YYYY-MM-DD-<topic>.md` | Nothing any more | Research reports saved before Forge 1.39.0; `/specify` still accepts them. New research goes into the feature folder |

### Inside `.claude/`

| Path | What it is | Committed |
|------|------------|-----------|
| `project-config.json` | All setup answers and settings | Yes |
| `quality-profile.json` | The project's settings for the quality mechanisms (audit gate, ratchets, decision records, …) | Yes |
| `settings.json` | Claude Code settings, including the Forge hooks | Yes |
| `agents/`, `agents/.baseline/`, `.baseline/CLAUDE.md` | Generated agents and the merge baselines | Yes |
| `checklists/` | The gate and review checklists; `/finalize` and `/audit` add learned items | Yes |
| `memory/MEMORY.md` | Lessons and pitfalls appended by commands (budget 25 KB) | Yes |
| `template-version`, `template-checksums`, `template-manifest.json` | Update bookkeeping | Yes |
| `session-state.md` | A small, always-overwritten snapshot of the current feature and task, used to resume after a break or compaction; reset by `/finalize` | No (ignored) |
| `wip.md` | The crash marker: written before a task or fix changes code, holding the rollback commits; deleted when the work completes. If present at the next start, the command offers to resume or roll back | No (ignored) |
| `delivery-status.md` | The autonomous conductor's ledger | No (local ignore list) |
| `.gate-logs/<name>.log`, `.gate-logs/gate-timing.tsv` | Full output of every check run through `gate.sh`, and one timing line per check | No (ignored) |
| `.update-backup/<old>-to-<new>-<time>/` | Your edited Forge files, saved by `update.sh` before overwriting | No (ignored) |

Projects that set `decisionRecords` in `quality-profile.json` also keep one decision file per unit of work, in the folder that setting names.

A note on ignoring: the "ignored" entries above come from Forge's `.gitignore`, which `install.sh` adds to the project's `.gitignore` and `update.sh` merges again on every update.

### Outside the working tree

A few files live in the repository's shared git folder (`git rev-parse --git-common-dir`), so every worktree of the repository sees them and they never show up as changes:

- `forge/nested-wait-guard.log`: the hand-back guard's log in autonomous mode.
- `forge-gate-slots/`: the machine-wide slots that limit how many heavy checks (builds, test runs) run at once.

### Naming rules

- **Feature folders** are `<KEY|NNN>-feature-name`: the ticket key when the request has one (`PROJ-123-user-export`), otherwise the next free three-digit number (`001-user-auth`). The name part is lowercase kebab-case, two to four words. One feature has exactly one ticket; with several keys in a request you are asked which one.
- **GitHub keys** are written `GH-123` in folder and branch names, because `#` starts a comment in a shell. Text keeps `#123`. Folders created before 1.47.0 with `#123-` keep their names.
- **The spec branch** is `spec/<folder name>`.
- **Task files** are `NNN-short-task-title.md`, numbered 001, 002, … within the feature.
- **Bug files** are `NNN-short-description.md`, numbered across the project; the description is two to four kebab-case words. Bug numbers are shared across git worktrees.
- **Documentation files** are lowercase kebab-case, one per topic, never one per task or ticket.
- **Ids inside files**: acceptance criteria `AC-n`, decisions `DEC-n`, questions `Q-n`, risks `RISK-n`, gate findings `CRIT-n`, `WARN-n`, `NOTE-n`. Forge's machine ids (checklist ids, lint codes, STOP numbers) stay in files and are always explained in words when shown to you.

Source: `.claude/storage-rules.md`, `scripts/forge/gate.sh`, `.claude/commands/_recovery.md`, `.claude/commands/conduct.md`
