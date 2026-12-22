---
disable-model-invocation: true
user-invocable: false
---
# Recovery: Interrupted Command Session

This file is read by `/frg:implement` and `/frg:fix` when `.claude/wip.md` exists at the start of execution. The calling command provides `CALLING_COMMAND` (one of: `implement`, `fix`).

## 0.1: Route by Command Field

Read the `## Command` field from wip.md:
- If it matches `CALLING_COMMAND` → continue with recovery below.
- If the field is **missing** → assume it belongs to the current command. Continue below.
- If it names `execute-task` (renamed `implement` in 1.64.0) → treat it as `implement`.
- If it names `refactor` (removed in 1.62.0) → tell the user `/refactor` was removed and continue below as for `fix`, without the retry option.
- If it names a **different** command → inform the user: "A previous `/frg:[command]` session was interrupted (see .claude/wip.md). Clear it first by running `/frg:[command]` to resume or recover, or delete `.claude/wip.md` manually to discard it." STOP — do not proceed.

## 0.2: Assess State

Read the WIP marker to determine what was in progress, which phase was interrupted, and what files were being modified.

Run these checks:
1. `git status` — are there uncommitted changes?
2. `git log --oneline -5` — are there `[WIP]` commits?
3. Read relevant task/context files referenced in the WIP marker
4. **Source repo state** (if wip.md has a `## Source Repo Checkpoint` section with a commit hash):
   - `git -C $SOURCE_ROOT status` — uncommitted source changes?
   - `git -C $SOURCE_ROOT log --oneline -5` — source WIP commits?

## 0.3: Present Recovery Options

Report findings to the user. The option labels vary by command:

**For implement:**
```
⚠️ Interrupted task detected: Task [N] — [Title] (Feature: [<KEY|NNN>-name])
Interrupted during: Phase [N] — [phase name]

Git state:
- Uncommitted changes: [yes/no] ([list files])
- WIP commits found: [yes/no] ([count])

Options:
1. **Resume** — Continue from where it stopped. Will re-run verification (type check, lint) on current state and continue from the interrupted phase.
2. **Rollback and retry** — Reset to the last clean checkpoint (git reset to pre-WIP state), then re-execute the task from scratch.
3. **Rollback and skip** — Reset to pre-WIP state, mark task as Pending, and let you choose what to do next.
4. **Keep changes, mark manual** — Keep current git state as-is, delete WIP marker, and let you handle it manually.
```

**For fix:**
```
Interrupted fix detected: [description]
Interrupted during: Phase [N] — [phase name]

Git state:
- Uncommitted changes: [yes/no] ([list files])
- WIP commits found: [yes/no] ([count])

Options:
1. **Resume** — Re-run verification on current state and continue from the interrupted phase.
2. **Rollback and retry** — Reset to the last clean checkpoint, then re-execute from scratch.
3. **Rollback and abandon** — Reset to pre-WIP state. You handle it manually.
4. **Keep changes, clear marker** — Keep current git state as-is, delete WIP marker only.
```

Wait for user to choose.

**Autonomous mode** (`_autonomous-mode.md`, point `recovery`): "Resume" when the marker names the same command, task and feature as this runner's prompt (`fix`: the same `Bug file:`, `Spec:` or description); otherwise return `blocked (crash marker: <marker summary>)` without touching it.

## 0.4: Execute Choice

**If Resume:**

Wrapper mode: first run `.claude/commands/_source-repo.md` → "Resume".

At a phase from the implementing one to the review, first commit what the interrupted step left: `_implement-pipeline.md` → "WIP Commit" (`agent execution complete`; `fix applied`) with every uncommitted file that is not in `## Changed Before the Run`; no such section (wrapper mode, an older marker): only those under `## Files Being Modified` and the task's or bug's own records. The checks and the review read the run's commits, so an uncommitted file would be reviewed by nobody.

A `Stopped: <reason>` line under `## Started`: the agent waits for an answer. Take it from this runner's Inputs or ask the user (autonomous mode without one: return `blocked` with the reason again), record it as "The agent stopped" in `_implement-pipeline.md` says, and relaunch the agent; run no check before that.

Then check the Phase field in wip.md to determine where execution was interrupted:

For `fix`, the `## Fix` block is the approved diagnosis (self-confirmed when its Copies line says so; a change: the Gate): use it wherever a later phase names 2.4, and its `Bug file:` in 8.1.5. A marker without those lines (written before 1.71.2) in a new session: show the user what the `[WIP]` commits changed and ask for the root cause and the bug file. When wip.md's `Type` is `change`, read `.claude/commands/_fix-change.md` first. A change with a `Spec:` path is never squashed by `/frg:fix`: in Phase 8 it commits as that file's "Commit and Close" says.

