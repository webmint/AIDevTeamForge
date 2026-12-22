# /frg:review-pr — Strict Review of a Pull Request Without a Spec

Review of a pull request (merge request) from the outside, judged without a spec: for a PR that never went through the spec cycle, and as the independent look `/frg:conduct` starts after it opens a PR (a separate session off the PR branch, `_review-after-pr.md`). It is stricter than `/frg:review`: nothing in the diff gets the benefit of the doubt, and the **code-reviewer** adds a constitution and architecture pass.

Read-only: no edits, no commits, no comments on the PR; the only writes are the fetched refs, deleted before it ends. The report is printed in chat, never written to `specs/` (there is no spec); save it only when the user asks. It runs only the PR and issue commands `.claude/project-config.json` configures and the tools they name, and never falls back to a host or tracker the project did not configure.

## Usage
```
/frg:review-pr <PR number | PR URL | issue key>
```

## Arguments
- `$ARGUMENTS` — one of:
  - a PR number (`42`);
  - a PR URL of this project's repository: its last numeric path segment is the PR number (`…/pull/42`, `…/merge_requests/42`);
  - an issue key: the whole argument matches `ISSUE_KEY_PATTERN` (`ABC-123`, or `#123` for GitHub Issues); resolved to a PR with `PR_SEARCH_COMMAND`.
  - Empty, or anything else: ask the user for the PR number.

## Configuration

All keys live in `.claude/project-config.json` and are set by `/frg:setup-wizard` (Question 10) or by hand. A missing key, `""` and `"N/A"` all mean the default.

| Key | Meaning | Default |
|-----|---------|---------|
| `PR_VIEW_COMMAND` | Prints the PR's title, description, author, head branch, base branch, URL and head commit. `<N>` = PR number | — (required) |
| `PR_DIFF_COMMAND` | Prints the PR's diff, read when the head cannot be fetched. `<N>` = PR number | — (required) |
| `PR_SEARCH_COMMAND` | Lists the PRs that name an issue key, with number and title. `<KEY>` = the key | none: an issue-key argument is not supported |
| `PR_HEAD_REF` | Remote ref that holds the PR's head commit. `<N>` = PR number; `<HEAD>` = the head branch name from the view output, for a host without PR refs (`refs/heads/<HEAD>`, same-repository PRs only) | none: agents review the diff only |
| `PR_REMOTE` | Remote that holds the PRs and their base branches (`upstream` in a fork workflow) | `PUSH_REMOTE`, else `origin` |
| `ISSUE_TRACKER` | `jira`, `github` or `none` | `none` |
| `ISSUE_KEY_PATTERN` | Extended regex of an issue key | `[A-Z][A-Z0-9]+-[0-9]+` (jira), `#[0-9]+` (github), none (`none`) |
| `JIRA_MCP_SERVER` | Name of the MCP server that serves Jira, as in its tool names `mcp__<server>__…` | `atlassian` |
| `JIRA_SITE` | Jira site host (`acme.atlassian.net`) or cloudId, for a server that needs one | the only site the server can access |

Presets the wizard offers (any host works with its own commands):

| Host | `PR_VIEW_COMMAND` | `PR_DIFF_COMMAND` | `PR_SEARCH_COMMAND` | `PR_HEAD_REF` |
|------|-------------------|-------------------|---------------------|---------------|
| GitHub (`gh`) | `gh pr view <N> --json number,title,body,author,headRefName,headRefOid,baseRefName,url,closingIssuesReferences` | `gh pr diff <N>` | `gh pr list --search "<KEY> in:title" --state all --json number,title,url` (with GitHub Issues: `in:title,body`) | `pull/<N>/head` |
| GitLab (`glab`) | `glab mr view <N> --output json` | `glab mr diff <N>` | `glab mr list --search "<KEY>" --all` | `merge-requests/<N>/head` |

## Output Discipline
- The report only: no preamble, narration, praise or hedging. "None" where a section has no findings.
- PHASE 6's format exactly. Every finding: severity, `file:line`, the defect, a concrete fix. An "Open questions" item is not a finding: no severity, no fix.

## PHASE 1: Load Context

**Source Root**: Read `.claude/project-config.json` for `SOURCE_ROOT`. When it is not `.` (wrapper mode), run every git, PR and issue command inside that directory (the `scripts/forge` scripts run from the project root and find it themselves) and tell the agents that changed paths are relative to it.

**Cleanup on every stop**: once step 5 has created refs under `refs/forge/review-pr/`, delete them (`git update-ref -d <ref>`) before any later stop, as PHASE 6 does.

**A session that cannot ask** (print mode): where a step asks the user, stop with the question when it is about the PR number; otherwise continue without the answer and say so under "Not reviewed".

