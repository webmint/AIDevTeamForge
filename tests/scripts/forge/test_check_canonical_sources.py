#!/usr/bin/env python3
"""Tests for scripts/forge/check-canonical-sources.py and the profile keys canonicalSources and planningSources
(stdlib unittest; Python 3.9+).

A throwaway repository root holds a registry document and two source files, so paths, anchors and symbols can resolve
or fail on purpose. All concepts, paths and symbols are invented.

Run: python3 -m unittest discover -s tests/scripts/forge -v
"""
from __future__ import annotations

import importlib.util
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
SCRIPTS = os.path.join(REPO, "scripts", "forge")
sys.path.insert(0, SCRIPTS)
import quality_profile  # noqa: E402

_spec = importlib.util.spec_from_file_location("check_canonical_sources",
                                               os.path.join(SCRIPTS, "check-canonical-sources.py"))
checker = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(checker)

HEADING = "## 9. Registry"
HEADER = (
    "| Concept | Kind | Owner | Single definition | How to consume | Actor / axis of change | Contract | "
    "Consumers and copies | Status | Introduced by |\n|---|---|---|---|---|---|---|---|---|---|\n"
)
GOOD = (
    "| Total of an invoice | derived figure | billing | `src/billing/total.ts` `invoiceTotal` | call it | finance | "
    "`docs/arch.md#totals` | `src/report/view.ts` | single | spec 001 |\n"
    "| Tax rule | variation point | billing | none: two copies | target: one resolver | regulator; second "
    "implementation appeared | none | `src/report/view.ts` | copies 2; issue 7 | spec 002 |\n"
)


class RegistryBase(unittest.TestCase):
    def setUp(self) -> None:
        self.repo = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.repo)
        self.write("src/billing/total.ts", "export function invoiceTotal() {}\n")
        self.write("src/report/view.ts", "invoiceTotal();\n")
        self.set_rows(GOOD)
        self.profile = os.path.join(self.repo, ".claude", "quality-profile.json")
        self.set_profile({"canonicalSources": {"doc": "docs/arch.md", "heading": HEADING}})

    def set_profile(self, profile: dict) -> None:
        self.write(".claude/quality-profile.json", json.dumps(profile))

    def write(self, rel: str, text: str) -> None:
        path = os.path.join(self.repo, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)

    def set_rows(self, rows: str, header: str = HEADER) -> None:
        self.write("docs/arch.md", f"# Arch\n\n### Totals\n\ntext\n\n{HEADING}\n\nIntro.\n\n{header}{rows}\n## 10. Later\n")

    def run_check(self) -> tuple[int, str]:
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = checker.run(self.profile)
        return code, out.getvalue() + err.getvalue()


