"""Tests for .claude/hooks/forge/conductor-start.py (stdlib unittest; Python 3.9+).

The hook runs as a subprocess against throwaway project directories (git repositories, for the
walk-up and worktree cases).

Run: python3 -m unittest discover -s tests/hooks -v
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HOOK = os.path.join(REPO, ".claude", "hooks", "forge", "conductor-start.py")
FRAGMENT = os.path.join(REPO, ".claude", "hooks", "forge", "settings-hooks.json")
PAYLOAD = json.dumps({"hook_event_name": "SessionStart", "source": "startup", "session_id": "s-1"})


def git(*args, cwd):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True,
                   env={**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
                        "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com"})


class ConductorStartTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.proj = os.path.join(self.tmp, "proj")
        os.makedirs(os.path.join(self.proj, ".claude"))
        git("init", "-q", cwd=self.proj)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def config(self, value, raw=False):
        with open(os.path.join(self.proj, ".claude", "project-config.json"), "w") as fh:
            fh.write(value if raw else json.dumps(value))

    def run_hook(self, env_extra=None, cwd=None, stdin=PAYLOAD, project_dir=True):
        env = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_PROJECT_DIR", "FORGE_CONDUCTOR")}
        if project_dir:
            env["CLAUDE_PROJECT_DIR"] = self.proj
        env.update(env_extra or {})
        p = subprocess.run([sys.executable, HOOK], input=stdin, capture_output=True, text=True,
                           env=env, cwd=cwd or self.proj)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(p.stderr, "")
        return p.stdout

    def test_autonomous_prints_the_note(self):
        self.config({"DELIVERY_MODE": "autonomous"})
        out = self.run_hook()
        self.assertIn(".claude/commands/_door.md", out)
        self.assertNotIn("frg/conduct.md", out)  # the door names the way, also to the conductor
        self.assertIn("does not pass the door again", out)  # the note comes again after a compaction
        self.assertIn("another role", out)
        self.assertLessEqual(len(out), 1200)

    def test_value_is_matched_without_case(self):
        self.config({"DELIVERY_MODE": " Autonomous "})
        self.assertIn("conductor", self.run_hook())

    def test_silent_cases(self):
        cases = [
            ({"DELIVERY_MODE": "interactive"}, False),
            ({}, False),
            ({"DELIVERY_MODE": ["autonomous"]}, False),
            ({"DELIVERY_MODE": True}, False),
            ('["autonomous"]', True),
            ("{broken", True),
        ]
        for value, raw in cases:
            with self.subTest(value=value):
                self.config(value, raw=raw)
                self.assertEqual(self.run_hook(), "")

    def test_missing_config_is_silent(self):
        self.assertEqual(self.run_hook(), "")

    def test_env_opt_out(self):
        self.config({"DELIVERY_MODE": "autonomous"})
        self.assertEqual(self.run_hook({"FORGE_CONDUCTOR": "0"}), "")
        self.assertIn("conductor", self.run_hook({"FORGE_CONDUCTOR": "1"}))

    def test_project_found_from_cwd_when_env_unset(self):
        self.config({"DELIVERY_MODE": "autonomous"})
        sub = os.path.join(self.proj, "src", "deep")
        os.makedirs(sub)
        self.assertIn("conductor", self.run_hook(cwd=sub, project_dir=False))

    def test_walk_stops_at_the_git_toplevel(self):
        outer = os.path.join(self.tmp, ".claude")
        os.makedirs(outer, exist_ok=True)
        with open(os.path.join(outer, "project-config.json"), "w") as fh:
            json.dump({"DELIVERY_MODE": "autonomous"}, fh)
        self.assertEqual(self.run_hook(project_dir=False), "")

    def test_inside_a_git_worktree(self):
        self.config({"DELIVERY_MODE": "autonomous"})
        git("add", ".claude/project-config.json", cwd=self.proj)
        git("commit", "-q", "-m", "c", cwd=self.proj)
        wt = os.path.join(self.tmp, "wt")
        git("worktree", "add", "-q", "--detach", wt, cwd=self.proj)
        self.assertIn("conductor", self.run_hook(cwd=wt, project_dir=False))

    def test_stdin_empty_or_present(self):
        self.config({"DELIVERY_MODE": "autonomous"})
        self.assertIn("conductor", self.run_hook(stdin=""))
        self.assertIn("conductor", self.run_hook(stdin=PAYLOAD))

    def test_fragment_registers_the_hook_on_session_start(self):
        with open(FRAGMENT) as fh:
            groups = json.load(fh)["hooks"]["SessionStart"]
        commands = [h["command"] for g in groups for h in g["hooks"]]
        self.assertEqual(len([c for c in commands if "conductor-start.py" in c]), 1)
        group = next(g for g in groups if any("conductor-start.py" in h["command"] for h in g["hooks"]))
        self.assertNotIn("matcher", group)
        self.assertTrue(all(c.endswith("2>/dev/null || true") for c in commands if "conductor-start.py" in c))


if __name__ == "__main__":
    unittest.main()
