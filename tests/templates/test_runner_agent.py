"""The agent `runner`: its definition, and the texts that launch it (stdlib unittest; Python 3.9+).

Every conductor runner is a `runner`. The auditor and the substitute for a missing specialist stay
`general-purpose`: they get no such guard and need none of its role.

Run: python3 -m unittest discover -s tests/templates -v
"""
import os
import re
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REASON = "the project's rules for code are not in your context"


def text(*name):
    with open(os.path.join(REPO, *name), encoding="utf-8") as handle:
        return handle.read()


def command(name):
    return text(".claude", "commands", name)


class RunnerAgentTest(unittest.TestCase):
    def setUp(self):
        _, self.head, self.body = text(".claude", "agents", "runner.md").split("---\n", 2)

    def test_it_inherits_every_tool_the_model_and_the_effort(self):
        self.assertRegex(self.head, r"(?m)^name: runner$")
        self.assertRegex(self.head, r"(?m)^description: \S")
        self.assertEqual(re.findall(r"(?m)^([A-Za-z]+):", self.head), ["name", "description"])

    def test_the_role_says_who_changes_code_and_why(self):
        self.assertIn("not even a comment", self.body)
        self.assertIn(REASON, self.body)
        self.assertIn("_agent-assignment.md", self.body)

    def test_the_role_leaves_the_runner_what_the_commands_give_it(self):
        self.assertIn("configuration outside `.claude/`", self.body)
        self.assertIn("a count in `baselineFile`", self.body)
        self.assertRegex(self.body, r"unless the command has you do it because that agent is missing")

    def test_the_conductor_launches_it_and_says_when_not(self):
        line = next(l for l in command("frg/conduct.md").splitlines() if l.startswith("- Every runner is a "))
        self.assertIn("`runner` subagent", line)
        self.assertIn("no `# Forge-owned`", line)  # a project's own agent of that name is not Forge's
        self.assertRegex(line, r"`general-purpose`.*restart, run `update\.sh`, or rename theirs")

    def test_reviewers_and_substitutes_stay_general_purpose(self):
        self.assertIn("one fresh `general-purpose` agent", command("_intent-check.md"))
        self.assertIn("launch `general-purpose` with the selected row's role", command("_agent-assignment.md"))

    def test_both_repair_steps_say_it_with_the_reason(self):
        repair = command("_implement-pipeline.md").split("## Verify", 1)[1].split("## Code Review", 1)[0]
        for part in (repair, command("_code-review.md")):
            self.assertRegex(part, r"no source file yourself, also not a comment: the project's rules for code are not in your context")

    def test_a_refusal_of_the_guard_is_no_permission_stop(self):
        rule = next(l for l in command("_autonomous-mode.md").splitlines() if l.startswith("- **Permission denied**"))
        self.assertRegex(rule, r"By `runner-guard`: launch the specialist")

    def test_a_rebase_conflict_in_code_goes_to_the_specialist(self):
        part = command("_autonomous-mode.md").split("## Rebase Runner", 1)[1].split("## Pull Requests", 1)[0]
        self.assertRegex(part, r"2\. .*in source: the specialist")

    def test_it_is_no_specialist(self):
        self.assertRegex(command("frg/constitute.md"), r"at least one agent that is not marked `# Forge-owned`")
        self.assertRegex(command("frg/setup-wizard.md"), r"Leave a file marked `# Forge-owned` there")


if __name__ == "__main__":
    unittest.main()
