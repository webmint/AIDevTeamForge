"""tools/merge_derived.py brings an agent or CLAUDE.md up to its template and never loses a line of the project's.

Run: python3 -m unittest discover -s tests/tools -v
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TOOL = os.path.join(REPO, "tools", "merge_derived.py")
SOURCE, TARGET = ".claude/templates/agents/ops.template.md", ".claude/agents/ops.md"
OLD = """---
name: ops
model: {{MODEL}}
tools: Read, Edit, Write
---

You run {{NAME}}.

## Paths

{{PATHS}}

## Rules

1. Read the existing pipelines before you change one
2. Test every change in a branch before merging to {{BRANCH}}
3. Pin the versions of every dependency in the pipeline
4. Keep each pipeline short, for the developer who waits

- The pipeline runs on every push to {{BRANCH}} and on tags
"""
NEW = OLD.replace("tools: Read, Edit, Write", "tools: Read, Bash").replace(
    "3. Pin the versions of every dependency in the pipeline\n", "3. Pin the versions of every dependency in the pipeline by digest, never by tag\n").replace(
    "4. Keep each pipeline short, for the developer who waits\n", "4. Never print a secret\n").replace("- The pipeline runs on every push to {{BRANCH}} and on tags", "- The pipeline runs on every pull request")
CONFIG = {"MODEL": "sonnet", "NAME": "shop", "PATHS": "- `src/`", "BRANCH": "main"}


def filled(text, **values):
    for key, value in {**CONFIG, **values}.items():
        text = text.replace("{{%s}}" % key, value)
    return text


class MergeDerivedTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = temp.name
        self.template, self.project = os.path.join(temp.name, "template"), os.path.join(temp.name, "project")
        os.makedirs(self.template)
        self.git("init", "-q")
        self.write(self.template, ".claude/rules/forge.md", "# Rules\n")
        self.ship(OLD)
        self.ship(NEW)

    def git(self, *args):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args], cwd=self.template, check=True, capture_output=True)

    def ship(self, text):
        self.write(self.template, SOURCE, text)
        self.git("add", "-A")
        self.git("commit", "-qm", "c")

    @staticmethod
    def write(root, name, text):
        path = os.path.join(root, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)

    @staticmethod
    def read(root, name):
        with open(os.path.join(root, name), encoding="utf-8", newline="") as handle:
            return handle.read()

    def merge(self, mine, baseline=None, config=None, code=0, new=None):
        """(the merged file, the pairs left to the user, what the tool printed)."""
        config = {**CONFIG, **(config or {})}
        self.write(self.project, TARGET, mine)
        self.write(self.project, "base", filled(OLD) if baseline is None else baseline)
        if baseline == "":
            os.remove(os.path.join(self.project, "base"))
        self.write(self.root, "new", filled(self.read(self.template, SOURCE) if new is None else new, **config))
        self.write(self.root, "config", json.dumps(config))
        choices = os.path.join(self.root, "choices")
        if os.path.exists(choices):
            os.remove(choices)
        at = lambda name: os.path.join(self.root, name)
        done = subprocess.run([sys.executable, TOOL, self.template, self.project, SOURCE, TARGET, "--config", at("config"), "--baseline",
                               os.path.join(self.project, "base"), "--new", at("new"), "--choices", choices, "--backup", at("backup")], capture_output=True, text=True)
        self.assertEqual(done.returncode, code, done.stdout + done.stderr)
        pairs = [json.loads(line) for line in self.read(self.root, "choices").splitlines() if '"older"' not in line] if os.path.exists(choices) else []
        text, self.notes = self.read(self.project, TARGET), [one.get("note", "") for one in pairs]
        self.assertNotRegex(text, r"(?m)^(<<<<<<<|=======|>>>>>>>|\|\|\|\|\|\|\|)")
        return text, [(one["yours"], one["forges"]) for one in pairs], done.stdout

    def test_an_unedited_file_becomes_the_new_template(self):
        self.assertEqual(self.merge(filled(OLD))[:2], (filled(NEW), []))
        self.assertEqual(self.read(self.project, "base"), filled(NEW))

    def test_a_project_line_that_also_stands_in_the_baseline_stays(self):
        ours = "- The pipeline runs on pull requests only; a merge into `main` deploys"
        mine = filled(OLD).replace("- The pipeline runs on every push to main and on tags", ours)
        text, _, _ = self.merge(mine, baseline=mine)
        self.assertIn(ours, text)
        self.assertIn("4. Never print a secret", text)

    def test_a_project_line_in_the_baseline_that_the_template_never_touched_stays(self):
        ours = "1. Read the runbook of the house first"
        mine = filled(OLD).replace("1. Read the existing pipelines before you change one", ours)
        self.assertEqual(self.merge(mine, baseline=mine)[:2], (filled(NEW).replace("1. Read the existing pipelines before you change one", ours),
                                                              [(ours, "1. Read the existing pipelines before you change one")]))

    def test_added_lines_and_forges_changes_beside_them_need_nobody(self):
        mine = filled(OLD).replace("- The pipeline runs", "5. Deploys go through the release job\n6. Friday is no release day\n\n- The pipeline runs")
        text, pairs, _ = self.merge(mine)
        self.assertEqual(pairs, [])
        for line in ("5. Deploys go through the release job\n6. Friday is no release day\n", "4. Never print a secret\n\n5. Deploys", "on every pull request"):
            self.assertIn(line, text)

    def test_tools_are_the_projects_and_the_difference_is_asked_about(self):
        text, pairs, _ = self.merge(filled(OLD).replace("tools: Read, Edit, Write", "tools: Read, Edit, Write, mcp__figma__*"))
        self.assertIn("tools: Read, Edit, Write, mcp__figma__*\n", text)
        self.assertEqual(pairs, [("tools: Read, Edit, Write, mcp__figma__*", "tools: Read, Bash")])
        self.assertIn("Forge's list also has Bash", self.notes[0])
        self.assertIn("Forge no longer lists Edit, Write", self.notes[0])

    def test_a_key_of_the_frontmatter_stands_once_with_the_projects_value(self):
        self.ship(NEW.replace("tools:", "effort: high\ntools:"))
        mine = filled(NEW).replace("model: sonnet", "effort: low\nmodel: sonnet")
        text, pairs, _ = self.merge(mine, baseline=filled(NEW))
        self.assertEqual((text, pairs), (mine, [("effort: low", "effort: high")]))
        self.ship(NEW.replace("model: {{MODEL}}", "model: opus"))
        mine = filled(NEW).replace("model: sonnet\n", "").replace("tools: Read, Bash", "tools: Read, Bash\nmodel: haiku")
        text, pairs, _ = self.merge(mine, baseline=filled(NEW))
        self.assertEqual((text, pairs), (mine, [("model: haiku", "model: opus")]))

    def test_a_new_key_of_forge_arrives_and_a_deleted_one_stays_deleted(self):
        self.ship(NEW.replace("tools: Read, Bash", "effort: high\ntools: Read"))
        text, pairs, _ = self.merge(filled(NEW).replace("tools: Read, Bash\n", "color: blue\n"), baseline=filled(NEW))
        self.assertEqual(text, filled(NEW).replace("tools: Read, Bash\n", "effort: high\ncolor: blue\n"))
        self.assertEqual(pairs, [("", "tools: Read")])

    def test_brackets_and_lists_in_tools(self):
        for ours, now, also in (("tools: Read, Agent(worker, tester), Web", "tools: Read, Agent(worker, tester, lead)", "Agent(worker, tester, lead)"),
                                ("tools:\n  - Read\n  - Web", "tools: Read, Bash, Grep", "Bash, Grep")):
            with self.subTest(ours):
                self.ship(NEW.replace("tools: Read, Bash", now))
                mine = filled(NEW).replace("tools: Read, Bash", ours)
                text, pairs, _ = self.merge(mine, baseline=filled(NEW))
                self.assertEqual((text, pairs), (mine, [(ours, now)]))
                self.assertIn("Forge's list also has " + also, self.notes[0])

    def test_a_file_older_than_its_baseline_gets_what_it_missed(self):
        """An earlier updater saved the new template as the baseline and left the file as it was."""
        mine = filled(OLD).replace("2. Test every change in a branch", "2. Test each change in a branch") + "- Ours\n"
        text, pairs, said = self.merge(mine, baseline=filled(NEW))
        for line in ("4. Never print a secret\n", "by digest, never by tag\n", "2. Test each change in a branch", "- Ours\n"):
            self.assertIn(line, text)
        self.assertEqual(pairs, [])
        self.assertIn("OLDER|", said)
        ours = "4. Keep each pipeline short, or tell the developer who waits"
        text, pairs, _ = self.merge(mine.replace("4. Keep each pipeline short, for the developer who waits", ours), baseline=filled(NEW))
        self.assertIn(ours, text)
        self.assertEqual(pairs, [(ours, "4. Never print a secret")])

    def test_one_old_line_put_back_stays_and_is_asked_about(self):
        """Such a file is also the older version itself: whether the project wants the old line is not known."""
        self.ship(NEW.replace("4. Never print a secret", "4. Never print or store a secret"))
        self.assertEqual(self.merge(filled(NEW), baseline=filled(self.read(self.template, SOURCE)))[:2],
                         (filled(NEW), [("4. Never print a secret", "4. Never print or store a secret")]))

    def test_a_new_last_item_of_forge_comes_before_a_section_of_ours(self):
        self.ship(NEW + "- A failed run tells the team\n")
        section = "\n## Ours\n\n- Deploys by hand\n"
        for mine in (filled(OLD), filled(NEW)):
            self.assertEqual(self.merge(mine + section)[0], filled(NEW) + "- A failed run tells the team\n" + section)

    def test_a_field_written_anew_is_still_that_field(self):
        text, _, _ = self.merge(filled(OLD).replace("tools: Read, Edit, Write", "tools: Read, mcp__figma__*, mcp__tracker__*, mcp__browser__*"))
        self.assertIn("tools: Read, mcp__figma__*, mcp__tracker__*, mcp__browser__*\n", text)
        self.assertEqual(text.count("tools:"), 1)

    def test_no_line_is_composed_of_both_sides(self):
        ours = "3. Pin and list the versions of every dependency in the pipeline"
        text, pairs, _ = self.merge(filled(OLD).replace("3. Pin the versions of every dependency in the pipeline", ours))
        self.assertIn(ours + "\n", text)
        self.assertEqual(pairs, [(ours, "3. Pin the versions of every dependency in the pipeline by digest, never by tag")])

    def test_a_line_both_changed_in_one_place_keeps_ours_and_is_named(self):
        ours = "3. Pin the versions of every dependency in the pipeline by its tag"
        text, pairs, _ = self.merge(filled(OLD).replace("3. Pin the versions of every dependency in the pipeline", ours))
        self.assertIn(ours + "\n4. Never print a secret\n", text)
        self.assertEqual(pairs, [(ours, "3. Pin the versions of every dependency in the pipeline by digest, never by tag")])

    def test_a_line_the_project_deleted_stays_deleted(self):
        text, _, _ = self.merge(filled(OLD).replace("3. Pin the versions of every dependency in the pipeline\n", ""))
        self.assertNotIn("Pin the versions", text)
        self.assertIn("2. Test every change in a branch before merging to main\n4. Never print a secret\n", text, "its numbers are the project's")

    def test_a_newer_text_of_forge_carried_over_by_hand_is_asked_about(self):
        """The baseline is two releases old, and the project already took a line of the release between."""
        self.ship(NEW.replace("4. Never print a secret", "4. Never print or store a secret in the pipeline"))
        text, pairs, _ = self.merge(filled(OLD).replace("4. Keep each pipeline short, for the developer who waits", "4. Never print a secret"))
        self.assertIn("4. Never print a secret\n", text)
        self.assertEqual(pairs, [("4. Never print a secret", "4. Never print or store a secret in the pipeline")])

    def test_values_come_from_the_config_and_a_replaced_one_is_named(self):
        text, _, said = self.merge(filled(OLD), config={"BRANCH": "dev", "PATHS": "- `app/`"})
        self.assertIn("before merging to dev", text)
        self.assertIn("VALUE|2. Test every change in a branch before merging to main", said)
        text, pairs, said = self.merge(filled(OLD, PATHS="- `src/`\n- `lib/` (ours)"), config={"PATHS": "- `app/`"})
        self.assertIn("- `lib/` (ours)", text, "a value edited in the file is the project's later word")
        self.assertEqual(pairs, [])

    def test_forges_change_arrives_in_a_line_with_a_value_that_changed_too(self):
        self.ship(OLD.replace("You run {{NAME}}.", "You run {{NAME}}, and every pipeline that belongs to it."))
        self.ship(OLD.replace("You run {{NAME}}.", "You run {{NAME}}, and you know why each pipeline is there."))
        baseline = filled(OLD).replace("You run shop.", "You run the shop of Ann, and every pipeline that belongs to it.")
        mine = baseline.replace("the shop of Ann", "the shop")
        text, pairs, _ = self.merge(mine, baseline=baseline, config={"NAME": "the shop"})
        self.assertIn("You run the shop, and you know why each pipeline is there.", text)
        self.assertEqual(pairs, [])

    def test_a_value_that_only_the_file_still_has_stays(self):
        """The file was edited from an older config, and the baseline and the config hold other words."""
        text, _, _ = self.merge(filled(OLD, PATHS="- `src/` the shop\n- `lib/` the rest\n- `old/`"), baseline=filled(OLD, PATHS="- `src/`\n- `old/`"),
                                config={"PATHS": "- `src/` the shop\n- `lib/` the rest"})
        for line in ("- `src/` the shop", "- `lib/` the rest"):
            self.assertIn(line, text)

    def test_line_ends_and_the_last_one_stay(self):
        mine = filled(OLD).replace("\n", "\r\n")
        self.assertEqual(self.merge(mine)[0], filled(NEW).replace("\n", "\r\n"))
        self.assertEqual(self.merge(filled(OLD).rstrip("\n"))[0], filled(NEW).rstrip("\n"))

    def test_a_code_block_of_ours_stays_whole(self):
        block = "\n## Ours\n\n```\nmake deploy\n```\n"
        mine = filled(OLD).replace("- The pipeline runs on every push to main and on tags\n", "- The pipeline runs on every push to main and on tags\n" + block)
        self.assertTrue(self.merge(mine)[0].endswith("- The pipeline runs on every pull request\n" + block))

    def test_a_second_merge_changes_nothing(self):
        ours = "3. Pin the versions of every dependency in the pipeline by its tag"
        first = self.merge(filled(OLD).replace("3. Pin the versions of every dependency in the pipeline", ours) + "\n## Ours\n\n- Deploys by hand\n")[0]
        self.assertEqual(self.merge(first, baseline=filled(NEW))[:2], (first, []))

    def test_without_the_full_history_nothing_is_written(self):
        mine = filled(OLD) + "\n- Ours\n"
        full = self.template
        self.template = os.path.join(self.root, "shallow")
        subprocess.run(["git", "clone", "-q", "--depth", "1", "file://" + full, self.template], check=True, capture_output=True)
        text, pairs, said = self.merge(mine, code=1)
        self.assertEqual((text, pairs), (mine, []))
        self.assertIn("no full git history", said)
        self.template = full
        os.rename(os.path.join(full, ".git"), os.path.join(self.root, "gone"))
        self.assertEqual(self.merge(mine, code=1)[0], mine)

    def unchanged(self, added):
        """The template did not change: the file stays byte for byte. Then Forge adds a last line: ours stay whole."""
        for old, new in ((filled(NEW), NEW), (filled(NEW), NEW + "- A failed run tells the team\n")):
            self.ship(new + "\n")   # a last blank line is no difference
            mine = old + added
            text, _, _ = self.merge(mine, baseline=old)
            self.assertTrue(text.endswith(added), text)
            if new == NEW:
                self.assertEqual(text, mine)

    def test_fences_braces_and_rules_of_ours_stay(self):
        for block in ('\n## Deploy config\n\n```json\n{\n  "region": "eu"\n}\n```\n', "\n## Go\n\n```sh\ngo() {\n  make\n}\n```\n",
                      "\n---\n\n***\n\n[\n  1\n]\n", "\n## Twice\n\n- a\n- a\n\n\n- a\n"):
            with self.subTest(block):
                self.unchanged(block)

    def test_words_that_forge_once_shipped_stay_where_the_project_put_them(self):
        rule, other = "1. Read the existing pipelines before you change one\n", "2. Test every change in a branch before merging to main\n"
        text = filled(NEW)
        for name, mine in {
            "moved under a heading of ours": text.replace(rule, "").replace("## Rules\n", "## First of all\n\n" + rule + "\n## Rules\n"),
            "repeated in a section of ours": text + "\n## Ours\n\n" + rule,
            "in another order": text.replace(rule + other, other + rule),
            "put back": text.replace("4. Never print a secret\n", "4. Never print a secret\n5. Keep each pipeline short, for the developer who waits\n"),
            "put back word for word": text.replace("4. Never print a secret\n", "4. Keep each pipeline short, for the developer who waits\n"),
            "a section with a title of Forge's": text + "\n## Rules\n\n- Ours\n",
        }.items():
            with self.subTest(name):
                self.assertEqual(self.merge(mine, baseline=text)[:2], (mine, []))

    def test_a_line_of_ours_never_goes_under_another_heading_or_item(self):
        style = "## Style\n\n- Name every job after what it does\n- Short lines\n\n"
        old = OLD.replace("## Rules\n", style + "## Rules\n").replace("3. Pin the versions of every dependency in the pipeline\n", "3. Pin the versions of every dependency in the pipeline\n   - and of every image\n")
        self.ship(old)
        self.ship(OLD.replace("3. Pin the versions of every dependency in the pipeline\n", ""))
        ours = "- Jobs of the billing team start with `bil-`"
        for ours, mine, stays in ((ours, filled(old).replace("- Short lines\n", "- Short lines\n" + ours + "\n"), "## Style"),
                                  ("   - except in the sandbox", filled(old).replace("   - and of every image\n", "   - and of every image\n   - except in the sandbox\n"), "3. Pin the versions")):
            with self.subTest(ours):
                text, pairs, _ = self.merge(mine, baseline=filled(old))
                self.assertIn(ours + "\n", text)
                self.assertIn(stays, text)
                self.assertTrue(pairs)

    def test_a_line_rewritten_beyond_likeness_is_still_asked_about(self):
        text, pairs, _ = self.merge(filled(OLD).replace("4. Keep each pipeline short, for the developer who waits", "4. Ten minutes at most"))
        self.assertIn("4. Ten minutes at most\n", text)
        self.assertEqual(pairs, [("4. Ten minutes at most", "4. Never print a secret")])

    def test_a_new_rule_arrives_when_the_project_had_deleted_what_forge_deletes_too(self):
        """The new template is then the text most like the file; that is no sign that the project took it over."""
        gone = "3. Pin the versions of every dependency in the pipeline\n4. Keep each pipeline short, for the developer who waits\n"
        self.ship(OLD.replace(gone, "3. Never print a secret\n"))
        text, pairs, _ = self.merge(filled(OLD).replace(gone, ""))
        self.assertTrue("Never print a secret" in text or any("Never print a secret" in one[1] for one in pairs), text)

    def test_a_rule_that_may_never_have_arrived_is_asked_about(self):
        """The file took lines of a later version by hand, but not its new rule: nobody said whether on purpose."""
        rule = "- A failed run tells the team\n"
        self.ship(NEW + "- Cache what is slow\n" + rule + "- Sign every image\n")
        text, pairs, _ = self.merge(filled(NEW) + "- Cache what is slow\n- Sign every image\n")
        self.assertNotIn(rule, text)
        self.assertEqual(pairs, [("", rule.strip())])

    def test_a_value_is_not_replaced_when_the_baseline_was_edited(self):
        mine = filled(OLD).replace("1. Read the existing pipelines", "1. Read all pipelines")
        text, pairs, said = self.merge(mine, baseline=mine, config={"BRANCH": "dev"})
        self.assertIn("before merging to main", text)
        self.assertIn(("2. Test every change in a branch before merging to main", "2. Test every change in a branch before merging to dev"), pairs)
        self.assertNotIn("VALUE|", said)

    def test_a_new_section_of_forge_comes_after_our_last_items(self):
        self.ship(NEW + "\n## Reports\n\n- One line each\n")
        self.assertEqual(self.merge(filled(OLD) + "- Ours\n")[:2], (filled(NEW) + "- Ours\n\n## Reports\n\n- One line each\n", []))

    def test_a_file_without_a_saved_baseline_starts_from_the_nearest_shipped_text(self):
        mine = filled(OLD).replace("4. Keep each pipeline short, for the developer who waits\n", "").rstrip("\n") + "\n- Ours\n"
        text, pairs, _ = self.merge(mine, baseline="")
        self.assertIn("- The pipeline runs on every pull request\n- Ours\n", text)
        self.assertIn("by digest, never by tag\n", text)
        self.assertTrue(any("4. Never print a secret" in one[1] for one in pairs), "whether the project deleted it is not known")
        self.assertEqual(self.read(self.project, "base"), filled(NEW))
        own = "---\nname: ops\n---\n\nOur own agent of that name.\n"
        self.assertEqual(self.merge(own, baseline="", code=1)[0], own)

    def test_a_change_of_forge_in_claude_md_arrives_when_the_rules_move_out(self):
        """The saved baseline still has the rules; without them it is a text Forge shipped, and the start is known."""
        source, old = ".claude/templates/CLAUDE.template.md", "# C\n\nIntro.\n\n## Rules\n\n- Never guess\n\n## Links\n\n- [Memory](/memory.md)\n"
        new = "# C\n\nIntro.\n\nThe rules: `.claude/rules/forge.md`.\n\n## Links\n\n- [Memory](memory.md)\n"
        self.write(self.template, ".claude/rules/forge.md", "# Forge\n\n## Rules\n\n- Never guess\n")
        for text in (old, new):
            self.write(self.template, source, text)
            self.git("add", "-A")
            self.git("commit", "-qm", "c")
        sys.path.insert(0, os.path.join(REPO, "tools"))
        import merge_derived as tool
        mine = new.replace("](memory", "](/memory") + "- Ours\n"
        text, records, _ = tool.merge(self.template, source, "CLAUDE.md", mine, old, new, {})
        self.assertEqual((text, records), (new + "- Ours\n", []))

    def test_what_changes_is_saved_before(self):
        mine = filled(OLD) + "\n- Ours\n"
        self.merge(mine)
        self.assertEqual(self.read(self.root, "backup/" + TARGET), mine)
        self.assertEqual(self.read(self.project, "base"), filled(NEW))

    def test_the_last_check_refuses_a_merge_that_loses_or_moves_a_line(self):
        sys.path.insert(0, os.path.join(REPO, "tools"))
        import merge_derived as tool
        base, mine = ["# A", "", "- a", "", "# B", "", "- b"], ["# A", "", "- a", "- ours", "```", "x", "```", "", "", "# B", "", "- b", "- b"]
        self.assertEqual(tool.merge_lines(mine, base, base)[0], mine)
        spoil = {"a word": lambda out: [one for one in out if one != "- ours"], "a fence": lambda out: out[:4] + out[5:], "a blank line": lambda out: out[:7] + out[8:],
                 "a repeated line": lambda out: out[:-1], "the order": lambda out: out[:3] + ["```", "x", "```", "- ours"] + out[7:],
                 "the heading": lambda out: [one for one in out if one != "- ours"] + ["- ours"]}
        self.assertEqual(tool.lost(["```", "a", "ours", "```"], ["```", "a", "```"], [tool.Change(0, 1, []), tool.Change(2, 3, [])], ["a", "ours"]), "ours")
        join = tool.join
        self.addCleanup(setattr, tool, "join", join)
        for name, change in spoil.items():
            with self.subTest(name):
                tool.join = lambda *args, change=change: change(join(*args))
                with self.assertRaisesRegex(ValueError, "lost or moved"):
                    tool.merge_lines(mine, base, base)

    def test_the_nearest_shipped_text_of_an_edited_copy(self):
        self.write(self.root, "copy", OLD.replace("{{BRANCH}}", "dev"))
        done = subprocess.run([sys.executable, TOOL, "--nearest", self.template, SOURCE, os.path.join(self.root, "copy")], capture_output=True, text=True)
        self.assertEqual(done.stdout, OLD)


if __name__ == "__main__":
    unittest.main()
