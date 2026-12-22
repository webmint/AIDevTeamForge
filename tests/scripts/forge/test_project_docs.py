#!/usr/bin/env python3
"""Tests for scripts/forge/project-docs.py (stdlib unittest; Python 3.9+). Each test builds a throwaway git repository
with one document and its source. All code and names are invented.
"""
from __future__ import annotations

import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
SCRIPT = os.path.join(REPO, "scripts", "forge", "project-docs.py")
_spec = importlib.util.spec_from_file_location("project_docs", SCRIPT)
pd = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pd)

DOC = "docs/features/auth.md"
HEADER = ("# Sign-in\n\n**Covers**: sign-in and session refresh\n**Sources**: `src/auth/`\n"
          "**Entry points**: `login` (`src/auth/service.ts`)\n")
BODY = "".join(f"\n## {title}\n\nNone found.\n" for title in pd.SECTIONS)


class Case(unittest.TestCase):
    prefix = ""  # the source root of a wrapper project, with a trailing slash

    def setUp(self):
        self.root = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        self.init(self.root)
        self.write(self.prefix + "src/auth/service.ts", "export function login(name: string) {\n  return name;\n}\n")
        self.write(self.prefix + "src/cart/cart.ts", "export const cart = 1;\n")
        self.write(DOC, HEADER.replace("src/", self.prefix + "src/") + BODY)
        self.commit("base")

    def init(self, repo):
        os.makedirs(repo, exist_ok=True)
        self.git("init", "-q", "-b", "main", repo=repo)
        self.git("config", "user.email", "t@example.invalid", repo=repo)
        self.git("config", "user.name", "t", repo=repo)

    def git(self, *args, repo=None):
        subprocess.run(["git", "-C", repo or self.root, *args], check=True, capture_output=True)

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", "-m", message)

    def write(self, rel, text):
        path = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)

    def text(self, rel=DOC):
        with open(os.path.join(self.root, rel), encoding="utf-8", newline="") as handle:
            return handle.read()

    def run_docs(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = pd.main([*args, "--root", self.root])
        return code, out.getvalue(), err.getvalue()

    def stamped(self):
        code, out, _ = self.run_docs("stamp", DOC)
        self.assertEqual(code, 0, out)
        self.commit("docs")

    def assert_problem(self, text, expected):
        self.write(DOC, text)
        code, out, _ = self.run_docs("check")
        self.assertEqual(code, 1, out)
        self.assertIn(expected, out)


class Structure(Case):
    def test_the_command_part_shows_the_structure_the_script_checks(self):
        with open(os.path.join(REPO, pd.STRUCTURE), encoding="utf-8") as handle:
            part = handle.read()
        example = part.split("```markdown\n", 1)[1].split("```", 1)[0]
        self.assertEqual(tuple(re.findall(r"^\*\*([^*]+)\*\*:", example, re.M)), pd.FIELDS)
        self.assertEqual(tuple(re.findall(r"^## (.+)$", example, re.M)), pd.SECTIONS)
        table = tuple(row for row in re.findall(r"^\| ([A-Z][a-z ]+) \|", part, re.M) if row != "Section")
        self.assertEqual(table, pd.SECTIONS)
        self.assertIn(f"`{pd.EMPTY_SECTION}`", part)

    def test_a_document_in_the_structure_has_no_problem(self):
        code, out, _ = self.run_docs("check")
        self.assertEqual(code, 0, out)
        self.assertIn("1 documents, 0 problems, 1 stale, 0 free form", out)

    def test_header_problems(self):
        good = self.text()
        self.assert_problem(good.replace("**Covers**: sign-in and session refresh\n", ""), "**Covers** is missing or not")
        self.assert_problem(good.replace("**Sources**: `src/auth/`\n", ""), "**Sources** is missing or not filled in")
        self.assert_problem(good.replace("sign-in and session refresh", "[one sentence]"), "**Covers** is missing or not")
        self.assert_problem(good.replace("`src/auth/`", "src/auth/"), "names no path in backticks")
        self.assert_problem(good.replace("`src/auth/`", "`src/gone/`"), "source not found: src/gone/")
        self.assert_problem(good.replace("`src/auth/`", "`.`"), "source is the whole source root")

    def test_section_problems(self):
        good = self.text()
        self.assert_problem(good.replace("## Rules\n\nNone found.\n", ""), "section missing: Rules")
        self.assert_problem(good.replace("## Rules\n\nNone found.", "## Rules\n"), "section Rules is empty")
        swapped = good.replace("## Rules", "## X").replace("## Flow", "## Rules").replace("## X", "## Flow")
        self.assert_problem(swapped, "out of order")
        self.assert_problem(good.replace("## Behaviour", "## History\n\nx\n\n## Behaviour"), "out of order")

    def test_own_sections_after_the_seven_are_allowed(self):
        self.write(DOC, self.text() + "\n## Canonical sources\n\n| a |\n")
        self.assertEqual(self.run_docs("check")[0], 0)


class Claims(Case):
    def with_line(self, line):
        self.write(DOC, HEADER + BODY.replace("None found.", line, 1))
        return self.run_docs("check")

    def test_wrong_claims(self):
        for line, expected in (("See `src/auth/old.ts`.", "path not found: src/auth/old.ts"),
                               ("See `src/auth/service.ts:9`.", "no such line: src/auth/service.ts:9 (3 lines)"),
                               ("`logout` (`src/auth/service.ts`) ends it.", "symbol logout is not in src/auth/service.ts"),
                               ("`Auth.logout(id)` (`src/auth/service.ts:1`)", "symbol logout is not in"),
                               ("See [cart](cart.md#rules).", "link to a missing file: cart.md")):
            code, out, _ = self.with_line(line)
            self.assertEqual(code, 1, line)
            self.assertIn(f"{DOC}:9: {expected}", out)

    def test_right_claims_and_things_that_are_not_paths(self):
        self.write(".gitignore", "dist/\n")
        for line in ("`login(name)` (`src/auth/service.ts:1-3`) returns the name.",
                     "`POST /sessions/list` (`src/auth/service.ts`), `application/json`, `/api/a.json`, `@scope/pkg/x.js`",
                     "Build output: `dist/app.js`. Globs: `src/**/*.ts`. [site](https://example.invalid/a.html)",
                     "```\n`src/gone.ts`\n```", "[this one](auth.md)"):
            code, out, _ = self.with_line(line)
            self.assertEqual(code, 0, f"{line}: {out}")


class Stamp(Case):
    def test_stamp_then_a_source_change_makes_it_stale(self):
        self.stamped()
        self.assertRegex(self.text(), r"\*\*Checked\*\*: \d{4}-\d\d-\d\d, sources [0-9a-f]{12}\n\n## Behaviour")
        self.assertIn("0 stale", self.run_docs("check")[1])
        self.assertIn("unchanged", self.run_docs("stamp", DOC)[1])
        self.write("src/cart/cart.ts", "export const cart = 2;\n")
        self.assertIn("0 stale", self.run_docs("check")[1])
        self.write("src/auth/service.ts", self.text("src/auth/service.ts") + "// more\n")
        self.write("src/auth/new.ts", "x\n")
        code, out, _ = self.run_docs("check")
        self.assertEqual(code, 0)
        self.assertIn(f"{DOC}: stale: src/auth/new.ts, src/auth/service.ts\n", out)
        self.assertRegex(self.run_docs("index")[1], r"\| stale\n")
        self.stamped()
        self.assertEqual(self.text().count("**Checked**"), 1)
        self.assertIn("0 stale", self.run_docs("check")[1])

    def test_the_stamp_survives_a_squash(self):
        base = subprocess.run(["git", "-C", self.root, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
        self.write("src/auth/service.ts", self.text("src/auth/service.ts") + "// feature\n")
        self.commit("wip")
        self.stamped()
        self.git("reset", "--soft", base)
        self.commit("squashed")
        self.assertIn("0 stale", self.run_docs("check")[1])
        self.git("rm", "-q", "src/auth/service.ts")
        self.write("src/auth/other.ts", "x\n")
        self.commit("later")
        self.assertIn(f"{DOC}: stale: src/auth/other.ts, src/auth/service.ts\n", self.run_docs("check")[1])

    def test_a_document_with_a_problem_is_not_stamped(self):
        self.write(DOC, self.text().replace("## Rules", "## Laws"))
        code, out, _ = self.run_docs("stamp", DOC)
        self.assertEqual(code, 1)
        self.assertIn("section missing: Rules", out)
        self.assertNotIn("**Checked**", self.text())

    def test_line_ends_are_kept(self):
        self.write(DOC, self.text().replace("\n", "\r\n"))
        self.stamped()
        self.assertEqual(self.text().count("\n"), self.text().count("\r\n"))
        self.assertIn("0 problems, 0 stale", self.run_docs("check")[1])

    def test_usage_and_missing_document(self):
        self.assertEqual(self.run_docs("check", "docs/features/none.md")[0], 2)
        for args in (("stamp",), ("index", DOC), ("check", "--for", "src")):
            with self.assertRaises(SystemExit) as caught:
                self.run_docs(*args)
            self.assertEqual(caught.exception.code, 2)


class Index(Case):
    def test_index_lists_the_header(self):
        self.stamped()
        self.assertEqual(self.run_docs("index")[1],
                         f"{DOC} | sign-in and session refresh | sources: src/auth/ | "
                         "entry points: login (src/auth/service.ts)\n")

    def test_for_paths(self):
        out = self.run_docs("index", "--for", "src/auth/service.ts", "src/cart/cart.ts")[1]
        self.assertTrue(out.startswith(DOC), out)
        self.assertTrue(out.endswith("no document: src/cart/cart.ts\n"), out)
        self.assertTrue(self.run_docs("index", "--for", "src/auth/deleted.ts")[1].startswith(DOC))
        self.assertTrue(self.run_docs("index", "--for", "src")[1].startswith(DOC))
        self.assertEqual(self.run_docs("index", "--for", "src/authority.ts")[1], "no document: src/authority.ts\n")

    def test_free_form_documents_still_work(self):
        old = "# Cart\n\n## Overview\nKeeps the lines of an order.\n\nSee `totals.ts` and `gone/x.ts`.\n"
        self.write("docs/features/cart.md", old)
        self.write("docs/overview.md", "# Shop\n\nTODO: populate after /frg:constitute\n")
        line = "docs/features/cart.md | Cart: Keeps the lines of an order. | free form\n"
        self.assertIn(line, self.run_docs("index")[1])
        self.assertEqual(self.run_docs("index", "--for", "src/cart/cart.ts")[1], line)
        self.assertEqual(self.run_docs("index", "--for", "src/shared/totals.ts")[1], line)
        code, out, _ = self.run_docs("check", "docs/features/cart.md")
        self.assertEqual((code, out.splitlines()[0]), (0, "docs/features/cart.md: free form"))
        self.assertEqual(self.run_docs("stamp", "docs/features/cart.md")[0], 1)
        self.assertEqual(self.text("docs/features/cart.md"), old)

    def test_a_placeholder_of_the_wizard_is_no_document_in_free_form(self):
        self.write("docs/overview.md", "# Shop\n\nTODO: populate after /frg:constitute\n")
        self.write("docs/guides/deploy.md", "# Deploy\n" + "A step.\n" * 20 + "TODO: populate the last step\n")
        out = self.run_docs("check")[1].splitlines()
        self.assertIn("docs/overview.md: stub, not written yet", out)
        self.assertIn("docs/guides/deploy.md: free form", out)

    def test_a_document_of_an_older_forge_is_told_from_a_hand_written_one(self):
        self.write("docs/features/cart.md", "# Cart\n\n## Overview\nLines.\n\n## Key Components\n\n## Business Rules\n")
        self.write("docs/guides/deploy.md", "# Deploy\n\n## Overview\nAsk the team first.\n\n## Contacts\n")
        out = self.run_docs("check")[1].splitlines()
        self.assertIn("docs/features/cart.md: free form, by an older Forge", out)
        self.assertIn("docs/guides/deploy.md: free form", out)

    def test_the_projects_other_documents(self):
        self.write("docs/notes/cart.md", "# Mine\n\nWhy `totals.ts` rounds.\n")
        self.write("docs/log.md", "# Log\n")
        out = self.run_docs("index")[1]
        self.assertTrue(out.endswith("and 2 of the project's own documents elsewhere under docs/, not listed: search "
                                     "their text\n"), out)
        self.assertEqual(self.run_docs("index", "--for", "src/cart/totals.ts")[1],
                         "no document: src/cart/totals.ts\n"
                         "docs/notes/cart.md | Mine: Why `totals.ts` rounds. | the project's own\n")
        self.assertIn("1 documents", self.run_docs("check")[1])

    def test_no_documents(self):
        self.git("rm", "-qr", "docs")
        self.assertEqual(self.run_docs("index"), (0, "project-docs: no documents under docs/\n", ""))


class Wrapper(Case):
    """The source is a repository of its own, which the workspace repository ignores."""
    prefix = "app/"

    def setUp(self):
        super().setUp()
        self.write(".gitignore", "app/\n")
        self.git("rm", "-rq", "--cached", "app")
        self.write(".claude/project-config.json", json.dumps({"SOURCE_ROOT": "app"}))
        self.init(os.path.join(self.root, "app"))
        self.commit_source("source")
        self.stamped()

    def commit_source(self, message):
        self.git("add", "-A", repo=os.path.join(self.root, "app"))
        self.git("commit", "-q", "-m", message, repo=os.path.join(self.root, "app"))

    def test_stale_in_the_source_repository(self):
        self.assertIn("0 problems, 0 stale", self.run_docs("check")[1])
        self.write("app/src/auth/service.ts", "export function login() {}\n")
        self.assertIn(f"{DOC}: stale: app/src/auth/service.ts\n", self.run_docs("check")[1])

    def test_paths_may_be_relative_to_the_source_root(self):
        self.assertTrue(self.run_docs("index", "--for", "src/auth/service.ts")[1].startswith(DOC))
        self.assertTrue(self.run_docs("index", "--for", "src/auth/deleted.ts")[1].startswith(DOC))
        self.write(DOC, self.text().replace("## Rules\n\nNone found.", "## Rules\n\nSee `src/cart/cart.ts:1`."))
        self.assertEqual(self.run_docs("check")[0], 0)
        self.assert_problem(self.text().replace("`app/src/auth/`", "`app/`"), "source is the whole source root")


class LayoutTests(Case):
    """`DOCS_LAYOUT` puts the documents where the project wants them."""

    def places(self, layout):
        self.write(".claude/project-config.json", json.dumps({"DOCS_LAYOUT": layout}))
        return pd.Project(self.root)

    def test_a_kind_may_live_elsewhere_and_the_others_stay(self):
        project = self.places({"features": "docs/packages/<package>/<area>.md"})
        self.assertEqual(project.layout()["features"], "docs/packages/<package>/<area>.md")
        self.assertEqual(project.layout()["guides"], "docs/guides/<topic>.md")
        self.write("docs/packages/core/auth.md", "# Auth\n")
        self.write("docs/features/old.md", "# Old\n")
        self.assertEqual([doc.path for doc in project.documents()], ["docs/packages/core/auth.md"])
        self.assertIn("docs/features/old.md", [doc.path for doc in project.others()])

    def test_an_unusable_layout_is_an_error(self):
        for layout in ([], {"feature": "docs/x/<a>.md"}, {"features": "wiki/<a>.md"}, {"features": "docs/../<a>.md"}, {"features": "docs/<a>"}):
            with self.assertRaises(pd.DocsError):
                self.places(layout).places()


if __name__ == "__main__":
    unittest.main()
