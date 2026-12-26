"""/frg:decompose as a step of the flow: who starts it, what it takes over, what it leaves (stdlib unittest; Python 3.9+).

Run: python3 tests/templates/test_decompose.py
"""
import os
import re
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
COMMANDS = os.path.join(REPO, ".claude", "commands")


def read(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as handle:
        return handle.read()


def section(text, title):
    return text.split(f"\n{title}", 1)[1].split("\n" + title.split(" ")[0] + " ", 1)[0]


def line(text, start):
    found = [one for one in text.splitlines() if one.startswith(start)]
    assert len(found) == 1, f"{len(found)} lines start with {start!r}"
    return found[0]


TEXT = read(COMMANDS, "frg", "decompose.md")
PARTS = read(COMMANDS, "_decompose-parts.md")
TRACKER = read(COMMANDS, "_decompose-tracker.md")
SIZE = section(read(REPO, ".claude", "storage-rules.md"), "## Feature Size")


class StartedByTheFlow(unittest.TestCase):
    def test_the_session_may_start_it_and_a_runner_never(self):
        """With `disable-model-invocation: true` Claude cannot start a command (code.claude.com/docs/en/skills)."""
        self.assertNotIn("disable-model-invocation", TEXT.split("---", 2)[1])
        self.assertIn("A phase runner never runs it", TEXT)

    def test_it_takes_over_what_was_asked_and_found(self):
        self.assertRegex(line(TEXT, "3. **What the session already has**"), r"ask none of it again")
        self.assertRegex(line(TEXT, "3. A feature directory of `specs/`"), r"`research-report\.md` is the intent.*`history\.md`")
        self.assertRegex(line(TEXT, "6. **Questions**"), r"One at a time .*until no answer would change the tree")

    def test_the_user_decides_and_whole_is_an_answer(self):
        self.assertRegex(line(TEXT, "**When to divide**"), r"one session, or its parts wait for different things outside.*\"keep it whole\" is a normal answer")
        self.assertIn("**keep it whole**", section(TEXT, "## PHASE 5"))


class WhatALeafIs(unittest.TestCase):
    def test_the_start_of_a_leaf_is_named_in_one_place(self):
        """The door decides the path, so no other line may send a leaf to a command."""
        start = line(TEXT, "**`<start>`**")
        self.assertIn("`.claude/commands/_door.md`", start)
        self.assertEqual((TEXT + PARTS + TRACKER).count("_door.md"), 1)
        rest = TEXT.replace(start, "")
        self.assertEqual(re.findall(r"/frg:research[^`]*`", rest), ['/frg:research "<the intent>"`'])  # an unfamiliar technology
        self.assertIn("each with its `<start>`", section(TEXT, "## PHASE 8"))

    def test_an_answer_stands_in_every_leaf_it_binds(self):
        self.assertIn("written into every leaf it concerns", line(TEXT, "- **Answers travel.**"))
        labels = re.findall(r"(?m)^([A-Z][a-z ]+): <", section(TEXT, "## PHASE 4").split("**A container**")[0])
        self.assertEqual(labels, ["Context", "Outcome", "Out of scope", "Decided", "Depends on", "Open questions"])
        # /frg:research ends the `Depends on:` section at the label after it
        self.assertIn("leaf template (`%s:`)" % labels[labels.index("Depends on") + 1], read(COMMANDS, "frg", "research.md"))


class Tracker(unittest.TestCase):
    def test_nothing_is_created_before_the_yes(self):
        self.assertIn("nothing is created before the user's yes", TRACKER)
        self.assertLess(TRACKER.index("## Confirm"), TRACKER.index("gh issue create --title"))
        self.assertLess(TRACKER.index("## Confirm"), TRACKER.index("## Create"))

    def test_github_works_without_the_newer_options(self):
        self.assertRegex(TRACKER, r"`gh issue create --help` lists the options `--parent` and `--blocked-by`.*stays text only")
        self.assertIn("An older `gh` refuses `subIssues`", TEXT)

    def test_a_lost_answer_creates_no_second_issue(self):
        self.assertRegex(section(TRACKER, "## Resume"), r"Search the tracker for the exact title of each issue with `key: —` before the confirmation")

    def test_a_number_is_never_read_in_another_repository(self):
        self.assertRegex(TRACKER, r"\*\*GitHub with a `\*\*Parts\*\*` header\*\*: the file is the output")
        self.assertIn("Tracker `github` or `none`**: the file is the output", PARTS)


class SizeChecks(unittest.TestCase):
    def test_they_offer_it_and_divide_nothing_themselves(self):
        self.assertRegex(line(SIZE, "- **When a signal fires**"), r"divide it with `/frg:decompose`.*keep it whole.*The user decides")
        self.assertRegex(line(SIZE, "- **Divide**"), r"this run ends.*`/frg:decompose specs/<directory>` starts")
        self.assertNotIn("part 1 of", SIZE)
        for name in ("frg/research.md", "frg/specify.md", "_autonomous-mode.md"):
            self.assertNotRegex(read(COMMANDS, name), r"[Aa]fter a (Size Check )?split|requests? of a split", name)

    def test_the_conductor_runs_it_itself(self):
        self.assertRegex(read(COMMANDS, "frg", "conduct.md"), r"`next: /frg:decompose …` \(`scope`, \"divide\"\): run it here")

    def test_a_divided_spec_is_no_existing_spec(self):
        self.assertIn("`**Scope**: divided, <date>`", SIZE)
        self.assertRegex(line(read(COMMANDS, "frg", "research.md"), "7. **Existing spec**"), r"Nor is a spec whose `\*\*Scope\*\*:` says `divided`")


if __name__ == "__main__":
    unittest.main()
