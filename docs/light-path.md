# The normal way: `/frg:light`

You name a task in a session, by a ticket key or in your own words. You type no command. The session reads `.claude/commands/_door.md`. It first looks at what the ticket has in `specs/` already:

| What is there | What happens |
|---|---|
| A light task that is not finished | it goes on where it stopped; when it waits for your yes, you see the plan again |
| A light task you declined | you hear the reason and are asked whether to take it up again |
| Work begun on the full path | the full path goes on |
| A change spec from before 1.82.0, not built | `/frg:light` builds it with its criteria and answers, and closes it |
| Divided work | it stops and names the parts |
| Finished work | it is history and is never written over; a new request on the same ticket gets a directory of its own beside it |

You can ask for the full path at any time: a light task that is not finished hands over its request, facts and answers, and you are not asked again.

New work goes by the first line that fits:

| Your request | Way |
|---|---|
| You ask for the full path, or nobody is there to answer (a roadmap) | the full path: `/frg:conduct` in conductor mode ([autonomous mode](autonomous-mode.md)), otherwise `/frg:research` and the commands after it ([spec to tasks](feature-flow-spec-to-tasks.md)) |
| Changes only text, colour or spacing | done at once, with the checks |
| Something does not do what it was built to do | `/frg:fix` ([other commands](other-commands.md#frgfix-bugs)) |
| Everything else, large or small | `/frg:light` |

This holds in both delivery modes. A session with a role of its own (a coordinator that hands out tickets) keeps it. You can also type `/frg:light "..."`.

## What happens

1. **Reading.** The session reads the request with every record it refers to, then the code it touches, its callers, its tests and the nearest finished thing of the same kind. It creates `specs/<directory>/` and the branch `spec/<directory>`, and lists the places the work touches. Staged files, or another task that was interrupted, are named first; your own uncommitted files stay out of its commits. When an audit is due (audit gate), it says so and asks; a light task counts for the gate like any other.
2. **Size.** The session answers three questions with yes or no, each with its evidence: whether the request asks for three or more results that are useful without each other, whether at least two of them each need their own change in several files, and whether it brings in something that many existing parts must each learn to handle. The first two both yes: you get one question first: divide it with `/frg:decompose`, with the parts named and the first one judged the same way, or keep it whole. Your answer is recorded and not asked again. A yes to the third is told to you at the approval, with the places it reaches.
3. **Questions**, one at a time, each with a recommended answer: only what the code, the documents and recorded decisions do not answer. For everything that stores or sends something you are asked, or shown, what happens when the answer is lost, when it runs twice and when two run at once.
4. **The plan**, one page. The size is judged again from its file list, and the plan's readers check the evidence. Two agents that did not write it check it: `spec-reviewer` and `security-reviewer`. Both also say whether the correct result depends on something that no run in this working copy can show. Then you see what will be different, the assumptions as a numbered list, what is hardest to undo, what gets no test, and what only shows after delivery. A check of the plan that did not happen is said too. **No code is written before your yes.** With a no, the plan is closed with your reason.
5. **Building**, each criterion with its test, then the type check, the lint, the build and the tests, and a look at the running application when the change shows there. When you change the request on the way, the plan is changed, the changed part is checked again, and you are asked for your yes to the difference.
6. **The final review**, the same as on the full path and whole on every task: security, performance, tests, reuse, structure, comments, and a code review of the whole change. Each finding is checked against the code, then repaired or refused with the line that shows why. Whatever is changed after the review is checked again, in the application too. When the repairs change behaviour, stored data, access or a contract, the review looks at all of them once more.
7. **Closing.** Documents, `summary.md`, one commit, and a report: what works and how it was seen, every finding and what became of it, departures from the plan, whether it fitted into the session and its size against the plan, what was not checked, what to try by hand. With `MERGE_MODE` `pr` you are asked whether to open the pull request (always, also with `PR_APPROVAL` `auto`); otherwise you are told which branch to merge. In conductor mode the independent review follows the same settings as on the full path ([the independent review](autonomous-mode.md#the-independent-review)).

`constitution.md`, `CLAUDE.md` and other rule documents change only after your yes to the exact words.

## Stopping and going on

`specs/<directory>/light-plan.md` holds the request, the facts found, your answers, the plan, how far the work is (**Next**) and the outcome of each finding. It also names the rules that are read again before any code. After a compaction or in a new session the work goes on from there: name the task again, or type `/frg:light specs/<directory>`. The context guard asks the session to stop in time (see [machine checks](machine-checks.md#context-guard)).

## What it leaves out, and why

- **The research report, the spec, the plan and the task list**: one page holds what they hold. Nobody but this session builds from it.
- **The independent gates**: two agents check the page instead.
- **`/frg:verify`**: the criteria are checked while building and again after each change that follows the review; the report says how each was seen.
- **The escape analysis**: it teaches the checklists of the gates that light does not have.

What later work reads is kept: `summary.md`, the documents, lessons in `MEMORY.md`, the session state and the notes of a new project.

In wrapper mode the plan file and the documents live in the wrapper, and the code is committed in the source repository as with `/frg:fix`; its commit message is shown to you first.

Source: `.claude/commands/_door.md`, `.claude/commands/frg/light.md`, `.claude/commands/_light-plan.md`, `.claude/commands/_light-close.md`, `.claude/commands/_final-review.md`, `.claude/hooks/forge/conductor-start.py`
