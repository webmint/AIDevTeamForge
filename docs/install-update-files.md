# Installing, updating, wrapper mode, and where files live

This page covers how Forge gets into a project (`install.sh`), how a project moves to a newer Forge version (`update.sh`), how wrapper mode keeps a client's repository free of Forge files, and where every artifact Forge writes is stored.

## Installing

Forge is installed from a clone of the Forge repository into an existing project folder:

```
./install.sh ~/Projects/my-app                          # standalone project
./install.sh --wrapper ~/Projects/my-workspace client-app   # wrapper workspace around client-app/
```

`install.sh` refuses a project that already has Forge and prints the `update.sh` command to use instead. It also stops before the first copy when `python3` does not run, or when the project has a `.claude/rules/forge.md` of its own. The target folder must already exist. In wrapper mode the inner folder must exist too; if it has no `.git/`, the script warns and continues.

**Claude Code version.** Forge supports Claude Code 2.1.352 or newer. `install.sh` and `update.sh` name an older one and go on. They ask the `claude` command of your terminal; the desktop app and the VS Code extension have their own version, which they do not see. With an older one, a runner in autonomous mode may hand back while an agent it started still works; Forge's hand-back guard catches most of these, not all.

**What it copies into the target:**

| Copied | Notes |
|--------|-------|
| `.claude/` | Commands, shared command parts, Forge's rules (`.claude/rules/forge.md`), Forge's own agents (`runner`, `scout`, `spec-reviewer`; not one whose name your project already uses), checklists, Forge hooks (`.claude/hooks/forge/`), agent and file templates (`.claude/templates/`), `storage-rules.md`, the update manifest and the checksum file |
| `scripts/` | Forge's check scripts under `scripts/forge/`, plus `scripts/chrome-devtools-mcp.sh` |
| `specs/`, `bugs/` | Empty folders (each holds only a `.gitkeep`) |
| `.gitignore` | Forge's ignore lines (`wip.md`, `session-state.md`, update backups, gate logs, Python caches) are added to the project's `.gitignore`, created if missing; lines already there are not repeated |
| `.mcp.json` | The MCP server list, or its servers added to the project's own list |
| `.claude/template-version` | The installed Forge version, written for later updates |

**What it leaves alone:** it copies only the files Forge ships. A project's own `.claude/settings.json`, `settings.local.json`, `memory/`, commands, hooks and scripts stay as they are, and Forge's MCP servers are added to an existing `.mcp.json` (without `jq`, or when the file is not valid JSON, it is left and named). The maintainer-only `/release` command, the Forge checkout's own memory, worktrees and logs, and Python caches are not copied; an empty `.claude/memory/` is created. Nothing project-specific is created yet: no `CLAUDE.md`, no `constitution.md`, no `docs/`, no agents made for your stack, no `settings.json`, no `project-config.json`. `install.sh` does not copy Forge's own `.gitignore` as a file: it only adds Forge's ignore lines to the project's one, and `update.sh` merges them again on each update (see "Merged files" below).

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

**The branch in the source repository.** Forge creates its `spec/` branch only in the wrapper. In the source repository the code goes to the branch you have checked out, with one exception: on the base branch (`sourceIntegrationRef`, else the default branch of the source), or on no branch, the work gets a branch of its own, named as your other branches are, else `<KEY>-<slug>`. Commits of this work that are on the base branch already and on no remote keep it there, because a new branch would leave them out of the squash; so does a base branch that cannot be determined.

You are always told in one line which branch the code goes to and what is on it beyond the base branch. Whose commits those are, Forge does not judge: a branch that is merged already, or that belongs to another task, you recognise by that line. `/frg:light` and `/frg:fix` have it in the message that asks for your approval anyway, and you can name another branch there. `/frg:implement` and an autonomous run have it in the report.

**Who commits where.** Each repository gets its own commits:

| Moment | Wrapper repository | Source repository (client) |
|--------|--------------------|----------------------------|
| `/frg:implement` starts a task | `[checkpoint] Pre-task N` (empty) | No commit: its current commit is recorded as the checkpoint. It must be clean; with uncommitted changes the task stops and asks you to commit or stash them |
| Each step of the task (agent, repairs, completion) | `[WIP]` commits: task file, review record, docs | A `[WIP]` commit with the same message and all source edits, each time the wrapper commits |
| Across tasks | Accumulate | Accumulate; not squashed per task |
| `/frg:finalize` | Squashed into one `feat(<feature>): …` commit following your commit convention | Squashed into one commit `[PROJ-123] - Description`; the key comes from the feature's folder, else from the source branch, else you are asked |
| `/frg:fix` | Its own checkpoint and squash | The same clean start and `[WIP]` commits, then its own squash, with a message proposed from the bug or the change |

