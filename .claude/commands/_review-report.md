---
disable-model-invocation: true
user-invocable: false
---
# The Review Report: Ids, What Is Fixed Now, Format

Read by `_final-review.md` before `specs/<feature>/review.md` is written; its values (`<base>`, `<DOCS>`, `<NOT TESTED>`) hold here.

A constitution violation from any agent is Critical, never lowered. A finding that the user chose to leave (`_serious-defect.md`) is listed as `known, left by the user (Q-N)` and stands in neither list below.

## Whose Code

**The feature's code** is what it added or changed (a fix without a feature: `<base>` is its checkpoint): `git blame -s -L <from>,<to> ^<base> -- <file>` on the finding's lines (wrapper mode: in the Source Root) prints a commit without a leading `^`; `00000000` is an uncommitted line, the feature's too, and so is a file git does not know. All lines with `^`: **older code**, unless a line that `git diff <base> -- <file>` shows as removed causes the finding: then it is the feature's. For something that is missing, blame the lines where it belongs. In doubt it is the feature's.

A defect in older code counts as the feature's only when the feature makes it reachable, makes it worse, or relies on it for a criterion; the finding says which, with the file:line of the feature. Every other one stands under "In older code" with its severity and id: never on **Fix now** or **Ask**, no issue for `/frg:verify`, and in a fix round only when the user names it. It is named to the user in the closing message, security and data first; a runner puts it under `## For the register`, a Critical, High or data defect also on `follow-ups:`.

## A Better Alternative

Read the change as a whole once for a choice of place, structure or reuse that leads to a result an alternative avoids: a wrong or lost value, a state the user cannot leave, a second place that has to be edited, a call that fails at the scale the project has. A finding names the alternative, that consequence, and what shows it (file:line, a documented fact, a criterion); its severity follows the consequence. Read the recorded decisions first (the spec or light plan, `plan.md`, `history.md`): one the user took knowing the consequence stands. An alternative that is only different is no finding.

## Ids and Lists

Each finding gets an id, `REV-1`, `REV-2`, …, one sequence for the whole report; the lists at its top name them:
- **Fix now**, of the feature's code: every Critical, every High and Medium security finding, every false sentence of PHASE 4.7, every Warning or High about behaviour the user sees or about data, and every Warning about a criterion or a behaviour that no test would fail for. Repetition in test files stands here only when a project rule that names test code makes it Critical, or when it made a ratchet grow and one shared helper takes it out. So does an `ABOVE BASELINE` count that the feature caused, unless an exception of PHASE 4.6 holds. The other Warnings are open items.
- **Ask**: a finding, or an `ask` line of the Completion Notes, that you would close or leave open because the spec asks for the behaviour or does not mention it, and that is serious: `.claude/commands/_serious-defect.md`, read then. It stays out of **Fix now** until the user has chosen "fix now"; interactive: ask before you write the report.

```markdown
# Review Report: [<KEY|NNN>-feature-name]

**Date**: [date]
**Spec**: [path of the spec or light plan]
**Changed files**: [count]
**Reviewed**: [the line of `code-state.py mark`: `commit …, base …, code …`, whole]
**Scope**: [full | what `_second-pass.md` says]
**Fix now**: [ids | none]
**Ask**: [ids | none]

## Security Review

- Critical: [N] | High: [N] | Medium: [N] | Info: [N]

[For each finding:]
- **REV-[N] [Severity]** — [file path]: [description]
  Recommendation: [suggested fix]

## Performance Review

- High: [N] | Medium: [N] | Low: [N]

[For each finding:]
- **REV-[N] [High/Medium/Low]** — [file path]: [description]
  Recommendation: [suggested optimization]

## Test Assessment

- AC items with test coverage: [N] of [M]
- Verdict: ADEQUATE / GAPS FOUND
- Not tested: [each `Not tested:` line of `<NOT TESTED>`, or "none"]

[For each gap or weak test:]
- **REV-[N] [Severity]** — [AC-N or file:line]: [what is missing or what the test would not notice]

## Adoption Check

- Concepts matched to the diff: [N] | Registry rows checked: [N] | Reuse Map rows confirmed: [N of M] | New exports: [N]
- Bypasses in this spec: [N] (Critical) | in older code: [N] (follow-ups)
- Better alternatives and the project's own checklist items: [each: **REV-[N] [severity]** — [checklist id, if any] [file:line]: [what fails, or the alternative and the consequence it avoids]; "none"]
- Outside facts nobody confirmed: [each `Docs:` line of `<DOCS>` marked `unverified`, with what goes wrong when it is not so; "none"]

[For each bypass:]
- **REV-[N] [Critical / follow-up]** — [file:line]: [concept] derived outside `[single definition]`

## Structural Check

- Ratchets grown: [N] (Critical) | above their baseline: [names, each with what the added lines show] | not measured: [names, with the reason] | lowered: [names] | Copies added: [N] (Critical unless decided) | Hub edits: [N decided / M undecided]

[For each finding:]
- **REV-[N] [Critical / Warning / follow-up]** — [ratchet name, copy group regions, or hub path]: [what grew or was copied] — plan decision: [row or "none"]

## Comment and Document Truth

- Blocks listed: [N] | False sentences: [N] (Warning)

[For each false sentence:]
- **REV-[N] Warning** — [file:line]: "[the claim]" — the code: [what it does, file]

## Code Review

[Only when Phase 4.8 ran; each finding: **REV-[N] [Severity]** — [checklist id, if any] [file:line]: [the input or state and the wrong result, or the rule broken]]

## In older code

[Each as "Whose Code" says, security and data first: `REV-[N] [severity] — [file:line]: [what is wrong]`. "None" when empty.]

## Follow-ups

[Seam-first items for a later spec: bypasses in older code (one per concept) and undecided `new-hub` files. "None" when empty.]

## Fixed since an earlier review

[A rerun only: one line each, `[id] [severity] — [file]: [what it was]`, or `[id] [severity] — no defect: [file:line that shows it]`. Omit when empty.]
```
