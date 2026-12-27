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
- **Sources**: the files and directories (ending in `/`) whose change can make the document wrong, the file that decides each rule among them; as few and as narrow as that allows, never the whole source root.
- **Entry points**: the symbols, routes or commands other code or people start from, or `none`.
- **Checked**: written only by the script (below).

**The sections**:

| Section | Holds |
|---|---|
| Behaviour | what it does as seen from outside: per action or state the result, the defaults, the failure cases, who may do it |
| Contracts | what others may call, send or store: exported signatures, endpoints (method, path, access, request, response, errors), events, entities and their fields, configuration keys with defaults |
| Rules | what must stay true: every business rule of the area, then the technical boundaries ("The Rules Section" below) |
| Flow | the main path from entry to result, one step per line with its symbol, and where an error goes |
| Extend and reuse | where a new variant goes (the files, the registration), which helpers and types already exist for it, and a real caller to copy a call from |
| Pitfalls | what a change here breaks unexpectedly: hidden coupling, order dependence, copies that must stay equal, code that departs from `constitution.md` |
| Not here | what a reader would look for and not find: behaviour the code does not have, `Not known: <what could not be established>`, `Not read: <files or symbols>`, and the document that has it when another one does |

After these a document may keep sections of its own: the canonical sources registry of `docs/architecture.md`, or a passage of a converted document that fits none of the seven. Add no others.

**What each kind of document is for**:
- **overview**: Behaviour is what the product does and for whom, then one line per area with a link to its document, including the small areas that have none; Contracts is the ways in (applications, jobs, commands); Flow is which area depends on which.
- **architecture**: what holds across areas. Behaviour is the pattern and its layers; Rules is the module boundaries and dependency directions; Contracts is the error shape and the types that cross every area; Flow is one request from end to end; Extend and reuse is the layout of a module, a link to the document of each shared library, and the few helpers that have no public entry.
- **features** (the document of an area): one per area of behaviour, not per class and not per task. A shared library (a package or folder that other areas import through a public entry: an index, a package export) is an area. Its Contracts has one row per export that others use, with what a caller cannot guess: parameters, defaults, result. Other documents copy no list of signatures: it goes stale.
- **api**: one per resource. An endpoint's contract is only here; the area's document links to it.
- **guides**: a procedure people or agents repeat; Flow is its steps. A starter or template directory has one: how to make a new thing from it, step by step, with every place to change.

## The Rules Section

Forge gives this section, without the rest of the document, to every agent that changes or reviews a file of the Sources. So it must be complete and make sense alone. It is the home of the area's business rules; one that stands in `constitution.md` binds there and changes there ("The Report").

A **business rule** says what the product does and refuses, whoever writes the code: what must always or never hold, how a figure is calculated, what is refused and when, who may do what.

- **Every business rule of the area stands here as a full sentence** in the words of the product, which somebody can check a change against. That holds too when the code shows it only as an error code, a constraint or a condition, and when Behaviour or Contracts mentions it. The name of a method, a function or an error is no rule, nor is a line that only says who calculates or checks something: say what comes out, in which case.
- **One rule per line**: the sentence, a dash, then only the symbol and the file that decide it: `` — `symbol` (`path/to/file`) ``, several with commas. `stamp` takes what follows the dash as deciding. What a rule names for another reason (a place it forbids, a way that does not count) stands in the sentence. Business rules first; after them the technical boundaries: invariants of the code, limits, allowed dependency directions.
- **Where rules hide**: in each refusal (an error raised, an input rejected, an action not offered), each constraint of the stored data, each calculation, each change of state and what prevents it, each permission check, each limit and default. Go through the area once for each of these kinds. Follow every call from the entry points to the place where the decision is made and open that file: the caller shows that there is a rule, not what it says.
- **The deciding file is one of the Sources**, or nobody notices when the rule changes, and it has been read, not only its comment or signature. `stamp` refuses a document in which it is missing from Sources, or in which a rule names what Not here calls not read.
- A rule that another area decides stands in the document of that area; link to it here.

