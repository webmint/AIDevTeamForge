#!/usr/bin/env python3
"""Tests for scripts/forge/code-state.py (stdlib unittest; Python 3.9+): `since` names what changed after a report, also
after a rebase and in a wrapper project, and says `full` whenever it cannot tell.

Each test has a throwaway repository. All names are invented.

Run: python3 -m unittest discover -s tests/scripts/forge -v
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import subprocess
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
_spec = importlib.util.spec_from_file_location("code_state", os.path.join(REPO, "scripts", "forge", "code-state.py"))
state = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(state)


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


class SinceAReport(Project):
    def test_records_alone_leave_the_code_as_it_was(self):
        path = self.report("Verified")
        self.write("specs/900-x/review.md", "x")
        self.commit("[WIP] report")
        self.assertTrue(self.since(path)[0].startswith("same: "))

    def test_unchanged_code_against_another_base_is_full(self):
        path, base = self.report(), self.git("rev-parse", "main")
        self.assertTrue(state.since(self.repo, path, base)[0].startswith("same: "))
        self.git("branch", "-f", "main", "HEAD")
        self.assertRegex(self.since(path)[0], r"^full: .*another base")
        self.assertTrue(state.since(self.repo, path, None)[0].startswith("same: "))

    def test_a_report_whose_base_is_none_or_gone_is_full(self):
        path = self.report()
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        for base in ("none", "0" * 12):
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(re.sub(r"base \w+", f"base {base}", text))
            self.assertRegex(self.since(path)[0], r"^full: .*another base", base)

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

    def test_uncommitted_code_at_the_report_is_full(self):
        self.write("src/a.ts", "not committed\n")
        path = self.report()
        self.assertTrue(self.since(path)[0].startswith("same: "))
        self.git("checkout", "-q", "--", "src/a.ts")
        self.assertRegex(self.since(path)[0], r"^full: the report saw uncommitted changes in src/a\.ts on top of")

    def test_an_untracked_file_that_is_gone_is_full(self):
        self.write("src/draft.ts", "x\n")
        path = self.report()
        os.remove(os.path.join(self.repo, "src/draft.ts"))
        self.assertIn("uncommitted changes in src/draft.ts", self.since(path)[0])

    def test_the_report_names_the_files_that_stand_in_the_way(self):
        for name in ("my notes, old.txt", "b.txt", "c.txt", "d.txt", "e.txt"):
            self.write(name, "x")
        path = self.report()
        self.write("src/a.ts", "fixed\n")
        self.assertIn("uncommitted changes in b.txt; c.txt; d.txt; and 2 more on top of", self.since(path)[0])

    def test_uncommitted_records_do_not_count(self):
        self.write("specs/900-x/notes.md", "x")
        path = self.report()
        self.write("src/a.ts", "fixed\n")
        self.commit("fix")
        self.assertRegex(self.since(path)[0], r"^changed since \w+: 1 files$")

    def test_a_change_outside_the_listed_files_is_full(self):
        path = self.report()
        self.write("CLAUDE.md", "a new rule\n")
        self.assertIn("none of the files compared", self.since(path)[0])

    def test_a_submodule_with_changes_is_full_whatever_the_config_ignores(self):
        library = os.path.join(self.repo, ".logs", "library")
        self.write("lib.ts", "1\n", repo=library)
        self.git("init", "-q", "-b", "main", repo=library)
        self.commit("library", repo=library)
        self.git("-c", "protocol.file.allow=always", "submodule", "--quiet", "add", library, "lib")
        self.git("config", "-f", ".gitmodules", "submodule.lib.ignore", "all")
        self.git("config", "submodule.lib.ignore", "all")
        self.git("config", "diff.ignoreSubmodules", "all")
        self.commit("add the library")
        path = self.report()
        self.write("lib/lib.ts", "2\n")
        self.assertIn("full: the submodule lib has changes", self.since(path)[0])

    def test_what_git_is_told_to_ignore_is_full(self):
        path = self.report()
        self.git("update-index", "--assume-unchanged", "src/a.ts")
        self.assertTrue(self.since(path)[0].startswith("full: git is told to ignore"))

    def test_a_worktree_or_repository_inside_is_left_out(self):
        self.git("worktree", "add", "-q", ".claude/worktrees/one", "-b", "one")
        path = self.report()
        self.assertTrue(self.since(path)[0].startswith("same: "))
        self.write(".claude/worktrees/one/src/a.ts", "work of another session\n")
        self.assertTrue(self.since(path)[0].startswith("same: "))
        self.write("src/a.ts", "fixed\n")
        self.assertEqual(self.since(path)[1:], ["src/a.ts"])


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

    def test_the_base_is_the_source_repositorys(self):
        self.write("src/more.ts", "x\n", repo=self.source)
        self.commit("feature", repo=self.source)
        path = self.report()
        self.assertTrue(self.since(path)[0].startswith("same: "))
        self.git("branch", "-f", "main", "HEAD", repo=self.source)
        self.assertRegex(self.since(path)[0], r"^full: .*another base")

    def test_a_source_repository_missing_from_gitignore_is_judged_by_its_own_state(self):
        self.write(".gitignore", ".logs/\n")
        self.git("commit", "-q", "-m", "forgot the source", ".gitignore")
        path = self.report()
        self.assertTrue(self.since(path)[0].startswith("same: "))
        self.write("src/app.ts", "fixed\n", repo=self.source)
        self.assertEqual(self.since(path)[1:], ["src/app.ts"])


if __name__ == "__main__":
    unittest.main()
