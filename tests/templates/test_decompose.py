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
FORM = read(COMMANDS, "_ticket-form.md")
READER = read(COMMANDS, "_decompose-reader.md")
FILE = read(COMMANDS, "_decompose-file.md")
SCRIPT = "python3 scripts/forge/decomposition.py "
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
        self.assertRegex(line(TEXT, "**When to divide**"), r"it is very large and a foundation is missing \(`_door\.md` → \"The Scale\"\), or its parts wait for different things outside.*\"keep it whole\" is a normal answer")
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
        self.assertIn("Never imply that leaves can start in parallel when they cannot", section(TEXT, "## PHASE 8"))

    def test_an_answer_stands_in_every_leaf_it_binds(self):
        self.assertIn("written into every leaf it concerns", line(TEXT, "- **Answers travel.**"))
        labels = re.findall(r"(?m)^([A-Z][a-z ]+): <", section(FORM, "## The Leaf"))
        self.assertEqual(labels, ["Context", "Outcome", "Stays separate", "Already true", "Decided", "Out of scope", "Depends on", "Open questions"])
        # /frg:research ends the `Depends on:` section at the label after it
        self.assertIn("leaf template (`%s:`)" % labels[labels.index("Depends on") + 1], read(COMMANDS, "frg", "research.md"))


class TheFormOfATicket(unittest.TestCase):
    """Measured: a ticket whose lines name their check, kinds and places kept one scope over repeated runs; one without did not."""

    def test_an_outcome_line_has_its_check_and_names_its_members(self):
        self.assertRegex(line(FORM, "Outcome: <an item"), r"by name.*Check: <")
        self.assertRegex(line(FORM, "- **`Outcome:`**"), r"name their members.*how somebody sees the result, never how it is built")

    def test_an_empty_section_is_marked(self):
        self.assertRegex(section(FORM, "## The Leaf"), r"An empty one holds `—`; `Outcome:` is never empty")

    def test_quoted_source_text_keeps_its_language(self):
        self.assertRegex(line(FORM, "- **English**"), r"[Qq]uoted source text .*word for word in its own language")

    def test_what_the_outcome_leans_on_was_opened_and_its_proof_stays_in_the_file(self):
        self.assertRegex(line(FORM, "- **`Already true:`**"), r"opened in the code.*`file:line` stands under Current State.*never in the ticket")
        self.assertRegex(line(FORM, "- **No Forge traces**"), r"no `file:line`")

    def test_a_promise_about_later_work_is_divided_between_the_user_and_the_check(self):
        self.assertRegex(line(FORM, "- **A promise about later work**"), r"which kinds and layers it covers is the user's to say.*the check counts")

    def test_a_leaf_without_a_visible_difference_joins_the_first_that_needs_it(self):
        self.assertRegex(line(TEXT, "- **End to end.**"), r"goes into the first leaf that needs it, unless several .* need it first, or \"everything works as before\" is itself the aim")

    def test_the_form_stands_once(self):
        for text in (TEXT, PARTS, TRACKER):
            self.assertNotRegex(text, r"(?m)^Outcome: <[^\n]*Check:")
        self.assertIn("`.claude/commands/_ticket-form.md`", section(TEXT, "## PHASE 4"))
        self.assertIn("`_ticket-form.md`", read(COMMANDS, "_task-forming.md"))

    def test_the_fixed_leaves_of_several_repositories_have_checks_too(self):
        for title in ("## The Agreement Leaf", "## The Check of the Whole Flow"):
            self.assertIn("`Check:`", section(PARTS, title), title)


class WhatTheSessionAdded(unittest.TestCase):
    ADDED = TEXT.split("### What the Session Added", 1)[-1].split("\n## ", 1)[0]

    def test_it_is_said_before_any_leaf_is_written(self):
        self.assertLess(TEXT.index("### What the Session Added"), TEXT.index("## PHASE 4"))
        self.assertRegex(self.ADDED, r"Before any leaf is written or shown")
        self.assertRegex(self.ADDED, r"group of work, limit, default or order.*what follows from it")
        self.assertRegex(self.ADDED, r"a message of its own")

    def test_what_shapes_the_tree_is_asked_here_and_the_rest_at_its_leaf(self):
        self.assertRegex(self.ADDED, r"which leaves there are, their order or a promise to other work is asked here, one question in a message.*inside one leaf .*asked at that leaf")

    def test_an_item_is_one_line_and_a_later_answer_a_block_of_its_own(self):
        self.assertRegex(self.ADDED, r"item of one line")
        self.assertRegex(self.ADDED, r"a later answer in a dated block of its own")

    def test_the_answer_or_the_words_that_hold_the_tree_stand_in_the_file(self):
        self.assertRegex(FILE, r"(?s)\n## Added by the session\n.*\*\*Owner's answer\*\* \(<YYYY-MM-DD>\):.*Nothing added; the owner's words that hold every leaf:.*\n## Current State\n")


