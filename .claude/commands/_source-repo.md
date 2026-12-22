---
disable-model-invocation: true
user-invocable: false
---
# Source Repository Steps (Wrapper Mode)

Read by `/frg:fix` and `/frg:implement` at their start in wrapper mode (each `_implement-pipeline.md` step names the section it adds), by `/frg:finalize` ("Squash"), by `/frg:refresh-docs` (the message, "Squash" steps 3–5), by `_recovery.md` ("Rollback", "Resume") and by `/frg:conduct` ("Rebase", "Pull Request"). Skip it when `SOURCE_ROOT` is `.` (standalone mode). The run starts with the source repository clean ("Clean Start"), so everything that changes in it until the squash is the run's: that is why "WIP Commit" stages everything (the exception `_autonomous-mode.md` → **Commits** names).

## Source Root

Git on product files runs in the source repository: `git -C $SOURCE_ROOT`, with paths relative to it. `SOURCE_ROOT` is normalised first (`./inner`, `inner/` and `inner` are all `inner`), and `<SCOPE>` entries lose that prefix. In `_implement-pipeline.md`, `<checkpoint>` means `$SOURCE_CHECKPOINT` for product files; `new-exports.py`, `ratchet.py`, `comment_lint.py` and `task-review.py` already run git in the source root.

## Clean Start

`git -C $SOURCE_ROOT status --porcelain --untracked-files=all` prints nothing (ignored files do not count). Otherwise stop: "The source repository has uncommitted changes: [files]. Commit or stash them, then run the command again." Autonomous mode: STOP 5, as `_implement-pipeline.md` → **Clean start** says: `blockers: STOP 5 (source repo not clean: <files>)`.

## Checkpoint

No commit. For the WIP marker's `## Source Repo Checkpoint`: `Commit:` is `git -C $SOURCE_ROOT rev-parse HEAD` (this hash is `$SOURCE_CHECKPOINT`), `Branch:` is `git -C $SOURCE_ROOT branch --show-current`, then the line `Clean start: yes`. The source base for a squash or a rollback is `$SOURCE_CHECKPOINT`. A marker without `Clean start: yes` (written before 1.67.0; its checkpoint is a `[WIP] checkpoint` commit) uses the empty-checkpoint test of `_implement-pipeline.md` → "Checkpoint", with `git -C $SOURCE_ROOT`.

## WIP Commit

With every workspace `[WIP]` commit of the run, with the same message. First `git -C $SOURCE_ROOT status --porcelain --untracked-files=all`: a line ending in `/` or `/"` is a new nested repository (with that flag git lists a directory only for one). When there is such a line, stage nothing: it is a failed "Verify" check (item 6, "Isolation") at whatever step runs this commit; run `_implement-pipeline.md` → "Verify"'s self-repair loop on it, then this commit again. Otherwise `git -C $SOURCE_ROOT add -A && (git -C $SOURCE_ROOT diff --cached --quiet || git -C $SOURCE_ROOT commit -q -m "<message>")`. When nothing changed, nothing is committed. Run the `add -A` command as one command, as written: the `diff --cached --quiet ||` guard keeps a step with no source change from failing.

## Scope

The files the run changed: `git -C $SOURCE_ROOT diff --name-only -M $SOURCE_CHECKPOINT HEAD`, after the step's "WIP Commit" (everything since the clean start is the run's), matched against `<SCOPE>` as "Source Root" says. A revert runs here with `git -C $SOURCE_ROOT` and is committed with "WIP Commit".

## Isolation

Verify the run created no Claude artifacts inside the Source Root. Among the files it added (`git -C $SOURCE_ROOT diff --name-only --no-renames --diff-filter=A $SOURCE_CHECKPOINT HEAD`), look at the root of the repository, not in its folders (`src/research/` is product code), for: `.claude/`, `specs/`, `docs/overview.md`, `docs/architecture.md`, any other `.md` under `docs/` with the header of `_project-docs.md` (`**Covers**:`), `constitution.md`, `CLAUDE.md`, `bugs/`, `research/`, `.mcp.json`, and any new nested `.git/` ("WIP Commit" checks for one before it stages). Any of them is a verification failure. Exception: a `bugs/` or `research/` folder the client already had at the checkpoint (`git -C $SOURCE_ROOT cat-file -e $SOURCE_CHECKPOINT:<folder>`) is the client's, new files in it included. The client's own files are never removed.

## Rollback

`git -C $SOURCE_ROOT stash push --include-untracked -m "forge rollback <date>"` (skip when nothing is uncommitted; name the stash in the report), then `git -C $SOURCE_ROOT reset --hard <base> && git -C $SOURCE_ROOT clean -fd`. `clean` without `-x` keeps ignored files and nested repositories. A marker without `Clean start: yes`: the stash, then `reset --hard <base>` only.

