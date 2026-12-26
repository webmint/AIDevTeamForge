"""The fixed points of `/frg:evaluate` (stdlib unittest; Python 3.9+).

Run: python3 tests/templates/test_evaluate.py
"""
import os
import re
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def read(*parts):
    with open(os.path.join(REPO, *parts), encoding="utf-8") as handle:
        return handle.read()


class EvaluateTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = read(".claude", "commands", "frg", "evaluate.md")
        cls.sizing = cls.text.split("\n## Sizing a Ticket\n")[1]

    def test_it_changes_nothing_but_its_file(self):
        for words in ("nothing is written to the tracker", "`git status --porcelain`", "Do not commit it.",
                      "Change nothing, in the code or in the tracker."):
            self.assertIn(words, self.text)
        self.assertIn("no `.env*` file, no key, no credential store", self.sizing)
        self.assertNotRegex(self.text, r"gh issue (create|edit|comment|close)|createJiraIssue|editJiraIssue|addComment")

    def test_its_file_goes_where_the_storage_rules_say(self):
        path = "decompositions/YYYY-MM-DD-evaluation.md"
        self.assertIn(path, self.text)
        self.assertIn(path, read(".claude", "storage-rules.md"))

    def test_the_table_a_script_reads_keeps_its_columns(self):
        self.assertIn("| Ticket | Size | Files | Lines | Confidence | Likely path | Depends on |", self.text)

    def test_an_open_text_gets_questions_and_no_size(self):
        rule = self.sizing.split("**No size.**")[1].split("**The likely path**")[0]
        for words in ("write `none` as the size", "low confidence", "ask what decides the size", "already reaches XL"):
            self.assertIn(words, rule)
        self.assertIn("No size: `open`.", self.sizing)

    def test_the_agent_gets_every_rule_in_the_section_it_is_sent_to(self):
        for words in ("What the code already does is not counted", "every record it refers to", "counted by a search that lists the files",
                      "finished tickets of the same kind", "`python3 scripts/forge/delivered-sizes.py`"):
            self.assertIn(words, self.sizing)
        self.assertIn('section "Sizing a Ticket"', self.text)

    def test_nothing_to_compare_with_is_told(self):
        self.assertIn("nothing to compare with", self.text)
        self.assertIn("nothing to compare with", read("scripts", "forge", "delivered-sizes.py"))

    def test_every_path_is_named_and_the_estimate_does_not_decide(self):
        for path in ("directly", "/frg:fix", "/frg:light", "full path", "/frg:decompose", "open"):
            self.assertRegex(self.sizing, r"Likely path: <[^>]*%s" % re.escape(path))
        self.assertIn("the path is settled when the ticket is started, after its questions", self.text)

    def test_the_scale_of_the_door_chooses_size_and_path(self):
        rule = self.sizing.split("**The likely path**")[1].split("\n\n")[0]
        self.assertIn("the way is settled once the task is formed", rule)
        self.assertIn("`.claude/commands/_door.md` (read it)", rule)
        self.assertIn("the way that \"The Scale\" there gives for the size", rule)
        self.assertRegex(self.sizing, r"7\. \*\*The size\*\*.*by the table of `\.claude/commands/_door\.md` → \"The Scale\"")
        self.assertNotRegex(self.sizing, r"\b(5|25|60|300|800) (lines|files)")


if __name__ == "__main__":
    unittest.main()
