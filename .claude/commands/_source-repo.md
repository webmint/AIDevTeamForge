---
disable-model-invocation: true
user-invocable: false
---
# Source Repository Steps (Wrapper Mode)

Read by `/frg:fix`, `/frg:implement` and `/frg:light` at their start in wrapper mode (each `_implement-pipeline.md` step names the section it adds), by `/frg:finalize` ("Squash"), by `/frg:refresh-docs` (the message, "Squash" steps 3–5), by `/frg:review` ("Base Branch") and by `/frg:conduct` ("Rebase", "Push"). Skip it when `SOURCE_ROOT` is `.` (standalone mode). The run starts with the source repository clean ("Clean Start"), so what changes in it until the squash is the run's, except the files the user claimed at a resume (`_recovery.md` 0.2): that is why "WIP Commit" stages everything else (the exception `_autonomous-mode.md` → **Commits** names).

## Source Root

Git on product files runs in the source repository: `git -C "$SOURCE_ROOT"`, always quoted (the folder's name may hold a space), with paths relative to it. `SOURCE_ROOT` is normalised first (`./inner`, `inner/` and `inner` are all `inner`), and `<SCOPE>` entries lose that prefix. In `_implement-pipeline.md`, `<checkpoint>` means `$SOURCE_CHECKPOINT` for product files; `new-exports.py`, `ratchet.py`, `comment_lint.py` and `task-review.py` already run git in the source root.

## Clean Start

`python3 scripts/forge/wip-commits.py clean` exits 0. Lines other than `none` are files the user claimed at an earlier resume: add them to the marker's `## Changed Before the Run`. Exit 1: stop: "The source repository has uncommitted changes: [files]. Commit or stash them, then run the command again." Autonomous mode: STOP 5, as `_implement-pipeline.md` → **Clean start** says: `blockers: STOP 5 (source repo not clean: <files>)`.

## Work Branch

After "Clean Start". `python3 scripts/forge/wip-commits.py branch --feature specs/<directory>` (`/frg:fix`: the option only with the bug's **Feature**) changes nothing and prints one answer:
- `make`: the code goes to a new branch, made with the command it prints and named by the pattern of the repository's branches (`git -C "$SOURCE_ROOT" branch -a`), else `<KEY>-<slug>`, without a ticket `<slug>`; no Forge number, no name that exists. It names the branch of the feature's earlier tasks: propose that one; without a message, stop with this line (autonomous mode: STOP 5).
- `stay`, `on`: the code goes to the branch that is checked out.

**Said**, whatever the answer, as one line in the message that asks for the approval anyway: "The code goes to branch <name>", with the facts printed, commits only counted. It is no question and no stop of its own; the user may name another branch. `/frg:implement` and autonomous mode have no such message: the same line in the report (a runner: also `branch <name>` in `artifacts:`).

**Done** after the yes, without such a message at once; always before the checkpoint and the first edit. What was agreed is written down first, in the light plan or the diagnosis, and not asked again. The user named another branch: a light plan's **Base** is then its HEAD, and the code that differs there is read again.

## Checkpoint

No commit. For the WIP marker's `## Source Repo Checkpoint`: `Commit:` is `git -C "$SOURCE_ROOT" rev-parse --verify HEAD` (this hash is `$SOURCE_CHECKPOINT`; it fails in a repository without a commit: ask the user to make the first one), `Branch:` is `git -C "$SOURCE_ROOT" branch --show-current`, then the line `Clean start: yes`.

## WIP Commit

With every workspace `[WIP]` commit of the run, with the same message. First `git -C "$SOURCE_ROOT" status --porcelain --untracked-files=all`: a line ending in `/` or `/"` is a new nested repository (with that flag git lists a directory only for one). When there is such a line, stage nothing: it is a failed "Verify" check (item 6, "Isolation") at whatever step runs this commit; run `_implement-pipeline.md` → "Verify"'s self-repair loop on it, then this commit again. Otherwise `python3 scripts/forge/wip-commits.py stage && (git -C "$SOURCE_ROOT" diff --cached --quiet || git -C "$SOURCE_ROOT" commit -q -m "<message>")`. When nothing changed, nothing is committed. `stage` leaves the user's files out; never `git add -A` instead. Run it as one command, as written: the `diff --cached --quiet ||` guard keeps a step with no source change from failing.

A hook of the client's repository refuses the commit (a message format, a lint): show what it printed and stop with the marker in place (`/frg:light` has none: its **Next** names this step); the files stay staged, and the step's commit is made again when the cause is gone. `--no-verify` only on the user's word, for the `[WIP]` commits of this run. Autonomous mode: STOP 4.

## Scope

The files the run changed: `git -C "$SOURCE_ROOT" diff --name-only -M $SOURCE_CHECKPOINT HEAD`, after the step's "WIP Commit" (what it commits is the run's), matched against `<SCOPE>` as "Source Root" says. A revert runs here with `git -C "$SOURCE_ROOT"` and is committed with "WIP Commit".

## Isolation

Verify the run created no Claude artifacts inside the Source Root. Among the files it added (`git -C "$SOURCE_ROOT" diff --name-only --no-renames --diff-filter=A $SOURCE_CHECKPOINT HEAD`), look at the root of the repository, not in its folders (`src/research/` is product code), for: `.claude/`, `specs/`, `docs/overview.md`, `docs/architecture.md`, any other `.md` under `docs/` with the header of `_project-docs.md` (`**Covers**:`), `constitution.md`, `CLAUDE.md`, `bugs/`, `research/`, `.mcp.json`, and any new nested `.git/` ("WIP Commit" checks for one before it stages). Any of them is a verification failure. Exception: a folder of this list that the client already had at the checkpoint (`git -C "$SOURCE_ROOT" cat-file -e $SOURCE_CHECKPOINT:<folder>`) is the client's, new files in it included. The client's own files are never removed.

## Squash

Run by `/frg:fix` (8.1.1), `/frg:finalize` (Phase 3) and `/frg:light` (as finalize). `/frg:implement` leaves the source `[WIP]` commits for `/frg:finalize`. The caller gives `<range>` (`/frg:fix`: `--wip`; `/frg:finalize`: `--feature specs/<directory>`, with the options of its Phase 1 (`--source-base`, `--again`), if any) and where the description comes from.
1. `python3 scripts/forge/wip-commits.py squash source <range>` without a message, when no source file changed: it drops empty commits and is done. It answers `nothing to squash`: done. `pushed` (some of the commits are on a remote branch, as last fetched): they stay as they are; warn the user. It asks for `-m`: go on.
2. Exit 1 at any step: nothing was changed. `cannot be closed yet`: do what its lines say, then run it again. Other `problem:` lines, alone or beside these: show them and stop; what they ask for (a base, whether a commit belongs to the work) is the user's to say. Exit 2 (git failed): the same, with its message; run again, it goes on where it stopped. Autonomous mode: STOP 5.
3. Ticket ID: the first `[A-Z][A-Z0-9]+-[0-9]+` in the name of the feature's `specs/` directory (`/frg:fix`: of the bug's **Feature**, when it has one), else in the source branch name (autonomous mode: only for a `/frg:fix` without a feature). A `GH-<n>` is written `#<n>`. None: ask for it; autonomous mode, or the user has none: the message is the description alone, without brackets.
4. The description, without spec paths or Forge ids (`AC-3`, `spec 007`): the source repo cannot resolve them.
5. Present: `Proposed source commit: [AAA-123] - Description. Confirm or edit:`
   **Autonomous mode** (`_autonomous-mode.md`, point `commit`): use the proposed message.
