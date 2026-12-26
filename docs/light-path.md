# The normal way: `/frg:light`

You name a task in a session, by a ticket key or in your own words. You type no command. The session reads `.claude/commands/_door.md` and takes the first line that fits:

| Your request | Way |
|---|---|
| Goes on with work that was begun | that work, where it stopped |
| Changes only text, colour or spacing | done at once, with the checks |
| Something does not do what it was built to do | `/frg:fix` ([other commands](other-commands.md#frgfix-bugs)) |
| You ask for the full path, or nobody is there to answer (a roadmap) | the full path: `/frg:conduct` in conductor mode ([autonomous mode](autonomous-mode.md)), otherwise `/frg:research` and the commands after it ([spec to tasks](feature-flow-spec-to-tasks.md)) |
| Everything else, large or small | `/frg:light` |

This holds in both delivery modes. A session with a role of its own (a coordinator that hands out tickets) keeps it. You can also type `/frg:light "..."`.

## What happens

1. **Reading.** The session reads the request with every record it refers to, then the code it touches, its callers, its tests and the nearest finished thing of the same kind. It creates `specs/<directory>/` and the branch `spec/<directory>`, and lists the places the work touches. When an audit is due (audit gate), it says so and asks.
2. **Size.** The session answers a short list of questions with yes or no, each with its evidence (a name, a search with its count, a finished change of your project): several usable results, a part whose limits are unclear, something many places rely on, a part that waits, larger than what fitted before. The conclusion is "one piece" or "offer to divide", and you see it. In the second case you get one question first: divide it with `/frg:decompose`, with the parts named and the first one judged the same way, or keep it whole. Your answer is recorded and not asked again.
3. **Questions**, one at a time, each with a recommended answer: only what the code, the documents and recorded decisions do not answer. For everything that stores or sends something you are asked, or shown, what happens when the answer is lost, when it runs twice and when two run at once.
4. **The plan**, one page. The size is judged again from its file list, and the plan's readers check the evidence. Two agents that did not write it check it: `spec-reviewer` and `security-reviewer`. Both also say whether the correct result depends on something that no run in this working copy can show. Then you see what will be different, the assumptions as a numbered list, what is hardest to undo, what gets no test, and what only shows after delivery. **No code is written before your yes.**
5. **Building**, each criterion with its test, then the type check, the lint, the build and the tests, and a look at the running application when the change shows there.
6. **The final review**, the same as on the full path and whole on every task: security, performance, tests, reuse, structure, comments, and a code review of the whole change. Each finding is checked against the code, then repaired or refused with the line that shows why. Whatever is changed after the review is checked again, in the application too; when it changes behaviour, stored data, access or a contract, the review looks at it once more.
7. **Closing.** Documents, `summary.md`, one commit, and a report: what works and how it was seen, every finding and what became of it, departures from the plan, what was not checked, what to try by hand. With `MERGE_MODE` `pr` you are asked whether to open the pull request; otherwise you are told which branch to merge.

`constitution.md`, `CLAUDE.md` and other rule documents change only after your yes to the exact words.

## Stopping and going on

`specs/<directory>/light-plan.md` holds the request, the facts found, your answers, the plan, how far the work is (**Next**) and the outcome of each finding. After a compaction or in a new session the work goes on from there: name the task again, or type `/frg:light specs/<directory>`. The context guard asks the session to stop in time (see [machine checks](machine-checks.md#context-guard)).

A change spec from before 1.82.0 that is approved and not built goes the same way: `/frg:light specs/<directory>` takes over its criteria and answers.

## What it does not do

It has no separate research report, spec, task list or independent gates, no `/frg:verify`, no escape analysis, and it starts no independent `/frg:review-pr` after the pull request opens. Ask for the full path when you want these.

In wrapper mode the plan file and the documents live in the wrapper, and the code is committed in the source repository as with `/frg:fix`; its commit message is shown to you first.

Source: `.claude/commands/_door.md`, `.claude/commands/frg/light.md`, `.claude/commands/_light-plan.md`, `.claude/commands/_final-review.md`, `.claude/hooks/forge/conductor-start.py`
