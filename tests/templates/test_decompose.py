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
        self.assertRegex(line(TEXT, "3. A feature directory of `specs/`"), r"`## Ticket` of its `light-plan\.md` or .*`research-report\.md` is the intent; the plan's Task, Facts and Answers.*`history\.md`")
        self.assertRegex(line(TEXT, "7. **The task**"), r"unless it is confirmed already, `\.claude/commands/_task-forming\.md` sections 1, 2 and 4 .*and by the same rules what decides the tree")
        self.assertRegex(section(TEXT, "## PHASE 5"), r"The task retold .*when nothing has confirmed it yet: \*\*accept\*\* and \*\*keep it whole\*\* confirm it too")

    def test_the_user_decides_and_whole_is_an_answer(self):
        self.assertRegex(line(TEXT, "**When to divide**"), r"it is very large and what it builds on does not exist \(`_door\.md` → \"The Scale\"\), or its parts wait for different things outside.*\"keep it whole\" is a normal answer")
        self.assertIn("**keep it whole**", section(TEXT, "## PHASE 5"))


class WhatALeafIs(unittest.TestCase):
    def test_the_start_of_a_leaf_is_named_in_one_place(self):
        """The door decides the path, so no other line may send a leaf to a command."""
        start = line(TEXT, "**`<start>`**")
        self.assertIn("`.claude/commands/_door.md`", start)
        self.assertEqual((TEXT + PARTS + TRACKER).replace('_door.md` → "The Scale"', "").count("_door.md"), 1)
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
        """A create reaches other people and cannot be taken back, so the question itself is held here."""
        self.assertIn("nothing is created before the user's yes", TRACKER)
        self.assertLess(TRACKER.index("## Confirm"), TRACKER.index("## Create"))
        self.assertNotIn("gh issue create --title", TRACKER[:TRACKER.index("## Create")])
        confirm = section(TRACKER, "## Confirm")
        self.assertIn("Ask (`AskUserQuestion`): **yes** or **no**.", confirm)
        self.assertRegex(confirm, r"show what will be written, and where: the repository with its `visibility`.*the text of each issue")
        self.assertIn("A `PUBLIC` repository: say that everyone can read them", confirm)
        self.assertRegex(TEXT, r"ask \(`AskUserQuestion`\): \*\*accept\*\*, \*\*change\*\* .*, \*\*keep it whole\*\* or \*\*cancel\*\*")
        self.assertRegex(line(TEXT, "- **Answers travel.**"), r"need not or must not know.*stays in the file's \*\*Answers\*\*")

    def test_every_gh_call_goes_to_the_recorded_repository(self):
        self.assertIn("every `gh issue` command gets `--repo <Repository>`", TRACKER)
        self.assertIn("every later `gh` call is given it", TEXT)

    def test_github_works_without_the_newer_options(self):
        self.assertRegex(TRACKER, r"`gh issue create --help` lists the options `--parent` and `--blocked-by`.*stays text, recorded `\(not linked\)`")
        self.assertIn("`gh api --paginate repos/<Repository>/issues/<n>/sub_issues`", TEXT)
        self.assertIn("`gh issue edit <child> --parent <n>`", section(TRACKER, "## Resume"))
        self.assertIn("`· parent: <n> (linked)`", TEXT)

    def test_no_issue_is_created_twice(self):
        self.assertRegex(section(TRACKER, "## Resume"), r"look for its exact title in the tracker.*Found: show each hit and ask.*Yes: record its key and create none\. "
                         r"Never create one whose title was found before the user has answered")
        self.assertRegex(section(TRACKER, "## Confirm"), r"^[^\n]*\n\nLook first at what exists")
        self.assertRegex(line(TEXT, "3. A feature directory of `specs/`"), r"the ticket of the report's `\*\*Issue\*\*` line, or of the light plan's directory, is the parent")
        self.assertRegex(line(TEXT, "5. **An earlier decomposition"), r"Name it with the issues it created and ask.*those issues are existing children")

    def test_a_number_is_never_read_in_another_repository(self):
        self.assertRegex(TRACKER, r"\*\*GitHub with a `\*\*Parts\*\*` header\*\*: the file is the output")
        self.assertIn("Tracker `github` or `none`**: the file is the output", PARTS)


class SizeChecks(unittest.TestCase):
    def test_they_offer_it_and_divide_nothing_themselves(self):
        self.assertRegex(line(SIZE, "- **When a signal fires**"), r"divide it with `/frg:decompose`.*keep it whole.*The user decides")
        self.assertRegex(line(SIZE, '- **"Divide"**'), r"decides nothing yet.*`/frg:decompose specs/<directory>` starts")
        self.assertRegex(line(SIZE, "  - `**Scope**: part 1 of <m>`"), r"from before 1\.82\.0.*goes on")
        for name in ("frg/research.md", "frg/specify.md", "_autonomous-mode.md"):
            self.assertNotRegex(read(COMMANDS, name), r"[Aa]fter a (Size Check )?split|requests? of a split", name)

    def test_the_conductor_runs_it_itself(self):
        self.assertRegex(read(COMMANDS, "frg", "conduct.md"), r"`next: /frg:decompose …`\*\* \(`scope`\): run it here\. Parts not accepted: go on")

    def test_only_accepted_parts_divide_a_request(self):
        """Otherwise "keep it whole" at the review leaves a spec that every later command refuses."""
        self.assertRegex(line(SIZE, "  - `**Scope**: divided"), r"written by `/frg:decompose` alone, once the user has accepted the parts")
        self.assertRegex(line(SIZE, '- **"Divide"**'), r"Kept whole, cancelled or one part only: it writes `whole`")
        review = section(TEXT, "## PHASE 5")
        self.assertIn("Only **accept** divides the request", review)
        self.assertRegex(review, r"each outcome is recorded there, so that it is not asked again.*`divided` after PHASE 6, else `whole`")
        self.assertIn('go on as with "keep it whole"', section(TEXT, "## PHASE 3"))

    def test_nothing_goes_on_with_a_divided_item(self):
        rule = line(SIZE, "- **A divided item is finished here; its parts are the work.**")
        self.assertIn("returns `blocked (divided: <file>)`", rule)
        for name in ("research.md", "specify.md"):
            self.assertRegex(read(COMMANDS, "frg", name), r"(?i)\*\*divided\*\* \([^\n]*\"Feature Size\"\): stop as that section says", name)
        conduct = read(COMMANDS, "frg", "conduct.md")
        self.assertIn('`blocked (divided: <file>)`: `frg/decompose.md` → "Under the Conductor"', conduct)
        self.assertRegex(line(TEXT, "**Under the Conductor**"), r"set \*\*Current\*\* to `none`.*leaves take the row's place")


if __name__ == "__main__":
    unittest.main()
