---
disable-model-invocation: true
user-invocable: false
---
# The Research Report: Its Form

The one report on what the code says about a request. **S** marks what the agent `scout` writes; the rest is `/frg:research`'s: "Phase" and "step" mean those of that command, and a report written for `/frg:light` lacks it until the task goes the full path. "The binding" is `.claude/quality-profile.json`. The marks are not copied.

```markdown
# Research: [Topic Name]

**Date**: [YYYY-MM-DD]
**Investigated at** (S): [`git merge-base HEAD <ref>`: the last commit of `<ref>` in the code the search read (wrapper mode: both in the Source Root); `<ref>` = the first that resolves (`git rev-parse --verify -q`): the binding's `integrationRef` (wrapper mode, in the Source Root: its `sourceIntegrationRef` first), `origin/[DEFAULT_BRANCH]`, `[DEFAULT_BRANCH]`; the report is valid only for the code at this commit]
**Scoped paths** (S): [the paths searched, a file outside them that the report cites, the documents whose facts it uses (not in wrapper mode; never manifests, CI files and lint configs), so staleness can be checked against them; wrapper mode: relative to the Source Root, where that check runs]
**Issue**: [KEY — summary; `KEY — not read (<reason>)`; omit this line when the topic names no issue]
**Request**: [`clear — …` or `unclear — …`, before anything is asked: `_task-forming.md` section 2]
**Way**: [once the task is formed: as in the light plan (`_light-plan.md`)]
**Scope**: [once decided: `.claude/storage-rules.md` → "Feature Size" → "The record"; omit otherwise]
**Audit gate**: [only after "start anyway" in Phase 1 step 10: `started while blocked (<the printed reasons>) — <user's reason>`; omit otherwise]
**Request (verbatim)**:
> [the request kept in Phase 1 step 5, word for word; every line prefixed `> `, a blank line as `>`]
>
> Issue [KEY] — [title]:
> [the issue's description from step 8, quoted the same way; omit these lines when no issue was read]
>
> Task, [not confirmed yet | confirmed by the user (<date>) | not confirmed, from the sources]:
> [the retelling, then each question and answer word for word (`_task-forming.md` → "The Record")]

**Depends on**:
> [KEY] — [title]:
> [that issue's description from step 9, quoted the same way; one such block per issue read, in the order written, a blank line between blocks]

[KEY — not read (<reason>), one line per key step 9 did not read; omit the whole field when step 9 found no keys. Never part of the Request (verbatim) block]

## Summary (S)

[What the request touches, what already exists for it (definitions and copies) and what is missing; no direction]

## Codebase Findings (S)

### Existing Code
| Area | Files | How it works today |
|------|-------|--------------------|
| [module/area; "nearest of its kind" for what a new piece would sit beside or copy] | [file:line] | [what the request meets there; a documented fact with its document] |

### Definitions and Copies
| Concept | Definition (symbol, path; registry row or "not registered") | Copies (count, paths) | What it does |
|---------|-------------------------------------------------------------|-----------------------|--------------|
| [concept or repeated block] | [symbol, path; registry row] | [N: paths, or "none"] | [behaviour] |

"None found" is valid only with the searches that found nothing (scopes and terms).

### Missing
- [what must be made; the searches that found nothing]: builds on it: [what needs it, with places, or "nothing"]

### Must Change
| Area | Places (count and the search or the list) | Each place |
|------|-------------------------------------------|------------|
| [area] | [n: ...] | [the same change; or its own judgement: what differs] |

### What Stops It
- [each check or state that today refuses, disables or hides the action that the request changes, in every place the change reaches]: [`file:line`; what the user then sees]; [the request says: goes on | ends | silent]; "none" with the searches

**Count**: [n] product files to change, [n] to create (as `_door.md` → "The Scale" counts)

### From Outside
- [access, data, a decision, another team or system]: [why; who gives it, when the records say so]

### Package Checks
| Package | Test runner | CI runs its tests | Lint rules switched off |
|---------|-------------|-------------------|-------------------------|
| [path] | [runner, or "none"] | [yes: file and command, or "no"] | [rule: where or count, or "none"] |

### Page, Session, Build
- [leaving or reloading the page; session and sign-out; build-time variables: what happens today, file paths, or "not concerned: <reason>"]

## Open Points (S)

Candidates, not requirements: nothing here is decided or recommended.

| No. | Point | In the code | What follows | Known from |
|-----|-------|-------------|--------------|------------|
| 1 | [the case of this request that is open; its variants by name, none preferred] | [`file:line` and what it does there, "sibling" when it is not this request's path; or "missing: <searches>"; "differs from what is usual: <how>"] | [what the user gets, loses or has to arrange under each variant] | [`code`; `checked: <link>`; `unverified`] |

[The one that costs most to change later comes first; "None." when none is left. What comes from knowledge stands only here and in External Research, always with its mark.]

## Constitution Constraints

| Rule | What it requires of the code the request touches |
|------|--------------------------------------------------|
| [rule reference, for a business rule its document; its mark `from code, not confirmed`, when it has one, as every unmarked line of a document does] | [the requirement] |

## Proposed interface

[Only for an agreement leaf of `/frg:decompose` (`_decompose-parts.md` → "Where it stops"): the proposed interface for each boundary its `Outcome:` lists, from the provider's side. Omit this section for every other request.]

## External Research

[Only what Phase 3 found beyond the Open Points: each library or tool with its status, compatibility and facts; each claim a decision will rest on with its link, `unverified: <claim>` when no source settled it. Otherwise omit this section.]

## Questions

[Only while questions wait for the user: a runner's, or an unclear line that nobody there could decide (`_task-forming.md` sections 2 and 6)]
```
