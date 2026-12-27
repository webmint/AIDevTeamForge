"""tools/finish_update.py writes what an update leaves to the user into one file with one question.

Run: python3 -m unittest discover -s tests/tools -v
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TOOL = os.path.join(REPO, "tools", "finish_update.py")
NAMES = [{"kind": "name", "old": "run-task", "new": "/frg:implement"}, {"kind": "name", "old": "plan", "new": "/frg:plan"},
         {"kind": "name", "old": "tidy", "new": ""}, {"kind": "path", "old": ".claude/commands/plan.md", "new": ".claude/commands/frg/plan.md"},
         {"kind": "moved", "name": "Key Rules"}]


class FinishUpdateTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root, self.template, self.project = temp.name, os.path.join(temp.name, "template"), os.path.join(temp.name, "project")
        self.write(self.template, ".claude/template-manifest.json", json.dumps({"templateOwned": {"patterns": [".claude/rules/forge.md", "scripts/forge/**"]}}))
        self.git("init", "-q")
        self.write(self.template, ".claude/rules/forge.md", "Forge's old text\n")
        self.git("add", "-A")
        self.git("commit", "-qm", "c")
        self.write(self.project, "README.md", "# Shop\n")

    def git(self, *args):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args], cwd=self.template, check=True, capture_output=True)

    @staticmethod
    def write(root, name, text):
        path = os.path.join(root, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)

    def finish(self, *records):
        """(what is printed, the text of the file)."""
        self.write(self.root, "bus", "".join(json.dumps(one) + "\n" for one in records))
        backup = os.path.join(self.project, ".claude/.update-backup/x")
        done = subprocess.run([sys.executable, TOOL, self.template, self.project, backup, os.path.join(self.root, "bus")], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        path = os.path.join(backup, "to-finish.md")
        if not os.path.exists(path):
            return done.stdout.strip(), None
        with open(path, encoding="utf-8") as handle:
            return done.stdout.strip(), handle.read()

    def test_nothing_left_writes_nothing(self):
        self.assertEqual(self.finish(*NAMES, {"kind": "map", "text": "x"}), ("", None))
        self.assertFalse(os.path.exists(os.path.join(self.project, ".claude")))

    def test_old_names_are_listed_by_file_and_line_and_never_changed(self):
        guide = "Start with /run-task.\n\nThen /tidy it; see `.claude/commands/plan.md`.\n\nCLAUDE.md → \"Key Rules\" says so. The page /plan and /run-task/x stay.\n"
        self.write(self.project, "docs/guide.md", guide)
        self.write(self.project, "CLAUDE.md", "Run /plan, not /frg:plan or src/plan.\n")
        for name in ("specs/001-a/plan.md", "docs/decisions/1.md", "CHANGELOG.md", "scripts/forge/x.py", ".claude/rules/forge.md"):
            self.write(self.project, name, "/run-task .claude/commands/plan.md\n")
        said, text = self.finish(*NAMES)
        self.assertEqual(said, "LEFT|0|2|.claude/.update-backup/x/to-finish.md|")
        self.assertIn("- `docs/guide.md`: `/run-task` → `/frg:implement` (line 1); `/tidy` → gone (line 3); `.claude/commands/plan.md` → "
                      "`.claude/commands/frg/plan.md` (line 3); `CLAUDE.md → Key Rules` → `.claude/rules/forge.md → Key Rules` (line 5)", text)
        self.assertIn("write them so:\n`CLAUDE.md`. Other", text)
        self.assertEqual(sum(line.startswith("- `") for line in text.splitlines()), 1)
        self.assertNotIn("One question", text)
        with open(os.path.join(self.project, "docs/guide.md"), encoding="utf-8") as handle:
            self.assertEqual(handle.read(), guide)

    def test_every_file_is_searched_or_named(self):
        subprocess.run(["git", "init", "-q", self.project], check=True)
        for name in ("docs/довідка.md", "docs/exchange-rates.md", "docs/closed.md"):
            self.write(self.project, name, "Start with /run-task.\n")
        os.chmod(os.path.join(self.project, "docs/closed.md"), 0)
        said, text = self.finish(*NAMES)
        self.assertIn("`docs/довідка.md`", text)
        self.assertIn("`docs/exchange-rates.md`", text)
        if os.geteuid():
            self.assertIn("UNREAD|docs/closed.md: Permission denied", said)

    def test_a_client_folder_with_its_own_repository_is_not_searched(self):
        for name in ("docs/a.md", "client/docs/a.md", "client/.git/HEAD"):
            self.write(self.project, name, "Start with /run-task.\n")
        text = self.finish(*NAMES)[1]
        self.assertIn("`docs/a.md`", text)
        self.assertNotIn("client/", text)

    def test_a_pair_written_again_after_a_stop_stands_once(self):
        one = {"kind": "line", "file": "a.md", "yours": "ours — a", "forges": "theirs"}
        self.finish(one)
        with open(os.path.join(self.root, "bus"), "a", encoding="utf-8") as bus:   # as jq writes it when it carries it over
            bus.write(json.dumps(one, ensure_ascii=False, separators=(",", ":")) + "\n")
        backup = os.path.join(self.project, ".claude/.update-backup/x")
        done = subprocess.run([sys.executable, TOOL, self.template, self.project, backup, os.path.join(self.root, "bus")], capture_output=True, text=True)
        self.assertEqual(done.stdout.split("|")[1], "1")

    def test_all_pairs_stand_under_one_question(self):
        said, text = self.finish(
            {"kind": "rule", "file": "CLAUDE.md", "part": "P", "yours": "- The plan approves itself", "forges": "- The user approves the plan"},
            {"kind": "line", "file": ".claude/agents/a.md", "yours": "ours a", "forges": "theirs a"},
            {"kind": "item", "file": ".claude/checklists/c.md", "key": "TR-05", "at": "TR-40", "new_id": "TR-905", "yours": "- ours i", "forges": "- theirs i"},
            {"kind": "back", "part": "P", "forges": "2. Lint"}, {"kind": "setting", "text": "S1"}, {"kind": "setting", "text": "S1"},
            {"kind": "value", "file": "CLAUDE.md", "yours": "pnpm e2e", "forges": "npm e2e"},
            {"kind": "line", "file": ".claude/agents/a.md", "yours": "tools: A", "forges": "tools: A, B", "note": "Forge's list also has B"})
        self.assertEqual(said.split("|")[1:3], ["7", "0"])
        self.assertTrue(said.endswith("|CLAUDE.md, .claude/agents/a.md, .claude/checklists/c.md"), said)
        self.assertEqual(text.count("One question"), 1)
        self.assertIn("no answer means none", text)
        for sign in ("- ours: - The plan approves itself\n- Forge's: - The user approves the plan", "- ours: ours a\n- Forge's: theirs a",
                     "```\nTR-05 TR-40\n```", "Beside ours: `TR-05 TR-905`", "- 2. Lint", "- S1", "- ours: pnpm e2e\n- the config's: npm e2e", "- Forge's: tools: A, B\n- Forge's list also has B"):
            self.assertIn(sign, text)

    def test_a_replaced_file_counts_only_when_somebody_had_edited_it(self):
        for name, body in (("b/old.md", "Forge's old text\n"), ("b/mine.md", "Forge's old text\nand ours\n")):
            self.write(self.project, name, body)
        untouched, edited = ({"kind": "replaced", "file": ".claude/rules/forge.md", "at": at} for at in ("b/old.md", "b/mine.md"))
        self.assertEqual(self.finish(untouched), ("", None))
        self.assertIn("- `.claude/rules/forge.md`, our copy: `b/mine.md`", self.finish(untouched, edited)[1])

    def test_a_gate_the_update_broke_is_named_with_the_present_heading(self):
        self.write(self.project, "scripts/forge/check-enforcement-map.py",
                   "print('enforcement-map: Q-1: gate text `### 1.6: Open Themes Touched` is not in any gate file that is on')\nprint('enforcement-map: old')\nraise SystemExit(1)\n")
        self.write(self.project, ".claude/commands/frg/plan.md", "### 1.4: Open Themes Touched\n### 1.5: Other\n")
        said, text = self.finish({"kind": "map", "text": "enforcement-map: old"})
        self.assertEqual(said.split("|")[1:3], ["0", "1"])
        self.assertIn("is on; the heading is now `### 1.4: Open Themes Touched`", text)
        self.assertNotIn("- old", text)

    def test_a_file_kept_edited_says_how_to_finish_it(self):
        _, text = self.finish({"kind": "conflict", "file": "a.md", "at": "b/conflicts/a.md"}, {"kind": "unmerged", "file": "c.md", "at": "b/conflicts/c.md"})
        self.assertIn("copy `b/conflicts/a.md.baseline` to `.claude/.baseline/a.md`.", text)
        self.assertIn("delete `.claude/.baseline/c.md.unmerged`", text)


if __name__ == "__main__":
    unittest.main()
