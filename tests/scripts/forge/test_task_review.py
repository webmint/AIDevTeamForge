"""Tests for scripts/forge/task-review.py and .claude/hooks/forge/task-review-guard.py (stdlib unittest)."""
import importlib.util
import io
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
SCRIPT = os.path.join(REPO, "scripts", "forge", "task-review.py")
HOOK = os.path.join(REPO, ".claude", "hooks", "forge", "task-review-guard.py")


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


review = load("task_review", SCRIPT)
guard = load("task_review_guard", HOOK)

WIP = """# Work In Progress

## Command
execute-task

## Task
Feature: [GH-7-widget]
Task: [3] — Spin the widget
Task file: specs/GH-7-widget/tasks/003-spin.md

## Rollback Point
Commit: {base}

## Source Repo Checkpoint
Commit: N/A
Branch: N/A
"""
COMPLETE = 'git add src specs/ && git commit -m "[WIP] Task 3: Spin the widget — complete"'


class Base(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.repo)
        self.git("init", "-q")
        self.git("config", "user.email", "t@example.com")
        self.git("config", "user.name", "t")
        self.write("src/a.ts", "export const a = 1;\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "init")
        base = self.git("rev-parse", "HEAD").strip()
        self.write(".claude/wip.md", WIP.format(base=base))
        self.wip = os.path.join(self.repo, ".claude", "wip.md")
        self.record = os.path.join(self.repo, "specs", "GH-7-widget", "reviews", "task-003.md")

    def git(self, *args):
        return subprocess.run(["git", "-C", self.repo, *args], capture_output=True, text=True, check=True).stdout

    def write(self, name, text):
        path = os.path.join(self.repo, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)

    def run_script(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = review.main([*argv, "--wip", self.wip])
        return code, out.getvalue() + err.getvalue()


class TaskReview(Base):
    def test_hash_follows_source_edits_and_untracked_files_but_not_specs(self):
        first = self.run_script("hash")[1].strip()
        self.write("specs/GH-7-widget/tasks/003-spin.md", "**Status**: Complete\n")
        self.assertEqual(self.run_script("hash")[1].strip(), first)
        self.write("src/b.ts", "export const b = 2;\n")
        second = self.run_script("hash")[1].strip()
        self.assertNotEqual(second, first)
        self.write("src/a.ts", "export const a = 3;\n")
        self.assertNotEqual(self.run_script("hash")[1].strip(), second)

    def test_hash_follows_names_that_git_would_quote(self):
        for name in ("src/\u043a\u0456\u0442.ts", 'src/a"q".ts', '"q.ts'):
            self.write(name, "one\n")
            first = self.run_script("hash")[1].strip()
            self.write(name, "two\n")
            self.assertNotEqual(self.run_script("hash")[1].strip(), first, name)

    def test_a_project_that_is_a_folder_of_a_larger_repository(self):
        project = os.path.join(self.repo, "proj")
        self.write("proj/src/a.ts", "export const a = 2;\n")
        os.makedirs(os.path.join(project, ".claude"))
        shutil.copy(self.wip, os.path.join(project, ".claude", "wip.md"))
        self.wip = os.path.join(project, ".claude", "wip.md")
        self.assertEqual(self.run_script("record", "--verdict", "APPROVE")[0], 0)
        self.assertTrue(os.path.isfile(os.path.join(project, "specs", "GH-7-widget", "reviews", "task-003.md")))
        self.write("proj/specs/GH-7-widget/tasks/003-spin.md", "**Status**: Complete\n")
        self.assertEqual(self.run_script("check")[0], 0)
        self.write("proj/src/a.ts", "export const a = 3;\n")
        self.assertEqual(self.run_script("check")[0], 1)

    def test_the_users_own_uncommitted_file_is_not_the_tasks_code(self):
        self.write("notes.txt", "mine\n")
        self.write("src/a.ts", "export const a = 1;\n// mine\n")
        with open(self.wip, encoding="utf-8") as handle:
            text = handle.read()
        self.write(".claude/wip.md", text + "\n## Files Being Modified\n- src/a.ts\n\n## Changed Before the Run\n M src/a.ts\n?? notes.txt\n")
        self.assertEqual(self.run_script("record", "--verdict", "APPROVE")[0], 0)
        self.write("notes.txt", "mine, edited after the review\n")
        self.assertEqual(self.run_script("check")[0], 0)
        self.write("src/a.ts", "export const a = 5;\n")  # the task modifies this one, whoever edited it first
        self.assertEqual(self.run_script("check")[0], 1)

    def test_record_then_check_and_a_later_edit_fails(self):
        self.write("src/a.ts", "export const a = 2;\n")
        self.assertEqual(self.run_script("check")[0], 1)
        self.assertEqual(self.run_script("record", "--verdict", "WARNINGS")[0], 0)
        self.assertEqual(self.run_script("check")[0], 0)
        self.write("src/a.ts", "export const a = 4;\n")
        code, out = self.run_script("check")
        self.assertEqual(code, 1)
        self.assertIn("the code changed after its last review", out)
        self.assertEqual(self.run_script("repair")[0], 0)
        self.assertEqual(self.run_script("check")[0], 0)
        with open(self.record, encoding="utf-8") as handle:
            text = handle.read()
        self.assertIn("## Review 1", text)
        self.assertIn("## Repair 1", text)
        self.assertEqual(text.count("**Verdict**: WARNINGS"), 2)

    def test_block_fails_and_repair_needs_a_review(self):
        self.assertEqual(self.run_script("repair")[0], 2)
        self.run_script("record", "--verdict", "BLOCK")
        code, out = self.run_script("check")
        self.assertEqual(code, 1)
        self.assertIn("the last review is BLOCK", out)
        self.run_script("record", "--verdict", "APPROVE")
        self.assertEqual(self.run_script("check")[0], 0)

    def test_bad_input_exits_2(self):
        os.remove(self.wip)
        self.assertEqual(self.run_script("check")[0], 2)
        self.assertEqual(self.run_script("record")[0], 2)


class Guard(Base):
    def setUp(self):
        super().setUp()
        os.makedirs(os.path.join(self.repo, "scripts", "forge"))
        for name in ("task-review.py", "git_read.py", "quality_profile.py"):
            shutil.copy(os.path.join(os.path.dirname(SCRIPT), name), os.path.join(self.repo, "scripts", "forge", name))
        self.env = {"CLAUDE_PROJECT_DIR": self.repo}

    def decide(self, command, cwd=None, **env):
        payload = json.dumps({"tool_name": "Bash", "tool_input": {"command": command}, "cwd": cwd or self.repo})
        return guard.decide(payload, {**self.env, **env})

    def tempdir(self):
        path = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, path)
        return path

    def test_complete_commit_is_refused_without_a_record_and_allowed_with_one(self):
        self.write("src/a.ts", "export const a = 2;\n")
        code, line = self.decide(COMPLETE)
        self.assertEqual(code, 2)
        self.assertIn("no code review recorded", line)
        self.run_script("record", "--verdict", "APPROVE")
        self.assertEqual(self.decide(COMPLETE), (0, ""))

    def test_a_check_that_cannot_run_is_refused_with_its_reason(self):
        self.write("src/a.ts", "export const a = 2;\n")
        self.run_script("record", "--verdict", "APPROVE")
        self.write(".claude/project-config.json", "{bad json")
        code, line = self.decide(COMPLETE)
        self.assertEqual(code, 2)
        self.assertIn("project config is not valid JSON", line)

    def test_an_en_dash_is_a_dash(self):
        self.write("src/a.ts", "export const a = 2;\n")
        self.assertEqual(self.decide('git commit -m "[WIP] Task 3: Spin \u2013 complete"')[0], 2)

    def test_other_commands_and_the_switch_pass(self):
        self.assertEqual(self.decide('git commit -m "[checkpoint] Pre-task 3: Spin"'), (0, ""))
        self.assertEqual(self.decide("echo Task 3: complete"), (0, ""))
        self.assertEqual(self.decide('git commit -m "[WIP] Task 3: Spin — agent execution complete"'), (0, ""))
        self.assertEqual(self.decide(COMPLETE, FORGE_REVIEW_GUARD="0"), (0, ""))

    def test_an_ordinary_commit_is_not_the_final_one(self):
        for command in ('git commit -m "Task 3: add auto-complete field"',
                        'git commit -m "[WIP] Task 3: add auto-complete — tests"',
                        'git commit -m "feat: x" && echo "Task 3: done — complete"'):
            self.assertEqual(self.decide(command), (0, ""), command)

    def test_complete_commit_without_wip_is_refused_unless_switched_off(self):
        os.remove(self.wip)
        code, line = self.decide(COMPLETE)
        self.assertEqual(code, 2)
        self.assertIn("no .claude/wip.md", line)
        self.assertEqual(self.decide(COMPLETE, FORGE_REVIEW_GUARD="0"), (0, ""))
        self.assertEqual(self.decide('git commit -m "[WIP] Task 3: Spin — agent execution complete"'), (0, ""))
        self.assertEqual(self.decide("echo Task 3: complete"), (0, ""))

    def test_without_the_review_script_it_allows(self):
        os.remove(os.path.join(self.repo, "scripts", "forge", "task-review.py"))
        os.remove(self.wip)
        self.assertEqual(self.decide(COMPLETE), (0, ""))

    def test_marker_found_from_the_command_cwd(self):
        self.write("src/a.ts", "export const a = 2;\n")
        self.env = {"CLAUDE_PROJECT_DIR": self.tempdir()}
        code, line = self.decide(COMPLETE, cwd=os.path.join(self.repo, "src"))
        self.assertEqual(code, 2)
        self.assertIn("no code review recorded", line)
        self.run_script("record", "--verdict", "APPROVE")
        self.assertEqual(self.decide(COMPLETE, cwd=os.path.join(self.repo, "src")), (0, ""))

    def test_falls_back_to_the_project_dir(self):
        source = self.tempdir()
        subprocess.run(["git", "-C", source, "init", "-q"], check=True)
        code, line = self.decide(COMPLETE, cwd=source)
        self.assertEqual(code, 2)
        self.assertIn("no code review recorded", line)

    def test_non_repo_cwd_falls_back_to_the_project_dir(self):
        code, line = self.decide(COMPLETE, cwd=self.tempdir())
        self.assertEqual(code, 2)
        self.assertIn("no code review recorded", line)


if __name__ == "__main__":
    unittest.main()
