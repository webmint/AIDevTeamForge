---
description: A large intent into a tree of tracker tickets, each leaf ready for /frg:research. Run by the user.
argument-hint: "[\"intent\" | issue key | decompositions/<file>.md]"
disable-model-invocation: true
---

# /frg:decompose — An Intent into a Tree of Tickets

Turns a request too large for one feature into a tree of tickets. A **leaf** is one vertical slice, the size of one feature, that `/frg:research` starts: a ticket or a subtask. A **container** (an epic, or a ticket with subtasks) only groups leaves and holds no work of its own. It writes `decompositions/YYYY-MM-DD-<slug>.md` and, with Jira, creates the issues and their links after the user confirms. It changes no code; its only workspace write is that file, never committed.

Not part of the workflow chain and not run by `/frg:conduct`: no autonomous points, no delivery ledger, no roadmap rows. A request that is one feature goes straight to `/frg:research`.

## Usage
```
/frg:decompose "the client wants sign-in with Google"
/frg:decompose PROJ-123  ← build under an existing epic or ticket (Jira)
/frg:decompose #42       ← the intent from a GitHub issue
/frg:decompose decompositions/2026-11-19-google-sign-in.md   ← create what a stopped run left out (Jira)
```

## Arguments
`$ARGUMENTS`, read in this order (`ISSUE_TRACKER`, `ISSUE_KEY_PATTERN`, `JIRA_MCP_SERVER` and `JIRA_SITE` in `.claude/project-config.json`, as `.claude/commands/_review-pr-config.md` defines them, defaults included):
1. Empty: ask for the intent (`AskUserQuestion`).
2. A path to an existing `decompositions/*.md` file: resume it (PHASE 7, "Resume from a file"). When the file has a `**Parts**` header, read `.claude/commands/_decompose-parts.md` first.
3. The whole argument matches `ISSUE_KEY_PATTERN` and `ISSUE_TRACKER` is `jira`: that issue is the parent (PHASE 1, an existing parent).
4. The whole argument matches `ISSUE_KEY_PATTERN` and `ISSUE_TRACKER` is `github`: run `gh issue view <n> --json title,body` (`<n>` = the argument without its `#`) (in wrapper mode inside the Source Root); its title and body are the intent. No parent: the shape follows PHASE 3, "Shape". The issue cannot be read: stop and say why.
5. Anything else is an intent. Keys inside an intent are never read: to build under a parent, pass the key alone. With `ISSUE_TRACKER` `none`, a key-shaped argument is an intent.

