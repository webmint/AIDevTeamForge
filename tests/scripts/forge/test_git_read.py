#!/usr/bin/env python3
"""Tests for scripts/forge/git_read.py: the same answer under any git settings of the developer (stdlib unittest).

A throwaway repository holds files whose names or bytes break a naive reader (a space, a quote, a Cyrillic name, a
Latin-1 file). Each hostile git setting is given through `GIT_CONFIG_GLOBAL`. All names are invented.
"""
from __future__ import annotations

import ast
import glob
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
SCRIPTS = os.path.join(REPO, "scripts", "forge")
sys.path.insert(0, SCRIPTS)
import git_read  # noqa: E402

GIT = tuple(int(n) for n in subprocess.run(["git", "version"], capture_output=True, text=True).stdout.split()[2].split(".")[:2])
CHANGED = ("plain.ts", "with space.ts", "\u043a\u0456\u0442.ts", 'a"q".ts')
HOSTILE = {
    "none": "",
    "noprefix": "[diff]\n\tnoprefix = true\n",
    "mnemonicPrefix": "[diff]\n\tmnemonicPrefix = true\n",
    "external": "[diff]\n\texternal = echo\n",
    "color": "[color]\n\tui = always\n[color \"diff\"]\n\tnew = red\n",
    "signature": "[log]\n\tshowSignature = true\n",
    "relative": "[diff]\n\trelative = true\n",
    "quotepath": "[core]\n\tquotepath = true\n",
}


class GitReadCase(unittest.TestCase):
    def setUp(self) -> None:
        self.root = tempfile.mkdtemp(prefix="git-read-")
        self.addCleanup(shutil.rmtree, self.root)
        self.repo = os.path.join(self.root, "repo")
        os.makedirs(os.path.join(self.repo, "sub"))
        self.git("init", "-q")
        for name in CHANGED + ("gone.sql", "sub/in.ts"):
            self.write(name, b"one\n")
        self.write("latin.ts", b"one\n")
        self.git("add", "-A")
        self.git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "base")
        for name in CHANGED + ("sub/in.ts",):
            self.write(name, b"one\ntwo\r\n")
        self.write("latin.ts", b"one\n\xe9t\xe9\n")
        os.remove(os.path.join(self.repo, "gone.sql"))
        self.write("\u043d\u043e\u0432\u0438\u0439.ts", b"x\x0cy\nz")
        self.write("empty.ts", b"")
        self.write("image.bin", b"\0\1\2")

    def git(self, *args: str) -> None:
        subprocess.run(["git", "-C", self.repo, *args], check=True, capture_output=True)

    def write(self, name: str, data: bytes) -> None:
        with open(os.path.join(self.repo, name), "wb") as handle:
            handle.write(data)

    def settings(self, text: str):
        path = os.path.join(self.root, "gitconfig")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
        return mock.patch.dict(os.environ, {"GIT_CONFIG_GLOBAL": path})

    @unittest.skipIf(GIT < (2, 32), "GIT_CONFIG_GLOBAL needs git 2.32")
    def test_no_developer_setting_changes_the_answer(self) -> None:
        for label, text in HOSTILE.items():
            with self.subTest(label), self.settings(text):
                added = git_read.added(self.repo, "HEAD")
                for name in CHANGED + ("sub/in.ts",):
                    self.assertEqual(added.lines[name], {2: "two"})
                self.assertEqual(added.lines["latin.ts"], {2: "\ufffdt\ufffd"})
                self.assertEqual(added.lines["\u043d\u043e\u0432\u0438\u0439.ts"], {1: "x\x0cy", 2: "z"})
                self.assertEqual(added.files, {"\u043d\u043e\u0432\u0438\u0439.ts", "empty.ts", "image.bin"})
                self.assertNotIn("gone.sql", added.lines)
                self.assertEqual(git_read.text(self.repo, "log", "--format=%s"), "base\n")

    def test_paths_are_relative_to_the_directory_asked(self) -> None:
        sub = os.path.join(self.repo, "sub")
        self.assertEqual(git_read.added(sub, "HEAD").lines, {"in.ts": {2: "two"}})
        self.assertEqual(git_read.changed_paths(sub, "HEAD"), ["in.ts"])

    def test_added_between_two_commits_leaves_the_working_tree_out(self) -> None:
        self.git("add", "plain.ts", "empty.ts")
        self.git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "next")
        added = git_read.added(self.repo, "HEAD~1", "HEAD")
        self.assertEqual((added.lines, added.files), ({"plain.ts": {2: "two"}, "empty.ts": {}}, {"empty.ts"}))

    def test_content_that_looks_like_a_header_is_content(self) -> None:
        self.write("query.sql", b"-- a/x\n++ b/x\n")
        self.git("add", "-A")
        self.git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "sql")
        self.write("query.sql", b"++ b/y\nselect 1\n")
        found = [(line.kind, line.new, line.text) for line in git_read.diff(self.repo, "HEAD") if line.kind in "+-"]
        self.assertEqual(sorted(found), [("+", "query.sql", "++ b/y"), ("+", "query.sql", "select 1"),
                                         ("-", "query.sql", "++ b/x"), ("-", "query.sql", "-- a/x")])

    def test_a_failure_is_an_error_with_the_command_and_the_reason(self) -> None:
        with self.assertRaisesRegex(git_read.GitError, "git diff .*no-such-rev.* failed in .*bad revision"):
            git_read.added(self.repo, "no-such-rev")
        self.assertIsNone(git_read.try_text(self.repo, "rev-parse", "--verify", "no-such-rev"))
        with self.assertRaises(git_read.GitError):
            git_read.text(os.path.join(self.root, "missing"), "status")

    def test_merge_base_says_what_to_do_when_there_is_none(self) -> None:
        head = git_read.text(self.repo, "rev-parse", "HEAD").strip()
        self.assertEqual(git_read.merge_base(self.repo, "HEAD"), head)
        with self.assertRaisesRegex(git_read.GitError, "origin/none does not resolve in .*fetch it, or correct the ref"):
            git_read.merge_base(self.repo, "origin/none")
        self.git("branch", "old")
        self.git("checkout", "-q", "--orphan", "fresh")
        self.git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "unrelated")
        with self.assertRaisesRegex(git_read.GitError, "HEAD and old share no history"):
            git_read.merge_base(self.repo, "old")

    def test_unquote_reads_git_c_style_quoting(self) -> None:
        self.assertEqual(git_read.unquote('"b/src/caf\\303\\251.ts"'), "b/src/caf\u00e9.ts")
        self.assertEqual(git_read.unquote('"b/a\\"q\\"\\tz"'), 'b/a"q"\tz')
        self.assertEqual(git_read.unquote("b/plain name.ts\t"), "b/plain name.ts")

    def test_no_other_script_calls_git(self) -> None:
        """No other script holds the string "git" by itself, however it would be passed to a subprocess."""
        own = []
        for path in glob.glob(os.path.join(SCRIPTS, "*.py")):
            with open(path, encoding="utf-8") as handle:
                tree = ast.parse(handle.read())
            if any(isinstance(node, ast.Constant) and (node.value == "git" or str(node.value).startswith("git -C"))
                   for node in ast.walk(tree)):
                own.append(os.path.basename(path))
        self.assertEqual(own, ["git_read.py"])


if __name__ == "__main__":
    unittest.main()
