# /frg:specify — Feature Specification

Turns a request that `/frg:research` has investigated into an unambiguous, reviewable spec: the full path (`/frg:light` needs none).

## Usage
```
/frg:specify specs/<KEY|NNN>-feature-name
```

**First**, before anything is read: `python3 scripts/forge/session-tier.py specify`. Exit 1: show its text, stop, wait; then run it again, `--as-is='<their words, each ' written as ’>'` only when the user says to go on as it is, never by your own decision. Exit 2: repair the call, never skip it.

## Arguments
- `$ARGUMENTS` — The feature directory `/frg:research` saved, the path of its report, or the request it was given. If empty, the directory of the current `spec/<directory>` branch.

## PHASE 0: Research Report and Branch

### 0.0: Prerequisites

Verify this is a git repository:
```bash
git rev-parse --is-inside-work-tree
```
If the command fails, stop and tell the user: **"This directory is not a git repository. Initialize with `git init` and make an initial commit first."**

### 0.1: The Research Report

A new spec, of any type, size or source, starts from the finished `/frg:research` report for its request. Settle this before any other question, checkout or write.

1. **The feature directory**: the first of these that exists, in the working tree or on its branch (`git branch -a --list '*spec/*'`; read there with `git show <branch>:specs/<directory>/research-report.md`):
   - `$ARGUMENTS` starts with a feature directory or its `research-report.md`, or asks to change the spec of a feature it names: that directory;
   - `$ARGUMENTS` is empty: the directory of the current `spec/<directory>` branch;
   - the directory of a ticket the request names (`.claude/storage-rules.md` → "Feature Directories");
   - a directory without a `spec.md` whose report covers this request: its Request block states it, or in a report from before 1.82.0 its `**This part**:` line does;
   - the directory of the current `spec/<directory>` branch, when it has a `spec.md`: ask whether the request revises that spec. No: a new feature, and it has no directory.
2. **Divided** (a `**Scope**: divided` line in its spec or report; `.claude/storage-rules.md` → "Feature Size"): stop as that section says.
3. **The directory has a `spec.md`**: this run revises that spec, with or without a report. Go on at 0.2. A change spec (`**Type**: change`, from before 1.82.0) that is not built: stop: "`/frg:light specs/<directory>` builds it."
4. **It has none**: its `research-report.md` must be finished: a `**Request (verbatim)**` block that quotes a request, and the sections Summary, Codebase Findings and Constitution Constraints, each filled in ("none" is an answer), in any language. A report from before 1.39.0 that `$ARGUMENTS` names (`research/YYYY-MM-DD-<slug>.md`) counts the same way; its `**Topic**:` line may stand for the block.
5. **No directory, or no finished report**: stop. Write nothing, ask nothing and offer no other way:
   ```
   ⛔ A spec starts from a research report, and there is none for this request. Run:
   /frg:research "<the request as given>"
   ```
   The request is `$ARGUMENTS`, or the Request block of an unfinished report; with neither, the command alone. **Autonomous mode**: return `blocked (no research report)`.

6. The report's **Request** line says `unclear`, or `ticket.md` is there: run `python3 scripts/forge/decomposition.py ticket specs/<directory>/ticket.md`; nothing is written before it says `ok`: settle it first by `.claude/commands/_task-forming.md` section 2, "An unclear line". The criteria come from that ticket and go no further. **Autonomous mode** (`_autonomous-mode.md`, point `task`): not `ok`: write the unclear line into `## Questions` of the run report and return `blocked (user gate task)`.

### 0.2: Detect Default Branch

Use `DEFAULT_BRANCH` from `.claude/project-config.json`. Only when it is missing, detect it with these methods in order:
1. `git symbolic-ref refs/remotes/origin/HEAD 2>/dev/null` — parse the branch name from the output
2. If that fails, check if `main` exists: `git show-ref --verify --quiet refs/heads/main`
3. If that fails, check if `master` exists: `git show-ref --verify --quiet refs/heads/master`
4. If none found, ask the user what their default branch is

**Autonomous mode** (`_autonomous-mode.md`, point `default-branch`): use `DEFAULT_BRANCH` from `.claude/project-config.json` as the default branch; never detect or ask.

### 0.3: The Spec Branch

Check out `spec/<directory>`, creating it from the current branch when it is missing. A report outside `specs/`: first name the directory and create its branch as `/frg:research` Phase 2 item 1 and Phase 5 item 2 say. The branch and the directory share the name, and the later commands find the feature by it.

### 0.4: Audit Gate

