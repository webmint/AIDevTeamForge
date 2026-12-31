"""Every command that plans asks first what the session runs on (stdlib unittest; Python 3.9+).

Run: python3 tests/templates/test_session_tier_texts.py
"""
import os
import re
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
COMMANDS = os.path.join(REPO, ".claude", "commands")
CALL = "python3 scripts/forge/session-tier.py "


def read(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as handle:
        return handle.read()


def section(text, title):
    return text.split(f"\n## {title}\n", 1)[1].split("\n## ", 1)[0]


LIGHT = read(COMMANDS, "frg", "light.md")


class TheCall(unittest.TestCase):
    FIRST = {"light": "## Step 1", "decompose": "## Arguments", "research": "## PHASE 1", "specify": "## PHASE 0", "plan": "## Prerequisites",
             "fix": "## Shared Steps"}

    def test_it_stands_before_anything_is_read(self):
        for name, heading in self.FIRST.items():
            with self.subTest(name):
                text = read(COMMANDS, "frg", f"{name}.md")
                line = next(line for line in text.splitlines() if CALL + name in line)
                self.assertRegex(line, r"[Ff]irst|[Bb]efore")
                before = text[:text.index(line)].split("\n## Usage\n")[1]
                self.assertNotRegex(before, r"(?m)^(\d+\. |- |\*\*[^*]+\*\*: )?(Read|Run|Check|Verify) ")
                self.assertLess(text.index(line), text.index("constitution.md` contains") if "constitution.md` contains" in text else len(text))

    def test_exit_1_waits_and_going_on_is_the_users_word(self):
        for name in self.FIRST:
            with self.subTest(name):
                line = next(line for line in read(COMMANDS, "frg", f"{name}.md").splitlines() if CALL + name in line)
                self.assertRegex(line, r"Exit 1: show its text, stop, wait")
                self.assertRegex(line, r"`--as-is \"<their words>\"` only when the user says to go on as it is, never by your own decision")

    def test_fix_asks_only_while_the_cause_is_unknown(self):
        line = next(line for line in read(COMMANDS, "frg", "fix.md").splitlines() if CALL in line)
        self.assertRegex(line, r"cause is not known yet")


class TheLightPath(unittest.TestCase):
    def test_the_directory_goes_with_the_call_and_the_line_into_the_plan(self):
        line = next(line for line in section(LIGHT, "Step 1: Look").splitlines() if CALL in line)
        self.assertIn(CALL + "light [specs/<directory>]", line)
        self.assertRegex(line, r"line for the plan's head.*as printed")
        plan = read(COMMANDS, "_light-plan.md")
        self.assertRegex(plan, r"\n<the line `\*\*Planned by\*\*: …` that `session-tier\.py light` printed, as printed; .*`\*\*Built by\*\*: …`.*\n\*\*Not mine\*\*|\*\*Planned by\*\*")
        self.assertLess(plan.index("**Planned by**"), plan.index("\n## Ticket\n"))

    def test_after_the_yes_a_new_session_is_recommended_not_forced(self):
        gate = section(LIGHT, "Step 3: Plan").split("**HARD GATE**", 1)[1]
        self.assertRegex(gate, r"`python3 scripts/forge/session-tier\.py light specs/<directory> --handover`.*show what it recommends.*\"[Gg]o on here\" is a normal answer")

    def test_what_belongs_to_the_planner_goes_back_to_it(self):
        build = section(LIGHT, "Step 4: Build")
        rule = next(line for line in build.splitlines() if line.startswith("**Back to the planner**"))
        for what in ("the scope", "a contract", "stored data", "who has access"):
            self.assertIn(what, rule)
        self.assertRegex(rule, r"in a repair too")
        self.assertRegex(rule, r"commit.*\*\*Status\*\* `Open`.*\*\*Next\*\*.*what has to be decided.*planning tier, make Step 1's first call")
        self.assertRegex(rule, r"Anything else is corrected in the plan")


if __name__ == "__main__":
    unittest.main()
