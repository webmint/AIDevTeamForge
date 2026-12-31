"""Tests for scripts/forge/wip-commits.py: whose the work commits are, the rollback of a run, the squash of a feature.

Run: python3 -m unittest discover -s tests/scripts/forge -v
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
SCRIPT = os.path.join(REPO, "scripts", "forge", "wip-commits.py")
FEATURE = "PROJ-7-cart"
ENV = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t",
       "GIT_COMMITTER_EMAIL": "t@example.com", "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull}


class Case(unittest.TestCase):
    """A standalone project: everything happens in the workspace repository."""
    source = "."

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = os.path.realpath(tmp.name)
        self.root = os.path.join(self.tmp, "work space")
        self.src = os.path.normpath(os.path.join(self.root, self.source))
        os.makedirs(self.src)
        self.git("init", "-q", "-b", "main", repo=self.root)
        self.write(".gitignore", ".claude/wip.md\napps/\n", self.root)
        self.write("notes.txt", "one\n", self.root)
        self.write("gone.txt", "one\n", self.root)
        self.write(".claude/project-config.json", json.dumps({"SOURCE_ROOT": self.source, "DEFAULT_BRANCH": "main"}), self.root)
        self.write(f"specs/{FEATURE}/spec.md", "spec\n", self.root)
        self.write(f"specs/{FEATURE}/tasks/002-total.md", "# Task 002\n\n## Files\n- `src/a.ts` (modify)\n- src/b.ts\n\n## Notes\nsee notes.txt\n",
                   self.root)
        self.commit("base", self.root)
        self.git("switch", "-q", "-c", f"spec/{FEATURE}", repo=self.root)
        if self.src != self.root:
            self.git("init", "-q", "-b", "develop")
            self.write("src/a.ts", "a\n")
            self.commit("client base")

    def git(self, *args, repo=None):
        done = subprocess.run(["git", *args], cwd=repo or self.src, capture_output=True, text=True, env=ENV)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout.strip()

    def write(self, rel, text, base=None):
        path = os.path.join(base or self.src, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)

    def read(self, rel, base=None):
        with open(os.path.join(base or self.root, rel), encoding="utf-8") as handle:
            return handle.read()

    def commit(self, message, repo=None, *args):
        self.git("add", "-A", repo=repo)
        self.git("commit", "-q", "--allow-empty", "-m", message, *args, repo=repo)
        return self.head(repo)

    def head(self, repo=None):
        return self.git("rev-parse", "HEAD", repo=repo)

    def subjects(self, repo=None, *args):
        return self.git("log", "--format=%s", *args, repo=repo).splitlines()

    def script(self, *args):
        done = subprocess.run([sys.executable, SCRIPT, *args, "--root", self.root], capture_output=True, text=True, env=ENV)
        return done.returncode, done.stdout + done.stderr

    def ok(self, *args):
        code, out = self.script(*args)
        self.assertEqual(code, 0, out)
        return out

    def stop(self, *args, says=""):
        code, out = self.script(*args)
        self.assertEqual(code, 1, out)
        self.assertIn(says, out)
        return out

    def files(self, verb="check"):
        """The paths that this verb asks about; nothing else stops it."""
        code, out = self.script(verb)
        self.assertEqual(code, 3, out)
        return [line[2:] for line in out.splitlines()[1:-1]]

    def start(self, command="implement", scope="src/a.ts", title="Task: 2 — total"):
        """The checkpoint and the marker, as `_implement-pipeline.md` writes them."""
        before = self.git("status", "--porcelain", "--untracked-files=all", repo=self.root) or "none"
        label = "Pre-fix: total" if command == "fix" else "Pre-task 2: total"
        self.git("commit", "-q", "--only", "--allow-empty", "-m", f"[checkpoint] {label}", repo=self.root)
        source = "Commit: N/A\nBranch: N/A" if self.src == self.root else \
            f"Commit: {self.head()}\nBranch: {self.git('branch', '--show-current')}\nClean start: yes"
        block = "## Fix\nBug: total" if command == "fix" else f"## Task\nFeature: {FEATURE}\n{title}"
        self.write(".claude/wip.md", f"# Work In Progress\n\n## Command\n{command}\n\n{block}\n\n## Started\nPhase: 3\n\n"
                   f"## Files Being Modified\n- {scope}\n\n## Rollback Point\nCommit: {self.head(self.root)}\nBranch: "
                   f"{self.git('branch', '--show-current', repo=self.root)}\n\n## Source Repo Checkpoint\n{source}\n\n"
                   f"## Changed Before the Run\n{before}\n", self.root)

    def proven(self):
        """What the squash of a fix asks for (test_fix_close.py): its review, and a check or the reason why none ran."""
        done = subprocess.run([sys.executable, os.path.join(REPO, "scripts", "forge", "task-review.py"), "record", "--verdict", "APPROVE", "--wip",
                               os.path.join(self.root, ".claude", "wip.md")], capture_output=True, text=True, env=ENV)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.write(".claude/wip.md", self.read(".claude/wip.md") + "## Checks not run\n- Checks: the project has none\n", self.root)

    def record(self, feature, base, branch=None, task=1):
        line = f"**Branch**: {branch}\n" if branch else ""
        self.write(f"specs/{feature}/reviews/task-{task:03d}.md",
                   f"## Review 1 (x)\n**Verdict**: APPROVE\n**Base**: {base}\n{line}**Tree**: sha256:{'0' * 64}\n", self.root)


class Rollback(Case):
    def test_the_run_goes_and_the_users_edits_come_back(self):
        before = self.head(self.root)
        self.write("notes.txt", "mine\n", self.root)
        self.write("mine new.txt", "mine\n", self.root)
        os.remove(os.path.join(self.root, "gone.txt"))
        self.write("src/a.ts", "mine\n")
        self.git("add", "src/a.ts")
        self.git("commit", "-q", "-m", "a", "--", "src/a.ts")
        before = self.head(self.root)
        self.start()
        self.write("src/a.ts", "run\n")
        self.git("add", "src/a.ts")
        self.git("commit", "-q", "-m", "[WIP] Task 2: total — agent execution complete")
        self.write("src/b.ts", "left by the run\n")
        self.assertEqual(self.ok("check"), "ok\n")
        out = self.ok("rollback")
        self.assertEqual(self.head(self.root), before)
        self.assertEqual((self.read("notes.txt"), self.read("mine new.txt"), self.read("src/a.ts")), ("mine\n", "mine\n", "mine\n"))
        self.assertFalse(os.path.exists(os.path.join(self.root, "gone.txt")))
        self.assertFalse(os.path.exists(os.path.join(self.root, "src/b.ts")))
        self.assertIn("your own edits are back: gone.txt, notes.txt", out)
        self.assertTrue(os.path.exists(os.path.join(self.root, ".claude/wip.md")))
        self.ok("rollback")  # again: nothing is lost
        self.assertEqual(self.read("notes.txt"), "mine\n")

    def test_edits_the_run_also_touched_stay_in_the_stash(self):
        self.write("src/a.ts", "a\n")
        self.commit("a", self.root)
        self.write("src/a.ts", "mine\n")
        self.write("other/src/a.ts", "x\n")
        self.start()
        self.write("src/a.ts", "mine and the run\n")
        self.assertIn("only in the stash, your edits and the run's together: src/a.ts", self.ok("rollback"))
        self.assertEqual(self.read("src/a.ts"), "a\n")

    def test_a_rollback_that_died_after_its_stash_gives_the_edits_back_when_run_again(self):
        self.write("notes.txt", "mine\n", self.root)
        self.start()
        point = self.head(self.root)[:10]
        self.git("stash", "push", "-q", "-m", f"forge rollback 2026-01-01 {point}", repo=self.root)
        self.ok("rollback")
        self.assertEqual(self.read("notes.txt"), "mine\n")

    def test_another_branch_is_left_alone(self):
        self.start()
        self.git("switch", "-q", "main", repo=self.root)
        kept = self.commit("the user's", self.root)
        for verb in ("check", "rollback"):
            self.stop(verb, says=f"`main` is checked out, the run was on `spec/{FEATURE}`")
        self.assertEqual(self.head(self.root), kept)

    def test_a_marker_without_a_branch_is_read_only_when_one_branch_holds_the_checkpoint(self):
        self.start()
        text = self.read(".claude/wip.md")
        self.write(".claude/wip.md", text.replace(f"Branch: spec/{FEATURE}\n", "", 1), self.root)
        self.git("switch", "-q", "main", repo=self.root)
        self.stop("rollback", says=f"`main` is checked out, the run was on `spec/{FEATURE}`")
        self.git("switch", "-q", f"spec/{FEATURE}", repo=self.root)
        self.git("branch", "backup", repo=self.root)
        out = self.stop("rollback", says=f"these branches hold its checkpoint: backup, spec/{FEATURE};")
        self.assertIn("below `Commit:` under `## Rollback Point`", out)
        self.git("branch", "-D", "backup", repo=self.root)
        self.ok("rollback")
        self.assertEqual(self.subjects(self.root), ["base"])

    def test_what_git_stash_cannot_take_is_unstaged_first(self):
        self.write("src/a.ts", "a\n")
        self.write("src/old name.ts", "one\ntwo\nthree\n")
        base = self.commit("files")
        self.write("notes.txt", "mine\n", self.root)
        self.git("stash", "push", "-q", "notes.txt", repo=self.root)
        self.write("notes.txt", "other\n", self.root)
        self.git("commit", "-q", "-am", "notes", repo=self.root)
        self.start()
        self.commit("[WIP] Task 2: total — tests")
        subprocess.run(["git", "stash", "pop"], cwd=self.root, capture_output=True, env=ENV, check=False)  # a conflict
        self.git("rm", "-q", "src/a.ts")
        self.git("mv", "src/old name.ts", "src/new.ts")
        self.write("src/n.ts", "n\n")
        self.git("add", "-N", "src/n.ts")
        self.assertIn("UU notes.txt", self.git("status", "--porcelain", repo=self.root))
        self.ok("claim", "--run")
        out = self.ok("rollback")
        self.assertIn("src/a.ts, src/n.ts, src/new.ts, src/old name.ts", out)
        self.assertEqual(self.git("status", "--porcelain", repo=self.root), "")
        self.assertEqual(self.git("diff", base, "HEAD", "--", "src"), "")

    def test_a_squash_that_died_can_be_rolled_back(self):
        self.write("src/a.ts", "a\n")
        before = self.commit("a")
        self.start("fix")
        self.git("rm", "-q", "src/a.ts")
        self.write("src/b.ts", "b\n")
        self.git("add", "src")
        self.git("commit", "-q", "-m", "[WIP] Fix: total — fix applied")
        self.git("update-ref", f"refs/forge/squash/spec/{FEATURE}", "HEAD")
        self.git("reset", "-q", "--soft", before)
        self.ok("rollback")
        self.assertEqual((self.head(), self.read("src/a.ts", self.src)), (before, "a\n"))
        self.assertEqual(self.git("for-each-ref", "refs/forge"), "")

    def test_the_old_head_is_named(self):
        self.start()
        self.write("mine.txt", "mine\n")
        self.git("add", "mine.txt")
        old = self.commit("[WIP] Task 2: total — tests")
        self.assertIn(f"it was at {old[:10]}", self.ok("rollback"))

    def test_the_users_files_that_git_would_overwrite_or_delete(self):
        self.write("local.json", "tracked\n")
        self.commit("local")
        self.write("draft.txt", "mine\n", self.root)
        self.start()
        self.git("rm", "-q", "local.json")
        self.write(".gitignore", ".claude/wip.md\napps/\nlocal.json\n", self.root)
        self.write("draft.txt", "mine\nthe run's\n", self.root)
        self.commit("[WIP] Task 2: total — tests")
        self.write("local.json", "the user's, ignored\n")
        out = self.ok("rollback")
        self.assertIn("holds what was uncommitted: local.json\n", out)
        self.assertEqual(self.git("show", "stash^3:local.json"), "the user's, ignored")
        self.assertIn("in place with what the run changed in them: draft.txt", out)
        self.assertEqual(self.read("draft.txt"), "mine\nthe run's\n")

    def test_work_inside_a_submodule_stays(self):
        inner = os.path.join(self.tmp, "inner")
        os.makedirs(inner)
        self.git("init", "-q", repo=inner)
        self.write("f", "one\n", inner)
        self.commit("inner", inner)
        self.git("-c", "protocol.file.allow=always", "submodule", "add", "-q", inner, "vendor/inner")
        self.commit("submodule")
        self.git("config", "submodule.recurse", "true")
        self.write("vendor/inner/f", "the user's\n")
        self.start()
        self.ok("rollback")
        self.assertEqual(self.read("vendor/inner/f"), "the user's\n")

    def test_a_missing_checkpoint_and_a_rebased_one(self):
        self.start()
        self.commit("[WIP] Task 2: total — tests", self.root)
        self.git("commit", "-q", "--amend", "--allow-empty", "-m", "base again", repo=self.root)
        self.git("reset", "-q", "--soft", "main", repo=self.root)
        self.commit("rewritten", self.root)
        self.stop("rollback", says="is not in the history of")
        self.write(".claude/wip.md", "## Command\nimplement\n\n## Rollback Point\nCommit: [hash]\nBranch: main\n", self.root)
        self.stop("rollback", says="missing or not a commit")
        os.remove(os.path.join(self.root, ".claude/wip.md"))
        self.assertEqual(self.script("rollback")[0], 2)

    def test_the_users_commit_stops_it_until_a_tag_keeps_it(self):
        self.start()
        self.commit("[WIP] Task 2: total — tests", self.root)
        self.commit('Revert "[WIP] Task 2: total — tests"', self.root)
        self.commit(f"[WIP] Docs: {FEATURE} — implement run report", self.root)
        self.write("x.txt", "x\n", self.root)
        mine = self.commit("[WIP] Task 21: mine", self.root)
        out = self.stop("rollback", says=mine[:10])
        self.assertNotIn("run report", out)
        self.assertEqual(self.head(self.root), mine)
        self.git("tag", "keep", repo=self.root)
        self.ok("rollback")
        self.assertEqual(self.subjects(self.root), ["base"])

    def test_pushed_commits_need_the_users_word(self):
        self.git("init", "-q", "--bare", os.path.join(self.tmp, "remote"), repo=self.tmp)
        self.git("remote", "add", "origin", os.path.join(self.tmp, "remote"), repo=self.root)
        self.start()
        self.commit("[WIP] Task 2: total — tests", self.root)
        self.git("push", "-q", "origin", "HEAD", repo=self.root)
        self.stop("rollback", says="pushed: workspace: 2 commit(s)")
        self.ok("rollback", "--pushed-ok")

    def test_an_old_marker_without_a_snapshot_asks_about_the_rest(self):
        self.start()
        self.write("src/a.ts", "run\n")
        self.write("whose.txt", "?\n", self.root)
        self.write(".claude/wip.md", self.read(".claude/wip.md").split("## Changed Before")[0], self.root)
        self.assertEqual(self.files("rollback"), ["whose.txt"])
        self.ok("claim", "--user")
        self.ok("rollback")
        self.assertEqual(self.read("whose.txt"), "?\n")
        self.assertFalse(os.path.exists(os.path.join(self.root, "src/a.ts")))

    def test_a_project_in_a_folder_of_a_larger_repository(self):
        inner = os.path.join(self.root, "pkg")
        self.write("pkg/.claude/project-config.json", "{}", self.root)
        self.write("pkg/src/a.ts", "a\n", self.root)
        self.write("pkg/n.txt", "a\n", self.root)
        self.git("add", "-f", "-A", repo=self.root)
        self.commit("pkg", self.root)
        self.write("pkg/src/a.ts", "mine\n", self.root)
        self.write("pkg/n.txt", "mine\n", self.root)
        self.start()
        os.replace(
            os.path.join(self.root, ".claude/wip.md"), os.path.join(inner, ".claude/wip.md"))
        self.root = inner
        out = self.ok("rollback")
        self.assertIn("back: pkg/n.txt", out)
        self.assertIn("together: pkg/src/a.ts", out)


class Foreign(Case):
    """Files that changed after a crash, in the repository with the product code."""

    def crash(self):
        self.write("README.md", "client\n")
        self.write("old.txt", "old\n")
        self.commit("more")
        self.start(scope="see task file")
        self.write("src/a.ts", "run\n")
        self.commit("[WIP] Task 2: total — agent execution complete")
        self.write("src/a.ts", "run 2\n")
        self.write("src/b.ts", "run\n")
        self.write(f"specs/{FEATURE}/tasks/002-total.md", self.read(f"specs/{FEATURE}/tasks/002-total.md") + "done\n", self.root)
        self.write(".claude/memory/MEMORY.md", "m\n", self.root)

    def edit(self):
        self.write("README.md", "mine\n")
        self.write("src/my new.ts", "mine\n")
        os.remove(os.path.join(self.src, "old.txt"))
        inside = "" if self.src == self.root else self.source + "/"
        return [inside + name for name in ("README.md", "old.txt", "src/my new.ts")]

    def mine(self):
        self.assertEqual((self.read("README.md", self.src), self.read("src/my new.ts", self.src)), ("mine\n", "mine\n"))
        self.assertFalse(os.path.exists(os.path.join(self.src, "old.txt")))

    def test_without_foreign_files_nothing_is_asked(self):
        self.crash()
        self.assertEqual(self.ok("check"), "ok\n")

    def test_the_users_files_are_asked_about_once_and_survive_a_rollback(self):
        self.crash()
        names = self.edit()
        self.git("add", "README.md")
        self.assertEqual(self.files(), names)
        self.assertEqual(self.files("rollback"), names)
        self.ok("claim", "--user")
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "")
        self.assertEqual(self.ok("check"), "ok\n")
        self.ok("rollback")
        self.mine()
        self.assertFalse(os.path.exists(os.path.join(self.src, "src/b.ts")))

    def test_the_answer_may_differ_per_file(self):
        self.crash()
        names = self.edit()
        self.ok("claim", "--run", names[0])
        self.assertEqual(self.files(), names[1:])
        self.ok("claim", "--user", *names[1:])
        self.assertEqual(self.ok("check"), "ok\n")
        self.assertEqual(self.script("claim", "--user", "src/a.ts")[0], 2)

    def test_a_file_staged_and_changed_again_is_left(self):
        self.crash()
        self.write("README.md", "one\n")
        self.git("add", "README.md")
        self.write("README.md", "two\n")
        self.stop("claim", "--user", says="staged, and changed again")
        self.assertEqual(self.git("show", ":README.md"), "one")

    def test_another_branch_comes_first(self):
        self.crash()
        self.edit()
        self.git("switch", "-q", "-c", "hotfix")
        for args in (["check"], ["claim", "--user"]):
            self.assertIn("is checked out, the run was on", self.stop(*args))

    def test_the_bug_file_is_the_runs(self):
        self.start("fix", "src/a.ts")
        self.write(".claude/wip.md", self.read(".claude/wip.md").replace("Bug: total", "Bug: total\nBug file: bugs/001-x.md\nTest: src/a.test.ts"),
                   self.root)
        self.write("bugs/001-x.md", "x\n", self.root)
        self.write("src/a.test.ts", "x\n")
        self.assertEqual(self.ok("check"), "ok\n")


class FindingsForeign(Case):
    """The marker of a run over several findings: the report it names and that report's accepted.md are the run's."""
    report = f"specs/{FEATURE}/review.md"
    accepted = f"specs/{FEATURE}/reviews/accepted.md"

    def start_findings(self, report):
        self.start(command="fix")
        marker = self.read(".claude/wip.md").replace("Bug: total", f"Type: findings\nReport: {report}\nSettled: none")
        self.write(".claude/wip.md", marker, self.root)

    def edit(self, *paths):
        for path in paths:
            self.write(path, "changed\n", self.root)

    def test_the_report_and_its_accepted_file_are_the_runs(self):
        self.write(self.report, "**Fix now**: REV-1\n", self.root)
        self.commit("report", self.root)
        self.start_findings(self.report)
        self.edit(self.report, self.accepted)
        self.assertEqual(self.ok("check"), "ok\n")

    def test_nothing_else_becomes_the_runs(self):
        others = [f"specs/{FEATURE}/review.md.bak", f"specs/{FEATURE}/reviews/other.md", f"specs/{FEATURE}/verification.md",
                  "specs/PROJ-8-other/review.md", "specs/PROJ-8-other/reviews/accepted.md"]
        self.start_findings(self.report)
        self.edit(*others)
        self.assertEqual(self.files(), sorted(others))

    def outside(self, report):
        self.start_findings(report)
        self.edit("pr-review.md", "reviews/accepted.md")
        self.assertEqual(self.files(), ["pr-review.md", "reviews/accepted.md"])

    def test_no_report_adds_nothing(self):
        self.outside("none")

    def test_a_report_outside_specs_adds_nothing(self):
        self.outside("pr-review.md")


class WrapperForeign(Foreign):
    source = "apps/my shop"

    def test_no_commit_of_the_run_takes_them_and_the_next_task_starts(self):
        self.crash()
        names = self.edit()
        self.ok("claim", "--user")
        self.ok("stage")
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "src/a.ts\nsrc/b.ts")
        self.stop("clean", says="src/a.ts")
        self.git("commit", "-q", "-m", "[WIP] Task 2: total — complete")
        self.git("add", "-A", repo=self.root)
        self.git("commit", "-q", "-m", "[WIP] Task 2: total — complete", repo=self.root)
        os.remove(os.path.join(self.root, ".claude/wip.md"))
        self.assertEqual(self.ok("clean").splitlines(), [f' M "{names[0]}"', f' D "{names[1]}"', f'?? "{names[2]}"'])
        preflight = [sys.executable, os.path.join(os.path.dirname(SCRIPT), "wave-preflight.py"), self.root]
        self.assertEqual(subprocess.run(preflight, capture_output=True, text=True, env=ENV).returncode, 0)
        self.write("src/a.ts", "whose?\n")
        self.assertEqual(subprocess.run(preflight, capture_output=True, text=True, env=ENV).returncode, 1)
        self.git("checkout", "--", "src/a.ts")
        self.commit("the user commits")
        self.assertEqual(self.ok("clean"), "none\n")
        self.write("README.md", "again\n")
        self.stop("clean", says="README.md")

    def test_the_review_record_leaves_them_out(self):
        self.crash()
        args = [sys.executable, os.path.join(os.path.dirname(SCRIPT), "task-review.py"), "hash", "--wip",
                os.path.join(self.root, ".claude/wip.md")]
        reviewed = subprocess.run(args, capture_output=True, text=True, env=ENV, check=True).stdout
        self.edit()
        self.assertNotEqual(subprocess.run(args, capture_output=True, text=True, env=ENV, check=True).stdout, reviewed)
        self.ok("claim", "--user")
        self.assertEqual(subprocess.run(args, capture_output=True, text=True, env=ENV, check=True).stdout, reviewed)

    def test_without_a_run_the_paths_are_named(self):
        self.write("src/a.ts", "mine\n")
        self.assertEqual(self.script("claim", "--user")[0], 2)
        self.ok("claim", "--user", "apps/my shop/src/a.ts")
        self.assertIn("src/a.ts", self.ok("clean"))


class WrapperRollback(Case):
    source = "apps/my shop"

    def run_a_task(self):
        self.start()
        self.write("src/a.ts", "run\n")
        self.commit("[WIP] Task 2: total — agent execution complete")
        self.write(f"specs/{FEATURE}/tasks/002.md", "x\n", self.root)
        self.git("add", "specs", repo=self.root)
        self.git("commit", "-q", "-m", "[WIP] Task 2: total — agent execution complete", repo=self.root)

    def test_both_repositories_go_back_and_the_users_edits_too(self):
        self.write("notes.txt", "mine\n", self.root)
        was, client = self.head(self.root), self.head()
        self.run_a_task()
        self.write("src/new.ts", "left\n")
        os.makedirs(os.path.join(self.src, "vendor/x"))
        self.git("init", "-q", repo=os.path.join(self.src, "vendor/x"))
        self.write("vendor/x/f", "x\n")
        self.assertEqual(self.files(), ["apps/my shop/src/new.ts", "apps/my shop/vendor/x/"])
        self.ok("claim", "--run")
        out = self.ok("rollback")
        self.assertEqual((self.head(self.root), self.head()), (was, client))
        self.assertEqual((self.read("notes.txt"), self.read("src/a.ts", self.src)), ("mine\n", "a\n"))
        self.assertFalse(os.path.exists(os.path.join(self.src, "src/new.ts")))
        self.assertIn("source: left in place, a git repository of its own: vendor/x/", out)

    def test_one_repository_on_another_branch_stops_both(self):
        self.run_a_task()
        self.git("switch", "-q", "-c", "hotfix")
        kept, was = self.commit("the user's"), self.head(self.root)
        self.stop("rollback", says="source: `hotfix` is checked out, the run was on `develop`")
        self.assertEqual((self.head(self.root), self.head()), (was, kept))

    def test_the_users_commit_in_the_source_stops_it(self):
        self.run_a_task()
        kept = self.commit("Users own commit")
        self.stop("rollback", says=f"{kept[:10]} Users own commit")
        self.assertEqual(self.head(), kept)

    def test_a_failure_in_the_second_repository_hides_nothing_of_the_first(self):
        self.write("notes.txt", "mine\n", self.root)
        self.run_a_task()
        self.write("src/new.ts", "left\n")
        self.ok("claim", "--run")
        lock = os.path.join(self.root, ".git", "refs", "stash.lock")
        self.write(".git/refs/stash.lock", "", self.root)
        code, out = self.script("rollback")
        self.assertEqual(code, 2, out)
        self.assertRegex(out, "source: stash .* src/new.ts")
        os.remove(lock)
        self.ok("rollback")
        self.assertEqual(self.read("notes.txt"), "mine\n")


class Squash(Case):
    def work(self, count=2, repo=None):
        for number in range(1, count + 1):
            self.write(f"src/{number}.ts", "x\n", repo)
            self.commit(f"[WIP] Task {number}: t — complete", repo)

    def finish(self, *args):
        return self.ok("squash", "workspace", "--feature", f"specs/{FEATURE}", *args, "-m", "feat(cart): cart")

    def status(self, *args):
        return self.ok("status", "--feature", f"specs/{FEATURE}", *args)

    def test_one_commit_with_the_same_content(self):
        self.commit("the user's spec edit", self.root)
        self.work()
        tree = self.git("rev-parse", "HEAD^{tree}")
        self.assertIn("workspace: squash: 3 commit(s)", self.status())
        self.finish()
        self.assertEqual(self.subjects(), ["feat(cart): cart", "base"])
        self.assertEqual(self.git("rev-parse", "HEAD^{tree}"), tree)
        self.assertEqual(self.git("for-each-ref", "refs/forge"), "")
        self.assertIn("workspace: none", self.status())
        self.assertIn("nothing to squash", self.finish())

    def test_after_the_squash_it_is_done(self):
        self.write(f"specs/{FEATURE}/summary.md", "s\n")
        self.work()
        self.finish()
        self.assertIn("workspace: done", self.status())

    def test_a_squash_that_died_before_its_commit_is_finished(self):
        self.work()
        tip = self.head()
        self.git("update-ref", f"refs/forge/squash/spec/{FEATURE}", tip)
        self.git("reset", "-q", "--soft", "main")
        self.assertIn("workspace: interrupted", self.status())
        self.git("reset", "-q", "src/1.ts")
        self.stop("status", "--feature", FEATURE, says=f"reset {tip[:10]}")
        self.git("reset", "-q", tip)
        self.git("reset", "-q", "--soft", "main")
        self.finish()
        self.assertEqual(self.subjects(), ["feat(cart): cart", "base"])

    def test_staged_changes_stop_it(self):
        self.work()
        self.write("mine.txt", "x\n")
        self.git("add", "mine.txt")
        self.stop("status", "--feature", FEATURE, says="staged changes: mine.txt")

    def test_a_refused_commit_leaves_the_branch_as_it_was(self):
        self.work()
        hook = os.path.join(self.root, ".git/hooks/commit-msg")
        self.write(".git/hooks/commit-msg", "#!/bin/sh\necho first line; echo 'ticket missing' >&2; exit 1\n")
        os.chmod(hook, 0o755)
        tip = self.head()
        out = self.stop("squash", "workspace", "--feature", FEATURE, "-m", "x", says="ticket missing")
        self.assertIn("first line", out)
        self.assertEqual((self.head(), self.git("status", "--porcelain"), self.git("for-each-ref", "refs/forge")), (tip, "", ""))

    def test_commits_on_a_remote_are_left(self):
        self.git("init", "-q", "--bare", os.path.join(self.tmp, "remote"), repo=self.tmp)
        self.git("remote", "add", "origin", os.path.join(self.tmp, "remote"))
        self.work()
        self.git("push", "-q", "origin", "HEAD")
        self.work(1)
        tip = self.head()
        self.assertIn("workspace: pushed: 2 of 3", self.finish())
        self.assertEqual(self.head(), tip)

    def test_after_a_rebase_other_peoples_commits_stay_out(self):
        self.work()
        self.git("switch", "-q", "--detach", "main")
        self.write("other.txt", "x\n")
        self.git("update-ref", "refs/remotes/origin/main", self.commit("[WIP] someone else's"))
        self.git("switch", "-q", f"spec/{FEATURE}")
        self.git("rebase", "-q", "origin/main")
        self.finish()
        self.assertEqual(self.subjects(), ["feat(cart): cart", "[WIP] someone else's", "base"])

    def test_on_another_branch_earlier_commits_stay_out(self):
        self.git("switch", "-q", "-c", "mine")
        self.write("mine.txt", "x\n")
        self.commit("earlier work")
        self.work()
        self.finish()
        self.assertEqual(self.subjects(), ["feat(cart): cart", "earlier work", "base"])

    def test_on_the_default_branch_the_base_is_asked_for(self):
        self.git("switch", "-q", "main")
        self.work()
        self.stop("status", "--feature", FEATURE, says="`--base <that>`")
        self.finish("--base", "HEAD~2")
        self.assertEqual(self.subjects(), ["feat(cart): cart", "base"])
        self.stop("status", "--feature", FEATURE, "--base", "nowhere", says="nowhere")

    def test_two_features_on_one_branch_are_not_mixed(self):
        self.git("switch", "-q", "-c", "both")
        first = self.commit("[checkpoint] Pre-task 1: other")
        self.work(1)
        self.record("PROJ-6-other", first)
        self.work(2)
        self.stop("status", "--feature", FEATURE, says="specs/PROJ-6-other")

    def test_commits_that_another_branch_holds_are_asked_about(self):
        self.git("switch", "-q", "-c", "trunk", "main")
        self.commit("[WIP] old spike")
        self.git("switch", "-q", "-c", "cart")
        self.work()
        self.stop("status", "--feature", FEATURE, says="on `trunk` too")
        self.finish("--base", "trunk")
        self.assertEqual(self.subjects(), ["feat(cart): cart", "[WIP] old spike", "base"])

    def merged(self, subject="other work"):
        """The integration branch moves on and is merged into the feature's branch."""
        self.git("switch", "-q", "main")
        self.write("other.txt", "theirs\n")
        theirs = self.commit(subject)
        self.git("switch", "-q", f"spec/{FEATURE}")
        self.git("merge", "-q", "--no-ff", "-m", "Merge main", "main")
        return theirs

    def test_what_a_merge_of_the_integration_branch_brought_in_stays_out(self):
        for args in ((), ("--base",), ("--base", "--again"), ("--base", "--all"), ("--again",)):
            with self.subTest(args=args):
                self.setUp()
                start = self.head()
                self.work(1)
                theirs = self.merged()
                self.work(2)
                tree = self.git("rev-parse", "HEAD^{tree}")
                given = [part for arg in args for part in ((arg, start) if arg == "--base" else (arg,))]
                status = self.status(*given)
                self.assertIn(f"  base: {theirs}", status)
                self.assertNotIn("other work", status)
                self.finish(*given)
                self.assertEqual(self.subjects(), ["feat(cart): cart", "other work", "base"])
                self.assertEqual((self.git("rev-parse", "HEAD^"), self.git("rev-parse", "HEAD^{tree}")), (theirs, tree))

    def test_a_merge_of_which_nobody_knows_whose_it_is_is_refused(self):
        self.work(1)
        keep = self.commit("by hand")
        theirs = self.merged()
        self.work(2)
        head = self.head()
        out = self.stop("squash", "workspace", "--feature", FEATURE, "--base", keep, "-m", "x", says="a merge after it brought in 1 commit(s) of the integration branch")
        self.assertIn(f"run again with `--base {theirs[:10]}`", out)
        self.assertEqual(self.head(), head)

    def test_a_base_with_a_later_merge_is_refused_with_all_too(self):
        self.work(1)
        keep = self.commit("by hand")
        self.merged()
        self.work(2)
        out = self.stop("squash", "workspace", "--feature", FEATURE, "--base", keep, "--all", "-m", "x", says="a merge after it brought in 1 commit(s)")
        self.assertNotIn("--all", out)

    def test_a_work_subject_of_somebody_else_on_the_integration_branch_opens_nothing(self):
        start = self.head()
        self.work(1)
        self.git("switch", "-q", "main")
        self.commit("[WIP] somebody else's")
        self.git("switch", "-q", f"spec/{FEATURE}")
        theirs = self.merged()
        self.work(2)
        for more in ((), ("--all",), ("--again",)):
            out = self.stop("squash", "workspace", "--feature", FEATURE, "--base", start, *more, "-m", "x")
            self.assertNotIn("or with `--all`", out)
        self.finish("--base", theirs)
        self.assertEqual(self.subjects(), ["feat(cart): cart", "other work", "[WIP] somebody else's", "base"])

    def test_two_integration_branches_merged_are_never_folded_in(self):
        self.git("switch", "-q", "-c", "develop", "main")
        self.commit("of develop")
        self.git("switch", "-q", f"spec/{FEATURE}")
        self.write(".claude/quality-profile.json", json.dumps({"integrationRef": "develop"}))
        self.work(1)
        self.git("merge", "-q", "--no-ff", "-m", "Merge develop", "develop")
        self.merged()
        self.work(2)
        head = self.head()
        for more in ((), ("--base", "main~1"), ("--base", "main"), ("--again",), ("--all",)):
            out = self.stop("squash", "workspace", "--feature", FEATURE, *more, "-m", "x")
            self.assertNotIn("`--all`", out, more)
            self.assertIn("no base leaves them all out", out)
        self.assertEqual(self.head(), head)

    def test_all_reasons_of_a_refusal_come_at_once(self):
        self.git("switch", "-q", "-c", "trunk", "main")
        self.commit("[WIP] old spike")
        self.git("switch", "-q", "-c", "both")
        first = self.commit("[checkpoint] Pre-task 1: other")
        self.work(1)
        self.record("PROJ-6-other", first)
        self.work(2)
        self.write("staged.txt", "x\n")
        self.git("add", "staged.txt")
        self.write(f"specs/{FEATURE}/light-plan.md", "# a\n**Status**: Complete\n")
        os.rename(os.path.join(self.root, "specs", FEATURE, "tasks"), os.path.join(self.tmp, "tasks"))
        head = self.head()
        for call in (("squash", "workspace", "-m", "x"), ("status",)):
            out = self.stop(*call, "--feature", FEATURE, says="staged changes: staged.txt")
            for reason in ("on `trunk` too", "specs/PROJ-6-other", "there is no review.md", "no check has passed"):
                self.assertEqual(out.count(reason), 1, reason + out)
        self.assertEqual(self.head(), head)

    def test_a_force_pushed_base_branch_leaves_its_old_commits_out(self):
        remote = os.path.join(self.tmp, "remote")
        self.git("init", "-q", "--bare", remote, repo=self.tmp)
        self.git("remote", "add", "origin", remote)
        self.git("switch", "-q", "main")
        self.commit("dropped later")
        self.git("push", "-q", "origin", "main")
        self.git("switch", "-q", "-C", f"spec/{FEATURE}")
        self.work()
        self.git("switch", "-q", "-C", "main", "HEAD~3")
        self.commit("rewritten")
        self.git("push", "-q", "--force", "origin", "main")
        self.git("switch", "-q", f"spec/{FEATURE}")
        self.assertNotIn("dropped later", self.ok("status", "--feature", FEATURE))

    def test_no_branch_and_a_rebase_in_progress(self):
        self.work()
        self.git("switch", "-q", "--detach")
        self.stop("status", "--feature", FEATURE, says="no branch is checked out")
        self.write(".git/MERGE_HEAD", self.head() + "\n")
        self.stop("status", "--feature", FEATURE, says="git operation in progress: merge")

    def test_bad_input(self):
        self.assertEqual(self.script("status", "--feature", "specs/none")[0], 2)
        self.assertEqual(self.script("squash", "source", "--feature", FEATURE, "-m", "x")[0], 2)
        self.work()
        self.assertEqual(self.script("squash", "workspace", "--feature", FEATURE)[0], 2)


