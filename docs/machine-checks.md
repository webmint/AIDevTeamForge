# Machine checks: hooks and scripts

Most of Forge is written instructions: command files tell Claude what to do, and agents follow checklists. This page covers the other part, the code. Hooks and scripts run the same way every time, whatever the model remembers or forgets, so Forge uses them where an instruction alone proved unreliable: a review that was skipped, a citation that did not exist, a copied block that looked clean in its own diff.

There are two kinds:

- **Hooks** run automatically. Claude Code calls them before or after a tool call, and some of them can refuse the call outright.
- **Scripts** in `scripts/forge/` run only when a command step says to run them. A script prints a result and exits with a code (0 clean, 1 findings, 2 usage or setup error). The script blocks nothing by itself: the command step says what an exit code means, for example "a `GREW` line is Critical" or "stop finalize".

Every script is Python 3.9+ using only the standard library (`gate.sh` is bash). None of them needs network access, except where a project-configured command needs it (for example the `gh issue list` call of the audit gate).

## Summary

| Mechanism | What it enforces | When it runs | On failure |
|---|---|---|---|
| `context-guard.py` | The state of the work is in files before Claude Code compacts the main session | After every turn with tool calls | Tells Claude to write its state down and go on; without a compaction window, to wind down and stop |
| `task-review-guard.py` | A task is reviewed before its "complete" commit; a light task commits no code before your yes | Before every Bash call | Refuses the commit |
| `push-guard.py` | Agents push only feature branches; no merges, force pushes or settings changes | Before every Bash call, autonomous mode only | Refuses the command, also when the guard itself fails |
| `conductor-start.py` | In an autonomous project, a request for work goes through the door (`_door.md`) | At session start, autonomous mode only | Adds a note to the session; never blocks |
| `rules-check.py` | Forge's rules file reaches the session | At session start | Warns you, with the command that restores it, when `.claude/rules/forge.md` is missing or empty, and tells Claude; after a compaction it tells a light task to read its page and rules again; never blocks |
| `nested-wait-guard.py` (the hand-back guard) | A runner does not hand back while an agent or a background command of its own still runs, and asks for no background launch | Before an agent launch or a hand-back inside a subagent, autonomous mode only | Refuses the call |
| `rules-inject.py`, `rules-for.py`, `rules-arrived.py` | An agent that writes or reviews code gets the rules of the constitution and of the area documents for its files | When an agent is launched; `rules-for.py` also in `/frg:constitute`, `/frg:audit` and by hand | You see a `rules-inject:` line; never blocks. `rules-for.py check` lists [what breaks the form of a rule](#the-form-of-a-rule) |
| `runner-guard.py` | A runner has source files changed by the specialist, never by itself; a light task changes no source file before your yes | Before every file edit | Refuses the edit |
| `session-model.py`, `session-tier.py` | Planning starts on the model and effort the project plans with, or on your word | First step of `/frg:light`, `/frg:decompose`, `/frg:research`, `/frg:specify`, `/frg:plan`, and of `/frg:fix` while the cause is not known; after the approval of a light plan | The command stops before it reads anything and shows you the ways to change it; what cannot be seen is said and stops nothing ([session tier](#session-tier)) |
| `gate.sh` | Keeps check output out of Claude's context; limits parallel heavy builds | Wraps every type check, lint, build and test run | Passes the command's exit code through; exit 1 when a test command ran no test |
| `light-step.py` | A light task has a clear request or your approved ticket before its plan, touches only the files of the plan you approved, and is not closed without its final review and its checks | `/frg:light`, after each step and at the close | Lists the files added since the approval with their reasons, those without one, and lines of the plan it cannot read; in a wrapper project the wrapper's documents too; the squash is refused ([the close of a light task](#the-close-of-a-light-task)) |
| `code-state.py` | A second review or verify looks only at what changed since the report | `/frg:review`, `/frg:verify` | In any doubt the second pass is a full one |
| `check-breakdown.py` | The mechanical part of a breakdown: criteria, dependencies, waves, agents, index | `/frg:breakdown`, before its gate | A `FAIL` must be fixed; "cannot tell" goes to the reviewer |
| `quality_profile.py` | The project binding file is valid | `/frg:setup-wizard`, `/frg:constitute`, `/frg:onboard`; prints search scopes for many commands | Lists problems |
| `spec_lint.py` | Spec structure, spec hash, plan labels, reuse wording, reader's version | `/frg:specify`, spec-gate, `/frg:plan`, plan-gate, breakdown-gate, approvals | Blocking findings must be fixed |
| `spec_paths.py` | Gives the spec-gate reviewer the files the spec cites | Spec-gate, before the reviewer | Informational |
| `verify_citations.py` | Every reviewer finding quotes real code | Spec-gate, after each review round | Finding goes back to the reviewer, then "unverified" |
| `decomposition.py` | Each ticket of a divided request has every section and the user's approval of exactly this text | `/frg:decompose`, before the reader, before the tree is shown, before each issue is created | Names each fault; a ticket with one is not created |
| `audit-gate.py` | No new feature spec while an audit is due or its blocking findings are open | `/frg:light`, `/frg:research` and `/frg:specify` start; `/frg:audit` triage | User decides; autonomous mode stops |
| `audit-register.py` | Audit findings are kept once across audits and developers; only new code can block, old code is counted as debt | `/frg:audit` (broad mode) | Information: closed findings drop out; severity never changes |
| `ratchet.py` | Counted problems (duplication, suppressions) never grow; copies are decided | `/frg:review`, `/frg:verify`, `/frg:finalize`, `/frg:audit`, `/frg:plan`, task review, implementers | A `GREW` line or an undecided copy is Critical; `ABOVE BASELINE` is a Warning to look at; `NOT MEASURED` is no finding |
| `count-tools.py` | Helper counters for ratchets | Inside ratchet commands | n/a |
| `hub-files.py` | Files every feature edits get a decision | `/frg:plan`, `/frg:review`, `/frg:verify` | Undecided hub edit is a Warning |
| `check-canonical-sources.py` | Registry rows point at real code; no bypass of a single definition | `/frg:plan`, plan-gate, approvals, task checks, `/frg:review`; lookups everywhere | Problems or matches listed |
| `new-exports.py` | Lists new exported symbols for an independent reuse search | Task review (`/frg:implement`, `/frg:fix`), `/frg:review` | Informational (the reviewer judges) |
| `comment_lint.py` | Comments carry no ids, dates, history or essays | Task review (`/frg:implement`, `/frg:fix`), `/frg:review`, `/frg:verify`, `/frg:review-pr` (with `--head`: the PR's commit, not the working tree) | A `C` line is Critical, in `/frg:review-pr` an Info |
| `comment-claims.py` | Comments that a later task may have made false get re-read | `/frg:review`, `/frg:review-pr` (`/frg:verify` re-reads the findings) | Informational (a reviewer judges) |
| `project-docs.py` | Documents under `docs/` share one structure, name real files and symbols, and have the file that decides each rule among their sources, read; finds the document that covers a file, and stale ones; says where a new one goes | `/frg:onboard`, `/frg:refresh-docs`, `/frg:finalize`, the tech-writer; lookups in `/frg:research`, `/frg:specify`, `/frg:plan`, `/frg:breakdown`, `/frg:fix` | Goes back to the tech-writer once, then reported |
| `pr-tree.py` | A pull request or a local branch is read in a temporary checkout that carries the local harness | `/frg:review-pr` | On an error the review reads files with `git show` and says so; a local range stops |
| `review-request.py` | The independent review gets the user's words and answers, and no text of a ticket passes for an answer | `/frg:conduct`, `/frg:light`, before the independent review | Says what is missing or cannot be told apart |
| `check-enforcement-map.py` | Every constitution rule names a real enforcement mechanism | `/frg:constitute`, `/frg:audit` | Problems become audit findings |
| `check-decision-records.py` | Decision log stays frozen; per-unit decision files are well-formed | `/frg:finalize`; lookup in autonomous mode | Stops finalize |
| `task-review.py` | Records that the reviewer saw the final code of a task or a fix | The review step of `/frg:implement` and `/frg:fix`; the guard hook | Guard refuses the task's commit; the squash of a fix is refused |
| `wip-commits.py` | A rollback undoes only its own run; a squash takes only the feature's commits; an interrupted squash is finished | Crash recovery, `/frg:light`, `/frg:finalize`, `/frg:fix` | Changes nothing and says what differs |
| `check-task-evidence.py` | Every task marked Complete has notes, a review record and a commit | `/frg:finalize` | Stops finalize |
| `nested-pending.py`, `wave-preflight.py` | A worktree is clean before the next autonomous runner starts | `/frg:conduct` pre-wave check | Conductor waits or resumes the runner |
| `delivered-sizes.py` | Sizes of new tickets are compared with what finished ones delivered | `/frg:evaluate` | Informational; no finished ticket is said |
| `spec-cost.py` + `model-prices.json` | Token cost and wall time of a spec | `/frg:conduct` after a merge; by hand | n/a |
| `agents-md.py` | The team's `AGENTS.md` files reach the sessions although the project has a `CLAUDE.md` ([how](setup-and-configuration.md#your-teams-agentsmd)) | `/frg:setup-wizard`, `update.sh` | Informational: names each file with what loads it |
| `chrome-devtools-mcp.sh` | Finds a Chrome debugging port for the browser MCP server | When Claude Code starts the MCP server | Prints how to start Chrome |

Where the table names `/frg:review`, the same step runs in the final review of a light task: both paths share its text (`_final-review.md`).

## Hooks

### How hooks get into a project

Forge's own hooks live in `.claude/hooks/forge/`, and `.claude/hooks/forge/settings-hooks.json` lists which events they attach to. `/frg:setup-wizard` copies those entries into the project's `.claude/settings.json` when it generates it. On every update, `update.sh` replaces exactly the Forge hook entries (the ones whose command points into `.claude/hooks/forge/`) and leaves your own hooks alone. It also warns when your `settings.json` runs a local copy of a hook that Forge now ships itself.

The `.claude/hooks/forge/` directory belongs to Forge and is overwritten on update, so never put project hooks there.

Forge hooks are written to fail open: if the hook itself crashes, its file is missing, or it cannot read its input, the tool call goes ahead, and [you are told](#when-a-hook-does-not-work). One does not: in autonomous mode a [push guard](#push-guard-autonomous-mode) that fails blocks the command. The hooks stop mistakes and instruction-following slips, not a hostile agent.

Source: `.claude/hooks/forge/settings-hooks.json`, `.claude/commands/frg/setup-wizard.md` (step 3.3), `update.sh`

### When a hook does not work

A guard that broke looks like a guard with nothing to say. So the entries in `settings.json` start each hook through `.claude/hooks/forge/run-hook.sh`, which tells you and Claude when it fails:

> Forge hook failed: context-guard.py (SyntaxError: invalid syntax). Nothing says when this session grows too large: no note, no warning, no stop. The work itself goes on. To repair it, restore .claude/hooks/forge/ from git or run Forge's update.sh for this project.

It names the hook, the reason and what is not checked now, and blocks nothing. The reason is the last line of the error as far as it cannot quote a file's content; the whole error is in Claude Code's debug log (`claude --debug`).

| What happens | What you see |
|---|---|
| The context guard, the rules check or the start note is broken when a session starts, resumes, or was cleared or compacted | The message at each of these starts, not after every turn |
| Any hook fails during the session: a crash, a file it imports is missing, its own file is missing, its input cannot be read | The message once in the session, also for several calls at once |
| `python3` is not found | One message for all hooks |
| `run-hook.sh` itself is missing or damaged, for example by conflict markers of git or line ends of Windows | One message at the start of the session. Nothing is blocked, and the hooks it starts check nothing |

**What stays silent**: a hook with nothing to say (a session without a transcript yet, a subagent for the context guard, a mode that is off); a `.claude/project-config.json` that cannot be read, which counts as interactive for the start note; a hook that Claude Code stops at its time limit; a `run-hook.sh` that is empty or cut off between two commands. In `claude -p` the message reaches Claude, and the output only with `--output-format stream-json`.

Not started this way: the [push guard](#push-guard-autonomous-mode), which refuses the command when it fails, and the parts of the [rules delivery](#rules-delivery) that run when an agent starts or ends; what breaks them breaks the part that runs at the launch as well, and that one speaks. An error inside `rules-inject.py` or `runner-guard.py` that the hook itself catches is told at every call it concerns, and one in the hand-back guard goes to its log.

The mark for "said already" lies where the rules delivery keeps its notes: `forge-rules-<user id>/<session>/` in the temporary folder. Where it cannot be written, the session's transcript is asked instead; without a transcript, or without the variable `CLAUDE_CODE_SESSION_ID` that Claude Code sets for hooks, only the start of a session speaks.

Source: `.claude/hooks/forge/run-hook.sh`, `.claude/hooks/forge/settings-hooks.json`; Claude Code: [JSON output](https://code.claude.com/docs/en/hooks#json-output) (`systemMessage`), [other exit codes](https://code.claude.com/docs/en/hooks#other-exit-codes)

### No check after a single edit

Forge runs no type check per edit. `/frg:implement` and `/frg:fix` run the type check, the lint and the affected tests through `gate.sh` once the agent has finished, and that result decides whether the change passes. If `update.sh` reports an `IDLE HOOK`, it found a background `PostToolUse` hook that runs a check after every edit; Claude Code shows its plain output to nobody and puts no time limit on it, so it only uses the processor. Remove that entry from `.claude/settings.json`.

Source: `.claude/templates/settings.template.json`, `update.sh`

### Context guard

After every turn with tool calls (once, also when it made several in parallel), the context guard reads the session transcript, finds the latest main-session reply and adds up its token usage to estimate how full the context is. Subagent turns are ignored.

What it says depends on whether Claude Code was told where to compact, by `autoCompactWindow` in a settings file or by the variable `CLAUDE_CODE_AUTO_COMPACT_WINDOW`:

| | With a compaction window | Without one, or compaction switched off |
|---|---|---|
| From 187k tokens (75 % of Forge's window) | nothing | "wind down", after every such turn: finish the current task or command, start nothing new. A batch of `/frg:implement` runs its batch gate over the finished tasks and pauses; the conductor starts no further phase |
| From 212k (85 %) | "write and work on", once per 10,000 tokens, and anew after a compaction: put what stands only in the conversation into the files the work goes on from (the conductor's ledger, `.claude/session-state.md`, the documents of the running command) | "stop", after every such turn: finish only the current atomic step, leave the tree consistent, update `.claude/session-state.md` or the ledger, then tell you to run `/compact` or `/clear`. A batch records its batch gate as pending |

**With a window nothing is stopped** and you are not asked for anything: "Claude Code compacts automatically as you approach the auto-compact window, so a long conversation doesn't end your session" ([context window](https://code.claude.com/docs/en/context-window#when-your-context-fills-up)). After it the session reads its files again (`.claude/rules/forge.md` → "After a Compaction") and goes on at the same step. The note comes at least 50,000 tokens below the window, also when `FORGE_CONTEXT_STOP` is higher. New installs have the window: `"autoCompactWindow": 285000` in the project's `.claude/settings.json`. That file is the place for it, committed: it holds for this project only and reaches every git worktree of it. **Without one** the stop keeps a session near Forge's 250,000 tokens, because Claude Code's own limit can be far higher: near 400k by default on a model with a 1M window, [later in some cases](https://code.claude.com/docs/en/model-config#sessions-that-run-past-400k-on-auto); sessions of 400k to 880k without a compaction were seen. `update.sh` never writes the key; it suggests it, also beside a `FORGE_CONTEXT_WARN` or `FORGE_CONTEXT_STOP`, since a light task does not stop at these.

**A light task** is not stopped, with or without a window: its state stands in its page. Without a window it can therefore grow far beyond 250,000 tokens before Claude Code compacts it, and each step costs more; the note then names the size, says that no window is set and has the session tell you once, however fresh its page is, which line to add. From 212k on it is told to bring `light-plan.md` up to date and to commit, while its branch is checked out and the page is `Open` or `Approved`, and not when the page is younger than ten minutes. Once the page says `Complete` nothing is said. Only where compaction is switched off does it get the wind-down and the stop.

**Switched off** means `DISABLE_COMPACT`, `DISABLE_AUTO_COMPACT`, or `"autoCompactEnabled": false`, which `/config` writes. Settings are read from `.claude/settings.local.json`, `.claude/settings.json` and `~/.claude/settings.json`, the first that sets a key; managed settings, `--settings`, `--autocompact` and a size saved with `/autocompact` are not seen, so with only one of these the stop stays.

Subagents never get these notes: the size would be the main session's, and Claude Code compacts a subagent by itself.

Compaction runs before its window is full: the Claude Code documentation says "On `auto` at 400K, compaction runs at about 367K tokens", and at 1M "compaction runs at about 967K tokens" ([model configuration](https://code.claude.com/docs/en/model-config)). That is about 33k below, so 285,000 − 33,000 ≈ 252,000 tokens (compaction was seen about 33k below the window in a live try, in which the project's value also won over the user's own value for the model). The key also covers subagents: "Compaction triggers as the subagent's own context approaches the auto-compact window" ([subagents](https://code.claude.com/docs/en/sub-agents)).

`update.sh` also names a `FORGE_CONTEXT_WINDOW` above 250,000, which earlier setup wizards wrote for a 1M session, and once a `FORGE_CONTEXT_STOP` or `FORGE_CONTEXT_WARN` beside a compaction window, which stopped the session until 1.86.0.

For a model with a 200k window set `autoCompactWindow` to `200000`: with a larger value the note would come after the compaction. To work above 250k, raise `autoCompactWindow`, and `FORGE_CONTEXT_WINDOW` with it.

| Variable | Effect |
|---|---|
| `FORGE_CONTEXT_WINDOW` | Window in tokens for the two shares above (default 250000) |
| `FORGE_CONTEXT_WARN`, `FORGE_CONTEXT_STOP` | Absolute token thresholds that replace the 75 % / 85 % shares; with a compaction window only the stop value counts, for the note. With only one set, the other follows in the same proportion: a stop at 600000 warns at 529411 |

A value may be written `400000`, `400k` or `1M`.

`python3 .claude/hooks/forge/context-guard.py --report` prints the context size of the current session (from a terminal: of the project's newest session).

Source: `.claude/hooks/forge/context-guard.py`, `.claude/commands/_multi-task-continuation.md`

### Task review guard

`/frg:implement` commits each finished task as `[WIP] Task <N>: <title> — complete`. Before any Bash command that looks like that commit, this hook runs `task-review.py check` (see "Review records and evidence" below). If the code reviewer's last record does not cover the code being committed, because there is no review, the last verdict was BLOCK, or the code changed after the review, the commit is refused with one line explaining why.

It looks for `.claude/wip.md` in the repository of the command's working directory, then in the project directory; when neither has one, it refuses the commit, since the review cannot be checked. It refuses the commit when the review cannot be checked (an unreadable `wip.md` or project config) and says why. It allows the commit only when `scripts/forge/task-review.py` is missing or the hook itself fails, for example because `git` cannot run; the failure is [told once](#when-a-hook-does-not-work). `FORGE_REVIEW_GUARD=0` (the only value it reads; it is on otherwise) in Claude Code's environment (settings `env`, or the shell that starts Claude Code) turns it off; the variable as a prefix of the git command does not. Commits in your own terminal are never checked. It is active in interactive and autonomous mode alike. What it checks in a light task is under [Runner guard](#runner-guard).

Source: `.claude/hooks/forge/task-review-guard.py`

### Rules check

A `SessionStart` hook. Forge's rules are in `.claude/rules/forge.md`; without that file a session works without them and nobody notices. When it is missing or empty, the hook shows you a warning with the command that restores it (`git checkout` when the last commit has the file, else `update.sh`), and tells Claude. After a compaction it also tells a session with a light task under way (`Open` or `Approved`) to read `light-plan.md` and the rules file again, because files read before a compaction are gone from the context. It prints nothing otherwise and never blocks a session.

Source: `.claude/hooks/forge/rules-check.py`

### Conductor start note (autonomous mode)

A `SessionStart` hook. When `.claude/project-config.json` sets `DELIVERY_MODE` to `autonomous`, it adds a short note to every new, resumed, cleared or compacted main session: a request for work (a ticket key, an issue link, a described task) goes through `.claude/commands/_door.md`, which names the way ([the light path](light-path.md)); typed commands and questions run as usual; a session whose own instructions give it another role keeps that role. Subagents never get the note. It prints nothing when the mode is anything else or the config is missing or broken, and it never blocks a session. `FORGE_CONDUCTOR=0` turns it off for one session (the review session the conductor starts after a pull request opens uses this).

Source: `.claude/hooks/forge/conductor-start.py`; details in [autonomous mode](autonomous-mode.md)

### Push guard (autonomous mode)

In autonomous delivery an agent pushes its own branch and opens a pull request; everything after that is the user's job. The push guard refuses shell commands (the `Bash` and `Monitor` tools) that would go further. It is active only when `.claude/project-config.json` has `DELIVERY_MODE` set to `autonomous`, or when `FORGE_PUSH_GUARD=1`; `FORGE_PUSH_GUARD=0` forces it off.

| Rule | Refused |
|---|---|
| Push destination (G1) | A push to any remote other than `PUSH_REMOTE`, without an explicit branch, to the default branch, or to a branch whose name does not start with one of `PUSH_BRANCH_PREFIXES` (a space-separated string, or a JSON list of strings; a blank or malformed value means the default `spec/ fix/ refactor/ chore/`) |
| Force push (G2) | `--force`, `--force-with-lease`, `+branch` and similar |
| Tags and bulk pushes (G3) | `--tags`, `--all`, `--mirror`, tag destinations, `gh release` writes |
| Branch deletion (G4) | Deleting or pruning remote branches, `gh pr close --delete-branch`, `gh repo sync` |
| Repository writes via gh (G5) | `gh pr merge`, approving a pull request, non-GET `gh api` calls, creating or editing repositories, creating gists, secrets, variables, workflow runs and re-runs, label writes |
| Credentials (G6) | Reading tokens, `gh auth login/logout/token`, SSH and deploy key changes |
| Git configuration (G7) | Config keys that re-route pushes, credentials or hooks; `git remote add/set-url/rename` |
| The client's repository (G8) | In a wrapper project, any push and `gh pr create` from inside the source repository. `"SOURCE_REPO_PUSH": "allow"` in `.claude/project-config.json` lifts this one rule |

**When the guard itself fails** (it crashes, takes longer than 8 seconds, `python3` or one of its files is missing, or the config is damaged), the command is refused, whatever it is, and the agent is told to stop and report it: nobody is there to notice an unchecked push. An interactive project is never blocked: the hook entry looks into the config before it starts Python, and leaves unless the mode there is autonomous. Three failures still let a command through: Claude Code stops the whole hook after 10 seconds, for example on a machine too busy to start Python; the config is gone or no longer says `autonomous`; the hook entry is not in `settings.json`. Claude Code's own setting for this (`onFailure`) is not used, because it would also block an interactive project when the hook runs into its time limit.

The hook parses the shell text properly: it follows `bash -c`, `eval`, heredocs, command substitution, `xargs`, `env`, `sudo` and similar wrappers before applying the rules. A command it cannot parse that mentions git or gh with a guarded verb is refused. Scripts and interpreters (`python -c`) are out of its reach and covered by the written rule only. A refusal names the rule and suggests what to do instead, usually "report the pull request as ready for the user to merge".

Source: `.claude/hooks/forge/push-guard.py`; details in [autonomous mode](autonomous-mode.md)

### Hand-back guard (autonomous mode)

The hook `nested-wait-guard.py` is the hand-back guard. A runner subagent ends its run with the `SubagentHandback` tool. The hook refuses two things:

- **An agent that a subagent launches with `run_in_background`.** Several launches in one message run in parallel without it, and where Claude Code runs them in the foreground, each report is the tool result.
- **A hand-back while an agent or a background command that the runner launched has not ended.** Without `run_in_background` an agent may run in the background all the same, as it usually does in the terminal. After the hand-back nobody reads what still runs, and it may go on writing in the tree: Claude Code stops such a command or, for a runner started in the background, lets it run on.

What still runs is found by replaying the runner's own transcript. An agent that finished, failed or was stopped is not pending, nor is one whose report never arrived but whose own transcript shows that it ended and has not changed for a minute; until then the report may still be on the way. An agent that the runner wakes again with a message counts until it has reported again. A command made only of `sleep`, `echo` and `true` is the runner's wait and never counts: Claude Code moves it to the background when a message arrives. Anything else beside the `sleep` counts.

The hand-back is allowed anyway when it is a real stop (the result block says `status: blocked`, names a STOP number under `blockers:` and lists every pending id under `nested:`), after two refused attempts with no news of its work in between (after a refusal Claude Code asks for the report only a few times and then ends the runner without one), or when the transcript cannot be read (fail open; a line goes to `<git common dir>/forge/nested-wait-guard.log`). It is active under the same condition as the push guard, with its own switch `FORGE_NESTED_WAIT_GUARD=1|0`. What the conductor does about a refusal is in [autonomous mode](autonomous-mode.md#one-writer-per-tree-the-safety-checks).

Source: `.claude/hooks/forge/nested-wait-guard.py`; details in [autonomous mode](autonomous-mode.md)

### Rules delivery

`rules-inject.py` gives every agent that may write code, or reviews it, the constitution's rules for the files its prompt names, in its context before its first turn, under `## Project rules`. The rules then reach the agent whether or not it opens `constitution.md`. After them come the rules of the documents that cover these files ("Rules of the area documents" below). `constitution.md` and the documents stay the only source: `scripts/forge/rules-for.py` copies their sections word for word at every launch.

**How.** A `PreToolUse` hook on `Agent` notes the files the prompt names. A `SubagentStart` hook adds the rules to the new agent; it changes no tool input and takes no permission decision, so your `ask` and `deny` rules and auto mode judge every launch as before. One hook may add 10,000 characters (above that Claude Code saves the text to a file and shows only a preview), so fifteen parts are registered and the text is split between rules. The parts are built once per agent and stored, so a resumed agent gets its own rules again. `PostToolBatch` forgets the note of every launch that finished or was refused. An interrupted launch sends no such event, so a note counts only under the user prompt (`prompt_id`) that made the launch. The notes (file paths and the rule text, never the prompt) are in your temporary folder, readable by you only. The hook runs the `rules-for.py` of its own installation, never one from a worktree.

**Which agents.** Agents in `.claude/agents/` (found by `name`) whose tools include `Edit` or `Write`, agents whose name ends in `-reviewer`, and the plan-gate lenses `architect` and `qa-engineer`, with or without a write tool. Not `tech-writer`, not Forge's `runner`, which changes no source file, and not built-in types: `general-purpose`, `Explore` and `Plan` get no rules.

**Which sections.** Every section with rules, numbered or not. Only named, not copied: open questions, pending decisions and, unless they have an `Applies to:` line, sections left out by their title: project identity, scaffolding and appendices (with their subsections), and outside chapters 2 to 5 those about the workflow (commits, branches, releases, deployment). The text above the first chapter is never copied.

**Reviews of a spec folder.** A reviewer of a spec, plan or breakdown is given documents, not code files. When its prompt names `specs/<dir>`, the files are read from that folder's `spec.md`, `plan.md` and `tasks/*.md` (their file-list sections): for a gate prompt (`Independent gate reviewer.`) first, since the pasted checks carry example paths; for any other reviewer prompt only when it names no code file itself. A prompt with a line starting `Re-check only:` or `Correct citations only:` gets no rules. A path the documents shorten (`shared/ui/x.ts`) does not match a pattern that starts higher up.

**Area sections.** A section can be bound to paths with one line directly under its heading:

```markdown
#### 3.2.1 API errors

Applies to: `apps/api/**`, `packages/db/**`
```

Subsections inherit the line. A section without it goes to every writer, as does one whose line names no path (no backticks, no `*`, nothing that exists). Patterns start at the project root (wrapper mode: the source repository's root); `**` spans folders, `*` stays inside one name, `{ts,vue}` lists choices, and a pattern without them also names everything under that folder.

**A prompt that names no code file** gets the sections without `Applies to:` and the list of area sections with their patterns.

**Size.** At most 16,000 tokens (characters / 4), changed with `FORGE_RULES_TOKENS` (the fifteen parts carry about 35,000 at most). Over it, whole sections are taken in this order: chapter 2 and the NEVER lists, then area sections of these files, then the rest, `[universal]` sections last; among area sections, those more of the files match go first. Every section left out for size is named with the command that prints it:

```bash
python3 scripts/forge/rules-for.py section 3.4
python3 scripts/forge/rules-for.py sizes    # what each pattern needs, and what is over the limit
```

**Which files a section is for.** `/frg:constitute applies-to` proposes the lines for a constitution that has none, in any form: which section gets which paths, which stay for every file and why, and what some typical files would no longer get. After your yes `rules-for.py scope … --write` adds the lines and proves that without them the file equals the old one byte for byte. While no section has such a line and the rules need more than 16,000 tokens (also when you raised the limit), `rules-for.py check` says so, always, and `/frg:light` once per task; light is silent when the project set `FORGE_RULES_TOKENS` itself (16000 keeps the default). The script shows what a file loses and which kinds of files a section does not reach; whether a rule in it was needed is a judgement you confirm. In a constitution whose sections mix rules for the whole project with rules for one folder, few sections can get a line; the gain comes when such rules move into a subsection of their own, in a normal re-run.

`sizes` first names each code block that is never closed or holds a heading (`code block of line …`): what is inside counts as example text, so rules there reach no agent. `/frg:constitute` shows these lines and offers the repair.

#### The form of a rule

`python3 scripts/forge/rules-for.py check` looks at a constitution with `**Format**: 2` ([the form](setup-and-configuration.md#42-how-it-works)). Problems (exit code 1):

- something in a section that belongs to no rule and is neither its opening paragraph nor a title of a group; a section whose rules have no id. The `[universal]` sections, chapters 1 and 7, the open questions and the appendices are not asked;
- an id that stands twice, or one that the constitution or the enforcement map cites and no rule has;
- a numbered section of the template that is missing or renamed: commands cite them by number;
- an `Applies to:` line that is not the first below its heading: it is not read;
- a code block that is never closed or holds a heading, and a `rulePattern` of the enforcement map that does not find the ids.

It only notes a pattern after `Applies to:` that matches no file, and a date, a ticket or a spec in a rule. A constitution without that line is in the old form: everything is information, the exit code is 0, and the rules are delivered as they stand. The check cannot see whether a rule is true, stands in the right section or contradicts another, nor a rule written as an opening paragraph.

It runs at the end of `/frg:constitute`, in `/frg:audit`, and in `project-docs.py rules --base` when a task changed the constitution.

**Rules of the area documents.** Every document under `docs/` that has the [structure](setup-and-configuration.md#the-structure-of-a-document), except the overview and the architecture, belongs to an area. Its `Rules` section follows the constitution's sections when one of the files is one of its `Sources` or lies in one; so do the rules of an area document that this section links to. A file in two documents brings both. The block says that a line marked `[confirmed]` binds like the constitution, and that the others were read from the code and confirmed by nobody, that the code may be newer, and that departing from one of those is a question to the user, not a violation. When the prompt names the directory of an approved spec or light plan, or an approved fix is under way, its "Business Rules" come first, so that an agent does not take the old words of a rule for the ones in force. It names the files that no such document covers, test files apart. For a prompt without a code file it only lists the documents.

They have 4,000 tokens of their own and whatever the constitution leaves of its limit, so a full constitution loses nothing. When they do not fit, whole documents are left out and named, those with fewer of the files first; `rules-for.py section docs/orders.md` prints the rules of one, and `sizes` shows how large they are. A project without a document in the structure gets the constitution's rules only.

**Failure.** The hooks never block and decide nothing. When the area documents cannot be read, the agent gets the constitution's rules and one line that says so. When the constitution cannot be read or parsed, the agent is told the rules were not added and you see a line starting `rules-inject:`. When the hook itself fails, you see that line. A missing hook file blocks nothing and is [told once](#when-a-hook-does-not-work). When `constitution.md` or the agent's file is missing, nothing is added. `FORGE_RULES_INJECT=0` turns the delivery off.

**Limits.** Agents of one type started at the same time each get the rules for the files of all of them. Built-in agents get none.

**Checking arrival.** `scripts/forge/rules-arrived.py` reads an agent's transcript and reports which sections and which area documents' rules (`--section docs/orders.md`) were in its context before its first write, and whether all parts came:

```bash
python3 scripts/forge/rules-arrived.py ~/.claude/projects/<project>/<session>/subagents/agent-<id>.jsonl --section 2.0
```

**Cost.** The added text stays in the agent's context and is re-read from the cache on every turn: up to about 20,000 tokens per writer or reviewer.

Source: `.claude/hooks/forge/rules-inject.py`, `scripts/forge/rules-for.py`, `scripts/forge/rules-arrived.py`

### Runner guard

A runner (the agent `runner`, which runs a whole command for the conductor) does not have the project's rules for code in its context, so it hands every change of code to a specialist agent. The hook `runner-guard.py` refuses its `Edit`, `Write` and `NotebookEdit` calls on source files; the refusal tells it to launch the specialist of the file's layer. It is registered in `.claude/settings.json` and runs before every file edit, but outside a light task that waits for your yes (below) it leaves at once unless Forge's agent `runner` makes the edit: the main session, the specialists (also those a runner launches) and a project's own agent named `runner` are then never refused. When a project has both its own `runner` and Forge's, nothing is refused.

**What counts as source.** Every file of the project, in any of its git worktrees, except Forge's records (`specs/`, `bugs/`, `research/`, `audits/`, `decompositions/`, `.claude/`), documents (`docs/` and Markdown, unless they lie inside a `searchScopes` folder of `.claude/quality-profile.json`), the records that file names (`baselineFile`, the documents of `canonicalSources` and `enforcementMap`, the decision fragments) and files git ignores. In a wrapper project every file of the source repository that git does not ignore is source, and the workspace around it holds none. When the project is a folder of a larger repository, the files beside it are judged too; files of other repositories outside the project are not.

**What it does not do.**
- A file written by a shell command is not seen; the agent's instructions forbid it, nothing checks it.
- A session that uses a `general-purpose` agent in place of the runner (see [agents](agents.md#forges-own-agents)) has no guard.

**A light task without your yes.** The same hook refuses every edit of a source file, also by the main session, while the branch is `spec/<directory>` and the `light-plan.md` there is `Open` or has no **Way**. What you or the session want to change besides belongs on another branch. A file written by a shell command is caught at the commit: `task-review-guard.py` refuses a `git commit` while such a task has changed source files that **Not mine** does not name. A commit in another repository or worktree is not judged; a folder the guard cannot work out counts as the project. Neither hook can tell who wrote `Approved` into the page, and both look at the checkout the session started in: one that moves into a worktree later is not guarded there. `light-step.py`, like Forge's other scripts, needs a source folder inside the project.

An error of the hook lets the edit through with a visible line; a missing script does so with [one message](#when-a-hook-does-not-work). `FORGE_RUNNER_GUARD=0` in the environment turns it off, the light task's commit check included.

Source: `.claude/hooks/forge/runner-guard.py`, `.claude/hooks/forge/light_task.py`, `.claude/hooks/forge/task-review-guard.py`, `.claude/hooks/forge/settings-hooks.json`

### Session tier

The plan carries the quality of the code, so a command that plans first looks at what the session runs on. Two parts do it:

- **The hook `session-model.py`** runs before a Bash call. Claude Code gives the model and the effort of a session to its hooks: `model` is "Present for events such as `PreToolUse`", `effort` is there "on models with effort" ([hook input](https://code.claude.com/docs/en/hooks#common-input-fields)). When the command runs `session-tier.py`, the hook writes both, the session's id, the time and whether a subagent calls into `.claude/.gate-logs/session-model-<session>.json`. Git ignores the folder. Each session has one file, overwritten each time; files of other sessions older than a day are removed. When the session has entered a git worktree, the note is written there too. The hook decides nothing and blocks nothing.
- **The script `session-tier.py`** compares them with what the step needs.

| Step | Model | Effort |
|------|-------|--------|
| Planning: every command above | `MODEL_THINK` (default `opus`) or stronger | `high` or more |
| Building: `/frg:light` with a plan that is `Approved` or `Complete` | any | any |
| Your yes: a plan that is `Open` while its **Next** says only `Step 3.6: the user's approval` | any | any |

Models are compared by family, haiku < sonnet < opus < fable, wherever that word stands in the name, so the names of other providers work; `best` and `opusplan` count as opus. A `MODEL_THINK` without such a word (`inherit`, a name of your own): only the effort is compared.

| What it finds | What happens |
|---------------|--------------|
| As wanted, or more | One line; for `/frg:light` also the line for the plan's head, `**Planned by**: <model>, <effort>, <date>` or `**Built by**: …` |
| The model or the effort is below, also when the other cannot be seen | Exit 1: the command stops and shows what runs, what is wanted, and the ways: a new session with `claude --model opus --effort high`, or here `/model` and `/effort`, each confirmed with `s` |
| Below, and you say to go on as it is | Your words go into the head line (`--as-is='<your words>'`) and hold for the rest of the session (a day without a call ends it). The session may not decide this itself; that is a rule in the text, the script cannot tell who spoke |
| Nothing is known to be below, but the model or the effort cannot be seen (no note or one older than an hour, a name without a family, a model without effort) | One line, no stop |
| The directory has no `light-plan.md` | It is said, and the work counts as new |
| A wrong call | Exit 2: the session repairs the call |
| A subagent calls, such as a runner of `/frg:conduct` | One line, no stop: the conductor chose its model |
| `CLAUDE_CODE_EFFORT_LEVEL` is set | One line: it overrides the effort of the session and of every agent, and `/effort` and `--effort` change nothing |

**The key `s`** in the menus of `/model` and `/effort` applies the choice "for this session only"; Enter, or a value typed after the command, saves it as your default ([model configuration](https://code.claude.com/docs/en/model-config)). A new effort holds from your next message on.

`session-tier.py light specs/<directory> --handover` runs after your approval of a light plan. When the session runs above `MODEL_DO` (default `sonnet`) or effort `medium`, it recommends a new session for the build, with the command line and the request. For a plan of one step and at most two product files (counted [as on the scale](light-path.md#the-scale)) it says that a new session costs about the same, and the build goes on without a question; files that it cannot read or count, a folder or a pattern among them, change nothing in the recommendation. Without an approved plan it refuses (exit 2).

`session-tier.py fix [bugs/<file>] --handover` runs beside a diagnosis of `/frg:fix`. Above the same line it names both places for the build, here and a new session, and recommends none; otherwise, and for a subagent, it prints nothing.

The directory may be written `specs/<directory>`, `<directory>`, as an absolute path, as the path of its `light-plan.md`, or as the ticket's key (`GH-7` for `#7`) when the ticket has one plan that is neither finished nor declined; of several the script names all. Work on something new is asked about without it, also on a ticket whose plan is finished: with it the script sees a plan that is built already.

Your words are kept beside the note, for the checkout in which you gave them: after a change into a worktree you may be asked once more.

Source: `.claude/hooks/forge/session-model.py`, `scripts/forge/session-tier.py`

## The check runner: gate.sh

`scripts/forge/gate.sh <name> [-C <dir>] -- <command>` runs a check (type check, lint, build, tests) with its full output written to a log file, and prints only a short result: `<name>=<exit code> (waited Ns, ran Ns) (log: <path>)`, then up to 3 summary lines on success or the first 20 error lines on failure. The lines of `ratchet.py` that are not `ok` are always printed as well: a count above its baseline would otherwise pass unseen. It exits with the command's own exit code, except when [no test ran](#when-no-test-ran). Claude reads the log further only with a targeted search. The point is context: a full test run's output would otherwise fill the session.

`/frg:light`, `/frg:implement`, `/frg:fix`, `/frg:verify`, `/frg:review` and `/frg:conduct` run their checks through it, and `.claude/rules/forge.md` makes it a rule for every session. `-C <dir>` runs the command in a directory relative to the project root, which is how a wrapper project runs checks in its source repository.

Builds and test runs (recognised by a pattern such as `build`, `test`, `pytest`, `cargo test`, `docker build`) count as heavy. A heavy command first takes one of a few machine-wide slots shared by every session and worktree of the repository, and runs at lower CPU priority. This keeps several parallel sessions from building at once and freezing the machine. Slots of dead processes are reclaimed. Each run appends a line to `gate-timing.tsv` in the log directory: the time, the exit code, and which code it saw (the commit and the product files that differed from it, or why that cannot be read).

| Variable | Effect |
|---|---|
| `FORGE_LOG_DIR` | Log directory (default `<project>/.claude/.gate-logs`) |
| `FORGE_HEAVY_SLOTS` | Number of heavy slots (default 2) |
| `FORGE_GATE_SLOT_DIR` | Share slots through another directory, e.g. across several clones |
| `FORGE_GATE_HEAVY` (0 or 1), `FORGE_GATE_HEAVY_RE` | Override the heavy classification or its pattern |
| `FORGE_GATE_MAX_WAIT` | Seconds to wait for a slot before running anyway (default 1800) |
| `FORGE_GATE_QOS` | macOS priority class: `utility` (default), `background` or `none`; elsewhere `nice -n 10` |

### When no test ran

Many test runners end with exit code 0 when they found no test. For a test command (a pattern of its own: `test`, `vitest`, `jest`, `pytest` and the like as a word of the command) that ended with 0 the script reads the whole output:

| What the output shows | Result |
|---|---|
| A test that ran, passed or failed, anywhere | The exit code, as always. One empty package beside others is a pass |
| The runner says that nothing ran | `<name>=NOT MEASURED: no test ran (<its line>)`, exit 1, also in `gate-timing.tsv` |
| Every test was skipped | Exit 0 and the line `all <n> tests skipped: nothing is proven by them`: a test that needs credentials skips itself so that the run passes |
| Nothing ran, and the command itself allows that (`--passWithNoTests`, `--pass-with-no-tests`, `-DfailIfNoTests=false`) | Exit 0 and a line. The option inside a package script does not count; put it into the command when an empty run is right for the project |
| Nothing the script knows | The exit code, as always |

`NOT MEASURED: no test ran` is neither a pass nor a failure. `/frg:implement`, its batch gate and `/frg:verify` treat it like a project without a test runner: SKIP, named in the report, no repair attempt, no issue. `/frg:review-pr` puts it under "Not reviewed". The close of `/frg:light` and `/frg:fix` asks for a line about it under "Checks not run" and says that there is nothing to repair; `/frg:finalize` lists it there too.

Known are vitest, jest, mocha, ava, `node --test`, playwright, pytest, unittest, Maven Surefire, swift, and turbo and pnpm around them, each checked against its real output. go, cargo, dotnet, phpunit, rspec and cypress are known from their source or documentation and were not run.

**What it does not find**
- A run that prints nothing: `mvn -q`, `playwright test --pass-with-no-tests`, `npm run test --if-present`; also `pnpm -r test` when no package has the script.
- `node --test` with a file that holds no test, or with a name filter that hits nothing: node counts the file as a passed test.
- `go test` without `-v` when every test skipped itself, cypress when every test is pending, and gradle, whose output does not tell these cases apart.
- A script in place of the tests that only prints a text.
- A name filter that hits nothing in vitest or jest is reported as "all skipped", as they print it.
- The other way round: an empty package beside one whose runner the script does not know counts as "no test ran".

Source: `scripts/forge/gate.sh`

## The project binding: quality_profile.py

The code-quality scripts below are generic. Everything project-specific they need (search scopes, glob patterns, thresholds, the integration branch, where the registry table lives) comes from one file, `.claude/quality-profile.json`. Two rules make the scripts safe to ship before a project has filled that file in:

- A key whose value is empty (`[]`, `{}` or `""`) is **unset**. The script prints one line saying so and exits 0, and the command does that step by hand (the "manual form").
- A missing binding file counts as every key unset. Each script prints `no .claude/quality-profile.json; run python3 scripts/forge/quality_profile.py init` and exits 0. Only an existing but invalid file is an error.

`quality_profile.py` itself has four verbs. `init` writes a skeleton with every key empty; `/frg:setup-wizard` runs it with `--integration-ref origin/<default branch>`, which also sets the integration ref (and, in a wrapper project, `sourceIntegrationRef` from the default branch the source repository's `origin` names; it says so when there is none to read) and turns the audit gate on (an audit after every 3 merged feature specs). `validate` checks types and paths, and reports a misspelled Forge key, so a typo cannot silently switch a mechanism off; any other key it does not know is the project's own and is only named; `/frg:setup-wizard`, `/frg:constitute` and `/frg:onboard` run it after filling keys. `scopes` prints the search scopes (`searchScopes` minus `generatedDirs`), which `/frg:specify`, `/frg:plan`, `/frg:research`, `/frg:implement`, `/frg:fix`, `/frg:review`, `/frg:verify`, `/frg:audit` and `/frg:decompose` use to bound their searches. `consumers` checks that every key is actually read by some Forge file (a maintenance check).

In wrapper mode, scripts that inspect product code run git in the source repository (`SOURCE_ROOT`), and product paths read by those scripts (`newExports.patterns`, `hubFiles.paths`, ratchet redefinitions) are relative to the source root. `searchScopes` and `generatedDirs` are workspace-relative, though source-root forms and `*` wildcards are accepted. Revisions default to `sourceIntegrationRef`, else `integrationRef`. Scripts about specs, audits and tasks stay in the wrapper. Which key does what, and who fills it, is covered in [setup and configuration](setup-and-configuration.md).

Source: `scripts/forge/quality_profile.py`

## Checks of specs, plans and tasks

### spec_lint.py

One script with six verbs, each used at a different point of the feature flow ([spec to tasks](feature-flow-spec-to-tasks.md)).

**`lint`** checks the structure of `spec.md`. Blocking findings: acceptance criteria ids that are duplicated, have gaps, or are written in a loose form (B1); a reference to an AC the spec does not define (B2); a `§` reference to a section that does not exist (B3); a code block that is never closed (B4); and, in the newer spec format, a label id that is not in Forge's label set (B5, for example an invented `KD-2`). Advisory findings: the same noun with two different numbers (A1), vague non-functional words such as "fast" or "scalable" with no number or standard (A2), badly formed `file:line` citations (A3), and unknown ids in other tables or text (A4). It writes `gates/spec-lint.txt`. The spec-gate runs it before the reviewer and after every fix round; blocking findings are fixed and recorded, advisory ones go to the user at the HARD GATE.

**`hash`** computes a fingerprint of the spec (leaving out the status and approval header lines). The spec-gate records it after each review round (`--record`, which also saves a copy of the spec as reviewed), notes fixes made after that round (`--unreviewed`), and at the HARD GATE checks whether the spec changed since it was last reviewed (`--check`). `/frg:plan` checks it too, and the plan reuses earlier user answers only while the hash is the same. This is how the user learns that a spec was edited after its review.

**`scope`** prints the size signals of a new-format spec (too many acceptance criteria for a feature spec, too many affected-area rows for a structural one). `/frg:specify` runs it once the criteria are written and applies the feature-size rules.

**`labels`** runs the label checks on `plan.md`. `/frg:plan` runs it at the end and fixes the blocking findings.

**`reuse`** lists the Reuse Map decisions of `plan.md` and the Reuse lines of the task files that are worded as a copy ("following the pattern of X", "like X", "same shape as"). Each one is `undecided`, `stated` (the entry itself gives a copy count or "not a copy") or `decided` (a row in the plan's "Copies and Hubs" table settles it). The plan-gate and the breakdown-gate (with `--tasks-only`) count the copies behind every undecided or stated entry. Exit 1 when anything is undecided.

**`reader`** checks the plain-language version of a spec or plan that the user approves from, and its list of approval items: no codes without words around them, no `file:line` references, every AC and decision mentioned, each item well formed (2 to 4 options with the recommended one first; none recommended for a value only the user knows), and at least one item in the first round, so that nothing is approved without you (with `--later-round`, for a round after the first, the file may hold exactly `No items.`). The approval step runs it until it exits 0.

Source: `scripts/forge/spec_lint.py`; `.claude/commands/_independent-gate.md` ("Spec-gate checks"), `_approval.md`, `_plan-checks.md`, `frg/specify.md`, `frg/plan.md`

### spec_paths.py and verify_citations.py

These two make the spec-gate reviewer check the spec against real code, and make the reviewer's findings checkable.

Before the reviewer starts, `spec_paths.py` collects every repository path the spec (and the `/frg:specify` run report) names, resolves each one, and writes `gates/reviewer-inputs.txt`: the files to verify, paths that were cited but not found, the author's lines about validation and normalisation, and a fixed security focus. The reviewer reads it first.

`verify_citations.py spec` checks every `path:line` citation in the spec: the file exists, the lines are in range, and a quoted citation really appears there. Its failures go to the reviewer as candidate findings; they do not block by themselves.

After every review round, `verify_citations.py report` checks the reviewer's report. Each finding must carry at least one quoted citation (`path:N` plus the verbatim code), and the quote must be found in those lines. Findings tagged as security-floor may only be recorded, deferred or rejected with a disposition that itself quotes the cited code. Failing findings go back once to the reviewer with "correct citations only"; one that still fails is marked unverified and is not acted on, except that an unverified Critical stays open and goes to the user. Because a fix round moves spec lines, a citation of the spec that no longer matches is also checked against the saved reviewed copies.

`spec_refs.py` is the shared library behind both (citation syntax, path resolution, quote matching); it is not run directly.

Source: `scripts/forge/spec_paths.py`, `scripts/forge/verify_citations.py`, `scripts/forge/spec_refs.py`; `.claude/commands/_independent-gate.md`

### decomposition.py

Checks the file of [`/frg:decompose`](other-commands.md#frgdecompose-divide-a-large-request-into-parts) and holds your approval of each ticket.

| Call | What it does |
|------|--------------|
| `check <file> --for reader` | The section "Added by the session" with your answer, the tree against the tickets, and every section of each ticket; each result has its `Check:` |
| `check <file> --for owner [<n>]` | The same (with a number for that ticket only), and the scope table and the reader's findings: a place that is there already has its `file:line`, one that is not done has your answer |
| `check <file> --for create [<n>]` | The same, and a valid approval; with a number for that ticket and the containers above it. What it depends on is created or approved too |
| `approve <file> <n>` | Writes the date and a checksum of the ticket's heading and sections, when `check` finds nothing and no check of the ticket is open |
| `ticket <file> [--for owner]` | The `ticket.md` of an [unclear request](light-path.md#an-unclear-line): the sections, the scope table and a valid approval; with `--for owner` without the approval. `approve <file> 1` approves it |
| `status <file>` | One line for each ticket: existing, created, approved, changed since the approval, not approved |

An edit of the text makes the approval invalid; the notes below a ticket and its line in the tree, with the order, are not covered. In a `ticket.md` the scope table is covered too. A check that is still open (`Check: open, <who> decides`) stops the approval and the creation, in both kinds of file, and what depends on such a ticket waits with it. Of a ticket that has its key in the tree nothing is asked any more. Exit 0 with `ok`, 1 with one line for each fault, 2 for a wrong call or a file that cannot be read or written. It cannot tell who gave the approval, or whether the text was read.

`light-step.py` asks for the same: in a light plan that is still `Open`, `rules` refuses while the head has no **Request** line, or says `unclear` and `ticket.md` is missing, has a fault or is not approved (a `ticket.md` that is there is checked whatever the line says, and a line that was committed as `unclear` once keeps asking for it); `check` does so while building. A plan approved before 1.90.0 has no such line and passes. `/frg:specify` runs `ticket` before it writes, when the report says `unclear` or the file is there.

Source: `scripts/forge/decomposition.py`; `.claude/commands/frg/decompose.md`, `.claude/commands/_task-forming.md`

### audit-gate.py

The audit gate stops new feature work from piling up on top of unaddressed structural problems. Its state is computed from git history each time, never stored. When it blocks, why, and what the user may do are in [other commands](other-commands.md#the-audit-gate); the keys are in [setup and configuration](setup-and-configuration.md#6-the-quality-profile).

| Verb | What it does | Exit |
|------|--------------|------|
| `status` | Prints the state. | 0 whatever it is |
| `start-line` | Run by `/frg:light` and `/frg:research` at their start and by `/frg:specify` before a new spec. Prints the header line the spec or the light plan records. `--remediation` names the blocking issues (or themes) a remediation spec fixes. | 0 when open or advisory; 1 with the reasons when blocked |
| `check-pr --base <ref>` | For CI: fails a change that adds a spec or a light plan while the gate is blocked, unless it carries a remediation line or started legally. No Forge command runs it; wiring it into CI is up to the project. | 0 or 1 |
| `triage-check` | Validates the triage table of an audit report after the issues are filed. | 0 or 1 with one line per problem |

With `auditGate.mode` set to `advisory`, `start-line` prints the header line and exits 0 with the reasons on stderr, and `check-pr` passes and names them. The default is `blocking`. An unset `auditGate` prints one line saying so and exits 0; a binding without the key is an error (exit 2). When the issue tracker cannot be reached, the open-issues part is reported as unknown and does not block.

Source: `scripts/forge/audit-gate.py`; `.claude/commands/frg/specify.md` (step 0.4), `.claude/commands/frg/audit.md`

### audit-register.py

Keeps `audits/register/` for `/frg:audit`: what the audit found, kept across audits and developers. The rules (new code against old-code debt, the limits, the 30-day retention, the union merge) are in [other commands](other-commands.md#report-themes-and-learning).

| Verb | What it does |
|------|--------------|
| `rules` | Lists the rule ids a finding may carry. |
| `add` | Registers the audit's findings in rank order; a known one gets another "seen" line. |
| `check` | Marks each open finding seen or closed by whether its quoted line is still in the file. |
| `accept`, `close` | Record a decision by hand. |
| `compact` | Drops what closed or cleared more than 30 days ago. |
| `list` | Prints the open findings, the accepted count and the ten files with the most debt. |

Source: `scripts/forge/audit-register.py`, `.claude/commands/frg/audit.md` (Phase 1 step 6, 4.4)

## Code quality checks

### ratchet.py and count-tools.py

A ratchet is a problem the code base cannot fix all at once, turned into a number that may only go down. Each ratchet in the binding has a name and a shell command that prints one integer (for example the duplicated-line count of a clone detector such as jscpd, or the number of lint suppressions), and its baseline is committed in the baseline file (`{"baselines": {"<name>": <count>}}`, written by `update`).

- `check` compares every count with its baseline. An old baseline says nothing about who made a count grow, so every command that judges a change gives the commit the change started from (`--added-since`), and a count above its baseline is held against the lines added since:
  - `GREW`: a place that the ratchet's `locationsCommand` names is an added line, or the baseline was measured at the very commit the change started from. It is Critical (the change added duplication or a suppression), unless you decided to keep what grew it.
  - `ABOVE BASELINE`: none of the places is an added line, or the place is not known, because the ratchet has no `locationsCommand` or it names no lines. It is a Warning that the review settles at once by looking at the added lines and at what the change removed or made longer: a file can grow past a limit that is counted at its first line. It does not fail the check.
  - `NOT MEASURED`: the command could not run, with the reason. The check fails, since nothing was measured, but it is no finding; it stands under "Checks not run".
  - `ok` and `LOWER` as before. `/frg:review`'s structural check and `/frg:verify` run it through `gate.sh`. Repetition in test files is a Warning, unless a rule of your project that names test code is stricter; when it made a count grow and one shared helper takes it out, it goes to the fix round. If it is still there at `/frg:finalize`, the baseline is raised, so that the next feature is not blamed, and you see it as an open item. Any other growth left at that point keeps its baseline and is an open item too.
- `update` lowers baselines (it never raises one; raising a baseline is an edit of the file by hand, for growth you decided to keep; `/frg:finalize` makes it, and `/frg:fix` for its own fix). `/frg:finalize` runs `check` and then `update` for every `LOWER`, and commits the baseline file.
- `rebase` is for wrapper projects, whose baselines live in the wrapper while other people merge into the source repository. It takes the current counts as the baselines, also higher ones, and records the source commit. It refuses when the source tree has changes or commits of its own, so a feature's growth never becomes the baseline. The conductor runs it before a plan.
- `report` produces the measurements table of an audit, with the previous audit's numbers and the trend. `/frg:audit` uses it in its structural lens.
- `copies` is the copy trigger: for given files, it lists every block of logic that already has two or more copies (from the clone ratchet's group listing). `/frg:plan` runs it on the files the plan touches; the plan-gate and breakdown-gate run it on blocks a decision says to repeat; implementer agents run it before copying a neighbour's pattern; `/frg:fix` runs it so a fix reaches every copy; the task review and `/frg:review` run it on the lines the change added. A listed group the plan did not decide (a shared definition, "not a copy" with a reason the code bears out, or the user's answer) is Critical.

**A new suppression is tried before it is defended.** A comment or annotation that switches a check off (`eslint-disable`, `@ts-ignore`, `# noqa`, `# type: ignore`, `//nolint`, `@SuppressWarnings`) often switches off nothing: it was copied from a neighbour, or the rule is off already. The implementing agent takes out each one it added, runs the check on that file and puts back only what the check asks for, with the check's error line as proof (`Suppression: <file:line> — without it: <error>`, kept in the task's notes). The code review asks for that line. You are asked only when a needed one grows a ratchet; your answer lets `/frg:finalize` raise the baseline (`/frg:fix` does it itself). Without a command for the check nothing can be proven, so none is added. A trial that is cut off in the middle hides nothing: a needed suppression that is missing makes the lint fail.

Many linters report unused suppressions themselves: ESLint `--report-unused-disable-directives` (in the flat configuration `linterOptions.reportUnusedDisableDirectives`, a warning by default), mypy `warn_unused_ignores`, Ruff rule `RUF100`, Pylint `useless-suppression` (off by default), golangci-lint `nolintlint` with `allow-unused: false`. TypeScript reports an unused `@ts-expect-error`, never an unused `@ts-ignore`. `/frg:onboard` suggests the option; you switch it on.

When `ratchets` is unset, which is the state after setup, every mode says so and exits 0, and the copy checks fall back to a text search. Ratchets are filled in by hand when the project adopts a clone detector or a counted rule; give each a `locationsCommand` (every counted place, one `file:line` a line: a list that is cut short hides growth) beside its `countCommand`.

`count-tools.py` is the toolbox for writing ratchet commands: it reads a number or sums from a JSON report, counts regex matches in tracked and new files, and turns a jscpd report into duplicated-line counts, renamed-clone counts, similar-function pairs and copy groups. It can leave out clones that are really redefinitions of the same object, such as a database migration that replaces an earlier one.

Source: `scripts/forge/ratchet.py`, `scripts/forge/count-tools.py`

### git_read.py

`git_read.py` is the shared library every script here reads git through; it is not run directly. It overrides the developer's own git settings (diff prefixes, external diff tools, signatures), reads files in any encoding and names with any characters, and raises an error when git fails, so a check never passes because it read nothing.

Source: `scripts/forge/git_read.py`

### hub-files.py

A hub is a file that most feature changes have to edit: a route list, a composition root, a navigation table. Each feature makes the hub grow by hand. The script reads the last N feature commits on the integration branch and lists files that at least a threshold of them edited (`list`), or tells whether given files are hubs or would become one (`check`). `/frg:plan` runs it on the files the plan touches and decides each hub edit (add a registration seam, or record a reason). `/frg:review`'s structural check runs it on the spec's diff: a hub edit the plan did not decide is a Warning.

Source: `scripts/forge/hub-files.py`

### check-canonical-sources.py

The canonical sources registry is a table in a project document listing each concept that must have exactly one definition (a derived figure, a business rule, a shared helper, a closed set and so on) and where that definition lives. The script has several modes:

- **No flag**: checks the registry itself. Every cited path must exist and every named symbol must occur in its file, so a rename or move breaks the check. A task that changes the registry document runs it with its lint step.
- **`--concepts`, `--rows <regex>`**: lookups. Implementers and reviewers read the registry by concept instead of loading the whole document; `/frg:research`, `/frg:fix`, `/frg:implement` and `/frg:review` pass these commands to agents.
- **`--forbidden [--base <rev>]`**: searches the code for each row's forbidden form (a regex describing what a bypass looks like). With a base, matches are tagged `added` (this change wrote it) or `kept`. In a wrapper project the nested source repository is searched too, and the base is a revision of it. `/frg:review` passes the result to its reuse check; the plan-gate uses it for registry rows the plan adds.
- **`--plan <plan.md>`**: flags Reuse Map rows whose search found a registered definition that the decision ignores or turns down, and "Copies and Hubs" rows that keep two or more copies without a seam. The plan-gate checks these rows, and the approval step turns each into a question for the user.

Source: `scripts/forge/check-canonical-sources.py`

### new-exports.py

Lists every exported symbol a change adds, using per-language patterns from the binding. It judges nothing. Its purpose is to make the reviewer do its own reuse search instead of trusting the implementer's notes: the task reviewer (`/frg:implement`, and `/frg:fix` for its own review) and `/frg:review` get the list and search for an existing equivalent of each new export themselves. A semantic duplicate is Critical. A name that another file already declared and still declares is listed with that file, as a likely copy; one that three or more files declare counts as a convention and is not. When the patterns are unset, the reviewer lists new exports from the diff by hand.

Source: `scripts/forge/new-exports.py`

### comment_lint.py

Checks only the comment blocks a change adds or touches. Blocking findings (`C` lines): an id in a comment (AC, spec, task, decision or ticket numbers), a `§` or a reference into a Forge document section, a date next to a word like "verified" or "as of", a branch name, a new doc comment longer than 6 lines, a type annotation inside a TypeScript doc comment, and text about future work ("in a later task"). Advisory findings (`A` lines) include long comments that must state a contract, files that are more than about a third comments, history words such as "previously", and a line number of code (`foo.ts:120`, "lines 10-20"), which the next edit of that code makes false; whoever repairs such a comment names the symbol instead and clears every line number in it. Lines of more than 1,000 characters are not searched for one. An `A` line never stops a run and never waits for you: the reviewer reports it as a suggestion at most. In wrapper mode it also checks added lines of product Markdown files for spec ids.

The code reviewer agent gets its output during the task review (checklist item on comments), and `/frg:review` runs it over the whole spec (and `/frg:verify` again after the fixes). Each `C` line is Critical unless the reviewer marks it a false positive with a reason, which is recorded in the task's Completion Notes. `stats` prints comment measurements of a change.

Source: `scripts/forge/comment_lint.py`, `.claude/checklists/task-review.md`

### comment-claims.py

A comment that names other code ("called by X", "mirrors the rule in Y") is true when written and becomes false when a later task of the same spec changes X or Y; the per-task reviewer only saw its own task. This script lists, in the files the change touched, every comment, SQL `COMMENT ON` text and Markdown paragraph that names a definition the change created or altered in another file; in a wrapper project also in the documents of the wrapper that the work changed. `/frg:review` gives the list to an agent that reads each block against the final code; `/frg:review-pr` does the same against the pull request head, and a false sentence there is a Warning. It exits 0 whatever it lists, and 2 on a usage or git error.

Source: `scripts/forge/comment-claims.py`

### project-docs.py

Works on `docs/overview.md`, `docs/architecture.md`, the files of `docs/features/`, `docs/api/` and `docs/guides/`, and anywhere else under `docs/` on a file that has the header or mirrors a source directory or file: its path does (`docs/packages/core/auth.md` for `packages/core/src/auth/`), and most of the source files its text names lie there. So your page on how to deploy is not taken for the document of `src/deployment/`, nor one on `infra/` or `scripts/` beside `src/`. Anything else under `docs/` is yours: it is never checked, and only named. Its verbs:

- **`index [--for <paths>]`**: one line per document with what it covers, its sources and entry points, and `stale` when a source changed since. With paths, only the documents that cover them, and `no document:` for a path none covers, with the documents that have a source file in the same directory: the file may belong to one of them. Commands use it to pick the documents to open. Nothing is stored: the index is read from the headers each time, so it cannot fall behind them.
- **`check [<documents>]`**: missing or misplaced sections and header fields; paths, line numbers, symbols and links that do not exist; a document called "(planned)" that exists; then the stale documents with the source files that changed, and two kinds of notes on the rules: `no source:` for a file that decides a rule but is not among the document's sources, `rule not read:` when what decides a rule is something that the document itself lists as not read. What decides a rule stands at its end, after a dash; what the sentence names besides is not checked. Stale documents, these notes and documents in free form are information and do not fail the check.
- **`changed [<documents>]`**: the changed source files as the writer of the documents needs them, for `/frg:refresh-docs`: under each document the files that changed since it was checked, then the files no document covers, which are never left out, also when you limit the run to some documents. Tests in no document are only counted. `--since <commit>` compares with that commit instead, `--for <paths>` lists every file there.
- **`answered <list> <reports>`**: compares a saved list of `changed` with the reports of the writers, who answer for every file: the lines of a document that say what it decides, nothing to say, a rule that belongs to another document, or not read. It prints what goes back to the writer (a file without an answer, a line that does not exist, a document without the file among its sources) and the rules that belong to a document outside the run, for you. It sees that a file has an answer, not whether the answer is true.
- **`rules [specs/<directory>, a file or -] [--base <commit>]`**: compares the documents with the words you approved: a rule added or changed under "Business Rules" stands in its document in exactly these words, marked `[confirmed]`, and the old words are gone; since `<commit>` no other marked rule changed, ended or appeared (in a wrapper project it may be a commit of the source repository: the documents are then compared with the wrapper's commit where the work started). A rule that stands in the constitution is compared there; before you are asked, an entry that would leave the old words of a confirmed rule in force in the constitution or in a document is refused, also when the entry gives only a part of the constitution's line. A rule that stands in both in the same words can end in the constitution alone: the entry then names the document it stays in, and the close checks that it is still there, marked. Lines with similar words in both are named to be read. `check` reports a mark in a wrong place, and a rule that stands twice.
- **`place <source paths>`**: where a new document for the area with these sources goes. `src/billing/` gives `docs/billing.md`; folders of a technical layer such as `services/` or `components/` are skipped, so `src/components/cart/` gives `docs/features/cart.md`; a shared folder is an area of its own (`src/shared/`: `docs/features/shared.md`, `libs/common/`: `docs/libs/common.md`); a file in such a folder of a module belongs to the module (`src/billing/services/invoice.ts`: `docs/billing.md`). In a Java, Kotlin, Scala or Groovy tree `src/main/java/com/acme/billing/` gives `docs/billing.md`. Paths that lie in several places give their common folder and `<area>.md`, for the writer to name. A document the area already has is printed below (`exists:`), and so is one of yours at that place (`the project's own:`); the new one then goes to `docs/features/`.
- **`removed`**: the documents deleted from `docs/` within the last year, each with the command that prints its text. `/frg:onboard`, and `/frg:refresh-docs` for an area that gets a new document, give them to the agent of the area they describe; in `/frg:finalize` and `/frg:fix` the tech-writer runs it itself when it creates a document.
- **`places`**: where each kind of document goes, with `DOCS_LAYOUT` applied.
- **`stamp <documents>`**: writes the `Checked` line, only into a document under `docs/` without problems and without a note on its rules. An older document therefore stays valid until somebody stamps it again, who then adds or reads the file. A link to a document that is not written yet is printed and does not stop it, because documents written together link to each other; `check` counts it as a problem. The line holds a hash of the sources' content rather than a commit, because the commit a document is written on is gone after the feature is squashed.

It checks that a named thing exists, not that the sentence about it is true.

Source: `scripts/forge/project-docs.py`, `.claude/commands/_project-docs.md`

### review-request.py

Prints what the [independent review](autonomous-mode.md#the-independent-review) gets before a push: the request and the ticket, quoted; your answers; the copies that the plan keeps or calls no copy; and, when there are any, one sentence that answers and copies are settled. It also prints the business rules agreed for the change, word for word (from the light plan, or the spec on the full path), and names the documents the task changed that the review reads as they were before it. It reads each only from the place Forge writes it to (`light-plan.md`, `ticket.md`, `research-report.md`, `history.md`, `plan.md`). The `ticket.md` of a light task goes along without its table, under a heading of its own; one without a valid approval is named as missing. A heading or an answer inside a pasted ticket stays the ticket's. When it cannot tell, it says which file to put right.

Source: `scripts/forge/review-request.py`

### pr-tree.py

`add <N>` checks the fetched head of a pull request out into the system's temporary directory and prints where. `add '<base>...<branch>'` does the same for local commits, without a fetch, and also prints both commits. `remove <dir>` takes the checkout away with its git metadata, and refuses any directory that `add` did not make for this project; `remove --all` takes every one it made for this project. It is a detached worktree, so your own working tree, index and branches are not touched.

- **Outside the project, always.** Claude Code follows every `CLAUDE.md` and `.claude/rules/` it finds on the way to a file below its own directory. Inside the project, a pull request's `CLAUDE.md` would instruct its own reviewers.
- **The local harness wins** in a standalone project: `constitution.md`, `scripts/forge/` and the working parts of `.claude/` are yours, and so is every `CLAUDE.md`, `CLAUDE.local.md`, `AGENTS.md`, `.mcp.json` and `.claude/` in any folder; the pull request's versions are removed from the checkout and reviewed from the diff. Forge's records (the `.md` files under `specs/`, `bugs/`, `research/`, `audits/` and `decompositions/`, and `.txt` under `specs/`) are removed too, so no reviewer finds the author's spec there. In a standalone project that is a folder of a larger repository all this happens in that folder, and `add` prints its place as `project:`; `PR_CHECK_COMMAND` runs there. In a wrapper project the source stays as the author has it, with your harness beside it.
- **An unknown author's files do nothing**: no git hook runs, no LFS file is downloaded, and a symbolic link becomes a plain file.

An interrupted `add` removes what it made. A checkout that a stopped review left behind is removed by the next one after a day. Your other worktrees are never touched.

Source: `scripts/forge/pr-tree.py`

### check-enforcement-map.py

The enforcement map is a table that, for every rule of the constitution, names what enforces it: a lint rule, a test file, a checklist item or harness rule, a ratchet, or `review-only`. The script confirms every rule has a row and that every named mechanism exists (the lint rule id is in the lint configuration and not switched off, the test file exists, the checklist is on, and so on). `/frg:constitute` runs it after filling the binding; `/frg:audit` runs it and treats each problem as a structural finding, and proposes a machine check for a `review-only` rule that was violated in two audits in a row. A gate file that is a command of `.claude/commands/frg/` counts together with the shared parts `_*.md`, since a release may move a step from a command into a part. What stands in a code fence is an example and is not read.

Source: `scripts/forge/check-enforcement-map.py`

### check-decision-records.py

For projects that keep a decision log, this keeps parallel branches from colliding on one shared file. The old log is frozen at a date; new decisions go into one fragment file per unit of work (a spec, a fix, a chore). The check fails when a branch adds a row dated after the freeze to the old log, when a fragment's name does not match the configured pattern, or when a fragment's table is malformed. A fragments directory that does not exist counts as empty (a clone has no empty directories), and a line names it, so a mistyped path shows. `/frg:finalize` runs it when `decisionRecords` is set and stops on problems. In autonomous mode, `--list --grep <regex>` looks up earlier decisions.

Source: `scripts/forge/check-decision-records.py`

## Review records and evidence

These two scripts, plus the task review guard hook above, make "the reviewer approved this task" a checkable fact instead of a claim.

**`task-review.py`** writes and checks `specs/<feature>/reviews/task-<NNN>.md`. At the end of each task review (`/frg:implement` Phase 3.3) the code reviewer runs `record --verdict APPROVE|WARNINGS|BLOCK`, which appends a block with the verdict, the branch and a hash of the task's changed files compared with the task's rollback commit (specs and `.claude/wip.md` are left out). When a Warning is fixed and confirmed by the type check, lint and tests alone, without a new review, `/frg:implement` runs `repair`, which records the new hash under the same verdict. `check` passes only when the last block's hash equals the current code and its verdict is not BLOCK; this is what the guard hook runs before the "complete" commit. In a `/frg:fix` run `record` and `repair` write the same block into `.claude/wip.md`, with the commit the reviewer saw in place of the hash; the squash reads it.

**`check-task-evidence.py`** runs in `/frg:finalize` when the integration ref is set. For every task that became Complete on this branch, it requires: the task file and the index agree that it is Complete, the Completion Notes section holds real text rather than template placeholders, a review record exists whose last verdict is not BLOCK, and (while the branch is not yet squashed) a commit names the task. A task that was Complete in the feature's squash commit needs none when fixes follow. Any missing piece stops finalize. Older features are never re-checked.

**`wip-commits.py`** is the one place where Forge rewrites history. Its verb `branch` rewrites nothing: in a wrapper project it names the branch the code goes to in the source repository, with the commits on it beyond the base branch, or says that the work needs a branch of its own ([when](install-update-files.md#wrapper-mode-end-to-end)). It reads the crash marker, the task review records and git, looks at both repositories of a wrapper project first, and exits 1 without a change when something is not as expected.

- `check` says whether the interrupted run can be resumed or rolled back: the right branch, the checkpoint in its history, no commits of others since, no uncommitted files that nothing connects with the run (exit 3 when that is all).
- `claim --user|--run` records your answer about those files; in a `/frg:fix`, `--user` with names also takes a file of the run that you changed meanwhile. Yours stay uncommitted: no commit of the run takes them, a rollback gives them back, and later tasks and `wave-preflight.py` leave them alone until you commit them.
- `clean` says whether the client's repository is clean but for such files; `stage` stages everything there except them.
- `rollback` stashes what is uncommitted, resets to the checkpoint and gives your own edits back. It names the stash and the commit each branch was at. A commit that a tag or another branch also holds is not lost, so it does not stop the rollback.
- `status --feature specs/<dir>` lists the commits `/frg:finalize` would squash, their base and the state of each repository. After fixes to a feature that was squashed before, they are its squash commit and the fixes; a commit that Forge did not make for the feature stops it, and you say whether it goes into the feature's commit (`--all`) or stays: `--base` or `--source-base` with that commit rewrites nothing up to it and squashes only what is after it. What a merge of the integration branch brought in is not the feature's: the one commit comes on top of it. When something stops the squash, all reasons are named at once. It also compares the code with [the verdict of the full path](#the-verdict-of-the-full-path).
- `squash` makes one commit of them. Between its reset and its commit the old head is kept in `refs/forge/squash/<branch>`, so a squash that dies is finished by the next run; that ref is never pushed. `--source-base HEAD` leaves the client's commits as they are.

### The close of a light task

`wip-commits.py squash --feature` refuses a task of `/frg:light` whose close is not proven, and `status` names beforehand what is missing. Every finding of `review.md` but Info, Low and Suggestion needs a line with its outcome under "Findings" of the plan; findings in older code, follow-ups and those you left are not asked for. And three things are asked of the product code as it stands (documents, Forge's records and the ratchets' baseline do not count):

- It is committed. A changed or new product file that is not would be missing from the commit although the checks ran with it. The user's files (**Not mine** in the plan) may stay as they are; what `.gitignore` covers is not seen.
- `review.md` saw it. What a rebase or a merge brought in is no change of the task.
- At least one check that ran through `gate.sh` saw exactly this code and passed, and no check that ran since the task began failed at its last run, on this code or an earlier one. The same name in another folder is another check. Runs on another branch or in another worktree do not count. A run named `red`, in which a new test has to fail before its code is written, does not count.

Some closes are right without that. They pass with a line in `summary.md` under "Checks not run", which the pull request and the report to you repeat:

| Case | What lets it pass |
|---|---|
| The final review could not run, or you did not want it | `- Final review: <why>` |
| Repairs after the last review | nothing, when the review ran once more; otherwise `- After the review: <the files>: <what changed>` |
| A check fails for a reason outside the change | `- Checks: <its name>: <why>` |
| A check was renamed or given up, or its folder is gone, after it failed | `- Checks: <its name>: replaced by <name>`, or why it is no longer run |
| Which code the review or a check saw cannot be read: a sparse checkout, a submodule with changes, over 1,000 files that differ from the commit | the message names the reason; without it they run again, otherwise `- Final review: ran; the code it saw cannot be read: <why>` or the same after `- Checks: <its name>:` |
| The project has no tests and no lint, or they cannot run here | `- Checks: <why>` |
| You left findings open | their line in the plan with the reason; they stand in the summary |
| Only documents changed | no check is asked for, the review is |
| Begun with an older Forge, or in another clone: the review or the runs do not say which code they saw | they run again, or one of the lines above |
| Wrapper mode | the same, for the code in the source repository; both squashes ask |
| Full path, a declined or divided task | not asked: `/frg:finalize` has its own evidence check, and `status` [compares the code with the verdict](#the-verdict-of-the-full-path) |
| `/frg:fix` | the next section |

When no check has passed, the message names the log folder it read and whether `FORGE_LOG_DIR` is set: a wrapper script of the project's own may write the logs somewhere else.

The script does not know which checks your project needs, only which ran and how they ended (`status` also lists those that passed on earlier code only), and it cannot tell whether a reason is true.

### The verdict of the full path

`/frg:verify` writes its verdict into `verification.md`, and which code it saw. Before `/frg:finalize` writes anything, `wip-commits.py status` reads both. A verdict of NEEDS WORK or REJECTED stops finalize, also when an earlier verify had approved the feature and the spec still says Complete; no line lifts that, only a verify that approves. Then the script compares the committed product code with the code of the report. A product file that changed since stops finalize, with the names of the files: run `/frg:verify specs/<dir>` again, it looks at what changed. In autonomous mode the closing runner returns the same line.

When you want to go on without that, the session adds a line to `verification.md`, with your words, and commits it: `**After the verify**: <files>: <what changed, and your words>`. It covers the files it names and no other; the summary, and with it the pull request, repeats it. The next verify writes the report anew, without the line.

| Case | What happens |
|---|---|
| Documents, Forge's records, the ratchets' baseline changed | nothing |
| A rebase, or a merge of the default branch, without another change of the feature | nothing |
| A source comment that finalize itself corrected, and the run was interrupted before the squash | nothing |
| The report has no verdict that the script can read, or several that differ | a line `not compared:`: the session reads the file and goes on only when it approves the feature |
| The report has no **Verified** line, or its commit is gone | a line `not compared:` with the reason; it does not stop |
| A changed file was not committed when the report was written | the same line, for this file; a changed file beside it stops as always |
| More than three files were not committed then, so that the report does not name them all | the line, for the whole code |
| Fixes after the independent review or on an open pull request (`--again`), and any other after the squash | not compared: they come after the verdict, and the closing runs the checks again |
| A squash that was interrupted, or is done in one of two repositories | it goes on |
| Wrapper mode | the code in the source repository is compared |
| No `verification.md` | not compared: a feature that was never verified has no Complete spec, and finalize stops at any other status |

Limits: a file that was not committed at the verify and still is not is no part of the comparison. A file that your line names may change once more without a stop. A rebase over a change right beside the feature's lines counts as a change. In wrapper mode a source comment that an interrupted `/frg:finalize` corrected counts as one after a rebase of the source branch, because the commit of the verdict is in the other repository. The script cannot tell whether the words are yours.

### The close of a fix

`wip-commits.py squash --wip` refuses a run of `/frg:fix` in the same way, in both repositories of a wrapper project, and changes nothing. The kind of fix makes no difference: one bug, several findings or different behaviour, attended or autonomous. Three things are asked of the product code:

- It is committed, except your files: those changed before the fix, and those you say are yours (`wip-commits.py claim --user <files>`, also a file of the fix that you changed meanwhile). They stay as they are. Where the commit holds the fix's version of such a file, the report says so under **Not checked**. In a wrapper project a source file that you change between the two squashes cannot be claimed: stash or commit it.
- The last code review recorded in `.claude/wip.md` saw it and does not block. Warnings that you continue past do not stop it. After a repair that needs no second review, and after a doc comment corrected by the tech-writer, `/frg:fix` records with `task-review.py repair` that the checks confirmed the change.
- At least one check that ran through `gate.sh` saw exactly this code and passed, and no check that ran since the checkpoint failed at its last run. The rules for names, folders, branches and worktrees are those of a light task.

What could not run, or what you did not want, passes with a line under `## Checks not run` in `.claude/wip.md`: `- Code review: <why>`, `- After the review: <the files>: <what changed>` or `- Checks: <names>: <why>`. The squash prints these lines, and the report repeats them under **Not checked**, because the marker is deleted at the end.

| Case | What the squash asks |
|---|---|
| A fix begun with an older Forge | the review once more, when none is recorded, and a check, when none saw this code |
| After a crash or a compaction | nothing new: the record is in the marker, the runs are in the gate log |
| Every fix was taken back, only Forge's records changed | only that no code is left uncommitted |
| A check or a tool left files behind | they are taken back, or `.gitignore` covers them |
| One of several fixes was taken back | its failed check runs again under its name, or a line says that the fix was taken back; the same for a review that blocked because of it |
| Only documents changed | no check, but the review |
| Claude Code refused to write the marker | there is no squash: the `[WIP]` commits stay |

It cannot tell whether a reason is true, nor whether a repair needed a second review. A document (`docs/`, `*.md`) changed after the review is not noticed.

Source: `scripts/forge/task-review.py`, `scripts/forge/wip-commits.py`, `scripts/forge/check-task-evidence.py`, `.claude/hooks/forge/task-review-guard.py`; see also [build to finish](feature-flow-build-to-finish.md)

## Autonomous-mode helpers

Besides the push guard and the hand-back guard, `/frg:conduct` uses two scripts between phases, before it starts a new writing runner in a worktree:

- **`nested-pending.py <agent-id>`** replays a returned runner's transcript (with the same parser as the hand-back guard) and lists any agent or background shell it launched that has not ended, looking into nested agents up to three levels deep. It prints only ids, kinds, types and timestamps, never commands or text.
- **`wave-preflight.py <worktree> <expected-head> --runner <id>`** checks that the tree is clean: no uncommitted or untracked changes, no `.claude/wip.md` crash marker, no merge or rebase in progress, no stale index lock, and HEAD at the commit the previous runner reported. With `--runner` it includes the nested-pending check. In wrapper mode it checks the source repository too. It also warns, without failing, about old `sleep` loops in the worktree.

If either finds a problem, the conductor waits for the straggler, resumes the previous runner, or stops it; it never starts a second writer in the same tree.

Source: `scripts/forge/nested-pending.py`, `scripts/forge/wave-preflight.py`; details in [autonomous mode](autonomous-mode.md)

## Sizes of finished tickets

**`delivered-sizes.py`** lists the finished tickets on the integration branch, the newest first, with the product files and added product lines of each. `/frg:evaluate` compares a new ticket with the ones of the same kind, because a first estimate forgets what such work brings with it. A ticket is finished when a commit added its `specs/<directory>/summary.md`, or when a commit subject names its issue key; commits of one key are added up. Tests, documents, lock files, generated files and Forge's own scripts do not count, and a moved file counts as added. In wrapper mode only issue keys in the source repository's history count, so features without a key are missing there. With nothing finished it says so and exits 0.

Source: `scripts/forge/delivered-sizes.py`

## Cost and telemetry

**`spec-cost.py`** reads the Claude Code transcripts of the project (main sessions and every subagent) for a time window and reports tokens, dollar cost and wall time per model. It can split the figures by branch (subagent calls are attributed through the `Branch:` field of the conductor's runner prompt) and by phase. With `--all-trees` the independent review's own session counts as phase `review-pr` of the feature it reviewed. `/frg:conduct` runs it after each spec merges, or at the end of the run with `MERGE_MODE` `local` (`--by-phase --all-trees --branch <spec branch> --since <start> --until <end>`) and copies its timing line and total cost into its log; you can run it by hand for any window. The figure is a lower bound: Claude Code's own background calls are not in the transcripts.

**Prices.** Forge ships a price list, `scripts/forge/model-prices.json`: dollars per million tokens for each exact model id, including cache write and read rates, a long-context tier where one exists, and a multiplier for fast mode. It records the date the prices were last checked and the source page. A project's optional `.claude/model-prices.json` adds or overrides prices in the same format. Use it for models called through Amazon Bedrock or another provider: their price depends on your region and contract, so Forge ships none and shows those calls in tokens only. A model without a price is counted in tokens but reported as "cost unknown", never as $0. Update the shipped file when prices change.

Two smaller sources of numbers: `gate.sh` appends one timing line per check to `gate-timing.tsv`, and `context-guard.py --report` prints the current session's context size.

Source: `scripts/forge/spec-cost.py`, `scripts/forge/model-prices.json`

## Browser access: chrome-devtools-mcp.sh

Not a check, but it lives with the scripts. When `/frg:setup-wizard` sets acceptance-criteria verification to automatic or browser-only, it registers this script in `.mcp.json` as the `chrome-devtools` MCP server. When Claude Code starts the server, the script finds a running Chrome's debugging port: first `CHROME_DEBUG_PORT`, then the newest `DevToolsActivePort` file of Chrome, Chromium or a JetBrains IDE (macOS, Linux, WSL), then the conventional port 9222. It then launches `chrome-devtools-mcp` through `npx`. If no port is found, it exits with instructions (set the variable, start Chrome with `--remote-debugging-port=9222`, or start your IDE's JavaScript debugger).

Source: `scripts/chrome-devtools-mcp.sh`, `.claude/commands/frg/setup-wizard.md` (question 9)

## All switches in one place

| Setting | Where | Effect |
|---|---|---|
| `DELIVERY_MODE` | `.claude/project-config.json` | `autonomous` turns on the push guard, the hand-back guard and the conductor start note |
| `PUSH_REMOTE`, `PUSH_BRANCH_PREFIXES`, `DEFAULT_BRANCH`, `SOURCE_REPO_PUSH` | `.claude/project-config.json` | Where the push guard lets agents push |
| `SOURCE_ROOT` | `.claude/project-config.json` | Wrapper mode: where code-inspecting scripts run git |
| `FORGE_PUSH_GUARD`, `FORGE_NESTED_WAIT_GUARD` | Environment | `1` forces the guard on, `0` off |
| `FORGE_RUNNER_GUARD` | Environment | `0` turns off the runner guard and the check of a light task without your yes (they are on otherwise) |
| `FORGE_REVIEW_GUARD` | Environment | `0` turns off the task review guard (it is on otherwise) |
| `FORGE_RULES_INJECT`, `FORGE_RULES_TOKENS` | Environment | `0` turns off the rules delivery; the most tokens of the constitution one agent gets (16000); the rules of area documents have 4,000 more |
| `FORGE_CONDUCTOR` | Environment | `0` turns off the conductor start note for one session; the only switch for it |
| `FORGE_CONTEXT_WINDOW`, `FORGE_CONTEXT_WARN`, `FORGE_CONTEXT_STOP` | Environment (`env` in `settings.json`) | Context guard thresholds |
| `FORGE_LOG_DIR`, `FORGE_HEAVY_SLOTS`, `FORGE_GATE_*` | Environment | `gate.sh` logs, slots and priority |
| `CHROME_DEBUG_PORT` | Environment | Chrome port for the browser MCP server |
| Every key of `.claude/quality-profile.json` | Binding file | Turns each code-quality script from its manual form into its automatic form |
