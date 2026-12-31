"""Forge's rules are in .claude/rules/forge.md, the project's facts in CLAUDE.md, and every citation names a section that is there.

Run: python3 -m unittest discover -s tests/templates -v
"""
import json
import os
import re
import subprocess
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RULES = ".claude/rules/forge.md"
TEMPLATE = ".claude/templates/CLAUDE.template.md"
STORAGE = ".claude/storage-rules.md"
SKIP = ("CHANGELOG.md", "PLAN-", "RESEARCH-", "tests/", "specs/", "bugs/")
MOVED = ("Workflow Commands", "Enforced Quality Gates", "Talking to the User", "Prompts for Agents", "Key Rules",
         "Artifact Storage", "Session Continuity")


def read(path):
    with open(os.path.join(REPO, *path.split("/")), encoding="utf-8") as handle:
        return handle.read()


def headings(path):
    return set(re.findall(r"^#{2,4} (.+?)\s*$", read(path), re.M))


def texts():
    done = subprocess.run(["git", "-C", REPO, "ls-files", "-co", "--exclude-standard"], capture_output=True, text=True, check=True)
    for path in done.stdout.split("\n"):
        if path.endswith((".md", ".py", ".sh", ".json")) and not path.startswith(SKIP) and os.path.isfile(os.path.join(REPO, path)):
            yield path, read(path)


class TheFile(unittest.TestCase):
    def test_it_loads_in_every_session_and_holds_no_project_value(self):
        text = read(RULES)
        self.assertTrue(text.startswith("# Forge Rules\n"), "frontmatter with `paths` would load it on demand only")
        self.assertNotIn("{{", text)
        self.assertLess(text.count("\n"), 200, "the size the Claude Code docs advise")

    def test_each_section_is_in_one_place(self):
        self.assertEqual([s for s in MOVED if s not in headings(RULES)], [])
        self.assertEqual(headings(RULES) & headings(TEMPLATE), set())

    def test_claude_md_points_to_it_and_keeps_what_the_project_knows(self):
        text = read(TEMPLATE)
        self.assertEqual(text.count(f"`{RULES}`"), 1)
        self.assertRegex(text, r"If you do not see them in your context, read that file now")
        for name in ("Project Overview", "Project Structure", "Development Commands", "Architecture", "Available Agents",
                     "Commit Convention", "Attribution", "References"):
            self.assertIn(name, headings(TEMPLATE))

    def test_the_numbers_of_the_rules_stay(self):
        text = read(RULES)
        always, never = text.split("### Always\n", 1)[1].split("### Never\n", 1)
        self.assertEqual(re.findall(r"^(\d+)\. ", always, re.M), [str(n) for n in range(1, 12)])
        self.assertEqual(re.findall(r"^(\d+)\. ", never.split("\n## ", 1)[0], re.M), [str(n) for n in range(1, 9)])
        self.assertIn("8. **Never change `constitution.md` or `CLAUDE.md` on your own**", never)

    def test_the_update_owns_it(self):
        patterns = json.loads(read(".claude/template-manifest.json"))["templateOwned"]["patterns"]
        self.assertEqual([p for p in patterns if p.startswith(".claude/rules")], [RULES])
        self.assertIn(RULES, read(".claude/template-checksums"))

    def test_delivered_rules_are_not_read_a_second_time(self):
        self.assertRegex(read(RULES), r"(?m)^1\. \*\*Constitution is law\*\*.*those under `## Project rules` in your context count as read")

    def test_the_project_has_a_place_for_its_own_rules(self):
        section = read(STORAGE).split("## Constitution and CLAUDE.md\n", 1)[1].split("\n## ", 1)[0]
        self.assertRegex(section, r"`\.claude/rules/<topic>\.md`; `update\.sh` never touches")


class Citations(unittest.TestCase):
    def test_every_cited_section_is_there(self):
        """`<file>` → "Section": the file has that heading, or that bold label."""
        homes = {"CLAUDE.md": TEMPLATE, "forge.md": RULES, "storage-rules.md": STORAGE}
        wrong, seen = [], {name: 0 for name in homes}
        for path, text in texts():
            for name, cited in re.findall(r"`(?:[\w./]*/)?(CLAUDE\.md|forge\.md|storage-rules\.md)` → \"([^\"]+)\"", text):
                seen[name] += 1
                home = read(homes[name])
                if cited not in headings(homes[name]) and f"**{cited}" not in home:
                    wrong.append(f"{path}: {name} → {cited}")
        self.assertEqual(wrong, [])
        self.assertGreater(seen["forge.md"], 25)

    def test_the_file_is_cited_by_its_path_from_the_root(self):
        self.assertEqual([path for path, text in texts() if re.search(r"(?<!\.claude/)\brules/forge\.md` →", text)], [])
        self.assertNotRegex(read("docs/setup-and-configuration.md"), r"CLAUDE\.md` calls it law")

    def test_no_text_looks_for_a_moved_section_in_claude_md(self):
        names = "|".join(sorted(MOVED + ("After a Compaction", "Context Guard", "Crash Recovery", "Delivery Mode", "Checks and Guards")))
        near = re.compile(rf"CLAUDE\.md`?(?:'s)? (?:→|rule|section) \"?(?:{names})|(?:{names})\"? (?:section |rule )?(?:in|of|(?:that every session )?load(?:s|ed) with) `?CLAUDE\.md", re.I)
        self.assertEqual([f"{path}: {m.group(0)}" for path, text in texts() for m in near.finditer(text)
                          if path != "tools/move_forge_rules.py"], [])

    def test_a_cited_rule_number_exists(self):
        text = read(RULES)
        always, never = text.split("### Always\n", 1)[1].split("### Never\n", 1)
        for path, body in texts():
            for kind, number in re.findall(r"\b(Always|Never) (\d+)\b", body):
                self.assertRegex(always if kind == "Always" else never, rf"(?m)^{number}\. \*\*", f"{path}: {kind} {number}")


class WhatTheRulesAdd(unittest.TestCase):
    def test_a_linked_pull_request_is_read_the_projects_way(self):
        rule = next(line for line in read(RULES).splitlines() if line.startswith("2. **Read and search first**"))
        self.assertRegex(rule, r"pull request of this repository.*`PR_VIEW_COMMAND` and `PR_DIFF_COMMAND` of `\.claude/project-config\.json`.*when they are set.*command")

    def test_a_text_that_says_it_was_cut_is_not_the_full_text(self):
        rule = next(line for line in read(RULES).splitlines() if line.startswith("- unless the command's full text appears"))
        self.assertRegex(rule, r"ends by saying that it was (?:cut|truncated).*is not the full text")
        self.assertNotRegex(rule, r"\d{2},?\d{3}")


class WhereWorkRuns(unittest.TestCase):
    def test_the_build_may_go_on_in_a_second_session(self):
        root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        for name in (".claude/rules/forge.md", "README.md", "docs/README.md", "docs/light-path.md", "docs/autonomous-mode.md",
                     "docs/feature-flow-build-to-finish.md", "DEVELOPMENT-STATUS.md"):
            with open(os.path.join(root, *name.split("/")), encoding="utf-8") as handle:
                self.assertNotRegex(handle.read(), r"runs in one session|task in one session|one session(?:,| with) one (?:plan )?page|behaviour, in one session|"
                                                   r"light-path\.md\) in one session|Nobody but this session", name)


if __name__ == "__main__":
    unittest.main()