class FixSquash(Case):
    source = "apps/shop"

    def fix(self):
        self.start("fix")
        self.write("src/a.ts", "fixed\n")
        self.commit("[WIP] Fix: total — fix applied")
        self.proven()

    def test_the_checkpoint_goes_also_when_only_the_source_changed(self):
        self.fix()
        self.assertIn("without a change dropped", self.ok("squash", "workspace", "--wip", "-m", "fix: total"))
        self.assertEqual(self.subjects(self.root), ["base"])
        self.ok("squash", "source", "--wip", "-m", "The total")
        self.assertEqual(self.subjects(), ["The total", "client base"])
        self.commit("docs: bug — total", self.root)
        for name in ("workspace", "source"):  # run again after a crash
            self.assertIn("nothing to squash", self.ok("squash", name, "--wip", "-m", "x"))

    def take_back(self):
        self.fix()
        self.git("revert", "--no-edit", "HEAD")

    def test_fixes_that_were_all_taken_back_leave_no_commit(self):
        self.take_back()
        for name in ("workspace", "source"):
            self.ok("squash", name, "--wip", "-m", "docs(shop): records")
        self.assertEqual((self.subjects(self.root), self.subjects()), (["base"], ["client base"]))

    def test_records_alone_become_one_commit_with_the_message_given(self):
        self.take_back()
        self.write(f"specs/{FEATURE}/reviews/accepted.md", "- REV-1 not true\n", self.root)
        self.commit("[WIP] Fix: total — outcomes", self.root)
        for name in ("workspace", "source"):
            self.ok("squash", name, "--wip", "-m", "docs(shop): records")
        self.assertEqual((self.subjects(self.root), self.subjects()), (["docs(shop): records", "base"], ["client base"]))

    def test_a_commit_of_someone_else_is_taken_only_after_a_yes(self):
        self.fix()
        self.commit("the user's")
        self.stop("squash", "source", "--wip", "-m", "x", says="the user's")
        self.ok("squash", "source", "--wip", "--all", "-m", "The total")
        self.assertEqual(self.subjects(), ["The total", "client base"])

    def test_a_squash_that_died_is_finished_and_another_branch_stops_it(self):
        self.fix()
        self.git("update-ref", "refs/forge/squash/develop", self.head())
        self.git("reset", "-q", "--soft", "HEAD~1")
        self.ok("squash", "source", "--wip", "-m", "The total")
        self.assertEqual(self.subjects(), ["The total", "client base"])
        self.git("switch", "-q", "-c", "elsewhere")
        self.stop("squash", "source", "--wip", "-m", "x", says="`elsewhere` is checked out")

    def test_a_fix_without_a_branch(self):
        self.git("switch", "-q", "--detach")
        self.fix()
        self.ok("squash", "source", "--wip", "-m", "The total")
        self.assertEqual(self.subjects(), ["The total", "client base"])

    def test_a_ref_left_by_a_killed_script_goes(self):
        self.fix()
        self.git("update-ref", "refs/forge/squash/develop", self.head())
        self.git("reset", "-q", "--soft", "HEAD~1")
        self.git("commit", "-q", "-m", "The total")  # git ended the commit after the script was killed
        self.assertIn("nothing to squash", self.ok("squash", "source", "--wip", "-m", "The total"))
        self.assertEqual(self.git("for-each-ref", "refs/forge"), "")


