"""Rules of the 1.81.0 release: work that was repeated after the build runs once, and nothing is checked less for it.

Before it one run per finding, a full review after every small fix and long checks started in a full context
were a large part of a feature's cost. Each test reads the step that carries a rule and fails when the rule is gone.

Run: python3 -m unittest discover -s tests/templates -v
"""
import os
import re
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
COMMANDS = os.path.join(REPO, ".claude", "commands")


def read(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as handle:
        return handle.read()


def command(name):
    return read(COMMANDS, name)


def section(name, heading):
    """The text below a heading, up to the next one of the same or a higher level."""
    level = len(heading) - len(heading.lstrip("#"))
    return re.split(r"^#{1,%d} " % level, command(name).split(heading + "\n", 1)[1], maxsplit=1, flags=re.M)[0]


def line(text, start):
    """The one line that starts so."""
    found = [row for row in text.split("\n") if row.startswith(start)]
    assert len(found) == 1, f"{len(found)} lines start with {start!r}"
    return found[0]


def parts():
    names = [name for name in os.listdir(COMMANDS) if name.startswith("_")]
    return names + ["frg/" + name for name in os.listdir(os.path.join(COMMANDS, "frg"))]


class SeveralFindingsOneRun(unittest.TestCase):
    def test_fix_sends_several_findings_to_the_part(self):
        self.assertIn("read `.claude/commands/_fix-findings.md` now", line(section("frg/fix.md", "### 1.0: Input Detection"), "**Several findings.**"))

    def test_each_finding_has_a_diagnosis_and_an_outcome(self):
        text = section("_fix-findings.md", "## Outcomes")
        for outcome in ("fixed", "not true", "not fixed", "ask", "not started"):
            self.assertRegex(text, rf"(?m)^- `<id>: {outcome}")
        self.assertRegex(text, r"one finding never stops the others")
        self.assertRegex(section("_fix-findings.md", '## Diagnoses (adds to "Load Context", "Scope Check" and Phase 2)'),
                         r"the evidence rule of 2\.4 holds for each finding by itself")

    def test_a_false_finding_needs_the_code_and_a_second_reader(self):
        self.assertRegex(command("_fix-findings.md"), r"Never because the spec asks for the behaviour or a test expects it")
        self.assertRegex(line(command("_fix-findings.md"), "- A `not true` finding"), r"has it checked by an agent that did not work on it")
        self.assertRegex(command("frg/verify.md"), r"as an open claim .*never decide it yourself")

    def test_different_behaviour_is_fixed_in_the_same_run(self):
        rule = line(command("_fix-findings.md"), "**Different behaviour**")
        self.assertRegex(rule, r"Read `_fix-change\.md` once.*already settles is not asked")

    def test_an_answer_of_the_user_is_the_after_of_one_bug_file_too(self):
        rule = line(command("_fix-change.md"), "- **Now and After**: state Now")
        for sign in ("The user's answer is the approved After", "a bug file's Evidence names the `Q-N`", "Autonomous mode, a single bug file", "`blockers: ask <bug file>:"):
            self.assertIn(sign, rule)

    def test_a_report_without_ids_still_owns_its_marker(self):
        self.assertRegex(section("_fix-findings.md", "## Resuming (`_recovery.md` 0.4)"), r"when its `Report:` is that report")
        self.assertIn("a report without ids: the marker's `Report:` is that report", command("_recovery.md"))

    def test_records_alone_get_a_docs_commit(self):
        self.assertRegex(command("_fix-findings.md"), r"all taken back squashes too, with `docs\(\[area\]\).*none when nothing changed")

    def test_a_review_without_a_marker_writes_none(self):
        self.assertIn("no `.claude/wip.md` is made for it", command("_code-review.md"))

    def test_a_further_run_takes_the_open_findings(self):
        self.assertRegex(line(command("_fix-findings.md"), "- **The Fix now line**"), r"take off each id that is `fixed` or `not true`, also one that a bug file names")

    def test_checks_review_and_test_assessment_run_once(self):
        self.assertRegex(command("_fix-findings.md"), r"Phases 5 \(Verify\), 6 \(Code Review\), 7 \(Test Assessment\) and 7\.5 run once, over the combined change")

    def test_a_resumed_run_knows_what_is_done(self):
        self.assertIn("State: pending", command("_fix-findings.md"))
        self.assertRegex(section("_fix-findings.md", "## Resuming (`_recovery.md` 0.4)"), r"never launch its agent again")
        self.assertIn("_fix-findings.md", command("_recovery.md"))

    def test_every_caller_starts_one_runner(self):
        outcomes = section("frg/conduct.md", "## Runner Outcomes")
        self.assertRegex(line(outcomes, "- **A fix round**"), r"\*\*one\*\* `fix` runner gets them all.*`not started` ones go to the next runner of the same round")
        self.assertRegex(line(outcomes, "- **`/frg:verify` files bugs**"), r"all its bug files")
        self.assertRegex(command("_review-after-pr.md"), r"\*\*Fix\*\*: one `fix` runner for all the chosen findings")
        for name in parts():
            self.assertNotRegex(command(name), r"one `fix` (runner )?per (finding|bug|chosen)", name)


class SecondPass(unittest.TestCase):
    def test_both_commands_read_it_and_note_the_code_they_saw(self):
        for name, field, report in (("_final-review.md", "Reviewed", "_review-report.md"), ("frg/verify.md", "Verified", "frg/verify.md")):
            self.assertRegex(command(name), r"exists, read `\.claude/commands/_second-pass\.md` now", name)
            self.assertIn("code-state.py mark --base <base>", command(name), name)
            self.assertRegex(command(report), rf"(?m)^\*\*{field}\*\*: \[the line of", name)

    def test_when_everything_is_looked_at_again(self):
        text = section("_second-pass.md", "## What Changed")
        for cause in ("a public contract", "what is stored", "who has access", "a rebase that changed the reviewed code", "when you are not sure"):
            self.assertIn(cause, text)

    def test_the_scripts_still_see_the_whole_change(self):
        self.assertRegex(section("_second-pass.md", "## Review"), r"\*\*Phases 4\.5–4\.7\*\* run on the whole change")

    def test_unchanged_code_still_gets_the_scripts_and_no_second_judgement(self):
        rule = line(section("_second-pass.md", "## Review"), "3. **Phases 4.5–4.7**")
        self.assertRegex(rule, r"With `same`, the scripts of 4\.6 and `comment-claims\.py` run, and the agents of 4\.5 and 4\.7 are not launched again, except for their open claims \(step 2\) and for what did not run then")
        rule = line(command("frg/verify.md"), "  4. **Adoption, Structural Check")
        self.assertRegex(rule, r"re-run the four commands of 4\.6 .*also with `same`.*Their result now counts")
        self.assertNotIn("unless it is `same`", rule)
        self.assertRegex(rule, r"key is unset or `not checked` decides nothing: the report's findings of that step stand")

    def test_a_criterion_proven_by_a_command_is_checked_again(self):
        self.assertIn("those whose evidence is a command (a search, a count: it runs again)", line(section("_second-pass.md", "## Verify"), "2. **Criteria**"))

    def test_the_test_assessor_judges_only_the_touched_criteria(self):
        self.assertRegex(section("_second-pass.md", "## Review"), r"judges only the criteria that the fixes touch .*every test file of those criteria")

    def test_what_did_not_run_runs_now(self):
        self.assertRegex(command("_second-pass.md"), r"\*\*What did not run then runs now\*\*.*also with `same`")

    def test_a_carried_row_says_so(self):
        self.assertIn("carried over from <date>", section("_second-pass.md", "## Verify"))


class OpenClaims(unittest.TestCase):
    def test_an_agent_decides_them_in_both_kinds_of_pass_and_is_told_nothing(self):
        rule = line(command("_final-review.md"), "**Open claims**")
        for sign in ("never by you", "a full review: every Critical, High, Medium and Warning", "a second pass: `_second-pass.md` names them",
                     "`<id>: confirmed`", "not that a claim was fixed, refused or disputed, nor by whom", "a claim without an answer stays open"):
            self.assertIn(sign, rule)
        self.assertIn("and its **open claims**", command("_final-review.md"))
        self.assertRegex(line(command("_second-pass.md"), "2. **Open claims**"), r"those that `reviews/accepted\.md` names.*also when it has nothing else")


class WhoRunsWhichTests(unittest.TestCase):
    def test_every_writing_agents_prompt_names_the_command(self):
        rule = line(command("_implement-pipeline.md"), "8. Tests:")
        for sign in ("Run only this command: `[the test command of", "once, after your last edit", "to see a new test fail (\"Proof\")", "Never the full suite", 'or no test runner: "none"', "the failing test files that its error output names"):
            self.assertIn(sign, rule)
        for name in ("frg/fix.md", "frg/implement.md"):
            self.assertRegex(command(name), r"rules 2–\d+, pasted verbatim", name)
        self.assertRegex(command("_implement-pipeline.md"), r'repair agent\*\*: .*"Implementer Rules" 5 and 8')
        self.assertRegex(command("_code-review.md"), r'"Implementer Rules" 2–\d+')
        self.assertRegex(section("frg/fix.md", "## PHASE 7: Test Assessment"), r'"Implementer Rules" 8 with its command')

    def test_reviewers_run_no_suite(self):
        self.assertRegex(command("_code-review.md"), r"Run no tests, type check, lint or build: they passed on this code: \[the result lines")
        self.assertRegex(command("_final-review.md"), r"Run no test suite, type check, lint or build")
        self.assertRegex(section("_final-review.md", "## PHASE 4: Test Assessment"), r"run that one test file with .*never the full suite, never a coverage run")


class FixesAfterAPullRequest(unittest.TestCase):
    def test_a_second_review_reads_only_the_fixes(self):
        text = section("_review-after-pr.md", "## Another Review")
        first = command("_review-after-pr.md").split("## Another Review")[0]
        for sign in ("rm -f \"<report folder>/<feature>-fixes.txt\"", "written before the first fix, `<from>` being the commit HEAD is at then", "`mkdir -p \"<report folder>\"`, `git log -1", "sort -u -o"):
            self.assertIn(sign, first)
        for sign in ("`<from>` the commit before the first fix", "Never the branch", "Only this range is under review", "a public contract, what is stored or who has access", "Never offer a third review"):
            self.assertIn(sign, text)

    def test_the_review_comes_before_the_push_and_never_twice(self):
        text = command("_review-after-pr.md").split("## 1. Prepare")[0]
        for sign in ("`REVIEW_BEFORE_PUSH` is not `off` (missing = `on`), in every setup", "before one opens unasked",
                     "Only with `REVIEW_BEFORE_PUSH` `off` and `REVIEW_PR_AFTER_OPEN` `on` (missing = `off`)", "Never both for one feature", "written as `off` while `REVIEW_BEFORE_PUSH` is not: no review"):
            self.assertIn(sign, text)
        self.assertIn("Asked with `PR_APPROVAL` `auto` too", command("_review-after-pr.md"))
        merge = section("frg/conduct.md", "## Merge")
        self.assertLess(merge.index("**Independent review**: after the closing runner"), merge.index("`PR_APPROVAL` `auto`"))
        self.assertIn("each finding of that review fixed or left by the user: do not ask", merge)
        self.assertNotIn('"REVIEW_PR_AFTER_OPEN"', command("frg/setup-wizard.md"))

    def test_fixes_go_into_the_same_pull_request_when_it_is_squashed(self):
        text = section("_autonomous-mode.md", "## Pull Requests")
        same = text[text.index("**In the same pull request** when `gh repo view"):text.index("**In a new one** otherwise")]
        steps = ("git fetch", "squash workspace --feature specs/<directory> --base <PUSH_REMOTE>/<branch> --again", "git merge -q --no-edit <PUSH_REMOTE>/<DEFAULT_BRANCH>",
                 "git merge --abort", "The checks `/frg:verify` ran", "git show <PUSH_REMOTE>/<branch>:<the body path>", "`git push <PUSH_REMOTE> <branch>`", "gh pr edit <n> --body-file", "leave it and give them the changed lines")
        places = [text.index(step) for step in steps]
        self.assertEqual(places, sorted(places))
        self.assertIn(steps[-1], same)
        green = line(command("frg/conduct.md"), "- From **pr-open** on")
        self.assertRegex(green, r"`BEHIND` or `DIRTY` .*only on the user's word.*`UNKNOWN`: ask `gh` once more")
        self.assertIn("never force-pushed", text)
        self.assertNotIn("gets no new commit", text)


class RulesInNoDocument(unittest.TestCase):
    def test_a_runner_hands_them_to_the_conductor(self):
        self.assertIn("each rule left in no document (the rule, its document) goes under `## For the register`", command("_autonomous-mode.md"))
        self.assertIn("a runner's Phase 2", line(command("frg/finalize.md"), "**Open items**: collect"))
        self.assertIn("One added after the closing: tell the user at once", line(command("frg/conduct.md"), "- **Open items** (`## For the register`"))


class RepetitionInTests(unittest.TestCase):
    def test_every_place_that_rates_a_copy_says_warning(self):
        for name, sign in (("commands/_code-review.md", "at most a Warning"), ("commands/_final-review.md", "test files are a **Warning**"),
                           ("checklists/test-lens.md", "is a Warning from its second occurrence"),
                           ("checklists/task-review.md", "all the copies lie in test files (a Warning, unless"), ("commands/_plan-checks.md", "all copies in test files: a Warning"),
                           ("commands/_independent-gate.md", "all copies in test files: a Warning"), ("templates/constitution.template.md", "Inside test files a copy that is left is a Warning"),
                           ("templates/agents/code-reviewer.template.md", "is a **warning**, unless")):
            self.assertIn(sign, read(REPO, ".claude", name), name)

    def test_a_stricter_rule_of_the_project_wins(self):
        for name in ("commands/_code-review.md", "commands/_final-review.md", "commands/_plan-checks.md", "commands/_independent-gate.md",
                     "checklists/test-lens.md", "checklists/task-review.md", "templates/agents/code-reviewer.template.md"):
            self.assertRegex(read(REPO, ".claude", name), r"unless a project rule (\(constitution or a checklist item\) )?that names test code is stricter.{1,3}the general extraction rule does not count", name)

    def test_no_grown_baseline_is_left_unreported(self):
        rule = line(command("frg/finalize.md"), "**Baselines**")
        for sign in ("as repetition in test files, write the new count", "that one shared helper would take out, as its finding says, is an open item too", "Other growth it lists keeps its baseline and is an open item"):
            self.assertIn(sign, rule)
        self.assertIn("with whether one shared helper takes it out", command("_final-review.md"))
        self.assertIn("made a ratchet grow and one shared helper takes it out", line(command("_review-report.md"), "- **Fix now**"))

    def test_it_starts_no_repair_and_takes_no_fix_back(self):
        self.assertIn("never starts a repair on its own", line(command("_code-review.md"), "**Repetition in test files**"))
        self.assertIn("repetition in test files takes a fix back only when", command("_fix-findings.md"))

    def test_the_re_review_records_what_it_may_block_on(self):
        text = command("_code-review.md")
        rule = line(text, "**The verdict** comes from")
        for sign in ("In the first review every Critical blocks", "about behaviour or security", "a constitution violation", "a copy in product code", "a hand-written type",
                     "only test that cannot fail", "In neither does a Critical that a script decides"):
            self.assertIn(sign, rule)
        self.assertIn('the verdict by the rule: [the paragraph "The verdict" below', line(text, "10. **Record**"))
        self.assertNotIn("any Critical → BLOCK", text)
        self.assertRegex(text, r"\*\*script's Critical\*\* is always repaired.*confirmed by running the script again")

    def test_there_is_one_re_review_and_a_person_decides_after_it(self):
        text = command("_code-review.md")
        for sign in ("There is no second one", "every test file added or changed since that commit", '"The verdict" in its prompt'):
            self.assertIn(sign, line(text, "  - **Critical**: when the repair agent is done"))
        self.assertRegex(line(text, "  - **Still open**"), r"a person's to decide: STOP.*autonomous mode: STOP 6")

    def test_a_crash_before_the_re_review_does_not_skip_it(self):
        self.assertIn("write `Re-review pending: since", command("_code-review.md"))
        self.assertIn("write `Re-review pending: since", section("frg/fix.md", "## PHASE 7: Test Assessment"))
        self.assertRegex(line(command("_recovery.md"), "- **A `Re-review pending:"), r"whatever the phase.*nothing later runs before it")

    def test_the_part_is_read_again_after_a_compaction(self):
        for name in ("frg/fix.md", "frg/implement.md"):
            self.assertRegex(command(name), r"After a compaction, read again before the next step: `_implement-pipeline\.md`, `_code-review\.md`", name)


class OlderCode(unittest.TestCase):
    def test_git_decides_whose_code_it_is(self):
        text = section("_review-report.md", "## Whose Code")
        for sign in ("git blame -s -L <from>,<to> ^<base> -- <file>", "`00000000` is an uncommitted line", "shows as removed causes the finding", "In doubt it is the feature's", "makes it reachable, makes it worse, or relies on it for a criterion",
                     "never on **Fix now** or **Ask**", "security and data first", "only when the user names it"):
            self.assertIn(sign, text)
        self.assertIn("\n## In older code\n", command("_review-report.md"))

    def test_it_changes_no_verdict_and_reaches_the_user(self):
        self.assertIn("never changes the verdict", line(command("frg/verify.md"), "**Older code**"))
        self.assertIn('"Whose Code"', command("_serious-defect.md"))
        self.assertIn("**In older code** (blocks nothing)", command("frg/review.md"))
        for name in parts():
            self.assertNotIn("code outside the change", command(name), name)
        self.assertIn("defects in older code first, security and data", command("frg/finalize.md"))
        self.assertRegex(command("_autonomous-mode.md"), r"`follow-ups` holds .*defects in older code")


class SeriousWarnings(unittest.TestCase):
    def test_they_are_fixed_in_the_round_and_hold_nothing(self):
        now = line(command("_review-report.md"), "- **Fix now**")
        for kind in ("every Critical", "Medium security", "behaviour the user sees", "about data", "no test would fail for", "false sentence"):
            self.assertIn(kind, now)
        rule = line(section("frg/conduct.md", "## Runner Outcomes"), "- **`/frg:review` findings**")
        self.assertRegex(rule, r"Warnings and security Mediums get the first round only.*never holds the spec nor counts toward STOP 6")


class Checks(unittest.TestCase):
    def test_one_rule_says_when_a_check_is_not_repeated(self):
        rule = line(command("_implement-pipeline.md"), "**Not twice in a row**")
        for sign in ("in this session", "no edit, no agent that may write", "In doubt, run it", "A new session, runner or phase always runs its checks", "must be seen failing"):
            self.assertIn(sign, rule)
        self.assertIn('"Not twice in a row"', section("_multi-task-continuation.md", "## Batch Gate"))
        self.assertIn("The full set runs every time", section("frg/verify.md", "## PHASE 0: Long Checks First"))

    def test_agents_leave_the_full_suite_to_the_command(self):
        rule = line(read(REPO, ".claude", "rules", "forge.md"), "- **An agent** runs the tests")
        for sign in ("for what it changed, once, after its last edit", "full suite is the command's", "sees a new test fail first", "a repair, a flaky failure"):
            self.assertIn(sign, rule)

    def test_verify_runs_the_long_checks_before_it_reads(self):
        text = command("frg/verify.md")
        self.assertLess(text.index("## PHASE 0: Long Checks First"), text.index("## PHASE 1: Load Context"))
        self.assertRegex(section("frg/verify.md", "## PHASE 0: Long Checks First"), r"before you read anything else.*(?s:.)*in \*\*one\*\* call")


class DocumentationOnce(unittest.TestCase):
    def test_a_fix_before_the_closing_leaves_it_to_finalize(self):
        self.assertRegex(section("frg/fix.md", "## PHASE 7.5: Documentation Update"), r"Skip this phase when a later `/frg:finalize` of this branch documents the fix: .*no `summary\.md`")
        self.assertNotIn("A change spec skips this phase", command("frg/finalize.md"))


class BreakdownScript(unittest.TestCase):
    def test_the_breakdown_runs_it_and_the_reviewer_gets_it(self):
        self.assertIn("check-breakdown.py specs/", section("frg/breakdown.md", "## PHASE 4: Save the Breakdown"))
        self.assertIn("gates/breakdown-check.txt", line(command("_independent-gate.md"), "| breakdown-gate |"))
        self.assertRegex(command("_independent-gate.md"), r'decide each "cannot tell" line')


class UnreadOutputs(unittest.TestCase):
    def test_nobody_writes_them(self):
        for name in parts():
            text = command(name)
            for sign in ("spec-hash.txt", "decisions logged:", "duration: <", "`binding:", "completion summary", "Documentation Impact"):
                self.assertNotIn(sign, text, name)


class SeriousDefect(unittest.TestCase):
    def test_it_is_asked_and_only_the_user_closes_it(self):
        text = command("_serious-defect.md")
        for kind in ("data is lost", "wrong state", "a dead end"):
            self.assertIn(kind, text)
        self.assertIn("Nothing smaller is asked", text)
        self.assertRegex(text, r"chose exactly this consequence")
        self.assertRegex(line(text, "**Autonomous mode**"), r"never answered from the sources and never closed")

    def test_one_place_records_the_answer(self):
        self.assertRegex(command("_serious-defect.md"), r"\*\*Recorded once, before anything else happens\*\*")
        self.assertIn('`Record first (_serious-defect.md → "The Answer"): <id>: <question>', command("frg/conduct.md"))

    def test_an_answer_alone_opens_no_new_pull_request(self):
        rule = line(command("_serious-defect.md"), "- **With the pull request open and nothing else to update**")
        for sign in ("no push, no new pull request", "gh pr edit <N> --body-file", "The body is then the lasting record", "goes along with the next update"):
            self.assertIn(sign, rule)
        self.assertIn("updates nothing", command("_review-after-pr.md"))

    def test_verify_waits_for_the_answer(self):
        self.assertIn("once every question of Phase 3.5 is answered", command("frg/verify.md"))
        self.assertIn("open serious defects", section("_intent-check.md", "## Handling the Result"))

    def test_every_step_that_closes_a_finding_reads_it(self):
        for name in ("_review-report.md", "frg/verify.md", "frg/fix.md", "_fix-findings.md", "_code-review.md"):
            self.assertIn("_serious-defect.md", command(name), name)
        self.assertIn("### Known and left", command("frg/finalize.md"))


class CrashMarker(unittest.TestCase):
    def test_it_is_deleted_by_a_command_of_its_own(self):
        self.assertRegex(line(command("_implement-pipeline.md"), "3. **Crash safety**"), r"`rm \.claude/wip\.md`, always a command of its own")
        for name in parts():
            self.assertNotRegex(command(name), r"(rm (-f )?\.claude/wip\.md[^`\n]*(&&|;)|(&&|;) *rm (-f )?\.claude/wip\.md)", name)
            self.assertNotRegex(command(name), r"(?m)^\W*Delete `\.claude/wip\.md`", name)


if __name__ == "__main__":
    unittest.main()
