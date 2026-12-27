"""Tests for scripts/forge/rules-for.py and rules-arrived.py (stdlib unittest; Python 3.9+).

Run: python3 -m unittest discover -s tests/scripts/forge -p 'test_rules_*.py' -v
"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
SCRIPT = os.path.join(REPO, "scripts", "forge", "rules-for.py")
ARRIVED = os.path.join(REPO, "scripts", "forge", "rules-arrived.py")
spec = importlib.util.spec_from_file_location("rules_for", SCRIPT)
rules_for = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rules_for)

TEXT = """# Constitution

> Amendment 2026-01-01: HISTORY-LINE

## 1. Project Identity

IDENTITY-LINE

## 2. Architecture Rules

### 2.0 System Invariants

- INVARIANT-LINE

## 3. Code Quality Standards

### 3.1 Type Safety

- TYPES-LINE

#### 3.1.1 API

Applies to: `apps/api/**`

- API-LINE

#### 3.1.2 Web

Applies to: `apps/web/**/*.{ts,vue}`, `packages/ui/**`

- WEB-LINE

```
# a comment in a fence, not a heading
```

### 3.6 Design Principles [universal]

- UNIVERSAL-LINE

## 4. Patterns

### 4.2.1 NEVER Do

- NEVER-LINE

## 5. Domain Rules

### 5.4 Open Questions

- OPEN-LINE

## 6. Workflow Rules

### 6.1 Minimal Changes

- WORKFLOW-LINE

## Appendix A

