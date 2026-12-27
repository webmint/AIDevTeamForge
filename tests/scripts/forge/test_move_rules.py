#!/usr/bin/env python3
"""Tests for scripts/forge/move-rules.py and rule_text.py (stdlib unittest; Python 3.9+). All names are invented."""
from __future__ import annotations

import importlib
import io
import os
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_project_docs import DOC, REPO, RulesCase  # noqa: E402

sys.path.insert(0, os.path.join(REPO, "scripts", "forge"))
mr = importlib.import_module("move-rules")
CART = "docs/features/cart.md"
PLACE = "`login` (`src/auth/service.ts`)"
CART_PLACE = "`cart` (`src/cart/cart.ts`)"
OLD = """# C

## 2. Layers

- Names follow BR-1.

## 5. Domain Rules

### 5.2 Business Rules
- **BR-1 Names** [convention \u2014 agreed in S9. See spec 3.]:
  - A name has a letter. It is never sold to anybody [convention: Q1].
  - Until spec 7 ships, a name is short.
- **BR-2 Carts**: a cart has one owner. It is
  kept for a day. **Never** longer.
- Carts are blue [extracted] (`src/cart/cart.ts`), `from code, not confirmed`.
- An order may:
  - be paid once;
  - be sent twice.
- **BR-3 Alone** [convention]: It is never sold to anybody.

| Term | Stock | Debt |
|---|---|---|
| order | none | `a \\| b` |
| return | plus | minus |

### 5.3 Notes

A note.
"""


