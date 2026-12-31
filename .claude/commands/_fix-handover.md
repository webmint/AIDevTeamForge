---
disable-model-invocation: true
user-invocable: false
---
# /frg:fix: The Build in a New Session

Read by `/frg:fix` at 2.4, when the user takes the new session, and at its start, when the bug file has the section `## Approved Diagnosis`. Not for different behaviour (`_fix-change.md`), several findings (`_fix-findings.md`) or autonomous mode: there the section is neither written nor gone on from.

## Handing Over

The user has agreed to the diagnosis and builds in another session. Choosing that session is the yes only when they say so; otherwise ask for the yes to the diagnosis first. Change no code, write no `.claude/wip.md`, make no branch and no commit.

1. The bug's file: the one given as input; none: write it in the form of `/frg:report-bug` (its PHASES 2 and 3). **Status** stays `Open`.
2. Put the section in front of its `## Fix Notes`, in place of an older one, also of a `## Earlier Diagnosis`. The next session has nothing else: each line is whole, and the places are paths, never "as above".
   ```markdown
   ## Approved Diagnosis

   **Approved**: [date], "[the user's words]"
   **Code**: [`git rev-parse HEAD`; wrapper mode: `git -C "$SOURCE_ROOT" rev-parse HEAD`]
   **Answers**: [each question of this run and its answer, word for word, a yes to a larger fix (1.3) too; or none]
   **Bug**: [these lines as 2.4 has them, as the user approved them]
   **Root cause**: …
   **File(s)**: … [paths from the Source Root; a file the fix makes: "(new)"]
   **Fix approach**: …
   **Copies**: …
   **Class**: [here every sibling with its file:line, not only the first 10]
   **Test**: … [the same]
   **Fix agent**: …
   **Risk**: …
   **Source branch**: [wrapper mode: the branch agreed, and whether it has to be made; otherwise leave the line out]
   ```
3. Read it back against the message that the user approved. The file stays uncommitted, as every bug file until its fix.
4. Say where it stands, give the command line and the request `/frg:fix bugs/<file>`, and that it is for this folder: another worktree has the file only when they bring it there. This session is done: go to no later phase.

## Going On

The cause is known: no tier check. With a `.claude/wip.md` at the start of the command the fix has begun already: read no further, PHASE 0 takes it up. Otherwise look first whether the section counts:
- none of its files has changed since. In the Source Root, for each path under **File(s)** and **Test**, without their line numbers: `git diff --stat <Code> -- <path>` prints nothing, and `git cat-file -e "<Code>:./<path>"` succeeds. The first alone proves nothing: it is silent for a path that is not there. A file marked "(new)" needs neither, but must not be there yet;
- no line of the form above is missing or empty;
- the bug's **Status** is not `Fixed`.

**It does not count** (the command fails: the same): say which of these it is and rename its heading to `## Earlier Diagnosis` at once, so that it never counts again; then make the tier check of "Shared Steps" and run `/frg:fix` as written from PHASE 0. The old section is a hint, and the new diagnosis needs a new yes.

**It counts**: say so in one line. 1.1 and 1.2 run (the rules, the clean start, the reading for the fix agent's prompt); 1.3 and 2.1 to 2.4 do not: the section is the approved diagnosis wherever a later step names 2.4 or its agent, and its yes is not asked for again. Wrapper mode: "Work Branch" is settled by **Source branch**. The reading shows that the diagnosis is wrong: stop, show what contradicts it, rename its heading to `## Earlier Diagnosis`, and go on as when it does not count. Then PHASE 3.
