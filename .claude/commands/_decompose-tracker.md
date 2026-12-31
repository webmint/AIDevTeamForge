---
disable-model-invocation: true
user-invocable: false
---
# Decompose: Create the Issues in the Tracker

Read by `/frg:decompose` PHASE 7 when the file's **Tracker** is `jira` or `github`. Issues in the tracker are outside the workspace and other people see them, so nothing is created before the user's yes. "PHASE" means those of that command.

**GitHub with a `**Parts**` header**: the file is the output, go to PHASE 8. `#<n>` means an issue of one repository only, and each part has its own.

## What Is Needed

Each choice goes into the file's header, on a line of its own, as soon as it is made. When a need is not met: say why, create nothing, go to PHASE 8.

**GitHub.** Every `gh` command runs in wrapper mode inside the Source Root, and every `gh issue` command gets `--repo <Repository>`.
1. **Repository**: `<owner/name>`: the recorded one, else the one `gh repo view --json nameWithOwner` names. `gh repo view <Repository> --json hasIssuesEnabled,visibility` answers and issues are enabled.
2. `gh issue create --help` lists the options `--parent` and `--blocked-by`. One that is missing (an older `gh`): that relation stays text, recorded `(not linked)`; say so at Confirm, and that a later run on the file sets it. The levels of the tree stay in the file: GitHub has none.

**Jira.** Tools of the `mcp__<JIRA_MCP_SERVER>__` server, with a cloudId as PHASE 1 says. A tool the server offers through its discovery tool counts as available (on the Atlassian server: found with `discover`, run with `executeRead` or `executeWrite`). Needed: the tool that creates an issue (`createJiraIssue`) and the one that lists a project's issue types (`listJiraProjectIssueTypesMetadata`). For the links: the tools that create an issue link (`createJiraIssueLink`) and list the site's link types (`listJiraIssueLinkTypes`).
1. **Project**: `<KEY>`: the parent's (its key before the `-`); without a parent, ask.
2. **Issue types**: `<level>: <type>`, one per level the tree uses. Read the project's; the user picks one for each level, among the types whose hierarchy level fits it (PHASE 1); a listing without hierarchy levels offers all its types. A level with one fitting type takes it; the confirmation shows it. Never guess from a name: projects name and nest types differently.
3. **Link type**: `<name> (outward "<description>", inward "<description>")`, when both link tools are there: read the site's and take the one whose outward description means "blocks" and inward "is blocked by". Never guess from a name: names differ between sites. None matches: the user picks one.

The picks of steps 2 and 3 go in one `AskUserQuestion` call.

## Confirm

Look first at what exists ("Resume From a File", its last paragraph, for every approved issue without a key). Then show where, and how many: the repository with its `visibility`, or the project, the issue type of each level (Jira), the number of issues, the number of links with their kind; each text was approved by itself, so not the texts again; each ticket that waits, and why. A `PUBLIC` repository: say that everyone can read them. Without what a link needs, name what is missing and say that the dependencies stay text only, recorded as not linked so that a later run on the file creates them; the issues are still created. Ask (`AskUserQuestion`): **yes** or **no**.

**No, a failed read, or no type fitting a level** (say why): the choices made in this run are removed from the header (recorded ones the created issues used stay); nothing is created; the file stays, and `/frg:decompose decompositions/<file>.md` creates them later. Go to PHASE 8.

## Create

Only approved ones that depend on nothing that waits: the containers top down, then the leaves, each after the leaves it depends on. An existing parent or child is never created again, edited or deleted (a link is not an edit). Before each one `python3 scripts/forge/decomposition.py check <file> --for create <n>`; refused: stop as for a failure below, and that ticket goes back to PHASE 5.
- **Only the text above the first `#### ` line** of an issue is ever sent, never the notes or the approval below it.
- **The summary** is the heading without `### <n>. <level>: `.
- **Keys at creation.** Before sending, put the key before the title of each issue of this decomposition already created, wherever the text names it (`PROJ-123 <title>`, `#42 <title>`): the parent in `Context:`, the leaves in `Out of scope:` and `Depends on:`. An issue not yet created stays a title, and `Split into:` stays titles: no issue is edited after creation. Nothing else changes from the approved text.
- **The description** shows each section as its own labelled section. Markdown (GitHub; Jira when the create tool's schema says so): each section is a paragraph opening with its label in bold (`**Outcome:**`), sections separated by a blank line, `- ` items as a list. Atlassian Document Format: each section is a paragraph opening with its label as strong text, items as a bullet list. The file keeps the template text.
- **Jira**: a child names its container's key in the create tool's parent field.
- **GitHub**: write the description to a temporary file, then `gh issue create --title '<summary>' --body-file <that file>`, with `--parent <n>` for a child and `--blocked-by <n>,<n>` for the leaves it depends on, where the options exist. The summary is one quoted shell word, its own quotes escaped. It prints the issue's URL; the number at its end is the key `#<n>`.
- **At once**, the key goes into the issue's tree line, the text sent replaces the text above the notes in the file, and each relation the command set is marked `(linked)`.

**Links in Jira**: as soon as both ends of a dependency have a key (an existing child has one from the start), create one link of the recorded link type in which the dependency blocks the leaf: the dependency shows "<outward description> <the leaf>". Take which parameter holds which issue from the tool's parameter descriptions, not from the parameter names alone. When they do not settle it, read the dependency back after the first link (the single-issue read); a reversed link is a failure part-way; the report names it for removal by hand. Mark it `(linked)` in the file at once. A link changes neither issue's summary nor description, so linking an existing child does not edit it. `Depends on:` stays as it is: who starts a leaf reads the description, never the links.

**Failure part-way**: a create or a link fails (an error, or the call is denied): stop. Delete nothing and retry nothing. Report which issues and links were created (the file holds them) and which were not, and that `/frg:decompose decompositions/<file>.md` creates only the missing ones. Go to PHASE 8.

## Resume From a File

Read the file. Nothing is missing, or only what waits: say so and go to PHASE 8. Only links are missing and what they need is missing too: name it and go to PHASE 8. Otherwise start at "What Is Needed" with the choices the file records (one not recorded is asked or read as on a first run), counting, confirming and creating only the approved issues with `key: —` and the relations `(not linked)` (GitHub, both issues there: `gh issue edit <leaf> --add-blocked-by <n>`, `gh issue edit <child> --parent <n>`, when `gh issue edit --help` lists the option); keys at creation use the keys the file records.

**An issue that may exist already**: a create whose answer was lost may have made it. For each issue with `key: —`, look for its exact title in the tracker (GitHub: `gh issue list --state all --limit 1000 --json number,title`; Jira: the search tool; without one, say so and ask the user whether it exists). Found: show each hit and ask whether one of them is that issue. Yes: record its key and create none. Never create one whose title was found before the user has answered.
