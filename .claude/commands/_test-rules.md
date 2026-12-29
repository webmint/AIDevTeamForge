---
disable-model-invocation: true
user-invocable: false
---
# Test Rules: What a Test Must Prove

Referenced by `/frg:light`, by `_implement-pipeline.md` (Implementer Rule 8 and the code review's input 5, for `/frg:implement` and `/frg:fix`), by `/frg:fix`'s test assessment, by the test assessments of `/frg:review` and `/frg:review-pr`, by `/frg:plan`, its plan-gate QA lens and `/frg:breakdown` for what gets a test and for the boundary test, by `_fix-change.md`, and by the agents that write tests. Seven rules a test can fail, each reported by its name, then how reviewers apply them.

## Purpose

A test names, in its title, the criterion it proves (`AC-3 [spec-007]: shows the total after a discount`: the id, then the spec's tag, which is `spec-` and the number or ticket key that starts the name of its `specs/` directory) or, for a test that proves no criterion, the failure it guards against in words. A test that names neither is not written.

## What gets a test

Decide this for each behaviour that the user, the stored data or a caller relies on: each clause of a criterion, each caller that now behaves differently, each rule kept in two places, and what the change must keep.
1. **Loss**: what is lost when it breaks unnoticed, and how could this change or the next one break it? Data, money, access, a contract or a dead end: it is guarded even when a break is unlikely, its failing, repeated and concurrent cases included. A break that loses nothing: only when it is likely, and then the plain case; one that the user sees at once needs neither a test nor a line, unless it is a criterion.
2. **Guard**: a type, a database constraint, a lint rule or an existing test that fails on that break is enough; name it. A rule kept in two places (client and server, code and SQL) needs a check that fails when one side changes alone; look first how the project checks its other pairs.
3. **Level**: the lowest at which the break can really happen: a rule where it is owned, wiring with the real parts together, the browser only for what exists only there. A higher test does not repeat what a lower one proves.
4. **Together**: one test covers several behaviours when they are one outcome of one action and its failure shows which one broke.
5. **Proof**: see a new test fail before the code exists. Written later, or in doubt: make the realistic wrong change once, see the test fail, restore the code.
6. **Enough**: stop when each other behaviour has a test, a guard that exists, or a reason: a line `Not tested: <behaviour> - <reason>`, or a **Test** line "none" the user approved. A test that could only fail together with an existing one is not written. A criterion is left out only as "Cannot be tested" says.

**The `Not tested:` lines** are shown to the user: the plan writes them under its Build Order, a task carries those of its step, and an agent that leaves out one more reports it in the same form.

## Cannot be tested

That a criterion cannot be tested needs a source: a project rule, the user's answer, or a search that found no test of that kind (for a component: none that mounts it or a similar one). A comment in an old test is no source. With no source the test is planned, and the implementer tries it: when it cannot be made to run, stop and report the error.

## The real boundary

A criterion whose new or changed behaviour crosses an external boundary (a database or query engine, an HTTP API, a mail or queue service, a file another system reads) has at least one test in one of these forms:
- a dry run, or a test instance of the engine or service;
- a dev instance;
- a local server of the protocol, started by the test and delivering nothing outside the machine;
- the dependency's real client against a recorded real response;
- for a file another system reads, that system's own parser, validator or published schema.

A stub of the project's own wrapper is not one of them, and neither is a library's in-memory or JSON transport: it shows what reaches the library, not what the dependency accepts.

**Terms.** A test instance is reserved for tests: local (an emulator, a container) or remote (a test project or dataset). A dev instance is the shared development environment. A dry run, a dev instance and a remote test instance send the request to the remote service; the other forms stay on the machine. A criterion or constraint that rules out the real service in tests ("without a real mail server") is met by the forms that stay on the machine.

**Writes.** For a write to a database or query engine, the case executes the write against a test instance where the project has one and reads the stored value back; otherwise it is a dry run, which checks the statement alone. A test never writes to a shared dev instance (it would leave rows in shared data); a dev instance serves reads and dry runs.

**An existing suite.** When the project already has a suite in one of these forms, every new method that crosses that boundary adds a case to it.

**The done condition** (`/frg:breakdown` writes it for each task that adds or changes behaviour across an external boundary). An unmet done condition goes to a repair agent up to three times and then stops the chain, so it is written to be checkable in the session:
- `- [ ] Boundary test (<form>[, via <dev dependency>]) passes (.claude/commands/_test-rules.md → The real boundary<tail>)`;
- when the plan or `CLAUDE.md` says the suite needs credentials or a service the session lacks: `- [ ] Boundary test (<form>[, via <dev dependency>]) is written in <suite> and collected by it; the user runs: <command> (.claude/commands/_test-rules.md → The real boundary<tail>)`. Such a test skips itself, with the runner's skip and a reason, when its credentials are missing, so the affected-test run passes; "collected" is checked by the runner listing it, skipped.

`<tail>` is empty, or "; replaces the plan's text test (Contract, not text)" when the test takes the place of a planned one that matches query or statement text, then "; overrides plan <DEC id>" when a plan decision chose a test form this rule excludes (for example "tests stub the module's `send`; a local server is rejected"). This rule wins over such a decision for the boundary test, and for the text-matching test it replaces; the plan's decisions stand for the criterion's other tests.

The boundary test is written even when the plan chose only unit tests for the criterion. Only the user's answer against its dev dependency, recorded in the plan, leaves it out: the task then names the lower test that proves the criterion and that answer, and has no boundary done condition. `/frg:plan` names it in the step, and `/frg:breakdown` adds what the plan leaves out. A dev dependency it needs (a local protocol server, an engine's test client) is declared by the package that holds the test: that package's manifest and the lockfile are among the files of the step and of the task, and the boundary done condition is the justification for the install. A repair that replaces the boundary test with a stub does not meet the condition; the task review checks that the test is the form its done condition names.

**Structural specs** are exempt: their tests follow `frg/breakdown.md` → "Structural specs".

## Contract, not text

The request a unit builds is checked against a documented contract: the API's documented limits and required headers, and the fields the contract names. Query, statement or template text that only the engine can judge is checked by the engine ("The real boundary"), never by matching the text in a unit test. Text that does not come out the same way each time is tested for what it must and must not hold, never for its exact wording.

## One per shape, not one per value

A shape is a case the spec, the contract or a checklist item lists (each failure a caller can see, each boundary or edge input, each way to reach a state, each case a criterion enumerates), or a branch of the code. "What gets a test" decides how a listed shape is covered: by a test of its own, by one it shares, by a guard, or, when it is no part of a criterion, by a `Not tested:` line; a branch defines a distinct shape but does not by itself require a test. Further values of the same shape get no test. A sweep that checks every entry of a document or catalog (each route, each definition of an API description) is one shape: one test that loops over the entries, not one test case per entry. An expected value comes from the spec, the contract or the design, never from repeating the code's expression.

## Not tests

Not written:
- a copy of a constant, label or table;
- a test of the framework or a library (decorator settings, generated routes);
- an assertion only on what a mock received, as the test itself set it up;
- a markup or class assertion where the criterion states no style.

A guard the task or a checklist names (a catalog test, a lint rule, a ratchet, the permanent guard a plan names for a criterion proved by a one-off command) is not a copy, and neither is an expected value taken from the spec, the contract or the design, even when it equals a constant in the code (a pinned default or message).

## Types from the source

A test types its mocks, fixtures and factory parameters from the generated or shared types (a narrower type derived from them, such as a `Pick` or `Partial`); a hand-written type that overlaps one (its fields, its keys) is not written, whether named or inline. A layer's own type that `_plan-checks.md` → "Existing types" allows is a source too.

## How reviewers apply it

**An unguarded behaviour.** For each behaviour of "What gets a test" that the change adds or alters, name one realistic wrong change to the code and the test or guard that fails on it. None does, and "Enough" finds no reason for it either: a Warning that names the behaviour and the wrong change, never a Suggestion (a criterion's only proof: the scale of the test lens). A reason that the code does not bear out, or that gives up data, money, access or a contract without the user's answer, is a Warning too. A review with no plan, task or implementer's report has no lines: there only a behaviour whose break loses something counts. A checklist item that asks for a test of a case is met by any cover that section allows.

A failed rule is reported by its name, on the review's own scale and in its own sections (the test-lens scale in the task review). A test that fails both a rule and a checklist item (for example "Not tests" and the item on change detectors) is reported once. A type that fails "Types from the source" is Critical on every scale and is reported once, with the code-reviewer's finding on the same type. The boundary test is enforced by its done condition, which `/frg:implement` checks in Phase 3.2 before the review, not by a severity of its own; `/frg:fix` has no done condition, so there the reviewer reports a missing one as a Warning.

Like every Forge text, this partial yields to the project's constitution: where a constitution rule conflicts with a rule here, the constitution's rule is followed and the rule here is not reported as failed. A rule that mocks external calls in unit tests does not conflict with "The real boundary". A rule that bans the real service in tests conflicts only with the forms that send the request to the remote service; the forms that stay on the machine are used instead. A rule that allows only unit tests does conflict.
