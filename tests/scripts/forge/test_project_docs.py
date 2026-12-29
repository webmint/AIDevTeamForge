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
import sys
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


class RuleSources(Case):
    """The file that decides a rule is one of the document's sources."""

    def with_rules(self, *lines, sources="`src/auth/`"):
        text = (HEADER + BODY).replace("## Rules\n\nNone found.", "## Rules\n\n" + "\n".join(lines))
        self.write(DOC, text.replace("`src/auth/`", sources, 1))

    def test_check_tells_and_stamp_refuses_until_the_file_is_a_source(self):
        rule = "- A cart holds one kind of thing — `cart` (`src/cart/cart.ts`)"
        self.with_rules(rule, rule)
        line = f"{DOC}:17: no source: src/cart/cart.ts decides a rule; add it to **Sources**\n"
        code, out, _ = self.run_docs("check")
        self.assertEqual((code, out.count("no source:")), (0, 1), "an older document stays valid")
        self.assertIn(line, out)
        self.assertIn(" 0 problems", out)
        code, out, _ = self.run_docs("stamp", DOC)
        self.assertEqual(code, 1)
        self.assertIn(line, out)
        self.assertNotIn("**Checked**", self.text())
        self.with_rules(rule, sources="`src/auth/`, `src/cart/cart.ts`")
        self.assertEqual(self.run_docs("stamp", DOC)[:2], (0, f"{DOC}: checked\n"))

    def test_what_decides_no_rule_is_no_source(self):
        self.with_rules("- A name is trimmed — `login` (`src/auth/service.ts`)", "- A rule without a place",
                        "- `src/auth/` never imports `src/cart/cart.ts`", "- Money: [cart](cart.md)")
        self.write("docs/features/cart.md", "# Cart\n")
        self.assertEqual(self.run_docs("stamp", DOC)[0], 0)
        for place in ("`src/cart/cart.ts:1`", "`cart` (`cart.ts`)"):
            self.with_rules("- A limit — " + place)
            self.assertIn("no source: " + place.split("`")[-2].split(":")[0], self.run_docs("check")[1])
        self.with_rules("- A name is trimmed — `login` (`service.ts`), `gone` (`gone.ts`)")
        self.assertNotIn("no source", self.run_docs("check")[1])

    def test_only_the_places_after_the_dash_decide(self):
        self.write("src/cart/tax.ts", "export const tax = 1;\n")
        login, cart, tax = "`login` (`src/auth/service.ts`)", "`cart` (`src/cart/cart.ts`)", "`tax` (`src/cart/tax.ts`)"
        for rule, missing in ((f"A name is made by {login}, never by {cart}", []), (f"Unlike {cart} it trims — {login}", []),
                              (f"No order after sign-out: {cart}", ["cart"]), (f"A limit. {login}, {cart}.", ["cart"]),
                              (f"One kind — {cart} and {tax}", ["cart", "tax"]), (f"See {login} — not in {cart}", []),
                              ("One kind — `cart` (`src/cart/cart.ts`, `src/cart/tax.ts:1`)", ["cart", "tax"]),
                              ("One kind — `login` (`src/auth/service.ts`), `cart` in `src/cart/cart.ts`", ["cart"]),
                              ("| One kind | `cart` (`cart.ts`) |", ["cart"]), ("Kinds are `a`, `b` — `src/cart/`", [])):
            self.with_rules("- " + rule)
            out = self.run_docs("check")[1]
            self.assertEqual(re.findall(r"no source: (?:src/cart/)?(\w+)\.ts", out), missing, rule)

    def test_a_directory_a_rule_forbids_may_be_unread(self):
        self.with_rules("- Sign-in never imports `src/cart/` — `login` (`src/auth/service.ts`)")
        self.write(DOC, self.text().replace("## Not here\n\nNone found.", "## Not here\n\n- Not read: `src/cart/`"))
        self.assertEqual(self.run_docs("stamp", DOC)[0], 0)

    def test_what_a_rule_names_is_not_called_unread(self):
        self.with_rules("- A name is trimmed — `login` (`src/auth/service.ts`)")
        ruled = self.text()
        self.write(DOC, ruled.replace("## Not here\n\nNone found.", "## Not here\n\n- Not read: `other`, `login` beyond its comment"))
        code, out, _ = self.run_docs("check")
        self.assertEqual((code, out.count("rule not read: login is not read, but the rule in line 17 names it")), (0, 1), out)
        self.assertEqual(self.run_docs("stamp", DOC)[0], 1)
        self.write(DOC, ruled.replace("## Not here\n\nNone found.", "## Not here\n\n- Not read: `other`\n- No lockout: `login` never counts"))
        self.assertEqual(self.run_docs("stamp", DOC)[0], 0)

    def test_other_sections_and_the_architecture_may_name_any_file(self):
        rule = "`cart` (`src/cart/cart.ts`)"
        self.write(DOC, self.text().replace("## Flow\n\nNone found.", f"## Flow\n\n{rule}"))
        self.write("docs/architecture.md", HEADER + BODY.replace("## Rules\n\nNone found.", f"## Rules\n\n{rule}"))
        self.assertNotIn("no source", self.run_docs("check")[1])


class RulesCase(Case):
    PLACE = " \u2014 `login` (`src/auth/service.ts`)"
    SPEC = "specs/001-x/light-plan.md"

    def rules(self, *lines, doc=DOC):
        header = HEADER if doc == DOC else HEADER.replace("src/auth/", "src/cart/").replace("service.ts", "cart.ts").replace("`login`", "`cart`")
        self.write(doc, (header + BODY).replace("## Rules\n\nNone found.", "## Rules\n\n" + "\n".join(lines or ["None found."])))


