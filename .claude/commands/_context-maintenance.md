---
disable-model-invocation: true
user-invocable: false
---
# Context Maintenance: Post-Task Bookkeeping

This file is read by `/frg:implement` after every task completion (Phase 5.2), and by `/frg:fix` Phase 10 ("After /frg:fix"). It manages session state and context health.

**Autonomous mode**: a runner skips this file (`_autonomous-mode.md` → "Session state").

Context from the caller: the current feature directory, the task number and title just completed. `/frg:fix` gives: the fix's commit message and the files it changed.

## Update Session State

FULLY OVERWRITE `.claude/session-state.md` with the following template. This is a fixed-size sliding window — never append, always overwrite completely. The file must not exceed ~40 lines / ~800 tokens.

When writing session-state.md, the "Tasks completed this session" counter refers to tasks completed in the current session FOR THE CURRENT FEATURE. If the feature has changed since the last write, start the counter at 1.

```
<!-- This file is a fixed-size sliding window. Always fully overwritten, never appended. Max ~40 lines. -->
# Session State
Last updated after Task [N]: [Title]

## Current Feature
[<KEY|NNN>-feature-name]

## Session Stats
Tasks completed this session: [N]
Estimated context load: light (<3 tasks) | moderate (3-5) | heavy (6+)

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
2. Increment "Tasks completed this session" by 1 (when Current Feature is "None active" after `/frg:finalize`, keep its "Open Follow-ups" section as it is)
3. Update "Last completed" to reference this bug fix (use the commit message as the title)
4. Update "Files Modified Recently" with the files changed in this fix
5. Re-estimate context load based on the new task count

Keep the file under 40 lines: trim the oldest entries of "Key Decisions" and "Files Modified Recently."

## Context Health Check

Read the "Tasks completed this session" count from the session-state you just wrote. Skip the rest of this section when `/frg:implement` has more tasks queued and a `CONTEXT GUARD` wind-down or stop message appeared since this task started, or, without the guard, the count is 6 or more: 5.3 then pauses with its own compaction prompt.

**If light (1-2 tasks):** No action. Report task completion normally.

**If moderate (3-5 tasks):** Add a recommendation after the task report:

```
💡 Context maintenance: [N] tasks completed this session.
Optional: Run /compact with these instructions:

/compact Preserve: (1) Current task statuses from specs/[feature]/tasks/README.md, (2) All entries from .claude/memory/MEMORY.md, (3) Constitution rules referenced during this session, (4) Next task's file list and change details from its task file, (5) Session state from .claude/session-state.md, (6) Comment rule: implementing agents add a doc comment only on exported or public API whose name and types do not say it all; the code-reviewer checks comments (TR-27, TR-28). Feature-level docs in docs/ are handled by the tech-writer at /frg:finalize time, (7) Completion Notes sections from all completed task files in specs/[feature]/tasks/ — these contain prior decisions, actual files changed, and deviations that inform later tasks. Discard: file contents already committed, old error outputs, superseded diffs, resolved discussions.

Or continue to next task if context still feels responsive.
```

**If heavy (6+ tasks):** Strongly recommend compaction:

```
🔴 Context maintenance: [N] tasks completed this session (heavy context load).
Strongly recommended: Run /compact before continuing.

/compact Preserve: (1) Current task statuses from specs/[feature]/tasks/README.md, (2) All entries from .claude/memory/MEMORY.md, (3) Constitution rules referenced during this session, (4) Next task's file list and change details from its task file, (5) Session state from .claude/session-state.md, (6) Comment rule: implementing agents add a doc comment only on exported or public API whose name and types do not say it all; the code-reviewer checks comments (TR-27, TR-28). Feature-level docs in docs/ are handled by the tech-writer at /frg:finalize time, (7) Completion Notes sections from all completed task files in specs/[feature]/tasks/ — these contain prior decisions, actual files changed, and deviations that inform later tasks. Discard: file contents already committed, old error outputs, superseded diffs, resolved discussions.
```

Do not auto-compact. Surface the recommendation and let the user decide. For single-task mode, this is advisory only.

> **Note**: A single task (`/frg:implement` 5.2) recommends compaction; a batch (5.3, `_multi-task-continuation.md`) pauses execution. The difference is intentional: single-task completion is advisory, multi-task continuation requires the pause to prevent context degradation across many sequential tasks.
