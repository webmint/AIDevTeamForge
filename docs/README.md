# AIDevTeamForge documentation

This folder explains how Forge works: what each command does, which agents it calls, what is checked by code rather than by instructions, and where everything is saved. It is written for people. The files Claude actually follows are in `.claude/` and `scripts/forge/`; when this documentation and those files disagree, the files win.

For a first look, read the [main README](../README.md). Come here when you want to know how something works.

## How the pieces fit

Forge is a set of files copied into your project. It has six kinds of parts:

| Part | Where it lives in your project | What it is |
|------|--------------------------------|------------|
| **Commands** | `.claude/commands/frg/*.md` | The slash commands you run (`/frg:specify`, `/frg:fix`, …). Each is a long instruction that Claude follows step by step. The files in `.claude/commands/` whose names start with `_` are shared parts that several commands read; you never run them yourself. |
| **Agents** | `.claude/agents/*.md` | Specialised subagents (frontend engineer, code reviewer, QA, …). Commands hand work to them. `/frg:setup-wizard` creates only the agents your stack needs. |
| **Checklists** | `.claude/checklists/*.md` | What the independent reviewers check before you approve a spec, a plan or a task list, and what the per-task review checks. Yours to edit. |
| **Machine checks** | `.claude/hooks/forge/`, `scripts/forge/` | Code that runs on its own or is called by commands: review records, push limits, spec and plan linting, quality ratchets. These do not depend on Claude remembering a rule. |
| **Rules** | `.claude/rules/forge.md` | Forge's rules for every session and agent, the same in every project; loaded by Claude Code and replaced on update. |
| **Project files** | `CLAUDE.md`, `constitution.md`, `.claude/project-config.json`, `docs/` | Your project's settings and rules, written once by the setup commands and then owned by you. |

A command drives its step: it reads your project files, asks you what only you can decide, hands the work to agents, runs the machine checks, and stops at a gate where you approve.

```
You ──► command ──► agents (do the work)
          │   └───► machine checks (verify it)
          └───► gate: you approve before the next command
```

## Reading order

| File | Read it to learn |
|------|------------------|
| [setup-and-configuration.md](setup-and-configuration.md) | What `/frg:setup-wizard`, `/frg:constitute` and `/frg:onboard` do, every setting, and how to change them |
| [light-path.md](light-path.md) | `/frg:light`, the normal way of a task, and how the way is chosen |
| [feature-flow-spec-to-tasks.md](feature-flow-spec-to-tasks.md) | `/frg:research`, `/frg:specify`, `/frg:plan`, `/frg:breakdown`: how a request becomes approved tasks |
| [feature-flow-build-to-finish.md](feature-flow-build-to-finish.md) | `/frg:implement`, `/frg:review`, `/frg:verify`, `/frg:finalize`: how tasks become a finished, reviewed feature |
| [other-commands.md](other-commands.md) | `/frg:fix`, `/frg:security`, `/frg:audit`, `/frg:review-pr`, `/frg:decompose`, `/frg:evaluate`, `/frg:report-bug`, `/frg:refresh-docs` |
| [agents.md](agents.md) | Every agent: its job, its model, who calls it |
| [machine-checks.md](machine-checks.md) | Every hook and script: what it enforces and when |
| [autonomous-mode.md](autonomous-mode.md) | `/frg:conduct` and the guards that only autonomous mode uses |
| [install-update-files.md](install-update-files.md) | Installing, updating, wrapper mode, and where every file is saved |

## Words used in this documentation

| Word | Meaning |
|------|---------|
| **Spec** | `spec.md`: what the feature must do, as numbered acceptance criteria. Written by `/frg:specify`. |
| **Acceptance criterion** | One checkable statement of required behaviour. `/frg:verify` checks each one. |
| **Plan** | `plan.md`: how the feature will be built. Written by `/frg:plan`. |
| **Task** | One small piece of the plan, in `tasks/NNN-*.md`, built by one agent. Written by `/frg:breakdown`. |
| **Wave** | A run of up to 4 consecutive tasks built in one `/frg:implement W<n>` call. Each task still gets its own checks and review; the full build and test suite run once at the end of the wave. |
| **Gate** | A stop where you approve before the next step. Some gates also have an independent review before them. |
| **Independent gate** | A fresh agent that reviews a spec, plan or task list against a checklist before you see it, so the author does not review its own work. |
| **Reader's version** | A plain-language version of a spec or plan, written for you to read before you approve it. |
| **Constitution** | `constitution.md`: your project's non-negotiable rules. Every task is checked against it. |
| **Light path** | The normal way of a task: `/frg:light`, one plan page (`light-plan.md`), written in one session and built there or in a second one, your yes and the whole final review. |
| **Full path** | `/frg:research` to `/frg:finalize`, by hand or by the conductor: when you ask for it, or nobody is there to answer. |
| **Change spec** | Before 1.82.0: a short spec for a small change. One that is not built goes to `/frg:light`. |
| **Wrapper mode** | Forge lives in a workspace around a client's repository, so the client's repository gets no AI files. |
| **Baseline** | A saved copy of a generated file as the template produced it, so `update.sh` can merge template changes into your edited copy. |
| **Ratchet** | A count your project chooses (for example duplicated blocks from a clone detector) with a committed baseline. It may only go down; growth fails the check. Set in `.claude/quality-profile.json`. |

## Where the rest is

- `CHANGELOG.md` — what changed in each version, and why.
- `.claude/commands/` — the full text of every command.
- `.claude/storage-rules.md` — the complete file and naming rules.