class ConfirmedRules(RulesCase):
    """The mark `[confirmed]`: where it may stand, and the comparison with the text the user approved."""

    def agreed(self, *entries):
        self.write(self.SPEC, "# T\n\n## Acceptance criteria\n- AC-1 x\n\n## Business Rules\n" + "\n".join(entries) + "\n\n## Choices\n- none\n")

    def asked(self, *args):
        return self.run_docs("rules", "specs/001-x", *args)

    def test_the_mark_stands_only_before_a_rule_of_an_area(self):
        self.rules("- [confirmed] A name has a letter" + self.PLACE)
        self.assertEqual(self.run_docs("check")[0], 0)
        for line in ("- A name has a letter [confirmed]", "- **[confirmed]** A name has a letter", "- [Confirmed] A name has a letter", "[confirmed] A name"):
            self.rules(line)
            code, out, _ = self.run_docs("check")
            self.assertEqual(code, 1, line)
            self.assertIn(f"{DOC}:17: the mark stands only", out)
        self.rules()
        self.write(DOC, self.text().replace("## Pitfalls\n\nNone found.", "## Pitfalls\n\n- [confirmed] x, `[confirmed]`"))
        self.assertIn("the mark stands only", self.run_docs("check")[1])

    def test_a_confirmed_rule_that_stands_twice_is_named(self):
        self.rules("- [confirmed] A name has a letter" + self.PLACE)
        self.rules("- A name has a letter", doc="docs/features/cart.md")
        self.write("constitution.md", "## 5. Domain\n\n- **A name** has a letter. [convention]\n")
        code, out, _ = self.run_docs("check")
        self.assertEqual(code, 0, "information")
        self.assertIn(f"{DOC}:17: rule twice: also in constitution.md:3, docs/features/cart.md:17", out)

    def test_the_entries_are_shown_with_what_needs_a_question(self):
        self.rules("- [confirmed] A name has a letter" + self.PLACE, "- A name is trimmed" + self.PLACE)
        self.agreed(f"- change, `{DOC}`", "  - today: A name has a letter", "  - new: A name has two letters",
                    f"- drop, `{DOC}`", "  - today: A name is trimmed", "- add, `docs/features/cart.md`", "  - new: A cart holds one kind")
        code, out, _ = self.asked()
        self.assertEqual(code, 0, out)
        self.assertIn(f"change, {DOC}: confirmed before, so it needs a question of its own", out)
        self.assertIn(f"drop, {DOC}: read from the code, not confirmed", out)
        self.assertIn("add, docs/features/cart.md: a new document", out)

    def test_none_and_what_cannot_be_right(self):
        self.agreed("none")
        self.assertEqual(self.asked()[:2], (0, "project-docs: no business rule is added, changed or ended\n"))
        self.rules("- A name is trimmed" + self.PLACE)
        self.write("docs/features/free.md", "# Free\n\nText.\n")
        for entry, said in ((["- change, `%s`" % DOC, "  - today: A name is cut", "  - new: x"], "no rule there has these words"),
                            (["- add, `docs/features/free.md`", "  - new: x y"], "in free form"),
                            (["- add, `docs/architecture.md`", "  - new: x y"], "gives no rules of an area"),
                            (["- add, `%s`" % DOC], "no line `new:`"), (["- A name is short"], "cannot read")):
            self.agreed(*entry)
            code, out, _ = self.asked()
            self.assertEqual((code, said in out), (1, True), out)
        self.write(self.SPEC, "# T\n")
        self.assertIn("no section Business Rules", self.asked()[1])
        self.assertEqual(self.asked("--base", "HEAD")[0], 0, "a page from before the section")

    def test_a_rule_that_still_stands_in_the_constitution(self):
        self.write("constitution.md", "## 5. Domain Rules\n\n- **BR-1**: A name has a letter. [convention]\n")
        self.agreed("- change, `constitution.md`", "  - today: A name has a letter.", "  - new: A name has two letters.")
        self.commit("spec")
        code, out, _ = self.asked()
        self.assertEqual(code, 0, out)
        self.assertIn("change, constitution.md: confirmed before", out)
        self.assertEqual(self.asked("--base", "HEAD")[0], 1)
        self.write("constitution.md", "## 5. Domain Rules\n\n- **BR-1**: A name has two letters. [convention]\n")
        self.assertEqual(self.asked("--base", "HEAD")[0], 0)

    def built(self, *lines):
        """The close: base has two rules, the change and a new one are agreed, then the document holds `lines`."""
        self.rules("- [confirmed] A name has a letter" + self.PLACE, "- [confirmed] A name is kept" + self.PLACE)
        self.commit("base of the work")
        self.agreed(f"- change, `{DOC}`", "  - today: A name has a letter", "  - new: A name has two letters", f"- add, `{DOC}`", "  - new: A name is `unique`.")
        self.commit("[WIP] plan")
        self.rules(*lines)
        return self.asked("--base", "HEAD~1")

    def test_the_document_holds_exactly_what_was_approved(self):
        kept, new, two = (f"- [confirmed] {words}{self.PLACE}" for words in ("A name is kept", "A name is unique", "A name has two letters"))
        code, out, _ = self.built(new, two, kept.replace("`login`", "`src/auth/`"))
        self.assertEqual(code, 0, out)
        for lines, said in (((two, kept), "add: not in the document: A name is `unique`."),
                            ((two, kept, new.replace("[confirmed] ", "")), "add: in line 19 without the mark"),
                            ((two, kept, new, "- A name has a letter"), "change: the old rule still stands in line 20"),
                            ((two, new), "confirmed before, now gone or in other words: A name is kept"),
                            ((two, new, kept, "- [confirmed] A name is short"), f"{DOC}:20: marked, but nobody approved these words: A name is short")):
            code, out, _ = self.built(*lines)
            self.assertEqual((code, said in out), (1, True), f"{said}\n{out}")

    def test_what_stands_below_a_confirmed_rule_is_part_of_it(self):
        full = ["- [confirmed] A name has a letter and", "  a digit" + self.PLACE, "  - except the first"]
        self.rules(*full)
        self.assertEqual(self.run_docs("check")[0], 0)
        self.commit("rules")
        for lines in ([full[0], "  a sign" + self.PLACE, full[2]], full[:2], full[:2] + ["  - except the last"]):
            self.rules(*lines)
            self.assertIn("now gone or in other words: A name has a letter and a digit except the first", self.run_docs("rules", "--base", "HEAD")[1])

    def test_a_copy_of_the_rule_is_accepted_as_it_was_copied(self):
        self.rules("- [confirmed] A name has a letter (`src/auth/service.ts`), always" + self.PLACE)
        self.write("constitution.md", "## 5. Domain\n\n- A cart is kept for\n  a day [convention: S1] (`src/cart/cart.ts`).\n")
        for path, words in ((DOC, ["A name has a letter,", "    always"]), (DOC, ["A name has a letter (`src/auth/service.ts`), always."]),
                            ("constitution.md", ["A cart is kept for a day [convention: S1] (`src/cart/cart.ts`)"]), ("constitution.md", ["A cart is kept", "    for a day."])):
            self.agreed(f"- drop, `{path}`", "  - today: " + "\n".join(words), "", "---")
            code, out, _ = self.asked()
            self.assertEqual(code, 0, out)

    def test_a_note_behind_the_document_is_no_mistake(self):
        self.write("constitution.md", "## 5. Domain\n\n| Term | Meaning |\n|---|---|\n| cart | A cart is kept for a day. |\n")
        self.agreed("- drop, `constitution.md` (glossary row)", "  - today: A cart is kept for a day.")
        code, out, _ = self.asked()
        self.assertEqual(code, 0, out)

    def test_a_longer_sentence_is_another_rule(self):
        self.rules("- [confirmed] An invoice can be cancelled" + self.PLACE)
        long = "## 5. Domain\n\n- An invoice can be cancelled twice by nobody.\n"
        self.write("constitution.md", long)
        base = self.commit("both")
        self.agreed(f"- change, `{DOC}`", "  - today: An invoice can be cancelled", "  - new: An invoice is final")
        code, out, _ = self.asked()
        self.assertEqual(code, 0, out)
        self.rules("- [confirmed] An invoice is final" + self.PLACE)
        code, out, _ = self.asked("--base", "HEAD")
        self.assertEqual(code, 0, out)
        for same in ("- **Invoices**: An invoice can be cancelled. Never twice.", "| Term | Rule |\n|---|---|\n| Invoice | An invoice can be cancelled. |"):
            self.write("constitution.md", "## 5. Domain\n\n" + same + "\n")
            code, out, _ = self.asked("--base", "HEAD")
            self.assertEqual((code, "constitution.md: change: the old rule still stands" in out), (1, True), same + out)

    def test_an_ended_line_of_the_constitution_and_a_longer_one(self):
        self.rules()
        both = "## 5. Domain\n\n- An invoice can be cancelled.\n- An invoice can be cancelled twice by nobody.\n"
        self.write("constitution.md", both)
        self.commit("both")
        self.agreed("- drop, `constitution.md`", "  - today: An invoice can be cancelled")
        self.assertEqual(self.asked()[0], 0)
        self.assertEqual(self.asked("--base", "HEAD")[0], 1, "it still stands")
        self.write("constitution.md", both.replace("- An invoice can be cancelled.\n", ""))
        code, out, _ = self.asked("--base", "HEAD")
        self.assertEqual(code, 0, out)

    def test_values_after_the_dash_are_part_of_the_rule(self):
        for tail in ("", " (`src/auth/service.ts`)"):
            self.rules("- [confirmed] A state is one of \u2014 `draft`, `paid`" + (" \u2014 `login`" + tail if tail else ""))
            self.commit("values" + tail)
            self.agreed("none")
            self.assertEqual(self.asked("--base", "HEAD")[0], 0)
            self.write(DOC, self.text().replace("`paid`", "`void`"))
            code, out, _ = self.asked("--base", "HEAD")
            self.assertEqual((code, "confirmed before, now gone or in other words" in out), (1, True), out)

    def test_the_mark_is_no_part_of_the_agreed_words(self):
        self.agreed(f"- add, `{DOC}`", "  - new: [confirmed] A name is short")
        code, out, _ = self.asked()
        self.assertEqual((code, "`new:` without the mark [confirmed]" in out), (1, True), out)

    def test_the_constitution_cannot_keep_the_old_rule_unseen(self):
        self.rules("- [confirmed] A name has a letter" + self.PLACE)
        self.write("constitution.md", "## 5. Domain Rules\n\n- A name has a letter. [convention]\n- Every order that a customer places names its delivery address.\n")
        change = [f"- change, `{DOC}`", "  - today: A name has a letter", "  - new: A name has two letters"]
        self.agreed(*change)
        self.commit("spec")
        code, out, _ = self.asked()
        self.assertEqual((code, "constitution.md:3 has this rule too; add an entry" in out), (1, True), out)
        self.rules("- [confirmed] A name has two letters" + self.PLACE)
        self.assertIn("the old rule still stands in line 3, and binds", self.asked("--base", "HEAD")[1])
        self.rules("- [confirmed] A name has a letter" + self.PLACE)
        self.agreed(*change, "- change, `constitution.md`", "  - today: A name has a letter.", "  - new: A name has two letters.")
        self.assertEqual(self.asked()[0], 0)
        self.agreed(f"- add, `{DOC}`", "  - new: A customer places orders without a delivery address")
        code, out, _ = self.asked()
        self.assertEqual(code, 0)
        self.assertIn("read constitution.md:4: a line that states this rule in other words", out)
        self.assertIn("has business rules too", out)

    def test_a_rule_of_the_constitution_changes_and_ends_there(self):
        self.rules("- A name has a letter" + self.PLACE)
        old = "## 5. Domain Rules\n\n- **BR-1**: A name has a letter. [convention]\n"
        self.write("constitution.md", old)
        self.commit("old")
        there = ("- change, `constitution.md`", "  - today: A name has a letter.", "  - new: A name has two letters.")
        here = (f"- change, `{DOC}`", "  - today: A name has a letter", "  - new: A name has two letters")
        for entries, said in ((here, "it changes or ends there: `change, `constitution.md``"), ((*there, *here), "no entry for the document"),
                              ((f"- drop, `{DOC}`", "  - today: A name has a letter"), "`drop, `constitution.md``"),
                              ((f"- add, `{DOC}`", "  - new: A name has a letter"), "has this rule already, and it binds")):
            self.agreed(*entries)
            code, out, _ = self.asked()
            self.assertEqual((code, said in out), (1, True), out)
        self.agreed(*there)
        self.assertEqual(self.asked()[0], 0)
        self.rules("- A name has two letters" + self.PLACE)
        code, out, _ = self.asked("--base", "HEAD")
        self.assertEqual((code, "constitution.md: change: not there: A name has two letters." in out), (1, True), out)
        self.write("constitution.md", old.replace("has a letter", "has two letters"))
        self.assertEqual(self.asked("--base", "HEAD")[0], 0)
        self.assertEqual(self.run_docs("check")[0], 0)

    def test_a_constitution_in_the_new_form_is_checked_when_it_changed(self):
        text = "# C\n\n{}## 2. Architecture\n\n### 2.1 Layers\n\n- **R-1.** [convention] A layer calls the one below it.\n"
        for head, code in (("**Format**: 2\n\n", 1), ("", 0)):
            self.write("constitution.md", text.format(head) + "- a rule without an id\n")
            self.commit("old")
            self.assertEqual(self.run_docs("rules", "--base", "HEAD")[0], 0)  # unchanged: not asked
            self.write("constitution.md", text.format(head) + "- another rule without an id\n")
            got, out, _ = self.run_docs("rules", "--base", "HEAD")
            self.assertEqual((got, "belongs to no rule: - another rule" in out), (code, bool(code)), out)

    def test_a_new_rule_does_not_go_into_the_constitution_unsaid(self):
        self.rules()
        self.write("constitution.md", "## 5. Domain Rules\n\n- A name has a letter.\n")
        self.agreed("- add, `constitution.md`", "  - new: A name is unique.")
        code, out, _ = self.asked()
        self.assertEqual((code, "a new rule goes into the document of its area" in out), (1, True), out)
        self.agreed("- add, `constitution.md` (docs/names.md is in free form)", "  - new: A name is unique.")
        code, out, _ = self.asked()
        self.assertEqual((code, "a new rule there needs a question of its own" in out), (0, True), out)

    def test_entries_that_stand_in_no_file_yet_are_checked_too(self):
        self.rules()
        self.write("constitution.md", "## 5. Domain Rules\n\n- A name has a letter.\n")
        run = lambda text: subprocess.run([sys.executable, SCRIPT, "rules", "-", "--root", self.root], input=text, capture_output=True, text=True)
        entry = "- change, `constitution.md`\n  - today: A name has a letter.\n  - new: A name has two letters.\n"
        for text in (entry, "## Fix\n### Business Rules\n" + entry):
            done = run(text)
            self.assertEqual((done.returncode, "needs a question of its own" in done.stdout), (0, True), done.stdout + done.stderr)
        self.assertEqual(run(entry.replace("has a letter", "has a sign")).returncode, 1)
        self.assertEqual(run("").returncode, 1)

    def test_an_old_rule_is_not_carried_over_by_two_entries(self):
        self.rules()
        self.write("constitution.md", "## 5. Domain Rules\n\n- An order that a customer places names one delivery address.\n")
        self.agreed("- drop, `constitution.md`", "  - today: An order that a customer places names one delivery address.",
                    f"- add, `{DOC}`", "  - new: An order that a customer places names two delivery addresses.")
        code, out, _ = self.asked()
        self.assertEqual((code, "when the rule goes on in other words, it is `change, `constitution.md``" in out), (0, True), out)

    def test_an_entry_of_the_constitution_names_what_else_says_the_same(self):
        same, glossary = "An order can be cancelled by the customer within 24 hours after payment", "Undoing a payment. The customer can have the order cancelled for 24 hours."
        old = f"## 5. Domain Rules\n\n- {same}.\n\n| Term | Meaning |\n|---|---|\n| cancellation | {glossary} |\n"
        self.write("constitution.md", old)
        self.rules("- [confirmed] " + same + self.PLACE)
        self.commit("old")
        number = self.text().split("\n").index("- [confirmed] " + same + self.PLACE) + 1
        change = ("- change, `constitution.md`", f"  - today: {same}.", f"  - new: {same.replace('24', '48')}.")
        for entries in (change, ("- drop, `constitution.md`", f"  - today: {same}.")):
            self.agreed(*entries)
            code, out, _ = self.asked()
            self.assertEqual((code, f"{DOC}:{number} has this rule too, marked; add an entry" in out), (1, True), out)
            self.assertIn("read constitution.md:7: ", out)
        self.write("constitution.md", old.replace(same, same.replace("24", "48")))
        self.agreed(*change)
        code, out, _ = self.asked("--base", "HEAD")
        self.assertEqual((code, f"{DOC}:{number}: the old rule still stands there, marked, and binds" in out), (1, True), out)
        self.write("constitution.md", old)
        self.agreed(*change, f"- change, `{DOC}`", f"  - today: {same}", f"  - new: {same.replace('24', '48')}")
        self.assertEqual(self.asked()[0], 0, self.asked()[1])
        self.rules("- The customer sees an order cancelled within 24 hours after payment" + self.PLACE)
        self.agreed(*change)
        code, out, _ = self.asked()
        self.assertEqual((code, f"read constitution.md:7, {DOC}:" in out), (0, True), out)

    def test_only_the_copy_in_the_constitution_ends(self):
        rule = "A name has a letter"
        with_it, without = f"## 5. Domain Rules\n\n- {rule}.\n- A cart is kept.\n", "## 5. Domain Rules\n\n- A cart is kept.\n"
        self.write("constitution.md", with_it)
        self.rules(f"- [confirmed] {rule}" + self.PLACE)
        self.commit("twice")
        self.agreed("- drop, `constitution.md`", f"  - today: {rule}.")
        code, out, _ = self.asked()
        self.assertEqual((code, f"`drop, `constitution.md` (stays in `{DOC}`)`" in out), (1, True), out)
        stays = (f"- drop, `constitution.md` (stays in `{DOC}`)", f"  - today: {rule}.")
        self.agreed(*stays)
        self.assertEqual(self.asked()[0], 0, self.asked()[1])
        self.assertEqual(self.asked("--base", "HEAD")[0], 1, "it still stands in the constitution")
        self.write("constitution.md", without)
        self.assertEqual(self.asked("--base", "HEAD")[0], 0, self.asked("--base", "HEAD")[1])
        for line in ("- A name is short", "- [confirmed] A name has two letters", f"- {rule}"):
            self.rules(line + self.PLACE)
            code, out, _ = self.asked("--base", "HEAD")
            self.assertEqual((code, f"{DOC}: drop: the rule that stays there is gone, or without its mark: {rule}" in out), (1, True), out)

    def test_a_rule_that_stays_in_one_document_and_ends_in_another(self):
        rule, other = "A name has a letter", "docs/features/cart.md"
        marked = f"- [confirmed] {rule}" + self.PLACE
        self.write("constitution.md", f"## 5. Domain Rules\n\n- {rule}.\n")
        self.rules(marked)
        self.rules(marked, doc=other)
        self.commit("three times")
        for stays, ends in ((DOC, other), (other, DOC)):
            self.agreed(f"- drop, `constitution.md` (stays in `{stays}`)", f"  - today: {rule}", f"- drop, `{ends}`", f"  - today: {rule}")
            self.write("constitution.md", f"## 5. Domain Rules\n\n- {rule}.\n")
            self.rules(marked, doc=ends)
            self.rules(marked, doc=stays)
            self.assertEqual(self.asked()[0], 0, self.asked()[1])
            self.write("constitution.md", "## 5. Domain Rules\n")
            self.rules("- A name is short" + self.PLACE, doc=ends)
            self.assertEqual(self.asked("--base", "HEAD")[0], 0, self.asked("--base", "HEAD")[1])
            for line in ("- A name is short" + self.PLACE, f"- {rule}" + self.PLACE):
                self.rules(line, doc=stays)
                code, out, _ = self.asked("--base", "HEAD")
                self.assertEqual((code, f"{stays}: drop: the rule that stays there is gone" in out), (1, True), out)

    def test_every_line_that_a_part_names_has_changed_at_the_close(self):
        old = "## 5. Domain Rules\n\n- An order is paid within 24 hours.\n- An order is packed within 24 hours.\n"
        self.rules()
        self.write("constitution.md", old)
        self.commit("old")
        self.agreed("- change, `constitution.md`", "  - today: within 24 hours", "  - new: within 48 hours")
        for text, line in ((old.replace("paid within 24", "paid within 48"), 4), (old.replace("packed within 24", "packed within 48"), 3)):
            self.write("constitution.md", text)
            code, out, _ = self.asked("--base", "HEAD")
            self.assertEqual((code, f"the old rule still stands in line {line}, and binds" in out), (1, True), out)
        self.write("constitution.md", old.replace("24", "48"))
        self.assertEqual(self.asked("--base", "HEAD")[0], 0, self.asked("--base", "HEAD")[1])

    def test_what_stays_in_a_document_is_the_whole_rule_and_the_only_wording(self):
        rule, other = "A name has a letter after a sign", "docs/features/cart.md"
        self.write("constitution.md", f"## 5. Domain Rules\n\n- {rule}.\n")
        self.rules(f"- [confirmed] {rule}" + self.PLACE)
        stays = f"(stays in `{DOC}`)"
        for entries, said in (((f"- drop, `constitution.md` {stays}", "  - today: after a sign"), f"no marked rule of {DOC} has these words"),
                              ((f"- drop, `constitution.md` (stays in `{other}`)", f"  - today: {rule}"), f"no marked rule of {other} has these words"),
                              ((f"- change, `constitution.md` {stays}", f"  - today: {rule}", "  - new: A name has a sign"), "only an entry `drop` can say `stays in`"),
                              ((f"- drop, `constitution.md` {stays}", f"  - today: {rule}", f"- drop, `{DOC}`", f"  - today: {rule}"), "an entry of its own changes or ends it there"),
                              (("- change, `constitution.md`", f"  - today: {rule}", "  - new: A name has a sign",
                                f"- change, `{DOC}`", f"  - today: {rule}", f"  - new: {rule}"), "the words are the same")):
            self.agreed(*entries)
            code, out, _ = self.asked()
            self.assertEqual((code, said in out), (1, True), f"{said}\n{out}")
        self.rules(f"- {rule}" + self.PLACE)
        self.agreed(f"- drop, `constitution.md` {stays}", f"  - today: {rule}")
        self.assertIn(f"no marked rule of {DOC} has these words", self.asked()[1])

    def test_a_part_of_a_line_is_compared_as_the_whole_line(self):
        rule = "An order can be cancelled by the customer within 24 hours after payment"
        old = f"## 5. Domain Rules\n\n- **BR-1**: {rule}. A cart is kept. [convention]\n- A name has a letter.\n"
        change = ("- change, `constitution.md`", "  - today: within 24 hours", "  - new: within 48 hours")
        said = f"{DOC}:%d has this rule too, marked"
        self.write("constitution.md", old)
        self.rules(f"- [confirmed] {rule}" + self.PLACE, "- [confirmed] A cart is kept" + self.PLACE, "- [confirmed] A name has a letter" + self.PLACE)
        self.commit("old")
        number = self.text().split("\n").index(f"- [confirmed] {rule}" + self.PLACE) + 1
        for entries in (change, ("- drop, `constitution.md`", "  - today: within 24 hours")):
            self.agreed(*entries)
            code, out, _ = self.asked()
            self.assertEqual((code, said % number in out, out.count("has this rule too")), (1, True, 1), out)
        self.agreed(*change)
        self.write("constitution.md", old.replace("24", "48"))
        code, out, _ = self.asked("--base", "HEAD")
        self.assertEqual((code, f"{DOC}:{number}: the old rule still stands there, marked, and binds" in out, out.count("still stands")), (1, True, 1), out)
        self.write("constitution.md", old)
        both = (*change, f"- change, `{DOC}`", f"  - today: {rule}", f"  - new: {rule.replace('24', '48')}")
        self.agreed(*both)
        self.assertEqual(self.asked()[0], 0, self.asked()[1])
        self.write("constitution.md", old.replace("24", "48"))
        self.write(DOC, self.text().replace("24", "48"))
        self.assertEqual(self.asked("--base", "HEAD")[0], 0, self.asked("--base", "HEAD")[1])

    def test_a_part_that_stands_in_two_lines_names_the_rules_of_both(self):
        lines = ("An order is paid within 24 hours", "An order is packed within 24 hours")
        self.write("constitution.md", "## 5. Domain Rules\n\n" + "".join(f"- {line}.\n" for line in lines))
        self.rules(*(f"- [confirmed] {line}{self.PLACE}" for line in lines))
        self.agreed("- change, `constitution.md`", "  - today: within 24 hours", "  - new: within 48 hours")
        code, out, _ = self.asked()
        self.assertEqual((code, out.count("has this rule too, marked")), (1, 2), out)
        self.assertIn("stands in lines 3, 4", out)
        self.agreed("- change, `constitution.md`", f"  - today: {lines[0]}", "  - new: An order is paid within 48 hours")
        self.assertEqual(self.asked()[1].count("has this rule too, marked"), 1)

    def test_lines_like_the_whole_line_of_a_part_are_named(self):
        self.write("constitution.md", "## 5. Domain Rules\n\n- An order can be cancelled by the customer within 24 hours after payment.\n")
        self.rules("- The customer sees an order cancelled within 24 hours after payment" + self.PLACE)
        self.agreed("- change, `constitution.md`", "  - today: within 24 hours", "  - new: within 48 hours")
        self.assertIn(f"read {DOC}:", self.asked()[1])

    def test_a_marked_rule_that_the_new_words_keep_needs_no_entry(self):
        self.write("constitution.md", "## 5. Domain Rules\n\n- A name has a letter. It is at most ten signs long.\n")
        self.rules("- [confirmed] A name has a letter" + self.PLACE)
        self.agreed("- change, `constitution.md`", "  - today: A name has a letter. It is at most ten signs long.", "  - new: A name has a letter. It is at most nine signs long.")
        self.assertEqual(self.asked()[0], 0, self.asked()[1])
        self.agreed("- change, `constitution.md`", "  - today: A name has a letter. It is at most ten signs long.", "  - new: A name has a sign. It is at most ten signs long.")
        self.assertEqual(self.asked()[0], 1, self.asked()[1])

    def test_a_document_that_says_a_new_rule_in_other_words_is_named(self):
        self.write("docs/features/cart.md", "")
        self.rules("- An order can be cancelled by the customer within 24 hours after payment" + self.PLACE)
        self.rules("- None", doc="docs/features/cart.md")
        self.agreed("- add, `docs/features/cart.md`", "  - new: The customer has an order cancelled 48 hours after payment")
        self.assertIn(f"read {DOC}:", self.asked()[1])

    def test_without_a_plan_no_confirmed_rule_may_change(self):
        self.rules("- [confirmed] A name has a letter" + self.PLACE, "- A name is trimmed")
        self.commit("rules")
        self.rules("- A name is cut", "- [confirmed] A name has a letter")
        self.assertEqual(self.run_docs("rules", "--base", "HEAD")[0], 0)
        self.rules("- [confirmed] A name has two letters")
        code, out, _ = self.run_docs("rules", "--base", "HEAD")
        self.assertEqual((code, out.count("- docs/")), (1, 2), out)


