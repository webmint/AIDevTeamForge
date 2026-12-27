"""Where business rules live and how one changes: the commands, the templates and the script say the same.

Run: python3 -m unittest discover -s tests/templates
"""
import importlib.util
import os
import re
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def read(*path):
    with open(os.path.join(REPO, *path), encoding="utf-8") as handle:
        return handle.read()


def command(name):
    return read(".claude", "commands", *name.split("/"))


_spec = importlib.util.spec_from_file_location("project_docs", os.path.join(REPO, "scripts", "forge", "project-docs.py"))
docs = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(docs)

WRITING = command("_writing.md").split("\n## Business Rules\n", 1)[1].split("\n## Plans\n", 1)[0]
MOVE = command("_move-rules.md")


class TheSection(unittest.TestCase):
    def test_the_form_shown_is_the_one_the_script_reads(self):
        entries, wrong = docs.agreed(WRITING.split("```markdown\n", 1)[1].split("```", 1)[0])
        self.assertEqual(([entry.kind for entry in entries], wrong), (["add", "change", "drop"], []))

    def test_the_spec_the_light_plan_and_the_fix_have_it(self):
        for name, heading in (("frg/specify.md", "## 3a. Business Rules"), ("_light-plan.md", "## Business Rules"), ("_fix-change.md", "### Business Rules")):
            text = command(name)
            self.assertIn(f"\n{heading}\n", text, name)
            self.assertIn('`_writing.md` → "Business Rules"', text, name)
            self.assertIsNotNone(docs.agreed_text(f"{heading}\nnone\n"), name)

    def test_the_user_reads_the_exact_words_in_the_message(self):
        self.assertRegex(WRITING, r"the message that asks for it holds every entry in its exact words, .*the words of today; no entry: one line")
        self.assertRegex(command("frg/light.md"), r"last the business rules, each word for word as in the plan, a changed or ended one with its words of today, or that there are none")
        approval = command("_approval.md")
        self.assertRegex(approval, r"the number of items and, for a spec, its business rules \(`_writing\.md`")
        self.assertRegex(approval, r"(?m)^- \*\*Spec sections\*\*.*business rules that are added, changed or ended, word for word")

    def test_only_a_confirmed_rule_that_changes_is_a_question_of_its_own(self):
        source = read("scripts", "forge", "project-docs.py")
        self.assertIn("so it needs a question of its own", source)
        for text in (WRITING, command("_approval.md")):
            self.assertIn("`a question of its own`", text)
        self.assertIn("marked `[confirmed]`", command("_task-forming.md"))

    def test_every_close_compares_the_words(self):
        for name, sign in (("frg/finalize.md", "`rules specs/<directory> --base <feature base>`"), ("_light-close.md", "`rules specs/<directory> --base <base>`"),
                           ("_fix-docs.md", "`rules .claude/wip.md --base "), ("frg/refresh-docs.md", "rules --base HEAD"), ("frg/onboard.md", "rules --base HEAD")):
            self.assertIn(sign, command(name), name)
        report = command("_project-docs.md").split("\n## The Report\n", 1)[1]
        self.assertIn('project-docs.py rules [<the text with "Business Rules">] --base', report)
        self.assertRegex(report, r"Neither is changed before the answer")


class TheMark(unittest.TestCase):
    def test_it_is_written_from_an_approved_text_and_never_silently_changed(self):
        rule = command("_project-docs.md").split("**The mark `[confirmed]`**", 1)[1].split("\n## ", 1)[0]
        for sign in ("written only from an approved text", "The approved words stand unchanged", "Never for a rule that you read in the code",
                     "Nobody rewords or drops a marked line", "leave the document unstamped", "`differs:`"):
            self.assertIn(sign, rule)

    def test_breaking_one_weighs_as_much_as_breaking_the_constitution(self):
        law = re.search(r"^1\. \*\*Constitution is law\*\*.*$", read(".claude", "rules", "forge.md"), re.M).group(0)
        self.assertRegex(law, r"`\[confirmed\]` .*breaking it is a constitution violation, unless the approved spec or plan")
        for path in ((".claude", "checklists", "spec-gate.md"), (".claude", "checklists", "plan-gate.md"), (".claude", "checklists", "task-review.md"),
                     (".claude", "templates", "agents", "code-reviewer.template.md"), (".claude", "commands", "_light-plan.md")):
            self.assertIn("`[confirmed]`", read(*path), path[-1])


class TheHome(unittest.TestCase):
    def test_a_new_constitution_invites_no_business_rule(self):
        template = read(".claude", "templates", "constitution.template.md")
        self.assertIn("## 5. Product Invariants [project-specific]", template)
        self.assertNotIn("Domain Rules", template)
        self.assertNotIn("from code, not confirmed", template)
        row = next(line for line in command("frg/constitute.md").splitlines() if line.startswith("| 5 | "))
        self.assertIn("No business rule of one area", row)

    def test_the_place_is_said_once_and_the_others_point_there(self):
        rules = read(".claude", "storage-rules.md").split("### Where a Rule Goes\n", 1)[1].split("**`CLAUDE.md`** holds", 1)[0]
        for sign in ("the first yes decides", "has no document, or no code yet", "the planning source", "in free form", "older project"):
            self.assertIn(sign, rules)
        for text in (read(".claude", "templates", "constitution.template.md"), command("frg/constitute.md"), MOVE):
            self.assertIn('"Where a Rule Goes"', text)

    def test_nothing_looks_for_business_rules_only_in_the_constitution(self):
        for base, _, names in os.walk(os.path.join(REPO, ".claude", "commands")):
            for name in set(names) - {"release.md"}:  # Forge's own, not installed
                text = read(base, name)
                self.assertNotRegex(text, r"Domain Rules \(Section 5\)|Section 5\.2|5\.[123] (Key Entities|Business Rules|External Contracts)", name)


class TheMove(unittest.TestCase):
    def test_it_is_an_option_that_does_nothing_else(self):
        self.assertRegex(command("frg/constitute.md"), r"`\$ARGUMENTS` is `--move-rules`\*\*: read `\.claude/commands/_move-rules\.md` and do that alone")
        self.assertIn('"Domain Rules"', command("frg/constitute.md"))

    def test_word_for_word_with_a_yes_compared_and_safe_to_stop(self):
        for sign in ("word for word", "a rule stands in one of the two places at every commit", "Then one question", "Commit the two together",
                     "project-docs.py moved --base <start>` exits 0", "Tags in square brackets do not go along", "Waits for its document", "True only for now, or not decided"):
            self.assertIn(sign, MOVE)
        for verb in re.findall(r"project-docs\.py (\w+)", MOVE):
            self.assertIn(f"project-docs.py {verb}", docs.__doc__)

    def test_afterwards_no_rule_is_delivered_twice(self):
        self.assertRegex(MOVE, r"\*\*Once only\*\*: go through the unmarked lines there, one by one. One that says the same as a moved rule, or as one that stays in the constitution, goes")
        self.assertIn('(chapter 5 is then called "Domain Rules") stands in Rules too, unmarked', command("_project-docs.md"))


if __name__ == "__main__":
    unittest.main()
