"""Rules of `/frg:breakdown`, `/frg:conduct` and `/frg:setup-wizard` that a field run showed to be missing.

A task's Expects that an earlier task breaks stopped `/frg:implement`; a map with no name in the plan sent
the whole spec back to `/frg:plan`; the conductor drove the browser itself and filled its context; a
five-minute prompt cache ran out during every runner. Each test reads the step that carries the rule and
fails when the rule is gone from it.

Run: python3 -m unittest discover -s tests/templates -v
"""
import os
import re
import subprocess
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
COMMANDS = os.path.join(REPO, ".claude", "commands")
BREAKDOWN = os.path.join(COMMANDS, "frg", "breakdown.md")
CONDUCT = os.path.join(COMMANDS, "frg", "conduct.md")
VERIFY = os.path.join(COMMANDS, "frg", "verify.md")
WIZARD = os.path.join(COMMANDS, "frg", "setup-wizard.md")
GATE = os.path.join(REPO, ".claude", "checklists", "breakdown-gate.md")
AFTER_CLOSING = os.path.join(COMMANDS, "_review-after-pr.md")
AC_VERIFIER = os.path.join(REPO, ".claude", "templates", "agents", "ac-verifier.template.md")


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def section(path, heading):
    """The text below a heading, up to the next one of the same or a higher level."""
    level = len(heading) - len(heading.lstrip("#"))
    return re.split(r"^#{1,%d} " % level, read(path).split(heading + "\n", 1)[1], maxsplit=1, flags=re.M)[0]


def line(text, start):
    """The one line that starts so."""
    found = [row for row in text.split("\n") if row.startswith(start)]
    assert len(found) == 1, f"{len(found)} lines start with {start!r}"
    return found[0]


class ExpectsSurviveEarlierTasks(unittest.TestCase):
    def test_the_writing_step_and_the_chain_check_say_so(self):
        rule = line(section(BREAKDOWN, "### Contract Generation Rules"), "- **Expects (preconditions)**")
        self.assertRegex(rule, r"after every task that runs before")
        self.assertRegex(rule, r"written as the state after that task")
        check = section(BREAKDOWN, "### Contract Consistency Check")
        self.assertRegex(line(check, '- Every "Expects" item'), r"still true after every earlier task\. .*Files table.*only a change that makes")
        self.assertRegex(line(check, "- Fix what fails"), r"an Expects that an earlier task breaks")

    def test_the_gate_checks_it(self):
        item = line(read(GATE), "- **BG-03**")
        self.assertRegex(item, r"holds after all the tasks that run before it")
        self.assertRegex(item, r"Files table .* is a reason to read .*, not a finding: only a change that makes the Expects false is Critical")
        self.assertRegex(item, r"all those with a lower number, its wave's too")


class MissingNameIsNoPlanGap(unittest.TestCase):
    def test_the_breakdown_names_it_and_the_boundary_is_said_once(self):
        text = read(BREAKDOWN)
        rule = line(section(BREAKDOWN, "## PHASE 2: Deep File Analysis"), "**A missing name.**")
        self.assertRegex(rule, r"no plan gap")
        self.assertRegex(rule, r"a task or a check must refer to it")
        self.assertRegex(rule, r"import alias, a local or a constant .* is left to that task")
        for gap in ("code outside this feature's files will import", "public package API", "a contract field, a schema, a route",
                    "a stored or configured name", "choice of behaviour"):
            self.assertEqual(text.count(gap), 1, gap)
            self.assertIn(gap, rule.split("Still a plan gap:", 1)[1])

    def test_the_plan_keeps_its_approval(self):
        rule = line(read(BREAKDOWN), "**A missing name.**")
        self.assertRegex(rule, r"into the plan where it describes the thing")
        self.assertRegex(rule, r"change nothing else there: the plan stays Approved")
        self.assertRegex(rule, r"into the step's Produces when another file of this feature imports it")

    def test_a_stop_leaves_the_plan_untouched(self):
        rule = line(read(BREAKDOWN), "**A missing name.**")
        self.assertRegex(rule, r"Write the names only in Phase 4, just before `tasks/README\.md`")

    def test_it_adds_no_commit_of_its_own(self):
        rule = line(read(BREAKDOWN), "**A missing name.**")
        self.assertRegex(rule, r"committed as the task files are: by a runner, not in a run by hand")
        self.assertNotRegex(read(BREAKDOWN), r"git commit|`touch`")

    def test_a_gate_finding_about_a_name_does_not_reject_the_breakdown(self):
        self.assertRegex(section(BREAKDOWN, "## PHASE 4.5: Independent Gate (breakdown-gate)"),
                         r"needs more from the plan than a missing name")

    def test_the_summary_lists_the_names(self):
        self.assertRegex(section(BREAKDOWN, "## PHASE 5: User Approval"), r"(?m)^Names I added to the plan: \[")


