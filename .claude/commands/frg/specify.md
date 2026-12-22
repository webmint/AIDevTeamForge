# /frg:specify — Feature Specification

Create a structured specification for a feature or change. This command takes a natural language description and produces an unambiguous, reviewable spec.

## Usage
```
/frg:specify "feature description here"
```

## Arguments
- `$ARGUMENTS` — The feature description provided by the user, or a feature directory from `/frg:research` (`specs/<KEY|NNN>-*`, with its `research-report.md`), or the path of a `/frg:research` report. If empty, ask the user to describe what they want.

## PHASE 0: Branch Setup

Checks git and decides where the spec branch comes from. A branch that already exists is checked out here; a new one is created in Phase 4, once the directory is named.

### 0.0: Prerequisites

Verify this is a git repository:
```bash
git rev-parse --is-inside-work-tree
```
If the command fails, stop and tell the user: **"This directory is not a git repository. Initialize with `git init` and make an initial commit first."**

### 0.1: Detect Current Branch

Run `git branch --show-current` to get the current branch name.

### 0.2: Detect Default Branch

Use `DEFAULT_BRANCH` from `.claude/project-config.json`. Only when it is missing, detect it with these methods in order:
1. `git symbolic-ref refs/remotes/origin/HEAD 2>/dev/null` — parse the branch name from the output
2. If that fails, check if `main` exists: `git show-ref --verify --quiet refs/heads/main`
3. If that fails, check if `master` exists: `git show-ref --verify --quiet refs/heads/master`
4. If none found, ask the user what their default branch is

**Autonomous mode** (`_autonomous-mode.md`, point `default-branch`): use `DEFAULT_BRANCH` from `.claude/project-config.json` as the default branch; never detect or ask.

### 0.3: Branch Decision

**If `$ARGUMENTS` is a feature directory** (or its `research-report.md`): check out `spec/<directory name>`, creating it from the current branch when it is missing, and go on at 0.4.

**If already on a `spec/<name>` branch**:
- `specs/<name>/` exists and has no `spec.md` (a saved research report): stay on the branch; the feature directory is `specs/<name>/`. Go on at 0.4.
- it has a `spec.md`: ask whether the request revises that spec (stay; the feature directory is `specs/<name>/`) or is a new feature (**Autonomous mode**: a new feature).
- a new feature, or no `specs/<name>/`: the question below without option 3. Each feature's branch and directory share one name, and the later commands find the feature by it.

**If on the default branch**: the branch is created in Phase 4, once the directory is named, so both share the name; Phases 1-3 only read and are safe here.

**If on any other branch**: Ask the user:
```
You're currently on branch `[branch-name]`, which is not the default branch.

Options:
1. Switch to [default-branch] (Recommended: the spec starts from the code everyone builds on)
2. Branch off the current branch
3. Stay on the current branch, no spec branch
```

Option 1 switches now. Options 1 and 2 create the spec branch in Phase 4, named after the directory; option 3 creates none.

**Autonomous mode** (`_autonomous-mode.md`, point `branch`): take option 1.

### 0.4: Audit Gate

Skip this step when the feature directory already has a `spec.md`: its header keeps its `Audit gate:` line.

When `.claude/quality-profile.json` sets `auditGate`, run `python3 scripts/forge/audit-gate.py start-line`. A request that remediates audit themes gets its type at Phase 1.6 like any spec's, and runs `start-line --remediation "#n,#m"` instead, naming the blocking issues it fixes (without an issue tracker, the theme ids: `--remediation T1,T3`):
- **Exit 0**: keep the printed `Audit gate: …` line; Phase 4 writes it verbatim into the spec header.
- **Exit 1**: show the printed reason and ask the user: run `/frg:audit` first (stop here), or start anyway (where the project runs `check-pr`, the PR fails it until the gate opens). On "start anyway", the header records `Audit gate: started while blocked — <user's reason>`.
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

Read the user's description from `$ARGUMENTS`, or from the report's Request block when `$ARGUMENTS` is a report or its directory. It is recorded verbatim: read `.claude/commands/_intent-check.md` → "The Request Record".

Before doing ANY analysis, read these files for context:
1. `constitution.md` — project rules and patterns
   - **Guard**: If `constitution.md` contains `to populate_`, stop: "⛔ constitution.md has not been populated yet. Run `/frg:constitute` before using `/frg:specify`."
2. `.claude/memory/MEMORY.md` — past lessons and known pitfalls
3. `CLAUDE.md` — project structure and commands
4. Read relevant project documentation from `docs/` (if the directory exists):
   - `docs/architecture.md` — current architecture patterns, layer boundaries, data flow
   - `docs/features/*.md` — scan for features related to the request
   - `docs/api/*.md` — if the request involves API changes
   - If `docs/` doesn't exist or is empty, skip — rely on codebase analysis in Phase 3
5. The `/frg:research` report for this request (`specs/<KEY|NNN>-*/research-report.md`, or a `research/YYYY-MM-DD-<slug>.md` from before 1.39.0), when `$ARGUMENTS` is it or its feature directory, or the user names one. Its `**This part**:` field, after a split, is the part this spec covers. Its `**Depends on**` field, when present, is constraints, not the request. Check it is not stale: after `git fetch origin` (a failed fetch is noted in the HARD GATE summary, and the diff runs against the ref as it is), run `git diff --name-only <Investigated at sha> <ref> -- <scoped paths>`, with `<ref>` = the first that resolves (`git rev-parse --verify -q`): the binding's `integrationRef` (wrapper mode, in the Source Root: its `sourceIntegrationRef` first), `origin/[DEFAULT_BRANCH]`, `[DEFAULT_BRANCH]`. Any output, or an error from the diff, means a merge touched the investigated area: do not use its findings (its Request block is still the request: record it), tell the user it is stale: bring the branch up to date (`git rebase <ref>`), then run `/frg:research` again. A report without an `**Investigated at**:` line counts as stale. **Autonomous mode**: write the stale report under the run report's `## HARD GATE notes` and go on with its Request block only.

