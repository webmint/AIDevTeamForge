---
disable-model-invocation: true
user-invocable: false
---
# Plan Templates: The Supporting Documents of a Plan

Read by `/frg:plan` when it writes one of these documents: "research.md" in Phase 0, "data-model.md" in 1.1, "contracts.md" in 1.2. The plan itself keeps its template in `/frg:plan` Phase 2.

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
