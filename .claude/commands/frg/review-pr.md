# /frg:review-pr — Strict Review of a Pull Request Without a Spec

Ad-hoc review of a pull request (merge request) that never went through the spec cycle: no spec in `specs/`, no per-task code review, no constitution enforcement by `/frg:implement`. It launches the same agents as `/frg:review` plus a constitution and architecture pass by the **code-reviewer**, and it reviews more strictly than `/frg:review`: the author's skill level is unknown, so nothing in the diff gets the benefit of the doubt.

Not part of the workflow chain. `/frg:conduct` also starts it after it opens a pull request, in a separate session off the PR branch (`_review-after-pr.md`). Use `/frg:review` for a feature built with `/frg:specify` → `/frg:implement`.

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

All keys live in `.claude/project-config.json` and are set by `/frg:setup-wizard` (Question 11) or by hand. A missing key, `""` and `"N/A"` all mean the default.

| Key | Meaning | Default |
|-----|---------|---------|
| `PR_VIEW_COMMAND` | Prints the PR's title, description, author, head branch, base branch, URL and head commit. `<N>` = PR number | — (required) |
| `PR_DIFF_COMMAND` | Prints the PR's diff. `<N>` = PR number | — (required) |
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
- No preamble and no narration of steps: produce the report.
- No praise, no "overall looks good", no hedging. "None" where a section has no findings.
- Every finding: severity, `file:line`, the defect, a concrete fix. PHASE 6's format exactly.
- An "Open questions" item is not a finding: no severity, no fix, PHASE 6's item format.

## PHASE 1: Load Context

**Source Root**: Read `.claude/project-config.json` for `SOURCE_ROOT`. When it is not `.` (wrapper mode), run every git, PR and issue command inside that directory and tell the agents that changed paths are relative to it.

**Cleanup on every stop**: once step 5 has created refs under `refs/forge/review-pr/`, delete them (`git update-ref -d <ref>`) before any later stop, as PHASE 6 does.

1. **Commands**: when `PR_VIEW_COMMAND` or `PR_DIFF_COMMAND` is unset, stop: "⛔ /frg:review-pr needs `PR_VIEW_COMMAND` and `PR_DIFF_COMMAND` in `.claude/project-config.json` (re-run `/frg:setup-wizard` or set them by hand; presets are in `.claude/commands/frg/review-pr.md`)."
2. **Constitution**: read `constitution.md` in full.
   - **Guard**: if it contains `to populate_`, stop: "⛔ constitution.md has not been populated yet. Run `/frg:constitute` before using `/frg:review-pr`."
3. **Resolve the PR number** from `$ARGUMENTS`:
   - A number or a URL: use the number.
   - An issue key: when `PR_SEARCH_COMMAND` is unset, ask for the PR number. Otherwise run it with `<KEY>` replaced by the key (never by other text of the argument). One PR: use it. Several: list them and ask which one. None: say so and stop. Never guess a number.
4. **Load the PR**: run `PR_VIEW_COMMAND` and `PR_DIFF_COMMAND` with `<N>` replaced. Take the title, description, author, head branch, base branch, URL and head commit from the view output, and the changed files from the diff (deduplicated).
   - No author in the output (a `PR_VIEW_COMMAND` from before 1.58): the author is unknown; say so under "Not reviewed". Never infer the author from the issue's assignee, a commenter or a commit.
   - A URL argument: when the view's URL is not the argument's URL (host and path up to the number), stop: the URL belongs to another repository, and the commands review this project's repository only.
   - Read the diff from the command's output. **Never write it to an intermediate file** (`/tmp/*.diff` or similar) and read it back: a saved diff is stale the moment the PR gets a new commit, and nothing invalidates it.
   - A diff too large for one output: run step 5 first; with the PR head fetched, read the diff per path with `git diff <merge-base> refs/forge/review-pr/<N> -- <paths>`. Without it, re-run `PR_DIFF_COMMAND` piped through `sed -n '<a>,<b>p'` for consecutive line ranges (each run is fresh); stop at what fits and list the remaining files under "Not reviewed".
5. **Fetch the PR head** (when `PR_HEAD_REF` is set; `<remote>` = `PR_REMOTE`). When `PR_HEAD_REF` contains `<HEAD>`, replace it with the head branch name read from the view output (for example `headRefName` in `gh`, `source_branch` in `glab`, `source.branch.name` in the Bitbucket API). The name is text the PR author chose: use it only when it matches `^[A-Za-z0-9._/-]+$` and `git check-ref-format "refs/heads/<name>"` succeeds, and pass the refspec single-quoted. No head branch in the output, or a name that fails either check (for example one with `@`, `#`, `+` or non-ASCII characters): do not fetch; treat it as a failed fetch and give the reason under "Not reviewed".
   ```
   git fetch <remote> +<PR_HEAD_REF>:refs/forge/review-pr/<N> +refs/heads/<base branch>:refs/forge/review-pr/<N>-base
   git merge-base refs/forge/review-pr/<N> refs/forge/review-pr/<N>-base
   ```
   Agents read a changed file at the PR's head with `git show refs/forge/review-pr/<N>:<path>` and a scoped diff with `git diff <merge-base> refs/forge/review-pr/<N> -- <paths>`. When `git rev-parse refs/forge/review-pr/<N>` is not the view's head commit (a short hash of at least 7 hex characters in the view matches as a prefix; a view without a head commit counts as a mismatch; mismatch: a push since the view, or a remote that is not the repository the PR commands read), treat it as a failed fetch. The working tree is not the PR: use it to search for existing patterns, never as the PR's version of a changed file. A failed fetch or an empty merge-base (shallow clone): delete the refs, continue with the diff only, and say so under "Not reviewed".
