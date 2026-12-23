---
disable-model-invocation: true
user-invocable: false
---
# Source Repository Steps (Wrapper Mode)

Read by `/frg:fix` and `/frg:implement` at their start in wrapper mode (each `_implement-pipeline.md` step names the section it adds), by `/frg:finalize` ("Squash"), by `/frg:refresh-docs` (the message, "Squash" steps 3–5), by `_recovery.md` ("Resume"), by `/frg:review` ("Base Branch") and by `/frg:conduct` ("Rebase", "Pull Request"). Skip it when `SOURCE_ROOT` is `.` (standalone mode). The run starts with the source repository clean ("Clean Start"), so everything that changes in it until the squash is the run's: that is why "WIP Commit" stages everything (the exception `_autonomous-mode.md` → **Commits** names).

## Source Root

Git on product files runs in the source repository: `git -C "$SOURCE_ROOT"`, always quoted (the folder's name may hold a space), with paths relative to it. `SOURCE_ROOT` is normalised first (`./inner`, `inner/` and `inner` are all `inner`), and `<SCOPE>` entries lose that prefix. In `_implement-pipeline.md`, `<checkpoint>` means `$SOURCE_CHECKPOINT` for product files; `new-exports.py`, `ratchet.py`, `comment_lint.py` and `task-review.py` already run git in the source root.

## Clean Start

`git -C "$SOURCE_ROOT" status --porcelain --untracked-files=all` prints nothing (ignored files do not count). Otherwise stop: "The source repository has uncommitted changes: [files]. Commit or stash them, then run the command again." Autonomous mode: STOP 5, as `_implement-pipeline.md` → **Clean start** says: `blockers: STOP 5 (source repo not clean: <files>)`.

## Checkpoint

No commit. For the WIP marker's `## Source Repo Checkpoint`: `Commit:` is `git -C "$SOURCE_ROOT" rev-parse --verify HEAD` (this hash is `$SOURCE_CHECKPOINT`; it fails in a repository without a commit: ask the user to make the first one), `Branch:` is `git -C "$SOURCE_ROOT" branch --show-current`, then the line `Clean start: yes`.

## WIP Commit

With every workspace `[WIP]` commit of the run, with the same message. First `git -C "$SOURCE_ROOT" status --porcelain --untracked-files=all`: a line ending in `/` or `/"` is a new nested repository (with that flag git lists a directory only for one). When there is such a line, stage nothing: it is a failed "Verify" check (item 6, "Isolation") at whatever step runs this commit; run `_implement-pipeline.md` → "Verify"'s self-repair loop on it, then this commit again. Otherwise `git -C "$SOURCE_ROOT" add -A && (git -C "$SOURCE_ROOT" diff --cached --quiet || git -C "$SOURCE_ROOT" commit -q -m "<message>")`. When nothing changed, nothing is committed. Run the `add -A` command as one command, as written: the `diff --cached --quiet ||` guard keeps a step with no source change from failing.

A hook of the client's repository refuses the commit (a message format, a lint): show what it printed and stop with the marker in place; the files stay staged, and the step's commit is made again when the cause is gone. `--no-verify` only on the user's word, for the `[WIP]` commits of this run. Autonomous mode: STOP 4.

## Scope

The files the run changed: `git -C "$SOURCE_ROOT" diff --name-only -M $SOURCE_CHECKPOINT HEAD`, after the step's "WIP Commit" (everything since the clean start is the run's), matched against `<SCOPE>` as "Source Root" says. A revert runs here with `git -C "$SOURCE_ROOT"` and is committed with "WIP Commit".

## Isolation

Verify the run created no Claude artifacts inside the Source Root. Among the files it added (`git -C "$SOURCE_ROOT" diff --name-only --no-renames --diff-filter=A $SOURCE_CHECKPOINT HEAD`), look at the root of the repository, not in its folders (`src/research/` is product code), for: `.claude/`, `specs/`, `docs/overview.md`, `docs/architecture.md`, any other `.md` under `docs/` with the header of `_project-docs.md` (`**Covers**:`), `constitution.md`, `CLAUDE.md`, `bugs/`, `research/`, `.mcp.json`, and any new nested `.git/` ("WIP Commit" checks for one before it stages). Any of them is a verification failure. Exception: a folder of this list that the client already had at the checkpoint (`git -C "$SOURCE_ROOT" cat-file -e $SOURCE_CHECKPOINT:<folder>`) is the client's, new files in it included. The client's own files are never removed.

## Resume

A marker with `Clean start: yes`: skip this check when its phase is 8 (the squash) and the source HEAD equals the base. Otherwise list the uncommitted source files outside `## Files Being Modified` (`git -C "$SOURCE_ROOT" status --porcelain --untracked-files=all`); at `/frg:fix` phases 7 and 7.5, test files and the files the doc step touched are the run's own too. None: resume. Some: interactive, show them and ask whether they belong to this run (resume; the next "WIP Commit" takes them), or are someone else's (stop, so the user commits or stashes them); autonomous mode: STOP 5, `blockers: STOP 5 (source repo changed during the run: <files>)`.