class RegistryCase(RegistryBase):
    def test_a_resolving_registry_passes(self) -> None:
        code, out = self.run_check()
        self.assertEqual(code, 0, out)
        self.assertIn("2 rows: derived figure 1, variation point 1", out)

    def test_a_missing_path_fails(self) -> None:
        self.set_rows(GOOD.replace("src/report/view.ts", "src/report/gone.ts", 1))
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("path `src/report/gone.ts` does not exist", out)

    def test_a_line_suffix_is_ignored_and_a_wrong_anchor_fails(self) -> None:
        self.set_rows(GOOD.replace("`src/report/view.ts` | single", "`src/report/view.ts:1-2` | single")
                      .replace("#totals", "#gone"))
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("anchor `#gone` not found in docs/arch.md", out)
        self.assertNotIn("view.ts:1-2", out)

    def test_a_symbol_missing_from_its_file_fails(self) -> None:
        self.set_rows(GOOD.replace("`invoiceTotal`", "`invoiceSum()`"))
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("symbol `invoiceSum` not found in src/billing/total.ts", out)

    def test_unknown_kind_duplicate_concept_and_no_evidence_fail(self) -> None:
        rows = GOOD + "| Total of an invoice | gadget | x | none | x | x | x | nothing | open | spec 3 |\n"
        self.set_rows(rows)
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("Total of an invoice: listed twice", out)
        self.assertIn("unknown kind `gadget`", out)
        self.assertIn("no existing path cited as evidence", out)

    def test_a_none_row_needs_a_status_and_a_variation_point_needs_an_axis(self) -> None:
        self.set_rows(GOOD.replace("regulator; second implementation appeared", "—").replace("copies 2; issue 7", ""))
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("Tax rule: a variation point names its confirmed axis", out)
        self.assertIn("Tax rule: no single definition and no status", out)

    def test_an_empty_registry_passes_but_a_heading_without_a_table_does_not(self) -> None:
        self.set_rows("")
        code, out = self.run_check()
        self.assertEqual(code, 0)
        self.assertIn("ok (0 rows: empty registry", out)
        self.set_rows("", header="")
        code, out = self.run_check()
        self.assertEqual(code, 2)
        self.assertIn("no registry table under", out)

    def test_missing_columns_and_a_missing_heading(self) -> None:
        self.set_rows("| Total | derived figure | x |\n", header="| Concept | Kind | Owner |\n|---|---|---|\n")
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("missing column: single definition", out)
        self.write("docs/arch.md", "# Arch\n")
        self.assertEqual(self.run_check()[0], 2)

    def test_an_unset_key_prints_one_line_and_passes(self) -> None:
        for profile in ({"canonicalSources": {}}, {}):
            self.set_profile(profile)
            for kwargs in ({}, {"concepts": True}, {"pattern": "tax"}):
                code, out = self.run_lookup(**kwargs)
                self.assertEqual(code, 0, out)
                self.assertEqual(out.splitlines(), ["canonical-sources: canonicalSources is unset in the binding; "
                                                    "no registry to check or look up"])

    def test_a_wrong_type_is_unusable_and_a_missing_profile_is_unset(self) -> None:
        self.set_profile({"canonicalSources": ["docs/arch.md"]})
        self.assertEqual(self.run_check()[0], 2)
        os.remove(self.profile)
        code, out = self.run_check()
        self.assertEqual((code, out.strip()), (0, "canonical-sources: no .claude/quality-profile.json; run python3 scripts/forge/quality_profile.py init"))

    def run_lookup(self, **kwargs) -> tuple[int, str]:
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = checker.run(self.profile, **kwargs)
        return code, out.getvalue() + err.getvalue()

    def test_concepts_lists_one_line_per_row(self) -> None:
        code, out = self.run_lookup(concepts=True)
        self.assertEqual(code, 0, out)
        self.assertEqual(out.splitlines(), ["Total of an invoice | derived figure", "Tax rule | variation point"])

    def test_rows_prints_matching_rows_with_the_header(self) -> None:
        code, out = self.run_lookup(pattern="TAX")
        self.assertEqual(code, 0, out)
        lines = out.splitlines()
        self.assertEqual(len(lines), 2)
        self.assertTrue(lines[0].startswith("| Concept | Kind |"))
        self.assertIn("| Tax rule | variation point |", lines[1])
        self.assertIn("no matching row", self.run_lookup(pattern="shipping")[1])
        self.assertEqual(self.run_lookup(pattern="(")[0], 2)

    def test_lookup_does_not_run_the_check(self) -> None:
        self.set_rows(GOOD.replace("src/report/view.ts", "src/report/gone.ts", 1))
        self.assertEqual(self.run_lookup(concepts=True)[0], 0)


FORM_HEADER = (
    "| Concept | Kind | Single definition | Status | Forbidden form |\n|---|---|---|---|---|\n"
)
FORM_ROWS = (
    "| Money scale | shared helper | `src/money.ts` `MONEY_SCALE` | single | "
    "`re:\\bround\\([^)]*, 2\\)` `re:SCALE = 2\\|toFixed\\(2\\)` `in:src/*.ts` `in:!*.spec.ts` `src/legacy/` |\n"
    "| Invoice total | derived figure | `src/billing/total.ts` `invoiceTotal` | single | |\n"
)


