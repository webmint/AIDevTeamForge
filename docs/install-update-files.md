# Installing, updating, wrapper mode, and where files live

This page covers how Forge gets into a project (`install.sh`), how a project moves to a newer Forge version (`update.sh`), how wrapper mode keeps a client's repository free of Forge files, and where every artifact Forge writes is stored.

## Installing

Forge is installed from a clone of the Forge repository into an existing project folder:

```
./install.sh ~/Projects/my-app                          # standalone project
./install.sh --wrapper ~/Projects/my-workspace client-app   # wrapper workspace around client-app/
```

`install.sh` refuses a project that already has Forge and prints the `update.sh` command to use instead. The target folder must already exist. In wrapper mode the inner folder must exist too; if it has no `.git/`, the script warns and continues.

**What it copies into the target:**

| Copied | Notes |
|--------|-------|
| `.claude/` | Commands, shared command parts, Forge's rules (`.claude/rules/forge.md`), checklists, Forge hooks (`.claude/hooks/forge/`), agent and file templates (`.claude/templates/`), `storage-rules.md`, the update manifest and the checksum file |
| `scripts/` | Forge's check scripts under `scripts/forge/`, plus `scripts/chrome-devtools-mcp.sh` |
| `specs/`, `bugs/` | Empty folders (each holds only a `.gitkeep`) |
| `.gitignore` | Forge's ignore lines (`wip.md`, `session-state.md`, update backups, gate logs, Python caches) are added to the project's `.gitignore`, created if missing; lines already there are not repeated |
| `.mcp.json` | The MCP server list, or its servers added to the project's own list |
| `.claude/template-version` | The installed Forge version, written for later updates |

**What it leaves alone:** it copies only the files Forge ships. A project's own `.claude/settings.json`, `settings.local.json`, `memory/`, commands, hooks and scripts stay as they are, and Forge's MCP servers are added to an existing `.mcp.json` (without `jq`, or when the file is not valid JSON, it is left and named). The maintainer-only `/release` command, the Forge checkout's own memory, worktrees and logs, and Python caches are not copied; an empty `.claude/memory/` is created. Nothing project-specific is created yet: no `CLAUDE.md`, no `constitution.md`, no `docs/`, no agents, no `settings.json`, no `project-config.json`. `install.sh` does not copy Forge's own `.gitignore` as a file: it only adds Forge's ignore lines to the project's one, and `update.sh` merges them again on each update (see "Merged files" below).

To move an installed project to a newer version, use `update.sh`.

In wrapper mode the script also adds the inner folder to the wrapper's `.gitignore` (if it is not listed yet).

**Next step:** open the project in Claude Code and run `/frg:setup-wizard`. The wizard generates `CLAUDE.md`, the agents your stack needs, `.claude/settings.json` (including the Forge hooks), `.claude/memory/MEMORY.md`, a `constitution.md` stub, a `docs/` skeleton, `.claude/project-config.json` and `.claude/quality-profile.json`. It also saves the baselines that `update.sh` later needs for merging. The wizard keeps `.claude/templates/`: `/frg:constitute` reads the constitution template next, and a re-run of the wizard needs the rest. See [setup and configuration](setup-and-configuration.md).

Source: `install.sh`, `.claude/commands/frg/setup-wizard.md` (Step 3)

## Wrapper mode, end to end

Some projects belong to a client whose repository must contain only their code: no `.claude/`, no specs, no AI traces in commits. Wrapper mode handles this with two repositories:

```
my-workspace/            ← the wrapper: your repository, holds all Forge files
  .claude/  specs/  bugs/  docs/  CLAUDE.md  constitution.md
  .gitignore             ← lists client-app/
  client-app/            ← the source root: the client's own repository
    src/ …
```

**Setting it up.** Install with `--wrapper`, or let `/frg:setup-wizard` detect it: at its first step it looks for nested git repositories and asks whether this is a wrapper workspace and which folder holds the source. The answer becomes `SOURCE_ROOT` (`.` for a standalone project, the folder name for a wrapper). All scanning by `/frg:constitute`, `/frg:onboard` and the agents targets the source root, and paths in specs and tasks are written relative to the workspace, for example `client-app/src/components/Button.tsx`. If the inner project already has its own `.claude/`, the wizard warns that the wrapper's one takes precedence.