**The mark `[confirmed]`**: `- [confirmed] <the rule> — …` holds words that the user approved, and binds like the constitution. A line without it is read from the code.
- **It is written only from an approved text**: at the close of the work, for each rule under "Business Rules" of its spec, light plan or fix, once the code does what the rule says. The approved words stand unchanged, on one line; you add only the dash and the place. Items below it are part of it. Never for a rule that you read in the code.
- **Nobody rewords or drops a marked line** but as such a text says. What follows the dash is yours to correct. Of an unmarked line that says the same, only what it says beyond the marked one stays.
- **The code does something else than a marked line says**: change neither, leave the document unstamped, and report it as `differs:` ("The Report"). The user decides which of the two is wrong.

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
- A fact is in one document, the others link to it. What `CLAUDE.md` or `constitution.md` says is not repeated. Only a business rule of the area that the constitution states stands in Rules too, unmarked, in the way the code does it now.
- A document stays under about 150 lines, Rules and the Contracts of a shared library not counted: longer means two areas. No rule is left out for length.
- File names are lowercase kebab-case, by area or topic, never by date or ticket.

## An Update After a Change

An edit of a document that exists needs only that document, the files that changed and the files that decide a rule they touch.

1. Ask of each changed file: **which rule did it add, alter or end?** Compare it with the Rules line by line. A new refusal, calculation, condition or limit is a new line, a changed one is rewritten, and a rule the code no longer has goes; a marked line only as "The mark" says. When a rule now works in another way, the line says how, not only what the new way is called.
2. A file in no document (`In no document` of `project-docs.py changed`, a `no document:` line of `index --for`) that decides something about this area belongs to its Sources. `beside sources of:` names the documents it may belong to; who calls it tells which. One that belongs to a document you do not update, or to none: "The Report" says how to name it.

## A New Document

For each document you create or convert, and for every one when your prompt says so: it needs its whole area, also the files that did not change.

1. Read the area's types, public entries (index files, routes, commands, events), schemas and configuration whole, never `.env`; then the bodies of the functions where a rule, a limit, an error or a side effect is decided, wherever they lie ("The Rules Section" says how to find them): a signature does not show them. Test names state intended behaviour. Skip generated code, styles and assets.
2. Search the source for the callers of the area's entry points: they show who depends on it and which call to point to.
3. Then go through the earlier texts of the area: the documents you convert, and the prior notes, each printed by the command on its line. A prompt without a "Prior Notes" section: take the lines about the area from `python3 scripts/forge/project-docs.py removed`, which lists the documents deleted from `docs/` within a year. Up to about 400 lines together: whole. More: their headings first (`<command> | grep -n "^#"`), then the sections on pitfalls, rules, limits, decisions and dependencies. "Writing" says what is carried over.
4. For an exact dependency pin, a rule switched off, a field deliberately left out or a "do not" comment, look for the reason: in the earlier texts, then `git log -S"<the text>" --oneline -- <file>` (wrapper mode: `git -C <Source Root>`) and the message of the commit it names. Write it under Pitfalls.
5. Write the document at its place ("Where a Document Goes"). Name under "Not here" the files of the area you did not read; one that decides a rule is read, not named there.
6. Make it known: a new area gets its line in `docs/overview.md`, a shared library also a link from `docs/architecture.md`, a new API resource its `docs/api/<resource>.md` with a link from the area's document. One of these that another agent writes is left alone: name in your report what belongs in it.

## Finishing

`python3 scripts/forge/project-docs.py stamp <documents>` checks the structure, the paths, the symbols and the files behind the rules, then writes each `**Checked**` line; until the script has written it, a new document has none. Fix what it prints and run it again; only a link to a document that somebody else is about to write may stay. The line says that the document holds for its sources as they are now. So stamp an existing document only when you have compared it with every file that `project-docs.py check <document>` names on its `stale:` line, and a new one when you have read its sources, except the files you list under Not here. A file that another agent of the run read counts only when its report names it or its directory and says what there concerns other areas or the architecture, and you have compared that with your document. Otherwise leave the line as it is: the document stays listed as stale, and `/frg:refresh-docs` picks it up.

