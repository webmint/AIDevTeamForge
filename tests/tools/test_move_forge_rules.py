"""tools/move_forge_rules.py takes Forge's rules out of CLAUDE.md only where they are in Forge's own words.

Run: python3 -m unittest discover -s tests/tools -v
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TOOL = os.path.join(REPO, "tools", "move_forge_rules.py")
TEMPLATE = ".claude/templates/CLAUDE.template.md"
BASELINE = ".claude/.baseline/CLAUDE.md"
RULES = ".claude/rules/forge.md"
HEAD = "# CLAUDE.md\n\nThis file provides guidance.\n\n"
OLD = HEAD + """## Overview

**Name**: {{NAME}}

## Key Rules

### Always
1. **Read first** — read a file before you change it
2. **Lint** — linting must pass before the task is complete

### Never
1. **Never guess** — if unsure how code works, read it

## Commit Convention

### Rules
- Short titles

## Storage

All artifacts live in the root, NOT inside `{{SOURCE_ROOT}}`.

## References

- [Memory](x)
"""
OLDER = OLD.replace("2. **Lint** — linting must pass before the task is complete\n", "")
LINE = f"Forge's rules are in `{RULES}`.\n\n"
NEW = HEAD + LINE + "## Overview\n\n**Name**: {{NAME}}\n\n## Commit Convention\n\n### Rules\n- Short titles\n\n## References\n\n- [Memory](x)\n"
FORGE = "# Forge Rules\n\n## Key Rules\n\n### Always\n1. **Read first, new**\n\n### Never\n1. **Never guess**\n\n## Storage\n\nIn the root.\n"


def filled(text):
    return text.replace("{{NAME}}", "shop").replace("{{SOURCE_ROOT}}", "client-app")


class MoveForgeRulesTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.template, self.project = os.path.join(temp.name, "template"), os.path.join(temp.name, "project")
        self.backup = os.path.join(temp.name, "backup")
        os.makedirs(self.template)
        self.git("init", "-q")
        for text in (OLDER, OLD, NEW):
            self.write(self.template, TEMPLATE, text)
            self.write(self.template, RULES, FORGE)
            self.git("add", "-A")
            self.git("commit", "-qm", "c")
        self.write(self.project, RULES, FORGE)

    def git(self, *args):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args], cwd=self.template, check=True,
                       capture_output=True)

    @staticmethod
    def write(root, name, text):
        path = os.path.join(root, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)

    @staticmethod
    def read(root, name):
        with open(os.path.join(root, name), encoding="utf-8", newline="") as handle:
            return handle.read()

    def move(self, *flags, code=0):
        done = subprocess.run([sys.executable, TOOL, self.template, self.project, *flags], capture_output=True, text=True)
        self.assertEqual(done.returncode, code, done.stdout + done.stderr)
        return done.stdout.splitlines()

    def given(self, claude, baseline=None):
        self.write(self.project, "CLAUDE.md", claude)
        if baseline is not None:
            self.write(self.project, BASELINE, baseline)

    def claude(self):
        return self.read(self.project, "CLAUDE.md")

    def test_a_clean_file_becomes_the_new_template(self):
        self.given(filled(OLD), filled(OLD))
        self.assertEqual(self.move("--backup", self.backup), ["MOVED|Key Rules → Always", "MOVED|Key Rules → Never", "MOVED|Storage"])
        self.assertEqual(self.claude(), filled(NEW))
        self.assertEqual(self.read(self.project, BASELINE), filled(OLD), "the merge that follows needs it")
        self.assertEqual(self.read(self.backup, "CLAUDE.md"), filled(OLD))

    def test_an_older_shipped_text_and_no_baseline(self):
        self.given(filled(OLDER))
        self.assertEqual(len(self.move()), 3)
        self.assertEqual(self.claude(), filled(NEW))
        self.assertFalse(os.path.exists(os.path.join(self.project, BASELINE)))

    def moved(self):
        """(what is printed, the project's lines with Forge's present rule on the same thing, rules that come back)."""
        path = os.path.join(self.backup, "choices")
        os.makedirs(self.backup, exist_ok=True)
        if os.path.exists(path):
            os.remove(path)
        said = self.move("--backup", self.backup, "--choices", path)
        found = [json.loads(line) for line in self.read(self.backup, "choices").splitlines()]
        return said, [(one["yours"], one["forges"]) for one in found if one["kind"] == "rule"], [one["forges"] for one in found if one["kind"] == "back"]

    def test_own_lines_stay_and_forges_leave(self):
        edited = filled(OLD).replace("read it\n", "read it, OUR WORDS\n2. **No merge on Friday** says the team\n")
        self.given(edited, filled(OLD))
        said, pairs, back = self.moved()
        self.assertEqual(said, ["MOVED|Key Rules → Always", "MOVED|Storage", "KEPT|Key Rules → Never"])
        ours = "1. **Never guess** — if unsure how code works, read it, OUR WORDS"
        self.assertIn(f"## Key Rules\n\n### Never\n{ours}\n2. **No merge on Friday** says the team\n\n## Commit", self.claude())
        self.assertNotIn("### Always", self.claude())
        self.assertEqual((pairs, back), ([(ours, "1. **Never guess**")], []), "only a rule that forge.md has too is a question")
        self.write(self.project, BASELINE, filled(NEW))   # as the merge leaves it
        self.assertEqual(self.moved(), ([], [], []), "nothing is named twice")

    def test_a_rule_added_under_forges_heading_stays_alone(self):
        self.given(filled(OLD).replace("## Commit", "3. **Ours** and nobody else's, for this project only\n\n## Commit"), filled(OLD))
        said, pairs, _ = self.moved()
        self.assertIn("KEPT|Key Rules → Never", said)
        self.assertIn("### Never\n\n3. **Ours**", self.claude())
        self.assertNotIn("Never guess", self.claude())
        self.assertEqual(pairs, [])

    def test_what_an_own_line_hangs_on_stays(self):
        self.given(filled(OLD).replace("read it\n", "read it\n   - and ask Ann, who wrote most of the old ledger\n"), filled(OLD))
        self.moved()
        self.assertIn("1. **Never guess** — if unsure how code works, read it\n   - and ask Ann", self.claude())

    def test_forge_rules_under_another_heading_leave(self):
        self.given(filled(OLD).replace("## Key Rules", "## House rules").replace("### Always", "### Do").replace("### Never\n", "### Avoid\n7. **Ours** and nobody else's\n"), filled(OLD))
        said, _, _ = self.moved()
        self.assertEqual([line for line in said if "House" in line], ["MOVED|House rules → Do", "KEPT|House rules → Avoid"])
        self.assertIn("## House rules\n\n### Avoid\n7. **Ours** and nobody else's\n", self.claude())
        self.assertNotIn("Never guess", self.claude())

    def test_a_part_translated_whole_is_not_lost_silently(self):
        self.given(filled(OLD).replace("### Never\n1. **Never guess** — if unsure how code works, read it", "### Nie\n1. **Nie raten**"), filled(OLD))
        said, _, back = self.moved()
        self.assertEqual((said[-1], back), ("BACK|Key Rules → Never", ["1. **Never guess**"]))
        self.assertIn("1. **Nie raten**", self.claude())

    def test_a_deleted_rule_is_named_once_and_only_when_forge_still_has_it(self):
        ours = "9. **Ours** and nobody else's, for this project only\n"
        self.given(filled(OLD).replace("1. **Never guess** — if unsure how code works, read it\n", ours).replace(
            "2. **Lint** — linting must pass before the task is complete\n", ours), filled(OLD))
        said, _, back = self.moved()
        self.assertEqual([line for line in said if line.startswith("BACK")], ["BACK|Key Rules → Never"])
        self.assertEqual(back, ["1. **Never guess**"])
        self.write(self.project, BASELINE, filled(NEW))
        self.assertEqual(self.moved(), ([], [], []))

    def test_a_section_of_the_project_that_shares_a_name_is_passed_over(self):
        own = filled(NEW).replace("## References", "## Storage\n\nBuild artifacts go to the bucket.\n\n## Key Rules\n\nTwo facts.\n\n## References")
        for baseline in (filled(NEW), None):
            self.given(own, baseline)
            self.assertEqual(self.move("--backup", self.backup), [])
            self.assertEqual(self.claude(), own)
            self.assertFalse(os.path.exists(self.backup))

    def test_own_text_that_got_into_the_baseline_stays(self):
        own = filled(OLD).replace("## Commit", "8. **OUR RULE** never merge on Friday\n\n## Commit")
        self.given(own, own)
        self.assertIn("KEPT|Key Rules → Never", self.move())
        self.assertIn("8. **OUR RULE**", self.claude())

    def test_sections_and_parts_of_the_project_stay(self):
        own = filled(OLD).replace("## Commit Convention", "### Team\n- Ours\n\n## Commit Convention").replace("## References", "## Deploy\n\nBy hand.\n\n## References")
        self.given(own, filled(OLD))
        self.assertEqual([line for line in self.move() if not line.startswith("MOVED")], [])
        for text in ("## Key Rules\n\n### Team\n- Ours\n", "## Deploy\n\nBy hand.\n", "### Rules\n- Short titles"):
            self.assertIn(text, self.claude())

    def test_what_only_looks_like_a_code_fence(self):
        for text in ("```npm test``` runs all\n", "~~~\n```\n~~~\n", "````\n```\n````\n", "```\nx\n``` \n"):
            with self.subTest(text=text):
                self.given(filled(OLD).replace("**Name**: shop\n", "**Name**: shop\n\n" + text), filled(OLD))
                self.assertEqual(len(self.move()), 3)

    def test_a_heading_inside_a_code_block_is_text(self):
        self.given(filled(OLD).replace("## References", "## Notes\n\n```\n## Key Rules\n\n### Never\n1. **Never guess**\n```\n\n## References"), filled(OLD))
        self.move()
        self.assertIn("```\n## Key Rules\n\n### Never\n1. **Never guess**\n```", self.claude())

    def test_windows_line_ends(self):
        self.given(filled(OLD).replace("\n", "\r\n"), filled(OLD))
        self.assertEqual(len(self.move()), 3)
        self.assertEqual(self.claude().replace("\r\n", "\n"), filled(NEW))

    def test_without_a_git_history_nothing_is_moved(self):
        os.rename(os.path.join(self.template, ".git"), os.path.join(self.template, "gone"))
        self.given(filled(OLD), filled(OLD))
        self.assertIn("no full git history", self.move(code=1)[0])
        self.assertEqual((self.claude(), self.read(self.project, BASELINE)), (filled(OLD), filled(OLD)))

    def test_a_code_block_of_ours_in_a_moved_section_stays_whole(self):
        """Forge's part has a block too, so a fence alone does not tell whose it is."""
        forges = "\n```\n{\n  make lint\n}\n```\n"
        old = OLD.replace("is complete\n", "is complete\n" + forges)
        for text in (old, NEW):
            self.write(self.template, TEMPLATE, text)
            self.git("commit", "-qam", "c")
        block = "\n```\n{\n  make deploy\n}\n```\n"
        self.given(filled(old).replace(forges, forges + block), filled(old))
        self.move()
        self.assertIn("### Always\n" + block, self.claude())
        self.assertNotIn("make lint", self.claude())

    def test_a_part_in_our_own_words_is_put_to_the_user(self):
        """The heading is ours too, so neither the baseline nor Forge's old texts have this part."""
        ours = "1. **Never guess** here"
        self.given(filled(OLD).replace("### Never\n1. **Never guess** — if unsure how code works, read it", "### Forbidden\n" + ours), filled(OLD))
        choices = self.backup + "-choices"
        self.move("--choices", choices)
        self.assertIn(ours, self.claude())
        with open(choices, encoding="utf-8") as handle:
            self.assertIn(ours, [json.loads(line).get("yours") for line in handle])

    def test_left_alone(self):
        for text in ("# Demo\n\nMine.\n", filled(NEW)):
            self.given(text)
            self.assertEqual(self.move(), [])
            self.assertEqual(self.claude(), text)
        os.remove(os.path.join(self.project, "CLAUDE.md"))
        self.assertEqual(self.move(), [])

    def test_nothing_leaves_before_the_rules_file_is_there(self):
        self.given(filled(OLD), filled(OLD))
        self.write(self.project, RULES, "")
        self.move(code=1)
        self.assertEqual(self.claude(), filled(OLD))


if __name__ == "__main__":
    unittest.main()
