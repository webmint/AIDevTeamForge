"""Tests for .claude/hooks/forge/own_agent.py (stdlib unittest; Python 3.9+).

Run: python3 -m unittest discover -s tests/hooks -v
"""
import os
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPT = os.path.join(REPO, ".claude", "hooks", "forge", "own_agent.py")


class OwnAgentTest(unittest.TestCase):
    def found(self, **files):
        with tempfile.TemporaryDirectory() as folder:
            for name, text in files.items():
                path = os.path.join(folder, *name.split("__")) + ".md"
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "w", encoding="utf-8") as handle:
                    handle.write(text)
            done = subprocess.run([sys.executable, SCRIPT, folder, "runner"], capture_output=True, text=True, check=True)
            return done.stdout.strip()

    def test_the_projects_own_agent_is_found_by_name_or_file(self):
        self.assertEqual(self.found(team__a="---\nname: 'runner'\ndescription: x\n---\n"), "team/a.md")
        self.assertEqual(self.found(runner="no frontmatter"), "runner.md")

    def test_forges_agent_a_baseline_and_a_mention_are_not(self):
        self.assertEqual(self.found(runner="---\n# Forge-owned: x\nname: runner\n---\n"), "")
        self.assertEqual(self.found(**{".baseline__a": "---\nname: runner\n---\n"}), "")
        self.assertEqual(self.found(a="---\nname: test-runner\n---\nname: runner\n"), "")

    def test_a_missing_folder(self):
        done = subprocess.run([sys.executable, SCRIPT, "/nonexistent/agents", "runner"], capture_output=True, text=True)
        self.assertEqual((done.returncode, done.stdout.strip()), (0, ""))


if __name__ == "__main__":
    unittest.main()