class ConfirmedRulesInAWrapper(RulesCase):
    prefix = "app/"

    def init(self, repo):
        super().init(repo)
        if repo == self.root:
            super().init(os.path.join(repo, "app"))
            self.write(".gitignore", "app/\n")
            self.write(".claude/project-config.json", '{"SOURCE_ROOT": "app"}')

    def test_the_base_may_be_a_commit_of_the_source_repository(self):
        source = os.path.join(self.root, "app")
        self.git("add", "-A", repo=source)
        self.git("commit", "-qm", "client", repo=source)
        base = subprocess.run(["git", "-C", source, "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
        place = self.PLACE.replace("src/", "app/src/")
        other, mine = "- [confirmed] A name has a digit" + place, "- [confirmed] A name has a letter" + place

        def rules(*lines):
            self.rules(*lines)
            self.write(DOC, self.text().replace("`src/auth/", "`app/src/auth/"))
        rules(other)
        self.commit("other work, after the source's base")
        self.git("switch", "-qc", "spec/001-x")
        self.write(self.SPEC, "# T\n**Base**: " + base + "\n\n## Business Rules\n- add, `docs/features/auth.md`\n  - new: A name has a letter\n")
        self.commit("[WIP] page")
        rules(other, mine)
        self.commit("[WIP] rules")
        code, out, err = self.run_docs("rules", "specs/001-x", "--base", base[:10])
        self.assertEqual((code, err), (0, ""), out)
        self.assertRegex(out, rf"^{base[:10]} is a commit of app/; the documents are compared with [0-9a-f]{{12}}, where this work started in the workspace\n")
        self.assertIn("1 agreed, 2 confirmed rules in the documents, 0 to repair", out)
        self.git("switch", "-q", "main")
        rules(other, other.replace("digit", "dash"))
        self.commit("a colleague confirms a rule")
        self.git("switch", "-q", "spec/001-x")
        self.git("merge", "-q", "--no-ff", "-X", "ours", "-m", "Merge main", "main")
        rules(other, mine, other.replace("digit", "dash"))
        code, out, _ = self.run_docs("rules", "specs/001-x", "--base", base)
        self.assertEqual(code, 0, out)
        rules(mine)
        self.assertIn("confirmed before, now gone or in other words: A name has a digit", self.run_docs("rules", "specs/001-x", "--base", base)[1])
        code, out, err = self.run_docs("rules", "specs/001-x", "--base", "nowhere")
        self.assertEqual((code, out), (2, ""))
        self.assertIn("--base nowhere is no commit of the project, nor of app/", err)


class LinksBetweenDocuments(Case):
    """Documents written together link to each other before all of them are there."""

    def test_a_link_to_a_document_not_yet_written_is_stamped_and_reported(self):
        self.write(DOC, HEADER + BODY.replace("None found.", "The lines are in [cart](../cart.md).", 1))
        missing = f"{DOC}:9: link to a missing file: ../cart.md\n"
        code, out, _ = self.run_docs("stamp", DOC)
        self.assertEqual((code, out), (0, f"{missing}{DOC}: checked\n"))
        self.assertEqual(self.run_docs("check")[:2], (1, f"{missing.replace(':9:', ':10:')}project-docs: 1 documents, 1 problems, 0 stale, 0 free form\n"
                                                         f"The structure is defined in {pd.STRUCTURE}\n"))
        self.write("docs/cart.md", "# Cart\n")
        self.assertIn("0 problems, 0 stale", self.run_docs("check")[1])

    def test_a_link_to_another_missing_file_is_not_stamped(self):
        for target in ("../../src/gone.md", "../diagram.png"):
            self.write(DOC, HEADER + BODY.replace("None found.", f"See [it]({target}).", 1))
            self.assertEqual(self.run_docs("stamp", DOC)[0], 1, target)
        self.assertNotIn("**Checked**", self.text())

    def test_a_document_called_planned_that_exists(self):
        lines = ("The lines are in docs/cart.md (planned).", "See `docs/cart.md` (planned)", "See [cart](../cart.md) (Planned, not written)")
        for exists in (False, True):
            for line in lines:
                self.write(DOC, HEADER + BODY.replace("None found.", line, 1))
                self.assertIs("called planned, but it exists; link to it:" in self.run_docs("check")[1], exists, line)
            self.write("docs/cart.md", "# Cart\n")


class Changed(Case):
    """What `changed` prints is the list of changed files a writer gets: by document, then those in none."""

    def changed(self, *args):
        code, out, err = self.run_docs("changed", *args)
        self.assertEqual(code, 0, err)
        return out

    def groups(self, *args):
        """{heading without its note: its lines}"""
        out = self.changed(*args)
        return {block.split("\n")[0].split(" (")[0]: [line for line in block.split("\n")[1:] if line]
                for block in out.split("### ")[1:]}

    def edit(self, path, text="changed\n"):
        self.write(self.prefix + path, text)

    def commit_source(self, message="source"):
        self.commit(message)

    def shown(self, *lines):
        return ["- " + self.prefix + line for line in lines]

    def test_covered_files_by_document_then_the_uncovered(self):
        self.stamped()
        self.edit("src/auth/service.ts")
        self.edit("src/cart/cart.ts")
        self.edit("src/cart/tax.ts")
        self.commit_source()
        self.assertEqual(self.groups(), {DOC: self.shown("src/auth/service.ts: changed"),
                                         "In no document": self.shown("src/cart/cart.ts: changed", "src/cart/tax.ts: new")})
        self.assertRegex(self.changed(), r"\Abase: [0-9a-f]{12} \(\d{4}-\d\d-\d\d\).*\n3 changed source files\nOpen every file listed here .*limited to some documents")

    def test_nothing_changed(self):
        self.stamped()
        self.assertIn("0 changed source files\n", self.changed())
        self.assertEqual(self.groups(), {"In no document": ["none"]})

    def test_a_limited_run_still_shows_every_uncovered_file_and_what_it_leaves(self):
        self.write("docs/cart.md", HEADER.replace("`src/auth/`", f"`{self.prefix}src/cart/cart.ts`") + BODY)
        self.stamped()
        for path in ("src/auth/service.ts", "src/cart/cart.ts", "src/cart/tax.ts"):
            self.edit(path)
        self.commit_source()
        uncovered = self.shown("src/cart/tax.ts: new | beside sources of: docs/cart.md")
        self.assertEqual(self.groups(DOC), {DOC: self.shown("src/auth/service.ts: changed"), "In no document": uncovered,
                                            "Documents out of this run": ["- docs/cart.md (stale): 1 files"]})

    def test_a_file_only_the_overview_covers_is_uncovered_too(self):
        self.write("docs/overview.md", HEADER.replace("`src/auth/`", f"`{self.prefix}src/cart/cart.ts`") + BODY)
        self.run_docs("stamp", "docs/overview.md")
        self.stamped()
        self.edit("src/cart/cart.ts")
        self.commit_source()
        line = self.shown("src/cart/cart.ts: changed")
        self.assertEqual(self.groups(), {"docs/overview.md": line, "In no document": line})
        self.run_docs("stamp", "docs/overview.md")
        self.assertEqual(self.groups(), {"In no document": line})

    def test_deleted_and_renamed_files(self):
        self.edit("src/auth/old.ts", "export const old = 1;\n")
        self.edit("src/cart/old.ts", "export const older = 1;\n")
        self.commit_source()
        self.stamped()
        for path in ("src/auth/", "src/cart/"):
            os.rename(os.path.join(self.root, self.prefix + path + "old.ts"), os.path.join(self.root, self.prefix + path + "fresh.ts"))
        os.remove(os.path.join(self.root, self.prefix + "src/cart/cart.ts"))
        self.commit_source()
        self.assertEqual(self.groups(), {
            DOC: self.shown("src/auth/fresh.ts: new", "src/auth/old.ts: deleted"),
            "In no document": self.shown("src/cart/cart.ts: deleted", "src/cart/fresh.ts: new", "src/cart/old.ts: deleted")})

    def test_uncommitted_files_are_marked(self):
        self.stamped()
        self.edit("src/auth/service.ts")
        self.edit("src/cart/tax.ts")
        self.assertEqual(self.groups(), {DOC: self.shown("src/auth/service.ts: changed, uncommitted, do not edit"),
                                         "In no document": self.shown("src/cart/tax.ts: new, uncommitted, do not edit")})

    def test_a_document_made_stale_before_the_last_docs_commit(self):
        self.stamped()
        self.edit("src/auth/service.ts")
        self.commit_source()
        self.write("docs/guides/deploy.md", "# Deploy\n")
        self.commit("another document")
        self.assertEqual(self.groups()[DOC], self.shown("src/auth/service.ts: changed"))

    def test_a_document_already_checked_against_the_change_is_left_out(self):
        self.stamped()
        self.edit("src/auth/service.ts", "export function login() {}\n")
        self.commit_source()
        self.assertEqual(self.run_docs("stamp", DOC)[0], 0)
        self.assertEqual(self.groups(), {"In no document": ["none"]})

    def test_since(self):
        self.stamped()
        repo = os.path.join(self.root, self.prefix)
        base = subprocess.run(["git", "-C", repo, "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
        self.edit("src/auth/service.ts", "export function login() {}\n")
        self.edit("src/cart/cart.ts")
        self.commit_source()
        self.stamped()
        self.assertEqual(self.groups(), {"In no document": ["none"]})
        self.assertEqual(self.groups("--since", base), {DOC: self.shown("src/auth/service.ts: changed"),
                                                            "In no document": self.shown("src/cart/cart.ts: changed")})
        self.assertEqual(self.run_docs("changed", "--since", "nowhere")[0], 2)

    def test_the_files_of_a_module(self):
        self.stamped()
        self.assertEqual(self.groups("--for", self.prefix + "src/auth/"), {DOC: self.shown("src/auth/service.ts"), "In no document": ["none"]})
        self.assertEqual(self.groups("--for", self.prefix + "src/cart"), {"In no document": self.shown("src/cart/cart.ts")})

    def test_what_is_no_source_is_left_out_and_counted(self):
        self.stamped()
        for path in ("yarn.lock", "package-lock.json", "dist/a.js", "README.md", ".claude/x.py", "scripts/forge/x.py"):
            self.edit(path)
        with open(os.path.join(self.root, self.prefix, "logo.png"), "wb") as handle:
            handle.write(b"\x89PNG\0\0")
        self.commit_source()
        self.assertEqual(self.groups(), {"In no document": ["none"]})
        self.assertIn("0 changed source files, 7 left out", self.changed())

    def test_what_is_no_source_is_not_listed_under_a_stale_document(self):
        with open(os.path.join(self.root, self.prefix, "src/auth/old.png"), "wb") as handle:
            handle.write(b"\x89PNG\0\0")
        self.commit_source()
        self.write(DOC, self.text().replace("src/auth/service.ts`", "src/auth/`", 1))
        self.stamped()
        os.remove(os.path.join(self.root, self.prefix, "src/auth/old.png"))
        self.edit("src/auth/README.md")
        self.edit("src/auth/yarn.lock")
        self.commit_source()
        out = self.changed()
        self.assertIn(f"### {DOC} (stale, changed are only files that need no answer: ", out)
        for name in ("old.png", "README.md", "yarn.lock"):
            self.assertIn(self.prefix + "src/auth/" + name, out)
        self.assertEqual(self.groups(), {DOC: ["none"], "In no document": ["none"]})
        self.assertIn("0 changed source files, 3 left out", out)
        self.edit("src/auth/new.ts")
        self.commit_source()
        self.assertEqual(self.groups(), {DOC: self.shown("src/auth/new.ts: new"), "In no document": ["none"]})

    def test_tests_in_no_document_are_only_counted(self):
        self.stamped()
        self.edit("src/cart/cart.test.ts")
        self.edit("src/auth/service.spec.ts")
        self.commit_source()
        self.assertEqual(self.groups(), {DOC: self.shown("src/auth/service.spec.ts: new"), "In no document": ["none", "and 1 test files, not listed: they need no answer"]})


class Answered(Case):
    """Every file of the list `changed` printed has an answer in the writers' reports."""
    LIST = ("base: x\n5 changed source files\n\n### docs/features/auth.md (stale)\n- src/auth/service.ts: changed, uncommitted, do not edit\n"
            "- src/auth/old.ts: deleted\n\n### In no document\n- src/cart/cart.ts: new | beside sources of: docs/features/auth.md\n- src/cart/tax.ts\n"
            "- src/cart/a b.ts: new\nand 3 test files, not listed\n\n### Documents out of this run\n- docs/cart.md (stale): 2 files\n")

    def answered(self, *reports):
        self.write("list.txt", self.LIST)
        for number, report in enumerate(reports):
            self.write(f"r{number}.md", "## Files\n" + report)
        code, out, err = self.run_docs("answered", "list.txt", *(f"r{number}.md" for number in range(len(reports))))
        self.assertEqual(err, "")
        return code, out

    def test_every_file_is_answered(self):
        self.write(DOC, self.text().replace("## Rules\n\nNone found.", "## Rules\n\n- A name is trimmed"))
        code, out = self.answered(f"file: src/auth/service.ts | {DOC}:17\nfile: src/auth/old.ts, src/cart/tax.ts | nothing\n",
                                  "- `file: src/cart/cart.ts | belongs to docs/cart.md: a cart holds one kind of thing`\nfile: `src/cart/a b.ts` | nothing: a test value\n")
        self.assertEqual(code, 0, out)
        self.assertEqual(out, "For the user:\n- a cart holds one kind of thing (belongs to docs/cart.md): src/cart/cart.ts\n"
                              "project-docs: 5 files, 0 to go back, 1 for the user; whether an answer is true is not checked\n")

    def test_what_goes_back(self):
        self.write("src/cart/tax.ts", "x\n")
        code, out = self.answered(f"file: src/auth/service.ts | {DOC}:99\nfile: src/auth/old.ts | not read: too long\nfile: src/cart/tax.ts | {DOC}:3\n"
                                  "file: src/cart/a b.ts | belongs to docs/cart.md\n")
        self.assertEqual(code, 1, out)
        for line in (f"- src/auth/service.ts: {DOC}:99 is no line with text", "- src/auth/old.ts: not read: too long", "- src/cart/cart.ts: no answer",
                     f"- src/cart/tax.ts: in no Sources of {DOC}", "- src/cart/a b.ts: the rule is missing: belongs to docs/cart.md"):
            self.assertIn(line + "\n", out)
        self.assertNotIn("For the user", out)

    def test_a_rule_of_a_document_of_the_run_goes_back(self):
        rest = "file: src/auth/service.ts, src/auth/old.ts, src/cart/tax.ts, src/cart/a b.ts | nothing\n"
        self.assertIn(f"- src/cart/cart.ts: belongs to {DOC}, a document of this run: a limit\n",
                      self.answered(rest + f"file: src/cart/cart.ts | belongs to {DOC}: a limit\n")[1])
        self.write("docs/guides/cart.md", "# Cart\n\nA limit.\n")
        self.LIST = self.LIST.replace("### In no document", "### docs/guides/cart.md (free form)\n- src/cart/tax.ts: new\n\n### In no document")
        code, out = self.answered(rest + "file: src/cart/cart.ts | belongs to docs/guides/cart.md: a limit\n", "file: src/cart/cart.ts | docs/guides/cart.md:3\n")
        self.assertEqual(code, 0, "the writer of that document has answered: " + out)
        self.assertIn("- src/cart/cart.ts: unclear answer: seen\n", self.answered(rest + "file: src/cart/cart.ts | seen\n")[1])
        self.assertIn("(belongs to no document)", self.answered(rest + "file: src/cart/cart.ts | belongs to no document: a limit\n")[1])

    def test_two_rules_of_one_file_and_a_later_correction(self):
        rest = "file: src/auth/service.ts, src/auth/old.ts, src/cart/tax.ts, src/cart/a b.ts | nothing\n"
        code, out = self.answered(rest + "file: src/cart/cart.ts | belongs to docs/cart.md: one\nfile: src/cart/cart.ts | belongs to docs/cart.md: two\n")
        self.assertEqual((code, out.count(": src/cart/cart.ts\n")), (0, 2))
        code, out = self.answered(rest.replace(", src/cart/tax.ts", "") + "file: src/cart/cart.ts, src/cart/tax.ts | belongs to docs/cart.md (not in this run): one\n")
        self.assertIn("- one (belongs to docs/cart.md): src/cart/cart.ts, src/cart/tax.ts\nproject-docs: 5 files, 0 to go back, 1 for the user", out)
        code, out = self.answered("file: src/cart/cart.ts | not read: late\n" + rest, "file: src/cart/cart.ts | nothing\n")
        self.assertEqual(code, 0, "a real answer replaces `not read`: " + out)

    def test_a_shortened_path_counts_when_only_one_file_ends_so(self):
        self.LIST = self.LIST.replace("### Documents out", "- src/other/cart.ts: new\n\n### Documents out")
        rest = "file: src/auth/service.ts, old.ts, tax.ts, a b.ts, src/other/cart.ts | nothing\n"
        self.assertEqual(self.answered(rest + "file: cart/cart.ts | nothing\n")[0], 0)
        self.assertIn("- src/cart/cart.ts: no answer\n", self.answered(rest + "file: cart.ts | nothing\n")[1])

    def test_a_path_that_holds_a_comma_and_a_space(self):
        self.LIST = self.LIST.replace("src/cart/a b.ts", "src/cart/a, b.ts")
        self.assertEqual(self.answered("file: src/auth/service.ts, src/auth/old.ts, src/cart/tax.ts, src/cart/cart.ts | nothing\nfile: src/cart/a, b.ts | nothing\n")[0], 0)
        self.assertEqual(self.answered("file: src/auth/service.ts, `src/cart/a, b.ts`, src/auth/old.ts, src/cart/tax.ts, src/cart/cart.ts | nothing\n")[0], 0)

    def test_a_list_that_is_none(self):
        self.write("list.txt", "nothing here\n")
        self.assertEqual(self.run_docs("answered", "list.txt", "list.txt")[0], 2)
        self.assertEqual(self.run_docs("answered", "gone.txt", "list.txt")[0], 2)


class ChangedWithoutHistory(Case):
    def test_no_docs_commit_yet_shows_every_file(self):
        shutil.rmtree(os.path.join(self.root, ".git"))
        shutil.rmtree(os.path.join(self.root, "docs"))
        self.init(self.root)
        self.commit("source only")
        code, out, err = self.run_docs("changed")
        self.assertEqual(code, 0, err)
        self.assertIn("no commit has touched docs/", out)
        self.assertIn("### In no document\n- src/auth/service.ts: new\n- src/cart/cart.ts: new\n", out)


class Removed(Case):
    def test_no_history_means_nothing_was_removed(self):
        fresh = tempfile.mkdtemp(prefix="pd-nohist-")
        self.addCleanup(shutil.rmtree, fresh, True)
        os.makedirs(os.path.join(fresh, "docs"))
        for init in (False, True):
            if init:
                subprocess.run(["git", "init", "-q", fresh], check=True)
            out = io.StringIO()
            with redirect_stdout(out):
                code = pd.main(["removed", "--root", fresh])
            self.assertEqual((code, "no document was removed" in out.getvalue()), (0, True), init)

    def test_removed_documents_are_listed_with_the_command_that_prints_them(self):
        self.write("docs/old notes.md", "# Orders\n\nWhy ids are kept.\n")
        self.write("docs/moved.md", "# Moved\n\nThis one only gets another name.\n")
        self.write("docs/stub.md", "# Stub\n\nTODO: populate later\n")
        self.commit("docs")
        self.assertIn("no document was removed", self.run_docs("removed")[1])
        self.git("mv", "docs/moved.md", "docs/renamed.md")
        self.git("rm", "-q", "docs/old notes.md", "docs/stub.md", DOC)
        self.write(DOC, "# Sign-in\n\nWritten anew.\n")
        self.commit("anew")
        self.git("rm", "-q", DOC)
        self.git("rm", "-q", "src/cart/cart.ts")
        self.commit("gone")
        code, out, _ = self.run_docs("removed")
        self.assertEqual(code, 0)
        auth, orders = out.splitlines()
        self.assertTrue(auth.startswith(f"{DOC} | Sign-in: Written anew. | 3 lines | git show "), auth)
        self.assertTrue(orders.startswith("docs/old notes.md | Orders: Why ids are kept. | 3 lines | git show "), orders)
        shown = subprocess.run(orders.split(" | ")[-1], shell=True, cwd=self.root, capture_output=True, text=True, check=True)
        self.assertEqual(shown.stdout, "# Orders\n\nWhy ids are kept.\n")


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

    def test_a_document_outside_docs_is_refused(self):
        outside = os.path.join(os.path.dirname(self.root), os.path.basename(self.root) + "-outside.md")
        self.addCleanup(lambda: os.path.exists(outside) and os.remove(outside))
        self.write(outside, self.text())
        for name in (outside, "../" + os.path.basename(outside), "docs/../src/x.md"):
            code, _, err = self.run_docs("stamp", DOC, name)
            self.assertEqual(code, 2)
            self.assertIn("not under docs/", err)
        self.assertNotIn("**Checked**", self.text(outside) + self.text())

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

    def test_an_uncovered_file_is_shown_beside_the_documents_with_a_source_there(self):
        self.write("src/cart/tax.ts", "export const tax = 1;\n")
        header = HEADER.replace("`src/auth/`", "`src/cart/cart.ts`")
        for name in ("docs/features/cart.md", "docs/api/cart.md", "docs/architecture.md"):
            self.write(name, header + BODY)
        self.assertEqual(self.run_docs("index", "--for", "src/cart/tax.ts")[1],
                         "no document: src/cart/tax.ts | beside sources of: docs/features/cart.md, docs/api/cart.md\n")
        self.assertEqual(self.run_docs("index", "--for", "src/new/a.ts")[1], "no document: src/new/a.ts\n")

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


class InWrapper(Case):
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


class Wrapper(InWrapper):
    def test_stale_in_the_source_repository(self):
        self.assertIn("0 problems, 0 stale", self.run_docs("check")[1])
        self.write("app/src/auth/service.ts", "export function login() {}\n")
        self.assertIn(f"{DOC}: stale: app/src/auth/service.ts\n", self.run_docs("check")[1])

    def test_a_document_ahead_of_the_checked_out_source_branch_is_stale(self):
        source = os.path.join(self.root, "app")
        self.git("checkout", "-qb", "feature", repo=source)
        self.write("app/src/auth/service.ts", "export function login() {}\n")
        self.write("app/src/auth/lockout.ts", "export const lockout = 1;\n")
        self.commit_source("feature")
        self.write(DOC, self.text().replace("## Rules\n\nNone found.", "## Rules\n\n`lockout` (`app/src/auth/lockout.ts`)"))
        self.stamped()
        self.assertNotIn("stale", self.run_docs("index")[1])
        self.git("checkout", "-q", "main", repo=source)
        self.assertRegex(self.run_docs("index")[1], r"\| stale\n")
        out = self.run_docs("check")[1]
        self.assertIn("path not found: app/src/auth/lockout.ts", out)
        self.assertIn(f"{DOC}: stale: ", out)

    def test_paths_may_be_relative_to_the_source_root(self):
        self.assertTrue(self.run_docs("index", "--for", "src/auth/service.ts")[1].startswith(DOC))
        self.assertTrue(self.run_docs("index", "--for", "src/auth/deleted.ts")[1].startswith(DOC))
        self.write(DOC, self.text().replace("## Rules\n\nNone found.", "## Rules\n\nSee `src/cart/cart.ts:1`."))
        self.assertEqual(self.run_docs("check")[0], 0)
        self.assert_problem(self.text().replace("`app/src/auth/`", "`app/`"), "source is the whole source root")

    def test_documents_mirror_the_source_repository(self):
        for path in ("app/src/cart/", "src/cart/", "app/src/cart/cart.ts"):
            self.assertEqual(self.run_docs("place", path)[1], "docs/cart.md\n")
        self.assertEqual(self.run_docs("place", "app/")[1], "docs/<area>.md\n")
        self.write("docs/cart.md", "# Cart: `app/src/cart/cart.ts`\n")
        self.assertEqual(self.run_docs("index", "--for", "app/src/cart/cart.ts")[1],
                         "docs/cart.md | Cart: `app/src/cart/cart.ts` | free form\n")


class ChangedInWrapper(Changed, InWrapper):
    """The same with two histories; `--since` names a commit of the source repository."""
    clock = 1_800_000_000

    def commit(self, message, repo=None):
        # Git keeps whole seconds, and the source's base is found by date: every commit gets its own.
        self.clock += 5
        self.git("add", "-A", repo=repo)
        subprocess.run(["git", "-C", repo or self.root, "commit", "-q", "--allow-empty", "-m", message], check=True,
                       capture_output=True, env={**os.environ, "GIT_COMMITTER_DATE": f"@{self.clock} +0000"})

    def commit_source(self, message="source"):
        self.commit(message, os.path.join(self.root, "app"))


class Place(Case):
    """Where a new document goes: the source tree, mirrored under `docs/`."""

    def setUp(self):
        super().setUp()
        self.git("rm", "-rq", "docs")

    def places(self, expected):
        for paths, place in expected.items():
            code, out, err = self.run_docs("place", *paths.split())
            self.assertEqual((code, out), (0, f"docs/{place}.md\n"), f"{paths}: {err}")

    def test_a_tree_by_area(self):
        self.write("src/billing/services/invoice.ts", "x\n")
        self.places({"src/billing": "billing", "src/auth/service.ts": "auth",
                     "src/billing/services/": "billing", "src/billing/services/invoice.ts": "billing",
                     "src/billing/services/tax/rates.ts": "billing/tax", "src/billing/": "billing",
                     "src/UserProfile/": "user-profile", "src/new_area/deep/": "new-area/deep"})

    def test_a_tree_by_layer(self):
        self.places({"src/components/cart/": "features/cart", "src/components/common/DatePicker/": "features/date-picker",
                     "src/services/auth.service.ts": "features/auth", "app/Http/Controllers/OrderController.php": "app/order",
                     "app/models/user.rb": "app/user",
                     "src/hooks/useCart.ts": "features/cart", "src/services/": "features/<area>",
                     "src/services/index.ts": "features/<area>"})

    def test_a_monorepo(self):
        self.places({"packages/core/src/auth/": "packages/core/auth", "packages/core/": "packages/core",
                     "apps/web/src/pages/checkout/": "apps/web/checkout",
                     "packages/utils/src/dates.ts": "packages/utils", "common/src/money/": "common/money",
                     "apps/web/src/components/Cart.tsx": "apps/web/cart", "pkg/util/strings.go": "pkg/util",
                     "src/modules/billing/services/invoice.service.ts": "modules/billing"})

    def test_a_shared_library(self):
        self.places({"packages/utils/src/": "packages/utils", "libs/common/": "libs/common", "libs/auth/src/": "libs/auth",
                     "libs/common/src/lib/services/": "libs/common", "libs/shared/ui/": "libs/shared/ui",
                     "src/shared/": "features/shared", "src/common/": "features/common", "src/utils/": "features/utils",
                     "src/lib/http/": "features/http", "src/lib/": "features/<area>", "src/shared/index.ts": "features/shared",
                     "src/components/common/": "features/common", "src/shared/services/": "features/<area>",
                     "apps/web/src/helpers/": "apps/web/helpers", "packages/core/src/index.ts packages/core/src/utils/":
                     "packages/core", "src/billing/utils/": "billing", "src/utils/cart.ts src/components/cart/": "features/cart"})

    def test_a_jvm_tree(self):
        self.places({"src/main/java/com/acme/billing/": "billing", "src/test/java/com/acme/billing/InvoiceTest.java": "billing",
                     "src/main/kotlin/com/acme/orders/": "orders", "src/main/scala/billing/": "billing",
                     "src/main/java/com/acme/billing/service/InvoiceService.java": "billing",
                     "src/main/java/com/acme/controller/OrderController.java": "features/order",
                     "src/main/java/com/acme/App.java": "<area>",
                     "backend/ledger/src/main/java/com/acme/billing/": "backend/ledger/billing"})

    def test_the_top_of_the_source_and_the_places_of_other_kinds(self):
        self.places({"src/": "<area>", ".": "<area>", "src/worker.ts": "worker", "src/index.ts": "<area>",
                     "src/overview/": "features/overview", "src/architecture/services/": "features/architecture",
                     "src/api/orders/": "features/orders", "src/guides/editor/": "features/editor",
                     "src/features/cart/": "features/cart"})

    def test_several_sources_of_one_area(self):
        self.places({"src/components/cart/ src/services/cart.service.ts src/stores/cartStore.ts": "features/cart",
                     "src/auth/ src/auth/tokens/": "auth",
                     "packages/core/src/auth/ packages/core/src/session/": "packages/core/<area>",
                     "src/auth/ src/components/cart/": "<area>"})

    def test_a_layout_of_the_project_is_printed_as_it_is(self):
        self.write(".claude/project-config.json", json.dumps({"DOCS_LAYOUT": {"features": "docs/<app>/<area>.md"}}))
        self.places({"src/auth/": "<app>/<area>"})
        self.assertIn("features: docs/<app>/<area>.md\n", self.run_docs("places")[1])
        self.write(".claude/project-config.json", json.dumps({"DOCS_LAYOUT": {"api": "docs/<app>/api.md"}}))
        self.places({"src/auth/": "auth", "src/shop/api/": "features/api"})

    def test_the_document_an_area_has_is_named(self):
        def place(*paths):
            return self.run_docs("place", *paths)[1].splitlines()
        self.write("docs/features/auth.md", HEADER + BODY)
        self.assertEqual(place("src/auth/tokens/"), ["docs/auth/tokens.md", "exists: docs/features/auth.md"])
        self.assertEqual(place("src/auth/", "src/cart/"), ["docs/<area>.md"])  # it covers one of the two
        self.assertEqual(place("src/"), ["docs/<area>.md"])  # it covers a part
        self.write("docs/cart.md", HEADER.replace("src/auth/", "src/cart/").replace("service.ts", "cart.ts") + BODY)
        self.assertEqual(place("src/cart/", "src/cart/new/"), ["docs/cart.md", "exists: docs/cart.md"])

    def test_a_hand_written_document_at_the_place_is_not_overwritten(self):
        self.write("docs/cart.md", "# Cart\n\nWhom to call.\n")
        self.assertEqual(self.run_docs("place", "src/cart/")[1], "docs/features/cart.md\nthe project's own: docs/cart.md\n")

    def test_places_says_how_an_area_is_placed(self):
        out = self.run_docs("places")[1]
        self.assertIn("features: where the code is in the source tree", out)
        self.assertIn("guides: docs/guides/<topic>.md\n", out)

    def test_usage(self):
        self.assertEqual(self.run_docs("place", "../elsewhere/")[0], 2)
        with self.assertRaises(SystemExit):
            self.run_docs("place")


class Mirrored(Case):
    """Documents outside the fixed places that are found by their header or by the source they mirror."""

    def setUp(self):
        super().setUp()
        self.write("packages/core/src/TokenStore/store.ts", "x\n")
        self.write("packages/core/src/money/round.ts", "x\n")

    def test_a_document_with_the_header_is_found_anywhere(self):
        self.write("docs/shop/auth.md", self.text().replace("src/auth/", "src/cart/").replace("service.ts", "cart.ts"))
        self.assertIn("docs/shop/auth.md | sign-in", self.run_docs("index", "--for", "src/cart/cart.ts")[1])
        self.assertIn("2 documents", self.run_docs("check")[1])

    def test_a_free_form_document_covers_the_source_it_mirrors(self):
        self.write("docs/packages/core/token-store.md", "# Tokens\n\nHow they are kept: `store.ts`, `auth/service.ts`, `core/src/TokenStore/`.\n")
        self.write("docs/packages/core/src/money/round.md", "# Rounding (`round.ts`)\n")
        store = "docs/packages/core/token-store.md | Tokens: How they are kept: `store.ts`, `auth/service.ts`, `core/src/TokenStore/`. | free form\n"
        money = "docs/packages/core/src/money/round.md | Rounding (`round.ts`) | free form\n"
        for path, expected in (("packages/core/src/TokenStore/store.ts", store), ("packages/core/src/TokenStore", store),
                               ("packages/core/src/money/round.ts", money), ("packages/core", money + store),
                               ("src/token-store/a.ts", "no document: src/token-store/a.ts\n"),
                               ("packages/core/src/money/add.ts", "no document: packages/core/src/money/add.ts\n")):
            self.assertEqual(self.run_docs("index", "--for", path)[1], expected)
        self.assertIn("3 documents, 0 problems, 1 stale, 2 free form", self.run_docs("check")[1])

    def test_the_projects_own_documents_stay_so(self):
        self.write("package.json", "{}\n")
        self.write("src/index.ts", "x\n")
        self.write("specs/001-cart/spec.md", "# Spec\n")
        for name in ("notes/cart", "package", "index", "specs", "deploy"):
            self.write(f"docs/{name}.md", "# Mine\n")
        self.write("docs/deploy.md", "# Mine\n\n**Sources**: the wiki\n")  # one field is no header
        self.assertIn("and 5 of the project's own documents", self.run_docs("index")[1])
        self.assertIn("1 documents, 0 problems", self.run_docs("check")[1])

    def test_a_hand_written_document_with_the_name_of_a_source_directory(self):
        for path in ("src/deployment/config.ts", "src/test/setup.ts", "infra/main.tf", "scripts/deploy.sh", "Dockerfile.web",
                     "src/billing/invoice.ts", "src/billing/tax.ts", "src/main/java/com/acme/orders/Order.java"):
            self.write(path, "x\n")
        own = {"deployment": "Run `scripts/deploy.sh` with `Dockerfile.web`. The keys are in `src/deployment/config.ts`.",
               "test": "Start with `src/test/setup.ts`, then `npm test`.",
               "infra": "Terraform is in `infra/main.tf`: `terraform -chdir=infra apply`. Ask the team first.",
               "scripts": "Call `scripts/deploy.sh` from the root."}
        found = {"billing": "`invoice.ts` numbers, [tax](../src/billing/tax.ts) adds, src/cart/cart.ts calls them.",
                 "orders": "See `com/acme/orders/Order.java`."}
        for name, text in {**own, **found}.items():
            self.write(f"docs/{name}.md", f"# {name}\n\n{text}\n")
        project = pd.Project(self.root)
        self.assertEqual([doc.path for doc in project.others()], [f"docs/{name}.md" for name in sorted(own)])
        self.assertEqual([doc.path for doc in project.documents()], [DOC, "docs/billing.md", "docs/orders.md"])

    def test_an_area_at_the_top_of_a_tree_without_src(self):
        self.git("rm", "-rq", "src", "docs")
        self.write("billing/models.py", "x\n")
        self.write("docs/billing.md", "# Billing\n\n`billing/models.py` holds the invoice.\n")
        self.write("docs/orders.md", "# Orders\n")
        self.assertEqual([doc.path for doc in pd.Project(self.root).documents()], ["docs/billing.md"])

    def test_the_overview_and_the_architecture_mirror_nothing(self):
        self.write("src/overview/chart.ts", "x\n")
        self.write("docs/overview.md", "# Shop\n")
        self.assertEqual(self.run_docs("index", "--for", "src/overview/chart.ts")[1], "no document: src/overview/chart.ts\n")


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
        self.assertEqual([doc.path for doc in project.documents()], ["docs/packages/core/auth.md", DOC])  # by its header
        self.assertIn("docs/features/old.md", [doc.path for doc in project.others()])

    def test_an_unusable_layout_is_an_error(self):
        for layout in ([], {"feature": "docs/x/<a>.md"}, {"features": "wiki/<a>.md"}, {"features": "docs/../<a>.md"}, {"features": "docs/<a>"}):
            with self.assertRaises(pd.DocsError):
                self.places(layout).layout()


if __name__ == "__main__":
    unittest.main()
