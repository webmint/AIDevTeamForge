# /frg:security — Security Review

On-demand security review of specific files, directories, or the entire codebase. Uses the security-reviewer agent with constitution and memory context. Read-only — reports findings; modifies no file, fixes nothing, commits nothing.

## Usage
```
/frg:security path/to/file.ts                # review a specific file
/frg:security path/to/file.ts:42-87         # review a code selection
/frg:security src/api/                        # review a directory
/frg:security                                 # review uncommitted changes
/frg:security --full                          # full codebase scan (existing projects)
```

## Arguments
- `$ARGUMENTS` — File path (with optional `:start-end` line range), directory path, `--full`, or empty.
  - **File path**: Review that specific file. If line range provided, review that section and read the full file for context.
  - **Directory**: Review all source files in that directory (exclude `node_modules`, `dist`, `build`, `__pycache__`, etc.).
  - **Empty**: Review all uncommitted changes, new files included.
  - **`--full`**: Full codebase security scan. Uses module-based subagent strategy for large codebases.

## PHASE 1: Load Context

1. Read `constitution.md` — extract security-related rules (Section 3.2 Error Handling, Section 4.2 NEVER DO with the "Key Rules" of `.claude/rules/forge.md` on secrets, any project-specific security rules)
   - **Guard**: if it contains `to populate_`, stop: "⛔ constitution.md has not been populated yet. Run `/frg:constitute` before using `/frg:security`."
2. Read `.claude/memory/MEMORY.md` — check for known security pitfalls
3. Read `CLAUDE.md` — note Source Root (for wrapper mode), project type, framework
4. `.claude/agents/security-reviewer.md` must exist; otherwise stop: "No security-reviewer agent installed: run `/frg:setup-wizard`."

## PHASE 2: Determine Scope

This phase makes the list of files; the agents read them.

### If file path provided:
1. The target file, with the line range when one is given
2. The callers that bring outside input into it and the code it hands data to, up to the entry point and to storage or output. More than 20: choose as for a directory; the rest go under "Not Checked"

### If directory provided:
1. Glob all source files in the directory (exclude test files, config files, assets)
2. If more than 20 files, prioritize: files handling user input, auth, API calls, data storage, file operations
3. Take the first 20; the rest go under "Not Checked"

### If empty (uncommitted changes):
1. Run `git status --porcelain -uall -- . ':(exclude)specs' ':(exclude)bugs' ':(exclude)research' ':(exclude)audits' ':(exclude)decompositions' ':(exclude).claude' ':(exclude)CLAUDE.md' ':(exclude)constitution.md'` (wrapper mode: in the Source Root, `git -C <Source Root>`, and without the exclusions: Forge's records are not there): every changed or new file that is not deleted; a rename counts as its new path
2. More than 20 files: choose as for a directory
3. No such file: stop: "No uncommitted code changes found. Specify a file, directory, or use `--full` for full codebase scan."

### If `--full`:

**Source Root**: If `CLAUDE.md` specifies a Source Root other than `.`, scan that path. When `.claude/quality-profile.json` sets `searchScopes`, scan only inside them, minus `generatedDirs` (`python3 scripts/forge/quality_profile.py scopes`).

Count source files (exclude `node_modules`, `.git`, `dist`, `build`, `__pycache__`, `vendor`, test files):

**< 50 files**: Launch a single security-reviewer agent on all source files.

**50-200 files**: Identify module boundaries (top-level source directories). Launch one security-reviewer subagent per module.

**Over 200 files**: Sample-based scan. Prioritize these file categories:
- Entry points (main files, index files, app bootstrap)
- Auth/authorization code (middleware, guards, login handlers)
- API handlers (routes, controllers, endpoints)
- Data access (database queries, ORM usage, repository files)
- Configuration (env handling, secrets loading, CORS setup)
- User input processing (forms, parsers, validators)
- File operations (upload handlers, file system access)
Launch one security-reviewer subagent per module on priority files only.

## PHASE 3: Launch Security Review

Every agent prompt carries only facts (`.claude/rules/forge.md` → "Prompts for Agents") and, in every mode, the lines "Report only: change no file." and "A violation of a constitution security rule is Critical; cite the rule." Up to 4 agents run at once.

### Targeted mode (file, directory, uncommitted)

Launch the **security-reviewer** agent with:
1. The list of target files (PHASE 2)
2. Constitution security rules
3. MEMORY.md security-related entries
4. Related files for data flow context (if file mode)
5. With a line range: "Review lines <start>-<end> of <file>: report only findings in these lines or caused by them. Read the rest of the file for context."
6. Instruction: "Read the listed files and review them for security vulnerabilities. Check all categories from your Security Review Checklist. Report findings with severity, file:line references, and a specific remediation for every finding. Trace user input from its entry point to storage and output; read the related files it passes through (file mode: the related files given) and name those you did not read."

### Full codebase mode

For each module/batch, launch a security-reviewer subagent with:
1. The list of the module's source files
2. Constitution security rules
3. MEMORY.md security-related entries
4. Instruction: "Scan for security vulnerabilities. Focus on: hardcoded secrets, injection vectors, auth gaps, unsafe code patterns, data exposure, input validation gaps. Return structured findings: file:line, severity and a specific remediation for each. Trace user input from its entry point to storage and output within your module."

After all subagents complete, consolidate:
- Deduplicate overlapping issues (same pattern in multiple files → one finding that lists every location)
- Sort by severity (Critical → High → Medium → Info)

In every mode, an agent that failed, or returned no report, leaves its files not reviewed: they go under "Not Checked" and are not counted under "Files reviewed". When no agent returned a report, say so instead of printing one.

## PHASE 4: Present Report

```
## Security Review

**Scope**: [file / directory / uncommitted changes / full codebase]
**Files reviewed**: [count]
**Framework**: [from CLAUDE.md]

### Critical (exploit risk)
- [file:line] [CWE-XXX] — [description]
  → Remediation: [specific fix]

### High (security weakness)
- [file:line] [CWE-XXX] — [description]
  → Remediation: [specific fix]

### Medium (defense-in-depth gap)
- [file:line] — [description]
  → Remediation: [specific fix]

### Info (hardening suggestion)
- [observation]

### Not Checked
- Files in scope, or on the path of the data, that were not read: [count and their directories; omit when all were read]
- Not reviewed: [module and its file count, with why its agent gave no report; omit when every agent did]
- Dependency vulnerabilities, unless an agent ran the audit command (`npm audit`, `pip-audit`, `cargo audit`)
- Runtime behavior (requires dynamic testing)
- Infrastructure configuration (outside code scope)
- Cryptographic implementation correctness (requires specialist review)

### Summary
- Critical: N | High: N | Medium: N | Info: N
- Top priorities: [the findings to fix first, exploitable before theoretical]

Next: [with findings: "nothing was saved. Fix one now with `/frg:fix "<finding, file:line>"`, or keep it for later with `/frg:report-bug "<finding>" --file <file>`"]
```
