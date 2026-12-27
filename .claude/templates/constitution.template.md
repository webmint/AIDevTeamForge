# Project Constitution — {{PROJECT_NAME}}

Generated: {{DATE}}
**Format**: 2

> Principles for code not yet written: no inventory of what exists, no history. When a rule may change: `.claude/storage-rules.md` → "Constitution and CLAUDE.md". The form of a rule and its tags: "Rule Tags" at the end.

---

## 1. Project Identity

**Name**: {{PROJECT_NAME}}
**Type**: {{PROJECT_TYPE}}
**Framework**: {{FRAMEWORK}}
**Language**: {{LANGUAGE}}

---

## 2. Architecture Rules [project-specific]

<!-- Populated by /frg:constitute — these depend on your chosen architecture -->

### 2.1 Layer Boundaries
_Run `/frg:constitute` to populate_

### 2.2 File Organization
_Run `/frg:constitute` to populate_

### 2.3 Dependency Rules
_Run `/frg:constitute` to populate_

---

## 3. Code Quality Standards

### 3.1 Type Safety [project-specific]
_Run `/frg:constitute` to populate with language-specific type rules_

### 3.2 Error Handling [project-specific]
**Pattern**: {{ERROR_HANDLING}}

_Details populated by `/frg:constitute`_

### 3.3 Naming Conventions [project-specific]
_Run `/frg:constitute` to populate with project naming patterns_

### 3.4 Testing Requirements [project-specific]
**Framework**: {{TESTING}}

_Details populated by `/frg:constitute`_

### 3.5 Universal Code Quality [universal]

- **No dead code.** No unused function, variable, import or file, and no code commented out "for later".
- **No debug artifacts.** No `console.log`, `print()`, `debugger`, `binding.pry`, `dd()` or the like in finished work; the application's own logging is fine.
- **No magic values.** A number or string that carries meaning is a named constant: `status === ORDER_COMPLETE`, not `status === 3`.
- **One function, one job.** A function that does two unrelated things is split; an "and" in its name is the usual sign.
- **Early returns.** Error cases are checked first and return; the main path is not nested inside the `if` blocks of its checks.
- **Short functions** (a guideline). When a block inside a function can be named and understood without the rest, extract it, unless the function is clearer whole.
- **One style per file.** New lines follow the file's own forms (functions, quotes, imports).

### 3.6 Design Principles [universal]

**SOLID:**
- **Single Responsibility** — a class, module or function has one reason to change: none takes on a second, unrelated job.
- **Open/Closed** — where the code has an extension point, add behavior there instead of adding another branch to code that works. Extending a shared definition for a second consumer is not a breach.
- **Liskov Substitution** — a subtype works wherever its parent type is expected: no override that refuses a call the parent accepts or breaks what the parent promises.
- **Interface Segregation** — no consumer depends on methods it does not use, and no class carries an empty method only to satisfy an interface.
- **Dependency Inversion** — across the layer boundaries of section 2.1, depend on abstractions (interfaces, types), not concrete implementations. Inside a layer, an interface with one implementation and no second consumer is the abstraction KISS forbids.

**DRY** — the extraction threshold (one definition for the whole project):
- **A business rule or derived figure** (a value computed from data, a policy, a closed-set mapping) gets one definition from its **second consumer**: the second consumer moves it to the shared layer instead of copying it.
- **Repeated structure with the same purpose** (a setup pattern, a UI pattern, boilerplate) is extracted at its **second copy**. Inside test files a copy that is left is a Warning, unless a rule that names test code is stricter.
- **Nothing is extracted "for the future"**: no abstraction without a consumer that needs it now (KISS below).
- DRY applies to logic, not to code that looks similar but serves different purposes. Two functions that happen to look alike but handle different domain concepts stay separate at any count.

**KISS** — the simplest solution that works correctly: no abstraction, pattern or layer "in case we need it later", and no code whose effect a junior developer cannot tell from reading it.

### 3.7 Check Before You Build [universal]

Before writing anything reusable (a utility, a helper, a hook or composable, a UI component, a type), search for it by name, signature and meaning. A second version of something that exists is a breach.

---

## 4. Patterns & Anti-Patterns

### 4.1 ALWAYS Do [universal]

- **Handle both paths.** Every operation that can fail handles success AND error: no unhandled promise rejection, no ignored return value of a fallible call.
- **Validate at boundaries.** Validate all external input: user input, API responses, file content, environment variables. Trust internal code. Do not validate data that your own code just created.
- **Name what things ARE.** A variable is named for its data, a function for its action: `userData`, not `tempVar`; `calculateTotal`, not `doStuff`.

### 4.1.1 ALWAYS Do [project-specific]
_Run `/frg:constitute` to populate_

### 4.2 NEVER Do [universal]