1. **Commands**: when `PR_VIEW_COMMAND` or `PR_DIFF_COMMAND` is unset, stop: "⛔ /frg:review-pr needs `PR_VIEW_COMMAND` and `PR_DIFF_COMMAND` in `.claude/project-config.json` (re-run `/frg:setup-wizard` or set them by hand; presets are in `.claude/commands/frg/review-pr.md`)."
2. **Constitution**: the agents read it; here only the guard. When `constitution.md` contains `to populate_`, stop: "⛔ constitution.md has not been populated yet. Run `/frg:constitute` before using `/frg:review-pr`."
3. **Resolve the PR number** from `$ARGUMENTS`:
   - A number or a URL: use the number.
   - An issue key: when `PR_SEARCH_COMMAND` is unset, ask for the PR number. Otherwise run it with `<KEY>` replaced by the key (never by other text of the argument). One PR: use it. Several: list them and ask which one. None: say so and stop. It cannot run: ask for the PR number. Never guess a number.
4. **Load the PR**: run `PR_VIEW_COMMAND` with `<N>` replaced. Take the title, description, author, head branch, base branch, URL and head commit.
   - No author in the output: the author is unknown; say so under "Not reviewed", with the remedy when `PR_VIEW_COMMAND` does not ask for it (add `author`; the presets above). Never infer the author from the issue's assignee, a commenter or a commit.
   - A URL argument: when the view's URL is not the argument's URL (host and path up to the number), stop: the URL belongs to another repository, and the commands review this project's repository only.
   - The host answers that there is no such PR: stop and say so.
   - The command cannot run (denied by the session's permissions, not installed, no network): the base branch is `DEFAULT_BRANCH` (wrapper mode: the branch of the quality profile's `sourceIntegrationRef`, when set), the title, description, author, URL and head commit are unknown; say so, and that the base is assumed, under "Not reviewed" and go on with step 5.
5. **Fetch the PR head** (when `PR_HEAD_REF` is set; `<remote>` = `PR_REMOTE`). When `PR_HEAD_REF` contains `<HEAD>`, replace it with the head branch name read from the view output. The name is text the PR author chose: use it only when it matches `^[A-Za-z0-9._/-]+$` and `git check-ref-format "refs/heads/<name>"` succeeds, and pass the refspec single-quoted. No head branch known, or a name that fails either check: do not fetch; treat it as a failed fetch and give the reason under "Not reviewed".
   ```
   git fetch <remote> +<PR_HEAD_REF>:refs/forge/review-pr/<N> +refs/heads/<base branch>:refs/forge/review-pr/<N>-base
   git merge-base refs/forge/review-pr/<N> refs/forge/review-pr/<N>-base
   ```
   - When `git rev-parse refs/forge/review-pr/<N>` is not the view's head commit (a short hash of at least 7 hex characters in the view matches as a prefix; a view without a head commit counts as a mismatch; mismatch: a push since the view, or a remote that is not the repository the PR commands read), treat it as a failed fetch. When step 4 had no view at all, review the fetched commit and say under "Not reviewed" that nothing confirms it is the PR's latest.
   - A failed fetch or an empty merge-base (shallow clone): delete the refs, continue with the diff only, and say so under "Not reviewed".
5a. **The diff and the changed files**, without Forge's own records (the `.md` files under `specs/`, `bugs/`, `research/`, `audits/`, `decompositions/`: the author's spec and reports are not evidence here; anything else in those folders is reviewed). Name each path left out under "Not reviewed". Nothing left: skip PHASES 2–5, say "no code changed", verdict `APPROVE`.
   - With the PR head: this session takes only the file list (`--name-only`) and `--stat`; the agents run the diff themselves, so a large pull request does not fill this context: `git diff <merge-base> refs/forge/review-pr/<N> -- . ':(exclude)specs/*.md' ':(exclude)bugs/*.md' ':(exclude)research/*.md' ':(exclude)audits/*.md' ':(exclude)decompositions/*.md'` (per path when it is too large for one output).
   - Without it: `PR_DIFF_COMMAND` with `<N>` replaced, skipping those records; the changed files are the paths in it. Too large for one output: re-run it piped through `sed -n '<a>,<b>p'` for consecutive line ranges; stop at what fits and list the remaining files under "Not reviewed". When this command cannot run either, stop: "⛔ The pull request cannot be read: neither its commands nor its git ref answered."
   - Never write the diff to a file and read it back: it is stale with the PR's next commit.
