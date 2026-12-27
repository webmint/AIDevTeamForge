# /frg:refresh-docs — Refresh Stale Documentation

Finds the documents whose source files changed after they were last checked, and new code no document covers, and has the tech-writer bring only those in line. Lightweight alternative to `/frg:onboard` — targets the delta, not the full codebase. The structure of a document is defined in `.claude/commands/_project-docs.md`.

## Usage
```
/frg:refresh-docs                  # auto-detect changes since last docs update
/frg:refresh-docs --since abc1234  # diff from a specific commit
/frg:refresh-docs --module auth    # refresh docs for a specific module only
/frg:refresh-docs --convert        # rewrite free-form docs in the document structure
/frg:refresh-docs --all            # full rescan (equivalent to re-running /frg:onboard)
```

## Arguments
- `$ARGUMENTS` — Controls scope of the refresh:
  - **Empty**: Auto-detect. The stale documents, plus the source files changed since the last commit that touched `docs/`.
  - **`--since <commit>`**: Manual override. Diff source files from the given commit to HEAD.
  - **`--module <name>`**: Refresh docs for a specific module/directory only. Scans all source files in that module regardless of git history.
  - **`--convert`**: Convert documents in free form (written by hand or by an older Forge) to the document structure, after asking which.
  - **`--all`**: Full rescan of the entire codebase. Delegates to `/frg:onboard` (which updates existing documents in place; do not delete them first). Use when docs are severely out of date.

## When to Use

| Situation | Command |
|-----------|---------|
| First time documenting a codebase | `/frg:onboard` |
| Docs from before the document structure | `/frg:refresh-docs --convert` |
| Docs are slightly stale (a few tasks ran without doc updates) | **`/frg:refresh-docs`** |
| Docs are severely out of date (many features behind) | `/frg:refresh-docs --all` |
| Just completed a single task | Nothing: `/frg:finalize` documents the feature |

## Prerequisites

When `.docs-run/plan.md` exists: read `.claude/commands/_docs-run.md` and follow its "Continuing a Run" before anything else. A refresh that is continued skips prerequisite 4 and goes on at 3.2, with the baseline saved in `.docs-run/baseline.txt`.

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

**The baseline** (every form below): the source files with uncommitted changes, new ones included, each with its hash: `git diff HEAD --name-only` and `git ls-files --others --exclude-standard`, then `git hash-object -w --no-filters <path>` for each: git keeps the content too, `git cat-file blob <hash>` prints it (wrapper mode: all with `git -C [SOURCE_ROOT]`). Every file of the scope that is in the baseline is marked "uncommitted, do not edit" (3.1): the user's unfinished work is read, never edited, staged or reverted. A deleted file has no hash and is not recreated.

**If `--convert` flag**: Skip delta detection. The scope is the documents `python3 scripts/forge/project-docs.py check` prints as `free form`; none: say so and stop. The source files are those each one describes.

**Every other run**: one command prints the changed files under the documents that cover them, then those in no document. It goes to a file, which the writers read and their reports are compared with. Never put this list together from other commands, `check` included, and never retell it:
```
[ -e .docs-run/plan.md ] || rm -rf .docs-run
mkdir -p .docs-run && echo '*' > .docs-run/.gitignore
python3 scripts/forge/project-docs.py changed [<documents>] [--since <commit> | --for <directory>] > .docs-run/changed.txt
```
Read the file.
- No arguments: everything since the last commit that touched `docs/`, and since the check of each stale document.
- `--since <commit>`: from that commit; wrapper mode: a commit of the source repository.
- `--module <name>`: `--for` with the module's directory.
- The user limits the run to some documents: name them; when they say it in PHASE 2, run the command again. The limit says which documents are edited; the files in no document are listed, read and answered in every run, because a rule found there is what the user has to hear of.

