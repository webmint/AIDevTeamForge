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


if __name__ == "__main__":
    unittest.main()
