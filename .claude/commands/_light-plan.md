---
disable-model-invocation: true
user-invocable: false
---
# The Light Plan: Its Form and Its Check

Read by `/frg:light` ("The Form") and by the two agents that check the plan ("The Check").

## The Form

`specs/<directory>/light-plan.md`. The upper part, to Answers, is written before the first question; the rest is the plan, one page. The final review and the scripts read the headings: none is renamed, an empty section says `none`.

```markdown
# <title>
**Status**: Open | Approved by user (<date>) | Complete | Declined (<date>): <reason> | Full path (<date>)
**Next**: <step of /frg:light, and what in it>
**Base**: <commit the work started from, in the repository of the code; before the `[WIP]` commits that an interrupted run left on the branch>
**Sessions**: <n> sessions, <n> compactions
**Not mine**: <the files `git status` named before the start, staged or not | none>
**Before code**, in every session and after every compaction, run this and read the file it writes to its end:
`mkdir -p .claude/.gate-logs; { python3 scripts/forge/rules-for.py select --files <files>; cat .claude/commands/_test-rules.md< .claude/commands/_source-repo.md in wrapper mode>; awk '/^## /{on=/^## (Implementer Rules|Existing types)$/} on' .claude/commands/_implement-pipeline.md .claude/commands/_plan-checks.md; } > .claude/.gate-logs/<directory>-rules.md; wc -l .claude/.gate-logs/<directory>-rules.md`
<the `Audit gate: …` line, verbatim; none when the project has no gate>
**Scope**: <whole, <reason> | only once the user has decided it>

## Ticket
<the request word for word, the issue's text and what it refers to included>

## Facts
- <what exists today> (<file:line>)

## Size
- <question 1 | 2 | 3 of The Size, in short>: <yes | no> — <the evidence the question names>
- Expected: <files> files, <lines> added product lines
- Conclusion: <one piece | offer to divide> (<from the request | from the plan>)

## Answers
- Q-1 <question> — <the answer in the user's words> (<date>)

## Assumptions
1. <what was taken without asking> — <why; what the user would notice if it were otherwise>

## Acceptance criteria
- AC-1 <what the user sees or gets; the empty, failing and repeated cases too; one number, never a range>

## Choices
- <design choice> — <reason>
- Docs: <as Implementer Rule 10 says, for each outside fact a choice rests on>
- Suppression: <as Implementer Rule 5 says, for each check that is switched off>

## Files
- <path> (new | changed) — <what changes>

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
- <from what in the plan> — <why>
```

- What the user would notice stands under Assumptions, never only under Choices or Files.
- Files names callers, registrations, settings, texts and documents too; a change "everywhere" its search and the number of hits.
- A kept copy, a hub file (`hubFiles` in `.claude/quality-profile.json`) and a new dependency are Choices with their reason; for a copy also its count and the user's answer, or `not a copy: <reason>`.

## The Check

You check a plan before code is written. You did not write it. Change no file; run no build and no test. No `## Project rules` in your context: read the rules file that the plan's **Before code** line names, or run its command. Your prompt names a part of the plan: check that part and what it touches. Read the plan's Ticket and Answers, then the code they concern, then the rest of the plan. The `security-reviewer` answers 8 and 9 first, then what else its field covers; the other reviewer answers all.

1. Everything the ticket and the answers ask for has a criterion. Nothing contradicts them, and nothing is built that nobody asked for.
2. Each fact is true: open its `file:line`.
3. The file list is complete: search for the callers, for copies of the same logic, for the places where a new part is made known.
4. What the user would notice has a source in the ticket, an answer, a rule or the code, or stands under Assumptions. An assumption that should have been a question (data lost or doubled, money, access, a contract, or no answer clearly right) is a finding.
5. Each write and each long wait: its answer is lost after the other side did the work; it runs twice; two run at once; it is interrupted or it never ends. What does the user then see, what does the client still send, and what is lost or doubled? A protection elsewhere counts only when you have followed it that far.
6. Each criterion's test would fail if the criterion were broken; `.claude/commands/_test-rules.md` → "What gets a test" and "The real boundary" hold.
7. No project rule is broken, and nothing is built that exists (`.claude/commands/_plan-checks.md` → "Existing types" too).
8. After delivery, does the correct result depend on something that no run in this working copy can show? Yes: name the thing and who controls it. No: name the run or test that shows the whole effect. What the plan does not settle or list under "At delivery" is a finding.
9. Who can reach each new or changed entry, and what can they do with an input it allows?
10. The size: under Size every question of `.claude/commands/frg/light.md` → "The Questions" has an answer, its evidence is true (run the search, open the places), and the conclusion follows from "The Rule". Count the files and the added product lines yourself, by place (migrations count; tests, documents and generated files do not): an expectation far from your count is a finding.

A finding: Critical (the result would be wrong) or Warning; the input or state and the wrong result it leads to, or the rule it breaks; the plan and its source quoted; what has to change. Without one of these it is no finding, and "none" is a valid answer. Your final message is the findings and the answer to 8.
