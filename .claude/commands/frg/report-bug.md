# /frg:report-bug — Report a Bug for Later

Creates a structured bug report file in `bugs/` for tracking and later fixing via `/frg:fix` or `/frg:specify`. It records only: no diagnosis, no fix (`/frg:fix` diagnoses).

## Usage
```
/frg:report-bug "description of the bug"
/frg:report-bug "description" --file path/to/suspected/file.ts
/frg:report-bug "description" --file path/to/file.ts --severity Critical
```

## Arguments
- `$ARGUMENTS` — Description of the bug, optionally a `--file` flag pointing to the suspected file, and optionally a `--severity` flag (Critical, Warning, or Info). Severity defaults to Warning. If empty, ask the user to describe the bug.

## PHASE 1: Parse Input

Extract from `$ARGUMENTS`:
1. **Description**: The quoted or unquoted text describing the bug
2. **File** (optional): Value after `--file` flag
3. **Severity** (optional): Value after `--severity` flag — must be one of: Critical, Warning, Info. Defaults to Warning; Critical only when the user says so or the bug clearly prevents core functionality

Several bugs in one message: one file each; Phases 2–4 run per bug.

If `--file` is provided, verify the file exists. If it doesn't, warn the user but continue (the bug report is still useful without a valid file path).

**Already reported?** Compare each bug with the `Open` ones in `bugs/`, in this tree and every other worktree (PHASE 2 step 1), and with the others of this message. Ask about all matches at once: add the report to that bug's Evidence, or file it anyway. An added one skips Phases 2–4; PHASE 4 names the file it went to.

## PHASE 2: Determine Next Bug Number

1. Scan the `bugs/` directory for existing `.md` files, in this tree **and in every other worktree** of the repository (`git worktree list`; scan `<worktree>/bugs/` for each). Bugs filed in parallel worktrees otherwise collide on merge
2. Extract the highest NNN prefix across all of them (e.g., if `003-something.md` exists, highest is 3)
3. Next bug number = highest + 1 (or 1 if no bugs exist)
4. Zero-pad to 3 digits: 001, 002, 003...
5. Generate a short kebab-case slug from the description (2-4 words, lowercase)

## PHASE 3: Write Bug File

Create `bugs/NNN-short-description.md`:

```markdown
# Bug NNN: [Short Title]

**Status**: Open
**Severity**: [Critical | Warning | Info]
**Source**: manual
**Feature**: N/A
**AC**: N/A
**Reported**: [YYYY-MM-DD]
**Fixed**:

## Description

[User's bug description]

## File(s)

| File | Detail |
|------|--------|
| [path/to/file.ts] | [function or area, if known] |

## Evidence

[If the user mentioned error messages, stack traces, or observed behavior, include it here. Otherwise: "Reported by user."]

## Fix Notes

[To be filled in by /frg:fix]
```

If no `--file` was provided, write the File(s) table as:

```markdown
| File | Detail |
|------|--------|
| (not specified) | — |
```

## PHASE 4: Confirm

Present:

```
Bug reported: bugs/NNN-short-description.md

  Severity: [severity]
  File(s): [file path or "not specified"]

Not committed. To fix this bug, run: /frg:fix bugs/NNN-short-description.md
To escalate to a full spec: /frg:specify "[title], as described in bugs/NNN-short-description.md"
```
