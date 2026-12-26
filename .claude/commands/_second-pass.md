---
disable-model-invocation: true
user-invocable: false
---
# A Second Review or Verify: Only What Changed

Read by `_final-review.md` and `/frg:verify` when their report on this feature is there already. The rules here say how much of the command runs again; what does not run again is carried over from the earlier report, and the new report says so.

## What Changed

`python3 scripts/forge/code-state.py since specs/<dir>/<review.md | verification.md> --base <base>` prints:
- `same: …`: the code is what that report saw, compared with the same base.
- `changed since <commit>: …` with the files. `<since>` is that commit, `<fix files>` the list, the fix diff `git diff <since> -- <fix files>` (wrapper mode: in the Source Root) with the untracked files of the list.
- `full: …` (an older report without the line, uncommitted changes when it was written, a rebase that changed the reviewed code, unchanged code compared with another base): a full run.

Read the fix diff. A **full run** too when it changes one of these, and when you are not sure whether it does:
- a public contract: an endpoint, an event, an export that another package or client uses, anything in `contracts.md`;
- what is stored: a schema, a migration, the form of a stored value, what is written or deleted;
- who has access: a sign-in, permission or role check, an access rule of the database.

A full run is the command as written; from the earlier report it takes only the ids and what "Fixed since an earlier review" collects. The new report's **Scope** line says which it was: `full (<why>)`, or `second pass over <n> files since <commit>`. When it names uncommitted files, tell the user in one line: while they lie there, every later run is a full one; commit them, delete them, or add them to `.git/info/exclude`.

**What did not run then runs now**, as soon as it can, on the whole change and also with `same`: a phase or script that the earlier report notes as skipped or failed; a criterion proven only by reading code because the browser, the API or an account was missing. Still not possible: its note is carried over. A phase that another agent or the session covered is done.

## Review

1. **Phases 2–4** and 4.8, when it runs: the same agents, with `<fix files>` in place of the changed files and the line: "Review the change `git diff <since> -- <these files>` and what it touches: the callers of the changed code and what it calls." The **qa-engineer** judges only the criteria that the fixes touch ("Verify" step 2 says which) and gets every test file of those criteria, changed by a fix or not; the prompt names these criteria and says that the others were judged before. With `same`, no agent is launched for new findings.
2. **Open claims** (`_final-review.md`): the findings of the earlier report that the fix diff may have closed (its file, the code it names or its test changed), and those that `reviews/accepted.md` names. An agent that has claims is launched also when it has nothing else to review, and with `same`.
3. **Phases 4.5–4.7** run on the whole change, as in a full run. With `same`, the scripts of 4.6 and `comment-claims.py` run, and the agents of 4.5 and 4.7 are not launched again, except for their open claims (step 2) and for what did not run then (above). The scripts of 4.5 do not run: they only prepare its agent's prompt.
4. Every other finding stays in the report word for word, with its id. A finding that an agent reports again (the same defect at the same place, also one under "Fixed since an earlier review") keeps its earlier id; only a new one takes the next free id.

## Verify

1. The commands of Phase 0 and Phase 4.2 always run.
2. **Criteria** (Phase 3): check again those that did not PASS, those the user handed over, those whose evidence is a command (a search, a count: it runs again), those whose text in the spec changed since, and those whose code the fixes touched: a file of its tasks, of its earlier evidence or of its tests is in `<fix files>`; not sure: check it. Every other row keeps its status, and its evidence reads `carried over from <date>: <the earlier evidence>`.
3. **Intent check** (Phase 3.5): again when the earlier one did not finish, when an answer came since, or when an included surface was to be covered; otherwise its subsection is carried over.
4. **Phase 4.1**: the joints that `<fix files>` take part in. Scope creep and leftovers: `<fix files>`.
5. The review findings (Phase 2), the issues and the verdict are worked out anew, over all rows, the carried ones too.