6. On confirmation: `python3 scripts/forge/wip-commits.py squash source <range> -m "<confirmed message>"`. A commit that a hook of the client's repository refuses is undone, with the `[WIP]` commits back in place: show the hook's message and ask for a message it accepts (autonomous mode: STOP 4).
7. Whatever the outcome, a closing runner adds to `artifacts:` the source's squash commit, `source <sha>`, or `source unchanged`; commits left unsquashed: `source not squashed`.

No `Co-Authored-By`. No AI traces. No conventional commit prefixes.

## Base Branch

The branch the source's feature branches start from: the binding's `sourceIntegrationRef`. When it is unset, the workspace's `integrationRef` and `DEFAULT_BRANCH` stand in for it, and the client may well work on another branch. Before the first use, with `<ref>` the first of `integrationRef`, `origin/[DEFAULT_BRANCH]` and `[DEFAULT_BRANCH]` that resolves in the source repository: it is right when no commit of `<ref>..HEAD` is on a remote (`git -C "$SOURCE_ROOT" rev-list --count <ref>..HEAD` equals the count with `--not --remotes` added). None resolves, or the counts differ: `git -C "$SOURCE_ROOT" symbolic-ref --short refs/remotes/origin/HEAD` names it; that fails: ask the user, with the branches of `git -C "$SOURCE_ROOT" branch -a` (autonomous mode: STOP 4). Write the answer into `sourceIntegrationRef` of `.claude/quality-profile.json` and commit that file alone, so it is asked once.

