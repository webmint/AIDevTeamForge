"""Before the squash of a feature of the full path, `wip-commits.py status` compares the product code with the code that
`/frg:verify` saw (`verify_close`). What Forge itself does after the verdict, and what the user decided, stops nothing.

Run: python3 tests/scripts/forge/test_verify_close.py
"""
import importlib
import os
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_light_close import ENV, WORK, Fixture  # noqa: E402  (sibling module; path set above)

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "scripts", "forge"))
wip_commits = importlib.import_module("wip-commits")

SAYS = "problem: the code changed after its verdict"
REPORT = f"{WORK}/verification.md"


class Verified(Fixture):
    """A feature with a spec, one task and its commit; `verify` writes the report."""
    kind = "feature"

    def page(self, status, more=""):
        self.write(f"{WORK}/spec.md", f"# a\n**Status**: {status}\n**Type**: {self.kind}\n", self.root)
        if self.kind != "change":
            self.write(f"{WORK}/tasks/001-a.md", "# Task 001\n**Status**: Complete\n", self.root)

    def verify(self, mark=True, verdict="### Overall Verdict\nAPPROVED"):
        self.mark(mark, verdict)
        self.commit("[WIP] Verification: 001-a")

    def mark(self, mark=True, verdict="### Overall Verdict\nAPPROVED"):
        done = subprocess.run([sys.executable, "scripts/forge/code-state.py", "mark", "--base", "main"], cwd=self.root, capture_output=True, text=True, env=ENV)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        line = f"**Verified**: {done.stdout.strip()}\n" if mark else ""
        self.write(REPORT, f"## Verification Report\n\n**Date**: x\n{line}**Scope**: full\n\n{verdict}\n", self.root)

    def decide(self, text):
        with open(os.path.join(self.root, REPORT), encoding="utf-8") as handle:
            report = handle.read().split("\n**After the verify**")[0].rstrip("\n")
        self.write(REPORT, f"{report}\n\n**After the verify**: {text}\n", self.root)
        self.commit("[WIP] Docs: 001-a \u2014 decision")

    def change(self, path="src/a.ts", text="three\n", subject="[WIP] Fix: a"):
        self.write(path, text)
        self.commit(subject)

    def stops(self, *names):
        code, out = self.run_it("status")
        self.assertEqual(code, 1, out)
        self.assertIn(f"{SAYS}: {', '.join(names)}. ", out)
        self.assertIn(f"`/frg:verify {WORK}`", out)
        return out

    def passes(self, *args):
        code, out = self.run_it("status", *args)
        self.assertEqual(code, 0, out)
        self.assertNotIn("problem:", out)
        self.assertNotIn("not compared", out)
        return out

    def untold(self, *says):
        code, out = self.run_it("status")
        self.assertEqual(code, 0, out)
        found = [line for line in out.splitlines() if line.startswith("not compared: ")]
        self.assertEqual(len(found), 1, out)
        for sign in says:
            self.assertIn(sign, found[0])

    def squash(self, *names):
        for name in names or ("workspace", *(["source"] if self.code != self.root else [])):
            done = subprocess.run([sys.executable, "scripts/forge/wip-commits.py", "squash", name, "-m", "feat: a", "--feature", WORK], cwd=self.root,
                                  capture_output=True, text=True, env=ENV)
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)

    def upstream(self, path, text):
        """A commit of somebody else on the base branch."""
        self.git("switch", "-q", "main")
        self.write(path, text)
        self.git("add", "-A")
        self.git("commit", "-qm", "other work")
        self.git("switch", "-q", "spec/001-a")


