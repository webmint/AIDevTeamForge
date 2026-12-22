---
disable-model-invocation: true
user-invocable: false
---
# Context Maintenance: Post-Task Bookkeeping

This file is read by `/frg:implement` after every task completion (Phase 5.2), and by `/frg:fix` Phase 10 ("After /frg:fix"). It manages session state and context health.

**Autonomous mode**: a runner skips this file (`_autonomous-mode.md` → "Session state").

Context from the caller: the current feature directory, the task number and title just completed. `/frg:fix` gives: the fix's commit message and the files it changed.

## Update Session State

FULLY OVERWRITE `.claude/session-state.md` with the following template. This is a fixed-size sliding window — never append, always overwrite completely; only a `Batch gate pending:` line is carried over, under "Progress", until a gate has passed. The file must not exceed ~40 lines / ~800 tokens.

When writing session-state.md, the "Tasks completed this session" counter counts the tasks this conversation completed for the current feature since it began or, after a compaction, since then. It starts at 1 for the first task of a conversation, the first after a compaction, and a changed feature: a count left by an earlier session says nothing about this one's context.

```
<!-- This file is a fixed-size sliding window. Always fully overwritten, never appended. Max ~40 lines. -->
# Session State
Last updated after Task [N]: [Title]

## Current Feature
[<KEY|NNN>-feature-name]

## Session Stats
Tasks completed this session: [N]

## Progress
- Last completed: Task [N] — [title]
- Next pending: Task [N] — [title] (ready | blocked by Task [N])
- Tasks remaining in feature: [count]

## Key Decisions This Session (last 3 only)
- [decision 1 — most recent, from MEMORY.md or this session]
- [decision 2]
- [decision 3]

Older decisions are persisted in .claude/memory/MEMORY.md.

## Files Modified Recently (last 3 tasks only)
- [file]: [what changed] (Task [N])
- [file]: [what changed] (Task [N])

Older modifications are tracked in each task's completion notes under specs/.

## Active Constraints
- [Any constitution rules or spec constraints actively relevant to the next task]
```

After writing session-state.md, verify its line count. If over 40 lines, trim oldest entries from "Key Decisions This Session" and "Files Modified Recently" until under 40 lines.

## After /frg:fix

If `.claude/session-state.md` exists, update it to reflect the fix. FULLY OVERWRITE the file:

1. Read the current session-state.md
2. "Tasks completed this session": count the fix as a task, as above (when Current Feature is "None active" after `/frg:finalize`, keep its "Open Follow-ups" section as it is)
3. Update "Last completed" to reference this bug fix (use the commit message as the title)
4. Update "Files Modified Recently" with the files changed in this fix

Keep the file under 40 lines: trim the oldest entries of "Key Decisions" and "Files Modified Recently."

## Context Health Check

A batch with another task after this one skips this section: `/frg:implement` 5.3 pauses by itself when the context is nearly full. Otherwise recommend a compaction, and leave the choice to the user, when a `CONTEXT GUARD` message appeared since this task started; without the guard (`.claude/hooks/forge/context-guard.py` is not installed), when the "Tasks completed this session" count is 6 or more:

```
🔴 Context maintenance: [the guard's message in a few words, or: N tasks completed this session]. Recommended before continuing:

[the command below]
```

### Compaction Command

/compact Preserve: (1) Current task statuses from specs/[feature]/tasks/README.md, (2) All entries from .claude/memory/MEMORY.md, (3) Constitution rules referenced during this session, (4) Next task's file list and change details from its task file, (5) Session state from .claude/session-state.md, (6) Comment rule: implementing agents add a doc comment only on exported or public API whose name and types do not say it all; the code-reviewer checks comments (TR-27, TR-28). Feature-level docs in docs/ are handled by the tech-writer at /frg:finalize time, (7) Completion Notes sections from all completed task files in specs/[feature]/tasks/ — these contain prior decisions, actual files changed, and deviations that inform later tasks. Discard: file contents already committed, old error outputs, superseded diffs, resolved discussions.
