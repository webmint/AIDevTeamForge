# The normal way: `/frg:light`

You name a task in a session, by a ticket key or in your own words. You type no command. The session reads `.claude/commands/_door.md`. It first looks at what the ticket has in `specs/` already:

| What is there | What happens |
|---|---|
| A light task that is not finished | it goes on where it stopped; when it waits for your yes, you see the plan again |
| A light task you declined | you hear the reason and are asked whether to take it up again |
| A report, and you chose the light way for it | `/frg:light` goes on from the report |
| Work begun on the full path | the full path goes on |
| A change spec from before 1.82.0, not built | `/frg:light` builds it with its criteria and answers, and closes it |
| Divided work | it stops and names the parts |
| Finished work | it is history and is never written over; a new request on the same ticket gets a directory of its own beside it |

You can ask for the full path at any time: a light task that is not finished hands over its request, its report on the code and your answers, and you are not asked again.

New work goes by the first line that fits:

| Your request | Way |
|---|---|
| You ask for the full path, or nobody is there to answer (a roadmap) | the full path: `/frg:conduct` in conductor mode ([autonomous mode](autonomous-mode.md)), otherwise `/frg:research` and the commands after it ([spec to tasks](feature-flow-spec-to-tasks.md)) |
| Changes only text, colour or spacing | done at once, with the checks |
| Something does not do what it was built to do | `/frg:fix` ([other commands](other-commands.md#frgfix-bugs)) |
| Everything else, large or small | `/frg:light` |

This holds in both delivery modes. A session with a role of its own (a coordinator that hands out tickets) keeps it. You can also type `/frg:light "..."`.

## The model and the effort

The steps need different sessions:

| Steps | Model | Effort |
|---|---|---|
| Looking, forming the task, the plan | `MODEL_THINK` (default `opus`) | `high` |
| Building, the final review, closing | `MODEL_DO` (default `sonnet`) is enough | `medium` |

- **At every start** of the command, also for the next task in the same session, a script looks at what the session runs on, before anything is read. Below the first row the work stops, and you see what is missing and how to change it: a new session with `claude --model opus --effort high`, or here `/model` and `/effort`, each confirmed with `s` (this session only; Enter would save it as your default). Choosing the stronger model alone is not enough: the present Opus and Sonnet models start at effort `medium`. You may also go on as it is; your words then stand in the plan. More than the table asks for is always fine.
- **After your yes to the plan**, a session above the second row recommends a new one for the build: `claude --model sonnet --effort medium` with the request `/frg:light specs/<directory>`. The plan file holds all it needs. "Go on here" is a normal answer. A plan of one step and at most two product files is built where it was planned, without a question: there the two ways cost about the same. To give your yes in a cheaper session is fine too, as long as nothing in the plan changes.
- **Back to the planner**: while building, or in a repair, the scope, a contract, stored data or who has access would have to change. The session commits what is done, sets the plan to `Open` with what has to be decided, and the start's question about the model comes again. The same holds when you change the request after your yes, or the plan before it. Smaller corrections of the plan are made on the way.
- **The plan's head** says who did what: `**Planned by**` and `**Built by**`, one line for each session, written from what Claude Code reported.

**Whoever starts sessions for others** (a coordinator, a script): plan with `claude --model opus --effort high`, with the user there to answer; build in a second session with `claude --model sonnet --effort medium` and `/frg:light specs/<directory>`. A session started below the first row stops with its first message.

What is known: on one task, plans made at high effort led to better code than plans made on Sonnet at medium, and a plan from Opus at high, built by Sonnet at medium in a new session, came close to Opus for everything at about two thirds of the price. It was one task and one run each. How it works, and what the script cannot see: [session tier](machine-checks.md#session-tier).

## What happens

1. **Looking.** The session reads the request with every record it refers to and creates `specs/<directory>/` and the branch `spec/<directory>`. Then the agent `scout` reads the code in a context of its own and writes `research-report.md`: what exists, what is missing and what builds on it, what must change with counted places, what the request leaves open, what is needed from outside, what stops the changed action today, and what it searched and did not find. When the task touches something a user sees and your project names a design source, that is read too, before the first question. The session itself reads only what the decision hangs on. Staged files, or another task that was interrupted, are named first; your own uncommitted files stay out of its commits. When an audit is due (audit gate), it says so and asks; a light task counts for the gate like any other.
2. **Forming the task with you.** Every open point falls into one of three kinds:
   - **You are asked**: what the work is for, for whom, when it counts as done, what is left out, what is given up; and what is costly to get wrong: data lost, doubled or given another meaning, money, a contract, a new dependency, behaviour that stops somebody, who may see, edit or start something, and a business rule you confirmed before that would change or end.
   - **You are shown**: other differences that somebody will notice. Forge chooses and lists them by number; name a number to change one.
   - **Forge decides**: what nobody outside notices.

   A line of the request that can be met in different ways comes before all other questions ([an unclear line](#an-unclear-line)).

   What the ticket, an earlier answer, a recorded decision, a document or the code answers is not asked; only a costly rule that nothing but the code states is, when your request touches it. A difference between your request and the design source is always raised, asked or shown. With the first question you see what is missing, what changes, what depends on it and what is left alone. Questions come one at a time, the recommended answer first, and each option settles one thing. The first asks how far the task goes; for a gap in the code you are first asked whether it belongs to this task or is one of its own; the last asks what is not done, what is given up and what must be true before it goes live, as far as that is open. When an answer brings in an area that nobody has read, the scout reads it only if the way or a costly question depends on it; otherwise the plan checks it. "I do not know" is an answer: who decides is written down, and what depends on it is not built before that; only a missing value, such as an amount, becomes a required setting. "Do as you think" answers that one question: it is recorded as left to Forge. After it you are still asked about what is costly to get wrong, and once more what the work is for and when it counts as done; the rest Forge chooses. When you have only agreed twice, you get one open question without a recommendation. Questions with their options and your answers are copied into the record when they come, in your language, also where the project keeps its files in English. A point that needs no answer but can still hurt (time, volume, the order of going live) goes to the plan to be checked.
3. **The retelling and the way.** Only a formed task says how much work it is, so the way comes last. One message holds short parts: the task in one paragraph, as you would pass it on to a colleague; what you left to Forge, with the consequences; the numbered choices that you might want otherwise, the first what stops the changed action today and what still will, when anything does (the rest stands in the plan's approval); what was found so far of its reach (in the end more is usually changed); and one recommended way with its reason and the alternative. After a correction you see the whole again. You confirm or correct all of it in one answer. Up to large the way is light. Very large and the foundation exists: the full path. Very large and a foundation is missing: divide with `/frg:decompose`. A foundation is something the code has in no form and on which most of the rest of the request builds. A part that is usable alone, and for which the rest does not wait, is offered early as a task of its own, and the scale judges what remains. When you take another way than the recommended one, you are asked for your reason. When there was nothing to ask and the way is light, this is no stop of its own: the retelling opens the plan, and your yes to the plan confirms it. What you confirmed is recorded (`## Task`, `## Answers`) and goes with the work, whatever way follows; no later step asks it again, and the final review judges by it.
4. **The plan**, one page: the files it will touch, in as many steps as the work needs. Two agents that did not write it check it: `spec-reviewer` and `security-reviewer`. Both also say whether the correct result depends on something that no run in this working copy can show. They also look for decisions in it that your answers do not contain; what you should have been asked becomes a question. Then you see first, in short, what you decide: what is done and what it reaches, what is not done and stays as it is, what is given up and what is hard to undo, and each business rule that the task adds, changes or ends, in the words its document will hold ([business rules](setup-and-configuration.md#where-a-business-rule-goes)). Below it stand the details for whoever wants them: the assumptions as a numbered list, new dependencies and kept copies, what gets no test, what only shows after delivery, findings that were rejected, a check that did not happen. **No code is written before your yes**; a hook refuses it ([machine checks](machine-checks.md#runner-guard)). When a criterion, a limit, access or stored data changes after their check, by your answer or by the session, the two agents check that part again; a change of looks alone, and a correction that only does what one of them asked for, they do not. You see the changed plan before your yes counts. With a no, the plan is closed with your reason.
5. **Building**, step by step. Before each step the session makes sure that it has read the project's rules for the files of that step in full; what it has read since the last compaction it does not read again. Each criterion gets its test, then come the type check, the lint, the build and the tests, and a look at the running application when the change shows there. A script then compares the changed files with the plan as you approved it (`light-step.py check`; the approved page is the commit made at your yes). A file added later is listed with its reason, or you are asked when it changes behaviour nobody agreed to. A line of the file list that names files in words instead of paths is reported. Each step ends working and committed. When you change the request on the way, the plan is changed and committed as open again (your next yes then draws new borders), the changed part is checked again, and you are asked for your yes to the difference.
6. **The final review**, the same as on the full path and whole on every task: security, performance, tests, reuse, structure, comments, and a code review of the whole change. Each finding is checked against the code, then repaired or refused with the line that shows why. Every finding but Info, Low and Suggestion gets a line in the plan with what became of it; the close names one that has none. When another check forbids the repair and nothing satisfies both, the finding stays open and you decide. Whatever is changed after the review is checked again, in the application too. When the repairs change behaviour, stored data, access or a contract, the review looks at all of them once more.
7. **Closing.** Documents, `summary.md`, one commit, and a report. A script refuses that commit when the final review or the checks do not cover the code as it stands and the summary does not say why, or when code of the task is not committed ([the close of a light task](machine-checks.md#the-close-of-a-light-task)). The report: what works and how it was seen, every finding and what became of it, departures from the plan, the files added since your approval with their reasons, what was not checked, what to try by hand, and each agreed rule that is in no document yet, with the document it belongs to. With `MERGE_MODE` `pr` you are asked whether to open the pull request (always, also with `PR_APPROVAL` `auto`); otherwise you are told which branch to merge. In conductor mode the independent review comes before that question, by the same settings as on the full path ([the independent review](autonomous-mode.md#the-independent-review)).

`constitution.md`, `CLAUDE.md` and other rule documents change only after your yes to the exact words.

## An unclear line

A ticket can be clear to the person who wrote it and still be built in different ways. In repeated runs on one such ticket every run chose another scope, also after a question was answered in the session; with a clear text of the same ticket all runs kept one scope. So Forge does not settle such a line itself.

- **When**: after the scout's report, a result that the request asks for can be met in two ways that differ in the kinds, places or layers they cover, or nobody can say how it is seen to be done. A clear request sees nothing of this and gets no extra stop.
- **The question** shows each reading, the lines of the request that it does not meet, and what becomes of the rest. No option is recommended, and "do as you think" is no answer to it.
- **The answer** becomes a ticket, `ticket.md` beside the plan, in the [form of a ticket](other-commands.md#the-form-of-a-ticket): each result with the check that shows it, what stays separate, and a table of each result by the places it concerns: to do, there already, or not done with your words. A place that your answer left open is asked too. You approve or change it in a message of its own; an edit after that needs your approval again. The criteria come from it and go no further.
- **A script holds it**: the plan's head says whether the request is clear or unclear, and `light-step.py` gives no rules for the plan before that line stands there and an unclear request has its approved ticket ([machine checks](machine-checks.md#decompositionpy)). In trial runs the question alone was not enough: after the answer no run wrote the ticket by itself.
- **You cannot decide it**: the question is recorded, ready to send to the person who can, and the work stops before the plan. It goes on with their answer.
- **The ticket in the tracker** changes only on a separate yes; otherwise you get the text for it.

The full path does the same after its research, and `/frg:specify` writes nothing before the ticket is approved.

## The scale

The class comes from the product files that a task changes or creates, without tests, documents, generated files, migrations and scripts. It stands in one place, `.claude/commands/_door.md` → "The Scale"; the light path, `/frg:decompose` and `/frg:evaluate` use it.

| Class | Files | Added lines, for orientation | Share of the tickets |
|---|---|---|---|
| small | up to 5 | up to 100 | 38 % |
| middle | up to 25 | up to 800 | 39 % |
| large | up to 60 | up to 2,500 | 15 % |
| very large | more | more | 8 % |

The shares come from 1,024 merged pull requests of three different projects (586 tickets with product code). Only the files choose the way: nobody can know the lines beforehand. Three tickets whose delivered versions changed 21 to 30 files each went through one session, with earlier drafts of this path, without a serious defect found by blind readers.

The agent that reads the code names fewer files than are changed in the end: in 16 finished tasks a median of just under half of those that existed before. So the two numbers are never compared with each other: the table counts files changed in the end, and 30 files named beforehand stand for about 60 changed ones and already count as very large. That is one marked line below the table. 16 tasks are few: the closing report puts the agent's count beside the real one, so that you can correct the line for your project.

For very large work you always see the missing parts, what builds on each, and both ways with their cost, whichever is recommended. In 12 finished tasks that had really been divided, a strong model with the full report recommended dividing in only 4; it never recommended it needlessly in 12 others. So its advice to keep such work whole says little; its advice to divide says more.

## Stopping and going on

`specs/<directory>/light-plan.md` holds the request, the facts found, your answers, the plan, how far the work is (**Next**) and the outcome of each finding. It also names the rules that are read again before any code. After a compaction a hook tells the session to read the page and the rules again before anything else ([machine checks](machine-checks.md#rules-check)).

They are the constitution's rules and those of the [area documents](machine-checks.md#rules-delivery) for the files of the plan. They cost context. In one project they were 51,000 tokens, read again after each compaction, because no section of its constitution said which folders it is for. `Applies to:` lines (`/frg:constitute` proposes them) make each step read only what holds for its plan; `python3 scripts/forge/rules-for.py sizes` shows what each section weighs.

After a compaction or in a new session the work goes on from the page: name the task again, or type `/frg:light specs/<directory>`. When it came from a ticket, the ticket is read again; what changed there since is put to you. When the context fills up, the session is not stopped, unless automatic compaction is switched off. With a compaction window Claude Code compacts it by itself near 250k tokens. Without one it does so far later, and until then each step reads the whole long conversation again, which costs; the session then tells you once which line to add. The window belongs into the `.claude/settings.json` of the project, committed ([setup](setup-and-configuration.md#3-settingsjson-and-environment-variables), [machine checks](machine-checks.md#context-guard)).

## What it leaves out, and why

- **The spec, the plan and the task list**: one page holds what they hold. Only the sessions of this task build from it.
- **The independent gates**: two agents check the page instead.
- **`/frg:verify`**: the criteria are checked while building and again after each change that follows the review; the report says how each was seen.
- **The escape analysis**: it teaches the checklists of the gates that light does not have.

What later work reads is kept: `summary.md`, the documents, lessons in `MEMORY.md`, the session state and the notes of a new project.

In wrapper mode the plan file and the documents live in the wrapper, and the code is committed in the source repository as with `/frg:fix`; its commit message is shown to you first. The approval of the plan names the branch it goes to, a new one when the base branch is checked out there ([the branch in the source repository](install-update-files.md#wrapper-mode-end-to-end)).

Source: `.claude/commands/_door.md`, `.claude/commands/_task-forming.md`, `.claude/commands/_ticket-form.md`, `.claude/commands/frg/light.md`, `.claude/commands/_scout.md`, `.claude/commands/_research-report.md`, `.claude/agents/scout.md`, `scripts/forge/light-step.py`, `scripts/forge/session-tier.py`, `scripts/forge/wip-commits.py`, `.claude/commands/_light-plan.md`, `.claude/commands/_light-close.md`, `.claude/commands/_final-review.md`, `.claude/hooks/forge/conductor-start.py`, `.claude/hooks/forge/rules-check.py`
