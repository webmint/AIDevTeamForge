"""Tests for .claude/hooks/forge/session-model.py (stdlib unittest; Python 3.9+).

Run: python3 -m unittest discover -s tests/hooks -v
"""
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FOLDER = os.path.join(REPO, ".claude", "hooks", "forge")
HOOK = os.path.join(FOLDER, "session-model.py")
CALL = "python3 scripts/forge/session-tier.py light"


class SessionModelTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.project = os.path.join(temp.name, "my project")
        self.note = os.path.join(self.project, ".claude", ".gate-logs", "session-model.json")
        os.makedirs(self.project)

    def run_hook(self, command=CALL, with_env=True, **fields):
        payload = {"session_id": "s1", "tool_name": "Bash", "tool_input": {"command": command}, "cwd": self.project, **fields}
        env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}
        if with_env:
            env["CLAUDE_PROJECT_DIR"] = self.project
        done = subprocess.run([sys.executable, "-S", HOOK], input=json.dumps(payload), capture_output=True, text=True, env=env,
                              cwd=self.project)
        self.assertEqual((done.returncode, done.stdout, done.stderr), (0, "", ""))
        if not os.path.exists(self.note):
            return None
        with open(self.note, encoding="utf-8") as handle:
            return json.load(handle)

    def test_it_hands_over_what_it_saw(self):
        seen = self.run_hook(model="claude-opus-5-6", effort={"level": "high"})
        self.assertLess(abs(time.time() - seen.pop("time")), 60)
        self.assertEqual(seen, {"session": "s1", "model": "claude-opus-5-6", "effort": "high", "subagent": False})

    def test_what_it_did_not_see_is_empty(self):
        for fields in ({}, {"model": None, "effort": None}, {"model": 5, "effort": "high"}, {"effort": {"level": ["x"]}}):
            with self.subTest(fields=fields):
                seen = self.run_hook(**fields)
                self.assertEqual((seen["model"], seen["effort"]), ("", ""))

    def test_a_subagent_is_known_by_its_id(self):
        self.assertTrue(self.run_hook(agent_id="a1", agent_type="runner")["subagent"])
        self.assertFalse(self.run_hook(agent_type="reviewer")["subagent"])  # a session started with --agent

    def test_other_commands_leave_no_trace(self):
        self.assertIsNone(self.run_hook("git status"))
        self.assertIsNone(self.run_hook("ls", tool_input=None))

    def test_each_call_writes_the_file_anew(self):
        self.run_hook(model="claude-opus-5-6")
        size = os.path.getsize(self.note)
        for _ in range(3):
            self.assertEqual(self.run_hook(f"cd . && {CALL}", model="claude-opus-5-7", with_env=False)["model"], "claude-opus-5-7")
        self.assertLess(abs(os.path.getsize(self.note) - size), 10)
        self.assertEqual(os.listdir(os.path.dirname(self.note)), ["session-model.json"])

    def test_git_ignores_the_file(self):
        with open(os.path.join(REPO, ".gitignore"), encoding="utf-8") as handle:
            self.assertIn(".claude/.gate-logs/\n", handle.read())

    def test_it_is_registered_before_bash(self):
        with open(os.path.join(FOLDER, "settings-hooks.json"), encoding="utf-8") as handle:
            groups = json.load(handle)["hooks"]["PreToolUse"]
        hits = [(g["matcher"], h) for g in groups for h in g["hooks"] if "session-model.py" in h["command"]]
        self.assertEqual([matcher for matcher, _ in hits], ["Bash"])
        self.assertIn("run-hook.sh", hits[0][1]["command"])
        self.assertIn("timeout", hits[0][1])


if __name__ == "__main__":
    unittest.main()