Keep the intent word for word (or the user's reply when you asked) for the file.

## PHASE 1: Load Context

1. Read `.claude/project-config.json` for the keys above and `CLAUDE.md` for the Source Root and the project structure.
2. Resolve the argument (Arguments).
3. **An existing parent** (`jira`, the argument is a key). Read it with the tool of the `mcp__<JIRA_MCP_SERVER>__` server that reads one issue by key (on the Atlassian server: `getJiraIssue`); when that tool needs a cloudId, take it from `JIRA_SITE`, else from the server's list of accessible sites (one site: use it; several: ask which, before the read).
   - Take its summary, description and issue type; its summary and description are the intent.
   - Its level comes from its issue type's hierarchy level, never from the type's name: `hierarchyLevel` 1 is an epic, 0 a ticket, -1 (or `subtask: true`) a subtask. The parent is a subtask: stop; the tracker cannot nest below a subtask. Any other level: stop and say that this command builds only under an epic or a ticket.
   - Its existing children (key, summary, type): an epic's children with the tool that searches issues (on the Atlassian server: `searchJiraIssuesUsingJql`, JQL `parent = <KEY>`); a ticket's subtasks from the single-issue read.
   - The parent cannot be read (tools not available, no access): stop and say why; a key alone leaves no intent to fall back on.
   - An epic and no search tool: stop before slicing and name the missing tool; the check against duplicates depends on the children.
4. **Several repositories**: when `RELATED_WORKSPACES` in `.claude/project-config.json` lists two or more parts (entries separated by `;`, empty ones ignored; no key, `""` and `"N/A"` list none), read `.claude/commands/_decompose-parts.md` and follow it from here on; where they differ, the partial wins. Otherwise nothing below changes. Not on a resume (Arguments, item 2): there only the file's `**Parts**` header decides.
5. **A vague intent**: when no outcome a user could observe can be named from the intent ("the client wants something for reports"), ask once, with one `AskUserQuestion` call of at most 4 questions, and slice from the answer. No scoping interview: the review (PHASE 5) catches a wrong reading.

## PHASE 2: A Shallow Look at the Project

Find only what the slicing needs:
- what already exists in the areas the intent touches (the current sign-in, the user model, the sessions);
- where the natural seams are;
- what depends on what (data before the screen that shows it).

**When nothing exists** (Google sign-in in an app with no users, no sessions and no sign-in), the absence is a finding, stated in the file. The look goes one step out, to what the capability will stand on: how the app stores data, whether there is a server side, routing, where configuration and secrets live.

**Scope**: when `CLAUDE.md` specifies a Source Root other than `.`, search only inside it. When `.claude/quality-profile.json` sets `searchScopes`, search only inside them, never the repository root (`python3 scripts/forge/quality_profile.py scopes` prints them minus `generatedDirs`). Read at most 10 files in all.

No deeper search and no web research: each leaf's own `/frg:research` does that.

**An unfamiliar technology**: when slicing needs facts this look cannot give (a technology neither the project nor you know well enough to name the steps of its path), say so and stop. Recommend `/frg:research "<the intent>"` on the whole intent first, then `/frg:decompose` with an intent that names the chosen approach.

**A restructuring intent** (no user or consumer would see a difference): it has no leaves by the rules below. Say so, recommend `/frg:research "<the intent>"` and stop.

## PHASE 3: Slice

**Rules**:
- **End to end.** Each leaf changes behaviour that a user, or a consumer of what this workspace delivers (a screen, an API endpoint, a CLI), can observe, through the whole path. A leaf whose only outcome is internal (a database set up, a library added, a model with no caller) is not a leaf. Leaves are never cut by layer ("the backend leaf", "the screen leaf").
- **Within this workspace.** Outside work is named in a leaf's `Depends on:`, never made a leaf:
  - work in a repository this workspace does not hold (a separate front end, another service);
  - non-code work that someone with access must do: accounts, provider console setup (an OAuth client, a consent screen, redirect URIs), credentials and secrets in each environment, access granted by another team.
- **Thinnest path first.** The first leaf is the thinnest path that works end to end; later leaves widen it or build on it. In an app that already has users: sign-in with Google for an existing user, matched by verified email. When nothing exists (PHASE 2), the first leaf carries the minimal foundation its path needs and no more (the user record, the session, one protected page); there is no foundation-only leaf.
- **Under the size thresholds.** Estimate each leaf against `.claude/storage-rules.md` → "Feature Size": at most 20 acceptance criteria, fewer than 3 parts delivered separately. A leaf that would cross them, its foundation included, is cut thinner along the path, each piece still end to end (a report's sales total for one fixed period first; choosing the period and downloading the report second).
- **Order.** Each leaf names the leaves it depends on, with no cycles.
- **What is left out.** Each leaf says what it leaves to which other leaf.
- **Existing children** (PHASE 1) are in the tree as already present. A new leaf fills only what they do not cover; a leaf an existing child already covers is not proposed. No new leaf is left: say which child covers what; nothing is saved; stop.

**Shape**:
- Without a parent, by the number of leaves:
  - one leaf: not a decomposition. Say so and give `/frg:research "<the intent, verbatim>"` (from a GitHub issue: `/frg:research #<n>`). Nothing is saved; stop.
  - two or three: tickets without an epic;
  - four or more: an epic with tickets. A ticket gets subtasks when several leaves together make one capability a user sees.
- Under an existing parent, its level (PHASE 1) decides: under an epic, the leaves are tickets, and a ticket may get subtasks by the rule above; under a ticket, every leaf is a subtask, whatever their number. One leaf is still one child: say that the intent was a single feature.
- A container this command would create with one leaf collapses into that leaf. An existing parent never collapses.

The user can regroup at the review.

## PHASE 4: Write the Issues

Each new issue uses exactly one of two templates. Every section is present, in this order, its label at the start of a line; a section's text follows on the same line, or as `- ` items below it. An empty section holds `—`. Nothing is written outside the sections. The heading line carries the summary (the issue title).

**A leaf**:
```
### <n>. <Ticket | Subtask>: <the outcome: one sentence of what a person can observe>

Context: <one line on the whole intent>; part of <the parent's title, when there is one>
Outcome: <1–3 checkable statements of what works after this issue>
Out of scope: <what this leaf leaves to which other leaf>
Depends on: <other leaves; outside work>
Open questions: <what the requester or the client must decide ("only the company's email domain?"); not questions for the developer>
```
`Outcome:` statements are not acceptance criteria: those are `/frg:specify`'s. Without a parent, `Context:` ends after the intent.

**A container**:
```
### <n>. <Epic | Ticket>: <the capability as a whole>

Intent: <the intent, in English>
Outcome: <what works when all its parts are done>
Split into: <the titles of its children, in dependency order>
Depends on: <the outside work of its leaves, listed for the reader>
```

Rules for the text:
- **Other issues by title.** A leaf names another leaf by its title, never by its number in the file: the number means nothing in the tracker or to `/frg:research`. An existing parent or child is named by key and title (`PROJ-123 <title>`).
- **Each leaf stands on its own.** `/frg:research` reads only the leaf's summary and description, and those of the first five issues its `Depends on:` names, so the most needed come first, one hop (never the issues those name); never the parent.
- **No design** and no implementation steps ("add a method to the service"): those are `/frg:breakdown`'s tasks.
- **No Forge traces**: no command names, no `decompositions/` paths, no `file:line` into the workspace. People outside this workspace read the tracker; in wrapper mode, the client does.
- **English**, whatever the intent's language. Only the quoted source text in the file (the intent, the parent's or the issue's text, the answers) stays word for word in its own language.
- **Every tracker, the same template**: with `github` or `none` the texts in the file read the same.
- **A leaf's request**, for `/frg:research "<its request>"`: its summary (the heading without `### <n>. <level>: `), then its sections, as the file holds them, but with every issue by its title alone: `/frg:research` takes a key in a request as the feature's ticket.

## PHASE 5: Review

Show in the console:
1. The current state, exactly as the file will hold it (PHASE 6, "Current State"), with the absence finding when nothing exists: what the tree stands on.
2. The tree, one line per issue, indented under its container: `<n>. <level>: <title> · depends on: <numbers | none>`; an existing parent or child as `<n>. <level>: <KEY> <title> · existing`.
3. Below it, the full text of every new issue in its template, exactly as it will be written.

Then ask (`AskUserQuestion`): **accept**, **change** (the user says what) or **cancel**. A change redraws all three and asks again. Cancel: nothing is saved; stop.

## PHASE 6: Save the File

Write `decompositions/YYYY-MM-DD-<slug>.md` (`<slug>`: lowercase kebab-case, 2–4 English words; when that file exists, add `-2`, `-3`). The directory sits at the workspace root, the directory that holds `CLAUDE.md`; in wrapper mode the wrapper root, never inside the Source Root. Write it by `.claude/commands/_writing.md` → "Rules" and "Reports". Do not commit it.

```markdown
# Decomposition: <the capability, in English>

**Date**: <YYYY-MM-DD>
**Tracker**: <`ISSUE_TRACKER` at this run: jira | github | none>
<With jira, each on its own line once chosen (PHASE 7): **Project**: <KEY>; **Issue types**: <level>: <type>, one per level the tree uses; **Link type**: <name> (outward "<description>", inward "<description>").>
**Intent (verbatim)**:
> <the intent, word for word; every line prefixed `> `, a blank line as `>`>

<With a parent instead: **Parent**: <KEY> — <summary> (<issue type>), its description quoted the same way, then **Existing children**: <KEY> <summary> (<type>), one per line, or none. From a GitHub issue: **Issue**: #<n> — <title>, its body quoted the same way.>
<After the vague-intent question: **Answers**: each question and the user's answer, word for word.>

## Current State

<A few lines on what exists in the touched areas, with `file:line`; the absence finding when nothing exists; as shown at the review (PHASE 5).>

## Tree

<The tree of PHASE 5, as approved. With jira, each new issue's line ends with `· key: <KEY | —>`, and each number after `depends on:` carries its link's state, `(linked)` or `(not linked)`.>

## Issues

<Each new issue's text, in tree order, as approved; once the issue is created, the text sent (PHASE 7).>
```

## PHASE 7: Create the Issues (Jira)

Only when the file's **Tracker** is `jira`; with `github` or `none` the file is the output: go to Next Steps. Issues in the tracker are outside the workspace and other people see them, so nothing is created before the user's yes.

**Tools**, of the `mcp__<JIRA_MCP_SERVER>__` server, with a cloudId as PHASE 1 step 3 says. A tool the server offers through its discovery tool counts as available (on the Atlassian server: found with `discover`, run with `executeRead` or `executeWrite`).
- the tool that creates an issue (on the Atlassian server: `createJiraIssue`);
- the tool that lists a project's issue types (`listJiraProjectIssueTypesMetadata`);
- the tool that creates an issue link (`createJiraIssueLink`);
- the tool that lists the site's link types (`listJiraIssueLinkTypes`).

No tool that creates an issue, or none that lists issue types: name the missing tool, create nothing and go to Next Steps.

**Choose**, writing each choice into the file's header as soon as it is made:
1. The project: the parent's (its key before the `-`); without a parent, ask for the project key.
2. The issue types: read the project's; the user picks one for each level the tree uses, among the types whose hierarchy level fits it (PHASE 1 step 3); a listing without hierarchy levels offers all its types. A level with one fitting type takes it; the confirmation shows it. Never guess from a name: projects name and nest types differently.
3. The link type, when both link tools are there: read the site's and take the one whose outward description means "blocks" and inward "is blocked by". Never guess from a name: names differ between sites. None matches: the user picks one.

The picks of steps 2 and 3 go in one `AskUserQuestion` call.

**Confirm**: list the project, the issue type of each level, the number of issues, and the number of links with their link type. Without a link tool, name the missing tool instead and say that the dependencies stay text only, recorded as not linked so that a later run on the file creates them; the issues are still created. Ask (`AskUserQuestion`): **yes** or **no**.

**No, a failed read in Choose, or no type fitting a level** (say why): the choices made in this run are removed from the header (recorded ones the created issues used stay); nothing is created; the file stays, and `/frg:decompose decompositions/<file>.md` creates them later. Go to Next Steps.

**Create**: the containers top down, then the leaves, each after the leaves it depends on. An existing parent or child is never created again, edited or deleted (a link is not an edit).
- **The summary** is the heading without `### <n>. <level>: `; a child names its container's key in the create tool's parent field.
- **Keys at creation.** Before sending, put the key before the title of each issue of this decomposition already created, wherever the text names it (`PROJ-123 <title>`): the parent in `Context:`, the leaves in `Out of scope:` and `Depends on:`. An issue not yet created stays a title, and `Split into:` stays titles: no issue is edited after creation. Nothing else changes from the approved text.
- **The description** shows each section in Jira as its own labelled section. Check the create tool's schema for its format. Markdown: each section is a paragraph opening with its label in bold (`**Outcome:**`), sections separated by a blank line, `- ` items as a list. Atlassian Document Format: each section is a paragraph opening with its label as strong text, items as a bullet list. The file keeps the template text.
- **At once**, the key goes into the issue's tree line and the text sent replaces its text in the file.

**Links**: as soon as both ends of a dependency have a key (an existing child has one from the start), create one link of the recorded link type in which the dependency blocks the leaf: the dependency shows "<outward description> <the leaf>". Take which parameter holds which issue from the tool's parameter descriptions, not from the parameter names alone. When they do not settle it, read the dependency back after the first link (the single-issue read); a reversed link is a failure part-way; the report names it for removal by hand. Mark it `(linked)` in the file at once. A link changes neither issue's summary nor description, so linking an existing child does not edit it. `Depends on:` stays as it is: `/frg:research` reads the description, and the issues its `Depends on:` names, one hop, never the links.

**Failure part-way**: a create or a link fails (an error, or the call is denied): stop. Delete nothing and retry nothing. Report which issues and links were created (the file holds them) and which were not, and that `/frg:decompose decompositions/<file>.md` creates only the missing ones. Go to Next Steps.

**Resume from a file** (Arguments, item 2): read the file; no look, slicing or review. Nothing is missing, or the file's **Tracker** is `github` or `none`: say so and go to Next Steps. Only links are missing and a link tool is missing: name it and go to Next Steps. Otherwise run this phase from its start, with the project, issue types and link type the file records (one not recorded is asked or read as on a first run), counting, confirming and creating only the issues with `key: —` and the links `(not linked)`; keys at creation use the keys the file records.

## PHASE 8: Next Steps

Name the file, then list the leaves in dependency order: `/frg:research <KEY>` for a leaf with a key, `/frg:research "<its request>"` for one without (no Jira, or not created).
- Mark the leaves that depend on no other leaf: two or more of them can start in parallel.
- **When everything waits on one leaf** (every other leaf depends on it, directly or through other leaves; the usual case when nothing existed), say so plainly: start with that leaf; the rest after it.
- Never imply that leaves can start in parallel when they cannot.
