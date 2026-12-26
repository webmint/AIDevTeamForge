# /frg:research — Find What Exists for a Request

The first step of every spec: `/frg:specify` starts none without this report. It finds all the code a request touches, with each concept's registered definition and its copies, and reports what exists. It decides nothing: `/frg:specify` decides what must be done, from the request and this report; `/frg:plan` decides how, including whether copies are extracted or a pattern replaces a plain extension. The report holds no verdict, no recommended approach and no advice (the Size Check's recommended split is about scope, not approach) to reuse, extend, replace or extract (an agreement leaf's Proposed interface excepted). It changes no code; its only writes are the report, its directory, the spec branch and one commit (Phase 5).

## Usage
```
/frg:research "topic or idea"
/frg:research "what about WebSockets for real-time updates?"
```

## Arguments
- `$ARGUMENTS` — The topic, idea, or question to research. Can be vague; when empty, Phase 1 step 5 asks for it.

## Context in the Workflow

```
/frg:research → /frg:specify → /frg:plan → /frg:breakdown → /frg:implement → /frg:review → /frg:verify → /frg:finalize
```

## PHASE 1: Load Context

Stop at once, before any search, where no spec can follow:
- `git rev-parse --verify -q HEAD` fails: "⛔ This directory is not a git repository with a commit. Run `git init` and make an initial commit first."
- `constitution.md` contains `to populate_`: "⛔ constitution.md has not been populated yet. Run `/frg:constitute` before using `/frg:research`."

**Source Root**: If `CLAUDE.md` specifies a Source Root other than `.`, scope all codebase scanning to that path.

1. Read `constitution.md` for architecture constraints and NON-NEGOTIABLE rules
2. Read `.claude/memory/MEMORY.md` for lessons from past work in related areas
3. Read `CLAUDE.md` for project structure, tech stack, and available patterns
4. Run `python3 scripts/forge/project-docs.py index`: one line per document of `docs/` with what it covers, its sources and entry points. Read `docs/architecture.md` (`DOCS_LAYOUT` set: where `project-docs.py places` says), if it exists, for the current architecture patterns, and the documents whose line touches the request (their sources are where Phase 2 starts). `stale` means the code changed since: trust the code
5. **Request**: Parse `$ARGUMENTS` for the research topic. If empty, use AskUserQuestion to ask what the user wants to investigate. Keep `$ARGUMENTS` exactly (or the user's reply when you asked) for the report's `**Request (verbatim)**` block; in autonomous mode, the roadmap row or the description from the conductor's Inputs. A file the request names (a bug file, an audit or verification report) is part of it: read what it says about the request. Never paraphrase it; a split leaves it whole (the part goes in `**This part**:`).
6. **Ticket**: settle the feature's ticket now, before step 7, as `.claude/storage-rules.md` → "Feature Directories", The ticket, says, its question or its autonomous return (point `ticket`) included.
7. **Existing spec**: scan `specs/` directory names. A directory of the feature's ticket that has a `spec.md`, or another directory whose name shows its spec covers this request, is an existing spec: inform the user and ask whether to proceed with research anyway or work with the existing spec. A same-ticket directory with no `spec.md` is not one: Phase 5 "If yes" item 1 reuses it. Nor is a built feature that the request asks to rework (a rejected `/frg:verify`). **Autonomous mode** (`_autonomous-mode.md`, point `existing-spec`): return `blocked (existing spec specs/<KEY|NNN>-*)`; the conductor resumes that spec instead.
8. **Issue** (when `ISSUE_TRACKER` in `.claude/project-config.json` is `jira` or `github`): when step 6 found the feature's ticket, read that issue (a remediation request, `/frg:specify` 0.4: every issue it names, each under its own label line) the way `/frg:review-pr` PHASE 1 step 6 does (same keys: `JIRA_MCP_SERVER`, `JIRA_SITE`; in wrapper mode `gh issue view` runs inside the Source Root) and fold its summary and description into the topic; copy its description verbatim into the report's `**Request (verbatim)**` block, under the label line `> Issue <KEY> — <title (summary)>:`, preceded by a lone `>` line: the issue says what is wanted, Phase 2 finds what already exists for it. No key in the topic or the Inputs: proceed without an issue; never search for one. The issue cannot be read (tools not available): proceed without it; the report's `**Issue**` line says why. Several Jira sites and no `JIRA_SITE`: ask which site, as `/frg:review-pr` does. **Autonomous mode** (`_autonomous-mode.md`, point `jira-site`): proceed without the issue; the `**Issue**` line says why.
9. **Depends on**: after the issue is read, read what it depends on, one hop.
   - **The section**: from the paragraph whose text, markup removed (bold, or Atlassian Document Format strong text), starts with `Depends on:` to the next paragraph whose text, markup removed, opens with another label of `/frg:decompose`'s leaf template (`Open questions:`), or to the end of the description, its list items included.
   - **The keys**: those in it that match `ISSUE_KEY_PATTERN` (not the names `.claude/storage-rules.md` → "The ticket" excludes), at most 5, in the order written, read the same way as the issue: summary and description only, not folded into the topic; never the keys inside those issues.
   - **Where they go**: the report's `**Depends on**` field, never the Request block. A key that cannot be read: proceed without it; the field names it, and each key past the fifth, as not read. No such section, or no keys in it: omit the field.
10. **Audit gate**: run step 0.4 of `.claude/commands/frg/specify.md` now, its **Autonomous mode** lines (point `audit-gate`) included, so a closed gate stops new work before the search is paid for. `/frg:specify` runs it again later: leave the printed `Audit gate: …` line and the HARD GATE notes to it. "Start anyway" goes into the report's `**Audit gate**:` line.

## PHASE 2: Codebase Investigation

The `**Depends on**` field (Phase 1 step 9), when present, is constraints this work must meet (an interface it consumes or provides, a result it builds on): weigh it here with the codebase, never as scope to deliver.

### Step 1: Keyword Extraction

From the request (with the issue folded into it), extract the search terms. A term belongs when the code it finds could change the result; add one whenever the search finds a concept the first terms missed:
- Technical terms (e.g., "cache", "WebSocket", "auth")
- Domain concepts (e.g., "payment", "notification", "user role")
- Library/tool names (e.g., "Redis", "Socket.io", "JWT")
- Pattern names (e.g., "middleware", "event bus", "repository")

### Step 2: Codebase Search

When `.claude/quality-profile.json` sets `searchScopes`, search only inside them, never the repository root (`python3 scripts/forge/quality_profile.py scopes` prints them minus `generatedDirs`); the last three points of the list below also read outside them.

For each keyword:
- Use Grep to find occurrences in source files and documentation (`docs/`)
- Use Glob to find files with related names
- Read each file only as far as needed to say what it does

**Where the search stops.** It covers the code the request's behaviour lives in and its direct callers and callees (one hop); the code a new piece would sit beside or copy (**Patterns in use**); for each concept found (a rule, calculation, check, query or repeated block), its registered definition and every copy of it; and the last three points of the list below. It stops when each concept of the request has its definition and copies located, or "none found" with the searches that found nothing. There is no file count limit.

Map what you find:
- **Existing infrastructure**: What code already relates to this idea?
- **Patterns in use**: How does the codebase handle similar concerns?
- **Registered definitions**: when `canonicalSources` is set in `.claude/quality-profile.json`, the registry row of each concept found (`python3 scripts/forge/check-canonical-sources.py --concepts`, then `--rows '<regex>'`; never read whole); when unset, say there is no registry.
- **Related dependencies**: What packages/services are already in use that relate?
- **Near duplicates**: code that already implements the same rule, calculation, check or query under another name or in another layer. Name each one: a new spec that re-implements it is the defect this phase exists to prevent.
- **Repeated blocks**: several statements, in the same order and doing the same logic, repeated inside the functions of a file whose functions the new feature's code would sit beside or copy (see **Patterns in use**), with no shared definition of the whole block (a shared helper it calls for one step, such as an error mapper, does not count). Count its copies: `python3 scripts/forge/ratchet.py copies --min-copies 2 --files <that file>`, or a search for the block's most distinctive line when that command lists no group for it or exits with an error (no `groupsCommand` in `ratchets`, no quality profile, or no group for that block). Give the block a "Definitions and Copies" row: its files and the count. A one-line idiom (one guard clause, one log call) and a one-entry registration (a route, a DI binding, an export line) are not blocks.
- **Package checks**, always, for each package the request touches (the nearest directory with a manifest), by search, without an agent: its test runner, or none; whether a CI job runs its tests (file and command); the lint rules already switched off there (in the lint config, and a count per rule for comments). Manifests, CI files and lint configs do not join the Scoped paths.
- **Page, session, build**, only what the request concerns: what leaving or reloading the page does to the state it touches; what the end of the session or a sign-out does; which variables it uses are fixed at build time. A topic it does not concern gets one line with the reason.
- **Facts in the documents**: what a project document says about a touched file goes into the report once the code confirms it. Where they differ, report the code and name the document. The document joins the Scoped paths (not in wrapper mode: they are paths of the Source Root).

### Step 3: Constitution Check

Cross-reference the request against the constitution, as facts; the report's Constitution Constraints names every one of them:
- The architecture rules (layer boundaries, dependency rules) that govern the code the request touches
- The NON-NEGOTIABLE rules that apply to that code
- The constitution patterns that govern code of this kind

## PHASE 3: External Research (Signal-Based)

### Step 1: Signal Scan

Check if the idea involves any of these signals:

| Signal | Example |
|--------|---------|
| External library/package not yet in the project | "add caching with Redis", "use WebSockets" |
| New integration with third-party service or API | "connect to Stripe", "OAuth with Google" |
| Architectural pattern not present in codebase | "add event sourcing", "implement CQRS" |
| Technology the project has never used | "add GraphQL", "use gRPC" |
| Performance technique requiring benchmarks | "server-side rendering", "lazy loading" |

**No signals found** → Skip this phase entirely. The codebase analysis is sufficient.

**1+ signals found** → Continue to Step 2.

### Step 2: Research

For each signal detected, choose the appropriate tool:

**For specific libraries named by the user:**
- Try Context7 first (`resolve-library-id` → `query-docs`) to get current documentation
- If Context7 has no docs for the library, fall back to WebSearch

**For comparing alternatives or architectural patterns:**
- Use WebSearch for the alternatives in use and their current status
- List each alternative a reasonable team would choose here, with facts about it (the checks below), without picking one
- Check: maintenance status, community adoption, compatibility with project stack

Keep it concise: facts about each alternative, not an evaluation

## PHASE 4: Generate Research Report

Read `.claude/commands/_writing.md` → "Reports" first. Then generate the full report and **render it directly in the console** so the user can read it immediately, and run the **Size Check** below. Do NOT save to a file yet — saving happens in Phase 5 after user confirmation.

### Report Format

```markdown
# Research: [Topic Name]

**Date**: [YYYY-MM-DD]
**Investigated at**: [`git merge-base HEAD <ref>`: the last commit of `<ref>` in the code the search read (wrapper mode: both in the Source Root); `<ref>` = the first that resolves (`git rev-parse --verify -q`): the binding's `integrationRef` (wrapper mode, in the Source Root: its `sourceIntegrationRef` first), `origin/[DEFAULT_BRANCH]`, `[DEFAULT_BRANCH]`; the report is valid only for the code at this commit]
**Scoped paths**: [the paths Phase 2 searched and the documents whose facts it uses, so staleness can be checked against them; wrapper mode: relative to the Source Root, where that check runs]
**Issue**: [KEY — summary; `KEY — not read (<reason>)`; omit this line when the topic names no issue]
**Audit gate**: [only after "start anyway" in Phase 1 step 10: `started while blocked (<the printed reasons>) — <user's reason>`; omit otherwise]
**This part**: [after a split (Phase 4, Size Check): the part this report covers; omit otherwise]
**Request (verbatim)**:
> [the request kept in Phase 1 step 5, word for word; every line prefixed `> `, a blank line as `>`]
>
> Issue [KEY] — [title]:
> [the issue's description from step 8, quoted the same way; omit these lines when no issue was read]

**Depends on**:
> [KEY] — [title]:
> [that issue's description from step 9, quoted the same way; one such block per issue read, in the order written, a blank line between blocks]

[KEY — not read (<reason>), one line per key step 9 did not read; omit the whole field when step 9 found no keys. Never part of the Request (verbatim) block]

## Summary

[What the request touches, what already exists for it (definitions and copies), and the constitution rules that apply; no direction]

## Codebase Findings

### Existing Related Code
| Area | Files | Relevance |
|------|-------|-----------|
| [module/area] | [file paths] | [how it relates; a documented fact with its document] |

### Patterns Available
- [Pattern]: [where it is used, file paths]

### Definitions and Copies
| Concept | Definition (symbol, path; registry row or "not registered") | Copies (count, paths) | What it does |
|---------|-------------------------------------------------------------|-----------------------|--------------|
| [concept] | [symbol, path; registry row] | [N: paths, or "none"] | [behaviour] |

"None found" is valid only with the searches that found nothing (scopes and terms).

### Package Checks
| Package | Test runner | CI runs its tests | Lint rules switched off |
|---------|-------------|-------------------|-------------------------|
| [path] | [runner, or "none"] | [yes: file and command, or "no"] | [rule: where or count, or "none"] |

### Page, Session, Build
- Leaving or reloading the page: [what happens today, file paths; or "not concerned: <reason>"]
- Session and sign-out: [the same]
- Build-time variables: [the same]

### Gaps
- [What infrastructure or patterns are missing]

## Constitution Constraints

| Rule | What it requires of the code the request touches |
|------|--------------------------------------------------|
| [rule reference] | [the requirement] |

## Proposed interface

[Only for an agreement leaf of `/frg:decompose` (`_decompose-parts.md` → "Where it stops"): the proposed interface for each boundary its `Outcome:` lists, from the provider's side. Omit this section for every other request.]

## External Research

[Only if Phase 3 ran. Otherwise omit this section entirely.]

### Libraries/Tools Found
| Library | Status | Compatibility | Notes |
|---------|--------|---------------|-------|
| [name] | Active/Maintained | Yes/No | [brief] |

### References
- [links to docs or articles consulted]

## Split

[Only when a size signal fired (Phase 4, Size Check): the signals and numbers; the question and answer word for word, dated, the (Recommended) mark and its reason kept; after a split, each other request of the split as written in the answer (the recommended option has one), one per line; omit the section otherwise]
```

### Size Check

Read `.claude/storage-rules.md` → "Feature Size" now and apply it on your estimate of the spec's parts, criteria and Affected Areas rows.

- **The parts** come from the request (its Request (verbatim) block, issue description included, in the order written): its listed items, or, when it lists none, its stated behaviours, in that order. What a part is, the options, the recommended option and autonomous mode: "Feature Size".
- **After the answer**: print the `**This part**:` line (after a split) and the `## Split` section: the saved report is the report above plus these lines; nothing else is rewritten.

## PHASE 5: Ask to Save

The full report was already displayed in Phase 4, with the lines its Size Check added. Now ask the user whether to save it.

### Step 1: Ask to Save

Use `AskUserQuestion` to ask: **"Save this research as feature `specs/<directory>/`?"**, naming the directory it will create. Recommend Yes: `/frg:specify` starts only from a saved report.

**Autonomous mode** (`_autonomous-mode.md`, point `research-save`): save it without asking, as "If yes" below, reusing without asking a same-ticket directory that has no `spec.md` and whose report is tracked and unmodified (`git status --porcelain <report>` prints nothing); when that report is untracked or modified, return `blocked (user gate research-save)` with its path. The result block names the directory.

- **If yes**: the report starts the feature's directory and spec branch.
  1. **Directory**: name it by `.claude/storage-rules.md` → "Feature Directories", with the ticket chosen in Phase 1 step 6 (not asked again). On `spec/<directory>` whose directory has no `spec.md`, and the same request (a re-run of a stale report): that directory, and its report is overwritten. When a directory of the same ticket exists and has no `spec.md`, reuse it and overwrite its report (interactive: ask first); one with a `spec.md` is the existing-spec case of Phase 1 step 7.
  2. **Branch**: on the default branch, `git checkout -b spec/<directory>` (`git checkout spec/<directory>` when that branch exists); already on `spec/<directory>`, stay; on any other branch, check out `spec/<directory>` when it exists, else ask whether to create it from [default-branch] (Recommended: the spec starts from the code everyone builds on) or from the current branch. **Autonomous mode** (`_autonomous-mode.md`, point `branch`): from `DEFAULT_BRANCH`.
  3. **Write** `specs/<directory>/research-report.md`, then commit it alone (follow the **Commit Convention** section in CLAUDE.md): `git add specs/<directory>/research-report.md && git commit -m "[WIP] Research: <directory>"`.
  4. Confirm: `Saved to specs/<directory>/research-report.md on branch <the current branch>`
- **If no**: Do nothing. The research stays in the console only; the proceed line of the next steps becomes "To proceed: ask to save this report".

### Step 2: Next Steps

Present next steps to the user:

```
Next steps:
- To proceed: `/frg:specify specs/[directory]`
- To research deeper: `/frg:research "[narrower sub-topic]"`
- To shelve: no action needed
```

After a split, the next steps also list each other request of the split: `/frg:research "<its request from Split>"`.