Then `python3 scripts/forge/project-docs.py check`: a problem (a path or symbol that is gone, a missing section) and a `no source:` or `rule not read:` line are a change to make too: its document joins the scope. So does one that is stale only through files that need no answer, to be compared with them and stamped. No changed file and nothing of this: tell the user "Documentation is up to date: no source file changed since [the `base:` line].", delete `.docs-run/` and stop.

### 1.3: Map to Documents

The files under `In no document` are left to place. One with `beside sources of:` goes to the document there whose area it works for (look who calls it), marked "add to its Sources"; group the others by module or area. In a run limited to some documents, one that belongs to none of them is not placed: the writer answers for it like for the others. Read `.claude/commands/_project-docs.md` → "Where a Document Goes" when there are uncovered files, and decide for each uncovered area, from the names and exports of all its source files, not only the changed ones:
- It holds a behaviour or an API that others use: a new document, at the place that `python3 scripts/forge/project-docs.py place <its files>` prints (a part in `<>`: name it). `exists: <document>` below it: group the files under that document instead, marked "add to its Sources".
- It is too small for a document: a line in the document that the section names.

Then list the **new documents** of this run, each with its place and the directories and files of its area, unchanged ones included. Beside those of the uncovered areas (`DOCS_LAYOUT` in `.claude/project-config.json` set: `project-docs.py places` prints the place):
- A new API resource: `docs/api/<resource>.md`, also when its area has a document.
- A new starter or template directory: a guide, `docs/guides/<topic>.md`, and no area document.

With a new document on the list, run `python3 scripts/forge/project-docs.py removed`: the documents deleted from `docs/` within a year. Give each to the new document whose area it describes, by its title and path; leave out one whose code is gone.

### 1.4: Assess Scale

Count the changed files (those on the list), and the files to read: these and, for each area that gets a new document, all its source files.

| Files | Strategy |
|---|---|
| **Up to 20 to read** | Single tech-writer invocation with all files |
| **More** | Batched — one tech-writer invocation per affected document, new area or guide; documents that share most of their files share one |
| **51+ changed**, documents not limited by the user | Recommend `/frg:refresh-docs --all` instead (too many changes for a delta); the user decides; going on anyway: batched |

## PHASE 2: Scope Review

Present the detected scope to the user:

```
## Documentation Refresh Scope

**Base**: [commit hash] ([date] — last commit that touched docs/)
**Changed source files**: [count]
**Agents**: [batched run only: count, files to read, the model (`model:` in `.claude/agents/tech-writer.md`)]

### Documents:
- docs/features/auth.md — will be updated ([count] files: auth.service.ts, auth.guard.ts, ...)
- docs/api/users.md — will be repaired ([the problem `check` printed])
- docs/billing.md — new ([count] files no document covers; notes of a deleted document: [path, or "none"])
- docs/api/invoices.md — new, an API resource
- docs/guides/new-widget.md — new, how to start from templates/widget/
- docs/overview.md — a line for each new area
- docs/architecture.md — a line for src/format/, too small for a document
- docs/guides/deploy.md — in free form, stays so (`--convert` rewrites such documents in the structure)

### Uncommitted (read only, never edited):
- [files of the scope in the baseline, or "none"]

Proceed with refresh?
```

Wait for user confirmation before proceeding; a no: delete `.docs-run/`. With `--convert`, list the free-form documents with what the tech-writer will do instead (every statement the code bears out moves to its section, passages that are not about the code stay word for word) and ask which to convert: only those are touched. Recommend it for those the script prints as `by an older Forge`, not for the others, which were written by hand.

## PHASE 3: Refresh Documentation

A run that starts (no `.docs-run/plan.md`) takes the baseline again now, with the commands of 1.2: the user may have edited files since 1.2.

### 3.1: Single Invocation

Launch the **tech-writer** agent, with only facts in the prompt (`.claude/rules/forge.md` → "Prompts for Agents"). Not installed: a `general-purpose` agent with the same prompt. "REFRESH MODE" selects the agent's mode:

