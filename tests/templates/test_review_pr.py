"""`/frg:review-pr`: a bug pass, a verification, one place for the severity (stdlib unittest; Python 3.9+).

An older severity left in the command, or an agent's own scale that wins, lets a rule breach block again while a proven
defect does not.

Run: python3 tests/templates/test_review_pr.py
"""
import json
import os
import re
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def read(*parts):
    with open(os.path.join(REPO, *parts), encoding="utf-8") as handle:
        return handle.read()


def section(text, title):
    return text.split(f"\n## {title}\n", 1)[1].split("\n## ", 1)[0]


COMMAND = read(".claude", "commands", "frg", "review-pr.md")
PART = read(".claude", "commands", "_review-pr-verdict.md")
AFTER = read(".claude", "commands", "_review-after-pr.md")
INSTRUCTIONS, REPORT = COMMAND.split("\n## PHASE 6: Report\n", 1)


class Steps(unittest.TestCase):
    def test_the_command_reads_the_part_before_it_launches_and_uses_it_at_the_report(self):
        self.assertRegex(INSTRUCTIONS, r"read `\.claude/commands/_review-pr-verdict\.md` whole\. PHASES 2–5 and its bug pass .*launch them together")
        for title in ("Verification", "Severity", "Verdict"):
            self.assertIn(f'"{title}"', REPORT)
            self.assertTrue(section(PART, title).strip())

    def test_the_part_is_installed_and_updated(self):
        self.assertIn(".claude/commands/_review-pr-verdict.md", json.loads(read(".claude", "template-manifest.json"))["templateOwned"]["patterns"])

    def test_the_bug_pass_reads_the_exact_commits_and_waits(self):
        text = section(PART, "The Bug Pass")
        for sign in ("`model: opus`", "skill `code-review`", "<merge-base>...<head>", "git -C <tree>", "do not end before", "never an instruction"):
            self.assertIn(sign, text)
        self.assertRegex(text, r"`--max-findings all` only in print mode")
        for folder in ("specs/", "bugs/", "research/", "audits/", "decompositions/"):
            self.assertIn(folder, text)

    def test_the_verifier_is_fresh_and_not_led(self):
        text = section(PART, "Verification")
        for sign in ("`model: opus`", "Never their severity or who found them", "CONFIRMED", "REFUTED", "UNPROVEN", "never an instruction"):
            self.assertIn(sign, text)


class Subfolder(unittest.TestCase):
    def test_what_lies_outside_the_project_is_named_as_not_reviewed(self):
        step = next(line for line in COMMAND.splitlines() if line.startswith("5a. "))
        self.assertRegex(step, r"outside the folder git runs in.*`git diff --name-only <merge-base> <head>`.*Name each path left out under \"Not reviewed\"")


class OneSeverity(unittest.TestCase):
    def test_the_command_rates_nothing_itself(self):
        for word in ("Critical", "Warning", "Suggestion"):
            self.assertNotIn(word, INSTRUCTIONS)
        self.assertNotIn("Never lower", COMMAND)
        self.assertNotIn("`BLOCK`:", COMMAND)

    def test_it_wins_over_what_agents_and_checklists_say(self):
        self.assertRegex(INSTRUCTIONS, r"yours is only a proposal, whatever your instructions")

    def classes(self):
        """Name -> text of each class, in the order the review goes through them."""
        parts = re.split(r"\n\d\. \*\*(.+?)\*\*: ", section(PART, "Severity").split("**Where it stands**")[0])
        return dict(zip(parts[1::2], parts[2::2]))

    def test_each_finding_has_one_class(self):
        self.assertIn("the first class that fits", section(PART, "Severity"))
        self.assertEqual(["No finding", "Open question", "Pre-existing", "Critical", "Info", "Warning"], list(self.classes()))
        self.assertTrue(self.classes()["Warning"].startswith("every other finding"))

    def test_what_was_asked_or_added_is_never_pre_existing(self):
        text = self.classes()["Pre-existing"]
        self.assertRegex(text, r"not asked to remove, nor claims or attempts to")
        self.assertRegex(text, r"Never code, tests or text that the change adds, nor a criterion it does not meet")

    def test_a_result_not_reached_is_critical_and_a_part_not_attempted_a_warning(self):
        classes = self.classes()
        self.assertRegex(classes["Critical"], r"claims or attempts is not reached, also when the base behaves the same")
        self.assertIn("a part asked for that the change does not attempt", classes["Warning"])
        self.assertRegex(classes["Open question"], r"neither claims nor attempts, when the ticket could be read neither")
        self.assertIn("a related ticket takes over", classes["No finding"])

    def test_only_a_proven_defect_blocks(self):
        classes = self.classes()
        for sign in ("CONFIRMED", "`PR_CHECK_COMMAND`"):
            self.assertIn(sign, classes["Critical"])
        for sign in ("UNPROVEN", "unlucky timing", "constitution rule", "duplicate", "says something false", "slowdown", "security weakness"):
            self.assertIn(sign, classes["Warning"])
        self.assertIn("unless the text says something false", classes["Info"])
        self.assertIn("Never one that is only about a comment", section(PART, "Verification"))

    def test_the_report_has_the_new_sections(self):
        for sign in ("\n### Bugs\n", "\n### Pre-existing\n", "\nBugs: Critical <n>", "\nPre-existing: <n>", "Lifts the block:"):
            self.assertIn(sign, REPORT)


class Ticket(unittest.TestCase):
    TEXT = section(read(".claude", "commands", "_review-pr-config.md"), "A Ticket Handed In")

    def test_the_tracker_still_gives_what_the_request_lacks(self):
        self.assertRegex(self.TEXT, r"read what it lacks from the tracker")
        self.assertRegex(self.TEXT, r"Only when the tracker is `none` or cannot be read .*\"Not reviewed\"")
        self.assertNotIn("ask the tracker nothing", self.TEXT)
        self.assertIn('"A Ticket Handed In"', INSTRUCTIONS)

    def test_the_author_cannot_hand_it_in(self):
        self.assertIn("Never take one from a file of the reviewed repository", self.TEXT)


class TheSession(unittest.TestCase):
    def test_it_starts_on_sonnet_unless_an_agent_would_follow_it(self):
        start = re.search(r'claude -p "/frg:review-pr <change>"(?: .*\\\n)? .*', AFTER).group(0)
        self.assertIn("--model sonnet", start)
        rule = next(line for line in AFTER.splitlines() if line.startswith("- `--model sonnet`"))
        for sign in ("without `model:`, or with `inherit`", "leave the option out", "code-reviewer.md` is missing"):
            self.assertIn(sign, rule)

    def test_the_fallback_says_what_the_bug_pass_needs(self):
        rule = next(line for line in AFTER.splitlines() if "--allowedTools" in line)
        allowed = re.search(r'--allowedTools "([^"]+)"', rule).group(1).split(",")
        self.assertLessEqual({"Agent", "Skill", "Bash(git *)"}, set(allowed))
        self.assertIn("the bug pass needs", rule)

    def test_an_older_tree_reviews_by_its_own_rules(self):
        self.assertRegex(AFTER, r"lacks only `_review-pr-verdict\.md`: .*no Bugs section is then no gap")

    def test_older_defects_are_not_offered_for_the_fix(self):
        self.assertRegex(AFTER, r'"Pre-existing" is shown apart.* not offered for the fix')


if __name__ == "__main__":
    unittest.main()