For the source squash, `/frg:finalize` takes the ticket key from the name of the feature's folder (the first match such as `PROJ-123`), else from the source branch name, else asks you; without a key the message is the description alone. A GitHub key is written `#123`. The description says what the feature does, from the spec overview, with no spec paths or Forge ids, because the client's repository cannot resolve them. It shows you the proposed message to confirm or edit (an autonomous runner uses it as proposed). Source commits never carry a `Co-Authored-By` line, AI traces or conventional-commit prefixes. If any of the WIP commits were already pushed, the squash is skipped with a warning, because rewriting shared history is not safe. When a git hook of the client's repository refuses the message, the `[WIP]` commits are put back and you are asked for another. When a rollback resets the source repository, its uncommitted changes are first saved in a stash named `forge rollback <date> <checkpoint>`.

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

Run it from a clone of the newer Forge version. It needs `jq`, `perl` and `python3`, and refuses a target that has no `.claude/` folder. It also refuses to take a project back to an older Forge checkout than the one it is on, unless you give `--force` (so `--force` both skips the question and allows going back). If the update fails halfway, it prints "The update stopped before it finished" and leaves the project's version marker alone: fix the error and run the same command again, it is safe to repeat. What the first run had found for you is kept in `.claude/.update-backup/open.jsonl` until a run finishes, so no question is lost. A part of it that cannot be read is set aside as `open-damaged.jsonl` and named.

### What it shows before changing anything

1. **Versions.** The Forge version (from the manifest), the project's version (from `.claude/template-version`) and the path. If they are equal, it asks whether to continue anyway.
2. **Changelog.** Where to read what changed since the project's version.
3. **Config migrations** (below), if any apply.
4. **The plan**: how many files are added, replaced and removed. With `--dry-run` it is one line per file with what will happen to it, and the same merge runs on a copy, so you also see what would be refused and in which files you would be asked.

With `--dry-run` it stops here and changes nothing. Otherwise it asks "Apply these changes?" (unless `--force`).

### Config migrations

`update.sh` keeps older `project-config.json` files working. Migrations are prepared on a working copy and written only after you confirm, never on a dry run.

- **No `project-config.json` at all** (very old installs): it extracts the values from `CLAUDE.md` and the existing agents. Review them afterwards. Without a `CLAUDE.md` it cannot do this and tells you to re-run `/frg:setup-wizard`.
- **The old single `AGENT_MODEL` key** becomes the three tier keys `MODEL_THINK` (the old value), `MODEL_DO` and `MODEL_VERIFY` (both `sonnet`).
- **A missing `DEFAULT_BRANCH`** is detected from the remote's default branch, else from local `main`, `master` or `develop`, else set to `main`.
- **Values that still contain `{{PLACEHOLDER}}` text** are reported, because they would not substitute correctly.
- **Moved commands** (an update from before the commands moved to `.claude/commands/frg/`): a wrapper install's `WRAPPER_MODE_SECTION` gets the new slash names, and in `.claude/quality-profile.json` every `enforcementMap.gateFiles` or `lintConfigs` entry that is exactly an old command path gets its new path. No other value in it changes.

Keys added in later versions that have a default (the delivery keys, the pull request keys) need no migration: a missing key means its default.

### What happens to each kind of file

The manifest `.claude/template-manifest.json` sorts every file into a category:

