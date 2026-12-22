---
disable-model-invocation: true
user-invocable: false
---
# Pull Request and Issue Settings

Read by `/frg:review-pr` at its start, and by `/frg:decompose`, `/frg:research` and `/frg:setup-wizard` for the keys they use.

All keys live in `.claude/project-config.json` and are set by `/frg:setup-wizard` (Question 10) or by hand. A missing key, `""` and `"N/A"` all mean the default.

| Key | Meaning | Default |
|-----|---------|---------|
| `PR_VIEW_COMMAND` | Prints the PR's title, description, author, head branch, base branch, URL and head commit. `<N>` = PR number | — (required) |
| `PR_DIFF_COMMAND` | Prints the PR's diff, read when the head cannot be fetched. `<N>` = PR number | — (required) |
| `PR_SEARCH_COMMAND` | Lists the PRs that name an issue key, with number and title. `<KEY>` = the key | none: an issue-key argument is not supported |
| `PR_HEAD_REF` | Remote ref that holds the PR's head commit. `<N>` = PR number; `<HEAD>` = the head branch name from the view output, for a host without PR refs (`refs/heads/<HEAD>`, same-repository PRs only) | none: agents review the diff only |
| `PR_REMOTE` | Remote that holds the PRs and their base branches (`upstream` in a fork workflow) | `PUSH_REMOTE`, else `origin` |
| `PR_CHECK_COMMAND` | Runs the project's tests on the PR: one shell command, run in a temporary checkout of the PR head (`npm ci && npm test`; wrapper mode: in the source, `cd .. && python3 scripts/forge/ratchet.py check` adds the ratchets). It executes code its author wrote, with your environment: set it only where you trust the authors | none: nothing of the PR is executed |
| `ISSUE_TRACKER` | `jira`, `github` or `none` | `none` |
| `ISSUE_KEY_PATTERN` | Extended regex of an issue key | `[A-Z][A-Z0-9]+-[0-9]+` (jira), `#[0-9]+` (github), none (`none`) |
| `JIRA_MCP_SERVER` | Name of the MCP server that serves Jira, as in its tool names `mcp__<server>__…` | `atlassian` |
| `JIRA_SITE` | Jira site host (`acme.atlassian.net`) or cloudId, for a server that needs one | the only site the server can access |

Presets the wizard offers (any host works with its own commands):

| Host | `PR_VIEW_COMMAND` | `PR_DIFF_COMMAND` | `PR_SEARCH_COMMAND` | `PR_HEAD_REF` |
|------|-------------------|-------------------|---------------------|---------------|
| GitHub (`gh`) | `gh pr view <N> --json number,title,body,author,headRefName,headRefOid,baseRefName,url,closingIssuesReferences` | `gh pr diff <N>` | `gh pr list --search "<KEY> in:title" --state all --json number,title,url` (with GitHub Issues: `in:title,body`) | `pull/<N>/head` |
| GitLab (`glab`) | `glab mr view <N> --output json` | `glab mr diff <N>` | `glab mr list --search "<KEY>" --all` | `merge-requests/<N>/head` |