## Rebase

Run by the conductor at its rebase points, after the wrapper branch. `<ref>`: "Base Branch".
1. `python3 scripts/forge/wip-commits.py clean` exits 0 (the user's claimed files may stay); otherwise tell the user what is uncommitted and wait. `git -C "$SOURCE_ROOT" fetch <PUSH_REMOTE>`.
2. `<ref>` has nothing the branch lacks (`git -C "$SOURCE_ROOT" rev-list --count HEAD..<ref>` is 0): done.
3. Some of `<ref>..HEAD` is on a remote (the two counts of "Base Branch" differ): do not rebase; add an open item "the client branch is pushed and behind `<ref>`".
4. HEAD is an ancestor of `<ref>` (nothing of this feature yet): `git -C "$SOURCE_ROOT" merge -q --ff-only <ref>`. Otherwise `git -C "$SOURCE_ROOT" rebase -q --autostash <ref>`. Git says "applying autostash resulted in conflicts" (exit 0): stop; the user settles their edit in the named files, a copy is in `git -C "$SOURCE_ROOT" stash list`. A conflict: `git -C "$SOURCE_ROOT" rebase --abort`, then a **rebase** runner whose Inputs say "source repository", with the branch and `<ref>`.
5. Before the `plan` runner, when the binding sets `ratchets`: `python3 scripts/forge/ratchet.py rebase`, and commit a changed baseline file by path (`[WIP] Ratchet baselines: rebase`). Its `RAISED` lines came with other people's merges: hand them to the plan runner. Exit 2 because the branch already has commits: keep the baselines and go on; another reason: show it to the user.

## Push

Agents never push the source repository or open a pull request from it; the push guard refuses both. The independent review (`_review-after-pr.md`), when it is on, has ended before the user hears of the source's commit here.
- `MERGE_MODE` `pr`: the wrapper repository has the remote `<PUSH_REMOTE>`: its pull request goes as in standalone mode, `PR_APPROVAL` included. No such remote: skip that part.
- In the message that asks, reports the URL or says "merge it" (none of them: in one of its own), tell the user the source repository's commits that are on no remote (`git -C "$SOURCE_ROOT" log -20 --format='%h %s' HEAD --not --remotes`) and, as a line of its own, what to do, with the real names: "Next: push `<branch>` of `<SOURCE_ROOT>` to `<remote>`: `git -C <SOURCE_ROOT> push -u <remote> <branch>`". `<remote>`: the one the branch tracks, else `<PUSH_REMOTE>`, else the first of `git -C "$SOURCE_ROOT" remote`. The repository has no remote: "Next: merge `<branch>` of `<SOURCE_ROOT>` into `<its base branch>`". No such commit: no line. Whatever `MERGE_MODE` is, when `docs/` changed, add: "merge the wrapper's pull request after the client has merged the source branch; until then the documents describe code that the client's default branch does not have."
