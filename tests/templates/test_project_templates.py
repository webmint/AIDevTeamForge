"""The templates a project is generated from agree with the wizard and with Forge's own checks.

Run: python3 -m unittest discover -s tests/templates -v
"""
import json
import os
import re
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TEMPLATES = os.path.join(REPO, ".claude", "templates")
WIZARD = os.path.join(REPO, ".claude", "commands", "frg", "setup-wizard.md")

PLACEHOLDER = re.compile(r"\{\{([A-Z_]+)\}\}")
TICKET_ID = re.compile(r"\b[A-Z][A-Z0-9]+-\d+\b|#\d+")


def read(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as handle:
        return handle.read()


class ProjectTemplates(unittest.TestCase):
    def test_wizard_names_exactly_the_placeholders_of_the_claude_template(self):
        used = set(PLACEHOLDER.findall(read(TEMPLATES, "CLAUDE.template.md")))
        section = read(WIZARD).split("### 3.1: Generate CLAUDE.md", 1)[1].split("**Wrapper Mode section**", 1)[0]
        named = set(re.findall(r"^- `\{\{([A-Z_]+)\}\}`", section, re.M))
        self.assertEqual(used - named, set(), "placeholders the wizard does not explain")
        self.assertEqual(named - used - {"DEFAULT_BRANCH"}, set(), "placeholders the template does not have")

    def test_settings_template_has_no_background_hook(self):
        hooks = json.loads(read(TEMPLATES, "settings.template.json")).get("hooks", {})
        silent = [h for groups in hooks.values() for g in groups for h in g["hooks"]
                  if h.get("async") and not h.get("asyncRewake")]
        self.assertEqual(silent, [])

    def test_constitution_todo_example_has_no_id(self):
        examples = re.findall(r"`(// TODO[^`]*)`", read(TEMPLATES, "constitution.template.md"))
        self.assertTrue(examples)
        self.assertEqual([e for e in examples if TICKET_ID.search(e)], [])

    def test_no_link_in_the_claude_template_is_absolute(self):
        self.assertEqual(re.findall(r"\]\((/[^)]*)\)", read(TEMPLATES, "CLAUDE.template.md")), [])


class RareChanges(unittest.TestCase):
    """constitution.md and CLAUDE.md change only in the cases storage-rules.md lists; the other texts point there."""
    HOME = "Constitution and CLAUDE.md"

    def rules(self):
        return read(REPO, ".claude", "storage-rules.md").split("## " + self.HOME + "\n", 1)[1].split("\n## ", 1)[0]

    def test_each_file_lists_its_cases_and_what_never_goes_in(self):
        constitution, claude = self.rules().split("**`CLAUDE.md`** holds", 1)
        self.assertEqual(re.findall(r"^(\d)\. ", constitution, re.M), list("12345"))
        self.assertEqual(re.findall(r"^(\d)\. ", claude, re.M), list("1234"))
        self.assertRegex(constitution, r"the user's yes to the exact text")
        self.assertRegex(constitution, r"\*\*Never for\*\*: a permission for one file; a list of files, functions, tables or types")
        self.assertRegex(claude, r"Never for: a lesson")

    def test_templates_steps_and_the_gate_point_to_the_rules(self):
        for path in (("templates", "CLAUDE.template.md"), ("templates", "constitution.template.md"),
                     ("templates", "memory.template.md"), ("commands", "_plan-checks.md"),
                     ("commands", "frg", "constitute.md"), ("commands", "frg", "finalize.md"),
                     ("checklists", "plan-gate.md")):
            text = read(REPO, ".claude", *path)
            self.assertIn(f'"{self.HOME}"', text, path)
            self.assertNotIn("changes only when", text, f"{path}: the lists live in storage-rules.md")

    def test_plan_gate_stops_a_change_no_case_allows(self):
        item = re.search(r"^- \*\*PG-A19\*\* .*$", read(REPO, ".claude", "checklists", "plan-gate.md"), re.M).group(0)
        for sign in ("`constitution.md` or `CLAUDE.md`", "the user's yes to the exact wording", "a permission for one file", "is Critical"):
            self.assertIn(sign, item)

    def test_constitution_has_no_history_and_constitute_offers_to_take_it_out(self):
        self.assertNotIn("Last updated", read(TEMPLATES, "constitution.template.md"))
        command = read(REPO, ".claude", "commands", "frg", "constitute.md")
        self.assertIn("Write principles, not inventories", command)
        rerun = command.split("On a re-run also look for", 1)[1].split("## MODE DETECTION", 1)[0]
        for sign in ("never done silently", "**Amendment history**", "moves into its section first", "An exception that stands only there", "**A list of files", "A no keeps the text"):
            self.assertIn(sign, rerun)

    def test_a_descriptive_list_is_an_example_and_a_limit_binds(self):
        """Every judging agent loads CLAUDE.md, so the rule stands there once."""
        law = re.search(r"^1\. \*\*Constitution is law\*\*.*$", read(TEMPLATES, "CLAUDE.template.md"), re.M).group(0)
        for sign in ("only describes what exists is an example", "needs no amendment", "A list that limits", "binds as written"):
            self.assertIn(sign, law)

    def test_no_agent_with_a_judging_role_runs_without_claude_md(self):
        """Explore and Plan agents do not load CLAUDE.md; no command may launch one to judge."""
        folder = os.path.join(TEMPLATES, "agents")
        for name in os.listdir(folder):
            self.assertNotRegex(read(folder, name).split("---", 2)[1], r"(?i)omit", name)
        commands = os.path.join(REPO, ".claude", "commands")
        for base, _, names in os.walk(commands):
            for name in names:
                for row in re.findall(r"^.*(?:\bExplore\b|subagent_type: Plan).*$", read(base, name), re.M):
                    self.assertIn("read-only codebase searches", row, name)

    def test_a_repair_never_changes_the_constitution(self):
        commands = os.path.join(REPO, ".claude", "commands")
        self.assertRegex(read(commands, "_code-review.md"), r"Instruction and config files.*whose fix would change `constitution\.md`, whatever")
        self.assertRegex(read(commands, "_implement-pipeline.md"), r"(?m)^2\. Read `constitution\.md`.*never change that file")
        self.assertIn("A review finding is no such case", read(TEMPLATES, "CLAUDE.template.md"))

    def test_a_rule_that_may_be_due_reaches_the_final_report(self):
        command = read(REPO, ".claude", "commands", "frg", "finalize.md")
        self.assertIn("a rule may be due, an open item", command)
        self.assertRegex(command, r"\*\*Open items\*\*: collect them from .*Phase 1\.5")

    def test_no_text_sends_a_standing_rule_straight_into_the_two_files(self):
        for path in ((".claude", "storage-rules.md"), (".claude", "templates", "memory.template.md"),
                     ("docs", "setup-and-configuration.md")):
            self.assertNotRegex(read(REPO, *path), r"(belongs?|goes) in `CLAUDE\.md` or (`constitution\.md`|the constitution)", path)


if __name__ == "__main__":
    unittest.main()
