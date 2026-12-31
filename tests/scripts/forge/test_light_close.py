"""The squash of a light task asks for its final review and its checks (wip-commits.py, `unproven` of light-step.py, the
code that gate.sh writes beside each run). Every legitimate way to a close passes, some only with a word in the summary.

Run: python3 tests/scripts/forge/test_light_close.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
WORK = "specs/001-a"
ENV = {**{k: v for k, v in os.environ.items() if k != "FORGE_LOG_DIR"}, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
       "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com", "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull}


class Fixture(unittest.TestCase):
    source = "."

    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.root = os.path.join(self.tmp, "work space")
        shutil.copytree(os.path.join(REPO, "scripts", "forge"), os.path.join(self.root, "scripts", "forge"), ignore=shutil.ignore_patterns("__pycache__"))
        self.code = os.path.normpath(os.path.join(self.root, self.source))
        self.write(".gitignore", ".claude/.gate-logs/\n__pycache__/\napp/\n", self.root)
        self.write(".claude/project-config.json", json.dumps({"SOURCE_ROOT": self.source}), self.root)
        self.git("init", "-q", "-b", "main", repo=self.root)
        if self.code != self.root:
            os.makedirs(self.code)
            self.git("init", "-q", "-b", "main")
        self.write("src/a.ts", "one\n")
        self.write("src/[id].ts", "one\n")
        self.write("src/theirs.ts", "one\n")
        self.commit("base")
        self.base = self.git("rev-parse", "HEAD")
        for repo in {self.root, self.code}:
            self.git("switch", "-q", "-c", "spec/001-a", repo=repo)
        self.page("Complete")
        self.write("src/a.ts", "two\n")
        self.commit("[WIP] Light: 001-a \u2014 step 1")

    def git(self, *args, repo=None, ok=True):
        done = subprocess.run(["git", *args], cwd=repo or self.code, capture_output=True, text=True, env=ENV)
        if ok:
            self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout.strip()

    def write(self, rel, text, base=None):
        path = os.path.join(base or self.code, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)

    def commit(self, message):
        for repo in dict.fromkeys((self.root, self.code)):
            self.git("add", "-A", repo=repo)
            self.git("commit", "-q", "--allow-empty", "-m", message, repo=repo)

    def page(self, status, more=""):
        self.write(f"{WORK}/light-plan.md", f"# a\n**Status**: {status}\n**Base**: {self.base} (start)\n**Not mine**: `src/theirs.ts`\n{more}", self.root)

    def review(self):
        mark = subprocess.run([sys.executable, "scripts/forge/code-state.py", "mark", "--base", self.base], cwd=self.root, capture_output=True, text=True, env=ENV)
        self.assertEqual(mark.returncode, 0, mark.stdout + mark.stderr)
        self.write(f"{WORK}/review.md", f"# Review Report\n\n**Reviewed**: {mark.stdout.strip()}\n", self.root)
        self.commit("[WIP] Light: 001-a \u2014 review")

    def gate(self, name, passes=True, folder="."):
        subprocess.run(["bash", "scripts/forge/gate.sh", name, "-C", folder, "--", "true" if passes else "false"], cwd=self.root, capture_output=True, env=ENV)

    def summary(self, *lines):
        self.write(f"{WORK}/summary.md", "## Feature Summary\n\n### Checks not run\n" + "".join(f"- {line}\n" for line in lines), self.root)
        self.commit("[WIP] Light: 001-a \u2014 closed")

    def run_it(self, verb="squash", *args):
        more = ["workspace", "-m", "feat: a"] if verb == "squash" else []
        done = subprocess.run([sys.executable, "scripts/forge/wip-commits.py", verb, *more, "--feature", WORK, *args], cwd=self.root,
                              capture_output=True, text=True, env=ENV)
        return done.returncode, done.stdout + done.stderr

    def refused(self, *says):
        head = self.git("rev-parse", "HEAD", repo=self.root)
        code, out = self.run_it()
        self.assertEqual(code, 1, out)
        for sign in says:
            self.assertIn(sign, out)
        self.assertEqual(self.git("rev-parse", "HEAD", repo=self.root), head)
        return out

    def closes(self):
        code, out = self.run_it()
        self.assertEqual(code, 0, out)
        self.assertIn("squashed into", out)


class LightClose(Fixture):
    def test_reviewed_and_checked_it_closes_and_documents_after_that_need_nothing(self):
        self.gate("test")
        self.review()
        self.write("docs/a.md", "new\n", self.root)
        self.write("CLAUDE.md", "new\n", self.root)
        self.write("README.md", "new\n")
        self.write(".claude/memory/MEMORY.md", "new\n", self.root)
        self.summary()
        self.closes()

    def test_nothing_done_is_refused_and_the_message_says_what_to_do(self):
        out = self.refused("there is no review.md. Run it", "`- Final review: <not run, and why>`", "no check has passed", "scripts/forge/gate.sh")
        code, status = self.run_it("status")
        self.assertEqual(code, 0)
        self.assertIn("before the squash: the final review does not cover", status)
        self.assertNotIn("before the squash", out)

    def test_a_review_that_did_not_take_place_is_named_in_the_committed_summary(self):
        self.gate("test")
        self.summary("Final review:")
        self.refused("no review.md")
        self.write(f"{WORK}/summary.md", "### Checks not run\n- Final review: not run, no agent could be started\n", self.root)
        self.refused("no review.md")  # not committed
        self.commit("[WIP] Light: x")
        self.closes()

    def test_code_changed_after_the_review_is_reviewed_again_or_named(self):
        self.review()
        self.write("src/a.ts", "three\n")
        self.write("src/[id].ts", "two\n")
        self.commit("[WIP] Light: 001-a \u2014 repair")
        self.gate("test")
        self.summary("After the review: `src/a.ts`: a text")
        self.assertNotIn("src/a.ts", self.refused("changed after the final review: src/[id].ts"))
        self.summary("**After the review**: src/a.ts, `src/[id].ts`: a text, read by nobody else")
        self.closes()

    def test_a_second_review_covers_the_repairs(self):
        self.review()
        self.write("src/a.ts", "three\n")
        self.commit("[WIP] Light: 001-a \u2014 repair")
        self.gate("test")
        self.review()
        self.closes()

    def test_a_check_counts_for_the_code_it_saw(self):
        self.gate("red", passes=False)  # a new test that has to fail first
        self.gate("red-2", passes=False)
        self.gate("test")
        self.write("src/a.ts", "three\n")
        self.gate("lint")  # before its commit
        self.write("src/new.ts", "new\n")
        self.gate("types")
        self.commit("[WIP] Light: 001-a \u2014 more")
        self.review()
        self.assertIn("checks on the code as it stands: types passed; last run on earlier code: test (passed), lint (passed)",
                      self.run_it("status")[1])
        self.closes()

    def test_a_check_that_ran_only_before_the_last_change_is_not_enough(self):
        self.gate("test")
        self.write("src/a.ts", "three\n")
        self.commit("[WIP] Light: 001-a \u2014 more")
        self.review()
        self.refused("no check has passed on the code as it stands")

    def test_a_failed_check_is_repaired_or_named(self):
        self.review()
        self.gate("test")
        self.gate("lint", passes=False)
        self.assertIn("no test ran (`NOT MEASURED` in its output: nothing to repair): `- Checks: lint: <why>`", self.refused("failed on the code as it stands: lint"))
        self.gate("lint")
        self.assertNotIn("before the squash", self.run_it("status")[1])
        self.gate("lint", passes=False)
        self.summary("Checks: linting does not work")
        self.refused("failed on the code as it stands: lint")
        self.summary("Checks: lint: fails the same way on the start, reported")
        self.closes()

    def test_a_check_that_failed_on_earlier_code_runs_again_or_is_named(self):
        self.gate("test", passes=False)
        self.write("src/a.ts", "three\n")
        self.commit("[WIP] Light: 001-a \u2014 more")
        self.gate("lint")
        self.review()
        self.refused("failed on earlier code and did not run again: test. Run it again under the same name")
        self.gate("test")
        self.assertNotIn("before the squash", self.run_it("status")[1])

    def test_a_failure_before_the_task_began_is_not_asked(self):
        self.write(".claude/.gate-logs/gate-timing.tsv", f"2001-01-01T00:00:00Z\t{self.root}\told\t0\t0\t1\t1\t{self.base}\t{{}}\n"
                   f"2001-01-01T00:00:00Z\t{self.root}\tolder\t0\t0\t1\t1\t-\t9000 files\n", self.root)
        self.gate("test")
        self.review()
        self.closes()

    def test_a_failure_on_another_branch_is_not_asked(self):
        self.git("switch", "-q", "-c", "other", self.base)  # from the same commit as the task
        self.write("src/theirs.ts", "other\n")
        self.git("commit", "-qam", "other work")
        self.gate("theirs", passes=False)
        self.git("switch", "-q", "-c", "third", self.base)
        self.git("commit", "-q", "--amend", "-m", "another start")  # does not hold the base of the task
        self.gate("elsewhere", passes=False)
        self.git("switch", "-q", "spec/001-a")
        self.gate("test")
        self.review()
        self.closes()

    def test_a_failure_in_another_worktree_with_the_same_log_is_not_asked(self):
        for place in (os.path.join(self.tmp, "beside"), os.path.join(self.root, ".claude", "worktrees", "inside")):
            self.git("worktree", "add", "-q", "--detach", place, "HEAD", repo=self.root)
            subprocess.run(["bash", "scripts/forge/gate.sh", "theirs", "--", "false"], cwd=place, capture_output=True,
                           env={**ENV, "FORGE_LOG_DIR": os.path.join(self.root, ".claude", ".gate-logs")})
        self.gate("test")
        self.review()
        self.closes()

    def test_a_failure_on_the_uncommitted_code_of_the_task_counts(self):
        self.write("src/a.ts", "three\n")
        self.gate("types", passes=False)
        self.write("src/a.ts", "four\n")
        self.commit("[WIP] Light: 001-a \u2014 more")
        self.gate("test")
        self.review()
        self.refused("did not run again: types", "renamed, given up or its folder is gone", "`- Checks: types: <replaced by which, or why it is no longer run>`")
        self.summary("Checks: types: replaced by test")
        self.closes()

    def test_one_name_in_two_folders_is_two_checks(self):
        for folder in ("packages/a", "packages/b"):
            os.makedirs(os.path.join(self.root, folder))
        self.review()
        self.gate("test", passes=False, folder="packages/a")
        self.gate("test", folder="packages/b")
        self.assertNotIn("packages/b", self.refused("failed on the code as it stands: test in packages/a"))
        self.gate("test", passes=False, folder="packages/b")
        self.summary("Checks: test in packages/a: fails on the start too")
        self.assertNotIn("packages/a", self.refused("failed on the code as it stands: test in packages/b"))
        self.gate("test", folder="packages/b")
        self.closes()

    def test_code_that_cannot_be_read_is_said_with_a_true_line_for_it(self):
        self.gate("test")
        self.git("update-index", "--skip-worktree", "src/theirs.ts")
        self.write(f"{WORK}/review.md", "# Review Report\n\n**Reviewed**: unknown: git is told to ignore changes of src/theirs.ts\n", self.root)
        self.commit("[WIP] Light: 001-a \u2014 review")
        out = self.refused("cannot be read: git is told to ignore changes of src/theirs.ts", "`- Final review: ran; the code it saw cannot be read: git is told")
        self.assertNotIn("Run it", out)
        os.remove(os.path.join(self.root, WORK, "review.md"))
        self.commit("[WIP] Light: 001-a \u2014 none")
        self.refused("there is no review.md. Run it")
        self.summary("Final review: ran; the code it saw cannot be read: a sparse checkout")
        self.closes()

    def test_a_run_on_code_that_could_not_be_read_keeps_its_result(self):
        self.review()
        for number in range(1001):
            self.write(f"out/{number}.txt", "x\n")
        self.gate("test")
        self.refused("the code that these checks saw cannot be read (1001 files differ from the commit): test", "`- Checks: test: passed; the code it saw cannot be read: <why>`")
        self.gate("test", passes=False)
        self.refused("failed, on code that cannot be read (1001 files differ from the commit): test")
        shutil.rmtree(os.path.join(self.code, "out"))
        self.gate("lint")
        self.refused("failed, on code that cannot be read")
        self.gate("test")
        self.closes()

    def test_a_project_without_checks_says_so(self):
        self.review()
        self.gate("ratchet")  # the final review's own
        self.refused("no check has passed")
        self.summary("Checks: the project has no test and no lint command")
        self.closes()

    def test_a_change_of_documents_only_needs_no_check(self):
        self.git("reset", "-q", "--hard", self.base) if self.code == self.root else self.git("reset", "-q", "--hard", "HEAD~1")
        self.page("Complete")
        self.write("README.md", "new\n")
        self.commit("[WIP] Light: 001-a \u2014 text")
        self.review()
        self.closes()

    def test_the_folder_that_was_read_is_named(self):
        self.review()
        out = self.refused("no check has passed", "Read: .claude/.gate-logs/gate-timing.tsv, which does not exist; FORGE_LOG_DIR is not set",
                           "wrote their logs somewhere else: run this again with FORGE_LOG_DIR set to that folder")
        self.assertNotIn(self.root, out)
        ENV["FORGE_LOG_DIR"] = os.path.join(self.tmp, "logs")
        self.addCleanup(ENV.pop, "FORGE_LOG_DIR", None)
        self.refused(f"Read: {self.tmp}/logs/gate-timing.tsv, which does not exist; FORGE_LOG_DIR names this folder")
        self.gate("test")
        self.closes()

    def test_every_finding_above_info_has_its_line(self):
        self.gate("test")
        self.review()
        with open(os.path.join(self.root, WORK, "review.md"), encoding="utf-8") as handle:
            head = handle.read()
        self.write(f"{WORK}/review.md", head + """**Fix now**: REV-1, REV-20

