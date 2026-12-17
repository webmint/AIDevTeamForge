---
disable-model-invocation: true
user-invocable: false
---
# /frg:fix for a Change: the Steps That Replace the Bug Steps

Read by `/frg:fix` when its input is a change (`frg/fix.md` 1.0), and by `_recovery.md` when a change is resumed. A change asks for different behaviour; a bug restores intended behaviour. Each section below replaces the `fix.md` step it names; every other step runs as written. Two kinds:
- **Change spec**: the argument is a spec directory whose `spec.md` says `**Type**: change` (written by `/frg:specify`, approved by the user). Its Current State is Now, its acceptance criteria are After.
- **Direct change**: the user asks for different behaviour in words, or gives a bug file that asks for it.

## Input (1.0 to 1.3)

For a change spec, the description is the spec's Summary, 1.2's files are its Affected Areas, and 1.3 counts them.

## Scope (adds to 1.3)

1.3's prompt also fires when the change adds a module (a new source file), a table, an endpoint or a dependency, or changes more than two layers (database, API, interface, another module). Same prompt, same autonomous point.

## What Changes (replaces 2.1 and 2.2a)

- **Change spec**: its `**Status**` must be `Approved`; otherwise stop: "⛔ The change spec is not approved. Finish `/frg:specify` first." Now, After (the criteria), the files (Affected Areas) and the user's answers (`history.md`) come from the spec. Read the code they name. A reading of the request that the spec does not settle and that leads to different code is a spec gap: stop, name it, and recommend `/frg:specify specs/<KEY|NNN>-*` to revise the spec (autonomous: STOP 1, return `blocked (spec gap: <the reading>)`).
- **Direct change**: state Now (the current behaviour, with the code path quoted), After, and the files. List the defensible readings of the request (as `_intent-check.md` uses the term) that lead to different code, and ask each one, one at a time, with a recommended option. A behaviour that deletes, overwrites, unticks or clears what the user entered or saved, or moves money or stock, is asked as such, with the option that loses none of the user's data as the default. When the answers open a product decision beyond the request, stop and recommend `/frg:specify`.
- **Copies** (replaces IMPORTANT RULES 2's consolidation exception): when the logic being changed is copied elsewhere (`python3 scripts/forge/ratchet.py copies --files <the file> --min-copies 2`; a search when `ratchets` has no `groupsCommand`), the spec decides which copies change; for a direct change, ask it as a reading, recommended "every copy that implements the same rule". When every copy changes, rule 2's two forms apply.
- No class sweep: it searches for a defect class.

## Gate (replaces 2.4, and IMPORTANT RULES 1 and 4)

```
## Change

**Now**: [current behaviour, code path]
**After**: [the behaviour after the change, or the spec's criteria by id]
**File(s)**: [paths]
**Approach**: [what changes, 1-3 sentences]
**Agent**: [selected agent]
**Risk**: [what could go wrong]
**Answers**: [each reading with the user's answer, or "the spec"]
```

- **Direct change**: HARD GATE: the user's confirmation is the approval.
- **Change spec**: the spec is approved; the gate confirms File(s), Approach, Agent and Risk. Autonomous point `fix`: self-confirm and record it in the report.

## WIP Marker (replaces 3.1 step 3's `## Fix` block)

```markdown
## Fix
Change: [After, one line]
Type: change
Spec: [specs/<KEY|NNN>-* | none]
Now: [one line]
Answers: [each reading and answer, or "the spec"]
```

## Agent Prompt (replaces 4.1's opening line, Diagnosis, Approved Fix Approach, rule 1, rule 5, and "Add features not related to the bug")

Open with "You are making an approved change." Give `## Now`, `## After` (the criteria verbatim for a change spec) and `## Approved Approach`. Rule 1: "Make the smallest change that delivers After." Rule 5 and its Do NOT line: "No behaviour beyond After."

## Verify (replaces Phase 5 item 4)

Each After criterion holds in the changed code.

## Code Review (Phase 6 input 2)

The spec's criteria (change spec), or the request with Now and After (direct change). Phase 6 runs for both kinds: `/frg:review` has no general code review.

## Test Assessment (replaces Phase 7 input 3 and the agent's items 1-4)

Tests that assert Now are updated. After gets a test decision with reasoning, under `.claude/commands/_test-rules.md`; a test's title names the criterion it proves (change spec) or the After behaviour (direct change).

## Documentation (replaces Phase 7.5)

Both kinds run it: `/frg:verify` checks a change spec's documentation criteria before `/frg:finalize`, as it checks a feature's docs task. In the tech-writer prompt: "A change of behaviour changed these files", `## Change Context` with Now and After (a change spec adds its criteria) instead of Bug Context, and step 3 reads: "If the change touches no documented behaviour or public API: report "No doc update needed" with justification." Documented Now is updated to After.

## Commit and Close (replaces 8.1, 8.1.1 and 8.1.5)

- **Change spec**: no squash: the WIP commits stay for `/frg:finalize` Phase 3, as `/frg:implement` leaves them. Set the spec's **Status** to `In Progress`, commit `[WIP] Fix: <feature> — complete`, and delete the WIP marker (8.2).
- **Direct change**: squash as 8.1 says, with `feat([area]): [After]` (a changed default or text is `feat` too); the source repo squash description comes from After. A bug file used as input gets Status Fixed, the date, Now, After, the files and the commit.

## Report (replaces 8.3's Root cause, Fix and Class lines)

`**Now**`, `**After**`, `**Answers**` (or the spec path). The commit line is `feat(...)` (direct change) or "WIP, squashed at /frg:finalize" (change spec). A change spec's report ends with: `Next: /frg:review specs/<KEY|NNN>-*`, then `/frg:verify`, then `/frg:finalize`.
