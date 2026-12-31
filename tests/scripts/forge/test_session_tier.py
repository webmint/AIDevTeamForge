"""Tests for scripts/forge/session-tier.py (stdlib unittest; Python 3.9+).

Run: python3 -m unittest discover -s tests/scripts/forge -p 'test_session_tier.py'
"""
import datetime
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
SCRIPT = os.path.join(REPO, "scripts", "forge", "session-tier.py")
HOOK = os.path.join(REPO, ".claude", "hooks", "forge", "session-model.py")
TODAY = datetime.date.today().isoformat()
OPUS, SONNET = "claude-opus-5-6", "claude-sonnet-5-5"


class SessionTierTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.project = temp.name

    def write(self, path, text):
        path = os.path.join(self.project, path)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)

    def config(self, **keys):
        self.write(".claude/project-config.json", json.dumps(keys))

    def plan(self, status, head=""):
        self.write("specs/001-a/light-plan.md", f"# a\n**Status**: {status}\n{head}\n## Ticket\n> **Status**: Complete\n")

    def saw(self, model=OPUS, effort="high", session="s1", age=0, **more):
        self.write(".claude/.gate-logs/session-model.json", json.dumps(
            {"session": session, "model": model, "effort": effort, "subagent": False, "time": time.time() - age, **more}))

    def run_script(self, *args, session="s1", **env):
        base = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE")}
        if session:
            base["CLAUDE_CODE_SESSION_ID"] = session
        done = subprocess.run([sys.executable, SCRIPT, *args, "--project", self.project], capture_output=True, text=True,
                              env={**base, **env}, cwd=self.project)
        self.assertNotIn("Traceback", done.stderr)
        return done.returncode, done.stdout + done.stderr

    # What fits

    def test_the_planning_tier_and_above_are_fine(self):
        for model, effort in ((OPUS, "high"), (OPUS, "max"), ("claude-fable-5-2", "xhigh"), ("eu.anthropic.claude-opus-5-6-v1:0", "high"),
                              ("claude-opus-4-6[1m]", "high")):
            with self.subTest(model=model, effort=effort):
                self.saw(model, effort)
                code, out = self.run_script("light")
                self.assertEqual(code, 0)
                self.assertEqual(out.strip().splitlines()[1:], [f"**Planned by**: {model}, {effort}, {TODAY}"])

    def test_every_command_plans(self):
        self.saw(SONNET, "medium")
        for command in ("light", "decompose", "research", "specify", "plan", "fix"):
            self.assertEqual(self.run_script(command)[0], 1, command)
        self.assertEqual(self.run_script("review")[0], 2)

    def test_only_light_has_a_plan_with_a_head(self):
        self.saw()
        code, out = self.run_script("plan", "specs/001-a")
        self.assertEqual(code, 0)
        self.assertNotIn("**", out)
        self.assertEqual(len(out.strip().splitlines()), 1)

    def test_an_approved_plan_is_built_by_any_session(self):
        self.saw("claude-haiku-5-5", "low")
        self.plan("Approved by user (2026-12-31)")
        code, out = self.run_script("light", "specs/001-a/")
        self.assertEqual((code, out.strip().splitlines()[-1]), (0, f"**Built by**: claude-haiku-5-5, low, {TODAY}"))
        self.plan("Complete")
        code, out = self.run_script("light", "specs/001-a")
        self.assertEqual(code, 0)
        self.assertNotIn("**", out)  # the work is closed: nothing is written any more

    def test_every_other_state_is_planning(self):
        self.saw(SONNET, "high")
        self.assertEqual(self.run_script("light", "specs/none")[0], 1)
        for status in ("Open", "Declined (2026-12-31): x", "Full path (2026-12-31)", ""):
            self.plan(status)
            self.assertEqual(self.run_script("light", "specs/001-a")[0], 1, status)
        self.plan("Approved by user (2026-12-31)")
        self.assertEqual(self.run_script("plan", "specs/001-a")[0], 1)

    def test_a_line_that_stands_there_is_not_printed_again(self):
        self.saw()
        self.plan("Open", f"**Planned by**: {OPUS}, high, {TODAY}")
        code, out = self.run_script("light", "specs/001-a")
        self.assertEqual(code, 0)
        self.assertNotIn("**Planned by**: ", out)
        self.assertIn("already", out)
        self.saw(OPUS, "xhigh")
        self.assertIn(f"**Planned by**: {OPUS}, xhigh, {TODAY}", self.run_script("light", "specs/001-a")[1])

    # What is below

    def test_both_below(self):
        self.saw(SONNET, "medium")
        code, out = self.run_script("light")
        self.assertEqual(code, 1)
        for text in (SONNET, "medium", "`claude --model opus --effort high`", "the same request", "`/model`", "`/effort`", "`s`",
                     "this session only", "Enter", "as it is"):
            self.assertIn(text, out)
        self.assertNotIn("**Planned by**", out)

    def test_only_what_is_below_is_named(self):
        self.saw(OPUS, "medium")
        code, out = self.run_script("light")
        self.assertEqual(code, 1)
        self.assertIn("`/effort`", out)
        self.assertNotIn("/model", out)
        self.saw(SONNET, "high")
        code, out = self.run_script("light")
        self.assertEqual(code, 1)
        self.assertIn("`/model`", out)
        self.assertNotIn("/effort", out)

    def test_the_project_chooses_the_planning_model(self):
        self.config(MODEL_THINK="sonnet")
        self.saw(SONNET, "high")
        self.assertEqual(self.run_script("light")[0], 0)
        self.config(MODEL_THINK="claude-fable-5-2")
        self.saw(OPUS, "high")
        code, out = self.run_script("light")
        self.assertEqual(code, 1)
        self.assertIn("`claude --model claude-fable-5-2 --effort high`", out)

    def test_a_planning_model_without_a_family_compares_the_effort_only(self):
        for think, command in (("inherit", "`claude --effort high`"), ("our-planner", "`claude --model our-planner --effort high`")):
            self.config(MODEL_THINK=think)
            self.saw("claude-haiku-5-5", "high")
            self.assertEqual(self.run_script("light")[0], 0, think)
            self.saw("some-model", "low")
            code, out = self.run_script("light")
            self.assertEqual(code, 1)
            self.assertIn(command, out)

    def test_a_config_that_cannot_be_used_leaves_the_default(self):
        self.saw(SONNET, "high")
        for text in ("not json", "[]", '{"MODEL_THINK": 5}', '{"MODEL_THINK": " "}'):
            self.write(".claude/project-config.json", text)
            code, out = self.run_script("light")
            self.assertEqual(code, 1, text)
            self.assertIn("--model opus", out)

    # The user's word

    def test_the_users_words_stand_in_the_head_and_hold_for_the_session(self):
        self.saw(SONNET, "medium")
        code, out = self.run_script("light", "--as-is", 'yes,\n "go on"  like this')
        line = f"**Planned by**: {SONNET}, medium, {TODAY}, as it is: \"yes, 'go on' like this\""
        self.assertEqual((code, out.strip().splitlines()[-1]), (0, line))
        code, out = self.run_script("decompose")
        self.assertEqual(code, 0)
        self.assertIn("go on", out)
        self.assertIn(line, self.run_script("light")[1])
        self.saw(SONNET, "medium", session="s2")
        self.assertEqual(self.run_script("decompose", session="s2")[0], 1)

    def test_words_of_another_time_do_not_stand_beside_a_session_that_fits(self):
        self.saw(SONNET, "medium")
        self.run_script("light", "--as-is", "go on")
        self.saw()
        self.assertNotIn("as it is", self.run_script("light")[1])

    def test_no_words_are_no_answer(self):
        self.saw(SONNET, "medium")
        self.assertEqual(self.run_script("light", "--as-is", " ")[0], 2)
        self.assertEqual(self.run_script("light")[0], 1)

    # What cannot be seen

    def test_not_known_never_stops(self):
        def nothing():
            path = os.path.join(self.project, ".claude", ".gate-logs", "session-model.json")
            if os.path.exists(path):
                os.remove(path)
        cases = {
            "no file": (nothing, "not known"),
            "damaged": (lambda: self.write(".claude/.gate-logs/session-model.json", "{"), "not known"),
            "no object": (lambda: self.write(".claude/.gate-logs/session-model.json", "[1]"), "not known"),
            "stale": (lambda: self.saw(SONNET, "low", age=90000), "not known"),
            "from the future": (lambda: self.saw(SONNET, "low", age=-90000), "not known"),
            "no time": (lambda: self.saw(SONNET, "low", time="x"), "not known"),
            "another session": (lambda: self.saw(SONNET, "low", session="s9"), "not known"),
            "no fields": (lambda: self.saw("", ""), "not known"),
            "no model": (lambda: self.saw("", "high"), "not known, high"),
            "no effort": (lambda: self.saw(OPUS, ""), f"{OPUS}, not known"),
            "unknown family": (lambda: self.saw("some-model", "low"), "some-model, low"),
            "unknown level": (lambda: self.saw(OPUS, "huge"), f"{OPUS}, not known"),
        }
        for name, (make, seen) in cases.items():
            with self.subTest(name):
                make()
                code, out = self.run_script("light")
                lines = out.strip().splitlines()
                self.assertEqual((code, len(lines)), (0, 2), out)
                self.assertEqual(lines[1], f"**Planned by**: {seen}, {TODAY}")

    def test_a_part_that_was_seen_below_is_named_without_a_stop(self):
        self.saw("claude-haiku-4-5", "")
        code, out = self.run_script("light")
        self.assertEqual(code, 0)
        self.assertRegex(out, r"opus.*the effort could not be seen.*below it: claude-haiku-4-5")

    def test_without_the_sessions_id_nobody_knows_whose_note_it_is(self):
        self.saw(SONNET, "medium")
        self.assertEqual(self.run_script("light", session="")[0], 0)

    # Who calls, and what overrides

    def test_a_subagent_is_never_stopped(self):
        self.saw(SONNET, "medium", subagent=True)
        code, out = self.run_script("plan", "specs/001-a")
        self.assertEqual((code, len(out.strip().splitlines())), (0, 1))
        self.assertIn(SONNET, out)

    def test_the_variable_that_overrides_every_effort_is_named(self):
        self.saw()
        code, out = self.run_script("plan", CLAUDE_CODE_EFFORT_LEVEL="high")
        self.assertEqual(code, 0)
        self.assertRegex(out, r"CLAUDE_CODE_EFFORT_LEVEL.*every agent")
        self.saw(OPUS, "medium")
        code, out = self.run_script("plan", CLAUDE_CODE_EFFORT_LEVEL="medium")
        self.assertEqual(code, 1)
        self.assertRegex(out, r"CLAUDE_CODE_EFFORT_LEVEL.*every agent.*`/effort` and `--effort` change nothing")

    # The hand-over to the build

    def test_the_hand_over_recommends_a_session_for_the_build(self):
        self.plan("Approved by user (2026-12-31)")
        for model, effort in ((OPUS, "high"), (OPUS, "low"), (SONNET, "high")):
            self.saw(model, effort)
            code, out = self.run_script("light", "specs/001-a", "--handover")
            self.assertEqual(code, 0)
            for text in ("`claude --model sonnet --effort medium`", "`/frg:light specs/001-a`", "go on here"):
                self.assertIn(text, out)
            self.assertNotIn("**Built by**", out)

    def test_no_hand_over_where_it_gains_nothing(self):
        self.plan("Approved by user (2026-12-31)")
        for model, effort in ((SONNET, "medium"), ("claude-haiku-5-5", "low"), ("", "")):
            self.saw(model, effort)
            code, out = self.run_script("light", "specs/001-a", "--handover")
            self.assertEqual((code, len(out.strip().splitlines())), (0, 1))
            self.assertNotIn("claude --", out)
        self.config(MODEL_DO="opus")
        self.saw(OPUS, "medium")
        self.assertNotIn("claude --", self.run_script("light", "specs/001-a", "--handover")[1])

    def test_a_hand_over_needs_the_directory(self):
        self.saw()
        self.assertEqual(self.run_script("light", "--handover")[0], 2)

    def test_the_hook_and_the_script_agree(self):
        payload = {"session_id": "s1", "model": SONNET, "effort": {"level": "medium"},
                   "tool_input": {"command": "python3 scripts/forge/session-tier.py light"}}
        subprocess.run([sys.executable, HOOK], input=json.dumps(payload), text=True, check=True, cwd=self.project,
                       env={**os.environ, "CLAUDE_PROJECT_DIR": self.project})
        code, out = self.run_script("light")
        self.assertEqual(code, 1)
        self.assertTrue(re.search(SONNET, out) and re.search("medium", out))


if __name__ == "__main__":
    unittest.main()
