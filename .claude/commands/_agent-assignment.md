---
disable-model-invocation: true
user-invocable: false
---
# Agent Assignment: File-Layer Mapping

This file is the single source of truth for assigning agents based on the files being changed. Referenced by `/frg:breakdown`, `/frg:fix` and the breakdown-gate.

Each command reads this table and selects the agent whose row best matches the files involved. If the specific agent doesn't exist in `.claude/agents/` (not all projects generate all agents), use the Do-tier specialist of the layer the files sit in (`backend-engineer`, `frontend-engineer`, `mobile-engineer`), else `architect`; when none of them exists, launch `general-purpose` with the selected row's role, and its prompt says so.

**Mechanical tasks** (`/frg:breakdown` only): a task that follows an existing pattern and makes no design choice goes to the agent that the mechanical table of `.claude/commands/frg/breakdown.md` → "Assign Agent" names, not by the table below. A reviewer reads that table before calling such an assignment wrong.

Agents marked `# Forge-owned` in their file get no task.

## Assignment Table

| Files in... | Agent |
|-------------|-------|
| Domain models, the interfaces of repositories and use cases, contracts, architectural decisions | architect |
| State management with orchestration logic (BLoC, Redux reducers with business rules, Pinia stores with computed logic) | architect |
| API endpoints, controllers, middleware, services, server-side logic; implementations of use cases and repositories (in an app: the specialist of its layer) | backend-engineer |
| UI components, styles, routes, composables, stores | frontend-engineer |
| Mobile screens, navigation, native modules, platform-specific code, app lifecycle | mobile-engineer |
| Both core + UI (tightly coupled change) | architect first, then frontend-engineer (`/frg:breakdown`: two tasks; `/frg:fix` runs one agent: the one whose layer holds the root cause) |
| Bug investigation with runtime symptoms | runtime-debugger |
| Performance-critical path or optimization task (a change primarily about performance; other changes go by their layer) | performance-analyst |
| Auth, secrets, input validation, security hardening (a change primarily about security; other changes go by their layer) | security-reviewer |
| Database schemas, migrations, queries, seed data | db-engineer |
| API contract design, OpenAPI specs, endpoint structure | api-designer |
| CI/CD, Docker, deployment config, infrastructure | devops-engineer |
| Data migration scripts, backward compatibility layers | migration-engineer |
| Accessibility, design system compliance, UI audit | design-auditor |
| Shared utilities, type definitions, cross-cutting concerns | the Do-tier specialist of the layer the files sit in (backend-engineer, frontend-engineer, mobile-engineer, …; architect when the project has none) |
| Unclear or mixed | the Do-tier specialist of the layer that holds most of the files (architect when the project has none) |

**Tests follow the code under test**: tests for a change are written by the agent and in the task that changes that code; a dedicated end-to-end test task is the exception and goes to `qa-engineer`.

**Isolated directories**: a project may name directories that only one agent or phase may touch (generated code, fixtures owned by one task, a held-out test set). Add them as rows `| <dir> (isolated) | <agent> only |`; every other agent treats them as read-only.
