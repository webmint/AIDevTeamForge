"""What a gate may call a finding (stdlib unittest; Python 3.9+).

A reviewer that raises the user's own choice as Critical sends the run into a repair no repair can close.

Run: python3 tests/templates/test_gate_rules.py
"""
import importlib.util
import os
import re
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
COMMANDS = os.path.join(REPO, ".claude", "commands")
CHECKLISTS = os.path.join(REPO, ".claude", "checklists")


def read(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as handle:
        return handle.read()


def line(text, start):
    found = [one for one in text.splitlines() if one.startswith(start)]
    assert len(found) == 1, f"{len(found)} lines start with {start!r}"
    return found[0]


PLAN_GATE = read(CHECKLISTS, "plan-gate.md")
CHECKS = read(COMMANDS, "_plan-checks.md")


class TheUsersChoice(unittest.TestCase):
    def test_a_choice_put_to_the_user_is_no_finding_and_a_wrong_row_is(self):
        """In the header, so that it holds for the items a project wrote itself."""
        rule = line(PLAN_GATE, "- Severity is")
        self.assertRegex(rule, r"puts to the user.*is an approval item.*no finding, whatever an item says.*wrong or missing is")
        self.assertRegex(rule, r"and so is every breach of `constitution\.md`, lost or exposed data and missing access control")
        self.assertRegex(line(PLAN_GATE, "- **PG-A12**"), r"without a seam task ordered first is Critical, unless .* puts them to the user")

    def test_the_pasted_rule_says_the_same(self):
        rule = CHECKS.split("A `copies kept` line", 1)[1].split("\n", 1)[0]
        for sign in ("the count", "the cost of both options", "approval item", "no finding", "is Critical"):
            self.assertIn(sign, rule)
        self.assertNotIn("Critical unless a seam task closes it", CHECKS)

    def test_the_planner_has_a_form_for_it_that_the_script_lists(self):
        row = line(read(COMMANDS, "_plan-templates.md"), "| [ratchet copies=N regions")
        form = re.search(r"\[N\] copies kept, the user decides: .*?(?= / )", row).group()
        self.assertIn("one definition:", form)
        self.assertIn("copies kept, the user decides", line(read(COMMANDS, "frg", "plan.md"), "   For each listed group"))
        spec = importlib.util.spec_from_file_location("ccs", os.path.join(REPO, "scripts", "forge", "check-canonical-sources.py"))
        script = importlib.util.module_from_spec(spec)
        import sys
        sys.path.insert(0, os.path.join(REPO, "scripts", "forge"))
        spec.loader.exec_module(script)
        with tempfile.TemporaryDirectory() as folder:
            plan = os.path.join(folder, "plan.md")
            with open(plan, "w", encoding="utf-8") as handle:
                handle.write("### Copies and Hubs\n\n| Group | Copies | Touched by | Decision |\n|---|---|---|---|\n"
                             "| the block | 3 | step 2 | %s |\n" % form.replace("[N]", "3"))
            self.assertIn("3 copies kept; decision: 3 copies kept, the user decides", script.copies_kept(plan)[0])


class Inputs(unittest.TestCase):
    def test_the_plan_gate_gets_the_users_answers(self):
        for text in (line(PLAN_GATE, "**Inputs**"), line(read(COMMANDS, "_independent-gate.md"), "| plan-gate |")):
            self.assertIn("`history.md`", text)

    def test_a_check_that_was_not_pasted_is_read(self):
        for name in ("plan-gate.md", "breakdown-gate.md"):
            text = read(CHECKLISTS, name)
            self.assertRegex(line(text, "- Check every item"), r"calls pasted and that is not in your prompt: read it in the section")
            for item in (one for one in text.splitlines() if one.startswith("- **") and "pasted into this prompt" in one):
                self.assertRegex(item, r"`_[\w-]+\.md` → \"[^\"]+\" \(pasted into this prompt\)", name)


class Estimates(unittest.TestCase):
    def test_a_marked_estimate_far_from_the_limit_is_a_note(self):
        rule = line(CHECKS, "- A scale that is an estimate")
        self.assertRegex(rule, r"its assumption, the reason why it cannot be measured or read now, .*under half the limit, is a Note\. One of them missing.*contradicts the assumption: a Warning.*never a stop")


if __name__ == "__main__":
    unittest.main()
