---
disable-model-invocation: true
user-invocable: false
---
# The Door: Where Work Starts

Read by the main session when somebody names work to be done (a ticket, a request in words, a part of a divided one, going on with something), and by `/frg:light` for a directory it is given. Say in one line which way it is and why, then go; that is no question to the user.

## 1. What Is There Already

Look at the ticket's directories in `specs/`, and at that of the branch `spec/<directory>` when the request goes on with it. None: section 2. Several: an unfinished one counts before a finished one. The first row that fits gives the one next step. In a new session `_task-forming.md` section 5 first.

**Before the full path or a division, the task is confirmed**: the light plan or the report says `confirmed by the user`, or there is a `spec.md`. Otherwise form it here, in the light plan, or without one as `frg/research.md` Phase 5 says. Then commit what is changed in the directory and take the recorded **Way**.

| State | Seen by | Next step |
|---|---|---|
| Divided | `**Scope**: divided` in the light plan, the spec or the report | Stop as `.claude/storage-rules.md` → "Feature Size" says |
| Light complete | `light-plan.md`: `Complete` | History |
| Full path finished | `summary.md`, no light plan | History |
| The full path is wanted | The user asks for it now, or the light plan says `Full path` | Section 3, with this directory |
| Light declined | `light-plan.md`: `Declined` | Tell the reason and ask whether to take it up again; yes: `/frg:light specs/<directory>` |
| Light waiting for the yes | `light-plan.md`: `Open`, **Next** names the approval | `/frg:light specs/<directory>` shows the plan and asks; the user's yes may stand in the request already |
| Light open | `light-plan.md`: any other `Open`, or `Approved` | `/frg:light specs/<directory>` goes on at **Next** |
| Change spec, not built | `spec.md`: `**Type**: change`, not `In Progress` | `/frg:light specs/<directory>` builds it |
| Light chosen | The report's **Way** says light, no light plan | `/frg:light specs/<directory>` |
| Full path begun | `spec.md`, a research report, or its name in `.claude/delivery-status.md` | Section 3 goes on with it; a bug in it: `/frg:fix` |

**History** is never written over. A new request on the same ticket goes to section 2 and gets a directory of its own beside the old one. Nothing new in the request ("go on"): `/frg:light specs/<directory>` repeats the report and the question about the pull request; on the full path name the branch and its `summary.md`.

## 2. New Work

The first line that fits decides. The branch holds a light plan without the user's yes, and this is other work: it goes on a branch of its own, from the default branch; a hook refuses code here.

1. **The full path**, when the user asks for it or nobody is there to answer (a roadmap): section 3.
2. **Only text, colour or spacing**, with no logic, stored data, contract or permission: change it here, run the type check, the lint and the tests that read it, and report. In doubt it is line 4.
3. **Something does not do what it was built to do**: `/frg:fix`.
4. **Everything else**, large or small: `/frg:light "<the user's words>"`.

Start a command with the Skill tool, not by reading its file: only an invoked command comes back after a compaction. (`conduct.md` cannot be invoked by you.) A question is answered and starts nothing; when it is unclear whether work is wanted, ask once.

## 3. The Full Path

- `DELIVERY_MODE` in `.claude/project-config.json` is `autonomous`: read `.claude/commands/frg/conduct.md` and follow it with the request and the directory. Its runners cannot ask: work without a directory, with the user here, starts as `/frg:light "<the user's words>, on the full path"`.
- Otherwise the command after the last one that left its file. Nothing, or no report with a filled `**Request (verbatim)**` block (a light task's has none): `/frg:research`. A report: `/frg:specify`, or `/frg:decompose` when its **Way** says divide. An approved spec: `/frg:plan`. An approved plan: `/frg:breakdown`. Open tasks: `/frg:implement`. All tasks `Complete`, or a built change spec (`In Progress`): `/frg:review`, then `/frg:verify`, then `/frg:finalize`.

## 4. The Scale

By the product files that a task changes or creates, without tests, documents, generated files, migrations and scripts. Lines cannot be known beforehand and do not count.

| Class | Files | Way |
|---|---|---|
| small | up to 5 | light |
| middle | up to 25 | light |
| large | up to 60 | light |
| very large | more | the foundation exists: the full path; what the work builds on does not exist: divide with `/frg:decompose` |

Very large: a missing part on which other missing parts build counts for dividing, not against it.

**Reading a scout's count**: a scout names fewer files than are changed in the end, so from 30 named files on the task is very large.