## Squash

Run by `/frg:fix` (a bug or a direct change, 8.1.1) and `/frg:finalize` (Phase 3). `/frg:implement` and a change spec leave the source `[WIP]` commits for `/frg:finalize`. The caller gives `<range>` (`/frg:fix`: `--wip`; `/frg:finalize`: `--feature specs/<directory>`, with the `--source-base` of its Phase 1, if any) and where the description comes from.
1. `python3 scripts/forge/wip-commits.py squash source <range>` without a message, when no source file changed: it drops empty commits and is done. It answers `nothing to squash`: done. `pushed` (some of the commits are on a remote branch, as last fetched): they stay as they are; warn the user. It asks for `-m`: go on.
2. Exit 1 at any step: nothing was changed. Show its lines and stop; what they ask for (a base, whether a commit belongs to the work) is the user's to say. Exit 2 (git failed): the same, with its message; run again, it goes on where it stopped. Autonomous mode: STOP 5.
3. Ticket ID: the first `[A-Z][A-Z0-9]+-[0-9]+` in the source branch name, else in the name of the feature's `specs/` directory (`/frg:fix`: of the bug's **Feature**, when it has one). A `GH-<n>` is written `#<n>`. None: ask for it; autonomous mode, or the user has none: the message is the description alone, without brackets.
4. The description, without spec paths or Forge ids (`AC-3`, `spec 007`): the source repo cannot resolve them.
5. Present: `Proposed source commit: [AAA-123] - Description. Confirm or edit:`
   **Autonomous mode** (`_autonomous-mode.md`, point `commit`): use the proposed message.
6. On confirmation: `python3 scripts/forge/wip-commits.py squash source <range> -m "<confirmed message>"`. A commit that a hook of the client's repository refuses is undone, with the `[WIP]` commits back in place: show the hook's message and ask for a message it accepts (autonomous mode: STOP 4).

No `Co-Authored-By`. No AI traces. No conventional commit prefixes.

## Base Branch

The branch the source's feature branches start from: the binding's `sourceIntegrationRef`. When it is unset, the workspace's `integrationRef` and `DEFAULT_BRANCH` stand in for it, and the client may well work on another branch. Before the first use, with `<ref>` the first of `integrationRef`, `origin/[DEFAULT_BRANCH]` and `[DEFAULT_BRANCH]` that resolves in the source repository: it is right when no commit of `<ref>..HEAD` is on a remote (`git -C "$SOURCE_ROOT" rev-list --count <ref>..HEAD` equals the count with `--not --remotes` added). None resolves, or the counts differ: `git -C "$SOURCE_ROOT" symbolic-ref --short refs/remotes/origin/HEAD` names it; that fails: ask the user, with the branches of `git -C "$SOURCE_ROOT" branch -a` (autonomous mode: STOP 4). Write the answer into `sourceIntegrationRef` of `.claude/quality-profile.json` and commit that file alone, so it is asked once.

## Rebase

Run by the conductor at its rebase points, after the wrapper branch. `<ref>`: "Base Branch".
1. `git -C "$SOURCE_ROOT" status --porcelain` prints nothing; otherwise tell the user what is uncommitted and wait. `git -C "$SOURCE_ROOT" fetch <PUSH_REMOTE>`.
2. `<ref>` has nothing the branch lacks (`git -C "$SOURCE_ROOT" rev-list --count HEAD..<ref>` is 0): done.
3. Some of `<ref>..HEAD` is on a remote (the two counts of "Base Branch" differ): do not rebase; add an open item "the client branch is pushed and behind `<ref>`".
4. HEAD is an ancestor of `<ref>` (nothing of this feature yet): `git -C "$SOURCE_ROOT" merge -q --ff-only <ref>`. Otherwise `git -C "$SOURCE_ROOT" rebase -q <ref>`; a conflict: `git -C "$SOURCE_ROOT" rebase --abort`, then a **rebase** runner whose Inputs say "source repository", with the branch and `<ref>`.
5. Before the `plan` runner, when the binding sets `ratchets`: `python3 scripts/forge/ratchet.py rebase`, and commit a changed baseline file by path (`[WIP] Ratchet baselines: rebase`). Its `RAISED` lines came with other people's merges: hand them to the plan runner. Exit 2 because the branch already has commits: keep the baselines and go on; another reason: show it to the user.

## Pull Request

`MERGE_MODE` `pr` in wrapper mode. Agents never push the source repository or open a pull request from it; the push guard refuses both.
- The wrapper repository has the remote `<PUSH_REMOTE>`: ask and open its pull request as in standalone mode. No such remote: skip that part.
- In the same message tell the user the source repository's branch and squash commit (`git -C "$SOURCE_ROOT" log -1 --format='%h %s'`) to push. There is no review after the pull request: the client's code is not in it.