`/frg:research` runs this step too, before its search (its Phase 1 step 10). Skip it when the feature directory already has a `spec.md`: its header keeps its `Audit gate:` line.

When `.claude/quality-profile.json` sets `auditGate`, run `python3 scripts/forge/audit-gate.py start-line`. A **remediation request** asks to fix themes of the last audit, or names issues and each of them blocks the gate (`blockingIssues` in `python3 scripts/forge/audit-gate.py status --json`). It gets its type at Phase 1.6 like any spec's, and runs `start-line --remediation "#n,#m"` instead, naming the blocking issues it fixes (without an issue tracker, the theme ids: `--remediation T1,T3`):
- **Exit 0**: keep the printed `Audit gate: …` line; Phase 4 writes it verbatim into the spec header.
- **Exit 1**: show the printed reason and ask the user: run `/frg:audit` first (stop here), or start anyway (where the project runs `check-pr`, the PR fails it until the gate opens). On "start anyway", the header records `Audit gate: started while blocked — <user's reason>`. When the report's `**Audit gate**:` line holds that answer for every printed reason, do not ask again.
  **Autonomous mode** (`_autonomous-mode.md`, point `audit-gate`): STOP 8 — return `blocked (audit due)`; never start anyway.

- **Exit 2**: show the error line (for example an `integrationRef` that does not resolve yet), note it in the HARD GATE summary and continue without an `Audit gate:` line (never write one by hand). A remediation request needs its printed line (without it `check-pr` rejects the spec while the gate is blocked): fix the cause (for example `git fetch` the integration ref) and run it again; when it still exits 2, ask the user how to proceed.

When `auditGate` is unset, or the script reports the state as unknown, note it in the HARD GATE summary and continue.

**Autonomous mode** (`_autonomous-mode.md`, point `audit-gate`): exit 2 on a remediation request after the retry is STOP 8 too.

### 0.5: Reset Session State

**Autonomous mode**: a runner skips this step (`_autonomous-mode.md` → "Session state").

Delete `.claude/session-state.md` if it exists (or overwrite with the empty placeholder). A new spec means a new feature scope — previous session tracking is irrelevant.

```markdown
<!-- This file is a fixed-size sliding window. Always fully overwritten, never appended. Max ~40 lines. -->
# Session State

No tasks executed yet. This file is updated automatically after each `/frg:implement` run.
```

## PHASE 1: Understand the Request

Read the request: the report's Request block, and what `$ARGUMENTS` adds to it. It is recorded verbatim: read `.claude/commands/_intent-check.md` → "The Request Record".

Before doing ANY analysis, read these files for context:
1. `constitution.md` — project rules and patterns; business rules stand in it too in older projects, and in the Rules of the area documents (item 4)
   - **Guard**: If `constitution.md` contains `to populate_`, stop: "⛔ constitution.md has not been populated yet. Run `/frg:constitute` before using `/frg:specify`."
2. `.claude/memory/MEMORY.md` — past lessons and known pitfalls
3. `CLAUDE.md` — project structure and commands
4. `docs/architecture.md` (`DOCS_LAYOUT` set: where `project-docs.py places` says), and the documents related to the request: `python3 scripts/forge/project-docs.py index` prints one line per document of `docs/` with what it covers, its sources and entry points. `stale` means the code changed since: check it in the code. No documents: rely on the codebase analysis of Phase 3
5. The research report of 0.1; in a new session first `_task-forming.md` section 5. A `**This part**:` field (before 1.82.0) names the part this spec covers. Its `**Depends on**` field, when present, is constraints, not the request. Check it is not stale: after `git fetch origin` (a failed fetch is noted in the HARD GATE summary, and the diff runs against the ref as it is), run `git diff --name-only <Investigated at sha> <ref> -- <scoped paths>`, with `<ref>` = the first that resolves (`git rev-parse --verify -q`): the binding's `integrationRef` (wrapper mode, in the Source Root: its `sourceIntegrationRef` first), `origin/[DEFAULT_BRANCH]`, `[DEFAULT_BRANCH]`. Any output, or an error from the diff, means a merge touched the investigated area: do not use its findings (its Request block is still the request: record it), tell the user it is stale: bring the branch up to date (`git rebase <ref>`), then run `/frg:research` again. A report without an `**Investigated at**:` line counts as stale. **Autonomous mode**: write the stale report under the run report's `## HARD GATE notes` and go on with its Request block only.

## PHASE 1.5: Prior Art

