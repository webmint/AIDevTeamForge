# CLAUDE.md

This file provides guidance to Claude Code when working with code in this repository.

Forge's rules are in `.claude/rules/forge.md`, which Claude Code loads by itself. If you do not see them in your context, read that file now; if it is missing, tell the user.

## Project Overview

**Name**: {{PROJECT_NAME}}
**Type**: {{PROJECT_TYPE}}
**Framework**: {{FRAMEWORK}}
**Language**: {{LANGUAGE}}
**Build Tool**: {{BUILD_TOOL}}
**Build Command**: {{BUILD_COMMAND}}
**Type Check Command**: {{TYPE_CHECK_COMMAND}}
**Lint Command**: {{LINT_COMMAND}}
**Source Root**: {{SOURCE_ROOT}}

{{WRAPPER_MODE_SECTION}}

## Project Structure

{{PROJECT_STRUCTURE}}

## Development Commands

{{DEV_COMMANDS}}

## Architecture

**Pattern**: {{ARCHITECTURE}}
**Error Handling**: {{ERROR_HANDLING}}
**API Layer**: {{API_LAYER}}
**State Management**: {{STATE_MANAGEMENT}}
**Styling**: {{STYLING}}
**Monorepo**: {{MONOREPO_TOOL}}

## Available Agents

{{AGENT_LIST}}

**Agent Selection** is automatic in `/frg:implement` based on the task's assigned agent. In manual mode you can also launch agents directly with the Agent tool.

## Commit Convention

### Format
Wrapper mode: these forms are for the workspace repository; the source repository's final commit follows "Wrapper Mode" above, without a type prefix.
- **Final commits**: Conventional Commits — `type(scope): description`
  - `feat(scope):` — new feature
  - `fix(scope):` — bug fix
  - `refactor(scope):` — behavior-preserving restructuring
  - `docs:` — documentation only
- **WIP commits**: `[WIP] Task N: title — step`, `[WIP] Fix: description — step`, `[WIP] <document>: feature` (squashed into the final commit)
- **Checkpoint commits**: `[checkpoint] Pre-task N: title`, `[checkpoint] Pre-fix: description` (squashed into the final commit)

### Attribution
{{COMMIT_ATTRIBUTION}}

### Rules
- Keep commit title under 72 characters
- No period at end of title
- Body is optional; use for non-obvious "why"
- One logical change per final commit (WIP commits get squashed)

## References

- [Constitution](constitution.md) — Project rules and patterns
- [Specs](specs/) — Feature specifications, plans, and tasks
- [Memory](.claude/memory/MEMORY.md) — Persistent learnings