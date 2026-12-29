#!/usr/bin/env python3
"""Tests for the source-root contract of the harness scripts (wrapper projects; stdlib unittest; Python 3.9+).

A throwaway wrapper repository holds `.claude/` (the binding and `project-config.json` with `SOURCE_ROOT`), and a
nested git repository `app/` holds the product code. The scripts that inspect product code must run git in `app/`
and read product paths relative to it. All names are invented.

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
SCRIPTS = os.path.join(REPO, "scripts", "forge")
sys.path.insert(0, SCRIPTS)
import quality_profile  # noqa: E402

PATTERN = {"files": ["src/**/*.py"], "regex": r"^def ([a-z_]+)"}


def git(cwd: str, *args: str) -> str:
    return subprocess.run(["git", "-C", cwd, *args], capture_output=True, text=True, check=True).stdout


def init_repo(path: str) -> None:
    os.makedirs(path, exist_ok=True)
    git(path, "init", "-q")
    git(path, "config", "user.email", "fixture@example.test")
    git(path, "config", "user.name", "Fixture")


def commit(path: str, message: str) -> str:
    git(path, "add", "-A")
    git(path, "-c", "commit.gpgsign=false", "commit", "-q", "--allow-empty", "-m", message)
    return git(path, "rev-parse", "HEAD").strip()


class WrapperCase(unittest.TestCase):
    def setUp(self) -> None:
        self.wrapper = tempfile.mkdtemp(prefix="wrapper-")
        self.addCleanup(shutil.rmtree, self.wrapper)
        self.app = os.path.join(self.wrapper, "app")
        init_repo(self.wrapper)
        self.write(".gitignore", "app/\n")
        self.write(".claude/project-config.json", json.dumps({"SOURCE_ROOT": "app"}))
        commit(self.wrapper, "wrapper")
        git(self.wrapper, "branch", "-M", "main")
        init_repo(self.app)
        self.write("app/src/old.py", "def old_name():\n    pass\n")
        self.write("app/src/dup.py", "a = 1\nb = 2\n")
        self.base = commit(self.app, "base")
        git(self.app, "branch", "-M", "main")
        git(self.app, "checkout", "-q", "-b", "feature")
        self.write("app/src/old.py", "def old_name():\n    pass\n\ndef new_name():\n    pass\n")
        commit(self.app, "feat: feature")
        self.profile_path = os.path.join(self.wrapper, ".claude", "quality-profile.json")

    def write(self, rel: str, text: str) -> None:
        path = os.path.join(self.wrapper, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)

    def set_profile(self, data: dict) -> None:
        self.write(".claude/quality-profile.json", json.dumps(data))

    def run_script(self, name: str, *args: str, cwd: str | None = None) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, os.path.join(SCRIPTS, name), *args], capture_output=True, text=True,
                              cwd=cwd or self.wrapper)


class WorkspaceBaseTests(WrapperCase):
    """Which commit of the workspace stands for the commit of the source repository that a work started from."""

    def note(self, rel: str) -> str:
        self.write(rel, "x\n")
        return commit(self.wrapper, rel)

    def base_of(self, *args: str) -> str:
        return quality_profile.workspace_base(self.wrapper, *args)

    def test_it_is_where_the_branch_left_the_default_branch_not_the_date(self) -> None:
        start = self.note("docs/of-other-work.md")  # younger than the source's base
        git(self.wrapper, "checkout", "-q", "-b", "spec/001-a")
        self.assertEqual(self.base_of(self.base), start)  # nothing committed yet
        first = self.note("specs/001-a/light-plan.md")
        self.note("docs/a.md")
        self.assertEqual(self.base_of(self.base), start)
        self.assertEqual(self.base_of(first), first)  # a commit of the workspace is itself
        self.assertIsNone(self.base_of("nowhere"))

    def test_a_branch_cut_from_the_branch_of_other_work(self) -> None:
        git(self.wrapper, "checkout", "-q", "-b", "spec/001-a")
        self.note("specs/001-a/light-plan.md")
        start = self.note("docs/a.md")
        git(self.wrapper, "checkout", "-q", "-b", "spec/002-b")
        self.note("specs/002-b/light-plan.md")
        self.note("docs/b.md")
        self.assertEqual(self.base_of(self.base), start)
        git(self.wrapper, "checkout", "-q", "-b", "mine")
        self.assertEqual(self.base_of(self.base, "specs/002-b"), start)

    def test_after_a_merge_of_the_default_branch_its_files_are_not_the_works(self) -> None:
        git(self.wrapper, "checkout", "-q", "-b", "spec/001-a")
        self.note("specs/001-a/light-plan.md")
        self.note("docs/a.md")
        git(self.wrapper, "checkout", "-q", "main")
        self.write("docs/colleague.md", "`new_name` is theirs.\n")
        merged = commit(self.wrapper, "a colleague's")
        git(self.wrapper, "checkout", "-q", "spec/001-a")
        git(self.wrapper, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "merge", "-q", "--no-ff", "-m", "Merge main", "main")
        self.assertEqual(self.base_of(self.base), merged)
        self.set_profile({})
        done = self.run_script("comment-claims.py", "--profile", self.profile_path, "--base", self.base)
        self.assertIn("; 1 changed documents of the workspace read", done.stdout)
        self.assertNotIn("colleague", done.stdout)

    def test_on_the_default_branch_the_date_decides(self) -> None:
        start = git(self.wrapper, "rev-parse", "HEAD").strip()
        env = {**os.environ, "GIT_COMMITTER_DATE": "2030-01-01T00:00:00Z"}
        self.write("docs/a.md", "x\n")
        git(self.wrapper, "add", "-A")
        subprocess.run(["git", "-C", self.wrapper, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-qm", "later"], check=True, env=env)
        self.assertEqual(self.base_of(self.base), start)

    def test_the_documents_of_the_workspace_are_read_for_claims(self) -> None:
        self.write("docs/earlier.md", "`new_name` was planned.\n")
        commit(self.wrapper, "other work")
        git(self.wrapper, "checkout", "-q", "-b", "spec/001-a")
        self.write("docs/a.md", "# A\n\nThe name comes from `new_name`.\n")
        self.write("specs/001-a/light-plan.md", "new_name\n")
        self.set_profile({})
        done = self.run_script("comment-claims.py", "--profile", self.profile_path, "--base", self.base)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(done.stdout.splitlines(), ["docs/a.md:3 (workspace): names new_name (src/old.py)", "    The name comes from `new_name`.",
                                                    "comment-claims: 1 blocks in 1 files; 2 changed definitions; 1 changed documents of the workspace read"])
        head = self.run_script("comment-claims.py", "--profile", self.profile_path, "--base", self.base, "--head", "HEAD")
        self.assertNotIn("workspace", head.stdout)


class SourceRootTests(WrapperCase):
    def test_source_root_reads_source_root_and_defaults_to_the_project(self) -> None:
        self.assertEqual(quality_profile.source_root(self.wrapper), os.path.normpath(self.app))
        os.remove(os.path.join(self.wrapper, ".claude", "project-config.json"))
        self.assertEqual(quality_profile.source_root(self.wrapper), os.path.abspath(self.wrapper))
        self.write(".claude/project-config.json", json.dumps({"PROJECT_NAME": "x"}))
        self.assertEqual(quality_profile.source_root(self.wrapper), os.path.abspath(self.wrapper))

    def test_an_unusable_source_root_raises(self) -> None:
        for value in ("../outside", "missing-dir", 3):
            self.write(".claude/project-config.json", json.dumps({"SOURCE_ROOT": value}))
            with self.assertRaises(quality_profile.ProfileError):
                quality_profile.source_root(self.wrapper)

    def test_source_path_accepts_both_forms(self) -> None:
        self.assertEqual(quality_profile.source_path("app/src/old.py", self.wrapper), "src/old.py")
        self.assertEqual(quality_profile.source_path("src/old.py", self.wrapper), "src/old.py")
        self.assertEqual(quality_profile.source_path("app/", self.wrapper), ".")
        self.assertEqual(quality_profile.source_path(os.path.join(self.app, "src"), self.wrapper), "src")

    def test_hub_paths_are_validated_under_the_source_root(self) -> None:
        hubs = {"commitPattern": "^feat", "window": 2, "threshold": 1, "paths": ["src/"]}
        self.assertEqual(quality_profile.validate({"hubFiles": hubs}, repo=self.wrapper), [])
        hubs["paths"] = ["docs/"]
        self.assertTrue(quality_profile.validate({"hubFiles": hubs}, repo=self.wrapper))


    def test_search_paths_may_be_written_from_the_source_root(self) -> None:
        self.write("app/packages/a/src/x.py", "a = 1\n")
        self.write("app/packages/b/src/x.py", "a = 1\n")
        self.write("docs/a.md", "a\n")
        hubs = {"commitPattern": "^feat", "window": 2, "threshold": 1, "paths": ["packages/*/src/"]}
        profile = {"searchScopes": ["packages/*/src/", "app/src/", "docs/"], "hubFiles": hubs,
                   "generatedDirs": ["packages/a/src/generated/", "app/src/target/"]}
        self.assertEqual(quality_profile.validate(profile, repo=self.wrapper), [])
        self.assertEqual(quality_profile.search_pathspecs(profile, self.wrapper),
                         ["app/packages/a/src/", "app/packages/b/src/", "app/src/", "docs/",
                          ":(exclude)app/packages/a/src/generated/", ":(exclude)app/src/target/"])
        self.assertEqual(quality_profile.source_paths("packages/*/src/", self.wrapper), ["packages/a/src/", "packages/b/src/"])

    def test_the_source_repository_has_a_ref_of_its_own(self) -> None:
        profile = {"integrationRef": "origin/main", "sourceIntegrationRef": "origin/develop"}
        self.assertEqual(quality_profile.source_ref(profile, self.wrapper), "origin/develop")
        self.assertEqual(quality_profile.source_ref({"integrationRef": "origin/main"}, self.wrapper), "origin/main")
        self.assertEqual(quality_profile.source_ref(profile, self.app), "origin/main")  # not a wrapper

    def test_init_reads_the_default_branch_of_the_source_repository(self) -> None:
        git(self.app, "update-ref", "refs/remotes/origin/develop", "HEAD")
        git(self.app, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/develop")
        done = self.run_script("quality_profile.py", "init", "--profile", self.profile_path, "--integration-ref", "origin/main")
        self.assertEqual(done.returncode, 0, done.stderr)
        with open(self.profile_path, encoding="utf-8") as handle:
            data = json.load(handle)
        self.assertEqual((data["integrationRef"], data["sourceIntegrationRef"]), ("origin/main", "origin/develop"))
        self.assertNotIn("sourceIntegrationRef", done.stdout)

    def test_init_says_when_the_source_repository_names_no_default_branch(self) -> None:
        done = self.run_script("quality_profile.py", "init", "--profile", self.profile_path, "--integration-ref", "origin/main")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("sourceIntegrationRef is unset", done.stdout)

    def test_a_ref_the_source_repository_lacks_is_an_error_that_names_the_key(self) -> None:
        self.set_profile({"integrationRef": "origin/main", "newExports": {"patterns": [PATTERN]}, "baselineFile": ".claude/b.json",
                          "ratchets": [{"name": "x", "countCommand": "echo 1"}],
                          "hubFiles": {"commitPattern": "^base", "window": 1, "threshold": 1, "paths": ["src/"]}})
        for args in (["comment_lint.py"], ["comment-claims.py"], ["new-exports.py"], ["ratchet.py", "rebase"]):
            done = self.run_script(*args, "--profile", self.profile_path)
            self.assertEqual(done.returncode, 2, args)
            self.assertIn("origin/main does not resolve in", done.stderr, args)
            self.assertIn("sourceIntegrationRef", done.stderr, args)
        done = self.run_script("hub-files.py", "--profile", self.profile_path, "list")
        self.assertEqual((done.returncode, "sourceIntegrationRef" in done.stderr), (2, True), done.stderr)


class WrapperScriptTests(WrapperCase):
    def test_the_default_base_is_the_ref_of_the_source_repository(self) -> None:
        self.set_profile({"integrationRef": "no-such-ref", "sourceIntegrationRef": "main", "newExports": {"patterns": [PATTERN]},
                          "hubFiles": {"commitPattern": "^base", "window": 1, "threshold": 1, "paths": ["src/"]}})
        self.write("app/src/old.py", "# From AC-4.\ndef old_name():\n    pass\n\ndef new_name():\n    pass\n")
        self.assertIn("new-exports=1", self.run_script("new-exports.py", "--profile", self.profile_path).stdout)
        self.assertIn("on main", self.run_script("hub-files.py", "--profile", self.profile_path, "list").stdout)
        self.assertIn("C1", self.run_script("comment_lint.py", "--profile", self.profile_path).stdout)

    def test_new_exports_diffs_the_source_repository(self) -> None:
        for files in (["src/**/*.py"], ["app/src/**/*.py"]):
            self.set_profile({"integrationRef": "main", "newExports": {"patterns": [dict(PATTERN, files=files)]}})
            for extra in (("--base", self.base), ()):
                done = self.run_script("new-exports.py", "--profile", self.profile_path, *extra)
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertIn("src/old.py:4: new_name", done.stdout)
                self.assertIn("new-exports=1", done.stdout)

    def test_new_exports_fails_loudly_on_a_revision_of_neither_repository(self) -> None:
        self.set_profile({"newExports": {"patterns": [PATTERN]}})
        done = self.run_script("new-exports.py", "--profile", self.profile_path, "--base", "no-such-rev")
        self.assertEqual(done.returncode, 2)
        self.assertIn("bad revision", done.stderr)

    def test_copies_reads_added_lines_in_the_source_repository(self) -> None:
        group = "echo '3 2 src/dup.py:1-2 src/x.py:1-2 src/y.py:1-2'"
        self.set_profile({"baselineFile": ".claude/b.json",
                          "ratchets": [{"name": "dup", "countCommand": "echo 0", "groupsCommand": group}]})
        args = ("ratchet.py", "copies", "--profile", self.profile_path, "--added-since", "HEAD", "--files")
        # dup.py is committed in the source repository and untracked by the wrapper: nothing is added.
        for path in ("src/dup.py", "app/src/dup.py"):
            done = self.run_script(*args, path)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertIn("copies: 0 group(s)", done.stdout)
        self.write("app/src/dup.py", "a = 1\nb = 3\n")
        self.assertIn("copies: 1 group(s)", self.run_script(*args, "src/dup.py").stdout)
        missing = self.run_script(*args, "src/x.py")
        self.assertEqual(missing.returncode, 2)
        self.assertIn("not in the source repository", missing.stderr)

    def test_matches_counts_the_source_repository_and_fails_on_a_missing_path(self) -> None:
        for path in ("src/", "app/src/"):
            done = self.run_script("count-tools.py", "matches", "^def ", path)
            self.assertEqual((done.returncode, done.stdout), (0, "2\n"), done.stderr)
        done = self.run_script("count-tools.py", "matches", "^def ", "nowhere/")
        self.assertEqual(done.returncode, 2)
        self.assertTrue(done.stderr.startswith("count-tools: no such path under the source root"), done.stderr)

    def test_ratchet_rebase_takes_the_integration_state_and_only_that(self) -> None:
        baseline = os.path.join(self.wrapper, ".claude", "b.json")
        self.write(".claude/b.json", json.dumps({"note": "kept", "baselines": {"lines": 1}}))
        self.set_profile({"integrationRef": "origin/x", "sourceIntegrationRef": "main", "baselineFile": ".claude/b.json",
                          "ratchets": [{"name": "lines", "countCommand": "cat app/src/*.py | wc -l"}]})
        args = ("ratchet.py", "rebase", "--profile", self.profile_path)
        refused = self.run_script(*args)  # `feature` holds a commit of its own
        self.assertEqual(refused.returncode, 2)
        self.assertIn("commits that are not on main", refused.stderr)
        git(self.app, "checkout", "-q", "main")
        self.write("app/src/loose.py", "x = 1\n")
        self.assertIn("uncommitted", self.run_script(*args).stderr)
        os.remove(os.path.join(self.app, "src", "loose.py"))
        done = self.run_script(*args)
        self.assertEqual((done.returncode, done.stdout.strip()), (0, "lines=4 (baseline 1) RAISED"), done.stderr)
        with open(baseline, encoding="utf-8") as handle:
            data = json.load(handle)
        self.assertEqual((data["note"], data["baselines"], data["sourceSha"], data["sourceIntegrationRef"]),
                         ("kept", {"lines": 4}, self.base, "main"))

    def test_forbidden_forms_are_searched_in_both_repositories(self) -> None:
        self.write("app/src/money.py", "def round_money():\n    pass\n")
        self.write("app/dist/out.py", "to_fixed(2)\n")
        self.write("docs/note.py", "to_fixed(2)\n")
        commit(self.app, "money")
        self.write("app/src/old.py", "to_fixed(2)\nx = to_fixed(2)\n")
        self.write("docs/architecture.md", "## Registry\n\n| Concept | Kind | Single definition | Status | Forbidden form |\n"
                   "|---|---|---|---|---|\n| Money | shared helper | `app/src/money.py` `round_money` | single | "
                   "`re:to_fixed` `in:src/*.py` `in:docs/*.py` |\n")
        binding = {"canonicalSources": {"doc": "docs/architecture.md", "heading": "## Registry"}}
        in_app, in_docs = "app/src/old.py:2 Money", "docs/note.py:1 Money"
        for scopes, expected in ((["app/src/", "docs/"], (True, True)), (["app/"], (True, False)),
                                 (["docs/"], (False, True)), ([], (True, True))):
            with self.subTest(scopes=scopes):
                generated = ["app/dist/"] if scopes == ["app/"] else []
                self.set_profile(dict(binding, searchScopes=scopes, generatedDirs=generated))
                out = self.run_script("check-canonical-sources.py", "--profile", self.profile_path, "--forbidden").stdout
                self.assertEqual((in_app in out, in_docs in out), expected, out)
                self.assertNotIn("app/dist", out)  # `in:` leaves it out, or `generatedDirs` does
        self.set_profile(dict(binding, searchScopes=["app/src/"]))
        done = self.run_script("check-canonical-sources.py", "--profile", self.profile_path, "--forbidden", "--base", "HEAD")
        self.assertEqual(done.returncode, 1, done.stderr)
        self.assertIn("app/src/old.py:2 added Money", done.stdout)

    def test_hub_files_reads_the_source_history(self) -> None:
        self.set_profile({"integrationRef": "feature",
                          "hubFiles": {"commitPattern": "^feat", "window": 2, "threshold": 1, "paths": ["src/"]}})
        done = self.run_script("hub-files.py", "--profile", self.profile_path, "list")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("hub 1/2 src/old.py", done.stdout)
        done = self.run_script("hub-files.py", "--profile", self.profile_path, "check", "--files", "app/src/old.py")
        self.assertIn("hub 1/2 src/old.py", done.stdout)


if __name__ == "__main__":
    unittest.main()
