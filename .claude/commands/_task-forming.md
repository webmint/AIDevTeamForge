---
disable-model-invocation: true
user-invocable: false
---
# Forming the Task With the User

For `/frg:light`, `/frg:research` and `/frg:decompose`. Nothing is planned, specified or divided before the task is confirmed; a confirmed one is not formed again.

## 1. Who Decides What

- **Asked**, never assumed, however good the recommendation: what the work is for, for whom, when it counts as done, what is left out, what is given up for what; and what is costly to get wrong: data lost, doubled or given another meaning, money, a contract, a new dependency, behaviour that stops somebody, and **who may see, edit or start something**, also when the code has a rule for its like.
- **Shown**, not asked: any other difference that somebody will notice, chosen by you, as a numbered line ("say the number to change one").
- **Yours**: what nobody outside notices.

What the request, an answer, a recorded decision or a document settles is not open. Nor is a rule that only the code states: use and show it; a costly one that the request touches is asked.

Later steps too: an asked point stops the work with its question, a shown one stands in the next approval or report.

## 2. The Questions

Too vague to search: one question before the scout. Otherwise ask nothing until it has reported; in the background that is a completion notification: end your turn until it comes.

For yourself, first **collect widely**: the report's Open Points, the points of section 1, and
- existing behaviour that the change reaches, existing records, who else uses what changes;
- each input, setting and default: what a missing one does, where each environment gets it;
- what each figure counts; what is seen when there is nothing, on a failure, on a hang;
- each write and each long wait: its answer is lost after the other side did the work; it runs twice; two run at once; it is interrupted or it never ends. A protection elsewhere counts only when you have followed it to what the user sees and the client still sends.

Then **strike** what is settled (name the line) and what changes nothing for anybody. A struck point that can still hurt (time, volume, the order of going live) is marked `check in the plan` in the report's Open Points.

**The order.** First how far the task goes: which places and parts belong to it, what comes first; never recommend the literal reading as if it were settled. A gap that the scout found: first whether it is part of this task or one of its own, only then how to close it. Last, as far as open, once: what is not done, what is given up, what must be true before it goes live.

**A question** (`AskUserQuestion`, one at a time): the situation in the user's words, where it comes from, each option with what follows from it, the recommended one first. An option holds one decision; what else it would settle stands on its own line. The first question also shows what was found so far: what is missing, what changes and in how many places, what depends on it, what is left alone. Never ask whether the user knows the subject. An answer brings in an area that nobody has read: send the scout, for that area alone, only when the way or a costly question depends on it; otherwise mark it `check in the plan`. A single fact you look up yourself. In very large work a point about one part only waits for that part.

**Short answers**
- "I do not know": record who decides. A mere value (`_writing.md` → "A Value Not Given Yet") gets no default and stops nothing. What else depends on the answer is not built before that: it waits under Out of scope, as an Open Question of a spec, or in a leaf.
- "Do as you think" answers that one question: record it as left to us, take the recommendation. Of the rest only what is costly is still asked. Purpose and "done" are asked once more in other words.
- A mere "yes" to options: ask which one.
- After two bare agreements: one open question without a recommendation.

## 3. The Retelling and the Way

One message, one answer:
1. **The task** in one paragraph, no list, as one would pass it on to a colleague: what will be different, how it is seen that it is done, what is left out or waits. Do not go through the user's answers again.
2. **What was left to us**, the costly points first, each with its consequence.
3. **Numbered lines**, only those that somebody would plausibly want otherwise. The rest is recorded as not shown, for the plan's approval.
4. **The reach**, corrected by the answers, for each part too: what was found so far; in the end more is usually changed.
5. **ONE recommended way** by `_door.md` → "The Scale", with the class and the reason, and the other way with what it costs: **light** (one sentence), **the full path**, or **divide** (`/frg:decompose specs/<directory>`) into parts that somebody can use by themselves, no layers. **Very large**: name the missing parts and what builds on each, and set the full path and dividing side by side.

After a correction show the whole retelling again. A way the user has asked for is a question again only for very large work; if the scale says another, say so once. The user takes another than you recommend: ask why.

**No stop of its own**: nothing had to be asked and the way is light. Say so; the retelling opens the plan's approval, and that yes confirms it.

## 4. The Record

**When it comes**, each question with its options and each answer; then the retelling, with `confirmed by the user (<date>)`. Copied as the user saw them, in the user's language, never written anew: under Answers and Task of the light plan, else in the report's Request block; for `/frg:decompose` on an intent, in its file. **Way** of the light plan or the report: the way, the reason, the answer. Very large work kept whole: also `**Scope**: whole, <reason>`. A later answer changes the retelling too, dated.

## 5. When the Work Is Taken Up Again

In a new session read the ticket again. It differs from the record: show what changed, ask whether it changes the task, record the new text beside the old; a runner returns it (section 6).

## 6. Nobody Is There to Answer

**Autonomous mode** (`_autonomous-mode.md`, point `task`), no confirmed task in the directory. Record the retelling and the numbered lines, each sentence with its source (request, recorded decision, planning source), marked `not confirmed, from the sources`.
- A point that is asked stays open: write each question into `## Questions` of the report, return `blocked (user gate task)`.
- The work is very large and no **Scope** is recorded (point `scope`): `blocked (user gate scope)`.
- Neither: go on; the spec's approval asks about the retelling.

Before you return, commit as `frg/research.md` Phase 5 says, branch included. The conductor asks by sections 2 to 4, writes the record, takes `## Questions` out and commits.