6. **Issue** (when `ISSUE_TRACKER` is not `none`):
   - Candidates, in order: the key from step 3; for `github`, the issues the view lists as closed by the PR (`closingIssuesReferences`) and `Closes|Fixes|Resolves #<n>` in the description; then every match of `ISSUE_KEY_PATTERN` in the title, the head branch name and the description. Try them in order: the first one the tracker returns is the issue. A key the tracker does not know (`SHA-256`, `UTF-8`) is skipped.
   - `jira`: use the tool of the `mcp__<JIRA_MCP_SERVER>__` server that reads one issue by key (on the Atlassian server: `getJiraIssue`). When that tool needs a cloudId, take it from `JIRA_SITE`, else from the server's list of accessible sites (one site: use it; several: ask which). When the server's tools are not available in this session, continue without the issue and say so under "Not reviewed".
   - `github`: `gh issue view <number> --json title,body`.
   - The tracker cannot be read, or step 4 had no view to take a key from: continue without the issue and say so under "Not reviewed"; that is no traceability finding.
   - The tracker answers and no candidate resolves: a **Warning** (missing traceability) in the Constitution & Architecture section. Never guess a key.
   - `ISSUE_TRACKER` is `none`: the PR description is the only statement of intent; no traceability finding.
6a. **Criteria list**:
   - When an issue resolved, also read its reporter (for `github`, the issue's author) and its comments with author and date: for `jira`, the server's tool that lists an issue's comments, or the issue read with its comments (Atlassian: `getJiraIssue` with `view: "evidence"`); for `github`, `gh issue view <number> --json title,body,author,comments`. No such tool or field (a Jira server may not return the reporter): say so under "Not reviewed". Without the reporter, no comment is a criterion: a comment that answers a point is one side of an open question, quoted with its author and date.
   - **Related issues**: read the same way its parent, its subtasks and the issues it links or its comments name, at most 5, those named in the text first; the rest go under "Not reviewed". Decisions about the issue often live there.
   - The criteria are the issue's summary and description, and the reporter's comments that answer or settle a point; from a related issue, only what settles a point of this one: its description, or a comment by its reporter or this issue's. Every other comment is context: never a criterion, and never by itself the ground of a finding.
   - A commenter is the PR's author only when the tracker name and the code-host name plainly agree (the same person's name, or the login inside the name).
   - A comment that describes an implementation (files, steps, tests, results): by the PR's author, a claim about this PR, checked against the code; by anyone else, another implementation, never the author's description and never a requirement.
   - A text marked provisional ("temporary", "pending", "until … is answered") is an open question, whoever wrote it.
   - When an issue resolved, the PR description is the author's claim to verify, never a criterion.
   - Write the criteria as a numbered list C1…Cn, each quoting its source (the issue key, then the description or a comment with its author and date). With no issue read (`none`, no candidate resolves, or the tracker could not be read), the list comes from the PR description; with neither, it is empty: say so under "Not reviewed", and the agents judge by the constitution and their checklists.
   - The agents' instruction on criteria: "A defect against a requirement needs a criterion from the list that the code contradicts. A point the criteria do not settle, criteria that disagree, or code that takes a side on an open question goes to a separate 'Open questions' list, with each side quoted (author, date) and what the code does. An AC id in a test title is not a defect."
7. Read `.claude/memory/MEMORY.md` for pitfalls in the touched areas.

PHASES 2–5 are independent: launch them together.

**Every agent gets** (facts only, `CLAUDE.md` → "Prompts for Agents"), besides what its phase names:
- the changed files (step 5a) and how to read the change. Without the PR head: the diff. With it: the command of step 5a that prints the diff, never the diff itself; a file with `git show refs/forge/review-pr/<N>:<path>`, a scoped diff with `git diff <merge-base> refs/forge/review-pr/<N> -- <paths>`. With or without the head, the working tree is not the PR: use it to search for existing patterns, never as the PR's version of a changed file, and run no script that reads the change from it;
- the criteria list and step 6a's instruction; when an issue resolved, the PR description too, labelled as the author's claim to verify;
- the MEMORY.md entries for its area;
- "The author's skill level is unknown: verify every claim against the file content, not against the diff's framing. A constitution violation is Critical; a PREFER line, a `[recommended]` rule or a stated guideline is advice, not a violation. Report only: change no file."

**A check that did not run** (`_Skipped …_`: an agent that is not installed, a checklist that is off or missing, a script without its input) is one line under "Not reviewed". A check that another agent covered (`_Covered by …_`) is the first line of its section.

## PHASE 2: Constitution & Architecture Review

`/frg:review` does not run this pass: there `/frg:implement` already enforced the constitution per task.

