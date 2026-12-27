"""Where business rules live and how one changes: the commands, the templates and the script say the same.

Run: python3 -m unittest discover -s tests/templates
"""
import importlib.util
import os
import re
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def read(*path):
    with open(os.path.join(REPO, *path), encoding="utf-8") as handle:
        return handle.read()


def command(name):
    return read(".claude", "commands", *name.split("/"))


_spec = importlib.util.spec_from_file_location("project_docs", os.path.join(REPO, "scripts", "forge", "project-docs.py"))
docs = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(docs)

WRITING = command("_writing.md").split("\n## Business Rules\n", 1)[1].split("\n## Plans\n", 1)[0]


class TheSection(unittest.TestCase):
    def test_the_form_shown_is_the_one_the_script_reads(self):
        entries, wrong = docs.agreed(WRITING.split("```markdown\n", 1)[1].split("```", 1)[0])
        self.assertEqual(([entry.kind for entry in entries], wrong), (["add", "change", "drop"], []))

    def test_the_spec_the_light_plan_and_the_fix_have_it(self):
        for name, heading in (("frg/specify.md", "## 3a. Business Rules"), ("_light-plan.md", "## Business Rules"), ("_fix-change.md", "### Business Rules")):
            text = command(name)
            self.assertIn(f"\n{heading}\n", text, name)
            self.assertIn('`_writing.md` → "Business Rules"', text, name)
            self.assertIsNotNone(docs.agreed_text(f"{heading}\nnone\n"), name)

    def test_the_user_reads_the_exact_words_in_the_message(self):
        self.assertRegex(WRITING, r"the message that asks for it holds every entry in its exact words, .*the words of today; no entry: one line")
        self.assertRegex(command("frg/light.md"), r"last the business rules, each word for word as in the plan, a changed or ended one with its words of today, or that there are none")
        approval = command("_approval.md")
        self.assertRegex(approval, r"the number of items and, for a spec, its business rules \(`_writing\.md`")
        self.assertRegex(approval, r"(?m)^- \*\*Spec sections\*\*.*business rules that are added, changed or ended, word for word")

    def test_only_a_confirmed_rule_that_changes_is_a_question_of_its_own(self):
        source = read("scripts", "forge", "project-docs.py")
        self.assertIn("so it needs a question of its own", source)
        for text in (WRITING, command("_approval.md")):
            self.assertIn("`a question of its own`", text)
        self.assertIn("marked `[confirmed]`", command("_task-forming.md"))

    def test_every_close_compares_the_words(self):
        for name, sign in (("frg/finalize.md", "`rules specs/<directory> --base <feature base>`"), ("_light-close.md", "`rules specs/<directory> --base <base>`"),
                           ("_fix-docs.md", "`rules .claude/wip.md --base "), ("frg/refresh-docs.md", "rules --base HEAD"), ("frg/onboard.md", "rules --base HEAD")):
            self.assertIn(sign, command(name), name)
        report = command("_project-docs.md").split("\n## The Report\n", 1)[1]
        self.assertIn('project-docs.py rules [<the text with "Business Rules">] --base', report)
        self.assertRegex(report, r"Neither is changed before the answer")


class TheMark(unittest.TestCase):
    def test_it_is_written_from_an_approved_text_and_never_silently_changed(self):
        rule = command("_project-docs.md").split("**The mark `[confirmed]`**", 1)[1].split("\n## ", 1)[0]
        for sign in ("written only from an approved text", "The approved words stand unchanged", "Never for a rule that you read in the code",
                     "Nobody rewords or drops a marked line", "leave the document unstamped", "`differs:`"):
            self.assertIn(sign, rule)

    def test_breaking_one_weighs_as_much_as_breaking_the_constitution(self):
        law = re.search(r"^1\. \*\*Constitution is law\*\*.*$", read(".claude", "rules", "forge.md"), re.M).group(0)
        self.assertRegex(law, r"`\[confirmed\]` .*breaking it is a constitution violation, unless the approved spec, plan or fix")
        for path in ((".claude", "checklists", "spec-gate.md"), (".claude", "checklists", "plan-gate.md"), (".claude", "checklists", "task-review.md"),
                     (".claude", "templates", "agents", "code-reviewer.template.md"), (".claude", "commands", "_light-plan.md")):
            self.assertIn("`[confirmed]`", read(*path), path[-1])


class TheHome(unittest.TestCase):
    def test_a_new_constitution_invites_no_business_rule(self):
        template = read(".claude", "templates", "constitution.template.md")
        self.assertIn("## 5. Product Invariants [project-specific]", template)
        self.assertNotIn("Domain Rules", template)
        self.assertNotIn("from code, not confirmed", template)
        row = next(line for line in command("frg/constitute.md").splitlines() if line.startswith("| 5 | "))
        self.assertIn("No business rule of one area", row)

    def test_the_place_is_said_once_and_the_others_point_there(self):
        rules = read(".claude", "storage-rules.md").split("### Where a Rule Goes\n", 1)[1].split("**`CLAUDE.md`** holds", 1)[0]
        for sign in ("the first yes decides", "has no document, or no code yet", "the planning source", "in free form", "older projects"):
            self.assertIn(sign, rules)
        for text in (read(".claude", "templates", "constitution.template.md"), command("frg/constitute.md")):
            self.assertIn('"Where a Rule Goes"', text)

    def test_nothing_looks_for_business_rules_only_in_the_constitution(self):
        for base, _, names in os.walk(os.path.join(REPO, ".claude", "commands")):
            for name in set(names) - {"release.md"}:  # Forge's own, not installed
                text = read(base, name)
                self.assertNotRegex(text, r"Domain Rules \(Section 5\)|Section 5\.2|5\.[123] (Key Entities|Business Rules|External Contracts)", name)


