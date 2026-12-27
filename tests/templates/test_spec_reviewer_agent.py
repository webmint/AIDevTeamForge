"""The agent `spec-reviewer`, the independent reviewer of the spec-gate and the breakdown-gate (stdlib unittest;
Python 3.9+).

The hook that delivers the constitution's rules finds the code files in the documents of the `specs/` directory that the
prompt names, so every gate prompt names that directory, resolved.

Run: python3 -m unittest discover -s tests/templates -v
"""
import os
import re
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def text(*name):
    with open(os.path.join(REPO, *name), encoding="utf-8") as handle:
        return handle.read()


class SpecReviewerTest(unittest.TestCase):
    def setUp(self):
        self.gate = text(".claude", "commands", "_independent-gate.md")

    def line(self, start):
        return next(line for line in self.gate.splitlines() if line.startswith(start))

    def test_the_definition(self):
        _, head, body = text(".claude", "agents", "spec-reviewer.md").split("---\n", 2)
        self.assertEqual(re.findall(r"(?m)^([A-Za-z]+):", head), ["name", "description", "disallowedTools"])  # the gate sets the model
        self.assertRegex(head, r"(?m)^disallowedTools: Edit, NotebookEdit, Agent$")  # Write stays: the report
        self.assertRegex(head, r"(?m)^name: spec-reviewer$")
        self.assertIn("`## Project rules`", body)
        self.assertRegex(body, r"No such block: read `constitution\.md` whole")
        self.assertIn("no file except your report", body)

    def test_it_reviews_the_spec_and_the_breakdown(self):
        for gate in ("spec-gate", "breakdown-gate"):
            self.assertTrue(self.line(f"| {gate} |").startswith(f"| {gate} | `spec-reviewer` |"))
            self.assertRegex(text(".claude", "checklists", f"{gate}.md"), r"\*\*Reviewer\*\*: `spec-reviewer`")
        self.assertIn("`architect` (Architect lens)", self.line("| plan-gate |"))

    def test_every_gate_prompt_names_the_directory_of_the_feature(self):
        self.assertIn("`specs/<KEY|NNN>-*` with the real name of the directory", self.line("Add only facts to the prompt"))
        self.assertRegex(self.line("Independent gate reviewer. Gate:"), r"Feature: specs/<KEY\|NNN>-\*\.")

    def test_without_the_agent_the_gate_still_runs(self):
        rule = self.line("- **Missing agent**")
        self.assertRegex(rule, r"not in `\.claude/agents/`, not Forge's .*unknown to this session.*`general-purpose`")


if __name__ == "__main__":
    unittest.main()