**The rules** (written into the generated `CLAUDE.md`): never create Forge files inside the source root; scan the source root for code; commit to both repositories as described below; use workspace-relative paths.

**Before a run, check out a feature branch in the source repository.** Forge creates its `spec/` branch only in the wrapper. In the source repository it commits onto whatever branch is checked out, `main` included.

**Who commits where.** Each repository gets its own commits:

| Moment | Wrapper repository | Source repository (client) |
|--------|--------------------|----------------------------|
| `/frg:implement` starts a task | `[checkpoint] Pre-task N` (empty) | No commit: its current commit is recorded as the checkpoint. It must be clean; with uncommitted changes the task stops and asks you to commit or stash them |
| Each step of the task (agent, repairs, completion) | `[WIP]` commits: task file, review record, docs | A `[WIP]` commit with the same message and all source edits, each time the wrapper commits |
| Across tasks | Accumulate | Accumulate; not squashed per task |
| `/frg:finalize` | Squashed into one `feat(<feature>): …` commit following your commit convention | Squashed into one commit `[PROJ-123] - Description`; the key comes from the source branch, else from the feature's folder, else you are asked |
| `/frg:fix` | Its own checkpoint and squash | The same clean start and `[WIP]` commits, then its own squash, with a message proposed from the bug or the change |

For the source squash, `/frg:finalize` takes the ticket key from the source branch name (the first match such as `PROJ-123`), else from the name of the feature's folder, else asks you; without a key the message is the description alone. A GitHub key is written `#123`. The description says what the feature does, from the spec overview, with no spec paths or Forge ids, because the client's repository cannot resolve them. It shows you the proposed message to confirm or edit (an autonomous runner uses it as proposed). Source commits never carry a `Co-Authored-By` line, AI traces or conventional-commit prefixes. If any of the WIP commits were already pushed, the squash is skipped with a warning, because rewriting shared history is not safe. When a git hook of the client's repository refuses the message, the `[WIP]` commits are put back and you are asked for another. When a rollback resets the source repository, its uncommitted changes are first saved in a stash named `forge rollback <date> <checkpoint>`.

**How the client repository stays clean:**

- The wrapper's `.gitignore` lists the source folder, so the wrapper never tracks client files, and all Forge files live in the wrapper.
- After each task, `/frg:implement` scans the source root for Forge files (`.claude/`, `specs/`, `docs/overview.md`, `docs/architecture.md`, `constitution.md`, `CLAUDE.md`, `bugs/`, `research/`, `.mcp.json`). Any hit fails the task's verification, except in a folder of that name the client already had.
- Check logs from `scripts/forge/gate.sh` go to the wrapper's `.claude/.gate-logs/`, never into the source repository, even when a check runs inside it.
- Task review records and their tree hashes are computed against the source checkpoint but stored in the wrapper's `specs/`.
- The client sees one squashed commit per feature or fix, named with the ticket key.
- A rollback after a crash resets both repositories to their checkpoints, or neither: the crash marker `.claude/wip.md` holds each one's checkpoint and branch, and another branch or a commit the run did not make stops it.
- In autonomous mode, the pre-wave check inspects the source repository's tree as well as the wrapper's.

Forge never pushes the source repository. After `/frg:finalize`, pushing and opening the pull request is yours.

Source: `.claude/commands/frg/setup-wizard.md` (Step 0, "Wrapper Mode", 3.7), `.claude/commands/_source-repo.md`, `.claude/commands/frg/implement.md`, `.claude/commands/frg/finalize.md`, `.claude/commands/frg/fix.md`

## Updating with `update.sh`

```
./update.sh --dry-run /path/to/project    # show what would change, touch nothing
./update.sh /path/to/project              # show the plan, ask, then apply
./update.sh --force /path/to/project      # apply without asking
```

