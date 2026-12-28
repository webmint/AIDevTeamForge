"""The squash of a `/frg:fix` run asks for its code review and its checks (`fix_close` of wip-commits.py, the record that
task-review.py writes into the marker, the runs of gate.sh). Every legitimate way to a close passes, some only with a line.

Run: python3 tests/scripts/forge/test_fix_close.py
"""
import json
import os
import re
import shutil
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_light_close import ENV, Fixture  # noqa: E402  (sibling module; path set above)

MARKER = ".claude/wip.md"
REASONS = "## Checks not run"


class Run(Fixture):
    """A fix on the branch of a feature, after its checkpoint and with its first commit."""
    block = "Bug: total\nBug file: none\nType: bugfix"

    def setUp(self):
        super().setUp()
        self.write(".gitignore", ".claude/.gate-logs/\n.claude/wip.md\n__pycache__/\napp/\n", self.root)
        self.commit("ignore")
        self.start()
        self.work("fixed\n", "fix applied")

    def start(self, before="none"):
        self.base = self.git("rev-parse", "HEAD")
        self.git("commit", "-q", "--only", "--allow-empty", "-m", "[checkpoint] Pre-fix: total", repo=self.root)
        branch = self.git("branch", "--show-current", repo=self.root)
        source = "Commit: N/A\nBranch: N/A" if self.code == self.root else f"Commit: {self.base}\nBranch: {branch}\nClean start: yes"
        self.write(MARKER, f"# Work In Progress\n\n## Command\nfix\n\n## Fix\n{self.block}\n\n## Started\nPhase: 4 (Apply Fix)\n\n## Files Being Modified\n"
                   f"- src/a.ts\n\n## Rollback Point\nCommit: {self.git('rev-parse', 'HEAD', repo=self.root)}\nBranch: {branch}\n\n"
                   f"## Source Repo Checkpoint\n{source}\n\n## Changed Before the Run\n{before}", self.root)

    def work(self, text, step, path="src/a.ts"):
        self.write(path, text)
        self.commit(f"[WIP] Fix: total \u2014 {step}")

    def record(self, verb="record", verdict="APPROVE", code=0):
        done = subprocess.run([sys.executable, "scripts/forge/task-review.py", verb, *(["--verdict", verdict] if verb == "record" else [])],
                              cwd=self.root, capture_output=True, text=True, env=ENV)
        self.assertEqual(done.returncode, code, done.stdout + done.stderr)
        return done.stdout + done.stderr

    def reason(self, *lines):
        path = os.path.join(self.root, MARKER)
        with open(path, encoding="utf-8") as handle:
            text = handle.read().split(REASONS)[0].rstrip("\n")
        self.write(MARKER, f"{text}\n\n{REASONS}\n" + "".join(f"- {line}\n" for line in lines), self.root)

    def run_it(self, repository="workspace", *args):
        done = subprocess.run([sys.executable, "scripts/forge/wip-commits.py", "squash", repository, "--wip", "-m", "fix(shop): total", *args],
                              cwd=self.root, capture_output=True, text=True, env=ENV)
        return done.returncode, done.stdout + done.stderr

    def refused(self, *says):
        out = super().refused("the fix cannot be closed yet. Nothing was changed.", *says)
        self.assertTrue(os.path.exists(os.path.join(self.root, MARKER)))
        return out

    def claimed_as_named(self):
        """The names in the refusal are the ones that `claim --user` takes."""
        self.gate("fix-types")
        self.record()
        self.write("src/b.ts", "the user's\n")
        self.write("src/a.ts", "the user's, meanwhile\n")  # a file of the fix
        names = re.search(r"changed, but not committed: (.+?)\. The squash", self.refused("claim --user")).group(1).split(", ")
        self.assertEqual(len(names), 2)
        done = subprocess.run([sys.executable, "scripts/forge/wip-commits.py", "claim", "--user", *names], cwd=self.root,
                              capture_output=True, text=True, env=ENV)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        out = self.closes()
        self.assertIn("under Not checked:\n- ", out)
        self.assertRegex(out, r"(?m)^- \S*src/a\.ts: changed by the user meanwhile and left uncommitted\. The commit holds the version of the fix")
        self.assertNotIn("src/b.ts", out)  # not in the commit

    def closes(self):
        for name in ("workspace", *(["source"] if self.code != self.root else [])):
            code, out = self.run_it(name)
            self.assertEqual(code, 0, out)
        self.assertEqual(self.git("log", "-1", "--format=%s"), "fix(shop): total")
        return out


