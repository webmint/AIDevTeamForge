# Autonomous mode and `/frg:conduct`

Autonomous mode is what the setup wizard proposes (its answer "Conductor"). A task you name goes [the light way](light-path.md) in one session, with you there to answer. This page is about the **full path** in autonomous mode: it runs when you ask for it, and for a roadmap. Then the session becomes the conductor: it drives the feature through research, spec, plan, tasks, build, review, verification and finalization, opens the pull request after your yes (or without it, if you choose so), and asks you only for the decisions that must stay yours. In manual mode you run each command of the full path yourself, and every command stops at its gates and questions. A project with no `DELIVERY_MODE` in its config is in manual mode.

This page explains how that works, what is decided without you, what still comes back to you, and how to stop, park and resume a run.

## Turning it on

Autonomous mode is chosen in `/frg:setup-wizard`, question 9 ("How should features be delivered?"). The answer and its follow-ups go into `.claude/project-config.json`:

| Key | What it means | Default when missing |
|-----|---------------|----------------------|
| `DELIVERY_MODE` | `autonomous` (the wizard's "Conductor", its default) or `interactive` ("Manual"). `/frg:conduct` refuses to run unless this is `autonomous`. | `interactive` |
| `DELIVERY_GATES` | Which decision points stay interactive even in autonomous mode (see "Keeping points interactive" below). | none |
| `MERGE_MODE` | How a finished feature reaches the default branch: `pr` (after your yes, Forge pushes the branch and opens a pull request; you merge it; GitHub only; in wrapper mode this is the pull request of the wrapper repository, and you push the source branch yourself) or `local` (you merge the branch yourself). The wizard proposes `pr` when the remote is on github.com and `gh` is logged in. | `local` |
| `PR_APPROVAL` | `ask` or `auto`: whether a clean feature's pull request opens without your yes (see "Opening the pull request without a question"). Only with `MERGE_MODE` `pr`; edit the file to set it. | `ask` |
| `REVIEW_BEFORE_PUSH` | `on` or `off`: whether an independent `/frg:review-pr` reads each finished feature before you push or merge and before its pull request opens (see "The independent review"). | `on` |
| `REVIEW_PR_AFTER_OPEN` | `on` moves that review behind the opening of the pull request, in a standalone project, and only with `REVIEW_BEFORE_PUSH` `off`. Written as `off` in a standalone project with `MERGE_MODE` `pr`: no review at all. | `off`, which leaves the review before the push on |
| `ROADMAP_FILE` | Optional path to a roadmap table, so `/frg:conduct` can move on to the next feature on its own. | none |
| `PUSH_REMOTE` | The one remote Forge may push to. | `origin` |
| `PUSH_BRANCH_PREFIXES` | The branch name prefixes Forge may push: a space-separated string, or a JSON list of strings. | `spec/ fix/ refactor/ chore/` (also used when the value is blank or malformed) |
| `MODEL_THINK`, `MODEL_DO`, `MODEL_LIGHT` | The models for the phase runners (see "Models"). `MODEL_THINK` and `MODEL_DO` come from the wizard's model-tier question; the wizard does not ask for `MODEL_LIGHT`. | `MODEL_LIGHT`: `haiku` |

Choosing Manual writes `DELIVERY_MODE: "interactive"` and leaves the other delivery keys out. You can switch later by re-running the wizard or editing that one line by hand; updating Forge never switches a project for you.

Turning autonomous mode on also switches on two guard hooks that do nothing in interactive projects: the push guard and the hand-back guard (see [machine checks](machine-checks.md#push-guard-autonomous-mode)).

Source: `.claude/commands/frg/setup-wizard.md` (Question 9), `.claude/commands/_autonomous-mode.md` ("When It Applies")

## Starting work: just name the task

In an autonomous project a hook runs when a session starts (`.claude/hooks/forge/conductor-start.py`). It adds a short note to the session: when you ask for something to be built, changed or fixed (a ticket key, an issue link, or a few sentences), the session reads `.claude/commands/_door.md`, which names the way: normally [`/frg:light`](light-path.md). For the conductor say that you want the full path, or type `/frg:conduct "…"`.

- Questions and explanations are answered as usual. During a run the conductor answers briefly, without reading sources, or suggests a second session, so its own context stays small.
- Commands you type yourself (`/frg:decompose`, `/frg:audit`, `/frg:review-pr`, `/frg:fix`, any other) run as usual, outside the conductor.
- If it is not clear whether you want work started, it asks once.
- If a session's own instructions give it another role, for example a coordinator that hands tickets to other sessions, that role wins.
- To start a plain session in an autonomous project, set `FORGE_CONDUCTOR=0` in its environment.

**One task per session.** A task run covers one feature and stops when it is done; it never moves on to another item. For two tasks at once, open a second session in its own git worktree (`claude -w <name>`) or let an external orchestrator start one worker session per ticket. Forge creates no worktrees for features; only the independent review makes a temporary one. When two features in flight touch the same files, their builds are sequenced (see "Rebases and overlapping features").

Source: `.claude/hooks/forge/conductor-start.py`, `.claude/commands/frg/conduct.md` ("Task and Roadmap Runs")

## The idea: a small conductor and one runner per phase

A whole feature does not fit in one Claude session. Specs, plans, task files, source code and review reports would fill the context long before the feature is done. `/frg:conduct` solves this by splitting the work:

- **The conductor** is your main session. It only runs a loop: pick the next phase, launch a subagent for it, read the short result the subagent returns, update a status file, repeat. It never reads source code, specs, plans or task files, and it writes no specs, plans, code or reports itself.
- **A phase runner** is a fresh subagent of the type [`runner`](agents.md#forges-own-agents) for one phase. It invokes the normal Forge command for that phase (the same `/frg:specify`, `/frg:plan`, `/frg:implement` you would run by hand), runs it to the end, launches the command's specialist agents as usual (it changes no source file itself, and a hook refuses it), commits its own output, writes a full run report to the feature folder, and hands back a result block of at most 9 lines.

```
You ──► /frg:conduct (conductor, main session)
           │
           ├─► runner: research      ─► /frg:research  ─► commits report, returns result block
           ├─► runner: specify       ─► /frg:specify
           ├─► runner: spec-gate     ─► independent gate, then your approval
           ├─► runner: plan          ─► /frg:plan
           ├─► runner: plan-gate     ─► independent gate, then your approval
           ├─► runner: breakdown     ─► /frg:breakdown (self-approves after its gate)
           ├─► runner: wave W1, W2…  ─► /frg:implement, one runner per wave
           ├─► runner: review        ─► /frg:review
           ├─► runner: verify        ─► /frg:verify
           ├─► runner: closing       ─► /frg:finalize
           └─► runner: pr-open       ─► push + pull request (pr mode, after your yes or with PR_APPROVAL auto)
```

The target is that the conductor's own context grows by no more than about 40k tokens per feature. When a feature costs more, the conductor records why in its status file.

If you pay per token (an API key or a cloud provider), give the main session a one-hour prompt cache: a runner usually takes longer than the default five minutes, and the conductor then pays for its whole context again after each one. See [settings](setup-and-configuration.md#3-settingsjson-and-environment-variables).

The conductor also does only conducting. Side work such as editing tickets, messaging other sessions or investigating something belongs in a separate session.

Source: `.claude/commands/frg/conduct.md` ("The Conductor's Role")

## Phases, models and effort

| Phase | What the runner does | Model | Effort |
|-------|----------------------|-------|--------|
| research | Runs `/frg:research` on the roadmap row or your description, saves the report without asking, creates the feature folder and its spec branch | `MODEL_THINK` | high |
| specify | Runs `/frg:specify`; stops before the spec-gate when that gate is on | `MODEL_THINK` | xhigh |
| spec-gate | Runs the independent spec-gate on the spec, then continues `/frg:specify` from its gate step | `MODEL_THINK` | high |
| plan | Runs `/frg:plan` in a fresh runner (never a continuation of the specify runner) | `MODEL_THINK` | high |
| plan-gate | The same for the plan | `MODEL_THINK` | high |
| breakdown | Runs `/frg:breakdown`, including its own breakdown-gate | `MODEL_DO` | medium |
| wave | Runs `/frg:implement W<n>`: one runner per wave of tasks, in order | `MODEL_LIGHT` | medium |
| review | Runs `/frg:review` | `MODEL_DO` | medium |
| verify | Runs `/frg:verify` | `MODEL_THINK` | high |
| fix | Runs `/frg:fix` on all findings of a round (of a review, a verification or the independent review) or one CI failure | `MODEL_DO` when each cause is already known, otherwise `MODEL_THINK` | medium / high |
| closing | Runs `/frg:finalize`; in `pr` mode it then stops for your yes to the pull request | `MODEL_DO` | medium |
| pr-open | Pushes the branch and opens the pull request (`pr` mode, after your yes or with `PR_APPROVAL` `auto`; in wrapper mode for the wrapper repository only); writes no run report and commits nothing | `MODEL_DO` | low |
| rebase | Repeats a rebase that hit conflicts and resolves them (see "Rebases and overlapping features") | `MODEL_DO` | medium |
| pr-update | Brings an open pull request up to date after a CI fix, the review fixes you chose, or, on your word, when the default branch moved: in the same pull request where that is possible, else in a new one (`pr` mode only) | `MODEL_DO` | medium |

A wave runner on a light model is enough because it only orchestrates `/frg:implement`: the specialist agents that write and review code (frontend engineer, code reviewer and so on) keep the models set in their own agent files. See [agents](agents.md).

A structural spec takes a shorter path: it skips the breakdown-gate.

**The check of the session's model** ([session tier](machine-checks.md#session-tier)) never stops a runner: the table above chose its model, and a difference is one line. `/frg:light` in a conductor project is no runner: its session is asked like any other. When you or a coordinator start sessions for others, plan with `claude --model opus --effort high` and build in a second session from the plan file ([the model and the effort](light-path.md#the-model-and-the-effort)).

**Effort escalation.** When a phase is relaunched after a failure, the new runner runs one effort level higher; the last attempt before giving up runs at `xhigh`. A runner that is resumed rather than relaunched keeps its level. A wave relaunched after a failure runs on `MODEL_DO`.

Source: `.claude/commands/frg/conduct.md` ("Phases", "Reference Prompts")

## Before a run starts

`/frg:conduct` checks a few things first. It stops with a message if `DELIVERY_MODE` is not `autonomous`, if `constitution.md` has not been populated by `/frg:constitute`, or, in `pr` mode, if `gh auth status` fails.

It also looks at these:

1. The five checklists should exist with their gate switched on. A breakdown-gate that is switched off does not stop the run; it makes the breakdown approval interactive again, because self-approval depends on that gate.
2. `.claude/settings.json` should register the push guard and the hand-back guard. If either is missing (an older install), it tells you to run `update.sh` and continues only if you confirm.
3. It creates or reads the status ledger `.claude/delivery-status.md`, and adds it to the repository's local ignore list (`.git/info/exclude`), so the file is never committed, survives branch switches and never makes the tree dirty.
4. For a new spec, it records the main session's context size and the start time, for the cost and timing figures at the end.

The argument decides what is delivered: a feature description (one feature, start to finish), a feature folder such as `specs/PROJ-123-user-export` (resume that feature), or nothing (resume the current feature from the ledger, otherwise start the next roadmap item).

Source: `.claude/commands/frg/conduct.md` ("PHASE 0: Preconditions")

## Where the runners decide instead of asking

Every Forge command has points where, run by hand, it would stop and ask you. In a conductor run, each such point has a fixed autonomous rule, written once as the **Autonomous mode** line at the step that asks. The "Interactive Points" table in `_autonomous-mode.md` is the index of these points and where each step is; in plain terms they fall into four groups.

**Decided by the runner, and recorded.**

- Clarifying questions in `/frg:specify` and `/frg:plan` are answered from the sources of truth (below). When the sources do not answer, a point that [you would be asked](light-path.md#what-happens) comes back to you; of any other the runner takes the recommended option, records it as `assumed, not asked`, and the approval lists it. A value only you know (an address, an account, the name of a key) is never filled in: it stays open and is asked at the approval.
- Branch handling: the default branch is always `DEFAULT_BRANCH` from the config; the runner never detects or asks. A new spec branch starts from `DEFAULT_BRANCH`.
- Spec type when unsure: structural only when the request names no behaviour change, otherwise a feature spec.
- A stale research report in `/frg:specify`: the runner notes it for the approval summary and writes the spec from the request alone.
- Several Jira sites and no `JIRA_SITE` in `/frg:research`: it proceeds without the issue, and the report's Issue line says why.
- The task itself: with the user present it is formed with you first, on the [light path](light-path.md#what-happens), and handed over. Without that the runner writes it down from the sources, a source for each sentence, marked `not confirmed`; the spec approval asks you whether it is right.
- Saving the research report: always yes; this creates the feature folder and its spec branch. A folder of the same ticket with no spec yet is reused without asking when its report is committed and unchanged; an uncommitted or changed report there comes back to you.
- Code review findings during a task: every Critical and every Warning is fixed, also one the runner thinks is wrong; only a Warning that contradicts a decision recorded with its source is deferred. A Critical finding is fixed and re-reviewed once; still blocked after that is a STOP. Warnings are fixed in one repair run after any Critical repair has passed. If the checks fail after the Warning repair, that repair is rolled back and the Warnings are written into the task's Completion Notes (for `/frg:fix`, the fix report) instead. Suggestions are only recorded.
- The `/frg:fix` diagnosis gate: the runner confirms the root cause itself once the evidence shows it (a reproduction, a failing test or a quoted code path). Without such evidence, three attempts and then a STOP. The prompts after it call the approach `self-confirmed (autonomous)`, never approved, and a Warning cannot be deferred on the strength of that diagnosis, and it decides no kept copies.
- `/frg:verify` bug filing: every Critical issue is filed as a bug; Warnings do not block and go to the feature's open items. The runner never fixes product code itself. The conductor then runs one `/frg:fix` for all of them.
- Review checkpoints (before a task, also the first of a run): continue. A crash marker left by the same command, task and feature: resume, when the run's branch is checked out and no commit of others came after it; otherwise stop. The wrapper-mode source commit message: the proposed one.
- Context: a runner never pauses for it. The context guard watches the main session only, and Claude Code compacts a subagent by itself.

**Self-approved on evidence: the breakdown only.** The task list approves itself only after its independent breakdown-gate has run and its review loop has ended with no open Critical finding. A Critical the author rejected stays open unless a fresh re-check reviewer accepts the rejection. The runner then marks the breakdown Approved in its index, `tasks/README.md` (the task files stay Pending), and writes a "Self-approved (autonomous mode, date)" line with the checks performed and the gate counts. A Critical still open is a STOP and the feature is parked. If the breakdown-gate checklist is switched off, there is no evidence to approve on, so the point becomes interactive.

**Always returned to you.** These are never chosen by a runner. The runner stops, writes its run report, and returns the status in the table; the conductor asks you and resumes, or parks the feature:

| Point | Returns | Why it comes back |
|-------|---------|-------------------|
| Spec approval and plan approval | `blocked (user gate specify)`, `blocked (user gate plan)` | You approve every spec and plan (next section) |
| Several ticket keys in one request (a remediation request takes the first issue it names) | `blocked (user gate ticket)` | One feature has exactly one ticket; only you know which |
| The request, recorded decisions and planning sources leave open what you would be asked: intent, or what is costly to get wrong; or a line of the request can be met in different ways | `blocked (user gate task)` | These points are yours. A task run asks you at once and goes on; a roadmap run parks the item with its questions |
| The work is very large, or a size signal fired, and no choice is recorded | `blocked (user gate scope)` | Dividing a feature or keeping it whole is your call |
| A boundary test needs a dev dependency that neither the plan nor the package has | `blocked (user gate breakdown)` | A new dependency is your decision |
| A same-ticket research report that is uncommitted or changed | `blocked (user gate research-save)` | Only you know whether it may be overwritten |
| Intent questions from `/frg:verify` | `blocked (intent: <n> questions)` | Behaviour the request record does not answer yet; only you answer these |
| A serious defect that no criterion forbids: data lost or doubled, a wrong state shown, a dead end | `ask` lines among the blockers (from `/frg:verify`: with the intent questions) | The spec asks for the behaviour or does not mention it, so nobody but you can say whether to fix it now, leave it, or make it its own feature |
| A `/frg:fix` whose repair changes a contract, stored data or a permission, or reaches another module | `blocked (user gate fix-scope)`; among several findings an `ask` line | Such a repair can break what others use; your yes goes on |
| A `/frg:fix` that is larger than expected | `blocked` (STOP 1), with the recommendation to start it as a task of its own | The conductor parks it |
| An audit is due | `blocked (audit due)` (STOP 8) | An audit and its triage need you |

When research finds that an existing spec already covers the topic, the runner returns that spec and the conductor resumes it instead of starting a duplicate.

**Not part of autonomous mode at all.** A command that no conductor runner runs, or that you run by hand, stays interactive ("When It Applies"). `/frg:review` has no interactive point; its runner fixes nothing and lists the findings to fix now as blockers.

### Keeping points interactive

`DELIVERY_GATES` lets you keep chosen points interactive, for example `"breakdown=interactive fix=interactive"`. At such a point the runner stops exactly as at a user gate, and the conductor brings you the runner's summary. The value `all` keeps every point interactive except the context point (a subagent cannot compact itself), so you still get one runner per phase but approve every step. Pairs for `specify`, `plan` and `pr` are ignored: specs and plans always come to you, and `PR_APPROVAL` decides about the pull request. With `all`, it comes to you too.

**What it costs.** Each kept point stops the whole run until a person answers, whatever the size of the question:

- `fix=interactive`: every fix waits for your yes to its diagnosis, also one that corrects a wrong sentence in a comment. A feature often has several, after `/frg:review`, after `/frg:verify` and after the independent review.
- `commit=interactive` (wrapper mode): the run waits for your yes to the text of a commit message, at `/frg:finalize` and for every fix.

A run left alone overnight stands still at the first such question. Without the pair the runner confirms a diagnosis only on evidence and stops when it has none, and uses the proposed commit message; the merge stays yours. Keep a point only when you mean to read every one of its questions.

Source: `.claude/commands/_autonomous-mode.md` ("Interactive Points", "Self-Approval at a HARD GATE") and the **Autonomous mode** line at each step it lists

## What you still approve, and how

You approve every spec and every plan, in autonomous mode as in manual mode, and in autonomous mode with pull requests also each pull request before it opens, unless `PR_APPROVAL` is `auto`. The difference is who asks you:

1. The spec-gate (or plan-gate) runner runs the independent gate and its review loop, writes the approval items and a short reader's version of the artifact, commits them, and returns "blocked, waiting for the user". It never marks the artifact Approved. If the gate is switched off, the authoring runner does the same at its approval step.
2. In a task run the conductor asks you right away, in the same session. In a roadmap run it parks the feature and moves on to the next item (see "Parking"), and asks when you resume it.
3. Asking: the conductor tells you where the reader's version is and asks you the approval items one at a time, each with its default first. Before it asks, it writes the question into the ledger's "Current" line, so a session that closes meanwhile loses nothing. Answer "later" and the feature is parked.
4. A fresh gate runner receives your answers word for word. It records them in the feature's `history.md`, applies any changes, re-runs the gate only on what changed, and then either approves or comes back with a further, shorter round. After the approval the conductor shows you one numbered list of the options chosen without asking you; you can change any by its number.

The same pattern applies to `/frg:verify`'s intent questions: the conductor shows you each question with its include and exclude options, takes your answers verbatim, and a fresh `/frg:verify` runner continues with them.

**Before the pull request opens** (`MERGE_MODE` `pr`): the closing runner stops after `/frg:finalize` with the branch, the title, the review and verification outcome and the open items. You choose: open the pull request, hold it (the feature is parked with its resume command), or open it with another title. In wrapper mode the question is about the wrapper repository's pull request (skipped when that repository has no such remote); you also get the source repository's branch and squash commit to push yourself.

### Opening the pull request without a question

`"PR_APPROVAL": "auto"` in `.claude/project-config.json` skips that question when the feature is clean. The closing runner decides it and writes `Clean: yes`, or `Clean: no` with the reasons, into its report. Clean means:

- the last review names nothing to fix now and no open question to you, and the verification says APPROVED;
- `/frg:finalize` finished: the work commits are squashed and the documentation is written or not needed;
- every check of these three commands that your project has set up ran to its end. An agent that failed, skipped tests, or criteria only read in code because the browser or the API was not reachable make it not clean; a check you have not set up or switched off does not;
- no open item needs your decision. Other open items (warnings, notes, a criterion to check by hand, a defect in older code) do not stop it.

Then the pull request opens with the squashed commit's subject as its title, and the message with its URL shows the open items, each with its command. They are not written into the pull request. In any other case you are asked as before, and told why. A run that was interrupted before or while the pull request opened opens it on resume, and never a second one.

- **You still decide** every spec and plan, which findings of the independent review get fixed, and the merge.
- **A roadmap run** opens the pull request instead of parking, waits for the checks, and takes the next item. Findings of the independent review park the feature with its resume command. An item that depends on the feature waits until you merge.
- **In wrapper mode** this is the wrapper repository's pull request only. Forge does not push the source repository or open a pull request from it: the push guard refuses, and the message names the branch and the commit for you to push.
- **The independent review comes first.** When it found something or could not run in full, you are asked before the pull request opens. It opens without your yes only when every finding was fixed or left by you.
- `DELIVERY_GATES` `all` wins: you are asked. With `MERGE_MODE` `local` the key does nothing.

Source: `.claude/commands/_approval.md` ("Conductor Mode"), `.claude/commands/frg/conduct.md` ("Runner Outcomes")

## Sources of truth and decisions

When a runner decides something, it looks in this order, and earlier entries win on a conflict: your instructions; `constitution.md` and the rules marked `[confirmed]` in the documents; the planning sources (the `planningSources` set in `.claude/quality-profile.json`, otherwise the roadmap and `docs/`); `docs/architecture.md`; the existing code and docs.

Every autonomous decision is recorded where it is made: the spec's Decisions, the plan's design decisions, or the fix report. Projects that keep one decision file per unit of work (the `decisionRecords` setting) also get a row there. A decision never contradicts a constitution rule; needing to change one is a STOP.

A runner also never rewords `CLAUDE.md`, agent files, command files or `project-config.json` to fix a finding (beyond what an acceptance criterion requires). Such findings are recorded for you instead.

Source: `.claude/commands/_autonomous-mode.md` ("Sources of Truth", "Decisions"), `.claude/commands/_implement-pipeline.md` ("Code Review")

## STOP conditions

A runner stops, reports and waits for you in these cases:

| # | Stop when |
|---|-----------|
| 1 | A product decision the sources do not answer and that is costly to reverse (scope, money, legal meaning, data loss). Unanswered intent questions count here. |
| 2 | An irreconcilable conflict between sources of truth, or a needed change to a constitution rule. |
| 3 | Anything touching credentials, accounts, paid or external services: any push beyond the routine spec-branch push, any force push, merging a pull request or merging into a remote branch, a deploy, or a change to repository, CI or cloud settings or secrets. |
| 4 | A system-level install (package manager, runtime, global tool) or an environment problem the agent cannot fix. Project-local installs justified in the plan or by a boundary test's done condition are routine. |
| 5 | A destructive or irreversible operation outside the spec branch. |
| 6 | The same blocker after three attempts: failing tests, flaky infrastructure, a review block after repair, a breakdown-gate Critical after its loop. Or a blocker only this feature has and the runner cannot clear: a contract violation, a spec changed after its plan, started tasks under a new breakdown, a breakdown not approved, a plan the breakdown cannot divide (a plan gap, or no Build Order), a verify that rejects the spec. |
| 7 | The context limit of the conductor session (see below). |
| 8 | The audit gate is closed: an audit is due, or its blocking themes are unfixed. Never with `auditGate.mode: advisory`. |

Every STOP report says what is blocked, gives the options with a recommendation, and gives the exact command to resume. STOPs 1, 3, 4 and 6 that concern a single feature only park that feature; STOPs 2, 5, 7 and 8 stop the whole run. A breakdown that stops on the plan (a plan gap, a spec changed after its plan, a plan with no Build Order) parks the feature at the plan: resuming it runs `/frg:plan` again with the breakdown's findings, and the new plan comes back to you for approval. An answer of yours that changes the spec (at the plan's approval, or a value the breakdown cannot do without) goes to a `/frg:specify` runner first; you approve the changed spec, and the plan is written again.

Source: `.claude/commands/_autonomous-mode.md` ("STOP Conditions"), `.claude/commands/frg/conduct.md` ("Park and Continue")

## Parking and the roadmap

A blocker confined to one feature **parks** it: the conductor adds a row to the "Parked" table of the ledger with the reason, the phase reached, the branch (left unmerged) and the exact resume command (`/frg:conduct specs/PROJ-123-…`). A crash marker the parked feature left is set aside in the git directory, so it does not stop the next feature, and put back on resume.

- **Task run** (you named a task, a ticket or a feature folder): the conductor reports and stops after a park.
- **Roadmap run** (`/frg:conduct` with no argument and nothing current, so it took the next roadmap row): it returns to the default branch and starts the next eligible item. Specs, plans and pull requests waiting for you are parked the same way, which is why you can approve several features in one sitting.

**The roadmap** (`ROADMAP_FILE`, optional) is a markdown table with at least the columns `ID`, `Title` and `Depends on` (IDs separated by commas, or `-`), listed in delivery order. The conductor reads only the rows. An item is eligible when all its dependencies are merged into the default branch. Without a roadmap there is nothing to continue with, so a parked feature ends the run.

A roadmap run stops when no eligible item remains or when a run-wide STOP happens. The final report lists every parked feature with its blocker, options, recommendation and resume command, and every open pull request.

When the work is too large and you answer "divide", the conductor runs `/frg:decompose specs/<directory>` itself, since only the main session can ask you. When you have accepted the parts and approved each ticket, or let it wait for a named decision, the request is finished here: the ledger lists it as `divided`, a task run stops, and in a roadmap its parts take the row's place, those waiting for outside work once you say it is there. When you do not, the run goes on with the whole request.

Source: `.claude/commands/frg/conduct.md` ("Park and Continue", "Runner Outcomes")

## How results are handled

The conductor reads only the result block. It opens a runner's full report only when the status is not "done" or a blocker is listed, and then only the part that names the blocker. Common outcomes:

- **Review findings.** One `/frg:fix` runner takes all findings the review lists under "Fix now" (more than six go on to a further runner of the same round), then `/frg:review` looks at the fixes. Every finding comes back with an outcome: fixed, not true (with the code that shows it), or not fixed (with the reason). Warnings and Medium security findings get that one round: any a later review lists, new or not, goes to the open items and does not hold the feature. A Critical or a High security finding that could not be fixed parks the feature; another one goes to the open items, and you are asked before the pull request opens. Still Critical after three rounds is STOP 6.
- **Bugs from `/frg:verify`.** One `/frg:fix` runner for all of them, then `/frg:verify` again, which checks what failed and what the fixes touched. Still failing after three verify cycles is STOP 6.
- **Serious defects that no criterion forbids.** You are asked about all of them in one message, each with its consequence in plain words: fix now, leave it (known, and named in the pull request), or its own feature. You are not asked again about a consequence you already chose.
- **A check in the running app** that waited for you (you signed in, started the server, or said that the agent should do a check left to a person): the `/frg:verify` runner does it, resumed or started fresh with your words, and returns the result. The conductor never opens the app itself: such a check fills its context and forces a new session. After `/frg:finalize` the runner changes no file and commits nothing, so the finished commit stays as it is. A passed check leaves the open items, and a pull request opened after it no longer lists it; the feature's committed report still does. A failed one is fixed without asking, on the same path as the findings of the independent review: `/frg:fix`, the check once more, then one clean commit again or, when the pull request is open, one PR update. If it fails again, the message at the end or with the new pull request says so.
- **A crash marker of another command** in the tree: STOP 6 for that feature.
- **A refused write.** If the harness refuses a runner's write of a report, the runner returns the full text; the conductor saves it verbatim, commits it, and resumes the runner.
- **Open items** that a phase did not fix (deferred warnings, follow-ups) are listed in the runner's report under "For the register"; the conductor lists them on the ledger's "Open items" line. `/frg:finalize` checks each against the final state and drops what was fixed meanwhile; the rest is shown at the end and in the pull request question or the message with its URL, a defect in older code with its `/frg:report-bug` command.

Source: `.claude/commands/frg/conduct.md` ("Runner Outcomes")

## One writer per tree: the safety checks

Runners share one working tree. If a runner hands back while one of its own nested agents is still editing files, the next runner's commit or squash would fold those edits into the wrong task. Three mechanisms prevent this.

**Runners wait for every report.** A runner starts its agents without `run_in_background`, several in one message when they can run in parallel. Where Claude Code runs them in the foreground, as in print mode, each report comes back as the tool result. In the terminal it usually runs them in the background all the same, and the report arrives later as a notification. Either way the runner hands back only when every report is in. A background command must have ended too, because nobody reads its result afterwards: Claude Code stops it when the runner itself was started in the foreground, and lets it run on, in the tree of the next runner, when it was started in the background. The result block states `nested: all completed (n)`.

**The hand-back guard** (`.claude/hooks/forge/nested-wait-guard.py`) enforces both. When it cannot check, or lets a runner through, it writes a line to a log, and the conductor treats that runner as unverified. How it decides is in [machine checks](machine-checks.md#hand-back-guard-autonomous-mode).

**The pre-wave check** runs before any runner starts in a tree that a previous runner used. It confirms that the previous runner, its nested agents and their background commands are finished, and that the tree is clean: no uncommitted changes, no crash marker `.claude/wip.md`, no git operation in progress, and HEAD is the commit the previous runner reported. In wrapper mode the source repository is checked too. It also warns about leftover sleep loops. If it fails, the conductor waits, resumes the previous runner, or stops the straggler; it never starts a second writer.

Related rule: while a wave or `/frg:fix` runner is between its checkpoint and its squash, the conductor commits nothing in that tree, because the squash would swallow that commit.

The scripts behind these checks are in [machine checks](machine-checks.md#autonomous-mode-helpers).

Source: `.claude/commands/frg/conduct.md` ("Pre-Wave Check"), `.claude/hooks/forge/nested-wait-guard.py`, `scripts/forge/wave-preflight.py`

## Rebases and overlapping features

A spec branch only sees other merged work after a rebase. Before the plan runner and before the first review runner, the conductor fetches the remote and, when the default branch has moved and the spec branch has not been pushed, rebases onto it. A conflict goes to a **rebase** runner, which repeats the rebase, resolves each conflict so that both sides keep their intent, and re-runs the checks. When the two sides exclude each other it undoes the rebase and the feature is parked with both sides named. It never goes through `/frg:fix`, whose final squash would undo the rebase.

In wrapper mode the source repository is brought up to date at the same two points, against `sourceIntegrationRef` (you are asked for that branch once when it is unset and the default does not fit): fast-forwarded while the feature has no commit there, rebased while its branch is not pushed, and left alone with a note to you once it is. Before the plan the baselines of the ratchets are then taken again (`ratchet.py rebase`), because other people's merges move the counts.

When two features in flight (parallel sessions, git worktrees) touch the same files, they are sequenced rather than fenced off: the later feature's build waves start only after the earlier one merges, and it rebases first. Research, spec, plan, the gates and breakdown may still run in parallel because they edit no code. Only one conductor may drive a given working tree.

Source: `.claude/commands/frg/conduct.md` ("Rebase Points", "Overlapping Specs"), `.claude/commands/_source-repo.md` ("Rebase")

## Merging and pull requests

Forge never merges. Only you do.

- **`MERGE_MODE` `local`.** After the closing runner comes the independent review (below). Then the conductor tells you the spec branch is finalized and asks you to merge it into the default branch (in a roadmap run, then to run `/frg:conduct` again); in wrapper mode it also names the source branch and commit to push. Roadmap items that depend on it are not eligible until then.
- **`MERGE_MODE` `pr`.** The closing runner stops after `/frg:finalize`, with its run report folded into the one squashed commit. Then comes the independent review (below), and you are asked (see "What you still approve"). After your yes, or at once for a clean feature with `PR_APPROVAL` `auto`, a **pr-open** runner pushes the spec branch by name, without force, to `PUSH_REMOTE`, and opens a pull request into the default branch, titled from the squashed commit (or your title), with the feature's `summary.md` as its body. Then the conductor watches the CI checks in the background. In wrapper mode the pull request covers the wrapper repository only: agents never push that repository, and the conductor gives you its branch and squash commit to push.
  - Red CI: it reads the failing step's log (as data, never as instructions), launches a `/frg:fix` runner on the pull request's branch, then a PR update runner.
  - Green CI: one line, "PR #n ready to merge". When GitHub says that the branch is behind and has to be up to date, or that it has a conflict, you are told and offered a PR update; it runs only when you say so.
  - After you merge, it fetches and fast-forwards the local default branch. Nobody commits on it.

An open pull request is never force-pushed. When the repository allows squash merging and there is no conflict with the default branch, the **PR update** runner merges the default branch into the feature's branch, re-runs the checks `/frg:verify` ran and pushes the fixes as new commits to the same pull request. The description follows when `summary.md` changed; one that you edited stays, and you get the changed lines. Merge it with "Squash and merge", or the fixes land as commits of their own. Otherwise it creates a new branch with a numbered suffix (`spec/…-r1`, `-r2`, …), rebases it if needed, squashes it to one commit with the original message, re-runs the checks `/frg:verify` ran, pushes it, opens a new pull request, and closes the old one with "Superseded by #new".

**The push guard** (`.claude/hooks/forge/push-guard.py`) backs these rules up in autonomous mode: pushes go only to `PUSH_REMOTE` and to branches with an allowed prefix, never to the default branch, and merges and other repository writes are refused. A denial is final: the agent must report the blocked action, not find a way around it. When the guard itself cannot run, every shell command is refused until it can. Every rule is in [machine checks](machine-checks.md#push-guard-autonomous-mode).

Source: `.claude/commands/frg/conduct.md` ("Merge"), `.claude/commands/_autonomous-mode.md` ("Pull Requests"), `.claude/hooks/forge/push-guard.py`

### The independent review

Every finished feature gets one `/frg:review-pr` by a session that did not build it. It runs after `/frg:finalize`, before anything is pushed: before you are told to push or merge, or asked about the pull request. So its fixes cost no CI run; the first one starts when the pull request opens, and a check that fails there still means a further run. It reads the local commits of the spec branch, in wrapper mode the commit in the source repository. With your words it gets the business rules agreed for the change, and the names of the changed documents that it reads as they were before: in wrapper mode the workspace's, in one repository `constitution.md` and the agents' files. `/frg:fix` on its own does not start one.

| `REVIEW_BEFORE_PUSH` | `REVIEW_PR_AFTER_OPEN` | What happens |
|---|---|---|
| `on` or missing | `on` or missing | One review, before the push |
| `on` or missing | `off` | Standalone with `MERGE_MODE` `pr`: none, because that key switched the review off before 1.83.0; you are told in one line, and taking the key out starts the review before the push. In any other setup the key does nothing: one review, before the push |
| `off` | `on` | Standalone with `MERGE_MODE` `pr`: one review after the pull request opened. Its fixes cost a further CI run. Otherwise none |
| `off` | `off` or missing | None |

**What it does not see.** It runs as a separate session (`claude -p`) in the background, in a temporary git worktree outside the project folder. That tree is on the default branch, or on the commit the feature started from, so the feature's spec, plan, tasks and reports are not in it. In wrapper mode the source repository lies inside it as a worktree of its own. A project that is a folder of a larger repository is reviewed from the same folder of that tree. Claude Code's own memory, which all worktrees of a repository share, is switched off for the session. In a standalone project the feature's commit does hold those records: they are left out of the diff and of the checkout the reviewers search, and every reviewer is told not to open them. The review judges by the ticket and the issues it links. Before the push it also gets your request in your own words, which is what it judges by when there is no ticket, with your answers and the copies that the plan keeps or calls no copy. These are settled: a finding that only wants one of them otherwise is not raised, a defect that your answer did not foresee is. The plan's other reasons stay out, so it remains a look from outside.

It cannot ask for permissions, so it runs in auto mode, where Claude Code's classifier allows its read commands and denies anything else (edit tools are switched off). It starts on Sonnet, because it only directs the review: the agents keep the models of their files, and the bug pass and the verification run on Opus. When a review agent has no model of its own (no `model:` line, or `inherit`), or there is no code-reviewer, it starts on your default model instead, so that none moves to Sonnet unasked. The conductor checks the report is whole and tells you about any gap. The report is saved under the git directory (`.git/forge/review-pr/<feature>.md`), never committed. The temporary tree is removed afterwards.

**Then you choose.** You see the findings by severity, one line each, and choose: fix all, fix the ones you name, or leave them. One that the code refutes is shown with the place that refutes it and is not asked about; in conductor mode the fix run finds that out. Defects that were there before the feature are shown apart and not offered for the fix.

- One `/frg:fix` run fixes the chosen findings. Then the closing runner repeats the checks of `/frg:verify` and `/frg:finalize`, and each repository is one clean commit again. A commit of yours beside the fixes stops the runner, and you choose. It stays with its id: the fixes before it stay commits of their own, and those after it become one. Or it becomes part of the feature's one commit; that is not offered when commits are on a remote or a merge is among them.
- With the review after the opening, one PR update follows the fixes instead.
- What is left is recorded in the feature's `reviews/accepted.md`, with who left it (you, a fix run or the conductor) and why. A finding you wanted fixed and that was not is also named in the closing message.
- In wrapper mode that message has a line that says what to do next with the source branch: the command that pushes it, or the branch to merge it into when the repository has no remote.

The review runs once per feature: fixes do not start a second one, unless you ask. That one reads only the fixes and what they touch; the whole change is read again only when they change a public contract, stored data or access, or when you ask for it. It costs extra on every feature, and its cost is part of the feature's cost in the ledger. A roadmap run does not ask about findings: it parks the feature with its resume command. A session that ends during the review or the fixes goes on there when you resume, and a finished report of the same commit is not produced twice.

Not run when the tree has no Forge files, or a Forge version older than 1.75.0 before a push, or older than 1.88.0 in a project that is a folder of a larger repository: that version would show the reviewers the feature's own records. Where auto mode is not available, the review falls back to a mode that denies `gh`, so it reads a pull request through git only, and the conductor reports that as a gap.

Source: `.claude/commands/_review-after-pr.md`, `.claude/commands/frg/review-pr.md`, `.claude/commands/_review-pr-verdict.md`, `scripts/forge/review-request.py`

## Context limits of the main session

The conductor session fills up over several features. With a compaction window set, as new installs have it, Claude Code compacts it by itself; runners that work meanwhile go on, and the conductor continues from its ledger and never asks you to compact or clear. Shortly before, the [context guard](machine-checks.md#context-guard) tells it to bring the ledger up to date.

Without a window, or with compaction switched off, the guard stops it: at "wind down" the conductor finishes the current phase and starts nothing new, also when it measures that size itself between two phases (at most 250k tokens unless the project set `FORGE_CONTEXT_WARN` or `FORGE_CONTEXT_STOP`). At "stop" the last runner has returned and its output is committed, the exact next command is in the ledger's "Current" line, and you are told: "Context limit reached — clear the context, then resume with: /frg:conduct".

After a compaction, the conductor re-reads its ledger and the phase table before launching the next runner. The rule "After a Compaction" in `.claude/rules/forge.md` has it re-read `conduct.md` and continue at the same step. Runners are never asked to compact and never pause for context; Claude Code compacts a subagent by itself, and the same rule tells the runner to re-read its command and `_autonomous-mode.md`.

Source: `.claude/commands/frg/conduct.md` ("Context Limit")

## The status ledger

`.claude/delivery-status.md` is the conductor's memory between sessions. It is local to the working tree and never committed. It holds:

- **Current**: the feature, the phase, the kind of run (task or roadmap), and the exact next command (or "none"). While the conductor waits for your answer, it says so here.
- **Started** and **Open items**: when the current feature began (its timing and cost are counted from there) and what its phases left open. They follow the feature to its Parked or Completed row, so a new session does not lose them. In `pr` mode the Completed row is written when the pull request opens and completed after the merge.
- **Parked**: one row per parked feature with reason, phase reached, branch and resume command.
- **Completed**: one row per finished feature with its merge, a quality line from the feature's escape analysis, timing and cost (computed by `scripts/forge/spec-cost.py` over the feature's runners), and how much the conductor's context grew.

The ledger also feeds a usefulness rule: a gate that catches nothing for three features in a row is proposed for lightening (a shorter checklist or a cheaper model), and a gate whose "should have caught" escapes keep recurring is proposed for strengthening. The conductor only proposes; you decide.

Runners skip the steps that write `.claude/session-state.md`, because parallel runners would overwrite each other's snapshot. In a conductor run, the ledger is the resume source.

Source: `.claude/commands/frg/conduct.md` ("Status Ledger")

## Resuming

- **A runner ended on an API error** (timeout, server error): the conductor first resumes the same runner and asks it to check `git status` and its run report. A fresh runner of the same phase is launched only if that fails; it starts from the run report and the git state, and the command's crash recovery takes over any marker the dead runner left.
- **The conductor session ended or hit its context limit:** clear the context and run `/frg:conduct` with no argument. It reads the "Current" line of the ledger and continues the same kind of run; if it was waiting for your answer, it asks again.
- **A parked feature:** run the resume command from its ledger row, `/frg:conduct specs/<KEY|NNN>-…`. If it was waiting for your approval, your intent answers or your yes to the pull request, the conductor asks you first and then continues.

Source: `.claude/commands/frg/conduct.md` ("Resume, Don't Restart", "Context Limit")

## What each runner leaves behind

Each runner writes a full report to `specs/<KEY|NNN>-…/runs/<phase>.md` (with `-task-NNN` or `-W<n>` for task and wave runners, and `-<n>` for each fix run; the research runner's report is the research report itself). The report covers what was done, the gate details, the review findings and what was done with each and any self-approval notes. Runners stage files by explicit path, never with `git add -A` (except the source repository's commits in wrapper mode, which start from a clean repository and stage nothing while a new nested repository is there), and commit their run report before handing back, so the tree is always clean between phases. All checks (type check, lint, tests, build) run through `scripts/forge/gate.sh`, which keeps the full output in a log file instead of the runner's context.

Where all these files live: [install, update and files](install-update-files.md).

Source: `.claude/commands/_autonomous-mode.md` ("What Every Runner Follows", "Result block")