Answers "does the product already do this, or something that overlaps or contradicts it?" before the questions of Phase 2 are asked, because prior art changes them.

1. **Search.** Start from a fresh research report's "Definitions and Copies" rows. Scan the feature docs related to the request (Phase 1 step 4) and search the search scopes for the request's concepts by name and meaning. The search scopes are `searchScopes` minus `generatedDirs` in `.claude/quality-profile.json` (`python3 scripts/forge/quality_profile.py scopes` prints them; the source directories when unset).
2. **Pick the candidates by meaning**: each piece of code or documented behaviour that the request needs, extends, re-specifies or may contradict.
3. **Open only the candidates.** Read the entry point's declaration and doc comment, and the candidate's section of its feature doc. When the spec may change shared behaviour, search the scopes for its callers.
4. **Record** the section "2a. Prior art" (template below): one row per candidate. A candidate that is unrelated after reading is listed as such. "None: no candidate for <need>; searched <scopes and terms>, read <docs>" is a valid entry.

Prior art is behavioural: it records what the product already does and whether this spec reuses, extends or replaces that behaviour. How to reuse it (which symbol to call) is decided in `/frg:plan`. A spec that re-specifies an existing capability as new behaviour, or states an AC that contradicts a candidate's behaviour without saying so, is the defect this step prevents.

## PHASE 1.6: Spec Type

### Spec type: feature or structural

A spec is **structural** when it preserves behaviour: it extracts a single source for a concept, adds a seam, or adds a machine check, and no acceptance criterion describes new or changed user-facing behaviour. Every other spec is a **feature** spec. A change that also alters behaviour is split (the behaviour change is a task of its own) or stays a feature spec.

A structural spec runs a lean pipeline (`_independent-gate.md` → "When It Runs"): fewer plan-gate lenses and no breakdown-gate. Everything else runs as for a feature spec.

A directory that already has a `spec.md` keeps its `**Type**:`. When the type is unsure, ask the user, and record the question and answer as a `### Q-N` entry in `history.md`, source `/frg:specify Phase 1.6` (`_intent-check.md` → "The Request Record").

**Autonomous mode** (`_autonomous-mode.md`, point `spec-type`): when the type is unsure, choose `structural` only when the request names no behaviour change (a remediation request included), otherwise `feature`, and record the choice under Decisions.

## PHASE 2: Clarify Requirements

Read `.claude/commands/_specify-checks.md` → "Decision Points" and ask the user each point it calls open.
Each question as asked and the user's answer as given go verbatim into the request record.

**Autonomous mode** (`_autonomous-mode.md`, point `clarify`): as `_specify-checks.md` → "Decision Points" says.

## PHASE 3: Codebase Analysis

**Source Root**: If `CLAUDE.md` specifies a Source Root other than `.`, all file searches and code reads target that path. File paths in the spec's Affected Areas table use workspace-relative paths (e.g., `SOURCE_ROOT/src/...`).

### If existing codebase:

1. **Docs**: the docs loaded in Phase 1, when there are any, for the behaviour, architecture and feature relationships in the affected area, and which source files matter.
2. **Code**: those files (concrete paths, line numbers, exact interfaces), and Glob and Grep for the areas the docs do not cover. Note where the code and the docs differ.
3. **Dependencies and patterns**: what depends on what, and how similar features are built.
4. **Pitfalls**: what MEMORY.md (read in Phase 1) records for this area.

### If greenfield (few or no source files yet):
Since there's little or no existing code:

1. **Read the constitution** — especially Section 7 (Scaffolding Guide, or the document it points to) for directory structure and pattern references
2. **Identify what needs to be CREATED** — list the new files/modules this feature requires (directory structure, types, foundational modules): each goes in the "Affected Areas" table with Impact "Create new"
3. **Check the constitution's pattern references** — use those as the starting templates

**In the spec**, "Current State" says what exists so far (even nothing) and where the scaffolding guide puts this feature.

## PHASE 4: Write the Specification

Save the spec to `specs/<KEY|NNN>-feature-name/spec.md`, in the feature directory of Phase 0.

### An existing spec keeps its format

When the directory already has a `spec.md` (a revision, for example when `/frg:plan` or `/frg:breakdown` sends the user back), edit it in place, keeping its `**Format**: 2` line or its absence. With the first edit set `**Status**: Draft` and drop its `Approved by user` line: the approval was for the old text. An older spec keeps its Request section (when it has one) and its own section names and numbers; a decision goes under its Decisions section, added after Risks when missing.

### Spec Format:

