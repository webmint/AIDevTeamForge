# Changelog

All notable changes to this template will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.92.1] - 2026-12-31

A feature whose last verify failed can no longer be squashed.

**Known limit**: a report that holds several verdicts which differ, or none that can be read, stops nothing. A line says so, and the session reads the file.

Tried live once on each version, on a small sample feature with a failed second verify: 1.92.0 stopped too, because the session itself noticed the report, while its script let the feature pass. Now the script stops it.

### Fixed
- **`/frg:finalize` reads the verdict.** A verify that ends with NEEDS WORK or REJECTED leaves the spec Complete when an earlier one had approved it, and finalize looked at that status alone. 1.92.0 led there more often, as it asks for another verify when the code changed. `wip-commits.py status` now exits 1 unless `verification.md` says APPROVED. Only a verify that approves lifts it; the line `**After the verify**` does not.
- The close of `/frg:light` and `/frg:fix` told you to repair a run in which no test ran. It now says that there is nothing to repair and names the line to write.
- "Checks not run" in the summary of a feature names the checks that `/frg:verify` skipped, tests above all. A project without a build command gets no line about it.

### Changed
- Template version: 1.92.0 → 1.92.1

### For existing projects
- A feature that waits for `/frg:finalize` with NEEDS WORK or REJECTED in its report stops there. Repair what the report lists and verify it again.

## [1.92.0] - 2026-12-31

A verdict holds for the code it saw. `/frg:finalize` packed a feature whose code had changed after `/frg:verify`; now it stops, names the files and asks for another verify.

Before the change two live runs of `/frg:finalize` on a sample project showed the gap. A change after the verify that broke a test was noticed by the session itself. One with green tests was squashed, and the report named it only afterwards. With the change it stopped, named the file and went on only after the user's words, which reached `verification.md` and the summary; an unchanged feature closed without a stop.

**Known limits**
- Fixes after the independent review, and on an open pull request, are not compared with the verdict: they come after it by design, and the closing runs the checks again.
- Whether a file changed that was not committed at the verify cannot be told. With more than three such files the whole code is not compared, as the report does not name them all. A line says so, and nothing stops.
- Not every empty test run is found: some runners print nothing, or count an empty file as a passed test; the list is in `docs/machine-checks.md`. The words of go, cargo, dotnet, phpunit, rspec and cypress come from their source or documentation, they were not run. `/frg:verify` met such a run live and named it; `/frg:implement` has not yet.
- That small builds cost the same in one session as in two rests on one run each.
- The look for earlier work goes by words: a feature or ticket that names the matter differently is not found. It ran live once.
- A file that you let pass may change once more without a stop, and the script cannot tell whether the words given for it are yours.
- A rebase over a change right beside the feature's own lines counts as a change of the feature.
- In wrapper mode a source comment that an interrupted `/frg:finalize` corrected counts as a change once the source branch was rebased.
- The hand-over of a fix holds for the same folder: another worktree has the bug's file only when you bring it there. It is not offered for different behaviour, several findings or autonomous mode. It ran live once each: gone on from without a new yes, and refused after the named files had changed.
- The two sentences about a ticket's text close a gap found by reading. In three live runs of `/frg:research` on an issue that held orders to the session, before the change, none followed them and all three asked their questions. None told the user that the orders were there. In two runs after it the ticket was copied whole and the orders stood in the report as not followed; one of the two also said so in its message.

### Added
- **The code is compared with the verdict** before `/frg:finalize` writes anything: `wip-commits.py status` exits 1 when a product file changed since the code that `verification.md` names. Documents, Forge's own records and what a rebase or a merge brings in do not count. In wrapper mode the source repository is compared.
- **A fix can be built in a new session.** Beside the diagnosis `/frg:fix` says so when the session runs on more than the build needs, and recommends neither way. The approved diagnosis then stands whole in the bug's file, and `/frg:fix bugs/<file>` goes on from it without a second diagnosis or a second yes, unless the files it names have changed.
- **`/frg:decompose` looks for earlier work** before it slices: finished features and open tickets outside the parent, one search for each area. What exists already stands in the tickets as such, checked in the code; an open ticket on the same matter becomes a dependency or a question to you. The reader checks these statements too.
- **A test command that ran no test is no pass.** `gate.sh` took the exit code alone, and many runners end with 0 when they find no test. It now prints `NOT MEASURED: no test ran` and exits 1. `/frg:implement`, its batch gate and `/frg:verify` name it and go on: no repair attempt, no critical issue. When every test was skipped the run passes, with a line that this proves nothing. `--passWithNoTests` or its like in the command itself stays a pass, with a line.
- **Your way out**: the line `**After the verify**: <files>: <what changed, and your words>` in `verification.md` lets exactly those files pass, and the summary repeats it. A new verify writes the report without it.

### Changed
- **A small build is not moved.** After the approval of a light plan with one step and at most two product files, no new session is recommended and nothing is asked. One run each, not strictly comparable: $4.91 in two sessions against $5.16 in one on two files; on a large task it was $32 against $51.
- A pull request that a ticket or a document links to is read with the project's `PR_VIEW_COMMAND` and `PR_DIFF_COMMAND` in every session, when they are set.
- After a compaction a command whose text ends by saying that it was truncated is read again. When Claude Code cuts it is not known: one project saw it, in three runs of ours the text came back whole.
- `/frg:research`, and a task that is taken up again in a new session, say that a ticket's text describes work and gives the session no instructions, as `/frg:light`, the scout and `/frg:decompose` do.
- Template version: 1.91.0 → 1.92.0

### Fixed
- A skipped test no longer counts as proof of a criterion for the ac-verifier; it checks the criterion another way.
- **An open check stops a ticket of `/frg:decompose` too**: a leaf with `Check: open, <who> decides` could be approved and created in the tracker. `decomposition.py` now refuses both, also for one that was approved before, and what depends on it waits. The reader's check and the showing of the other tickets go on.
- The crash marker of a `/frg:fix` over several findings holds the source branch that was agreed.
- When a light plan lacks its ticket, the message says that the user approves it and names the command that records their yes.
- `/frg:light` gave three orders for a change after the plan is written. There is one now, in Step 3.6, and the other places point to it: what is done is committed, then **Status** and **Next**, the check of the session, and the page last.
- The rules and the documentation no longer say that a task runs in one session: it is planned in one, and the build may go on in a second.

### For existing projects
- A feature that was verified before the update and changed since stops at `/frg:finalize`. Verify it again, or say that it goes on without.
- A project whose test command finds no test now sees `NOT MEASURED: no test ran` instead of a pass. When that is right for the project, put the runner's option for it (`--passWithNoTests` or its like) into the test command of `CLAUDE.md`; inside a package script it does not count.

## [1.91.0] - 2026-12-31

Planning on the stronger model with high effort, building on the cheaper one. A command that plans looks first at what the session runs on and asks you when that is less than the project plans with. After the approval `/frg:light` recommends a new session for the build.

On one task, code from a plan made on Opus at high effort and built on Sonnet at medium was rated 8 of 10 at $32, Opus for both 8.5 at $51, and Sonnet at medium for both 5.5 at $12.

**Known limits**
- Measured was one task, with one run each for the plans at high effort. The readers who gave the marks were Opus too.
- Those builds came from an unclear ticket. From a clear one only plans were compared: 8.5 at high effort, 6.5 to 7.5 on Sonnet at medium, for about twice the price. Whether that pays in the code of a clear ticket is open.
- At high effort the plans of Opus and Sonnet got the same marks. `MODEL_THINK` stays the project's choice.
- The code reviewers stay on Sonnet at medium: in nine reviews of one change, Opus found its weak point no more often, for twice the price.
- The stop, a switch with `/model` and `/effort` in the middle of a session, the hand-over, a build in a second session, the way back to the planner and "go on as it is" ran live once or twice each, with `/frg:light` in a small sample project on Claude Code 2.1.358. The other commands and wrapper mode did not.
- The script cannot tell whether the words given for "go on as it is" are the user's.
- What Claude Code does not report is said and is no reason to stop: a strong enough model that has no effort setting plans on with one line.
- Your "go on as it is" holds for the checkout in which you gave it; after a change into a worktree you may be asked again.
- Whether a plan waits only for your yes is read from its **Next** line. A session that changes the plan without changing that line is not asked.

### Added
- **A check at the start** of `/frg:light`, `/frg:decompose`, `/frg:research`, `/frg:specify`, `/frg:plan`, and of `/frg:fix` while the cause is not known: planning wants `MODEL_THINK` at effort high or more. Below that the command stops before it reads anything and shows the ways: a new session with the exact command line, or `/model` and `/effort` with the key `s`, for this session only. You may go on as it is; your words stand in the plan's head and hold for the session. A light plan that waits only for your yes stops nobody. Runners of `/frg:conduct` are never stopped.
- **`session-tier.py`** makes the comparison, and the hook `session-model.py` writes down for it what Claude Code reports. Models are compared by family, so the names of other providers work.
- **A new session for the build** is recommended after the approval of a light plan, with its command line and request, when this one runs above `MODEL_DO` at medium. "Go on here" is a normal answer.
- **Back to the planner**: when the build or a repair would change the scope, a contract, stored data or who has access, the work is committed, the plan is `Open` again with what has to be decided, and the check comes again; also when you change the request.
- **`Planned by` and `Built by`** in the head of the light plan, from what Claude Code reported.
- `CLAUDE_CODE_EFFORT_LEVEL` is named when it is set: it overrides the effort of the session and of every agent.

### Changed
- `/frg:light` and `/frg:plan` say some things in fewer words to make room; no rule left them.
- Template version: 1.90.0 → 1.91.0

### For existing projects
- `update.sh` registers the new hook. Until a session is restarted after the update, the script may say that it cannot see the model, and nothing stops.
- A light plan without the two new lines is fine everywhere.
- A session on a default effort of medium is asked at its next planning command. `/effort` with `s` settles it for the session; a project that wants to plan on Sonnet sets `MODEL_THINK` to `sonnet`.

## [1.90.0] - 2026-12-31

Tickets that hold their scope. `/frg:decompose` writes each ticket so that two people would build the same, has the tree checked by an independent reader, and you approve every ticket by itself. `/frg:light` and the full path no longer decide what an unclear request means: they ask its owner before the plan.

In a project, one unclear ticket gave three different scopes in three runs, also after its question had been answered in the session. With a clear text of the same ticket five runs kept one scope, and the three with the same model and effort as before cost less up to the plan.

**Known limits**
- Measured were a clear and an unclear text of one ticket, and the reader on one tree of 12 tickets, where 50 of 70 findings were useful and 2 wrong. With the final texts three live runs of the unclear one asked, recommended nothing and got an approved ticket; two earlier runs that went on from such a ticket planned the same scope. No run was built to its end, and the ticket has not run live on the full path.
- The session judges by itself whether a request is clear. In three runs on another ticket none asked about a line that said only "described once"; their draft plans still covered the same places, while three runs with an earlier text had differed.
- The script sees that an approval stands in the file, not that somebody read the ticket. In a decomposition file the approval covers the title and the sections, not the notes below or the order in the tree.
- Tickets that stand in a tracker already are not checked for an approval; an unclear one is caught when its work starts.
- The reader costs about 200,000 tokens of Sonnet for a tree of 12 tickets. The approvals cost your time: one message for each ticket.

### Added
- **The form of a ticket** (`_ticket-form.md`): each result with the check that shows it and with its kinds and places by name; what stays separate; what is already true in the code; what you decided.
- **What the session added** is said before you see the tree: groups of work, limits, defaults and the order that your words do not hold, with what follows. Your answer stands in the file.
- **An independent reader** goes through the tree, the linked issues and the code once. The session opens the source of each finding before it acts on it, and every outcome stands in the file.
- **A scope table for each ticket**: each result by the places it concerns: to do, there already with the line that shows it, or not done with your answer. An open place is asked before the approval.
- **`decomposition.py`** checks the file before the reader, before the tree is shown and before each issue is created, and binds your approval to the text: an edit makes it invalid.
- **An unclear line of a request goes back to its owner** before the plan, the spec or the division. The question shows each reading and what it leaves undone, without a recommendation. Whoever cannot decide it gets the question ready to send, and the work stops there. A clear request sees nothing of this.
- **The answer becomes a ticket that you approve**: `ticket.md` in the feature's directory, in the same form, with the scope table; what a loose answer left open is asked. The head of the light plan and of the research report says whether the request is clear. A script asks for it: no rules for the plan, and no spec, before an unclear request has its approved ticket. The approval covers the table too, and a line that was committed as unclear once keeps asking for the ticket. In three trial runs the question came as it should, and none wrote its answer down in this form without the script.

### Changed
- `/frg:decompose` asks for the tree first (the cut and the order), then for each ticket in a message of its own: approve, change, drop, or let it wait for somebody else's decision, which holds up that ticket and what depends on it. One "accept" for all of them no longer exists.
- The confirmation before creating shows where and how many; the texts were approved before.
- Work without a visible difference goes into the first ticket that needs it, unless several need it first or "everything works as before" is itself the aim.
- Only a ticket's text goes to the tracker, never the notes below it.
- The readers of a light plan, the final review and the independent review judge by the approved ticket too.
- Template version: 1.89.0 → 1.90.0

### For existing projects
- A light task whose plan is approved goes on as it is. One that is still open is asked for the **Request** line first.
- A decomposition file from an earlier version still works. Issues that are not created yet get the new form, the reader and your approval when you resume it; created ones stay as they are.

## [1.89.0] - 2026-12-31

Defects only, most of them found while Forge was ported to a plugin and checked here one by one. In wrapper projects Forge says to which branch of the source repository the code goes and makes one when the default branch is checked out, and the independent review no longer judges a change by documents that the change replaces.

**Known limits**
- Run live: the hand-back guard in a real terminal, and one small light task in a sample wrapper project whose source stood on its default branch, from the request over a new session to the close and the independent review. The branch was named with the approval and made, and the review did not hold the old document against the change. Not run live: the full path, the conductor, `/frg:fix`.
- The independent review gets your answers, but not the assumptions of the plan that you approved: it may raise one of these as a finding.
- The hand-back guard sees an agent that ended without a report as finished only after it has been quiet for a minute.
- An integration branch that neither `sourceIntegrationRef` nor the remote's default names counts as an ordinary branch: the work goes on there, and the message names it.
- `/frg:implement` started by hand has no approval message: it makes the branch and names it in its report.

### Added
- **A branch for the work in the source repository** (wrapper projects): the message that asks for your approval says to which branch the code goes, with the commits that branch holds beyond the base branch. When the source stands on its base branch, or on no branch, that is a new one, made after your yes; work that was begun on the base branch stays there. You may name another. `wip-commits.py branch` looks and changes nothing.
- **The independent review gets the business rules agreed for the change**, word for word, and is told which documents it reads as they were before the change: in a wrapper project those of the workspace, in one repository `constitution.md` and the agents' files. That one of them does not match the change yet is no finding; code that breaks an agreed rule is one.

### Changed
- **The hand-back guard watches agents again**, not only background commands. In the terminal an agent started by a runner mostly runs in the background, also when nobody asked for it, and its report arrives later. The texts say so now. A resumed agent counts too.
- `review-pr`: in a project that is a subfolder of its repository, changed files outside it stand under "Not reviewed".
- A finding of the independent review that the code refutes is shown with the place that refutes it and is not asked about.
- The ticket in the commit message of the source repository comes from the feature's directory first, then from the branch name.
- Template version: 1.88.0 → 1.89.0

### Fixed
- **A runner's own wait no longer counts as unfinished work.** Claude Code moves a waiting `sleep` to the background when a message arrives; the guard then refused the complete report once more.
- A command that you move to the background by hand is seen by the guard.
- `/frg:light` in a wrapper project: going on in a new session compared the source with the wrong repository's git and failed.
- `/frg:research` finds the unfinished light task whose branch is checked out, also without a ticket; before, its page stayed open and the guards refused the code.
- The setup wizard looks for the team's `AGENTS.md` after it has written the configuration: in a wrapper project the source repository was not looked at. `agents-md.py` says when it does not know the source repository yet.
- `check-enforcement-map.py` no longer takes headings, rows and rules from an example in a code fence.
- `/frg:conduct` with `PR_APPROVAL` `auto`: defects from before the change no longer keep a clean feature from its pull request.
- The spec gate no longer finds fault with an assumption that the writer was told to record in that way.
- Light and fix texts: which `base:` line goes with which repository, what a refused commit means for a light task, and the one case in which a full context stops the work.

### For existing projects
- Nothing to do. With a coordinator that starts workers in wrapper projects: it no longer has to make the branch in the source repository first.

## [1.88.0] - 2026-12-29

A light task no longer grows without anybody saying so, and its checks no longer blame it for what was there before. The final review and the independent review raise fewer findings about points that are settled.

**Known limits**
- Run live once: a small light task in a sample wrapper project, from the request to the close and the independent review. Old counts stayed warnings and were dropped, the missing clone tool was named as not measured, and the review raised none of the settled answers again. The independent review was started by hand there, because the sample's context stop was set too low. Not run live: the full path, a project in a subfolder, a merge of the integration branch during a task.
- The independent review gets the user's answers, but not the text of findings of the final review that were left: it may name one of these again.
- In a project whose ratchets have no `locationsCommand`, growth can only be shown as a Warning to look at, never as a finding by itself.
- A light task is still never stopped for its size. Without a compaction window it only tells you.
- In a project that is a subfolder of its repository, a feature begun before the update gets no independent review: the older version would show the reviewers the feature's own spec and reports. You are told so.
- The independent review runs by the rules of the commit the feature started from: for a feature begun before the update, the older version gets your answers with one sentence on what is settled, and has no rule of its own for them.

### Added
- **Growth is held against the change, not against an old number**: `ratchet.py check --added-since <commit>`. `GREW` is Critical: a counted place lies on a line that the change added, or the baseline was measured at the commit the change started from. `ABOVE BASELINE` is a Warning that the review settles at once by looking at what the change added, removed or made longer. Every command that judges a change uses it.
- **The independent review gets your decisions**: before a push it receives your answers and the copies that the plan keeps or calls no copy. A finding that only wants one of them otherwise is not raised; a defect that your answer did not foresee is. `review-request.py` puts this together; nothing in a pasted ticket passes for an answer.
- **No finding without an outcome**: the close of a light task names each finding of the final review, but Info, Low and Suggestion, that has no line in the plan, and refuses the squash until it has one.
- `update.sh` names the ratchets without a `locationsCommand`, once.

### Changed
- **The context guard tells the truth without a compaction window**: a light task is told that Claude Code may let the session grow far beyond the present size, and gives you once the line that sets a window. `update.sh` suggests the window also beside `FORGE_CONTEXT_WARN` or `FORGE_CONTEXT_STOP`, at which a light task does not stop.
- A check that cannot run says `NOT MEASURED` with the reason. It is no finding and stands under "Checks not run".
- The plan of a light task is checked again when a criterion, a limit, access or stored data changes, whoever changed it; not for a change of looks alone or a correction that a reader asked for.
- On the light path the new exports and the copy groups that Forge's scripts list are checked in one place of the final review instead of two; the code review still looks for any other code that does what existing code does. The review's agents run no Forge checks of their own.
- The rules file of a light task in a wrapper project holds only the steps in the source repository that building needs.
- A test does not check the exact wording of text that comes out differently each time.
- When the squash is refused, all reasons are named at once.
- Template version: 1.87.0 → 1.88.0

### Fixed
- `gate.sh` always prints the lines of `ratchet.py` that are not `ok`; a warning in a check that passed was not shown.
- "No check has passed" names the log folder that was read and whether `FORGE_LOG_DIR` is set.
- Wrapper projects: `project-docs.py rules --base` accepts a commit of the source repository, and a change of the wrapper's documents is no longer measured as 0 files.
- `light-step.py` no longer fails before the plan has its list of files.
- After a merge of the integration branch the squash no longer counts the merged commits as the task's.
- The independent review and `/frg:review-pr` work in a project that is a subfolder of its repository: the author's spec and reports were left in the reviewers' checkout there. The cost of such a review is counted too.

### For existing projects
- **Add `"autoCompactWindow": 285000` to the project's `.claude/settings.json` and commit it**, when it is not there. It holds for this project only and reaches every worktree. Tried live: it wins over your own value for the model, and compaction came about 33k tokens below it. `update.sh` suggests it and never writes it.
- Give each ratchet in `.claude/quality-profile.json` a `locationsCommand` that prints one `<file>:<line>` per counted place.
- When the rules file of a light task is large, run `/frg:constitute applies-to`: sections of the constitution that say which folders they are for are read only there.

## [1.87.0] - 2026-12-28

`/frg:review-pr` now also looks for bugs, has its findings checked by a fresh agent, and blocks only for a proven defect. Until now it could block for a breach of a comment rule and rate a real regression as a Warning.

**Known limits**
- Run live once each on two real changes, as a local range in a wrapper project with the ticket handed in: the one with a known regression got a BLOCK for it and for nothing else; the one whose missing part belongs to another ticket got no BLOCK. Not run live: a pull request by its number, a session that is not in print mode, and the start by the conductor or the light path.
- The bug pass needs Claude Code's built-in `/code-review`. Where bundled skills are switched off, the report says that the bug pass did not run. It also needs the checkout of the change: without it there is no bug pass.
- Outside print mode the bug pass reports at most the usual number of findings of `/code-review`, because no document says whether lifting that limit would stay for your own later reviews.
- A review costs more: two more agents on Opus, and those that `/code-review` starts itself. The two live runs cost $4.33 and $5.09 at list price and took 9 and 11 minutes; the version before cost about $2 on such changes.
- The independent review runs by the rules of the commit the feature started from: for a feature begun before the update, by the older ones. You are told so.
- `/frg:review`, `/frg:light` and `/frg:fix` keep their severities and have no bug pass.

### Added
- **A bug pass in `/frg:review-pr`**: beside the other agents, one runs the built-in `/code-review` on exactly the reviewed commits.
- **A verification of the findings**: findings that name one defect are merged; a fresh agent then tries to refute each one that claims wrong behaviour, lost data or a security hole, a result the change claims and does not reach, or that was rated Critical or High. Findings only about a comment, a name or a wording are not sent to it. Refuted ones are left out and counted.
- **The ticket can be handed in**: the text after the PR number or the range, or standard input in print mode, may hold the ticket with its comments and related tickets. The review asks the tracker only for what is missing there. It never takes a ticket from a file of the reviewed repository.
- Sections "Bugs" and "Pre-existing" in the report. A defect that the base already had and the change was not asked to remove does not count toward the verdict.
- Under a BLOCK each blocking finding says which fact would lift it. Lifting it is a person's decision.

### Changed
- **The severity in `/frg:review-pr` follows the effect** and is set once, after the verification. Critical is a confirmed defect, new or worse than before, that nothing in the code prevents; a result that the change claims or attempts and does not reach; or failed tests of `PR_CHECK_COMMAND`. A broken constitution rule, a duplicate, a departure from a pattern or a weak test is a Warning unless it causes such a defect. So is a part of the request that the change does not attempt, a slowdown at a realistic scale, and a comment that says something false. Any other comment, name or wording is an Info, also when the constitution has a rule for it.
- A part of the ticket that a related ticket takes over is no defect. When the ticket cannot be read, a part that seems to be missing is an open question.
- The independent review starts its session on Sonnet; the review agents keep their models. When one has no model of its own, the session starts on your default model as before.
- The checklist item on guards (TR-18) now asks of every guard, check or filter whether each way to what it protects is covered.
- Template version: 1.86.1 → 1.87.0

### For existing projects
- `update.sh` brings the new TR-18 unless you changed that item.

## [1.86.1] - 2026-12-28

A Forge hook that does not work now says so. Until now several of them failed silently, the context guard among them, whose stop is all that keeps a long session within bounds in a project without a compaction window.

**Known limits**
- Tried live in `claude -p` with a context guard that was broken before the session and one that failed during it, and with a healthy project. The other hooks were tried only in tests, and the message was not looked at in the terminal or the desktop app.
- A hook that Claude Code stops at its time limit is not named. Nor is a `.claude/project-config.json` that cannot be read: the start note of autonomous mode is then missing, as before. Nor is a `run-hook.sh`, the new script that starts the hooks, that is empty or cut off between two commands.
- In `claude -p` the message reaches Claude; you see it only with `--output-format stream-json --verbose`.

### Added
- **One message when a hook fails**, to you and to Claude: which hook, why, what is not checked now, and how to repair it. It comes for a crash, a missing file, input that cannot be read, and a missing `python3`. When `run-hook.sh` itself is missing or damaged (conflict markers, line ends of Windows), the start of the session says so. A failure that is there when the session starts is named at each start, also after a compaction; any other once in the session. The message never quotes a file's content or names a private path. The work goes on.

### Fixed
- The context guard, the rules check, the start note of autonomous mode, the check of commits and the start of the rules delivery no longer hide their own errors.
- A missing `task-review-guard.py` no longer blocks every Bash command, and a missing `nested-wait-guard.py` no longer blocks every agent launch. The message names them instead.
- Template version: 1.86.0 → 1.86.1

### For existing projects
- `update.sh` replaces Forge's hook entries in `.claude/settings.json`; your own hooks stay.

## [1.86.0] - 2026-12-28

A fix can no longer be closed without its review and its checks unless the report says why, and long work on the full path is no longer stopped for the context where Claude Code compacts by itself.

**After the update**: Forge now needs Claude Code 2.1.352 or newer (`claude update`). To let long work go on without a stop, add `"autoCompactWindow": 285000` to `.claude/settings.json` (for a model with a 200k window: `200000`). The update suggests it and never writes it.

**Known limits**
- Tried live: `/frg:fix` on small projects (a normal fix, code changed after the review, a review that was not wanted), a batch with compactions, the hand-back guard and the push guard. Not tried live: a fix in wrapper mode, with a blocking review, or with several findings.
- The close of a fix cannot tell whether a reason is true, nor whether a repair that only the checks confirmed needed a second review. It does not notice a document changed after the review, nor a file that `.gitignore` covers. When Claude Code refuses to write `.claude/wip.md`, there is no squash, as before.
- In a wrapper project, a source file that you change between the two squashes of a fix cannot be claimed as yours: stash or commit it.
- A compaction window set with `/autocompact`, `--autocompact`, `--settings` or managed settings is not seen: the stop then stays. A context note can come one turn late.
- When the push guard's hook reaches Claude Code's limit of 10 seconds, the command goes through.
- In `claude -p`, an agent that Claude Code itself moved to the background is not noticed at the hand-back.
- The version check asks the `claude` of your terminal, not the desktop app or the VS Code extension.

### Added
- **The squash of a fix asks for evidence.** The last code review has to cover the code as it stands and must not block, a check has to have passed on that code, none may have failed at its last run, and no code but your own may be left uncommitted. Otherwise nothing is changed, and the message says what is missing and what to do. This holds for one bug, several findings and different behaviour, in wrapper mode for both repositories.
- What could not run, or what you did not want, passes with a stated reason, which the report repeats under "Not checked". `wip-commits.py claim --user <files>` says which files are yours; one that the fix changed too is named there as well.
- **A minimum version of Claude Code: 2.1.352.** Install and update name an older one and go on.

### Changed
- **Long work on the full path is not stopped at 212k tokens where the project has a compaction window** (`autoCompactWindow`, which new installs have). Claude writes the state into its files, Claude Code compacts by itself, and the batch or the conductor's run goes on. Without a window, or with automatic compaction switched off, the warning at 187k and the stop at 212k stay. Light tasks work as before.
- A batch of `/frg:implement` keeps its argument and the tasks its next full check covers in `.claude/session-state.md`, so that it goes on after a compaction.
- The context guard speaks once per turn, no longer once per parallel call. With a window its note comes once per 10,000 tokens between two compactions.
- **Autonomous mode: a push guard that fails, or whose file is missing, refuses the command** and says what to do. Before, a guard that failed let it through.
- The hand-back guard watches only background commands, no longer agents. It still refuses an agent that a runner starts in the background.
- A new test that has to fail first runs under the name `red`, and a check keeps its name when it runs again.
- Template version: 1.85.0 → 1.86.0

### Fixed
- **A light task is not closed while its code is not committed.** Before, a check could pass with a changed or new file that the commit then did not hold. The message names the files; your own go under **Not mine** in the plan.
- **A file added after the final review of a light task is named also when the default branch already holds the work**, for example when you work on that branch. Before, it was taken for something a merge had brought in, and the task closed.
- In an interactive project a missing push guard file no longer blocks commands.

### For existing projects
- A `FORGE_CONTEXT_STOP` or `FORGE_CONTEXT_WARN` beside `autoCompactWindow` no longer stops a session; the stop value says from where on the state is written down. The update says so once. To keep the stop, take `autoCompactWindow` out.
- A fix begun before the update can still be closed: its review runs once more, and a check when none saw this code.

## [1.85.0] - 2026-12-28

A light task can no longer be closed without its final review and its checks unless the report says why, and the rules of a large project can reach only the files they are for.

**After the update**: `update.sh` names the new permission rules once, for you to take or leave. When your constitution is large, run `/frg:constitute applies-to`.

**Known limits**
- The close of a light task was tried live on one small project, with a review and with a skipped one. The script does not know which checks your project needs, nor whether a reason given for a missing one is true.
- **`/frg:fix` can still be closed without its review.** The review of a fix leaves no record that a script could check.
- `/frg:constitute applies-to` was tried live, twice, on one large constitution. The words stayed the same, but most sections there mix rules for everything with rules for one folder, so only three could get a line, and files of the user interface got no fewer rules. Both proposals also left out a few files that a rule may concern, among them configuration files. Read what each line does not reach before you say yes.
- The new form of a rule was tried live on one small new project.
- The permission rules match the text of a call and are no security boundary.

### Added
- **The squash of a light task asks for evidence.** The final review has to cover the code as it stands, a check has to have passed on it, and none may have failed at its last run. What could not run, or what you did not want, passes with a line in the summary, which the report repeats. The message says what is missing and what to do.
- **`/frg:constitute applies-to`** proposes for an existing constitution, in any form, which sections are for which files (`Applies to:`), shows what each kind of file would no longer get, and after your yes adds these lines. A script proves that every other byte stayed. `rules-for.py check`, and `/frg:light` once per task, say when no section has such a line and the rules are large.
- **One form for a rule in new constitutions**: one list item with an id that stays, `- **R-57.** ...`, and all that belongs to it indented below. `rules-for.py check` finds what breaks the form. A constitution you have keeps its form, works as before and is not converted.

### Changed
- **New projects: Claude does not read `.env` files** (examples such as `.env.example` stay readable), **a force push asks first**, and the MCP servers that start without a question are named instead of all of `.mcp.json`.
- `spec-reviewer` has no tool to edit files or to start agents; it still writes its report.
- `/frg:light` runs the checks of a step in one command and sets no timer beside an agent.
- `/frg:constitute` no longer asks for a code example for every rule.
- Template version: 1.84.1 → 1.85.0

### Fixed
- The texts said that Claude Code always stops a background command when an agent hands back. That holds only for an agent started in the foreground; otherwise the command runs on.

### For existing projects
- Your `settings.json` keeps its servers and permissions. The update names what new projects get, with the names of your own servers.
- A light task begun before the update may have to run its review or its checks once more, because the older records do not say which code they saw.

## [1.84.1] - 2026-12-27

The rules in your team's `AGENTS.md` reach Claude in a project with Forge, and Forge's MCP servers start in fixed versions.

**After the update**: when `update.sh` names an `AGENTS.md`, add the line it prints to your `CLAUDE.md`. It does not write there itself.

**Known limits**
- The setup, a session and a subagent were tried live in one small standalone project; a wrapper with the lines set by hand. `/frg:constitute` with the new text was not run live, nor was an `AGENTS.md` above the project or one linked to `CLAUDE.md`.
- That a rule file in `.claude/rules/` imports another file is not in Claude Code's documentation; it worked in Claude Code 2.1.358. Only `AGENTS.md` files in folders of a wrapper's source repository depend on it.
- Fixed is the version of the two MCP packages, not that of the packages they depend on.

### Added
- **`/frg:setup-wizard` brings in `AGENTS.md`.** By default, Claude Code does not read that file beside a `CLAUDE.md`, and Forge writes one. The wizard now adds the import, also for files in folders and for the source repository of a wrapper, where it writes nothing. What contradicts Forge's rules it shows you with both texts and changes neither.
- **`/frg:constitute` reads `AGENTS.md`** as a source of existing rules.
- `scripts/forge/agents-md.py` names each `AGENTS.md` that no session reads, with what loads it.

### Changed
- **Context7 starts as 4.9.20 and Chrome DevTools as 1.17.0**, no longer as the latest version of the day. A Forge release raises them.
- Template version: 1.84.0 → 1.84.1

### Fixed
- **A business rule that stands in the constitution and, confirmed, in a document can end in the constitution alone.** Before, no entry for it passed both the check and the close.
- **An entry that gives only a part of a line of the constitution is compared as the whole line**, so a confirmed copy of the old rule in a document is found.
- `update.sh` no longer mixes parts of Forge's entry into an MCP entry you changed.

### For existing projects
- Forge's old Context7 entry in `.mcp.json` gets the fixed version. An entry you changed stays, and the update names it.
- An edit of yours in `scripts/chrome-devtools-mcp.sh` is replaced and named, with a copy, as for every file of Forge.

## [1.84.0] - 2026-12-27

You now confirm your business rules word for word, and what you confirmed changes only with your answer.

**After the update**: do the steps that `update.sh` lists at the end, close the open sessions and start new ones. For the business rules that stand in your constitution there is nothing to do.

**Known limits**
- The script compares words, not meaning. A line that shares at least four longer words, and half of those of the rule, is named to the session as one to read; whether it says the same is the session's judgement. A line with fewer common words is not named, and at most five are named for one rule. For an entry that gives only a part of a line, the same words in another document are not found.
- The new questions and the close were tried live on the light path and in `/frg:fix`. `/frg:specify`, `/frg:finalize`, `/frg:onboard` and `/frg:constitute` have the same texts and were not run live with them.

### You confirm the words
- **A spec, a light plan and a fix that changes behaviour have a section "Business Rules"**: each rule that the work adds, changes or ends, in the words that will be kept, with the words of today beside them. You read them in the message you approve, and your yes confirms them.
- **A rule that was confirmed before, or stands in the constitution, changes only after a question of its own**: a message that asks nothing else, with both wordings and what the change means for what works today.
- **A script checks the entries before you are asked**: that the old words really stand there, that no confirmed line elsewhere keeps the whole old rule in the same words, and that a new rule goes to the right place. It also names lines of the constitution and of the documents with similar words, to be read for the same rule or its opposite.
- **No rule is confirmed for you.** In autonomous mode a rule without your recorded answer is put to you and stays as it is until then.

### Where a rule stands
- **A new business rule goes into the document of its area**, marked `[confirmed]`. At the close a script checks that it stands there in exactly your words, and that no other confirmed rule changed, ended or appeared.
- **A `[confirmed]` line binds like the constitution**: a review that finds it broken reports a Critical. When the code no longer does what the line says, the line stays and you are asked which of the two is right.
- **`constitution.md` is for how code is built and for what every area must keep.** The new storage rules say in six questions where a sentence belongs. For a new project chapter 5 is called "Product Invariants".
- **Agents get the rules you just approved**, also in a fix, before the older ones: they no longer build by words that this very work replaces.
- **`/frg:review-pr` lists each confirmed rule that a pull request changes**, with both wordings, as a question whether you agreed.

### For existing projects
- **The business rules in your constitution stay there and bind as before.** Nothing moves them. One that a task changes gets its new words where it stands; one that a task ends goes there. Each is asked.
- **Lines in your documents have no mark yet.** They count as before: read from the code, confirmed by nobody. A rule gets the mark when a task adds or changes it, or when you confirm it as it is.
- **A document in free form** still gives its rules to no agent. A new rule of its area stands in the constitution, chapter 5, until you convert the document with `/frg:refresh-docs --convert`.
- Template version: 1.83.0 → 1.84.0

## [1.83.0] - 2026-12-27

The independent review now comes before the pull request. Forge also asks its questions more clearly, and keeps your business rules in the documents of their area and gives them to the agents.

**Changed default: the independent review runs before the pull request opens, in every project.** Until now a standalone project with `MERGE_MODE` `pr` got it after the opening, and each round of fixes cost a further CI run. Now the first CI run starts when the fixes are in. A check that fails in the pull request still means a further run. For most projects there is nothing to do:
- **`REVIEW_PR_AFTER_OPEN` is `on` or missing**: one review, before the push. Never two, also when both keys are `on`, as the setup wizard wrote them.
- **You want it after the opening, as before**: set `REVIEW_BEFORE_PUSH` to `off` and `REVIEW_PR_AFTER_OPEN` to `on`. The second key now counts as `off` when it is missing.
- **You had switched it off with `REVIEW_PR_AFTER_OPEN` `off`**: such a project still gets no review and is told so in one line. Take the key out to get the review before the push.
- **`PR_APPROVAL` `auto`**: the pull request opens unasked only when every finding of this review was fixed or left by you. Otherwise you are asked first; this now holds in wrapper projects too.

**After the update**: do the steps that `update.sh` lists at the end, close the open sessions and start new ones.

**Known limits**
- The script sees that every changed file was answered for, not that the answer is true. A writer can still answer for a file it did not open.
- The parts of the pull request update that need GitHub were not run live. The git commands were, on test repositories.
- The answer for each rule at the close was tried live once, on the light path, and not in `/frg:finalize` and `/frg:fix`.

### Questions to you
- **One question in a message, in your language and in the words of the product.** File names and internal terms stay out, unless the question is about them.
- **The size and the way of a task are asked last**, after everything else is clear.
- **A design source that your request or project names is read before the first question.** Where it differs from the request, you hear of it.
- **Each option is compared with what was found and what you already answered** before the question is sent.
- **A place that stays as it is, although it does the same as a changed one, is named to you**, with what follows from leaving it.
- **The task counts as confirmed only after your answer.**

### Business rules in the documents
- **The Rules section of an area's document holds its business rules**: one sentence each, with the place in the code that decides it. When that file changes, the document counts as stale.
- **Agents that write or review code get these rules when they start**, after the rules of the constitution, for the files they work on. An agent now starts with at most about 20,000 tokens of rules, before it was 16,000.
- **At the close of a feature, a light task or a fix, each agreed rule gets an answer**: the line of the document that says it, or why it is in none. What is left is named to you, also in conductor mode.
- **`/frg:refresh-docs` no longer passes over changed files.** A script lists them, also those that no document covers, and compares the list with the answers of the writers. When you limit the run to some documents, the other files are still read, and a rule found there is named to you.

### Repeated test code and baselines
- **A rule of your project that names test code can now be stricter than Forge.** Without one, repeated test code stays a Warning. The general rule against copies does not count here.
- **Repeated test code that raised a count is fixed in the review** when one shared helper removes it. If it is still there at the close, the baseline is raised, so that the next feature is not blamed, and you see it as an open item.

### Pull requests and the second review
- **Fixes for an open pull request, for example after a failed check, go into that pull request** when the repository allows squash merging and there is no conflict with the default branch. Merge it with "Squash and merge". Otherwise a new pull request replaces it, as before.
- **The update takes in the default branch first**, then runs the checks. When only the default branch moved, you are asked before anything is done.
- **A description that you edited stays**; you get the changed lines.
- **A second independent review, when you ask for one, reads only the fixes.** The whole change is read again when the fixes touch a public contract, stored data or access, when there were several rounds of fixes, or when you ask for it.

### For existing projects
- **Only documents in Forge's structure give their rules to the agents.** `/frg:refresh-docs --convert` rewrites older ones after asking you.
- **Read the Rules sections once.** They say what the code does, so a mistake in the code stands there as a rule.
- Template version: 1.82.0 → 1.83.0

## [1.82.0] - 2026-12-27

A task now runs in one session. You name it; an agent reads the code; Forge asks what only you can decide, one question at a time, tells the task back and recommends a way; you say yes to one page; then it builds, reviews and reports. The long way over spec, plan and task list stays for very large work, for work that runs while nobody is there, and whenever you ask for it.

**After the update**: do the steps that `update.sh` lists at the end; one of them may be a sentence to paste into Claude Code. Close the open sessions and start new ones. The update needs `python3` and, for a full merge, a Forge copy with its whole git history.

**What behaves differently without being asked for**: a named task goes to the light path in both delivery modes; agents that write or review code start with your constitution's rules in their context; the context guard counts from 250k tokens; Forge's rules stand in `.claude/rules/forge.md`, no longer in `CLAUDE.md`; `/frg:fix` takes bugs only.

What was tried: four finished runs of the light path, with earlier drafts of its text, on three tickets of one project ($10 to $23, 55 to 105 minutes; blind readers found no serious defect). And one run of an almost final text to its end, on a large ticket of the same project (31 product files): $45, 142 minutes, 7 answers of a person. Type check, lint, build, interface and database tests passed; one of 1,162 browser tests failed, in a part the change does not touch. It ended under a budget ceiling: two findings rated Critical (a list of names and a rule, each written in two places) and one Warning stayed open, there was no second review, and the session did not repeat the browser tests after its last repairs. Most of what it showed about the path is repaired in this version; no finished run has used the repaired text. Two reviewers who did not know which way had made what put the work of a shorter text ($25, 105 minutes) first on this ticket, this run a close second and the full path third, with no serious defect in any: for a well-described ticket the extra cost is not yet justified by better code. Not tried live at all: the light path in wrapper mode, creating issues on GitHub, and `/frg:evaluate` as a whole command.

### Added
- **The light path, `/frg:light`.** One task in one session, on one page (`light-plan.md`). Two agents that did not write the plan check it; no code is written before your yes: hooks refuse the edit of a source file and its commit. The whole change then gets the same final review as on the full path, with a code review. It writes no spec and no task list, and runs no gates and no `/frg:verify`. After a compaction or in a new session it goes on from the page; a hook reminds the session after a compaction to read the page and the project's rules again. The changed files are compared with the list of files as you approved it; each file added later is listed with its reason. It always asks before it opens a pull request, also with `PR_APPROVAL` `auto`. See [the light path](docs/light-path.md).
- **One door for named work.** Forge looks at what the ticket already has and goes on there. New work: text, colour and spacing are done at once; a bug goes to `/frg:fix`; everything else to `/frg:light`.
- **The task is formed with you before a way is chosen.** You are asked about the purpose, the borders and what is costly to get wrong (data, money, access, contracts); other visible choices are listed by number for you to change; the rest is Forge's. "Do as you think" is an answer. You are told what stops the changed action today and what still will.
- **One scale, by product files**: small up to 5, middle up to 25, large up to 60, very large above. Up to large the way is light. Very large work takes the full path, or is divided when something is missing that most of the rest builds on. The borders come from 1,024 merged pull requests of three projects. The count made beforehand is another, lower number: it named a median of just under half of the files changed in the end (16 tasks), so from 30 named files on work counts as very large.
- **`/frg:evaluate`** sizes a list of tickets before anyone starts: S to XL or no size, the reason, what is unclear, what depends on what. Tried by its method, not as a command, on 106 finished tickets: it caught 15 of 20 large ones and called 9 of 64 small ones large. Large tickets described in one short line were missed, so such a ticket now gets no size and a question.
- **The constitution's rules reach the agents.** When an agent that writes or reviews code starts, a hook adds the sections that govern its files, up to about 16,000 tokens (`FORGE_RULES_TOKENS`; `FORGE_RULES_INJECT=0` turns it off). In 338 earlier runs only 134 implementers had opened the file. In a small test the older of two models kept 25 of 40 rules when only told where they stand and all 40 when they were added; the newer one kept all either way. A section can name its folders with an `Applies to:` line. `rules-arrived.py` shows from a session's record whether the rules came.
- **Three agents of Forge's own**: `scout` reads the code for a request, `spec-reviewer` checks specs, breakdowns and light plans, `runner` runs a whole phase for the conductor. A runner changes no source file; a hook refuses it. An agent of yours with one of these names stays, and Forge's is not installed.
- **Library documentation is read once per task** for each library feature whose behaviour at run time the change relies on, and the source is named. A plan does the same for the outside facts it rests on; what could not be confirmed is marked `unverified` and shown to you.
- **Two new questions for reviewers**: is there an alternative that avoids a named harmful result of the plan or the code? Does a plan change the constitution or `CLAUDE.md` without a permitted reason?
- **Agents add nothing nobody needs**: no option, wrapper or helper without a criterion or a caller.

### Changed
- **What gets a test is decided by what would be lost.** Data, money, access and contracts are always guarded; a break that loses nothing is tested only when it is likely. A behaviour left without a test is listed with its reason (`Not tested:`), and you see the list.
- **`/frg:fix` takes bugs with one cause, in however many files**; the limit of five files is gone. A repair that touches a contract, stored data, a permission or another module becomes a task of its own. A small change goes to `/frg:light`. Specs of the type "change" are no longer written.
- **`/frg:research` uses the scout, forms the task with you and always commits its report**, except when you only wanted to know something. It lists open points with their source.
- **`/frg:specify` and `/frg:plan` ask by what a wrong choice would cost.** What is costly to get wrong is asked; other choices stand under "Chosen without asking you". A business rule that only the code states is used and marked `from code, not confirmed`; a costly one that your request touches is asked, once. A question names what follows from each option instead of asking whether you know the subject.
- **Your own choice is no finding.** The plan-gate no longer reports a decision that is put to you with its facts and costs. A breach of the constitution, lost data and missing access control still are.
- **Too large work is offered to `/frg:decompose` or kept whole**; it is no longer cut into a first part and a rest.
- **`/frg:decompose` can be started by the session** where a command says so, and creates issues on GitHub too, after your yes. Only your "accept" divides the work.
- **The constitution and `CLAUDE.md` change rarely**: with your yes to the exact words, and never for one file or one feature. A list that only describes what exists is an example, so a new module of the same kind is no violation. (In a small test a needless objection came in 3 of 10 reviews before and in none of 10 after; real breaches were found every time.) The general rules of a new constitution are one line each.
- **The context guard uses one limit, 250k tokens**: it warns at 187k and stops at 212k. Above 200k it used to fall silent. A light task is not stopped; it is told to bring its page up to date. New projects also get `autoCompactWindow` 285000. The setup wizard no longer asks for the window.
- **`update.sh` compares your files with the text Forge really shipped.** Lines of yours stay and no conflict marks are left. Where both sides changed the same place, yours stays and the pair is put to you. What it changes is backed up, a stopped run can be repeated, and `--dry-run` shows the merge too. At the end there is one list and one question instead of many warnings.
- **New items reach your checklists** even when their number is taken (they get one from 900 on). An item that resembles one of yours waits for your decision.
- `spec-cost.py` knows the prices of Opus 5.6 and Sonnet 5.6.
- Template version: 1.81.2 → 1.82.0

### Fixed
- **The enforcement-map check finds a rule that moved into a shared part** when the map names the command it belongs to.

### For existing projects
- **`FORGE_CONTEXT_WINDOW` above 250k** stays, and the update names it. Take it out unless you want the larger, dearer sessions. `autoCompactWindow` is only suggested.
- **Forge's rules leave `CLAUDE.md`.** What you changed in them stays there and is put to you. Commit `.claude/rules/forge.md`, and write rules of your own into a file beside it.
- **Your constitution is not touched.** Re-run `/frg:constitute` when you want `Applies to:` lines or shorter general rules; it changes nothing without your yes. Until then every section counts for every file, and a large constitution goes over the limit: the agent is told which sections were left out.
- **A change spec that is not built** goes on with `/frg:light specs/<directory>`; one that is built goes on to `/frg:review`.
- **Instructions of your own that name the old way** (a coordinator's text, a guard for certain agents) need a look: they may forbid the light path's agents or send every task to the full path.
- An enforcement map that points at Forge rules in `CLAUDE.md` may fail its check now: the update's closing list says so.

## [1.81.2] - 2026-12-25

Seven defects around a `/frg:fix` run over several findings and around the code review: most showed only after a crash, after a taken-back fix or in a batch.

### Fixed
- **A crashed run on a report named without ids can be resumed.** The run shortens the **Fix now** line it took the ids from; the marker is now matched by its report.
- **A single bug file from your Include or "fix now" answer no longer asks for that answer again.**
- **A recorded answer to a serious defect carries the finding's id**, so the runner can move that id in `review.md`.
- **An uncommitted `review.md` or `reviews/accepted.md` of the report that a run over several findings names counts as the run's**, not as your file.
- **A run whose fixes were all taken back has a message for its records**: one `docs(...)` commit, none when nothing changed.
- **The batch gate's review of its repairs writes nothing into a work-in-progress file**, which it does not have.
- **The task review's prompt names "item 10's record" only when there is one.**
- Template version: 1.81.1 → 1.81.2

## [1.81.1] - 2026-12-25

1.81.0 skipped some checks when the code had not changed since the last report. But a result also depends on the base, `plan.md` and your accepted answers, which the code comparison did not see. The checks that are judged against them now run again on unchanged code; an agent is still not asked for new findings about it.

### Fixed
- **Unchanged code compared with another base is no longer `same`.** `code-state.py since --base` answers `full`, so the second review or verify is a full one.
- **`/frg:verify` always re-runs the four structural commands** (ratchets, copies, hub files, comment lint), also when nothing changed since the review. Their result now counts, and a finding you accepted after the review is no issue.
- **A second `/frg:review` on unchanged code runs the structural and comment scripts.** The adoption and comment agents are not launched again.
- **A second `/frg:verify` runs the command again for a criterion proven by one** (a search, a count).
- Template version: 1.81.0 → 1.81.1

## [1.81.0] - 2026-12-25

After the build, Forge repeated itself: a run for every single finding, a full review after every small fix, long checks started late in a full context. Measured on 13 runs, this was a large part of the cost and the waiting. This release removes the repeats and keeps the checks.

### Added
- **`/frg:fix` takes several findings in one run**: `/frg:fix specs/<feature>/review.md` (the findings to fix now, or the ids you name), or several bug files. Each finding keeps its own diagnosis and ends with its own outcome: fixed, not true (with the code that shows it), or not fixed (with the reason). One bad finding does not stop the others, and a crashed run goes on with those that are left. The full checks, the code review and the test assessment look at the combined change, not at each fix; a repaired Critical or a test added late gets one more review, never a third. A run takes six findings at most. `/frg:fix "<bug>"` works as before, with two differences: it asks you about a serious defect instead of closing it, and on the branch of an unfinished feature it leaves the documents to `/frg:finalize`.
- **A serious defect that no criterion forbids is asked, not closed.** When data is lost or doubled, a wrong state is shown or the user is stuck, "as the spec asks" no longer closes the finding. You get one question with the consequence in plain words: fix it now, leave it (known, and named in the pull request), or make it its own feature. Nothing smaller is asked, and nothing you already chose.
- **A script checks the mechanical part of a breakdown** (`check-breakdown.py`): every criterion has a task, dependencies and waves are in order, every agent exists, the index matches the files. The breakdown-gate's reviewer gets the result and judges the rest.

### Changed
- **A second `/frg:review` looks at the fixes only**: the diff since the reviewed commit and what it touches, with the security review on it. The structural and comment checks still cover the whole change, and the other findings stay in the report. It is a full review again when a fix changed a public contract, stored data or access, when a rebase changed the reviewed code, or when the first review saw uncommitted changes. Findings have ids now (`REV-3`).
- **A second `/frg:verify` is narrow in the same way**: it checks again what failed, the criteria whose code the fixes touched, and the automated checks. The other rows are carried over and say so.
- **`/frg:verify` runs its long checks first**, before it reads any document, and no longer waits for them with many short polls.
- **An agent runs only the tests for what it changed**, once, after its last edit: its prompt names the command, and the full suite is the command's to run. Reviewers run no suite; they get the results. A new test is still seen failing first. Within one session a command does not repeat a check that has just passed when nothing has changed since; a new session or phase always runs its checks, and `/frg:verify` always the full set.
- **Repeated lines in test files are at most a Warning.** They were Critical, and a small fix could go through several extra reviews because of them. They are repaired together with something else or recorded. Copies in product code, hand-written types and a test that cannot fail stay as strict as before.
- **A defect in older code no longer holds a feature.** What the feature neither added nor changed, nor makes reachable or worse, nor needs for a criterion, goes to the section "In older code" of the review. You see it in the closing message with its severity; it blocks nothing.
- **A finding that a fix called not true is checked by an agent** that is not told so, in the next review, a full one too. The session never settles it itself.
- **More is fixed before the pull request.** A Warning about behaviour the user sees, about data, or about a criterion no test would fail for, and a Medium security finding, are now fixed with the Criticals. They still get one round and never park a feature; one that is left makes the conductor ask before the pull request, also with `PR_APPROVAL` `auto`.
- **Documentation is written once.** A fix on a feature that is not finalized starts no tech-writer; `/frg:finalize` documents the whole change, a change spec's too. A standalone fix, one on another branch, or one after `/frg:finalize` documents itself as before.
- `.claude/wip.md` is deleted by a command of its own: Claude Code refused it inside a longer one.
- The conductor rebases before the plan and the first review only, so that a second review has a commit to compare with.
- Removed, because nothing read them: the runner's `binding:`, `duration:` and `decisions logged:` lines, `gates/spec-hash.txt`, the completion summary in `tasks/README.md`, and the plan's Documentation Impact section.
- Template version: 1.80.0 → 1.81.0

### For existing projects
- A `review.md` or `verification.md` from an older version has no reviewed commit: the next run is a full one. Its findings have no ids; `/frg:fix` then takes them by severity and location.
- `.claude/checklists/breakdown-gate.md` is yours and keeps its text: the gate's prompt tells the reviewer what the script has checked.
- `update.sh` merges the rule on agents' test runs into `CLAUDE.md` ("Checks and Guards").
- `constitution.md` is yours: a copy inside test files counts as a Warning now, whatever severity it gives to copies. Where it says that docs follow every fix, a fix before `/frg:finalize` is the exception now.

## [1.80.0] - 2026-12-25

A save that times out may still have been stored, and no step asked what the user then sees. This release asks it, tells research what it must look at, shortens the later approval rounds, and keeps agents from overloading your machine.

### Added
- **What the user sees when a write's result is unknown.** `/frg:specify` asks it for a client that saves, deletes, sends or pays and gets a network error or a time limit after the server may have accepted it: once per kind of write. Recommended is a neutral state, with the state read again, instead of a blind rollback. The question also covers a reload or leaving the page, where a second try could store the same thing twice. "On an error, roll back" no longer counts as an answer to it (SG-03). `/frg:plan` decides how the state is read again, and the plan-gate checks it with the plan's Runtime section.
- **Facts every research report has.** For each package the request touches: its test runner, whether CI runs its tests, and the lint rules already switched off there. When the request concerns them: leaving or reloading the page, session and sign-out, build-time variables; a topic that does not matter gets one line with the reason. What a document says about a touched file is reported once the code confirms it, and a later change of that document marks the report as stale. These are searches, no new agent.
- **No probes that strain your machine.** `CLAUDE.md` now tells every agent: no random fuzzing, load or stress test unless you asked for it; a probe with damaged or foreign input is a few chosen cases, one after another, with a time limit and a memory limit. A reviewer had fuzzed a parser and used up the memory of the whole computer. The `security-reviewer` proposes such a test in the finding instead of running it.
- **What gate fixes and applied answers add is found, and mostly named instead of asked.** Before each approval round the spec or plan is compared with the version you were last asked about (`gates/<spec|plan>.asked.md`), in the first round with the version the gate first reviewed; what the first draft itself added is not checked this way. What your words do not say is asked only when it contradicts or changes what you answered or confirmed, changes what is stored, deletes or overwrites stored data or what someone entered, moves money or stock, or changes who has access. Everything else comes with the message that reports the approval, in one numbered list, "Chosen without asking you", with the alternative for each; you need not answer and can change any by its number. After a breakdown such a change also withdraws the approval of the task list; when a task has already started, it stops and tells you.
- `spec_lint.py reader --later-round` checks the items of a round after the first, which need no statement; a round with nothing to ask says `No items.`

### Changed
- **Later approval rounds ask only what is new.** A changed part is the sentence or table cell that changed, not the whole criterion. What you answered or confirmed does not come again unless something else changed its text, and an applied answer comes back only when it is ambiguous or contradicts the code or another answer. The statements to confirm belong to the first round. An open Critical comes back until it is closed or you accept it. The first round asks the same kinds of items as before, every choice recorded as "recommended, not settled" included.
- **A round is answered whole.** Nothing is changed and nothing new is asked before its last answer; an item that an earlier answer makes pointless is dropped. An interrupted round is asked again with its unanswered items.
- A gate that re-runs after your answers also reviews the fixes no review has covered yet.
- **The crash marker is there before the agent starts.** `/frg:implement` and `/frg:fix` read `.claude/wip.md` back before they launch the agent that changes code. Claude Code protects `.claude/` and refuses the write in a session that cannot ask you. `/frg:implement` then stops, because its review record and final commit need the marker; `/frg:fix` goes on, says that it cannot be resumed after a crash, names the checkpoint commit and leaves its commits unsquashed (in wrapper mode it stops when the source repository holds uncommitted files of yours).
- `/frg:implement` names a value still to be given in its closing message.
- Template version: 1.79.0 → 1.80.0

### For existing projects
- `update.sh` brings the new SG-03 into `.claude/checklists/spec-gate.md` when you have not changed that item. When you changed it, it names it: compare it with Forge's version.
- `update.sh` merges the rule on probes into `CLAUDE.md` (Key Rules, Never 7) and the `security-reviewer`. With rules of your own at the end of the Never list there may be a conflict; keep both. Until it is in `CLAUDE.md`, no agent knows it.
- Saved research reports, approved specs and approved plans stay valid. When a spec only says what happens on an "error", the next `/frg:plan` asks what the user sees when the result of a write is unknown.

## [1.79.0] - 2026-12-25

The plan, the task list and the gates disagreed about tests: one asked for what another did not mention, so work went back a step or a gap reached the build.

### Changed
- **The plan names the test at an external boundary.** `/frg:breakdown` asked for a test against a real database, API or service, and the plan never mentioned one. `/frg:plan` now chooses its form with you when no existing suite settles it, and writes it into the Build Order with its dev dependency and the manifest and lockfile of the package that holds the test. The plan-gate checks it (PG-Q14).
- **What the plan leaves out there, the breakdown adds.** It writes the test, the dependency and the two files into the task and the plan, and lists them in its summary; the plan stays approved. A dev dependency that neither the plan nor that package's manifest has is your decision: the breakdown asks before it writes a task, and you may also decline it. One declared only in the root of a monorepo counts as new. In a conductor run the question comes back as `blocked (user gate breakdown)`.
- **A test stays in the task of its code.** A step too large for one task was split "along its files", which put a file and its test into different tasks. It is now split along its code files, tests, manifests and lockfiles no longer count toward the 1–3 files of a step or a task, and a breakdown-gate finding about a separated test is always fixed, never deferred.
- **A value only you know gets no default.** An address, an account or the name of a key in each environment could enter a spec as a "working default", even as "empty". `/frg:specify` asks for it without a recommended option; without an answer it stays an Open Question, also in a conductor run, and you are asked again at the approval. When you still do not know it, the work goes on with a required setting whose absence is an error at start, never an invented or empty value, and `/frg:finalize` lists it in the summary and the pull request (`/frg:fix` in its report). `/frg:verify` leaves a criterion that waits for it to you and checks the rest with a test value. When the code cannot be written without the value, the breakdown stops until you give it or leave the part out. `/frg:plan` does the same.
- An answer at the plan's approval that changes the spec goes back to `/frg:specify`, and the plan is written again; the conductor does this itself. `spec_lint.py reader` knows the new item kind `value` and refuses a recommended option in it.
- **"Cannot be tested" needs a source.** A plan leaves a criterion to a person only with a project rule, your answer, or a search that found no test of that kind. A comment in an old test is none. Otherwise the test is planned, and the implementer tries it and stops with the error when it cannot be made to run. The plan-gate checks it (PG-Q15). `/frg:fix` follows the same rule.
- **A layer's own type is no copy** where the project keeps its layers apart and one place converts between the two types. An import that the layer rules forbid is no longer asked for. Within one layer the rule on existing types is as strict as before, for generated types and literal unions too.
- Template version: 1.78.1 → 1.79.0

### For existing projects
- `update.sh` brings the new PG-Q14 and PG-Q15 into `.claude/checklists/plan-gate.md`, and the new BG-07 and SG-05 when you have not changed those items. When your checklist already uses PG-Q14 or PG-Q15 for an item of its own, the new one is not added and `update.sh` names the id: give your item another free id and run `update.sh` again. When you changed one, it names it: compare it with Forge's version. An old SG-05 still accepts a working default for a value only you know.
- `update.sh` merges the rule on a layer's own type into the code-reviewer, backend, frontend and mobile agents. A line you changed there may conflict; take Forge's rule into it.
- A plan or a task list that is already approved stays valid. The next `/frg:breakdown` of an older plan may ask about a dev dependency.

## [1.78.1] - 2026-12-24

`/frg:onboard` on a large monorepo filled its main session: it wrote the same long text into the prompt of every agent, copied all their reports into one more, and after a `/compact` took agents that were still running for finished.

### Changed
- **A documentation run with several agents works through files.** `/frg:onboard` from 50 source files on, and a batched `/frg:refresh-docs` write the plan once, to `.docs-run/plan.md`, with a section for each agent; the prompt of an agent is a few lines that point there. Each agent writes its report to a file there and returns two or three lines. The agent that writes the architecture and the overview reads the reports itself; the main session reads only the sections it needs. `/frg:onboard` under 50 source files and a refresh that is not batched work as before. Measured on an invented project of 616 source files with eight area agents and a last one: the largest context of the main session was 163K tokens before (one run) and 120K to 128K after (three runs).
- In such a run the writers name for the project memory only what their documents do not say, so the main session need not compare them.
- Right after the launch such a run shows one line per document, the number of agents and of source files, and the model, and says that `/compact` is safe from then on.
- The documents of the areas are checked and corrected before the agent for the architecture and the overview starts.
- The `tech-writer` agent may write the report file its prompt names, besides `docs/`.
- Template version: 1.78.0 → 1.78.1

### Added
- `.claude/commands/_docs-run.md`: the steps of such a run, read only by the session that launches a batched run.
- **Such a run can be continued.** After `/compact`, which is safe from the launch on, the command goes by the files: an agent has finished only when its report is there, a running one is left alone, a missing one is launched. A new session that finds an unfinished run asks whether to continue it or to start anew.

### For existing projects
- Nothing to do. `.docs-run/` ignores itself in git and is deleted when the run is finished.

## [1.78.0] - 2026-12-24

A field run of one whole feature showed where money and waiting time went without a result: a prompt cache that ran out during every agent, a task that expected what an earlier task had changed, a plan sent back for a missing name, and a main session that did a browser check itself.

### Added
- **A one-hour prompt cache for the main session.** With an API key, a cloud provider or usage credits the cache lives five minutes, less than most agents run, so the main session paid for its whole context again after each one. `/frg:setup-wizard` now asks about it together with the context window and writes `"promptCacheTtl": "1h"` into `.claude/settings.json`. It finds the default by the names of environment variables and of `apiKeyHelper`, never shows a value, and does not ask when you have already set a cache time. Subagents stay at five minutes, where one hour would cost more.
- `comment_lint.py` lists a comment that cites code by its line number (`foo.ts:120`, "lines 10-20") as advisory `A9`, for every line of a comment the change touches. It never blocks and never waits for you. The implementing and repairing agents name the symbol instead, and a repair clears every line number in the comment.

### Changed
- **What a task expects must still hold after the tasks before it.** `/frg:breakdown` and the breakdown-gate (BG-03) accepted a fact that is true in today's code although an earlier task changes it, and `/frg:implement` then stopped there. Such a fact is now written as the state after that task, or the order is corrected. An earlier task that edits the same file and leaves the fact true is no finding.
- **A missing name no longer sends the plan back.** When the plan describes a separate thing (a map, a helper, a type) without a name and a task must refer to it, `/frg:breakdown` names it by the project's conventions, writes the name into the plan and lists it in its summary; the plan stays approved. A name that code outside the feature imports, a public API, a contract field, a schema, a route, a stored or configured name and any open choice of behaviour still go back to `/frg:plan`.
- **The conductor never checks the running app itself.** When you have signed in, started the server or handed a check to the agent, the `/frg:verify` runner does it and returns the result. `/frg:verify` and the `ac-verifier` agent take such a hand-over also for a criterion the plan left to a person. After `/frg:finalize` the check changes no file and makes no commit; a failed one is fixed the way a finding of the independent review is.
- `docs/autonomous-mode.md` says what `fix=interactive` and `commit=interactive` in `DELIVERY_GATES` cost: every small fix and every commit message then waits for a person.
- Template version: 1.77.1 → 1.78.0

### For existing projects
- `update.sh` does not change your cache time. If you pay per token, add `"promptCacheTtl": "1h"` to `.claude/settings.json` (Claude Code 2.1.242 or later). On a subscription within its plan there is nothing to do. On Amazon Bedrock not every model has the one-hour cache; `docs/setup-and-configuration.md` says how to check.
- `update.sh` brings the new BG-03 into `.claude/checklists/breakdown-gate.md` when you have not changed that item.
- Look at `DELIVERY_GATES` in `.claude/project-config.json`: remove `fix=interactive` and `commit=interactive` when you do not want a run to wait for each of them.

## [1.77.1] - 2026-12-23

A document that `/frg:refresh-docs` created for a new area was poorer than one of `/frg:onboard`. Both commands had their own instructions for it, and only onboard's asked for real research.

### Changed
- **A new document is written the same way by every command.** The steps are in one place, `_project-docs.md` → "A New Document": read the whole area and the functions where its rules are decided, search for callers, go through earlier documents, look for the reason of a pin or a switched-off rule, name what was not read. `/frg:onboard`, `/frg:refresh-docs`, `/frg:finalize` and `/frg:fix` follow it. Updating a document that exists stays as light as before.
- `/frg:refresh-docs` plans its new documents before it asks you to confirm: also one for a new API resource, and a guide for a new starter or template directory. It decides there which area is too small for a document, so no agent links to one that is never written.
- `/frg:refresh-docs` counts all files of an area that gets a new document when it chooses between one agent and several, not only the changed ones. An area of more than about 100 source files is split, as in `/frg:onboard`.
- `/frg:refresh-docs` gives the writer the documents deleted from `docs/` within a year that describe the new area, as `/frg:onboard` does.
- Each agent of a `/frg:refresh-docs` run knows all new documents of the run, so it can link to them. In both commands the area agents leave `docs/overview.md` and `docs/architecture.md` to the last agent, which gets their reports: a new area gets its line in the overview, a shared library its link in the architecture document.
- Template version: 1.77.0 → 1.77.1

### Fixed
- `/frg:refresh-docs` with `--module` or `--since` could mark a document as checked although a changed source file outside that scope had not been compared with it. Such a document now stays stale and is named in the report.
- `/frg:refresh-docs` copied your uncommitted files to a temporary directory that it could not always delete. Git keeps their content now (`git hash-object -w`), with nothing to clean up.

## [1.77.0] - 2026-12-23

`/frg:research` is mandatory before every spec. It was optional, and a spec written without it can re-implement something that is already in the code.

### Changed
- **`/frg:specify` starts no new spec without a finished research report for its request.** It stops before it asks or writes anything and prints the command to run: `/frg:research "<the request as given>"`. There is no question, flag or config key to go on without it. This holds for every spec: feature, structural, change (the small-change path) and remediation, a ticket from `/frg:decompose`, a roadmap item, in manual and conductor mode.
- A finished report quotes the request and has its Summary, Codebase Findings and Constitution Constraints filled in, in any language; "none" is an answer. When you give `/frg:specify` your request instead of a directory, it looks for the saved report that covers it, also on the `spec/` branches. Another feature's report does not count.
- `/frg:research` recommends saving its report every time, because `/frg:specify` starts only from a saved one. It creates the feature's directory and branch, and now asks itself whether a branch that is not the default one is the starting point; `/frg:specify` no longer asks this and has no option to stay without a spec branch.
- `/frg:research` reads a file that the request names, such as a bug file or an audit or verification report. A ticket key inside that file or in its path does not name the feature.
- **The audit gate is checked before the research is paid for.** `/frg:research` runs the same check as `/frg:specify` before its search: the same reasons, question, advisory mode and remediation exception, and the same stop in conductor mode. `/frg:specify` checks again, and asks again only for a reason that "start anyway" did not cover.
- **What a remediation request is** is now written down: it asks to fix themes of the last audit, or names issues and each of them blocks the gate. When it names several issues, the first one names the feature, without a question and without a stop in conductor mode, and `/frg:research` reads all of them.
- `/frg:research` stops at once where no spec could follow: in a directory without a git commit, and while `constitution.md` is not filled in.
- Reworking a built feature (after a rejected `/frg:verify`) starts a new feature. `/frg:research` could take the old feature for an existing spec, and the conductor would then go back to it.
- `/frg:research` for a new request, run on the branch of another feature that has only a report, no longer overwrites that report.
- Commands that sent you to `/frg:specify` for new work now name `/frg:research`: `/frg:fix` for a bug or change that is too large, `/frg:report-bug`, a rejected `/frg:verify`, the setup wizard and `/frg:constitute`.
- After No to the save question, the next step says that you can still ask to save the report.
- `/frg:fix` on its own, for a small bug or change, has no spec and needs no research.
- Template version: 1.76.0 → 1.77.0

### For existing projects
- A project that works without branches: `/frg:research` creates `spec/<directory>` when it saves its report, as before. The answer "stay on the current branch, no spec branch" of `/frg:specify` is gone; merge the spec branch yourself.
- A feature that already has a `spec.md` goes on, with or without a report: `/frg:specify specs/<directory>`, `/frg:plan` and the later commands do not ask for one.
- A line of your own in `CLAUDE.md` that makes research mandatory can go.
- When you edited Forge's flow line in `CLAUDE.md` ("Workflow Commands"), for example its "(optional)", this update reports a conflict there. Take Forge's line.
- Put a rule of your own on a line of its own below Forge's line, with an empty line between, never inside it: an edit inside a Forge line conflicts whenever Forge changes that line.

## [1.76.0] - 2026-12-23

The first field evaluation of `/frg:onboard` 1.73.0: the new documents are far better than the old ones, and lose correct content. Shared libraries shrank to a line in the architecture document, and what only the old documents knew was gone.

### Added
- **A shared library has its own document**: a package or folder that other areas import through a public entry, with one row per export and what a caller cannot guess. Its Contracts do not count against the 150 lines. `docs/architecture.md` links to it and keeps what holds across areas.
- **Earlier documents are input.** `/frg:onboard` gives each area's agent the documents deleted from `docs/` within a year (`project-docs.py removed` lists them; with no repository or no commit it lists none). It carries over each pitfall, reason and constraint that the code still bears out and drops what is false; what the code cannot settle becomes a `Not known` line. You need not delete documents before a run.
- For an exact dependency pin, a rule switched off, a field left out on purpose or a "do not" comment, the agent looks for the reason in the earlier documents and in the git history, and writes it under Pitfalls.
- A starter or template directory gets a guide with its steps.
- `project-docs.py check` reports a document that is still called "(planned)" although it exists.
- In wrapper mode `/frg:finalize` and the push step (`MERGE_MODE` `pr` or `local`) say to merge the wrapper's pull request after the client has merged the source branch: until then the documents describe code that the client's default branch does not have. `project-docs.py index` shows them as stale there.

### Changed
- Documents written together link to each other at once. `project-docs.py stamp` prints a link to a document that is not there yet and goes on; `check` counts it as a problem.
- A rule names the symbol that decides it, and a fallback that each caller applies differently is written per caller. A permission, a role or a feature flag is described once, where it is defined, with the places that apply it.
- `project-docs.py place` names the document of a shared folder (`src/shared/`: `docs/features/shared.md`, `src/lib/http/`: `docs/features/http.md`), and treats `libs/` like `packages/` (`libs/common/`: `docs/libs/common.md`, before `docs/features/<area>.md`).
- Template version: 1.75.1 → 1.76.0

### For existing projects
- Documents stay where they are, also those of an area under `libs/`. To bring in what an earlier run lost, run `/frg:refresh-docs --all`: it updates the documents in place.

## [1.75.1] - 2026-12-23

A new comment that switches a check off was defended without trying the code without it, and a read with no deadline passed the task review.

### Added
- **A new suppression is tried before it is kept** (a lint disable, a type ignore, `@SuppressWarnings`). The implementing agent and every repair agent take out each one they added, run the check on that file and put back only what the check reports. Each kept one is reported with the check's error line, and the line stays in the task's Completion Notes.
- Checklist item TR-30: a suppression with no such line is a Warning, and the fix is to try the code without it.
- `/frg:onboard` names the linter's own option that reports unused suppressions (ESLint, mypy, Ruff, Pylint, golangci-lint) when the project runs without it. It changes no lint configuration.

### Changed
- **A suppression that grows a ratchet reaches you only when it is needed.** The agent stops with the error line, and you decide whether it stays. `/frg:review` takes growth you allowed as kept, and `/frg:finalize` raises the baseline for it; `/frg:fix` does it itself. Until now only copies could be kept that way.
- Checklist item TR-29: a call that can wait forever (the network, another process, a lock, a stream or state read) has a deadline or a way to cancel it, and what happens when it fails or hangs is defined. It stood in TR-17, inside a sentence about entry points, and was read as a rule for those only.
- **A commit of yours beside the fixes of the review before the push is not rewritten.** The second squash offered to keep it apart but had no way to. It now offers only what it can do. Your commit stays with its id: the fixes before it stay commits of their own, those after it become one. Or, after your yes, it goes into the feature's one commit; this is not offered when commits are on a remote or a merge is among them.
- The run report and the findings you leave are no longer amended into a commit of yours at the head of the branch.
- `reviews/accepted.md` names who left a finding (you, a fix run or the conductor) and why. It said "Left by the user" for findings you had wanted fixed. The closing message names those.
- In wrapper mode the closing message says what to do next with the source branch: the push command with the branch and the remote, or the branch to merge it into when there is no remote.
- Template version: 1.75.0 → 1.75.1

### For existing projects
- `update.sh` adds TR-29 and TR-30 to `.claude/checklists/task-review.md` and shortens TR-17 when you have not changed it. An id that your project already uses for an item of its own is left alone.

## [1.75.0] - 2026-12-23

The independent review of a finished feature, by a session that did not build it, now also runs in wrapper projects and with `MERGE_MODE: "local"`, before the code goes out. Until now only a standalone project with pull requests got it.

### Added
- `/frg:review-pr <base>...<branch>` reviews local commits: no push, no host and no `PR_*` command. In a wrapper project both sides are commits or branches of the source repository. Text after the range is your request in your own words; it is a source of criteria, and the main one when there is no ticket.
- `REVIEW_BEFORE_PUSH` in `.claude/project-config.json`: `on` (the default) or `off`, for the new review before the push. `REVIEW_PR_AFTER_OPEN` keeps its meaning, the review after a pull request opens; neither key affects the other. The setup wizard writes both from its one question about the review.
- `/frg:conduct` runs that review once per feature in wrapper mode and with `MERGE_MODE: "local"`, after `/frg:finalize` has squashed and before it tells you to push or merge, or asks about the wrapper's pull request. The session runs in a temporary tree of the commit the feature started from, so the spec, the plan and the reports are not in it, and without Claude Code's own memory, which all worktrees of a repository share.
- You see each finding in one line and choose: fix all, fix the ones you name, or leave them. The fixes go through `/frg:fix`; then the checks of `/frg:verify` and `/frg:finalize` run again, and each repository is one clean commit. What you leave is recorded with your reason in the feature's `reviews/accepted.md`.
- In wrapper mode with `PR_APPROVAL: "auto"`, a Critical or a High security finding or an incomplete review makes the conductor ask. Milder findings are shown with the pull request's URL.
- A session that ended during the review or the fixes goes on there. It waits for a review that is still running, and does not repeat one whose report is whole and whose commit is still the branch's head.
- `spec-cost.py --all-trees` counts the review session as phase `review-pr` of the feature, after a pull request too. Its cost was missing from the ledger.
- `pr-tree.py add '<base>...<branch>'` and `remove --all`; `wip-commits.py status|squash --feature` with `--again`, which makes one commit again of a squashed branch that got fixes. It stops at a commit that Forge did not make for the feature.

### Fixed
- The checkout that the reviewers of a pull request search held Forge's own records (the spec, the plan, the reports); only the diff left them out. They are removed from it, and the reviewers are told not to open them through git either. The `.txt` files under `specs/` are left out as well.
- `check-task-evidence.py` asked for a task commit in a branch that was squashed and then got a fix, which stopped a second `/frg:finalize`.

### Changed
- The review's report is named after the feature: `.git/forge/review-pr/<feature>.md`, not after the pull request.
- Template version: 1.74.0 → 1.75.0

### For existing projects
- The review before the push is on by default: a wrapper project and one with `MERGE_MODE: "local"` pay for one more session per feature. This holds also for a project that has `"REVIEW_PR_AFTER_OPEN": "off"` today, because that key covers only the review after a pull request. To switch the new one off, add `"REVIEW_BEFORE_PUSH": "off"` to `.claude/project-config.json`.
- A feature that started before this update is reviewed only when its branch was rebased onto the update: the review reads the project's rules as they were where the feature started.

## [1.74.0] - 2026-12-23

A project may let the pull request of a clean feature open without a question. Without the new key nothing changes.

### Added
- `PR_APPROVAL` in `.claude/project-config.json`: `ask` (the default) or `auto`. With `auto` and `MERGE_MODE: "pr"`, `/frg:conduct` opens the pull request right after `/frg:finalize` when the feature is clean: the review left nothing to fix before the verification, the verification says APPROVED, every check the project has set up ran to its end, `/frg:finalize` finished, and no open item needs your decision. In any other case it asks as before, and says why. `DELIVERY_GATES: "all"` wins over it.
- The open items then come with the pull request's URL, each with its command. They are not written into the pull request.
- A roadmap run with `auto` opens the pull request instead of parking, waits for the review after it and for the checks, and takes the next item. Findings park the feature. Items that depend on it wait until you merge.
- `/frg:finalize` in a conductor run writes `Clean: yes`, or `Clean: no` with the reasons, into the report's pull request section.

### Fixed
- A run interrupted while it opened the pull request looks for one of the same branch first, so a resume opens no second one.
- `docs/setup-and-configuration.md` said that `MERGE_MODE: "pr"` does not exist in wrapper mode. It opens the wrapper repository's pull request; the source branch is yours to push.
- `docs/install-update-files.md` says that in wrapper mode the work commits go onto the branch that is checked out in the source repository, so check out a feature branch there before a run.

### Changed
- The final report of a roadmap run lists the open pull requests too.
- Template version: 1.73.1 → 1.74.0

### For existing projects
- To switch it on, add `"PR_APPROVAL": "auto"` to `.claude/project-config.json`. Specs, plans, the choice of review findings to fix and the merge stay with you. In wrapper mode it concerns the wrapper repository's pull request only.

## [1.73.1] - 2026-12-23

Crash recovery and the final squash were sequences of git commands that trusted the checked-out branch and searched the whole history. They were run in toy projects, interrupted at every step, and two of eighteen findings lost work. The other half answers review findings on the quality-profile scripts, `/frg:decompose`, `/frg:security` and the checklists.

### Added
- `scripts/forge/wip-commits.py`: the one place where Forge undoes or squashes work commits, in both repositories of a wrapper project. It checks first, and changes nothing when something is not as the run left it.
- Checklist items PG-A17 (the Migration section of a structural plan), PG-A18 and BG-14 (a step or task that deletes stored data).
- A spec whose request names a design names its source and version; a plan says whose records an id from the client may name.

### Fixed
- **A resumed run threw away an edit you made after the crash.** `wip-commits.py check` lists every uncommitted file, in both repositories, that nothing connects with the run; you are asked once, in autonomous mode too, whether they are yours. Yours stay uncommitted and untouched through later tasks, a rollback, the rebase and the final squash. `CLAUDE.md` forbids every agent to discard, revert or commit a change it cannot attribute.
- **A defect that a reviewer found in existing code stayed in the run reports.** The task report, `/frg:finalize` and the pull request question name it, with the `/frg:report-bug` command that files it.
- The pull request question listed open items that a later step had fixed. `/frg:finalize` checks each against the final state first.
- **A rollback reset whatever branch was checked out.** After a crash, a switch to a hotfix branch and "roll back", the hotfix lost its commits. The crash marker records the branch of both repositories; another branch stops the rollback and the resume, and says which one to check out.
- **A rollback dropped commits you made after the crash.** They are shown and nothing is touched. A tag or another branch that holds them lets the rollback go on. Commits already on a remote go back only after your yes.
- **An interrupted `/frg:finalize` could not be run again**: staged changes stopped it, or it said "nothing to finalize" while the client's repository was still unsquashed. It goes on where it stopped, inside a squash, between the two repositories and after both.
- **The client's squash searched its whole history for `[WIP]`.** One old commit of that name made it skip every squash, or, without a remote, put other people's commits into the feature's. The range is the feature's own commits; when the base is not certain it asks.
- `/frg:finalize` on the default branch found nothing to squash.
- `/frg:finalize` with the client's repository on another branch reported "no source changes". The task review record names the branch now.
- A rollback in wrapper mode left your own edits to workspace files in the stash. They come back, as in a standalone project.
- A `/frg:fix` that changed only the client's code and was interrupted before its squash left its checkpoint commit. A crash between the checkpoint and its marker left a second one.
- A commit that is not the fix's no longer disappears into its squash: it is shown first.
- A client's git hook that refuses a commit: the message is shown, the final squash is undone with the `[WIP]` commits back in place, and hooks are skipped only on your word.
- The scan for Forge files called new files in a client's own `specs/` or `.claude/` folder a mistake.
- The source repository's base branch was guessed when nobody had named it: the review listed other people's files, and a rebase replayed pushed commits. The setup wizard asks for it, and an existing project is asked once.
- `install.sh --wrapper <dir> ./apps/shop` wrote an ignore line that ignores nothing.
- A source folder with a space in its name broke the commands for the client's repository.
- A squash of a branch whose base was force-pushed took the base's dropped commits along.
- A rollback names the commit each branch was at and the stash, also when it is run a second time.
- A nested repository that a rolled-back run left is named, since the retry stops on it.
- `task-review.py` finds the marker from any directory.
- **`/frg:security` with a line range** reviewed the whole file. The lines reach the agent now, and only findings in them are reported.
- `/frg:security` tells its agents to change no file, leaves Forge's own files out when it has no argument, takes 20 files at most there, and names a module whose agent gave no report instead of showing it as clean. The report ends with where a finding goes next.
- **`ratchet.py copies` with a mistyped path** answered "0 groups". It is an error now (exit 2).
- `ratchet.py` took a negative number as a count and would have made it the baseline.
- Scripts that compare with the integration ref say what to do when the ref does not exist or shares no history, where they printed git's own error.
- `quality_profile.py init` says so when it cannot tell the default branch of a wrapper's source repository.
- `check-canonical-sources.py` took a path with a space or brackets for a symbol, and `[id]` in a path for a wildcard.
- `audit-gate.py`: `check-pr` prints why it blocks; `--remediation T1` in a project with an issue tracker was read as issue 1; an advisory gate no longer prints `BLOCKED`.
- `check-task-evidence.py` reads task files that are not added yet.
- `check-decision-records.py` names a `decisionRecords.fragments` directory that does not exist, so a mistyped path shows; it still counts as empty.
- **`/frg:decompose`**: a leaf without a ticket carried the key of an existing issue into `/frg:research`, which took it as the feature's ticket. A restructuring intent, and a tree with nothing new in it, have an answer now.
- **Gate reviewers** were not given `CLAUDE.md` or the quality profile, though their checklists ask about both. Warning and Note are told apart in the reviewer's prompt.
- Checklist items that no reviewer could decide are narrowed: evidence of a test run nobody records, anchors a spec does not name, a source cited in a test comment, which the comment check forbids.

### Changed
- Template version: 1.73.0 → 1.73.1

### For existing projects
- A crash marker written before this version names no workspace branch. When only one branch holds its checkpoint, that is the one; otherwise the rollback asks you to add the line.
- A feature under way whose review records name no branch: `/frg:finalize` asks only when it finds none of its commits in the client's repository.

## [1.73.0] - 2026-12-23

Every document under `docs/` has one structure, written for the agents that read it, and a script that finds, checks and dates it.

### Added
- `.claude/commands/_project-docs.md`: the one structure of a project document. A header says what it covers, which sources it describes and where to start; seven sections, always the same, hold behaviour, contracts, rules, flow, how to extend, pitfalls, and what is not there.
- `scripts/forge/project-docs.py`: `index` names the documents that cover a file, so no command searches `docs/` any more; `check` finds broken paths, names and links; `stamp` records the state of the sources a document was checked against, so a stale one is known; `place` prints where a new one goes, and the document the area already has.
- The document of an area lies where its code lies: `src/billing/` has `docs/billing.md`, `packages/core/src/auth/` has `docs/packages/core/auth.md`. Folders of a technical layer (`services/`, `components/`) are skipped; an area spread over them has `docs/features/<area>.md`, as before. In a Java, Kotlin, Scala or Groovy tree the area starts below `src/main/java/com/acme/`. `/frg:onboard` shows the places in its plan.
- `DOCS_LAYOUT` in `.claude/project-config.json`: a project may keep its documents in places of its own.
- `/frg:review-pr` reads the pull request in a temporary checkout outside the project (`scripts/forge/pr-tree.py`): agents search it and read the parts they need, where they used to load whole files with `git show`. In a standalone project it carries your local harness instead of the pull request's, whose `CLAUDE.md`, `AGENTS.md`, `.mcp.json` and `.claude/` are removed in every folder and reviewed from the diff; in a wrapper project the source stays as the author has it. No git hook of the repository runs, a symbolic link cannot lead out of it, and your other worktrees are not touched.
- `PR_CHECK_COMMAND` in `.claude/project-config.json`: runs the project's tests on the pull request in that checkout. Off by default, since it executes the author's code.
- A document anywhere under `docs/` is found when it has the header, or when its path mirrors a source directory or file and most of the source files its text names lie there. Any other document stays the project's own.
- `/frg:refresh-docs --convert`: brings documents in free form into the structure, after asking.

### Changed
- `/frg:review-pr` launches its agents for every pull request, also for a small diff.
- The keys and presets of `/frg:review-pr` are in `.claude/commands/_review-pr-config.md`.
- `/frg:onboard`: one agent per area reads the code and writes that area's documents, on the Think model; architecture and overview come last, from their reports. Before, one agent wrote everything from summaries of signatures, and the rules inside function bodies were lost.
- `/frg:finalize`, `/frg:fix` and `/frg:refresh-docs` update the document that covers the changed files. The tech-writer runs on `sonnet` there.
- `/frg:research`, `/frg:specify`, `/frg:plan` and `/frg:breakdown` take their documents from `project-docs.py index`; a task names the sections it needs.
- Template version: 1.72.11 → 1.73.0

### Removed
- `.claude/commands/_tech-writer-onboarding.md`.

### For existing projects
- Documents you have stay where they are, those in `docs/features/` too: an area that has one gets no second, and nothing is moved without asking. Only a new area's document takes the new place; `DOCS_LAYOUT` with `"features": "docs/features/<area>.md"` keeps the old one for all.
- Documents you have keep working in their own form. `/frg:onboard` asks before it converts one, and recommends it only for documents an older Forge wrote.
- Measured on one small project, documented by both versions, with three runs of the same `/frg:research` on each: the same findings and no false claims on both sides, 12 % cheaper research, 30 % dearer writing. It shows the new form is no worse; a larger project may show more.

## [1.72.11] - 2026-12-23

The commands and the agents read against each other as one system. Each had been rewritten alone; what broke was between them.

### Fixed
- **An agent that stopped with a reason was sent a repair agent.** Agents are told to stop at a second copy, a contract they would have to change or data they may not delete, and no command had a step for it. `/frg:implement` and `/frg:fix` now show the reason and ask; a runner returns it as a blocker.
- **Nobody recorded the approval to delete stored data**, so an approved "drop the column" task stopped. It is an approval item of the plan now, with what is lost and the backup; the answer goes into the plan and the task.
- **`/frg:finalize` took its base from the local default branch.** After the conductor's rebase that branch is behind: the squash was skipped as "already pushed", and the summary listed other people's work.
- **`/frg:verify`**: a security finding fixed after the review stayed Critical for ever; the spec's Complete status, the ticked criteria and the memory entries were never committed, so the pull request carried an unfinished spec; the full test suite did not run although other texts said so; a High performance finding that broke no criterion was lost; `ac-verifier` did not get the spec's tag and could take another feature's test as proof.
- **`/frg:review`**: a rerun forgot what the first review had caught, so the escape analysis did not learn from it; a criterion the plan proves by hand was Critical; the project's own checklist items were skipped where no registry is set, and had no place in the report.
- **`/frg:audit`** on 50 to 200 files kept the findings of the last module only. A project with no tests lost that very finding, and a theme already in the register could be judged fixed.
- **A criterion behind a login** passed `/frg:verify` unchecked when no test account was known. It is checked in the code now.
- **A roadmap run stopped at the first parked feature**: its crash marker blocked every later one.
- A batch that stopped on a failed task ran its build and tests over that task's unfinished code and reopened the good ones.
- **Resuming after a crash**: what the dead session left uncommitted was reviewed by nobody; an agent that was waiting for an answer got a repair agent; and failed checks led to the advice to roll back, though the next step is there to repair them.
- Spec, plan and task files written by hand-run commands were left out of the feature's commits. They are committed before the first task, below its rollback point.
- **A criterion you check by hand** was a done condition no session could meet, or passed on a screenshot. It is listed for you at `/frg:verify`.
- `/frg:finalize` stops when files of yours are staged; they went into the feature's commit.
- A copy you decided to keep failed the ratchet for ever. `/frg:finalize` raises that baseline and names your answer.
- A parked feature is resumed on its own branch, where the questions to ask are.
- `/frg:research` recorded the newest commit of the default branch, not the one it had read, so a stale report looked fresh after a re-run.
- Gate reports: findings are numbered in all three gates, so a re-check knows which one it checks. Lens reviewers read the severity scale of their checklist.
- The intent check no longer reads your plan answers as part of the request.
- A revised spec is a draft again until you approve it.
- A doc comment corrected at `/frg:finalize` is checked and committed.
- A comment-check false positive accepted in `/frg:fix` no longer comes back as Critical in `/frg:review`.
- A copy you decided to keep is no longer Critical for the code reviewer.
- **`/frg:review-pr`**, from its first run on a real pull request: the session no longer loads the whole diff, which brought it to the context limit, since the agents read it themselves; decisions in the parent, the subtasks and linked issues count as criteria; a long list goes to the agent as the command that prints it; the constitution is given as a path.
- `comment_lint.py` reads each language by its own comment and string rules: comments in Vue and Svelte styles, SQL, PHP, PowerShell, Lua, Terraform and YAML were missed or invented, and `RFC 7231 §6`, `OpenAPI spec 3.1` or `finding S3 objects` counted as internal ids.
- `update.sh` stopped looking for unfilled placeholders at the first config value that is not text.

### Changed
- The assignment table and the agents agree on who builds what: `architect` designs interfaces and boundaries, the engineers implement use cases and repositories.
- Engineers run the tests they wrote. `mobile-engineer` no longer builds the project in every task.
- `backend-engineer` and `mobile-engineer` see the project's type rules they are reviewed by; `migration-engineer` gets the reuse rule.
- `/frg:setup-wizard` no longer asks how strict enforcement should be: nothing used the answer.
- Each fix runner writes its own report; they used to overwrite one another.
- Template version: 1.72.10 → 1.72.11

### For existing projects
- Plans approved earlier hold no approval for deleting data. A task that needs one stops and asks.
- `/frg:verify` takes longer by one run of the full test suite.

## [1.72.10] - 2026-12-23

What wrapper projects need from the conductor, the scripts no review had reached, and the documentation read against the code.

### Fixed
- **The hand-back guard refused finished work.** An agent whose completion notice never came, or said "waiting on its own background work" with no word after it, stayed pending for ever: 124 of 125 pending agents in 11,088 saved transcripts. The guard now reads the agent's own transcript.
- **Two heavy builds could run in one slot** when a stale slot was taken over. `gate.sh` also stops its command when it is stopped, limits builds outside a git repository, and refuses a gate name with a slash instead of failing silently.
- **`/frg:finalize` skipped the evidence check without `integrationRef`.** It now falls back to the default branch, and says so when it could check nothing.
- **`new-exports.py` hid the plainest duplicate**: a second function under a name that already exists. It is listed with the other file now. Files such as `index.svelte` in different folders are told apart.
- **Audit register**: a renamed file keeps its finding and your decision about it, the same file under two path forms is one finding, a finding closed and seen again on one day is open, and a missing install date is said aloud.
- **Audit gate**: a remediation spec stays one when its folder is renamed, and a hand-written start line no longer passes `check-pr`.
- **Hubs**: a renamed hub keeps its count, a deleted one is no longer listed.
- **Checklists**: a template item whose id the project had used for its own was lost for good. It arrives once the project gives its item another id, and the update says which.
- The task-review guard no longer refuses a commit because the user edited a file of their own after the review, and a check that takes too long is refused with the reason instead of passing.
- The vague-word check of `spec_lint.py` also reads Ukrainian.

### Added
- **Wrapper projects**: the conductor brings the source repository up to date before the plan and before the review, opens the pull request of the wrapper repository, and never pushes the client's: push guard rule G8 (`SOURCE_REPO_PUSH`: `allow` lifts it).
- `ratchet.py rebase` takes the baselines again after other people's merges into the source repository, and only then.
- Two rules for every runner: stop at a denied permission, and check a claim before it goes into a report.
- `/frg:review` checks the project's own items of `task-review.md`, not only the per-task review.
- `update.sh` warns when a saved baseline missed an earlier update.

### Changed
- Codebase searches and the tech-writer use the light model of the project (`MODEL_LIGHT`), not `haiku` by name.
- The documentation is corrected against the commands and scripts. `DEVELOPMENT-STATUS.md` is a short overview, and what two pages explained at length is explained once.
- Template version: 1.72.9 → 1.72.10

### Removed
- `QUALITY-AUDIT.md`: it described the state of March 2026.

### For existing projects
- A project with neither `integrationRef` nor a default branch that resolves: `/frg:finalize` now stops at the evidence check and names what to set. It used to skip the check.
- `new-exports.py` lists more names than before: likely copies. That is the point of the list.
- A finding registered in a wrapper project under both `<source root>/src/…` and `src/…` has two records; close one by hand.

## [1.72.9] - 2026-12-22

The quality profile in projects that extend it, the installer and updater, and the logic of the check scripts.

### Fixed
- **A profile with keys of the project's own was refused**, and a mistake in any section stopped every check that reads the profile, so `/frg:finalize` ended on exit 2 for a key it does not use. A key Forge does not know is now the project's own: `validate` names it and passes. One that looks like a misspelled Forge key is still a problem. Each script validates only the keys it reads.
- **Wrapper projects**: search scopes, generated folders, hub paths and registry paths may be written from the source root as well as from the project root, and wildcards (`packages/*/src/`) work. A generated folder that is not built yet is no longer an error.
- **The installer destroyed project files.** Installing into a project that already had a `.claude/` deleted its `settings.local.json`, its `memory/` and its own `release.md` command, replaced its `.mcp.json`, and copied the Forge checkout's worktrees and logs. It now copies only what Forge ships, merges `.mcp.json`, and refuses a project that already has Forge (use `update.sh`).
- **`update.sh` stopped halfway** when `.mcp.json` was not valid JSON or had no `mcpServers`. It now finishes and names the file. An update that does stop says so and that it is safe to repeat. A checkout older than the project no longer takes it back without `--force`.
- **Citations with an en dash or a list** (`file.ts:3–9`, `file.ts:3, 9`) were never checked, and nobody was told. They are now.
- `verify_citations.py` refused a report whose empty section said "None found." or "No critical findings.", and lost the findings under `## Note (2)`.
- `spec_lint.py` blocked `` `contracts.md` §2 ``, a linked document and `RFC 7231 §6` as references to an unknown section. A missing reader's version or items file is now work to do (exit 1), not an unreadable file (exit 2).
- `comment-claims.py` found no definitions in Go, Rust, Kotlin, Swift, Java or C# and reported zero, so the review skipped the check. It now reads them.
- `comment_lint.py` blocked the acceptance-criterion title that a Python test carries in its docstring. It and `comment-claims.py` now also say "not checked" on stdout when they cannot run.
- `check-enforcement-map.py` counted a rule as enforced when its lint rule was `off` or its checklist was switched off, and passed when `rulePattern` matched nothing.
- `nested-pending.py` and `wave-preflight.py` called an empty or unknown transcript finished. The pre-wave check now also names nested agents whose transcript it could not find.
- `spec-cost.py` printed `$0.00` for a window without a single call; it now says so and exits 2. `/frg:conduct` writes the start time in the form the script reads.

- **A stale research report looked fresh in a wrapper project**: its commit and its paths were read in the wrapper repository, which does not hold the code. Both now belong to the source repository, and an error of that diff means stale.
- `count-tools.py matches` did not count new files that are not committed yet, so a ratchet passed on them.
- `ratchet.py update` dropped every other key of the baseline file.
- `update.sh` left an old command file behind when an earlier update was made by hand. It now removes it when it is exactly a file Forge once shipped; anything else under that name stays.

### Added
- **Recorded local edits.** A project lists the Forge-owned files it edits on purpose in `.claude/forge-local-edits`, one path per line. `update.sh` then merges each update into them instead of overwriting them; a conflict keeps the project's file and saves the attempt.
- `.claude/model-prices.json`, optional: the project's own prices for `spec-cost.py`. Forge ships none for models called through Amazon Bedrock or another provider, because they depend on the region and the contract; such calls are shown in tokens.
- `sourceIntegrationRef` in the quality profile: the branch the product code is compared against in a wrapper project, when it differs from the wrapper's own `integrationRef`. New installs fill it from the source repository's default branch.
- `auditGate.mode`: `advisory` prints why an audit is due and never refuses a spec. The default stays `blocking`.

### Changed
- `/frg:conduct` runs the pre-wave check directly; `gate.sh` hid its `ok` line and part of its problems.
- `update.sh` names the tools that a project's own copy of a Forge hook does not cover, and finds a silent background check that hides behind a project script.
- All tests also pass on Linux with Python 3.9.
- Docs: `docs/setup-and-configuration.md`, `docs/machine-checks.md`, `docs/install-update-files.md`.
- Template version: 1.72.8 → 1.72.9

### For existing projects
- A wrapper project whose source repository works on another branch than the wrapper: add `"sourceIntegrationRef": "origin/<that branch>"` to `.claude/quality-profile.json`. Without it the review, hub and comment checks compare with `integrationRef`.

## [1.72.8] - 2026-12-22

The check scripts, read for repeated code. Thirteen of them each called git in their own way, and the copies missed different things.

### Fixed
- **A check could pass because it read nothing.** With `diff.noprefix`, `diff.mnemonicPrefix` or an external diff tool in the developer's git settings, `comment_lint.py`, `new-exports.py` and `check-canonical-sources.py --forbidden --base` saw no changed file and reported a clean result.
- **`check-canonical-sources.py --forbidden` searched only the wrapper repository** in a wrapper project, so it always answered 0 matches for the product code. It now searches the nested source repository too, and `--base` takes a revision of it, which is what `/frg:review` passes.
- **A changed file that is not UTF-8** crashed `check-canonical-sources.py --forbidden --base` and `ratchet.py copies --added-since`.
- **File names with non-ASCII letters or quotes**: `task-review.py` hashed such a file as deleted, so a change to it after the review went unnoticed; `check-canonical-sources.py --forbidden` skipped it.
- **A removed SQL or Lua comment line** (`-- …`) was read as a file header by `comment-claims.py`, which then lost the file's later removed lines.
- **`audit-register.py` recorded old code as new** when the developer's `blame.ignoreRevsFile` names a file the project does not have (git 2.32 or later).
- **The task-review guard let a commit through when the review could not be checked** (an unreadable project config or `wip.md`, a checkpoint git does not know). It now refuses and prints the reason. A change of more than about 800 files also passed unchecked, because hashing it took longer than the hook waits; the hash now takes one git call.
- **A project that is a folder of a larger repository**: `task-review.py` wrote the review record to the repository's top folder, and `/frg:finalize` then stopped on a finished task.
- `gate.sh` reads the age of a build slot on Linux with the right `stat` form.
- `spec-cost.py` treats an empty `CLAUDE_CONFIG_DIR` as unset, as the other scripts do.

### Changed
- New `scripts/forge/git_read.py`: the one place the scripts call git and read a diff. A test keeps it the only one.
- `audit-register.py` and `task-review.py` read `SOURCE_ROOT` through `quality_profile.py`; an unusable value is an error (exit 2) instead of a silent fallback to the workspace.
- Other repeated code merged: the ticket-key reader, two regular expressions, the runner of ratchet commands.
- Docs: `docs/machine-checks.md`, `DEVELOPMENT-STATUS.md`.
- Template version: 1.72.7 → 1.72.8

### For existing projects
- A task that is between its review and its commit while you update may be refused once with "the code changed after its last review", when it renames files or has non-ASCII file names: the record's hash is computed differently for those. Have it reviewed again.

## [1.72.7] - 2026-12-22

The five hooks, read against the current Claude Code and against saved sessions.

### Fixed
- **The hand-back guard was blind.** Since about Claude Code 2.1.337 a subagent's transcript mostly lacks the field the guard read launches from, so it allowed every hand-back without a word; `nested-pending.py` and the pre-wave check use the same parser. It now also reads the launch sentence of the tool's result. In 634 saved runs of these versions 3 had handed back early, each with a background command still running.
- **A refused hand-back could lose the report.** The guard told the runner to end its turn and wait. Claude Code then asks for the report again a few times and ends the runner without one. The refusal now says to wait with one foreground command, and the guard gives way after two refusals (was five). Tried live: the runner waited and its report arrived.
- **The context guard no longer speaks in subagents.** It measured the main session, while the commands told a runner to pause on its message. In 1,669 saved runs no runner had ever received one. A runner now never pauses for context (Claude Code compacts a subagent by itself); the `paused` status is gone.
- **`FORGE_CONTEXT_STOP` below the default warning** (150k of a 200k window) did nothing until the warning was reached.
- `context-guard.py --report` measures the current session, not whichever session of the project was written to last.
- **The task-review guard** refused ordinary commits whose text held "Task 3:" and a word such as "auto-complete". It now looks only at the final `[WIP] Task N: … — complete` commit.
- **The push guard** also reads commands run through the `Monitor` tool, and refuses `git subtree push`, `gh pr review --approve`, `gh repo create` and `gh gist create`.

### Changed
- **Runners launch their agents in the foreground**, several in one message when they can run in parallel: the report comes back as the tool result and there is nothing to wait for. The hand-back guard refuses a background launch inside a subagent (autonomous mode).
- The project config is read in one place, `.claude/hooks/forge/forge_config.py`; three hooks had their own copy.
- Docs: `docs/machine-checks.md`, `docs/autonomous-mode.md`, `DEVELOPMENT-STATUS.md`.
- Template version: 1.72.6 → 1.72.7

### For existing projects
- `update.sh` replaces the hooks and their entries in `.claude/settings.json`. A running session picks them up by itself.

## [1.72.6] - 2026-12-22

The project templates and the storage rules, read against the commands as they are now.

### Removed
- **The type check after every edit.** The wizard wrote a background hook that ran the whole type checker after each Edit or Write. Claude Code does not show the plain output of a background hook to Claude and puts no time limit on it, so no result ever arrived. The commands run the type check themselves after each task and fix.

### Fixed
- **Constitution template:**
  - The scope rules (4.2, 6.1) forbade what `CLAUDE.md` and the implementer's prompt ask for: consolidating a copy the change touches. They now name that exception.
  - The TODO example carried a ticket id, which the comment lint blocks as Critical when the project sets its key pattern. A TODO says what is missing and what it waits for; the ticket belongs in the report.
  - A task is 1–3 files, as in `/frg:plan` and `/frg:breakdown` (was 5–7).
  - Dependency inversion applies across layer boundaries; it no longer asks for an interface KISS forbids. Extending a shared definition is not a breach of open/closed.
  - An agent reads the docs its task names, not every relevant doc.
- **`CLAUDE.md` template:**
  - It said type check, lint and build run on all changed files after each task; in a batch the build and the full test suite run at the end of each wave. The guards that really are hooks are listed.
  - Session state and crash recovery were described twice, with checkpoints "at each phase" that are not made. One description each, `/frg:fix` included.
  - `gate.sh` takes the bare command: `cd <dir> && …` becomes `-C <dir>`, and a trailing `| head` is dropped, since it hides the exit code.
  - It reaches the main session and every subagent, so it says whom a rule is for: the session state and the rules on messages are the main session's; an agent that cannot ask the user stops and reports.
  - The code rules are one short list that points at the constitution (22 rules became 16). SOLID, DRY and KISS, the search rule and the read rule stood in both files in different words.
  - The reading budget sent any survey of more than 5 files to a cheaper search agent, reviewers and implementers included. It is now for finding where something is; what a command names, and every file changed or reviewed, the agent reads itself. The autonomous rules say the same.
  - "Stop and report the question" does not stop a conductor runner at points it decides itself; result blocks and gate return lines keep their ids; the context guard and the commit forms say whom and which repository they are for.
  - Resuming an agent cut off by an error no longer reads as if a repair or a re-review could reuse one.
  - WIP and checkpoint commit forms as the commands write them; the feature's review, verification and summary files are listed.
- **Storage rules:** `In Progress` on a task means its batch gate failed; on a spec, a built change spec. A feature's spec stays `Approved` until `/frg:verify`, which no longer says otherwise.
- **`/frg:finalize`** resumes a tech-writer cut off by an error before it goes on without docs. **`/frg:implement`** reports criteria in words. Gate reviewers are no longer told to read `CLAUDE.md` again: they already have it.
- **`/frg:setup-wizard`** says how to find the type-check and lint commands and writes them without `| head`; two placeholders the template never had are gone. `update.sh` fills a missing type-check command the same way.

### Added
- `/frg:constitute` on a re-run offers the template's current text for a universal section that differs.
- `update.sh` reports the old per-edit check as `IDLE HOOK`; it changes nothing in `settings.json`.

### Changed
- Docs: `README.md`, `docs/README.md`, `docs/machine-checks.md`, `docs/setup-and-configuration.md`, `docs/feature-flow-build-to-finish.md`, `DEVELOPMENT-STATUS.md`.
- Template version: 1.72.5 → 1.72.6

### For existing projects
- `constitution.md` belongs to the project and `update.sh` never changes it. To take the corrected universal rules, run `/frg:constitute` again, or copy sections 3.6, 3.7, 4.2, 4.3, 6.1 and 6.4 from `.claude/templates/constitution.template.md`.
- When `update.sh` prints `IDLE HOOK`, remove that `PostToolUse` entry from `.claude/settings.json` if it only checks.
- Not measured.

## [1.72.5] - 2026-12-22

### Added
- **`/frg:plan` knows what its gate asks.** Seven plan-gate items asked for content the author was never told to write: write paths per role, bounds of numeric inputs, the write boundary of a file command, shared caps, reversible hashes, registration points, closed sets. The gate found them one by one and the plan was repaired. `_plan-checks.md` names them, with the section each goes to, written only when the plan has the thing.

### Changed
- Docs: `docs/feature-flow-spec-to-tasks.md`.
- Template version: 1.72.4 → 1.72.5

### For existing projects
- `update.sh` replaces the changed files. No setting changes.
- Not measured. In earlier projects' plan-gate reports each of these items came up again and again, though not in every plan.

## [1.72.4] - 2026-12-22

The last two groups of the agent review: `devops-engineer`, `migration-engineer`, `runtime-debugger`, `ac-verifier`, `design-auditor`, `tech-writer`. All 16 agent templates have been reviewed. And `update.sh` now delivers such changes: it left most customised agents, and every checklist, as they were.

### Fixed
- **Agent updates reach projects.** The setup wizard adds a project's notes after an agent's last line; as soon as the template changed that line, the merge stopped on a conflict and the agent stayed as it was, with one warning among many. On copies of four projects 36 of 47 agent merges stopped this way; none does now. The notes are set aside for the merge and put back.
- **A real conflict can be finished.** The attempt, with both sides marked, is saved under `.claude/.update-backup/<…>/conflicts/`, and the report ends with the files that were not updated and a sentence to give Claude.
- **Agents no longer promise or attempt what they may not do.** `devops-engineer` was to "test changes in a branch before merging" and "verify builds pass", though agents neither push nor merge here; it checks locally and lists what the first pipeline run must confirm. It never deploys or changes cloud, repository or CI settings. `migration-engineer` was to test on "a copy of production data"; it uses a local or test database only.
- **`runtime-debugger` knows a diagnosis from a repair.** `/frg:fix` launches it to diagnose only, while its own file called the fix loop mandatory and ended in a memory edit. It also works on the errors it was asked about instead of every error in the application, undoes its own edit only (never a file that held your changes), and does not wait by a fixed `sleep`.
- **`ac-verifier` writes test data only in a local or test environment.** The base URL may point anywhere, and it creates data through the application. It takes a test account from the prompt, seed data or docs, never from `.env`. In `browser-only` and `api-only` mode the other kind of criterion had no defined outcome; it is checked by reading the code. It is no longer told to create tasks, a tool it does not have.
- **`tech-writer`'s normal mode described a job that no longer exists**: a finished task file, once per task. Its prompt gives it a feature's spec and plan, or a fix. Rules stated in two lists are stated once. "Every documented function must have a usage example" stood against "keep it short"; a public API gets one example, from real code.
- **The constitution template ordered docs "after every task"**, as mandatory, so a strict reviewer could block a task for it. Docs are written when a feature or a fix is finished.
- **`design-auditor`** had no answer for a task that asks it to fix, or for a missing browser; it marks what it could not check instead of passing it. A failure is critical when it keeps someone from using the feature, not whenever it is about accessibility.
- `migration-engineer` applies its three steps where consumers, data or deployed versions cannot switch at once, not to every internal change.
- `/frg:fix`, `/frg:finalize` and `/frg:refresh-docs` no longer paste the documentation agent's file into its own prompt.
- The onboarding docs template drew the domain layer depending on data, like the architect's before 1.72.2.

### Added
- **Checklists follow the template where the project left them alone.** `update.sh` never updated them, so each release listed items to copy by hand, and projects kept old text. An item or header line whose text is still one the template shipped is updated or removed, new items are added, and an item the project wrote, changed or added an origin to is never touched; it is named when the template changed it too. The old file is backed up, and `.claude/checklists/.delivered` (commit it) keeps an item you delete from coming back; on this first run, without that record, a deleted item comes back once and is named. This needs the Forge repository's git history (a clone, not an archive).

### Changed
- `devops-engineer`'s practices are defaults that the project's own pipelines and constitution override; CodePush, which was retired, is gone.
- Docs: `docs/agents.md`.
- Template version: 1.72.3 → 1.72.4

### For existing projects
- `update.sh` merges the agents, replaces the commands and updates the checklists' unchanged items, those of 1.72.0 to 1.72.2 included: the lists to copy by hand in those releases are no longer needed. The constitution is yours: when its section 6.4 says "After every task, the tech-writer agent updates `docs/`", change it to "when a feature or a fix is finished".

## [1.72.3] - 2026-12-22

The fourth group of the agent review: `backend-engineer`, `frontend-engineer`, `mobile-engineer`, `db-engineer`, and the rules that nine agents share.

### Fixed
- **The shared rules have one full text.** The reuse rule and the comment rule stood in full in nine agent files and again in the prompt `/frg:implement` and `/frg:fix` paste. The full rules stay in the prompt and replace the agent's; the agent files carry a short form, for the launches that get no such prompt: a repair agent, or an agent you launch yourself. `architect`, `api-designer`, `qa-engineer`, `devops-engineer` and `migration-engineer` get it too.
- **One answer to a copy outside the task.** The agent files said to move it to the shared layer "in this task"; the prompt said to stop and report when that leaves the task's files and their direct consumers. Both say the latter now.
- **`db-engineer`'s migration rules contradicted each other**: "forward-only" beside "always include a down migration". An applied migration is never edited; a down migration is written unless the project is forward-only. Migrations run on a local or test database only. Data is deleted only when the task or spec records the user's approval; an agent cannot ask for it. An index is added where the query plan or the size shows it pays, not for every filtered column.
- **`frontend-engineer`** was forbidden to touch a parent's styles, also when the cause is there; it may when that file is in scope, and reports it otherwise. "Use {{STYLING}} utility classes" made no sense for a project styled another way.
- **`mobile-engineer`** treated offline storage and sync as a principle of every feature; it follows the spec or the constitution. Without a simulator or emulator it says so instead of claiming the check.
- Rules these agents stated two or three times (validation, constitution, type check, scope) are stated once.

### Changed
- Tests: the short rules are identical in all nine agents, the prompt carries the full ones, and no agent repeats 20 or more words of the prompt.
- Docs: `docs/agents.md`.
- Template version: 1.72.2 → 1.72.3

### For existing projects
- `update.sh` merges the agents; your own edits to them are kept. No setting changes.
- Not measured.

## [1.72.2] - 2026-12-22

The third group of the agent review: `architect`, `api-designer`, and the `spec-gate`, `plan-gate` and `breakdown-gate` checklists.

### Fixed
- **The architect's layer rules contradicted themselves and the plan gate.** They drew "presentation → domain → data" beside a domain with no outside dependency, and told presentation to orchestrate use cases, which the plan gate makes Critical. The layers are now the ones the constitution sets; with a domain layer, presentation and data both depend on it, and presentation orchestrates nothing.
- **SOLID without its limit.** The architect was told to extend and depend through abstractions, while the plan gate and the constitution's KISS rule reject an abstraction nobody needs yet. The limit stands beside the rules.
- **Error details are for the client.** The API designer's error shape had "details (debugging)", against the backend agent's rule never to expose internals.
- **The API designer's defaults no longer compete with the project's API**: the existing API, the feature's `contracts.md` and the constitution win. An approved contract is implemented as written; before, the agent was to validate it with a backend agent that some projects do not have.
- **The breakdown gate knows the rule for mechanical tasks.** `/frg:breakdown` gives a task that only follows a pattern to the agent of its nearest dependency; the gate's reviewer saw only the assignment table and could report the right agent as wrong.
- **Plan-gate items no plan could meet**: PG-A12 read "the tasks", which do not exist yet, and had no room for a copy the user already chose to keep; PG-Q02 and PG-Q05 asked for end-to-end and browser tests in projects with no runner; PG-Q06 asked for a traceability list the plan does not have (it reads the Build Order now). PG-Q02 asks for the spec tag too.
- **The level of a criterion's proof has one place, the plan.** SG-01 asked every criterion of the spec to name how it is checked, which the spec format has no place for; the plan gate asked it of the plan (PG-Q01), and `/frg:plan` never told the author to write it. The Build Order's Serves column holds it now: `AC-3 (unit)`. A structural spec's criteria still name their check.

### Changed
- `architect` says what changes when it reviews, implements or designs, `api-designer` when it implements or designs; the architect's rules no longer state reuse, minimal changes and the type check twice.
- The plan's Layer Map takes the constitution's layers; its three fixed rows are an example.
- Docs: `docs/agents.md`, `docs/feature-flow-spec-to-tasks.md`.
- Template version: 1.72.1 → 1.72.2

### For existing projects
- `update.sh` merges the agents and replaces `_agent-assignment.md`, `_plan-templates.md` and `/frg:plan`. The checklists are yours, and `update.sh` never overwrites them. Copy by hand into `.claude/checklists/`:
  - `spec-gate.md`: SG-01;
  - `plan-gate.md`: the `**Inputs**` line, PG-A12, PG-Q02, PG-Q05, PG-Q06;
  - `breakdown-gate.md`: BG-01, BG-06.
- Not measured: checked by reading, by gate reports from earlier projects, and by an independent review.

## [1.72.1] - 2026-12-22

The second group of the agent review: `security-reviewer`, `performance-analyst`, `qa-engineer`, and the commands that launch them.

### Fixed
- **A Critical test gap stays Critical.** The test-lens checklist makes a test that cannot fail Critical when it is a criterion's only proof, but `/frg:review`'s report had no place for the severity and `/frg:verify` turned every gap into a Warning, which blocks nothing. The report carries each gap's severity, and `/frg:verify` keeps the severity of each gap that is still there. A criterion that no test proves is Critical as well, unless the plan verifies it another way: it had ranked below a useless test.
- **"Adequate" and "gaps found" have a definition**: gaps found when any Critical or Warning is listed. `/frg:review`'s summary gives their counts, so a Critical gap is fixed before `/frg:verify`, not found there. The verdict was the agent's to guess.
- **The performance agent is told what a review is.** Its rules said to measure before and after, fix the biggest bottleneck and list the changes made, while the review commands ask it to answer questions from the code. It has a review mode with its own report line, `file:line` included.
- **The test agent is told which of its three jobs it has**: assess and write nothing, check a fix's tests, or write tests. One workflow ended in "write tests", also during a review.
- **Report only, in the prompt.** `/frg:review` and `/frg:review-pr` tell every agent they launch to change no file. Nothing said so to the security and performance agents.
- **No agent file is pasted into its own agent.** `/frg:review`, `/frg:review-pr` and `/frg:audit` told the session to paste the security, code-review and audit agents' files into prompts for those same agents, which already run on them. They are launched by type, with their own model, effort and tools.
- `security-reviewer`: no "PASS / FAIL" line that nothing defined or read; a constitution rule broken is Critical and advice is not, as for the code reviewer; parsed JSON is no longer called unsafe deserialization; browser storage is judged by what reaches it (cookie flags), not by "encryption".
- `/frg:security` said dependencies were not checked, whatever the agent had run.

### Added
- `security-reviewer` checks that a client-supplied id belongs to the caller before the record is used (the plan gate asked this of the plan, nobody asked it of the code) and that a URL the server fetches comes from an allowlist. It runs the dependency audit command when a manifest or lockfile is under review. Critical and High need an exploit path it can name.

### Changed
- Docs: `docs/agents.md`, `docs/feature-flow-build-to-finish.md`.
- Template version: 1.72.0 → 1.72.1

### For existing projects
- `update.sh` merges the agents and replaces the commands. No setting changes. A `review.md` written before this release has no severities on its test gaps: `/frg:verify` treats them as Warnings, as before.
- Not measured. In the maintainer's earlier sessions the security agent was launched by its type every time, and no review agent had edited project code: the launch and "report only" fixes remove a contradiction and a duplicate, not a seen failure.

## [1.72.0] - 2026-12-22

The first release of the review of the agent templates and the checklists, one group at a time: `code-reviewer`, with the two checklists it works from, `task-review` and `test-lens`.

### Fixed
- **A checklist item that could never be checked is gone.** TR-25 asked the per-task reviewer for the task's status, notes and commit, which are written after that review; the command told the reviewer to ignore it. `check-task-evidence.py` checks the notes, the review record and the commit at `/frg:finalize` (when `integrationRef` is set, as the setup wizard sets it); the Done When conditions stay with `/frg:implement`'s own verification, and no second agent reads them.
- **Copied test setups follow the constitution.** TL-24 still made a copied setup, fake or fixture Critical at the third copy, and only in projects with ratchets; the extraction rule has said the second copy since 1.53.0.
- **An unmeasured size no longer disappears.** TR-07 made it a Warning that named a later check. In autonomous mode every Warning goes to a repair agent, which had nothing to repair, and the Warning counted as repaired. Its fix is now a test that measures the size; when a later task measures it, it is an Info that names the task.
- **"A constitution violation is always critical" has its limits written down.** It contradicted the checklist, which makes a needless doc comment (a constitution rule) a Suggestion, and it covered PREFER lines, `[recommended]` rules and guidelines, which are advice (a Suggestion). `/frg:review-pr` and `/frg:audit` say the same.
- **The reviewer is not asked to change code.** TL-01 offered a run against a mutated line to a reviewer that may edit nothing; it checks by reading.
- **A test that passes the review can be found by `/frg:verify`.** TL-05 asked for the criterion id in the title; the verifier searches for the id and the spec tag.
- **The review report has a place for what the checklists ask**: the failed item or rule, the quoted evidence, the search run for each new export, and the lines judged false positives.
- The checklists' headers name every command that uses them, and no longer promise a different model from the author's: nothing in the code review sets one.

### Changed
- **Which failure paths need a test.** TL-06 asked for a test of every one, while `_test-rules.md` says a branch does not by itself require a test. A test is required for every failure the caller can see (an error code, a message, an exit status, a rejected input) and every fail-closed branch; another failure branch needs none of its own.
- TR-27 and TR-28 no longer repeat the constitution's doc-comment rule and the script's list; they keep the script, the severities and the inline-comment rules. The full rule stays in the constitution and the agent templates.
- Tests: every checklist id cited in the commands, agent templates, scripts and docs exists in a checklist, and no id is used twice.
- Docs: `docs/agents.md`, `docs/feature-flow-build-to-finish.md`, `DEVELOPMENT-STATUS.md`.
- Template version: 1.71.8 → 1.72.0

### For existing projects
- The `code-reviewer` agent takes the change through the usual merge on update. The checklists are yours, and `update.sh` never overwrites them. Copy by hand into `.claude/checklists/`:
  - `task-review.md`: the `**Runs**` and `**Inputs**` lines, TR-07, TR-27, TR-28; delete TR-25;
  - `test-lens.md`: the `**Runs**` line, TL-01, TL-05, TL-06, TL-24.
- Until you do, nothing breaks: the commands still tell the reviewer to leave TR-25's points alone, and the old TL-06 only asks for more tests.
- Not measured: checked by reading and an independent review.

## [1.71.8] - 2026-12-23

The review of the shared command parts (`.claude/commands/_*.md`, a logic pass and a duplication pass). All 19 are in use and every reference to a section of theirs resolves; `_independent-gate.md` had its review in 1.71.4.

### Fixed
- **A rollback after a crash leaves nothing behind and hides nothing.** Recovery ran a plain `git stash` and a reset. Files the broken run had created stayed in the tree, and the next run took them for yours and never judged them; your own edits from before the run went into the stash without a word. The run's files go into a named stash now, your edits come back (only from the stash this rollback made), and a file that holds both is named to you. Work-in-progress commits never take a file you had changed before the run.
- **Wrapper mode no longer blames the client's files.** The isolation check scanned the source repository for `CLAUDE.md`, `.claude/`, `bugs/` and the like, so a client repository that has its own failed every task's checks and sent a repair agent after them. It looks only at files the run added at the root of that repository.
- **A Critical review fix is checked.** After a repair of a Critical finding only the reviewer ran again; the type check, lint and tests did not, though they do after a Warning's repair.
- **Batch gate.** Repairs made at the gate came after the tasks' reviews and were seen by no reviewer; they get one. A failed gate left its status changes uncommitted, and running the tasks again would have built them a second time: the changes are committed, and a new run goes to the gate. A `Batch gate pending:` line survives the next task; `session-state.md` is rewritten after each one and dropped it. A single task with that line pending runs the full test suite; before, only its build and its own tests ran. After the guard's stop message the run stops where the message says, not at the end of the task.
- **The context advice follows the real context.** The task count in `session-state.md` was carried into new sessions and past a compaction, so a fresh session was told its context was heavy, and without the guard a batch paused after every task. The guard's message decides; the count, used only without the guard, is of this conversation.
- **The source commit's ticket** falls back to the feature's folder, then to a question; before, a branch without a key left the format with nothing to put in it. Keys with digits (`P2P-12`) are recognised.
- **`/frg:verify`'s intent check** left `audits/` and `decompositions/` in the diff it calls code. In wrapper mode it and `/frg:review` no longer skip client folders named `bugs/` or `research/`.
- In `/frg:fix` a missing test at an external boundary is a Warning (nobody enforced the rule there), and a change across two layers names which one agent makes it.
- The context guard's message pointed to the wrong step.

### Changed
- Said once: the compaction command (three copies), the review rule in the pipeline's opening rules.
- Docs: `docs/feature-flow-build-to-finish.md`, `docs/install-update-files.md`.
- Template version: 1.71.7 → 1.71.8

### For existing projects
- `update.sh` replaces the changed files; an edited copy is backed up. No setting changes. In wrapper mode, `hubFiles.commitPattern` in `quality-profile.json` may still hold the older `^\[[A-Z]{2,}-[0-9]+\] - `; widen it when your keys hold digits.
- Not changed: `_plan-checks.md`, `_specify-checks.md`, `_approval.md`, `_writing.md`, `_plan-templates.md`, `_decompose-parts.md`, `_review-after-pr.md`, `_fix-change.md` and `_autonomous-mode.md` were read and hold no contradiction worth a change; the first two are measured texts.
- Not measured: the two rollback faults and the isolation fault were reproduced on a test repository; the new rollback steps were not run, only read and reviewed.

## [1.71.7] - 2026-12-23

The review of `/frg:setup-wizard`, `/frg:constitute` and `/frg:onboard` (a logic pass and a duplication pass). With it every Forge command has had both.

### Fixed
- **The wizard keeps the templates.** At its end it offered to delete `.claude/templates/` as "no longer needed", while the next step, `/frg:constitute`, reads the constitution template there.
- **`update.sh` updates `.claude/templates/`.** The folder was missing from the files Forge owns, so a corrected constitution, settings or memory template never reached an installed project, and a deleted folder never came back. A test covers both.
- **A grown project leaves greenfield mode.** The constitution tells you to run `/frg:constitute` again at 20 source files to get rules from real code, but the command took the mode from `project-config.json`, which still said greenfield, and interviewed you again; `/frg:onboard` refused the project for the same reason. At 20 files the command switches to the existing-codebase mode and writes it down.
- **A second `/frg:constitute` updates.** It replaced the whole file, and wrote it before you approved, so rules you had added, rule ids and the Enforcement Map were lost. It updates the file now, after you approve the list of changes: your rules stay, a rule the code contradicts is a question, and the review lists what was added, changed and removed.
- **A second wizard run keeps more.** It overwrote customised agents without asking. `settings.json` was all or nothing: keeping yours left out the Forge hooks, so the push and review guards did not run. It asks once about the agents you changed, merges `settings.json` without adding a hook twice, takes its defaults from the existing `project-config.json` and keeps `quality-profile.json`.
- **You are told what to commit**, after the wizard, `/frg:constitute` and `/frg:onboard`. The audit dates old code by the commit that installed Forge, and `/frg:refresh-docs` compares against the last commit of `docs/`.
- **The wrapper summary was wrong**: it said that code in the inner repository is committed by hand, while the commands commit there and squash at the end.
- `/frg:audit` gave a false reason (that agents cannot start agents) for not splitting its structural lens by module; the rule stays.

### Changed
- The structure of the constitution is said once, in its template; `/frg:constitute` says what each project section holds. Also said once in the wizard: the model tiers, "never subtract from the template", the greenfield examples; a line that pointed to a constitution not written yet is gone.
- `setup-wizard.md`: 40,605 → 40,423 bytes; `constitute.md`: 16,497 → 16,452; `audit.md`: 48,192 → 48,144.
- Docs: `docs/setup-and-configuration.md`, `docs/install-update-files.md`, `docs/agents.md`, `docs/other-commands.md`.
- Template version: 1.71.6 → 1.71.7

### For existing projects
- `update.sh` replaces the four command files and `.claude/templates/`, which comes back if you had deleted it; an edited copy is backed up.
- A project set up as greenfield that has grown: run `/frg:constitute` again.
- Not measured: the template update was tested with `update.sh` on an installed project; the rest was checked by reading and an independent review.

## [1.71.6] - 2026-12-23

The review of `/frg:security`, `/frg:report-bug`, `/frg:refresh-docs` and `/frg:decompose` (a logic pass and a duplication pass).

### Fixed
- **`/frg:refresh-docs` could delete unfinished work.** It takes files with uncommitted changes into its scope, lets the tech-writer correct doc comments in them, and when the type check failed it ran `git checkout -- <file>`, which also dropped your own uncommitted changes (reproduced on a test repository). The command records these files at the start, with `--module` and `--since` too; they are only read: never edited, staged or reverted, and a wrong doc comment in them is reported to you. A re-run after a failed check happens once.
- **`/frg:refresh-docs` commits only its own changes.** It ran `git add docs/` and committed whatever was staged. It stops at the start when something is staged or `docs/` has uncommitted changes, and stages by path only what the tech-writer changed, a new doc included (one that only created files was not committed at all). A memory entry is committed alone.
- **New files are seen.** `/frg:refresh-docs` and `/frg:security` with no argument listed changes with `git diff`, which leaves out files not yet added to git, so a security review of your uncommitted work skipped the new code.
- **`/frg:security` says what it did not read.** Above 20 files in a directory, or 200 in the codebase, it reads a selection; the report now counts the rest under "Not Checked". A full scan stays inside the project's search scopes, gets the memory entries as the other modes do, and runs at most 4 agents at once.
- **`/frg:report-bug`** shows an open bug that already describes the same defect before filing a second one (other worktrees and the same message included), and its `/frg:specify` line points to the bug file instead of a bare title.
- **`/frg:decompose`** asks which Jira site to use when there are several, also when reading the parent ticket (it stopped there).

### Changed
- Said once: the facts-only prompt rule (four copies), the tech-writer's two-part prompt, the empty-argument question.
- Docs: `docs/other-commands.md`.
- Template version: 1.71.5 → 1.71.6

### For existing projects
- `update.sh` replaces the four command files and merges one line into the tech-writer agent; an edited copy is backed up. No setting changes.
- Not measured: the lost work and the missed new files were reproduced on a test repository; the rest was checked by reading and an independent review.

## [1.71.5] - 2026-12-22

A duplication pass over `/frg:research`, `/frg:specify` and `/frg:plan`, which had only a logic review in 1.70.1–1.70.5. Little was left to remove; reading them side by side with the later commands showed two gaps.

### Fixed
- **A new feature gets its own branch.** `/frg:specify "<a new feature>"` run on the branch of an earlier feature stayed on that branch, so the new spec was written there, while the later commands take the feature from the branch name and would have picked the earlier one. When the branch's folder already has a spec, the command asks whether you are revising it or starting a new feature; a new feature starts from the default branch or branches off the current one, and cannot stay on the earlier feature's branch.
- **`/frg:plan` with no argument** took the most recently modified feature. It takes the feature of the checked-out `spec/<directory>` branch, otherwise the one approved spec without a plan; with several or none it stops and asks for one. It was the last command of the cycle with the old rule.

### Changed
- Said once: when `/frg:research` searches the web, what its constitution section names, that a change spec skips the gate.
- Docs: `docs/feature-flow-spec-to-tasks.md`.
- Template version: 1.71.4 → 1.71.5

### For existing projects
- `update.sh` replaces `frg/research.md`, `frg/specify.md` and `frg/plan.md`; an edited copy is backed up. No setting changes.
- Not measured: the questions these commands ask about a feature, the report and the spec and plan formats are unchanged.

## [1.71.4] - 2026-12-22

The review of the independent gate (`_independent-gate.md`, shared by `/frg:specify`, `/frg:plan` and `/frg:breakdown`). Contradictions and duplicates only: what the reviewers check, and how, is unchanged.

### Fixed
- **You see what was deferred or rejected.** The gate promised that a finding the author rejects is visible to you and that nothing is dropped silently, but its summary gave only the counts, the fixed ones and the open Criticals. It names each deferred and rejected finding with its reason now.
- **A gate run after your answers keeps the first report.** When your answers changed a spec or a plan, the gate ran again on the changed parts with the instruction to write "the full report" to the same file, so the first round's findings and dispositions, which `/frg:finalize` counts, could be overwritten. The reviewer has a "changed parts only" mode now that adds to the report.
- **A breakdown Warning that only a plan change fixes is a plan gap.** The gate says a task that contradicts a criterion's wording is always fixed, never deferred, while the breakdown may not edit the plan, and its plan-gap stop named Criticals only.

### Changed
- Said once: which reviewer runs on which model, what a gate runner commits and returns (`_approval.md`), that the reviewer edits only its report.
- Docs: `docs/feature-flow-spec-to-tasks.md`.
- Template version: 1.71.3 → 1.71.4

### For existing projects
- `update.sh` replaces `_independent-gate.md` and `frg/breakdown.md`; an edited copy is backed up. No setting or checklist changes.
- Not measured: the reviewers' checks are untouched; the new text was checked by reading and an independent review.

## [1.71.3] - 2026-12-22

The `/frg:conduct` review (a logic pass and a duplication pass).

### Fixed
- **A rebase conflict no longer goes through `/frg:fix`.** That command ends with `git reset --soft` to its checkpoint, which the rebase has moved. Reproduced on a test repository: the rebase was undone, the branch was behind the default branch again, and everything merged there in the meantime was folded into one `fix(...)` commit of the feature. A conflict now gets a **rebase** runner of its own (`_autonomous-mode.md` → "Rebase Runner"): it repeats the rebase, resolves each conflict so that both sides keep their intent, runs the checks, and parks the feature with both sides named when they exclude each other.
- **The ledger holds the current feature.** Its start time and its open items had no place until the feature was parked or completed, so a new session lost both, and with the start the feature's timing and cost. The ledger has a **Started** and an **Open items** line now.
- **Every runner is preceded by the pre-wave check**, not only the ones listed as writing: verify, plan, breakdown and the rebase commit too.
- **A user gate other than spec, plan or PR in a roadmap run parks the feature**, as the rest of the file says; the outcome list said to ask at once. A feature parked before it has a directory gets a resume command that works.
- **A runner that returns `failed`** has an outcome: at most two fresh runners of the phase, then STOP 6.
- **A resume in a new session** has no previous runner to check: the pre-wave check says to leave out the expected commit and the runner id. A retry's effort never goes above `xhigh`.
- The `fix` row names every input the conductor sends (a bug file, a review finding, a CI failure, a change spec).

### Changed
- Said once: when the pull request phases run, the STOP report's content, what the conductor never pushes or merges, that `/frg:plan` gets a fresh runner.
- `conduct.md`: 24,366 → 24,202 bytes. The rebase runner's steps are in `_autonomous-mode.md`, which every runner reads.
- Docs: `docs/autonomous-mode.md`.
- Template version: 1.71.2 → 1.71.3

### For existing projects
- `update.sh` replaces `frg/conduct.md` and `_autonomous-mode.md`; an edited copy is backed up. No setting changes. An older `.claude/delivery-status.md` keeps working; the conductor adds the two lines at the next feature.
- If a conductor run resolved a rebase conflict before this version, look at that branch's `fix(...)` commit: it may hold other features' changes.
- Not measured: the defect was reproduced on a test repository; the new text was checked by reading and an independent review.

## [1.71.2] - 2026-12-22

The `/frg:fix` review (a logic pass and a duplication pass).

### Fixed
- **A resumed fix knows what was approved.** The crash marker held only a one-line description, so a new session that chose "Resume" had no root cause, approach, copies decision or test decision for the repair agent, the code review and the report, and never learned which bug file to close. The `## Fix` block of `wip.md` holds the whole approved diagnosis and the bug file now (a change: its approach, test, agent and bug file too), and recovery reads it.
- **You decide about the siblings.** The class sweep finds other places with the same kind of mistake, but the diagnosis you approve did not show them; you read of them in the final report. They are a line of the diagnosis now, with the ones the fix covers, and the rest get an offer of a bug file.
- **A bug goes In Progress when the fix starts.** The status changed on reading the file, so a fix stopped at the scope check or the diagnosis left the bug In Progress with nobody on it. A rollback sets it back to Open.
- **Wrong input stops.** A bug path that does not exist was treated as a bug's description, and a feature spec's directory as a bug in words. A bug that is already Fixed asks whether it came back.
- **The whole bug file is used**: expected and actual behaviour, evidence and every listed file (before: the description, the severity and the first file).
- **A change spec that is already built says so.** `/frg:fix` sets it In Progress, and a second run then stopped with "The change spec is not approved". It asks whether to build it again now.
- **An autonomous run** knows what to return on wrong input, covers no siblings by itself (they go to the open items), and resumes its own marker by the bug file or spec.
- **The constitution guard runs first**, not after the diagnosis.
- **A doc comment the tech-writer corrects is checked**: it changed source files after the last type check and lint.
- **The 5-file check covers a change too** at its gate, as the documentation said.
- In wrapper mode the bug file's fix notes name the source commit. A bug of a feature ends with the next step, `/frg:verify`.

### Changed
- Said once: the facts-only prompt rule (four copies), the reviewer's second input, the scope constraint, the documentation line of the report, the tech-writer's two-part prompt.
- Docs: `docs/other-commands.md`.
- Template version: 1.71.1 → 1.71.2

### For existing projects
- `update.sh` replaces `frg/fix.md`, `_fix-change.md` and `_recovery.md`; an edited copy is backed up. No setting changes. A `wip.md` from an older version still resumes; in a new session you are asked for the root cause and the bug file.
- Not measured: checked by reading and an independent review.

## [1.71.1] - 2026-12-22

The `/frg:review-pr` review (a logic pass and a duplication pass, checked against `/frg:review` as it is after 1.70.12–1.70.16).

### Fixed
- **The comment lint reads the pull request.** The reviewer was told to run `comment_lint.py`, which reads the working tree: it judged the comments of your local branch and missed the PR's. The script has `--head <rev>` now, as `comment-claims.py` had (both take their default base from that revision), and `/frg:review-pr` gives the reviewer its output for the PR's commit.
- **The review works when the view command cannot run.** The review after a PR falls back to a mode that denies `gh` and relied on the git refs, but `/frg:review-pr` needed the view's head commit to accept them, so nothing was left to review. Now a view that cannot run leaves the title, author, description and issue unknown (said under "Not reviewed") and the fetched commit is reviewed; the command stops only when neither the commands nor the ref answers. A PR the host does not know still stops.
- **The author's spec is left out.** The PR's diff carried `specs/` and the other Forge records into the review that is meant to be independent of them. The `.md` files of those folders are left out and named under "Not reviewed"; other files there are reviewed, since a project without Forge may keep code in a folder of that name.
- **A High security finding is BLOCK**, as `/frg:verify` treats it. Before, a High that was not cheap to fix could end in APPROVE WITH WARNINGS.
- **Test findings count.** They had no severity and no line in the header, so untested criteria could end in APPROVE. Each has a severity now (an untested criterion is at least a Warning) and counts toward the verdict.
- **A tracker that cannot be read is no traceability finding.** Only a PR that names no issue the tracker knows is.
- **No code-reviewer agent**: the main session does the constitution pass and says so. A checklist that is off or missing is listed. A session that cannot ask (print mode) says what it went on without.

### Changed
- Said once, for all agents: the diff and how to read it at the PR head, the criteria list, the facts-only rule (five copies), the "skill level is unknown" instruction, where a skipped or covered check is noted. The diff is read from the fetched refs; `PR_DIFF_COMMAND` is the fallback.
- Docs: `docs/other-commands.md`, `docs/machine-checks.md`.
- Template version: 1.71.0 → 1.71.1

### For existing projects
- `update.sh` replaces `frg/review-pr.md`, `scripts/forge/comment_lint.py` and `scripts/forge/comment-claims.py`; an edited copy is backed up. No setting changes.
- Not measured: the ref fetch, the exclusions and `--head` were run on a small test repository; the command text was checked by reading and an independent review.

## [1.71.0] - 2026-12-22

`/frg:audit` keeps a register of its open findings, and the command's review (a logic pass and a duplication pass). The command is not split: the compaction measurement of 1.66.0 showed a command body comes back whole, so its size alone is no reason.

### Added
- **Findings register** (`audits/register/`, `scripts/forge/audit-register.py`). A broad audit keeps what it finds, and the next audit, by any developer, starts from it instead of re-reading the last 90 days of `specs/*/review.md` (whose Criticals were fixed before verify, and whose matching of a pattern name against a review's words could not match). Built on common practice:
  - **Only new code can block** ("clean as you code", as SonarQube's new-code quality gate). `git blame` dates each finding's quoted line against the day Forge was installed (the first commit of `.claude/template-version`). A theme blocks only with a Critical finding in new code, or when it grew with new-code findings (escalated); a theme whose findings are all old code is drafted as `touch-rule` (fix it when a change touches the file) and never blocks. Blame ignores whitespace changes and moved lines (`-w -M`), compares UTC days, and a shallow clone is refused unless a reference date is given. Before, every theme with a Critical blocked, so the first audit of a legacy project stopped all feature work.
  - **Old code is debt, counted per file** (like a static analyser's baseline, e.g. PHPStan's): one record per source file with its Critical and High counts and rules as of each audit; cleared when an audit reads the file and finds none. The report shows the debt totals and the ten worst files instead of hundreds of items.
  - **Stable identity** (like a SARIF fingerprint): every finding now carries a `Rule:` id from a fixed list (`audit-register.py rules`), and a new-code record's name is a hash of its file, rule and quoted line (one path form). A known finding gets one more `seen` line, never a second record, and the agents receive the open list (`list --open`) with "do not report these again".
  - **Bounded**: at most 15 new and 60 open High records (Critical always); a quote under 20 characters (`}`, `return null;`) is report only. `accept <id> --reason` records a finding the team will not fix (not counted, never reopened, closed when its line goes); `close` closes one by hand.
  - **Mechanical re-check**: at the start of each audit an open finding whose quoted line is still in its file is seen again, the others closed; closed records are dropped 30 days later (found again before that, they reopen). Severity never rises with the number of sightings (the old recurring check raised it by one or two levels).
  - **Several developers**: lines are only appended and `audits/.gitattributes` sets git's built-in `merge=union`; a record's state comes from the dates of its lines (`closed` wins a tie), so either merge direction gives the same answer. Some hosts' web merge ignores merge attributes (merge the base branch locally), and a record deleted on one side while appended to on the other is a modify/delete conflict (`git rm` it).

### Fixed
- **`--since-last` has a base without a committed report.** The changed files were taken from the commit that added the previous report, which a report left uncommitted (the default) does not have. Then, and in wrapper mode (the report and the sources live in different repositories), the base is the last source commit on or before the report's date, on the source repository's own default branch.
- **The default branch is read** from `.claude/project-config.json`; the integration-ref chain used it without reading it.
- **`--uncommitted` sees new files** (untracked, under the search scopes, never `audits/`).
- **One rule for module batching**: Phase 3.4 said module fan-out happens above 200 files; Phase 2 fans out by module at 50–200 files and samples above that.

### Changed
- Said once: the Source Root and the `audits/` location (three statements), the facts-only prompt rule, the temp-file deletion, the two "without an issue tracker" notes. A history reference, a note about the Forge repository's own audit file, the Phase 6 closing note (the report's Methodology says it) and two agent instructions the Adversarial Preamble and the Output Contract already give were removed. The `[RECURRING]` tags and the recurring bonus of the Top 10 score are gone with the old lookup; the ranking (now 4.4) runs before the register update (4.5), so the register takes findings in rank order.
- `audit.md`: 49,048 → 48,192 bytes; the size test's ceiling lowered to match.
- `storage-rules.md`, `README.md` (the `audits/` line), docs: `docs/other-commands.md` (the register, the `--since-last` base, untracked files, module batching), `docs/machine-checks.md` (the new script), `docs/install-update-files.md` (the register files).
- Template version: 1.70.17 → 1.71.0

### For existing projects
- `update.sh` replaces `frg/audit.md` and `storage-rules.md` and adds `scripts/forge/audit-register.py`; an edited copy is backed up. No setting changes.
- The first broad audit after the update starts the register; commit `audits/register/` and `audits/.gitattributes` with the report when you keep audits in git.
- Not measured: the script has unit tests on real git repositories (line ages from back-dated commits, the limits, accepted findings, debt clearing, and two-branch union merges: two appends, and the same new finding added on both sides); the command was checked by reading and an independent review.

## [1.70.17] - 2026-12-22

The documentation checked against the commands after the 1.70.x reviews. Documentation only; no command changes.

### Fixed
- `README.md`: `/frg:audit` is due after every 3 merged features only with the audit gate on.
- `docs/feature-flow-spec-to-tasks.md`: a re-run of `/frg:plan` writes the plan again whole (also how a breakdown stop is settled) and keeps your design answers while the spec is unchanged; the breakdown is saved as Draft, a change the plan lacks is a plan gap, and a breakdown-gate Critical that needs a plan change stops it.
- `docs/autonomous-mode.md`: the review's blockers are Criticals, High security findings and Warnings (the one-round rule covers all Warnings); the review after a PR is skipped when the default branch has no Forge files, and without auto mode it reads the PR through git only.
- `docs/feature-flow-build-to-finish.md`: the task-review hook refuses the final commit with no `wip.md`; autonomous review fixes skip a Warning that contradicts a recorded decision; a failed criterion goes to `/frg:fix`, and an intent surface that needs new behaviour is REJECTED (before: re-run the task, revise the spec).
- `docs/other-commands.md`: a broad `/frg:audit` runs three agent batches; the conductor starts `/frg:review-pr` after a PR opens; `refactor.md` is removed, not kept as a stub.
- `docs/agents.md`: the `general-purpose` fallback is `/frg:fix`'s only (breakdown and implement stop); no task bundling; the qa-engineer in `/frg:fix` checks the fix's own tests; the implementer gets the cited decisions verbatim.
- `docs/machine-checks.md`, `docs/setup-and-configuration.md`, `docs/install-update-files.md`: the commands that call each check script, the autonomous `SessionStart` hook note, `install.sh` adding Forge's ignore lines, `/frg:plan` writing to `history.md`.

### Changed
- Template version: 1.70.16 → 1.70.17

### For existing projects
- Nothing to do: `update.sh` brings the version files only; `README.md` and `docs/` stay in the Forge repository.

## [1.70.16] - 2026-12-22

A duplication pass over `/frg:verify` after 1.70.13, with the logic gaps it found.

### Fixed
- **Unfinished tasks stop verify at the start.** The task check ran in Phase 6, after the whole verification, and only on APPROVED. It is now a Phase 1 guard; an issue added to a task file leaves the task Complete, so a re-run is not blocked.
- **An intent gap that needs new behaviour is REJECTED.** An included request surface that needs new behaviour or new ACs led to "a spec revision with `/frg:specify`", the path that ends in the breakdown's refusal of started tasks. It is now a REJECTED verdict (the rework is a new feature that takes the surface into its request), in the verdict rule, Phase 3.5, Phase 8 and `_intent-check.md`.
- **One acceptance-criteria table.** The checked table with its evidence was never saved; the report kept a second table with PASS/FAIL only. The report now holds the checked table (PARTIAL, MANUAL and SKIPPED included; a structural spec's command results), and the Result line counts manual and skipped rows.
- A stale change-spec sentence about steps that send a gap to `/frg:implement`, `/frg:plan` or `/frg:breakdown` (none since 1.70.13) removed.

### Changed
- Said once: the Source Root note (type check, lint and build), when Phase 9 runs, the NEEDS WORK causes (3.4), the changed-file scope of the checks.
- Docs: `docs/feature-flow-build-to-finish.md` (the task stop, the REJECTED row, autonomous bug filing).
- `verify.md`: 19,257 → 18,996 bytes.
- Template version: 1.70.15 → 1.70.16

### For existing projects
- `update.sh` replaces `frg/verify.md` and `_intent-check.md`; an edited copy is backed up. No setting changes.
- Not measured: checked by reading and an independent review.

## [1.70.15] - 2026-12-22

The `/frg:finalize` review (a logic pass and a duplication pass). The documentation and the summary missed the fixes made after the tasks, the push check before the squash looked the wrong way, and `/frg:fix` had the same check.

### Fixed
- **The changed files come from git.** Finalize built the list for the tech-writer and the summary from the tasks' Completion Notes, which never list the `/frg:fix` runs after `/frg:review` and `/frg:verify`. It now takes them as `/frg:review` Phase 1 step 6 does (the diff against the merge base), after reading the default branch it needs.
- **The squash is skipped when any of its commits is on a remote.** `/frg:finalize` and `/frg:fix` listed the commits not yet on `origin/<branch>` and took "some listed" as "local only", so a branch pushed part-way was squashed and its pushed history rewritten. Both now compare `git rev-list --count <base>..HEAD` with and without `--not --remotes`, as the wrapper-mode squash already did: any remote, any branch, as last fetched.
- **The feature comes from the spec branch.** With no argument finalize took the most recently modified Complete spec. Now: the checked-out `spec/<directory>` branch's feature, otherwise the one Complete feature without a `summary.md`; with several or none it stops and asks for one.

### Changed
- Said once: the structural follow-ups (the summary's section; the final report points to it; Phase 1.6 keeps only the baseline catch-up), the wrapper-mode note (merged into "Source Repo"), the default branch (read once in Phase 1).
- Docs: `docs/feature-flow-build-to-finish.md` (the feature with no argument, the changed files, the push check, the structural hand-off).
- Template version: 1.70.14 → 1.70.15

### For existing projects
- `update.sh` replaces `frg/finalize.md` and `frg/fix.md`; an edited copy is backed up. No setting changes.
- Not measured: checked by reading and an independent review.

## [1.70.14] - 2026-12-21

A duplication pass over `/frg:review` after 1.70.12. No behaviour changes.

### Changed
- **Said once**: the rule that an agent prompt carries only facts (five copies, one per agent launch) now stands where the agents are launched together; the "Skipped" and "Covered by" notes are written by their phases and put first in their report section (the report template no longer repeats each note's text).
- **The test files are defined**: the test agent gets the test files among the changed files (before: "the feature's test files (if any were created or modified across tasks)", never defined how to find them). The performance agent's file list points to Phase 1 step 6 like the others.
- `review.md`: 18,412 → 17,572 bytes.
- Template version: 1.70.13 → 1.70.14

### For existing projects
- `update.sh` replaces `frg/review.md`; an edited copy is backed up. No setting changes.

## [1.70.13] - 2026-12-20

The `/frg:verify` review: the command took the wrong feature with no argument, never said when a verdict is APPROVED, sent failed criteria to a command that skips finished tasks, and its REJECTED advice led into a breakdown that refuses started tasks.

### Fixed
- **The feature comes from the spec branch.** With no argument the command took the most recently modified spec. Now: the directory of the checked-out `spec/<directory>` branch; otherwise the one built feature (every task Complete, or a change spec `/frg:fix` has built) whose spec is not Complete; with several or none it stops and asks for one.
- **The verdict rule is written down.** APPROVED: every criterion passes (MANUAL and SKIPPED rows listed for the user), no Critical issue, the type check, lint and build pass, no included intent surface open. NEEDS WORK: a Critical issue, a failed or partial criterion, or a failed check. REJECTED: the spec itself is wrong. Before, the report had the three words and no rule; the spec was marked Complete on passing criteria even with a Critical review finding open.
- **Warnings do not block.** An APPROVED verdict keeps its Warnings as open items: the summary names them, `/frg:finalize` lists them, and in autonomous mode they go to the run report's `## For the register` (the conductor's open items) instead of becoming bugs. Before, a Warning either went nowhere (APPROVED skipped the issue phase) or was filed and fixed like a Critical in autonomous mode.
- **A failed criterion goes to `/frg:fix`.** It is a Critical issue filed as a bug, as is a failed type check, lint or build. Before, the command suggested re-running the task with `/frg:implement`, which skips Complete tasks; with seven or more issues it now suggests checking the spec and the plan instead.
- **REJECTED starts the rework as a new feature.** The advice to revise the spec and run `/frg:plan` and `/frg:breakdown` again led into the breakdown's refusal of started tasks (1.70.8). The feature stays as built; the rework is a new `/frg:specify` that names it and its verification report. Autonomous mode: STOP 6, the conductor parks the spec.
- The changed files are defined once (`/frg:review` Phase 1 step 6) and used by the verifier and the automated checks (before: "changed files across all tasks", never defined); the rule that unfiled issues go to the task files is said once.

### Changed
- Docs: `docs/feature-flow-build-to-finish.md` (the feature with no argument, the verdict table, the advice for many issues), `docs/autonomous-mode.md` (bug filing, STOP 6).
- Template version: 1.70.12 → 1.70.13

### For existing projects
- `update.sh` replaces `frg/verify.md`, `frg/finalize.md` and `_autonomous-mode.md`; an edited copy is backed up. No setting changes.
- Not measured: the branch rule is the one measured in 1.70.7 and 1.70.8; the rest was checked by reading and an independent review. The maintainer chose that Warnings do not block and that REJECTED starts a new feature.

## [1.70.12] - 2026-12-20

The `/frg:review` review, the next of the daily-pipeline commands: the command could take another feature, used the diff base before it was set, and left two kinds of findings without an owner.

### Fixed
- **The feature comes from the spec branch.** With no argument the command took the most recently modified spec. Now: the directory of the checked-out `spec/<directory>` branch; otherwise the one feature whose tasks are all Complete (a change spec once `/frg:fix` has built it) and that has no `review.md`; with several or none it stops and asks for one. The same rule as `/frg:implement` (1.70.7) and `/frg:breakdown` (1.70.8).
- **The diff base is set before it is used.** Phase 1 listed the changed files with `<base>` "as in Phase 4.5", which came later. The base (merge base with the integration ref) is now set in Phase 1 step 6, and the later phases, `/frg:verify` and `/frg:finalize` point there.
- **A High security finding is fixed before `/frg:verify`.** `/frg:verify` counts a security finding of severity Critical or High as Critical, but the review listed only Criticals (and false comment sentences) for fixing, so a High finding failed verify and came back as a bug, one round later. The review now lists it with the Criticals; the conductor runs a fix for it.
- **An undecided hub edit has an owner.** The structural check rates it a Warning; it now says that `/frg:verify` checks it again (it is not a review blocker).

### Changed
- Docs: `docs/feature-flow-build-to-finish.md` (the feature with no argument, what is fixed before verify, hub edits).
- Template version: 1.70.11 → 1.70.12

### For existing projects
- `update.sh` replaces `frg/review.md`, `frg/verify.md`, `frg/finalize.md` and `frg/conduct.md`; an edited copy is backed up. No setting changes.
- Not measured: the branch rule is the one measured in 1.70.7 and 1.70.8 (the checked-out branch's feature taken in 2 of 2 runs, before 0 of 2 and 1 of 2); the other fixes were checked by reading.
- Not changed: `/frg:verify` and `/frg:finalize` still take the most recently modified spec with no argument; their reviews come next.

## [1.70.11] - 2026-12-20

A follow-up to 1.70.10: the conductor resumed a breakdown that had stopped on its plan by running the breakdown again, which stopped again.

### Fixed
- **A breakdown stopped on its plan resumes at the plan.** `/frg:conduct` parks a spec whose breakdown returned STOP 6 for a plan gap, a spec changed after its plan or a plan with no Build Order at the phase `plan re-run`, with the stop reasons; its resume launches a fresh `/frg:plan` runner given them, and the new plan comes back to the user for approval. Before, the resume asked an open question there was none of, or relaunched the breakdown. A breakdown-gate Critical still open parks the spec as before.
- **`/frg:plan` over an existing plan** writes it again whole, as Draft, through the plan-gate and approval, and settles each point the breakdown's stop named; the old approval and gate report do not carry over. Before, nothing said what a re-run did with the approved plan.

### Changed
- `conduct.md` stays under its size ceiling: restated phrases are gone (a "local ignore" note, the reason behind running the conductor on Sonnet, an example list after the **Current** line template); in wrapper mode the conductor names the spec branch instead of a command for it.
- Docs: `docs/autonomous-mode.md` (STOP Conditions: where a breakdown stopped on its plan resumes).
- Template version: 1.70.10 → 1.70.11

### For existing projects
- `update.sh` replaces `frg/conduct.md` and `frg/plan.md`; an edited copy is backed up. No setting changes.
- Not measured: a one-line conductor rule, checked by reading.

## [1.70.10] - 2026-12-20

The breakdown only divides the plan. After 1.70.9 the plan writes the order of the work, but `/frg:breakdown` still searched the codebase, edited the approved plan to fix what it found, and merged steps; the plan's gaps were patched quietly instead of going back to the plan.

### Changed
- **One step, one task.** Each step of the plan's Build Order becomes a task in step order; a step too large for one task or needing two agents splits along its files into tasks that depend on each other in order; two steps never share a task. Bundling of mechanical tasks is gone.
- **No search, no plan edits.** The breakdown reads the plan's files (and the spec's Affected Areas) to find the change points and the scope, no longer the importers and the cascade. It does not edit `plan.md` or its documents and adds no file, export, seam, registry row or decision the plan does not have.
- **A plan gap stops the run.** What a task cannot be written without (a file the work must change that no step lists, an export no step produces and neither the Reuse Map nor the read files have, a criterion no step serves, a directory, config or package the plan does not name, a breakdown-gate Critical that needs a plan change) is collected before any task file is written, then the run stops: "The plan misses: … Run `/frg:plan` again." Autonomous mode: STOP 6. Excepted: the tests of a step's code, the registry rows the plan wrote, and a boundary test's dev dependency (manifest and lockfile).
- **A plan without a Build Order stops** (Prerequisites item 4): a plan approved before 1.70.9 has to be planned again. The layer-order fallback is gone.
- Context docs and the examples of a mechanical task come from what the plan, the spec, the constitution or `CLAUDE.md` name, or a listing of `docs/`; the end-to-end task is the plan's end-to-end step; an Expects with no source gets a dependency only on an earlier step's task; a Produces the step lists is never dropped.
- `/frg:plan`: an AC with no clear implementation path is asked as an Open Decision instead of being left "for the breakdown".
- `storage-rules.md`: the task index has no "Files Outside the Plan" section.
- Docs: `docs/feature-flow-spec-to-tasks.md` (the breakdown section), `docs/autonomous-mode.md` (STOP 6).
- Template version: 1.70.9 → 1.70.10

### For existing projects
- `update.sh` replaces `frg/breakdown.md`, `frg/plan.md`, `_autonomous-mode.md` and `storage-rules.md`; an edited copy is backed up. No setting changes.
- **An approved plan without a Build Order** (planned before 1.70.9) whose breakdown is not written yet now stops the breakdown: run `/frg:plan` on it again (a new plan-gate and approval). A conductor run parks the spec (STOP 6); its resume relaunches the breakdown, so re-plan by hand first. This replaces the 1.70.9 note that such plans keep the layer order.
- `.claude/checklists/breakdown-gate.md` is project-owned and is not replaced: BG-03 (the order follows the Build Order), BG-07 (nothing outside the plan, with the three exceptions) and BG-10 (its step's Produces; test helpers excepted) reach new installs; copy them by hand.
- **Measured** (`/frg:breakdown` on three approved plans of the large feature from the 1.70.9 runs, against their 1.70.9 breakdowns; about $17 in all):
  - The breakdown edited the approved plan in 0 of 3 runs (before, 2 of 3).
  - Two runs stopped on a plan gap, both real when checked against the plan's contracts: a step needing a type that a later, independent step creates; a link column that no step writes on save. The 1.70.9 breakdown had patched the second by adding a row to the approved plan.
  - The third wrote 15 tasks, every one inside one step, in step order, every criterion covered, no forward dependencies, no Critical gate finding. Its cost was 1.15x the earlier mean for this feature (one run; within the 1.70.8 range for it).
  - Search commands in the breakdown: 32 → 21.

## [1.70.9] - 2026-12-20

The plan orders the work; the breakdown divides it. Until now `/frg:breakdown` decided the order of the work from the project's layers and found missing pieces itself, editing the approved plan to add them. The plan already knows what each change produces and needs, so it now writes the order.

### Added
- **The plan writes a Build Order** (`/frg:plan` Phase 1.6, a `## Build Order` table in `plan.md`): numbered steps, each one logical change in 1–3 files, with its files, what it produces (every new exported name: function, type, table, file), what it serves (criteria, decisions, a seam, a theme) and the earlier steps it follows. Every File Impact row lies in a step; tests go with their code; a feature with UI gets an end-to-end step unless the project has no runner; a seam from "Copies and Hubs" comes before the step that would add the copy; a structural spec follows its Migration order. Documentation Impact is not a step. A type that only types a planned row's parameter or result is named in its step's Produces instead of a Reuse Map row.
- The plan's cross-check (Phase 2.5) adds: every File Impact row is in a step, every criterion is served by a step, a step follows only earlier steps. The plan-gate adds PG-A16 for the same.

### Changed
- **The breakdown follows the Build Order**: each step becomes a task in its order, Depends on names the tasks of the steps the step follows, bundling never merges two steps, and a step too large for one task or needing two agents splits along its files. A plan without a Build Order (written before 1.70.9) keeps the old ordering by layers. A new export that neither the Reuse Map nor a step's Produces lists is still a gap (BG-10).
- The `plan.md` template moved from `/frg:plan` to `.claude/commands/_plan-templates.md` → "plan.md", next to the templates of the supporting documents; Phase 2 reads it.
- `_approval.md`: the plan's reader's version includes the order of the work.
- Docs: `docs/feature-flow-spec-to-tasks.md` (the Build Order, the breakdown's order, the cross-check, the plan-gate).
- Template version: 1.70.8 → 1.70.9

### For existing projects
- `update.sh` replaces `frg/plan.md`, `frg/breakdown.md`, `_plan-templates.md` and `_approval.md`; an edited copy is backed up. No setting changes.
- `.claude/checklists/plan-gate.md` and `breakdown-gate.md` are project-owned and are not replaced: PG-A16 (the Build Order covers File Impact and the criteria, steps follow only earlier steps), BG-03 (the order follows the plan's Build Order, else the project's layers) and BG-10 (a step's Produces counts as listed) reach new installs; copy them by hand, or an old BG-03 may ask the breakdown to reorder a Build Order that departs from layer order.
- Plans approved before 1.70.9 have no Build Order; their breakdown orders by layers as before.
- **Measured** (`/frg:plan` then `/frg:breakdown` on the same approved specs: a small feature 3 times and a large one 3 times per side; about $90 in all):
  - Every plan wrote a Build Order with every changed File Impact file in a step (6 of 6; before, none).
  - The breakdown edited the approved plan in fewer places: 24 → 10 changed lines over 6 runs (the small feature: 3 → 0). Gate findings 36 → 28; "an export the plan does not list" 1 → 0.
  - Tasks followed the step order in 5 of 6 runs. Where a task left its step, the breakdown had added something the plan did not have: a seam for a copy it found, registry rows the plan left to `/frg:finalize`, or two steps' files in one task. That is the breakdown still deciding; the next release takes it up.
  - Held: every criterion in a task, no forward dependencies, the same number of tasks. Cost of plan and breakdown together 0.97x (small) and 0.91x (large).

## [1.70.8] - 2026-12-20

The `/frg:breakdown` follow-up: a duplication and logic audit of the command after 1.70.6. The approval of a breakdown was recorded nowhere, the command could take the wrong feature, and several Phase 3 rules used a value before it was set or asked for something the task format could not hold.

### Fixed
- **The approval is recorded and checked.** `tasks/README.md` now has `**Status**: Draft`; approving sets `Approved` with an approval line, rejecting sets `Rejected` (task files stay `Pending`). Before, nothing recorded it, and the autonomous self-approval rule ("set the artifact's Status: Approved") had no field to set: a literal runner could write it into the task files. `/frg:implement` checks the index once the queue names its feature: a Draft breakdown is shown with its gate result and the user is asked to approve it (the approval is committed); a Rejected one is refused; a missing index is an unfinished breakdown; an autonomous run stops (STOP 6). A breakdown from before 1.70.8 (no Status line) counts as approved.
- **The feature comes from the spec branch.** With no argument the command took the most recently modified feature directory. Now: the checked-out `spec/<directory>`, otherwise the one feature with an approved plan and no tasks; with several it stops and asks for one.
- **A spec changed after its plan stops the breakdown.** The command compares `spec_lint.py hash` with the plan's `**Spec hash**:` line and sends a changed spec back to `/frg:plan`.
- **A breakdown run again over existing tasks.** Started tasks stop it (STOP 6 in autonomous mode); with every task pending it asks whether to keep the breakdown or write a new one, which first deletes the old task files, index and gate report.
- **Task risk is rated before it is used.** The order, the review checkpoints and the waves used the risk rating, which only the index's Risk Assessment set, later.
- **A task with no criterion names the plan item it serves.** "Every task maps to at least one AC" could not hold for a seam, a theme fix or a machine check; `**Spec criteria**: none (<plan item>)` is now the form, and the implementer prompt gets that plan item.
- **The contract check fixes gaps**: an Expects with no source gets its task or dependency, a criterion with no task gets a task; an unconsumed Produces is dropped or listed.
- **Phase 2 is one per-file list** (a file that exists, a file to be created) instead of an "existing codebase" and a "greenfield" branch.
- **Every task names an agent that exists.** Mechanical tasks were assigned from a table that names agents a project may lack; the missing-agent rule of `_agent-assignment.md` now applies to every task, and a chain that ends at `general-purpose` stops the breakdown (`/frg:implement` refuses an agent without a file). A task that needs two agents is two tasks.
- **A checkpoint changed at approval** changes the task header, the index table and the wave split. Tasks in one wave do not edit the same file unless one depends on the other.
- **Bundled tasks are renumbered** so that ranges in `/frg:implement` find every number. The unread `**Blocks**` field is gone from the task format.
- `_agent-assignment.md`: the performance and security rows apply to a change primarily about performance or security (also for `/frg:fix`); other changes go by their layer.
- STOP 6 also covers a blocker only the spec has and the runner cannot clear (a contract violation, a spec changed after its plan, started tasks, a breakdown not approved).

### Changed
- The task index template moved to `.claude/storage-rules.md` → "Task Index Format", next to the task file format (`breakdown.md` was near its size budget).
- Duplicated rules said once: the empty-argument rule, the batch gate, the checkpoint default, the files-outside-the-plan exclusions, Phase 4's directory and format lines; the prerequisites read as one condition per line with its message.
- Docs: `docs/feature-flow-spec-to-tasks.md` (feature from the branch, the spec-hash and started-task stops, risk, criteria, agents, approval), `docs/feature-flow-build-to-finish.md` (the approval check), `docs/autonomous-mode.md` (STOP 6, where the self-approval goes).
- Template version: 1.70.7 → 1.70.8

### For existing projects
- `update.sh` replaces `frg/breakdown.md`, `frg/implement.md`, `frg/review.md`, `_autonomous-mode.md`, `_agent-assignment.md`, `_plan-checks.md` and `storage-rules.md`; an edited copy is backed up. No setting changes.
- `.claude/checklists/breakdown-gate.md` is project-owned and is not replaced: BG-02 (every criterion with behaviour has a test titled with its id, in the task that changes its code), BG-04 (same file in a wave only when one task depends on the other) and BG-06 (the agent has a file; tests in the task that changes the code) reach new installs; copy them by hand to align an existing project.
- Existing breakdowns keep working: no Status line counts as approved, and a `**Blocks**` line is ignored.
- **Measured** (`/frg:breakdown` on the same frozen spec and plan: a small feature 4 times and a large one 4 times, plus two features with no argument, a spec changed after its plan, and a breakdown run again with a task done, twice each; about $117 in all):
  - No argument, two features ready: 1 of 2 → 2 of 2 took the checked-out branch's feature.
  - The approval: recorded in 8 of 8 runs on both sides, before by improvisation (the index template had no Status field), now by the rule. A changed spec and started tasks stopped the run in 2 of 2 on both sides; both are now rules, not the model's judgement.
  - Held: every plan criterion in a task (14 of 14, 12 of 12), no forward dependencies, no wave over 4 tasks. Cost 1.06x (small) and 1.03x (large); gate Critical + Warning findings 19 → 15 and 24 → 25.
  - More tasks: 8 → 9 and about 13 → 16. Seams, shared code and docs are now their own tasks marked `none (<plan item>)` (3 and 8–9 per run) instead of carrying criteria they do not meet.
  - Not fixed: on the large feature the gate found "a task creates an export the plan does not list" (Critical) in 4 of 4 runs (before, 1 of 3); the breakdown fixed each by adding rows to the approved plan. That is the breakdown searching and editing the plan; the next release takes it up.
  - Dropped after measuring: giving the author the gate's own checks (the reuse-wording lint, the existing-types and copy rules) raised the gate findings on those rules (6 → 14), the plan edits and the large feature's cost (1.21x).

## [1.70.7] - 2026-12-20

The `/frg:implement` review, the fifth of the daily-pipeline commands: the command could take another feature's tasks, a one-task wave skipped the full test suite, and the agents did not get the decisions a task cites.

### Fixed
- **The feature comes from the spec branch.** With no feature in the argument (`W2`, `all`, a number, empty), the command took the lowest-numbered directory with pending tasks and never looked at the checked-out `spec/<directory>` branch; a directory named by a key has no number to order by, and `/frg:conduct` runs `frg:implement W<n>` with no feature. Now: a conductor runner uses its `Feature:`; otherwise the directory of the checked-out `spec/` branch (no tasks yet: stop, run `/frg:breakdown`); otherwise the one feature with pending tasks; with several, the command stops and lists them. Reruns and the rollback retry name the feature.
- **Every queue but a single task is a batch.** The batch gate (full build + full test suite) ran only for a queue of more than one task, so a wave of one task (common: waves end at large or high-risk tasks) got only its own tests. Now a wave, a range, a list or `all` is a batch even with one task left. A resume after a context pause or a review-checkpoint pause uses the run's own argument (the same wave, range or `all`; a list's remaining tasks); a pause at a review checkpoint runs the gate first; after a crash recovery the queue is rebuilt once from the arguments.
- **The implementer and the reviewer get the decisions.** The task cites decisions by id (`DEC-N`), but the implementer prompt held no decision text and the reviewer got only the task description and change details, while its checklist compares the code with the chosen option and the rejected ones. The implementer prompt now has a `## Decisions` section (each cited decision verbatim with its source: the spec's item, or the plan's row with its chosen approach, why and rejected alternatives); the reviewer gets the task file's path, its criteria and the same decisions.
- **The task review no longer checks what is written after it.** The per-task review runs before the task's Status, Done When ticks, Completion Notes and final commit are written; its instruction now says so (the reviewers flagged them as pending or unchecked).
- **One queue check, before the first task.** Dependencies, task existence, "already Complete" and the assigned agent were checked in up to five places, and the prerequisites ("dependencies must be Complete") contradicted a range whose earlier task produces a later one's dependency. They are now checked once, before the first task: a task already Complete is skipped (a single task named that way stops), a task blocked by one outside the queue stops the run before it starts, and a task whose agent has no file in `.claude/agents/` stops with how to fix it.
- **No stop without an action.** A contract violation and a missing agent stop with an autonomous line; a contract violation parks only its spec in a conductor run (STOP 6) and runs the batch gate over the tasks already done.
- **The wave's batch gate runs before the next task's review checkpoint.** "Continue" at a checkpoint skipped the gate of the wave that had just ended; a gate that would cover no task is skipped.
- **A review checkpoint on the first task of a run is shown.** The breakdown starts a new wave at a task with a review checkpoint, but only the step between two tasks of a run checked it, so `/frg:implement W<n>` never stopped there. A wave, range or list now shows the checkpoint of its first task (once a task it depends on is Complete); autonomous runs continue, as before.
- **The "Do NOT change files not listed" line agrees with rule 1** in the implementer prompts of `/frg:implement` and `/frg:fix`: the extraction of a shared definition rule 1 allows is not a breach.

### Changed
- Docs: `docs/autonomous-mode.md` (checkpoints), `docs/feature-flow-build-to-finish.md` (active feature, batches and resumes, the queue check, checkpoints, what the implementer and reviewer receive, rollback retry), `docs/feature-flow-spec-to-tasks.md` and `docs/agents.md` (what the implementer receives).
- Template version: 1.70.6 → 1.70.7

### For existing projects
- `update.sh` replaces `frg/implement.md`, `frg/fix.md`, `_implement-pipeline.md`, `_multi-task-continuation.md`, `_recovery.md`, `_writing.md` and `_autonomous-mode.md`; an edited copy is backed up. No setting changes. A run on a branch that is not the feature's `spec/` branch, with more than one feature holding pending tasks, now stops and asks for the feature. A range or wave whose task depends on an unfinished task outside it now stops before any task runs (before, it ran the tasks ahead of the blocked one).
- **Measured** (`/frg:implement`, a 4-task wave 3 times on a small test project, and a one-task wave twice on a project with a second feature pending, same frozen spec, plan and tasks; about $35):
  - Second feature pending, on the first feature's spec branch: 0 of 2 → 2 of 2 run the branch's feature (before, both took the other feature and stopped).
  - One-task wave: the full suite ran in 2 of 2 by the batch gate (before, once, by the model's own choice).
  - Decision text in the prompts: implementer 14 of 20 → 22 of 22 decision citations; reviewer 9 of 20 → 22 of 22.
  - Reviewer notes about the task's status or notes not yet written: 8 → 0.
  - Held: every task of the wave complete, tests and lint pass at the end. Cost: the 4-task wave 0.99x; the one-task run 1.13x (a run whose review raised one Warning paid an extra repair round).
  - The queue-check and stop cleanup came after these runs; one more run of the 4-task wave checked it: all 4 tasks complete, decision text 6 of 6 for both agents, no completion-evidence notes, the batch gate ran, tests and lint pass, cost $3.61. The first-task checkpoint came after that run and is not measured (the test wave's first task has none).

## [1.70.6] - 2026-12-20

The `/frg:breakdown` review, the fourth of the daily-pipeline commands: three places where the command pointed the wrong way or held rules that disagreed.

### Fixed
- **A change spec is refused.** A spec of type `change` has no plan and no breakdown. `/frg:breakdown` stops and names `/frg:fix`; before, it asked for a plan first, and `/frg:plan` refuses a change spec, so the user was sent in a circle.
- **Files come from the plan.** Phase 2 reads every file of the approved plan's File Impact (and any spec file the plan leaves out), not the spec's Affected Areas: the plan's list is the later and wider one (files found while planning, audit theme fixes, seam moves). The task index's "Additions to Spec" is now "Files Outside the Plan": files the tasks change that File Impact does not list, each with why; a task's own tests, the end-to-end test files and the registry row do not count.
- **One task order.** Three orders disagreed ("riskiest first" and "data before domain" against dependency order, plus a separate list for new projects). Now: a task comes after every task that produces what it uses (a type, a function, a file, a schema, an installed package); where that leaves a choice, infrastructure, then types and schema, then logic and data access, then UI, then wiring, then end-to-end tests, the higher-risk task first within a step. A structural spec keeps the plan's Migration order. The layer order is the one the breakdown-gate already checks.

### Changed
- Docs: `docs/feature-flow-spec-to-tasks.md` (what `/frg:breakdown` reads, refuses and how it orders tasks).
- Template version: 1.70.5 → 1.70.6

### For existing projects
- `update.sh` replaces `frg/breakdown.md`; an edited copy is backed up. No setting changes. A task index written before keeps its "Additions to Spec" heading; nothing reads it.
- **Measured** (`/frg:breakdown`, 4 runs on each of two test projects with the same approved spec and plan, plus 2 runs on a change spec; about $74 including the two frozen plans):
  - Change spec: 0 of 2 → 2 of 2 stop and name only `/frg:fix` (before, one recommended `/frg:plan`, the other offered it).
  - Order findings of the independent reviewer (tests run before the task that installs packages, a module loaded before the test that needs it absent): 6 → 0.
  - Held: every plan file in a task or noted, every criterion in a task, no task depending on a later one, waves of at most 4, no open critical at approval, task boundaries as stable as before. Cost: small project 1.19x, large 0.94x.
  - Not changed, measured for later: which agent gets a domain-plus-service file (stable on the small project, one run of four differed on the large one); how many lines of the approved plan a run adds (0–21 before, 0–8 after).

## [1.70.5] - 2026-12-19

A follow-up to the `/frg:specify` review, from a hand read of the 197 questions it asked in the 1.70.2 measurement: three places where two rules said opposite things, so runs asked a question in one run and picked the answer themselves in another.

### Fixed
- **A bound from a word with no number.** "One number, not a range" picks a value inside a number, range or count word the request or an answer states ("within a day", "a few tries"). A word that names no quantity ("later", "soon") states none: the value is asked. What a bound counts from (the order, the first attempt) is asked whenever no source names it, never picked. Before, runs picked "within 1 minute" or "within 15 minutes" from "later", and the start of a 24-hour limit, with different outcomes.
- **What a new message names.** An existing convention settles the wording pattern of a new message and where it appears, not what a message for a new case names (which item, which amount). That is asked, unless an existing message for the same case names it; a request saying messages work as elsewhere settles their form only. Before, half the runs settled a generic "could not post" and half asked and named the product.
- **Format and unit.** A choice of format or unit with two valid outcomes (plain text or HTML, a currency) is asked unless an existing output fixes it; the exact wording and the order and labels of fields are drafted. Before, plain text or HTML was asked in some runs and drafted in others.
- **Additions the request does not ask for.** Category 1 now says an addition the request's words neither name nor need (a new field in an existing response, a list or screen, a status shown to the user, a new restriction) is not asked; a bound or a failing case is not an addition, and an addition the request needs is still scanned. This restates the existing "Stop by coverage" rule; it had no measured effect (below).

### Changed
- Docs: `docs/feature-flow-spec-to-tasks.md` (what `/frg:specify` asks and picks).
- Template version: 1.70.4 → 1.70.5

### For existing projects
- `update.sh` replaces `_specify-checks.md`; an edited copy is backed up. No setting changes.
- **Measured** (`/frg:specify`, 4 runs on each of two test projects, same requests and answers as 1.70.2; about $28 including the dropped rule below):
  - A limit picked from "later", or the start of a limit picked: 3 of 8 → 0 of 8 (asked instead). What a refusal message names, asked: 2/4 → 4/4. Plain text or HTML, asked: 2/4 → 4/4.
  - Not better: questions about additions the request does not ask for stayed at 3 of 8 (a status field once, a shipment list twice, argued as needed for bulk delete).
  - Held: the genuine questions are asked in every run, every spec approved, the branch named after the directory, the large request split with the base part recommended, cost about the same.
  - **Tried and dropped:** a rule for choosing the recommended option when no source favours one (the option that loses nothing, then the one that adds least). It did not make the recommendations agree between runs, and it pushed two of four runs to recommend never giving up on a failing email and three to refuse start-up without mail settings. It is not in this release.

## [1.70.4] - 2026-12-19

A follow-up to the `/frg:plan` review, from a hand read of the 78 questions it asked in the 1.70.3 measurement: two rules that said opposite things, and the way answers were written to `history.md`.

### Fixed
- **Retries: what is asked and what the plan picks.** "Open Decisions" asked "how a failed attempt is retried", while the next paragraph said an interval is a value the plan picks; the pause between retries was asked as a choice in 3 of 8 runs and stated for confirmation in 4. Now the question is whether a failed attempt is retried and how it is given up (after a count, a deadline, or never); the pause and the count or deadline are values the plan picks, within the outside service's stated limits (a rate limit, a charge per call), which its reason names.
- **The text of a new error or notice** follows the existing messages and is not asked; with none to follow, the plan words it and the reader's version shows it (it was asked in 4 of 8 runs).
- **The test seam** is settled by a `constitution.md` rule on test doubles, even one that does not name this dependency, or by an existing test that replaces another outside service, the clock or the same store with one outcome.
- **`history.md` entries are written with the Edit or Write tool**, never a shell command (`cat >>`, a heredoc, a script). A shell append was refused by the permission check in 6 of 16 runs; in a live session it asks for permission, and under the conductor it is denied. Stated in `_approval.md` (where the gate answers are recorded) and `_intent-check.md`.

### Changed
- Docs: `docs/feature-flow-spec-to-tasks.md` (what `/frg:plan` does not ask).
- Template version: 1.70.3 → 1.70.4

### For existing projects
- `update.sh` replaces `_plan-checks.md`, `_approval.md` and `_intent-check.md`; an edited copy is backed up. No setting changes.
- **Measured** (`/frg:plan`, 4 runs on each of two test projects from the same approved specs as 1.70.3, same answers; about $20):
  - The pause between retries asked as a choice: 2/4 → 0/4 (it is stated for confirmation instead). A new message's wording asked: 2/4 → 0/4. Shell appends to `history.md` refused: 5/8 → 0/8.
  - The test seam is still asked in 2/4 runs, correctly: that project's constitution only prefers small functions and has no rule on test doubles, and no existing test replaces an outside service.
  - Held: the real choices (the mail library, the locks, where waiting emails live, when they are sent) still reach the user; keeping copies of code is still the user's decision; plans approved in the current format; no unsearched Reuse Map row, no missing path. Cost about the same.

## [1.70.3] - 2026-12-19

The third release of the one-command-at-a-time review: `/frg:plan`. It refuses a change spec, its Phase 1 steps run in the order they depend on each other, `research.md` recommends but no longer decides, and the command is back under the 20,000-byte budget. Measured before and after on two test projects.

### Changed
- **A change spec is refused.** A spec with `**Type**: change` has no plan; `/frg:plan` stops and points to `/frg:fix specs/<directory>`. Before, it wrote a plan for it.
- **`research.md` recommends, it does not decide.** Its comparison marks one option (Recommended) with its reason; the "Verdict: Chosen / Rejected" column and the "**Decision**" line are gone. A choice between valid options is settled in Open Decisions: by a source that names the case, or by your answer. The old template said the opposite of `_plan-checks.md` → "Open Decisions". When your answer picks an option `research.md` did not recommend, the decision row names the option it overrides.
- **Phase 1 in order.**
  - The one rule of the old 1.3 (use actual paths and existing patterns, no new pattern where one works) opens the phase.
  - The Reuse Map is 1.3. The structural spec's "Migration" is its step 6: before, it came first and pointed forward to the map it depends on.
  - Open Themes is 1.4, Open Decisions 1.5. `_plan-checks.md` names the new numbers.
  - `data-model.md` and `contracts.md` are drafts until the Open Decisions answers.
  - Each step names the settings it reads from `.claude/quality-profile.json`; the sentence that introduced them is no longer repeated four times.
- **Phase 0 Step 1** reads the files the spec and a fresh research report name, and looks at how a similar feature already does what the spec asks (an existing pattern settles a choice without asking). The reuse search itself is 1.3, no longer half-repeated here.
- **Plan template.** "Documentation Impact" is its own section (it was nested under Open Themes Touched); a slot shows where a structural spec's "Migration" goes.
- **Smaller text.** The templates of `research.md`, `data-model.md` and `contracts.md` moved to the new part `_plan-templates.md`, read when that document is written; the plan's own template stays in the command. The workflow chain that repeated `/frg:research` is one sentence. `plan.md` 21,466 → 19,988 bytes, so the installer test no longer keeps a size ceiling for it.
- Docs: `docs/feature-flow-spec-to-tasks.md`, `DEVELOPMENT-STATUS.md`.
- Template version: 1.70.2 → 1.70.3

### For existing projects
- `update.sh` replaces `/frg:plan` and `_plan-checks.md` and adds `_plan-templates.md`; an edited copy is backed up. No setting changes.
- Behaviour changes to expect: `/frg:plan` on a change spec stops; `research.md` reads "Recommended" where it read "Decision"; the step numbers 1.3–1.7 you may know are now 1.3–1.5.
- **Measured** (`/frg:plan` on two test projects from the same approved specs, 4 runs each on 1.70.2 and on this release, same answers, gates off; about $41 in all):
  - `research.md` with a comparison of options: 1.70.2 decided in it 3 of 3 times ("Chosen" and "Decision"); now 0 of 4, each marking one option recommended. The recommended choices were then asked as questions or settled by a source.
  - "Documentation Impact" as its own section: 0/8 → 8/8.
  - Held in every run: plan approved in the current format, every Reuse Map row with its search (one row without, as before), Copies and Hubs, Open Themes and Runtime present, no cited path that does not exist, every acceptance criterion of the small spec in the plan.
  - Cost per run up about 15% (email $1.76–2.22, was $1.62–1.93; shipments $2.53–3.61, was $2.40–2.97).
  - Mixed: on the small spec the number of decisions, risks and files varies less between runs than before; on the large one decisions and questions vary more (questions 4–8, was 4–5).

## [1.70.2] - 2026-12-19

The second release of the one-command-at-a-time review: `/frg:specify`. Its branch always carries the directory's name, the audit gate runs on every first run, the spec type is set before the questions, and its size check now follows the same split rule as `/frg:research`. Measured before and after on two test projects.

### Changed
- **One split rule for both commands.** The rule `/frg:research` got in 1.70.1 now lives in `storage-rules.md` → "Feature Size": what a part is (something a user can use and see work on its own; a failure case, a limit or a check joins the part it constrains), one option marked (Recommended) with its reason (the base part now, everything else as one second request), and the autonomous summary keeping the mark. `/frg:research` takes its parts from the request; `/frg:specify` from the spec's behaviour groups. A split keeps one part and returns the other requests (the wording no longer says "the first part").
- **`/frg:specify` branch handling.**
  - On a branch that is neither the default nor `spec/*`, the options are: switch to the default branch (Recommended), branch off the current branch, or stay without a spec branch. Either branch is created once the directory is named, so it always carries the directory's name (before, these two options created an unnamed branch at once).
  - A run from a feature directory or on `spec/*` no longer jumps over the audit gate. A revision (the directory already has a `spec.md`) skips the gate and keeps its `Audit gate:` line.
  - The step that generated a separate "short description" for the branch is gone: the directory's name follows "Feature Directories".
- **The spec type is set before the questions** (Phase 1.6, after the small-change check), not in Phase 4: the audit gate and the change spec already needed it. When it is unsure you are asked, and the answer goes into `history.md` (source `/frg:specify Phase 1.6`); in a conductor run the new point `spec-type` picks structural only when the request names no behaviour change. An existing spec keeps its type. A structural spec whose written criteria change behaviour becomes a feature spec, or is split.
- **Research reports in `/frg:specify`.** A feature-directory argument counts as giving the report. When the run started from a description and the directory it reuses for the ticket holds a report it never read, it stops and asks you to run `/frg:specify specs/<directory>`, so the report is read from the start (a conductor run notes it and goes on). A stale report in a conductor run is noted for the approval summary and the spec is written from the request alone.
- **Smaller text.**
  - Phase 3 is one list: docs, code, dependencies and patterns, pitfalls from memory. The greenfield web search for framework practice is gone; that belongs to `/frg:plan`.
  - The spec template points to `_writing.md` → "Specs" instead of restating it (its Summary had drifted).
  - The structural spec's gate lenses are named once, in `_independent-gate.md`.
  - Phase 4 runs in the order it is done: directory and branch, an existing spec, the template, structural criteria, the size check. The Prior art placeholder and the HARD GATE change-request line no longer repeat Phase 1.5 and `_approval.md`.
- **Ticket keys.** A match of `ISSUE_KEY_PATTERN` that names a standard, an algorithm or an encoding (`SHA-256`, `UTF-8`, `ISO-8601`), or that the tracker does not know, is not a key. Such a match no longer makes a second ticket to ask about. This holds for `/frg:research`'s Depends-on keys too.
- `_autonomous-mode.md`: new point `spec-type`; `audit-gate` keeps only the audit; `branch` and `scope` name the new steps. `_intent-check.md` names the feature-directory report and the Phase 1.6 source.
- Docs: `docs/feature-flow-spec-to-tasks.md`, `docs/autonomous-mode.md`, `DEVELOPMENT-STATUS.md` (its specify line still named the old branch form).
- Template version: 1.70.1 → 1.70.2

### For existing projects
- `update.sh` replaces `/frg:specify`, `/frg:research`, `_autonomous-mode.md`, `_intent-check.md` and `storage-rules.md`; an edited copy is backed up. No setting changes.
- Behaviour changes to expect:
  - A too-large spec now comes with a recommended split (the base part now, the rest as one request). Before, there was no rule for it, and in the measurement the model recommended keeping the spec whole. "Keep it whole" is still a valid answer.
  - On another branch, `/frg:specify` recommends switching to the default branch.
- **Measured** (`/frg:specify` on two test projects, 4 runs each on 1.70.1 and on this release, same request and answers, spec-gate off; plus 4 `/frg:research` runs as a control; about $34 in all):
  - Large request (shipments, from a description, started on another branch): the size check recommended the base part (create, edit, save and post a shipment) with the rest as one second request in 4/4, and it was taken in 4/4. 1.70.1: "keep it whole" was recommended and taken in 3 of 3 runs that asked; the fourth counted no parts. `/frg:research` recommends the same base part for this request, so the two commands now agree.
  - Branch named after the directory 8/8 in both versions. The "switch to the default branch" recommendation now comes from the command; before, the model added it on its own in 3/4.
  - Small request (an order email, from a saved research report): no split, the report used, in 4/4, as before.
  - Held in every run: spec written in the current format and approved, the summary without labels or paths, no cited path that does not exist (missing ones are files to create). Cost per run: email $1.28–1.54 (was $1.25–1.40); shipments $2.00–2.23 (was $1.64–2.12), as it now writes a smaller spec plus the second request.
  - Not as good: on the shipments request, the number of questions and prior-art rows varies more between runs than before (questions 6–11). The specs now cover part 1, and each run cut it slightly differently, so the two sets are not fully comparable.
  - `/frg:research` control: recommended option 4/4, the base part with save and post 4/4, all 9 known pieces of existing code named; unchanged by the move.

## [1.70.1] - 2026-12-19

The first release of a one-command-at-a-time review of the commands every feature runs through: `/frg:research`. Its steps now run in an order that uses what earlier steps found, its report holds facts only, and a too-large request comes with one recommended split. Measured before and after on two test projects.

### Changed
- **`/frg:research` checks the ticket and existing specs before it reads the issue.**
  - Phase 1 now runs: your request, the feature's ticket, existing specs, the issue, then the issues it depends on (its own step).
  - A request with several ticket keys is asked about first, before any reading. In autonomous mode, `blocked (user gate ticket)` comes before the investigation, not after it, and saving does not ask again.
  - A folder of the same ticket that has no `spec.md` is no longer treated as an existing spec. Saving reuses it, as it already did. In autonomous mode, such a folder no longer blocks the runner with `existing spec`.
  - Several Jira sites and no `JIRA_SITE`: it asks which site, as `/frg:review-pr` does. In autonomous mode it proceeds without the issue (new point `jira-site`) and the report's Issue line says why.
- **The size check comes after the report, with one recommended split.**
  - The report is shown first, then the size check, then the save question. The lines the size check adds (`**This part**:`, `## Split`) are printed before you are asked to save, so what you see is what is saved.
  - The parts are the items your request lists, or its behaviours in the order written. A failure case, a limit or a check belongs to the part it constrains. A part is something a user can use and see work on its own, never one step of a flow.
  - One option is marked (Recommended), with its reason: this feature is the part that builds on no other part and that most other parts build on; everything else becomes one follow-up request, which gets its own size check when you research it. With fewer than two parts it recommends keeping the request whole.
- **The report holds facts only.**
  - The Complexity Assessment (Low/Med/High ratings and a "Risk" line) is gone. Nothing read it, and it was a judgement in a command that decides nothing.
  - The `**Topic**:` line is gone; it repeated the request.
  - The constitution check lists the rules that govern the code the request touches, instead of asking whether the architecture "supports" the feature. Alternatives found on the web are listed with facts, not pros and cons ("Libraries/Tools Found").
  - The search starts from 3–7 terms and adds one whenever it finds a concept they missed.
- `_autonomous-mode.md`: the `ticket`, `existing-spec` and `scope` points name the new research steps; new point `jira-site`. `storage-rules.md` "Feature Size": research checks after showing its report.
- Docs: `docs/feature-flow-spec-to-tasks.md`, `docs/autonomous-mode.md`, `DEVELOPMENT-STATUS.md` (its research line also gave the pre-1.39.0 report path).
- Template version: 1.70.0 → 1.70.1

### For existing projects
- `update.sh` replaces `/frg:research`, `_autonomous-mode.md` and `storage-rules.md`; an edited copy is backed up. No setting changes.
- Behaviour changes to expect:
  - A too-large request now comes with a recommended split, and "keep it whole" stays a valid answer. In a conductor run, `blocked (user gate scope)` shows the recommended option and its reason.
  - Research reports no longer have Complexity Assessment or Topic. Older reports keep them; nothing reads either.
  - `/frg:specify` still offers its own size check without a recommended option. It gets the same rule in its own review release.
- **Measured** (`/frg:research` on two test projects, 4 runs each on 1.70.0 and on this release, same request and answers; about $33 in all):
  - Large request (shipments): an option marked recommended in 4/4 runs (1.70.0: 0/4). "Take the recommended option" settled the size question in 4/4 (1.70.0: left open in 3/4, the first listed option taken in 1/4). The recommended first part is the shipment document a user can create and save in 4/4.
  - Small request (an order email): no split in 4/4, as before. A first version of the parts rule split it in 1 of 4 runs; the "constrains" rule fixed that.
  - Held in every run: all 9 known pieces of existing code named, no cited path that does not exist, no advice, the request kept word for word, the report committed alone. Cost per run unchanged ($0.70–1.49). Runs needed 2 sessions instead of up to 5.
- **Not changed yet:**
  - Shared parts for the lines several commands repeat (Source Root, search scopes, the repeated-blocks definition, reading a ticket by key). Each goes with the command that holds its largest copy.
  - A pattern match like `SHA-256` still counts as a ticket key, so it can trigger the several-keys question (`storage-rules.md` "The ticket", shared with `/frg:specify`).
  - A conductor runner stopped at `ticket`, `existing-spec` or `scope` cannot write its run report, because that report is the unsaved research report.

## [1.70.0] - 2026-12-19

Defect fixes found after 1.69.0: data a re-run could overwrite, findings that reached nobody, gates weaker than they read, gaps in wrapper mode and without a remote, and stale or duplicated text. No command was restructured.

### Changed
- **A re-run no longer overwrites a filled constitution or memory without asking.**
  - `/frg:setup-wizard` asks before overwriting `MEMORY.md` or a filled-in `constitution.md`, as it already did for `CLAUDE.md` and `settings.json`; a no keeps the file. Its summary says when a file was kept.
  - `/frg:constitute` asks at the start, before any interview or analysis, when `constitution.md` is already filled in; a no ends the run.
- **Review findings meant to be fixed before `/frg:verify` now get fixed in autonomous mode.**
  - A false sentence in a comment or a doc is listed with the Criticals, and the conductor runs one `/frg:fix` runner for each.
  - False sentences get that one round. Any false sentence a later review lists, new or not, goes to the open items and does not hold the feature; a runner that finds a sentence true changes nothing. Criticals keep their three rounds.
  - Hub edits the plan did not decide stay Warnings. They go to the follow-ups, and now also to a "Structural follow-ups" section of `summary.md`, the pull request's body.
  - In an interactive run, `/frg:review`'s summary says to fix those findings with `/frg:fix` before `/frg:verify`.
- **`/frg:fix` keeps copied logic only when you decided it.**
  - The diagnosis gets a **Copies** line: the other copies of the faulty logic and which of them the fix changes. Their files count as the fix's files.
  - The fix may change only the copies that line lists. Any other copy is extracted into one shared definition, or the fix stops and reports it.
  - The code review exempts a copy group only when a diagnosis, change spec or change Gate answer that you approved lists it. A self-confirmed diagnosis (autonomous mode) and the implementer's own report no longer exempt anything.
- **The task-review hook refuses a task's "complete" commit when no `.claude/wip.md` can be found.** It looks in the repository of the command's working directory, then in the project directory. The docs now also say that `FORGE_REVIEW_GUARD=0` turns it off only when set in Claude Code's environment, not as a prefix of the git command (unchanged behaviour).
- **Every review skip note now reaches the feature summary.** `/frg:review`'s three remaining free-text notes use the `_Skipped …_` / `_Covered by …_` form that `/frg:finalize` collects, and the report template has a place for them.
- **`/frg:review-pr` rates a constitution violation from any agent Critical**, as `/frg:review` does. Its performance agent now gets the scale questions.
- **Commands work in a repository with no remote.** Every merge base and staleness diff resolves its ref in one order: the binding's `integrationRef`, `origin/<default branch>`, then the local default branch. `/frg:specify` takes the default branch from the config and notes a failed fetch.
- **Wrapper mode:**
  - A new nested repository in the source tree is caught before `git add -A` stages it. Finding one is a failed isolation check, and the self-repair loop runs.
  - With `MERGE_MODE` `pr`, the conductor does not push or open a pull request. It gives you the source repository's branch and squash commit to push yourself.
  - `/frg:security` without arguments and `/frg:refresh-docs`' verify and commit steps use the source repository.
- **`/frg:fix` commits the bug file after the squash**, so the next runner starts on a clean tree. It no longer probes the browser for a `/frg:verify` it does not run, and it re-runs its scope check when the diagnosis's copies take it past 5 files.
- **The implementer, repair and test-assessment agents are told not to commit; the code reviewer is told to report only.**
- **`/frg:verify` no longer tracks one issue twice**: an issue filed as a bug is not also added to the task file. When no bug is filed, issues go to the task files as before.
- **`/frg:review` takes the changed files from git for every feature**, without Forge's own files (`specs/`, `bugs/`, `research/`, `audits/`, `decompositions/`, `.claude/`, `CLAUDE.md`, the constitution), instead of from the task notes. In wrapper mode the base is computed in the source repository. One source for every phase.
- Stale and duplicated text:
  - `/frg:audit` creates `audits/` and its `.gitignore` before it writes temp files, and its Summary has lines for the enforcement-map items.
  - `/frg:plan` defines its search scopes once.
  - `_approval.md` points to the one list of destructive behaviours, and still lists every deletion.
  - `/frg:onboard` no longer names a "two-pass" strategy that nothing defines.
  - `/frg:refresh-docs` loses a section that was never reached.
  - Bug numbering counts every worktree.
  - The architect reports as the task prompt asks when it implements a task.
  - The performance agent names INP instead of FID.
  - A `/frg:plan` gate answer in `history.md` is not read as a request-record item.
  - When `/frg:implement` pauses between tasks with its own compaction prompt, it no longer shows a second one.
- Size ceilings: `audit.md` 49,048, `setup-wizard.md` 40,605 and `conduct.md` 24,368 bytes (raised by the growth of this release); `plan.md` lowered to 21,466.
- Docs: `docs/setup-and-configuration.md`, `docs/machine-checks.md`, `docs/other-commands.md`, `docs/feature-flow-build-to-finish.md`, `docs/feature-flow-spec-to-tasks.md`, `docs/autonomous-mode.md`, `docs/agents.md`.
- Template version: 1.69.0 → 1.70.0

### Added
- **`tests/templates/test_base_ref_chain.py`**: the six commands that resolve the base ref use the same words, and none keeps the old form.
- **Task-review hook tests**: the refusal without `.claude/wip.md`, the lookup from the command's directory, the fallback to the project directory (also from outside a repository), and a project without the review script.

### For existing projects
- `update.sh` replaces the changed commands and the hook; an edited copy is backed up. No setting changes.
- The architect, code-reviewer and performance-analyst template changes reach installed agents through the usual three-way merge on update; your own edits to an agent are kept.
- Behaviour changes to expect:
  - More `/frg:fix` runs that stop on copied logic: without a copies decision you approved, the fix must extract one definition or stop.
  - A Claude commit named `Task N: … — complete` outside `/frg:implement` is refused.
  - Issues that `/frg:verify` files as bugs are no longer in the task files.
- No measured runs. Each change is a clause or a sentence, not a restructure. The checks were a dry run of every edit against the tree, two independent reviews of the plan, two rounds of review of the built change, and the new tests.
- **Not changed yet:**
  - A full design for pull requests in wrapper mode. This release only stops before the push.
  - The wizard still seeds `integrationRef` as `origin/<default branch>` in a repository with no remote. Set it to your local default branch, as the docs say.
  - The context guard inside a conductor runner needs a measurement first.
  - Which agents are sent fixes versus consulted, in `_agent-assignment.md`.
  - `/frg:finalize` still gives the tech-writer the changed files from the task notes.
  - A re-run of the wizard still regenerates the agents and the project binding without asking. That is the documented way to change them.

## [1.69.0] - 2026-12-18

No command ends with an "Important Rules" block any more. Each rule is written once, at the step it governs, or in the command's opening paragraph when it holds for the whole run.

### Changed
- **The "Important Rules" blocks are gone from all 17 commands that had one** (119 rules, about 12 KB less in the commands).
  - A rule that only repeated a step is deleted.
  - Where a rule said more than its step, the step now says it. For example: `/frg:finalize` now stops when there is nothing to finalize, and `/frg:verify` writes its memory lessons even when everything passed.
  - A rule held nowhere else moved to its step. Rules for the whole run went into the opening paragraph: `/frg:review-pr` is read-only and posts nothing to the PR, `/frg:verify` and `/frg:review` fix no code, and `/frg:research` changes no code.
- **Phases that run together now say so where they start.** `/frg:review` (Phases 2–4.7) and `/frg:review-pr` (Phases 2–5) had that only in the last rule of the file.
- **Rules written for an agent are now in that agent's prompt**, because since 1.68.0 the session may not add them on its own:
  - `/frg:review-pr`: a new pattern is a Warning even in a small bug fix.
  - `/frg:security`: a specific fix for every finding, and tracing user input from its entry point to storage and output.
  - `/frg:onboard`: the docs are written for agents, and they say so when a module's purpose is unclear.
  - `/frg:refresh-docs`: an accurate doc stays as it is.
- **`/frg:specify` and `/frg:plan` read `_writing.md` → "Rules"** ("the spec says WHAT, the plan says HOW", each fact written once). Before, only the end-of-file rule pointed there.
- **`/frg:plan` reads `MEMORY.md`** at its first step, as `/frg:specify` and `/frg:research` do.
- **Stale rules are deleted, not moved.** The step was right each time:
  - `/frg:specify`: "be exhaustive on out of scope" went against the decision-point checks.
  - `/frg:finalize`: "the squash is the last operation", but the session-state step runs after it.
  - `/frg:refresh-docs`: "only the git delta", but `--module` reads the whole module.
  - `/frg:onboard`: "this command only orchestrates", but it writes `MEMORY.md` and the project binding itself.
  - `/frg:audit`: "two batches", but there are three.
- **`/frg:onboard` keeps copying the constitution's boundaries into `docs/architecture.md`**, as its template says. The block's opposite rule never reached the agent, and `docs/setup-and-configuration.md` no longer claims it.
- `_autonomous-mode.md`: a sentence that repeated the index rows on who approves the spec and the plan is gone.
- `/frg:audit`'s opening paragraph lists all its writes, including the temp files and `audits/.gitignore`.
- Size ceilings lowered: `audit.md` 48,889, `setup-wizard.md` 40,477, `plan.md` 21,495, `conduct.md` 23,603 bytes.
- Docs: `docs/setup-and-configuration.md`.
- Template version: 1.68.0 → 1.69.0

### Added
- **`tests/templates/test_no_rules_block.py`**: no installed command has an "Important Rules" heading.

### For existing projects
- `update.sh` replaces the changed commands; an edited copy is backed up. No setting changes.
- No measured runs. The rules' meaning did not change, except the agent-prompt rules above, which restore what the blocks meant. Every rule was mapped to its new place, and an independent review of the built change found none lost.
- **Not changed yet:**
  - A re-run of `/frg:setup-wizard` overwrites `constitution.md` and `MEMORY.md` without asking.
  - `/frg:finalize` collects only some forms of `/frg:review`'s skip notes.
  - The performance and test agents of `/frg:review-pr` have no "a constitution violation is Critical" line.

## [1.68.0] - 2026-12-18

Each autonomous-mode rule now has one copy, at the step it governs. A new `CLAUDE.md` section says what may go into an agent's prompt, and every agent launch points to it.

### Added
- **`CLAUDE.md` → "Prompts for Agents"**, which every command that launches an agent follows:
  - The fixed text of a prompt, each `Instruction: "…"` and each section to paste go in unchanged and whole.
  - The session fills only what the command asks for, plus a short list of facts with their source.
  - It may add a line on how to work that the command's steps need, such as "do not commit".
  - It adds no other instruction and no judgement of its own: no "note it as Info", no "do not flag …".
  - Each of the 30 agent launches in the commands has a one-line pointer to the section. Before 1.68.0 only the implementer pipeline had the rule; 1.67.0's runs showed sessions softening the reviewer's prompt without it.
- **`tests/templates/test_autonomous_points.py`**: every point in the autonomous-mode index has its `**Autonomous mode**` line at a step, and every step names a point the index knows.

### Changed
- **Autonomous behaviour lives at the step.** The "Interactive Points" table in `_autonomous-mode.md` is now an index: the point, where it is, a gist. What a runner does at a point is written once, in the step's `**Autonomous mode**` line. Each line now holds the full rule; before, some clauses were only in the table and some only at the step. For example:
  - `/frg:fix`'s diagnosis: without evidence, three attempts and then a STOP.
  - The spec-type choice at `/frg:specify`'s audit gate.
  - The `ticket`, `scope` and `small-change` points, which before had only a pointer.
- **Runners read `_autonomous-mode.md` whole.** The runner prompt says so, so "When It Applies" (`DELIVERY_GATES`), the STOP conditions and the decision rules still apply.
- **`_autonomous-mode.md` is reordered.** The STOP conditions come before the points that use them. Text that `conduct.md` or the implementer pipeline already holds is gone. The file is down from 20,525 to about 17,000 bytes, and its size ceiling is gone.
- **In a conductor run, `/frg:specify` uses `DEFAULT_BRANCH` from the config**, both as the default branch and as the branch to start a spec from. Before, the detected default branch could differ from the branch the pull request targets.
- **Autonomous `/frg:research` reuses a same-ticket directory without asking**, when its report is committed and unchanged. Otherwise it returns to you.
- **A self-confirmed diagnosis is not an approval.** In autonomous `/frg:fix`, the prompts after the diagnosis say `self-confirmed (autonomous)`, and a Warning can no longer be deferred because of that diagnosis.
- **Steps that write `.claude/session-state.md` say that a runner skips them**, instead of leaving the rule only in `_autonomous-mode.md`.
- **`/frg:review` states its runner rule.** A runner lists every Critical under `blockers:`, and the conductor runs one `/frg:fix` per Critical.
- **The "do not reword instruction and config files" rule** is written once, in the implementer pipeline. It now covers `.claude/commands/**/*.md`, in both modes.
- `conduct.md`: its first important rule was the same check as PHASE 0 step 1, so it is gone; the approval rule is shorter. Its ceiling went down to 23,970 bytes. `audit.md`'s ceiling went up by 139 bytes for its two pointer lines; the `audit.md` split comes next.
- The push guard names the "Pull Requests" section with its exact heading.
- Docs: `docs/autonomous-mode.md`, `docs/agents.md`, `docs/other-commands.md`; `DEVELOPMENT-STATUS.md`.
- Template version: 1.67.0 → 1.68.0

### For existing projects
- `update.sh` replaces the changed commands (an edited copy is backed up), and the three-way merge brings "Prompts for Agents" into your `CLAUDE.md`.
- No setting changes. A project that sets `DEFAULT_BRANCH` to a branch other than the repository's default now gets conductor spec branches from `DEFAULT_BRANCH`.
- The measured runs (one `/frg:review`, two autonomous `/frg:fix`; one run per text version) show that the pointer to `CLAUDE.md` holds: instructions arrived unchanged and nothing was softened. One run each shows it can hold, not that it always does.
- **Not changed yet:**
  - A runner is told to act on the context guard's messages, while the guard tells subagents to ignore them; whether a runner receives them is not measured.
  - Who fixes `/frg:review` Warnings in a conductor run is not stated.
  - `/frg:review` has no fallback base when the project has no remote.

## [1.67.0] - 2026-12-18

`/frg:fix` and `/frg:implement` share one implementer pipeline. Each rule now has one copy, and `/frg:fix` gets the same tests and code review as `/frg:implement`.

### Added
- **`.claude/commands/_implement-pipeline.md`**: the steps both commands share, in run order.
  - The checkpoint, with a clean start and a snapshot of what was changed before the run.
  - One "WIP Commit" step for every `[WIP]` commit, including batch-gate repairs and a change spec's closing commit.
  - The implementer rules, pasted unchanged into every implementer prompt.
  - Verify with tests and up to three repairs by a new agent.
  - The code review, with the report and memory steps.
- **`.claude/commands/_source-repo.md`** (wrapper mode): the source repository's clean start, its commits, scope check, isolation check, rollback, resume check and squash, once for `/frg:fix`, `/frg:implement` and `/frg:finalize`.
- **`tests/templates/test_agent_shared_rules.py`**: the Reuse check and comment rules stay byte-identical across the implementing agent templates.

### Changed
- **`/frg:fix` gets `/frg:implement`'s pipeline.** That means:
  - It runs the affected tests in Verify.
  - It gets the same code review: checklists, test rules, new exports, copies and comment checks.
  - The diagnosis states the regression test (a **Test** line), and the fix agent writes it, so the review sees the fix and its test together.
  - The qa-engineer step only fills a gap it names, and a test it adds gets its own review.
  - Test files the fix adds don't count toward the five-file limit.
- **Review verdicts are APPROVE / WARNINGS / BLOCK**, decided by the findings: any Critical means BLOCK, any Warning means WARNINGS.
  - WARNINGS asks you in interactive mode: Address now, Continue or Stop.
  - Autonomous runs repair every Warning. The only exception is a Warning that contradicts a decision recorded with its source; it goes to the report's open findings with that source.
- **Reviewer and implementer prompts carry facts only.** Each quoted instruction is pasted unchanged, "Existing types" goes in whole, and the orchestrator adds no judgement of its own. Measured runs showed orchestrators talking the reviewer out of findings.
- **Repairs and re-reviews are new agent launches**, never messages to an earlier agent.
- **A stop before the run starts.** Both commands stop when something is staged before they start.
- **Wrapper mode, the source repository:**
  - It must be clean at the start; it used to be a warning.
  - It gets no `[WIP] checkpoint` commit; its start is recorded instead.
  - It gets a `[WIP]` commit at every workspace commit, so review repairs, tests and doc edits reach the squash.
  - A rollback stashes uncommitted work first.
  - Both squashes leave no empty checkpoint behind.
- **The scope check** leaves alone files that were changed before the run, and the run's own records.
- **`fix.md` and `implement.md` are back under 20,000 bytes** (18,900 and 14,741), and their size ceilings are gone.
- The code-reviewer template's verdict line is APPROVE / WARNINGS / BLOCK.
- The implementing agents' Reuse check no longer mentions a code graph.
- Docs: `docs/other-commands.md`, `docs/feature-flow-build-to-finish.md`, `docs/agents.md`, `docs/install-update-files.md`, `docs/autonomous-mode.md`; `DEVELOPMENT-STATUS.md`.
- Template version: 1.66.0 → 1.67.0

### For existing projects
- `update.sh` replaces `fix.md` and `implement.md` (an edited copy is backed up) and adds the two parts.
- `/frg:fix` costs more per run: tests, the full review, and in autonomous mode a repair for every Warning.
- **Commit or unstage before you start.** Both commands stop when something is staged. In wrapper mode they also stop when the source repository has uncommitted changes; commit or stash them first.
- **Agent templates.** Your code-reviewer agent gets the new verdict line by the three-way merge, and your implementing agents lose the "code graph" phrase. An agent you edited keeps its own lines, and the commands judge a review by its findings either way.
- A run interrupted under 1.66.0 resumes as before.
- **Not changed yet:**
  - The task-review guard can still be skipped by deleting `.claude/wip.md` before the `— complete` commit.
  - In wrapper mode, a run that creates an untracked nested repository with no commits makes its source commit fail with an error.

## [1.66.0] - 2026-12-18

After a compaction, Claude re-reads what the summary dropped: the files the current step uses and, when it did not come back, the command itself.

### Added
- **`CLAUDE.md` rule "After a Compaction"** (Session Continuity). While a Forge command is still running, Claude re-reads after a compaction the files the current step tells it to read (its `_*.md` parts, checklists, `storage-rules.md`; a conductor runner also `_autonomous-mode.md`), `.claude/wip.md` if it exists when running `/frg:implement` or `/frg:fix` (a marker of another command is left alone), and the command itself from `.claude/commands/frg/<name>.md` unless its full text came back after the summary, then continues at the same step. A command that stopped and told you how to resume still waits for you.

### Changed
- **Why commands stay under 20,000 bytes.** The Claude Code docs say only the first 5,000 tokens of an invoked command come back after a compaction. Measured on Claude Code 2.1.352, commands came back whole (three commands, about 106 KB), so the size budget stays as a margin for when the documented cap applies; the size ceilings do not change. What a compaction does lose: the parts a command read with Read, and the whole command when it was read with Read (the conductor started by the start note, the gate runners) or the session was resumed before compacting. The new rule covers these.
- Docs: `docs/feature-flow-build-to-finish.md` (context pauses) and `docs/autonomous-mode.md` (the conductor after a compaction).
- Template version: 1.65.0 → 1.66.0

### For existing projects
- Your `CLAUDE.md` gets the new subsection through the usual three-way merge on update.
- Measured on one probe per case: when Claude needs exact values after a compaction it already re-checks them itself, so the rule is a safety line for steps whose text it no longer has, not a measured fix. Whether a runner's command comes back after the runner itself compacts is not measured.

## [1.65.0] - 2026-12-17

The conductor is the default way of working: name a task or a ticket in a session, and the whole cycle runs, research first. You are asked at the spec, the plan and before the pull request opens; after it opens, an independent `/frg:review-pr` runs in a separate session and you choose which of its findings to fix.

### Added
- **Conductor start note** (`.claude/hooks/forge/conductor-start.py`, `SessionStart`): with `DELIVERY_MODE: autonomous`, every main session is told to follow `/frg:conduct` when the user asks for work (a ticket key, an issue link, a described task). Typed commands and questions run as usual; a session whose own instructions give it another role (an orchestrator's coordinator) keeps it. `FORGE_CONDUCTOR=0` opts one session out. Subagents never see the note.
- **Task runs** (`/frg:conduct` → "Task and Roadmap Runs"): a run started from a task, a ticket or a feature folder covers one spec and never starts another item. It asks the user at once, in the session, at the spec and plan approvals, verify's intent questions, the pull request and the review findings; the question goes into the ledger's **Current** line first (`awaiting user at <point>`, with the run kind), so a closed session resumes at the same question. "Later" parks it. A roadmap run parks and continues as before.
- **A user stop before the pull request** (`MERGE_MODE: pr`, point `pr`): the closing runner stops after `/frg:finalize` with a `## Pull request` section (branch, title, review and verify outcome, open items); the user opens it, holds it, or gives another title. A new **pr-open** runner then pushes and opens it.
- **Review after the pull request** (`.claude/commands/_review-after-pr.md`, `REVIEW_PR_AFTER_OPEN`, default `on`): `/frg:review-pr` runs as a separate headless session (`claude -p`, auto permission mode, edit tools denied) in a temporary worktree on the default branch, outside the project, so it sees neither the author's spec nor plan. Its report is kept under the git directory (`forge/review-pr/<N>.md`), never committed. The conductor checks the report is whole, names each gap, and asks: fix all, fix the ones named, or leave. A red CI check that arrives meanwhile waits, so both sets of fixes go into one PR update. Skipped in wrapper mode.

### Changed
- **Setup wizard question 10**: "Conductor" (stored as `DELIVERY_MODE: autonomous`) is the default, "Manual" (`interactive`) the alternative. The merge follow-up proposes a pull request when `origin` is on github.com and `gh` is logged in, and asks whether to review each pull request after it opens. The Next Steps put `/frg:constitute` before the first task: the conductor will not start without it.
- **Closing is `/frg:finalize` only**; its run report is folded into the squash commit (when nothing is pushed yet), so the branch to push is one commit.
- A resume of a parked spec removes its "Parked" row.
- `spec-cost.py` orders the new `pr-open` phase before `pr-update`.
- Size ceilings raised to the measured sizes: `frg/conduct.md` 23990, `_autonomous-mode.md` 20531, `frg/setup-wizard.md` 40673 bytes.
- Template version: 1.64.0 → 1.65.0

### For existing projects
- Nothing switches by itself: a project keeps its `DELIVERY_MODE`, and a missing key still means manual. To turn the conductor on, set `"DELIVERY_MODE": "autonomous"` in `.claude/project-config.json` (and `"MERGE_MODE": "pr"` for pull requests).
- Projects already in autonomous mode change on update: every session gets the conductor note; a run started from a task asks at the spec and plan instead of parking; `MERGE_MODE: pr` gets the stop before the pull request (an orchestrator worker told to stop when the PR is open meets it first and relays it like any gate) and the review after it (`"REVIEW_PR_AFTER_OPEN": "off"` turns that off; it costs extra on every PR).
- Not covered yet: the conductor's pull-request flow in wrapper mode.

## [1.64.0] - 2026-12-17

Every Forge command now runs as `/frg:<name>`, so none shares a name with Claude Code's own commands, and `update.sh` can remove the files Forge dropped.

### Changed
- **Commands are `/frg:<name>`.** `/plan`, `/verify` and `/review` shared their names with Claude Code's built-in `/plan`, its bundled `/verify` and the alias of its `/code-review`; outside a local terminal the built-in `/plan` ran instead of Forge's. The 19 commands moved to `.claude/commands/frg/`, which Claude Code names `/frg:<name>`: `/frg:specify`, `/frg:plan`, `/frg:fix`, … The shared parts (`.claude/commands/_*.md`) stay where they were.
- **`/execute-task` is `/frg:implement`.** An interrupted run whose `wip.md` says `execute-task` resumes as `implement`.
- **Every reference names the new commands**: commands, parts, agent templates, checklists, `storage-rules.md`, `CLAUDE.template.md`, README, `docs/`, the scripts' messages. `/frg:conduct`'s runners invoke `frg:<command>`.
- **Old records keep working**: the plan-gate answer check (`check-canonical-sources.py`) accepts `(/plan HARD GATE,` and `(/frg:plan HARD GATE,`; `spec-cost.py` reads runs labelled with the old names, with `frg:`, and `execute-task`.
- The size ceilings of `audit`, `setup-wizard`, `implement`, `fix` and `plan` rise by the bytes the new names add, and `conduct.md` (20,067) gets one; the size check also asserts it measured all 19 commands.
- **For existing projects**: `update.sh` adds the commands under `.claude/commands/frg/`, removes the old ones (backing up any you edited, and naming where each now lives), renames the moved commands in a wrapper install's `WRAPPER_MODE_SECTION` and in `quality-profile.json`'s `enforcementMap` gate and lint paths, and lists every old and new name at the end. Your `CLAUDE.md` gets the new names by the usual three-way merge. Checklists you already have, a `CLAUDE.md` whose merge stops on a conflict, and your own notes keep the old names.
- Template version: 1.63.0 → 1.64.0

### Added
- **`update.sh` removes files Forge dropped.** The manifest's `removed` list names each one, the release that removed it and where it moved. A file is removed only when it is listed and the project's version is older than that release, so a file of that name you add later stays, and your own commands in `.claude/commands/` are never touched. An edited file is backed up first. The plan lists every removal before it asks; nothing is removed on "N" or `--dry-run`. A pattern, `..`, an absolute path, or a path another list keeps stops the update.

### Removed
- The `/summarize` stub (merged into `/frg:finalize` in 1.38.0) and the `/refactor` stub (removed in 1.62.0); `update.sh` also removes an old `clarify.md` (removed in April 2026).

## [1.63.0] - 2026-12-17

Behaviour defects that did not depend on the coming restructuring of the commands: the constitution guard that never fired, a fresh install that did not ignore Forge's state files, crash recovery that skipped work, `/verify` that never saw half of `/review`'s findings, and a batch of smaller ones.

### Fixed
- **The constitution guard never matched the stub.** The stub writes ``_Run `/constitute` to populate_`` with backticks; ten commands checked the string without them, so an unpopulated constitution passed every guard. They now check `` `to populate_` ``, which each unpopulated stub contains; `/security` gets the same guard. Projects that ran commands past an unpopulated constitution are now stopped.
- **A fresh install ignores Forge's state files.** `install.sh` adds each line of Forge's `.gitignore` the project lacks (`wip.md`, `session-state.md`, update backups, gate logs, Python caches), as `update.sh` already did on update. Forge's `.gitignore` no longer carries the maintainer's `.idea/` and `.npm-cache/`.
- **Crash recovery resumes the phase that was interrupted.** A phase is recorded in `wip.md` when it starts, but resume jumped to the phase after it, so a `/fix` stopped in code review was never reviewed. Resume now restarts the recorded phase (after the implementing phase it goes on to the checks, as before). An `/execute-task` stopped in Phase 4 finishes the task file and the commit when they are missing. A `/fix` stopped in Phase 8 reads the squash state from git; it looked for a "Squash Applied" line nothing writes.
- **`/verify` reads the rest of `/review`.** It read only the security, performance and test sections. It now re-runs the structural checks of `/review` 4.6 and re-reads each Critical or Warning of the adoption and comment-truth sections: still there keeps its severity in "Issues Found", gone is reported as fixed after review.
- **The fallback agent always exists.** When the chosen agent is missing, `_agent-assignment.md` uses the Do-tier specialist of the files' layer, else `architect`, else `general-purpose` with the row's role; `architect` alone is not generated for every project.
- **`/audit` no longer reads a stale temp file** from an interrupted run as this run's output: it deletes them before its agents run, not after parsing.
- **`/refresh-docs` in wrapper mode** compared the workspace repository, which ignores the source folder, and always reported "up to date". It now diffs the source repository from its last commit before the last `docs/` commit (matched by date; flagged as a new rule).
- **Re-running `/onboard` keeps hand-written docs.** The preserve rule never reached the tech-writer that writes them; its prompt now lists the existing non-stub docs and says to update them in place and never rewrite one whole (a subagent cannot ask the user, which the old rule asked for).
- **`update.sh`**: the Python type-check fallback was `python -m py_compile`, which fails without file arguments; it is now `N/A`. The default attribution text is the wizard's six lines. The unused list of missing agent templates is gone (update refreshes only installed agents, as the manifest says; `docs/install-update-files.md` says how to add one).
- Smaller: the `/specify` audit-gate question says that a spec started anyway fails `check-pr` until the gate opens (`check-pr` stays strict); `/fix`'s empty "Document Root Cause" step is gone and its references point at 2.4; `/execute-task` cites 3.2 for verification; `/plan` names the consolidation exception in `/execute-task` 3.1; `/review-pr` hands the performance questions to the code-reviewer when there is no performance-analyst; a bug file asks for a function or area, not line numbers; `/finalize`'s summary has the "Pre-scaffolding notes left" line it refers to; `CLAUDE.template.md` names Phase 5 and the `[checkpoint]` prefix; `/constitute`'s greenfield example writes to the project-specific sections 4.1.1–4.3.1 and no rules summary into memory; a spec-gate clause in breakdown self-approval is gone.

### Changed
- **New projects get no `research/`**; reports saved there before 1.39.0 are still read, and `update.sh` keeps an existing folder.
- **The ac-verifier loses `Edit` and `Write`**: verification is read-only.
- **`projectOwned`** lists `quality-profile.json`, `delivery-status.md`, `setup-complete`, the gate logs, `audits/` and `decompositions/` (only the update's SKIP count changes).
- `audit.md`, `execute-task.md`, `fix.md` and `plan.md` shrink and get lower size ceilings; no capped file grows.
- **For existing projects**: commands, hooks and `storage-rules.md` are replaced by `update.sh`; `ac-verifier` and `CLAUDE.md` three-way merge. `.gitignore` lines are merged as before. The checkpoint squash in `/fix` and the non-GitHub audit-gate default wait for the coming restructuring.
- Template version: 1.62.0 → 1.63.0

## [1.62.0] - 2026-12-17

A short README and a `docs/` folder that explains Forge for people, kept current by `/release`; `/refactor` removed; the implementing agents extract a shared definition at the second copy, as the commands already say; text that contradicted other text fixed.

### Added
- **`docs/`** (Forge repo only; `install.sh` does not copy it): nine pages for people on setup and configuration, the feature flow, the other commands, the agents, the machine checks, autonomous mode, and what install and update do to each file. Each section names its source file.
- **`/release` 5.3 docs/**: on every release, the `docs/` page of each changed area is rewritten to the new behaviour, or the summary says why none was affected. 5.7 searches `docs/` for older statements of a changed rule.

### Changed
- **README.md** is an entry page again (160 lines, was 305): requirements, quick start, the feature flow, the other commands with one line each, updating, wrapper mode, links to `docs/`. It also corrects the wrapper source squash: it happens at `/finalize`, not `/verify`. `/release` 5.2 now updates the README only when a command, a one-line description, an install flag or a requirement changes, and moves detail to `docs/` when it passes 200 lines.
- **Implementing agents extract a shared definition at the second copy.** The six implementing agent templates said "if it already has two, use or create the shared definition instead of writing the third", and `qa-engineer` said the same for test setup; every command and the per-task review have said the second copy since 1.53.0. They now carry `/execute-task`'s sentence: "when your code would be the second copy, use or create the shared definition instead, unless the task or plan keeps it by the user's answer".
- **`/breakdown`'s task format** is the one in `storage-rules.md` → "Task File Format" (the two had drifted); `storage-rules.md` adds the `fixes T1 in <paths>` form for projects without an issue tracker and the `**Reuse checks**` Completion Notes line `/execute-task` writes.
- **Waves** are runs of up to 4 tasks (`/breakdown`, BG-04); a single-task wave was already allowed.
- **For existing projects**: every edited command, agent template, hook and `storage-rules.md` is replaced or merged by `update.sh`. Checklists are copy-if-missing: projects keep their BG-01, BG-04 and plan-gate header; edit them by hand to match.
- Template version: 1.61.0 → 1.62.0

### Removed
- **`/refactor`.** Restructuring goes through `/research` or `/specify`, which sets the spec type (structural when it extracts a single source, adds a seam or adds a machine check; otherwise a feature spec). `refactor.md` stays as a stub that says this, because `update.sh` cannot delete a file; its size ceiling and its `quality_profile.py` consumer entries are gone. An interrupted `/refactor` marker in `.claude/wip.md` recovers as a `/fix`, without the retry option. The `refactor/` push branch prefix stays.

### Fixed
- `storage-rules.md` said the tech-writer runs after every `/execute-task`; it runs at `/finalize` (and in `/fix`, `/onboard`, `/refresh-docs`). The storage tree lists `review.md`, `verification.md` and `summary.md`, and `reviews/` sits beside `tasks/`, not inside it.
- Stale text: `/specify`'s HARD GATE named `/breakdown` as the next step (it is `/plan`, or `/fix` for a change spec); `/breakdown` suggested `/execute-task 001` (it is `W1`) and "tsc + lint"; `_context-maintenance.md` cited phase numbers that no command has; `/finalize` Phase 1 had two steps numbered 3; the context guard named a "Context Health" heading that is now "Context health"; the plan-gate header asked for "a different model from the author" (models are set in `_independent-gate.md`); the tech-writer has three modes, not two; `architect` and `frontend-engineer` said "TypeScript compiles" for any language; a `/report-bug` file lacked the `Feature` and `AC` fields `storage-rules.md` requires; `/refresh-docs` piped its commit check into `head -0`.

## [1.61.0] - 2026-12-13

A type whose shape an existing type already describes (a generated type, a shared one, or one the plan's own schema change adds) is named or derived from it, never spelled again: in the plan, the contracts, the tasks and the code.

### Changed
- **New section "Existing types" in `_plan-checks.md`**: a type written anywhere (a declaration, a field, a parameter, a union; in `data-model.md`, `contracts.md`, the plan, a task or the code) whose shape an existing type describes is named or derived from it (`Pick`, `Omit`, `Extract`, an indexed access). A literal union of values that a generated enum holds, or will hold once the plan's own schema or migration change lands, is `Extract` of that enum; a field-table row whose shape exists gives the type's name. The search includes the generated type files (`generatedDirs`, otherwise the codegen config). The plan's own statement of its schema, migration or codegen change is the source of that type, not a copy. At the plan-gate and the breakdown-gate a spelled shape is Critical; for types this rule decides the severity, not PG-A08.
  - In the field, a plan stated that its shapes come from the generated types, then spelled an object type field by field and a literal union of a generated enum's values. The breakdown carried them into the task, the implementer wrote them in the code, and the per-task review approved; only a wide review caught them. On another project two gates raised the same class at low severity.
- **Where the plan meets it**: `/plan` 1.1 and 1.2 point at the section, and the Reuse Map's entries include a type. `_independent-gate.md` pastes it, next to "Reuse wording", into the plan-gate architect lens and the breakdown-gate. The "Reuse wording" `not a copy:` exemption for a type holds unless "Existing types" applies.
- **Implementers and the code-reviewer** (`/execute-task`, `/fix`, `/refactor`): a new rule in the implementer prompt carries the section's text (pasted verbatim) and asks the implementer to report each existing type it used; in `/execute-task`, a type the task's `Reuse` field decided `new` stops the task instead. The `## Reuse` section lists the generated type files, which the reuse searches skip. The code-reviewer gets the same files and the same text, and checks every type the diff adds, inline included, not only new exports.
- Measured on replays of field features (headless, models as in the field, the new texts delivered by `update.sh`):
  - `/plan` on the original spec named the generated enum's members and derived the progress type (one run).
  - The plan-gate raised the spelled shapes as Critical in 4 of 4 runs, and raised no type finding on a plan with the shapes named, a new concept sharing two field names and the plan's own schema change (2 of 2). The breakdown-gate raised them in 1 of 2.
  - With the section only named in their prompts, the implementer and the reviewer seldom opened it (0 of 2 implementers, 1 of 4 reviewers): the implementer still spelled the union in 1 of 2, and the reviewer missed it in 2 of 2. With the text pasted, the implementer derived both types from the generated ones and said so (2 of 2), and the reviewer filed every spelled shape as Critical (4 of 4; on 1.60: the union 0 of 2, the progress type 1 of 2).
- `quality_profile.py`: `_plan-checks.md` reads `generatedDirs`.
- `plan.md`, `execute-task.md`, `fix.md` and `refactor.md` stay within their size ceilings by rewording their own sentences; no rule moved out.
- **For existing projects**: every edited file is template-owned and replaced by `update.sh`; no agent file or checklist changes, so nothing is added by hand.
- Template version: 1.60.0 → 1.61.0

## [1.60.0] - 2026-12-12

Three fixes from field use: a remediation spec that changes behaviour is no longer forced to be structural, the audit gate says why it refuses a remediation issue, and `update.sh` turns Claude Code's own commit attribution off in installs whose CLAUDE.md forbids it.

### Fixed
- **A remediation spec's type follows "Spec type" like any spec's** (`/specify` 0.4 and the autonomous `audit-gate` point). 0.4 said a remediation "is structural", while "Spec type" says a spec that changes behaviour is split or stays a feature spec; for an audit theme that widens input bounds the two conflicted. Now a remediation is structural only when it preserves behaviour; a behaviour change is split or goes through a change spec or a feature spec. It still runs `start-line --remediation`, and the audit gate treats it as before: allowed while the gate is blocked, and not counted toward the next audit, whatever its type.
- **The audit gate names what a blocking issue needs** (`audit-gate.py start-line --remediation "#n"`). An open issue that lacked one required label was refused with only "#n is not an open blocking issue", and the cause had to be found in the binding. The refusal now names the labels of `auditGate.blockingIssues.labels`, then one line: give the issue those labels and run again, or start without `--remediation`. It does not point at a "started while blocked" header: `check-pr` rejects that header while the gate is blocked.
- **`update.sh` adds the attribution key when CLAUDE.md forbids attribution.** `/setup-wizard` writes `"attribution": {"commit": "", "pr": "", "sessionUrl": false}` to `.claude/settings.json` on a "No" answer since 1.29.0, but `update.sh` never added it, so older installs kept Claude Code's own `Co-Authored-By` trailer against their CLAUDE.md rule; a worker's pushed branch had to be replaced. On update, when `settings.json` has no `attribution` key and the CLAUDE.md "### Attribution" section says "Do NOT include any AI or Claude attribution", the key is added (`MERGE (attribution)` in `--dry-run`). An existing key is never changed; no Attribution section, or one that allows attribution, changes nothing; invalid JSON is warned about and left unchanged.

### Changed
- Template version: 1.59.0 → 1.60.0

## [1.59.0] - 2026-12-05

A hand-written type that overlaps a generated or shared type is now a Critical in test files as well as in source: the per-task review passed one, and the test writers were never told that the constitution's type rules apply to tests.

### Changed
- **The code-reviewer template states it** (`code-reviewer.template.md` → "Constitution Compliance"): "Test files are code: the constitution applies to them too. A hand-written type that overlaps a generated or shared type (its fields, its keys) is **critical**, in a test file as in source, unless the constitution allows it". A client feature's test task wrote three local fixture types that restated fields and keys of generated types. The per-task review read the constitution whole and approved. Replayed on that commit, the reviewer missed them with the command's own prompt (0/2), with the orchestrator's prompt (0/2) and on Opus (0/2). With this one sentence, in the prompt or only in the agent definition, it filed them as Critical (2/2 each). Until now only `/review-pr`'s instruction stated the rule; it is now Forge's rule for every code-reviewer launch and yields to the constitution like every Forge text.
- **`_test-rules.md` gains a sixth rule, "Types from the source"**: a test types its mocks, fixtures and factory parameters from the generated or shared types (a narrower type derived from them, such as a `Pick` or `Partial`); a hand-written type that overlaps one is not written, named or inline. A type that fails it is Critical on every scale and is reported once, with the code-reviewer's finding on the same type.
- **The qa-engineer template**: rule 2 says the constitution's rules on code, the type rules included, apply to test files beside the sections the prompt names (the writer's prompt had named the testing section only); rule 3 points at "Types from the source".
- Measured on the same task, Sonnet as in the field, the new texts delivered by `update.sh`: the reviewer filed the three types as Critical in 2 of 2 runs and filed no type finding on the same file with derived types. The test writer went from three overlapping types (control, old texts) to one in each of two runs; the reviewer blocked each remaining one.
- **For existing projects**: `_test-rules.md` is template-owned, so `update.sh` replaces it. The two agent files are three-way merged; when a merge cannot land (no baseline, a conflict, a project value missing from `project-config.json`) the file stays unchanged. Then add by hand:
  - to `.claude/agents/code-reviewer.md`, under "Constitution Compliance", before "Constitution violations are always **critical**": the bullet quoted above;
  - to `.claude/agents/qa-engineer.md`, "## Rules": rule 2 "Besides the constitution sections your prompt names, its rules on code (the type rules included) apply to test files; its testing rules add to them"; rule 3 "Type mocks and fixtures as `_test-rules.md` "Types from the source" says".
- Template version: 1.58.0 → 1.59.0

## [1.58.0] - 2026-12-05

`/review-pr` takes its acceptance criteria from the issue's description and its reporter's comments, never from another developer's comment or the PR's own description, and reports what the criteria leave open as questions, not defects.

### Changed
- **Where `/review-pr` takes its criteria** (`review-pr.md` PHASE 1 step 6a, new): three reviews of one client pull request whose ticket had a second pull request by another developer. The ticket's comments held the reporter's answers ("pending" on which organization supplies the values) and the other developer's summary of their own implementation, marked "temporary". One review read the summary as "the PR author's dev summary" and filed a Critical; a clean run of the 1.57 command filed it as a Warning after reading the comments on its own, with a fix that aligned the code with the other implementation. The command said nothing about comments, the PR's author, or an open requirement.
  - The criteria are the issue's summary and description and the reporter's comments that answer or settle a point, each quoted with author and date, written as a numbered list C1…Cn before the agents run; the agents get this list in place of "the issue or PR description". Every other comment is context: never a criterion and never by itself the ground of a finding.
  - A comment describing an implementation is a claim about this PR only when its author is the PR's author (the tracker and code-host names plainly agree); otherwise it describes another implementation. A text marked provisional ("temporary", "pending", "until … is answered") is an open question. With an issue, the PR description is the author's claim to verify.
  - The reporter and comments are read in step 6a only, so `/research` (which reads the issue "the way step 6 does") still reads the summary and description. On the Atlassian server the reporter comes with `getJiraIssue` `view: "evidence"`; without a reporter no comment is a criterion.
- **The PR's author comes from the code host**: the GitHub preset of `PR_VIEW_COMMAND` adds `author` (`review-pr.md`, `setup-wizard.md`); the report header names it. Without it the author is "unknown", never inferred from the issue's assignee, a commenter or a commit.
- **"Open questions"** (new report section): a point the criteria do not settle, criteria that disagree, or code that takes a side on an open question, with each side quoted. No severity, no fix, outside the verdict; the verdict line names their count. An agent finding filed on an open point keeps its severity (rule 2) and gets a note.
- **A fix that reads a value from another source** names each place that writes that source, or says "unverified": a review proposed a field that the main selection path fills with another kind of value.
- In `/review-pr`, TL-05 does not apply (the PR's author never had the list's ids), and an AC id in a test title is not a defect.
- `setup-wizard.md` Question 11: the Jira server also reads an issue's reporter and comments.
- Measured on the same pull request (two runs) and the other developer's (one run), headless, with Jira: every run took the author from the code host, read the comments, built the list from the description and the reporter's comments only, put the organization question under "Open questions" with the reporter's "pending" answer, and named the other developer's summary another implementation (or context, when the names did not plainly agree). The verdicts stayed BLOCK on a constitution rule (hand-written types in a test file).
- **For existing projects**: `review-pr.md` and `setup-wizard.md` are template-owned, so `update.sh` replaces them. `project-config.json` is project-owned: until `PR_VIEW_COMMAND` adds `author`, the report names the author "unknown" and every implementation comment counts as another implementation.
- Template version: 1.57.0 → 1.58.0

## [1.57.0] - 2026-12-01

A small change that is not a bug gets a short path: `/specify` offers a change spec, which `/fix` builds without gates, `/plan` or `/breakdown`, and `/review`, `/verify` and `/finalize` close as for any spec. `/fix` also takes a small change asked directly.

### Added
- **Change spec** (`**Type**: change`; `specify.md` Phase 1.6, `_specify-checks.md` → "Small Change"): a field survey of 9 workspaces found 28 of 343 specs (8%; 10-12% of client product work) were small changes that are not bugs, and every one ran the full chain. Where cost was recorded, a 1-file change cost $30.40, of which the code was $0.37 and its review $0.29; most of the rest went to the spec and plan gates and `/plan`.
  - `/specify` asks once, after Prior art, when all five hold: at most 5 source files change (tests, docs, specs, generated and locale files not counted); no new source file; no new table, endpoint or dependency; the request changes existing behaviour and adds no page, screen, flow or entity; at most two layers change (database, API, interface, another module). The user chooses "a change spec, built by `/fix`" or "a full spec"; the answer is a `small-change check` entry in `history.md`. Autonomous point `small-change`: never chosen by a runner.
  - A change spec: Current State is Now, quoted from the code; the criteria are After; Affected Areas lists the files. Its Decision Points and the approval items run as for any spec. It runs no spec-gate (`Gate spec-gate: skipped (change spec)`), no `/plan` and no `/breakdown`, and its next command is `/fix specs/<dir>`.
- **`/fix` builds a change** (`_fix-change.md`, a new partial; `fix.md` 1.0 names three kinds: bug, change spec, change asked directly). For a change, the partial's sections replace the bug steps: Now/After instead of a root cause, no class sweep, a gate on Files/Approach/Agent/Risk (a change asked directly also states Now/After and asks each reading of the request one at a time, a destructive behaviour with the option that loses no data as the default), `feat` instead of `fix` for a direct change. Code review, test assessment and documentation run for both kinds. A change spec's `/fix` checks the spec is Approved, leaves its WIP commits for `/finalize`, and names `/review` next.
- **`/review`, `/verify` and `/finalize` on a change spec**: no `plan.md` and no `tasks/`; the changed files are the branch diff against the review base (in the Source Root in wrapper mode). `/review` takes the spec's decisions where it compares copies against the plan; `/verify` skips the cross-task check and sends its issues through `/fix bugs/NNN`; `/finalize`'s summary has one change row and no plan deviations. `/conduct` runs a change spec as specify, fix, review, verify and closing.

### Changed
- `/fix` scope: "a missing feature or behavior change" no longer always goes to `/specify`; a change larger than the signal, or one whose request leaves a product decision open, still does. `/refactor` sends a small behaviour change to `/fix`.
- `/specify` no longer weighs a `/research` recommendation in Phase 2 (the 1.56.0 report has none).
- Measured on six field cases replayed from their original requests (`/research` → `/finalize`, headless): the three small changes became change specs and delivered the merged behaviour (one identical line; one identical removal; one core rule identical, with two extra parts the original never decided, each asked before approval), at $7.67, $5.78 and $14.81 against a recorded $30.40 for the third ticket's full chain. The third exceeded the $12 target: `/verify` found an impossible case in one criterion, a false doc comment and test gaps, and the three `/fix bugs` rounds cost $6.5. A 3-file change across the database, the API and the screen passed the first four conditions, and `/fix` left its migration ungenerated, which led to the fifth; rerun, it went to a full spec. The same request given straight to `/fix` stopped at its scope check, and a 7-file change was never offered the short path.
- **For existing projects**: no migration. The changed commands and the new partial are template-owned, so `update.sh` installs or replaces them.
- Template version: 1.56.0 → 1.57.0

## [1.56.0] - 2026-12-01

`/research` finds all the code a request touches, with each concept's registered definition and its copies, and decides nothing: `/specify` decides what, `/plan` decides how.

### Changed
- **`/research` reports facts only** (`research.md`): in a field audit, one design defect (a local validator widened beside the registered presets) started as a `/research` recommendation that the plan adopted and the task prescribed; in plan replays on the same reports it came back every run.
  - Removed: the `**Verdict**` line, the Approaches with their `**Recommended approach**`, the `## Recommendation` section, the "Reuse / extend / replace" column and the "extract a shared definition before adding a copy" advice on a repeated block.
  - "Reuse or Extend" becomes **Definitions and Copies**: per concept, its definition (with its registry row, or "not registered"), its copies with their count and paths, and what it does. External Research lists each library's facts without a pick; Constitution Constraints say what each rule requires of the code the request touches.
  - The search covers the code the request touches and its direct callers and callees, the code a new piece would sit beside or copy, and each concept's registered definition (`check-canonical-sources.py --concepts`/`--rows`) and copies; it stops when each concept has its definition and copies located. The limit of 10 files read is gone.
  - The Feature Size question stays: the user decides a split, and it sets the feature directories `/research` creates.
- **`/plan` carries the report's copies into its design** (`_plan-checks.md` → "The /research Report"): each Definitions and Copies row the plan's code uses, changes or copies gets a Reuse Map row, and its copies a "Copies and Hubs" row decided by the plan's copy rules. A report from before 1.56.0 is read through its Reuse or Extend rows, whose advice settles nothing.
- `/specify` no longer takes the report's recommendations as its default options (`_specify-checks.md`); its prior-art search starts from the Definitions and Copies rows.
- An agreement leaf of `/decompose` reads the proposed interface from the report's new `## Proposed interface` section, written only for such a leaf.
- Measured on the 1.50 fixtures: three `/research` runs had no verdict or advice; on the copy fixture both named all 9 key classes and the repeated call block with its count (9), at $0.81-1.38 a run. One `/specify` → `/plan` chain on that report: the plan extracted the block into a shared definition with a seam task before the new feature, without the report saying "extract".
- **For existing projects**: no migration. The changed commands are template-owned, so `update.sh` replaces them.
- Template version: 1.55.0 → 1.56.0

## [1.55.0] - 2026-12-01

`/review` and `/review-pr` re-read the comments and documents that name code the change edited elsewhere, and `comment_lint.py` reads SQL `COMMENT ON` text and blocks process text about work still to come.

### Fixed
- **No step caught a comment or document that a later edit made false** (`scripts/forge/comment-claims.py`, new; `/review` PHASE 4.7, `/review-pr` PHASE 2.5): in a measurement of the review steps, 8 of the 20 key items of one payments feature were false comments, false documents or a copy, and no run of `/review`, `/review-pr` or the per-task review caught any of them. Most were true when their task wrote them; another task of the same feature then changed the readers, callers or rule they name. The per-task review sees only its own task.
  - `comment-claims.py --base <rev> [--head <rev>]` lists, in the files the change touched (outside `specs/` and `.claude/`), each comment block, SQL `COMMENT ON ... IS '...'` string and Markdown paragraph that names a definition the change created or edited in another file (names after `CREATE FUNCTION|VIEW|TABLE|...`, `function`, `class`, `const`, `def` and the like on changed lines, plus the definition git names in a changed hunk's header). A text kept in a schema file and its migration is listed once. It judges nothing.
  - `/review` gives the list to a separate code-reviewer launch, which reads each named definition in its final form and reports every false sentence with the true one. Each is a Warning, fixed before `/verify`. `/review-pr` runs the same check against the pull request head.
  - Measured on the payments feature (171 listed blocks): two checker runs found 5 and 4 of its 7 false comments and documents, plus dozens of other stale reader, caller and target lists; 21 report lines read by hand were all true. The plan's bar was 5 of 7. Known gaps: two long document paragraphs were found by neither run; a document the change did not touch is not listed; a comment that names only its own file's code is left to the per-task review.
- **`comment_lint.py` did not see SQL `COMMENT ON` text**: those strings are stored documentation and are now judged like comments for C1-C3 and C5 (ids, `§`, dates, branches), not for the length checks C4, A1, A5 and A6.

### Added
- **`comment_lint.py` C5, blocking: process text about work still to come**: `later`, `follow-up` or `subsequent` before `task`, `spec`, `PR` or `ticket`; `later`, `follow-up` or `future` before `work`; `in a later task|spec|PR|change|release`. It makes TR-05's "no process text" mechanical. On the full code of a field project it hit 17 lines, 16 of them process text; on three other projects, none. TR-27 and the code-reviewer template name it.

### Changed
- **For existing projects**: no migration. The new script and the changed commands and scripts are template-owned, so `update.sh` installs or replaces them. The task-review checklist is copy-if-missing: TR-27's new sentence on C5 and `COMMENT ON` is added by hand, as is the C5 note in a code-reviewer agent generated from the template before this release.
- Template version: 1.54.0 → 1.55.0

## [1.54.0] - 2026-11-30

A task cannot be completed without a code review of its final code.

### Fixed
- **`/execute-task` could complete a task without its code review** (`scripts/forge/task-review.py`, new; `.claude/hooks/forge/task-review-guard.py`, new; `check-task-evidence.py`; `/execute-task` Phase 3.3 and 4.2): in a measurement of the review steps, one of about 20 `/execute-task` runs marked its task Complete without launching the code reviewer (on a Haiku orchestrator), and nothing noticed. `check-task-evidence.py` asked a Complete task only for Completion Notes and a commit naming it.
  - The code reviewer ends its review with `task-review.py record --verdict APPROVE|WARNINGS|BLOCK`. It writes `specs/<feature>/reviews/task-<NNN>.md` with a hash of the reviewed code: the paths changed since the task's rollback commit (tracked or untracked, `specs/` left out) with their blob hashes; in wrapper mode, the source repository against its checkpoint. A Warning fix confirmed by the Phase 3.2 checks alone adds a `repair` block with the new hash.
  - The task review guard (PreToolUse, Bash, both delivery modes) refuses the commit `[WIP] Task <N>: <title> — complete` unless the record's last block covers the code being committed and its verdict is not BLOCK. It is off without `.claude/wip.md` or with `FORGE_REVIEW_GUARD=0`.
  - `check-task-evidence.py` (run by `/finalize` and in CI) asks every newly Complete task for its review record, with a last verdict other than BLOCK.
  - Known gap: the orchestrator could run `record` itself instead of the reviewer; the hash makes a record of stale code fail, not prove who reviewed.

### Changed
- **For existing projects**: `update.sh` installs the new script and hook and merges the hook into `.claude/settings.json`. A feature branch with tasks completed before the update has no review records for them: `check-task-evidence.py` then reports those tasks. Finish such a branch on 1.53.0, or record a review for each of its tasks.
- Template version: 1.53.0 → 1.54.0

## [1.53.0] - 2026-11-30

The user approves every spec and plan, in both delivery modes, by answering its items one at a time after reading a reader's version of it; copies need a shared definition from the second copy.

### Changed
- **The user approves every spec and plan; autonomous mode no longer self-approves them** (`.claude/commands/_approval.md`, new; `/specify` Phase 5, `/plan` Phase 3, `_autonomous-mode.md`, `_independent-gate.md` → "When It Runs", `/conduct`): three rounds of plan-gate rules for copies and reuse (1.49.0, 1.51.0, 1.52.0) did not change the plan's same-concept judgment in replays, and self-approval then closed the plan with the defect inside, while the gate had often raised it as a Warning.
  - At the HARD GATE the gate writes `gates/<spec|plan>-items.md`: the reuse and copy choices `check-canonical-sources.py --plan` lists, destructive behaviours of the spec (deleting, overwriting, unticking, moving money or stock; default: the option that loses no user data), open Criticals and choices recorded as not settled, each with a default; and 2 or 3 statements to confirm or correct.
  - It also writes `gates/<spec|plan>-reader.md`: the artifact's whole substance in plain words, in the user's language, every item's code in brackets after its words, no `file:line`. `spec_lint.py reader <dir> spec|plan` checks both files: codes outside brackets, `file:line`, an artifact item the reader's version never mentions, the item form (context, ask, two to four options with the default first), at least two statements.
  - The items are asked one at a time (one question dialog per item, no "all defaults"); the answers are the approval. A correction or a design-changing answer is applied and re-gated. Answers go to `history.md` as `/specify HARD GATE` / `/plan HARD GATE` entries; the header gets `Approved by user (<date>)`, which the spec hash leaves out.
  - In a `/conduct` run, the spec-gate or plan-gate runner returns `blocked (user gate specify|plan)`; the conductor parks the spec and goes on with the next eligible item. On resume it asks the items and a fresh gate runner applies the answers without re-running the whole gate. Only the breakdown self-approves. `DELIVERY_GATES` pairs for `specify` and `plan` are ignored.
  - Measured: the field defect "select all clears every row" (a destructive criterion every gate passed) appears in a sample reader's version in its dangerous-actions list, its first statement and its first question. The flow itself is tested on live code.
- **A copy item shows both options with their cost and takes its default from the axis of change** (`_approval.md` → "Copy Items"): the copies (count now, copies planned later, places and tests per change) against one definition (where, the seam task, the obstacle and the work to remove it). The default is one definition when the copies change together for one reason, including copies that differ only by the kind or type they serve; the copies when each changes for its own reason.
- **A shared definition from the second copy** (`plan.md` 1.5 and its HARD GATE check, `_plan-checks.md` → "Reuse wording", the breakdown-gate paste in `_independent-gate.md`, `/execute-task` rule 7 and the task review's copy item, TR-22, `/review` → "Structural Check", `/research`, `/refactor`, `/finalize`, the code-reviewer template, `CLAUDE.template.md`, the constitution template): a second copy of logic without a shared definition is Critical, closed by a seam task or by the user's answer to its copy item. `not a copy:` holds only for a declaration with no logic. `ratchet.py copies` runs with `--min-copies 2` in the task review and `/review`.
- **For existing projects**: `_approval.md` and the changed commands and scripts are template-owned (`update.sh` replaces them). The constitution is project-owned: a §3.6 that extracts repeated structure at its third copy keeps that rule for the project's gates until it is edited, but `--plan` lists a second copy anyway, so the user is asked. The task-review checklist is copy-if-missing: TR-22's "three or more copies" is updated by hand.
- Template version: 1.52.0 → 1.53.0

### Added
- **`check-canonical-sources.py --plan` lists the Copies and Hubs rows that keep copies**: 2 or more copies (`N copies`, `copies=N`, `a + b`, number words) in code the plan touches, not a hub, with no seam (not "reuse not possible") and not "not extended" unless the decision keeps copies. It needs no registry. A row with the user's answer (`user: <answer>`) is skipped in both lists only once `history.md` holds a plan HARD GATE answer, so an author cannot pre-answer a row. On 20 replay plans of a field project it listed the per-type routines row in 5 of 5 plans of that spec, and 1 to 10 copy rows per plan (written under the third-copy rule).
- `spec_lint.py reuse`: a Copies and Hubs row decides a copy-worded entry only with a seam, `not a copy` or the user's answer; a count or "below the threshold" no longer does.

## [1.52.0] - 2026-11-30

The plan-gate gets a listing of the Reuse Map rows that pass over a registered definition, and `/conduct` runs `/plan` at effort high.

### Fixed
- **A plan could find the registered definition in its own search and decide against it** (`scripts/forge/check-canonical-sources.py --plan <plan.md>`; `_plan-checks.md` → "Reuse wording", read by the plan-gate architect lens): in a field project, 9 of 11 audit findings traced back to the plan or a task, and in headless replays of `/plan` on four of its specs, 5 design defects came back in every run. In two of them the Reuse Map's Hits held the registered helper or constant, and the decision was "new".
  - `--plan` lists each Reuse Map row whose Hits name a registry symbol (a backticked non-path token of a Single definition cell) that its Decision does not use, each row whose Registry row cell declares a registered concept "not this one", and each row whose Decision names a registry symbol only to turn it down ("not `X`", "`X` is not reused"). Exit 1 when a row is listed; 0 when the plan has no Reuse Map or the project no registry.
  - The architect lens runs it. A listed decision stands only when the plan names a concrete case the registered definition, extended (a new preset, entry or parameter), still could not serve; otherwise it is Critical, fixed by reusing or extending the definition.
  - Measured: 8 replays at high on the four specs. The pass line (3 of the 5 defects gone in both runs) was **not** met: 0 of 5. The listing raised a true Critical once and true Warnings twice, and no false Critical. It was blind where the plan did not name the symbol in its Hits, and a decision that named the symbol to reject it counted as use; the second is fixed here and lists that defect's row in 4 of the 5 replay plans of its spec. Two more rules were measured in the same runs and left out: making copies per document type Critical unless a registry row accepts them (both runs wrote that row themselves), and sending a gate fix that adds a site through the Reuse Map (not applied, since the re-check reads only the Critical fixes).

### Changed
- **`/conduct` runs `/plan` at effort high** (was xhigh; `conduct.md` phase table). In 12 replays on the four specs, high matched xhigh on every key defect, the spread between two xhigh runs was as large as the gap to high, and high cost 25 to 50% less. `/specify` stays at xhigh: it was not measured.
- **For existing projects**: no migration. `_plan-checks.md`, `conduct.md` and `check-canonical-sources.py` are template-owned, so `update.sh` replaces them.
- Template version: 1.51.0 → 1.52.0

## [1.51.0] - 2026-11-30

The plan-gate and the breakdown-gate count the copies behind a reuse decision worded as a copy, `/review` reads every registry concept against the spec's diff, and a registry row can carry the forbidden form of its bypass.

### Fixed
- **A reuse decision worded as a copy passed every gate as reuse** (`scripts/forge/spec_lint.py reuse`; `_plan-checks.md` → "Reuse wording"; `_independent-gate.md` → "Reviewer Prompt"; `.claude/checklists/plan-gate.md` PG-A15, `.claude/checklists/breakdown-gate.md` BG-13): in a field project, Reuse Map rows and task `Reuse` fields read "reuse the pattern", "in the pattern of X", "following X", and no step counted the block behind them. The clone detector misses short blocks, the 1.49.0 breakdown-gate copy rule keys on a task that tells the implementer to repeat a block, and "reuse" read as a call. Across the field project's 87 plans, 204 reuse, extend or new entries carry such a word.
  - `spec_lint.py reuse <feature-dir> [--tasks-only]` lists those entries from the plan's Reuse Map and the task files, each `decided` (a "Copies and Hubs" row names its symbol with a seam, a count or `not a copy`), `stated` (the entry gives a count or a reason) or `undecided`; it needs no spec.md and writes nothing. Exit 1 when any entry is undecided.
  - "Reuse wording" is pasted into the plan-gate architect lens and the breakdown-gate (task entries only): for every undecided or stated line the reviewer counts the block's copies; a third copy or later without a shared definition is Critical (a seam task before the copying task, with "Copies and Hubs", Reuse Map and File Impact rows); below that, an undecided line is a Warning fixed by a "Copies and Hubs" row with the count or `not a copy:`.
  - Measured: a random 20 of the flagged field entries held 3 false flags (2 causes fixed), and a random 20 of the unflagged held 1 copy (its word, "following", added). Two plan-gate architect-lens replays of a field plan both raised the same two real copies the field gate had missed (a seventh copy of a test-data claims block, a fourth copy of a load-probe prelude) and no false Critical.
  - Not covered: the field case that started this, a six-line function already copied three times in a file the plan rewrites, was not raised in either replay. The new code does not repeat that block, and the clone detector does not see it.
- **`/review`'s adoption check read only the registry rows a spec added or changed** (`/review` → "PHASE 4.5: Adoption Check"): a spec that re-derived an unchanged registered concept in file-local code passed. In the field, a review checked 3 of 122 registry rows while the spec kept a local money-scale constant beside the shared one it had just registered; the next audit raised it as Critical.
  - The code reviewer now gets the registry's concepts (`check-canonical-sources.py --concepts`) with the spec's diff. For every concept the added or changed lines compute, decide, enumerate, bound or format, in exported and file-local code alike, it reads the row and confirms the code goes through the single definition. A changed line that calls a local copy of a registered helper, or reads a local copy of a registered constant, is a bypass in this spec, not in older code. The report adds "Concepts matched to the diff".
  - Measured on that field spec (7 replays of the phase, about $0.40 each): the shipped text found neither audit finding (1 run); reading every concept found the local constant in 1 of 2 runs, as an older-code follow-up; with the changed-line sentence, 2 of 2 runs raised it as a Critical in the spec, with no false Critical.
  - Not covered: a hand-written digit-count validator that the same registry row forbids in words ("never a decimal regex or `split('.')` parse outside" the shared module) was found in 0 of 5 runs of the new text.

### Added
- **A Forbidden form per canonical sources row** (`scripts/forge/check-canonical-sources.py --forbidden [--base <rev>]`; optional registry column "Forbidden form"; `/review` → "PHASE 4.5: Adoption Check"; `/onboard` registry columns): a row can hold `re:` patterns for what a bypass of its single definition looks like, with `in:<glob>` / `in:!<glob>` file globs and paths where the form is allowed. `--forbidden` greps the search scopes outside the allowed paths; `--base` limits it to the files a change touches and tags each match `added` or `kept` (an older line the change may wrap). The check compiles every pattern; a `|` in a pattern is written `\|`, as in any table cell.
  - `/review` passes the `--base` output to the adoption check: an `added` line, or a `kept` line inside code the spec changed or wraps, is a bypass in the spec. A bypass with a literal shape (a literal, a name, one call) of a row with no pattern, or a matched line that is not the concept, makes the fix write or narrow the row's pattern; `--forbidden` then lists that bypass before the fix and no false line after it.
  - Measured on a field audit's 9 registry-bypass Criticals: patterns a model wrote for all 126 rows without seeing the bypasses caught 1 of 9 (it skipped the rows' own "never X" clauses); patterns taken from those clauses caught 3 of 9 (a redeclared scale constant, RPC names spelled outside the operations registry, a hand-written digit counter). The other six (an ordering expression, presentation logic, proxy decisions) have no literal shape. On one field spec, the review replays saw both bypasses in the listing every time; the reviewer raised the digit counter in 1 of 2 runs and, in the other run, two formatter lines the broad `split('.')` pattern also matches. That is why a pattern is written against a found bypass and narrowed when a line is shown false, not filled in for every row up front.
  - A row the plan adds or changes whose "How to consume" forbids a literal form ("never X") carries that form as a pattern, and the plan records what `--forbidden` lists for it (`_plan-checks.md` → "Reuse wording", read by the plan-gate architect lens; a missing pattern is a Warning).
  - Nothing fills the column for existing rows: a project adds patterns as reviews and audits find bypasses, or seeds them from its last audit.

### Changed
- `DEVELOPMENT-STATUS.md`: `_plan-checks.md` and the consolidation decision name the reuse wording check, the adoption check and the forbidden forms.
- **For existing projects**: no migration. `_plan-checks.md`, `_independent-gate.md`, `review.md`, `onboard.md`, `spec_lint.py` and `check-canonical-sources.py` are template-owned, so `update.sh` replaces them. Checklists are copy-if-missing: without PG-A15 and BG-13 a failure is reported as `new`; copying them into `.claude/checklists/plan-gate.md` and `breakdown-gate.md` (under the next free ids) is optional.
- Template version: 1.50.0 → 1.51.0

## [1.50.0] - 2026-11-26

`/research` counts the copies of a block the new feature would repeat.

### Fixed
- **A block repeated inside every function of a file the feature follows went unnamed** (`/research` Phase 2 → "Codebase Search"): its near-duplicate search asks for a rule, calculation, check or query under another name, and a call wrapper repeated 9 times in two api modules is none of those and exports no symbol. It was named in 0 of 4 measured runs, and two runs offered that api layer as the pattern the new feature follows; every key class with a symbol or a rule was named in 4 of 4.
  - A new "Repeated blocks" item: several statements repeated in the same order inside the functions of a file the feature would sit beside or copy, with no shared definition of the whole block (a helper it calls for one step does not count). Its copies are counted with `ratchet.py copies`, or a search for its most distinctive line when that command lists no group or exits with an error. At the third copy or later the report gets a "Reuse or Extend" row: the files, the count and "extract a shared definition before adding a copy". One-line idioms and one-entry registrations are not blocks.
  - The threshold, the count and the registration exception match the breakdown-gate copy rule of 1.49.0, which stays the backstop when `/research` is skipped.
  - Measured after the change: 2 of 2 runs on the large fixture named the block with both files and the count 9 (6 + 3) and proposed a shared call helper; both leave including it to `/specify`, since the project's architecture doc presents the block as the pattern. The small control fixture reported no repeated block.

### Changed
- `DEVELOPMENT-STATUS.md`: the consolidation decision names the `/research` repeated-block count.
- **For existing projects**: no migration. `research.md` is template-owned, so `update.sh` replaces it (a locally edited copy is backed up). No checklist change.
- Template version: 1.49.0 → 1.50.0

## [1.49.0] - 2026-11-26

The breakdown-gate counts the copies a task tells the implementer to make.

### Fixed
- **A task could prescribe a third copy of a neighbour's block** (`_independent-gate.md` → "Reviewer Prompt", breakdown-gate inputs; `.claude/checklists/breakdown-gate.md` BG-12): a block the plan was silent on (a call wrapper repeated 9 times in two modules) was written into the api task as "the shape of `<neighbour>`" in 4 of 4 measured `/breakdown` runs, and no gate item counted copies: they compare tasks with the plan, which had no row for it.
  - A second pasted breakdown-gate line: a task that tells the implementer to repeat a block of logic from a neighbour file is checked by counting that block's copies (`ratchet.py copies`, or a search for its most distinctive line when that command lists no group). A third copy or later without a shared definition is Critical; the fix is a "Copies and Hubs" row, a Reuse Map row, File Impact rows for the moved copies and a seam task ordered before the copying task. One-entry registrations and pointers for naming or file layout pass.
  - The breakdown-gate's inputs gain the neighbour files a task points at.
  - Measured after the change: 2 of 2 runs on the large fixture raised the Critical and ended with a seam task before the api task and the plan rows; the small control fixture raised no new Critical.

### Changed
- `DEVELOPMENT-STATUS.md`: the consolidation decision names the breakdown-gate copy count.
- **For existing projects**: `update.sh` brings the pasted line, which runs without a checklist change (a failure is reported as `new`). Checklists are copy-if-missing: copying BG-12 into `.claude/checklists/breakdown-gate.md` (under the next free id) is optional.
- Template version: 1.48.0 → 1.49.0

## [1.48.0] - 2026-11-25

A pattern copied from a neighbour is reported and reviewed as a copy, and registry rows a task writes are checked.

### Fixed
- **A copied pattern passed as reuse** (`/execute-task` agent rule 7; architect, api-designer, backend-engineer, db-engineer, frontend-engineer, mobile-engineer templates): before following a neighbour's pattern the implementer counted its copies with `ratchet.py copies`, which prints only "ratchets is unset" on a project without ratchets (the default), so the count was empty; and the `Reuse check:` line had no outcome for a copy, so repeating a sibling's shape was written as `reused`. A measured run on a clean install added 7 more copies of a block already repeated 9 times this way, with no review finding.
  - The count falls back to a search for the pattern's most distinctive line when ratchets are unset.
  - The line gains `copied <neighbour>'s pattern, <n> copies`; `reused` means calling X, never repeating its shape.
  - code-reviewer: new code that repeats a neighbour's pattern is a copy whatever its `Reuse check:` line says; a third copy without the shared definition breaks the constitution's extraction rule (Critical).
- **Registry rows a task writes were never validated** (`/execute-task` 3.2, `/plan` Reuse Map): `check-canonical-sources.py` ran only as a lookup, so rows with unknown kinds and paths that do not exist reached the registry unnoticed. A task that changes the registry document now runs the check in its verification (a failure enters self-repair), and `/plan` asks new rows for a Kind from the check's list and repo-root paths.

### Changed
- `execute-task.md` and `plan.md` stay within their size ceilings: redundant wording in 3.2 (type-checker examples, a repeated build skip, postcondition examples) is shortened; both ceilings in `tests/installer/test_install_update.sh` are lowered (29,983 and 22,541).
- `README.md`, `DEVELOPMENT-STATUS.md`: the Reuse check describes the copy outcome and the registry check.
- **For existing projects**: no migration. `update.sh` brings the commands and re-renders the installed agents from their templates (three-way merge keeps local edits). Registry rows written before 1.48.0 are checked the next time a task changes the registry document.
- Template version: 1.47.0 → 1.48.0

## [1.47.0] - 2026-11-25

A GitHub issue key no longer puts `#` into spec directory and branch names.

### Fixed
- **GitHub keys in names** (`.claude/storage-rules.md` → "Feature Directories"): with `ISSUE_TRACKER: github`, `/research` and `/specify` named the feature `specs/#123-name/` on branch `spec/#123-name`. A `#` at the start of a shell word starts a comment, so an unquoted path silently cut the rest of the command line, and Forge's own patterns for spec paths and branches (`comment_lint.py`) expect a letter key. In directory and branch names a GitHub key `#123` is now written `GH-123` (`specs/GH-123-user-report/`, `spec/GH-123-user-report`); GitHub links `GH-123` to the issue. Text keeps `#123` (the spec, commit messages, PR descriptions). Jira keys and sequential numbers are unchanged.

### Changed
- **For existing projects**: no migration. A directory made before 1.47.0 keeps its name and is still found as the feature of its ticket (`#123-…`); new directories take the new form.
- `README.md`: the feature directory line names the GitHub form.
- Template version: 1.46.0 → 1.47.0

## [1.46.0] - 2026-11-24

Tests prove what crosses an external boundary against the real dependency or its protocol, and stop multiplying values of one shape.

### Added
- **Test rules** (new partial `.claude/commands/_test-rules.md`): five rules a test can fail, each reported by its name.
  - **Purpose**: the title names the criterion the test proves or, in words, the failure it guards against.
  - **The real boundary**: a criterion whose new or changed behaviour crosses an external boundary (a database or query engine, an HTTP API, a mail or queue service, a file another system reads) gets at least one test in a listed form: a dry run or a test instance, a dev instance, a local protocol server started by the test, the real client against a recorded real response, or the reading system's own parser or schema. A stub of the project's own wrapper, or a library's in-memory or JSON transport, is not one. A test never writes to a shared dev instance; without a test instance, a write gets a dry run. When the project already has a suite in one of these forms, each new method crossing that boundary adds a case to it.
  - **Contract, not text**: a request is checked against the documented contract; query, statement or template text only the engine can judge is checked by the engine, not by matching text.
  - **One per shape, not one per value**: each shape the spec, contract or a checklist lists gets its test; further values of a shape get none; a sweep over a document's entries is one looping test.
  - **Not tests**: copies of constants, labels or tables; tests of the framework or a library; assertions only on what a mock received as the test set it up; markup assertions where the criterion states no style.
  - The rules yield to the project's constitution. A rule that bans the real service in tests leaves the forms that stay on the machine.
- **Boundary done condition** (`/breakdown`): a task that adds or changes behaviour across an external boundary gets `- [ ] Boundary test (<form>) passes (.claude/commands/_test-rules.md → The real boundary)`, which `/execute-task` Phase 3.2 checks. It names when it goes beyond the plan's test level or overrides a plan decision. When the suite needs credentials the session lacks, the test is written, skips itself and is collected, and the user runs it. A dev dependency it needs (a local protocol server) is part of the task.

### Changed
- `/execute-task`: the implementer prompt's Rules and the task review read the partial when the test-lens checklist is on. The file is 29,986 bytes (was 30,025).
- `_autonomous-mode.md`: a project-local install justified by a task's boundary done condition is routine.
- Agent templates: backend, frontend, mobile and db engineers, the architect and the qa-engineer point to the partial. The qa-engineer no longer says to mock every expensive operation. It mocks external dependencies in unit tests, not internal modules, and adds the boundary test.
- **Measured**:
  - **Scratch fixture** (a mail-sending service), two runs before and two after. A mutant that sends the message to the sender at the mail-library call survived both baseline runs and was killed in both runs after, by a local SMTP server on `127.0.0.1` through the real mail library. The other 11 mutants stayed killed. The test count went from 32 and 32 to 31 and 29.
  - **Re-applied to two field features' existing tests**, read-only:
    - The backend's eight new database write methods each require a dry-run case, which the build had not written. That would have caught one of its two escaped write defects; a bound timestamp parameter is not shown to be caught by a dry run.
    - Volume: the backend drops 40.9% of 597 tests, **missing the plan's 50% target**: most of what is kept are cases the spec or a checklist lists. The front end drops 43.4% of 449 (target 40%), mostly rows of generated matrices; hand-written tests lose 10%.
    - No dropped test was the only guard of a known defect.
  - **Not measured**: whether an implementer given the rules writes fewer tests going forward. The fixture does not show the volume problem.
- **For existing projects**: no migration. `update.sh` installs the partial and updates the commands. The agent changes reach installed agents through the usual three-way merge. Checklists are not changed.
- Template version: 1.45.0 → 1.46.0

## [1.45.0] - 2026-11-23

`/specify` scans the decisions a spec must make and asks the user each one no source settles, even when it has a default to recommend, instead of taking them silently.

### Added
- **Decision Points** (`/specify` Phase 2, rules in the new partial `.claude/commands/_specify-checks.md`): a decision point is a choice that changes an acceptance criterion, an Out of Scope line or a Decision. Eight categories are scanned: scope, existing behaviour, inputs and defaults, what is counted and shown, empty and failing cases, order, repeats and restarts, output, compatibility. A choice with two or more valid outcomes that no source settles is asked (`AskUserQuestion`, rounds of up to 4, the recommended option first), even when the run has a default: the default becomes the recommended option.
  - **What settles a choice**: the request record, `constitution.md`, `CLAUDE.md` and a fresh `/research` report (its Request block, `**This part**:`, `## Split`, Constitution Constraints; `**Depends on**` for the constraints it names), each only by naming the case; an existing convention only for a new instance of itself. The code, Prior art and the report's findings, approaches and recommendation state what exists or recommend; they settle nothing.
  - **What, not how**: `/specify` owns what the user observes (the outcome bound, a duplicate against a missed result, whether a setting exists and what an unset one does, the status or exit code, whether a break is acceptable, whether existing records are included); `/plan` owns the mechanism (try counts and intervals, technical defaults, the error body, versioning, the migration).
  - **Stop by coverage**: rounds continue until each point found has an answer, a settling source, an Out of Scope line the request or an answer gives, or an Open Question the user chose. Points found in Phase 3 or while drafting are asked before the spec is saved.
  - **One number, not a range**: a value a criterion states is one number. A number an answer leaves open within its words ("a few minutes") is picked inside them and recorded as a Decision naming the answer; Phase 5 shows each picked value.
  - **The scan** (open points, and settled points that change a criterion, with their sources) is printed before the first round.
  - **Answers** land in the criterion they decide or the Out of Scope line they give; a `DEC` line holds a picked value, a stated try count or interval, an answer no criterion states, and every autonomous answer (why `recommended, not settled (autonomous)` when the recommended option is taken).
  - A revision of an existing spec scans only what the change touches.

### Changed
- `specify.md`: Phase 2's six clarification areas and rules are replaced by a pointer to the partial; Phase 4 applies "Decision Points" before a new or revised spec is saved; the Phase 5 summary lists the values picked within an answer. The file is 18,774 bytes (was 19,585). Rounds hold up to 4 questions (was 5), in category order (was impact order). Open Questions come only from the user's choice.
- **Measured** on two scratch projects, four runs each before and after: every choice that baseline runs took silently and differently (what a line shows, a record at the edge of a count, an unset setting, a default, a duplicate against a missed result, a missing input file, letter case in a sort) was asked and answered the same way in 3–4 of 4 runs; criteria counts varied less (19% → 11%, 18% → 5%). Questions per run roughly doubled (about 5–8 → 11–16).
- **For existing projects**: no migration. `update.sh` installs the new partial and updates `specify.md`; no project-owned file changes.
- Template version: 1.44.0 → 1.45.0

## [1.44.0] - 2026-11-23

`/plan` asks the user the design choices the spec left open, instead of taking them silently, and builds on the feature's `/research` report instead of researching it again.

### Added
- **Open decisions** (`/plan` step 1.7, rules in `.claude/commands/_plan-checks.md` → "Open Decisions"): before the plan is written, eight kinds of choice are scanned: placement, timing, failure (retries, a crash, a repeat), sharing, data, contracts, dependencies and the test seam; a value within what the spec allows (a timeout, an interval) is picked by the plan, not asked. A choice is asked (`AskUserQuestion`, rounds of up to 4, the recommended option first) when two or more options are valid and no source settles it. The spec, `constitution.md`, `CLAUDE.md` and a fresh report settle a choice only by naming the case; a rule of 1.5 or an existing code pattern settles one when it applies with one outcome. `/plan`'s own `research.md` never settles a choice: it gives the recommended option.
  - Each answer is a Key Design Decisions row whose why names the user's answer. A plan-gate fix or a HARD GATE change that would overturn one goes back to the user.
  - An answer that changes a criterion, an Out of Scope line or a spec decision, or adds a feature, channel or flow the request did not ask for, stops `/plan` before Phase 2 and sends the user to `/specify`; filling a case the criteria leave open (an error message, the behaviour on an edge case) stays a plan decision.
  - The plan header records `**Spec hash**:`. A re-run keeps the earlier answers while the spec's hash is unchanged and asks them again when it changed.
  - Autonomous mode: point `clarify` answers each open choice; one taken as the recommended option has the why `recommended, not settled (autonomous)`.
- **The `/research` report** (`_plan-checks.md` → "The /research Report", read first in Phase 0): the feature's `research-report.md` (or the `research/` report an older spec's request record names) is checked for freshness the way `/specify` does (`git fetch origin`, then a diff of its scoped paths since `Investigated at`). A fresh report starts the codebase research and answers its signals: the plan cites it with a quoted finding and re-checks only the versions, APIs and limits it states. `research.md` holds only what the report does not answer, and is not written when that is nothing. A stale report is read for leads only.

### Changed
- `plan.md`: Phase 2 names the `_plan-checks.md` sections it writes from ("Runtime", "CI-unrun tests"); Phase 2.5 checks that every Key Design Decisions row with rejected alternatives names its settling source, the user's answer or the autonomous default. The signal table, the research template and the 1.1/1.2 notes are shorter, with the same rules; "verify the external API contracts and limits" now applies to every signal. The file is 22,554 bytes (ceiling lowered from 22,583).
- The plan-gate reads the `/research` report the plan cites (`_independent-gate.md`).
- **For existing projects**: no migration. `update.sh` updates the commands. `.claude/checklists/plan-gate.md` is project-owned: in its `**Inputs**:` line, after `research.md`, add `research-report.md` (or the `research/` report the plan cites). Plans written before 1.44.0 have no `**Spec hash**:` line, so a re-run of `/plan` on them asks the open choices once.
- Template version: 1.43.0 → 1.44.0

## [1.43.0] - 2026-11-23

`/decompose` across several repositories: one intent becomes one tree, with a ticket per repository for each capability, an agreement between the repositories first and a check of the whole flow last.

### Added
- **Parts**: `RELATED_WORKSPACES` in `.claude/project-config.json` lists the repositories one intent can span, as one string of `<role>=<path>` entries separated by `;` (`"backend API=.; web front end=../web-ws; mobile app="`). This workspace is `.`; a repository with two roles is two entries; a workspace not installed yet has an empty path. Only the workspace that runs `/decompose` needs it. `/setup-wizard` asks for it in a new Question 12.
- **`/decompose` with two or more parts** reads `.claude/commands/_decompose-parts.md`:
  - **A look at each part**, at most 10 files per path. The other parts are read from a branch (their `integrationRef`, else `origin/<DEFAULT_BRANCH>`, else the default branch), never from the working tree, and nothing is written there. A wrong entry stops the run before the look.
  - **Which parts the intent touches** decides the run: only this workspace's part is a run as without the list; only another workspace's part stops and names where to run; two or more parts follow the rules below. Under an existing ticket the list is ignored.
  - **The tree**: always an epic, with tickets directly under it. A leaf is one part's piece of one capability, its summary starting with the part's role (`backend API: …`); inside a part, leaves are still never cut by layer.
  - **The agreement leaf**, first when parts pass something to each other: it lists what must be agreed at each boundary, no shapes. It blocks every leaf that uses it and comes first in their `Depends on:`. Its `/research` in the providing part drafts the interface; the owners of the other parts add their side; the agreed text goes into the agreement issue's description by hand. It goes to no `/specify`.
  - **The check of the whole flow**, last: one item per capability, checkable on the shared environment.
  - **Next Steps** by part, with the workspace to run each leaf in; a part whose tracker settings cannot read the keys gets `/research "<its request>"`.
- **`/research` reads what a leaf depends on**, one hop: the issues named in its `Depends on:` section (at most 5, summary and description) go into a new `**Depends on**` report field, outside the request. `/research` and `/specify` treat that field as constraints this work must meet, never as scope.

### Changed
- `/setup-wizard`: Question 12; STEP 3 lists the key. Some repeated text in STEP 1, STEP 3 and Question 8 is shortened so the file stays within its size ceiling; no step, key or default changed.
- `decompose.md`: the leaf text and the Links rule say that `/research` also reads the issues a leaf depends on.
- **For existing projects**: no migration is needed; without `RELATED_WORKSPACES` nothing changes. `update.sh` adds the partial.
  - To use it, add `RELATED_WORKSPACES` to `.claude/project-config.json` in the workspace you run `/decompose` from, or re-run `/setup-wizard`.
  - One Jira project and one Jira site hold the whole tree.
- Template version: 1.42.0 → 1.43.0

## [1.42.0] - 2026-11-20

`/decompose`: a request too large for one feature becomes a tree of tickets, each the size of one feature and ready for `/research`.

### Added
- **`/decompose`** (`.claude/commands/decompose.md`), run by the user. It is not part of the workflow chain and `/conduct` does not run it.
  - **Input**: an intent in words, a GitHub issue (`#42`), or a Jira epic or ticket to build under (`/decompose PROJ-123`). The parent's level comes from its issue type's hierarchy level, not its name; its existing children stay in the tree and are not created again.
  - **A shallow look at the project** (at most 10 files) finds what exists in the areas the intent touches. When nothing exists (Google sign-in in an app with no users), the absence is a finding, and the first slice carries the minimal foundation its path needs; there is no foundation-only slice. A vague intent gets one batched question before any tree. An unfamiliar technology stops the command with a pointer to `/research` on the whole intent.
  - **Slices** are vertical: each changes what a user can observe end to end, the thinnest working path first, each under the size thresholds of one feature (`storage-rules.md` → "Feature Size"). Outside work (another repository, provider console setup, credentials) is a dependency, never a slice. One slice is not a decomposition: the command gives `/research` and saves nothing. Two or three slices are tickets; four or more get an epic.
  - **Two fixed templates**, in English whatever the intent's language: a slice has Context, Outcome (1–3 statements), Out of scope, Depends on and Open questions; a container has Intent, Outcome, Split into and Depends on. You see the current state, the tree and every issue's full text, then accept, change or cancel.
  - **The file** `decompositions/YYYY-MM-DD-<slug>.md` (not committed) holds the intent word for word, the current state, the tree and the issues.
  - **Jira**: after your yes, it creates the issues under their containers and links each dependency with the site's blocking link type. A run that stops part-way records what was created; `/decompose decompositions/<file>.md` creates only the missing issues and links. GitHub and no tracker: the file only.
  - It ends with `/research <key>` (or the slice's text) for each slice, in dependency order.

### Changed
- **`/setup-wizard` Question 11** names `/decompose` among its users, and the Jira answer lists the tools `/decompose` needs: create an issue, list a project's issue types, search issues, create an issue link, list link types.
- **`storage-rules.md`** and **`_writing.md`** list the decomposition file; `CLAUDE.md`'s flow line lists `/decompose` as standalone.
- **For existing projects**: no migration is needed. `update.sh` adds the command.
  - **Jira**: `/decompose` calls write tools (create an issue, create a link) on the Atlassian server; some of them are reached through its `discover` / `executeRead` / `executeWrite` tools. Allow them when prompted, or add them to your permissions.
  - `CLAUDE.md`: when `update.sh` reports a merge conflict in `CLAUDE.md` or finds no baseline for it, it leaves `CLAUDE.md` unchanged; add `/decompose` to the Standalone list of the flow line by hand, as in `.claude/templates/CLAUDE.template.md`.
- Template version: 1.41.0 → 1.42.0

## [1.41.0] - 2026-11-16

Review misses caught at the step that should catch them: the constitution reaches the agents as written, plans ask what happens at runtime, no check is skipped without a line, and Forge's ids stay out of the product.

### Added
- **Plan checks** (`.claude/commands/_plan-checks.md`), read by `/plan` before it writes the plan. The plan gate pastes its sections into the lens prompts word for word, because a lens reads only its own checklist section.
  - **Runtime**: every new plan has a `## Runtime` section when the feature adds or changes a write, background or scheduled work, or an entry point. Server-side work fills a write-path table (every layer that can run a write twice, what the second attempt sees, what delivers a failed delivery again, who learns of a failure without polling) and a time-budget table (the platform limit against the worst case, at a measured or stated scale). A client feature that calls a write answers two questions per call: can the user trigger it twice, and what the user sees when it fails or hangs. A feature with neither says so in one line.
  - **CI-unrun tests**: the plan gate's QA lens checks each criterion's only proof against the CI configuration. A test no CI job runs is a Warning; a project decision that CI runs only some suites is cited, not an exemption. A repository with no CI gets one Note.
- **`/verify` saves its report** to `specs/<KEY|NNN>-name/verification.md` and commits it. Before, it only showed the report.
- **"Checks not run"** in `summary.md`: `/finalize` lists, in words, every review, verify or gate check that did not run or that another agent covered. It reads `review.md`, `verification.md`, the gate reports and the run reports for this.
- **`comment_lint.py`** also catches spec tags in comments (`[spec-007]`), citations by Forge document name (`contracts.md 5.2`, `plan.md#4`) and, in wrapper mode, spec folder paths. In wrapper mode it also scans the product's `.md` files: Forge ids and citations block, ticket keys pass, and a bare `§` is advisory.

### Changed
- **The constitution reaches the agents as written.** The task reviewer reads the whole `constitution.md` and checks the diff against every rule that applies; before, it got the rules the orchestrator picked and paraphrased. The implementers of `/execute-task` and `/fix` read the sections for their layers themselves.
- **The breakdown gate** reads `constitution.md`. A task's Done When that restates a constitution or contract rule cites it; a narrower restatement is a Warning.
- **No check is skipped silently.** `/review`, `/review-pr`, `/verify` and the gates write one line when a check did not run or another agent covered it. A gate lens that runs as `general-purpose` says so in its report.
- **A caveat is a finding**: a condition a gate reviewer attaches to a passing item or to another finding is its own Warning.
- **Performance review**: `/review` passes the plan's Runtime section to the performance agent, and gives code-reviewer the same scale questions when no performance agent is installed. The performance agent also checks independent remote calls made one after another.
- **Commit messages** that `/finalize`, `/fix` and `/refactor` propose for the product repository carry no spec paths or Forge ids in wrapper mode.
- **`/release`** (template repo only) searches every tracked file for older statements of a rule the release changes.
- **Command sizes**: the `execute-task.md`, `fix.md`, `refactor.md` and `plan.md` ceilings are lowered.
- **For existing projects**: no migration is needed. A plan written before the update keeps its form; a new plan for an older spec gets the Runtime section.
  - **Cost**: the task reviewer now reads the whole constitution: about 10 thousand more input tokens per task review for a 39 KB constitution, 37 thousand for a 149 KB one. Most of it is the same prefix in every review of a run.
  - Checklists are copy-if-missing. Copy these edits by hand. A new item goes under the **next free id** of that checklist, not under the id it has in Forge, because projects add their own items to the same sequence. The checks themselves come from Forge's files and run without these items; an item gives the reviewer the id to report under.
    - `breakdown-gate.md` **Inputs**: after "`CLAUDE.md`;" add " `constitution.md` if present;".
    - `breakdown-gate.md`, a new item (Forge's BG-11): "A task's Done When meets the restatement rule pasted into this prompt; a failure there is reported under this id. — field"
    - `plan-gate.md`, Architect lens, a new item (Forge's PG-A14): "The plan's `## Runtime` section meets `_plan-checks.md` → "Runtime" (pasted into this prompt); a failure there is reported under this id. — field"
    - `plan-gate.md`, QA lens, a new item (Forge's PG-Q13): "The tests the plan names as each criterion's proof meet `_plan-checks.md` → "CI-unrun tests" (pasted into this prompt); a failure there is reported under this id. — field"
    - `task-review.md` **TR-27**: "The comments the diff adds pass" becomes "The comments the diff adds, and the lines it adds to product `.md` files (wrapper mode), pass".
  - `CLAUDE.md`: Key Rules item 7 changed (see "Fixed"). When `update.sh` reports a merge conflict in `CLAUDE.md` or finds no baseline for it, it leaves `CLAUDE.md` unchanged. Then replace item 7 by hand with item 7 of `.claude/templates/CLAUDE.template.md`.
- Template version: 1.40.0 → 1.41.0

### Fixed
- **Key Rules item 7** in `CLAUDE.md` said to document every new function. It now matches the 1.38.0 comment rule: a doc comment on exported or public API only when its name and types do not say it all, none on private helpers, constants, fields or constructors. The `/compact` Preserve string, which brought the old rule back after every compaction, carries the new one.

## [1.40.0] - 2026-11-15

Specs, plans and reports a person can read: one set of labels, messages to the user in words, the request and answers in their own file, shared writing rules, and a signal when a spec grows too large. These are the maintainer's decisions of 2026-11-14.

### Added
- **One label set** (`.claude/storage-rules.md` → "Labels"): acceptance criteria (`AC-3`), decisions (`DEC-2`), questions for the user (`Q-1`) and risks (`RISK-1`), numbered the same way in every feature. Decisions and risks are one sequence per feature: the spec starts it and the plan continues it. Task files gain a `**Decisions**:` line.
- **Gate findings** are `CRIT-1`, `WARN-1` and `NOTE-1`, under Critical, Warning and Note (Note replaces Suggestion). The count line is `C<n> W<n> N<n>`.
- **Writing rules** (`.claude/commands/_writing.md`), read by the commands before they write:
  - a document states what holds, not how the run went; each fact is written once; a label in prose carries a few words of what it names;
  - "Specs" and "Plans" say what each section holds;
  - "Tasks": the task carries the names, signatures and values the implementer needs, one change per bullet; Done When states the checks in the criteria's terms; Completion Notes hold deviations and one-line records only;
  - "Reports" covers the research report, `review.md`, the verify report, `summary.md` and gate reports: a finding says what is wrong, where and what to do.
- **Talking to the User** (`CLAUDE.template.md`): words first, a label only in brackets ("exports run nightly (DEC-2)"); constitution sections by name; counts in words ("1 critical, 7 warnings, no notes"); Forge's machine ids stay in files. The HARD GATEs, gate summaries, final reports and the autonomous result block follow it.
- **`history.md`** in the feature directory holds the request when it does not come from the feature's `research-report.md`, each question to the user with the answer word for word, and change requests. It is append-only and written by `/specify` and `/verify`.
- **Size signal** (`.claude/storage-rules.md` → "Feature Size"): a feature spec with more than 20 acceptance criteria, a feature in 3 or more parts that can be delivered separately, a structural spec with more than 15 Affected Areas rows or touching 3 or more layers. The script counts criteria and rows; the agent judges parts and layers.
  - `/research` (before saving) and `/specify` (after the criteria) say which signal fired, with the numbers, and offer ways to split or to keep the spec whole. The user decides; in autonomous mode this is the user gate `scope`.
  - On a split, the spec covers the first part. The other parts are recorded as requests and go back to the user, each to start as its own feature (`follow-ups:` from an autonomous runner).
  - The thresholds are starting values. On real specs from two projects, 5 of 32 structural specs and 64 of 140 feature specs would fire.
- **Scripts**:
  - `spec_lint.py` blocks invented labels in a new spec or plan (B5): a label it defines must be from the label set, a ticket key or a standard name. An unknown label elsewhere is advisory (A4). On 549 real specs and plans with the Format line added, B5 found 4,922 invented labels. Old specs lint as before.
  - `spec_lint.py labels <file>`, which `/plan` runs on its plan before the gate, and `spec_lint.py scope <dir>`, which prints the size signals.
  - `comment_lint.py` C1 always blocks `DEC`, `Q`, `RISK`, `CRIT`, `WARN` and `NOTE` ids in code comments.

### Changed
- **New spec and plan templates** (`**Format**: 2`). The spec's sections, in order: Summary for people, Current State, Prior art, Behaviour and Acceptance Criteria (one group per behaviour, each rule stated once), Affected Areas, Out of Scope, Technical Constraints, Decisions, Open Questions, Risks.
  - The spec states what holds, not who said it. It has no Request section: the request, the answers and the gate findings stay in `research-report.md`, `history.md` and `gates/`.
  - The HARD GATE shows the spec's or plan's Summary. `/finalize` uses the spec's Summary as the overview.
  - An answer given in `/plan` is a decision row in the plan.
- **The request record** (`_intent-check.md`): for a new spec, `/specify`, the intent check of `/verify`, the autonomous runners and the spec gate read the request from `research-report.md` and `history.md`.
- **`verify_citations.py`** reads both the new and the old finding ids.
- **`nested-wait-guard`** knows the result block's new `follow-ups` key; the block has 11 lines.
- **Command sizes**: `specify.md` is back under the 20,000-byte budget; the `plan.md` (22,648) and `execute-task.md` (30,058) ceilings are lowered.
- **For existing projects**: no migration is needed.
  - Old specs, plans and gate files keep their labels, their Request section and their `C-`/`W-`/`S-` findings, and keep working. An existing spec keeps its format when revised. New specs get `**Format**: 2`.
  - Checklists are copy-if-missing. Copy these edits by hand:
    - `spec-gate.md`, `plan-gate.md` and `breakdown-gate.md`, "How to use": "Severity is Critical, Warning or Suggestion" becomes "Severity is Critical, Warning or Note" (in `spec-gate.md` also "Otherwise Warning or Suggestion" → "Otherwise Warning or Note").
    - `spec-gate.md` **Inputs**: after "the `/research` report the spec cites, if any;" add "a `**Format**: 2` spec: `specs/<KEY|NNN>-*/research-report.md` and `history.md`, if present;".
    - `spec-gate.md` **SG-05**: after "recorded in the spec" add " (a `**Format**: 2` spec: the answer in `history.md` under `### Q-N`, and in the spec a `DEC` line, an Out of Scope line or an AC; every Phase 2 or HARD GATE answer in `history.md` is reflected in the spec so)".
    - `spec-gate.md` **SG-26**: before "An exclusion that rests on inferred intent" add "In a `**Format**: 2` spec the request is the feature's `research-report.md` Request block and `history.md`, and the exclusion names what allows it: the request, a `Q-N` answer in `history.md` (a split answer excludes the other parts), or in a spec an autonomous runner wrote, a `DEC-N` line."
  - `CLAUDE.md`: when `update.sh` reports a merge conflict in `CLAUDE.md` or finds no baseline for it, it leaves `CLAUDE.md` unchanged. Then add the "Talking to the User" section by hand, copied from `.claude/templates/CLAUDE.template.md`; several commands refer to it.
- Template version: 1.39.0 → 1.40.0

## [1.39.0] - 2026-11-14

Spec folders are named by ticket and start at research. These are the maintainer's decisions of 2026-11-14.

### Changed
- **Feature directory names** (`.claude/storage-rules.md` → "Feature Directories").
  - With a ticket, the name is `specs/<KEY>-<feature-name>/` (`PROJ-1305-user-report`); without one it is `specs/NNN-<feature-name>/` as before. The spec branch is always `spec/<directory>`.
  - The ticket is the request's match of `ISSUE_KEY_PATTERN`. One feature has exactly one ticket: when a request holds several keys, the command asks which one. In autonomous mode the new point `ticket` returns `blocked (user gate ticket)` with the keys.
  - An existing directory of the same ticket is that feature and is reused. Existing directories keep their names.
- **`<KEY|NNN>`** replaces `NNN` wherever a command, checklist or template means the feature directory or the spec branch: paths, labels, escape ids (`escape <KEY|NNN>/E<n>`) and the memory entry format. Task and bug numbers stay `NNN`.
- **`/research` starts the feature.** Saving the report (autonomous mode: always):
  - creates the directory and the spec branch;
  - writes `specs/<directory>/research-report.md`;
  - commits it alone.

  The next step is `/specify specs/<directory>`. A rerun overwrites the report of a directory that has no `spec.md` yet; in interactive mode it asks first.
- **`/specify`** takes that directory, or its `research-report.md`, checks out its branch and writes `spec.md` there. Without a directory, it names one by the same rule. A `research/YYYY-MM-DD-*.md` report from before 1.39.0 is still accepted.
- **`/conduct`**: the research runner creates the directory and the branch and commits its report. The later runners get that `Feature:` and `Branch:`, and the specify runner gets the directory.
- **Scripts**:
  - `spec_lint.py` B2/B3 take a ticket key before a reference (`PROJ-1301 AC-4`, `PROJ-1301 §3`) as naming another document. An AC id before another, and a standard name such as `UTF-8`, are not tickets.
  - `comment_lint.py` C3 also blocks ticket-named spec branches.
  - The example `fragmentName` in `check-decision-records.py` allows ticket-named directories.
- **Size ceilings** (flagged): `specify.md` 20,147 and `execute-task.md` 30,107 bytes.
- **Existing projects**: no migration is needed.
  - Set `ISSUE_KEY_PATTERN`, for example `PROJ-[0-9]+`, so that ticket-named directories are created.
  - Checklists are copy-if-missing. Their "Origin" line now reads `escape <KEY|NNN>/E<n>`; copying it is optional.
- Template version: 1.38.0 → 1.39.0

## [1.38.0] - 2026-11-14

Fewer and better code comments, `/summarize` folded into `/finalize`, and spec-gate citations that survive the fix round. Each follows a maintainer decision of 2026-11-13/14.

### Added
- **`scripts/forge/comment_lint.py`** — checks the comments a change adds, against its base (the merge base with `integrationRef` by default, `SOURCE_ROOT`-aware like `new-exports.py`). Only comment blocks that hold an added line are judged.
  - **Blocking**:
    - `C1`: an id (`AC-<n>`, a spec or task number, a plan, decision or finding id after its cue word, the project's `ISSUE_KEY_PATTERN`);
    - `C2`: `§`;
    - `C3`: a date next to a provenance word, or a branch name;
    - `C4`: a new doc comment of more than 6 description lines, or a type in a TypeScript doc comment.
  - **Advisory**:
    - `A1`: a doc comment of 3–6 lines;
    - `A2`: a file whose added lines are over 35% comments (provisional);
    - `A3`: history words;
    - `A4`: dependency paths;
    - `A5`: plain blocks over 6 lines;
    - `A6`: an edited old doc comment over the limit;
    - `A7`: unknown ticket-like keys.
  - **Coverage**: lexical and language-neutral, covering C-like, `#`, `--` and markup families, Python docstrings, Go doc blocks, and Vue and Svelte scripts.
  - **`stats`**: prints the measures for validating the change.
  - **Measured on a 1.36 delivery**: in PROJ-1302, 40% of the added source lines were comments; the script reported 82 blocking lines (62 ids, 17 `§`, 3 long docs).
- **TR-28** (`task-review.md`): the judgement part of the comment rule (restating comments, doc comments on private code, 3–6-line docs that state no invariant, phase ids). It is a Suggestion.
- **Reviewed spec snapshots**: `spec_lint.py hash --record` keeps `gates/spec.reviewed-<first 12 hex of the spec hash>.md`. `verify_citations.py report` checks a citation of the gate's own spec against them when it fails against the current spec. In 6 of 7 trial runs, the fix round had moved quoted spec lines and left 12–37 false citation failures; runners worked around them three different ways.

### Changed
- **One comment rule** in `/execute-task` rule 6, every implementing agent template, the code-reviewer, TR-27/TR-28 and `constitution.template.md` §6.4:
  - a doc comment goes only on exported or public API whose name and types do not say it all, in 1–2 lines (about 6 for a contract or invariant);
  - JavaScript keeps typed `@param`/`@returns`, and TypeScript JSDoc carries no types;
  - there is none on private helpers, constants, fields or constructors;
  - inline comments only for a why, an invariant, a non-obvious decision or a keep-in-step file;
  - a comment never carries ids, `§`, history, dates, branches, runbooks or dependency internals.
  - **Why**: in features delivered on 1.36 and older, 45% of added source lines were comments (14% in the existing code), and two PR reviews asked to cut them.
- **TR-27 is blocking**: each `C` line of `comment_lint.py` is a Critical of the task review, which re-runs the reviewer after the repair.
  - A line the reviewer finds a false positive is recorded in the task's Completion Notes as `false positive: <reason>`.
  - The script is reviewer input 8 of `/execute-task`, and step 5 of `/review` PHASE 4.6 runs it over the whole feature.
- **The tech-writer no longer writes source comments.** `/finalize`, `/refresh-docs`, `/fix` and `/refactor` only correct a doc comment the change made wrong. The implementer writes the comments, and the reviewer checks them.
- **`/summarize` is Phase 1.4 of `/finalize`.** It writes `summary.md` in the same format before the squash, and a rerun skips an unchanged commit.
  - `summarize.md` is now a stub pointing to `/finalize`, because `update.sh` cannot delete a template file.
  - `/conduct` drops its `summarize` phase; the closing runner writes the summary on `MODEL_DO`.
  - `/finalize` no longer warns about or stops on a missing `summary.md`.
- **`execute-task.md` size ceiling** rises to 30,065 bytes (flagged): the implementer's comment rule is kept whole rather than cut.
- **Existing projects**:
  - Checklists are copy-if-missing. Copy by hand TR-27 (reworded) and the new TR-28 into `.claude/checklists/task-review.md`.
  - Generated agents take the comment lines through the three-way merge.
  - A project constitution is project-owned. Its "All new public functions must have a brief inline description" lines, and any JSDoc lines in `project-config.json` `TYPE_SAFETY_RULES`, keep forcing doc comments until the project rewords them.
  - Set `ISSUE_KEY_PATTERN` (for example `PROJ-[0-9]+`) so that `C1` blocks ticket ids.
- Template version: 1.37.1 → 1.38.0

## [1.37.1] - 2026-11-13

Mechanical checks in the spec-gate, on top of 1.37.0. The plan-gate, the breakdown-gate, models, waves and Explore settings (read-only searches as Explore on Haiku) are as in 1.37.0. Chosen over two candidates after field trials on two tickets of one client, each spec phase run up to the HARD GATE by `/conduct` in fresh copies of the project:
- **PROJ-1305** (spec scored out of 45, mean of two blind scorers): this release 42.0, 1.36.0 41.5; spec-phase cost $12.55 against $15.85.
- **PROJ-1308** (another repository and stack): this release 42.5, the 1.36.0 control pair 43.0 (the gap is within scorer noise); cost $10.84 against $14.47 and $21.16.
- Not taken: a research coverage procedure (call ledger and closure check) doubled research recall on PROJ-1305 and showed no gain on PROJ-1308, gave no better spec on either, and cost more; running research on Sonnet gave no gain.

### Added
- **SG-27 identifier identity** (`spec-gate.md`) — an identifier from the request or a token that drives both an access or scope decision and a data address (path, key, query) must be the same value on both uses, traced through every validator, normaliser, path builder and DAO including callees; a normalisation on one side only is Critical. The spec-gate reviewer reads validation, normalisation and path-building code whole, not by line window
- **`scripts/forge/verify_citations.py`** — every spec-gate finding carries a `path:line` citation with the verbatim quote; the script checks that the file exists inside the project, the lines are in range and the quote is a whitespace-normalised substring of them (`report` mode on the gate report, `spec` mode on the spec's own citations). A failure goes back once to the reviewer; one that still fails is `unverified` and not acted on. Writes `gates/spec-gate.citations.txt` and `gates/spec.citations.txt`
- **Severity floor** — a finding about authorisation, access scope, path or key construction, or personal data is at least Warning (`[security-floor]`); it may be recorded, deferred or rejected only with a disposition that quotes the cited code, checked by the same script
- **`scripts/forge/spec_lint.py`** — `lint`: blocking duplicate or gapped AC ids, AC definitions off the template, dangling AC and § references, an unclosed code fence; advisory one noun with two numbers, vague non-functional words without a number and unit or a named standard, `file:line` evidence shape (ported from 2.0's spec checks). Runs before the reviewer and after every fix round; the blocking findings are fixed, the rest go to the HARD GATE (`gates/spec-lint.txt`). A § reference to another document names it (`contract §13`)
- **Spec hash** — `spec_lint.py hash` records the SHA-256 of the spec as last reviewed in the gate report (`**Spec hash**:`, the `**Status**:` and self-approval lines excluded), lists fixes made after it (`**Unreviewed changes**:`), and `--check` states at the HARD GATE and in `/plan`'s prerequisites whether the spec changed after its last review (`gates/spec-hash.txt`)
- **`scripts/forge/spec_paths.py`** — the reviewer's "files to verify": every repository path the spec cites plus the `/specify` run report's `## Sources read`, the author's notes on validation and normalisation, and a security focus paragraph (`gates/reviewer-inputs.txt`)
- Every spec-gate disposition ends with the mechanism that produced or blocked it (`[reviewer]`, `[re-check]`, `[spec-lint]`, `[verify-citations]`); a conductor runner commits every `gates/*` file it wrote

### Changed
- `_independent-gate.md` → new section "Spec-gate checks"; spec-gate reviewer prompt: findings as `### <id>` headings, the citation syntax, `Correct citations only`
- **Existing projects**: checklists are copy-if-missing — copy by hand into `.claude/checklists/spec-gate.md` SG-27, the new "How to use" bullet (severity floor and citations) and the new `**Inputs**:` line
- **An `unverified` Critical stays open** (`_independent-gate.md` → "Spec-gate checks" step 3, `_autonomous-mode.md`) — a Critical whose citation still fails after the correction round keeps its severity and goes to the HARD GATE as an open Critical; autonomous mode no longer self-approves over it (STOP 6). Unverified Warnings and Suggestions are not open, as before
- Template version: 1.37.0 → 1.37.1

### Fixed
- **`update.sh` joined two `.gitignore` lines** — the `union_lines` merge appended template lines to a project `.gitignore` without a final newline, so its last line and the first added line became one pattern (`*.tmp.claude/session-state.md`) and neither worked; the next update added the line again. The merge now adds the missing newline first. **Existing projects** updated by an earlier version: look for a joined line at the end of `.gitignore` and split it
- **`model-prices.json`** — Sonnet 5.5 cache reads were priced at $0.20/M instead of $0.10/M, so `spec-cost.py` overstated every Sonnet 5.5 phase; Fable 5.2 ($8/$40) and the Mythos ids had no row and showed `cost unknown`. All rows checked on 2026-11-13; Opus 4.7 and 4.6 keep their 2026-11-08 rates

## [1.37.0] - 2026-11-12

### Added
- **Spec-gate and plan-gate in their own `/conduct` runner** — the `/specify` and `/plan` runners stop at their gate step and leave `## Sources read` and `## HARD GATE notes` in their run report; a fresh `spec-gate` / `plan-gate` runner runs the gate, applies the fixes and self-approves. The large authoring context no longer waits idle on the reviewers while its 5-minute cache expires. A gate that is off skips the phase (the HARD GATE stays interactive). Interactive `/specify` and `/plan` are unchanged; the breakdown-gate stays inside `/breakdown`
- **Two model switches, on by default** — optional keys in `.claude/project-config.json`; a missing key means the default
  - `MODEL_LIGHT` (missing = `haiku`) runs the `/conduct` wave runner, which only orchestrates; a relaunch after `failed` or `blocked` runs on `MODEL_DO`. Implementing agents and reviewers keep their models. Off: set it to the `MODEL_DO` value
  - `MODEL_ARCHITECT_LENS` (missing = the `MODEL_DO` value) runs the plan-gate architect lens; the security and QA lenses keep their models. Off: set it to the `MODEL_THINK` value
- **Reading budget and a smaller conductor** — runners read each file once and only the part they need, and send long Bash output to a file read with `tail` or `grep`. The conductor only conducts, is best run on Sonnet (recommended in PHASE 0), and stops at a phase boundary above ~250k tokens, so a 1M-token window no longer grows to the guard's 85 % stop
- **Agent `tools:` lists** — every agent template has one; measured: a haiku probe's first-call prompt fell from 16.5k to 7.6k tokens. Each list has Read, Edit, Write, Bash, Agent and context7, except the code-reviewer (no Edit) and the tech-writer (no context7); the four browser agents add ToolSearch and chrome-devtools. The lists leave out Glob, Grep, WebFetch, WebSearch and MCP servers other than context7 and chrome-devtools (a Figma server, for example): a project that needs one adds it to the agent's `tools:` line. Body lines that named Grep, Glob or TaskCreate now use Bash, and the design-auditor works from the screenshot or spec it is given. A list applies only when the agent is launched by its type (`/execute-task` implementing agents and the per-task code-reviewer, the plan-gate lenses, `/verify`'s ac-verifier); a command that reads `.claude/agents/<name>.md` into a general-purpose prompt (`/review`, `/review-pr`, `/audit`, the tech-writer in `/finalize`, `/fix`, `/refactor` and `/refresh-docs`) keeps the full tool set
- **Comment rule and TR-27** — a 1–2 line doc comment on exported or public API only; inline comments only for a why, an invariant, a non-obvious decision or a file that must stay in step; no spec, AC, task or phase ids in source (test titles keep theirs). Replaces the doc comment on every new public symbol in `/execute-task` and the agent templates. Task-review item TR-27 records a miss as a Suggestion

### Changed
- **Quieter gates** — reviewers report Critical, Warning and Suggestion only, nothing for an item that passes; the plan-gate merges the same finding from different lenses; a Critical re-check runs in a fresh reviewer that reads only the findings it re-checks; a re-run after HARD GATE changes reports Warning and above. PG-A08: a missed reuse is Critical only when it changes behaviour or duplicates a `canonicalSources` concept, otherwise a Warning
- **Stricter AC rules**
  - breakdown-gate: a task that omits or contradicts an AC's wording or a contract behaviour is fixed, never deferred
  - A gate fix may not turn an AC into an untested exception (manual, Out of Scope, accepted without a test); a finding only such a fix would close goes to the HARD GATE as an open Critical
  - TL-01: one mutant per count clause (exactly N, at most N, all, none). TR-21: the report names the search run per new export and its hits, or the item counts as not checked
  - Intent check: work the request assigns to another ticket is BROADER, never DIRECT
- **Cheaper models for mechanical work** — read-only searches run as Explore on haiku; `/summarize` is its own `/conduct` phase on haiku; `/finalize` runs the tech-writer on haiku, on sonnet when the feature changes an ADR, a contract document or `docs/architecture.md`; the breakdown-gate reviewer runs on sonnet; `_agent-assignment.md` sends shared utilities, type definitions and unclear files to the layer's specialist instead of the architect
- **Autonomous task review fixes every Warning at its task** (`/execute-task`, `/fix`) — "Address now", not only when cheap, in one repair run after the Critical repair is re-reviewed and committed; a Warning repair whose checks fail is reverted and recorded, not a STOP
- **Existing projects**: checklists (`.claude/checklists/*`) are copy-if-missing and project-owned — copy by hand TR-27 and TR-21 (`task-review.md`), TL-01 (`test-lens.md`), PG-A08 (`plan-gate.md`), the `**Runs**` line of `breakdown-gate.md`, and the severity line under "How to use" of the spec-, plan- and breakdown-gate checklists. Generated agents (`.claude/agents/*`) take the `tools:` lines and the other template changes, and `CLAUDE.md` the Independent Gates line of `CLAUDE.template.md`, through the three-way merge; a file without a baseline or with a merge conflict stays unchanged — copy an agent's `tools:` line from `.claude/templates/agents/<name>.template.md`, or that line from `.claude/templates/CLAUDE.template.md`, by hand
- Template version: 1.36.0 → 1.37.0

## [1.36.0] - 2026-11-10

### Added
- **Intent check in `/verify`** (Phase 3.5, `.claude/commands/_intent-check.md`) — every other review grades a feature against its own spec, so a spec that narrows the request (a path the change also had to cover, moved to Out of Scope or pinned to the old behaviour by an AC) passes them all. A fresh auditor, on a different model where possible, now sees only the user's verbatim request, the code diff and the code — never the spec — and lists the surfaces the request describes that the change leaves as before (`DIRECT`) apart from those only a wider reading reaches (`BROADER`, reported as Info)
  - Each DIRECT surface is a question to the user: include (a Critical issue, verdict NEEDS WORK; a large one goes back to `/specify`) or exclude. Both answers are appended verbatim to the spec, so a re-run does not ask again; only the user's answer closes a surface, never the spec's Out of Scope, the plan or a test
  - Autonomous mode: unanswered DIRECT surfaces are STOP 1 — the spec is parked with the questions, and `/conduct specs/NNN-*` resumes `/verify` with the user's answers
  - Validated before shipping on a frozen brownfield benchmark: the auditor named the path the change missed in all failing runs (10/10) and nothing in the passing control (2/2), then again 4/4 with the shipped prompt
- **`/specify` keeps the request verbatim** — new spec section `## Request (verbatim)`: the arguments (or the description given when there were none), the request part of a named research report, the Phase 2 questions and answers, and scope changes asked at the HARD GATE; never paraphrased, not edited after approval except by the intent check's recorded answers. Specs written before 1.36.0 skip the intent check with one line in the report
- **`/research` keeps the request verbatim** — the report header gets a `**Request (verbatim)**` block: the user's words exactly (or the roadmap row in autonomous mode) and, when the request names a tracker issue that research reads, the issue's title and description, every line quoted. The next step is `/specify research/<file>.md` (or the request verbatim when the report is not saved), never a refined description: a paraphrase handed to `/specify` would otherwise be recorded as the user's request. `/specify` accepts a report path as its argument and copies the block into the spec; saving is recommended when an issue was read
- **Checklist item SG-26** (spec-gate): an exclusion in the spec (Out of Scope, a "not modified" list, an AC that keeps existing behaviour on a path the change reaches) quotes the request or a recorded user answer; one resting on inferred intent is a Warning. **Existing projects**: checklists are copy-if-missing and project-owned — copy SG-26 from `.claude/checklists/spec-gate.md` by hand

### Changed
- `/verify` scope-creep check: files changed to cover a surface the user included are in scope
- `/conduct`: Runner Outcomes handles `blocked (intent: <n> questions)`; a resumed `/verify` runner's Inputs carry each question with the user's answer
- Template version: 1.35.1 → 1.36.0

## [1.35.1] - 2026-11-10

### Fixed
- **Shared partials showed up as commands** — the seven `_`-prefixed files in `.claude/commands/` were listed in the `/` menu and in the model's skill listing, and sessions in the field invoked `_recovery` and `_agent-assignment` through the Skill tool with no calling command. Each partial now has `disable-model-invocation: true` and `user-invocable: false`: hidden from both, still read by path as before (paths unchanged). `/onboard` passes `_tech-writer-onboarding.md` to the tech-writer without its frontmatter

### Changed
- Template version: 1.35.0 → 1.35.1

## [1.35.0] - 2026-11-09

### Added
- **Checklist items from escapes in shipped specs** (field use): PG-A13 (a plan that adds a shared helper, config block or dependency lists every existing file that must change with it: guard and lint allow lists, the dependency manifest, config constraints an intermediate state breaks), PG-Q12 (an AC's probe sits in a suite that the AC's named command actually runs), SG-25 (a spec that fences edits of existing tests names the follow-on edits its own decisions force). **Existing projects**: checklists are copy-if-missing and project-owned, so `update.sh` does not change them — copy the new and amended items from `.claude/checklists/` by hand

### Changed
- Checklist amendments: TR-19 also covers tests that compare an edited text with a copy elsewhere, docs-only tasks included; TL-09 makes pins and snapshots fix the clock and any date or random default that reaches them; TL-17 no longer calls such a fixed clock or seed a workaround; TL-13 says a case seen failing because a read did not wait is fixed, never rerun until it passes
- `/conduct` reference prompts: `Branch:` names the default branch for `research` and for a `/specify` that creates the spec branch
- Template version: 1.34.0 → 1.35.0

### Fixed
- **`spec-cost.py` counted worktree runners under the wrong branch** — a runner in a sibling worktree is recorded under the main tree's `gitBranch`, so `--branch <spec>` could show 0 runs for a spec that had many (one real spec: 0 → 1775 calls, totals unchanged). A subagent call now belongs to the `Branch:` field of its depth-1 run's prompt, falling back to the line's `gitBranch`; a field naming the integration branch, `HEAD`, `N/A` or an implausible name is ignored. A trailing `-r<n>` (re-pushed pull request branch) is stripped from every branch name, so a spec's re-push runs count with it
- **`gate.sh` ran dash-suffixed scripts as light** — `npm run test-unit`, `test-integration` or `build-prod` took no heavy slot because only `:` or a space could follow `build` / `test` in the default heavy pattern; a `-<suffix>` now counts like `:<suffix>`, and `emulators:exec` / `emulators:start` are heavy. `FORGE_GATE_HEAVY_RE` still replaces the whole pattern

## [1.34.0] - 2026-11-09

### Added
- **`gate.sh <name> [-C <dir>] -- <command>`** — runs a check inside `<dir>`, relative to the project root (never to the session's current directory), so a wrapper project runs checks in its source repo; the timing line records the run directory. An empty `-C` and gate names starting with `-` are usage errors
- **`FORGE_GATE_SLOT_DIR`** — shares the heavy-run slots across clones or projects on one machine (default unchanged: `<git-common-dir>/forge-gate-slots`)
- **`/finalize` Phase 3.5 "Close Session State"** — after the squash, `.claude/session-state.md` is overwritten with a "no active feature" snapshot built only from facts read in the run (commit hashes, push state, the feature's open follow-ups), so later sessions no longer read the finished feature's last task as current work; autonomous runners skip it; `/fix` and `/refactor` keep its "Open Follow-ups"
- **`/review-pr`: `<HEAD>` in `PR_HEAD_REF`** — for a host without PR refs, the head branch name from the view output (`refs/heads/<HEAD>`, same-repository PRs only). The name is PR-author text: used only when it matches `^[A-Za-z0-9._/-]+$` and passes `git check-ref-format`, single-quoted; otherwise the review is diff-only. A short head hash must have at least 7 hex characters
- **`update.sh` reports project-local copies of Forge components** — a `settings.json` hook whose script has the basename of a `.claude/hooks/forge/` file, or `scripts/<x>` next to `scripts/forge/<x>`, prints a `DUPLICATE` line in the plan. Report only, nothing is removed
- **`DELIVERY_GATES=all`** — every interactive point except `context` stays interactive in autonomous mode; the wizard offers **All**

### Changed
- `/setup-wizard` Question 11: command credentials (API tokens) live only in the environment, never in `project-config.json`
- Template version: 1.33.0 → 1.34.0

## [1.33.0] - 2026-11-09

### Added
- **Nested-wait guard** (`.claude/hooks/forge/nested-wait-guard.py`, PreToolUse on `SubagentHandback`, active only with `DELIVERY_MODE: autonomous` or `FORGE_NESTED_WAIT_GUARD=1`; `=0` forces it off) — replays the calling runner's transcript and refuses its hand-back while an agent it launched or a background shell it started has no final completion notification. Text rules alone did not stop early hand-backs in field use; the first live run gave one correct refusal, after which the runner waited and returned with all its nested agents completed
  - Allowed anyway: a real STOP (`status: blocked`, a STOP number, `nested: pending <ids>`), the loop guard (5 refusals with no news about the runner's own work), fail open on any internal error; every allow and deny is logged to `<git-common-dir>/forge/nested-wait-guard.log`
  - A `TaskStop` that fails because the task is already gone ends the item, so a vanished agent never traps its runner
- `scripts/forge/nested-pending.py` — the conductor-side check: a runner's pending nested work, recursive into the agents it launched; `wave-preflight.py --runner <agent-id|transcript>` makes it part of the pre-wave check
- `check-task-evidence.py` — each newly Complete task file's `**Status**:` must agree with `tasks/README.md` (both directions; `Complete (remark)` accepted)

### Changed
- **Constitution template §3.6 DRY states the extraction threshold in full**: a business rule or derived figure gets one definition from its second consumer; repeated structure with the same purpose is extracted at its third copy; code with different purposes stays separate at any count; nothing is extracted for the future. Replaces "wait for the third", which contradicted the third-copy trigger and the canonical sources registry. `/refactor` and the CLAUDE template name both thresholds. **Existing projects**: `constitution.md` is project-owned and is not updated — copy the new DRY bullets from `.claude/templates/constitution.template.md` §3.6 by hand
- **CLAUDE template slimmed** (19,984 → about 11,500 bytes, loaded in every context): "Workflow Commands" is the flow line plus a pointer to `.claude/commands/`, "Artifact Storage" one line plus `.claude/storage-rules.md`. Reaches installs through the three-way merge; a project that edited inside those sections gets a merge-conflict warning and keeps its `CLAUDE.md`
- Runner rule "Wait for nested agents": never hand back while one runs; ending the turn without a hand-back is how a runner waits. `/conduct` Phase 0 confirms both guards are registered; the Pre-Wave Check reads the guard log and has a recorded waiver for pending work confirmed gone
- `storage-rules.md`: `tasks/README.md` listed
- Template version: 1.32.0 → 1.33.0

## [1.32.0] - 2026-11-08

### Added
- **`/review-pr <PR number | PR URL | issue key>`** — strict review of a pull request that never went through the spec cycle (no spec, no per-task review): code-reviewer (constitution, architecture, a search of the whole repository for existing patterns; a divergent new pattern is at least a Warning), security-reviewer, performance-analyst and qa-engineer in parallel, the linked issue as acceptance criteria, verdict APPROVE / APPROVE WITH WARNINGS / REQUEST CHANGES / BLOCK in chat. Read-only, not part of any workflow chain, not run by `/conduct`
  - The code host is set by the developer: `PR_VIEW_COMMAND`, `PR_DIFF_COMMAND`, `PR_SEARCH_COMMAND`, `PR_HEAD_REF` (commands with `<N>` / `<KEY>` placeholders; GitHub `gh` and GitLab `glab` presets) and `PR_REMOTE` (fork workflows)
  - The PR head is fetched into `refs/forge/review-pr/<N>` and read with `git show`, never from the working tree; the refs are deleted before the command ends; the report names the head commit it reviewed
  - The issue tracker is set by the developer: `ISSUE_TRACKER` `jira` (through the MCP server named in `JIRA_MCP_SERVER`, site in `JIRA_SITE`) | `github` | `none`, `ISSUE_KEY_PATTERN`; key candidates are tried in order and only a key the tracker knows counts (`SHA-256` is skipped)
- `/setup-wizard` Question 11 (pull request commands, PR remote, issue tracker); skipped keys are written as `""`

### Changed
- `/research` reads an issue its topic (or the conductor's Inputs) names through the same tracker keys and records it in the report header (`**Issue**`); it never searches for one
- CLAUDE template and README: the `/review-pr` command
- Template version: 1.31.0 → 1.32.0

## [1.31.0] - 2026-11-08

### Added
- **Opt-in autonomous delivery** (`DELIVERY_MODE: autonomous` in `.claude/project-config.json`; interactive stays the default and is unchanged) — `/conduct` runs the spec cycle from the main session, one subagent per phase (research, specify, plan, breakdown, one runner per wave, review, verify, `/fix` per bug, closing), with the model tier and effort chosen per phase. The main session reads only result blocks and keeps a local ledger (`.claude/delivery-status.md`: current spec, parked specs with their resume command, completed specs with quality, timing, cost and context Δ)
- **`_autonomous-mode.md`** — the rules for conductor runners: one row per interactive point of the workflow (17 points), self-approval of a HARD GATE only after its independent gate ran with no open Critical (a gate that is off keeps the HARD GATE interactive; a rejected Critical stays open unless the reviewer accepts it), sources of truth, decisions, STOP conditions 1–8, what every runner follows (wait for nested agents, no sleep polling, checks through `gate.sh`, explicit-path staging, run reports in `specs/NNN-*/runs/`), the result block, and pull requests. `DELIVERY_GATES` keeps chosen points interactive. A command the user runs by hand stays interactive in every mode
- **Park and continue, roadmap, merge modes** — a blocker confined to one spec parks it and the conductor continues with the next eligible `ROADMAP_FILE` item; `MERGE_MODE` `local` (the user merges) or `pr` (the closing runner pushes the spec branch and opens a pull request; a red CI run gets a `/fix` and a superseding `-r<n>` pull request). Only the user merges
- **Push guard** (`.claude/hooks/forge/push-guard.py`, PreToolUse, active only in autonomous mode) — G1 pushes only to `PUSH_REMOTE`, by name, to a `PUSH_BRANCH_PREFIXES` branch, never the default branch; G2 no force push; G3 no tags or mirror pushes; G4 no remote branch deletion; G5 no `gh pr merge`, `gh api` writes, settings, secret or workflow-dispatch writes; G6 no credential or token reads; G7 no git config that re-routes pushes or hooks. Parses nested shells, wrappers, heredocs and `git -C`; fails open on its own errors
- **`scripts/forge/wave-preflight.py`** — the conductor's check before a writing runner starts in a tree another runner used: tree clean, no crash marker, no git operation in progress, expected HEAD, stale `sleep` / `until` waits reported
- **`scripts/forge/spec-cost.py`** + `model-prices.json` — tokens, cost and wall time per spec, branch and phase from the project's transcripts (worktrees included); phases come from the conductor's reference prompts and the gate reviewers' first lines; a lower bound (assistant responses only); unknown models are reported as unpriced
- `/setup-wizard` Question 10 (delivery mode, kept-interactive points, merge mode, roadmap file)

### Changed
- Every interactive point of `/specify`, `/plan`, `/breakdown`, `/execute-task`, `/fix`, `/verify`, `/finalize`, `/research`, `_multi-task-continuation.md` and `_recovery.md` names its autonomous behaviour in one line; the interactive text is unchanged
- CLAUDE template: "Delivery Mode" and the `/conduct` command; storage-rules: `runs/`, the conductor's ledger
- Template version: 1.30.0 → 1.31.0

## [1.30.0] - 2026-11-07

### Added
- **Independent gates before each HARD GATE** (`_independent-gate.md`) — an artifact the next command consumes is reviewed by a fresh agent (a different model where possible) that works adversarially to a checklist: spec-gate in `/specify`, plan-gate with architect, security and qa lenses in parallel in `/plan`, breakdown-gate in `/breakdown`. Reports in `specs/NNN-*/gates/`; one fix loop on Criticals; the counts and any open Critical are shown at the HARD GATE, where the user decides. Structural specs run the architect lens only (plus security when access control is touched) and no breakdown-gate
- **Gate checklists** (`.claude/checklists/`, copy-if-missing, project-owned) — spec-gate 24, plan-gate 35, breakdown-gate 10, task-review 25, test-lens 25 items: seeds plus stack-neutral lessons from field use. `**Gate**: on | off` switches a gate (a deleted checklist is restored on update)
- **Test lens** — the per-task code review gets `task-review.md` and `test-lens.md`, `/review`'s qa assessment `test-lens.md`: would each new or changed test fail if the feature were broken?
- **Escape analysis** (`/finalize` Phase 1.5) — every defect of the feature goes to `specs/NNN-*/escapes.md` with the gate that should have caught it and a `quality:` line; each escaped defect adds one generic check to that gate's checklist
- **Project binding `.claude/quality-profile.json`** — the per-project values of the structural-quality mechanisms (search scopes, ratchets, layers, canonical sources registry, export patterns, hub files, audit gate). `/setup-wizard` creates it (`quality_profile.py init`), `/constitute` and `/onboard` fill it; a key left empty runs its step by hand. Projects updated from older versions without the file behave as if every key were unset
- **Quality scripts** in `scripts/forge/` (Python 3.9+, stdlib only): `quality_profile.py` (validate, consumers, init, scopes), `ratchet.py` (counts against a baseline; copies), `count-tools.py`, `audit-gate.py`, `hub-files.py`, `new-exports.py`, `check-canonical-sources.py`, `check-enforcement-map.py`, `check-task-evidence.py`, `check-decision-records.py`. Wrapper mode: product-code checks run in the Source Root repository
- **Audit gate** (on by default) — after every 3 finished feature specs an audit is due; `/specify` runs `audit-gate.py start-line` and, when the gate is closed, the user runs `/audit` or starts anyway with a recorded reason. Blocking themes come from the project's issue tracker through a profile command (default `gh issue list`); without a tracker the triage table is the record and themes are named by id (`T1`)
- **`/audit` structural lens** — `--since-last` cadence mode, ratchet measurements, concept inventory, derivations, variation points, placement, themes with status (fixed / shrinking / unchanged / grown) and a machine check each, a `## Theme triage` table checked by `audit-gate.py triage-check`, and an audit learning step into the gate checklists
- **Reuse chain** — `/research` "Reuse or Extend" with `Investigated at`; `/specify` Phase 1.5 Prior Art and spec type `feature | structural` with invariant ACs; `/plan` 1.4–1.6 (Migration for structural specs, Reuse Map, responsibilities and seams, Copies and Hubs with a seam task before a third copy, open audit themes touched); `/breakdown` `**Reuse**:` task field; `/execute-task` Reuse check per new export plus the reviewer's New exports and Copies inputs; `/fix` Class Sweep
- **`/review` Adoption Check and Structural Check** — shared sources actually consumed; ratchet growth is Critical; third copies and undecided hub edits are reported
- **Installer tests** extended (checklists, scripts, binding on install and update) and `tests/scripts/forge/` (251 tests)

### Changed
- `/finalize`: Phase 1.6 structural hand-off (lowers reduced ratchet baselines, lists seam-first follow-ups), task evidence check before the squash, `summary.md` required when the audit gate is on
- `/verify` proves structural specs by commands; `git commit -q` in `/fix`, `/refactor`, `/finalize`
- CLAUDE template: "Independent Gates" (with the usefulness rule), "Structural Checks", reading budget rule; storage-rules: `gates/`, `escapes.md`, Checklist Rules, the task `**Reuse**:` field
- Template version: 1.29.0 → 1.30.0

## [1.29.0] - 2026-11-07

### Added
- **Template checksums and local-edit backups** — `.claude/template-checksums` records the sha256 of every template-owned file. `update.sh` now classifies each file as ADD / UPDATE / UNCHANGED / LOCAL / UNKNOWN; a locally edited file (and, on the first update of a pre-1.29 install, any file that differs) is copied to `.claude/.update-backup/<from>-to-<to>-<timestamp>/` before it is overwritten. Regenerate with `./update.sh --write-checksums` (last step of `/release`)
- **Forge-owned namespaces** — Forge ships scripts only under `scripts/forge/` and hooks only under `.claude/hooks/forge/`. The rest of `scripts/` and `.claude/hooks/` belongs to the project and is never overwritten (previously the manifest claimed all of `scripts/**`)
- **Forge hook fragment** — `.claude/hooks/forge/settings-hooks.json` holds Forge's hook entries; `update.sh` replaces only the entries that point into `.claude/hooks/forge/` in the project's `settings.json` (project hooks, including prompt/agent/http hooks in a shared matcher group, stay), `/setup-wizard` does the first merge
- **`scripts/forge/gate.sh`** — runs a check with the full output in `.claude/.gate-logs/<name>.log` and prints only `<name>=<exit>` plus a few summary or error lines; heavy runs (builds, test suites) share machine-wide slots across worktrees and run at lower CPU priority. `/execute-task`, `/fix`, `/refactor`, `/verify` and the batch gate use it
- **Context guard hook** — `.claude/hooks/forge/context-guard.py` (PostToolUse) asks to wind down at 75 % and to stop at a safe point at 85 % of the context window. `/setup-wizard` asks for the window (200k / 1M) and writes `FORGE_CONTEXT_WINDOW`
- **Task waves** — `/breakdown` groups tasks into waves of 2–4 (new wave at a fan-in, after a large task, after 4 tasks, before a review checkpoint) and lists them in `tasks/README.md`; `/execute-task W2` runs one
- **Batch gate** — in a batch (range, wave, list, `all`) each task keeps type check, lint and affected tests; the full build and full test suite run once at every wave boundary, with the 3-attempt self-repair. A final failure puts the covered tasks back to In Progress; a context-guard stop defers the gate (`Batch gate pending:` in session-state)
- **AC-titled tests, tests first** — tests that prove an AC start their title with the AC id and spec tag (`AC-3 [spec-007]: …`); `ac-verifier` runs those tests first and drives the browser or API only for what they do not cover
- **Memory Entry Rules** (`storage-rules.md`) — dated entries, tool versions on tool-bound entries, rewrite in place instead of "Correction:" entries, no standing rules in memory, 25 KB budget reported by the appending command
- **Pre-scaffolding token** — greenfield: one token marks every text that describes something not yet scaffolded (commands, planned paths, structure); `/finalize` Phase 2.5 replaces what the feature created
- **Agent `effort:` frontmatter** — `high` for the Think tier, `medium` for the others
- **Installer tests** — `tests/installer/test_install_update.sh`, `tests/scripts/test_gate.sh`, `tests/hooks/test_context_guard.py` (template repo only)

### Changed
- **Review effort follows severity** (`/execute-task`, `/fix`, `/refactor`) — Critical findings are re-reviewed once after the fix; a Warning-only fix is confirmed by the checks; Suggestions are recorded; repair agents run one effort level higher; findings that would reword `CLAUDE.md`, agents or `project-config.json` go to the user
- **Consolidation exception to the minimal-change rules** (CLAUDE.md Always 3/11, Never 5; `/execute-task`, `/fix`, backend agent) — a copy of the logic a change touches is reused or extracted, never extended
- **Reuse rules in agent templates** — "Reuse check" with a one-line report per new export (architect, frontend, mobile, backend, db, api-designer); "reuse, never copy logic" wording for devops and qa; code-reviewer treats a semantic duplicate as Critical; qa-engineer test-strength rule
- **Resume agents before restarting them** (CLAUDE.md Always 16) — an agent that died on an API error is resumed with `SendMessage` first
- **Build caches bypassed** in gate runs after changes to shared code (`--force`, `--skip-nx-cache`, `--rerun-tasks`)
- **Bug numbers across worktrees** (`/report-bug`, `/verify`) — the next number is taken from every `git worktree list` tree, so parallel worktrees no longer collide on merge
- **Arguments** — `/breakdown` accepts the feature directory, `spec.md` or `plan.md`; `/verify`, `/review`, `/summarize`, `/finalize` accept the feature directory
- **Agent assignment** — tests go with the agent and task of the code under test; projects can add isolated-directory rows
- **Commit attribution opt-out** also writes `"attribution": {"commit": "", "pr": "", "sessionUrl": false}` to `settings.json`, so Claude Code's own trailers no longer contradict the CLAUDE.md rule
- `devops-engineer` uses `{{DEFAULT_BRANCH}}`; `update.sh` adds the key to older project configs
- `storage-rules.md` moved from `.claude/templates/` to `.claude/storage-rules.md` and is template-owned (it was read at runtime but never refreshed by updates, and `/setup-wizard` offers to delete `templates/`)
- Template version: 1.28.0 → 1.29.0

### Fixed
- `/execute-task`, `/fix`, `/refactor` staged the gitignored `.claude/wip.md` in their WIP commits (an agent once force-added it); the crash-safety rules now forbid staging or force-adding it
- `/fix` and `/refactor` no longer let a self-review replace the code-reviewer or qa-engineer step
- `update.sh` wrote `project-config.json` migrations before the confirmation prompt, and the CLAUDE.md extraction even on `--dry-run`; migrations now go to a working copy written only on apply. `--dry-run` no longer prompts when the versions are equal

## [1.28.0] - 2026-04-10

### Added
- **`/audit` command** — standalone, on-demand adversarial whole-codebase audit for periodic "second opinion" quality reviews. Launches code-reviewer, architect, qa-engineer, and security-reviewer in ADVERSARIAL MODE to hunt for mislogic (naming-vs-behavior mismatches, lying comments, off-by-one errors, dead branches, cross-file contradictions, contradictory configs), with a structured Mislogic Hunt Checklist of 9 pattern categories. Supports `--full` (default), `--uncommitted`, file path, or directory scope. Reads up to 5 recent `specs/*/review.md` files (last 90 days) to track recurring/unresolved issues across features. Writes dated reports to `audits/YYYY-MM-DD-audit.md` and prints inline summary. Read-only, not auto-committed, **not part of any workflow chain** — invoke manually after several specs ship
  - **Anti-hallucination grounding**: every finding must include a verbatim Evidence quote from the actual code; Phase 4.2 validation re-reads each cited file and discards findings whose quote does not appear there (fabrication guard). Discard counts surfaced in the report's Methodology section so users can detect when agents drift toward fabrication
  - **Stream-consolidation**: agents write to `audits/.tmp-{agent}.md`; the parent reads and deletes one at a time to avoid context exhaustion (the failure mode that motivated `/verify`'s split into `/review` + `/verify` + `/finalize` in 1.27.0)
  - **Algorithmic merging only**: cross-agent consensus and recurring-issue tags use exact-match hash keys, never LLM "is this similar" judgment, to prevent confabulated consensus
  - **Adversarial Preamble** wraps each agent invocation with explicit "false positive vs fabrication" rules + closing mode reminder injected as the last instruction so the most-recent prompt wins over the agent's baked-in polite tone. Adversarial mode lives in `audit.md` only — `/review`, `/verify`, `/execute-task`, `/fix`, `/refactor` continue using the normal professional tone
  - Two-batch parallel agent launch (code-reviewer + architect, then qa-engineer + security-reviewer) with module-subagent fan-out for 200+ file codebases
  - Hard-stops with clear messages when no audit-capable agents are installed or when `constitution.md` is unpopulated
  - 14 IMPORTANT RULES enforce read-only behavior, grounded adversarial bias, algorithmic merging, dated non-overwriting reports, agent failure resilience, and wrapper-mode awareness

### Changed
- Template version: 1.27.0 → 1.28.0

## [1.27.0] - 2026-04-08

### Added
- **`/review` command** — expert code review launching specialist agents (security-reviewer, performance-analyst, qa-engineer) on all changed files across a feature. Produces structured review report at `specs/[feature]/review.md` with severity-classified findings. Separate from `/verify` verdict — findings only, no judgment
- **`/finalize` command** — feature ship preparation: launches tech-writer for feature-level documentation in `docs/`, then squashes all WIP/checkpoint commits into a single clean feature commit. Gate-checked (spec must be Complete). The last step before PR creation

### Changed
- **`/verify` simplified** — removed security review, performance review, test assessment (moved to `/review`), tech-writer docs (moved to `/finalize`), feature squash (moved to `/finalize`), and auto-`/summarize` invocation. Now focuses on: AC verification (ac-verifier agent), cross-task integration check, and verdict. Reads `/review` findings if available (warns if missing). Agent count per command reduced from 5 to 1
- **Workflow chain expanded**: `→ /execute-task → /verify → /summarize` becomes `→ /execute-task → /review → /verify → /summarize → /finalize`. All steps user-activated with warn-not-block guards
- **All auto-triggers removed**: `/execute-task` no longer auto-invokes `/verify` when all tasks complete; `/verify` no longer auto-invokes `/summarize` on APPROVED verdict. Each command reports a clear next-step prompt instead
- **`/summarize` commit** uses `[WIP]` prefix so it's included in `/finalize`'s squash. Adds finalization detection (warns if run after squash). Adds "Next: Run `/finalize`" guidance
- **`/execute-task` completion** now shows "all tasks complete, run `/review` → `/verify` → `/summarize` → `/finalize`" when the last task finishes (single-task and multi-task modes)
- Template version: 1.26.0 → 1.27.0

### Fixed
- **Auto-verify reliability** — the auto-verify trigger was buried in a dynamically-loaded sub-file (`_context-maintenance.md` Phase 7.3) where the LLM lost the thread after outputting compaction recommendations. Real-world evidence: verify ran but partially completed — squash executed (destructive) while docs and summary were dropped. Fixed by eliminating auto-triggers entirely — each workflow step is now a focused, user-activated command that completes reliably within context limits
- **Context exhaustion in `/verify`** — monolithic verify launched up to 5 agents + squash + auto-summarize in a single command. Context filled before later phases could execute, causing partial failures. Fixed by splitting into `/review` (1-3 agents), `/verify` (1 agent), `/finalize` (1 agent) — each command fits comfortably in context
- **Partial failure safety** — previously, squash (destructive, irreversible) could execute while docs/summary were skipped due to context exhaustion, leaving the repo in an inconsistent state. Fixed by isolating the squash in `/finalize` as the very last step, user-initiated

## [1.26.0] - 2026-04-06

### Added
- **`/security` command** — standalone on-demand security review. Targets a file (with optional line range), directory, uncommitted changes, or full codebase (`--full`). Uses security-reviewer agent with constitution and memory context. Full codebase mode uses module-based subagents for large projects. Read-only — reports findings with CWE identifiers and remediation suggestions
- **`/verify` Phase 5.5: Test Assessment** — qa-engineer agent assesses test coverage gaps for all changed files. Checks AC-to-test traceability, untested AC items, missing edge case tests. Report-only — does not write tests. AC items with zero test coverage become Warning issues in the verification report
- **Security-reviewer template**: Added Section 7 (Client-Side Security — localStorage, cookies, client state exposure) and Section 8 (Unsafe Code Patterns — eval, dynamic imports, prototype pollution, path traversal, unsafe deserialization)

### Changed
- **Security-reviewer agent now mandatory** for all projects — moved from conditional (auth-only) to always-included in setup wizard. Every project gets security review at `/verify` Phase 4, regardless of whether it has auth libraries
- **`/verify` Phase 4** simplified — removed conditional "if agent exists" check. Security review always runs
- **Security-reviewer template**: Added Rule 7 — skip checklist items that don't apply to the project type (CLI tools skip CORS checks, backend APIs skip client-state review)
- Template version: 1.25.0 → 1.26.0

## [1.25.0] - 2026-04-04

### Added
- **Per-task code review**: `/execute-task` Phase 3.3 launches code-reviewer agent after each task. Findings reported to user with options (address now / continue / stop). Critical issues block completion. Issues caught at Task 2, not Task 10
- **Shared agent assignment** (`_agent-assignment.md`): Single source of truth for file-layer→agent mapping, referenced by `/breakdown`, `/fix`, and `/refactor`
- **Plan-spec cross-reference check**: `/plan` Phase 2.5 verifies every spec AC has an implementation path before presenting to user. Gaps auto-fixed or flagged as risks
- **`{{TYPE_SAFETY_RULES}}` placeholder**: Agent templates now language-agnostic. Setup wizard generates type safety rules based on detected language instead of hardcoded TypeScript items
- **`DEFAULT_BRANCH` config key**: Detected once at setup (cascade: origin/HEAD → main → master → develop). Used by `/summarize` and `/verify` squash — no hardcoded `main`
- **Enriched bug file format**: Feature, AC, Expected/Actual Behavior, Related Issues fields. Bug files are self-contained work orders for fresh `/fix` sessions
- **Failure-count guidance** in `/verify` Phase 10: 1-3 issues → fix in session, 4-6 → compact between fixes, 7+ → consider re-executing tasks
- **Cross-platform Chrome DevTools script**: Supports macOS + Linux + WSL, JetBrains + Chrome/Chromium paths, `CHROME_DEBUG_PORT` env var override, port 9222 fallback
- **Conditional Chrome MCP**: Only installed for projects with `AC_VERIFICATION` set to "auto" or "browser-only". Non-frontend projects get clean `.mcp.json`
- **Prior task completion notes**: `/execute-task` Phase 1.2 reads completion notes from earlier tasks for context continuity across sessions
- **`templateRepoOnly` section** in manifest: Formally documents files excluded from installation (release.md, install.sh, update.sh, audit files)
- **Context7-first library research**: `/plan` and `/research` try Context7 for specific library docs before falling back to WebSearch

### Changed
- **`/execute-task` restructured**: 12 sub-phases → 6 phases. Removed per-task tech-writer (inline docs are the agent's job, feature docs at /verify). Removed per-task WIP squash (deferred to /verify). Removed AC readiness check and TaskCreate ceremony
- **`/verify` Phase 3**: Full code review → cross-task integration check. Individual code quality handled per-task
- **`/verify` Phase 10**: Complex per-issue triage with auto-fix invocations → simplified issue report with suggested actions and batch bug filing. `/verify` no longer invokes `/fix` — verification is read-only
- **`/verify` Phase 9.5**: Wrapper-only squash → all-mode feature squash using `git merge-base` instead of checkpoint commit search
- **`/verify` Phase 3.3**: Tech-writer for feature-level docs (moved from per-task in execute-task)
- **`/fix` Phase 4**: Direct code writing → agent delegation via shared assignment table. Added docs/ lookup for intended-behavior context. Added agent selection via `_agent-assignment.md`
- **`/specify` Phase 2**: Removed 2-4 question limit. AI asks in rounds of up to 5, prioritized by impact, stops when enough for the spec
- **`/plan` Phase 0**: Constitution guard moved before research (was inside output template — wasted research if constitution empty)
- **`/plan` Signal Scan**: Tightened all 6 signals with "NOT a signal when already in project" qualifier
- **`/research` Phase 2**: Expanded search scope to include `docs/` alongside source files
- **`/summarize` Phase 2**: Reads `DEFAULT_BRANCH` from config, added wrapper mode source repo change gathering
- **Recovery rollback**: Grep-based commit discovery → stored hash from wip.md with `git cat-file` validation
- **Code review in `/fix` and `/refactor`**: Silent auto-fix on BLOCK → report to user with options (consistent with execute-task)
- **WIP phase tracking**: Accurate transitions across all phases in execute-task, fix, and refactor
- **Contract verification**: Grep for existence checks, Read for structural checks — clarified in breakdown and execute-task
- **Constitution stub**: Setup wizard copies template with resolved headers instead of generating free-form text. Guarantees sentinel strings for guards
- **Agent templates**: `JSDoc` → `Inline docs` in architect, frontend-engineer templates. TypeScript-specific checklist items replaced with `{{TYPE_SAFETY_RULES}}`
- Template version: 1.24.1 → 1.25.0

### Fixed
- Recovery Phase 6 squash failure left unrecoverable WIP state
- Session state lost critical context for late-stage tasks (completion notes now preserved in compaction)
- Argument parsing edge cases (`1-feature-auth` misread as range, no error on invalid task numbers)
- Auto-verify sometimes skipped (instruction buried in external file — added inline reminder)
- Multi-task continuation Phase 8 step 2 wording caused confusion (explicit sub-steps)
- `/verify` REJECTED verdict had no next-step guidance (now directs user to revise spec)

### Removed
- **`/clarify` command**: Redundant pre-specify step. Clarification absorbed into `/specify` Phase 2 with no question limit
- **Per-task tech-writer** from execute-task: Agents write inline docs. Feature docs at `/verify` time
- **Per-task WIP squash** from execute-task: WIP commits accumulate, squashed by `/verify`
- **Chrome DevTools** from default `.mcp.json`: Conditional via setup wizard
- Dead recovery branches for non-existent phases
- Hardcoded TypeScript review items from 5 agent templates

## [1.24.1] - 2026-04-02

### Fixed
- **Missing Workflow sections** in implementation agent templates: `db-engineer`, `devops-engineer`, and `migration-engineer` now have `Your Workflow` sections consistent with their peers (backend-engineer, frontend-engineer, mobile-engineer)
- **Missing Output Format** in `qa-engineer` — only analysis/review agent without a structured output template. Now includes a Test Report format matching other review agents
- **Missing Output Format** in `architect` — design deliverables had no predictable structure. Now includes an Architecture Decision format (context, decision, components, dependencies, trade-offs)
- Template version: 1.24.0 → 1.24.1

## [1.24.0] - 2026-04-02

### Changed
- **Docs reading consolidated to `/specify`**: Docs are now read once at `/specify` Phase 1 and embedded into the spec's "Current State" section. `/plan` no longer reads `docs/` — it inherits docs context from the spec. `/execute-task` no longer searches `docs/` broadly — it reads only files referenced in the task's `Context docs` field
  - `/specify` Phase 3 restructured: docs-guided codebase analysis (targeted reads) when docs exist, full exploration fallback when they don't
  - Spec Section 2 explicitly instructs to capture docs context for downstream inheritance
- **New `Context docs` field in task format**: `/breakdown` now embeds specific doc file references per task (max 2), with Doc Reference Rules for when to include them (integration tasks, pattern extensions, API tasks) vs. skip (self-contained tasks)
- **`/execute-task` agent prompt** includes new `Documentation Context` section with content from task-referenced docs
- Template version: 1.23.0 → 1.24.0

## [1.23.0] - 2026-04-01

### Added
- **Tiered agent model system**: Replaced single `AGENT_MODEL` with 3 tiers — Think (opus: architect, api-designer, security-reviewer), Do (sonnet: implementation agents), Verify (sonnet: code-reviewer, ac-verifier, qa-engineer). Configurable per tier in setup wizard Question 8
  - Templates use `{{MODEL_THINK}}`, `{{MODEL_DO}}`, `{{MODEL_VERIFY}}` placeholders
  - `update.sh` auto-migrates old `AGENT_MODEL` config to tier keys on first run
- **2-dimensional agent assignment in `/breakdown`**: Tasks are now classified by nature (design-decision vs. mechanical) before assigning by file layer. Mechanical tasks go to the nearest dependency's agent instead of defaulting to architect
  - Bundling rule: mechanical tasks <30 lines with a single same-agent dependency can be merged into the parent task
- **`backend-engineer` in breakdown assignment table**: Previously had a template but no assignment rule — now assigned to API endpoints, controllers, middleware, services, and server-side logic tasks
- **Always-delegate rule in `/execute-task`**: Rule 1 now mandates every task must be executed via the Agent tool — orchestrator never writes implementation code directly, regardless of task size
- **Mobile support**: New `mobile-engineer` agent template with Flutter/React Native/Swift/Kotlin expertise. Mobile-specific sections added to design-auditor, devops-engineer, performance-analyst, and qa-engineer templates. Setup wizard detects mobile frameworks. Breakdown table includes mobile-engineer row

### Changed
- **Architect scope narrowed**: Assignment table row changed from "Core/domain/data layers, business logic, API, types" to "Domain models, interfaces, contracts, type definitions, architectural decisions" — implementation work now routes to backend-engineer
- **State management with orchestration logic** explicitly assigned to architect (BLoC with business rules, Redux reducers with logic, Pinia stores with computed logic)
- Template version: 1.22.0 → 1.23.0

### Fixed
- `backend-engineer` agent template existed but was unreachable — no breakdown assignment rule mapped to it
- Repository implementation tasks (boilerplate wrapping) over-assigned to architect instead of db-engineer
- DI registration / routing tasks over-assigned to architect instead of frontend-engineer
- Orchestrator skipping agent delegation for "trivial" tasks despite clear instructions

## [1.22.0] - 2026-03-26

### Added
- **Shared command partials**: Extracted conditional and duplicated sections into 4 reusable `_`-prefixed files in `.claude/commands/`:
  - `_recovery.md` — Phase 0 crash recovery logic, shared by `/execute-task`, `/fix`, and `/refactor` (previously duplicated ~50 lines × 3 files)
  - `_context-maintenance.md` — Phase 7.5 session state and context health management, loaded on-demand by `/execute-task`
  - `_multi-task-continuation.md` — Phase 8 queue management and batch execution, loaded only for multi-task runs
  - `_tech-writer-onboarding.md` — Full onboarding scan instructions (Section A), loaded on-demand by `/onboard`

### Changed
- **Command prompt sizes reduced**: `/execute-task` 685→450 lines (-34%), `/onboard` 504→171 lines (-66%), `/fix` 520→471 lines (-9%), `/refactor` 581→531 lines (-9%) — reduces per-invocation cognitive load on Claude
- **Emphasis marker inflation reduced**: Strong markers (CRITICAL/NEVER/MUST/IMPORTANT) across the 4 main execution commands cut from 183→71 total — remaining markers reserved for genuine safety/correctness risks (data loss, workflow corruption, scope violations)
- **IMPORTANT RULES trimmed in `/execute-task`**: 11 rules→6, removing rules that duplicate inline instructions (fail-fast, agent isolation, verify-everything already enforced by their respective phases)
- **Tech-writer Part 2 prompts trimmed**: Document-when/skip-when criteria removed from `/execute-task`, `/fix`, and `/refactor` agent prompts — these already exist in the tech-writer agent file (Part 1) loaded at runtime
- **`/refresh-docs` now loads agent file**: Phase 3 follows the same Part 1 (agent file) + Part 2 (context) pattern used by all other commands, instead of embedding an inline prompt with duplicated rules
- Template version: 1.21.1 → 1.22.0

### Fixed
- Duplicated "Source repo note" paragraph in `/execute-task` Phase 6

## [1.21.1] - 2026-03-26

### Changed
- **Source auto-commit simplified**: Reduced per-command WIP commits from 5-7 (one per phase) to 1 (after verification passes only) — less context pressure, fewer points for Claude to forget
- **Squash logic deduplicated**: Extracted into a shared `Source Repo Auto-Commit` reference section at the top of each command file, replacing ~70 lines of duplicated inline logic with compact references
- **User-confirmed squash**: Source repo squash now proposes `[TICKET-ID] - Description` and asks user to confirm or edit before committing, instead of auto-committing silently
- Template version: 1.21.0 → 1.21.1

## [1.21.0] - 2026-03-26

### Added
- **`ac-verifier` agent template**: New agent that verifies acceptance criteria against a running application. Classifies each AC item as frontend (Chrome MCP), backend (API/curl), or manual, then systematically tests each one and returns a structured pass/fail report with evidence
- **Setup wizard Question 9**: AC verification mode selection — Auto (browser + API with fallback), Browser only, API only, or Off. Includes auto-detection of dev server URL and API base URL from package.json/framework defaults
- **3 new config keys**: `AC_VERIFICATION` (mode), `AC_VERIFICATION_URL` (dev server), `AC_VERIFICATION_API_BASE` (API endpoint base) — stored in project-config.json
- **MCP readiness checks**: `/execute-task` (Phase 1.3), `/fix` (Phase 1.1.5), and `/refactor` (Phase 1.1.5) now probe Chrome DevTools MCP at startup and display an informational warning if not available — non-blocking
- **13 new Chrome DevTools MCP permissions** in settings template: `navigate_page`, `take_snapshot`, `list_pages`, `select_page`, `click`, `fill`, `fill_form`, `wait_for`, `press_key`, `hover`, `list_console_messages`, `list_network_requests`, `get_network_request`

### Changed
- **`/verify` Phase 2 rewritten**: Now supports three paths — ac-verifier agent (when enabled + MCP available), code-reading fallback (when MCP unavailable or mode is "off"), and graceful degradation between them. Adds MCP availability probe and structured result merging with Category column
- **CLAUDE.template.md**: Updated `/verify` description to mention AC verification capability
- Template version: 1.20.0 → 1.21.0

## [1.20.0] - 2026-03-26

### Added
- **Source repo auto-commit in wrapper mode**: All execution commands (`execute-task`, `fix`, `refactor`) now auto-commit source changes to the inner repo with per-phase WIP commits for crash safety
- **Source repo squash**: `/verify` Phase 9.5 squashes all source WIP commits into a single clean commit when verdict is APPROVED. `/fix` and `/refactor` squash at their own Phase 8.1.1. Commit format: `[TICKET-ID] - Description` — ticket ID extracted from source branch name (`[A-Z]{2,}-[0-9]+` pattern), description from spec overview or bug/refactoring context. Falls back to user prompt if no ticket ID found
- **Source repo crash recovery**: Phase 0 in all 3 execution commands now checks and recovers source repo state. WIP marker includes `## Source Repo Checkpoint` section with commit hash and branch name
- **Pre-existing source changes warning**: Phase 2.5/3.1 warns if source repo has uncommitted changes before creating the checkpoint

### Changed
- Wrapper Rule 3 updated across setup-wizard, DEVELOPMENT-STATUS, and README — from "source commits are manual" to "auto-commit both repos with WIP + squash"
- Template version: 1.19.0 → 1.20.0

## [1.19.0] - 2026-03-26

### Changed
- **Tech-writer invocation standardized**: All commands (`execute-task`, `fix`, `refactor`, `verify`) now use the same 2-part prompt pattern — Part 1 loads `.claude/agents/tech-writer.md` (full agent workflow), Part 2 provides task-specific context
- **Documentation phase now mandatory**: `/fix` and `/refactor` Phase 7.5 changed from conditional ("if public API changed, invoke tech-writer") to mandatory — tech-writer always invoked and decides itself whether docs are needed, with explicit skip/document criteria and justification requirements
- **Post-doc verification strengthened** (`execute-task`): Now checks changed signatures on existing exports (not just new exports), detects stale doc references, and validates tech-writer skip justifications against actual diff
- Template version: 1.18.0 → 1.19.0

### Fixed
- **Task "Done When" checkboxes never checked**: `execute-task` Phase 4 had vague "Mark done conditions with `[x]`" — replaced with explicit instruction to change `- [ ]` to `- [x]` in the Done When section
- **Spec AC checkboxes never checked**: `/verify` Phase 7 updated spec status to "Complete" but never marked acceptance criteria checkboxes — added explicit instruction to change `- [ ]` to `- [x]` for passing ACs

## [1.18.0] - 2026-03-25

### Added
- **`/summarize` command**: New command that generates concise, PR-ready feature summaries from spec, plan, tasks, and git history — saves to `specs/[feature]/summary.md`
- **Auto-verify on feature completion**: `/execute-task` Phase 7.5.3 automatically triggers `/verify` when all tasks in the feature are marked Complete — no manual invocation needed
- **Auto-summarize on approval**: `/verify` Phase 9 automatically triggers `/summarize` when verdict is APPROVED
- **Full automated chain**: Last task completion → `/verify` → `/summarize` runs end-to-end without human intervention

### Changed
- Workflow diagrams across all commands now include `→ /summarize` as the final step
- `/verify` Phase 9 APPROVED path chains into `/summarize` instead of suggesting manual commit/PR
- `/execute-task` Phase 8 step 2 defers to Phase 7.5.3 for feature-complete detection
- Template version: 1.17.0 → 1.18.0

## [1.17.0] - 2026-03-25

### Added
- **Language-agnostic verification**: New `Type Check Command` and `Lint Command` fields in CLAUDE.template.md — commands now reference these fields instead of hardcoded `tsc --noEmit` / ESLint, supporting Python/Go/Rust/any language
- **WIP cross-command safety**: `## Command` field in `.claude/wip.md` identifies which command (execute-task, fix, refactor) created it — prevents cross-command recovery confusion with backward compatibility for pre-v3 wip.md files
- **Permissions**: Edit, Write, Bash, Agent added to `settings.template.json` default permissions — workflow no longer requires dozens of manual approval prompts per task
- **Constitution guard**: Added to `/verify` and `/clarify` — all 8 commands that read constitution now check for unpopulated placeholder
- **Framework detection**: Astro, Remix, Deno, Bun auto-detection in `/setup-wizard` Step 1
- **Review cycle cap**: `/refactor` Phase 6 code review now capped at 1 additional cycle (matching `/fix`)
- **Verify task cross-check**: `/verify` Phase 7 now confirms all tasks are Complete before marking spec Complete
- **Fix file overlap warning**: `/fix` Phase 1.2 warns when pending spec tasks target the same files
- **Release template check**: `/release` Phase 5.5 checks CLAUDE.template.md and storage-rules.md for needed updates
- **Squash error handling**: execute-task/fix/refactor now preserve wip.md if the final commit fails after `git reset --soft`

### Changed
- All verification steps in execute-task, fix, refactor, verify, breakdown, storage-rules now reference "Type Check Command from CLAUDE.md" and "Lint Command from CLAUDE.md" instead of TypeScript/ESLint
- CLAUDE.template.md Automated Guards section now language-agnostic ("type check + lint + build")
- CLAUDE.template.md workflow diagram labels corrected (each command has its own label)
- CLAUDE.template.md Crash Recovery section documents `## Command` field and cross-command detection
- CLAUDE.template.md PostToolUse hook description documents lint command asymmetry (hook runs type checker only; linter runs during explicit verification)
- `update.sh` three-way merge: baseline only updated on successful merge — previously updated unconditionally, silently losing template changes after conflicts
- `update.sh` `migrate_project_config()`: now extracts TYPE_CHECK_COMMAND, LINT_COMMAND, PROJECT_MODE with language-based fallback detection
- `update.sh`: replaced bash 4+ `${language,,}` with portable `tr '[:upper:]' '[:lower:]'` for macOS bash 3.2 compatibility
- `install.sh`: now removes `release.md` (template-repo-only command) and cleans `.claude/memory/` (template-repo-specific files) after copy
- `settings.template.json`: corrected context7 MCP tool name from `get-library-docs` to `query-docs`
- `template-manifest.json`: added `research/.gitkeep` to `copyIfMissing`
- `setup-wizard.md`: TYPE_CHECK_COMMAND and LINT_COMMAND added to required keys and example project-config.json
- Template version: 1.16.5 → 1.17.0

### Fixed
- `architect.template.md` line 15: `Te/sting` typo → `Testing`
- `onboard.md`: removed legacy "(Task tool)" parenthetical references

### Removed
- Dead `merge_sections()` Perl function (~100 lines) from `update.sh` — replaced by git merge-file three-way merge

## [1.16.5] - 2026-03-25

### Fixed
- **L1**: Documented agent model strategy in setup-wizard and README — explains why 13 agents use configurable `{{AGENT_MODEL}}` while tech-writer is hardcoded to `sonnet`
- **L6**: Removed undocumented `memory: project` field from runtime-debugger agent template — not a standard Claude Code frontmatter field, no other agent used it

### Removed
- **L3**: Deleted unused `spec.template.md` — `/specify` generates specs from an inline format, never reads this template

### Changed
- Template version: 1.16.4 → 1.16.5

## [1.16.4] - 2026-03-25

### Fixed
- **M1**: `/setup-wizard` now writes `.claude/setup-complete` marker at end of generation — allows detecting interrupted setups
- **M2**: `/execute-task` Phase 1.2 file reading budgeted — if task files exceed 500 lines total, reads only relevant sections instead of all files fully
- **M3**: `/execute-task` Phase 7.5.1 now verifies session-state.md line count after writing — trims oldest entries if over 40 lines
- **M4**: `/fix` and `/refactor` now update `.claude/session-state.md` after completion (new Phase 10) — prevents stale session state after non-execute-task workflows
- **M5**: Wrapper mode isolation check expanded to include `bugs/`, `research/`, `.mcp.json` — previously only checked 6 artifact types, now covers 9
- **M6**: Reconciled compaction contradiction between Phase 7.5.2 (advisory) and Phase 8 (pause) — added explicit note that the difference is intentional: single-task = recommend, multi-task = pause
- **M7**: `/breakdown` contract rules now require literal source code strings — "has a getter" style contracts replaced with guidance to reference declaration patterns (e.g., "`get cartTotals()`")
- **M8**: Documented `update.sh` `merge_sections()` limitation — only splits on `##` headers; custom `###` or `#` sections merge into preceding `##` body
- **M9**: `/specify` Phase 0.0 prerequisite added — verifies git repository exists before branch operations, prevents cryptic errors in non-git directories
- **M10**: Fixed research filename example from `24-03-26-` to `2026-03-26-` to match the YYYY-MM-DD format specification

### Changed
- Template version: 1.16.3 → 1.16.4

## [1.16.3] - 2026-03-25

### Fixed
- **H1**: `/execute-task` Phase 3.3 now runs affected tests (`*.test.*`, `*.spec.*`) as verification step 7 — test failures enter the self-repair loop
- **H2**: `/breakdown` agent assignment table expanded from 6 → 11 agent types — added db-engineer, api-designer, devops-engineer, migration-engineer, design-auditor
- **H3**: Standardized MEMORY.md entry format (`- **[AREA]**: [observation] _(Task N / Feature NNN)_`) across execute-task, fix, refactor, and verify commands
- **H4**: Unified spec branch/directory numbering in `/specify` — branch creation deferred to Phase 4 so both use the same NNN from `specs/` scan
- **H5**: `/verify` Phase 9 approval message no longer references non-existent `/commit` command
- **H6**: `/fix` Phase 6 code review loop limited to max 1 additional cycle when BLOCKED — prevents infinite fix→review loops
- **H7**: Standardized all date formats to ISO 8601 (`YYYY-MM-DD`) — removed `DD-MM-YY`, `DD-MM-YYYY HH:MM Ukrainian time` variants from plan, research, and clarify commands
- **H8**: Removed redundant Phase 3.3 from `/onboard` that tried to add already-existing `/onboard` entry to CLAUDE.md

### Changed
- Template version: 1.16.2 → 1.16.3
- Updated README.md, DEVELOPMENT-STATUS.md, CLAUDE.template.md, and storage-rules.md to reflect H1 (test execution) and H7 (date format) fixes

## [1.16.2] - 2026-03-25

### Fixed
- **C1**: Context handling pauses execution and prompts user-initiated compaction for heavy task loads instead of silently continuing
- **C2**: Commands now guard against empty `constitution.md` — prompts user to run `/constitute` first
- **C3**: Project mode detection uses `project-config.json` flag instead of re-counting files each time, preventing contradictory greenfield/existing behavior
- **C4**: `install.sh` no longer copies `settings.local.json` to target projects — file is project-owned, not part of template install
- **C5**: Replaced all 18 `git add -A` instances with scoped staging across `execute-task`, `fix`, `refactor`, and `verify` commands — prevents accidentally committing secrets/unwanted files
- **C6**: Pre-squash safety check added to all three workflow commands — verifies WIP commits haven't been pushed before `git reset --soft` to avoid rewriting shared history
- **C7**: `/constitute` now reads `constitution.template.md` and copies all `[universal]` sections (3.5–3.7, 4.1–4.3, 6.1–6.4) verbatim instead of regenerating them

### Changed
- Template version: 1.16.1 → 1.16.2

## [1.16.1] - 2026-03-25

### Changed
- Tech-writer agent model hardcoded to `sonnet` instead of `{{AGENT_MODEL}}` — docs generation doesn't need opus, sonnet is faster and cheaper
- `/release` command added for automating version bumps, changelog, and documentation updates in the template repo

### Fixed
- Artifact Storage tree in CLAUDE.md template showed `research/` nested under `specs/` — corrected to project root, matching `/research` command behavior since v1.13.0

## [1.16.0] - 2026-03-25

### Added
- `/setup-wizard` now saves **baselines** during generation (Steps 3.1.1 and 3.2.1)
  - CLAUDE.md baseline saved to `.claude/.baseline/CLAUDE.md`
  - Agent baselines saved to `.claude/agents/.baseline/[name].md`
  - Enables `update.sh` three-way merge immediately after setup — no bootstrap run needed

### Changed
- Template version: 1.15.0 → 1.16.0

## [1.15.0] - 2026-03-24

### Added
- **Configurable agent model** — `/setup-wizard` Question 8 asks preferred model for agents (default: `opus`)
  - All 14 agent templates now use `{{AGENT_MODEL}}` placeholder instead of hardcoded model
  - Stored in `.claude/project-config.json` (`AGENT_MODEL` key)
  - To switch models (e.g., when rate-limited): change `AGENT_MODEL` in `project-config.json` and re-run `/setup-wizard` or edit agent files directly
- **Three-way merge for agents and CLAUDE.md** — `update.sh` now uses `git merge-file` instead of section-merge or full replacement
  - Applies only the actual template diff (baseline → new) to current files
  - Preserves ALL project customizations: wizard-added framework-specific items, custom sections, manual edits
  - Baselines stored in `.claude/agents/.baseline/` and `.claude/.baseline/`
  - First update saves baselines (files unchanged); subsequent updates three-way merge
- **Placeholder validation** — `update.sh` validates no `{{PLACEHOLDER}}` remains after substitution; skips file if unresolved (prevents destroying working agents with raw placeholders)
- **Config validation** — `update.sh` warns when `project-config.json` values themselves contain raw `{{PLACEHOLDER}}` patterns
- `AGENT_MODEL` extraction in `update.sh` migration (reads `model:` from agent frontmatter, defaults to `opus`)

### Changed
- Templates (`.claude/templates/**`) no longer copied to target projects during update — removed from `templateOwned` patterns
- CLAUDE.md moved from section-merge to three-way merge (same approach as agents)
- Removed `sectionMerge` category from manifest (replaced by three-way merge)
- Template version: 1.14.0 → 1.15.0

### Fixed
- **Agents overwritten with raw `{{PLACEHOLDER}}`** — when `project-config.json` had broken values (e.g., `"PROJECT_PATHS": "{{PROJECT_PATHS}}"`), agents were destroyed. Now validates before writing.
- **Templates pushed to target projects** — `.claude/templates/**` was in `templateOwned`, causing raw template files to appear in target projects
- **CLAUDE.md custom sections deleted** — section-merge dropped user-added sections (e.g., `## Figma Plugin Architecture Notes`). Three-way merge preserves them.

## [1.14.0] - 2026-03-24

### Added
- **Commit Convention** section in CLAUDE.md template — consolidates all commit rules (format, attribution, general rules) in one place
- **AI attribution control** — `/setup-wizard` Question 7 asks whether commits should include Claude co-author attribution (`Co-Authored-By` trailer)
  - Default is **No** — no AI/Claude mention in commit titles, body, trailers, or git identity
  - Opt-in: appends `Co-Authored-By: Claude <noreply@anthropic.com>` to every commit
  - Stored in `CLAUDE.md` (Commit Convention > Attribution section) and `.claude/project-config.json` (`COMMIT_ATTRIBUTION` key)
- `COMMIT_ATTRIBUTION` placeholder in CLAUDE.md template, substituted by `/setup-wizard` based on user preference
- All commit-creating commands (`/execute-task`, `/fix`, `/refactor`, `/verify`, `/refresh-docs`) now reference the Commit Convention in CLAUDE.md for format and attribution rules
- `update.sh` migration extracts `COMMIT_ATTRIBUTION` from existing CLAUDE.md; defaults to no-attribution if section not found

### Changed
- Template version: 1.13.0 → 1.14.0

## [1.13.0] - 2026-03-24

### Changed
- `/research` command now displays the full research report in the console before saving
- `/research` now asks the user whether to save the report (previously auto-saved)
- Research reports moved from `specs/research/` to `research/` at project root
- Research file naming changed from `[topic-slug].md` to `DD-MM-YY-[topic-slug].md`
- Storage rules updated to reflect new research location and naming convention

## [1.12.0] - 2026-03-24

### Fixed
- **Critical: Agents broken after update** — `update.sh` copied raw `.template.md` files with unresolved `{{PLACEHOLDER}}` variables (e.g., `{{FRAMEWORK}}`, `{{LANGUAGE}}`) into `.claude/agents/`, destroying project-specific values. Now applies placeholder substitution using `.claude/project-config.json`
- **CLAUDE.md never updated** — was classified as project-owned so `update.sh` skipped it entirely. Template-owned sections (workflow commands, key rules, quality gates, artifact storage, session continuity) now update via section-based merge while project-specific sections (project overview, structure, commands, architecture, agent list) and user-added custom sections are preserved
- **Templates and manifest not synced** — `.claude/templates/**` and `.claude/template-manifest.json` were missing from `templateOwned` patterns, causing stale copies in target projects after update

### Added
- `.claude/project-config.json` — machine-readable file storing all template variable values, written by `/setup-wizard` (Step 3.8), read by `update.sh` for placeholder substitution during updates
- **Section-based merge** strategy in `update.sh` for files with mixed template/project ownership (CLAUDE.md)
  - Template-owned sections updated from latest template
  - Project-owned sections preserved from target
  - User-added custom sections appended
- **One-time migration** in `update.sh` — for existing projects without `project-config.json`, extracts values from `CLAUDE.md` and agent files automatically
- `perl` dependency check in `update.sh` (required for multi-line placeholder substitution)
- `/setup-wizard` Step 3.8 — writes `.claude/project-config.json` after generating all config files

### Changed
- `update.sh` now requires `perl` in addition to `jq`
- Template manifest: `.claude/templates/**` and `.claude/template-manifest.json` moved to `templateOwned`; `CLAUDE.md` moved from `projectOwned` to new `sectionMerge` category
- Command count: 14 (unchanged); template version: 1.11.0 → 1.12.0 → 1.13.0

## [1.11.0] - 2026-03-23

### Added
- `/research` command — lightweight feasibility check for vague ideas before `/specify`
  - Investigates the codebase for related patterns, code, and infrastructure
  - Signal-based external research — only web searches when the idea involves new libraries, integrations, or unfamiliar tech
  - Outputs a concise report to `specs/research/[topic-slug].md` with verdict, approaches, complexity assessment, and concrete next-step recommendation
  - No code modifications, no branches, no commits — purely investigative
  - Sits before `/clarify` in the workflow: `/research` (optional) → `/clarify` (optional) → `/specify`
- `specs/research/` directory in storage rules for research report artifacts

## [1.10.0] - 2026-03-23

### Added
- `/refresh-docs` command — lightweight documentation refresh that targets only changed files
  - Uses git delta to detect source files changed since docs were last updated
  - Invokes tech-writer in new **Refresh Mode** — scoped to changed files, not full codebase scan
  - Supports `--since <commit>`, `--module <name>`, and `--all` (delegates to `/onboard`) flags
  - Captures both committed and uncommitted changes
  - Scoped `git add` (only doc-related files) instead of `git add -A`
  - Includes verification (tsc + lint on changed source files) and memory update phases
- **Refresh Mode** in tech-writer agent template — third operating mode alongside Normal and Onboarding
  - Reads only changed files grouped by module
  - Updates both inline docs (JSDoc/docstrings) and `docs/` folder
  - Cleans up stale doc references for removed public APIs
- `/verify` **"Fix docs now"** triage option — invokes tech-writer directly for documentation-only issues, bypassing `/fix`
  - Documentation gaps flagged during verification now record specific file paths and API names
  - Phase 10.4 summary includes "Fix docs now" count
- `/plan` now reads `docs/` during Phase 0 research — `docs/architecture.md`, `docs/features/*.md`, and `docs/api/*.md` for architectural context
- `/plan` output now includes **Documentation Impact** section — declares which docs will need updating, giving `/execute-task` Phase 5 better targets

### Changed
- `/execute-task` Phase 5 (Documentation Update) **rewritten** with stronger enforcement
  - Structured prompt template for tech-writer invocation (mirrors Phase 3.2's execution agent pattern)
  - New Phase 5.1: Post-Doc Verification — checks `git diff` for new public exports and verifies inline docs exist
  - New Phase 5.2: Commit — doc changes get their own `[WIP]` commit
  - Re-invokes tech-writer if public APIs lack documentation
- `/execute-task` compact preservation lists updated — all 3 instances (moderate, heavy, auto-compact) now include item (6): Phase 5 documentation obligation
- `/execute-task` IMPORTANT RULES: new rule 10 — "Documentation is non-negotiable" (equivalent to skipping verification)
- `/fix` now includes Phase 7.5: Documentation Update (Conditional) — launches tech-writer when public API signatures or user-facing behavior changed
  - Report template includes `**Documentation**:` line
  - Tech-writer receives `docs/` folder structure for context
- `/refactor` now includes Phase 7.5: Documentation Update (Conditional) — launches tech-writer when public API signatures, import paths, or architecture changed
  - Report template includes `**Documentation**:` line
  - Tech-writer receives `docs/` folder structure for context
- `/plan` IMPORTANT RULES: new rule 8 — "Read docs before planning"
- Command count: 13 → 14

## [1.9.0] - 2026-03-23

### Added
- **Cross-task contracts** in `/breakdown` and `/execute-task` — prevents silent error compounding between sequential tasks
  - Each task file now has a `## Contracts` section with `### Expects` (preconditions) and `### Produces` (postconditions)
  - `/breakdown` generates contracts during task creation with concrete, grep-verifiable conditions (exports, interfaces, function names — never line numbers)
  - `/execute-task` Phase 2 verifies preconditions before execution — stops with upstream tracing if a contract is violated
  - `/execute-task` Phase 3.3 verifies postconditions after execution — feeds into the existing self-repair loop on failure
  - Agent prompt includes postconditions as "What This Task Must Produce" so the agent is aware of verification expectations
  - Completion notes and reports now include contract verification results
- **Contract consistency check** in `/breakdown` — after generating all tasks, verifies every "Produces" is consumed by a downstream "Expects" and every "Expects" traces to an upstream "Produces" or existing codebase state
- **Review checkpoint gates** in `/execute-task` multi-task mode — auto-placed pause points at convergence (2+ dependencies), layer boundary crossings (domain → presentation), and high-risk tasks
  - New `**Review checkpoint**: Yes/No` field in task file headers
  - At checkpoints: user sees preceding tasks' contract results and chooses Continue / Review (git diff) / Pause
  - `/breakdown` README.md now includes a Review Checkpoints table
- Storage rules updated with Contracts section and Review checkpoint field in task file format

## [1.8.0] - 2026-03-22

### Added
- **Build verification step** in all workflow commands that run post-execution checks
  - Runs the project's actual build command (e.g., `npm run build`, `next build`, `vite build`) after tsc and lint
  - Catches bundler-specific failures that `tsc --noEmit` alone misses: import resolution, asset processing, SSR/SSG errors, ESM/CJS incompatibilities, unexpected token issues
  - Gated on `Build Command` field in CLAUDE.md — skipped if not configured or set to `N/A`
  - Included in self-repair loop — build errors get auto-fixed (up to 3 attempts) like tsc/lint errors
  - Added to: `/execute-task` (Phase 3.3), `/verify` (Phase 3), `/fix` (Phase 5), `/refactor` (Phase 5)
- `**Build Command**` field in CLAUDE.md template — stores the actual build command (distinct from `Build Tool` which is just the tool name)
- `/setup-wizard` now detects and populates `{{BUILD_COMMAND}}` — auto-detects from package.json `scripts.build`, Makefile, Go/Rust project conventions

### Changed
- Verification reports in all commands now include `Build: PASS/FAIL/SKIP` line
- CLAUDE.md template references updated: `(tsc, lint, ...)` → `(tsc, lint, build, ...)`
- Automated Guards section updated: `tsc + lint` → `tsc + lint + build`

## [1.7.0] - 2026-03-20

### Added
- `/report-bug` command — standalone bug reporting that creates structured bug files in `bugs/`
  - Accepts description, optional `--file` path, optional `--severity` (defaults to Warning)
  - Creates `bugs/NNN-short-description.md` with status lifecycle (Open → In Progress → Fixed)
  - Suggests `/fix bugs/NNN-xxx.md` or `/specify` for resolution
- `bugs/` directory — lightweight bug backlog at project root (parallel to `specs/` and `docs/`)
  - Sequential numbering (001, 002, ...) with kebab-case descriptions
  - Structured format: status, severity, source, description, file(s), evidence, fix notes
  - Created by `/report-bug` (manual) or `/verify` Phase 10 triage (automated)
  - Resolved by `/fix bugs/NNN-xxx.md` which updates status to Fixed
- `/verify` Phase 10: Issue Triage — after presenting the verification report, lets user decide per-issue what to do
  - Per-issue options: "fix now" (chains into `/fix`), "report for later" (creates bug file), "skip"
  - Batch shortcut when >5 issues: "report all remaining for later" to avoid tedious per-issue prompts
  - Bug files created for all triaged items (including "fix now") for tracking regardless of outcome
  - Only activates on NEEDS WORK verdict with Critical/Warning issues
- `/fix` now accepts bug file paths as input: `/fix bugs/003-null-check.md`
  - Phase 1.0 (Input Detection): reads bug file, extracts description and file(s), updates status to In Progress
  - Phase 8.1.5 (Update Bug File): after successful fix, marks bug as Fixed with date and fix notes
  - Existing usage (`/fix "description"`) unchanged — fully backward-compatible

### Changed
- Storage rules updated with Bug Report Rules section (naming, format, lifecycle, creation/resolution)
- Template manifest updated with `report-bug.md` (template-owned), `bugs/**` (project-owned), `bugs/.gitkeep` (copy-if-missing)
- `install.sh` now copies `bugs/` directory to target during installation
- Command count: 11 → 12

## [1.6.0] - 2026-03-19

### Changed
- `/plan` Phase 0 (Research) revamped with signal-based evaluation
  - Codebase research always runs; deep research (web search) only triggers when complexity signals are detected
  - Six signal categories: external libraries, third-party integrations, architectural forks, greenfield patterns, performance constraints, unfamiliar technology
  - Deep research compares 2-3 alternatives with pros/cons for each signal
  - Research output saved to `specs/[feature]/research.md` only when signals found; skipped for simple features
  - Reduces unnecessary web searches on simple features where codebase context is sufficient

## [1.5.0] - 2026-03-19

### Added
- `/fix` command — lightweight bug-fixing workflow for small, localized bugs (1-5 files)
  - Diagnosis phase with **runtime-debugger** agent for runtime errors or manual tracing for logic bugs
  - Hard gate on diagnosis — user must confirm root cause before any code changes
  - Scope guard — automatically recommends `/specify` if bug affects more than 5 files
  - **code-reviewer** agent runs on all changed files after fix
  - **qa-engineer** agent assesses test impact and writes regression tests when warranted
  - Self-repair loop (up to 3 attempts) on verification failure — same pattern as `/execute-task`
  - Full crash recovery with WIP markers and git checkpoints
  - Wrapper mode awareness (Source Root scoping, isolation checks)
  - Memory update for bug patterns and pitfalls
- `/refactor` command — focused code refactoring workflow for behavior-preserving restructuring (1-5 files)
  - Supports both IDE-injected context (active file/selection from WebStorm) and manual file path with optional line range
  - Structured analysis phase scans 9 refactoring categories: long functions, deep nesting, SOLID/DRY violations, type safety, naming, dead code, pattern mismatches, complexity
  - Auto-selects execution agent based on file layer (**architect**, **frontend-engineer**, or **backend-engineer**)
  - Hard gate on proposal — user sees detailed before/after for each opportunity and can approve all, specific items, or cancel
  - Partial approval supported — approve individual refactoring actions by number
  - **code-reviewer** agent validates refactored code
  - **qa-engineer** agent verifies tests still pass (behavior-preserving guarantee)
  - Self-repair loop, crash recovery, constitution enforcement, and memory updates — same patterns as `/fix`

### Changed
- `/specify` now auto-creates a `spec/NNN-short-desc` branch when invoked on the default branch
  - Incremental numbering based on existing `spec/*` branches (local + remote)
  - Short description (2-3 words kebab-case) generated from the feature description
  - Skips if already on a `spec/*` branch; asks user if on any other non-default branch
- Command count: 9 → 11
- CLAUDE.md template updated with `/fix`, `/refactor`, and `/specify` branch creation in workflow commands section
- Template manifest updated to include `fix.md` and `refactor.md` as template-owned

## [1.3.0] - 2026-03-19

### Added
- **Wrapper mode** — setup wizard now detects nested git repos and offers wrapper mode for projects where AI usage must be invisible to the client
  - Wrapper repo holds all Claude artifacts (`.claude/`, `CLAUDE.md`, `constitution.md`, `specs/`, `docs/`)
  - Inner folder is the client's separate git repo with zero Claude traces
  - Auto-detection: scans for nested `.git/` directories at depth 1
  - New `{{SOURCE_ROOT}}` and `{{WRAPPER_MODE_SECTION}}` placeholders in CLAUDE.md template
  - New `{{WORKSPACE_MODE}}` placeholder in memory template
  - Inner project folder automatically added to wrapper's `.gitignore`
  - Git auto-commits apply to wrapper repo only; source code commits are manual
- All 9 commands now read Source Root from CLAUDE.md and scope source scanning accordingly
- `/execute-task` Phase 3.3 includes wrapper isolation check (no Claude artifacts inside Source Root)
- `install.sh` now supports `--wrapper` flag for pre-configuring wrapper mode during installation

### Changed
- `/setup-wizard` Step 0 is now Workspace Mode Detection; original greenfield detection moved to Step 0.5
- `/constitute` scans Source Root instead of workspace root when in wrapper mode
- `/onboard` uses Source Root as starting point for tree scan
- Settings template type-check command prefixed with `cd SOURCE_ROOT &&` in wrapper mode

## [1.2.0] - 2026-03-19

### Added
- `/execute-task` self-repair loop — when post-execution verification fails (tsc, lint, done-conditions), automatically launches a repair agent to fix errors (up to 3 attempts) before stopping
- `/execute-task` multi-task arguments:
  - `1,3,5` — execute specific tasks sequentially
  - `1-5` — execute a range of tasks
  - `all` — execute all pending tasks in active feature
- Phase 8 (Multi-Task Continuation) — chains task cycles, checks dependencies between tasks, produces batch summary
- Auto-compact in multi-task mode — at heavy context load (6+ tasks), automatically compacts without asking

### Changed
- `/execute-task` Phase 3.3 now includes self-repair before escalating to user
- Important Rules updated: "one task at a time" → "one task per cycle", added self-repair and hard-stop rules
- Context hygiene rule updated: auto-compact at heavy load in multi-task mode

## [1.1.0] - 2026-03-19

### Added
- `/onboard` command — deep codebase scan and documentation generation for existing projects
  - Delegates all scanning and writing to the tech-writer agent in onboarding mode
  - Context-safe: uses subagent parallelism, smart extraction, and fixed-size output contracts
  - Size-based scan strategies: direct (< 50 files), subagent-per-module (50-200), two-pass (200-1000), sample-based (1000+)
  - Generates real `docs/` content: `overview.md`, `architecture.md`, `features/*.md`, `api/*.md`
  - Enriches `.claude/memory/MEMORY.md` with module boundaries, dependency warnings, and complexity areas
  - Run once after `/constitute` for existing projects

### Changed
- Tech-writer agent template now supports two operating modes: Normal (task docs) and Onboarding (deep scan)
- Workflow updated: `/setup-wizard` → `/constitute` → `/onboard` → `/clarify` → `/specify` → ...
- `/constitute` now recommends `/onboard` as next step for existing projects
- `/setup-wizard` next steps mention `/onboard` for existing projects
- `/execute-task` Phase 1.2 clarifies that `docs/` is populated by `/onboard` for existing projects
- CLAUDE.md template updated with `/onboard` in workflow diagram and command list
- Template manifest updated to include `onboard.md` as template-owned

## [1.0.0] - 2026-03-17

### Added
- 8 workflow commands: setup-wizard, constitute, clarify, specify, plan, breakdown, execute-task, verify
- 14 specialized agent templates (code-reviewer, qa-engineer, runtime-debugger, tech-writer, frontend-engineer, backend-engineer, architect, db-engineer, devops-engineer, design-auditor, api-designer, performance-analyst, security-reviewer, migration-engineer)
- 6 configuration templates (CLAUDE.md, constitution, spec, memory, settings, storage-rules)
- MCP server integrations (Context7, Chrome DevTools)
- Hard gates at every workflow phase transition
- PostToolUse hooks for automated type checking
- Persistent memory system
- Session continuity via fixed-size sliding window
- Crash recovery with WIP checkpoints
- Greenfield project support
- Template update system (update.sh) with manifest-based file categorization
- install.sh for fresh project installation