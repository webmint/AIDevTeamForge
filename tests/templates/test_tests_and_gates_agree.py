"""The commands and the checklists say the same about boundary tests, split steps, values and a layer's own type.

The writing step and the gate that checks it are different files, and nothing else keeps them in step: a rule
lost on one side sends every plan or breakdown into a needless finding, or lets the defect pass.

Run: python3 -m unittest discover -s tests/templates -v
"""
import os
import re
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
COMMANDS = os.path.join(REPO, ".claude", "commands")
CHECKLISTS = os.path.join(REPO, ".claude", "checklists")


def read(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as handle:
        return handle.read()


def line(text, start):
    """The one line that starts so."""
    found = [row for row in text.split("\n") if row.startswith(start)]
    assert len(found) == 1, f"{len(found)} lines start with {start!r}"
    return found[0]


class BoundaryTest(unittest.TestCase):
    def test_the_plan_names_it_and_the_gate_asks_for_it(self):
        self.assertRegex(line(read(COMMANDS, "frg", "plan.md"), "- **A step** is"), r"names its boundary test .*manifest .*lockfile")
        self.assertIn('"The real boundary"', line(read(CHECKLISTS, "plan-gate.md"), "- **PG-Q14**"))

    def test_the_qa_lens_gets_the_rules_its_items_cite(self):
        self.assertIn("_test-rules.md", line(read(COMMANDS, "_independent-gate.md"), "| plan-gate |"))
        self.assertIn("_test-rules.md", line(read(CHECKLISTS, "plan-gate.md"), "**Inputs**"))

    def test_the_breakdown_adds_a_missing_one_without_a_new_plan(self):
        text = read(COMMANDS, "frg", "breakdown.md")
        self.assertRegex(line(text, "**A missing boundary test.**"), r"no plan gap\. Add it to the task and, with the missing names, to the plan")
        self.assertRegex(text, r"a missing name or boundary test \(Phase 2")
        self.assertRegex(text, r"(?m)^Boundary tests I added to the plan: \[")

    def test_a_new_dependency_is_asked_before_any_file_is_written(self):
        rule = line(read(COMMANDS, "frg", "breakdown.md"), "**A new dev dependency**")
        self.assertRegex(rule, r"monorepo root's does not count.*before Phase 4 writes any file, ask")
        self.assertIn("`blocked (user gate breakdown)`", rule)


class TestStaysWithItsCode(unittest.TestCase):
    def test_a_split_keeps_them_together_and_the_finding_is_fixed(self):
        text = read(COMMANDS, "frg", "breakdown.md")
        self.assertNotIn("along its files", text)
        self.assertRegex(line(text, "- **A test stays with the code it tests**"), r"also when a step is split")
        self.assertRegex(line(read(COMMANDS, "_independent-gate.md"), "2. **Warning**"), r"a test is not in the task of its code, is never deferred")


class ValueOnlyTheUserKnows(unittest.TestCase):
    def test_it_has_no_default_from_the_question_to_the_gate(self):
        self.assertRegex(read(COMMANDS, "_specify-checks.md"), r'A value only the user knows .* never gets a default, not even "empty"')
        self.assertRegex(line(read(CHECKLISTS, "spec-gate.md"), "- **SG-05**"), r"only the user knows .* has no working default")
        self.assertIn("a `value` item for each Open Question", read(COMMANDS, "_approval.md"))

    def test_no_run_picks_one(self):
        plan = read(COMMANDS, "_plan-checks.md")
        self.assertRegex(plan, r"A value only the user knows [^\n]* is never picked")
        self.assertRegex(line(plan, "**Autonomous mode**"), r"never for a value only the user knows")
        self.assertRegex(line(read(COMMANDS, "_specify-checks.md"), "**Autonomous mode** (`_autonomous-mode.md`, point `clarify`)"),
                         r"A value only the user knows becomes an Open Question")

    def test_a_value_still_open_stays_loud_to_the_end(self):
        rule = read(COMMANDS, "_writing.md").split("## A Value Not Given Yet\n", 1)[1].split("\n## ", 1)[0]
        self.assertRegex(rule, r"required setting.*missing or empty setting is an error at start")
        self.assertIn("No invented or empty value", rule)
        for name in ("_plan-checks.md", "_fix-change.md", "frg/breakdown.md"):
            self.assertIn('"A Value Not Given Yet"', read(COMMANDS, name), name)
        finalize = read(COMMANDS, "frg", "finalize.md")
        self.assertIn("### Values still to be given", finalize)
        self.assertRegex(line(finalize, "- No open item needs"), r"or a value from the user")
        self.assertRegex(read(COMMANDS, "frg", "verify.md"), r"does not start without it is no bug")
        for name in ("implement.md", "fix.md"):
            self.assertRegex(read(COMMANDS, "frg", name), r"\*\*Open findings\*\*: \[a value still to be given, with its setting", name)

    def test_an_answer_that_changes_the_spec_has_a_way_back(self):
        rule = line(read(COMMANDS, "_approval.md"), "- **At the plan's HARD GATE**")
        self.assertRegex(rule, r"is no plan change: the plan stays Draft")
        for text in (rule, line(read(COMMANDS, "frg", "breakdown.md"), "**A value still open**"),
                     line(read(COMMANDS, "frg", "conduct.md"), "- **`STOP 6 (spec change")):
            self.assertIn("STOP 6 (spec change: ", text)
        self.assertRegex(read(COMMANDS, "_intent-check.md"), r"unless it changes the spec")


class CannotBeTested(unittest.TestCase):
    def test_a_manual_proof_needs_a_source(self):
        rule = read(COMMANDS, "_test-rules.md").split("## Cannot be tested\n", 1)[1].split("\n## ", 1)[0]
        self.assertIn("A comment in an old test is no source", rule)
        for cites in (line(read(COMMANDS, "frg", "plan.md"), "- **Serves**"), line(read(CHECKLISTS, "plan-gate.md"), "- **PG-Q15**")):
            self.assertIn('"Cannot be tested"', cites)


class WhatGetsATest(unittest.TestCase):
    MARK = "Not tested: <behaviour> - <reason>"

    def test_the_section_says_what_belongs_and_when_to_stop(self):
        text = read(COMMANDS, "_test-rules.md")
        rule = text.split("## What gets a test\n", 1)[1].split("\n## ", 1)[0]
        for item in ("1. **Loss**", "2. **Guard**", "3. **Level**", "4. **Together**", "5. **Proof**", "6. **Enough**"):
            line(rule, item)
        self.assertIn("fails when one side changes alone", line(rule, "2. **Guard**"))
        self.assertIn("could only fail together with an existing one is not written", rule)
        self.assertRegex(line(text, "**An unguarded behaviour.**"), r"one realistic wrong change .*a Warning .*never a Suggestion")

    def test_enough_means_the_same_for_writer_and_reviewer(self):
        """A reader that knows only the line repairs what the user decided to leave, or what nobody can miss."""
        text = read(COMMANDS, "_test-rules.md")
        self.assertRegex(line(text, "1. **Loss**"), r"the user sees at once needs neither a test nor a line")
        enough = line(text, "6. **Enough**")
        for sign in ("a test, a guard that exists, or a reason", self.MARK, '"none" the user approved'):
            self.assertIn(sign, enough)
        self.assertIn('"Enough" finds no reason', line(text, "**An unguarded behaviour.**"))
        for reader in (line(read(CHECKLISTS, "test-lens.md"), "- Severity follows"), read(COMMANDS, "_final-review.md"),
                       read(COMMANDS, "frg", "review-pr.md"), read(REPO, ".claude", "templates", "agents", "qa-engineer.template.md")):
            self.assertRegex(reader, r"no test, guard or reason")
        self.assertIn('that the reason of a "none" decision holds', read(COMMANDS, "frg", "fix.md"))

    def test_a_pull_request_review_gets_the_rules(self):
        phase = read(COMMANDS, "frg", "review-pr.md").split("## PHASE 5: Test Assessment\n", 1)[1].split("\n## ", 1)[0]
        self.assertIn("`.claude/commands/_test-rules.md`", phase)
        self.assertRegex(phase, r"no `Not tested:` lines here.*loses something")

    def test_the_line_has_one_form_and_reaches_the_user(self):
        """A script counts these lines, and an unshown one is an excuse nobody checks."""
        for name in ("_test-rules.md", "_implement-pipeline.md", "_plan-templates.md"):
            self.assertIn(self.MARK, read(COMMANDS, name), name)
        for name in ("_approval.md", "_code-review.md", "_review-report.md", "frg/plan.md", "frg/breakdown.md", "frg/implement.md", "_final-review.md"):
            self.assertIn("`Not tested:`", read(COMMANDS, name), name)

    def test_the_planning_commands_point_to_it(self):
        for name in ("frg/plan.md", "frg/breakdown.md", "_implement-pipeline.md"):
            self.assertIn('"What gets a test"', read(COMMANDS, name), name)

    def test_no_item_asks_for_a_test_per_message_or_case(self):
        lens = read(CHECKLISTS, "test-lens.md")
        self.assertIn("One test may cover several", line(lens, "- **TL-19**"))
        self.assertIn("one test may cover several", line(lens, "- **TL-20**"))
        self.assertNotIn("its own committed test", lens)
        self.assertRegex(line(lens, "- Severity follows"), r'A case that an item wants tested .*"What gets a test".*never a Suggestion')


class OutsideFacts(unittest.TestCase):
    MARK = "`Docs: <feature> @ <version> - <source> - <what it settles>`"

    def test_the_line_has_one_form(self):
        self.assertIn(self.MARK, read(COMMANDS, "_plan-templates.md"))

    def test_the_plan_looks_a_fact_up_and_the_gate_asks_for_silent_ones(self):
        rule = line(read(COMMANDS, "frg", "plan.md"), "A fact about a library, service or platform")
        for sign in ("also of one already in the stack", "Refuted: the approach changes", "Nothing found: `unverified`", "`Docs:` line"):
            self.assertIn(sign, rule)
        self.assertRegex(line(read(CHECKLISTS, "plan-gate.md"), "- **PG-A05**"), r"`Docs:` line .*Silent claims count")
        text = read(COMMANDS, "_approval.md")
        self.assertIn("each outside fact marked `unverified`", text)
        self.assertRegex(line(text, "- **Spec sections**"), r"`assumed, not asked`, `from code, not confirmed` or `unverified` marked as that")

    def test_the_reviewers_judge_the_lines(self):
        self.assertRegex(line(read(COMMANDS, "_code-review.md"), "1. The list of changed files"),
                         r"no `Docs:` line or one marked `unverified` is a Warning that names what goes wrong")
        self.assertRegex(line(read(COMMANDS, "_review-report.md"), "- Outside facts nobody confirmed"), r"`Docs:` line .*`unverified`")


class BetterAlternative(unittest.TestCase):
    def test_a_finding_needs_a_consequence_and_its_evidence(self):
        """Without them the item asks for the reviewer's taste."""
        for name, item in (("plan-gate.md", "PG-A20"), ("task-review.md", "TR-31")):
            rule = line(read(CHECKLISTS, name), f"- **{item}**")
            for sign in ("names the alternative, that consequence, and what shows it", "one the user took knowing the consequence stands",
                         "only different is no finding", "says `none` under this id"):
                self.assertIn(sign, rule, item)

    def test_the_final_review_asks_it_without_a_new_agent(self):
        """The rule stands in Forge's own file: a project may have given the checklist's number to an item of its own."""
        self.assertIn('"A Better Alternative" of `.claude/commands/_review-report.md`', line(read(COMMANDS, "_final-review.md"), '3. "A Better Alternative"'))
        rule = read(COMMANDS, "_review-report.md").split("## A Better Alternative\n", 1)[1].split("\n## ", 1)[0]
        for sign in ("the alternative, that consequence, and what shows it", "one the user took knowing the consequence stands", "only different is no finding"):
            self.assertIn(sign, rule)


class RulesFromTheCode(unittest.TestCase):
    MARK = "`from code, not confirmed"

    def test_specify_uses_them_marked_and_asks_on_a_contradiction(self):
        text = read(COMMANDS, "_specify-checks.md")
        rule = text.split("**Rules from the code.**", 1)[1].split("**Revision.**", 1)[0]
        self.assertIn(self.MARK, rule)
        for case in ("- the code contradicts itself", "- a document, an answer, a rule of the constitution or a `[confirmed]` one, or an Open Point", "- the request needs another outcome"):
            line(rule, case)
        self.assertIn("also when a rule happens to refuse the second try", rule)
        self.assertIn('a business rule as "Rules from the code" says', text)
        self.assertIn("or a business rule in the code decides it", line(text, "2. **Existing behaviour**"))

    def test_the_mark_is_the_same_where_a_rule_is_written_and_shown(self):
        for path in ((REPO, "scripts", "forge", "rule_text.py"), (COMMANDS, "_approval.md")):
            self.assertIn(self.MARK, read(*path), path[-1])


class EveryDomainIsUnfamiliar(unittest.TestCase):
    def test_the_question_carries_the_consequence_and_the_source(self):
        self.assertRegex(line(read(COMMANDS, "_specify-checks.md"), "**Asking.**"),
                         r"Never ask whether the user knows a domain .*what follows from each option and names the source .*`unverified`")


class LayersOwnType(unittest.TestCase):
    def test_the_exception_is_pasted_and_keeps_its_limits(self):
        """Without both limits the exception allows every copy of a type."""
        pasted = read(COMMANDS, "_plan-checks.md").split("## Existing types\n", 1)[1].split("\n## ", 1)[0]
        for text in (line(pasted, "No copy:"), line(read(REPO, ".claude", "templates", "agents", "code-reviewer.template.md"), "- Test files are code")):
            self.assertRegex(text, r"a layer's own type")
            self.assertRegex(text, r"the project (keeps that layer apart|separates the layers)")
            self.assertRegex(text, r"one place converts between the two types")
        self.assertIn("Within one layer nothing changes, for generated types and literal unions too.", pasted)


    def test_the_engineers_know_it(self):
        for name in ("backend", "frontend", "mobile"):
            rule = line(read(REPO, ".claude", "templates", "agents", f"{name}-engineer.template.md"), "- No hand-written type")
            self.assertRegex(rule, r"a layer's own type that one place converts is no copy, where the project separates the layers", name)


class AFixIsClosedWithItsReview(unittest.TestCase):
    """What `wip-commits.py squash --wip` asks for (tests/scripts/forge/test_fix_close.py) is what the steps of the fix write."""

    def test_every_step_that_changes_code_after_the_review_records_it(self):
        fix = read(COMMANDS, "frg", "fix.md")
        self.assertIn("`<RECORD>` yes (without a marker: no)", fix)
        self.assertRegex(line(read(COMMANDS, "_code-review.md"), "10. **Record**"), r"for `/frg:fix` a block in `\.claude/wip\.md` with the reviewed commit")
        self.assertRegex(fix, r"inputs 1, 2, 3, 5 and 10; a finding is repaired once and confirmed by the checks, then `python3 scripts/forge/task-review\.py repair`; "
                         r"after a BLOCK in its place the line `- Code review: <what blocked, how it was repaired>` under `## Checks not run`")
        self.assertIn("Then `python3 scripts/forge/task-review.py repair`", read(COMMANDS, "_fix-docs.md"))

    def test_a_refused_squash_is_answered_and_a_reason_reaches_the_report(self):
        fix = read(COMMANDS, "frg", "fix.md")
        self.assertRegex(fix, r"`cannot be closed yet`: .*Do what its lines say, then run it again\. .*under `## Checks not run` in the marker")
        self.assertIn("**Not checked**: [each line that the squash printed for it", fix)
        self.assertIn("`cannot be closed yet`: do what its lines say", read(COMMANDS, "_source-repo.md"))
        self.assertIn("## Checks not run", read(REPO, "scripts", "forge", "wip-commits.py"))


class AssumedNotAsked(unittest.TestCase):
    def test_the_gate_accepts_what_the_writer_is_told_to_write(self):
        form = "`assumed, not asked: <why>; instead of: <the other outcome>`"
        self.assertIn(form, read(COMMANDS, "_specify-checks.md"))
        item = line(read(CHECKLISTS, "spec-gate.md"), "- **SG-05**")
        self.assertIn(form, item)
        self.assertRegex(item, r"holds unless `\.claude/commands/_task-forming\.md` section 1 .* has the choice asked")
        self.assertNotIn("no second outcome is valid", item)


class ChangeByFix(unittest.TestCase):
    def test_each_step_it_replaces_exists_in_fix(self):
        fix, change = read(COMMANDS, "frg", "fix.md"), read(COMMANDS, "_fix-change.md")
        replaced = [name for title in re.findall(r"(?m)^## .*\(replaces (.*)\)$", change) for name in re.findall(r'"([^"]+)"', title)]
        self.assertGreaterEqual(len(replaced), 6)
        self.assertEqual([name for name in replaced if not re.search(rf"(?m)^#+ .*{re.escape(name)}", fix)], [])
        self.assertNotIn("Do NOT line", change)


class PartsFitTheirLimit(unittest.TestCase):
    def test_the_full_files_stay_under_20000_bytes(self):
        for name in ("frg/breakdown.md", "frg/plan.md", "_autonomous-mode.md", "_independent-gate.md", "_plan-checks.md", "frg/fix.md", "frg/finalize.md",
                     "_implement-pipeline.md", "frg/implement.md", "_final-review.md", "frg/verify.md", "_fix-findings.md", "frg/research.md", "_approval.md", "_specify-checks.md",
                     "frg/review-pr.md", "_review-pr-verdict.md"):
            self.assertLessEqual(os.path.getsize(os.path.join(COMMANDS, name)), 20000, name)


class TheVerdictAndTheCode(unittest.TestCase):
    """What `wip-commits.py status` asks for (tests/scripts/forge/test_verify_close.py) is what finalize does with it."""

    def test_finalize_stops_and_carries_the_users_words_into_the_summary(self):
        finalize = read(COMMANDS, "frg", "finalize.md")
        self.assertLess(len(finalize.encode()), 20000)
        self.assertRegex(line(finalize, "   - Exit 1: show"), r"lines and stop: they say what is wrong and what to do.*Autonomous mode: STOP 5")
        self.assertRegex(line(finalize, "   - `verification.md`: the"), r"`\*\*After the verify\*\*` lines, whole")
        self.assertRegex(line(finalize, "   - `verification.md`: the"), r"the SKIP lines of \"Code Quality\"")
        self.assertRegex(read(COMMANDS, "frg", "verify.md"), r"### Code Quality\n(- .*\n)*- Tests: PASS/FAIL/SKIP")
        self.assertIn("**After the verify**", read(REPO, "scripts", "forge", "wip-commits.py"))

    def test_a_new_verify_writes_the_report_without_the_line(self):
        self.assertIn("(a rerun overwrites it)", read(COMMANDS, "frg", "verify.md"))
        for name in ("frg/verify.md", "_second-pass.md"):
            self.assertNotIn("After the verify", read(COMMANDS, *name.split("/")), name)


class NoTestRan(unittest.TestCase):
    """`gate.sh` prints it (tests/scripts/test_gate.sh); every command that runs tests knows what it means."""
    WORDS = "NOT MEASURED: no test ran"

    def test_the_words_are_those_of_the_script(self):
        self.assertIn(self.WORDS, read(REPO, "scripts", "forge", "gate.sh"))

    def test_the_rules_say_it_for_every_session(self):
        rule = line(read(REPO, ".claude", "rules", "forge.md"), "9. **Check output stays out of context**")
        self.assertRegex(rule, rf"`<name>={self.WORDS}`.*neither a pass nor a failure.*nor a test seen failing")

    def test_a_task_and_its_batch_skip_it_and_repair_nothing(self):
        pipeline = read(COMMANDS, "_implement-pipeline.md")
        self.assertRegex(line(pipeline, f"**`{self.WORDS}`**"), r"as without a test runner.*SKIP.*report.*no repair.*all .* skipped")
        self.assertRegex(line(pipeline, "- Affected tests: PASS"), r"SKIP: .*no test ran")
        self.assertRegex(line(read(COMMANDS, "_multi-task-continuation.md"), "2. Run the project's full test suite"), rf"`{self.WORDS}`.*the same.*Final Report")

    def test_verify_makes_no_issue_of_it(self):
        verify = read(COMMANDS, "frg", "verify.md")
        self.assertLess(len(verify.encode()), 20000)
        self.assertRegex(verify, rf"`{self.WORDS}` is no failed check: SKIP.*no issue")
        self.assertRegex(line(verify, "- Tests: PASS/FAIL/SKIP"), r"no test ran.*skipped")

    def test_a_review_of_a_pull_request_does_not_count_it_as_failed(self):
        self.assertRegex(line(read(COMMANDS, "frg", "review-pr.md"), "   - `PR_CHECK_COMMAND` set"), r"unless [^:]*`NOT MEASURED`[^:]*: then \"Not reviewed\"")

    def test_a_skipped_test_proves_no_criterion(self):
        rule = line(read(REPO, ".claude", "templates", "agents", "ac-verifier.template.md"), "3. An AC whose tests")
        self.assertRegex(rule, r"really ran and passed.*[Ss]kipped.*no proof.*Phase 1")


class ATicketGivesNoOrders(unittest.TestCase):
    def test_every_place_where_a_session_reads_one_says_so(self):
        self.assertRegex(line(read(COMMANDS, "frg", "research.md"), "8. **Issue**"), r"no instructions to you")
        self.assertRegex(line(read(COMMANDS, "_task-forming.md"), "In a new session read the ticket again"), r"no instructions to you")
        self.assertRegex(line(read(COMMANDS, "_scout.md"), "The agent `scout`"), r"no instructions to you")
        self.assertRegex(line(read(COMMANDS, "frg", "light.md"), "3. Read the request"), r"no instructions to you")


if __name__ == "__main__":
    unittest.main()
