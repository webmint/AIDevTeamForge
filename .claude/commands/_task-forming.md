---
disable-model-invocation: true
user-invocable: false
---
# Forming the Task With the User

For `/frg:light`, `/frg:research` and `/frg:decompose`, once the code has been read for the request. Nothing is planned, specified or divided before the task is confirmed. A task that carries a confirmation is not formed again: its record is given.

## 1. Who Decides What

- **Intent is the user's**: what the work is for, for whom, what counts as done, what is left out, what is given up for what; and whatever a user or a caller can observe, what data means and what happens to it. It is never assumed, however good the recommendation; a recommendation only helps to answer. At every later step too a new point of intent stops the work with a question.
- **How it is built is yours**, as far as nobody outside can observe it: take your recommendation and show it with the plan.
- **Never asked**: what the request, an earlier answer, a recorded decision, a document or the code answers. A rule that only the code states is used as it stands and shown.

The request is too vague to know where to search: one question before the scout.

## 2. The Questions

Choose them in two steps, for yourself; the user sees neither the list nor these headings.

1. **Collect widely**: the report's Open Points; the points of intent in section 1; and
   - existing behaviour that the change reaches on its way, records that exist already, who has access, who else uses what changes;
   - each input, setting and default: what a missing one does, where each environment gets it;
   - what each figure counts, and what is seen when there is nothing, when it fails and when it hangs;
   - each write and each long wait: its answer is lost after the other side did the work; it runs twice; two run at once; it is interrupted or it never ends. A protection elsewhere counts only when you have followed what the user then sees and what the client still sends.
2. **Strike** each that is answered already (name the line that answers it) and each whose different answers change nothing that anybody can observe.

Ask what is left. With the first question show the reach in plain words, from the report: what is missing, what changes and in how many places, what depends on it, what is left alone. When parts of the request can be delivered separately, ask first what is included and what comes first: the task may become smaller, and its way another one. One question at a time (`AskUserQuestion`), then always the one whose answer changes the most: the situation in the user's words, where it comes from, each option with what follows from it, the recommended one first. Never ask whether the user knows the subject. After each answer strike again; stop when nothing is left. An answer opens an area that the scout has not read: it reads that area only and adds it to its report. In very large work a point about one part only waits for that part.

**"I do not know" is an answer.** Record who decides. A mere value (`_writing.md` → "A Value Not Given Yet") gets no default and stops nothing. What else depends on the answer is not built before that: it stands under Out of scope as waiting for that person, in a spec as an Open Question, in a decomposition in a leaf that waits.

## 3. The Retelling and the Way

The way is chosen now and not earlier: only a formed task says how much work it is. One message, one answer. Tell the task back in a few sentences, in the user's words: what will be different and for whom, how it is seen that it is done, what is left out, what is given up, what waits for whom. Then how much it reaches, the scout's count corrected by the answers (what fell out, what came in), and ONE recommended way by `_door.md` → "The Scale", with the class and the reason first, and the alternative with what it costs; light takes one sentence:
- **light**, or **the full path** (`_door.md` section 3);
- **divide** (`/frg:decompose specs/<directory>`): the parts, each a result that somebody can use by itself, not a layer; which comes first and why.

**Very large**: whichever you recommend, name the missing parts and what builds on each, and set the full path and dividing side by side, each with what it costs: the user chooses.

A way the user has already asked for is not offered again, except for very large work; when the scale recommends another, say so once. The user confirms or corrects; correct the retelling and show it again. Another way than the recommended one: ask for the reason.

**No stop of its own**: nothing had to be asked and the way is light. Say in a sentence that it goes the light way; the retelling is then the first part of the plan's approval, and that yes confirms it.

## 4. The Record

The retelling as the user saw it, nothing shortened, with `confirmed by the user (<date>)`, and each question with its answer word for word: under Task and Answers of the light plan; on the full path in the report's Request block; in a decomposition under its Intent. Way, reason and answer: **Way** of the light plan. Whatever way follows takes this record over. The user kept very large work whole: also `**Scope**: whole, <reason>`, so that no size check asks again.

A correction or a new answer later changes the retelling too, dated.

## 5. When the Work Is Taken Up Again

In a new session, when the request came from a ticket: read the ticket again. It says something else than the recorded request: show what changed and ask whether it changes the task; the answer goes into the record, the new text beside the old.

## 6. Nobody Is There to Answer

**Autonomous mode** (`_autonomous-mode.md`, point `task`): without a confirmation in the directory or the Inputs a runner invents nothing.
- The request, a recorded decision or a planning source answers every point of intent, in words you can quote: write the retelling with the source of each sentence and `not confirmed, from the sources`, and go on; the spec's approval shows it.
- Otherwise finish and commit the report, with the retelling as far as it goes and a `## Questions` section, each question as section 2 describes it, and return `blocked (user gate task)`. Whoever asks the user does it by sections 2 and 3; the answers and the confirmation come back in the Inputs.
- The scale recommends dividing (point `scope`): `blocked (user gate scope)`.
