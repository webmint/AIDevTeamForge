"""Tests for .claude/hooks/forge/session-model.py (stdlib unittest; Python 3.9+).

Run: python3 -m unittest discover -s tests/hooks -v
"""
import json
import os
import shutil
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
        self.note = os.path.join(self.project, ".claude", ".gate-logs", "session-model-s1.json")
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
        self.assertEqual(os.listdir(os.path.dirname(self.note)), ["session-model-s1.json"])

    def test_each_session_has_its_own_note_under_a_safe_name(self):
        self.run_hook()
        self.run_hook(session_id="../../s 2")
        self.run_hook(session_id="")
        self.assertEqual(sorted(os.listdir(os.path.dirname(self.note))), ["session-model-______s_2.json", "session-model-s1.json"])

    def test_notes_older_than_a_day_go_but_not_what_is_not_a_note(self):
        folder = os.path.dirname(self.note)
        os.makedirs(folder)
        old = ("session-model-a.json", "session-as-is-a.json", "session-as-is-s1.json", "session-model-a.json.12", "gate-timing.tsv", "unit.log")
        for name in old + ("session-model-b.json",):
            open(os.path.join(folder, name), "w", encoding="utf-8").close()
            if name in old:
                os.utime(os.path.join(folder, name), (time.time() - 90000,) * 2)
        self.run_hook()
        self.assertEqual(sorted(os.listdir(folder)),  # the answer of the running session holds as long as it runs
                         ["gate-timing.tsv", "session-as-is-s1.json", "session-model-b.json", "session-model-s1.json", "unit.log"])

    def git(self, *args):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args], cwd=self.project, check=True, capture_output=True)

    def test_in_a_worktree_entered_in_mid_session_the_script_sees_the_note(self):
        scripts = os.path.join(self.project, "scripts", "forge")
        os.makedirs(os.path.join(scripts, "deep"))
        shutil.copy(os.path.join(REPO, "scripts", "forge", "session-tier.py"), scripts)
        open(os.path.join(scripts, "deep", "keep"), "w", encoding="utf-8").close()
        self.git("init", "-q")
        self.git("add", "-A")
        self.git("commit", "-qm", "c")
        tree = os.path.join(os.path.dirname(self.project), "a tree")
        self.git("worktree", "add", "-q", "-b", "t", tree)
        for cwd in (tree, os.path.join(tree, "scripts", "forge", "deep")):
            shutil.rmtree(os.path.join(tree, ".claude"), ignore_errors=True)
            self.assertEqual(self.run_hook(model="claude-sonnet-5-5", effort={"level": "medium"}, cwd=cwd)["model"], "claude-sonnet-5-5")
            done = subprocess.run([sys.executable, "scripts/forge/session-tier.py", "light"], cwd=tree, capture_output=True, text=True,
                                  env={**os.environ, "CLAUDE_CODE_SESSION_ID": "s1"})
            self.assertEqual(done.returncode, 1, done.stdout)

    def test_another_repository_without_the_script_gets_no_note(self):
        other = os.path.join(self.project, "client")
        os.makedirs(os.path.join(other, ".git"))
        os.makedirs(os.path.join(self.project, "scripts", "forge"))
        open(os.path.join(self.project, "scripts", "forge", "session-tier.py"), "w", encoding="utf-8").close()
        self.assertIsNotNone(self.run_hook(cwd=other))
        self.assertEqual(os.listdir(other), [".git"])
        self.assertIsNotNone(self.run_hook(cwd=os.path.join(self.project, "gone")))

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

    def test_an_answer_in_use_grows_no_older(self):
        """The user's answer is written once: each note of its session keeps it for another day."""
        path = os.path.join(self.project, ".claude", ".gate-logs", "session-as-is-s1.json")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("{}")
        os.utime(path, (time.time() - 90000,) * 2)
        self.run_hook(session_id="s1")
        self.assertLess(time.time() - os.path.getmtime(path), 60)


if __name__ == "__main__":
    unittest.main()