class WrapperSquash(Case):
    source = "apps/shop"

    def setUp(self):
        super().setUp()
        self.git("init", "-q", "--bare", os.path.join(self.tmp, "remote"), repo=self.tmp)
        self.git("remote", "add", "origin", os.path.join(self.tmp, "remote"))
        self.commit("[WIP] old client spike")
        self.commit("release")
        self.fork = self.head()

    def build(self, push=True):
        if push:
            self.git("push", "-q", "origin", "develop")
            self.git("remote", "set-head", "origin", "develop")
        self.git("switch", "-q", "-c", "feature/PROJ-7")
        self.write("src/total.ts", "x\n")
        self.commit("[WIP] Task 1: t — complete")
        self.record(FEATURE, self.fork, "feature/PROJ-7")
        self.commit("[WIP] Task 1: t — complete", self.root)

    def status(self, *args):
        return self.script("status", "--feature", FEATURE, *args)

    def test_only_the_features_commits_with_an_old_wip_commit_in_the_history(self):
        self.build()
        code, out = self.status()
        self.assertEqual(code, 0, out)
        self.assertIn(f"source: squash: 1 commit(s) to squash on `feature/PROJ-7`\n  base: {self.fork}", out)
        self.ok("squash", "source", "--feature", FEATURE, "-m", "[PROJ-7] - Total")
        self.assertEqual(self.subjects()[:2], ["[PROJ-7] - Total", "release"])

    def test_earlier_commits_of_the_client_before_a_merge_are_asked_about(self):
        """Without the merge the base moves up behind them; with it one commit cannot leave them out."""
        self.git("push", "-q", "origin", "develop")
        self.git("remote", "set-head", "origin", "develop")
        self.git("switch", "-q", "-c", "feature/PROJ-7")
        self.write("src/early.ts", "x\n")
        self.commit("the client's early work")
        self.write("src/total.ts", "x\n")
        self.commit("[WIP] Task 1: t \u2014 complete")
        self.commit("[WIP] Task 1: t \u2014 complete", self.root)
        self.git("switch", "-q", "develop")
        self.write("src/other.ts", "x\n")
        theirs = self.commit("a colleague's")
        self.git("push", "-q", "origin", "develop")
        self.git("switch", "-q", "feature/PROJ-7")
        self.git("merge", "-q", "--no-ff", "-m", "Merge develop", "develop")
        head = self.head()
        out = self.stop("squash", "source", "--feature", FEATURE, "-m", "x", says="the client's early work")
        self.assertIn(f"run again with `--source-base {theirs[:10]} --all`", out)
        self.assertIn("No: leave the commits as they are, with `--source-base HEAD`.", out)
        self.assertNotIn("a colleague's", out)
        self.assertEqual(self.head(), head)
        self.ok("squash", "source", "--feature", FEATURE, "--source-base", theirs[:10], "--all", "-m", "x")
        self.assertEqual(self.subjects()[:2], ["x", "a colleague's"])

    def test_all_is_not_offered_when_an_unpushed_integration_branch_was_merged(self):
        self.git("push", "-q", "origin", "develop")
        self.git("remote", "set-head", "origin", "develop")
        self.git("switch", "-q", "-c", "feature/PROJ-7")
        self.commit("the client's early work")
        self.commit("[WIP] Task 1: t \u2014 complete")
        self.commit("[WIP] Task 1: t \u2014 complete", self.root)
        self.git("switch", "-q", "develop")
        self.commit("pushed")
        self.git("push", "-q", "origin", "develop")
        self.commit("a colleague's, not pushed")
        self.git("switch", "-q", "feature/PROJ-7")
        self.git("merge", "-q", "--no-ff", "-m", "Merge develop", "develop")
        out = self.stop("squash", "source", "--feature", FEATURE, "-m", "x", says="the client's early work")
        self.assertNotIn("--all", out)

    def test_fixes_and_a_merge_after_the_squash_become_one_commit_again(self):
        self.build()
        self.ok("squash", "source", "--feature", FEATURE, "-m", "[PROJ-7] - Total")
        self.git("switch", "-q", "develop")
        self.write("src/other.ts", "x\n")
        self.commit("a colleague's")
        self.git("push", "-q", "origin", "develop")
        self.git("switch", "-q", "feature/PROJ-7")
        self.git("merge", "-q", "--no-ff", "-m", "Merge develop", "develop")
        self.write("src/total.ts", "y\n")
        self.commit("[WIP] Light: a repair")
        self.ok("squash", "source", "--feature", FEATURE, "--again", "-m", "[PROJ-7] - Total")
        self.assertEqual(self.subjects()[:3], ["[PROJ-7] - Total", "a colleague's", "release"])

    def test_without_a_remote_the_first_tasks_checkpoint_is_the_base(self):
        self.build(push=False)
        self.ok("squash", "source", "--feature", FEATURE, "-m", "[PROJ-7] - Total")
        self.assertEqual(self.subjects()[:2], ["[PROJ-7] - Total", "release"])

    def test_after_the_squash_without_a_base_branch_nothing_is_asked(self):
        self.build(push=False)
        second = self.head()
        self.commit("[WIP] Task 2: t — complete")
        self.record(FEATURE, second, "feature/PROJ-7", task=2)
        self.ok("squash", "source", "--feature", FEATURE, "-m", "x")
        self.assertIn("source: done", self.status()[1])

    def test_without_a_remote_and_a_usable_record_the_base_is_asked_for(self):
        self.build(push=False)
        self.record(FEATURE, "0" * 40, "feature/PROJ-7")
        code, out = self.status()
        self.assertEqual(code, 1)
        self.assertIn("--source-base <that>", out)
        self.assertEqual(self.status("--source-base", "develop")[0], 0)

    def test_a_partly_rebased_record_does_not_cut_the_range(self):
        self.build()
        second = self.head()
        self.commit("[WIP] Task 2: t — complete")
        self.record(FEATURE, "0" * 40, "feature/PROJ-7", task=1)
        self.record(FEATURE, second, "feature/PROJ-7", task=2)
        self.assertIn("source: squash: 2 commit(s)", self.status()[1])

    def test_another_source_branch_is_not_no_source_changes(self):
        self.build()
        self.git("switch", "-q", "develop")
        code, out = self.status()
        self.assertEqual(code, 1)
        self.assertIn("its last task was built on `feature/PROJ-7`", out)
        self.record(FEATURE, self.fork)
        self.assertIn("no record says on which branch", self.status()[1])
        self.assertIn("run again with `--source-base HEAD`", self.status()[1])
        self.assertEqual(self.status("--source-base", "HEAD")[0], 0)
        self.assertIn("nothing to squash", self.ok("squash", "source", "--feature", FEATURE, "--source-base", "HEAD"))

    def finalized(self):
        """The feature squashed after the client's own commit, as its closing runner leaves both repositories."""
        self.git("push", "-q", "origin", "develop")
        self.git("remote", "set-head", "origin", "develop")
        self.git("switch", "-q", "-c", "feature/PROJ-7")
        self.write("src/own.ts", "o\n")
        base = self.commit("the client's own")
        self.write("src/total.ts", "x\n")
        self.commit("[WIP] Task 1: t — complete")
        self.record(FEATURE, base, "feature/PROJ-7")
        self.commit("[WIP] Task 1: t — complete", self.root)
        self.ok("squash", "source", "--feature", FEATURE, "-m", "[PROJ-7] - Total")
        return base

    def fix(self, name="total", message="[PROJ-7] - A finding"):
        """A `/frg:fix` run, squashed in both repositories."""
        self.start("fix", f"apps/shop/src/{name}.ts")
        self.write(f"src/{name}.ts", f"fixed {self.head()}\n")
        self.commit("[WIP] Fix: total — fix applied")
        self.write("docs/a.md", self.head(), self.root)
        self.commit("[WIP] Fix: total — doc update", self.root)
        self.proven()
        self.ok("squash", "workspace", "--wip", "-m", "fix(total): a finding")
        self.ok("squash", "source", "--wip", "-m", message)
        os.remove(os.path.join(self.root, ".claude/wip.md"))

    def test_fixes_after_the_squash_become_one_commit_with_it(self):
        base = self.finalized()
        given = ("--source-base", base, "--again")
        self.assertIn(f"source: done: squashed already on `feature/PROJ-7`\n  base: {base}", self.status()[1])
        self.assertIn("source: done", self.status(*given)[1])
        self.assertIn("nothing to squash", self.ok("squash", "source", "--feature", FEATURE, *given, "-m", "x"))
        self.fix()
        self.fix("a")
        for args in (given, ("--again",), (), ("--source-base", base)):
            self.assertIn(f"source: squash: 3 commit(s) to squash on `feature/PROJ-7`\n  base: {base}", self.status(*args)[1])
        self.ok("squash", "source", "--feature", FEATURE, *given, "-m", "[PROJ-7] - Total")
        self.assertEqual(self.subjects()[:2], ["[PROJ-7] - Total", "the client's own"])
        self.assertIn("nothing to squash", self.ok("squash", "source", "--feature", FEATURE, *given, "-m", "x"))

    def test_a_users_commit_beside_the_fixes_is_never_taken_along(self):
        base = self.finalized()
        self.write("src/mine.ts", "m\n")
        mine = self.commit("[PROJ-7] - by hand")
        self.assertIn(f"source: done: squashed already on `feature/PROJ-7`\n  base: {base}", self.status()[1])
        self.fix()
        given = ("squash", "source", "--feature", FEATURE, "--again", "-m", "x")
        head = self.head()
        self.stop("status", "--feature", FEATURE, says="by hand")
        for args in (("--source-base", base), ()):
            out = self.stop(*given, *args, says="commits after")
            self.assertIn(f"  {mine[:10]} [PROJ-7] - by hand\n", out)
            self.assertNotIn("A finding", out)
        self.assertEqual(self.head(), head)
        self.assertIn("nothing to squash", self.ok(*given, "--source-base", mine))
        self.fix("a")
        last = self.commit("one after the fixes")
        self.assertIn(last[:10], self.stop(*given, "--source-base", mine))
        self.assertIn("nothing to squash", self.ok(*given, "--source-base", "HEAD"))
        self.ok(*given, "--source-base", base, "--all")
        self.assertEqual(self.subjects()[:2], ["x", "the client's own"])

    def theirs(self, name):
        self.write(f"src/{name}.ts", "by hand\n")
        return self.commit(f"{name} by hand")

    def kept(self, base, keep, after, *more):
        """The stop offers to keep the commits up to `keep`; that option is run. Returns the history before and after it."""
        given = ("squash", "source", "--feature", FEATURE, "--again", "-m", "[PROJ-7] - Corrections")
        before, tree = self.git("rev-list", "HEAD").split(), self.git("rev-parse", "HEAD^{tree}")
        out = self.stop(*given, "--source-base", base, says=f"run again with `--source-base {keep[:10]}`")
        self.assertIn(after, out)
        for text in more:
            self.assertIn(text, out)
        self.assertEqual(self.head(), before[0])
        self.ok(*given, "--source-base", keep[:10])
        self.assertEqual(self.git("rev-parse", "HEAD^{tree}"), tree)
        self.assertEqual(self.git("for-each-ref", "refs/forge"), "")
        now = self.git("rev-list", "HEAD").split()
        self.assertEqual(now[now.index(keep):], before[before.index(keep):])  # nothing up to theirs is rewritten
        self.assertIn("nothing to squash", self.ok(*given, "--source-base", keep[:10]))
        self.assertEqual(self.head(), now[0])
        return before, now

    def test_the_users_commit_before_the_fixes_stays(self):
        base = self.finalized()
        mine = self.theirs("mine")
        self.fix()
        self.fix("a")
        self.kept(base, mine, "The 2 after them become one commit.", "run again with `--all`")
        self.assertEqual(self.subjects()[:3], ["[PROJ-7] - Corrections", "mine by hand", "[PROJ-7] - Total"])

    def test_the_users_commit_between_the_fixes_stays(self):
        base = self.finalized()
        self.fix()
        mine = self.theirs("mine")
        self.fix("a", "[PROJ-7] - Another finding")
        before, now = self.kept(base, mine, "The one after them stays one commit.")
        self.assertEqual(now, before)

    def test_the_users_commit_after_the_fixes_stays(self):
        base = self.finalized()
        self.fix()
        before, now = self.kept(base, self.theirs("mine"), "None is after them: nothing is squashed.")
        self.assertEqual(now, before)

    def test_several_commits_of_the_user_stay(self):
        base = self.finalized()
        first = self.theirs("one")
        self.fix()
        self.commit("[WIP] Fix: left over")
        last = self.theirs("two")
        self.fix("a")
        self.fix("b")
        self.kept(base, last, "The 2 after them become one commit.", first[:10], "fixes included, 1 of them `[WIP]`")
        self.assertEqual(self.subjects()[:2], ["[PROJ-7] - Corrections", "two by hand"])

    def test_a_merge_by_the_user_stays_and_is_never_folded_in(self):
        base = self.finalized()
        self.fix()
        self.git("switch", "-q", "develop")
        self.theirs("colleague")
        self.git("switch", "-q", "feature/PROJ-7")
        self.git("merge", "-q", "--no-ff", "-m", "Merge develop", "develop")
        merge = self.head()
        self.fix("a")
        self.fix("b")
        out = self.stop("squash", "source", "--feature", FEATURE, "--again", "--source-base", base, "-m", "x", says="a merge brought in")
        self.assertNotIn("--all", out)
        self.kept(base, merge, "The 2 after them become one commit.")
        self.assertEqual(self.subjects(None, "--first-parent")[:2], ["[PROJ-7] - Corrections", "Merge develop"])

    def test_a_pushed_commit_of_the_user_stays(self):
        base = self.finalized()
        mine = self.theirs("mine")
        self.git("push", "-q", "origin", "feature/PROJ-7")
        self.fix()
        self.fix("a")
        self.kept(base, mine, "The 2 after them become one commit.", "commits here are on a remote")
        self.assertEqual(self.git("rev-parse", "HEAD^"), mine)

    def test_interrupted_behind_the_users_commit(self):
        base = self.finalized()
        mine = self.theirs("mine")
        self.fix()
        self.fix("a")
        tip, tree, ref = self.head(), self.git("rev-parse", "HEAD^{tree}"), "refs/forge/squash/feature/PROJ-7"
        given = ("squash", "source", "--feature", FEATURE, "--again", "--source-base", mine, "-m", "[PROJ-7] - Corrections")
        for steps in ((), (("reset", "-q", "--soft", mine),),
                      (("reset", "-q", "--soft", mine), ("commit", "-q", "-m", "[PROJ-7] - Corrections"))):
            with self.subTest(steps=len(steps)):
                self.git("reset", "-q", "--hard", tip)
                self.git("update-ref", ref, tip)
                for step in steps:
                    self.git(*step)
                self.ok(*given)
                self.assertEqual(self.git("rev-parse", "HEAD^"), mine)
                self.assertEqual(self.git("rev-parse", "HEAD^{tree}"), tree)
                self.assertEqual(self.git("for-each-ref", "refs/forge"), "")

    def test_a_rebase_by_the_user_keeps_the_new_base_out(self):
        base = self.finalized()
        self.fix()
        self.git("switch", "-q", "develop")
        self.write("src/b.ts", "later\n")
        other = self.commit("later on the base")
        self.git("switch", "-q", "feature/PROJ-7")
        self.git("rebase", "-q", "develop")
        given = ("squash", "source", "--feature", FEATURE, "--again", "-m", "[PROJ-7] - Total")
        self.stop(*given, "--source-base", self.fork, says="later on the base")
        self.assertIn("source: squash: 2 commit(s)", self.status("--again")[1])
        self.ok(*given)
        self.assertEqual(self.subjects()[:3], ["[PROJ-7] - Total", "the client's own", "later on the base"])
        self.assertEqual(self.head(), self.git("rev-parse", "feature/PROJ-7"))
        self.assertTrue(base and other in self.git("rev-list", "HEAD"))

    def test_another_feature_on_the_same_source_branch_is_never_taken_along(self):
        base = self.finalized()
        os.makedirs(os.path.join(self.root, "specs/PROJ-8-other"))
        self.write("src/other.ts", "o\n")
        self.commit("[WIP] Task 1: other — complete")
        self.ok("squash", "source", "--feature", "PROJ-8-other", "-m", "[PROJ-8] - Other")
        self.fix()
        self.stop("squash", "source", "--feature", FEATURE, "--again", "--source-base", base, "-m", "x", says="[PROJ-8] - Other")

    def test_a_second_squash_that_died_is_finished_also_without_the_option(self):
        base = self.finalized()
        self.fix()
        tip, tree = self.head(), self.git("rev-parse", "HEAD^{tree}")
        self.git("update-ref", "refs/forge/squash/feature/PROJ-7", tip)
        self.git("reset", "-q", "--soft", base)
        self.assertIn("source: interrupted: a squash of 2 commit(s)", self.status()[1])
        self.ok("squash", "source", "--feature", FEATURE, "-m", "[PROJ-7] - Total")
        self.assertEqual(self.subjects()[:2], ["[PROJ-7] - Total", "the client's own"])
        self.assertEqual(self.git("rev-parse", "HEAD^{tree}"), tree)

    def test_the_workspace_after_the_fixes(self):
        self.finalized()
        self.write(f"specs/{FEATURE}/summary.md", "s\n", self.root)
        self.commit("[WIP] Feature summary", self.root)
        self.ok("squash", "workspace", "--feature", FEATURE, "-m", "feat: x")
        self.write(f"specs/{FEATURE}/runs/closing.md", "r\n", self.root)
        self.git("add", "-A", repo=self.root)
        self.git("commit", "-q", "--amend", "--no-edit", repo=self.root)
        self.fix()
        self.write(".claude/memory/MEMORY.md", "m\n", self.root)
        self.commit("docs: memory — a gotcha", self.root)
        again = ("squash", "workspace", "--feature", FEATURE, "--again", "-m", "feat: x")
        self.assertIn("workspace: squash: 3 commit(s)", self.status("--again")[1])
        self.write("notes.txt", "mine\n", self.root)
        self.commit("my notes", self.root)
        self.stop(*again, says=f"run again with `--base {self.head(self.root)[:10]}`")
        self.ok(*again, "--all")
        self.assertEqual(self.subjects(self.root)[:2], ["feat: x", "base"])

    def test_stopped_between_the_repositories(self):
        self.build()
        self.write(f"specs/{FEATURE}/summary.md", "s\n", self.root)
        self.commit("[WIP] Feature summary", self.root)
        self.ok("squash", "workspace", "--feature", FEATURE, "-m", "feat: x")
        out = self.status()[1]
        self.assertIn("workspace: done", out)
        self.assertIn("source: squash", out)
        self.ok("squash", "source", "--feature", FEATURE, "-m", "x")
        self.assertIn("source: done", self.status()[1])