A new spec takes this template. Read `.claude/commands/_writing.md` → "Rules", "Specs" and "Business Rules" now: each section holds what it says. Before a new or a revised spec is saved, apply `_specify-checks.md` → "Decision Points": points found later, one number, which Open Questions may stay. Save the request record to a new `specs/<KEY|NNN>-feature-name/history.md` (`_intent-check.md` → "The Request Record").

```markdown
# Spec: [Feature Name]

**Date**: [YYYY-MM-DD]
**Status**: Draft | Approved | In Progress | Complete
**Author**: Claude + [User]
**Type**: feature | structural | change
**Format**: 2
[The `Audit gate: …` line from Phase 0.4, verbatim; omit when `auditGate` is unset]

## 1. Summary

[`_writing.md` → "Specs": for people, what is built and why, what is not, what the user decides]

## 2. Current State

[`_writing.md` → "Specs": the facts the criteria and the plan depend on, with file:line]

## 2a. Prior art

[Phase 1.5 step 4]

| Candidate | What this spec needs from it | Decision | Evidence read |
|-----------|------------------------------|----------|---------------|
| [symbol, module or feature-doc section] | [the behaviour the spec needs, extends, re-specifies or may contradict] | reuse behaviour / extend / new, because [reason] / unrelated after reading | [file:line, callers found] |

## 3. Behaviour and Acceptance Criteria

### 3.1 [Behaviour]

[A few lines of behaviour]

- [ ] **AC-1**: [Specific, testable criterion]

## 3a. Business Rules

[`_writing.md` → "Business Rules": the rules the work adds, changes or ends, or `none`]

## 4. Affected Areas

| Area | Files | Impact |
|------|-------|--------|
| [Component/Module] | [file paths] | [what changes] |

## 5. Out of Scope

- [One line per entry]

## 6. Technical Constraints

[`_writing.md` → "Specs"]

## 7. Decisions

- **DEC-1** [Title]: [decision]. Why: [one sentence].

## 8. Open Questions

- **Q-[N]** [Question]

## 9. Risks

| Id | Risk | Likelihood | Impact | Mitigation |
|----|------|-----------|--------|------------|
| RISK-1 | [risk] | Low/Med/High | Low/Med/High | [how to handle] |
```

### Structural criteria

The acceptance criteria of a structural spec are invariants, each with the check that proves it. They read the project binding `.claude/quality-profile.json`:
- **One definition**: "one definition of <concept> at <path> (<symbol>); a search of the search scopes finds no other derivation", naming the search (scopes as in Phase 1.5). When the concept has a row in the canonical sources registry (`canonicalSources`), the AC cites the row, and the spec updates the row's single definition and consumers; otherwise the spec adds the row.
- **Ratchet**: "ratchet <name> lowered from <n> to at most <m>", for a count the binding defines (`ratchets`); when the spec adds a machine check (a lint rule, a catalog test or a new ratchet), an AC says it lands before the copies are migrated, so no new copy appears during the change.
- **Regression**: "the existing tests pass unchanged"; no test is weakened to pass.
- A binding key that is unset uses the manual form: the AC names the search or the counting command itself, and the spec says so.

Once the criteria are written, check the type again: a criterion that changes user-facing behaviour makes it a feature spec.

### Size Check

A `**Format**: 2` feature or structural spec, once its criteria are written: run `python3 scripts/forge/spec_lint.py scope specs/<KEY|NNN>-*`, read `.claude/storage-rules.md` → "Feature Size" and apply it. The parts are the spec's behaviours (its `### 3.N` groups). "Divide": as that section says; kept whole after that, go on with PHASE 4.5.

## PHASE 4.5: Independent Gate (spec-gate)

Read `.claude/commands/_independent-gate.md` and run the **spec-gate** on `specs/<KEY|NNN>-[feature-name]/spec.md`. Apply its loop before presenting the spec.

## PHASE 5: User Approval

**HARD GATE**: The spec MUST be approved before proceeding to `/frg:plan`.

Read `.claude/commands/_approval.md` and run it: the user approves the spec by answering its items, one at a time, in both delivery modes (a `/frg:conduct` runner: its "Conductor Mode"). With the gate result, tell the user in words:
- the spec's path and, for a `**Format**: 2` spec, its `## 1. Summary`;
- its business rules, as `_writing.md` → "Business Rules", **The yes**, says;
- each value the run picked within an answer or the request, with the answer it came from (its `Q-N` in brackets) or "the request";

Once approved, the user runs `/frg:plan`.

