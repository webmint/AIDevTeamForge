---
disable-model-invocation: true
user-invocable: false
---
# The Independent Review of a Finished Feature

Read by the `/frg:conduct` conductor at the point its "Merge" section names, and for a check in the running app; by `/frg:light` at its end ("On the Light Path"). `/frg:review-pr` runs in a separate session that did not see the work, in a temporary tree without the feature's spec, plan and run reports. Once per spec, unless the user asks for another ("Another Review"): fixes and a PR update do not repeat it.

| | Before the push | After the pull request |
|---|---|---|
| When | `REVIEW_BEFORE_PUSH` is not `off` (missing = `on`), in every setup: after the closing runner, before the user is told to push or merge or asked about the pull request, and before one opens unasked | Only with `REVIEW_BEFORE_PUSH` `off` and `REVIEW_PR_AFTER_OPEN` `on` (missing = `off`), standalone with `MERGE_MODE` `pr`: after the **pr-open** runner returned the URL |
| `<change>` | `<base>...<branch>`: local commits, read from git alone | `<N>`, the PR number |
| `<start>`, the tree's commit | The one the spec branch started from | `<PUSH_REMOTE>/<DEFAULT_BRANCH>` |
| Then | "Merge", its next line | The CI watch |

Never both for one feature: its fixes cost no CI run before the push. One exception, standalone with `MERGE_MODE` `pr`: `REVIEW_PR_AFTER_OPEN` written as `off` while `REVIEW_BEFORE_PUSH` is not: no review, because there that key switched it off before 1.83.0. Tell the user so in one line, and that the review before the push runs once the key is taken out.

## 1. Prepare

`<feature>` is the feature directory's name, `<repo>` the basename of `git rev-parse --show-toplevel`, `<dir>` `${TMPDIR:-/tmp}/forge-review-pr-<repo>-<feature>` (`spec-cost.py` finds the session by this name), `<project>` the project's own place in that tree: `<dir>/` and what `git rev-parse --show-prefix` prints at the project root, without the `/` at the end (it prints nothing where the project is the whole repository: `<dir>`), `<report>` `$(git rev-parse --path-format=absolute --git-common-dir)/forge/review-pr/<feature>.md` (outside every work tree, never committed). Resolve them and `SOURCE_ROOT` once and put the literal values into every later command, never a `$(…)` or `${TMPDIR…}` expression. Then `mkdir -p "<report folder>"`.

