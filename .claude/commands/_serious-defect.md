---
disable-model-invocation: true
user-invocable: false
---
# A Serious Defect That No Criterion Forbids: Ask, Never Close

Read by `/frg:light`, `/frg:review`, `/frg:verify`, `/frg:fix` and `/frg:conduct` when a finding would be closed because the spec asks for the behaviour or does not mention it.

**Serious** is only one of these, for a user of the product:
- data is lost, or stored, sent or paid twice;
- the product shows a wrong state (it says "failed" and it was saved, or the reverse);
- a dead end: the user cannot go on or back without help.

Only a defect of the feature's code is asked (`_review-report.md` → "Whose Code"); one in older code is listed there. Nothing smaller is asked: it is closed or left open as the step says. A finding that contradicts a criterion is no question either: it is a defect, to be fixed.

**Answered already**: an answer of the user in the request record (`_intent-check.md` → "The Request Record"; without a feature: in the bug file) that chose exactly this consequence. Close the finding with that answer quoted. An answer about the behaviour that never named the consequence, a line of the spec or the plan, or a decision a runner took is no answer.

## The Question

In words the user knows, without file names. All the questions of a run go into one message, numbered:
```
[n]. [When it happens, what the user then sees, what is lost or doubled.] The spec [asks for this: "[its sentence]" | does not mention it].
   a) Fix now: [what the user would see instead][; this changes the criterion "[in words]"]
   b) Leave it: known, and named in the pull request
   c) Its own feature, later
```
Recommend one of them, with one sentence of why.

**Autonomous mode** (`_autonomous-mode.md`, point `defect`): never answered from the sources and never closed. The run goes on to its end. Put each question under `## Questions` in the run report and one line per question on `blockers:`, `ask <finding id>: <the consequence>`. The conductor asks. `/frg:verify` treats an open serious question exactly as an intent question: both kinds in one message, no verdict before the last answer (`_intent-check.md` → "Handling the Result").

## The Answer

**Recorded once, before anything else happens**, by the one who got the answer: attended, the command that asked; autonomous, the runner whose Inputs hold a `Record first` line, whatever its phase. A relaunched or resumed runner first looks into the request record: the question is there with its answer: do not record it again, go on.
1. The question and the answer go into the request record, verbatim and dated, with the source `/frg:<command> serious defect`.
2. `review.md`: the id leaves the **Ask** line; "fix now" puts it on the **Fix now** line, the other two mark the finding `known, left by the user (Q-N)`.
3. "Fix now" against a criterion or decision of the spec: change that sentence to what the user chose and name the `Q-N`.
4. Commit these files by path, before a checkpoint: `[WIP] Docs: <feature> — answers`.

**Without a feature** (a typed or standalone fix): the bug file holds question and answer, in its Fix Notes; without one, the body of the fix's commit and the report do. With no bug file and no commit (nothing was fixed), only the report holds it: say so to the user. There is no summary: the report names what is left.

What each answer means:
- **Fix now**: a finding to fix like the others of its round; the user's words are the approved After (`_fix-change.md` → "What Changes"), and in scope for `/frg:verify`. Too large for `/frg:fix`: tell the user, and offer b) and c).
- **Leave it**: not asked and not fixed again; `verification.md` lists it as known too, and `/frg:finalize` puts it into `summary.md` → "Known and left". After `/frg:finalize`, whoever records it writes that line into `summary.md` itself, in the same commit: a new closing or a PR update takes it along. When fixes follow with the pull request open, the record is committed before "Update" begins (`_autonomous-mode.md` → "Pull Requests"), so that its commit and the pull request's description hold it.
- **With the pull request open and nothing else to update** (only b) and c) were chosen): no update, no push, no new pull request. The **pr-update** runner records and commits as above, then adds the line, in words without ids, to the body of the open pull request, wrapper mode: of the source repository's (`gh pr list --head <its branch>`, run inside it): `gh pr view <N> --json body --jq .body > <temporary file>`, add the line under "Known and left", `gh pr edit <N> --body-file <that file>`. No such pull request, or the edit refused: give the user the line to add. The body is then the lasting record: the local commit is not pushed, and goes along with the next update, if one comes.
- **Its own feature**: the same, and it is named to the user with its command, `/frg:light "<the request in words>"` (a runner: on `follow-ups:`).