class RulesOfTheConstitution(unittest.TestCase):
    """The normal state of a project that exists: its business rules stand in the constitution, bind, and change there."""

    def test_nothing_names_a_way_to_move_them(self):
        for base, _, names in os.walk(REPO):
            if os.sep + ".git" in base[len(REPO):] or os.path.relpath(base, REPO).split(os.sep)[0] == "tests":
                continue
            for name in names:
                if name.endswith((".md", ".py", ".sh", ".json")) and not name.startswith(("CHANGELOG", "PLAN-")):
                    self.assertNotRegex(read(base, name), r"move-rules|move_rules", os.path.join(base, name))

    def test_they_change_where_they_stand(self):
        rules = read(".claude", "storage-rules.md").split("### Where a Rule Goes\n", 1)[1]
        self.assertRegex(rules, r"stays there and binds as before\. It changes or ends where it stands, .* it is not carried into a document on the way")
        self.assertRegex(WRITING, r"stands in `constitution\.md`\*\* changes or ends there, and the document gets no entry for it")
        self.assertRegex(command("_project-docs.md"), r"An entry for `constitution\.md` you write yourself, .* the approved words in place of the old ones, nothing else of the line changed, no mark")
        self.assertRegex(command("frg/constitute.md"), r"\*\*Business rules of areas\*\* .* Move none, reword none")
        self.assertIn("git add docs/ constitution.md", command("frg/finalize.md"))

    def test_a_fix_checks_and_asks_before_its_gate(self):
        text = command("_fix-change.md")
        self.assertLess(text.index("## Business Rules First"), text.index("## Gate"))
        self.assertRegex(text, r"rules - <<'EOF'`.* in a message without the Gate and without any other question; the Gate follows the answer")

    def test_a_fix_inside_a_feature_hands_its_rules_on(self):
        self.assertRegex(command("_fix-change.md"), r"Where `fix\.md` PHASE 7\.5 is skipped .*put these entries into \"Business Rules\" of the feature's `spec\.md` or `light-plan\.md`.* one that changes an entry there replaces it")
        self.assertRegex(command("_fix-change.md"), r"the fix changes that entry instead of adding one beside it")

    def test_the_writer_reads_that_the_constitution_is_not_his(self):
        self.assertIn("an entry for `constitution.md` is the session's, never yours", command("_project-docs.md"))

    def test_a_light_plan_has_no_step_for_documents(self):
        self.assertIn("no file under `docs/`: the `tech-writer` writes them at the close (except a document the request itself asks for, "
                      "and the registry of canonical sources)", command("_light-plan.md"))


class NothingLost(unittest.TestCase):
    """Sentences that have nothing to do with the rules, and once went to make room for them."""

    def test_they_stand(self):
        for name, signs in (("frg/review-pr.md", ("Never guess a number.", "find the PR's new exports in the diff", "a minimal-change framing does not excuse leaving the codebase less consistent")),
                            ("frg/finalize.md", ("Use the document-when/skip-when criteria from your workflow.", "those it stamped are still committed", "Going on with the squash")),
                            ("frg/constitute.md", ("or a document that says otherwise: ask the user which holds",))):
            for sign in signs:
                self.assertIn(sign, command(name), name)


class NoSilentYes(unittest.TestCase):
    def test_a_fix_never_confirms_a_rule_by_itself(self):
        self.assertRegex(command("_fix-change.md"), r"\*\*Business rules\*\* are never self-confirmed: an entry holds only when a recorded answer of the user has its exact words; otherwise .*`ask`")

    def test_a_question_about_a_rule_is_a_message_of_its_own_before_the_approval(self):
        self.assertRegex(WRITING, r"asked before that, in a message that asks nothing else, and answered before the approval is asked for")
        light = command("frg/light.md")
        self.assertIn("this message asks only for the approval", light)
        self.assertRegex(light, r"asked in a message of its own, before the plan's approval is asked for")

    def test_a_line_of_the_constitution_in_other_words_is_an_entry_too(self):
        self.assertRegex(WRITING, r"states the rule in other words \(a row of the glossary too\), .* is an entry of its own")

    def test_a_pull_request_is_judged_by_its_own_words(self):
        self.assertIn('"Confirmed Rules" of the configuration file', command("frg/review-pr.md"))
        self.assertRegex(command("_review-pr-config.md"), r"marked `\[confirmed\]` in a document under `docs/` that the PR adds, changes or removes: judge the code by the PR's words, not by the old ones, and list the line .*Open questions")

    def test_the_exception_names_the_fix(self):
        for path in ((".claude", "rules", "forge.md"), ("scripts", "forge", "rules-for.py")):
            self.assertIn("unless the approved spec, plan or fix of this work changes it", read(*path))


if __name__ == "__main__":
    unittest.main()