Run it from a clone of the newer Forge version. It needs `jq` and `perl`, and refuses a target that has no `.claude/` folder. It also refuses to take a project back to an older Forge checkout than the one it is on, unless you give `--force` (so `--force` both skips the question and allows going back). If the update fails halfway, it prints "The update stopped before it finished" and leaves the project's version marker alone: fix the error and run the same command again, it is safe to repeat.

### What it shows before changing anything

1. **Versions.** The Forge version (from the manifest), the project's version (from `.claude/template-version`) and the path. If they are equal, it asks whether to continue anyway.
2. **Changelog.** The `CHANGELOG.md` entries between the project's version and the new one, newest first, so you can read what changes.
3. **Config migrations** (below), if any apply.
4. **The plan**: one line per file with what will happen to it (added, overwritten, overwritten with backup, removed, removed with backup, merged, three-way merged, skipped).

With `--dry-run` it stops here and changes nothing. Otherwise it asks "Apply these changes?" (unless `--force`).

### Config migrations

`update.sh` keeps older `project-config.json` files working. Migrations are prepared on a working copy and written only after you confirm, never on a dry run.

- **No `project-config.json` at all** (very old installs): it extracts the values from `CLAUDE.md` and the existing agents. Review them afterwards. Without a `CLAUDE.md` it cannot do this and tells you to re-run `/frg:setup-wizard`.
- **The old single `AGENT_MODEL` key** becomes the three tier keys `MODEL_THINK` (the old value), `MODEL_DO` and `MODEL_VERIFY` (both `sonnet`).
- **A missing `DEFAULT_BRANCH`** is detected from the remote's default branch, else from local `main`, `master` or `develop`, else set to `main`.
- **Values that still contain `{{PLACEHOLDER}}` text** are reported, because they would not substitute correctly.
- **Moved commands** (an update from before the commands moved to `.claude/commands/frg/`): a wrapper install's `WRAPPER_MODE_SECTION` gets the new slash names, and in `.claude/quality-profile.json` every `enforcementMap.gateFiles` or `lintConfigs` entry that is exactly an old command path gets its new path. The original goes to the backup folder; no other value in it changes.

Keys added in later versions that have a default (the delivery keys, the pull request keys) need no migration: a missing key means its default.

### What happens to each kind of file

The manifest `.claude/template-manifest.json` sorts every file into a category:

