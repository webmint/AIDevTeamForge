"""The light path: the sentences on which safety and the flow rest (stdlib unittest; Python 3.9+).

Run: python3 tests/templates/test_light.py
"""
import glob
import importlib.util
import os
import re
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
COMMANDS = os.path.join(REPO, ".claude", "commands")


def read(*parts):
    with open(os.path.join(REPO, *parts), encoding="utf-8") as handle:
        return handle.read()


def section(text, title):
    return text.split(f"\n## {title}\n", 1)[1].split("\n## ", 1)[0]


LIGHT = read(".claude", "commands", "frg", "light.md")
PLAN = read(".claude", "commands", "_light-plan.md")
DOOR = read(".claude", "commands", "_door.md")


class TheCommand(unittest.TestCase):
    def test_it_comes_back_whole_after_a_compaction_and_the_session_may_start_it(self):
        """The first 5,000 tokens of an invoked command return (code.claude.com/docs/en/skills, "Skill content lifecycle")."""
        self.assertLess(len(LIGHT.encode()), 15000)
        self.assertNotIn("disable-model-invocation", LIGHT.split("---", 2)[1])

    def test_no_code_before_the_yes(self):
        plan, build = section(LIGHT, "Step 3: Plan"), section(LIGHT, "Step 4: Build")
        self.assertIn("**HARD GATE**: no code before the user's yes", plan)
        self.assertIn("every assumption as a numbered list", plan)
        self.assertNotIn("HARD GATE", build)

    def test_the_rule_documents_need_a_yes_of_their_own(self):
        rule = next(line for line in LIGHT.splitlines() if line.startswith("- **`constitution.md`, `CLAUDE.md`"))
        self.assertRegex(rule, r"only after the user's yes to the exact new words.*approval of the plan is not that yes")

    def test_the_size_is_counted_before_the_first_question_and_again(self):
        self.assertIn('"Offer to divide": how to divide is the first question', section(LIGHT, "Step 1: Read and Count"))
        self.assertLess(LIGHT.index("## The Size"), LIGHT.index("## Step 2: Ask"))
        plan = section(LIGHT, "Step 3: Plan")
        self.assertLess(plan.index('Judge the size again ("The Size")'), plan.index("HARD GATE"))
        size = section(LIGHT, "The Size")
        self.assertRegex(size, r"the first one has passed the same questions")
        self.assertRegex(size, r"\*\*Scope\*\* with the reason and is not asked again")
        self.assertIn("The full path is no answer to size", size)

    def test_the_size_is_answered_with_evidence_that_the_reviewers_check(self):
        size = section(LIGHT, "The Size")
        self.assertRegex(size, r"every question below with yes or no and its evidence.*An answer without evidence does not count")
        questions = size.split("### The Questions\n", 1)[1].split("\n### The Rule\n", 1)
        self.assertRegex(questions[0], r"(?m)^1\. .+\?")
        for conclusion in ("**offer to divide**", "**one piece**"):
            self.assertIn(conclusion, questions[1].split("\n### ", 1)[0])
        self.assertRegex(PLAN, r"<yes \| no> \u2014 <evidence")
        self.assertRegex(section(PLAN, "The Check"), r"(?m)^10\. The size: .*its evidence is true.*the conclusion follows")

    def test_two_readers_check_the_plan_and_both_are_asked_what_no_run_shows(self):
        self.assertRegex(section(LIGHT, "Step 3: Plan"), r"Launch `spec-reviewer` .* and `security-reviewer` in one message")
        check = section(PLAN, "The Check")
        self.assertRegex(check, r"(?m)^8\. After delivery, does the correct result depend on something that no run in this working copy can show\?")
        self.assertIn("The `security-reviewer` answers 8 and 9 first", check)

    def test_the_final_review_is_whole_and_changes_after_it_are_checked(self):
        review = section(LIGHT, "Step 5: The Final Review")
        self.assertRegex(review, r"Read `\.claude/commands/_final-review\.md` and run it whole.*for every task, also a small one")
        after = review.split("**After every change from here on**", 1)[1]
        for sign in ("in the running application", "each write and each wait that it touches", "run the final review once more"):
            self.assertIn(sign, after)

    def test_the_report_leaves_nothing_out(self):
        report = section(LIGHT, "Step 6: Close and Report")
        for sign in ("every finding of the final review and what became of it", "every departure", "**Not checked**", "not from memory"):
            self.assertIn(sign, report)

    def test_the_state_stands_in_the_file(self):
        rules = section(LIGHT, "What Holds to the End")
        self.assertRegex(rules, r"\*\*Next\*\* line names the step to do")
        self.assertRegex(rules, r"\*\*Going on\*\*, in a new session or after a compaction: read the plan file")

    def test_the_plan_holds_every_heading_the_final_review_reads(self):
        table = read(".claude", "commands", "_final-review.md").split("## How the Phases Run")[0]
        asked = set(re.findall(r"`## ([^`]+)`", table))
        self.assertGreaterEqual(len(asked), 6)
        self.assertEqual({h for h in asked if f"\n## {h}\n" not in PLAN}, set())
        self.assertIn("**Base**: ", PLAN)

    def test_a_reviewer_gets_the_rules_for_the_files_of_the_plan(self):
        spec = importlib.util.spec_from_file_location("rules_for", os.path.join(REPO, "scripts", "forge", "rules-for.py"))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as root:
            os.makedirs(os.path.join(root, "specs", "001-a"))
            with open(os.path.join(root, "specs", "001-a", "light-plan.md"), "w", encoding="utf-8") as handle:
                handle.write("# a\n\n## Files\n- src/db/orders.ts (new) \u2014 x\n")
            self.assertEqual(module.spec_files("The plan: specs/001-a/light-plan.md.", root), ["src/db/orders.ts"])


class TheDoor(unittest.TestCase):
    def test_everything_that_no_earlier_line_takes_is_light(self):
        lines = re.findall(r"(?m)^(\d)\. (.+)$", DOOR)
        self.assertEqual([n for n, _ in lines], list("12345"))
        self.assertIn("`/frg:light \"<the user's words>\"`", lines[-1][1])
        self.assertRegex(lines[3][1], r"when the user asks for it or nobody is there to answer")

    def test_who_starts_work_names_the_door_and_holds_no_rule_of_its_own(self):
        for parts in ((".claude", "rules", "forge.md"), (".claude", "hooks", "forge", "conductor-start.py"),
                      (".claude", "commands", "frg", "decompose.md"), (".claude", "commands", "frg", "evaluate.md")):
            self.assertIn("_door.md", read(*parts), parts[-1])

    def test_nobody_offers_a_change_spec_or_a_change_to_fix(self):
        for path in glob.glob(os.path.join(COMMANDS, "**", "*.md"), recursive=True):
            text = read(path)
            self.assertNotRegex(text, r"`/frg:fix specs/<(KEY\|NNN|directory)>[^`/]*`(?! stops)", os.path.basename(path))
            self.assertNotRegex(text, r'"Small Change"|small-change signal|A change spec, built by', os.path.basename(path))
        self.assertIn('start `/frg:light "<the request>"` in its place', read(".claude", "commands", "frg", "fix.md"))


if __name__ == "__main__":
    unittest.main()