## PHASE 1.5: Prior Art

Answers "does the product already do this, or something that overlaps or contradicts it?" before the questions of Phase 2 are asked, because prior art changes them.

1. **Search.** Start from a fresh research report's "Definitions and Copies" rows, when there is one. Scan the feature docs related to the request (Phase 1 step 4) and search the search scopes for the request's concepts by name and meaning. The search scopes are `searchScopes` minus `generatedDirs` in `.claude/quality-profile.json` (`python3 scripts/forge/quality_profile.py scopes` prints them; the source directories when unset).
2. **Pick 0-5 candidates by meaning**: code or documented behaviour that the request needs, extends, re-specifies or may contradict.
3. **Open only the candidates.** Read the entry point's declaration and doc comment, and the candidate's section of its feature doc. When the spec may change shared behaviour, search the scopes for its callers.
4. **Record** the section "2a. Prior art" (template below): one row per candidate. A candidate that is unrelated after reading is listed as such. "None: no candidate for <need>; searched <scopes and terms>, read <docs>" is a valid entry.

Prior art is behavioural: it records what the product already does and whether this spec reuses, extends or replaces that behaviour. How to reuse it (which symbol to call) is decided in `/frg:plan`. A spec that re-specifies an existing capability as new behaviour, or states an AC that contradicts a candidate's behaviour without saying so, is the defect this step prevents.

## PHASE 1.6: Spec Type

Read `.claude/commands/_specify-checks.md` → "Small Change" and apply it. Then set the type:

### Spec type: feature, structural or change

A spec is **structural** when it preserves behaviour: it extracts a single source for a concept, adds a seam, or adds a machine check, and no acceptance criterion describes new or changed user-facing behaviour. Every other spec is a **feature** spec. A change that also alters behaviour is split (the behaviour change goes through a change spec or its own feature spec) or stays a feature spec.

A spec is a **change** spec when the user chose it at the small-change check above. Its Current State is Now, quoted from the code; its acceptance criteria are After; its Affected Areas lists the files. It runs no gate (`_independent-gate.md`), no `/frg:plan` and no `/frg:breakdown`, and no Size Check: once approved, `/frg:fix` builds it, then `/frg:review`, `/frg:verify` and `/frg:finalize` run as for any spec.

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

Use the feature directory of `$ARGUMENTS`, or the one 0.3 names, when there is one. Otherwise name and create it by `.claude/storage-rules.md` → "Feature Directories" (autonomous point `ticket`); when Phase 1 read no research report and the directory reused here holds one, stop and tell the user to run `/frg:specify specs/<directory>`, so the report is read from the start (**Autonomous mode**: note it under the run report's `## HARD GATE notes` and go on without it). Save the spec to `specs/<KEY|NNN>-feature-name/spec.md`.

**The spec branch**: unless 0.3 checked out or kept this feature's branch, or the user took its option 3, before writing any files create `spec/<directory name>` from the current branch (`git checkout -b spec/<directory name>`; `git checkout spec/<directory name>` when it exists) and tell the user. The branch and the directory share the name.

### An existing spec keeps its format

When the directory already has a `spec.md` (a revision, for example when `/frg:plan` or `/frg:breakdown` sends the user back), edit it in place, keeping its `**Format**: 2` line or its absence. With the first edit set `**Status**: Draft` and drop its `Approved by user` line: the approval was for the old text. An older spec keeps its Request section (when it has one) and its own section names and numbers; a decision goes under its Decisions section, added after Risks when missing.

### Spec Format:

A new spec takes this template. Read `.claude/commands/_writing.md` → "Rules" and "Specs" now: each section holds what it says. Before a new or a revised spec is saved, apply `_specify-checks.md` → "Decision Points": points found later, one number, Open Questions only by the user's choice. Save the request record to a new `specs/<KEY|NNN>-feature-name/history.md` (`_intent-check.md` → "The Request Record").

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

Once the criteria are written, check the type again: a criterion that changes user-facing behaviour makes it a feature spec, or a split.

### Size Check

A `**Format**: 2` feature or structural spec, once its criteria are written: run `python3 scripts/forge/spec_lint.py scope specs/<KEY|NNN>-*`, read `.claude/storage-rules.md` → "Feature Size" and apply it. The parts are the spec's behaviours (its `### 3.N` groups), in order.

## PHASE 4.5: Independent Gate (spec-gate)

Read `.claude/commands/_independent-gate.md` and run the **spec-gate** on `specs/<KEY|NNN>-[feature-name]/spec.md`. Apply its loop before presenting the spec.

## PHASE 5: User Approval

**HARD GATE**: The spec MUST be approved before proceeding to `/frg:plan` (a change spec: `/frg:fix`).

Read `.claude/commands/_approval.md` and run it: the user approves the spec by answering its items, one at a time, in both delivery modes (a `/frg:conduct` runner: its "Conductor Mode"). With the gate result, tell the user in words:
- the spec's path and, for a `**Format**: 2` spec, its `## 1. Summary`;
- each value the run picked within an answer or the request, with the answer it came from (its `Q-N` in brackets) or "the request";
- after a Size Check split, each other request of the split as `/frg:research "<request>"`.

Once approved, the user runs `/frg:plan` (a change spec: `/frg:fix specs/<KEY|NNN>-*`).

