---
disable-model-invocation: true
user-invocable: false
---
# Forming the Task With the User

For `/frg:light`, `/frg:research` and `/frg:decompose`, once the code has been read for the request. Nothing is planned, specified or divided before the task is confirmed; a confirmed one is not formed again.

## 1. Who Decides What

- **Asked**, never assumed, however good the recommendation: what the work is for, for whom, when it counts as done, what is left out, what is given up for what; and what is costly to get wrong: data lost, doubled or given another meaning, money, access, a contract, a new dependency, behaviour that lets somebody do something or stops them.
- **Shown**, not asked: any other difference that somebody will notice, chosen by you, as a numbered line ("say the number to change one").
- **Yours**: what nobody outside notices.

What the request, an answer, a recorded decision or a document settles is not open. Nor is a rule that only the code states: use and show it; a costly one that the request touches is asked.

Later steps too: a point that is asked stops the work with its question, one that is shown stands in the next approval or report.

## 2. The Questions

The request is too vague to know where to search: one question before the scout. Otherwise ask nothing until the scout has reported: one in the background reports by a completion notification, so end your turn until it comes.

For yourself, first **collect widely**, then **strike**. Collect the report's Open Points, the points of section 1, and
- existing behaviour that the change reaches on its way, records that exist already, who else uses what changes;
- each input, setting and default: what a missing one does, where each environment gets it;
- what each figure counts, and what is seen when there is nothing, when it fails and when it hangs;
- each write and each long wait: its answer is lost after the other side did the work; it runs twice; two run at once; it is interrupted or it never ends. A protection elsewhere counts only when you have followed what the user then sees and what the client still sends.

Strike what is settled (name the line that settles it) and what changes nothing for anybody. A struck point that can still hurt (time, volume, the order of going live) is marked `check in the plan` in the report's Open Points.

**The order.** First how far the task goes: which places and parts belong to it, what comes first; never recommend the literal reading as if it were settled. A gap that the scout found: first whether it is part of this task or one of its own, only then how to close it. Last, as far as it is open, once: what is not done, what is given up, what must be true before it goes live.

**A question** (`AskUserQuestion`, one at a time): the situation in the user's words, where it comes from, each option with what follows from it, the recommended one first. An option holds one decision; what else it would settle stands on its own line. The first question also shows what was found so far: what is missing, what changes and in how many places, what depends on it, what is left alone. Never ask whether the user knows the subject. An answer opens an area that the scout has not read: it reads and reports that area only. In very large work a point about one part only waits for that part.

**Short answers**
- "I do not know": record who decides. A mere value (`_writing.md` → "A Value Not Given Yet") gets no default and stops nothing. What else depends on the answer is not built before that: it waits under Out of scope, as an Open Question of a spec, or in a leaf of its own.
- "Do as you think" answers that one question: record it as left to us, take the recommendation. Of the rest only what is costly is still asked; the others become numbered lines. Purpose and "done" are asked once more in other words.
- A mere "yes" to options: ask which one.
- After two bare agreements: one open question without a recommendation.

## 3. The Retelling and the Way

One message, one answer, in short separate parts:
1. **The task**, in the user's words. First what was left to us or taken by recommendation, the costly points at the top, each with its consequence. Then only what will be different, how it is seen that it is done, what is left out or waits for whom.
2. **The numbered lines** of section 1.
3. **The reach**, corrected by the answers, for each part too: what was found so far; in the end more is usually changed.
4. **ONE recommended way** by `_door.md` → "The Scale", with the class and the reason, and the other way with what it costs: **light** (one sentence), **the full path**, or **divide** (`/frg:decompose specs/<directory>`) into parts that somebody can use by themselves, no layers. **Very large**: name the missing parts and what builds on each, and set the full path and dividing side by side.

After a correction show the whole retelling again. A way the user has asked for is a question again only for very large work; when the scale recommends another, say so once. The user takes another than you recommend: ask for the reason.

**No stop of its own**: nothing had to be asked and the way is light. Say so in a sentence; the retelling is then the first part of the plan's approval, and that yes confirms it.

## 4. The Record

**When it comes**, each question and each answer, both word for word; then the retelling as the user saw it, with `confirmed by the user (<date>)`: under Answers and Task of the light plan; without one, in the report's Request block; for `/frg:decompose` on an intent, in its file. **Way** of the light plan or the report: the way, the reason, the answer. Very large work kept whole: also `**Scope**: whole, <reason>`. A later answer changes the retelling too, dated.

## 5. When the Work Is Taken Up Again

In a new session read the ticket again. Does it differ from the recorded request? Show what changed, ask whether it changes the task, and record the new text beside the old; a runner returns it (section 6).

## 6. Nobody Is There to Answer

**Autonomous mode** (`_autonomous-mode.md`, point `task`), and nothing in the directory confirms the task. Record the retelling and the numbered lines, each sentence with its source (the request, a recorded decision, a planning source), marked `not confirmed, from the sources`.
- A point that is asked stays open: write each question into `## Questions` of the report, return `blocked (user gate task)`.
- The work is very large and no **Scope** is recorded (point `scope`): `blocked (user gate scope)`.
- Neither: go on; the spec's approval asks about the retelling.

Before you return, commit as `frg/research.md` Phase 5 says, branch included. The conductor asks by sections 2 to 4, writes the record, takes `## Questions` out and commits; a fresh runner goes on.
