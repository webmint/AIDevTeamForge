# /release — Template Release Workflow

> **Scope**: This command runs in the AIDevTeamForge template repo itself, NOT in target projects.

Automates version bump, changelog, and documentation updates after making changes to the template.

## PHASE 1: Analyze Changes

1. Read the current version from `.claude/template-version`
2. Run `git diff --stat` and `git diff` (staged + unstaged) to understand all pending changes
3. Run `git log --oneline` to see recent commits for context
4. Categorize the changes:
   - **Added**: new features, commands, placeholders, config keys
   - **Changed**: modified behavior, updated strategies, template content changes
   - **Fixed**: bug fixes, inconsistencies resolved
   - **Removed**: deleted features or deprecated items

## PHASE 2: Version Bump

Ask the user via AskUserQuestion:

"Current version is X.Y.Z. What type of bump?"
- **Patch** (X.Y.Z+1) — bug fixes, typo corrections, minor tweaks
- **Minor** (X.Y+1.0) — new features, new commands, new config options, behavioral changes
- **Major** (X+1.0.0) — breaking changes to update.sh, manifest format, or wizard flow

Suggest the appropriate level based on the changes detected in Phase 1. Default to **minor** for most feature work.

## PHASE 3: Apply Version Bump

Update the version string in:
1. `.claude/template-version`
2. `.claude/template-manifest.json` (`"version"` field)
3. Regenerate `.claude/template-checksums` last, in Phase 5.9, after every other edit of this release. `update.sh` uses it to tell a project's local edits from older template versions; a stale file makes it back up or overwrite the wrong files. Do not run it here and forget it: Phase 5 edits owned files too.

## PHASE 4: Update CHANGELOG.md

Insert a new section at the top (after the header), following Keep a Changelog format:

```markdown
## [X.Y.Z] - YYYY-MM-DD

One opening line: what this release is about.

### Added
- [items from Phase 1 categorization]

### Changed
- [items from Phase 1 categorization]
- Template version: OLD → NEW

### Fixed
- [items from Phase 1 categorization]

### Removed
- [items from Phase 1 categorization]

### For existing projects
- [what a project that updates must do or will notice, or leave out the section when nothing]
```

Omit empty categories. Write concise but specific entries — each should explain WHAT changed and WHY it matters. Include sub-bullets for details when the change has multiple aspects.

Reference the previous changelog entries for style consistency.

## PHASE 5: Update Documentation

### 5.1: DEVELOPMENT-STATUS.md

`DEVELOPMENT-STATUS.md` is a short status page (about 150 lines at most): what the template holds, one line per command, shared part, agent, script and hook; the update system in a few lines with a link; the design decisions that still hold; the open list. It carries no version history and no behaviour detail; that lives in the commands and in `docs/`.

Update it if any of these changed:
- **What the template holds**: a command, shared part, agent, script or hook added, removed or renamed, or its one-line purpose no longer true
- **Design decisions**: a decision added, reversed or no longer holding
- **Open list**: an item done or a new one found

Skip if changes are purely internal (bug fixes, minor tweaks that don't affect the status overview).

### 5.2: README.md

`README.md` is the entry page: what Forge is, requirements, quick start, the feature flow and the other commands with one line each, autonomous mode, updating, wrapper mode, customising, links to `docs/`. Update it only when one of these changes: a command added, removed or renamed, a one-line description no longer true, an install or update flag, a requirement. Never add detail to it; detail goes to `docs/`. If it grows past 200 lines, move detail to `docs/` in the same release.

### 5.3: docs/

Run on every release. For each change from Phase 1, find the `docs/` file that covers its area (the reading-order table in `docs/README.md`) and update it to describe the new behaviour: a new command, agent, hook, script or config key gets its section; a removed one loses it; a changed one is rewritten, not appended to. Each section keeps its `Source:` line. When no `docs/` text is affected, say so in the Phase 6 summary with the reason.

### 5.4: install.sh

Update if:
- New directories need to be copied during installation (e.g., new top-level folders like `research/`)
- New flags or installation options added

Skip for most releases — install.sh rarely changes.

### 5.5: update.sh

Usually already modified as part of the feature work. Check if the version-related display or changelog excerpt logic needs adjustment. Skip if no update.sh behavioral changes.

### 5.6: forge.md, CLAUDE.template.md and storage-rules.md

Update if any of these changed:
- **CLAUDE.template.md**: only facts a project fills in. A changed agent selection → update the Available Agents description.
- **`.claude/rules/forge.md`** (Forge's rules, the same in every project): New or renamed commands → add them to the Workflow Commands flow line (one line; command details live only in `.claude/commands/`). Changed artifact storage paths → update the Artifact Storage line (full conventions live in `storage-rules.md`). Changed quality gates → update Enforced Quality Gates section.
- **storage-rules.md**: New storage conventions, changed file formats, new directory structures, changed file lifecycle.

Skip if changes are purely internal to command logic without affecting the user-facing template output.

### 5.7: Older statements of a changed rule

When the release changes a rule, search every tracked file except `CHANGELOG.md` (`.claude/`, `scripts/`, `README.md`, `docs/`, `DEVELOPMENT-STATUS.md`, `install.sh`, `update.sh`) for older statements of the same rule, under each wording it may have, and remove them or reword them to the new rule.

Skip if no rule changed.

### 5.8: Versions of the MCP servers

Forge starts `@upstash/context7-mcp` (`.mcp.json`) and `chrome-devtools-mcp` (`scripts/chrome-devtools-mcp.sh`) in exact versions, never `@latest`. Compare each with `npm view <package> version`. When there is a newer one, read what changed, and start it once:

```bash
python3 tools/mcp_answers.py context7 -- npx -y @upstash/context7-mcp@<version>
CHROME_DEBUG_PORT=9 python3 tools/mcp_answers.py chrome-devtools -- ./scripts/chrome-devtools-mcp.sh   # after the edit
```

It answers and lacks no tool: write the version. The entry of `.mcp.json` that you replace goes into `mergeFiles.files[".mcp.json"].replaces` of `.claude/template-manifest.json`, or `update.sh` takes it for the project's own and leaves it. Any other package that Forge starts to download gets an exact version and a line here.

### 5.9: Checksums

Run `./update.sh --write-checksums` now, after the last edit of any owned file (including 5.6), then run `tests/installer/test_install_update.sh`.

## PHASE 6: Summary

Present what was done:

```
## Release X.Y.Z

### Version bumped:
- .claude/template-version: OLD → NEW
- .claude/template-manifest.json: OLD → NEW

### CHANGELOG.md:
- Added X.Y.Z entry with N items

### Documentation updated:
- [list of files updated, or "No documentation changes needed"]

### docs/:
- [files changed, or "checked, not affected: <reason>"]

### Not committed — review changes with `git diff` before committing.
```

## IMPORTANT RULES

1. **Read before write** — always read each file before modifying it
2. **Don't invent changes** — only document what actually changed in the git diff
3. **Match existing style** — follow the conventions in each file (changelog format, README structure, dev status sections)
4. **Don't commit** — present the changes for user review, they commit manually
5. **Today's date** — use the current date for the changelog entry
6. **Be concise** — changelog entries should be scannable, not essays
7. **Skip unchanged README/DEVELOPMENT-STATUS** — update them only when the changes affect them. `docs/` is checked on every release (5.3)
8. **Checksums last** — if any template-owned file changes after Phase 5.9, run `./update.sh --write-checksums` again; `tests/installer/test_install_update.sh` fails on a stale checksums file