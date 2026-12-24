---
disable-model-invocation: true
user-invocable: false
---
# Project Docs: One Structure for Every Document

How a document under `docs/` is written, whoever writes it (`/frg:onboard`, `/frg:refresh-docs`, `/frg:finalize`, `/frg:fix`). `scripts/forge/project-docs.py` checks it.

The reader is an agent with a request or a task. It decides from the header whether the document is about its work, opens the one section that answers its question, and goes to the code from there. So a document holds facts and where they are in the code: no introduction, tutorial, history or praise.

## The Structure

Every document has this header and these seven sections, in this order.

```markdown
# Sign-in

**Covers**: sign-in, sign-out, session refresh and lockout after failed attempts, for staff and customers
**Sources**: `src/auth/`, `src/shared/token.ts`
**Entry points**: `login` (`src/auth/service.ts`), `requireRole` (`src/auth/guard.ts`), `POST /sessions` (`src/auth/routes.ts`)
**Checked**: 2026-01-31, sources 3f9a1c2b7d10

## Behaviour

## Contracts

## Rules

## Flow

## Extend and reuse

## Pitfalls

## Not here
```

**The header** answers a search, one line per field:
- **Covers**: one sentence in the words a request would use: the domain concepts, their other names in the project, the screens and roles.
- **Sources**: the files and directories (ending in `/`) whose change can make the document wrong, as few and as narrow as that allows; never the whole source root.
- **Entry points**: the up to eight symbols, routes or commands other code or people start from, or `none`.
- **Checked**: written only by the script (below).

**The sections**:

| Section | Holds |
|---|---|
| Behaviour | what it does as seen from outside: per action or state the result, the defaults, the failure cases, who may do it |
| Contracts | what others may call, send or store: exported signatures, endpoints (method, path, access, request, response, errors), events, entities and their fields, configuration keys with defaults |
| Rules | what must stay true: invariants, business rules, limits, allowed dependency directions |
| Flow | the main path from entry to result, one step per line with its symbol, and where an error goes |
| Extend and reuse | where a new variant goes (the files, the registration), which helpers and types already exist for it, and a real caller to copy a call from |
| Pitfalls | what a change here breaks unexpectedly: hidden coupling, order dependence, copies that must stay equal, code that departs from `constitution.md` |
| Not here | what a reader would look for and not find: behaviour the code does not have, `Not known: <what could not be established>`, files not read, and the document that has it when another one does |

After these a document may keep sections of its own: the canonical sources registry of `docs/architecture.md`, or a passage of a converted document that fits none of the seven. Add no others.

**What each kind of document is for**:
- **overview**: Behaviour is what the product does and for whom, then one line per area with a link to its document, including the small areas that have none; Contracts is the ways in (applications, jobs, commands); Flow is which area depends on which.
- **architecture**: what holds across areas. Behaviour is the pattern and its layers; Rules is the module boundaries and dependency directions; Contracts is the error shape and the types that cross every area; Flow is one request from end to end; Extend and reuse is the layout of a module, a link to the document of each shared library, and the few helpers that have no public entry.
- **features** (the document of an area): one per area of behaviour, not per class and not per task. A shared library (a package or folder that other areas import through a public entry: an index, a package export) is an area. Its Contracts has one row per export that others use, with what a caller cannot guess: parameters, defaults, result. Other documents copy no list of signatures: it goes stale.
- **api**: one per resource. An endpoint's contract is only here; the area's document links to it.
- **guides**: a procedure people or agents repeat; Flow is its steps. A starter or template directory has one: how to make a new thing from it, step by step, with every place to change.

## Where a Document Goes

The documents of areas mirror the source tree, so whoever knows the code knows where its document is: `src/billing/` has `docs/billing.md`, `packages/core/src/auth/` has `docs/packages/core/auth.md`. A folder of a technical layer (`services/`, `components/`) is no area: an area spread over such folders has `docs/features/<area>.md`. Do not work the place out: `python3 scripts/forge/project-docs.py place <the area's source paths>` prints it. A part in `<>` is yours to name.

