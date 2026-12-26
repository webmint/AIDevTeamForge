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
    with open(path, "wb") as handle:
        handle.write(text if isinstance(text, bytes) else text.encode("utf-8"))


def read_bytes(root):
    with open(os.path.join(root, NAME), "rb") as handle:
        return handle.read()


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

    def test_the_template_item_comes_once_the_project_frees_its_id(self):
        _text, report = self.run_tool(OLD + "- **TR-05** Our own rule. — escape PROJ-1/E3\n")
        self.assertIn("give yours another id to get the template's: TR-05", report)
        text, _report = self.run_tool(OLD + "- **TR-95** Our own rule. — escape PROJ-1/E3\n")
        self.assertIn("Fifth rule", text)
        self.assertIn("- **TR-95** Our own rule.", text)

    def test_dry_run_writes_nothing_and_a_second_run_changes_nothing(self):
        self.assertEqual(self.run_tool(OLD, "--dry-run")[0], OLD)
        text, report = self.run_tool(NEW)
        self.assertEqual((text, report), (NEW, ""))

    def test_line_ends_and_odd_bytes_of_the_project_stay(self):
        mine = OLD.replace("\n", "\r\n").encode("utf-8") + b"note one\x0ctwo \xe9 \xe2\x80\xa8 three\r\n"
        write(self.project, mine)
        done = subprocess.run([sys.executable, TOOL, self.template, self.project], capture_output=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        after = read_bytes(self.project)
        self.assertIn(b"note one\x0ctwo \xe9 \xe2\x80\xa8 three\r\n", after)
        self.assertIn(b"- **TR-01** First rule, reworded. \xe2\x80\x94 seed\r\n", after)
        self.assertEqual(after.count(b"\n"), after.count(b"\r\n"))

    def test_a_removed_item_with_a_project_origin_stays(self):
        text, report = self.run_tool(OLD.replace("Third rule. — field", "Third rule. — field; escape PROJ-9/E4"))
        self.assertIn("- **TR-03** Third rule. — field; escape PROJ-9/E4", text)
        self.assertIn("differs: TR-03", report)

    def test_an_item_the_project_deleted_does_not_come_back(self):
        text, _ = self.run_tool(OLD)
        kept = "\n".join(l for l in text.split("\n") if "TR-05" not in l)
        self.assertEqual(self.run_tool(kept), (kept, ""))

    def test_the_old_file_is_backed_up(self):
        backup = os.path.join(os.path.dirname(self.project), "backup")
        self.run_tool(OLD, "--backup", backup)
        self.assertEqual(read_bytes(backup), OLD.encode("utf-8"))

    @unittest.skipIf(os.geteuid() == 0, "root writes read-only files")
    def test_a_file_that_cannot_be_written_is_reported_and_unchanged(self):
        write(self.project, OLD)
        os.chmod(os.path.join(self.project, NAME), 0o444)
        done = subprocess.run([sys.executable, TOOL, self.template, self.project], capture_output=True, text=True)
        self.assertEqual(done.returncode, 1)
        self.assertIn("task-review.md: not updated", done.stdout)
        self.assertEqual(read_bytes(self.project), OLD.encode("utf-8"))
        self.assertEqual([n for n in os.listdir(os.path.dirname(os.path.join(self.project, NAME))) if n.startswith("tmp")], [])

    def test_a_shallow_clone_changes_nothing(self):
        shallow = os.path.join(os.path.dirname(self.project), "shallow")
        subprocess.run(["git", "clone", "-q", "--depth", "1", "file://" + self.template, shallow], check=True)
        self.template = shallow
        text, report = self.run_tool(OLD)
        self.assertEqual(text, OLD)
        self.assertIn("not compared", report)

    def test_without_history_nothing_changes(self):
        archive = tempfile.TemporaryDirectory()
        self.addCleanup(archive.cleanup)
        write(archive.name, NEW)
        self.template = archive.name
        text, report = self.run_tool(OLD)
        self.assertEqual(text, OLD)
        self.assertIn("not compared", report)


class ReleasedChecklists(unittest.TestCase):
    """What the template adds to a checklist arrives in a project installed from an earlier release."""

    RELEASE = "6718c21"  # 1.81.2

    def test_every_header_line_arrives(self):
        """The merge adds new items, but a header line only as the successor of an old one."""
        sys.path.insert(0, os.path.dirname(TOOL))
        self.addCleanup(sys.path.remove, os.path.dirname(TOOL))
        import merge_checklists as tool
        folder = os.path.join(REPO, tool.FOLDER)
        for name in sorted(n for n in os.listdir(folder) if n.endswith(".md")):
            done = subprocess.run(["git", "-C", REPO, "show", f"{self.RELEASE}:{tool.FOLDER}/{name}"], capture_output=True, text=True, encoding="utf-8")
            if done.returncode:
                self.skipTest("no full git history")
            old, new = done.stdout, tool.read(os.path.join(folder, name))
            shipped = ({k: {b} for k, (b, _o) in tool.items(old).items()}, {k: {o} for k, (_b, o) in tool.items(old).items()}, set(tool.headers(old).values()))
            merged = tool.merge(old, new, shipped, set())[0]
            self.assertEqual(set(tool.headers(new).values()) - set(tool.headers(merged).values()), set(), name)


if __name__ == "__main__":
    unittest.main()
