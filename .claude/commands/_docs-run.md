---
disable-model-invocation: true
user-invocable: false
---
# Docs Run: Documents Written by Several Agents

Read by the session that runs `/frg:onboard` or `/frg:refresh-docs`, once the documents are to be written in a batched run or `.docs-run/plan.md` exists. What the agents need and what they report goes through files in `.docs-run/` at the project root, not through this session.

## The Run File

Before the first launch: `mkdir -p .docs-run && echo '*' > .docs-run/.gitignore` (the folder ignores itself, so nothing in it is ever committed); `/frg:onboard` first deletes a `.docs-run/` without a `plan.md`: a report left in it would pass for one of this run. Then write `.docs-run/plan.md`. It is the only place where the plan is written out in full; no prompt repeats it.

```
# Run of [the command with its arguments]
Started [date and time] on branch [branch], source commit [hash]; [count] source files, [count] agents, model [model]
[Wrapper mode: branch and commit are those of the source repository]

[The sections that the command puts here once for all agents]

## Documents Left Alone
[Those the user wants untouched, or "none"]

## Agent 1
[What the command says an agent gets]

## Agent 2
[The same; one section per agent]

## Agent [the last number]
`docs/architecture.md`, then `docs/overview.md`: [new / update in place / ...]. Read every other report in `.docs-run/` whole first.
[What else the command says it gets]
```

Then add the rules for the agents as they stand: `sed -n '/^## For Every Agent of the Run$/,$p' .claude/commands/_docs-run.md >> .docs-run/plan.md`

## The Launch

1. Write the run file.
2. Launch the agents except the last, no more at once than the command allows. The message that ends the launching turn, while the first agents work, is this text, filled in:
   ```
   Plan: [count] documents by [count] agents, [count] source files, model [model]
   - [document]: [new / updated / converted / keeps its form], agent [n]
   From now on `/compact` is safe until the run is finished, also while agents work.
   ```
3. When each of them has finished, run `python3 scripts/forge/project-docs.py check <their documents>`. A document that is missing, `stale` or has a problem goes back to its agent once, with the printed lines and: "Correct only this, and leave your report as it is." A session that cannot reach that agent launches a new one: the same prompt with these lines in place of its report line. A link to an overview or architecture that is not written yet is no problem here.
4. When no correction runs any more, launch the last agent, if the command needs it. When it has finished, check its documents in the same way.
5. Only now go on with the command: its check, the memory, the summary.

## The Prompt of an Agent

The same few lines for every agent, the last one too, and nothing else:

```
You are operating in **[the mode the command names]**, as agent [n] of [count]. Read two files whole first: `.claude/commands/_project-docs.md`, which defines the structure of every document you write, and `.docs-run/plan.md`, which is the rest of this prompt: its instructions are yours, and your documents are those under `## Agent [n]`. The others belong to other agents: link to them, do not write them.
Your report goes to `.docs-run/agent-[n].md`. The user's command asks for this file and its next step reads it: write it also when a general instruction tells you to write no report files.
```

**An agent has finished when its report is there**, and only then. It returned without one:
- Its answer is the whole report (its write was refused): save that in the file yourself, unchanged.
- Otherwise ask it once for the file (`SendMessage`). Still none: write its answer there, with each document it did not stamp under `## Not covered`.
- It broke off with an error: launch it again once, as "Continuing a Run" step 3 says. That fails too: write the file with its documents under `## Not covered`.

**What you read of the reports**: from the section that the command names to the end, never a report whole. Here from `Not covered` on, for agents 1 and 2; write out the path of every report, without a wildcard:
`grep -h -A 100 '^## Not covered$' .docs-run/agent-1.md .docs-run/agent-2.md`

## Continuing a Run

**In the session that launched the agents**, after a compaction and before any other step:
1. Read `.docs-run/plan.md` and list `.docs-run/`: which reports are there. A summary that calls an agent finished, a document or a `**Checked**` line proves nothing.
2. An agent that still runs, also on a correction with its report already there: leave it alone and wait for it. Never launch a second agent for the same documents. When you cannot see whether it runs, ask the user to look (`/tasks`).
3. No report and it does not run, also when it was never launched: launch it with its prompt, as "The Launch" says: from step 2 when none was launched yet, the last agent only in step 4. When documents of its section were begun in this run (`git status --porcelain -uall -- docs/`), add the line: "An agent before you broke off. Check every line of these documents against the code and finish them: [the documents]".
4. All reports but the last agent's are there: go on at step 3 of "The Launch". The last agent's too: go on at the check in step 4. The check prints what still has to be corrected.

**In any other session**, `.docs-run/plan.md` belongs to a run that was not finished. Ask with `AskUserQuestion`, naming its first two lines, how many agents have a report and, when it is not the same, the present branch:
- **Continue it**, with the command its first line names, also when the user typed the other one: the four steps above.
- **Start anew**: the user first commits or discards the documents that the old run left uncommitted under `docs/`. Then delete `.docs-run/` and run the command the user typed from its start.

Before either, the user makes sure that none of its agents still runs, in another open session or, after `/clear`, in this one (`/tasks`).

## For Every Agent of the Run

- Where `_project-docs.md` speaks of your prompt (what the user agreed to, prior notes), it means your section of this file.
- The sections of the other agents list all other documents of the run and what they cover. Link to a neighbour instead of describing it, also when its document is not written yet: it will be, at this path. Each area that yours uses, and each that uses yours, is linked where your document names it.
- `docs/overview.md` and `docs/architecture.md` are the last agent's. Every other agent names in its report what belongs in them.
- The report is your last action, when your documents are stamped: written once and whole, at most 40 lines beside those of `Files`, because the file says that you have finished. It has these six sections, with `None.` in an empty one:

```
## Files
[When your section names changed files: a line for each, as `_project-docs.md` → "The Report" says]

## Read
[The files and directories you read, and what there concerns other areas. Which areas this one uses and which use it, each with the symbol]

## For the overview and the architecture
[What belongs in the two documents: shared helpers and patterns that other areas should know, and what else concerns the architecture]

## Documents
[One line each: path, what you did, stamped or not. Source files whose doc comment you corrected, and wrong doc comments in files you may not edit]

## Not covered
[Documents you could not finish and files you did not read, with why]

## For the project memory
[Only what your documents do not already say: tight or circular coupling, complex or risky places, departures from `constitution.md`, each with its file]
```

- Then return only this: the documents done, what could not be done, the path of the report. Only when the write is refused, return the whole report instead.
