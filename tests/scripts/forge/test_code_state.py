#!/usr/bin/env python3
"""Tests for scripts/forge/code-state.py (stdlib unittest; Python 3.9+): a pass counts again only on the same code and
command, and `since` names what changed after a report, also after a rebase and in a wrapper project.

Each test has a throwaway repository. All names are invented.

Run: python3 -m unittest discover -s tests/scripts/forge -v
"""
from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import tempfile
import unittest
import unittest.mock

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
_spec = importlib.util.spec_from_file_location("code_state", os.path.join(REPO, "scripts", "forge", "code-state.py"))
state = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(state)

TEST = ["npm", "test"]


class Project(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = os.path.realpath(self.tmp.name)
        self.logs = os.path.join(self.repo, ".logs")
        os.mkdir(self.logs)
        self.git("init", "-q", "-b", "main")
        self.write(".gitignore", ".logs/\n")
        self.write("src/a.ts", "a\n" * 20)
        self.commit("base")
        self.git("switch", "-q", "-c", "spec/900-x")
        self.write("src/b.ts", "b\n")
        self.commit("feature")

    def git(self, *args, repo=None):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", "-C", repo or self.repo, *args],
                              check=True, capture_output=True, text=True).stdout.strip()

    def write(self, name, text, repo=None):
        path = os.path.join(repo or self.repo, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)

    def commit(self, message, repo=None):
        self.git("add", "-A", repo=repo)
        self.git("commit", "-q", "-m", message, repo=repo)

    def report(self, field="Reviewed"):
        """A report that holds the line `mark` prints."""
        head = subprocess.run(["python3", os.path.join(REPO, "scripts", "forge", "code-state.py"), "--project", self.repo, "mark", "--base", "main"],
                              check=True, capture_output=True, text=True).stdout.strip()
        path = os.path.join(self.logs, "review.md")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(f"# R\n\n**{field}**: {head}\n")
        return path

    def since(self, path):
        return state.since(self.repo, path, "main")


