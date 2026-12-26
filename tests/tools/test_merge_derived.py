"""tools/merge_derived.py brings an agent or CLAUDE.md up to its template and never loses a line of the project's.

Run: python3 -m unittest discover -s tests/tools -v
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TOOL = os.path.join(REPO, "tools", "merge_derived.py")
SOURCE, TARGET = ".claude/templates/agents/ops.template.md", ".claude/agents/ops.md"
OLD = """---
name: ops
model: {{MODEL}}
tools: Read, Edit, Write
---

You run {{NAME}}.

## Paths

{{PATHS}}

## Rules

1. Read the existing pipelines before you change one
2. Test every change in a branch before merging to {{BRANCH}}
3. Pin the versions of every dependency in the pipeline
4. Keep each pipeline short, for the developer who waits

- The pipeline runs on every push to {{BRANCH}} and on tags
"""
NEW = OLD.replace("tools: Read, Edit, Write", "tools: Read, Bash").replace(
    "3. Pin the versions of every dependency in the pipeline\n", "3. Pin the versions of every dependency in the pipeline by digest, never by tag\n").replace(
    "4. Keep each pipeline short, for the developer who waits\n", "4. Never print a secret\n").replace("- The pipeline runs on every push to {{BRANCH}} and on tags", "- The pipeline runs on every pull request")
CONFIG = {"MODEL": "sonnet", "NAME": "shop", "PATHS": "- `src/`", "BRANCH": "main"}


def filled(text, **values):
    for key, value in {**CONFIG, **values}.items():
        text = text.replace("{{%s}}" % key, value)
    return text


class MergeDerivedTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = temp.name
        self.template, self.project = os.path.join(temp.name, "template"), os.path.join(temp.name, "project")
        os.makedirs(self.template)
        self.git("init", "-q")
        self.write(self.template, ".claude/rules/forge.md", "# Rules\n")
        self.ship(OLD)
        self.ship(NEW)

    def git(self, *args):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args], cwd=self.template, check=True, capture_output=True)

    def ship(self, text):
        self.write(self.template, SOURCE, text)
        self.git("add", "-A")
        self.git("commit", "-qm", "c")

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

    def merge(self, mine, baseline=None, config=None, code=0, new=None):
        """(the merged file, the pairs left to the user, what the tool printed)."""
        config = {**CONFIG, **(config or {})}
        self.write(self.project, TARGET, mine)
        self.write(self.root, "base", filled(OLD) if baseline is None else baseline)
        self.write(self.root, "new", filled(self.read(self.template, SOURCE) if new is None else new, **config))
        self.write(self.root, "config", json.dumps(config))
        choices = os.path.join(self.root, "choices")
        if os.path.exists(choices):
            os.remove(choices)
        at = lambda name: os.path.join(self.root, name)
        done = subprocess.run([sys.executable, TOOL, self.template, self.project, SOURCE, TARGET, "--config", at("config"), "--baseline",
                               at("base"), "--new", at("new"), "--choices", choices], capture_output=True, text=True)
        self.assertEqual(done.returncode, code, done.stdout + done.stderr)
        pairs = [json.loads(line) for line in self.read(self.root, "choices").splitlines()] if os.path.exists(choices) else []
        text = self.read(self.project, TARGET)
        self.assertNotRegex(text, r"(?m)^(<<<<<<<|=======|>>>>>>>|\|\|\|\|\|\|\|)")
        return text, [(one["yours"], one["forges"]) for one in pairs], done.stdout

    def test_an_unedited_file_becomes_the_new_template(self):
        self.assertEqual(self.merge(filled(OLD))[:2], (filled(NEW), []))
        self.assertEqual(self.read(self.root, "base"), filled(NEW))

    def test_a_project_line_that_also_stands_in_the_baseline_stays(self):
        ours = "- The pipeline runs on pull requests only; a merge into `main` deploys"
        mine = filled(OLD).replace("- The pipeline runs on every push to main and on tags", ours)
        text, _, _ = self.merge(mine, baseline=mine)
        self.assertIn(ours, text)
        self.assertIn("4. Never print a secret", text)

    def test_a_project_line_in_the_baseline_that_the_template_never_touched_stays(self):
        ours = "1. Read the runbook of the house first"
        mine = filled(OLD).replace("1. Read the existing pipelines before you change one", ours)
        self.assertEqual(self.merge(mine, baseline=mine)[:2], (filled(NEW).replace("1. Read the existing pipelines before you change one", ours), []))

    def test_added_lines_and_forges_changes_beside_them_need_nobody(self):
        mine = filled(OLD).replace("- The pipeline runs", "5. Deploys go through the release job\n6. Friday is no release day\n\n- The pipeline runs")
        text, pairs, _ = self.merge(mine)
        self.assertEqual(pairs, [])
        for line in ("5. Deploys go through the release job\n6. Friday is no release day\n", "4. Never print a secret\n\n5. Deploys", "on every pull request"):
            self.assertIn(line, text)

    def test_tools_take_both_changes(self):
        text, pairs, _ = self.merge(filled(OLD).replace("tools: Read, Edit, Write", "tools: Read, Edit, Write, mcp__figma__*"))
        self.assertIn("tools: Read, Bash, mcp__figma__*\n", text)
        self.assertEqual(pairs, [])

    def test_a_new_last_item_of_forge_comes_before_a_section_of_ours(self):
        self.ship(NEW + "- A failed run tells the team\n")
        section = "\n## Ours\n\n- Deploys by hand\n"
        for mine in (filled(OLD), filled(NEW)):
            self.assertEqual(self.merge(mine + section)[0], filled(NEW) + "- A failed run tells the team\n" + section)

    def test_a_field_written_anew_is_still_that_field(self):
        text, _, _ = self.merge(filled(OLD).replace("tools: Read, Edit, Write", "tools: Read, mcp__figma__*, mcp__tracker__*, mcp__browser__*"))
        self.assertIn("tools: Read, Bash, mcp__figma__*, mcp__tracker__*, mcp__browser__*\n", text)
        self.assertEqual(text.count("tools:"), 1)

    def test_an_older_wording_of_forge_goes_where_the_template_is_back_at_the_text_before(self):
        self.ship(OLD)
        text, _, _ = self.merge(filled(OLD).replace("4. Keep each pipeline short, for the developer who waits", "4. Never print a secret"))
        self.assertEqual(text, filled(OLD))

    def test_two_changes_in_different_places_of_a_line(self):
        text, pairs, _ = self.merge(filled(OLD).replace("3. Pin the versions", "3. Pin and list the versions"))
        self.assertIn("3. Pin and list the versions of every dependency in the pipeline by digest, never by tag\n", text)
        self.assertEqual(pairs, [])

    def test_a_line_both_changed_in_one_place_keeps_ours_and_is_named(self):
        ours = "3. Pin the versions of every dependency in the pipeline by its tag"
        text, pairs, _ = self.merge(filled(OLD).replace("3. Pin the versions of every dependency in the pipeline", ours))
        self.assertIn(ours + "\n4. Never print a secret\n", text)
        self.assertEqual(pairs, [(ours, "3. Pin the versions of every dependency in the pipeline by digest, never by tag")])

    def test_a_line_the_project_deleted_stays_deleted(self):
        text, _, _ = self.merge(filled(OLD).replace("3. Pin the versions of every dependency in the pipeline\n", ""))
        self.assertNotIn("Pin the versions", text)
        self.assertIn("2. Test every change in a branch before merging to main\n4. Never print a secret\n", text, "its numbers are the project's")

    def test_a_newer_text_of_forge_carried_over_by_hand_is_forges(self):
        """The baseline is two releases old, and the project already took a line of the release between."""
        self.ship(NEW.replace("4. Never print a secret", "4. Never print or store a secret in the pipeline"))
        mine = filled(OLD).replace("4. Keep each pipeline short, for the developer who waits", "4. Never print a secret") + "\n## Ours\n\n- Deploys by hand\n"
        text, pairs, _ = self.merge(mine)
        self.assertEqual((text, pairs), (filled(self.read(self.template, SOURCE)) + "\n## Ours\n\n- Deploys by hand\n", []))

    def test_values_come_from_the_config_and_a_replaced_one_is_named(self):
        text, _, said = self.merge(filled(OLD), config={"BRANCH": "dev", "PATHS": "- `app/`"})
        self.assertIn("before merging to dev", text)
        self.assertIn("VALUE|2. Test every change in a branch before merging to main", said)
        text, pairs, said = self.merge(filled(OLD, PATHS="- `src/`\n- `lib/` (ours)"), config={"PATHS": "- `app/`"})
        self.assertIn("- `lib/` (ours)", text, "a value edited in the file is the project's later word")
        self.assertEqual(pairs, [])

    def test_forges_change_arrives_in_a_line_with_a_value_that_changed_too(self):
        self.ship(OLD.replace("You run {{NAME}}.", "You run {{NAME}}, and every pipeline that belongs to it."))
        self.ship(OLD.replace("You run {{NAME}}.", "You run {{NAME}}, and you know why each pipeline is there."))
        baseline = filled(OLD).replace("You run shop.", "You run the shop of Ann, and every pipeline that belongs to it.")
        mine = baseline.replace("the shop of Ann", "the shop")
        text, pairs, _ = self.merge(mine, baseline=baseline, config={"NAME": "the shop"})
        self.assertIn("You run the shop, and you know why each pipeline is there.", text)
        self.assertEqual(pairs, [])

    def test_a_value_that_only_the_file_still_has_stays(self):
        """The file was edited from an older config, and the baseline and the config hold other words."""
        text, _, _ = self.merge(filled(OLD, PATHS="- `src/` the shop\n- `lib/` the rest\n- `old/`"), baseline=filled(OLD, PATHS="- `src/`\n- `old/`"),
                                config={"PATHS": "- `src/` the shop\n- `lib/` the rest"})
        for line in ("- `src/` the shop", "- `lib/` the rest"):
            self.assertIn(line, text)

    def test_line_ends_and_the_last_one_stay(self):
        mine = filled(OLD).replace("\n", "\r\n")
        self.assertEqual(self.merge(mine)[0], filled(NEW).replace("\n", "\r\n"))
        self.assertEqual(self.merge(filled(OLD).rstrip("\n"))[0], filled(NEW).rstrip("\n"))

    def test_a_code_block_of_ours_stays_whole(self):
        block = "\n## Ours\n\n```\nmake deploy\n```\n"
        mine = filled(OLD).replace("- The pipeline runs on every push to main and on tags\n", "- The pipeline runs on every push to main and on tags\n" + block)
        self.assertTrue(self.merge(mine)[0].endswith("- The pipeline runs on every pull request\n" + block))

    def test_a_second_merge_changes_nothing(self):
        ours = "3. Pin the versions of every dependency in the pipeline by its tag"
        first = self.merge(filled(OLD).replace("3. Pin the versions of every dependency in the pipeline", ours) + "\n## Ours\n\n- Deploys by hand\n")[0]
        self.assertEqual(self.merge(first, baseline=filled(NEW))[:2], (first, []))

    def test_without_a_git_history_the_baseline_is_the_start(self):
        subprocess.run(["rm", "-rf", os.path.join(self.template, ".git")], check=True)
        text, pairs, _ = self.merge(filled(OLD).replace("3. Pin the versions of every", "3. Pin all versions of every") + "\n- Ours\n")
        self.assertIn("4. Never print a secret", text)
        self.assertTrue(text.endswith("\n- Ours\n"))

    def test_the_nearest_shipped_text_of_an_edited_copy(self):
        self.write(self.root, "copy", OLD.replace("{{BRANCH}}", "dev"))
        done = subprocess.run([sys.executable, TOOL, "--nearest", self.template, SOURCE, os.path.join(self.root, "copy")], capture_output=True, text=True)
        self.assertEqual(done.stdout, OLD)


if __name__ == "__main__":
    unittest.main()