**The range** (before the push):
- `<start>` is the `base:` of the workspace in `python3 scripts/forge/wip-commits.py status --feature specs/<feature>`. It prints `problem:` lines and no `base:` (a base given at the squash, a commit of the user's, a staged file): `<start>` is the parent of the oldest commit in `git log --format=%h -- specs/<feature>`, not a base that those lines propose for a squash.
- Standalone: `<base>` is `<start>`, `<branch>` the spec branch.
- Wrapper mode: `<branch>` is the branch checked out in the source repository. The closing runner's `artifacts:` names the source's squash commit: `<base>` is its parent (`git -C "$SOURCE_ROOT" rev-parse <sha>^`). It left pushed commits unsquashed: `<base>` is the source's `base:` of that status. `source unchanged`: there is no code to review: say so in one line and go on. None of these there (that closing found its squash done): `<base>` is the source's `base:` of that status.

**The request** (before the push): the user's words and answers, the agreed business rules and the documents that the review reads as they were before the change; never the spec's or the plan's reasons.
```bash
python3 scripts/forge/review-request.py specs/<feature> --base <start> > "<report folder>/<feature>-request.md"
```
It exits 1: do what its line says and run it again. There is no request anywhere: go on with what it printed.

**The tree**; the first three lines clear what an earlier run left:
```bash
(cd "<project>" && python3 scripts/forge/pr-tree.py remove --all) 2>/dev/null
git -C "$SOURCE_ROOT" worktree remove --force "<project>/$SOURCE_ROOT" 2>/dev/null   # wrapper mode
git worktree remove --force "<dir>" 2>/dev/null; rm -rf "<dir>"
rm -f "<report folder>/<feature>-fixes.txt"   # the first review only, never "Another Review"
git fetch <PUSH_REMOTE>   # after the pull request
git worktree add --force --detach "<dir>" <start>
git -C "$SOURCE_ROOT" worktree add --force --detach "<project>/$SOURCE_ROOT" <base>   # wrapper mode
```
`<project>` lacks `.claude/commands/frg/review-pr.md` or `.claude/project-config.json`, or, before the push, its `_review-pr-config.md` has no "A Local Range" (`<start>` is older than this Forge version), or `<project>` is not `<dir>` and `grep -q 'project: <dir>' "<project>/scripts/forge/pr-tree.py"` fails (that version leaves the author's records in the reviewers' checkout): no review; tell the user in one line, clear the tree and go on. It lacks only `_review-pr-verdict.md`: the review runs by the rules of that older version; tell the user so in one line, and no Bugs section is then no gap.

## 2. Start the Review Session

Write **Current**: `specs/<feature> — review-pr running (<change>, report <report>)`, with the run kind and the resume command. Then in the background (the Bash tool's background mode; its completion notification wakes the conductor):
```bash
cd "<project>" && FORGE_CONDUCTOR=0 CLAUDE_CODE_DISABLE_AUTO_MEMORY=1 claude -p "/frg:review-pr <change>" --permission-mode auto --permission-prompts none \
  --model sonnet --disallowedTools "Edit Write NotebookEdit" < "<report folder>/<feature>-request.md" > "<report>" 2>&1
```
- After the pull request: `< /dev/null`.
- `--model sonnet`: this session directs the review and prints it; its agents keep their own models, and those that need a stronger one are started with it. An agent file without `model:`, or with `inherit`, runs on the session's model, and without a code-reviewer the session does that pass itself. So leave the option out when `<project>/.claude/agents/code-reviewer.md` is missing, or `grep -H '^model:' <project>/.claude/agents/*.md` shows no line, or `inherit`, for a `code-reviewer`, `security-reviewer`, `performance-analyst` or `qa-engineer` that exists.
- `auto` lets the classifier allow the review's read commands, `gh` included. Where auto mode is not available (the session ends at once saying so), start it once with `--permission-mode dontAsk` and `--allowedTools "Read,Grep,Glob,Agent,Skill,Bash(git *),Bash(python3 scripts/forge/*)"` (comma-separated: a space splits a rule) instead: `Agent`, `Skill` and `git` are also what the bug pass needs; `dontAsk` denies `gh` whatever the rule (Claude Code 2.1.351), so the review reads a pull request through the git refs it fetches, and a denied PR or issue command is a gap to report (step 3). A project whose PR or tracker commands use an MCP server adds `mcp__<server>__*`.
- `FORGE_CONDUCTOR=0` keeps the conductor note out of that session: it reviews, it never conducts. `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`: all worktrees of a repository share Claude Code's own memory, and it may hold notes on this feature.
- Print mode cannot ask for permissions: what the mode does not allow is denied, and a denial does not fail the review, it shrinks it. Never `bypassPermissions`, and never rerun with wider permissions.
- Read-only rests on `/frg:review-pr`'s own rule (no edits, no commits, no comments on the PR) and on step 3's clean check; denying the edit tools only narrows it.
- After the pull request the conductor meanwhile watches the checks ("Merge"); a red check waits for this review.

## 3. When It Exits

1. `git -C "<dir>" status --porcelain` is empty (wrapper mode: also in `<project>/$SOURCE_ROOT`): clear the tree with the first three lines of step 1. Not empty: keep it and name it to the user (the review wrote where it must not).
2. Read the report's verdict and its findings sections. Check it is whole: a verdict line, every agent's section filled, Bugs too, and, with `ISSUE_TRACKER` neither empty nor `none`, the issue read, from the tracker or in the request (before the push: or no ticket named). A report that says "no code changed" is whole without the sections. A gap (a missing section, no verdict, a non-zero exit, or a "Not reviewed" line that names a denied or blocked command, a skipped agent, a bug pass or a verification that did not run, or a configured command it could not run): tell the user each gap in one line with the report path; never call such a report whole. Never retried automatically.
3. **No finding** (Pre-existing ones do not count): one line with the report path; go on. Before the push with a gap: ask as in step 4, with the choices: go on / run the review again.
4. **Findings.** One that the code refutes is shown with the `file:line` that refutes it and, before the push, gets its line in `accepted.md` ("Leave"); only the others are asked about. The conductor reads no source: there the fix run finds that out. No others: go on as in step 3. Asked with `PR_APPROVAL` `auto` too. Write **Current** `awaiting user at review-pr (report <report>)` ("Task and Roadmap Runs"), tell the user the report path and each finding by severity in one line, in words, a blocking one with the fact that would lift the block, and ask: fix all / fix the ones the user names / leave as is, before the push with the reason. What stands under "Pre-existing" is shown apart, after the others, as older defects; it is not offered for the fix and gets no line under "Leave". A roadmap run does not ask: it parks the spec at that point and goes on with the next item. The resume, a task run, asks.

**Fix**: one `fix` runner for all the chosen findings on the current branch, after the pre-wave check: `fix <report>`, then one line per finding, `<severity> <location>: <one line>` (`/frg:conduct` → "Runner Outcomes": what `not started` and `ask` mean; `not fixed` never parks here, the finding is left by `the fix run`, "Leave"). **Current** is `fixing review-pr findings (<change>, report <report>, from <from>): <those not fixed yet>; left: <the others, each with who left it and why>`, written before the first fix, `<from>` being the commit HEAD is at then (wrapper mode: the source repository's), updated from each runner's outcomes and kept until the runner below has returned. An outcome `not true` is left by `the fix run`, with the code that shows it as the reason. When all are in, note the range of the fixes, before the runner below rewrites or merges anything: `mkdir -p "<report folder>"`, `git log -1 --format='<from>...%H' >> "<report folder>/<feature>-fixes.txt"` (wrapper mode: `git -C "$SOURCE_ROOT"`), `sort -u -o "<report folder>/<feature>-fixes.txt" "<report folder>/<feature>-fixes.txt"`. Then:
- Before the push: a fresh **closing** runner makes one commit per repository again. Its Inputs add: "The branch was finalized before and got fixes since, which documented themselves: skip `/frg:finalize` Phase 2. First run the checks `/frg:verify` ran, through gate.sh; a failure is `blocked`. Give every `wip-commits.py` `status` and `squash` the option `--again`, in wrapper mode also `--source-base <base>`, and the source commit the message it had (`git -C "$SOURCE_ROOT" log -1 --format=%B <the source's squash commit>`). Before the squash, write to `specs/<feature>/reviews/accepted.md` and commit it as `[WIP] Docs: <feature> — accepted`: <the lines of "Leave">."
- That runner stops at a commit Forge did not make: ask the user with the choices its lines name and no other, each with what happens to their commit. A fresh closing runner gets the option of the answer in place of that repository's `--base` or `--source-base`. When their commits stay, its Inputs also add: "Never amend, move or recreate a commit of the user's. A squash that is left gets a message of its own: what the fixes corrected. `none` or `nothing to squash` in this repository means it is done: go on at `/frg:finalize` Phase 3.5. The workspace's HEAD is the user's commit: commit your run report as `docs: <feature> — run report`."
- After the pull request: one PR update runner (`_autonomous-mode.md` → "Pull Requests" → "Update"), which also takes the CI fixes that waited; with only an answer to an `ask` line left to record, that runner updates nothing: `_serious-defect.md` → "The Answer".

**Leave**: after the pull request, nothing. Before the push, `reviews/accepted.md` gets one line per finding left: `- /frg:review-pr <date>: <severity> <location>: <one line>. Left by <who>: <why>`.
- `the user`: only a finding the user chose to leave; no reason: "no reason given". Info and Low ones get no line.
- Refuted by the code: the `not true` line of `_fix-findings.md` → "Outcomes in the Records", its `<id>` the severity and location; no Open item.
- `the fix run` or `the conductor`: a finding the user wanted fixed and that was not, whatever its severity. It is also an Open item of the ledger, and the message of "Merge" names it with the reason and says that it is not fixed.

When nothing is fixed, the conductor writes the lines itself: `git add` of that file, then `git commit -q --amend --no-edit` when HEAD is the closing runner's squash commit and on no remote (`git branch -r --contains HEAD` is empty), otherwise a commit of its own.

Then **Current** goes on: before the push with "Merge", after the pull request `none`: the task run ends.

## Another Review

Asked for after fixes, it reads the fixes, not the whole change again, as a local range, also when the pull request is open. The steps above with these differences:
- `<change>` is the line of `<report folder>/<feature>-fixes.txt`, `<from>...<last fix commit>`: `<from>` the commit before the first fix. Never the branch: the closing runner squashed the fixes into the feature's commit, and an update may have merged the default branch into it. `<start>` stays that of the first review; `<report>` ends in `-2.md`.
- The request file ends with: "Only this range is under review: fixes made after an earlier review. Check that each does what it says and breaks nothing: the callers of what it changes, and what it calls. Code it leaves as it is is no finding."
- The whole change is read again when the file has several lines or none, when the fixes change a public contract, what is stored or who has access, or when the user asks for that: say which in one line.

What it finds is shown as in step 4, with a recommendation: fix what a user would notice, what touches data or access, and a test that cannot fail; the rest goes to the Open items. Never offer a third review yourself.

## On the Light Path

The same review, by the same keys. What differs:
- **No conductor and no runners**: you do their steps. Before the push it runs after the squash; after the pull request there is a CI watch only when the user asks for one.
- **Current** and "Parked": there is no ledger. Nothing is written before the review; after a break `<report>` and "Resume" say where it stands, and findings without an outcome under the plan's Findings are still to be asked.
- **Findings**: open the code of each one before step 4 shows it.
- **Fix**: in this session, by `/frg:light` → "After every change from here on". Before the push then `wip-commits.py squash workspace --feature specs/<feature> --again` (wrapper mode: the source too, as the closing runner's Inputs say); after the pull request "Update". `from <from>` stands under the plan's Findings before the first fix, the line in `<feature>-fixes.txt` before the squash or "Update". The outcomes go under the plan's Findings and, for those left or refuted, into `reviews/accepted.md`, before that commit.

## A Check in the Running App

A criterion left to a person waited for the user (a sign-in, a running server, "you check it"). The `verify` runner does the check, resumed with `SendMessage`, else fresh, with the user's words. Once the closing runner has started, the check waits until no other runner works in the tree, changes no file, and its prompt adds "after the closing" and drops the `Write the full report` sentence. Passed: take it off the ledger's Open items, tell the user, and tell the next runner that opens a pull request to leave its line out of the body (a copy of the body file outside the tree). Failed after the closing: write that on its Open item, then:

## A Failed Check

The user asked for the check, so it is fixed without a question:
1. A review that still runs, and its findings question, end first: the last runner of "Fix" then takes both.
2. Each failed criterion is a chosen finding of step 3's "Fix", its line `Critical <AC-N>: <expected; observed>`, and **Current** says `failed check` in place of the report. When no pull request is open yet, "Before the push" applies.
3. Before the last runner of "Fix", the `verify` runner checks the criterion again, as after the closing. If it fails again, the finding is left by `the fix run` ("Leave"), also after the pull request: the message that names the updated or new pull request, or that of "Merge", says that it is not fixed.

A review that has not run yet starts after that at its usual point: it is still the first one.

In an orchestrator's worker session the same steps run inside the worker; the findings question reaches the user the way the worker's role file relays any Forge question.

## Resume

By what **Current** or the "Parked" row says (in wrapper mode the commits of `<change>` are the source repository's):
- `review-pr running`: `pgrep -f 'frg:review-p[r] <change>"? --'` prints a process: the session outlived the conductor; wait for it. None, the report is whole and its `@` commit is the head of `<branch>` (after the pull request: of the PR's branch; for "Another Review" the commit on the right of the range): step 3. Otherwise step 1.
- `awaiting user at review-pr`: the question of step 3, from the report.
- `awaiting user at pr`: the review is over; "Merge", its next lines.
- `fixing review-pr findings`: the pre-wave check, then one runner for the findings that have no outcome in a `runs/fix-<n>.md` of this round, for a `failed check` the check again, then the runner after them. The reviewed commit is no longer the head: that is no reason for a second review.