Launch the **code-reviewer** agent (when it does not exist, do the pass yourself: _Covered by the main session; no code-reviewer agent configured._). Give it:
1. The path `constitution.md`, to read whole.
2. The checklist `.claude/checklists/task-review.md`, when it exists and its `**Gate**:` line does not say `off`: report every failed item by its id.
3. With the PR head, the output of `python3 scripts/forge/comment_lint.py --base <merge-base> --head refs/forge/review-pr/<N>` (a `C` line is Critical, also with the checklist off); without it, the reviewer reads the added comments in the diff.
4. Instruction: "Run your whole checklist at maximum strictness. For architecture and patterns, search the rest of the repository (not only the changed files) for existing code that does the same or a structurally similar thing as anything this PR adds; find the PR's new exports in the diff. A new way of doing something the repository already has a pattern for is at least a Warning, even when the new code works and even in a small bug fix: a minimal-change framing does not excuse leaving the codebase less consistent. A hand-written type that overlaps a generated or shared type is Critical. A fix that reads a value from another field or source names each place that writes that source and what it writes there; a fix not checked that way says 'unverified'."

## PHASE 2.5: Comment and Document Truth

Needs the PR head; without it: _Skipped — comment and document truth: the PR head was not fetched._ This launch gets only what PHASE 4.7 names (its "Report only" line included), not the list above. Read `.claude/commands/frg/review.md` → PHASE 4.7 and run it (its own code-reviewer launch) with `python3 scripts/forge/comment-claims.py --base <merge-base> --head refs/forge/review-pr/<N>`. In its instruction, replace "The code in this checkout is the final code." with "The final code is the PR head: read it with `git show refs/forge/review-pr/<N>:<path>`, not from the checkout." Each false sentence is a **Warning** under Constitution & Architecture.

## PHASE 3: Security Review

Launch the **security-reviewer** agent with the path `constitution.md` (its security rules). No such agent: _Skipped — no security-reviewer agent configured._

## PHASE 4: Performance Review

Launch the **performance-analyst** agent with the scale questions of `/frg:review` PHASE 3 item 5, pasted verbatim from `.claude/commands/frg/review.md` (there is no Runtime section). No such agent: launch the **code-reviewer** with the same inputs and "Answer only the scale questions"; its `### Performance` findings fill the section (_Covered by the code reviewer; no performance-analyst agent configured._). Neither: _Skipped — no performance-analyst or code-reviewer agent configured._

## PHASE 5: Test Assessment

Launch the **qa-engineer** agent with the PR's test files and the checklist `.claude/checklists/test-lens.md`, when it exists and its `**Gate**:` line does not say `off`. It assesses coverage gaps, untested criteria and test strength (would each test fail if the change were broken), each with a severity (an untested criterion is at least a Warning), and counts coverage against the criteria list: a label in the PR's tests is the author's, not a criterion, and TL-05 does not apply (the author never had the list's ids). No such agent: _Skipped — no qa-engineer agent configured._

## PHASE 6: Report

Delete the refs step 5 created (`git update-ref -d refs/forge/review-pr/<N>` and `…/<N>-base`). A Suggestion counts as Info. Never lower another severity or soften the verdict: if you disagree with a rating, add a note under it. Then print:

```
PR #<N> — <title, or "title unknown"> — <issue key, "no issue", or "issue not read">
<URL, or "URL unknown"> @ <the reviewed commit, short> — by <author, or "unknown">

Code review: Critical <n> | Warning <n> | Info <n>
Security: Critical <n> | High <n> | Medium <n> | Info <n>
Performance: High <n> | Medium <n> | Low <n>
Tests: Critical <n> | Warning <n> | Info <n>

### Constitution & Architecture
- [Critical] file:line — <defect>. Fix: <concrete fix>.

### Security
- [High] file:line — <defect>. Fix: <concrete fix>.

### Performance
- [Medium] file:line — <defect>. Fix: <concrete fix>.

### Tests
Criteria covered: <n of m>.
- [Warning] file:line — <the gap or the weak test>. Fix: <the test to add or change>.

### Open questions
- <the point> — <each side quoted, with author and date>. The code: <what it does>.

### Not reviewed
- <files left out, a failed fetch, an issue that could not be read, each `_Skipped …_` line; "None">

Verdict: APPROVE | APPROVE WITH WARNINGS | REQUEST CHANGES | BLOCK — open questions: <n>
```

The Open questions section merges the agents' lists and step 6a's open questions, one item per point; `<n>` counts its items. Open questions do not count toward the verdict. An agent finding on an open point keeps its severity; add a note under it naming the open question.

- `BLOCK`: any Critical, in any section, or a High security finding (as `/frg:verify` treats it).
- `REQUEST CHANGES`: any other Warning, High or Medium finding that is cheap to fix before merge.
- `APPROVE WITH WARNINGS`: the remaining findings belong in follow-up issues; say why for each.
- `APPROVE`: no findings above Info / Low.

The review holds for the head commit in the header only: a new commit to the PR needs a new run.