class ForbiddenFormTests(RegistryBase):
    def setUp(self) -> None:
        super().setUp()
        self.write("src/money.ts", "export const MONEY_SCALE = 2;\n")
        self.write("src/price.ts", "const a = 1;\nconst b = round(x, 2);\n")
        self.write("src/price.spec.ts", "expect(round(x, 2)).toBe('1.00');\n")
        self.write("src/legacy/old.ts", "const PRICE_SCALE = 2;\n")
        self.write("docs/notes.ts", "round(x, 2)\n")
        self.set_rows(FORM_ROWS, header=FORM_HEADER)
        self.git("init", "-q")
        self.git("add", "-A")
        self.git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "base")

    def git(self, *args: str) -> None:
        import subprocess
        subprocess.run(["git", "-C", self.repo, *args], check=True, capture_output=True)

    def run_forbidden(self, base: str | None = None) -> tuple[int, str]:
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = checker.run(self.profile, forbid=True, base=base)
        return code, out.getvalue() + err.getvalue()

    def test_the_check_accepts_the_column_and_an_escaped_pipe(self) -> None:
        code, out = self.run_check()
        self.assertEqual(code, 0, out)

    def test_a_path_of_any_characters_is_a_path_when_it_exists(self) -> None:
        for path in ("src/my page/money.ts", "src/(shop)/money.ts", "src/my page/[id]/money.ts"):
            with self.subTest(path):
                self.write(path, "export const MONEY_SCALE = 2;\nconst c = round(x, 2);\n")
                self.git("add", "-A")
                self.set_rows(FORM_ROWS.replace("`src/money.ts`", f"`{path}`"), header=FORM_HEADER)
                code, out = self.run_check()
                self.assertEqual(code, 0, out)
                self.assertNotIn(path + ":", self.run_forbidden()[1])
                os.remove(os.path.join(self.repo, path))
        self.assertEqual(self.run_check()[0], 1)

    def test_an_invalid_pattern_fails_the_check(self) -> None:
        self.set_rows(FORM_ROWS.replace("`re:SCALE", "`re:(SCALE"), header=FORM_HEADER)
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("Money scale: forbidden form `re:(SCALE = 2|toFixed\\(2\\)` is not a valid regex", out)

    def test_matches_outside_the_definition_and_the_allowed_paths(self) -> None:
        code, out = self.run_forbidden()
        self.assertEqual(code, 1)
        lines = out.splitlines()
        self.assertEqual(lines[0], "src/price.ts:2 Money scale | const b = round(x, 2);")
        self.assertEqual(lines[-1], "canonical-sources: forbidden forms: 1 match(es); 1 of 2 rows have a form")
        self.assertEqual(len(lines), 2)  # not money.ts (definition), legacy/ (allowed), *.spec.ts, docs/ (in:)

    def test_base_limits_the_scan_to_changed_files_and_tags_the_lines(self) -> None:
        self.write("src/price.ts", "const a = 1;\nconst b = round(x, 2);\nconst c = n.toFixed(2);\n")
        self.write("src/new.ts", "const s = PRICE_SCALE = 2;\n")
        self.write("src/other.ts", "const d = round(y, 2);\n")  # untracked at base too: every line added
        self.git("add", "src/other.ts")
        self.git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "other")
        code, out = self.run_forbidden(base="HEAD")
        self.assertEqual(code, 1)
        self.assertEqual(out.splitlines()[:3], ["src/new.ts:1 added Money scale | const s = PRICE_SCALE = 2;",
                                                "src/price.ts:2 kept Money scale | const b = round(x, 2);",
                                                "src/price.ts:3 added Money scale | const c = n.toFixed(2);"])
        self.assertIn("3 match(es) in the files changed since HEAD", out)

    def test_no_column_and_no_match_pass(self) -> None:
        self.set_rows(GOOD)
        code, out = self.run_forbidden()
        self.assertEqual(code, 0, out)
        self.assertIn("0 match(es); 0 of 2 rows have a form", out)

    def test_a_bad_base_is_unusable(self) -> None:
        code, out = self.run_forbidden(base="nope")
        self.assertEqual(code, 2)
        self.assertIn("git diff", out)