## The Report

How whoever documents a change answers for it, and what the session does with the answers. Each answer is one line in one of these forms; what else your prompt wants reported stays beside them.

**Agreed rules**, when your prompt names the texts in which the change was agreed (criteria, answers, assumptions, a diagnosis). Read them there. Each thing they make the product do, refuse, calculate or allow is a rule; compare it with the code first:
- `rule: <the rule, one sentence> | docs/billing.md:41`: that line says it now.
- `rule: <the rule> | not in a document: <why>, belongs to <document, or "no document">`. The code does something else: that is the why, with file and line; the document says what the code does.
- `no rule: <the criterion or answer>`: a layout, a test, a refactoring.
- `differs: docs/billing.md:41 | <what the code does, with file and line>`: a marked line that the code does not keep, whatever the reason of your run.

A rule under "Business Rules" of these texts is written in its words, marked; an entry for `constitution.md` is the session's, never yours. Every criterion and every answer appears in one of these lines, by its id when it has one.

**Changed files**, only in `/frg:refresh-docs`, whose prompt names a list that `project-docs.py changed` printed; a finished feature or fix is answered by its agreed rules alone. Each file of it that is yours is opened and answered, whether or not your documents cover it; its name does not show what it decides:
- `file: <path> | docs/billing.md:41, 44`: these lines say what it decides, and it is in the Sources.
- `file: <path>, <path> | nothing`: read; no document has to say anything about them.
- `file: <path> | belongs to <document, or "no document">: <the rule, one sentence>`: it decides something for a document you do not write; one line per rule.
- `file: <path> | not read: <why>`: only one that cannot be opened. That it belongs to another area is an answer of the line above, after reading.

Before you finish, `python3 scripts/forge/project-docs.py answered <list> <your report>` names under "Back to the writer" none of your files but one you could not open (`not read`) and, with several writers, one whose rule belongs to another writer's document: those stay as they are.

**What the session does.** It gives the writer the list and the texts as they are, without narrowing what is to be read or answered. It sends back once what is missing, waits until the writer has finished, and then tells the user what remains. It never writes or changes an answer itself, and commits only after that:
- Rule lines: every criterion and answer has one, and each document line named says the rule (read those lines). A missing one, a wrong one, and `not in a document` for a document this change may alter go back.
- Marked lines: `python3 scripts/forge/project-docs.py rules [<the text with "Business Rules">] --base <the commit before the work>` compares them word for word; what it prints goes back. Each `differs:` line, and what is left of these, is a question to the user: is the code wrong (`/frg:fix`), or does the rule change, in which words? Neither is changed before the answer. An entry for `constitution.md` you write yourself, before this command: the approved words in place of the old ones, nothing else of the line changed, no mark; an ended rule goes. Commit it with the documents. Any other line there that an agreed rule contradicts, you name to the user: it stays in force until it has an entry and a yes of its own.
- File lines: the same command with every report compares them with the list. What it prints under "Back to the writer" goes back; then run it again. It sees that each file has an answer, not that the answer is true.
- The closing message has "Rules in no document": every rule left (rule lines, and each line printed under "For the user"), each on its own line with the file or criterion it comes from, the rule in one sentence, and its document, with "in free form" or "not in this run" when it is. Then the files nobody answered for. Never only a count or a summary.

## A Document in Free Form

A stub from the setup wizard (a title and `TODO: populate …`) is not a document: write it anew in the structure. Any other document without the header was written by hand or by an older Forge. Update it in place, in its own form, and do not stamp it. Convert it to the structure only when your prompt says the user agreed: every statement the code bears out moves to its section, a false one is corrected, and a passage that is not about the code (a decision, a procedure, a contact) is kept word for word, in the section it fits or after Not here.