## Resume

A marker with `Clean start: yes`: skip this check when its phase is 8 (the squash) and the source HEAD equals the base. Otherwise list the uncommitted source files outside `## Files Being Modified` (`git -C $SOURCE_ROOT status --porcelain --untracked-files=all`); at `/frg:fix` phases 7 and 7.5, test files and the files the doc step touched are the run's own too. None: resume. Some: interactive, show them and ask whether they belong to this run (resume; the next "WIP Commit" takes them), or are someone else's (stop, so the user commits or stashes them); autonomous mode: STOP 5, `blockers: STOP 5 (source repo changed during the run: <files>)`.

## Squash

Run by `/frg:fix` (a bug or a direct change, 8.1.1) and `/frg:finalize` (Phase 3). `/frg:implement` and a change spec leave the source `[WIP]` commits for `/frg:finalize`. The caller gives the base (`/frg:fix`: the source base, "Checkpoint"; `/frg:finalize`: the source squash base of its Phase 1) and where the description comes from.
1. Pushed already: `git -C $SOURCE_ROOT rev-list --count <base>..HEAD --not --remotes` is lower than `git -C $SOURCE_ROOT rev-list --count <base>..HEAD` (some of the commits are on a remote branch, as last fetched): skip the squash and warn the user. No remote, or a branch with no upstream: the counts are equal, nothing was pushed.
2. No source change since the base (`git -C $SOURCE_ROOT diff --quiet <base>`: the working tree and index against the base, so a squash interrupted between its `reset --soft` and its commit still finds the change and commits it on resume): run only `git -C $SOURCE_ROOT reset --soft <base>` (it drops empty commits; with none after the base it changes nothing) and stop here.
3. Ticket ID: the first `[A-Z][A-Z0-9]+-[0-9]+` in the source branch name, else in the name of the feature's `specs/` directory (`/frg:fix`: of the bug's **Feature**, when it has one). A `GH-<n>` is written `#<n>`. None: ask for it; autonomous mode, or the user has none: the message is the description alone, without brackets.
4. The description, without spec paths or Forge ids (`AC-3`, `spec 007`): the source repo cannot resolve them.
5. Present: `Proposed source commit: [AAA-123] - Description. Confirm or edit:`
   **Autonomous mode** (`_autonomous-mode.md`, point `commit`): use the proposed message.
6. On confirmation: `git -C $SOURCE_ROOT reset --soft <base> && (git -C $SOURCE_ROOT diff --cached --quiet || git -C $SOURCE_ROOT commit -m "<confirmed message>")`.

No `Co-Authored-By`. No AI traces. No conventional commit prefixes.

## Rebase

Run by the conductor at its rebase points, after the wrapper branch. `<ref>`: the first that resolves in the source repository: the binding's `sourceIntegrationRef`, its `integrationRef`, `origin/[DEFAULT_BRANCH]`.
1. `git -C $SOURCE_ROOT status --porcelain` prints nothing; otherwise tell the user what is uncommitted and wait. `git -C $SOURCE_ROOT fetch <PUSH_REMOTE>`.
2. `<ref>` has nothing the branch lacks (`git -C $SOURCE_ROOT rev-list --count HEAD..<ref>` is 0): done.
3. The branch is on a remote (`git -C $SOURCE_ROOT branch -r --contains HEAD` prints anything) and HEAD is not an ancestor of `<ref>`: do not rebase; add an open item "the client branch is pushed and behind `<ref>`".
4. HEAD is an ancestor of `<ref>` (nothing of this feature yet): `git -C $SOURCE_ROOT merge -q --ff-only <ref>`. Otherwise `git -C $SOURCE_ROOT rebase -q <ref>`; a conflict: `git -C $SOURCE_ROOT rebase --abort`, then a **rebase** runner whose Inputs say "source repository", with the branch and `<ref>`.
5. Before the `plan` runner, when the binding sets `ratchets`: `python3 scripts/forge/ratchet.py rebase`, and commit a changed baseline file by path (`[WIP] Ratchet baselines: rebase`). Its `RAISED` lines came with other people's merges: hand them to the plan runner. Exit 2 because the branch already has commits: keep the baselines and go on; another reason: show it to the user.

## Pull Request

`MERGE_MODE` `pr` in wrapper mode. Agents never push the source repository or open a pull request from it; the push guard refuses both.
- The wrapper repository has the remote `<PUSH_REMOTE>`: ask and open its pull request as in standalone mode. No such remote: skip that part.
- In the same message tell the user the source repository's branch and squash commit (`git -C $SOURCE_ROOT log -1 --format='%h %s'`) to push. There is no review after the pull request: the client's code is not in it.
