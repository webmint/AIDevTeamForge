#!/usr/bin/env python3
"""Tests for scripts/forge/comment-claims.py (stdlib unittest). Each test builds a throwaway git repository: a base
commit, then the change in the working tree. All code is invented.
"""
from __future__ import annotations

import importlib.util
import io
import os
import shutil
import subprocess
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
SCRIPT = os.path.join(REPO, "scripts", "forge", "comment-claims.py")
_spec = importlib.util.spec_from_file_location("comment_claims", SCRIPT)
cc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cc)

BASE_FILES = {
    "src/orders.ts": "export function loadOrders(id: string) {\n  const rows = fetchRows(id);\n  return rows;\n}\n",
    "src/view.ts": "// Shows the orders that loadOrders returns, newest first.\nexport const orderView = 1;\n",
    "src/local.ts": "// localHelper trims the input.\nexport function localHelper(x: string) {\n  return x.trim();\n}\n",
    "db/totals.sql": "CREATE VIEW order_totals AS SELECT 1 AS total;\n",
    "db/report.sql": ("CREATE FUNCTION order_report() RETURNS int LANGUAGE sql AS $$ SELECT 1 $$;\n"
                      "COMMENT ON FUNCTION order_report() IS 'Reads order_totals only.';\n"),
    "docs/orders.md": "# Orders\n\nThe list comes from `loadOrders`.\n\nThe totals come from `order_totals`.\n",
    "docs/other.md": "# Other\n\nThe totals come from `order_totals`.\n",
    "specs/001-x/plan.md": "loadOrders changes.\n",
}


class Case(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)
        self.root = os.path.join(self.tmp, "proj")
        os.makedirs(self.root)
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "t@example.invalid")
        self.git("config", "user.name", "t")
        for rel, text in BASE_FILES.items():
            self.write(rel, text)
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "base")

    def git(self, *args):
        subprocess.run(["git", "-C", self.root, *args], check=True, capture_output=True)

    def write(self, rel, text):
        path = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)

    def run_claims(self, base="HEAD"):
        out, err = io.StringIO(), io.StringIO()
        args = ["--base", base, "--profile", os.path.join(self.root, ".claude", "quality-profile.json")]
        with redirect_stdout(out), redirect_stderr(err):
            code = cc.main(args)
        lines = out.getvalue().splitlines()
        heads = [l.split(": names ")[0] for l in lines if ": names " in l and not l.startswith("    ")]
        return code, heads, lines, err.getvalue()


class Claims(Case):
    def test_blocks_naming_a_definition_changed_in_another_file(self):
        # a body-only edit of loadOrders, a new view body, and every touched file's blocks
        self.write("src/orders.ts", "export function loadOrders(id: string) {\n  const rows = fetchRows(id);\n"
                                    "  return rows.reverse();\n}\n")
        self.write("db/totals.sql", "CREATE OR REPLACE VIEW order_totals AS SELECT 2 AS total;\n")
        self.write("src/view.ts", BASE_FILES["src/view.ts"] + "export const other = 2;\n")
        self.write("src/local.ts", BASE_FILES["src/local.ts"].replace("trim()", "trim().toLowerCase()"))
        self.write("db/report.sql", BASE_FILES["db/report.sql"] + "-- end\n")
        self.write("docs/orders.md", BASE_FILES["docs/orders.md"] + "\nMore text.\n")
        self.write("specs/001-x/plan.md", "loadOrders and order_totals change.\n")
        code, heads, lines, _e = self.run_claims()
        self.assertEqual(code, 0)
        self.assertEqual(heads, ["db/report.sql:2", "docs/orders.md:3", "docs/orders.md:5", "src/view.ts:1"])
        self.assertIn("db/report.sql:2: names order_totals (db/totals.sql)", lines)
        self.assertIn("    Reads order_totals only.", lines)
        self.assertTrue(lines[-1].startswith("comment-claims: 4 blocks in 3 files; "))

    def test_untouched_files_and_unchanged_definitions_are_not_listed(self):
        self.write("src/view.ts", BASE_FILES["src/view.ts"].replace("newest", "latest"))  # names loadOrders, unchanged
        code, heads, lines, _e = self.run_claims()
        self.assertEqual(code, 0)
        self.assertEqual(heads, [])
        self.assertEqual(lines[-1], "comment-claims: 0 blocks in 0 files; 0 changed definitions")

    def test_untracked_files_count(self):
        self.write("src/new.ts", "// Wraps loadOrders.\nexport function newLoader() {\n  return 1;\n}\n")
        self.write("src/orders.ts", BASE_FILES["src/orders.ts"].replace("rows;", "rows.slice(0);"))
        code, heads, _lines, _e = self.run_claims()
        self.assertEqual(heads, ["src/new.ts:1"])

    def test_head_reads_a_commit_range_not_the_working_tree(self):
        self.git("checkout", "-q", "-b", "pr")
        self.write("db/totals.sql", "CREATE OR REPLACE VIEW order_totals AS SELECT 3 AS total;\n")
        self.write("db/report.sql", BASE_FILES["db/report.sql"] + "-- end\n")
        self.git("commit", "-q", "-am", "pr")
        self.git("checkout", "-q", "main")
        self.write("src/view.ts", "// Wraps loadOrders.\nexport const orderView = 1;\n")  # working tree, ignored
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cc.main(["--base", "main", "--head", "pr", "--profile", os.path.join(self.root, ".claude", "q.json")])
        self.assertEqual(code, 0)
        heads = [l.split(": names ")[0] for l in out.getvalue().splitlines() if ": names " in l]
        self.assertEqual(heads, ["db/report.sql:2"])

    def test_the_same_text_in_a_migration_is_listed_once(self):
        self.write("db/totals.sql", "CREATE OR REPLACE VIEW order_totals AS SELECT 2 AS total;\n")
        self.write("db/migrations/002_report.sql", BASE_FILES["db/report.sql"])
        self.write("db/report.sql", BASE_FILES["db/report.sql"] + "-- end\n")
        code, heads, lines, _e = self.run_claims()
        self.assertEqual(heads, ["db/report.sql:2"])
        self.assertIn("db/report.sql:2: names order_totals (db/totals.sql); same text also in "
                      "db/migrations/002_report.sql:2", lines)

    def test_bad_base_is_a_usage_error(self):
        code, _h, _l, err = self.run_claims(base="no-such-rev")
        self.assertEqual(code, 2)
        self.assertIn("not a revision", err)


class Units(unittest.TestCase):
    def test_definition_names(self):
        self.assertEqual(cc.definition_names('CREATE OR REPLACE FUNCTION "private"."order_paid"(uuid)'), {"order_paid"})
        self.assertEqual(cc.definition_names("export const orderRows = [];"), {"orderRows"})
        self.assertEqual(cc.definition_names("def load_rows(x):"), {"load_rows"})
        self.assertEqual(cc.definition_names("const rows = 1;"), set())  # not identifier-like
        for line in ("func parseThing(a int) error {", "func (s *Store) parseThing(a int) {", "pub fn parseThing(x: i32) {",
                     "public static Map<String, Integer> parseThing(int a) {", "private suspend fun parseThing(a: Int) {",
                     "var parseThing = 1", "struct parseThing {"):
            self.assertEqual(cc.definition_names(line), {"parseThing"}, line)
        self.assertEqual(cc.definition_names("return parseThing(a, b);"), set())
        self.assertEqual(cc.definition_names("-- CREATE VIEW old_view AS"), set())
        self.assertEqual(cc.definition_names("COMMENT ON VIEW v IS 'the type order_rows'"), set())


if __name__ == "__main__":
    unittest.main()