class PassOnTheSameCode(Project):
    def run_once(self, code=0, command=TEST, run_dir=None):
        run_dir = run_dir or self.repo
        tree = state.start(self.repo, self.logs, "tests", run_dir, command)
        return state.record(self.repo, self.logs, "tests", run_dir, code, tree, command)

    def passed(self, command=TEST, run_dir=None):
        return state.passed(self.repo, self.logs, run_dir or self.repo, command)[0]

    def test_the_same_code_and_command(self):
        self.assertFalse(self.passed())
        self.assertEqual(self.run_once(), "recorded")
        self.assertTrue(self.passed())
        self.assertFalse(self.passed(["npm", "test", "--", "--force"]))
        self.assertFalse(self.passed(run_dir=os.path.join(self.repo, "src")))

    def test_any_change_of_the_code_ends_it(self):
        self.write("tool.sh", "x\n")
        self.commit("tool")
        self.run_once()
        for change in (lambda: self.write("src/a.ts", "changed\n"), lambda: self.write("src/new.ts", ""), lambda: os.remove(os.path.join(self.repo, "src/b.ts")),
                       lambda: os.chmod(os.path.join(self.repo, "tool.sh"), 0o755), lambda: self.write("package-lock.json", "{}"),
                       lambda: self.write("CLAUDE.md", "x"), lambda: self.write(".claude/quality-profile.json", "{}")):
            change()
            self.assertFalse(self.passed())
            self.git("reset", "-q", "--hard")
            self.git("clean", "-qfd")
            self.assertTrue(self.passed())

    def test_committing_what_was_tested_changes_nothing(self):
        self.write("src/ünï cödé.ts", "c\n")
        os.symlink("b.ts", os.path.join(self.repo, "src", "link.ts"))
        self.run_once()
        self.commit("the same files")
        self.assertTrue(self.passed())

    def test_the_last_run_counts(self):
        self.run_once()
        self.run_once(code=1)
        self.assertFalse(self.passed())
        self.run_once()
        self.assertTrue(self.passed())

    def test_records_do_not_count_unless_the_project_may_read_them(self):
        self.run_once()
        self.write("specs/900-x/review.md", "x")
        self.write(".claude/memory/MEMORY.md", "x")
        self.commit("[WIP] report")
        self.assertTrue(self.passed())
        for name, text in (("tests/all.ts", "readdir('specs')\n"), ("tests/docs.ts", "glob('**/*.md')\n")):
            self.write(name, text)
            self.run_once()
            self.assertTrue(self.passed(), "nothing at all changed")
            self.write("specs/900-x/review.md", name)
            self.assertFalse(self.passed(), name)
            os.remove(os.path.join(self.repo, name))

    def test_files_that_change_during_the_run_prove_nothing(self):
        self.run_once()
        before = state.start(self.repo, self.logs, "tests", self.repo, TEST)
        self.write("src/a.ts", "written by the test\n")
        self.assertIn("files changed", state.record(self.repo, self.logs, "tests", self.repo, 0, before, TEST))
        self.assertFalse(self.passed())
        self.git("checkout", "-q", "--", "src/a.ts")
        self.assertFalse(self.passed(), "the last run on the earlier code has no result")

    def test_lint_and_runs_elsewhere_are_not_recorded(self):
        with self.assertRaises(state.Unknown):
            self.run_once(command=["npm", "run", "build:lint"])
        with tempfile.TemporaryDirectory() as other, self.assertRaises(state.Unknown):
            self.run_once(run_dir=other)

    def test_a_run_that_was_stopped_ends_the_earlier_proof(self):
        self.run_once()
        state.start(self.repo, self.logs, "tests", self.repo, TEST)
        self.assertFalse(self.passed())

    def test_a_part_of_the_tests_proves_nothing_for_all(self):
        self.run_once(command=["npx", "vitest", "run", "src/a.test.ts"])
        self.assertFalse(self.passed(["npx", "vitest", "run"]))

    def test_ignored_files_count_but_for_caches(self):
        self.write(".gitignore", ".logs/\n.env\nnode_modules/\ndist/\nsrc/generated/\ncoverage/\n.turbo/\n")
        self.commit("ignore")
        for name in (".env", "node_modules/lib/index.js", "dist/main.js", "src/generated/api.ts"):
            self.write(name, "1")
        self.run_once()
        self.write("coverage/index.html", "x")
        self.write(".turbo/run.json", "x")
        self.write("node_modules/.cache/x", "x")
        self.assertTrue(self.passed())
        for name in (".env", "node_modules/lib/index.js", "dist/main.js", "src/generated/api.ts"):
            self.write(name, "22")
            self.assertFalse(self.passed(), name)
            self.run_once()
            self.assertTrue(self.passed())
        os.remove(os.path.join(self.repo, "dist/main.js"))
        self.assertFalse(self.passed())

    def test_another_environment_is_another_run(self):
        self.run_once()
        with unittest.mock.patch.dict(os.environ, {"PATH": "/other/node/bin", "CLAUDE_X": "1"}):
            self.assertNotEqual(state.environment(), json.loads(open(os.path.join(self.logs, state.RUNS), encoding="utf-8").read().splitlines()[-1])["env"])
        with unittest.mock.patch.dict(os.environ, {"CLAUDE_X": "1", "SHLVL": "9"}):
            self.assertTrue(self.passed())

    def test_changes_through_git_count(self):
        self.run_once()
        self.git("switch", "-q", "main")
        self.assertFalse(self.passed())
        self.git("switch", "-q", "spec/900-x")
        self.assertTrue(self.passed())

    def test_a_damaged_line_is_skipped(self):
        self.run_once()
        with open(os.path.join(self.logs, state.RUNS), "a", encoding="utf-8") as handle:
            handle.write('{"time": "2026')
        self.assertTrue(self.passed())

    def test_what_git_does_not_see_is_unknown(self):
        self.git("update-index", "--assume-unchanged", "src/a.ts")
        with self.assertRaises(state.Unknown):
            state.hashes(self.repo)
        self.git("update-index", "--no-assume-unchanged", "src/a.ts")
        self.write("nested/x.ts", "x")
        self.git("init", "-q", repo=os.path.join(self.repo, "nested"))
        self.commit("inside", repo=os.path.join(self.repo, "nested"))
        with self.assertRaises(state.Unknown):
            state.hashes(self.repo)


