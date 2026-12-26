---
disable-model-invocation: true
user-invocable: false
---
# Forming the Task With the User

For `/frg:light`, `/frg:research` and `/frg:decompose`, once the code has been read for the request. Nothing is planned, specified or divided before the task is confirmed; a confirmed one is not formed again. Section 1 holds for every later step too.

## 1. Who Decides What

- **Asked**, never assumed, however good the recommendation: what the work is for, for whom, when it counts as done, what is left out, what is given up for what; and what is costly to get wrong: data lost, doubled or given another meaning, money, access, a contract, a new dependency, behaviour that lets somebody do something or stops them.
- **Shown**, not asked: any other difference that somebody will notice. Take your recommendation; it is a numbered line of what was chosen ("say the number to change one").
- **Yours**: what nobody outside notices.

What the request, an answer, a recorded decision, a document or the code settles is open on no level. A rule that only the code states is used as it stands and shown.

A point that is asked and comes up later stops the work with its question; one that is shown stands in the next approval or report.

## 2. The Questions

The request is too vague to know where to search: one question before the code is read.

For yourself, not for the user, first **collect widely**, then **strike**. Collect the report's Open Points, the points of section 1, and
- existing behaviour that the change reaches on its way, records that exist already, who else uses what changes;
- each input, setting and default: what a missing one does, where each environment gets it;
- what each figure counts, and what is seen when there is nothing, when it fails and when it hangs;
- each write and each long wait: its answer is lost after the other side did the work; it runs twice; two run at once; it is interrupted or it never ends. A protection elsewhere counts only when you have followed what the user then sees and what the client still sends.

Strike what is settled (name the line that settles it) and what changes nothing for anybody. Sort the rest by section 1.

With the first question show the reach in plain words: what is missing, what changes and in how many places, what depends on it, what is left alone. When parts of the request can be delivered separately, ask first what is included and what comes first. One question at a time (`AskUserQuestion`), always the one whose answer changes the most: the situation in the user's words, where it comes from, each option with what follows from it, the recommended one first. Never ask whether the user knows the subject. After each answer strike again; stop when nothing is left to ask. An answer opens an area that the scout has not read: it reads that area only and adds it to its report. In very large work a point about one part only waits for that part.

- **"I do not know"**: record who decides. A mere value (`_writing.md` → "A Value Not Given Yet") gets no default and stops nothing. What else depends on the answer is not built before that: it stands under Out of scope as waiting for that person, in a spec as an Open Question, in a decomposition in a leaf that waits.
- **"Do as you think"** is an answer, but no decision about the content: record it as left to us and take the recommendation. Ask no further one by one: what is still to be asked comes as one short list with the recommendations. Two points cannot be left to us, what the work is for and when it counts as done: ask them once more in other words, with what the scout found.
- **A mere "yes"** to a question with options: ask which one.

## 3. The Retelling and the Way

Only a formed task says how much work it is, so the way comes last. One message, one answer:
1. The task in a few sentences, in the user's words. First what the user left to us; then what will be different and for whom, how it is seen that it is done, what is left out, what is given up, what waits for whom.
2. The lines that section 1 shows, numbered.
3. How much it reaches, the scout's count corrected by the answers, and ONE recommended way by `_door.md` → "The Scale", with the class and the reason first, and the alternative with what it costs: **light** (one sentence); **the full path**; or **divide** (`/frg:decompose specs/<directory>`): the parts, each a result that somebody can use by itself, not a layer, which comes first and why. **Very large**: whichever you recommend, name the missing parts and what builds on each, and set the full path and dividing side by side, each with what it costs.

The user confirms or corrects; correct the retelling and show it again. A way the user has already asked for is not offered again, except for very large work; when the scale recommends another, say so once. Another way than the recommended one: ask for the reason.

**No stop of its own**: nothing had to be asked and the way is light. Say in a sentence that it goes the light way; the retelling is then the first part of the plan's approval, and that yes confirms it.

## 4. The Record

Each question with its answer word for word **when it comes**, then the retelling as the user saw it, nothing shortened, with `confirmed by the user (<date>)`: under Answers and Task of the light plan; without one, in the report's Request block; for `/frg:decompose` on an intent, in its file. **Way** of the light plan or the report: the way, the reason and the answer. The user kept very large work whole: also `**Scope**: whole, <reason>`. Whatever way follows takes this record over. A correction or a later answer changes the retelling too, dated.

## 5. When the Work Is Taken Up Again

In a new session, when the request came from a ticket: read the ticket again. It says something else than the recorded request: show what changed and ask whether it changes the task; the answer goes into the record, the new text beside the old. A runner returns it as in section 6.

## 6. Nobody Is There to Answer

**Autonomous mode** (`_autonomous-mode.md`, point `task`), and nothing in the directory confirms the task. Write the retelling into the record, each sentence with its source (the request, a recorded decision, a planning source), marked `not confirmed, from the sources`, with the numbered lines.
- A point that is asked stays open: a `## Questions` section in the report, each question as section 2 describes it, and `blocked (user gate task)`.
- The work is very large and no **Scope** is recorded (point `scope`): `blocked (user gate scope)`.
- Neither: go on; the spec's approval asks about the retelling.

Before you return, save and commit as `frg/research.md` Phase 5 says, branch included. The conductor asks by sections 2 to 4, writes the record, takes `## Questions` out, commits, and a fresh runner goes on.
