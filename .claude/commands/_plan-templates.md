---
disable-model-invocation: true
user-invocable: false
---
# Plan Templates: The Plan and Its Supporting Documents

Read by `/frg:plan` when it writes one of these documents: "plan.md" in Phase 2, "research.md" in Phase 0, "data-model.md" in 1.1, "contracts.md" in 1.2.

## plan.md

```markdown
# Plan: [Feature Name]

**Date**: [YYYY-MM-DD]
**Spec**: [path to spec.md]
**Spec hash**: [what `python3 scripts/forge/spec_lint.py hash specs/[feature-name]` prints]
**Status**: Draft
**Format**: 2 [only when the spec has it]

## Summary

[As "Plans" says]

## Technical Context

**Architecture**: [from constitution — which layers are involved]
**Error Handling**: [pattern to use]
**State Management**: [approach for this feature]

## Constitution Compliance

[Verify the planned approach doesn't violate any NON-NEGOTIABLE rules; a plan that would violate one is redesigned, or the rule is flagged here]
- Rule X: [compliant / requires attention]
- Rule Y: [compliant / requires attention]

## Implementation Approach

### Layer Map

[One row per layer of the constitution that the feature touches; the rows below are an example]

| Layer | What | Files (existing or new) |
|-------|------|------------------------|
| Domain | [types, interfaces, use cases] | [file paths] |
| Data | [repositories, API calls] | [file paths] |
| Presentation | [components, views, state] | [file paths] |

### Key Design Decisions

| Id | Decision | Chosen Approach | Why | Alternatives Rejected |
|----|----------|----------------|-----|----------------------|
| DEC-[N] | [decision] | [approach] | [rationale] | [alternatives] |

### File Impact

| File | Action | What Changes |
|------|--------|-------------|
| [path] | Create/Modify | [brief description] |
| [path] | Create/Modify | [brief description] |

[Structural spec: `## Migration` (1.3 step 6)]

## Reuse Map

| New symbol or concept | Search (query · scope) | Hits (file:line) | Registry row | Decision |
|-----------------------|------------------------|------------------|--------------|----------|
| [operation / figure / helper / type / closed-set member / seam] | [name, signature, meaning · scopes] | [file:line or none] | [row or —] | reuse X / extend X / new, because … |

**Registry rows added**: [concept · kind · owner · single definition · consumers, or "none"]

### Copies and Hubs

| Group or hub (from `ratchet.py copies` / `hub-files.py check`) | Copies or edits | Touched by | Decision |
|----------------------------------------------------------------|-----------------|------------|----------|
| [ratchet copies=N regions, or hub n/window path] | [N] | [step or file] | seam task before step [N] / reuse [seam] / registration seam [X] / not a copy: [reason] / hub edit stays: [reason] |

[Or: "No copy group with a copy in a touched file; no hub touched." with the two command summary lines.]

### Responsibilities and Variation Points

| Use case or figure | Controller / owner | Variation point consumed | Seam (reuse / new) | Planning item |
|--------------------|--------------------|--------------------------|--------------------|---------------|
| [use case] | [layer or module, and why] | [concept or "none"] | [seam] | [item id] |

### Seams and Contracts

[For each new seam or new implementation of a seam: the contract (pre, post, invariants) and the shared contract suite it runs. "No new seam" otherwise.]

## Open Themes Touched

| Theme issue | Touched files | Decision |
|-------------|---------------|----------|
| #[n] [title] | [paths] | fix in place (task) / defer: [reason] |

[Or: "No open theme touches this plan's files."]

## Documentation Impact

| Doc File | Action | What Changes |
|----------|--------|-------------|
| [the area's document: `project-docs.py index --for <files>`; none: where `place <files>` puts it] | Update/Create | [what needs documenting] |
| docs/api/[name].md | Update | [new endpoints or changed contracts] |
| docs/architecture.md | Update | [if architecture patterns change] |

[If no documentation impact: "No documentation changes expected — internal implementation only."]

## Build Order

| Step | Change | Files | Produces | Serves | After |
|------|--------|-------|----------|--------|-------|
| 1 | [one logical change, verifiable alone; its boundary test, if any: form and dev dependency; one that deletes stored data says what is lost and which backup is taken first, by whom] | [paths from File Impact] | [every new exported name the step adds: function, type, table, file; or —] | [AC-N (level of its proof), DEC-N, seam, #theme] | [earlier steps, or —] |

## Runtime

[As `_plan-checks.md` → "Runtime" says]

## Risk Assessment

| Id | Risk | Likelihood | Impact | Mitigation |
|----|------|-----------|--------|------------|
| RISK-[N] | [risk] | Low/Med/High | Low/Med/High | [how to handle] |

## Dependencies

[Any external dependencies: packages to install (each with the manifest that declares it, dev dependencies too), services to configure, environment variables]

## Supporting Documents

- [Research](research.md) — if research was performed
- [Data Model](data-model.md) — if data entities are involved
- [Contracts](contracts.md) — if API changes are involved
```

## research.md

`research.md` settles no choice: it compares and marks one option recommended; `_plan-checks.md` → "Open Decisions" settles it (1.5).

```markdown
# Research: [Feature Name]

**Date**: [YYYY-MM-DD]
**Signals detected**: [list which signals triggered deep research]

## Questions Investigated
1. [Question] → [Finding]
2. [Question] → [Finding]

## Alternatives Compared

### [Decision Area]
| Option | Pros | Cons |
|--------|------|------|
| [option A] (Recommended) | [pros] | [cons] |
| [option B] | [pros] | [cons] |

**Recommended**: [option] — [reason]

## References
- [links to docs, examples, or source files consulted]
```

## data-model.md

```markdown
# Data Model: [Feature Name]

## Entities

### [EntityName]
| Field | Type | Required | Description |
|-------|------|----------|-------------|
| id | string | yes | Unique identifier |

### Relationships
- [Entity A] → [Entity B]: [relationship type and description]

### Validation Rules
- [Field]: [constraint]
```

## contracts.md

```markdown
# API Contracts: [Feature Name]

## [Endpoint/Query/Mutation Name]
- **Type**: [GET/POST/Query/Mutation]
- **Input**: [type definition or reference to existing type]
- **Output**: [type definition or reference to existing type]
- **Errors**: [error cases and response format]
```
