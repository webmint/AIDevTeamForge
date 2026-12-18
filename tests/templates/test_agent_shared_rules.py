"""The agent templates' shared rules stay identical across templates and the implementer prompt.

Each implementing agent template carries its own copy of the Reuse check rule and of the comment
rule, and `.claude/commands/_implement-pipeline.md` pastes the same text into the implementer
prompt. Nothing else keeps the copies in step, so this test fails on the first byte that drifts.

Run: python3 -m unittest discover -s tests/templates -v
"""
import os
import re
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
AGENTS = os.path.join(REPO, ".claude", "templates", "agents")
PIPELINE = os.path.join(REPO, ".claude", "commands", "_implement-pipeline.md")

REUSE_AGENTS = ["architect", "frontend-engineer", "mobile-engineer", "backend-engineer", "db-engineer", "api-designer"]
COMMENT_AGENTS = ["api-designer", "architect", "backend-engineer", "db-engineer", "devops-engineer",
                  "migration-engineer", "mobile-engineer", "qa-engineer"]
FRONTEND_FROM = "exported or public API"
FRONTEND_TO = "exported components, props and APIs"
REPORT_START = "Report one line per new exported symbol:"
REPORT_END = "never repeating its shape"

REUSE_LINE = re.compile(r"^\d+\. \*\*Reuse check\*\*: (.*)$", re.M)
COMMENT_LINE = re.compile(r"^(?:\d+\.|-) \*\*(?:Comments|Documentation)\*\*: (.*)$", re.M)


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def template(name):
    return read(os.path.join(AGENTS, name + ".template.md"))


def first_difference(a, b):
    a_bytes, b_bytes = a.encode("utf-8"), b.encode("utf-8")
    for i, (x, y) in enumerate(zip(a_bytes, b_bytes)):
        if x != y:
            return i
    return min(len(a_bytes), len(b_bytes))


def one_body(test, name, pattern):
    found = pattern.findall(template(name))
    test.assertEqual(len(found), 1, f"{name}.template.md: expected one rule line, found {len(found)}")
    return found[0]


class AgentSharedRulesTest(unittest.TestCase):
    def assert_same(self, bodies):
        names = list(bodies)
        reference = bodies[names[0]]
        for name in names[1:]:
            if bodies[name] != reference:
                self.fail(f"{names[0]} and {name} differ at byte {first_difference(reference, bodies[name])}")

    def test_reuse_check_identical(self):
        bodies = {name: one_body(self, name, REUSE_LINE) for name in REUSE_AGENTS}
        self.assert_same(bodies)
        for name, body in bodies.items():
            self.assertNotIn("code graph", body, f"{name}.template.md still names the code graph")

    def test_report_line_format_matches_the_prompt(self):
        pipeline = read(PIPELINE)
        for name in REUSE_AGENTS:
            body = one_body(self, name, REUSE_LINE)
            start = body.find(REPORT_START)
            end = body.find(REPORT_END)
            self.assertTrue(start >= 0 and end > start, f"{name}.template.md has no report-line sentence")
            sentence = body[start:end + len(REPORT_END)]
            self.assertIn(sentence, pipeline,
                          f"{name}.template.md's report-line sentence is not in _implement-pipeline.md")

    def test_comment_rule_identical(self):
        bodies = {name: one_body(self, name, COMMENT_LINE) for name in COMMENT_AGENTS}
        self.assert_same(bodies)
        reference = bodies[COMMENT_AGENTS[0]]
        frontend = one_body(self, "frontend-engineer", COMMENT_LINE)
        expected = reference.replace(FRONTEND_FROM, FRONTEND_TO, 1)
        if frontend != expected:
            self.fail(f"api-designer and frontend-engineer differ at byte {first_difference(expected, frontend)} "
                      f"(beyond their one deliberate difference)")
        self.assertIn("6. Comments: " + reference, read(PIPELINE),
                      "_implement-pipeline.md Implementer Rule 6 does not carry the agents' comment rule")


if __name__ == "__main__":
    unittest.main()
