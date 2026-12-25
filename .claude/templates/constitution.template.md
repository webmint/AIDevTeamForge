# Project Constitution — {{PROJECT_NAME}}

Generated: {{DATE}}
Last updated: {{DATE}}

> Sections marked `[universal]` are pre-populated with rules that apply to ALL projects.
> Sections marked `[project-specific]` are populated by `/frg:constitute` based on your codebase or interview answers.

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
- **Pattern**: {{ERROR_HANDLING}}
_Details populated by `/frg:constitute`_

### 3.3 Naming Conventions [project-specific]
_Run `/frg:constitute` to populate with project naming patterns_

### 3.4 Testing Requirements [project-specific]
- **Framework**: {{TESTING}}
_Details populated by `/frg:constitute`_

### 3.5 Universal Code Quality [universal]

**No dead code.** Delete unused functions, variables, imports, and files. Do not comment them out "for later." Version control preserves history.

**No debug artifacts in committed code.** Remove all `console.log`, `print()`, `debugger`, `binding.pry`, `dd()`, and similar statements before marking a task complete. Logging that is part of the application's intentional logging system is fine.

**No magic values.** Use named constants for numbers and strings that carry meaning. `if (status === 3)` is wrong. `if (status === ORDER_COMPLETE)` is right.

**One function, one job.** If a function does two unrelated things, split it. If a function name has "and" in it, it probably does too much.

**Early returns over deep nesting.** Check error conditions first and return early. Do not nest happy-path logic inside multiple `if` blocks.

```
// Bad
function process(input) {
  if (input) {
    if (input.isValid) {
      // 20 lines of logic
    }
  }
}

// Good
function process(input) {
  if (!input) return;
  if (!input.isValid) return;
  // 20 lines of logic
}
```

**Keep functions short.** If a function exceeds ~40 lines, look for extraction opportunities. This is a guideline, not a hard rule — sometimes a long function is clearer than several small ones.

**Consistent style within a file.** If a file uses one pattern (arrow functions, single quotes, specific import style), follow that pattern. Do not introduce a different style.

### 3.6 Design Principles [universal]

**SOLID:**
- **Single Responsibility** — a class/module/function has one reason to change. If you can't describe what it does without "and," split it.
- **Open/Closed** — where the code has an extension point, add behavior there instead of adding another branch to code that works. Extending a shared definition for a second consumer is not a breach.
- **Liskov Substitution** — subtypes must be usable wherever their parent type is expected without breaking behavior.
- **Interface Segregation** — don't force consumers to depend on methods they don't use. Prefer small, focused interfaces over large ones.
- **Dependency Inversion** — across the layer boundaries of section 2.1, depend on abstractions (interfaces, types), not concrete implementations. Inside a layer, an interface with one implementation and no second consumer is the abstraction KISS forbids.