class FixClose(Run):
    def test_reviewed_and_checked_it_closes_and_documents_after_that_need_nothing(self):
        self.gate("fix-types")
        self.record()
        for name in ("docs/a.md", "bugs/001-a.md", ".claude/memory/MEMORY.md"):
            self.write(name, "new\n", self.root)
        self.write("README.md", "new\n")
        self.commit("[WIP] Fix: total \u2014 doc update")
        self.assertNotIn("say in the report", self.closes())

    def test_nothing_done_is_refused_and_the_message_says_what_to_do(self):
        self.refused("no code review of this code is recorded", "task-review.py record --verdict", "`- Code review: <not run, and why>`",
                     f'under "{REASONS}" of {MARKER}', "no check has passed on the code as it stands", "scripts/forge/gate.sh")

    def test_what_did_not_run_passes_with_a_reason_that_the_squash_repeats(self):
        self.reason("Code review:", "Checks:")
        self.refused("no code review", "no check has passed")
        self.reason("Code review: the user does not want it", "Checks: the project has no test and no lint command")
        out = self.closes()
        self.assertIn("say in the report to the user, under Not checked:\n- Code review: the user does not want it\n- Checks: the project has", out)

    def test_code_changed_after_the_review_is_reviewed_confirmed_or_named(self):
        self.record(verdict="WARNINGS")
        self.work("three\n", "review repair")
        self.work("two\n", "tests", "src/[id].ts")
        self.gate("fix-types")
        self.refused("changed after the last code review: src/[id].ts, src/a.ts", "task-review.py repair")
        self.reason("After the review: src/a.ts: a text")
        self.assertNotIn("src/a.ts", self.refused("changed after the last code review: src/[id].ts."))
        self.record("repair")
        self.closes()

    def test_a_blocking_review_needs_another_one_and_the_checks_alone_do_not_lift_it(self):
        self.record(verdict="BLOCK")
        self.work("three\n", "review repair")
        self.gate("fix-types")
        self.record("repair")
        self.refused("the last code review blocks", "`- Code review: <what blocked, and what became of it>`")
        self.record()
        self.closes()

    def test_a_repair_without_a_review_is_no_record(self):
        self.assertIn("no review to repair", self.record("repair", code=2))
        self.gate("fix-types")
        self.refused("no code review")
        self.assertIn("wip-commits.py squash --wip", self.record("check", code=2))

    def test_a_failed_check_is_repaired_or_named(self):
        self.record()
        self.gate("fix-test")
        self.gate("fix-lint", passes=False)
        self.refused("failed on the code as it stands: fix-lint")
        self.reason("Checks: fix-lint: fails the same way without the fix")
        self.closes()

    def test_a_check_that_failed_before_the_repair_runs_again_under_its_name(self):
        self.gate("fix-red", passes=False)  # a new test that has to fail first
        self.gate("red", passes=False)
        self.gate("fix-test", passes=False)
        self.work("three\n", "repair attempt 1/3")
        self.gate("fix-types")
        self.record()
        self.assertNotIn("red", self.refused("failed on earlier code and did not run again: fix-test"))
        self.gate("fix-test")
        self.closes()

    def test_a_check_that_ran_only_before_the_last_change_is_not_enough(self):
        self.gate("fix-types")
        self.work("three\n", "tests")
        self.record()
        self.refused("no check has passed on the code as it stands")

    def test_runs_from_before_the_fix_on_another_branch_and_in_another_worktree_are_not_asked(self):
        self.write(".claude/.gate-logs/gate-timing.tsv", f"2001-01-01T00:00:00Z\t{self.root}\tfix-old\t0\t0\t1\t1\t{self.base}\t{{}}\n"
                   f"2001-01-01T00:00:00Z\t{self.root}\tfix-older\t1\t0\t2\t1\n", self.root)
        self.git("switch", "-q", "-c", "other", self.base)
        self.write("src/theirs.ts", "other\n")
        self.git("commit", "-qam", "other work")
        self.gate("theirs", passes=False)
        self.git("switch", "-q", "spec/001-a")
        place = os.path.join(self.tmp, "beside")
        self.git("worktree", "add", "-q", "--detach", place, "HEAD", repo=self.root)
        subprocess.run(["bash", "scripts/forge/gate.sh", "beside", "--", "false"], cwd=place, capture_output=True,
                       env={**ENV, "FORGE_LOG_DIR": os.path.join(self.root, ".claude", ".gate-logs")})
        self.gate("fix-types")
        self.record()
        self.closes()

    def test_a_fix_on_the_default_branch_is_asked_about_every_file(self):
        """The merge base with the default branch is HEAD there."""
        self.git("branch", "-D", "main")
        for repo in dict.fromkeys((self.root, self.code)):
            self.git("branch", "-m", "main", repo=repo) if repo == self.code else self.git("branch", "-M", "main", repo=repo)
        path = os.path.join(self.root, MARKER)
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        self.write(MARKER, text.replace("Branch: spec/001-a", "Branch: main"), self.root)
        self.record()
        self.work("two\n", "tests", "src/new.ts")
        self.gate("fix-types")
        self.refused("changed after the last code review: src/new.ts")
        self.record()
        self.closes()

    def test_a_fix_begun_with_an_older_forge_needs_the_missing_step_once(self):
        self.write(".claude/.gate-logs/gate-timing.tsv", "2099-01-01T00:00:00Z\t/x\tfix-types\t1\t0\t2\t0\n", self.root)
        self.refused("no code review", "no check has passed")
        self.gate("fix-types")
        self.record()
        self.closes()

    def test_the_users_uncommitted_file_is_no_change_of_the_fix(self):
        inside = "" if self.code == self.root else f"{self.source}/"
        path = os.path.join(self.root, MARKER)
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        self.write(MARKER, text.replace("## Changed Before the Run\nnone", f"## Changed Before the Run\n M {inside}src/theirs.ts"), self.root)
        self.gate("fix-types")
        self.record()
        self.write("src/theirs.ts", "theirs\n")
        self.closes()

    def test_a_file_that_is_not_committed_is_committed_the_users_or_taken_back(self):
        inside = "" if self.code == self.root else f"{self.source}/"
        self.write("src/needed.ts", "new\n")
        self.gate("fix-types")
        self.record()
        self.refused(f"changed, but not committed: {inside}src/needed.ts.", "claim --user")
        self.commit("[WIP] Fix: total \u2014 tests")
        self.refused("changed after the last code review: src/needed.ts")
        self.record()
        self.write("src/a.ts", "the user's, meanwhile\n")  # a file of the fix
        self.refused(f"changed, but not committed: {inside}src/a.ts.")
        done = subprocess.run([sys.executable, "scripts/forge/wip-commits.py", "claim", "--user", f"{inside}src/a.ts"], cwd=self.root,
                              capture_output=True, text=True, env=ENV)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.closes()
        with open(os.path.join(self.code, "src/a.ts"), encoding="utf-8") as handle:
            self.assertEqual(handle.read(), "the user's, meanwhile\n")
        self.assertEqual(self.git("show", "HEAD:src/a.ts"), "fixed")

    test_claimed = Run.claimed_as_named

    def test_a_fix_that_was_never_committed_is_not_closed_as_empty(self):
        self.git("revert", "--no-edit", "HEAD")
        self.write("src/a.ts", "fixed\n")
        self.refused("changed, but not committed: ", "src/a.ts. The squash")

    def test_ignored_files_documents_and_records_may_stay_uncommitted(self):
        self.gate("fix-types")
        self.record()
        self.write(".gitignore", "out/\napp/\n.claude/wip.md\n.claude/.gate-logs/\n__pycache__/\n")
        self.commit("[WIP] Fix: total \u2014 ignore")
        self.record("repair")
        self.gate("fix-types")
        for name in ("docs/a.md", "bugs/001-a.md", ".claude/session-state.md"):
            self.write(name, "new\n", self.root)
        self.write("out/report.txt", "x\n")
        self.closes()

    def test_fixes_that_were_all_taken_back_ask_for_nothing(self):
        self.gate("fix-test", passes=False)
        self.git("revert", "--no-edit", "HEAD")
        self.write("specs/001-a/reviews/accepted.md", "- REV-1 not true\n", self.root)
        self.commit("[WIP] Fix: total \u2014 outcomes")
        code, out = self.run_it()
        self.assertEqual(code, 0, out)

    def test_a_change_of_documents_only_needs_its_review_and_no_check(self):
        self.git("revert", "--no-edit", "HEAD")
        self.work("new\n", "fix applied", "README.md")
        self.assertNotIn("no check has passed", self.refused("no code review"))
        self.record()
        self.closes()

    def test_a_squash_that_ran_is_not_asked_again(self):
        self.gate("fix-types")
        self.record()
        self.closes()
        self.write(".claude/.gate-logs/gate-timing.tsv", "", self.root)
        for name in ("workspace", *(["source"] if self.code != self.root else [])):
            self.assertIn("nothing to squash", self.run_it(name)[1])