class VerifyClose(Verified):
    def test_unchanged_code_passes(self):
        self.verify()
        self.passes()

    def test_changed_code_stops_with_its_files_the_command_and_the_way_out(self):
        self.verify()
        self.change()
        self.change("src/new.ts")
        out = self.stops("src/a.ts", "src/new.ts")
        self.assertIn("squash: ", out)
        self.assertIn("`**After the verify**: <", out)
        self.assertNotIn("before the squash:", out)

    def test_a_failed_verify_after_an_approved_one_stops_although_the_code_is_the_same(self):
        for verdict, way in (("NEEDS WORK", f"run `/frg:verify {WORK}` again"), ("REJECTED", "start the rework as a new task")):
            with self.subTest(verdict):
                self.verify()
                self.passes()
                self.verify(verdict=f"### Overall Verdict\n{verdict}\n\n2 Critical issues; not APPROVED")
                code, out = self.run_it("status")
                self.assertEqual(code, 1, out)
                self.assertIn(f"problem: the last verify did not approve this feature: {WORK}/verification.md says {verdict}", out)
                self.assertIn(way, out)
        self.decide("src/a.ts: the user said to go on")
        self.assertEqual(self.run_it("status")[0], 1)
        self.verify()
        self.passes()

    def test_the_forms_in_which_a_verdict_is_written(self):
        two = "### Verdict\nNEEDS WORK\n\n### Verdict after the second run\n"
        for text, verdict in (("### Overall Verdict\nAPPROVED", "APPROVED"), ("### Overall Verdict: APPROVED", "APPROVED"),
                              ("## Overall Verdict: **NEEDS WORK**\n\nTwo issues", "NEEDS WORK"), ("## Overall Verdict\n\n**APPROVED.** All pass", "APPROVED"),
                              ("## Overall Verdict\n\n### \u2705 APPROVED", "APPROVED"), ("## Overall Verdict\n\n**NEEDS WORK** \u2014 not APPROVED", "NEEDS WORK"),
                              ("### Overall Verdict\nREJECTED", "REJECTED"), (f"{two}NEEDS WORK", "NEEDS WORK"), (f"{two}APPROVED", ""), (f"{two}see above", "NEEDS WORK"),
                              ("### Test Verdict\nADEQUATE\n\n### Overall Verdict\nAPPROVED\n\n### Verdict rationale\nAll pass", "APPROVED"),
                              ("### Overall Verdict\nNot APPROVED yet", ""), ("### Overall Verdict\n\nIt is APPROVED", ""), ("all APPROVED", "")):
            with self.subTest(text):
                self.assertEqual(wip_commits.verdict_of(f"## Verification Report\n\n{text}\n"), verdict)

    def test_a_verdict_that_cannot_be_read_is_said_and_stops_nothing(self):
        self.verify(verdict="### Overall Verdict\nNot APPROVED yet")
        self.untold("no single verdict that can be read", "only when it approves")
        self.change()
        self.stops("src/a.ts")

    def test_a_new_verify_lifts_it(self):
        self.verify()
        self.change()
        self.verify()
        self.passes()

    def test_documents_and_forges_records_stop_nothing(self):
        self.verify()
        for name in ("docs/a.md", "bugs/001-a.md", f"{WORK}/summary.md", ".claude/memory/MEMORY.md", "CLAUDE.md"):
            self.write(name, "new\n", self.root)
        self.change("README.md")
        self.passes()

    def test_a_deleted_file_is_a_change(self):
        self.verify()
        os.remove(os.path.join(self.code, "src/theirs.ts"))
        self.commit("[WIP] Fix: a")
        self.stops("src/theirs.ts")

    def test_a_comment_that_finalize_corrected_before_it_was_interrupted(self):
        self.verify()
        self.change("src/[id].ts", subject="[WIP] Feature docs: 001-a")
        self.passes()
        self.change("src/[id].ts", "four\n")
        self.stops("src/[id].ts")

    def corrected_and_rebased(self):
        """The task's own commit touches the file, the interrupted finalize corrects its comment, then a rebase."""
        self.change("src/a.ts", "task\n", "[WIP] Task 001: a")
        self.verify()
        self.change("src/a.ts", "corrected\n", "[WIP] Feature docs: 001-a")
        self.passes()
        self.upstream("src/theirs.ts", "merged\n")
        self.git("rebase", "-q", "main")

    def test_the_corrected_comment_after_a_rebase(self):
        self.corrected_and_rebased()
        self.passes()
        self.decide("`src/other.ts`: x")
        self.passes()
        self.change()
        self.stops("src/a.ts")

    def test_a_fix_after_the_verdict_is_seen_beside_a_corrected_comment_after_a_rebase(self):
        self.change("src/a.ts", "task\n", "[WIP] Task 001: a")
        self.verify()
        self.change()
        self.decide("`src/other.ts`: x")
        self.change("src/a.ts", "corrected\n", "[WIP] Feature docs: 001-a")
        self.stops("src/a.ts")
        self.upstream("src/theirs.ts", "merged\n")
        self.git("rebase", "-q", "main")
        self.stops("src/a.ts")

    def test_the_closing_after_the_review_is_not_compared(self):
        self.verify()
        self.change()
        self.passes("--again")

    def test_a_squashed_feature_is_not_compared(self):
        self.verify()
        self.squash()
        self.passes()
        self.change()
        self.assertIn("squash: ", self.passes())

    def test_a_squash_that_died_goes_on(self):
        self.verify()
        self.change()
        tip = self.git("rev-parse", "HEAD", repo=self.root)
        self.git("update-ref", "refs/forge/squash/spec/001-a", tip, repo=self.root)
        self.git("reset", "-q", "--soft", self.git("merge-base", "main", "HEAD", repo=self.root), repo=self.root)
        self.assertIn("workspace: interrupted", self.passes())

    def test_a_report_that_does_not_say_which_code_it_saw(self):
        self.verify(mark=False)
        self.change()
        self.untold("does not say which code it saw")

    def test_code_that_was_not_committed_when_it_was_verified(self):
        self.write("src/a.ts", "three\n")
        self.verify()
        self.passes()  # committed since, unchanged
        self.change("src/a.ts", "four\n")
        self.untold("src/a.ts", "not committed")
        self.change("src/[id].ts")  # was not among them: it has changed for certain
        self.assertRegex(self.stops("src/[id].ts"), r"(?m)^not compared: .*src/a\.ts")
        self.decide("src/a.ts, src/[id].ts: a text")
        self.passes()

    def test_a_stray_file_does_not_switch_the_comparison_off(self):
        self.write("stray one.ts", "x\n")
        self.mark()
        os.remove(os.path.join(self.code, "stray one.ts"))
        self.commit("[WIP] Verification: 001-a")
        self.passes()
        self.change()
        self.stops("src/a.ts")

    def test_more_uncommitted_files_than_the_line_names(self):
        for number in range(4):
            self.write(f"stray{number}.ts", "x\n")
        self.mark()
        for number in range(4):
            os.remove(os.path.join(self.code, f"stray{number}.ts"))
        self.commit("[WIP] Verification: 001-a")
        self.change()
        self.untold("not committed", "and 1 more")

    def test_a_commit_that_is_gone(self):
        self.verify()
        with open(os.path.join(self.root, REPORT), encoding="utf-8") as handle:
            text = handle.read()
        self.write(REPORT, text.replace("commit ", "commit 0000000", 1), self.root)
        self.change()
        self.untold("is not in this repository")

    def test_a_feature_without_a_report_and_a_light_task_are_not_compared(self):
        self.change()
        self.passes()
        self.verify()
        self.change(text="four\n")
        self.stops("src/a.ts")
        os.remove(os.path.join(self.root, WORK, "tasks", "001-a.md"))
        os.rmdir(os.path.join(self.root, WORK, "tasks"))
        self.write(f"{WORK}/light-plan.md", f"# a\n**Status**: Complete\n**Base**: {self.base}\n", self.root)
        self.commit("[WIP] Light: 001-a \u2014 page")
        self.passes()

    def test_a_rebase_and_a_merge_bring_nothing_of_the_feature(self):
        self.verify()
        self.upstream("src/theirs.ts", "merged\n")
        self.git("rebase", "-q", "main")
        self.passes()
        self.change()
        self.stops("src/a.ts")
        self.verify()
        self.upstream("src/theirs.ts", "again\n")
        self.git("merge", "-q", "--no-edit", "main")
        self.passes()

    def test_commits_on_a_remote_are_compared_too(self):
        self.verify()
        self.change()
        self.git("init", "-q", "--bare", os.path.join(self.tmp, "remote"), repo=self.tmp)
        self.git("remote", "add", "origin", os.path.join(self.tmp, "remote"), repo=self.root)
        self.git("push", "-q", "origin", "spec/001-a", repo=self.root)
        self.assertIn("workspace: pushed", self.stops("src/a.ts"))

    def test_the_users_decision_covers_the_files_it_names(self):
        self.verify()
        self.change()
        self.change("src/[id].ts")
        self.decide("`src/a.ts`: a text, \"go on\"; not src/[id].ts")
        self.stops("src/[id].ts")
        self.decide("`src/a.ts`, src/[id].ts: a text, \"go on\"")
        self.passes()
        self.change("src/theirs.ts")
        self.stops("src/theirs.ts")

    def test_a_decision_counts_whole_and_committed(self):
        self.verify()
        self.change()
        for text in ("src/a.ts", "src/a.ts:", "src/*: a text", "a text: src/a.ts"):
            self.decide(text)
            self.stops("src/a.ts")
        self.write(REPORT, self.git("show", f"HEAD:{REPORT}", repo=self.root).replace("a text: src/a.ts", "src/a.ts: a text") + "\n", self.root)
        self.stops("src/a.ts")
        self.commit("[WIP] Docs: 001-a \u2014 decision")
        self.passes()

    def test_another_reason_to_stop_comes_first(self):
        self.verify()
        self.change()
        self.write("notes.txt", "x\n", self.root)
        self.git("add", "notes.txt", repo=self.root)
        code, out = self.run_it("status")
        self.assertEqual((code, "staged changes" in out, SAYS in out), (1, True, False), out)

    def test_the_squash_itself_does_not_ask(self):
        """By then finalize has written the documents; its first phase asked."""
        self.verify()
        self.change()
        self.squash()


