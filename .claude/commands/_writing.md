---
disable-model-invocation: true
user-invocable: false
---
# Writing: Documents a Person Can Read

Referenced by the commands that write specs, plans, tasks and reports, and by `/frg:light` and `/frg:fix` ("Business Rules"). Labels and their forms: `.claude/storage-rules.md` → "Labels".

## Rules

- Each fact is written once.
- The spec says WHAT; the plan says HOW.
- A decision gets one sentence of why.
- A document refers to another document by path and label instead of retelling it, and copies only what its format asks for.
- A label in prose carries a few words of what it names ("AC-3, the total after a discount"), never the id alone; header fields (`**Spec criteria**:`, `**Decisions**:`) keep bare ids.
- A document states what holds, not how the run went (steps taken, agents launched, inputs read, checks run, what was tried first), except the lines its format names.

## Specs

A spec with the header line `**Format**: 2` holds in each section only what the section names.
- **1. Summary**: for people, in plain words: what is built and why it is needed, what is not built, and what the user decides. No labels, paths or quotes.
- **2. Current State**: only the facts the criteria and the plan depend on, with `file:line`; for the rest, a link to `research-report.md`, never a retelling of it. `/frg:plan` reads this section and Affected Areas instead of `docs/`, so the docs facts it needs are here.
- **3. Behaviour and Acceptance Criteria**: one `### 3.N <name>` group per behaviour. Each group has at most a few lines of behaviour (who acts, when, on what), then its criteria, numbered across the spec. A rule is stated once, in its criterion; the behaviour lines do not repeat it. When the request names a design, the group names its source and version, and its criteria hold every field, state and user-visible text of the screens.
- **3a. Business Rules**: as "Business Rules" below says.
- **5. Out of Scope**: one line per entry; one that leaves out something the request describes ends with what allows it in brackets (the request's words, `Q-N`; `DEC-N` only in a spec an autonomous runner wrote).
- **6. Technical Constraints**: what `constitution.md`, `CLAUDE.md` and `.claude/rules/` do not already say (a rule they hold is named, not copied): the external systems the change depends on and the existing features it must not break.
- **7. Decisions**: one sentence of why each; numbered after the highest `DEC` in the spec and its plan, so a revision after the plan does not reuse a number.
- **8. Open Questions**: numbered as `_intent-check.md` → "The Request Record" says. Once answered, the answer goes to `history.md` and the line goes.
- **9. Risks**: numbered after the highest `RISK` in the spec and its plan.

The request, answers, gate findings and amendments live in `research-report.md`, `history.md` and `gates/`, and the spec does not copy them. The header's `**Status**:`, `Approved by user …` and `Self-approved …` lines stay.

## Business Rules

The section of a spec, a light plan or a changing fix for the rules of the business (`_project-docs.md` → "The Rules Section") that the work adds, changes or ends. After the yes these words stand in the document, marked as confirmed, until another yes. None: `none`.

In this order: write every entry with the words you propose; run **The check** and repair until it finds nothing wrong; then ask. No question about a rule is asked before that, and its words are those of the entry.

```markdown
- add, `docs/<area>.md`
  - new: <the rule>
- change, `docs/<area>.md`
  - today: <its words there, copied without the mark and what follows the dash>
  - new: <the rule>
- drop, `docs/<area>.md`
  - today: <its words there>
```

- **What belongs here**: a rule that outlives the work, so that the next change in this area has to keep it, not a criterion that only describes this one. Each rule is one sentence that makes sense without the ticket, with no id, date or path. A rule that so far was only read from the code and that the work rests on may be added in its present words: the yes confirms it.
- **The document** of a new rule is that of the area which decides it, also when a rule of its kind stands in `constitution.md`: `python3 scripts/forge/project-docs.py index --for <files>` names it, `place <files>` the place of a new one. It is `constitution.md` only when the area's document is in free form or code of every area must keep the rule (say which in brackets behind the name). **A rule that stands in `constitution.md`** changes or ends there, and the document gets no entry for it; an unmarked line there follows the code. Each line of the constitution that states the rule in other words (a row of the glossary too), and a line marked `[confirmed]` that says the same, is an entry of its own: left as it is, it stays in force and contradicts the new one. When only the copy in the constitution ends and the same words, marked, go on in a document: ``drop, `constitution.md` (stays in `docs/<area>.md`)``, and no entry for the document. For a part of a longer line, `today:` and `new:` hold that part.
- **The check**, also again after each change: `python3 scripts/forge/project-docs.py rules specs/<directory>`. Repair what it calls wrong, and read the lines it names.
- **The yes**: the message that asks for it holds every entry in its exact words, with the document and, for a changed or ended rule, the words of today; no entry: one line that says so. An entry that the script calls `a question of its own` is asked before that, in a message that asks nothing else, and answered before the approval is asked for: both wordings and what the change means for what works today. One that an earlier answer settled in these words is not asked again.

## Plans

In a plan with the header line `**Format**: 2`:
- **Summary**: in words, as `.claude/rules/forge.md` → "Talking to the User" says: the approach, how many files are new and changed, the key decisions and the high risks.
- **Key Design Decisions**: each row opens with `DEC-N`, continuing the spec's Decisions (the highest `DEC` in the spec and the plan, plus one). The answer to a question `/frg:plan` asks is a row here, never a `Q` entry.
- **Risk Assessment**: each row opens with `RISK-N`, continuing the spec's Risks (the highest `RISK` in the spec and the plan, plus one).

An older spec's plan has no Format line and no Id columns, and its Summary says what it implements and how.

## Tasks

In a task file (`.claude/storage-rules.md` → "Task File Format"):
- **Description**: what the task changes and why.
- **Change Details**: one change per bullet. The implementer gets the task, its criteria and the decisions it cites, not the plan: Change Details carry every name, signature and value from the plan that the change needs. Decisions are cited by `DEC-N`, not re-argued.
- **Done When**: the checks that prove the task, in its criteria's own terms (values, names, messages). A check that restates a rule of `constitution.md` or `contracts.md` cites it (file and section) and keeps its whole scope.
- **Completion Notes**: the template's fields, with what happened. `**Notes**`: deviations from the task or plan, each with one sentence of why, and what a later task must know; a record another step writes there (a `false positive: <reason>`, a reverted Warning, a fixed code-review Critical and what it was, `Batch gate failed`) is one line. No review or gate narration (verdicts, finding counts, test totals).

## A Value Not Given Yet

A value only the user knows that is still open (an Open Question of the spec, a plan row that is the user's to give) is built as a required setting. The plan step, the task and the change say so: the value is unknown (which question), the setting's name, and that a missing or empty setting is an error at start that names it (a Done When proves it). No invented or empty value goes into the product's code, config or examples; an example file names the setting in a comment. Tests and end-to-end runs set a test value of their own.

When the code cannot be written without the value itself, the plan asks for it again, and the breakdown stops until the user gives it or leaves the part out.

## Reports

The research report, `review.md`, the verify report, `summary.md`, gate reports and the decomposition file (`/frg:decompose`):
- **A finding** says what is wrong, where (`file:line` when in code) and what to do, in plain words, with the reason that shows it and nothing more.
- **A passing check** gets its result, not how it was checked; the research report's "None found" still names the searches that found nothing.
- **A gate report** keeps the evidence `_independent-gate.md` asks for.