PLAN_REGISTRY = (
    "| Concept | Kind | Single definition | Status |\n|---|---|---|---|\n"
    "| Typed decimal text | shared helper | `src/decimal.ts` `parseDecimalText` `DECIMAL_TEXT_PRESETS` `order` | single |\n"
)
PLAN_MAP = """# Plan

## Reuse Map

| New symbol or concept | Search | Hits (file:line) | Registry row | Decision |
|---|---|---|---|---|
| `fitsDigits` | digits | `decimal.ts:28` `DECIMAL_TEXT_PRESETS` | — | new, because the presets parse typed text |
| weight preset | presets | `DECIMAL_TEXT_PRESETS` | — | extend `DECIMAL_TEXT_PRESETS` with a weight entry |
| volume parse | presets | `parseDecimalText` | Typed decimal text | new adapter in the row |
| limits | limits | `productForm.ts:148` | "Typed decimal text" (not this concept) | extend `isPriceWithinLimits` |
| sort | sort | `order` in `list.ts:3` | — | new sort helper |
| price digits | digits | `parseDecimalText` | Typed decimal text | extend `decimal.ts`. `parseDecimalText` is not reused, because a preset rejects `1.500` |
| column fit | split | `productForm.ts:150` | — | Not `parseDecimalText`: the value is already a decimal string |
| typed weight | presets | `parseDecimalText` | — | reuse `parseDecimalText()`, not a new parser |
| weight digits | digits | `DECIMAL_TEXT_PRESETS` | — | new local check. user: keep it, the column is not typed text (2026-11-30) |

### Copies and Hubs

| Group or hub | Copies or edits | Touched by | Decision |
|---|---|---|---|
| the five `save_and_post_<type>` bodies | 5 new copies of one template | database task | accepted copies: a layer guard |
| hub 7/10 `guards.sql` | 2 edits | database task | hub edit stays: hand-kept list |
| `repostAvailable` and its refusal | 2 copies | core task | not a copy: below the threshold |
| e2e setup | 7 | — | not edited |
| page object finders | 3 | e2e task | seam task before the e2e task |
| status binding | 1 copy edited | view task | not a copy |
| per-type wrappers | 4 | view task | accepted. user: keep the copies (2026-11-30) |
| card errors | 4 | view task | consolidated: `fieldError` |
| test clones | 2 copies | test task | 2 copies; the edit lies outside the copied lines |

### Next
"""


