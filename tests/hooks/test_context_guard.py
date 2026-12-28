"""Tests for .claude/hooks/forge/context-guard.py (stdlib unittest; Python 3.9+).

Run: python3 -m unittest discover -s tests/hooks -v
"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HOOK = os.path.join(REPO, ".claude", "hooks", "forge", "context-guard.py")

spec = importlib.util.spec_from_file_location("context_guard", HOOK)
guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guard)


def assistant(tokens, sidechain=False):
    return {"type": "assistant", "isSidechain": sidechain,
            "message": {"usage": {"input_tokens": tokens, "cache_creation_input_tokens": 0,
                                  "cache_read_input_tokens": 0, "output_tokens": 0}}}


class Env:
    """Temporarily set or clear environment variables."""

    def __init__(self, **values):
        self.values = values
        self.saved = {}

    def __enter__(self):
        for key, value in self.values.items():
            self.saved[key] = os.environ.get(key)
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = str(value)

    def __exit__(self, *exc):
        for key, value in self.saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


CLEAN = dict(FORGE_CONTEXT_WINDOW=None, FORGE_CONTEXT_WARN=None, FORGE_CONTEXT_STOP=None)


class ContextGuardTest(unittest.TestCase):
    def transcript(self, entries):
        fd, path = tempfile.mkstemp(suffix=".jsonl")
        with os.fdopen(fd, "w") as f:
            for entry in entries:
                f.write(json.dumps(entry) + "\n")
        self.addCleanup(os.remove, path)
        return path

    def run_hook(self, path, off=False, **env):
        """The hook in a project and a home without settings; off: compaction switched off."""
        full = {k: v for k, v in os.environ.items() if not k.startswith(("FORGE_CONTEXT", "DISABLE_"))}
        empty = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, empty)
        full.update({"CLAUDE_CONFIG_DIR": empty, "CLAUDE_PROJECT_DIR": empty}, **{k: str(v) for k, v in env.items()})
        if off:
            full["DISABLE_AUTO_COMPACT"] = "1"
        proc = subprocess.run([sys.executable, HOOK], input=json.dumps({"transcript_path": path}),
                              capture_output=True, text=True, env=full)
        return proc.returncode, proc.stdout

    def test_counts_latest_main_session_turn_and_skips_sidechains(self):
        path = self.transcript([assistant(1000), assistant(5000), assistant(99999, sidechain=True),
                                {"type": "user", "message": {"content": "x"}}])
        self.assertEqual(guard.last_sizes(path)[0], 5000)

    def test_default_window_thresholds(self):
        with Env(**CLEAN):
            self.assertEqual(guard.thresholds(), (187_500, 212_500))

    def test_messages_below_at_and_above_each_limit(self):
        """Where compaction is switched off. One limit: it never jumps, and no size above it is silent."""
        cases = [(187_499, None), (187_500, "Wind down"), (187_501, "Wind down"),
                 (212_499, "Wind down"), (212_500, "STOP"), (212_501, "STOP"),
                 (249_999, "STOP"), (250_001, "STOP"), (400_000, "STOP"), (1_000_001, "STOP"), (3_000_000, "STOP")]
        with Env(**CLEAN):
            for tokens, wanted in cases:
                with self.subTest(tokens=tokens):
                    out = guard.message_for(tokens)
                    if wanted is None:
                        self.assertIsNone(out)
                        continue
                    text = out["hookSpecificOutput"]["additionalContext"]
                    self.assertIn(wanted, text)
                    self.assertIn("(stop at 212k)", text)
                    self.assertNotIn("FORGE_CONTEXT", text)

    def test_a_context_above_an_own_window_still_stops(self):
        with Env(**dict(CLEAN, FORGE_CONTEXT_WINDOW=400_000)):
            self.assertIsNone(guard.message_for(299_999))
            for tokens in (340_000, 400_001, 2_000_000):
                self.assertIn("(stop at 340k)", guard.message_for(tokens)["hookSpecificOutput"]["additionalContext"])

    def test_absolute_overrides(self):
        with Env(FORGE_CONTEXT_WINDOW=None, FORGE_CONTEXT_WARN=100, FORGE_CONTEXT_STOP=200):
            self.assertEqual(guard.thresholds(), (100, 200))

    def test_one_absolute_limit_moves_the_other(self):
        for env, wanted in ((dict(FORGE_CONTEXT_STOP=600_000), (529_411, 600_000)),
                            (dict(FORGE_CONTEXT_STOP=600_000, FORGE_CONTEXT_WINDOW=1_000_000), (529_411, 600_000)),
                            (dict(FORGE_CONTEXT_WARN=400_000), (400_000, 453_333))):
            with Env(**dict(CLEAN, **env)):
                self.assertEqual(guard.thresholds(), wanted)

    def test_values_with_a_suffix_or_separators(self):
        for value, window in (("400k", 400_000), ("1M", 1_000_000), ("400_000", 400_000), ("400,000", 400_000), ("lots", 250_000), ("0", 250_000)):
            with Env(**dict(CLEAN, FORGE_CONTEXT_WINDOW=value)):
                self.assertEqual(guard.thresholds()[1], int(window * 0.85), value)

    def test_the_size_from_before_a_compaction_does_not_count(self):
        boundary = {"type": "system", "subtype": "compact_boundary", "isSidechain": False}
        path = self.transcript([assistant(300_000), boundary, {"type": "user", "message": {"content": "summary"}}])
        self.assertEqual(guard.last_sizes(path)[0], 0)
        self.assertEqual(self.run_hook(path), (0, ""))
        self.assertEqual(guard.last_sizes(self.transcript([assistant(300_000), boundary, assistant(40_000)])), (40_000, 0))
        side = dict(boundary, isSidechain=True)
        self.assertEqual(guard.last_sizes(self.transcript([assistant(300_000), side])), (300_000, 0))

    def test_silent_below_warn(self):
        code, out = self.run_hook(self.transcript([assistant(10_000)]))
        self.assertEqual((code, out), (0, ""))

    def test_wind_down_message(self):
        code, out = self.run_hook(self.transcript([assistant(200_000)]), off=True)
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertNotIn("systemMessage", data)
        self.assertIn("Wind down", data["hookSpecificOutput"]["additionalContext"])

    def test_stop_message(self):
        code, out = self.run_hook(self.transcript([assistant(300_000)]), off=True)
        data = json.loads(out)
        self.assertIn("STOP at the nearest safe point", data["hookSpecificOutput"]["additionalContext"])
        self.assertIn("systemMessage", data)

    def test_a_stop_below_the_default_warning_still_stops(self):
        out = self.run_hook(self.transcript([assistant(120_000)]), off=True, FORGE_CONTEXT_STOP=100_000)[1]
        self.assertIn("STOP at the nearest safe point", json.loads(out)["hookSpecificOutput"]["additionalContext"])

    def test_nothing_is_stopped_where_claude_code_compacts_by_itself(self):
        self.assertEqual(self.run_hook(self.transcript([assistant(212_499)])), (0, ""))
        for tokens in (212_500, 300_000):
            data = json.loads(self.run_hook(self.transcript([assistant(tokens)]))[1])
            told = data["hookSpecificOutput"]["additionalContext"]
            self.assertNotIn("systemMessage", data)
            for part in (".claude/delivery-status.md", ".claude/session-state.md", "Then work on", "Do not stop, and do not ask the user for /compact"):
                self.assertIn(part, told)
            self.assertNotRegex(told, "STOP|Wind down")

    def test_the_note_comes_once_per_step_and_again_after_a_compaction(self):
        def told(*sizes):
            return bool(self.run_hook(self.transcript([assistant(size) for size in sizes]))[1])
        self.assertTrue(told(211_000, 213_000))
        self.assertFalse(told(213_000, 216_000))
        self.assertTrue(told(216_000, 221_000))
        self.assertFalse(told(221_000, 229_999))
        boundary = {"type": "system", "subtype": "compact_boundary", "isSidechain": False}
        self.assertTrue(self.run_hook(self.transcript([assistant(214_000), boundary, assistant(215_000)]))[1])

    def test_several_records_of_one_turn_are_one_turn(self):
        def turn(tokens, name):
            entry = assistant(tokens)
            entry["message"]["id"] = name
            return entry
        path = self.transcript([turn(209_000, "m1"), turn(214_000, "m2"), turn(214_000, "m2")])
        self.assertEqual(guard.last_sizes(path), (214_000, 209_000))
        self.assertTrue(self.run_hook(path)[1])

    def test_the_report_says_which_of_the_two_holds(self):
        with tempfile.TemporaryDirectory() as config:
            folder = os.path.join(config, "projects", "-p")
            os.makedirs(folder)
            with open(os.path.join(folder, "mine.jsonl"), "w") as f:
                f.write(json.dumps(assistant(1000)) + "\n")
            env = {k: v for k, v in os.environ.items() if not k.startswith(("FORGE_CONTEXT", "DISABLE_"))}
            env.update(CLAUDE_CONFIG_DIR=config, CLAUDE_PROJECT_DIR="/p")
            for more, wanted in (({}, "compacts by itself, note from 212k"), ({"DISABLE_COMPACT": "1"}, "switched off: warn 187k, stop 212k")):
                done = subprocess.run([sys.executable, HOOK, "--report"], capture_output=True, text=True, env={**env, **more})
                self.assertIn(wanted, done.stdout)

    def test_silent_inside_a_subagent(self):
        payload = json.dumps({"transcript_path": self.transcript([assistant(300_000)]), "agent_id": "A1"})
        proc = subprocess.run([sys.executable, HOOK], input=payload, capture_output=True, text=True)
        self.assertEqual((proc.returncode, proc.stdout), (0, ""))

    def test_report_prefers_the_current_session(self):
        with tempfile.TemporaryDirectory() as config:
            folder = os.path.join(config, "projects", "-p")
            os.makedirs(folder)
            for name, tokens in (("mine", 1000), ("other", 2000)):
                with open(os.path.join(folder, name + ".jsonl"), "w") as f:
                    f.write(json.dumps(assistant(tokens)) + "\n")
            os.utime(os.path.join(folder, "mine.jsonl"), (1, 1))
            for session, wanted in (("mine", "mine"), ("gone", "other"), (None, "other")):
                with Env(CLAUDE_CONFIG_DIR=config, CLAUDE_PROJECT_DIR="/p", CLAUDE_CODE_SESSION_ID=session):
                    self.assertEqual(os.path.basename(guard.newest_transcript()), wanted + ".jsonl")

    def light(self, status, age=3600):
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root)
        os.makedirs(os.path.join(root, ".git"))
        os.makedirs(os.path.join(root, "specs", "001-a"))
        with open(os.path.join(root, ".git", "HEAD"), "w") as f:
            f.write("ref: refs/heads/spec/001-a\n")
        page = os.path.join(root, "specs", "001-a", "light-plan.md")
        with open(page, "w") as f:
            f.write(f"# a\n**Status**: {status}\n")
        os.utime(page, (time.time() - age,) * 2)
        return root

    def said(self, root, tokens, **env):
        path = self.transcript([assistant(tokens)])
        done = subprocess.run([sys.executable, HOOK], input=json.dumps({"transcript_path": path, "cwd": root}), capture_output=True,
                              text=True, env={**{k: v for k, v in os.environ.items() if not k.startswith(("FORGE_", "DISABLE_"))}, "CLAUDE_PROJECT_DIR": root, **env})
        return done.stdout

    def test_a_light_task_is_told_to_update_its_page_and_never_to_stop(self):
        for status in ("Open", "Approved by user (2026-01-01)"):
            root = self.light(status)
            self.assertEqual(self.said(root, 190_000), "")
            told = self.said(root, 215_000)
            self.assertIn("Bring specs/001-a/light-plan.md up to date", told)
            self.assertIn("Do not stop, and do not ask the user for /compact", told)
            self.assertNotIn("STOP", told)

    def test_a_page_just_written_gets_no_note(self):
        self.assertEqual(self.said(self.light("Open", age=5), 215_000), "")

    def test_the_stop_stays_where_compaction_is_switched_off(self):
        self.assertNotIn("STOP", self.said(self.light("Full path (2026-01-01)"), 215_000))
        for name in ("DISABLE_COMPACT", "DISABLE_AUTO_COMPACT"):
            self.assertIn("STOP", self.said(self.light("Open"), 215_000, **{name: "1"}))

    def test_compaction_switched_off_in_a_settings_file(self):
        root, home = self.light("Open"), tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, home)
        os.makedirs(os.path.join(root, ".claude"))

        def write(folder, name, value):
            with open(os.path.join(folder, name), "w") as f:
                f.write(value)
        env = {"CLAUDE_CONFIG_DIR": home}
        write(home, "settings.json", '{"autoCompactEnabled": false}')
        self.assertIn("STOP", self.said(root, 215_000, **env))
        write(os.path.join(root, ".claude"), "settings.json", '{"autoCompactEnabled": true}')  # the project wins over the user
        self.assertNotIn("STOP", self.said(root, 215_000, **env))
        write(os.path.join(root, ".claude"), "settings.local.json", '{"autoCompactEnabled": false}')  # and the local file over both
        self.assertIn("STOP", self.said(root, 215_000, **env))
        write(os.path.join(root, ".claude"), "settings.local.json", "broken")
        self.assertNotIn("STOP", self.said(root, 215_000, **env))

    def test_a_closed_light_task_is_told_nothing(self):
        self.assertEqual(self.said(self.light("Complete"), 215_000), "")

    def test_window_env(self):
        code, out = self.run_hook(self.transcript([assistant(300_000)]), FORGE_CONTEXT_WINDOW=1_000_000)
        self.assertEqual(out, "")

    def test_never_fails_on_garbage(self):
        proc = subprocess.run([sys.executable, HOOK], input="not json", capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(proc.stdout, "")

    def test_missing_transcript_is_silent(self):
        code, out = self.run_hook("/nonexistent/transcript.jsonl")
        self.assertEqual((code, out), (0, ""))


if __name__ == "__main__":
    unittest.main()