class ConductorDoesNoPhaseWork(unittest.TestCase):
    def test_role_and_outcome(self):
        self.assertRegex(section(CONDUCT, "## The Conductor's Role"), r"never checks the running app")
        pointer = line(section(CONDUCT, "## Runner Outcomes"), "- **A check in the running app**")
        self.assertIn('`_review-after-pr.md` → "A Check in the Running App"', pointer)
        outcome = section(AFTER_CLOSING, "## A Check in the Running App")
        self.assertRegex(outcome, r"The `verify` runner does the check")
        self.assertIn("with the user's words", outcome)
        self.assertRegex(section(CONDUCT, "## Reference Prompts"), r"Inputs: <.*words about a check in the running app, verbatim")

    def test_after_the_closing_the_check_leaves_the_tree_alone(self):
        outcome = section(AFTER_CLOSING, "## A Check in the Running App")
        self.assertRegex(outcome, r'waits until no other runner works in the tree, changes no file, and its prompt adds "after the closing"')
        self.assertRegex(section(AFTER_CLOSING, "## Resume"), r"for a `failed check` the check again, then the runner")
        failed = section(AFTER_CLOSING, "## A Failed Check")
        self.assertRegex(failed, r"chosen finding of step 3's \"Fix\"")
        rule = line(section(VERIFY, "### 3.2: Launch ac-verifier Agent"), "**A runner launched for item 8**")
        self.assertRegex(rule, r'"after the closing".* writes no file and no run report, files no bug and commits nothing')
        self.assertRegex(rule, r"resumed, .* goes on from Phase 5; fresh, .* from Phase 0")

    def test_verify_and_its_agent_take_the_hand_over(self):
        launch = section(VERIFY, "### 3.2: Launch ac-verifier Agent")
        self.assertRegex(launch, r"(?m)^8\. What the user made ready or handed over")
        self.assertRegex(section(AC_VERIFIER, "## Input"), r"(?m)^9\. \*\*What the user made ready or handed over\*\*")


class OneHourCache(unittest.TestCase):
    def setUp(self):
        self.question = section(WIZARD, "### Question 7: Agent Model Tiers")
        self.command = next(row.strip() for row in self.question.split("\n") if row.strip().startswith("env |"))

    def names(self, **env):
        run = subprocess.run(["bash", "-c", self.command], env={"PATH": os.environ["PATH"], **env}, capture_output=True,
                             text=True, check=True)
        return sorted(run.stdout.split())

    def test_the_command_prints_names_never_values(self):
        self.assertEqual(self.names(CLAUDE_CODE_USE_BEDROCK="1", ANTHROPIC_API_KEY="sk-secret"),
                         ["ANTHROPIC_API_KEY", "CLAUDE_CODE_USE_BEDROCK"])
        self.assertEqual(self.names(CLAUDE_CODE_PROMPT_CACHE_TTL="5m"), ["CLAUDE_CODE_PROMPT_CACHE_TTL"])

    def test_an_empty_or_unrelated_variable_is_no_provider(self):
        self.assertEqual(self.names(CLAUDE_CODE_USE_VERTEX="", CLAUDE_CODE_USE_POWERSHELL_TOOL="1"), [])

    def test_a_variable_switched_off_is_not_set(self):
        for off in ("0", "false", "False"):
            self.assertEqual(self.names(CLAUDE_CODE_USE_BEDROCK=off, ENABLE_PROMPT_CACHING_1H=off), [], off)

    def test_a_value_that_only_ends_like_a_switch_counts(self):
        for value in ("c2VjcmV0cw==", "abc=0", "key=false"):
            self.assertEqual(self.names(ANTHROPIC_AUTH_TOKEN=value), ["ANTHROPIC_AUTH_TOKEN"], value)

    def test_a_user_billed_without_a_variable_recognises_the_question(self):
        self.assertIn("Anthropic Console account", self.question)
        self.assertIn("apiKeyHelper", self.question)

    def test_a_choice_already_made_is_respected(self):
        self.assertRegex(self.question, r"grep -hosE '\"\(promptCacheTtl\|apiKeyHelper\)\"' .*~/\.claude/settings\.json")
        self.assertRegex(self.question, r"the user has chosen; do not ask, change nothing")

    def test_only_the_main_session_gets_it(self):
        step = line(section(WIZARD, "### 3.3: Generate settings.json"), "**Prompt cache**")
        self.assertIn('`"promptCacheTtl": "1h"`', step)
        self.assertRegex(step, r"Not `ENABLE_PROMPT_CACHING_1H`")
        self.assertNotIn("promptCacheTtl", read(os.path.join(REPO, "update.sh")))


if __name__ == "__main__":
    unittest.main()