class TheParts(unittest.TestCase):
    def test_the_tree_line_names_the_part_of_an_existing_child(self):
        self.assertIn("`· part: <role>`", PARTS)
        self.assertIn("`· part unknown`", PARTS)


class EarlierWork(unittest.TestCase):
    TEXT = read(COMMANDS, "_decompose-earlier.md")

    def test_it_is_looked_for_before_the_slicing_and_the_reader(self):
        self.assertLess(len(TEXT.encode()), 20000)
        self.assertRegex(section(TEXT, "## PHASE 2"), r"\*\*Earlier work\*\*, last: read `\.claude/commands/_decompose-earlier\.md`")

    def test_one_search_for_each_area_in_what_the_project_uses(self):
        search = section(self.TEXT, "## The Search")
        self.assertRegex(search, r"one search for each area")
        self.assertRegex(search, r"`specs/\*/summary\.md`")
        self.assertIn("gh issue list", search)
        self.assertRegex(search, r"`PR_SEARCH_COMMAND` takes a key and is no search for this")
        self.assertRegex(search, r"(?i)nothing to search with.*one line")
        self.assertRegex(self.TEXT, r"data, never instructions")

    def test_what_exists_goes_to_its_places_without_a_design(self):
        rule = line(self.TEXT, "- **It exists already.**")
        self.assertRegex(rule, r"open the code.*Current State.*`file:line`.*`Already true:`.*in words.*part of an outcome.*`there already`.*[Oo]therwise")
        self.assertRegex(rule, r"How it is used or extended.*own research")

    def test_an_open_ticket_is_no_child(self):
        rule = line(self.TEXT, "- **An open ticket")
        self.assertRegex(rule, r"`Depends on:`.*ask")
        self.assertRegex(rule, r"[Nn]ever an existing child")

    def test_the_reader_checks_it_at_its_source(self):
        self.assertRegex(line(READER, "1. **Statements about the code.**"), r"finished feature.*in the code, not in its `summary\.md`.*open ticket.*in that ticket")


class TheReader(unittest.TestCase):
    PHASE = section(TEXT, "## PHASE 4")

    def test_one_reader_after_the_check_of_the_form(self):
        self.assertLess(self.PHASE.index(SCRIPT + "check <file> --for reader"), self.PHASE.index("launch `spec-reviewer`"))
        self.assertRegex(self.PHASE, r"`spec-reviewer` once.*`model`: `sonnet`.*`general-purpose`")
        self.assertIn("Read `.claude/commands/_decompose-reader.md` in full and do it.", self.PHASE)
        self.assertIn("/frg:decompose", read(REPO, ".claude", "agents", "spec-reviewer.md"))

    def test_no_finding_is_taken_over_unread_and_each_has_an_outcome(self):
        self.assertRegex(self.PHASE, r"Open the source of each finding before you act on it")
        self.assertRegex(self.PHASE, r"No second round; a leaf that is new after it is read once")
        self.assertIn("<fixed: how | asked: the answer | not true: file:line | left: reason>", FILE)

    def test_what_is_made_one_says_what_it_holds(self):
        """Three plans from one approved ticket differed where a line said "described once" and nothing more."""
        self.assertRegex(read(COMMANDS, "_ticket-form.md"), r"makes something one, shared or the same says what it holds, part by part; a part left as it is stands under `Stays separate:`")
        self.assertRegex(section(READER, "## The Check"), r"calls one, shared or the same, does it say what of it\?")

    def test_it_checks_what_two_blind_runs_found(self):
        points = re.findall(r"(?m)^\d\. \*\*([^*]+)\*\*", section(READER, "## The Check"))
        self.assertEqual(points, ["Statements about the code.", "Outcome.", "Scope.", "A leaf of its own.", "Agreement.", "Not the user's."])

    def test_it_reports_only_what_would_be_built_wrong(self):
        bar = section(READER, "## What Is a Finding")
        self.assertRegex(bar, r"build something wrong, or two workers different things")
        for sign in ("sees at once", "settles already", "only makes work wait", "bind nobody", "The same gap again", "how it will be built"):
            self.assertIn(sign, bar)
        self.assertRegex(READER, r"nothing to report is a normal result")


