# /frg:onboard — Document an Existing Codebase

Reads the whole project once and writes its documents under `docs/`, which the later commands and their agents read to find what exists before they specify, plan or change anything.

Run it once, after `/frg:constitute`; later changes go through `/frg:refresh-docs`, whose `--all` comes back here. **Tech-writer** agents read the code and write; this session plans the documents, launches the agents and checks the result.

## Prerequisites

1. `/frg:setup-wizard` must have been run — `CLAUDE.md`, agents, settings, memory must exist
2. `/frg:constitute` must have been run — `constitution.md` must exist and be approved
3. `docs/`: created here when it is missing
4. This is an **existing project** — check `.claude/project-config.json` for `"PROJECT_MODE": "existing"`. Missing: 6+ source files. `"greenfield"` with 20 or more source files: the project has grown; run `/frg:constitute` again first (it updates the mode). For greenfield projects, docs are built incrementally via `/frg:finalize`

If any prerequisite is missing, inform the user and suggest running the missing command first.

## PHASE 1: Plan the Documents

When `.docs-run/plan.md` exists: read `.claude/commands/_docs-run.md` and follow its "Continuing a Run" before anything else.

Read `.claude/commands/_project-docs.md` first: the structure and the kinds of documents.

### 1.1: Project Brief

From `CLAUDE.md`, `constitution.md` and `.claude/memory/MEMORY.md`, compile a brief of at most 50 lines for the agents:
- Project name, type, stack
- Architecture pattern and layer boundaries
- Key domain entities and relationships
- Naming conventions and error handling pattern
- Module/directory organization

### 1.2: Document Plan

List the source files. A Source Root other than `.` in `CLAUDE.md` is where the scan starts; paths stay relative to the workspace root (`SOURCE_ROOT/src/auth/`, not `src/auth/`). **Exclude**: `node_modules`, `.git`, `dist`, `build`, `__pycache__`, `.next`, `.nuxt`, `vendor`, `coverage`, `.claude`, `specs`, `docs`, generated and lock files, binary and asset files.

Divide them into **areas**, each a behaviour of the product or a module others use, and write the plan as a table: document, the directories and files it covers, its source file count. From 50 source files on, print no table: read `.claude/commands/_docs-run.md`; the plan goes into its run file, after 1.3.
- An area is what a request would name (`auth`, `cart`, `orders`), also when the code is laid out by layer (`components/`, `services/`, `models/`): it then takes its files from several directories.
- One document for each area, at the place `python3 scripts/forge/project-docs.py place <the area's directories and files>` prints (run it per area; a part in `<>` is yours to name); `docs/api/<resource>.md` for each group of endpoints, planned with the area that serves it.
- A shared library (`_project-docs.md` → "What each kind of document is for") is an area with a document of its own, also a folder such as `src/shared/`.
- A starter or template directory gets a guide, `docs/guides/<topic>.md`. Do not search for other procedures.
- What is too small for a document, and what is split: `_project-docs.md` → "Where a Document Goes".

### 1.3: Documents That Exist

Run `python3 scripts/forge/project-docs.py index`.
The document of an area stays where it is, also when `place` prints another path: the plan names its present path.
- **A document with the header**: updated in place: what the code still bears out stays, what is false is corrected, what is missing is added.
- **A document in free form**, stubs aside. Ask with `AskUserQuestion`, one question for each of the two groups the script prints, with its documents listed: **convert** to the structure (every true statement is kept, and passages that are not about the code word for word), **leave the form** and update in place, or **do not touch**. For those `by an older Forge` convert is (Recommended): the other commands find a document by its header. For the others, written by hand, leave the form is (Recommended); the user may answer per document. An area whose document is not touched gets no second document: say so in the summary.

**Prior notes**: `python3 scripts/forge/project-docs.py removed` lists the documents deleted from `docs/` within a year. Give each to the area of the plan it describes, by its title and path (one about the whole project: the architecture and overview); leave out one whose code is gone.

Never replace a document; only a stub of the setup wizard is written anew. When `docs/` has uncommitted changes, ask the user to commit them first, so that every change made here can be compared and undone.

## PHASE 2: Write the Documents

Show the user the document plan, each document with its place, and the number of agents. From 50 source files on, the message that ends the launching turn does this, with the text in `_docs-run.md` → "The Launch". When there are documents already, say that none has to be deleted for a fresh start: what still holds in them is carried over. Then launch the **tech-writer** agents (not installed: `general-purpose` agents with the same prompt), each with the Agent tool's `model` set to `MODEL_THINK` of `.claude/project-config.json` (missing: `opus`): the documents are written once and every later command reads them. Add only facts to the prompt (`.claude/rules/forge.md` → "Prompts for Agents").

| Source files | Agents |
|---|---|
| **Under 50** | One agent writes every document of the plan |
| **50 and more** | One agent per area with its documents, at most 8 at the same time; small areas may share one, up to about 100 source files. When all have finished, one more writes `docs/architecture.md`, then `docs/overview.md`. "From 50 Source Files On" below |