| Category | Examples | What `update.sh` does |
|----------|----------|------------------------|
| **Forge-owned** | Every command in `.claude/commands/frg/` and the shared parts in `.claude/commands/`, `.claude/rules/forge.md`, `.claude/storage-rules.md`, the manifest, the checksum file, everything under `.claude/hooks/forge/`, `.claude/templates/` and `scripts/forge/`, `scripts/chrome-devtools-mcp.sh`, and the agents marked `# Forge-owned` in `.claude/agents/` (not installed when your project has its own agent of that name) | Overwritten with the new version (see below); added if missing |
| **Derived from templates** | The other agents in `.claude/agents/`, `CLAUDE.md` | Merged, keeping your text (see below). Only agents the project already has are updated; new agent templates are not added. To add one, copy `.claude/templates/agents/<name>.template.md` to `.claude/agents/<name>.md` and fill its placeholders from `.claude/project-config.json` |
| **Forge hooks in settings** | The Forge entries in `.claude/settings.json` | Every hook entry whose command points into `.claude/hooks/forge/` is removed and the current Forge set is added; your own hooks stay untouched. An entry of Forge's that you had changed is named at the end. Skipped when `settings.json` does not exist yet (the wizard does the first merge) |
| **Merged files** | `.mcp.json`, `.gitignore` | `.mcp.json`: new MCP servers are added, and an entry that Forge wrote earlier and you did not change gets the present version. An entry you changed stays as it is and is named with what Forge starts now. `.gitignore`: lines missing from yours are appended. If the file does not exist, it is copied |
| **Copied if missing** | `.claude/checklists/*`, `specs/.gitkeep`, `bugs/.gitkeep` | Copied only when absent; a deleted checklist is restored. Checklists are yours after install: an item or header line whose text is still one the template shipped is updated (or removed when the template removed it), new template items are added (one whose number you gave to an item of your own comes under a number from 900 on, item 31 as 931; yours keeps its number), and an item you wrote, changed or added an origin to stays, named in the dry run when the template changed it too. The old file is backed up. `.claude/checklists/.delivered` records each item delivered, with its number in your file when that is another one (a second id on its line), so later updates find it and one you delete does not come back; commit it. For an item not recorded yet the update looks at the words: one you already hold, under any number, is recorded and not added; one that only resembles an item of yours is not added: yours stays, and both texts go into [the one file for what is left](#finishing). The answer (yours stays, yours is extended, or Forge's is added) is one line in `.delivered`; a pair without an answer is named again by the next update. An item you had deleted before the first record comes back once. This reads the Forge repository's git history, so run `update.sh` from a clone, not from a downloaded archive |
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
- **Matches its recorded checksum**: you did not edit it. It is overwritten.
- **Differs from its recorded checksum**: you edited it. It is overwritten, and named in [the file for what is left](#finishing).
- **No checksum recorded** (installed before 1.29.0) and different: treated like an edit.

**Every file the update changes or removes**, agents, `CLAUDE.md` and settings included, is first copied to `.claude/.update-backup/<old>-to-<new>-<timestamp>/`. Your edits to Forge-owned files do not survive an update; the copy is there so you can re-apply them.

**Local edits you want to keep.** Forge overwrites its own files on every update. When an edit is deliberate, list the file in `.claude/forge-local-edits` (one path from the project root per line, `#` starts a comment). The dry run then shows `KEEP`, and the update merges Forge's changes into your file. When both changed the same lines, your file stays as it is, the attempt with both sides marked goes to the backup folder, and the next update offers the missed change again. The text your edit started from is read from the Forge repository's release tags the first time and saved under `.claude/.baseline/` afterwards; when that copy was changed later, the shipped text nearest to it is used.

**Files Forge removed.** The manifest's `removed` list names each file an earlier version installed that Forge no longer ships, the release that removed it, and where it moved, if it did. `update.sh` removes only those files, never one just because the new version lacks it, so your own commands in `.claude/commands/` stay. After that release it removes a listed file only when it is exactly one Forge once shipped (a leftover of an update made by hand). Before it, it removes a listed file only when the project's version is older than that release (or unknown), so the list never takes a file you add later under the same name. For an edited file, or one with no recorded checksum, the file for what is left says where the command now lives so you can carry the edit over. The new files are copied before the old ones are removed. `install.sh` removes nothing; run `update.sh` on an existing project.

### Three-way merge for agents and `CLAUDE.md`

Agents and `CLAUDE.md` are generated from templates and then extended for your project, so they cannot simply be overwritten. `update.sh` compares three texts: your file, the template text it started from, and the new template filled with the values from `project-config.json`. If a `{{PLACEHOLDER}}` remains unfilled, the file is skipped with a warning.

**What it started from** is a text Forge really shipped, read from the Forge repository's git history. The saved **baseline** (`.claude/agents/.baseline/<agent>.md`, `.claude/.baseline/CLAUDE.md`; `/frg:setup-wizard` writes the first ones) says which version that is and which values the placeholders had. Its text is not used itself: a rename in the whole repository changes baselines too, and a line of yours in it would pass for Forge's. Where a baseline is no text Forge shipped, the places it differs in go into the question at the end. A file without a baseline starts from the shipped text nearest to it, and Forge lines it lacks are asked about; one that is like none of them (your own agent of that name) stays and is named.

**What happens to each place:**

- **The template did not change:** the file stays byte for byte.
- **Only you changed it:** it stays as you have it, also when you deleted, moved or repeated a line of Forge's.
- **Only Forge changed it:** Forge's change arrives.
- **Both changed it:** your text stays whole, and the pair is put to you in the one question at the end. The same when Forge's change would leave a line of yours under another heading or list item, for example when Forge drops a section you added a line to.
- **A value** changed only in `project-config.json` arrives, and the report shows the lines it replaced; one you changed in the file stays.

No line is ever put together from both sides, and no conflict mark is written. Only texts at the same place are compared: that a line you keep contradicts a new Forge rule elsewhere in the file, a script cannot see, so Claude is told to read for it.

**The frontmatter** of an agent is compared key by key, and each key stands once. Where your value and Forge's change differ, yours stays and the difference goes into the question; for `tools:` with what Forge's list has more or dropped, and whether Forge's text of the agent works with the missing tool.

**A file older than its baseline.** An earlier updater could save a new baseline and leave the file. When the file is most like an older text of Forge than the baseline says, the merge starts from that one, what the file missed arrives, and the list at the end names the file and its copy from before. When only one place is older, you may have put it back on purpose: it stays and is asked about.

**The last check.** Before it writes, the merge compares every line of yours with the result: how often it is there, its order, the heading, list item and code block it stands in, braces, fences and blank lines included. If one is missing or moved, nothing is written and the file is named in the list at the end.

**From an archive or a shallow clone** of Forge there is no history to compare with: agents, `CLAUDE.md` and checklists keep the text of before and are named at the end. Forge's commands and `forge.md` are the new ones by then, so the old rules in `CLAUDE.md` stand beside them. Run the update again from a full clone.

### Forge's rules move out of `CLAUDE.md`

`CLAUDE.md` used to hold Forge's own rules too: "Workflow Commands", "Enforced Quality Gates", "Talking to the User", "Prompts for Agents", "Key Rules", "Artifact Storage" and "Session Continuity". They are now in `.claude/rules/forge.md`. The first update moves an existing project over, part by part (a `##` section, or each `###` part of one); the dry run shows the same list:

- **Forge's lines leave**, in whatever version they were shipped, also under another heading. Their current text is in `forge.md`.
- **Your own lines stay** where they are, under their heading. When `forge.md` has a rule on the same thing, both texts are put to you side by side in the one question at the end: Claude would read both, and they may contradict each other. This is asked once.
- **You had deleted a rule** that `forge.md` still has: it is named once in the same place.

A section of your own that only shares a name with one of these ("Artifact Storage", say) is left alone. `CLAUDE.md` is backed up first, and gets one line that points to `forge.md`. "Shipped" is read from the Forge repository's git history, so run `update.sh` from a clone; from an archive or a shallow clone nothing moves. The rules leave in the same step in which the file is merged: a `CLAUDE.md` that cannot be merged keeps them. Running the update again changes nothing more.

When git ignores `.claude/rules/forge.md` in your project, `install.sh` and the update that adds the file say so: a teammate's clone and a new worktree would not have the rules.

### Attribution setting

If your `CLAUDE.md` says commits must carry no AI attribution, `settings.json` also needs Claude Code's own `attribution` key switched off, or Claude Code keeps adding its trailers. The wizard writes this key on a "No" answer. `update.sh` adds `"attribution": {"commit": "", "pr": "", "sessionUrl": false}` when the `CLAUDE.md` attribution section forbids attribution and `settings.json` has no `attribution` key. An existing key is never changed.

### AGENTS.md

When the project has an `AGENTS.md` that no session reads because of its `CLAUDE.md`, the update names the file and the line to add ([which one](setup-and-configuration.md#your-teams-agentsmd)), also in the list for Claude at the end. It never writes the line itself, and says it again at the next update as long as the file is not loaded.

### Finishing

The last thing you see is one numbered list with what is left for you: the files that were not updated, each with the reason; close open sessions when agents changed; trust the folder, when `~/.claude.json` says you have not (Claude Code ignores a project's permission rules until then); one sentence to give Claude; look at `git diff` and commit.

That sentence points to `to-finish.md` in the backup folder, written only when something is left. It has at most three parts:

1. **Repairs, without a question.** The places in your own files that still use a command, a path or a heading that Forge renamed or removed, by file and line, and rows of your enforcement map whose text is gone from Forge's files. The update lists them and does not change them, because the text is yours. Finished work (specs, bugs, audits, decisions, change logs) and `.claude/memory/` are not searched; a file that cannot be read is named.
2. **Files of `.claude/forge-local-edits` that did not merge**, with what to do.
3. **One question** over everything where your text and Forge's are about the same thing: rules, lines of agents, checklist items, edits of yours in Forge's own files, settings that no longer fit and, once for a project from before 1.85.0, the permission rules that new projects get: `.env` files not read, a force push asked about, the MCP servers of your `.mcp.json` named in place of `enableAllProjectMcpServers`. Yours stays everywhere. Claude reads the pairs, drops those that need no decision and asks about the rest in one message; without an answer nothing changes. Only checklist pairs without an answer are asked again by the next update. When all is done Claude deletes the file; the next update names one that is still there.

Source: `update.sh`, `tools/merge_derived.py`, `tools/move_forge_rules.py`, `tools/merge_checklists.py`, `tools/finish_update.py`, `.claude/template-manifest.json`, `.claude/template-checksums`

## Where everything lives

All paths are relative to the project root (the wrapper root in wrapper mode). The source code itself is the only thing that lives in the source root.

### Project files at the root

| Path | Written by | Committed |
|------|------------|-----------|
| `CLAUDE.md` | `/frg:setup-wizard`; merged by `update.sh` | Yes |
| `constitution.md` | Stub from `/frg:setup-wizard`, filled by `/frg:constitute` | Yes |
| `.mcp.json` | `install.sh`; merged by `update.sh` | Yes |
| `docs/overview.md`, `docs/architecture.md`, `docs/api/`, `docs/guides/`, and one document per area where its code is in the source tree (or in `docs/features/`) | Skeleton from `/frg:setup-wizard`; kept current by the tech-writer during `/frg:finalize`, `/frg:fix`, `/frg:onboard` and `/frg:refresh-docs` | Yes |
| `.docs-run/` | `/frg:onboard` from 50 source files on, and `/frg:refresh-docs`: the list of changed files, the plan of a batched run and the agents' reports, deleted at the end. With a `plan.md` still in it: the run was not finished, and the next one asks whether to continue it. Without one the next run clears it | No (ignores itself) |

### One folder per feature: `specs/<KEY|NNN>-feature-name/`

| File or folder | Written by | What it is |
|----------------|------------|------------|
| `light-plan.md` | `/frg:light` | The light path: the request, facts, your answers, the plan, how far the work is and what became of each finding. With it stand only `research-report.md`, `ticket.md`, `review.md`, `reviews/accepted.md` and `summary.md` |
| `research-report.md` | the agent `scout`, for `/frg:light` or `/frg:research`; `/frg:specify` needs it | What exists in the code for the request, what is missing, what must change and the points it leaves open; `/frg:research` adds the request, the constitution's rules and outside sources |
| `ticket.md` | `/frg:light`, `/frg:research` | Only for an [unclear request](light-path.md#an-unclear-line): what you approved, each result with its check and its places |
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
| `wip.md` | The crash marker: written before a task or fix changes code, holding the rollback commits, for a fix also the record of its code review; deleted when the work completes. If present at the next start, the command offers to resume or roll back | No (ignored) |
| `delivery-status.md` | The autonomous conductor's ledger | No (local ignore list) |
| `.gate-logs/<name>.log`, `.gate-logs/gate-timing.tsv` | Full output of every check run through `gate.sh`, and one timing line per check | No (ignored) |
| `.gate-logs/session-model-<session>.json`, `.gate-logs/session-as-is-<session>.json` | What the last call of `session-tier.py` saw of a session's model and effort; your words when you went on below the planning tier. Removed after a day | No (ignored) |
| `.update-backup/<old>-to-<new>-<time>/` | Every file `update.sh` changed, as it was before | No (ignored) |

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