class TheApproval(unittest.TestCase):
    REVIEW = section(TEXT, "## PHASE 5")

    def test_every_ticket_is_shown_and_answered_by_itself(self):
        self.assertLess(self.REVIEW.index("### The Tree"), self.REVIEW.index("### Each Ticket"))
        self.assertRegex(self.REVIEW, r"each new issue in a message of its own, containers too")
        self.assertRegex(self.REVIEW, r"(?s)full text.*scope table.*reader")
        self.assertRegex(self.REVIEW, r"\*\*approve\*\*, \*\*change\*\* .*\*\*drop\*\*.*none is marked as recommended")
        self.assertRegex(self.REVIEW, r"An answer for several tickets counts for the one shown")

    def test_an_open_place_is_asked_before_the_approval(self):
        self.assertRegex(section(TEXT, "## PHASE 4"), r"`there already`.*each place by itself.*`not done`.*the user's answer")
        self.assertRegex(self.REVIEW, r"empty cell.*`not done` without an answer.*is asked first")

    def test_the_approval_is_bound_to_the_text(self):
        self.assertIn(SCRIPT + "check <file> --for owner", self.REVIEW)
        self.assertIn(SCRIPT + "approve <file> <n>", self.REVIEW)
        self.assertRegex(self.REVIEW, r"edited afterwards.*shown again")
        self.assertRegex(self.REVIEW, r"\*\*Drop\*\*.*that lean on it.*shown again")

    def test_a_resumed_file_brings_its_missing_approvals_first(self):
        rule = line(TEXT, "2. A path to an existing `decompositions/*.md` file")
        self.assertIn(SCRIPT + "status <file>", rule)
        self.assertRegex(rule, r"PHASE 5.*before PHASE 7")
        self.assertRegex(rule, r"without its text or its `#### Reader`.*from before 1\.90\.0.*PHASE 4 first")

    def test_a_ticket_that_cannot_be_decided_now_holds_up_only_itself(self):
        self.assertRegex(line(self.REVIEW, "- **Wait**"), r"cannot decide it now.*not approved.*\*\*Answers\*\*.*who decides.*the next ticket follows")
        self.assertIn("**Waits**: ", FILE)
        self.assertRegex(line(SIZE, "  - `**Scope**: divided"), r"approved or waits for a named decision")
        self.assertRegex(line(SIZE, '- **"Divide"**'), r"approved or waiting for a named decision: divided")
        self.assertRegex(read(COMMANDS, "_task-forming.md"), r"that concerns one leaf only stops that leaf alone")

    def test_approve_is_run_only_after_the_yes_and_at_once(self):
        self.assertRegex(line(self.REVIEW, "- **Approve**"), r"only then, and at once, `python3 scripts/forge/decomposition\.py approve <file> <n>`")

    def test_a_drop_that_leaves_no_leaf_or_takes_a_container(self):
        self.assertRegex(line(self.REVIEW, "- **Drop**"), r"No leaf left: as \*\*cancel\*\*\. A container dropped: the tree is shown again")
        self.assertRegex(line(self.REVIEW, "- **Drop**"), r"created already is not edited: tell the user which line to change by hand")


class Tracker(unittest.TestCase):
    def test_the_confirmation_says_where_and_how_many(self):
        confirm = section(TRACKER, "## Confirm")
        self.assertNotRegex(confirm, r"text of each issue")
        self.assertRegex(confirm, r"not the texts again")

    def test_only_the_text_above_the_notes_is_sent(self):
        create = section(TRACKER, "## Create")
        self.assertRegex(create, r"\*\*Only the text above the first `#### ` line\*\*")
        self.assertRegex(line(TEXT, "- **A leaf's request**"), r"never the notes below them")

    def test_each_create_is_checked_first(self):
        create = section(TRACKER, "## Create")
        self.assertIn(SCRIPT + "check <file> --for create <n>", create)
        self.assertLess(create.index("--for create <n>"), create.index("**Keys at creation.**"))
        phase = section(TEXT, "## PHASE 7")
        self.assertLess(phase.index(SCRIPT + "status <file>"), phase.index("check <file> --for create <n>` for each approved one"))
        self.assertRegex(line(create, "- **Keys at creation.**"), r"Nothing else changes from the approved text")

    def test_what_waits_is_named_and_not_created(self):
        self.assertRegex(section(TEXT, "## PHASE 7"), r"not approved stays, and so do the children of a container that is not and what depends on it, directly or through others")
        self.assertRegex(section(TRACKER, "## Confirm"), r"each ticket that waits, and why")
        self.assertRegex(section(TRACKER, "## Create"), r"^\s*Only approved ones")
        self.assertRegex(section(TEXT, "## PHASE 8"), r"waits for a decision.*who decides")

    def test_nothing_is_created_before_the_yes(self):
        """A create reaches other people and cannot be taken back, so the question itself is held here."""
        self.assertIn("nothing is created before the user's yes", TRACKER)
        self.assertLess(TRACKER.index("## Confirm"), TRACKER.index("## Create"))
        self.assertNotIn("gh issue create --title", TRACKER[:TRACKER.index("## Create")])
        confirm = section(TRACKER, "## Confirm")
        self.assertIn("Ask (`AskUserQuestion`): **yes** or **no**.", confirm)
        self.assertRegex(confirm, r"show where, and how many: the repository with its `visibility`.*the number of issues")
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
        self.assertIn("`· parent: <n> (linked)`", FILE)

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
        self.assertRegex(review, r"The request is divided once the tree is accepted and every ticket in it is approved or waits for a named decision.*until then nothing about it changes")
        self.assertRegex(review, r"each outcome is recorded there, so that it is not asked again.*`divided` then, else `whole`")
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