class VerifyCloseOfAChangeSpec(Verified):
    kind = "change"
    test_unchanged = VerifyClose.test_unchanged_code_passes
    test_changed = VerifyClose.test_changed_code_stops_with_its_files_the_command_and_the_way_out


class VerifyCloseInAWrapper(Verified):
    source = "app"
    test_unchanged = VerifyClose.test_unchanged_code_passes
    test_changed = VerifyClose.test_changed_code_stops_with_its_files_the_command_and_the_way_out
    test_documents = VerifyClose.test_documents_and_forges_records_stop_nothing
    test_squashed = VerifyClose.test_a_squashed_feature_is_not_compared
    test_rebase = VerifyClose.test_a_rebase_and_a_merge_bring_nothing_of_the_feature
    test_uncommitted = VerifyClose.test_code_that_was_not_committed_when_it_was_verified
    test_stray = VerifyClose.test_a_stray_file_does_not_switch_the_comparison_off
    test_decision = VerifyClose.test_the_users_decision_covers_the_files_it_names

    def test_code_of_the_workspace_is_not_the_product(self):
        self.verify()
        self.write("tool.py", "x\n", self.root)
        self.commit("[WIP] Fix: a")
        self.passes()

    def test_a_file_may_be_named_from_the_workspace(self):
        self.verify()
        self.change()
        self.decide("`app/src/a.ts`: a text")
        self.passes()

    def test_a_run_that_stopped_between_the_repositories_goes_on(self):
        self.verify()
        self.change()
        self.squash("workspace")
        self.assertIn("source: squash", self.passes())


if __name__ == "__main__":
    unittest.main()
