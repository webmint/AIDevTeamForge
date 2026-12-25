---
disable-model-invocation: true
user-invocable: false
---
# Independent Gate: Fresh-Context Review Before a HARD GATE

Used by `/frg:specify` (spec-gate), `/frg:plan` (plan-gate) and `/frg:breakdown` (breakdown-gate), before their HARD GATE. A fresh agent, not the author, reads the primary sources and works adversarially to a checklist.

## When It Runs

- The gate runs when `.claude/checklists/<gate>.md` exists and its `**Gate**:` line does not say `off`.
- Otherwise skip it and write `Gate <gate>: off` in the HARD GATE summary. A project switches a gate off on that line of its checklist (`update.sh` restores a deleted one).
- A structural spec (`**Type**: structural` in its header; see `/frg:specify` → "Spec type") runs the spec-gate as usual, the plan-gate with the architect lens only (plus the security lens when it touches access control, privileged code, permissions or authentication), and no breakdown-gate: write `Gate breakdown-gate: skipped (structural spec)`, and `Gate plan-gate: <lens> lens skipped (structural spec)` for each lens not run, in the HARD GATE summary.
- A change spec (`**Type**: change`) runs no gate: write `Gate spec-gate: skipped (change spec)` in the HARD GATE summary.
- **Conductor mode** (a `/frg:conduct` phase runner; the prompt's `Phase:` field decides). The breakdown-gate stays inside `/frg:breakdown`. For the spec-gate and the plan-gate:
  - A runner whose Phase is `specify` or `plan` reads the gate's `**Gate**:` line at the gate step. When the gate is off, its checklist is missing or the spec is a change spec, it runs the command on to its HARD GATE and `_approval.md` → "Conductor Mode", whose summary includes `Gate <gate>: off` (a change spec: the line above). Otherwise it does not run the gate and returns `status: done`, `gates: none (<gate> pending)`, `next: <gate> specs/<KEY|NNN>-*`. Either way it commits the artifact, `history.md` when it wrote to it, `gates/` files and its run report. The run report adds `## Sources read` (each file read, with the sections or line ranges that mattered) and `## HARD GATE notes` (every note the command puts in the HARD GATE summary, such as the audit-gate notes, plus the decisions-log path).
  - A runner whose Phase is `spec-gate` or `plan-gate` runs this file's gate and Loop on the current artifact, opening only the sources a fix needs. It then follows the authoring command from its gate step to its end, with the HARD GATE summary built from the artifact and the `## HARD GATE notes`: `_approval.md` → "Conductor Mode" says what it writes, commits (`history.md` too when it wrote to it) and returns.
  - A fresh gate runner after a user gate (asked at once or after a park) or a failed run runs the gate again on the current artifact; its reports supersede the earlier ones. A runner whose Inputs carry `User answers at the HARD GATE:` does not: it runs `_approval.md` → "The Answers Are the Approval".

## Reviewers

| Gate | Reviewer | Inputs (pass the paths; the reviewer reads them) |
|------|----------|--------------------------------------------------|
| spec-gate | `general-purpose` | `specs/<KEY|NNN>-*/spec.md`; `CLAUDE.md`; `constitution.md` if present; `docs/architecture.md` and the area documents the spec touches; the `/frg:research` report the spec cites, if any; a `**Format**: 2` spec: `specs/<KEY|NNN>-*/research-report.md` and `history.md`, if present; the source files the spec's Affected Areas name; `specs/<KEY|NNN>-*/gates/reviewer-inputs.txt` and `specs/<KEY|NNN>-*/gates/spec.citations.txt` ("Spec-gate checks" step 1) |
| plan-gate | three lenses in parallel, in one message: `architect` (Architect lens), `security-reviewer` (Security lens), `qa-engineer` (QA lens) | `plan.md`; `research.md`, `research-report.md` (or the `research/` report the plan cites), `data-model.md`, `contracts.md` if present; `spec.md`; `CLAUDE.md`; `constitution.md` if present; `docs/architecture.md`; the source files the plan's File Impact names; `.claude/quality-profile.json` if present; QA lens: also the CI configuration files and `.claude/commands/_test-rules.md` |
| breakdown-gate | `general-purpose` | `gates/breakdown-check.txt` (what `check-breakdown.py` found); `tasks/README.md` and every task file; `plan.md`; `contracts.md`, `data-model.md` and `history.md` if present; `spec.md`; `CLAUDE.md`; `constitution.md` if present; `.claude/commands/_agent-assignment.md`; the neighbour files a task points at |

- **Model**: run `general-purpose` reviewers on a different model from this session where possible (the Agent tool's `model`: `sonnet` when this session runs Opus, `opus` when it runs Sonnet). Two exceptions: the breakdown-gate reviewer always runs on `sonnet`; the plan-gate Architect lens, whichever agent runs it, gets the Agent tool's `model` from `MODEL_ARCHITECT_LENS` from `.claude/project-config.json` (missing = the `MODEL_DO` value). Other specialist agents keep their own model.
- **Missing agent**: a plan-gate lens whose agent is not in `.claude/agents/` runs as `general-purpose` with the same lens, and its prompt says so.

## Reviewer Prompt

Add only facts to the prompt (`CLAUDE.md` → "Prompts for Agents"): fill `<…>`, add the gate's inputs, and paste these lines verbatim, never paraphrased:
- spec-gate: the lines of "Spec-gate checks" step 2.
- plan-gate: from `.claude/commands/_plan-checks.md`, the "Runtime", "Reuse wording" and "Existing types" sections into the architect lens's prompt and "CI-unrun tests" into the QA lens's.
- breakdown-gate: the "Reuse wording" and "Existing types" sections of `.claude/commands/_plan-checks.md`.
- breakdown-gate: `A script checked the mechanical part; its result is gates/breakdown-check.txt. Do not repeat what it calls ok; decide each "cannot tell" line.`
- breakdown-gate: `A task's Done When that restates a rule of constitution.md or contracts.md cites it (file and section). One narrower than the rule it restates is a Warning.`
- breakdown-gate: `A task that tells the implementer to repeat a block of logic from a neighbour file (its shape, pattern or structure) is checked by counting that block's copies: python3 scripts/forge/ratchet.py copies --min-copies 2 --files followed by the neighbour file, or a search for the block's most distinctive line when that command lists no group for it (no groupsCommand in ratchets, no quality profile, or no group for that block). When the task's code would be the second copy or later and no shared definition exists, that is Critical (all copies in test files: a Warning) unless the user's answer to its copy item decides it. The fix is a "Copies and Hubs" row in the plan (seam task before the copying task), a Reuse Map row for the shared definition, File Impact rows for the copies the seam moves, and the seam task ordered before the copying task. A one-entry registration (a route, a DI binding, an export line) and a pointer for naming or file layout pass.`

```
Independent gate reviewer. Gate: <gate>[, lens <architect|security|qa>]. Feature: specs/<KEY|NNN>-*.[ Your report's first line: (general-purpose; no <agent> agent configured).]
You did not write the artifact under review. Read the primary sources first, then work adversarially through .claude/checklists/<gate>.md[, its header and the "<Lens> lens" section only], and every check pasted into this prompt (a failure there is reported as "new"). Report any other defect as "new".
Inputs: <the gate's inputs>. Change no file except your report.
Read .claude/commands/_writing.md → "Reports". For each finding give: severity (the one the item names; else Critical as the checklist defines it, Warning when something built from the artifact would be wrong or two people would build it differently, Note for the rest), checklist id or "new" (inside the finding, never as its id), what is wrong, location, what to do, and evidence quoted from the artifact and from the source. Report findings only: an item that passes gets no line. A condition or caveat you would attach to a passing item or to another finding ("passes, but …", "the plan should record this") is its own Warning.
Write each finding, Notes included, as a heading `### <id> <title>` (ids CRIT-1, WARN-1, NOTE-1, …) under `## Critical`, `## Warning` or `## Note`. Under `## Re-check`, one `### <id>: <result>` heading per id.
Write the full report to specs/<KEY|NNN>-*/gates/<gate>[-<lens>].md. Return only one line `<gate>: C<n> W<n> N<n>`, then one line per Critical and Warning: `<severity> <id> <location> — <one-line defect>`.
With `Re-check only: <ids>`: read only the report's findings for those ids and their Dispositions, the artifact sections those findings locate and the sources they cite. Append your result under `## Re-check` in the existing report; never rewrite it. Return one line per id: `<id>: closed | still open | rejection accepted | rejection not accepted — <reason>`.
With `Correct citations only: <ids>` (spec-gate) and a citations file: edit only those findings' or re-check entries' citations in the existing report; never rewrite it. Return one line per id: `<id>: corrected | cannot quote — <reason>`.
With `Changed parts only: <parts>`: review those parts and what they contradict elsewhere, Warning and above only. Add each finding to the existing report under its severity, with the next free id; never rewrite it: earlier findings and Dispositions stay. The lines you return count the added findings only.
With any of the three: the report keeps its id form; an older one keeps its `C-1`, `W-1`, `S-1` ids, `## Suggestion` and `S<n>`.
```

## Loop

Plan-gate: before any fix, merge the findings of different lenses that name the same defect at the same location into one finding, with the highest of their severities and all their ids, each with its lens (`qa CRIT-1`). It gets one disposition, recorded in each of those lens reports.

Spec-gate: every review (a changed-parts one too), re-check and fix round also runs "Spec-gate checks" steps 3–7.

1. **Critical**: fix the artifact, then record each disposition under `## Dispositions` at the end of the gate report (`<id>: fixed — <what changed>` or `<id>: rejected — <reason>`). Then a **fresh** reviewer of the lens (or gate) that raised them re-checks only those Criticals and the step 2 rejections, with the same prompt plus `Re-check only: <ids>`. One loop: a Critical still open after it goes to the HARD GATE as open. A rejection not accepted counts as still open; one accepted, as closed.
2. **Warning**: fix it in the same pass when the fix is cheap; otherwise record it as `deferred — <reason>`. A breakdown-gate finding that a task omits or contradicts an AC's literal wording or a contract behaviour, or that a test is not in the task of its code, is never deferred: it is fixed (when only a plan change fixes it, it is a plan gap, `/frg:breakdown` Phase 4.5); a rejection is re-checked by a fresh reviewer as in step 1, and one it does not accept stays open and goes to the HARD GATE as in step 5.
3. **Note**: record only.
4. A finding you believe is wrong is `rejected` with the reason; the user sees it at the gate. Never drop a finding silently.
5. A fix may not turn an AC into an untested exception (moved to manual, to Out of Scope, or to an accepted exception without a test) to close a finding. A finding that only such a fix would close stays open and goes to the HARD GATE as an open Critical, whatever its severity: it keeps its own severity in `C<n> W<n> N<n>`, and its id is listed under `open Critical`.

## Spec-gate checks

Spec-gate only; the other gates skip it. Each script writes its file under `specs/<KEY|NNN>-*/gates/` and prints it. Exit 0 is clean, 1 is findings; on exit 2 (usage or I/O error) note its message in the HARD GATE summary and in `gates/spec-gate.md` (once it exists: `Not run: <script> — <message>`), and go on without that check.

1. **Before the reviewer**: run `python3 scripts/forge/spec_lint.py lint specs/<KEY|NNN>-*` and fix its blocking findings as in step 4 (record those dispositions once the report exists). Then run `python3 scripts/forge/spec_paths.py specs/<KEY|NNN>-*`, which writes `gates/reviewer-inputs.txt` (files to verify, the author's notes on validation and normalisation, a security focus), and `python3 scripts/forge/verify_citations.py spec specs/<KEY|NNN>-*/spec.md`, which writes `gates/spec.citations.txt` (not blocking by itself). Pass both files as inputs.
2. **Reviewer prompt**: add these lines.
   ```
   Except with `Re-check only` or `Correct citations only`: read specs/<KEY|NNN>-*/gates/reviewer-inputs.txt first: check the spec against every file under `## Files to verify`, and apply its `## Security focus` (with `Changed parts only`: for those parts). Each failure in specs/<KEY|NNN>-*/gates/spec.citations.txt is a candidate finding: confirm or dismiss it against the code.
   On validation, normalisation and path-building code, read the whole function and its callees, not a line window.
   A spec with the header line `**Format**: 2` has no Request section: the request is the `**Request (verbatim)**` block of specs/<KEY|NNN>-*/research-report.md, when present, and specs/<KEY|NNN>-*/history.md.
   Every finding carries at least one quoted citation, from the code or from the spec: a code span holding path:N or path:N-M (path from the project root), then on the same line an optional separator (— – - :) and the verbatim quote as a code span (a longer backtick run if it holds backticks) or in double quotes ("…" or “…”; a quote holding " takes a code span). Example: `src/utils/dates.js:144` — `const trimmed = value.trim();`
   The quote must appear in lines N..M, whitespace aside; one cited as path:N may run on past line N; " … " (spaces on both sides) separates fragments that appear in that order. A quote has at least 8 non-space characters (3 per " … " fragment); a range spans at most 300 lines; a citation never points outside the project. Citations under `## Re-check` are checked too.
   A finding whose subject is authorisation, access scope, path or key construction, or personal data is at least Warning, with [security-floor] in its heading.
   ```
3. **After each review or re-check round**: run `python3 scripts/forge/verify_citations.py report specs/<KEY|NNN>-*/gates/spec-gate.md` (it writes `gates/spec-gate.citations.txt`). Failures in findings or under `## Re-check` go back once to the same reviewer with `Correct citations only: <ids>` and that file's path: resume it with `SendMessage` when you have that tool, otherwise launch a fresh spec-gate reviewer with the same prompt plus those lines. Run the script again. A finding that still fails gets the disposition `<id>: unverified — <reason>` and is not acted on (no fix, no re-check, not sent back again). A `## Re-check` entry that still fails makes only that re-check result unverified: the finding is not marked `unverified`, and a Critical counts as still open (Loop step 1). An `unverified` Warning or Note is not open. An `unverified` Critical stays open: it keeps its severity in `C<n> W<n> N<n>` and goes to the HARD GATE as an open Critical, listed under `open Critical` (an approval item, `_approval.md`). Step 9 lists every unverified id. Then run `python3 scripts/forge/spec_lint.py hash specs/<KEY|NNN>-* --record` (sets the report's `**Spec hash**:`, drops `**Unreviewed changes**:`, and keeps the spec as reviewed in `gates/spec.reviewed-<first 12 hex of the spec hash>.md`). A later fix round moves or rewrites spec lines the findings quote: `verify_citations.py report` checks such a citation against those snapshots, and one it verifies there (a `note … verified against the reviewed spec` line) is verified; it is not sent back. In later runs, failures of ids already `unverified`, and of re-check results already unverified, are ignored, and failures on `## Dispositions` lines are yours to fix (step 5); only failures in findings or under `## Re-check` go back to a reviewer.
4. **After every fix round**: run `python3 scripts/forge/spec_lint.py lint specs/<KEY|NNN>-*` (it writes `gates/spec-lint.txt`), fix the blocking findings (`B` codes) and run it again; the rest goes to the HARD GATE. A lint finding's id is `<code>-<spec line>` (`B3-9`); record each lint fix as `- B3-9: fixed — <what changed> [spec-lint]`. Then run `verify_citations.py report` again: it checks the new dispositions.
5. **Security floor**: a `[security-floor]` finding may be `recorded`, `deferred` or `rejected` only with a disposition that opens and quotes the cited code (step 2's citation form); the script checks it. When it fails, fix the finding, or it goes to the HARD GATE as open.
6. **Unreviewed changes**: `python3 scripts/forge/spec_lint.py hash specs/<KEY|NNN>-* --unreviewed "<ids>"` replaces the `**Unreviewed changes**:` line. Run it after a re-check round's `--record`, with the preceding fix round's fixes the re-check did not cover (Warning fixes, lint fixes), and after a fix round no review round follows, with the ids already on the line plus every fix since the last `--record` (`"WARN-2 B3-9"`).
7. **Disposition lines**: one line each, `- <id>: <disposition> — <text> [<mechanism>]`, ending with the mechanism that produced or blocked it: `[reviewer]` (a review-round finding), `[re-check]` (a disposition after a re-check), `[spec-lint]` (a lint finding), `[verify-citations]` (an `unverified` finding, or a security-floor disposition the script failed).
8. **Traces**: `gates/spec.reviewed-*.md`, `gates/reviewer-inputs.txt`, `gates/spec.citations.txt`, `gates/spec-gate.citations.txt`, `gates/spec-lint.txt`, and the report's `**Spec hash**:` and `**Unreviewed changes**:` lines. A conductor-mode runner commits them with the `gates/` reports.
9. **At the HARD GATE**: run `python3 scripts/forge/spec_lint.py hash specs/<KEY|NNN>-* --check` and append to the spec-gate `**Gate**:` line `; spec hash: <unchanged | unchanged, unreviewed: <ids> | changed after review, unreviewed: <ids>>; lint: B<n> A<n> (gates/spec-lint.txt); unverified: <ids | none>`.

## At the HARD GATE

The gate's result line (a conductor-mode runner puts it in its run report, `_autonomous-mode.md` → "Result block"):

`**Gate**: <gate> — C<n> W<n> N<n>; fixed <n>; deferred: <ids | none>; rejected: <ids | none>; open Critical: <ids | none>; report: specs/<KEY|NNN>-*/gates/<gate>[-<lens>].md` (plan-gate: one line per lens). An id under `open Critical` may be a finding that Loop step 2 or 5 sends to the HARD GATE as open, or that "Spec-gate checks" step 3 (an `unverified` Critical) or step 5 sends there. Spec-gate: run that section's step 9 first.

The summary presented to the user says that line in words, never raw (`CLAUDE.md` → "Talking to the User"): "spec-gate: 1 critical, 7 warnings, 2 notes; 6 fixed; left for later: the export's date format is not named (WARN-4), because …; still open: archived rows are not exported (CRIT-1); report: <path>". Each deferred or rejected finding is named with its reason. Step 9's additions likewise: "the spec is unchanged since the review" (or what changed after it, and which fixes are not yet reviewed, each in words), "lint: no blocking findings, 3 advisory", "citations that could not be verified: none".

- An open Critical is the user's decision: fix it now (then `Re-check only: <id>`), accept it (record `accepted by user — <reason>` in the report's Dispositions), or stop.
- When the user's change requests at the HARD GATE change the artifact's substance (a new or changed AC, design decision, contract or task), run the gate again, when it ran before, with `Changed parts only: <the changed sentences or cells, and the fixes no review has covered>` (plan-gate: the lenses they concern) before asking for approval again.

## Rules

- The gate reports are inputs of `/frg:finalize`'s escape analysis: a finding that required a fix is an escape record.
- Open a report only to apply or dispute a finding.
