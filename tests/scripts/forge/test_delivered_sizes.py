#!/usr/bin/env python3
"""Tests for scripts/forge/delivered-sizes.py (stdlib unittest; Python 3.9+).

Each test builds a throwaway git repository with a few invented commits. All names are invented.

Run: python3 -m unittest discover -s tests/scripts/forge -v
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
SCRIPT = os.path.join(REPO, "scripts", "forge", "delivered-sizes.py")


class DeliveredSizesTest(unittest.TestCase):
    def setUp(self) -> None:
        self.root = tempfile.mkdtemp(prefix="delivered-sizes-")
        self.addCleanup(shutil.rmtree, self.root)
        self.new_repo(self.root)

    def new_repo(self, path: str) -> None:
        os.makedirs(path, exist_ok=True)
        self.git("init", "-q", "-b", "main", at=path)
        self.git("config", "user.email", "test@example.invalid", at=path)
        self.git("config", "user.name", "test", at=path)

    def git(self, *args: str, at: str = "") -> None:
        subprocess.run(["git", "-C", at or self.root, *args], check=True, capture_output=True)

    def write(self, path: str, lines: int) -> None:
        full = os.path.join(self.root, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as handle:
            handle.writelines(f"line {n}\n" for n in range(lines))

    def config(self, profile: object = None, **project: str) -> None:
        os.makedirs(os.path.join(self.root, ".claude"), exist_ok=True)
        for name, data in (("project-config.json", project), ("quality-profile.json", profile)):
            if data is not None:
                with open(os.path.join(self.root, ".claude", name), "w", encoding="utf-8") as handle:
                    json.dump(data, handle)

    def commit(self, subject: str, files: "dict[str, int]", at: str = "") -> None:
        base = os.path.relpath(at, self.root) if at else ""
        for path, lines in files.items():
            self.write(os.path.join(base, path), lines)
        self.git("add", "-A", at=at)
        self.git("commit", "-q", "-m", subject, at=at)

    def run_script(self, *args: str) -> "subprocess.CompletedProcess[str]":
        return subprocess.run([sys.executable, SCRIPT, "--profile", os.path.join(self.root, ".claude", "quality-profile.json"), *args],
                              capture_output=True, text=True, check=False)

    def rows(self, *args: str) -> "list[tuple[int, int, str]]":
        """(files, lines, key) of each printed ticket."""
        done = self.run_script(*args)
        self.assertEqual(done.returncode, 0, done.stderr)
        rows = [line.split() for line in done.stdout.splitlines()[1:]]
        return [(int(r[0]), int(r[2]), r[5]) for r in rows]

    def test_a_feature_counts_product_lines_only(self):
        self.commit("chore: start", {"src/a.ts": 1})
        self.commit("feat: report", {
            "specs/001-report/summary.md": 9, "src/report.ts": 30, "supabase/migrations/1.sql": 20, "src/report.test.ts": 50,
            "tests/x.ts": 50, "src/ReportTest.java": 50, "docs/report.md": 50, "package-lock.json": 50, "scripts/forge/x.py": 50})
        self.assertEqual(self.rows(), [(2, 50, "001-report")])

    def test_only_a_new_summary_finishes_a_feature(self):
        self.commit("chore: start", {"src/a.ts": 1})
        self.commit("feat: report", {"specs/001-report/summary.md": 9, "src/report.ts": 30})
        self.commit("docs: correct the summary", {"specs/001-report/summary.md": 10, "src/other.ts": 5})
        self.assertEqual(self.rows(), [(1, 30, "001-report")])

    def test_the_newest_comes_first_and_the_limit_is_told(self):
        self.commit("chore: start", {"src/a.ts": 1})
        for n in range(1, 4):
            self.commit(f"feat: part {n}", {f"specs/00{n}-part/summary.md": 1, f"src/p{n}.ts": n})
        self.assertEqual([key for _f, _l, key in self.rows("--limit", "2")], ["003-part", "002-part"])
        self.assertIn("3 finished ticket(s) on main, median 1 files and 2 lines; the newest 2 shown",
                      self.run_script("--limit", "2").stdout)
        self.assertEqual(self.run_script("--limit", "0").stdout,
                         "delivered-sizes: 3 finished ticket(s) on main, median 1 files and 2 lines\n")

    def test_commits_of_one_key_are_one_ticket_and_a_pull_request_number_is_no_key(self):
        self.config(ISSUE_TRACKER="github")
        self.commit("chore: start", {"src/a.ts": 1})
        self.commit("feat: report (#90)", {"specs/GH-12-report/summary.md": 1, "src/report.ts": 30})
        self.commit("fix: report total, #12 (#91)", {"src/report.ts": 40, "src/total.ts": 5})
        self.commit("chore: no ticket (#92)", {"src/b.ts": 7})
        self.assertEqual(self.rows(), [(2, 45, "#12")])

    def test_a_merge_counts_against_its_first_parent(self):
        self.config(ISSUE_TRACKER="github")
        self.commit("chore: start", {"src/a.ts": 1})
        self.git("switch", "-q", "-c", "spec/GH-7-list")
        self.commit("work one", {"src/list.ts": 10})
        self.commit("work two", {"src/row.ts": 5})
        self.git("switch", "-q", "main")
        self.git("merge", "-q", "--no-ff", "-m", "Merge pull request #3 from org/spec/GH-7-list", "spec/GH-7-list")
        self.assertEqual(self.rows(), [(2, 15, "#7")])

    def test_a_wrapper_project_reads_the_source_repository_by_key(self):
        source = os.path.join(self.root, "app")
        self.new_repo(source)
        self.config(profile={"sourceIntegrationRef": "main", "integrationRef": "nowhere", "searchScopes": ["app/"], "generatedDirs": ["app/gen/"]}, SOURCE_ROOT="app")
        self.commit("start", {"src/a.ts": 1}, at=source)
        self.commit("[PROJ-5] - Export", {"src/export.ts": 12, "gen/types.ts": 90}, at=source)
        self.commit("Support UTF-8 names", {"src/names.ts": 4}, at=source)
        self.assertEqual(self.rows(), [(1, 12, "PROJ-5")])

    def test_no_finished_ticket_is_said_and_is_no_error(self):
        self.commit("chore: start", {"specs/001-old/summary.md": 1, "src/a.ts": 1})
        done = self.run_script()
        self.assertEqual((done.returncode, done.stdout),
                         (0, "delivered-sizes: no finished ticket on main: a size has nothing to compare with\n"))

    def test_a_ref_that_does_not_exist_is_an_error(self):
        self.commit("chore: start", {"src/a.ts": 1})
        done = self.run_script("--ref", "nowhere")
        self.assertEqual((done.returncode, done.stdout), (2, ""))
        self.assertIn("nowhere", done.stderr)


if __name__ == "__main__":
    unittest.main()