APPENDIX-LINE
"""


def numbers(sections):
    return [s.number for s in sections]


class SelectTest(unittest.TestCase):
    def setUp(self):
        self.sections = rules_for.parse(TEXT)

    def block(self, paths, limit=10000):
        return rules_for.render(self.sections, paths, limit, "/p")

    def test_documentation_is_copied_and_pending_decisions_are_only_named(self):
        sections = rules_for.parse(TEXT + "\n## 6. W\n\n### 6.4 Documentation\n\n- DOC-LINE\n\n"
                                          "## 5. D\n\n### 5.5 Pending Design Decisions\n\n- PENDING-LINE\n")
        out = rules_for.render(sections, ["apps/api/a.ts"], 10000, "/p")
        self.assertIn("DOC-LINE", out)
        self.assertNotIn("PENDING-LINE", out)
        self.assertIn("§ 5.5 Pending Design Decisions (not copied)", out)

    def test_path_picks_area_and_untagged_sections(self):
        out = self.block(["apps/api/src/a.ts"])
        for line in ("INVARIANT-LINE", "TYPES-LINE", "API-LINE", "UNIVERSAL-LINE", "NEVER-LINE"):
            self.assertIn(line, out)
        self.assertNotIn("WEB-LINE", out)
        self.assertIn("no file above matches them: § 3.1.2", out)

    def test_history_and_appendices_are_never_copied_and_what_is_not_copied_is_named(self):
        out = self.block(["apps/api/src/a.ts", "apps/web/src/b.vue"])
        for line in ("HISTORY-LINE", "IDENTITY-LINE", "OPEN-LINE", "APPENDIX-LINE"):
            self.assertNotIn(line, out)
        self.assertIn("WORKFLOW-LINE", out, "a chapter 6 rule about code is copied")
        for named in ("§ 1 Project Identity", "§ 5.4 Open Questions", '"Appendix A"'):
            self.assertIn(named, out.split("Not copied")[1].split("\n")[0])

    def test_workflow_only_and_further_chapters(self):
        text = TEXT + "\n## 6. W\n\n### 6.7 Commit Messages\n\n- COMMIT-LINE\n\n## 8. Security\n\n- SEC-LINE\n"
        out = rules_for.render(rules_for.parse(text), ["apps/api/a.ts"], 10000, "/p")
        self.assertIn("SEC-LINE", out)
        self.assertNotIn("COMMIT-LINE", out)
        self.assertIn("§ 6.7 Commit Messages", out)

    def test_unnumbered_headings_lose_nothing(self):
        text = ("## 3. Q\n\n### 3.1 Types\n\n- A-LINE\n\n#### Detail\n\n- B-LINE\n\n### Naming\n\n- C-LINE\n\n"
                "## Security\n\n- D-LINE\n")
        out = rules_for.render(rules_for.parse(text), ["a/b.py"], 10000, "/p")
        for line in ("A-LINE", "B-LINE", "C-LINE", "D-LINE"):
            self.assertIn(line, out)

    def test_an_inline_triple_backtick_does_not_swallow_the_headings(self):
        text = "## 2. A\n\n### 2.0 I\n\n```npm test```\n\n### 2.1 Api\n\nApplies to: `apps/api/**`\n\n- API-LINE\n"
        self.assertEqual([x.number for x in rules_for.parse(text)], ["2", "2.0", "2.1"])

    def test_applies_to_lines_as_people_write_them(self):
        for written, path in (("`apps/api/**` (REST only)", "apps/api/a.ts"),
                              ("`apps/api/**` and `packages/db/**`", "packages/db/a.sql"),
                              ("`.github/workflows/**`", ".github/workflows/ci.yml"),
                              ("`src/{*.ts,*.vue}`", "src/a.vue"), ("apps/web/*.{ts,vue}", "apps/web/a.vue"),
                              ("`apps/api`", "apps/api/src/a.ts"), ("apps/api/** and apps/web/**", "apps/web/a.ts"),
                              ("`./src/**`", "src/a.ts")):
            section = rules_for.parse(f"## 2. A\n\n### 2.1 X\n\nApplies to: {written}\n\n- R\n")[1]
            self.assertTrue(rules_for.matches(section.tags, [path]), (written, section.tags))
        section = rules_for.parse("## 2. A\n\n### 2.1 X\n\nApplies to: the backend\n\n- R\n")[1]
        self.assertEqual(section.tags, [], "no usable pattern: for every file")

    def test_a_task_that_names_no_code_file_gets_the_general_rules_and_the_area_list(self):
        out = self.block([])
        self.assertIn("INVARIANT-LINE", out)
        self.assertNotIn("API-LINE", out)
        self.assertIn("- § 3.1.1 API: apps/api/**", out)
        self.assertIn('rules-for.py" section <number>', out)

    def test_sizes_name_the_patterns_over_the_limit(self):
        lines = rules_for.sizes(self.sections, [], 20)
        self.assertTrue(any(x.startswith("apps/api/**:") and "over by" in x and "left out" in x for x in lines), lines)

    def test_sizes_name_a_code_block_that_hides_rules(self):
        def lines(text):
            with tempfile.TemporaryDirectory() as root:
                with open(os.path.join(root, "constitution.md"), "w", encoding="utf-8") as handle:
                    handle.write(text)
                done = subprocess.run([sys.executable, SCRIPT, "sizes", "--root", root], capture_output=True, text=True)
                self.assertEqual((done.returncode, done.stderr), (0, ""))
                return [x for x in done.stdout.splitlines() if x.startswith("code block")]
        self.assertEqual(lines(TEXT), [])
        unclosed = "## 2. A\n\n```ts\nx\n\n### 2.1 B\n\n- R\n\n### 2.2 C\n\n- R\n"
        self.assertEqual(lines(unclosed), ["code block of line 3 is never closed; taken for example text: line 6 `### 2.1 B`, line 10 `### 2.2 C`"])
        self.assertEqual(lines("## 2. A\n\n- R\n\n~~~\nx\n"), ["code block of line 5 is never closed"])
        # the missing end lets the next block's end close it
        swallowed = "## 2. A\n\n```\nx\n\n### 2.1 B\n\n```ts\ny\n```\n\n### 2.2 C\n\n- R\n"
        self.assertEqual(lines(swallowed), ["code block of line 3 holds a heading; taken for example text: line 6 `### 2.1 B`"])

    def test_brace_glob_and_double_star(self):
        self.assertIn("WEB-LINE", self.block(["apps/web/x.vue"]))
        self.assertIn("WEB-LINE", self.block(["packages/ui/src/deep/x.ts"]))
        self.assertNotIn("WEB-LINE", self.block(["apps/web/src/x.css"]))

    def test_over_the_limit_whole_sections_by_priority_and_the_rest_named_with_a_command(self):
        invariant = next(s for s in self.sections if s.number == "2.0")
        never = next(s for s in self.sections if s.number == "4.2.1")
        out = self.block(["apps/api/src/a.ts"], limit=invariant.tokens() + never.tokens())
        self.assertIn("INVARIANT-LINE", out)
        self.assertIn("NEVER-LINE", out)
        self.assertNotIn("UNIVERSAL-LINE", out)
        self.assertIn('§ 3.6 Design Principles [universal] (about', out)
        self.assertIn('python3 "/p/scripts/forge/rules-for.py" section <number>', out)

    def test_untagged_constitution_stays_within_the_limit(self):
        sections = rules_for.parse(TEXT.replace("Applies to:", "Scope:"))
        included, left, other = rules_for.select(sections, ["x/y.py"], 20)
        self.assertEqual(numbers(other), [])
        self.assertLessEqual(sum(s.tokens() for s in included), 20)
        self.assertTrue(left)

    def test_no_files_in_a_text_without_code(self):
        self.assertEqual(rules_for.code_files("Think about the plan in specs/001/plan.md", "/p"), [])


class DeliveredTest(unittest.TestCase):
    def copied(self, text):
        return [s.title for s in rules_for.parse(text) if rules_for.is_copied(s)]

    def test_domain_and_security_rules_are_copied_whatever_their_title(self):
        text = ("## 1. Project Identity\n\nx\n\n## 3. Quality\n\n### 3.8 Branch coverage\n\n- a\n\n"
                "## 5. Domain\n\n### 5.2 Order workflow\n\n- b\n\n## 6. Workflow Rules\n\n"
                "### 6.6 Project-Specific Workflow\n\n- c\n\n## 7. Security Rules\n\n- d\n\n"
                "## 8. Scaffolding Guide\n\n### 8.1 Layout\n\n- e\n")
        self.assertEqual(self.copied(text), ["Branch coverage", "Order workflow", "Security Rules"])

    def test_applies_to_prose_is_text_not_a_pattern(self):
        for line in ("all Node.js services", "TypeScript/JavaScript code", "all services. Never throw strings."):
            sections = rules_for.parse(f"## 3. Q\n\n### 3.1 A\n\nApplies to: {line}\n")
            self.assertEqual((sections[-1].tags, rules_for.is_copied(sections[-1])), ([], True), line)

    def test_an_unnumbered_heading_keeps_the_area_of_the_section_above_it(self):
        sections = rules_for.parse("## 3. Q\n\n### 3.1 Api\n\nApplies to: `apps/api/**`\n\n- a\n\n"
                                   "#### 3.1.1 X\n\n- b\n\n#### Naming\n\n- c\n")
        self.assertEqual(sections[-1].tags, ["apps/api/**"])
        self.assertIn(sections[-1], rules_for.under(sections, "3.1"))

    def test_a_product_name_in_the_file_list_does_not_hide_the_files(self):
        found = rules_for.code_files("## Files to Change\n- the Next.js config\n\n## Notes\n"
                                     "apps/web/next.config.ts\n", "/nowhere")
        self.assertIn("apps/web/next.config.ts", found)

    def test_a_new_file_with_spaces_in_the_file_list(self):
        with tempfile.TemporaryDirectory() as root:
            os.makedirs(os.path.join(root, "My App"))
            found = rules_for.code_files("## Files to Change\n- `My App/V M.swift`\n- `node tools/x.ts`\n"
                                         "- `a/b.ts, c/d.ts`\n", root)
        self.assertIn("My App/V M.swift", found)
        self.assertEqual([f for f in found if " " in f], ["My App/V M.swift"])

    def test_the_impact_and_area_sections_of_a_spec_are_file_lists(self):
        found = rules_for.code_files("## 4. Affected Areas\n| x | `apps/api/a.ts` |\n\n### File Impact\n"
                                     "| T | `apps/web/b.ts` |\n\n## Notes\nsrc/other.ts\n", "/nowhere")
        self.assertEqual(sorted(found), ["apps/api/a.ts", "apps/web/b.ts"])


class FilesTest(unittest.TestCase):
    def test_the_file_list_section_wins_over_the_rest_of_the_prompt(self):
        prompt = ("## Task\nsee apps/web/other.ts\n## Files to Change\n- `apps/api/src/new.service.ts` (new)\n"
                  "- apps/api/src/old.ts:12\n## Rules\nread .claude/commands/_test-rules.md and scripts/forge/x.py\n")
        self.assertEqual(rules_for.code_files(prompt, "/p"), ["apps/api/src/new.service.ts", "apps/api/src/old.ts"])

    def test_without_a_list_every_code_path_and_no_forge_file(self):
        prompt = "Review `apps/api/a.ts` and docs/x.md; checklist .claude/checklists/a.md; run scripts/forge/y.py"
        self.assertEqual(rules_for.code_files(prompt, "/p"), ["apps/api/a.ts"])

    def test_wrapper_mode_matches_from_the_source_repository_root(self):
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root)
        os.makedirs(os.path.join(root, "client", ".git"))
        found = rules_for.code_files(f"## Files\n- {root}/client/apps/api/a.ts\n", root)
        self.assertEqual(found, ["client/apps/api/a.ts", "apps/api/a.ts"])


    def test_names_in_the_forms_prompts_use(self):
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root)
        open(os.path.join(root, "main.py"), "w").close()
        for prompt, found in (("fix main.py please", "main.py"), ("## Files\n- setup.py\n", "setup.py"),
                              ("## Files\n- app/routes/$id.tsx\n", "app/routes/$id.tsx"),
                              ("see (apps/api/a.ts) now", "apps/api/a.ts"), ("<apps/api/a.ts>", "apps/api/a.ts"),
                              ("[apps/api/a.ts](apps/api/a.ts)", "apps/api/a.ts"),
                              ("apps/api/a.ts(12,5): error TS1", "apps/api/a.ts"), ("-src/a.ts", "src/a.ts"),
                              ("lib/b.mts", "lib/b.mts"), ("app/(shop)/page.tsx", "app/(shop)/page.tsx"),
                              (f"{root}/.claude/worktrees/w/apps/api/a.ts", "apps/api/a.ts")):
            self.assertEqual(rules_for.code_files(prompt, root), [found], prompt)
        self.assertEqual(rules_for.code_files("Use Node.js and read https://x.dev/a.js", root), [])


def document(rules, *sources):
    header = "# T\n\n**Covers**: x\n**Sources**: " + ", ".join(f"`{s}`" for s in sources) + "\n**Entry points**: none\n"
    return header + f"\n## Behaviour\n\nBEHAVIOUR-LINE\n\n## Rules\n\n{rules}\n\n## Flow\n\nSTEP-LINE\n"


class AreaDocumentsTest(unittest.TestCase):
    def setUp(self):
        self.root = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        self.write("constitution.md", TEXT)
        for path in ("src/orders/close.ts", "src/orders/lines.ts", "src/stock/count.ts", "src/new.ts", "src/orders/close.test.ts"):
            self.write(path, "x\n")
        self.sections = rules_for.parse(TEXT)

    def write(self, rel, text):
        path = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)

    def two_areas(self):
        self.write("docs/orders.md", document("- An order is closed when paid \u2014 `close` (`src/orders/close.ts`)\n- ORDER-RULE without a place",
                                              "src/orders/"))
        self.write("docs/api/stock.md", document("- STOCK-RULE", "src/stock/count.ts"))

    def block(self, *paths, **given):
        return rules_for.render(self.sections, list(paths), given.pop("limit", 10000), self.root, **given)

    def script(self, *args):
        return subprocess.run([sys.executable, SCRIPT, *args, "--root", self.root], capture_output=True, text=True)

    # What 1.82.0 printed for `src/new.ts` in a project with this constitution.
    BEFORE_AREAS = """## Project rules (added by Forge from constitution.md)

