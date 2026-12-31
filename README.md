# AIDevTeamForge

A development workflow for Claude Code. You install it into your project, and Claude works by its rules: it reads the code, asks you what is open, writes a plan, has it checked, builds after your yes and has the result reviewed by specialised agents. Large or unattended work can take a longer path with a spec, a plan and tasks.

It works on existing codebases and on new, empty projects.

## Requirements

- Claude Code 2.1.352 or newer (`claude --version`)
- git, Python 3.9 or newer, `jq` and `perl` (macOS and most Linux distributions have them)
- Node.js (`npx`) for the Context7 documentation server
- Optional: the `gh` CLI, for `/frg:review-pr` and pull requests on GitHub

## Quick start

```bash
# 1. Copy the template into your project
/path/to/AIDevTeamForge/install.sh /path/to/your-project
```

`install.sh` refuses a project that already has Forge and tells you to run `update.sh` instead (see "Updating a project").

Then open the project in Claude Code and run, once (every Forge command starts with `/frg:`, so none collides with a Claude Code command):

```
/frg:setup-wizard  # finds your stack (or asks, for a new project), writes CLAUDE.md, agents, hooks
/frg:constitute    # writes constitution.md: the rules every task must follow
/frg:onboard       # existing projects only: writes docs/ about your codebase
```

Then open a new session and just say what you want, or name the ticket:

```
add CSV export to the reports page
```

## How a task goes

A task you name is planned in one session and built there or in a second one (`/frg:light`; you need not type it): an agent reads the code, Forge asks you one question at a time, tells the task back with its reach and the way it recommends, shows a one-page plan that two other agents have checked, builds in steps after your yes, has the whole change reviewed and reports what was and was not checked. For very large work it recommends the full path, or dividing it. A bug goes to `/frg:fix`. More: [docs/light-path.md](docs/light-path.md).

## The full path

It runs when you ask for it, or when nobody is there to answer:

```
/frg:research → /frg:specify → /frg:plan → /frg:breakdown → /frg:implement → /frg:review → /frg:verify → /frg:finalize
              approve    approve   approve     per task
```

| Command | What it does |
|---------|--------------|
| `/frg:research "idea"` | Finds what already exists (code, definitions, copies, a linked issue) and the points such work leaves open. Every spec starts from its report. |
| `/frg:specify` | Writes the spec with acceptance criteria. Asks you the decisions no source answers. **You approve.** |
| `/frg:plan` | Technical plan: architecture, data, contracts. Asks you the open technical choices. **You approve.** |
| `/frg:breakdown` | Ordered small tasks, each with an agent and what it expects and produces. **You approve.** |
| `/frg:implement` | Builds the next task, or `3`, `1-5`, `W2` (a wave), `all`. Each task is checked and code-reviewed. |
| `/frg:review` | Security, performance and test review of the whole feature. Findings only. |
| `/frg:verify` | Checks every acceptance criterion and your original request. Verdict: approved, needs work or rejected. |
| `/frg:finalize` | Writes the summary and docs, squashes the work commits. Ready for a pull request. |

Before you approve a spec or a plan, a separate agent reviews it against a checklist, and you get a plain-language version of it plus a few questions to answer one at a time.

## Other commands

| Command | Use it for |
|---------|------------|
| `/frg:light "task"` | New or changed behaviour, with one plan page. Runs by itself when you name a task. |
| `/frg:fix "bug"` | A bug with one cause. Also `/frg:fix bugs/003-name.md` from the bug list. |
| `/frg:review-pr 42` | Strict review of a pull request that had no spec; `main...my-branch` reviews local commits. |
| `/frg:security [path \| --full]` | Security review. Read-only. |
| `/frg:audit` | Adversarial review of the whole codebase. With the audit gate on, due after every 3 merged features. In `advisory` mode (`auditGate.mode`) the reasons are printed and no spec is refused. |
| `/frg:decompose "big idea"` | Divides a request too big for one piece of work into parts, and creates them as Jira or GitHub issues after your yes. Forge also offers it when a request turns out too large. |
| `/frg:evaluate PROJ-1 PROJ-2` | Sizes a backlog before anyone starts: size, reason, likely path, open questions, dependencies. Changes nothing. |
| `/frg:report-bug "description"` | Saves a bug to `bugs/` for later. |
| `/frg:refresh-docs` | Updates docs that went stale. |

Each command's full behaviour is in `.claude/commands/frg/<name>.md`.

## Conductor mode (the default)

Choose "Conductor" in `/frg:setup-wizard` (its default). Then the full path runs by itself, one agent per step:

```
/frg:conduct "add CSV export"         # one task, research to pull request
/frg:conduct                          # resume, or take the next roadmap item
```