**DRY (Don't Repeat Yourself)** — the extraction threshold (one definition for the whole project):
- **A business rule or derived figure** (a value computed from data, a policy, a closed-set mapping) gets one definition from its **second consumer**: the second consumer moves it to the shared layer instead of copying it.
- **Repeated structure with the same purpose** (a setup pattern, a UI pattern, boilerplate) is extracted at its **second copy**. Inside test files a copy that is left is a Warning, never Critical.
- **Nothing is extracted "for the future"**: no abstraction without a consumer that needs it now (KISS below).
- DRY applies to logic, not to code that looks similar but serves different purposes. Two functions that happen to look alike but handle different domain concepts stay separate at any count.

**KISS (Keep It Simple, Stupid):**
- Choose the simplest solution that works correctly.
- Don't add abstractions, patterns, or layers "in case we need them later."
- If a junior developer can't understand the code in 30 seconds, it's too complex.

### 3.7 Check Before You Build [universal]

**Before writing anything generic or reusable, search first.** The codebase may already have:
- A utility function that does what you need
- A helper, composable, or hook that covers your use case
- A shared component that handles this UI pattern
- A type or interface that models this data

Search for it by name, signature and meaning before creating a new one. Duplicating existing functionality is worse than not having it — it creates confusion about which version to use and doubles the maintenance burden.

---

## 4. Patterns & Anti-Patterns

### 4.1 ALWAYS Do [universal]

- **Read before write.** Always read a file before modifying it. Understand what exists before changing it.
- **Handle both paths.** Every operation that can fail must handle the success case AND the error case. No unhandled promise rejections. No ignored return values from fallible operations.
- **Validate at boundaries.** Validate all external input: user input, API responses, file content, environment variables. Trust internal code. Do not validate data that your own code just created.
- **Name what things ARE, not what they DO temporarily.** Variable names describe the data. Function names describe the action. `userData` not `tempVar`. `calculateTotal` not `doStuff`.
- **Test your assumptions.** If a change depends on "X should already be Y," verify it. Read the code. Don't assume.

### 4.1.1 ALWAYS Do [project-specific]
_Run `/frg:constitute` to populate with concrete examples from your codebase_

### 4.2 NEVER Do [universal]

- **Never swallow errors silently.** Empty `catch` blocks are forbidden. If you catch an error, you must either: (a) handle it meaningfully, (b) re-throw it, or (c) log it and explain why you're suppressing it.

```
// Forbidden
try { doThing(); } catch (e) {}

// Forbidden
try { doThing(); } catch (e) { /* ignore */ }

// Acceptable
try { doThing(); } catch (e) {
  logger.warn('Non-critical: doThing failed, using fallback', e);
  return fallbackValue;
}
```

- **Never commit secrets.** No API keys, passwords, tokens, private keys, or credentials in code. Not in variables, not in comments, not in test files, not "temporarily." Use environment variables or secret management.
- **Never leave a TODO without context.** `// TODO` alone is useless. Say what is missing and what it waits for, without a ticket or feature id (6.4: no ids in comments). Example: `// TODO: add pagination once the backend supports cursor-based queries`. Name the TODO in your report, where the ticket belongs.
- **Never modify code outside your task scope.** Do not "fix" unrelated code you happen to see. Do not refactor surrounding code. Do not add type annotations to functions you didn't change. If you see a real problem, note it — don't fix it unless asked. A copy of the logic your task adds or changes is inside its scope within the limit 6.1 sets.
- **Never guess at behavior.** If you are unsure how existing code works, read it. If you are unsure what the user wants, ask, or stop and report the question when you cannot. Guessing leads to wrong implementations that waste time.

### 4.2.1 NEVER Do [project-specific]
_Run `/frg:constitute` to populate with project-specific anti-patterns_

### 4.3 PREFER [universal]

- **Explicit over implicit.** Named parameters over positional. Explicit types over inferred when the inference is non-obvious. Explicit imports over wildcards.
- **Composition over inheritance.** Build behavior by combining small pieces, not by extending base classes. Deep inheritance hierarchies are fragile.
- **Flat over nested.** Flat directory structures over deeply nested ones. Flat conditionals (early returns) over nested if/else chains. Flat data over deeply nested objects when possible.
- **Boring over clever.** Readable, obvious code over clever one-liners. The person reading your code (including future you and other AI agents) should understand it without pausing.
- **Existing patterns over new ones.** When the codebase already has a pattern for something, use it. Do not introduce a second way to do the same thing unless the existing way is clearly broken.
- **Small PRs over large ones.** One concern per change. A task normally touches 1–3 files; one that touches more is a sign that it can be split (a rename across many files is one change).

### 4.3.1 PREFER [project-specific]
_Run `/frg:constitute` to populate with project-specific preferences_

---

## 5. Domain Rules [project-specific]

_Run `/frg:constitute` to populate with business domain terms, rules, and constraints_

---

## 6. Workflow Rules

### 6.1 Minimal Changes [universal]
Every code change MUST impact as little code as possible. Do not refactor, improve, or "clean up" code outside the scope of the current task. A bug fix changes the bug. A feature adds the feature. Nothing more, except consolidation: when your change would add or extend a copy of logic that exists elsewhere, reuse or extract the shared definition (3.6) when that stays within the task's files and their direct consumers; otherwise report the copy.

### 6.2 Semantic Understanding [universal]
Before renaming or replacing any identifier, VERIFY:
1. What the identifier semantically means
2. All callers and consumers of the identifier
3. That the new name correctly represents the concept
4. That no external contracts (APIs, database columns, config keys) depend on the old name

### 6.3 Read-First Principle [universal]
Before writing ANY code:
1. Read the files you plan to modify
2. Read the files that import/use the code you plan to modify
3. Check the constitution for relevant rules
4. Check memory for past lessons about this area

Skipping this step is the #1 cause of wrong implementations.

### 6.4 Documentation [universal]
- **Read docs before starting**: the docs your task names (its Context docs); work without a task file: the docs of the area you're changing
- **Write docs after completing**: when a feature or a standalone fix is finished, the tech-writer agent updates `docs/` (`/frg:finalize`, `/frg:fix`); a single task of a feature, or a fix before its `/frg:finalize`, does not
- Doc comments: 1–2 lines on an exported function, type or component, only when its name and types do not say everything (up to about 6 lines only for a contract or invariant a caller must know). In JavaScript without a compiler, `@param`/`@returns` with types stay; in TypeScript, JSDoc carries no types
- No doc comment on private helpers, constants, fields or constructors; no ticket, spec, AC or plan ids, `§`, history, dates or branch names in any comment
- Do NOT add documentation to code you didn't write or change
- Update existing documentation when you change the behavior it describes
- `docs/` is the source of truth for project documentation — organized by topic, not by task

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

Rules use these tags to indicate their origin:
- `[universal]` — Applies to all projects. Pre-populated in template.
- `[convention]` — Team convention discovered or decided during `/frg:constitute`.
- `[extracted]` — Pattern extracted from existing codebase during `/frg:constitute`.
- `[enforced]` — Hard rule with automated checking (linting, type checking, hooks).
- `[recommended]` — Best practice suggestion. Can be overridden with good reason.
- `[greenfield-only]` — Only applies during initial project scaffolding.
- `[project-specific]` — Populated by `/frg:constitute` based on your project.