class SinceAReport(Project):
    def test_records_alone_leave_the_code_as_it_was(self):
        path = self.report("Verified")
        self.write("specs/900-x/review.md", "x")
        self.commit("[WIP] report")
        self.assertTrue(self.since(path)[0].startswith("same: "))

    def test_a_fix_names_its_files(self):
        path, reviewed = self.report(), self.git("rev-parse", "HEAD")
        self.write("src/a.ts", "fixed\n")
        self.write("specs/900-x/review.md", "x")
        self.commit("fix")
        self.write("src/untracked.ts", "x")
        self.assertEqual(self.since(path), [f"changed since {reviewed[:12]}: 2 files", "src/a.ts", "src/untracked.ts"])

    def test_a_rebase_that_keeps_the_changes_moves_the_start(self):
        path, reviewed = self.report(), self.git("rev-parse", "HEAD")
        self.write("src/b.ts", "b fixed\n")
        self.commit("fix")
        self.git("switch", "-q", "main")
        self.write("src/other.ts", "someone else's\n")
        self.commit("other work")
        self.git("switch", "-q", "spec/900-x")
        self.git("rebase", "-q", "main")
        first, *names = self.since(path)
        self.assertRegex(first, rf"^changed since {self.git('rev-parse', 'HEAD~1')[:12]}: 1 files .*same changes as {reviewed[:12]}")
        self.assertEqual(names, ["src/b.ts"])

    def test_a_rebase_that_changed_the_reviewed_code_is_full(self):
        path = self.report()
        self.git("switch", "-q", "main")
        self.write("src/b.ts", "theirs\n")
        self.commit("other work")
        self.git("switch", "-q", "spec/900-x")
        subprocess.run(["git", "-C", self.repo, "-c", "user.name=t", "-c", "user.email=t@t", "rebase", "-q", "main"], capture_output=True, check=False)
        self.write("src/b.ts", "theirs\nb\n")
        self.git("add", "-A")
        self.git("-c", "core.editor=true", "rebase", "--continue")
        self.assertTrue(self.since(path)[0].startswith("full: "))

    def test_an_older_report_or_a_lost_commit_is_full(self):
        path = os.path.join(self.logs, "old.md")
        for text in ("# Review Report\n\n**Date**: today\n", "**Reviewed**: commit [hash], base [hash], code [hash]\n",
                     f"**Reviewed**: commit {'0' * 12}, base none, code {'0' * 16}\n"):
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(text)
            self.assertTrue(self.since(path)[0].startswith("full: "), text)


class Wrapper(Project):
    def setUp(self):
        super().setUp()
        self.source = os.path.join(self.repo, "shop")
        self.write("src/app.ts", "app\n", repo=self.source)
        self.git("init", "-q", "-b", "main", repo=self.source)
        self.commit("client", repo=self.source)
        self.git("switch", "-q", "-c", "feature/x", repo=self.source)
        self.write(".gitignore", ".logs/\nshop/\n")
        self.write(".claude/project-config.json", json.dumps({"SOURCE_ROOT": "shop"}))
        self.commit("wrapper")

    def test_the_commit_and_the_paths_are_the_source_repositorys(self):
        path, reviewed = self.report(), self.git("rev-parse", "HEAD", repo=self.source)
        self.write("specs/900-x/review.md", "x")
        self.commit("[WIP] report")
        self.assertTrue(self.since(path)[0].startswith("same: "))
        self.write("specs/rates.ts", "the client's own folder\n", repo=self.source)
        self.commit("fix", repo=self.source)
        self.assertEqual(self.since(path), [f"changed since {reviewed[:12]}: 1 files", "specs/rates.ts"])

    def test_a_pass_covers_both_repositories(self):
        tree = state.start(self.repo, self.logs, "tests", self.source, TEST)
        self.assertEqual(state.record(self.repo, self.logs, "tests", self.source, 0, tree, TEST), "recorded")
        self.assertTrue(state.passed(self.repo, self.logs, self.source, TEST)[0])
        self.write("src/app.ts", "changed\n", repo=self.source)
        self.assertFalse(state.passed(self.repo, self.logs, self.source, TEST)[0])


if __name__ == "__main__":
    unittest.main()