| Category | Examples | What `update.sh` does |
|----------|----------|------------------------|
| **Forge-owned** | Every command in `.claude/commands/frg/` and the shared parts in `.claude/commands/`, `.claude/rules/forge.md`, `.claude/storage-rules.md`, the manifest, the checksum file, everything under `.claude/hooks/forge/`, `.claude/templates/` and `scripts/forge/`, `scripts/chrome-devtools-mcp.sh`, and the agents marked `# Forge-owned` in `.claude/agents/` (not installed when your project has its own agent of that name) | Overwritten with the new version (backed up first if you edited it, see below); added if missing |
| **Derived from templates** | The other agents in `.claude/agents/`, `CLAUDE.md` | Three-way merged, keeping your additions (see below). Only agents the project already has are updated; new agent templates are not added. To add one, copy `.claude/templates/agents/<name>.template.md` to `.claude/agents/<name>.md` and fill its placeholders from `.claude/project-config.json` |
| **Forge hooks in settings** | The Forge entries in `.claude/settings.json` | Every hook entry whose command points into `.claude/hooks/forge/` is removed and the current Forge set is added; your own hooks stay untouched. Skipped when `settings.json` does not exist yet (the wizard does the first merge) |
| **Merged files** | `.mcp.json`, `.gitignore` | `.mcp.json`: new MCP servers are added, your existing ones win on any conflict. `.gitignore`: lines missing from yours are appended. If the file does not exist, it is copied |
| **Copied if missing** | `.claude/checklists/*`, `specs/.gitkeep`, `bugs/.gitkeep` | Copied only when absent; a deleted checklist is restored. Checklists are yours after install: an item or header line whose text is still one the template shipped is updated (or removed when the template removed it), new template items are added (one whose number you gave to an item of your own comes under a number from 900 on, item 31 as 931; yours keeps its number), and an item you wrote, changed or added an origin to stays, named in the report when the template changed it too. The old file is backed up. `.claude/checklists/.delivered` records each item delivered, with its number in your file when that is another one (a second id on its line), so later updates find it and one you delete does not come back; commit it. For an item not recorded yet the update looks at the words: one you already hold, under any number, is recorded and not added; one that only resembles an item of yours is not added: both texts stand in `checklists-to-finish.md` in the backup folder, with instructions, and the report gives the sentence that has Claude follow it. The answer (yours stays, yours is extended, or Forge's is added) is one line in `.delivered`; a pair without an answer is named again by the next update. An item you had deleted before the first record comes back once, and the report names it. This reads the Forge repository's git history, so run `update.sh` from a clone, not from a downloaded archive |
| **Project-owned** | `constitution.md`, `project-config.json`, `settings.json`, memory, `specs/`, `bugs/`, `docs/`, baselines, backups, `session-state.md`, `wip.md`, `quality-profile.json`, `delivery-status.md`, `setup-complete`, gate logs, `audits/`, `decompositions/` | Never touched (except the targeted settings and config changes above). The plan only reports how many it skipped |
| **Removed by Forge** | Files an earlier version installed that Forge no longer ships (the manifest's `removed` list) | Removed once, when the project's version is older than the release that removed them (see below); a file of that name you add later is never removed |
| **Forge repository only** | `install.sh`, `update.sh`, `/release`, `tests/`, internal audit notes | Never copied to projects |

Because Forge ships its own scripts and hooks only under `scripts/forge/` and `.claude/hooks/forge/`, anything else under `scripts/` and `.claude/hooks/`, and every other file in `.claude/rules/`, belongs to your project. Never put your own hooks into `.claude/hooks/forge/`: that folder is replaced on update.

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

**Local edits you want to keep.** Forge overwrites its own files on every update and backs up a file you edited. When an edit is deliberate, list the file in `.claude/forge-local-edits` (one path from the project root per line, `#` starts a comment). The dry run then shows `KEEP`, and the update merges Forge's changes into your file. When both changed the same lines, your file stays as it is, the attempt with both sides marked goes to the backup folder, and the next update offers the missed change again. The text your edit started from is read from the Forge repository's release tags the first time and saved under `.claude/.baseline/` afterwards.

**Files Forge removed.** The manifest's `removed` list names each file an earlier version installed that Forge no longer ships, the release that removed it, and where it moved, if it did. `update.sh` removes only those files, never one just because the new version lacks it, so your own commands in `.claude/commands/` stay. After that release it removes a listed file only when it is exactly one Forge once shipped (a leftover of an update made by hand). Before it, it removes a listed file only when the project's version is older than that release (or unknown), so the list never takes a file you add later under the same name. An unedited file is removed; an edited one, or one with no recorded checksum, is backed up first, and the output says where the command now lives so you can carry the edit over. The new files are copied before the old ones are removed. `install.sh` removes nothing; run `update.sh` on an existing project.

### Three-way merge for agents and `CLAUDE.md`

Agents and `CLAUDE.md` are generated from templates and then extended for your project, so they cannot simply be overwritten. Instead `update.sh` uses a three-way merge with a **baseline**: the template as it was when the file was generated, with your config values filled in but without project additions. Baselines live in `.claude/agents/.baseline/<agent>.md` and `.claude/.baseline/CLAUDE.md`; `/frg:setup-wizard` writes the first ones.

For each derived file:

1. It fills the new template with the values from `project-config.json`. If any `{{PLACEHOLDER}}` remains unfilled, the file is skipped with a warning.
2. **With a baseline:** it applies the difference between the old baseline and the new template to your current file (`git merge-file`), so the template changes arrive and your additions stay. On success the baseline becomes the new template. Notes added after the template's last line never conflict. On a conflict (you and the template changed the same lines), your file and the baseline stay unchanged, the attempt with both sides marked is saved under `.claude/.update-backup/<…>/conflicts/`, and the report ends with the list of these files and a sentence to give Claude to finish them; the next update tries again.
   To avoid conflicts in `CLAUDE.md`, put your own rule on a line of its own below Forge's line, with an empty line between, never inside it: an edit inside a Forge line conflicts whenever Forge changes that line.
3. **Without a baseline:** it saves the new template as the baseline and leaves your file unchanged. From the next update on, merges work.

### Forge's rules move out of `CLAUDE.md`

Until this change `CLAUDE.md` also held Forge's own rules: "Workflow Commands", "Enforced Quality Gates", "Talking to the User", "Prompts for Agents", "Key Rules", "Artifact Storage" and "Session Continuity". They are now in `.claude/rules/forge.md`. The first update moves an existing project over, part by part (a `##` section, or each `###` part of one); the dry run shows the same list:

- **The part is word for word one that Forge once shipped** (in any version): it is taken out of `CLAUDE.md`. Its current text is in `forge.md`.
- **You changed the part, added to it, or gave it another heading**: it stays whole, nothing of yours is lost. Forge's rules in it are now there twice, and the older copy may contradict the new one, so the report names it. Every later update names it again until no rule of Forge is left in it.
- **You had deleted the part**: `forge.md` brings it back, and the report says so once.

What is left for you is written in full (your lines, and the lines of Forge you had changed or deleted) into `claude-md-to-finish.md` in the backup folder, with instructions; the report gives the sentence that has Claude follow it. When an update leaves several things to you, its last lines ask for all of them in one message, in this order: merge conflicts, `CLAUDE.md`, checklists. A section of your own that only shares a name with one of these ("Artifact Storage", say) is left alone and not reported.

`CLAUDE.md` is backed up first, and gets one line that points to `forge.md`. "Known text" is read from the Forge repository's git history, so run `update.sh` from a clone; from an archive or a shallow clone the project's baseline stands in for it. Running the update again changes nothing more.

When git ignores `.claude/rules/forge.md` in your project, `install.sh` and the update that adds the file say so: a teammate's clone and a new worktree would not have the rules.

### Attribution setting

If your `CLAUDE.md` says commits must carry no AI attribution, `settings.json` also needs Claude Code's own `attribution` key switched off, or Claude Code keeps adding its trailers. The wizard writes this key on a "No" answer. `update.sh` adds `"attribution": {"commit": "", "pr": "", "sessionUrl": false}` when the `CLAUDE.md` attribution section forbids attribution and `settings.json` has no `attribution` key. An existing key is never changed.

### Finishing

Last, `update.sh` writes the new version into `.claude/template-version`, reports the version change, and tells you to review everything with `git diff`. When commands were renamed, it lists the old and new names and what it could not rename for you: checklists copied earlier, a `CLAUDE.md` whose merge stopped on a conflict, your own notes. On a major version jump it reminds you to check `CHANGELOG.md` for breaking changes.

Source: `update.sh`, `tools/move_forge_rules.py`, `.claude/template-manifest.json`, `.claude/template-checksums`

## Where everything lives

All paths are relative to the project root (the wrapper root in wrapper mode). The source code itself is the only thing that lives in the source root.

### Project files at the root

| Path | Written by | Committed |
|------|------------|-----------|
| `CLAUDE.md` | `/frg:setup-wizard`; merged by `update.sh` | Yes |
| `constitution.md` | Stub from `/frg:setup-wizard`, filled by `/frg:constitute` | Yes |
| `.mcp.json` | `install.sh`; merged by `update.sh` | Yes |
| `docs/overview.md`, `docs/architecture.md`, `docs/api/`, `docs/guides/`, and one document per area where its code is in the source tree (or in `docs/features/`) | Skeleton from `/frg:setup-wizard`; kept current by the tech-writer during `/frg:finalize`, `/frg:fix`, `/frg:onboard` and `/frg:refresh-docs` | Yes |
| `.docs-run/` | `/frg:onboard` from 50 source files on, and `/frg:refresh-docs` in a batched run: the plan and the agents' reports, deleted at the end. Still there: the run was not finished, and the next one asks whether to continue it | No (ignores itself) |

### One folder per feature: `specs/<KEY|NNN>-feature-name/`

| File or folder | Written by | What it is |
|----------------|------------|------------|
| `light-plan.md` | `/frg:light` | The light path: the request, facts, your answers, the plan, how far the work is and what became of each finding. With it stand only `scout.md`, `review.md`, `reviews/accepted.md` and `summary.md` |
| `scout.md` | the agent `scout`, for `/frg:light` | What the code says about the request: what exists, what is missing, what must change, what the request leaves open |
| `research-report.md` | `/frg:research` when you save it; `/frg:specify` needs it | What exists in the code for the request, and the points it leaves open; creating this also creates the folder and its spec branch |
| `spec.md` | `/frg:specify` | The specification and its status |
| `history.md` | `/frg:specify`, `/frg:plan`, `/frg:verify` | Your request and your answers, word for word; append-only |
| `plan.md` | `/frg:plan` | The technical plan |
| `research.md`, `data-model.md`, `contracts.md` | `/frg:plan`, when needed | Plan supplements |
| `tasks/README.md`, `tasks/NNN-title.md` | `/frg:breakdown`; updated by `/frg:implement` | The task index (status, dependencies, waves) and one file per task |
| `reviews/task-NNN.md` | The code reviewer through `scripts/forge/task-review.py` | Proof that the reviewer saw the task's final code |
| `gates/` | The independent gates and the approval step | `spec-gate.md`, `plan-gate-<lens>.md`, `breakdown-gate.md`, `breakdown-check.txt` (what the script found); for approval, `spec-reader.md` / `plan-reader.md` (the reader's version) and `spec-items.md` / `plan-items.md` (the questions you answer) and `.asked.md` (the version you were last asked about); some check scripts write here too |
| `review.md` | `/frg:review` | The review report with the reviewed commit, the findings to fix now and an id for each; a rerun looks at the fixes, keeps the rest and lists what was fixed since |
| `reviews/accepted.md` | `/frg:fix`, `/frg:conduct` | What a fix's review accepted (false positives of the comment check, copies and suppressions you keep), so `/frg:review` does not report it again; which findings a fix found not true, for the next review to check; and the findings of the independent review that were not fixed, with who left them and why |
| `verification.md` | `/frg:verify` | The verification report with the verified commit; a rerun checks what failed and what the fixes touched, and carries the rest over |
| `summary.md` | `/frg:finalize` | The pull-request-ready summary; the audit gate counts finished features by this file |
| `escapes.md` | `/frg:finalize` | Every defect found late and the gate that should have caught it |
| `runs/<phase>.md` | Autonomous runners only | One run report per phase, with `-task-NNN` or `-W<n>` for task and wave runners and `-<n>` for each fix |

Feature folders are kept after completion as documentation, and completed specs are not edited unless you ask.

### Other folders

| Path | Written by | Notes |
|------|------------|-------|
| `bugs/NNN-short-description.md` | `/frg:report-bug`, or `/frg:verify` when you file its findings | Status goes Open, In Progress, Fixed; `/frg:fix` updates it |
| `audits/YYYY-MM-DD-audit.md` | `/frg:audit` | Dated, never overwritten, not committed automatically. `/frg:audit` creates `audits/.gitignore` on its first run |
| `audits/register/<id>.md`, `audits/register/debt-<hash>.md`, `audits/.gitattributes` | `/frg:audit` (broad mode, through `audit-register.py`) | One file per new-code finding, one debt file per source file with old-code findings; append-only logs and union merge, so several developers can push them. Committed with the report |
| `decompositions/YYYY-MM-DD-<slug>.md` | `/frg:decompose` | A large request as a tree of tickets; not committed automatically |
| `decompositions/YYYY-MM-DD-evaluation.md` | `/frg:evaluate` | Sizes, likely paths and questions of a backlog; not committed automatically. Commit it to compare the sizes later with what was delivered |

### Inside `.claude/`

| Path | What it is | Committed |
|------|------------|-----------|
| `project-config.json` | All setup answers and settings | Yes |
| `quality-profile.json` | The project's settings for the quality mechanisms (audit gate, ratchets, decision records, …) | Yes |
| `settings.json` | Claude Code settings, including the Forge hooks | Yes |
| `forge-local-edits` | Optional. The Forge-owned files you edit on purpose, one path per line; `update.sh` merges them instead of overwriting | Yes |
| `model-prices.json` | Optional. Your own model prices for `spec-cost.py` (see [machine checks](machine-checks.md#cost-and-telemetry)) | Yes |
| `setup-complete` | Written when `/frg:setup-wizard` finishes; its absence means the wizard was interrupted | Yes |
| `agents/`, `agents/.baseline/`, `.baseline/CLAUDE.md` | Generated agents and the merge baselines | Yes |
| `rules/forge.md` | Forge's rules, the same in every project; replaced by `update.sh`. Other files in `rules/` are your own process rules | Yes |
| `checklists/` | The gate and review checklists; `/frg:finalize` and `/frg:audit` add learned items | Yes |
| `checklists/.delivered` | Which template items were delivered and under which number, so updates find them and an item you deleted does not come back | Yes |
| `memory/MEMORY.md` | Lessons and pitfalls appended by commands (budget 25 KB) | Yes |
| `template-version`, `template-checksums`, `template-manifest.json` | Update bookkeeping | Yes |
| `session-state.md` | A small, always-overwritten snapshot of the current feature and task, used to resume after a break or compaction; reset by `/frg:finalize` | No (ignored) |
| `wip.md` | The crash marker: written before a task or fix changes code, holding the rollback commits; deleted when the work completes. If present at the next start, the command offers to resume or roll back | No (ignored) |
| `delivery-status.md` | The autonomous conductor's ledger | No (local ignore list) |
| `.gate-logs/<name>.log`, `.gate-logs/gate-timing.tsv` | Full output of every check run through `gate.sh`, and one timing line per check | No (ignored) |
| `.update-backup/<old>-to-<new>-<time>/` | Your edited Forge files, saved by `update.sh` before overwriting | No (ignored) |

Projects that set `decisionRecords` in `quality-profile.json` also keep one decision file per unit of work, in the folder that setting names.

A note on ignoring: the "ignored" entries above come from Forge's `.gitignore`, which `install.sh` adds to the project's `.gitignore` and `update.sh` merges again on every update.

### Outside the working tree

A few files live in the repository's shared git folder (`git rev-parse --git-common-dir`), so every worktree of the repository sees them and they never show up as changes:

- `forge/nested-wait-guard.log`: the hand-back guard's log in autonomous mode.
- `forge/review-pr/<feature>.md`: the report of the [independent review](autonomous-mode.md#the-independent-review) of a finished feature; `<feature>-request.md` beside it is your request, handed to that review.
- `forge/squashed`: one line for each squash commit Forge made (the feature, the time, the subject), so that a later squash tells its commits from yours. In wrapper mode the source repository has one too.
- `forge-gate-slots/`: the machine-wide slots that limit how many heavy checks (builds, test runs) run at once.

### Naming rules

- **Feature folders** are `<KEY|NNN>-feature-name`: the ticket key when the request has one (`PROJ-123-user-export`), otherwise the next free three-digit number (`001-user-auth`). The name part is lowercase kebab-case, two to four words. One feature has exactly one ticket; with several keys in a request you are asked which one.
- **GitHub keys** are written `GH-123` in folder and branch names, because `#` starts a comment in a shell. Text keeps `#123`. Folders created before 1.47.0 with `#123-` keep their names.
- **The spec branch** is `spec/<folder name>`.
- **Task files** are `NNN-short-task-title.md`, numbered 001, 002, … within the feature.
- **Bug files** are `NNN-short-description.md`, numbered across the project; the description is two to four kebab-case words. Bug numbers are shared across git worktrees.
- **Documentation files** are lowercase kebab-case, one per topic, never one per task or ticket.
- **Ids inside files**: acceptance criteria `AC-n`, decisions `DEC-n`, questions `Q-n`, risks `RISK-n`, gate findings `CRIT-n`, `WARN-n`, `NOTE-n`. Forge's machine ids (checklist ids, lint codes, STOP numbers) stay in files and are always explained in words when shown to you.

Source: `.claude/storage-rules.md`, `scripts/forge/gate.sh`, `.claude/commands/_recovery.md`, `.claude/commands/frg/conduct.md`