6. **Issue** (when `ISSUE_TRACKER` is not `none`):
   - Candidates, in order: the key from step 3; for `github`, the issues the view lists as closed by the PR (`closingIssuesReferences`) and `Closes|Fixes|Resolves #<n>` in the description; then every match of `ISSUE_KEY_PATTERN` in the title, the head branch name and the description. Try them in order: the first one the tracker returns is the issue. A key the tracker does not know (`SHA-256`, `UTF-8`) is skipped.
   - `jira`: use the tool of the `mcp__<JIRA_MCP_SERVER>__` server that reads one issue by key (on the Atlassian server: `getJiraIssue`). When that tool needs a cloudId, take it from `JIRA_SITE`, else from the server's list of accessible sites (one site: use it; several: ask which). When the server's tools are not available in this session, continue without the issue and say so under "Not reviewed".
   - `github`: `gh issue view <number> --json title,body`.
   - No candidate resolves: a **Warning** (missing traceability) in the Constitution & Architecture section. Never guess a key.
   - `ISSUE_TRACKER` is `none`: the PR description is the only statement of intent; no traceability finding.
6a. **Criteria list**:
   - When an issue resolved, also read its reporter (for `github`, the issue's author) and its comments with author and date: for `jira`, the server's tool that lists an issue's comments, or the issue read with its comments (the Atlassian server gives the reporter with `getJiraIssue` `view: "evidence"`); for `github`, `gh issue view <number> --json title,body,author,comments`. No such tool or field (a Jira server may not return the reporter): say so under "Not reviewed". Without the reporter, no comment is a criterion: a comment that answers a point is one side of an open question, quoted with its author and date.
   - The criteria are the issue's summary and description, and the reporter's comments that answer or settle a point. Every other comment is context: never a criterion, and never by itself the ground of a finding.
   - A commenter is the PR's author only when the tracker name and the code-host name plainly agree (the same person's name, or the login inside the name).
   - A comment that describes an implementation (files, steps, tests, results): by the PR's author, a claim about this PR, checked against the code; by anyone else, another implementation, never the author's description and never a requirement.
   - A text marked provisional ("temporary", "pending", "until … is answered") is an open question, whoever wrote it.
   - When an issue resolved, the PR description is the author's claim to verify, never a criterion.
   - Write the criteria as a numbered list C1…Cn, each quoting its source (the description, or a reporter comment with its date). With no issue read (`none`, no candidate resolves, or the tracker could not be read), the list comes from the PR description.
   - **Tell every agent**: "A defect against a requirement needs a criterion from the list that the code contradicts. A point the criteria do not settle, criteria that disagree, or code that takes a side on an open question goes to a separate 'Open questions' list, with each side quoted (author, date) and what the code does. An AC id in a test title is not a defect."
7. Read `.claude/memory/MEMORY.md` for pitfalls in the touched areas.

## PHASE 2: Constitution & Architecture Review

`/frg:review` does not run this pass: there `/frg:implement` already enforced the constitution per task. Nothing did here.

Launch the **code-reviewer** agent (read `.claude/agents/code-reviewer.md` and include its full content as the opening section of the prompt). Give it:
1. The diff, the changed files, and how to read them at the PR head (PHASE 1 step 5).
2. The criteria list (PHASE 1 step 6a) as the specification, with step 6a's agent instruction; when an issue resolved, the PR description too, labelled as the author's claim to verify.
3. `constitution.md` in full.
4. The checklist `.claude/checklists/task-review.md`, when it exists and its `**Gate**:` line does not say `off`: report every failed item by its id.
5. Instruction: "Run your whole checklist at maximum strictness. The author's skill level is unknown: verify every claim against the file content at the PR head, not against the diff's framing. For architecture and patterns, search the rest of the repository (not only the changed files) for existing code that does the same or a structurally similar thing as anything this PR adds. A new way of doing something the repository already has a pattern for is at least a Warning, even when the new code works. A hand-written type that overlaps a generated or shared type is Critical. Constitution violations are Critical. A fix that reads a value from another field or source names each place that writes that source and what it writes there; a fix not checked that way says 'unverified'."

Add only facts to the prompt (`CLAUDE.md` → "Prompts for Agents").

## PHASE 2.5: Comment and Document Truth

