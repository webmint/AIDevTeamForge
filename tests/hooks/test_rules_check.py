"""Tests for .claude/hooks/forge/rules-check.py (stdlib unittest; Python 3.9+).

Run: python3 -m unittest discover -s tests/hooks -v
"""
import json
import os
import shlex
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FOLDER = os.path.join(REPO, ".claude", "hooks", "forge")
HOOK = os.path.join(FOLDER, "rules-check.py")


class RulesCheckTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.project = os.path.join(temp.name, "my project")
        self.rules = os.path.join(self.project, ".claude", "rules", "forge.md")
        os.makedirs(os.path.dirname(self.rules))

    def write(self, text):
        with open(self.rules, "w", encoding="utf-8") as handle:
            handle.write(text)

    def git(self, *args):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args], cwd=self.project, check=True,
                       capture_output=True)

    def run_hook(self, with_env=True, payload="{}"):
        env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}
        if with_env:
            env["CLAUDE_PROJECT_DIR"] = self.project
        done = subprocess.run([sys.executable, HOOK], input=payload, capture_output=True, text=True, env=env, cwd=self.project)
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        return json.loads(done.stdout) if done.stdout else None

    def test_silent_when_the_rules_are_there(self):
        self.write("# Forge Rules\n")
        self.assertIsNone(self.run_hook())
        self.assertIsNone(self.run_hook(with_env=False))

    def test_missing_or_empty_warns_the_user_and_tells_claude(self):
        for text in (None, "", " \n\n"):
            with self.subTest(text=text):
                if text is not None:
                    self.write(text)
                out = self.run_hook()
                self.assertIn(".claude/rules/forge.md is missing or empty", out["systemMessage"])
                self.assertIn(f"./update.sh {shlex.quote(self.project)}", out["systemMessage"])
                self.assertEqual(out["hookSpecificOutput"]["hookEventName"], "SessionStart")
                self.assertIn("tell the user", out["hookSpecificOutput"]["additionalContext"])

    def test_the_git_command_it_gives_restores_the_file(self):
        self.write("# Forge Rules\n")
        self.git("init", "-q")
        self.git("add", "-A")
        self.git("commit", "-qm", "c")
        for broken in (lambda: os.remove(self.rules), lambda: self.write("")):
            broken()
            command = self.run_hook()["systemMessage"].split("\n")[-1]
            self.assertIn("checkout HEAD -- .claude/rules/forge.md", command)
            subprocess.run(command, shell=True, check=True, capture_output=True)
            self.assertIsNone(self.run_hook())

    def test_an_empty_file_in_the_last_commit_is_not_offered(self):
        self.write("")
        self.git("init", "-q")
        self.git("add", "-A")
        self.git("commit", "-qm", "c")
        self.assertIn("update.sh", self.run_hook()["systemMessage"])

    def light(self, page, source="compact", branch="spec/001-a"):
        """What the hook tells Claude at this start, with this page on this branch."""
        for rel, text in ((".git/HEAD", f"ref: refs/heads/{branch}\n"), ("specs/001-a/light-plan.md", page)):
            os.makedirs(os.path.dirname(os.path.join(self.project, rel)), exist_ok=True)
            with open(os.path.join(self.project, rel), "w", encoding="utf-8") as handle:
                handle.write(text)
        out = self.run_hook(payload=json.dumps({"hook_event_name": "SessionStart", "source": source}))
        return out["hookSpecificOutput"]["additionalContext"] if out else ""

    def test_after_a_compaction_an_open_light_task_is_told_to_read_its_page_and_rules_again(self):
        self.write("# Forge Rules\n")
        page = "# a\n**Status**: Approved by user (2026-01-01)\n\n## Files\n- src/a.ts (new) \u2014 x\n"
        told = self.light(page)
        self.assertIn("specs/001-a/light-plan.md", told)
        self.assertIn("light-step.py rules specs/001-a", told)
        self.assertLess(len(told), 900)
        forming = self.light("# a\n**Status**: Open\n")  # no files yet: there are no rules to read
        self.assertIn("specs/001-a/light-plan.md", forming)
        self.assertNotIn("light-step.py", forming)
        for args in ((page, "startup"), (page, "resume"), (page.replace("Approved by user (2026-01-01)", "Complete"),), (page, "compact", "main")):
            self.assertEqual(self.light(*args), "", args[1:])
        os.remove(self.rules)
        both = self.light(page)
        self.assertIn("light-step.py rules specs/001-a", both)
        self.assertIn("missing or empty", both)

    def test_registered_for_every_session_start(self):
        with open(os.path.join(FOLDER, "settings-hooks.json"), encoding="utf-8") as handle:
            groups = json.load(handle)["hooks"]["SessionStart"]
        hits = [g for g in groups for h in g["hooks"] if "rules-check.py" in h["command"]]
        self.assertEqual(len(hits), 1)
        self.assertNotIn("matcher", hits[0])


if __name__ == "__main__":
    unittest.main()
