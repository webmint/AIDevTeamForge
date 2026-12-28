"""The form of a rule in a new constitution (`rules()` of rule_text.py, `rules-for.py check`), and that an old one stays as it is.

Run: python3 tests/scripts/forge/test_rule_form.py
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(REPO, "scripts", "forge"))
import rule_text  # noqa: E402

with open(os.path.join(REPO, ".claude", "templates", "constitution.template.md"), encoding="utf-8") as handle:
    TEMPLATE = handle.read()
RULES = """- **R-1.** [convention] One rule. A second sentence.
  - An exception of it.

  ```ts
  const one = 1
  ```
#### Dates [convention]
- **R-2.** [convention] Another rule:
  | a | b |
  |---|---|
  | 1 | 2 |
"""


def filled(rules=RULES, head="**Format**: 2\n"):
    """The template with these rules in 2.1 and nothing to say elsewhere."""
    text = re.sub(r"\{\{[A-Z_]+\}\}", "x", TEMPLATE).replace("**Format**: 2\n", head)
    text = re.sub(r"(?m)^_(?:Run `/frg:constitute`|Details populated).*$", "None found.", text)
    text = re.sub(r"(?m)^<!--.*-->$", "These rules MUST be followed in every code change.", text)
    return text.replace("### 2.1 Layer Boundaries\nNone found.", f"### 2.1 Layer Boundaries\nThe layers, in a sentence.\n\n{rules}")


class TheReader(unittest.TestCase):
    def test_a_rule_is_the_item_and_all_that_is_indented_below_it(self):
        text = f"## 2. A\n\n{RULES}- no id\n- **BR-3 Names** [convention]: old shape\n**R-4.** at the margin, no item\n"
        rules = rule_text.rules(text, rule_text.blocks(text))
        self.assertEqual([rule.id for rule in rules], ["R-1", "R-2"])
        self.assertTrue(text[rules[0].start:rules[0].end].startswith("- **R-1.**"))
        self.assertTrue(text[rules[0].start:rules[0].end].rstrip().endswith("```"))
        self.assertTrue(text[rules[1].start:rules[1].end].endswith("| 1 | 2 |\n"))

    def test_the_sentence_of_a_rule_is_found_without_its_id(self):
        found = rule_text.blocks("- **R-5.** [convention] Never use the number type for amounts.\n")
        self.assertIn("Never use the number type for amounts", rule_text.whole(found, 0))


class Fixture(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root)
        subprocess.run(["git", "init", "-q", self.root], check=True)
        os.makedirs(os.path.join(self.root, ".claude", "templates"))
        shutil.copy(os.path.join(REPO, ".claude", "templates", "constitution.template.md"), os.path.join(self.root, ".claude", "templates"))

    def write(self, name, text):
        with open(os.path.join(self.root, name), "w", encoding="utf-8") as handle:
            handle.write(text)

    def run_it(self, text, mode="check", *more):
        self.write("constitution.md", text)
        done = subprocess.run([sys.executable, os.path.join(REPO, "scripts", "forge", "rules-for.py"), mode, *more, "--root", self.root],
                              capture_output=True, text=True)
        self.assertEqual(done.stderr, "")
        return done.returncode, done.stdout

    def finds(self, text, *signs):
        code, out = self.run_it(text)
        self.assertEqual(code, 1, out)
        for sign in signs:
            self.assertIn(sign, out)
        return out


class TheCheck(Fixture):
    def test_a_new_constitution_in_the_form_passes_and_its_rules_arrive(self):
        code, out = self.run_it(filled())
        self.assertEqual((code, "2 rules with an id" in out), (0, True), out)
        self.assertNotIn("old form", out)
        block = self.run_it(filled(), "select", "--files", "src/a.ts")[1]
        self.assertIn("- **R-1.** [convention] One rule. A second sentence.\n  - An exception of it.", block)

    def test_what_belongs_to_no_rule_is_a_problem(self):
        for extra in ("- a rule without an id\n", "\nA paragraph after the rules.\n", "\n| a |\n|---|\n| 1 |\n", "\n```ts\nconst a = 1\n```\n"):
            self.finds(filled(RULES + extra), "belongs to no rule", "indented below its rule")
        self.finds(filled("| a |\n|---|\n| 1 |\n\n" + RULES), "belongs to no rule: | a |")
        self.finds(filled("- a rule\n- another\n"), "§ 2.1: no rule in it has an id")

    def test_a_line_of_paths_that_no_agent_sees_is_a_problem(self):
        self.finds(filled("Applies to: `apps/x/**`\n\n" + RULES), "counts only as the first line below the heading")

    def test_ids_are_new_and_cited_ones_exist(self):
        self.finds(filled(RULES + "- **R-1.** A third.\n"), "R-1 is the id of line")
        self.finds(filled(RULES + "- **R-3.** As R-9 says, and UTF-8, and `R-8` in code.\n"), "R-9 is no rule")
        self.assertNotIn("R-8 is", self.run_it(filled(RULES + "- **R-3.** As R-9 says, and `R-8` in code.\n"))[1])

    def test_the_numbered_sections_stay(self):
        self.finds(filled().replace("### 2.2 File Organization", "### 2.2 Folders"), "2.2 File Organization")
        self.assertEqual(self.run_it(filled().replace("## 2. Architecture Rules [project-specific]", "## 2. Architecture Rules (NON-NEGOTIABLE)"))[0], 0)

    def test_the_pattern_of_the_map_finds_the_ids(self):
        profile = {"enforcementMap": {"doc": "constitution.md", "heading": "## Enforcement Map", "rulePattern": r"^\*\*(R-\d+)\.", "lintConfigs": [],
                                      "gateFiles": []}}
        self.write(".claude/quality-profile.json", json.dumps(profile))
        text = filled() + "\n## Enforcement Map\n\n| Rule | Enforcement |\n|---|---|\n| R-1 | `review-only` |\n| R-7 | `review-only` |\n"
        self.finds(text, "does not find R-1, R-2", "R-7 is no rule")
        profile["enforcementMap"]["rulePattern"] = r"^- \*\*([A-Z]{1,4}-\d+)\.\*\*"
        self.write(".claude/quality-profile.json", json.dumps(profile))
        self.assertEqual(self.run_it(text.replace("R-7", "R-2"))[0], 0)
        with open(os.path.join(REPO, ".claude", "commands", "frg", "constitute.md"), encoding="utf-8") as handle:
            self.assertIn(profile["enforcementMap"]["rulePattern"], handle.read())

    def test_a_date_and_a_pattern_without_a_file_are_only_named(self):
        code, out = self.run_it(filled("- **R-1.** Since 2026-01-02 (PROJ-12) one rule.\n").replace("The layers, in", "Applies to: `apps/x/**`\n\nThe layers, in"))
        self.assertEqual(code, 0, out)
        self.assertRegex(out, r"note: .*R-1 names a date")
        self.assertRegex(out, r"note: § 2\.1: `Applies to:` apps/x/\*\* matches no file")

    def test_the_old_form_is_never_a_problem_whatever_stands_in_it(self):
        for rules in ("- [convention] a rule\n\n```\n## hidden\n```\n", RULES + RULES + "- none\n\n```ts\ncode\n```\n", "**BR-2 Stock** [x]: see BR-9\n"):
            code, out = self.run_it(filled(rules, head=""))
            self.assertEqual(code, 0, out)
            self.assertIn("information: old form", out)
            self.assertIn("delivered as they stand", out)
        self.assertEqual(self.run_it("# Mine\n\n## 1. structure\n- a rule\n")[0], 0)

    def test_the_line_counts_only_above_the_first_section(self):
        self.assertEqual(self.run_it(filled("- a rule\n\n**Format**: 2\n", head=""))[0], 0)

    def test_the_template_shows_the_form_the_check_accepts(self):
        example = TEMPLATE.split("## Rule Tags", 1)[1].split("```\n")[1]
        self.assertEqual(self.run_it(filled(re.sub(r"<[^>]+>", "words", example)))[0], 0)
        self.assertNotIn("[enforced]", TEMPLATE)

    def test_that_no_section_names_its_files_is_said_when_the_rules_are_large(self):
        large = "## 2. A\n\n### 2.1 X\n\n- " + "word " * 14000 + "\n\n### 2.2 Y\n\n- b\n"
        for text, said in ((large, True), (large.replace("### 2.2 Y\n", "### 2.2 Y\n\nApplies to: `src/**`\n"), False), ("## 2. A\n\n- b\n", False)):
            code, out = self.run_it(text)
            self.assertEqual((code, "no section of constitution.md says for which files" in out), (0, said), out)
        os.environ["FORGE_RULES_TOKENS"] = "35000"  # a raised limit costs the same in every agent
        self.addCleanup(os.environ.pop, "FORGE_RULES_TOKENS", None)
        out = self.run_it(large)[1]
        self.assertIn("/frg:constitute applies-to", out)
        self.assertNotIn("over the limit", out)


class TheLines(Fixture):
    """`scope`: the `Applies to:` lines of an existing constitution, and what agents get then."""
    OLD = ("# C\r\n\n## 2. Rules\n\n### 2.1 Api\n- API-LINE  \n\n#### 2.1.1 Deep\n\n- DEEP-LINE\n\n### 2.2 Page\n\n\n- PAGE-LINE\n\n"
           "### Loose\n- LOOSE-LINE\n\n### 2.3 All\n```\n### 2.1 Api\n```\n- ALL-LINE\n### 2.4 Last\n- no newline at the end")
    ASKED = ("2.1=api/**", "2.2=web/**/*.{ts,vue},ui/**")

    def setUp(self):
        super().setUp()
        for name in ("api/a.ts", "web/p.vue", "ui/u.ts", "db/d.sql"):
            os.makedirs(os.path.join(self.root, os.path.dirname(name)), exist_ok=True)
            self.write(name, "x\n")

    def write(self, name, text):
        with open(os.path.join(self.root, name), "w", encoding="utf-8", newline="") as handle:
            handle.write(text)

    def text(self):
        with open(os.path.join(self.root, "constitution.md"), encoding="utf-8", newline="") as handle:
            return handle.read()

    def block(self, *files):
        done = subprocess.run([sys.executable, os.path.join(REPO, "scripts", "forge", "rules-for.py"), "select", "--root", self.root, "--files", *files],
                              capture_output=True, text=True, check=True)
        return done.stdout

    def test_without_write_it_only_says_what_each_file_loses(self):
        code, out = self.run_it(self.OLD, "scope", *self.ASKED, "--files", "db/d.sql", "api/a.ts")
        self.assertEqual((code, self.text()), (0, self.OLD), out)
        lost = out.split("db/d.sql: ")[1].split("api/a.ts: ")
        for name in ("§ 2.1 Api", "§ 2.1.1 Deep", "§ 2.2 Page"):
            self.assertIn(name, lost[0])
        self.assertNotIn("2.1", lost[1].split("no longer gets")[1].split("\n§")[0])
        self.write("build.json", "{}")
        reach = self.run_it(self.OLD, "scope", *self.ASKED)[1].split("§ 2.2 would not reach: ")[1]
        for name in ("api/a.ts", "db/d.sql", "build.json", "constitution.md"):
            self.assertIn(name, reach)
        self.assertNotIn("ui/u.ts", reach)

    def test_only_the_lines_are_new(self):
        code, out = self.run_it(self.OLD, "scope", *self.ASKED, "Loose=docs/**", "--write")
        self.assertEqual((code, "byte for byte" in out), (0, True), out)
        self.assertIn("docs/** matches no file", out)
        new = self.text()
        self.assertEqual(new.count("Applies to: "), 3)
        for added in ("\nApplies to: `api/**`\n\n", "\nApplies to: `web/**/*.{ts,vue}`, `ui/**`\n", "\nApplies to: `docs/**`\n\n"):
            self.assertIn(added, new)
            new = new.replace(added, "", 1)
        self.assertEqual(new, self.OLD)

    def test_windows_line_ends_stay(self):
        old = self.OLD.replace("\r\n", "\n").replace("- PAGE-LINE", "- PAGE\u2028LINE").replace("\n", "\r\n")
        code, out = self.run_it(old, "scope", *self.ASKED, "--write")
        self.assertEqual((code, "byte for byte" in out), (0, True), out)
        new = self.text()
        self.assertEqual(new.replace("\r\n", "").count("\n"), 0)
        self.assertEqual(new.replace("\r\nApplies to: `api/**`\r\n\r\n", "", 1).replace("\r\nApplies to: `web/**/*.{ts,vue}`, `ui/**`\r\n", "", 1), old)

    def test_who_gets_a_section_then(self):
        self.assertEqual(self.run_it(self.OLD, "scope", *self.ASKED, "--write")[0], 0)
        for file, gets in (("api/a.ts", "API DEEP"), ("api/new/n.ts", "API DEEP"), ("web/new.vue", "PAGE"), ("web/x.css", ""), ("ui/new.ts", "PAGE"), ("db/d.sql", "")):
            out = self.block(file)
            for line in ("API", "DEEP", "PAGE"):
                self.assertEqual(f"{line}-LINE" in out, line in gets.split(), (file, line))
            self.assertIn("ALL-LINE", out)  # no line: every file
        both = self.block("api/a.ts", "ui/u.ts")
        self.assertTrue("API-LINE" in both and "PAGE-LINE" in both)

    def test_what_cannot_be_placed_writes_nothing(self):
        lined = self.OLD.replace("### 2.2 Page\n", "### 2.2 Page\n\nApplies to: `ui/**`\n")
        for text, asked, sign in ((self.OLD, "9.9=api/**", "no section"), (lined, "2.2=web/**", "has a line already"), (self.OLD, "2.1=", "no pattern"),
                                  (self.OLD + "\n### Loose\n- b\n", "Loose=api/**", "2 sections"), (self.OLD, "2.1=the backend", "not read as patterns")):
            code, out = self.run_it(text, "scope", asked, "--write")
            self.assertEqual((code, sign in out, self.text()), (1, True, text), out)


if __name__ == "__main__":
    unittest.main()
