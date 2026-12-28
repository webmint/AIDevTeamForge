---
disable-model-invocation: true
user-invocable: false
---
# /frg:fix: Documentation Update

Read by `/frg:fix` at Phase 7.5, when that phase runs.

## Launch Tech-Writer

Launch the **tech-writer** agent (not installed: a `general-purpose` agent) with this prompt:

```
A bug fix changed these files. Evaluate whether documentation needs updating.

## Bug Context
[Bug description and root cause from Phase 2.4; of each fix, when the run made several]

## Agreed
[The path of the text in which the fix was agreed: the `## Fix` block of `.claude/wip.md`, and the bug file, when there is one]

## Files Changed
[List of changed files]

## Existing Docs
[Output of `project-docs.py index --for <changed files>`]

## Instructions
1. Read each changed file and determine if any public API signatures, documented behavior, business rule or user-facing output changed
2. If so: fix doc comments it made wrong (add none) and the document ("An Update After a Change"), or write one for a new area, as `.claude/commands/_project-docs.md` says (read it first; stamp the document last)
3. Answer for each agreed rule as "The Report" in `_project-docs.md` says: what the code does now that it did not do before, or the rule the fix restored
4. If the fix only restores previously-documented behavior or is purely internal: report "No doc update needed" with justification, and stamp the documents above that still hold

Use the document-when/skip-when criteria from the tech-writer workflow.
```

**Different behaviour** (`_fix-change.md`): the first line reads "A change of behaviour changed these files", `## Change Context` with Now and After stands in place of Bug Context, and step 4 reads: "If the change touches no documented behaviour or public API: report "No doc update needed" with justification." Documented Now is updated to After.

With its rule lines do what "The Report" says under "What the session does" (`rules .claude/wip.md --base <the commit of its Rollback Point>`).

## Commit

If the tech-writer made changes, run `_implement-pipeline.md` → "WIP Commit" (`doc update`). If it changed a source file (a doc comment), run the type check and lint of "Verify" (checks 2 and 3) on it first; a failure goes to its self-repair loop. Then `python3 scripts/forge/task-review.py repair`: the code changed after its review.
