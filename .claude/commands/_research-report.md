---
disable-model-invocation: true
user-invocable: false
---
# The Research Report: Its Form

Read by `/frg:research` Phase 4. "Phase" and "step" mean those of that command, "the binding" is `.claude/quality-profile.json`.

```markdown
# Research: [Topic Name]

**Date**: [YYYY-MM-DD]
**Investigated at**: [`git merge-base HEAD <ref>`: the last commit of `<ref>` in the code the search read (wrapper mode: both in the Source Root); `<ref>` = the first that resolves (`git rev-parse --verify -q`): the binding's `integrationRef` (wrapper mode, in the Source Root: its `sourceIntegrationRef` first), `origin/[DEFAULT_BRANCH]`, `[DEFAULT_BRANCH]`; the report is valid only for the code at this commit]
**Scoped paths**: [the paths Phase 2 searched and the documents whose facts it uses, so staleness can be checked against them; wrapper mode: relative to the Source Root, where that check runs]
**Issue**: [KEY — summary; `KEY — not read (<reason>)`; omit this line when the topic names no issue]
**Audit gate**: [only after "start anyway" in Phase 1 step 10: `started while blocked (<the printed reasons>) — <user's reason>`; omit otherwise]
**This part**: [after a split (Phase 4, Size Check): the part this report covers; omit otherwise]
**Request (verbatim)**:
> [the request kept in Phase 1 step 5, word for word; every line prefixed `> `, a blank line as `>`]
>
> Issue [KEY] — [title]:
> [the issue's description from step 8, quoted the same way; omit these lines when no issue was read]

**Depends on**:
> [KEY] — [title]:
> [that issue's description from step 9, quoted the same way; one such block per issue read, in the order written, a blank line between blocks]

[KEY — not read (<reason>), one line per key step 9 did not read; omit the whole field when step 9 found no keys. Never part of the Request (verbatim) block]

## Summary

[What the request touches, what already exists for it (definitions and copies), and the constitution rules that apply; no direction]

## Codebase Findings

### Existing Related Code
| Area | Files | Relevance |
|------|-------|-----------|
| [module/area] | [file paths] | [how it relates; a documented fact with its document] |

### Patterns Available
- [Pattern]: [where it is used, file paths]

### Definitions and Copies
| Concept | Definition (symbol, path; registry row or "not registered") | Copies (count, paths) | What it does |
|---------|-------------------------------------------------------------|-----------------------|--------------|
| [concept] | [symbol, path; registry row] | [N: paths, or "none"] | [behaviour] |

"None found" is valid only with the searches that found nothing (scopes and terms).

### Package Checks
| Package | Test runner | CI runs its tests | Lint rules switched off |
|---------|-------------|-------------------|-------------------------|
| [path] | [runner, or "none"] | [yes: file and command, or "no"] | [rule: where or count, or "none"] |

### Page, Session, Build
- Leaving or reloading the page: [what happens today, file paths; or "not concerned: <reason>"]
- Session and sign-out: [the same]
- Build-time variables: [the same]

### Gaps
- [Missing infrastructure or patterns that no Open Point names]

## Open Points

Candidates for `/frg:specify`, not requirements: nothing here is decided or recommended.

| No. | Point | In the code | What follows | Known from |
|-----|-------|-------------|--------------|------------|
| 1 | [the case of this request that is open; its variants by name, none preferred] | [`file:line` and what it does there, "sibling" when it is not this request's path; or "missing: <searches>"; "differs from what is usual: <how>"] | [what the user gets, loses or has to arrange under each variant] | [`code`; `checked: <link>`; `unverified`] |

[The one that costs most to change later comes first; "None." when none is left. What comes from knowledge stands only here and in External Research, always with its mark.]

## Constitution Constraints

| Rule | What it requires of the code the request touches |
|------|--------------------------------------------------|
| [rule reference; its mark `from code, not confirmed`, when it has one] | [the requirement] |

## Proposed interface

[Only for an agreement leaf of `/frg:decompose` (`_decompose-parts.md` → "Where it stops"): the proposed interface for each boundary its `Outcome:` lists, from the provider's side. Omit this section for every other request.]

## External Research

[Only what Phase 3 found beyond the Open Points. Otherwise omit this section entirely.]

### Libraries/Tools Found
| Library | Status | Compatibility | Notes |
|---------|--------|---------------|-------|
| [name] | Active/Maintained | Yes/No | [brief] |

### References
- [each claim a decision will rest on, with its link; `unverified: <claim>` when no source settled it]

## Split

[Only when a size signal fired (Phase 4, Size Check): the signals and numbers; the question and answer word for word, dated, the (Recommended) mark and its reason kept; after a split, each other request of the split as written in the answer (the recommended option has one), one per line; omit the section otherwise]
```