When step 5 fetched the PR head, run `/frg:review` → PHASE 4.7 with `python3 scripts/forge/comment-claims.py --base <merge-base> --head refs/forge/review-pr/<N>`, telling the agent to read the final code at that ref (`git show refs/forge/review-pr/<N>:<path>`). Each false sentence is a **Warning** under Constitution & Architecture. Without the PR head, list the check under "Not reviewed".

Add only facts to the prompt (`CLAUDE.md` → "Prompts for Agents").

## PHASE 3: Security Review

If `.claude/agents/security-reviewer.md` exists, launch the **security-reviewer** agent (its full content opens the prompt). Give it the diff, the changed files and how to read them at the PR head, the criteria list and the PR description as in PHASE 2 item 2, the constitution's security rules and the relevant MEMORY.md entries. Instruction: "Constitution violations are Critical regardless of other severity factors. The author's skill level is unknown: verify, do not trust the diff's intent."

Add only facts to the prompt (`CLAUDE.md` → "Prompts for Agents").

If the agent doesn't exist, note in the report: _Skipped — no security-reviewer agent configured._

## PHASE 4: Performance Review

If `.claude/agents/performance-analyst.md` exists, launch the **performance-analyst** agent with the diff, the changed files and how to read them at the PR head, the criteria list as in PHASE 2 item 2 (performance-relevant criteria) and the MEMORY.md anti-patterns. If it doesn't exist, launch the **code-reviewer** agent instead, with the same inputs and "Answer only the scale questions"; its `### Performance` findings fill the performance section, which notes: _Covered by the code reviewer; no performance-analyst agent configured._ If neither agent exists, note: _Skipped — no performance-analyst or code-reviewer agent configured._

Add only facts to the prompt (`CLAUDE.md` → "Prompts for Agents").

## PHASE 5: Test Assessment

If `.claude/agents/qa-engineer.md` exists, launch the **qa-engineer** agent with the diff, the changed files and how to read them at the PR head, the criteria list as in PHASE 2 item 2, the PR's test files, and the checklist `.claude/checklists/test-lens.md` when it exists and its `**Gate**:` line does not say `off`. It assesses coverage gaps, untested criteria and test strength (would each test fail if the change were broken), and counts coverage against the list: a label in the PR's tests is the author's, not a criterion, and TL-05 does not apply (the author never had the list's ids). It does not write tests. If it doesn't exist, note in the report: _Skipped — no qa-engineer agent configured._

Add only facts to the prompt (`CLAUDE.md` → "Prompts for Agents").

## PHASE 6: Report

Delete the refs step 5 created (`git update-ref -d refs/forge/review-pr/<N>` and `…/<N>-base`), then print:

```
PR #<N> — <title> — <issue key, or "no issue">
<URL> @ <head commit, short> — by <author, or "unknown">

Code review: Critical <n> | Warning <n> | Info <n>
Security: Critical <n> | High <n> | Medium <n> | Info <n>
Performance: High <n> | Medium <n> | Low <n>

### Constitution & Architecture
- [Critical] file:line — <defect>. Fix: <concrete fix>.

### Security
- [High] file:line — <defect>. Fix: <concrete fix>.

### Performance
- [Medium] file:line — <defect>. Fix: <concrete fix>.

### Tests
- Criteria covered: <n of m>. Gaps: <list>.

### Open questions
- <the point> — <each side quoted, with author and date>. The code: <what it does>.

### Not reviewed
- <files left out, a failed fetch, an issue that could not be read; "None">

Verdict: APPROVE | APPROVE WITH WARNINGS | REQUEST CHANGES | BLOCK — open questions: <n>
```

The Open questions section merges the agents' lists and step 6a's open questions, one item per point; `<n>` counts its items. Open questions do not count toward the verdict. An agent finding on an open point keeps its severity (rule 2); add a note under it naming the open question.

- `BLOCK`: any Critical.
- `REQUEST CHANGES`: any Warning, High or Medium finding that is cheap to fix before merge.
- `APPROVE WITH WARNINGS`: the remaining findings belong in follow-up issues; say why for each.
- `APPROVE`: no findings above Info / Low.

The review holds for the head commit in the header only: a new commit to the PR needs a new run.

Never soften a verdict to make the review feel less harsh.

## IMPORTANT RULES

1. **Agents run in parallel**: PHASES 2–5 are independent; launch them together.
2. **No downgrades by you**: never lower an agent's severity when presenting the report. If you disagree with a rating, add a note; do not change it.
3. **Constitution violations are always Critical.**
4. **A divergent new pattern is at least a Warning**, even in a small bug fix: reuse was cheap, and a minimal-change framing does not excuse leaving the codebase less consistent.
5. **Read-only**: no edits, no commits, no comments on the PR. The only writes are the fetched refs, deleted before the command ends.
6. **Chat only**: the report is not written to `specs/` (there is no spec). Save it only when the user asks.
7. **Configured commands only**: run the PR and issue commands from `.claude/project-config.json` and the tools they name; never fall back to a host or tracker the project did not configure.