```
You are operating in **REFRESH MODE**. Update documentation for source files that changed since docs were last updated.

## Project Context
[Project name, framework, Source Root from CLAUDE.md]

## Changed Files
`.docs-run/changed.txt`: read it whole. Every file on it is yours to open and to answer for, those in no document too.
[What 1.3 decided, one line per file it placed: "<file> → <document>, add to its Sources", "→ new area <area>, at <place>" or "→ too small, a line in <document>"; "none placed" otherwise. With `--convert`, without a list: the source files]

## Documents
[The `index` lines and the `check` lines of the documents in scope. With `--convert`: "Convert to the structure, the user agreed:" and the documents chosen]

## New Documents of This Run
[Every one of 1.3 with its place and what it covers, marked "yours". Link to a neighbour instead of describing it, also when its document is not written yet: it will be, at this path. "none" when there are none]

## Prior Notes
[The lines `project-docs.py removed` printed for the areas of your new documents, or "none"]

## Instructions
1. Read `.claude/commands/_project-docs.md` whole, each document in scope and each file of the list
2. Correct what the changes made false in the document, add what they brought (rules, public APIs, flows, pitfalls), and remove what is gone, as `_project-docs.md` → "An Update After a Change" says; what is still accurate stays as it is
3. Create each new document that is yours as `_project-docs.md` → "A New Document" says. An area too small for one gets only its line
4. If architecture or cross-module patterns changed, update `docs/architecture.md`
5. Correct a doc comment in a source file only when the change made it wrong (a renamed or removed parameter, a changed return); add no doc comments. Never edit a file listed as uncommitted: report its wrong doc comment instead
6. Stamp the documents (`_project-docs.md` → "Finishing"), also one that needed no change, once you have compared it with every file on its `stale:` line (files unknown: every source)
7. Write the file lines of `_project-docs.md` → "The Report" to `.docs-run/agent-1.md`, under `## Files`, when your documents are finished (`project-docs.py index` lists the documents a rule may belong to)
8. Answer with what you updated, what you created, and what you skipped (with reasons), and what concerns other areas or the architecture
```

### 3.2: Batched Invocation

By `.claude/commands/_docs-run.md` → "The Launch", step by step: read it now, and again after a compaction, to go on at its "Continuing a Run". Each affected document, new area or guide has a tech-writer agent of its own; a new API document goes to the agent of its area. Run up to 3 in parallel. The message that ends the launching turn is the text of step 2 there.
- **The run file** gets, for all agents, `## Project Context` with the base commit and its date, and `## Instructions` of 3.1 without 7 and 8. Two differ:
  - 1: "Read each document of your section, and each file that `.docs-run/changed.txt` lists under one of them or that your section names: these are yours to answer for. The last agent reads the reports in place of the changed files of the other agents, and opens the code only to confirm what holds across areas."
  - 4 begins with "The last agent:".
- **Each agent's section** gets `### Changed Files`, `### Documents`, `### New Documents` (what each covers) and `### Prior Notes`, filled as in 3.1 with only what is its own. `### Changed Files` names its documents in `.docs-run/changed.txt`, and by path its files in no document: each of those stands in exactly one section, with the agent of the area 1.3 placed it in, else of a document it is beside or whose code calls it, else with the last agent. Its prompt names REFRESH MODE.
- **The baseline** taken above goes to `.docs-run/baseline.txt`, one `<hash> <path>` line per file, before `plan.md` is written. It is not changed later: about a file the user edits during the run, 4.1 asks.
- **The last agent** has its section in the run file in any case. It is needed when `docs/architecture.md` or `docs/overview.md` is in scope, a document was created, an area gets only a line or its section names files; otherwise print that section, `For the overview and the architecture`, of the reports: it is needed only when one of them is not `None.`
- **From the reports** you read `Documents` and what follows it, `Not covered` and `For the project memory` (Phases 5 and 6).