- **Never swallow errors, never commit secrets, never guess at behavior.** Binding here as well; the full text is in `.claude/rules/forge.md` → "Key Rules", which every session loads.
- **Never leave a TODO without context.** Say what is missing and what it waits for, without a ticket or feature id (6.4: no ids in comments): `// TODO: add pagination once the backend supports cursor-based queries`. Name the TODO in your report, where the ticket belongs.

### 4.2.1 NEVER Do [project-specific]
_Run `/frg:constitute` to populate with project-specific anti-patterns_

### 4.3 PREFER [universal]

- **Explicit over implicit.** Named parameters over positional, a written type where the inferred one is not obvious, named imports over wildcards.
- **Composition over inheritance.** Combine small pieces instead of extending base classes.
- **Flat over nested.** Flat directories and flat data where possible.
- **Boring over clever.** Obvious code over clever one-liners.
- **Existing patterns over new ones.** Use the pattern the codebase has. A second way to do the same thing only when the existing one is clearly broken.
- **Small PRs over large ones.** One concern per change. A task normally touches 1–3 files; one that touches more is a sign that it can be split (a rename across many files is one change).

### 4.3.1 PREFER [project-specific]
_Run `/frg:constitute` to populate with project-specific preferences_

---

## 5. Product Invariants [project-specific]

> What holds in every area, also in one that does not exist yet, and what no ordinary feature changes. The business rules of an area are in the Rules section of its document under `docs/` (`.claude/storage-rules.md` → "Where a Rule Goes").

_Run `/frg:constitute` to populate_

---

## 6. Workflow Rules

### 6.1 Minimal Changes [universal]
A change holds only what its task needs (the full text is in `.claude/rules/forge.md` → "Key Rules"): a changed line the task does not explain is a breach. The one exception is consolidation: when your change would add or extend a copy of logic that exists elsewhere, reuse or extract the shared definition (3.6) when that stays within the task's files and their direct consumers; otherwise report the copy.

### 6.2 Semantic Understanding [universal]
Before renaming or replacing an identifier, verify what it means, all its callers and consumers, that the new name fits the concept, and that no external contract (an API, a database column, a config key) depends on the old name.

### 6.3 Read-First Principle [universal]
Before writing code, read what `.claude/rules/forge.md` → "Key Rules" names: the files you change and the files that use them, the rules of this constitution that govern them, the lessons in memory about the area.

### 6.4 Documentation [universal]
- **Read docs before starting**: the docs your task names (its Context docs); work without a task file: the docs of the area you're changing
- **Write docs after completing**: when a feature or a standalone fix is finished, the tech-writer agent updates `docs/` (`/frg:finalize`, `/frg:fix`); a single task of a feature, or a fix before its `/frg:finalize`, does not
- Doc comments: 1–2 lines on an exported function, type or component, only when its name and types do not say everything (up to about 6 lines only for a contract or invariant a caller must know). In JavaScript without a compiler, `@param`/`@returns` with types stay; in TypeScript, JSDoc carries no types
- No doc comment on private helpers, constants, fields or constructors; no ticket, spec, AC or plan ids, `§`, history, dates or branch names in any comment
- Do NOT add documentation to code you didn't write or change
- Update existing documentation when you change the behavior it describes
- `docs/` is the source of truth for project documentation — organized by area, not by task

### 6.5 Deprecation Handling [project-specific]
_Run `/frg:constitute` to populate_

### 6.6 Project-Specific Workflow [project-specific]
_Run `/frg:constitute` to populate_

---

## 7. Scaffolding Guide [greenfield-only]

_This section is populated by `/frg:constitute` when run on a greenfield project._
_It contains the recommended directory structure, initial file setup, and bootstrapping steps._

---

## Rule Tags

`**Format**: 2` above means that every rule of the project has this form (`python3 scripts/forge/rules-for.py check`):

```
- **R-57.** [convention] <the rule, one or two sentences that say it without the lines around them>
  - <an exception, a case or a part>
  <an example or a table, only when the rule is unclear without it>
```

- **The id** is the next free number, one sequence through the file, never used again. The words stand beside it wherever a rule is cited.
- **Indented by two** is all that belongs to a rule. At the margin a section holds only, in this order, its ``Applies to: `<pattern>` `` line, an opening paragraph, and its rules with `####` titles for groups of them.
- **What enforces a rule** stands in the Enforcement Map; why and when it was decided, in the commit message.

The tags say where a rule comes from:
- `[universal]` — Applies to all projects. Pre-populated in template; no ids.
- `[convention]` — Team convention discovered or decided during `/frg:constitute`.
- `[extracted]` — Pattern extracted from existing codebase during `/frg:constitute`.
- `[recommended]` — Best practice suggestion. Can be overridden with good reason.
- `[greenfield-only]` — Only applies during initial project scaffolding.
- `[project-specific]` — Populated by `/frg:constitute` based on your project.