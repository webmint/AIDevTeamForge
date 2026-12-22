"""tools/merge_checklists.py updates only what the project left in the template's words.

Run: python3 -m unittest discover -s tests/tools -v
"""
import os
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TOOL = os.path.join(REPO, "tools", "merge_checklists.py")
NAME = os.path.join(".claude", "checklists", "task-review.md")
OLD = """# Checklist: task-review

**Gate**: on — set to `off` to skip
**Runs**: in the old command

## Items

- **TR-01** First rule. — seed
- **TR-02** Second rule. — seed
- **TR-03** Third rule. — field
- **TR-04** Fourth rule. — seed
"""
NEW = """# Checklist: task-review

**Gate**: on — set to `off` to skip
**Runs**: in the new command

## Items

- **TR-01** First rule, reworded. — seed
- **TR-02** Second rule, reworded. — seed
- **TR-04** Fourth rule. — seed
- **TR-05** Fifth rule. — field
- **TR-06** Sixth rule. — field
"""


def write(root, text):
    path = os.path.join(root, NAME)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


class MergeChecklistsTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.template, self.project = os.path.join(temp.name, "template"), os.path.join(temp.name, "project")
        os.makedirs(self.template)
        self.git("init", "-q")
        for text in (OLD, NEW):
            write(self.template, text)
            self.git("add", ".")
            self.git("-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qm", "x")

    def git(self, *args):
        subprocess.run(["git", "-C", self.template, *args], check=True, capture_output=True)

    def run_tool(self, project_text, *flags):
        write(self.project, project_text)
        done = subprocess.run([sys.executable, TOOL, self.template, self.project, *flags], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        with open(os.path.join(self.project, NAME), encoding="utf-8") as handle:
            return handle.read(), done.stdout

    def test_untouched_checklist_becomes_the_template(self):
        self.assertEqual(self.run_tool(OLD)[0], NEW)

    def test_project_text_and_switch_stay(self):
        mine = OLD.replace("**Gate**: on", "**Gate**: off").replace("Second rule.", "Second rule, our way.")
        mine += "- **TR-07** Our own rule. — escape PROJ-1/E2\n"
        text, report = self.run_tool(mine)
        self.assertIn("**Gate**: off", text)
        self.assertIn("- **TR-02** Second rule, our way. — seed", text)
        self.assertIn("- **TR-07** Our own rule. — escape PROJ-1/E2", text)
        self.assertIn("First rule, reworded.", text)
        self.assertNotIn("TR-03", text)
        self.assertIn("yours kept, the template's text differs: TR-02", report)

    def test_an_origin_the_project_added_is_kept(self):
        text, _ = self.run_tool(OLD.replace("First rule. — seed", "First rule. — seed; escape PROJ-1/E1"))
        self.assertIn("- **TR-01** First rule, reworded. — seed; escape PROJ-1/E1", text)

    def test_a_project_item_under_a_new_template_id_is_not_replaced(self):
        text, report = self.run_tool(OLD + "- **TR-05** Our own rule. — escape PROJ-1/E3\n")
        self.assertIn("- **TR-05** Our own rule.", text)
        self.assertNotIn("Fifth rule", text)
        self.assertIn("- **TR-06** Sixth rule.", text)
        self.assertIn("differs: TR-05", report)

    def test_dry_run_writes_nothing_and_a_second_run_changes_nothing(self):
        self.assertEqual(self.run_tool(OLD, "--dry-run")[0], OLD)
        text, report = self.run_tool(NEW)
        self.assertEqual((text, report), (NEW, ""))

    def test_without_history_nothing_changes(self):
        archive = tempfile.TemporaryDirectory()
        self.addCleanup(archive.cleanup)
        write(archive.name, NEW)
        self.template = archive.name
        text, report = self.run_tool(OLD)
        self.assertEqual(text, OLD)
        self.assertIn("not compared", report)


if __name__ == "__main__":
    unittest.main()
