---
disable-model-invocation: true
user-invocable: false
---
# A Serious Defect That No Criterion Forbids: Ask, Never Close

Read by `/frg:review`, `/frg:verify`, `/frg:fix` and `/frg:conduct` when a finding would be closed because the spec asks for the behaviour or does not mention it.

**Serious** is only one of these, for a user of the product:
- data is lost, or stored, sent or paid twice;
- the product shows a wrong state (it says "failed" and it was saved, or the reverse);
- a dead end: the user cannot go on or back without help.

Nothing smaller is asked: it is closed or left open as the step says. A finding that contradicts a criterion is no question either: it is a defect, to be fixed.

**Answered already**: an answer of the user in the request record (`_intent-check.md` → "The Request Record") that chose exactly this consequence. Close the finding with that answer quoted. An answer about the behaviour that never named the consequence, a line of the spec or the plan, or a decision a runner took is no answer.

## The Question

In words the user knows, without file names. All the questions of a run go into one message, numbered:
```
[n]. [When it happens, what the user then sees, what is lost or doubled.] The spec [asks for this: "[its sentence]" | does not mention it].
   a) Fix now: [what the user would see instead][; this changes the criterion "[in words]"]
   b) Leave it: known, and named in the pull request
   c) Its own feature, later
```
Recommend one of them, with one sentence of why.

**Autonomous mode** (`_autonomous-mode.md`, point `defect`): never answered from the sources and never closed. The run goes on to its end. Put each question under `## Questions` in the run report and one line per question on `blockers:`, `ask <finding id>: <the consequence>`. `/frg:verify` asks them together with its intent questions and returns `blocked (intent: <n> questions)`. The conductor asks; the next runner gets the answers verbatim in its Inputs and records them first.

## The Answer

Record the question and the answer in the request record (`/frg:<command> serious defect` as the source), verbatim and dated, and take its id off the **Ask** line of `review.md`. Then:
- **Fix now**: its id goes onto the **Fix now** line, and it is fixed like the others of its round; the user's words are the expected behaviour, and in scope for `/frg:verify`. When a criterion or decision of the spec says otherwise, whoever records the answer changes that sentence of the spec to what the user chose and names the `Q-N`. A fix too large for `/frg:fix`: tell the user, and offer b) and c).
- **Leave it**: not asked and not fixed again; `review.md` and `verification.md` list it as `known, left by the user (Q-N)`, `/frg:finalize` puts it into `summary.md`.
- **Its own feature**: the same, and it is named to the user with its command, `/frg:research "<the request in words>"` (a runner: on `follow-ups:`).