class Case(RulesCase):
    def setUp(self):
        super().setUp()
        self.write("constitution.md", OLD)
        self.rules("- A name is trimmed" + self.PLACE)
        self.rules("- [confirmed] A cart was there \u2014 " + CART_PLACE, "- A cart is red", doc=CART)
        self.commit("old")

    def run_move(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = mr.main([*args, "--root", self.root])
        return code, out.getvalue() + err.getvalue()

    def listed(self, *rows, rest=True):
        commit = mr.git_read.commit(self.root, "HEAD")
        if rest:  # what a test does not name stays
            found = mr.chapter(mr.rule_text.blocks(self.text("constitution.md")))
            taken = {one for row in rows if "|" in row for one in row.split("|")[0].split()}
            stays = [p.address for b in found for p in b.sentences() if not {p.address, str(b.line)} & taken]
            rows = (*rows, *([" ".join(stays) + " | stays: later"] if stays else []))
        self.write(mr.LIST, "\n".join([f"from: {commit}", *rows]) + "\n")

    def ok(self, *args):
        code, out = self.run_move(*args)
        self.assertEqual(code, 0, out)
        return out

    def refused(self, said, verb="show"):
        before = self.text("constitution.md"), self.text(), self.text(CART)
        code, out = self.run_move(verb)
        self.assertEqual((code, said in out), (1, True), out)
        self.assertEqual((self.text("constitution.md"), self.text(), self.text(CART)), before)


class Listing(Case):
    def test_each_sentence_has_an_address(self):
        out = self.ok("sentences")
        for line in ("10 title | **BR-1 Names**: [convention \u2014 agreed in S9. See spec 3.]", "  11.1 | A name has a letter.",
                     "  11.2 | It is never sold to anybody. [convention: Q1]", "13.2 | It is kept for a day.", "13.3 | **Never** longer.",
                     "15.1 | Carts are blue (`src/cart/cart.ts`). | `from code, not confirmed`", "16 intro | An order may:",
                     "23 row | Term: order; Stock: none; Debt: `a \\| b`"):
            self.assertIn("\n" + line, out)
        self.assertNotIn("Names follow", out)
        self.assertIn("Names follow", self.ok("sentences", "--all"))
        self.assertEqual(self.text(".move-rules/.gitignore"), "*\n")

    def test_what_cannot_be_carried_out_is_refused_whole(self):
        good = f"11.1 | {PLACE}"
        for rows, said in (((DOC, good, f"99.1 | {PLACE}"), "99.1: no sentence"), ((DOC, f"10 | {PLACE}"), "10: no sentence"),
                           ((DOC, good, good), "11.1 is taken twice"), ((DOC, "11.1 | `login`"), "what decides it is written"),
                           ((DOC, "11.1 | `gone` (`src/auth/service.ts`)"), "symbol gone is not in"), (("docs/x.md", good), "no such document"),
                           ((DOC, f"11.1 15.1 | {PLACE}"), "two rules"), ((good,), "no document above"), ((DOC,), "no rule below it")):
            self.listed(*rows)
            self.refused(said)
        self.write("docs/free.md", "# Free\n")
        self.listed("docs/free.md", good)
        self.refused("no document of an area")

    def test_every_sentence_is_decided(self):
        self.listed(DOC, f"11.1 | {PLACE}", "12-23 | stays: waits", rest=False)
        self.refused("not decided, sentence by sentence: 11.2 24 28.1")
        self.listed(DOC, f"11.1 | {PLACE}", "11.2 | stays: waits", "12.1-28 | stays: waits", rest=False)
        self.ok("show")
        self.listed(DOC, f"11.1 | {PLACE}", "11-28 | stays: waits", rest=False)
        self.refused("11.1 is moved and stays")
        self.listed(DOC, f"11.1 | {PLACE}", "11.2-28 | stays:", rest=False)
        self.refused("no reason behind")

    def test_a_changed_constitution_is_refused(self):
        self.listed(DOC, f"11.1 | {PLACE}")
        self.write("constitution.md", OLD + "\nMine.\n")
        self.refused("somebody changed it", "move")

    def test_show_writes_nothing_and_says_what_stays(self):
        self.listed(DOC, f"11.1 | {PLACE}", f"13.1 | {PLACE}")
        before = self.text("constitution.md"), self.text()
        out = self.ok("show")
        self.assertEqual((self.text("constitution.md"), self.text()), before)
        self.assertIn(f"2 rules from 2 sentences: 2 to {DOC}", out)
        self.assertIn("- constitution.md:11: It is never sold to anybody.\n    11.2 loses the sentence in front of it", out)
        self.assertNotIn("in a table", out)
        self.write("constitution.md", OLD.replace("| order | none", "| the cart | none"))
        self.commit("a term")
        self.listed(DOC, f"13.1 | {PLACE}")
        self.assertIn("the term of a moved rule in a table, constitution.md:23: read each", self.ok("show"))
        self.assertIn("- constitution.md:13: **BR-2 Carts**: It is kept for a day. **Never** longer.", out)


class Moving(Case):
    def both(self):
        self.listed(DOC, f"11 | {PLACE}", f"12 | {PLACE}", CART, f"13.1 13.2 13.3 | {CART_PLACE}", f"15 | {CART_PLACE}", f"17 | {CART_PLACE}",
                    f"18 | {CART_PLACE}", f"23 | {CART_PLACE}", f"24 | {CART_PLACE}")

    def test_word_for_word_one_document_after_the_other(self):
        self.both()
        start = mr.git_read.commit(self.root, "HEAD")
        out = self.ok("move")
        self.assertIn(f"{DOC}: 2 rules from 3 sentences moved, not committed yet", out)
        self.assertIn(f"does it say the same? {DOC}:20: A name is trimmed", out)
        self.assertIn("\n".join(["## Rules\n", f"- [confirmed] **BR-1 Names**: A name has a letter. It is never sold to anybody. \u2014 {PLACE}",
                                 "  Agreed: [convention \u2014 agreed in S9. See spec 3.] [convention: Q1]", f"- [confirmed] Until spec 7 ships, a name is short. \u2014 {PLACE}", "- A name is trimmed"]), self.text())
        self.assertEqual(self.text("constitution.md"), OLD.replace(OLD[OLD.index("- **BR-1"):OLD.index("- **BR-2")], f"- **BR-1 Names**: now in `{DOC}`.\n"))
        held = self.text("constitution.md"), self.text()
        self.assertIn("not committed yet", self.ok("move"), "it waits for the commit")
        self.assertEqual((self.text("constitution.md"), self.text()), held)
        self.commit("one")
        self.ok("move")
        cart = self.text(CART)
        for line in (f"- [confirmed] **BR-2 Carts**: a cart has one owner. It is kept for a day. **Never** longer. \u2014 {CART_PLACE}", f"- Carts are blue (`src/cart/cart.ts`). \u2014 {CART_PLACE}",
                     f"- [confirmed] An order may: be paid once; \u2014 {CART_PLACE}", f"- [confirmed] An order may: be sent twice. \u2014 {CART_PLACE}",
                     f"- [confirmed] Term: order; Stock: none; Debt: `a \\| b` \u2014 {CART_PLACE}"):
            self.assertIn(line + "\n", cart)
        self.assertLess(cart.index("A cart was there"), cart.index("BR-2 Carts"))
        self.assertEqual(self.text("constitution.md").split("### 5.2 Business Rules\n")[1],
                         f"- **BR-1 Names**: now in `{DOC}`.\n- **BR-3 Alone** [convention]: It is never sold to anybody.\n\n### 5.3 Notes\n\nA note.\n")
        self.commit("two")
        self.assertRegex(self.ok("move"), r"All 2 documents(?s:.*)\n- 19\.1 28\.1 \| stays: later\n")
        self.assertIn("0 to repair", self.ok("check", "--base", start))
        self.assertEqual(self.run_docs("check")[0], 0)
        self.assertEqual(self.run_docs("rules", "--base", start)[0], 0)

    def test_a_stop_between_the_two_files_loses_nothing(self):
        self.both()
        self.ok("move")
        whole = self.text("constitution.md"), self.text()
        self.write("constitution.md", OLD)  # the document was written, the constitution not yet
        self.ok("move")
        self.assertEqual((self.text("constitution.md"), self.text()), whole)

    def test_changes_of_somebody_else_are_not_mixed_in(self):
        self.both()
        self.write(DOC, self.text() + "\nMine.\n")
        self.refused("not from this move", "move")

    def test_sources_and_an_empty_section(self):
        self.listed(DOC, f"28.1 | {CART_PLACE}")
        self.ok("move")
        self.assertIn("**Sources**: `src/auth/`, `src/cart/cart.ts`\n", self.text())
        self.assertNotIn("5.3 Notes", self.text("constitution.md"))
        self.ok("check")

    def test_what_stays_behind_a_title_keeps_its_space(self):
        self.listed(DOC, f"13.1 | {PLACE}", f"19.1 | {PLACE}")
        self.ok("move")
        self.assertIn("- **BR-2 Carts**: It is\n  kept for a day. **Never** longer.\n- Carts", self.text("constitution.md"))

    def test_a_title_leaves_with_its_table(self):
        self.write("constitution.md", "## 5. Domain Rules\n\n**Kinds:**\n\n| Kind | Days |\n|---|---|\n| red | 3 |\n\nA note.\n")
        self.commit("table")
        self.listed(DOC, f"7 | {PLACE}")
        self.ok("move")
        self.assertIn(f"- [confirmed] **Kinds:** Kind: red; Days: 3 \u2014 {PLACE}\n", self.text())
        self.assertEqual(self.text("constitution.md"), "## 5. Domain Rules\n\nA note.\n")
        self.ok("check")

    def test_nested_items_do_not_change_their_owner(self):
        self.write("constitution.md", "## 5. Domain Rules\n\n- A cart is red.\n- An order is paid.\n  - It is paid once.\n")
        self.commit("nested")
        self.listed(DOC, f"4 | {PLACE}")
        self.refused("5 is nested below 4")

    def test_line_ends_of_windows_stay(self):
        self.write("constitution.md", OLD.replace("\n", "\r\n"))
        self.write(DOC, self.text().replace("\n", "\r\n"))
        self.commit("windows")
        self.listed(DOC, f"11.1 | {PLACE}")
        self.ok("move")
        for path in ("constitution.md", DOC):
            self.assertEqual(self.text(path).count("\n"), self.text(path).count("\r\n"), path)


class Check(Case):
    """The second pair of eyes knows no list: what a person or a session did by hand is compared too."""

    def leave(self, *gone, add=""):
        text = OLD
        for part in gone:
            self.assertIn(part, text)
            text = text.replace(part, "", 1)
        self.write("constitution.md", text + add)

    def found(self, *said):
        code, out = self.run_move("check")
        self.assertEqual(code, 1, out)
        for one in said:
            self.assertIn(one, out)

    def test_nothing_left(self):
        self.assertEqual(self.ok("check"), "move-rules: no sentence left constitution.md\n")

    def test_words_added_to_a_moved_rule(self):
        self.leave("  - Until spec 7 ships, a name is short.\n")
        self.rules("- [confirmed] Until spec 7 ships, a name is short and blue" + self.PLACE, "- A name is trimmed" + self.PLACE)
        self.found(f"marked, but not only words of the constitution: {DOC}:17: and blue")

    def test_a_deleted_sentence_that_a_longer_one_contains(self):
        self.write("constitution.md", OLD + "\nA name has a letter. In every list a name has a letter and a digit.\n")
        self.commit("longer")
        self.write("constitution.md", self.text("constitution.md").replace("\nA name has a letter. In", "\nIn"))
        self.found("in no document: A name has a letter")

    def test_a_deleted_heading_that_is_the_rule(self):
        self.write("constitution.md", OLD + "\n### No name is ever sold\n")
        self.commit("heading")
        self.write("constitution.md", OLD)
        self.found("in no document: No name is ever sold")

    def test_the_same_sentence_under_two_rules(self):
        self.leave("It is never sold to anybody [convention: Q1].", "- **BR-3 Alone** [convention]: It is never sold to anybody.\n")
        lines = ["- [confirmed] It is never sold to anybody.", "  Agreed: [convention: Q1]", "- [confirmed] **BR-3 Alone**: It is never sold to anybody."]
        self.rules(*lines)
        self.ok("check")
        self.rules(*lines[1:])
        self.found("in no document (1 of 2): It is never sold to anybody")
        self.leave("It is never sold to anybody [convention: Q1].")
        self.rules(lines[0], lines[1], lines[0])
        self.found("twice: It is never sold to anybody: constitution.md,")

    def test_a_lost_sentence_whose_words_stand_elsewhere(self):
        self.leave("It is never sold to anybody [convention: Q1].")
        self.found("in no document: It is never sold to anybody (constitution.md:11 before)", "a tag is gone: [convention: Q1]")

    def test_the_mark(self):
        self.leave("  - Until spec 7 ships, a name is short.\n", "- Carts are blue [extracted] (`src/cart/cart.ts`), `from code, not confirmed`.\n")
        self.rules("- Until spec 7 ships, a name is short", "- [confirmed] Carts are blue (`src/cart/cart.ts`)")
        self.found(f"without the mark: {DOC}:17", f"marked, but it was `from code, not confirmed`: {DOC}:18")

    def test_a_sentence_that_is_no_rule_may_stand_in_another_document(self):
        self.leave("\nA note.\n")
        self.write("docs/roadmap.md", "# Roadmap\n\n- A note.\n")
        self.assertIn("outside Rules: A note: docs/roadmap.md:3", self.ok("check"))


if __name__ == "__main__":
    unittest.main()