class SeveralFindings(Run):
    """`_fix-findings.md`: the marker has an entry per fix, and one review for all."""
    block = "Type: findings\nReport: none\nSettled: none\n\n### REV-1\nState: applied\nTest: src/a.test.ts\n\n### REV-2\nState: applied"
    test_closes = FixClose.test_reviewed_and_checked_it_closes_and_documents_after_that_need_nothing
    test_refused = FixClose.test_nothing_done_is_refused_and_the_message_says_what_to_do

    def test_a_fix_that_was_taken_back_leaves_its_check_and_its_block_to_be_named(self):
        self.work("two\n", "fix applied", "src/second.ts")
        self.gate("fix-test-2", passes=False)
        self.record(verdict="BLOCK")
        self.git("revert", "--no-edit", "HEAD")
        self.gate("fix-types")
        self.refused("the last code review blocks", "did not run again: fix-test-2")
        self.reason("Code review: it blocked REV-2, whose fix was taken back", "Checks: fix-test-2: the fix of REV-2 was taken back")
        self.closes()


class AChange(Run):
    block = "Change: total\nBug file: none\nType: change\nNow: one\n### Business Rules\nnone"
    test_closes = FixClose.test_reviewed_and_checked_it_closes_and_documents_after_that_need_nothing
    test_refused = FixClose.test_nothing_done_is_refused_and_the_message_says_what_to_do


