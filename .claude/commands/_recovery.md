---
disable-model-invocation: true
user-invocable: false
---
# Recovery: Interrupted Command Session

This file is read by `/frg:implement` and `/frg:fix` when `.claude/wip.md` exists at the start of execution. The calling command provides `CALLING_COMMAND` (one of: `implement`, `fix`). "No Marker" is read when that file cannot be written.

## No Marker

Claude Code protects `.claude/`: it asks before a write there, and refuses where it cannot ask. An allow rule does not change that. Write the file no other way.
- **implement**: stop before the agent is launched: the review record and the task's final commit need the marker, so the task could not be finished. Tell the user: "Claude Code refused to write `.claude/wip.md`. Run `/frg:implement` again in a session that can ask you, and allow edits in this project's `.claude` folder." Autonomous mode: return `blocked (permission denied: write .claude/wip.md)`.
- **fix**: in wrapper mode stop, as above, when `python3 scripts/forge/wip-commits.py clean` lists a file: without the marker the run would commit it. Otherwise go on, also in autonomous mode. Tell the user at the end of the turn that launches the agent (text before a launch does not reach them), and in the closing report: this run cannot be resumed after a crash, and the checkpoint commit is <hash> (wrapper mode: the source repository's too). Keep in this session what the marker would hold, and skip each step that changes or deletes it; the review writes no record (`<RECORD>` no). Skip the squash of 8.1 and 8.1.1, whose script reads the marker: the report's **Commit** line names the `[WIP]` commits and the empty `[checkpoint]` commit that stay, and says that nothing squashes them later except `/frg:finalize` on a feature's branch, and 8.1.5 cites the last one.

## 0.1: Route by Command Field

Read the `## Command` field from wip.md:
- If it matches `CALLING_COMMAND` → continue with recovery below.
- If the field is **missing** → assume it belongs to the current command. Continue below.
- If it names `execute-task` (renamed `implement` in 1.64.0) → treat it as `implement`.
- If it names `refactor` (removed in 1.62.0) → tell the user `/refactor` was removed and continue below as for `fix`, without the retry option.
- If it names a **different** command → inform the user: "A previous `/frg:[command]` session was interrupted (see .claude/wip.md). Clear it first by running `/frg:[command]` to resume or recover, or delete `.claude/wip.md` by hand to discard it." STOP — do not proceed.

## 0.2: Assess State

Read the WIP marker to determine what was in progress, which phase was interrupted, and what files were being modified.

Run these checks:
1. `python3 scripts/forge/wip-commits.py check`: are both repositories as the run left them? It prints `ok`, or lines that start with `branch`, `moved`, `commits`, `pushed`, `busy` or `files` and say what to do. 0.4 says which of them stop which option; "Files Nobody Claimed" below comes before every option.
2. `git status` — are there uncommitted changes?
3. `git log --oneline -5` — are there `[WIP]` commits?
4. Read relevant task/context files referenced in the WIP marker
5. **Source repo state** (if wip.md has a `## Source Repo Checkpoint` section with a commit hash): checks 2 and 3 with `git -C "$SOURCE_ROOT"`

**Files Nobody Claimed** (a `files` line; it alone: exit 3): uncommitted files that nothing says the run changed, often edited after the crash. Ask the user once, with the list, in autonomous mode too: "These files are yours, or the run's?" (the answer may differ per file). A runner takes the answer from its Inputs; without one it changes nothing, keeps the marker and returns `blocked (user files: <the list>)`.
- The user's: `python3 scripts/forge/wip-commits.py claim --user [<paths>]`. They join `## Changed Before the Run`: uncommitted and untouched to the end.
- The run's: `claim --run [<paths>]`. They count as the task's files.

Run the check again; it no longer names them.

## 0.3: Present Recovery Options

Report findings to the user. The option labels vary by command:

**For implement:**
```
⚠️ Interrupted task detected: Task [N] — [Title] (Feature: [<KEY|NNN>-name])
Interrupted during: Phase [N] — [phase name]

Git state:
- Uncommitted changes: [yes/no] ([list files])
- WIP commits found: [yes/no] ([count])
- [the lines of `wip-commits.py check`, unless `ok`]

Options:
1. **Resume** — Continue from where it stopped. Will re-run verification (type check, lint) on current state and continue from the interrupted phase.
2. **Rollback and retry** — Reset to the last clean checkpoint (uncommitted work goes into a stash), then re-execute the task from scratch.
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
- [the lines of `wip-commits.py check`, unless `ok`]

Options:
1. **Resume** — Re-run verification on current state and continue from the interrupted phase.
2. **Rollback and retry** — Reset to the last clean checkpoint (uncommitted work goes into a stash), then re-execute from scratch.
3. **Rollback and abandon** — Reset to pre-WIP state. You handle it manually.
4. **Keep changes, clear marker** — Keep current git state as-is, delete WIP marker only.
```

Wait for user to choose.

**Autonomous mode** (`_autonomous-mode.md`, point `recovery`): "Resume" when the marker names the same command, task and feature as this runner's prompt (`fix`: the same `Bug file:` or description, or findings that are all in this runner's list; a report without ids: the marker's `Report:` is that report) and neither 0.2's `files` nor 0.4 stops it; otherwise return `blocked (crash marker: <marker summary>)` without touching it.

## 0.4: Execute Choice

**Delete the marker** means `rm .claude/wip.md`, as `_implement-pipeline.md` → "Crash safety" says.

**If Resume:**

First 0.2's check. A `branch`, `moved` or `busy` line: show it and stop, changing nothing. A `commits` line: show the commits and ask whether they belong to this run; yes: go on, they are checked, reviewed and squashed with it (`/frg:fix` 8.1: with `--all`); no: stop, so the user moves them. `pushed` does not matter here. At `/frg:fix`'s phase 8, `moved` and `commits` lines are its own squash: go on. Autonomous mode: STOP 5, `blockers: STOP 5 (<the line>)`.

At a phase from the implementing one to the review, first commit what the interrupted step left: `_implement-pipeline.md` → "WIP Commit" (`agent execution complete`; `fix applied`) with every uncommitted file that is not in `## Changed Before the Run`. The checks and the review read the run's commits, so an uncommitted file would be reviewed by nobody.

A `Stopped: <reason>` line under `## Started`: the agent waits for an answer. Take it from this runner's Inputs or ask the user (autonomous mode without one: return `blocked` with the reason again), record it as "The agent stopped" in `_implement-pipeline.md` says, and relaunch the agent; run no check before that.

Then check the Phase field in wip.md to determine where execution was interrupted:

For `fix`, the `## Fix` block is the approved diagnosis (self-confirmed when its Copies line says so; a change: the Gate): use it wherever a later phase names 2.4, and its `Bug file:` in 8.1.5. A marker without those lines (written before 1.71.2) in a new session: show the user what the `[WIP]` commits changed and ask for the root cause and the bug file. When wip.md's `Type` is `change`, read `.claude/commands/_fix-change.md` first; when it is `findings`, `.claude/commands/_fix-findings.md`: its "Resuming" says which findings are done, and replaces the phases below up to 5. A marker with a `Spec:` path is a change spec from before 1.82.0: its `[WIP]` commits stay; delete the marker and tell the user that `/frg:light specs/<directory>` goes on with it.

- **Phase 4 (Complete)** — for `implement`: verification and review passed; Phase 4 is recorded when it starts, so 4.1 or the 4.2 commit may be missing. Finish 4.1 where the task file lacks it, run 4.2 unless the status lists nothing beyond `## Changed Before the Run` (the commit ran), then delete the marker and continue to Phase 5 (bookkeeping).
- **Phase 8 (squash-related)** — for `fix`: run 8.1 and 8.1.1 from the start: `wip-commits.py squash` finishes a squash that died, drops a checkpoint commit that is left, and does nothing when all is done. Then 8.1.5.

- **A `Re-review pending: since <commit>` line under `## Started`**, whatever the phase: a repair or a late test was not reviewed yet. After the commands below pass, finish what comes before it (`fix`: Phase 7), then run that re-review (`_code-review.md`, "Critical"), over everything changed since the commit, also by hand. It takes the place of a new first review; nothing later runs before it.
- **All other phases (3, 4, etc.):**
  - Run the Type Check Command from CLAUDE.md, the Lint Command, and the build command (if specified) on all files in `## Files Being Modified`
  - If they pass, resume AT the recorded phase: it is recorded when it starts, so it may not have finished (a `/frg:fix` stopped in Code Review is reviewed again). For the implementing phase (`implement` 3, `fix` 4), resume at the next phase, whose checks and review read what the agent left
  - If they fail, the interruption left the code half done: resume at the caller's "Verify" phase (`implement` 3.2, `fix` 5), whose self-repair loop finishes it against the task's done conditions or the diagnosis, and go on from there. Only when its 3 attempts fail recommend option 2 (rollback and retry).

**If Rollback and retry:**
- `python3 scripts/forge/wip-commits.py rollback`. It works on both repositories and only on the run's own branch and commits: it stashes what is uncommitted, resets to the checkpoint's base and gives the user the edits back that they had before the run. Never reset by hand instead.
  - Exit 1: nothing was changed. Show its lines (another branch, commits that are not the run's, a missing checkpoint) with what they say to do, and stop with the marker in place. A `pushed` line alone: ask whether the branch may go back behind its remote; yes: run it again with `--pushed-ok`.
  - Exit 2: git or the marker failed it, perhaps after the first repository was done. Show the message and stop with the marker in place; run again, it goes on where it stopped.
  - Exit 0: tell the user where each branch was, each stash it names, the edits that are only in the stash, and what it left in place; a retry in wrapper mode needs a nested repository deleted first ("Clean Start").
- **fix**: set each `Bug file:` of wip.md back to `Open`
- Delete the marker
- Re-run the calling command from PHASE 1:
  - `implement`: re-run the interrupted task, `/frg:implement [Feature]/[N]` (wip.md's `Feature:` and task number); when the arguments were a batch or named another task, then, once it completes, run `/frg:implement` with them
  - `fix`: re-run `/frg:fix [same arguments]`

**If Rollback and skip/abandon:**
- The same rollback as above
- **implement only**: Update the task file — set status back to `Pending`. Inform user the task is pending.
- **fix**: set each `Bug file:` of wip.md back to `Open`. Inform user the state is cleared and they can handle it manually.
- Delete the marker

**If Keep changes, mark manual / clear marker:**
- Delete the marker only
- Do nothing else
- **implement**: Inform user: "WIP marker cleared. Git state untouched. The task is not marked Complete: update its file and `tasks/README.md` when you are done."
- **fix**: Inform user: "WIP marker cleared. Git state untouched." With a `Bug file:`, add that the bug still says In Progress.