```
You are operating in **ONBOARDING MODE**. Read `.claude/commands/_project-docs.md` whole first: it defines the structure of every document you write.

## Project Brief
[Phase 1.1]

## Your Documents
[The rows of the document plan for this agent: document, the files and directories it covers. Per document: new / update in place / convert to the structure, the user agreed / keep its free form]

## All Documents of the Plan
[Every document and what it covers. Link to a neighbour instead of describing it, also when its document is not written yet: it will be, at this path]

## Prior Notes
[The lines `project-docs.py removed` printed for these areas, or "none"]

## Instructions
1. Research and write each of your documents, also one you update or convert, as `_project-docs.md` → "A New Document" says. The architecture and overview agent reads the reports and the area documents instead of the code of every area (steps 1 and 2 there), and opens the code to confirm what holds across areas.
2. Stamp your documents (`_project-docs.md` → "Finishing").
3. Change nothing outside your documents and do not commit. Return at most 30 lines: the documents stamped and those that could not be, with why; the files or directories read; which other areas this one uses and which use it, each with the symbol; shared helpers and patterns that other areas should know, and what else concerns the architecture; and, for the project memory, tight or circular coupling, complex or risky places, and departures from `constitution.md`, each with its file.
```

### From 50 Source Files On

By `_docs-run.md` → "The Launch", step by step; after a compaction read it again and go on at its "Continuing a Run".
- **The run file** gets, for all agents, `## Project Brief` and `## Instructions` of the prompt above, instruction 3 being: "Change nothing outside your documents and your report, and do not commit."
- **Each agent's section** gets `### Your Documents` and `### Prior Notes`, filled as in the prompt above. Its prompt names ONBOARDING MODE.
- **From the reports** you read `Not covered` (for the summary) and what follows it, `For the project memory` (3.2).

## PHASE 3: Process Results

### 3.1: Check the Documents

Run `python3 scripts/forge/project-docs.py check` and compare it with the plan, then `python3 scripts/forge/project-docs.py rules --base HEAD`: what it prints, and each `differs:` line of the reports, is handled as `_project-docs.md` → "The Report" says under "What the session does". A planned document that is missing, has a problem or is `stale` goes back once to the agent that wrote it, with the printed lines (several agents: that is done, in "The Launch"); what remains is named in the summary.

### 3.2: Update Memory

Add the memory findings to `.claude/memory/MEMORY.md` under "Known Pitfalls", following the **Memory Entry Rules** in `.claude/storage-rules.md` (format with date, search `MEMORY.md` before appending, size budget).
- One agent: the findings of its report. What a document already says is not repeated there.
- Several agents: each finding that the reports have under `For the project memory`, as it stands. Their writers have already compared it with the documents.

### 3.3: Fill the Project Binding

Update `.claude/quality-profile.json` (written by `/frg:setup-wizard`, extended by `/frg:constitute`; create it with `python3 scripts/forge/quality_profile.py init` when missing):
- `canonicalSources`: add a "Canonical sources" section at the end of `docs/architecture.md`, unless it has one, with an empty registry table (columns: concept, kind (derived figure, business rule, shared helper, closed set, cross-cutting seam or variation point), owner, single definition, how to consume, actor / axis of change, contract, consumers and copies, status, introduced by, forbidden form: what a bypass looks like as `re:` patterns, read by `check-canonical-sources.py --forbidden`) and point the key at it (`doc`, `heading`). Rows are added later on evidence only: a plan that introduces a shared source, a second implementation, a ratchet or audit hit.
- `searchScopes`: when unset, fill it from the document plan (the source directories agents may search, each ending in `/`).
- `generatedDirs`: optional; list generated directories inside a search scope (such as generated copies of source) that searches should skip.
- `newExports`: one `patterns` entry per language of the codebase: `files` and `exclude` globs plus a `regex` whose one capture group is the exported name (or `"kind": "file"` where every added file is one export, e.g. component files). Examples are in the docstring of `scripts/forge/new-exports.py`. In wrapper mode the globs are relative to the Source Root (`src/**/*.ts`, not `<SOURCE_ROOT>/src/**/*.ts`).
- `hubFiles`: `commitPattern` = a regex matching the subjects of the squashed feature commits (`/frg:finalize` writes `feat(<feature>): …`, so `^feat(\(|:)`), `window` = how many of the newest such commits to read (e.g. 20), `threshold` = how many of them must edit a file for it to be a hub (e.g. 5). In wrapper mode `paths` are relative to the Source Root and the history read is the source repository's, whose squashed commits use the ticket format (`^\[(#|[A-Z][A-Z0-9]+-)[0-9]+\] - `).
- Left for the project to fill by hand when it adopts a clone detector or a counted rule (each documented in `scripts/forge/ratchet.py`): `ratchets`, `baselineFile`, `semanticClones`. Name them in the summary as unset; until then `/frg:review`'s Structural Check and the copy trigger run in their manual form.
- A linter that runs without its own report of unused suppressions (ESLint `--report-unused-disable-directives`, mypy `warn_unused_ignores`, Ruff `RUF100`, Pylint `useless-suppression`, golangci-lint `nolintlint`): name the option in the summary as a suggestion. The lint configuration changes only on the user's word.

Then run `python3 scripts/forge/quality_profile.py validate` and fix every problem it prints.

## PHASE 4: Summary

When `.docs-run/` exists, delete it (`rm -rf .docs-run`), also after a continued run and when something is left undone. Then present to the user:

```
## Onboarding Complete

### Documents:
- [document]: [what it covers] ([new / updated / converted / left in free form / not touched])

### Not covered:
- [area or files no document covers, files an agent did not read, documents that failed the check, or "none"]

### Memory:
- [count] pitfalls added

### Next Steps:
1. Review the documents: "Not known" lines under "Not here" are questions the code does not answer
2. Commit `docs/`, `.claude/quality-profile.json` and `.claude/memory/MEMORY.md`: `/frg:refresh-docs` compares against that commit
3. Start working: name your first task in a new session (`/frg:light`)
```