class FixCloseInAWrapper(FixClose):
    source = "app"

    def test_the_squash_of_the_source_is_asked_too(self):
        head = self.git("rev-parse", "HEAD")
        code, out = self.run_it("source")
        self.assertEqual(code, 1, out)
        self.assertIn("cannot be closed yet", out)
        self.assertEqual(self.git("rev-parse", "HEAD"), head)


class AProjectInAFolder(Run):
    """The project is a folder of a larger repository."""

    def setUp(self):
        super().setUp()
        top = os.path.join(self.tmp, "larger")
        os.makedirs(top)
        self.git("init", "-q", "-b", "main", repo=top)
        shutil.rmtree(os.path.join(self.root, ".git"))
        self.root = self.code = shutil.move(self.root, os.path.join(top, "shop"))
        self.commit("base")
        self.write("src/theirs.ts", "theirs\n")
        self.start(" M shop/src/theirs.ts")
        self.write("src/a.ts", "again\n")
        self.git("add", "src/a.ts")
        self.git("commit", "-qm", "[WIP] Fix: total \u2014 fix applied")

    def test_the_users_file_and_the_changed_file_are_known(self):
        self.gate("fix-types")
        self.record()
        self.write("src/theirs.ts", "theirs again\n")
        self.closes()

    test_claimed = Run.claimed_as_named


class TheSourceIsAFolderOfTheSameRepository(Run):
    def setUp(self):
        super().setUp()
        self.write(".claude/project-config.json", json.dumps({"SOURCE_ROOT": "part"}), self.root)
        self.write("part/src/a.ts", "one\n", self.root)
        self.commit("a part")
        self.start()
        self.code = os.path.join(self.root, "part")
        self.write("src/a.ts", "fixed\n")
        self.git("commit", "-qam", "[WIP] Fix: total \u2014 fix applied")

    def closes(self):
        code, out = self.run_it()
        self.assertEqual(code, 0, out)
        return out

    test_claimed = Run.claimed_as_named


if __name__ == "__main__":
    unittest.main()
