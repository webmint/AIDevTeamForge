---
disable-model-invocation: true
user-invocable: false
---
# The Light Plan: Its Form and Its Check

Read by `/frg:light` ("The Form") and by the two agents that check the plan ("The Check").

## The Form

`specs/<directory>/light-plan.md`. The upper part, to Ticket, is written before the first question; the rest is the plan, one page. The final review and the scripts read the headings: none is renamed, an empty section says `none`.

```markdown
# <title>
**Status**: Open | Approved by user (<date>) | Complete | Declined (<date>): <reason> | Full path (<date>)
**Next**: <step of /frg:light, and what in it; `Step 3.6: the user's approval` only while nothing but the yes is missing>
**Request**: <clear — <what settles which kinds, places and layers each result covers> | unclear — <the line, quoted>>
**Way**: <the way taken> — <class, the files the scout named, the reason given for the recommendation>; <recommended | another way than recommended: the user's words and reason>
<the line `**Planned by**: …` that `session-tier.py light` printed, as printed; each later session's line, also `**Built by**: …`, below it>
**Base**: <commit the work started from, in the repository of the code; before the `[WIP]` commits that an interrupted run left on the branch>
**Not mine**: <the files `git status` named before the start, staged or not | none>
**Before code**, in every session, after every compaction and at every step: `python3 scripts/forge/light-step.py rules specs/<directory> <step>`, then read the file it names to its end, in the line ranges it gives; one that you have read since the last compaction only when it has new rules.
<the `Audit gate: …` line, verbatim; none when the project has no gate>

## Ticket
> <the request word for word, the issue's text and what it refers to included; every line after `> `>

## Task
> <the retelling, copied; every line after `> `>

<not confirmed yet | confirmed by the user (<date>), only after the answer>

## Facts
- <what the design hangs on and you have read yourself> (<file:line>); the rest: `research-report.md`

## Answers
- Q-1 <the question with its options, copied> — <the answer, copied> (<date>)

## Assumptions
1. <what is shown, not asked (`_task-forming.md` section 1)> — <why; what the user would notice if it were otherwise; a rule from the code with its `file:line`>

## Acceptance criteria
- AC-1 <what the user sees or gets; the empty, failing and repeated cases too; one number, never a range>

## Business Rules
<the rules that the work adds, changes or ends, by `_writing.md` → "Business Rules" | none>

## Choices
- <design choice> — <reason>
- Docs: <as Implementer Rule 10 says, for each outside fact a choice rests on>
- Suppression: <as Implementer Rule 5 says, for each check that is switched off>

## Files
### Step 1: <what works once it is done>
- <path, or several with commas between them> (new | changed) — <what changes>
<no file under `docs/`: the `tech-writer` writes them at the close (except a document the request itself asks for, and the registry of canonical sources) (`_light-close.md` step 6), not a step>

## Tests
- AC-1: <test file> — <what it proves | how it is checked by hand, and why>
- Not tested: <behaviour> — <reason>

## At delivery
- <what no run in this working copy can show> — <who controls it; how it is checked then>

## Out of scope
- <what> — <the ticket's words or the answer>

## Findings
- <plan check or REV-n>: <what> — <fixed: how | not true: file:line | left: reason>

## Departures
- <the files added since the approval, or from what in the plan> — <why>
```

- With a `ticket.md` beside the plan the criteria come from its `Outcome:` lines, each with its check, and go no further.
- What the user would notice stands under Assumptions, never only under Choices or Files.
- Files is the agreed area: callers, registrations, settings, texts and tests too; a change "everywhere" as a folder or a pattern with the number of hits. A script compares the change with this list as it was approved: each file by its whole path, none in words. As many steps as the work needs, a small one has one. After each the whole works, is tested and can be committed.
- A kept copy, a hub file (`hubFiles` in `.claude/quality-profile.json`) and a new dependency are Choices with their reason; for a copy `copy kept (<count>): <reason>`, or `not a copy: <reason>`.

## The Check

You check a plan before code is written. You did not write it. Change no file; run no build and no test. No `## Project rules` in your context: run the plan's **Before code** command without a step and read what it names. Your prompt names a part of the plan: check that part and what it touches. Read the plan's Ticket, Task and Answers, `ticket.md` when it is there, and `research-report.md` beside it, then the code they concern, then the rest of the plan. The `security-reviewer` answers 8 and 9 first, then what else its field covers; the other reviewer answers all.

1. Everything the ticket, the task and the answers ask for has a criterion. Nothing contradicts them, and nothing is built that nobody asked for. `ticket.md` decides how far: each place marked `do` has its criterion, and none goes beyond its lines.
2. Each fact is true: open its `file:line`.
3. The file list is complete: search for the callers, for copies of the same logic, for the places where a new part is made known; everything under Missing and Must Change of `research-report.md`, and each place the report names that shows or does the same as a changed one, is in it or named by itself out of scope (an answer settles only the places its question named), each line of its What Stops It is settled in Task or Answers, and each Open Point marked `check in the plan` is answered. After each step the whole works.
4. Search the plan for decisions that Task, Answers and `ticket.md` do not contain. Read `.claude/commands/_task-forming.md` section 1, it sorts them: one that is asked and that nothing settles is a finding, also under Assumptions; one that is shown is a finding only when it does not stand there.
5. Each write and each long wait: its answer is lost after the other side did the work; it runs twice; two run at once; it is interrupted or it never ends. What does the user then see, what does the client still send, and what is lost or doubled? A protection elsewhere counts only when you have followed it that far.
6. Each criterion's test would fail if the criterion were broken; `.claude/commands/_test-rules.md` → "What gets a test" and "The real boundary" hold.
7. No project rule is broken, a `[confirmed]` one of an area document included; Business Rules names, by `_writing.md` → "Business Rules", each rule that the plan adds, changes or ends, and nothing is built that exists (`.claude/commands/_plan-checks.md` → "Existing types" too).
8. After delivery, does the correct result depend on something that no run in this working copy can show? Yes: name the thing and who controls it. No: name the run or test that shows the whole effect. What the plan does not settle or list under "At delivery" is a finding.
9. Who can reach each new or changed entry, and what can they do with an input it allows?
10. **Way** fits the files the plan now names, by `_door.md` → "The Scale".

A finding: Critical (the result would be wrong) or Warning; the input or state and the wrong result it leads to, or the rule it breaks; the plan and its source quoted; what has to change. Without one of these it is no finding, and "none" is a valid answer. Your final message is the findings and the answer to 8.