class WorkBranch(Case):
    """`branch`: where the code goes in the source repository, and that its squash is right afterwards."""
    source = "apps/shop"

    def setUp(self):
        super().setUp()
        self.git("init", "-q", "--bare", os.path.join(self.tmp, "remote"), repo=self.tmp)
        self.git("remote", "add", "origin", os.path.join(self.tmp, "remote"))
        self.commit("[WIP] old client spike")
        self.git("push", "-q", "origin", "develop")
        self.git("remote", "set-head", "origin", "develop")
        self.fork = self.head()

    def work(self, name, workspace=True):
        """One step of the feature: the same subject in both repositories, as `_source-repo.md` says."""
        self.write(f"src/{name}.ts", "x\n")
        self.commit(f"[WIP] Task 1: {name} — complete")
        if workspace:
            self.commit(f"[WIP] Task 1: {name} — complete", self.root)

    def answer(self, kind, *args):
        out = self.ok("branch", *args)
        self.assertTrue(out.startswith(f"source: {kind}: "), out)
        return out

    def squashed_whole(self, branch, commits):
        self.assertIn(f"source: squash: {commits} commit(s) to squash on `{branch}`\n  base: {self.fork}", self.script("status", "--feature", FEATURE)[1])
        self.ok("squash", "source", "--feature", FEATURE, "-m", "[PROJ-7] - Total")
        self.assertEqual(self.subjects(None, f"{self.fork}..HEAD"), ["[PROJ-7] - Total"])

    def test_on_the_base_branch_a_branch_is_made_and_the_squash_takes_all_of_the_work(self):
        self.assertIn("`develop` is the base branch", self.answer("make", "--feature", FEATURE))
        self.git("checkout", "-q", "-b", "PROJ-7-cart")
        self.assertIn("`PROJ-7-cart`: nothing beyond `origin/develop`, and 0 behind it", self.answer("on"))
        self.work("a")
        self.work("b")
        self.assertRegex(self.answer("on"), r"`PROJ-7-cart`: 2 commit\(s\) beyond `origin/develop`:\n  \w+ \[WIP\] Task 1: b .*\n  \w+ \[WIP\] Task 1: a ")
        self.squashed_whole("PROJ-7-cart", 2)

    def test_the_branch_of_the_earlier_tasks_is_named_when_the_base_branch_is_checked_out_again(self):
        self.git("checkout", "-q", "-b", "PROJ-7-cart")
        self.work("a", workspace=False)
        self.record(FEATURE, self.fork, "PROJ-7-cart")
        self.git("checkout", "-q", "develop")
        self.assertIn("The earlier tasks of this feature were built on `PROJ-7-cart`", self.answer("make", "--feature", FEATURE))
        self.git("merge", "-q", "PROJ-7-cart")
        self.git("push", "-q", "origin", "develop")
        self.git("fetch", "-q", "origin")
        self.assertNotIn("earlier tasks", self.answer("make", "--feature", FEATURE))

    def test_a_detached_head_gets_a_branch_also_when_no_base_resolves(self):
        self.git("checkout", "-q", "--detach")
        self.assertIn("no branch is checked out", self.answer("make"))
        self.git("remote", "remove", "origin")
        self.git("branch", "-q", "-m", "develop", "trunk")
        self.answer("make")

    def test_a_feature_begun_on_the_base_branch_stays_there_and_is_squashed_whole(self):
        self.work("a")
        self.assertRegex(self.answer("stay"), r"`develop` is the base branch and holds 1 commit\(s\) of this work.*\n  \w+ \[WIP\] Task 1: a ")
        self.work("b")
        self.squashed_whole("develop", 2)
        self.answer("stay")  # squashed, and not on the remote yet
        self.git("push", "-q", "origin", "develop")
        self.answer("make")

    def test_work_on_the_base_branch_that_nothing_names_keeps_it_only_when_it_may_be_this_work(self):
        self.work("a", workspace=False)
        self.assertRegex(self.answer("stay"), r"1 commit\(s\) that may be of this work")
        os.makedirs(os.path.join(self.root, "specs", "PROJ-9-light"))  # a light task's commits name it
        self.assertRegex(self.answer("make", "--feature", "PROJ-9-light"), r"It also holds 1 work commit\(s\), .*\n  \w+ \[WIP\] Task 1: a ")
        self.git("switch", "-q", "main", repo=self.root)
        self.answer("make")  # a fix outside a feature

    def test_a_light_task_begun_on_the_base_branch_is_known_by_its_directory(self):
        self.commit(f"[WIP] Light: {FEATURE} — a")
        self.answer("stay")
        os.makedirs(os.path.join(self.root, "specs", "PROJ-9-light"))
        self.answer("make", "--feature", "PROJ-9-light")

    def test_a_merged_branch_that_is_still_checked_out_has_nothing_beyond_the_base(self):
        self.git("checkout", "-q", "-b", "PROJ-8-other")
        self.work("other", workspace=False)
        self.git("switch", "-q", "develop")
        self.git("merge", "-q", "--no-ff", "-m", "Merge PROJ-8", "PROJ-8-other")
        self.git("push", "-q", "origin", "develop")
        self.git("switch", "-q", "PROJ-8-other")
        self.assertEqual("source: on: `PROJ-8-other`: nothing beyond `origin/develop`, and 1 behind it.\n", self.answer("on"))

    def test_a_second_fix_on_the_users_branch_goes_on_there(self):
        self.git("switch", "-q", "main", repo=self.root)
        self.git("checkout", "-q", "-b", "PROJ-9-returns")
        for title in ("[PROJ-9] - First", "[PROJ-9] - Second"):
            self.assertIn("`PROJ-9-returns`", self.answer("on"))
            self.start("fix")
            self.write("src/a.ts", title)
            self.commit("[WIP] Fix: total — fix applied")
            self.proven()
            self.ok("squash", "source", "--wip", "-m", title)
        self.assertRegex(self.answer("on"), r"2 commit\(s\) beyond `origin/develop`:\n  \w+ \[PROJ-9\] - Second\n  \w+ \[PROJ-9\] - First")

    def test_the_ref_of_the_quality_profile_names_the_base_branch(self):
        self.write(".claude/quality-profile.json", json.dumps({"sourceIntegrationRef": "origin/release/one"}), self.root)
        self.git("switch", "-q", "-c", "release/one")
        self.git("push", "-q", "origin", "release/one")
        self.answer("make")
        self.git("switch", "-q", "develop")
        self.assertIn("beyond `origin/release/one`", self.answer("on"))

    def test_no_base_branch_is_known(self):
        self.git("remote", "remove", "origin")
        self.git("branch", "-q", "-m", "develop", "trunk")
        self.assertIn("not known whether `trunk` is the base branch", self.answer("stay"))


if __name__ == "__main__":
    unittest.main()