## Security Review
- Critical: 1 | High: 1
- **REV-1 Critical** \u2014 src/a.ts: x
- **REV-2 [High]** \u2014 src/a.ts: x
- **REV-3 Info** \u2014 src/a.ts: x
- **REV-4** (Medium) \u2014 src/a.ts: x
## Adoption Check
- Better alternatives: **REV-5 Warning** \u2014 src/a.ts:1: x; **REV-6 Suggestion** \u2014 y
- REV-7 Warning \u2014 known, left by the user (Q-2)
### Code Review
| REV-8 | Warning | src/a.ts |
- **REV-9 Low** \u2014 x
- **REV-12 Warning** \u2014 x
- **REV-13 High** \u2014 x
- **REV-14 follow-up** \u2014 x
- REV-20: a form nobody can read
- **REV-21** \u2014 High contrast is missing
- **REV-22** High-contrast mode is missing
- **REV-23 Warning** \u2014 src/a.ts: x
  known, left by the user (Q-3)
## In older code
- REV-10 Critical \u2014 src/a.ts:3: x
## Follow-ups
- REV-15 Warning \u2014 x
## Fixed since an earlier review
- REV-11 Critical \u2014 src/a.ts: x
""", self.root)
        self.page("Complete", "\n## Ticket\n> REV-2\n\n## Findings\n- plan check: x \u2014 fixed\n- REV-1: x \u2014 fixed: y\n- REV-4, 5: x \u2014 fixed\n- rev-12\u2013REV-13: x \u2014 left: y\n- REV-1 \u2014 3 files, REV-1-9 lines\n")
        self.commit("[WIP] Light: 001-a \u2014 page")
        out = self.refused("no line under \"## Findings\"", "REV-2 (High), REV-8 (Warning).", "`- REV-2: <what> \u2014 <fixed: how | not true: file:line | left: reason>`")
        self.assertNotRegex(out, r"REV-(1|3|4|5|6|7|9|1\d|2\d)\b")
        self.assertIn("before the squash: findings of the final review", self.run_it("status")[1])
        self.page("Complete", "\n## Findings\n- REV-1 to rev-8: x \u2014 fixed\n- REV-12: a\n- REV-13: b\n")
        self.commit("[WIP] Light: 001-a \u2014 page")
        self.closes()

    def test_a_task_begun_with_an_older_forge(self):
        """Its review may lack the line, and its runs hold no code: both are done again, or named."""
        self.write(f"{WORK}/review.md", "# Review Report\n", self.root)
        self.write(".claude/.gate-logs/gate-timing.tsv", "2026-01-01T00:00:00Z\t/x\ttest\t1\t0\t2\t0\n", self.root)
        self.commit("[WIP] Light: 001-a \u2014 review")
        self.refused("it does not say which code it saw", "no check has passed")
        self.gate("test")
        self.review()
        self.closes()

    def test_the_users_own_uncommitted_file_is_no_change_of_the_task(self):
        self.gate("test")
        self.review()
        self.write("src/theirs.ts", "theirs\n")
        self.closes()

    def test_after_the_squash_repairs_need_their_line_and_the_rest_stays_covered(self):
        self.gate("test")
        self.review()
        self.closes()
        self.write("src/[id].ts", "two\n")
        self.commit("[WIP] Light: 001-a \u2014 repair")
        self.gate("test")
        code, out = self.run_it("squash", "--again")
        self.assertEqual(code, 1, out)
        self.assertIn("changed after the final review: src/[id].ts.", out)

    def test_what_a_merge_brings_in_is_no_change_of_the_task(self):
        self.review()
        self.git("switch", "-q", "main")
        self.write("src/theirs.ts", "merged\n")
        self.git("commit", "-qam", "other work")
        self.git("switch", "-q", "spec/001-a")
        self.git("merge", "-q", "--no-edit", "main")
        self.assertIn("no check has passed", self.run_it("status")[1])  # they ran on other code
        self.gate("test")
        self.assertNotIn("before the squash", self.run_it("status")[1])

    def test_a_change_of_the_default_branch_and_of_the_task_after_the_review(self):
        """What the merge brings in is not named, the task's own new file is, also when the task was merged since."""
        self.review()
        self.git("switch", "-q", "main")
        self.write("src/other.ts", "merged\n")
        self.git("add", "-A")
        self.git("commit", "-qm", "other work")
        self.git("switch", "-q", "spec/001-a")
        self.git("merge", "-q", "--no-edit", "main")
        self.write("src/unread.ts", "new\n")
        self.commit("[WIP] Light: 001-a \u2014 more")
        self.gate("test")
        self.refused("changed after the final review: src/unread.ts.")

    def later(self):
        self.gate("test")
        self.review()
        self.write("src/unread.ts", "new\n")
        self.commit("[WIP] Light: 001-a \u2014 more")
        self.gate("test")

    def test_a_file_after_the_review_is_named_on_the_default_branch(self):
        for repo in dict.fromkeys((self.root, self.code)):
            self.git("branch", "-M", "main", repo=repo)
        self.later()
        self.assertIn("changed after the final review: src/unread.ts.", self.run_it("status", "--base", self.git("rev-list", "--max-parents=0", "HEAD", repo=self.root))[1])

    def test_a_file_after_the_review_is_named_when_the_default_branch_holds_it(self):
        self.later()
        self.git("branch", "-f", "main", "HEAD")
        base = self.git("rev-list", "--max-parents=0", "HEAD", repo=self.root)
        self.assertIn("changed after the final review: src/unread.ts.", self.run_it("status", "--base", base, "--source-base", self.base)[1])

    def test_a_file_that_is_not_committed_is_committed_the_users_or_taken_back(self):
        self.write("src/needed.ts", "new\n")
        self.write("src/a.ts", "three\n")
        self.write("src/theirs.ts", "theirs\n")
        self.write("docs/a.md", "new\n", self.root)
        self.gate("test")
        self.git("stash", "-q", "-u")
        self.review()
        self.git("stash", "pop", "-q")
        out = self.refused("changed, but not committed: src/a.ts, src/needed.ts.", "**Not mine**")
        self.assertNotIn("theirs.ts", out)
        self.git("checkout", "-q", "src/a.ts")
        inside = "" if self.code == self.root else f"{self.source}/"
        page = os.path.join(self.root, WORK, "light-plan.md")
        with open(page, encoding="utf-8") as handle:
            text = handle.read()
        self.write(f"{WORK}/light-plan.md", text.replace("`src/theirs.ts`", f"`src/theirs.ts`, `{inside}src/needed.ts`"), self.root)
        self.gate("test")
        self.closes()

    def test_only_a_light_task_is_asked(self):
        for status, more in (("Full path (2026-01-01)", ""), ("Declined (2026-01-01): no", ""), ("Open", "**Scope**: divided\n")):
            self.page(status, more)
            self.commit("[WIP] Light: 001-a \u2014 page")
            self.assertNotIn("before the squash", self.run_it("status")[1], status)
        self.page("Open")
        self.commit("[WIP] Light: 001-a \u2014 page")
        self.assertIn("before the squash", self.run_it("status")[1])
        self.write(f"{WORK}/tasks/001-x.md", "x\n", self.root)
        self.commit("[WIP] Task 1: x")
        self.closes()

    def test_nothing_left_to_squash_asks_for_nothing(self):
        self.gate("test")
        self.review()
        self.closes()
        self.write(".claude/.gate-logs/gate-timing.tsv", "", self.root)
        code, out = self.run_it()
        self.assertEqual((code, "nothing to squash" in out), (0, True), out)


