# /frg:refresh-docs — Refresh Stale Documentation

Detects source files that changed since documentation was last updated and invokes the tech-writer to update only the affected docs. Lightweight alternative to `/frg:onboard` — targets the delta, not the full codebase.

## Usage
```
/frg:refresh-docs                  # auto-detect changes since last docs update
/frg:refresh-docs --since abc1234  # diff from a specific commit
/frg:refresh-docs --module auth    # refresh docs for a specific module only
/frg:refresh-docs --all            # full rescan (equivalent to re-running /frg:onboard)
```

## Arguments
- `$ARGUMENTS` — Controls scope of the refresh:
  - **Empty**: Auto-detect. Finds the last commit that touched `docs/` and diffs source files from there to HEAD.
  - **`--since <commit>`**: Manual override. Diff source files from the given commit to HEAD.
  - **`--module <name>`**: Refresh docs for a specific module/directory only. Scans all source files in that module regardless of git history.
  - **`--all`**: Full rescan of the entire codebase. Delegates to `/frg:onboard` (its prompt's "Existing Docs": update in place, never rewrite one whole). Use when docs are severely out of date.

## When to Use

| Situation | Command |
|-----------|---------|
| First time documenting a codebase | `/frg:onboard` |
| Docs are slightly stale (a few tasks ran without doc updates) | **`/frg:refresh-docs`** |
| Docs are severely out of date (many features behind) | `/frg:refresh-docs --all` |
| Just completed a single task | Nothing: `/frg:finalize` documents the feature |
| Verification flagged missing docs | `/frg:finalize` handles feature docs, or run `/frg:refresh-docs` directly |

## Prerequisites

1. `docs/` folder must exist (created by `/frg:setup-wizard` or `/frg:onboard`)
2. Project must be a git repository
3. `CLAUDE.md` must exist (for Source Root and project context)
4. Except with `--all`: nothing staged and nothing uncommitted under `docs/` (`git diff --cached --quiet`, `git status --porcelain -- docs/`; wrapper mode: nothing staged in the source repository either). Otherwise stop: "Commit, unstage or move these first: [files]": Phase 4 commits `docs/` and could take your edits along

If `docs/` does not exist, inform the user: "No docs/ folder found. Run `/frg:onboard` first to generate initial documentation, then use `/frg:refresh-docs` for incremental updates."

## PHASE 1: Detect Changes

### 1.1: Load Context

Read:
1. `CLAUDE.md` — project name, Source Root, framework, dev commands
2. `constitution.md` — if it exists, for architecture rules context
3. `.claude/memory/MEMORY.md` — for any relevant notes

Determine the **Source Root** from `CLAUDE.md`. If Source Root is `.`, source files are at the project root. Otherwise, all source scanning targets the Source Root path.

### 1.2: Find the Delta

**If `--all` flag**: Skip delta detection. Delegate to `/frg:onboard` — it already handles full rescans and preserves existing docs. Stop execution of `/frg:refresh-docs` after delegating.

**The baseline** (every form below): the source files with uncommitted changes, new ones included, each with its hash: `git diff HEAD --name-only` and `git ls-files --others --exclude-standard`, then `git hash-object <path>` for each (wrapper mode: all with `git -C [SOURCE_ROOT]`). Every file of the scope that is in the baseline is marked "uncommitted, do not edit" (3.1): the user's unfinished work is read, never edited, staged or reverted. A deleted file has no hash and is not recreated.

**If `--module <name>` flag**: Skip delta detection. Set the changed files list to all source files in the specified module directory.

**If `--since <commit>` flag**: Use the provided commit as the base; steps 2–5 below apply.

**If no arguments** (auto-detect):

1. Find the last commit that touched `docs/`:
   ```
   git log -1 --format=%H -- docs/
   ```
   If no commit found (docs/ has never been committed), use the initial commit: `git rev-list --max-parents=0 HEAD`

   **Wrapper mode** (Source Root not `.`): the source is its own repository, which the workspace repository ignores, so steps 2 and 3 run there. Its base is the last source commit before the step 1 commit: `git -C [SOURCE_ROOT] rev-list -1 --before=<date> HEAD`, `<date>` from `git log -1 --format=%cI -- docs/` (no docs commit, or no earlier source commit: the source's first commit). Run `git -C [SOURCE_ROOT] diff <base>..HEAD --name-only`, add the baseline, and prefix each path with `[SOURCE_ROOT]/`. A `--since` commit is a source-repository commit.

2. Get source files changed since that commit (committed changes):
   ```
   git diff [base-commit]..HEAD --name-only -- [SOURCE_ROOT]
   ```

3. Add the baseline's files to the list (deduplicate).

4. Filter out non-source files from the combined list: remove `node_modules/`, `dist/`, `build/`, `.git/`, lock files, binary files, `.claude/`, `specs/`, `docs/`.

5. If no changed files found, inform the user: "Documentation is up to date — no source files changed since the last docs update ([commit hash], [date])." and stop.

### 1.3: Map to Modules

Group the changed files by their top-level module directory (first directory under Source Root):

```
src/auth/auth.service.ts    → auth
src/auth/auth.guard.ts      → auth
src/cart/cart.service.ts     → cart
src/shared/utils.ts          → shared
```

Read the existing `docs/` folder structure (run Glob on `docs/`) to understand what documentation already exists.

### 1.4: Assess Scale

Count the changed files and affected modules:

| Changed Files | Strategy |
|---|---|
| **1–20** | Single tech-writer invocation with all files |
| **21–50** | Batch by module — one tech-writer invocation per affected module |
| **51+** | Recommend `/frg:refresh-docs --all` instead (too many changes for a delta); the user decides; going on anyway: as 21–50 |

## PHASE 2: Scope Review

Present the detected scope to the user:

```
## Documentation Refresh Scope

**Base**: [commit hash] ([date] — last commit that touched docs/)
**Changed source files**: [count]
**Affected modules**: [list]

### Files by Module:
- **auth** ([count] files): auth.service.ts, auth.guard.ts, ...
- **cart** ([count] files): cart.service.ts, ...

### Uncommitted (read only, never edited):
- [files of the scope in the baseline, or "none"]

### Existing Docs:
- docs/features/auth.md — will be updated
- docs/features/cart.md — will be updated
- docs/api/users.md — will be checked

Proceed with refresh?
```

Wait for user confirmation before proceeding.

## PHASE 3: Refresh Documentation

Take the baseline again now: the user may have edited files since 1.2. Copy each of its files to a new temporary directory outside the repository (`mktemp -d`), deleted at the end of Phase 4.

### 3.1: Single Invocation (1–20 files)

Launch the **tech-writer** agent, with only facts in the prompt (`CLAUDE.md` → "Prompts for Agents"). The full content of `.claude/agents/tech-writer.md` opens it (without the file, the text below alone is the prompt; "REFRESH MODE" selects the agent's mode):

```
You are operating in **REFRESH MODE**. Update documentation for source files that changed since docs were last updated.

## Project Context
[Project name, framework, Source Root from CLAUDE.md]

## Changed Files (grouped by module)
### [module-name]
- [file1]: [brief — new/modified since last docs update; "uncommitted, do not edit" when it is]
- [file2]: [brief]

### [module-name]
- [file3]: [brief]

## Existing Documentation
[Glob output of docs/ — so you know what already exists]

## Instructions
1. Read each changed file listed above
2. For each file, identify:
   - New public APIs (exported functions, classes, types) that `docs/` should cover
   - Changed public APIs whose existing doc comments the change made wrong
   - Removed public APIs whose docs should be cleaned up
3. Correct a doc comment in a source file only when the change made it wrong (a renamed or removed parameter, a changed return); add no doc comments. Never edit a file listed as uncommitted: report its wrong doc comment instead
4. For each affected module, check if a corresponding doc exists in `docs/features/` or `docs/api/`:
   - If it exists → update it with the new/changed APIs; a doc that already covers its topic accurately stays as it is
   - If it doesn't exist but the module now has significant public APIs → create `docs/features/[module-name].md`
5. If architecture or cross-module patterns changed, update `docs/architecture.md`
6. If a public API was removed, remove it from the `docs/` files
7. Report what you updated, what you created, and what you skipped (with reasons)
```

### 3.2: Batched Invocation (21–50 files)

For each affected module, launch a separate tech-writer agent with only that module's files. Use the prompt of 3.1, scoped to one module.

Run up to 3 tech-writer agents in parallel if modules are independent.

## PHASE 4: Verify & Commit

### 4.1: Verify Documentation

After the tech-writer completes:

1. **What the tech-writer changed**: from `git status --porcelain -uall` (wrapper mode: also `git -C [SOURCE_ROOT] status --porcelain -uall`, each path prefixed with `[SOURCE_ROOT]/`), every file under `docs/` and every source file that is not in the baseline. A baseline file whose hash changed was edited against the rule: show the user the difference to the copy and restore the copy only when they say so; never stage or revert it. Nothing changed: no updates were needed; report this and skip to Phase 5.

2. **Verify no logic changes**: run the Type Check Command and the Lint Command from CLAUDE.md. An error in a source file the tech-writer changed: revert that file (wrapper mode: `git -C [SOURCE_ROOT] checkout -- <path>`, the path without its `[SOURCE_ROOT]/` prefix) and re-invoke the tech-writer for it once; failing again, leave it reverted and report it. Never revert a baseline file.

3. **Verify doc comment corrections**: For each source file that was changed by the tech-writer, verify that:
   - Every corrected doc comment matches the actual signature, and none was added
   - Only doc comments were changed (no logic modifications)

4. **Verify `docs/` updates**: For each modified doc file, verify:
   - Code examples reference real functions/files
   - No broken cross-references

### 4.2: Commit

If changes were made, stage by path the files of 4.1 step 1, never a baseline file (wrapper mode, for the source files: `git -C [SOURCE_ROOT] add`, each path without its `[SOURCE_ROOT]/` prefix, and a commit there, its message formed as `_source-repo.md` → "Squash" steps 3–5 say):
```
git add [each file of 4.1 step 1]
git commit -m "docs: refresh documentation for [list affected modules]" -- [the same files]
```
Follow the **Commit Convention** section in CLAUDE.md (format and attribution rules). Never `git add -A`.

## PHASE 5: Report

```
## Documentation Refresh Complete

**Scope**: [count] source files across [count] modules
**Base commit**: [hash] ([date])

### Updated:
- [file]: [what changed — e.g., "Corrected the doc comment of authenticate(): the token parameter was renamed"]
- [docs/features/auth.md]: [what changed — e.g., "Added Public API section for new guard middleware"]

### Created:
- [docs/features/new-module.md]: [why — e.g., "New module with 3 public exports"]

### Wrong doc comments in your uncommitted files (not edited):
- [file]: [what is wrong and the right text; omit the section when there are none]

### Skipped:
- [module]: [reason — e.g., "Internal refactoring only, no public API changes"]

### No Update Needed:
- [module]: [reason — e.g., "Existing docs already accurate"]

**Commit**: `docs: refresh documentation for [modules]`
```

## PHASE 6: Memory Update

If anything noteworthy was discovered during the refresh, update `.claude/memory/MEMORY.md`:

- **Documentation gaps**: If certain modules consistently lack docs, note the pattern
- **Stale areas**: If docs were severely out of date for specific areas, note why (e.g., "cart module had 5 undocumented public APIs — no `/frg:finalize` docs step ran for it")
- **New patterns**: If the tech-writer introduced documentation for a pattern not previously documented

Keep entries concise (1-2 lines each). Only update if there's something genuinely useful for future work. Follow the **Memory Entry Rules** in `.claude/storage-rules.md` and commit the entry alone: `git commit -m "docs: memory — <entry title>" -- .claude/memory/MEMORY.md` (when the file had uncommitted changes before the entry: leave it uncommitted and say so).
