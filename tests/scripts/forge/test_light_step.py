"""Tests for scripts/forge/light-step.py (stdlib unittest; Python 3.9+).

Run: python3 tests/scripts/forge/test_light_step.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
PAGE = """# a
**Status**: Approved by user (2026-01-01)
**Base**: {base} (start)
**Not mine**: {mine}

## Files
### Step 1: orders can be read
- src/orders.ts (changed) — x
- `src/new/` (new) — x
### Step 2: they are shown
- web/**/*.vue (changed) — 3 places

## Departures
{departures}
"""


class LightStep(unittest.TestCase):
    def setUp(self):
        self.root = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        self.code = self.root
        self.start(self.root)

    def start(self, repo):
        self.git(repo, "init", "-q")
        for rel in ("src/orders.ts", "src/other.ts", "web/a/b.vue"):
            self.write(rel, "one\n", repo)
        self.git(repo, "add", "-A")
        self.git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x")
        self.base = self.git(repo, "rev-parse", "--short", "HEAD").strip()

    def git(self, repo, *args):
        return subprocess.run(["git", "-C", repo, *args], check=True, capture_output=True, text=True).stdout

    def write(self, rel, text, root=None):
        path = os.path.join(root or self.root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)

    def run_it(self, *args, mine="none", departures="none", base=None):
        self.write("specs/001-a/light-plan.md", PAGE.format(base=base or self.base, mine=mine, departures=departures))
        os.makedirs(os.path.join(self.root, ".claude"), exist_ok=True)
        return subprocess.run([sys.executable, os.path.join(REPO, "scripts", "forge", "light-step.py"), *args, "--project", self.root],
                              capture_output=True, text=True)

    def check(self, **page):
        done = self.run_it("check", "specs/001-a", **page)
        return done.returncode, [line.split(": ", 1)[1] for line in done.stdout.splitlines() if line.startswith("outside")]

    def test_files_folders_and_patterns_of_the_plan_are_inside(self):
        for rel in ("src/orders.ts", "src/new/deep/a.ts", "web/a/b.vue", "web/top.vue", "docs/a.md", ".claude/x.md", "scripts/forge/x.py"):
            self.write(rel, "one\ntwo\n")
        self.assertEqual(self.check(), (0, []))
        self.assertIn("planned: 3 files, changed: 4 files (4 product files), 6 added lines", self.run_it("check", "specs/001-a").stdout)

    def test_product_files_are_counted_as_the_scale_does(self):
        for rel in ("src/orders.ts", "src/new/a.test.ts", "src/new/README.md", "src/new/migrations/1.sql", "src/new/scripts/x.ts"):
            self.write(rel, "two\n")
        self.assertIn("changed: 5 files (1 product files)", self.run_it("check", "specs/001-a").stdout)

    def test_a_file_outside_is_named_committed_or_not(self):
        self.write("src/other.ts", "two\n")
        self.git(self.root, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qam", "y")
        self.write("src/newer.ts", "x\n")
        self.assertEqual(self.check(), (1, ["src/newer.ts", "src/other.ts"]))

    def test_the_users_files_and_explained_ones_are_not_named(self):
        self.write("src/other.ts", "two\n")
        self.write("src/newer.ts", "x\n")
        self.assertEqual(self.check(mine="src/other.ts", departures="- `src/newer.ts`: the reader needs it."), (0, []))
        self.assertEqual(self.check(departures="- src/newer.ts.bak was dropped")[1], ["src/newer.ts", "src/other.ts"])

    def test_in_a_wrapper_project_the_source_repository_is_compared(self):
        source = os.path.join(self.root, "app")
        os.makedirs(source)
        self.start(source)
        self.write(".claude/project-config.json", json.dumps({"SOURCE_ROOT": "app"}))
        self.write("src/orders.ts", "two\n", source)
        self.write("src/other.ts", "two\n", source)
        self.assertEqual(self.check(), (1, ["src/other.ts"]))
        self.assertEqual(self.check(departures="- app/src/other.ts: needed"), (0, []))

    def test_a_path_with_brackets_and_two_files_in_one_line_can_be_explained(self):
        for rel in ("app/(shop)/[id]/page.tsx", "src/x.ts", "src/y.ts"):
            self.write(rel, "x\n")
        self.assertEqual(self.check(departures="- app/(shop)/[id]/page.tsx: needed\n- `src/x.ts` and (src/y.ts), both for the reader"), (0, []))

    def test_a_files_heading_in_the_ticket_is_not_the_plan(self):
        self.write("src/orders.ts", "two\n")
        page = PAGE
        try:
            globals()["PAGE"] = page.replace("## Files", "## Ticket\nwords\n\n## Files\n- src/theirs.ts\n\n## Files", 1)
            self.assertEqual(self.check(), (0, []))
        finally:
            globals()["PAGE"] = page

    def test_a_changed_file_beside_a_project_in_a_larger_repository_is_named(self):
        project = os.path.join(self.root, "app")
        self.write("app/src/orders.ts", "x\n")
        self.write("app/.claude/x", "x")
        self.write("app/specs/001-a/light-plan.md", PAGE.format(base=self.base, mine="none", departures="none"))
        self.write("src/other.ts", "two\n")
        done = subprocess.run([sys.executable, os.path.join(REPO, "scripts", "forge", "light-step.py"), "check", "specs/001-a", "--project", project], capture_output=True, text=True)
        self.assertEqual((done.returncode, [line for line in done.stdout.splitlines() if line.startswith("outside")]), (1, ["outside the plan: ../src/other.ts"]), done.stderr)
        for mine in ("../src/other.ts", "`src/other.ts`", "../src/", '"../src/"'):  # from the project, or as git names it
            self.write("app/specs/001-a/light-plan.md", PAGE.format(base=self.base, mine=mine, departures="none"))
            done = subprocess.run([sys.executable, os.path.join(REPO, "scripts", "forge", "light-step.py"), "check", "specs/001-a", "--project", project], capture_output=True, text=True)
            self.assertNotIn("outside", done.stdout, mine)

    def test_bad_input_is_said(self):
        done = self.run_it("check", "specs/001-a", base="nothing")
        self.assertEqual((done.returncode, "**Base**" in done.stderr), (2, True))
        self.assertEqual(self.run_it("rules", "specs/001-a", "7").returncode, 2)

    def test_the_rules_are_those_of_the_step_and_every_shared_part(self):
        os.makedirs(os.path.join(self.root, ".claude", "commands"))
        for name in ("_test-rules.md", "_implement-pipeline.md", "_plan-checks.md", "_source-repo.md"):
            shutil.copy(os.path.join(REPO, ".claude", "commands", name), os.path.join(self.root, ".claude", "commands"))
        self.write("scripts/forge/rules-for.py", "import sys\nfiles = sys.argv[3:]\nprint('RULES FOR', *files)\nprint('## 2 General')\n"
                   "if files == ['web/**/*.vue']:\n    print('## 3 Left out of the larger list for size')\n")
        done = self.run_it("rules", "specs/001-a", "2")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertRegex(done.stdout, r"^\.claude/\.gate-logs/001-a-rules-2\.md: .*; read it to its end\n$")
        self.assertRegex(self.run_it("rules", "specs/001-a", "1").stdout, r"; held by the whole plan's rules\n$")
        with open(os.path.join(self.root, ".claude", ".gate-logs", "001-a-rules-2.md"), encoding="utf-8") as handle:
            rules = handle.read()
        self.assertIn("RULES FOR web/**/*.vue\n", rules)
        for sign in ("# Test Rules: What a Test Must Prove", "## Implementer Rules", "11. Add no option", "## Existing types"):
            self.assertIn(sign, rules)
        self.assertNotIn("## Reuse Section", rules)
        self.run_it("rules", "specs/001-a")
        with open(os.path.join(self.root, ".claude", ".gate-logs", "001-a-rules.md"), encoding="utf-8") as handle:
            self.assertIn("RULES FOR src/orders.ts src/new/ web/**/*.vue\n", handle.read())


if __name__ == "__main__":
    unittest.main()