class LightCloseInAWrapper(Fixture):
    source = "app"
    test_reviewed = LightClose.test_reviewed_and_checked_it_closes_and_documents_after_that_need_nothing
    test_changed_after = LightClose.test_code_changed_after_the_review_is_reviewed_again_or_named
    test_which_code = LightClose.test_a_check_counts_for_the_code_it_saw
    test_folder = LightClose.test_the_folder_that_was_read_is_named
    test_findings = LightClose.test_every_finding_above_info_has_its_line
    test_unread = LightClose.test_a_run_on_code_that_could_not_be_read_keeps_its_result
    test_other_branch = LightClose.test_a_failure_on_another_branch_is_not_asked
    test_uncommitted = LightClose.test_a_failure_on_the_uncommitted_code_of_the_task_counts
    test_on_the_default_branch = LightClose.test_a_file_after_the_review_is_named_on_the_default_branch
    test_held_by_the_default_branch = LightClose.test_a_file_after_the_review_is_named_when_the_default_branch_holds_it
    test_merged_and_own = LightClose.test_a_change_of_the_default_branch_and_of_the_task_after_the_review
    test_not_committed = LightClose.test_a_file_that_is_not_committed_is_committed_the_users_or_taken_back
    later = LightClose.later
    test_merged = LightClose.test_what_a_merge_brings_in_is_no_change_of_the_task

    def test_the_squash_of_the_source_is_asked_too(self):
        done = subprocess.run([sys.executable, "scripts/forge/wip-commits.py", "squash", "source", "-m", "x", "--feature", WORK], cwd=self.root,
                              capture_output=True, text=True, env=ENV)
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertIn("cannot be closed yet", done.stdout)


if __name__ == "__main__":
    unittest.main()
