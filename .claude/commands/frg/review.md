# /frg:review — Expert Code Review

The final review of a finished feature: specialist agents for security, performance and tests, and the adoption, structural and comment-truth checks. It writes a report for `/frg:verify`, renders no verdict (`/frg:verify` does) and fixes no code.

## Usage
```
/frg:review [spec-file]
```

## Arguments
- `$ARGUMENTS` — Optional path to a spec file or its feature directory in `specs/`. If empty:
  - on a branch `spec/<directory>` (`git branch --show-current`) whose directory exists in `specs/`: that directory;
  - otherwise the one feature whose tasks are all `Complete` (a change spec, which has none, once `/frg:fix` has built it) and that has no `review.md`. With several, STOP: "Several features are ready for a review: [directories]. Name one: `/frg:review specs/<directory>`." With none, STOP: "No finished feature without a review: name it: `/frg:review specs/<directory>`."

## PHASE 1: Load Context

**Source Root**: Read `CLAUDE.md` and note the Source Root (default: `.`). In wrapper mode (`SOURCE_ROOT != "."`), source files live under the Source Root path and the changed files (step 6) are relative to it — inform agents of this so they read files from the correct location.

1. Read the spec file of the feature resolved under Arguments
2. Read the feature's `plan.md`
3. Read all task files in `specs/<KEY|NNN>-feature/tasks/` — extract:
   - Task titles and completion status
   - Completion Notes (files changed, deviations, findings marked `ask`)
4. Read `constitution.md`
   - **Guard**: If `constitution.md` contains `to populate_`, stop: "⛔ constitution.md has not been populated yet. Run `/frg:constitute` before using `/frg:review`."
5. Read `.claude/memory/MEMORY.md` (for known pitfalls, security patterns, and performance anti-patterns from prior work)
6. `<base>` is `git merge-base HEAD <ref>` (wrapper mode: run in the Source Root, `git -C <Source Root>`, as is the ref check), `<ref>` the first that resolves (`git rev-parse --verify -q`): the binding's `integrationRef` (wrapper mode, in the Source Root: its `sourceIntegrationRef` first), `origin/[DEFAULT_BRANCH]`, `[DEFAULT_BRANCH]` (the binding is `.claude/quality-profile.json`, the branch in `.claude/project-config.json`). Wrapper mode with `sourceIntegrationRef` unset: first `_source-repo.md` → "Base Branch". The changed files: `git diff --name-only <base> -- . ':(exclude)specs' ':(exclude)bugs' ':(exclude)research' ':(exclude)audits' ':(exclude)decompositions' ':(exclude).claude' ':(exclude)CLAUDE.md' ':(exclude)constitution.md'` (wrapper mode: in the Source Root and without the exclusions: Forge's records are not there, and a folder with such a name is the client's code)

**Completeness warning**: Read `specs/[feature]/tasks/README.md`. If any Task Index row has Status other than `Complete`:
```
⚠️ Not all tasks are Complete. Review findings may change after remaining tasks are executed.
Proceeding with review of current state.
```

**Change spec** (`**Type**: change`, built by `/frg:fix` before 1.82.0): there is no `plan.md` (its Runtime is "none") and no `tasks/`. Skip steps 2 and 3 and the completeness warning. `<PLAN>` is the spec's Decisions and its `history.md` answers, `<PROOF>` the test decision in its criteria or Decisions. `/frg:fix` Phase 6 was the code review.

## PHASES 2–5: The Review and Its Report

Read `.claude/commands/_final-review.md` and run it whole, with the values of its column `/frg:review`. Then commit the report:
```
git add specs/[feature]/review.md && git diff --cached --quiet || git commit -m "[WIP] Review report: [feature-name]"
```

**Autonomous mode**: a conductor runner lists every finding of **Fix now** under `blockers:`, with its id, severity and location (status `done`), and each of **Ask** as `_serious-defect.md` says; it fixes nothing.

## PHASE 6: Present Summary

Display a concise summary of findings, in words (`.claude/rules/forge.md` → "Talking to the User"):

```
## Review Complete

**Security**: [N] Critical, [N] High, [N] Medium, [N] Info
**Performance**: [summary, "covered by the code reviewer", or "skipped"]
**Test Coverage**: [verdict, with its Critical and Warning counts, or "skipped"]
**Adoption**: [bypasses in this spec / in older code, or "skipped (no registry)"]
**Structure**: [ratchets grown / copies added / hub edits undecided]
**Comments and documents**: [false sentences] of [blocks listed]
**In older code** (blocks nothing): [each defect in one line with its severity, security and data first, or "none"]

Full report: specs/[feature]/review.md

Next: [when **Fix now** names any: "`/frg:fix specs/[feature]/review.md` fixes the [N] findings to fix now, up to six in a run (its report prints the command for the rest); then `/frg:review` looks at the fixes; then"] run `/frg:verify` to validate acceptance criteria and render verdict.
```