class PlanRowTests(RegistryBase):
    def setUp(self) -> None:
        super().setUp()
        self.write("src/decimal.ts", "export const DECIMAL_TEXT_PRESETS = {}; export function parseDecimalText() {} order\n")
        self.set_rows(PLAN_REGISTRY.split("\n", 2)[2], header="| Concept | Kind | Single definition | Status |\n|---|---|---|---|\n")
        self.write("specs/plan.md", PLAN_MAP)
        self.write("specs/history.md", "### Q-1 Keep the wrappers? (/plan HARD GATE, 2026-11-30)\nA: keep\n")

    def run_plan(self, path: str) -> tuple[int, str]:
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = checker.run(self.profile, plan=path)
        return code, out.getvalue() + err.getvalue()

    def test_lists_a_registered_hit_the_decision_passes_over_and_a_declined_concept(self) -> None:
        code, out = self.run_plan(os.path.join(self.repo, "specs/plan.md"))
        self.assertEqual(code, 1, out)
        lines = out.splitlines()
        self.assertIn("registered `DECIMAL_TEXT_PRESETS` (Typed decimal text) in the hits; decision: new, because", lines[0])
        self.assertIn("registered concept (Typed decimal text) named as not this one", lines[1])
        self.assertIn("price digits | registered `parseDecimalText` (Typed decimal text) turned down", lines[2])
        self.assertIn("column fit | registered `parseDecimalText` (Typed decimal text) turned down", lines[3])
        self.assertIn("the five `save_and_post_<type>` bodies | 5 copies kept; decision: accepted copies", lines[4])
        self.assertIn("`repostAvailable` and its refusal | 2 copies kept", lines[5])
        self.assertEqual(lines[-1], "canonical-sources: 4 Reuse Map row(s) of 9 pass over a registered definition; "
                                    "2 Copies and Hubs row(s) keep copies")
        self.assertNotIn("weight digits", out)
        self.assertNotIn("per-type wrappers", out)
        self.assertNotIn("hub 7/10", out)
        self.assertNotIn("e2e setup", out)
        self.assertNotIn("page object finders", out)
        self.assertNotIn("card errors", out)
        self.assertNotIn("test clones", out)

    def test_a_plain_word_is_no_symbol_and_a_named_row_counts_as_use(self) -> None:
        _code, out = self.run_plan(os.path.join(self.repo, "specs/plan.md"))
        self.assertNotIn("sort", out)
        self.assertNotIn("weight preset", out)
        self.assertNotIn("volume parse", out)
        self.assertNotIn("typed weight", out)

    def test_an_answer_recorded_under_the_frg_name_counts(self) -> None:
        self.write("specs/history.md", "### Q-1 Keep the wrappers? (/frg:plan HARD GATE, 2026-12-17)\nA: keep\n")
        _code, out = self.run_plan(os.path.join(self.repo, "specs/plan.md"))
        self.assertNotIn("weight digits", out)
        self.assertNotIn("per-type wrappers", out)

    def test_a_user_marker_without_a_recorded_answer_does_not_count(self) -> None:
        os.remove(os.path.join(self.repo, "specs/history.md"))
        _code, out = self.run_plan(os.path.join(self.repo, "specs/plan.md"))
        self.assertIn("weight digits", out)
        self.assertIn("per-type wrappers | 4 copies kept", out)

    def test_copy_count_and_skip_edges(self) -> None:
        rows = ("| new-hub `routes.ts` | 3 edits | task 2 | hub edit stays |\n"
                "| second | 1 → 2 (this plan adds the second) | task 1 | accepted |\n"
                "| sum | 1 existing + 1 new | task 1 | accepted |\n"
                "| words | five | task 1 | accepted |\n"
                "| guard | 5 | task 1 | accepted copies: a layer guard, which is not edited |\n"
                "| no reuse | 2 | task 1 | reuse not possible: different layer |\n")
        self.write("specs/edge.md", "# Plan\n\n### Copies and Hubs\n\n| Group | Copies | Touched by | Decision |\n"
                   "|---|---|---|---|\n" + rows)
        _code, out = self.run_plan(os.path.join(self.repo, "specs/edge.md"))
        self.assertNotIn("new-hub", out)
        for listed in ("second | 2 copies", "sum | 2 copies", "words | 5 copies", "guard | 5 copies", "no reuse | 2 copies"):
            self.assertIn(listed, out)

    def test_copy_rows_need_no_registry(self) -> None:
        self.write("specs/plain.md", "# Plan\n\n### Copies and Hubs\n\n| Group | Copies | Touched by | Decision |\n"
                   "|---|---|---|---|\n| two forms | 2 copies | form task | not a copy: different screens |\n")
        os.remove(self.profile)
        code, out = self.run_plan(os.path.join(self.repo, "specs/plain.md"))
        self.assertEqual(code, 1, out)
        self.assertIn("two forms | 2 copies kept", out)
        self.assertIn("no registry (no quality profile)", out)

    def test_no_reuse_map_and_a_missing_plan(self) -> None:
        self.write("specs/empty.md", "# Plan\n\nNo map.\n")
        code, out = self.run_plan(os.path.join(self.repo, "specs/empty.md"))
        self.assertEqual(code, 0, out)
        self.assertIn("the plan has no Reuse Map table", out)
        self.assertEqual(self.run_plan(os.path.join(self.repo, "specs/none.md"))[0], 2)


class ProfileKeyTests(unittest.TestCase):
    def setUp(self) -> None:
        self.repo = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.repo)
        with open(os.path.join(self.repo, "plan.md"), "w", encoding="utf-8") as handle:
            handle.write("# Plan\n")

    def problems(self, profile: dict) -> list[str]:
        return quality_profile.validate(profile, repo=self.repo)

    def test_valid_keys_pass(self) -> None:
        profile = {"planningSources": ["plan.md"], "canonicalSources": {"doc": "plan.md", "heading": "## R"}}
        self.assertEqual(self.problems(profile), [])

    def test_missing_files_and_unknown_keys_fail(self) -> None:
        found = self.problems({"planningSources": ["gone.md"], "canonicalSources": {"doc": "gone.md", "extra": 1}})
        self.assertIn("planningSources: gone.md does not exist", found)
        self.assertIn("canonicalSources.doc: gone.md does not exist", found)
        self.assertIn("canonicalSources.heading: expected a non-empty str", found)


if __name__ == "__main__":
    unittest.main()
