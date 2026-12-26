"""The light path: the sentences on which safety and the flow rest (stdlib unittest; Python 3.9+).

Run: python3 tests/templates/test_light.py
"""
import glob
import importlib.util
import os
import re
import shutil
import subprocess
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
CLOSE = read(".claude", "commands", "_light-close.md")


def row(state):
    """The next step of one state in the door's table."""
    return next(line for line in DOOR.splitlines() if line.startswith(f"| {state} |")).split("|")[3]


class TheCommand(unittest.TestCase):
    def test_it_comes_back_whole_after_a_compaction_and_the_session_may_start_it(self):
        """The first 5,000 tokens of an invoked command return (code.claude.com/docs/en/skills, "Skill content lifecycle")."""
        self.assertLessEqual(len(LIGHT.encode()), 12886)
        self.assertNotIn("disable-model-invocation", LIGHT.split("---", 2)[1])

    def test_no_code_before_the_yes(self):
        plan, build = section(LIGHT, "Step 3: Plan"), section(LIGHT, "Step 4: Build")
        self.assertIn("**HARD GATE**: no code before the user's yes", plan)
        self.assertIn("every assumption as a numbered list", plan)
        self.assertRegex(plan, r"Yes: \*\*Status\*\* `Approved by user \(<date>\)`, commit\. No: \*\*Status\*\* `Declined")
        self.assertRegex(build, r"^\n1\. \*\*Status\*\* is `Approved by user`\. Write the code")
        self.assertIn("findings you rejected, with the reason; a check that did not happen", plan)

    def test_a_request_changed_after_the_yes_needs_a_yes_to_the_difference(self):
        rule = next(line for line in LIGHT.splitlines() if "**The user changes the request**" in line)
        self.assertRegex(rule, r"have the two readers check the changed part.*`Open` again until the user has said yes to the difference")

    def test_the_rules_are_read_before_code_in_every_session(self):
        """What must hold while building stands once, in the plan page; the start, a new session and a compaction pass there."""
        said, command = next(pair for pair in zip(PLAN.splitlines(), PLAN.splitlines()[1:]) if pair[0].startswith("**Before code**"))
        self.assertRegex(said, r"in every session and after every compaction, run this and read the file it writes to its end")
        with tempfile.TemporaryDirectory() as root:
            for folder in ("commands", "gate"):
                os.makedirs(os.path.join(root, ".claude", folder))
            for name in ("_test-rules.md", "_implement-pipeline.md", "_plan-checks.md"):
                shutil.copy(os.path.join(COMMANDS, name), os.path.join(root, ".claude", "commands"))
            os.makedirs(os.path.join(root, "scripts", "forge"))
            with open(os.path.join(root, "scripts", "forge", "rules-for.py"), "w", encoding="utf-8") as handle:
                handle.write("print('RULES OF THE PROJECT')\n")
            shell = command.strip("`").replace("< .claude/commands/_source-repo.md in wrapper mode>", "").replace("<files>", "a.ts").replace("<directory>", "001-a")
            subprocess.run(["bash", "-c", shell], cwd=root, check=True, capture_output=True)
            with open(os.path.join(root, ".claude", ".gate-logs", "001-a-rules.md"), encoding="utf-8") as handle:
                rules = handle.read()
        for sign in ("RULES OF THE PROJECT", "# Test Rules: What a Test Must Prove", "## Implementer Rules", "11. Add no option", "## Existing types"):
            self.assertIn(sign, rules)
        self.assertNotIn("## Reuse Section", rules)
        self.assertIn("_source-repo.md", command)
        going_on = next(line for line in LIGHT.splitlines() if line.startswith("- **Going on**"))
        self.assertRegex(going_on, r"do what its \*\*Before code\*\* line says before anything else")
        self.assertRegex(section(LIGHT, "Step 3: Plan"), r"^\n1\. Write the plan's \*\*Before code\*\* line.* and do what it says")

    def test_the_users_own_work_stays_out(self):
        rule = next(line for line in LIGHT.splitlines() if line.startswith("- **Commits**"))
        self.assertRegex(rule, r"never `git add -A`: `git commit -m \"[^\"]+\" -- <your files>`")
        self.assertIn("Something is staged", section(LIGHT, "Step 1: Read and Count"))
        self.assertIn("`.claude/wip.md`", section(LIGHT, "Step 1: Read and Count"))
        self.assertIn("\n**Not mine**: ", PLAN)

    def test_each_write_is_taken_through_its_bad_cases(self):
        for text in (section(LIGHT, "Step 2: Ask"), section(PLAN, "The Check")):
            for case in ("answer is lost after the other side did the work", "it runs twice", "two run at once", "it is interrupted or it never ends"):
                self.assertIn(case, text)

    def test_the_rule_documents_need_a_yes_of_their_own(self):
        rule = next(line for line in LIGHT.splitlines() if line.startswith("- **`constitution.md`, `CLAUDE.md`"))
        self.assertRegex(rule, r"only after the user's yes to the exact new words.*approval of the plan is not that yes")

    def test_the_size_is_counted_before_the_first_question_and_again(self):
        self.assertIn('"Offer to divide": how to divide is the first question', section(LIGHT, "Step 1: Read and Count"))
        self.assertLess(LIGHT.index("## The Size"), LIGHT.index("## Step 2: Ask"))
        plan = section(LIGHT, "Step 3: Plan")
        self.assertLess(plan.index('Judge the size again ("The Size")'), plan.index("HARD GATE"))
        size = section(LIGHT, "The Size")
        self.assertRegex(size, r"the first one is one piece by the same questions")
        self.assertRegex(size, r"\*\*Scope\*\* with the reason and is not asked again")
        self.assertIn("The full path is no answer to size", size)

    def test_the_size_is_answered_with_evidence_that_the_reviewers_check(self):
        size = section(LIGHT, "The Size")
        self.assertRegex(size, r"questions with yes or no and the evidence each names\. A yes without evidence counts as no")
        questions = size.split("### The Questions\n", 1)[1].split("\n### The Rule\n", 1)
        self.assertEqual(re.findall(r"(?m)^(\d)\. .+ Evidence: ", questions[0]), list("123"))
        for conclusion in ("**offer to divide**", "**one piece**"):
            self.assertIn(conclusion, questions[1].split("\n### ", 1)[0])
        self.assertRegex(questions[1], r"1 and 2 both yes: \*\*offer to divide\*\*; otherwise it is \*\*one piece\*\*\. Question 3 decides nothing by itself")
        self.assertRegex(PLAN, r"<yes \| no> \u2014 <the evidence")
        self.assertRegex(section(PLAN, "The Check"), r"(?m)^10\. The size: .*its evidence is true.*the conclusion follows from \"The Rule\"")

    def test_two_readers_check_the_plan_and_both_are_asked_what_no_run_shows(self):
        self.assertRegex(section(LIGHT, "Step 3: Plan"), r"Launch `spec-reviewer` .* and `security-reviewer` in one message")
        check = section(PLAN, "The Check")
        self.assertRegex(check, r"(?m)^8\. After delivery, does the correct result depend on something that no run in this working copy can show\?")
        self.assertIn("The `security-reviewer` answers 8 and 9 first", check)

    def test_the_final_review_is_whole_and_changes_after_it_are_checked(self):
        review = section(LIGHT, "Step 5: The Final Review")
        self.assertRegex(review, r"Read `\.claude/commands/_final-review\.md` and run it whole.*for every task, also a small one")
        after = review.split("**After every change from here on**", 1)[1]
        always, once = after.split("**Once, when all repairs are in**", 1)
        for sign in ("as often as there is one", "in the running application", "each write and each wait that it touches"):
            self.assertIn(sign, always)
        self.assertIn("run the final review once more", once)

    def test_the_report_leaves_nothing_out(self):
        self.assertIn("Read `.claude/commands/_light-close.md` and do what it says", section(LIGHT, "Step 6: Close and Report"))
        report = section(CLOSE, "2. Report")
        for sign in ("every finding of the final review and what became of it", "every departure", "one session or more, the number of compactions", "**Not checked**", "not from memory"):
            self.assertIn(sign, report)

    def test_the_pull_request_is_asked_and_the_review_after_it_follows_the_settings(self):
        hand_over = section(CLOSE, "3. Hand Over")
        self.assertRegex(hand_over, r"ask whether to push the branch and open the pull request, whatever `PR_APPROVAL` says")
        self.assertRegex(hand_over, r"by the same keys .*`\.claude/commands/_review-after-pr\.md`, with its \"On the Light Path\"")
        self.assertIn("\n## On the Light Path\n", read(".claude", "commands", "_review-after-pr.md"))

    def test_the_end_is_committed_before_the_squash(self):
        close = section(CLOSE, "1. Close")
        self.assertRegex(close, r"(?s)Between 2\.5 and 3:.*\*\*Status\*\* `Complete`.*a change spec that this task built.*Commit both")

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
        self.assertIn("\n**Sessions**: ", PLAN)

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
        self.assertEqual([n for n, _ in lines], list("1234"))
        for (_, text), sign in zip(lines, (r"^\*\*The full path\*\*, when the user asks for it or nobody is there to answer .*section 3",
                                           r"^\*\*Only text, colour or spacing\*\*.*change it here",
                                           r"^\*\*Something does not do what it was built to do\*\*: `/frg:fix`\.",
                                           r"^\*\*Everything else\*\*, large or small: `/frg:light \"<the user's words>\"`")):
            self.assertRegex(text, sign)

    def test_every_state_of_a_directory_has_its_next_step(self):
        states = [line.split("|")[1].strip() for line in DOOR.splitlines() if line.startswith("| ")][1:]
        self.assertEqual(states[0], "Divided")  # before every row that would go on with it
        self.assertLess(states.index("Light complete"), states.index("The full path is wanted"))
        self.assertLess(states.index("The full path is wanted"), states.index("Light open"))  # the user's word wins
        for state, step in (("Divided", "Stop as"), ("Light complete", "History"), ("Full path finished", "History"),
                            ("The full path is wanted", "the light plan's answers count as given"), ("Light declined", "ask whether to take it up again"),
                            ("Light waiting for the yes", "shows the plan and asks"), ("Light open", "goes on at **Next**"),
                            ("Change spec, not built", "/frg:light specs/<directory>"), ("Full path begun", "Section 3")):
            self.assertIn(step, row(state), state)
        self.assertRegex(DOOR, r"\*\*History\*\* is never written over\. .*a directory of its own beside the old one")
        self.assertIn("`.claude/commands/_door.md` section 1 says its state", section(LIGHT, "Step 1: Read and Count"))

    def test_the_full_path_takes_over_the_answers(self):
        research = read(".claude", "commands", "frg", "research.md")
        self.assertRegex(research, r"An unfinished `light-plan\.md` in it: .*its `## Answers` go word for word into the Request block")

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