## PHASE 4: Verify & Commit

### 4.1: Verify Documentation

After the tech-writer completes:

1. **What the tech-writer changed**: from `git status --porcelain -uall` (wrapper mode: also `git -C [SOURCE_ROOT] status --porcelain -uall`, each path prefixed with `[SOURCE_ROOT]/`), every file under `docs/` and every source file that is not in the baseline. A baseline file whose hash, taken with the command of 1.2, changed was edited against the rule: show the user the difference to the content kept under the old hash and restore that only when they say so (`git cat-file blob <old hash> > <path>`, into the existing file, which keeps its mode); never stage or revert it. In a batched run, a changed file, source or under `docs/`, that no `Documents` section of the reports names may be the user's: ask before you touch or commit it. Nothing changed: no updates were needed; go on at step 5, then report this.

2. **Verify no logic changes**: run the Type Check Command and the Lint Command from CLAUDE.md. An error in a source file the tech-writer changed: revert that file (wrapper mode: `git -C [SOURCE_ROOT] checkout -- <path>`, the path without its `[SOURCE_ROOT]/` prefix) and re-invoke the tech-writer for it once; failing again, leave it reverted and report it. Never revert a baseline file.

3. **Verify doc comment corrections**: For each source file that was changed by the tech-writer, verify that:
   - Every corrected doc comment matches the actual signature, and none was added
   - Only doc comments were changed (no logic modifications)

4. **Verify `docs/` updates**: `python3 scripts/forge/project-docs.py check <the documents in scope and those of step 1>` and `project-docs.py rules --base HEAD` (no confirmed rule changed). Printed problems, and a new area without its line in `docs/overview.md`, go back to the tech-writer once (batched run: that is done, in "The Launch"; only a new area's missing line goes back now); what remains is reported in Phase 5. A document in free form is read for references to files or functions that do not exist.

5. **Every file answered** (not with `--convert`): `_project-docs.md` → "The Report", "What the session does", with `.docs-run/changed.txt` and every report. In a batched run a line goes back to the agent of the document it names, else to the one whose section has the file; the agent corrects its lines in its report. What it changes under `docs/` passes steps 1 to 4 again.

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
- [docs/new-module.md]: [why — e.g., "New module with 3 public exports"]

### Wrong doc comments in your uncommitted files (not edited):
- [file]: [what is wrong and the right text; omit the section when there are none]

### Skipped:
- [module]: [reason — e.g., "Internal refactoring only, no public API changes"]

### Rules in no document:
- [as `_project-docs.md` → "The Report" says: each on its own line; omit the section when there are none]

### Still stale, broken or in free form:
- [document]: [the `check` line; omit the section when there are none]

**Commit**: `docs: refresh documentation for [modules]`
```

## PHASE 6: Memory Update

If anything noteworthy was discovered during the refresh (batched run: what the reports have under `For the project memory`, as it stands), update `.claude/memory/MEMORY.md`:

- **Documentation gaps**: If certain modules consistently lack docs, note the pattern
- **Stale areas**: If docs were severely out of date for specific areas, note why (e.g., "cart module had 5 undocumented public APIs — no `/frg:finalize` docs step ran for it")
- **New patterns**: If the tech-writer introduced documentation for a pattern not previously documented

Keep entries concise (1-2 lines each). Only update if there's something genuinely useful for future work. Follow the **Memory Entry Rules** in `.claude/storage-rules.md` and commit the entry alone: `git commit -m "docs: memory — <entry title>" -- .claude/memory/MEMORY.md` (when the file had uncommitted changes before the entry: leave it uncommitted and say so).

After `--convert`, when `constitution.md` has a heading "Domain Rules": tell the user that `/frg:constitute --move-rules` can now move the rules of these areas.

Last of all, when no agent of this run is at work any more, delete `.docs-run/` (`rm -rf .docs-run`), also after a continued run and when something is left undone.