- **`exists: <document>`** below the place: the area has that one. Update it; write a new one only for a part that a request would name separately.
- **`the project's own: <document>`** below the place: a document written by hand has the area's place. Read it: when it describes this code, update it, otherwise leave it alone and write yours at the printed place.
- **An area that has a document keeps it**, wherever it lies: update that one. A document is moved only when the user agreed.
- **One document per module or area**, not per folder: a part gets its own when a request would name it separately, and an area of more than about 100 source files is split into such parts.
- **No document of its own**: a few small helpers with no public entry go to "Extend and reuse" of `docs/architecture.md`; any other area of one or two files without rules of its own gets a line in `docs/overview.md`.
- **Behaviour across modules** is described in the document of the module that starts it; the others link to it. A rule that cuts across areas (a permission, a role, a feature flag) is described in the document of the area that defines it, with each place that applies it; the others link to it.
- `docs/overview.md`, `docs/architecture.md`, `docs/api/<resource>.md` and `docs/guides/<topic>.md` have these places in every project, unless `DOCS_LAYOUT` in `.claude/project-config.json` says otherwise (it can fix the place of area documents too): `project-docs.py places` prints where each kind goes, and every command that names one of these paths means that place.

## Writing

- A claim about code says where to check it: `` `symbol` (`path/to/file`) ``, or `` `path/to/file:12` `` when nothing there has a name; within a section the path is written once per symbol. Paths are relative to the project root (wrapper mode: they start with the Source Root).
- Write what the code does, read in the code. What you could not establish goes to Not here, never a guess; an abbreviation is spelled out only when the project spells it out.
- A rule names the symbol that decides it. A default or fallback that each caller applies differently is written per caller, never as the callee's.
- An earlier text of the area (a document you convert, prior notes) shows where to look, not what is true. Carry over each pitfall, reason and constraint whose code still exists, checked in the code. The reason for something in the code ("pinned, because …") stays while that thing is there. A claim the code refutes is dropped without a mention. One it neither confirms nor refutes, such as what a person or another system does, stands only in Not here, as `Not known: <the claim> (earlier document)`; for a decision, a procedure or a contact in a document you convert, see the last section.
- A section with nothing to say holds exactly `None found.`
- One fact per line, a table for a set of like things. A code block holds a signature, a payload or a diagram, never a copied body.
- A fact is in one document, the others link to it. What `CLAUDE.md` or `constitution.md` says is not repeated.
- A document stays under about 150 lines, the Contracts of a shared library not counted: longer means two areas.
- File names are lowercase kebab-case, by area or topic, never by date or ticket.

## A New Document

For each document you create, and for every one when your prompt says so. An edit of a document that exists needs only that document and the files that changed; a new one needs its whole area, also the files that did not change.

1. Read the area's types, public entries (index files, routes, commands, events), schemas and configuration whole, never `.env`; then the bodies of the functions where a rule, a limit, an error or a side effect is decided: a signature does not show them. Test names state intended behaviour. Skip generated code, styles and assets.
2. Search the source for the callers of the area's entry points: they show who depends on it and which call to point to.
3. Then go through the earlier texts of the area: the documents you convert, and the prior notes, each printed by the command on its line. A prompt without a "Prior Notes" section: take the lines about the area from `python3 scripts/forge/project-docs.py removed`, which lists the documents deleted from `docs/` within a year. Up to about 400 lines together: whole. More: their headings first (`<command> | grep -n "^#"`), then the sections on pitfalls, rules, limits, decisions and dependencies. "Writing" says what is carried over.
4. For an exact dependency pin, a rule switched off, a field deliberately left out or a "do not" comment, look for the reason: in the earlier texts, then `git log -S"<the text>" --oneline -- <file>` (wrapper mode: `git -C <Source Root>`) and the message of the commit it names. Write it under Pitfalls.
5. Write the document at its place ("Where a Document Goes"). Name under "Not here" the files of the area you did not read.
6. Make it known: a new area gets its line in `docs/overview.md`, a shared library also a link from `docs/architecture.md`, a new API resource its `docs/api/<resource>.md` with a link from the area's document. One of these that another agent writes is left alone: name in your report what belongs in it.

## Finishing

`python3 scripts/forge/project-docs.py stamp <documents>` checks the structure, the paths and the symbols, then writes each `**Checked**` line; until the script has written it, a new document has none. Fix what it prints and run it again; only a link to a document that somebody else is about to write may stay. The line says that the document holds for its sources as they are now. So stamp an existing document only when you have compared it with every file that `project-docs.py check <document>` names on its `stale:` line, and a new one when you have read its sources, except the files you list under Not here. A file that another agent of the run read counts only when its report names it or its directory and says what there concerns other areas or the architecture, and you have compared that with your document. Otherwise leave the line as it is: the document stays listed as stale, and `/frg:refresh-docs` picks it up.

## A Run with Several Agents

For the session that launches the agents of `/frg:onboard` or `/frg:refresh-docs`; an agent of the run needs only "The Report of an Agent" below. What the agents share and what they report goes through files in `.docs-run/` at the project root, not through this session.

### The Run File