- **Phase 4 (Complete)** — for `implement`: verification and review passed; Phase 4 is recorded when it starts, so 4.1 or the 4.2 commit may be missing. Finish 4.1 where the task file lacks it, run 4.2 unless the status lists nothing beyond `## Changed Before the Run` (the commit ran), then delete wip.md and continue to Phase 5 (bookkeeping).
- **Phase 8 (squash-related)** — for `fix`: `git log --oneline <Rollback Point commit>..HEAD` still lists `[WIP]` commits → run 8.1 from the start; it lists none and `git diff --cached --quiet` fails → the reset ran: run the commit only; otherwise the squash is done: continue at 8.1.1.

- **All other phases (3, 4, etc.):**
  - Run the Type Check Command from CLAUDE.md, the Lint Command, and the build command (if specified) on all files in `## Files Being Modified`
  - If they pass, resume AT the recorded phase: it is recorded when it starts, so it may not have finished (a `/frg:fix` stopped in Code Review is reviewed again). For the implementing phase (`implement` 3, `fix` 4), resume at the next phase, whose checks and review read what the agent left
  - If they fail, the interruption left the code half done: resume at the caller's "Verify" phase (`implement` 3.2, `fix` 5), whose self-repair loop finishes it against the task's done conditions or the diagnosis, and go on from there. Only when its 3 attempts fail recommend option 2 (rollback and retry).

**If Rollback and retry:**
- Read the `## Rollback Point → Commit:` field from wip.md to get the checkpoint hash
- Validate the hash: `git cat-file -t [hash]`. If valid, proceed. If invalid or missing, STOP and inform the user: "Rollback point hash in wip.md is missing or invalid. Use `git log --oneline` to find the checkpoint commit manually, then run `git reset --hard [hash]`."
- **Save what is uncommitted.** List it with `git status --porcelain -z --untracked-files=all` (paths come unquoted; a rename gives two). `<paths>`: every tracked path, and every untracked one that is not in `## Changed Before the Run` (those are the user's, and a reset leaves them alone; a file the run created would survive the reset and count as the user's in the next run). No such section (an older marker, wrapper mode): of the untracked files take only those under `## Files Being Modified` and name the others to the user. Then:
  - `<paths>` is empty: no stash. Never run the next command without paths: it would take everything.
  - Otherwise `git --literal-pathspecs stash push --include-untracked -m "forge rollback <date>" -- <paths>`, and note `<stash>`, the output of `git rev-parse 'stash@{0}'`.
- `git reset --hard <base>`, the checkpoint's base (`.claude/commands/_implement-pipeline.md` → "Checkpoint"; read the part first)
- **Give the user their edits back**, only from `<stash>`, never from another entry of the stash list; with no `<stash>` there is nothing to give back. Each tracked path of `## Changed Before the Run` that is not under `## Files Being Modified`: `git --literal-pathspecs restore --source=<stash> --worktree -- <path>`. One that is under it holds both the user's edits and the run's: leave it in the stash and name it. Always name the stash to the user; with no `## Changed Before the Run`, add that it may hold their own edits to tracked files
- **Source repo rollback** (if `## Source Repo Checkpoint → Commit:` exists in wip.md and is not `N/A`): validate with `git -C $SOURCE_ROOT cat-file -t [hash]`, then run `.claude/commands/_source-repo.md` → "Rollback" with the source base
- **fix**: set wip.md's `Bug file:` back to `Open` when there is one
- Delete `.claude/wip.md`
- Re-run the calling command from PHASE 1:
  - `implement`: re-run the interrupted task, `/frg:implement [Feature]/[N]` (wip.md's `Feature:` and task number); when the arguments were a batch or named another task, then, once it completes, run `/frg:implement` with them
  - `fix`: re-run `/frg:fix [same arguments]`

**If Rollback and skip/abandon:**
- The same rollback as above: the hash validated, the stash, the reset, the user's edits back, the source repo rollback if applicable
- **implement only**: Update the task file — set status back to `Pending`. Inform user the task is pending.
- **fix**: set the `Bug file:` of wip.md back to `Open` when there is one. Inform user the state is cleared and they can handle it manually.
- Delete `.claude/wip.md`

**If Keep changes, mark manual / clear marker:**
- Delete `.claude/wip.md` only
- Do nothing else
- **implement**: Inform user: "WIP marker cleared. Git state untouched. The task is not marked Complete: update its file and `tasks/README.md` when you are done."
- **fix**: Inform user: "WIP marker cleared. Git state untouched." With a `Bug file:`, add that the bug still says In Progress.