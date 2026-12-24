"""The agent templates share one short reuse rule and one short comment rule, and do not repeat the prompt.

The full rules are in `.claude/commands/_implement-pipeline.md` ("Implementer Rules"), which
`/frg:implement` and `/frg:fix` paste into the implementer's prompt. An agent template carries only
the short form, for the launches that get no such prompt: a repair agent, or an agent the user
launches directly. The copies of the short form must stay identical, and a template must not grow
back a passage of the prompt, which the implementer would then read twice.

Run: python3 -m unittest discover -s tests/templates -v
"""
import os
import re
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
AGENTS = os.path.join(REPO, ".claude", "templates", "agents")
PIPELINE = os.path.join(REPO, ".claude", "commands", "_implement-pipeline.md")

REUSE_AGENTS = ["architect", "frontend-engineer", "mobile-engineer", "backend-engineer", "db-engineer", "api-designer",
                "migration-engineer"]
COMMENT_AGENTS = REUSE_AGENTS + ["devops-engineer", "qa-engineer"]

REUSE_LINE = re.compile(r"^\d+\. \*\*Reuse check\*\*: (.*)$", re.M)
COMMENT_LINE = re.compile(r"^\d+\. \*\*Comments\*\*: (.*)$", re.M)
REPEAT_WORDS = 20


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def template(name):
    return read(os.path.join(AGENTS, name + ".template.md"))


def implementer_rules():
    section = read(PIPELINE).split("## Implementer Rules", 1)[1]
    return section.split("```", 2)[1]


def word_runs(text, size):
    words = re.findall(r"[\w§/.-]+", text.lower())
    return {" ".join(words[i:i + size]) for i in range(len(words) - size + 1)}


def one_body(test, name, pattern):
    found = pattern.findall(template(name))
    test.assertEqual(len(found), 1, f"{name}.template.md: expected one rule line, found {len(found)}")
    return found[0]


class AgentSharedRulesTest(unittest.TestCase):
    def assert_same(self, names, pattern):
        bodies = {name: one_body(self, name, pattern) for name in names}
        for name, body in bodies.items():
            self.assertEqual(body, bodies[names[0]], f"{name} and {names[0]} differ")

    def test_reuse_rule_identical(self):
        self.assert_same(REUSE_AGENTS, REUSE_LINE)

    def test_comment_rule_identical(self):
        self.assert_same(COMMENT_AGENTS, COMMENT_LINE)

    def test_the_prompt_carries_the_full_rules(self):
        rules = implementer_rules()
        for part in ("`Reuse check: <symbol> — searched <query / scope>, found <X | nothing>",
                     "ratchet.py copies --files", "JS keeps typed `@param`/`@returns`",
                     "about 6 for a contract or invariant", "a non-obvious decision", "line numbers of code"):
            self.assertIn(part, rules)

    def test_no_template_repeats_the_prompt(self):
        prompt = word_runs(implementer_rules(), REPEAT_WORDS)
        for name in COMMENT_AGENTS:
            repeated = sorted(word_runs(template(name), REPEAT_WORDS) & prompt)
            self.assertEqual(repeated[:1], [], f"{name}.template.md repeats the implementer prompt")


if __name__ == "__main__":
    unittest.main()