You approve every spec, every plan and the pull request before it opens (`PR_APPROVAL: "auto"` opens it without asking when the review and the verification passed); an independent `/frg:review-pr` runs in a separate session before that, when nothing is pushed yet, and you choose which of its findings to fix. Otherwise it asks only when it cannot decide (a product question, credentials, the same blocker three times). One session works on one task; open another session (`claude -w <name>`) for a second. A hook limits pushes to feature branches; only you merge. Commands you type, such as `/frg:decompose` or `/frg:audit`, run as usual. "Manual" in the wizard keeps every step by hand.

## What keeps the quality up

- **Automatic checks**: type check, lint and affected tests after every task, the build and the full test suite once per wave. Failures go to a repair agent (up to 3 tries).
- **Code review per task** on the full path, with a recorded review; a task cannot be committed without it. A light task is reviewed whole at its end.
- **No code before your yes** in a light task: a hook refuses it.
- **Planning on the right model**: a command that plans stops and asks when the session runs below `MODEL_THINK` at effort high; for the build a cheaper session is recommended (`docs/light-path.md`).
- **Rules that arrive**: an agent that writes or reviews code starts with the rules of the constitution and of the area documents for its files.
- **Independent gates**: a fresh agent reviews each spec, plan and task list against `.claude/checklists/`.
- **Reuse check**: agents look for existing code before writing new code; a duplicate is a Critical review finding.
- **Test rules**: every test must fail if the feature were broken.
- **Constitution**: project rules checked before every task.
- **Comment truth**: comments and docs that the change made false are reported.
- **Context guard**: before Claude Code compacts a long session, the state of the work is written into files, and the work goes on. Set `"autoCompactWindow": 285000` in the project's `.claude/settings.json` (new installs have it): without it a light task only warns while the session keeps growing, and other work pauses and asks you to compact.

## Where things are saved

```
specs/<KEY|NNN>-feature-name/   # everything for one feature
  light-plan.md  research-report.md  spec.md  history.md  plan.md  tasks/  gates/  reviews/  review.md
  verification.md  summary.md  escapes.md  runs/
bugs/                           # bug reports
audits/                         # /frg:audit reports and the open-findings register
decompositions/                 # /frg:decompose ticket trees, /frg:evaluate sizes
```

A feature directory uses the ticket key when there is one (`PROJ-1305-user-report`, `GH-123-user-report`), otherwise a number (`001-user-report`). Full rules: `.claude/storage-rules.md`.

## Updating a project

When the template gets a new version, update a project that already uses it:

```bash
./update.sh --dry-run /path/to/your-project   # preview
./update.sh /path/to/your-project             # apply
```

Your own work is kept, and every file is copied to `.claude/.update-backup/` before it changes:

| Files | On update |
|-------|-----------|
| Commands, Forge's rules (`.claude/rules/forge.md`), scripts and hooks (`scripts/forge/`, `.claude/hooks/forge/`) | Replaced. |
| `CLAUDE.md`, agents | Merged: template changes applied, every line of yours kept. |
| `constitution.md`, memory, specs, docs | Never touched. |
| `project-config.json` | Missing keys are added, only after you confirm. |
| `quality-profile.json` | Kept, apart from renamed command paths. |
| Files listed in `.claude/forge-local-edits` (one path per line) | Merged, not replaced. On a conflict your file is kept and the attempt is saved under `.claude/.update-backup/`. |
| `.mcp.json`, `.gitignore` | New entries added; an MCP entry of Forge's that you did not change gets the present version. |
| `.claude/checklists/` | Items still in the template's words are updated; yours are never touched. |
| New template files | Copied only if missing. |

It ends with one short list of what is left for you, and one sentence to give Claude when something needs reading. What changed is in `CHANGELOG.md`. `update.sh` will not take a project back to an older Forge checkout unless you add `--force`.

## Wrapper mode (client projects)

Keep all AI files outside a client's repository:

```bash
/path/to/AIDevTeamForge/install.sh --wrapper /path/to/workspace client-project
```

```
workspace/              # your repo: .claude/, CLAUDE.md, specs/, docs/
└── client-project/     # client's repo, ignored by the wrapper, no AI files
```

Work commits in the client repo are squashed by `/frg:finalize` into one commit, `[TICKET-ID] - Description`, after you confirm the message.

## Customising

After `/frg:setup-wizard` you can edit:

- `constitution.md` — your project's rules
- `.claude/agents/*.md` — what each agent knows about your project
- `.claude/checklists/*.md` — what the gates check (each can be turned off)
- `CLAUDE.md` — the facts only your project knows; put your own text on its own line, never inside a Forge line ([why](docs/install-update-files.md#three-way-merge-for-agents-and-claudemd))
- `.claude/rules/<topic>.md` — your own process rules, in files of your own; `forge.md` beside them is Forge's and is replaced on update

## More

- [`docs/`](docs/README.md) — how everything works: commands, agents, gates, machine checks, autonomous mode, updates
- `CHANGELOG.md` — what changed in each version
- `.claude/commands/` — the full description of every command
- `.claude/storage-rules.md` — file and naming rules

## License

MIT