Before the first launch: `mkdir -p .docs-run && echo '*' > .docs-run/.gitignore` (the folder ignores itself, so nothing in it is ever committed). Then write `.docs-run/plan.md`:

```
# Run of [the command with its arguments]
Started [date and time] on branch [branch], source commit [hash]; [count] source files, [count] agents, model [model]

[The sections that the command puts here, each filled once for all agents]

## Documents of This Run
[A table, one row per document: agent number, document, what to do with it, the files and directories it covers, the paths of its prior notes. The overview and the architecture belong to the last agent. Below the table: the documents that stay untouched]
Link to a neighbour's document instead of describing it, also when it is not written yet: it will be, at this path.
```

Each agent gets this prompt, with nothing from the run file repeated but its own rows:

```
You are operating in **[the mode the command names]**, as agent [n] of [count]. Read two files whole first: `.claude/commands/_project-docs.md`, which defines the structure of every document you write, and `.docs-run/plan.md`, which holds your instructions and all documents of this run.

[The sections that the command gives each agent]

## Reports of the Other Agents
[Only for the last agent: the path of each report, "read each one whole". Every other agent instead: "`docs/overview.md` and `docs/architecture.md` are another agent's: name in your report what belongs in them."]

## Your Report
Write `.docs-run/agent-[n].md` as `_project-docs.md` → "The Report of an Agent" says. The user's command asks for this file and its next step reads it: write it also when a general instruction tells you to write no report files.
```

**An agent returned and its report is not there**: when its answer is the whole report (its write was refused), save that in the file yourself, unchanged. Otherwise ask it once for the file (`SendMessage`); still none: write its answer there, with each document it did not stamp under `## Not covered`. An agent that broke off with an error is launched again once, as "Continuing a Run" step 3 says; when that fails too, write the file with its documents under `## Not covered`.

**What you read of the reports**: only the sections that the command names, never a report whole. This prints two of them; put the names you need between the brackets:
`awk 'FNR==1{p=0} /^## /{p=/^## (Not covered|For the project memory)$/} p' .docs-run/agent-*.md`

### Continuing a Run

From the first launch until `.docs-run/` is deleted, `/compact` is safe at any time, also while agents run; tell the user so at the launch. Earlier it is not: the plan is not saved yet.

**After a compaction** in the session that launched the agents, before any other step:
1. Read `.docs-run/plan.md` and list `.docs-run/`. An agent has finished when its report is there. A summary that says so, a document or a `**Checked**` line proves nothing.
2. No report and the agent still runs: leave it alone and wait for it. Never launch a second agent for the same documents. When you cannot see whether it runs, ask the user to look (`/tasks`).
3. No report and it does not run: launch it with its prompt, filled from its rows of the run file. Mark each of its documents that this run may have begun (`git status --porcelain -uall -- docs/`): "begun by an agent that broke off: check every line against the code and finish it".
4. Then go on with the command where the reports leave it: the agents not launched yet, the last agent, the step after it.

**When a command starts and `.docs-run/plan.md` exists**, a run was not finished. Do not take it for yours: ask with `AskUserQuestion`, naming its first two lines and how many agents have a report:
- **Continue it**, with the command its first line names: the four steps above.
- **Start anew**: delete `.docs-run/`. The documents written so far stay under `docs/`.

Before either, the user makes sure that none of its agents still runs, in another open session or, after `/clear`, in this one (`/tasks`).

### The Report of an Agent

Your last action, when your documents are stamped: the file at the path in your prompt, written once and whole, at most 40 lines: its existence says that you have finished. It has these five sections, with `None.` in an empty one:

```
## Documents
[One line each: path, what you did, stamped or not. Source files whose doc comment you corrected, and wrong doc comments in files you may not edit]

## Read
[The files and directories you read, and what there concerns other areas. Which areas this one uses and which use it, each with the symbol]

## For the overview and the architecture
[What belongs in the two documents: shared helpers and patterns that other areas should know, and what else concerns the architecture]

## Not covered
[Documents you could not finish and files you did not read, with why]

## For the project memory
[Tight or circular coupling, complex or risky places, departures from `constitution.md`, each with its file]
```

Then return two or three lines and nothing more: the documents done, what could not be done, the path of the report. Only when the write is refused, return the whole report instead.

## A Document in Free Form

A stub from the setup wizard (a title and `TODO: populate …`) is not a document: write it anew in the structure. Any other document without the header was written by hand or by an older Forge. Update it in place, in its own form, and do not stamp it. Convert it to the structure only when your prompt says the user agreed: every statement the code bears out moves to its section, a false one is corrected, and a passage that is not about the code (a decision, a procedure, a contact) is kept word for word, in the section it fits or after Not here.