The constitution's own words, copied for the files of this task. Included: 5 of 7 sections with rules (§ 2.0, § 3.1, § 3.6, § 4.2.1, § 6.1).

Picked for: src/new.ts.

Left out because no file above matches them: § 3.1.1, § 3.1.2.

Not copied, read them in constitution.md when your task touches them: § 1 Project Identity, § 5.4 Open Questions, "Appendix A".


### 2.0 System Invariants

- INVARIANT-LINE

### 3.1 Type Safety

- TYPES-LINE

### 3.6 Design Principles [universal]

- UNIVERSAL-LINE

### 4.2.1 NEVER Do

- NEVER-LINE

### 6.1 Minimal Changes

- WORKFLOW-LINE
"""

    def test_without_an_area_document_nothing_changes(self):
        before = self.BEFORE_AREAS
        self.assertEqual(self.block("src/new.ts"), before)
        self.write("docs/orders.md", "# Orders\n\n## Rules\n\n- FREE-FORM in `close.ts`\n")
        self.write("docs/architecture.md", document("- LAYERS", "src/new.ts"))
        self.write("docs/overview.md", document("- PRODUCT", "src/new.ts"))
        self.assertEqual(self.block("src/new.ts"), before)
        self.assertEqual(rules_for.parts_for(self.sections, ["src/new.ts"], 10000, self.root, 15), rules_for.split_parts(before))

    def test_the_rules_of_the_touched_areas_follow_the_constitution(self):
        self.two_areas()
        out = self.block("src/orders/close.ts")
        self.assertIn("ORDER-RULE without a place", out)
        for absent in ("STOCK-RULE", "BEHAVIOUR-LINE", "STEP-LINE"):
            self.assertNotIn(absent, out)
        self.assertLess(out.index("UNIVERSAL-LINE"), out.index(rules_for.AREA_HEAD))
        self.assertLess(out.index(rules_for.AREA_HEAD), out.index("#### docs/orders.md\n"))
        for said in ("not confirmed by a person", "the code may be newer", "a question to the user, not a violation"):
            self.assertIn(said, out)
        self.assertIn("STOCK-RULE", self.block("src/stock/count.ts"), "an API document counts")

    def test_the_block_says_what_weight_a_confirmed_rule_has(self):
        self.two_areas()
        only_read = self.block("src/orders/close.ts")
        self.assertIn("not confirmed by a person", only_read)
        self.assertNotIn("[confirmed]", only_read)
        self.write("docs/orders.md", document("- [confirmed] AGREED-RULE\n- READ-RULE", "src/orders/"))
        block = self.block("src/orders/close.ts")
        self.assertRegex(block, r"marked `\[confirmed\]` .*binds like a rule of the constitution: breaking it is a violation of the constitution, unless the approved spec, plan or fix of this work changes it")
        self.assertRegex(block, r"other lines are read from the code.*not confirmed by a person.*a question to the user, not a violation")
        self.assertIn("- [confirmed] AGREED-RULE\n- READ-RULE", block)
        self.assertNotIn("[confirmed]", self.block("src/stock/count.ts"))

    def test_the_rules_an_approved_fix_changes_come_first(self):
        self.addCleanup(lambda: os.path.exists(wip) and os.remove(wip))
        wip = os.path.join(self.root, ".claude", "wip.md")
        os.makedirs(os.path.dirname(wip), exist_ok=True)
        text = "# WIP\n## %s\nType: change\n### Business Rules\n- drop, `docs/orders.md`\n  - today: OLD-WORDS\n"
        for head, there in (("Fix", True), ("Task", False)):
            with open(wip, "w", encoding="utf-8") as handle:
                handle.write(text % head)
            self.assertEqual("Approved by the user, `.claude/wip.md`" in self.block("src/orders/close.ts"), there)

    def test_the_rules_an_approved_work_changes_come_first(self):
        self.two_areas()
        page = "# T\n**Status**: %s\n\n## Business Rules\n- change, `docs/orders.md`\n  - today: OLD-WORDS\n  - new: NEW-WORDS\n\n## Choices\n- none\n"
        prompt = "Feature: specs/001-close/\nFiles: src/orders/close.ts, specs/<KEY>-x/spec.md"
        self.write("specs/001-close/spec.md", page % "Approved")
        self.assertEqual(rules_for.work_in(prompt), ["specs/001-close"])
        block = self.block("src/orders/close.ts", work=["specs/001-close"])
        self.assertRegex(block, r"### Business rules this work adds, changes or ends\n\nApproved by the user, `specs/001-close/spec\.md`\..*win over")
        self.assertLess(block.index("NEW-WORDS"), block.index("ORDER-RULE"))
        self.assertNotIn("## Choices", block)
        for status, text in (("Draft", page), ("Complete", page), ("Approved", page.split("- change")[0] + "none\n")):
            self.write("specs/001-close/spec.md", text % status)
            self.assertEqual(self.block("src/orders/close.ts", work=["specs/001-close", "specs/002-gone"]), self.block("src/orders/close.ts"))

    def test_uncovered_files_are_named_and_a_document_without_rules_covers(self):
        self.two_areas()
        self.write("docs/none.md", document("None found.", "src/new.ts"))
        out = self.block("src/orders/close.test.ts", "src/new.ts", "src/other/a.ts", "README.md", "test/b.ts")
        self.assertIn("In no area document, so look for their rules in the code: src/other/a.ts.\n", out)
        self.assertNotIn("docs/none.md", out)

    def test_a_file_in_two_documents_brings_both_and_a_link_one_step(self):
        self.two_areas()
        self.write("docs/closing.md", document("- CLOSING-RULE, see [stock](api/stock.md)", "src/orders/close.ts"))
        self.write("docs/api/stock.md", document("- STOCK-RULE, see [far](../far.md)", "src/stock/count.ts"))
        self.write("docs/far.md", document("- FAR-RULE", "src/far.ts"))
        out = self.block("src/orders/close.ts", "src/orders/lines.ts")
        order = [out.index(sign) for sign in ("- ORDER-RULE", "- CLOSING-RULE", "- STOCK-RULE")]
        self.assertEqual(order, sorted(order), "the one with more of the files first, a linked one last")
        self.assertNotIn("FAR-RULE", out)

    def test_folders_and_patterns_of_a_plan(self):
        self.two_areas()
        for path, found in (("src/orders/", {"ORDER"}), ("src/", {"ORDER", "STOCK"}), ("src/stock/*.ts", {"STOCK"}),
                            ("src/**/*.ts", {"ORDER", "STOCK"}), ("src/stock/*.sql", set()), ("src/orders/new.ts", {"ORDER"}),
                            ("src/stock/new.ts", set())):
            out = self.block(path)
            self.assertEqual({name for name in ("ORDER", "STOCK") if f"- {name}-RULE" in out}, found, path)

    def test_areas_have_their_own_room_and_whole_documents_are_left_out(self):
        self.two_areas()
        need = sum(s.tokens() for s in rules_for.select(self.sections, ["src/orders/close.ts"], 10000)[0])
        self.assertIn("- ORDER-RULE", self.block("src/orders/close.ts", limit=need), "a full constitution leaves them their room")
        self.write("docs/orders.md", document("- BIG " + "x" * 4 * rules_for.AREA_TOKENS, "src/orders/"))
        out = self.block("src/orders/close.ts", "src/stock/count.ts", limit=need)
        self.assertNotIn("- BIG", out)
        self.assertIn("- STOCK-RULE", out)
        self.assertIn('rules-for.py" section <document>`:\n- docs/orders.md (about', out)
        self.assertIn("- BIG", self.block("src/orders/close.ts", limit=need + 100), "what the constitution leaves is theirs too")

    def test_too_many_parts_cost_the_areas_first(self):
        text = "## 2. A\n\n" + "".join(f"### 2.{n} S\n\n- C{n}-LINE " + "word " * 700 + "\n\n" for n in range(1, 11))
        self.write("docs/orders.md", document("- ORDER-RULE " + "word " * 2000, "src/orders/"))
        sections = rules_for.parse(text)
        whole = rules_for.parts_for(sections, ["src/new.ts"], 16000, self.root, 15)
        out = "".join(rules_for.parts_for(sections, ["src/orders/close.ts"], 16000, self.root, len(whole)))
        self.assertNotIn("- ORDER-RULE", out)
        self.assertIn("- docs/orders.md (about", out)
        for n in range(1, 11):
            self.assertIn(f"C{n}-LINE", out)

    def test_a_prompt_without_files_lists_the_documents(self):
        self.two_areas()
        out = self.block()
        self.assertIn("section <document>`: docs/api/stock.md, docs/orders.md.\n", out)
        self.assertNotIn("ORDER-RULE", out)

    def test_wrapper_mode_finds_a_file_named_from_both_roots_once(self):
        shutil.rmtree(os.path.join(self.root, "src"))
        self.write("app/.git/HEAD", "")
        self.write("app/src/pay/a.ts", "x\n")
        self.write(".claude/project-config.json", json.dumps({"SOURCE_ROOT": "app"}))
        self.write("docs/pay.md", document("- PAY-RULE", "app/src/pay/"))
        for path in ("app/src/pay/a.ts", "src/pay/a.ts", "app/src/pay/new.ts"):
            self.assertIn("- PAY-RULE", self.script("select", "--files", path).stdout, path)
        out = self.script("select", "--files", "app/src/gone/b.ts").stdout
        self.assertIn("in the code: app/src/gone/b.ts.\n", out)
        self.assertIn("in the code: app/new.ts.\n", self.script("select", "--files", "app/new.ts").stdout, "at the top of the source")

    def test_unreadable_documents_cost_no_rule_of_the_constitution(self):
        self.two_areas()
        self.write(".claude/project-config.json", "{")
        out = self.block("src/orders/close.ts")
        self.assertIn("TYPES-LINE", out)
        self.assertIn("could not be read (", out)

    def test_one_unreadable_document_costs_only_its_own_rules(self):
        self.write("docs/orders.md", "# Orders\n")
        os.symlink("gone.md", os.path.join(self.root, "docs", "broken.md"))
        self.assertEqual(self.block("src/new.ts"), self.BEFORE_AREAS, "no structured document: nothing to report")
        self.two_areas()
        out = self.block("src/orders/close.ts")
        self.assertIn("- ORDER-RULE", out)
        self.assertIn("that could not be read, so their rules are missing here: docs/broken.md.\n", out)

    def test_a_source_root_that_is_gone_is_reported_only_with_area_documents(self):
        self.write(".claude/project-config.json", json.dumps({"SOURCE_ROOT": "gone"}))
        self.write("docs/orders.md", "# Orders\n\n## Rules\n\n- FREE-FORM\n")
        self.assertEqual(self.block("src/new.ts"), self.BEFORE_AREAS)
        self.two_areas()
        self.assertIn("could not be read (", self.block("src/new.ts"))

    def test_a_document_in_another_encoding_is_printed(self):
        self.two_areas()
        path = os.path.join(self.root, "docs/orders.md")
        with open(path, "rb") as handle:
            text = handle.read().replace(b"ORDER-RULE", b"ORDER-RULE caf\xe9")
        with open(path, "wb") as handle:
            handle.write(text)
        for args in (("select", "--files", "src/orders/close.ts"), ("section", "docs/orders.md")):
            done = self.script(*args)
            self.assertEqual((done.returncode, "ORDER-RULE caf?" in done.stdout), (0, True), done.stderr)
        self.assertIn("TYPES-LINE", self.script("select", "--files", "src/orders/close.ts").stdout)

    def test_no_section_of_the_constitution_and_still_the_areas(self):
        self.two_areas()
        out = rules_for.render([], ["src/orders/close.ts"], 10000, self.root)
        self.assertTrue(out.startswith(rules_for.MARKER + "\n"))
        self.assertIn("- ORDER-RULE", "".join(rules_for.split_parts(out)))

    def test_section_and_sizes_know_the_documents(self):
        self.two_areas()
        done = self.script("section", "docs/orders.md", "2.0")
        self.assertEqual((done.returncode, "ORDER-RULE" in done.stdout, "INVARIANT-LINE" in done.stdout), (0, True, True))
        self.assertEqual(self.script("section", "docs/gone.md").returncode, 2)
        self.assertIn("docs/orders.md", self.script("sizes").stdout.splitlines()[-1])
        self.assertNotIn("stock", self.script("sizes", "--files", "src/orders/close.ts").stdout)

    def test_arrival_of_a_document(self):
        self.two_areas()
        path = os.path.join(self.root, "t.jsonl")
        self.write("t.jsonl", json.dumps({"type": "user", "message": {"content": self.block("src/orders/close.ts")}}))
        for name, code in (("docs/orders.md", 0), ("docs/api/stock.md", 1), ("docs/gone.md", 1)):
            done = subprocess.run([sys.executable, ARRIVED, path, "--section", name, "--root", self.root], capture_output=True, text=True)
            self.assertEqual(done.returncode, code, done.stdout + done.stderr)
            self.assertIn("1 of 2 area documents (docs/orders.md)", done.stdout)


class CliTest(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root)
        self.constitution = os.path.join(self.root, "constitution.md")
        with open(self.constitution, "w") as handle:
            handle.write(TEXT)

    def run_script(self, *args, script=SCRIPT, stdin=""):
        return subprocess.run([sys.executable, script, *args, "--root", self.root], input=stdin, capture_output=True,
                              text=True)

    def test_section_prints_subsections(self):
        done = self.run_script("section", "3.1")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("API-LINE", done.stdout)
        self.assertIn("WEB-LINE", done.stdout)

    def test_missing_constitution_is_an_error_line(self):
        os.remove(self.constitution)
        done = self.run_script("prompt", stdin="apps/api/a.ts")
        self.assertEqual(done.returncode, 2)
        self.assertEqual(len(done.stderr.strip().splitlines()), 1)

    def transcript(self, *entries):
        path = os.path.join(self.root, "t.jsonl")
        with open(path, "w") as handle:
            handle.write("\n".join(json.dumps(e) for e in entries))
        return path

    @staticmethod
    def user(text):
        return {"type": "user", "message": {"content": text}}

    @staticmethod
    def tool(name, **given):
        return {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": name, "input": given}]}}

    def test_arrived_before_the_first_write(self):
        block = rules_for.render(rules_for.parse(TEXT), ["apps/api/a.ts"], 10000, self.root)
        path = self.transcript(self.user("task\n" + block), self.tool("Write", file_path="a.ts"))
        done = self.run_script(path, "--section", "3.1.1", script=ARRIVED)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)

    def test_not_arrived_when_read_only_after_a_shell_write(self):
        path = self.transcript(self.user("task"), self.tool("Bash", command="cat > a.ts <<'E'\nx\nE"), self.user(TEXT))
        done = self.run_script(path, script=ARRIVED)
        self.assertEqual(done.returncode, 1)
        self.assertIn("0 of", done.stdout)

    def test_a_hook_record_of_a_call_the_agent_made_does_not_count(self):
        record = {"type": "attachment", "attachment": {"type": "hook_success", "stdout": TEXT}}
        done = self.run_script(self.transcript(self.user("task"), record), script=ARRIVED)
        self.assertEqual(done.returncode, 1, done.stdout)

    def test_a_lost_part_is_not_arrived(self):
        rules = "".join(f"- RULE-{i} " + "word " * 40 + "\n" for i in range(150))
        with open(self.constitution, "w") as handle:
            handle.write("## 2. A\n\n### 2.0 I\n\n" + rules)
        with open(self.constitution) as handle:
            parts = rules_for.split_parts(rules_for.render(rules_for.parse(handle.read()), ["a/b.py"], 16000, self.root))
        self.assertGreater(len(parts), 2)
        whole = self.run_script(self.transcript(*[self.user(p) for p in parts]), script=ARRIVED)
        self.assertEqual(whole.returncode, 0, whole.stdout)
        lost = self.run_script(self.transcript(*[self.user(p) for p in parts[:-1]]), script=ARRIVED)
        self.assertEqual(lost.returncode, 1, lost.stdout)
        self.assertIn("is missing", lost.stdout)

    def test_a_section_read_by_the_agent_counts(self):
        path = self.transcript(self.tool("Bash", command="grep x f 2>/dev/null"), self.user("7\t- NEVER-LINE"),
                               self.tool("Edit", file_path="a.ts"))
        done = self.run_script(path, "--section", "4.2.1", script=ARRIVED)
        self.assertEqual(done.returncode, 0, done.stdout)


if __name__ == "__main__":
    unittest.main()
