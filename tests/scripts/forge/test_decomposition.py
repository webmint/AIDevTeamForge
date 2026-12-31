"""Tests for scripts/forge/decomposition.py (stdlib unittest; Python 3.9+).

Run: python3 tests/scripts/forge/test_decomposition.py
"""
import hashlib
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
SCRIPT = os.path.join(REPO, "scripts", "forge", "decomposition.py")

HEAD = """# Decomposition: Lending books

**Date**: 2026-01-05
**Tracker**: jira
**Intent (verbatim)**:
> members borrow books
>
> ## Tree
> 9. Ticket: not a line
"""
ADDED = """## Added by the session

1. a limit of five books — follows: a sixth loan is refused

**Owner's answer** (2026-01-05):
> five is right
"""
STATE = """## Current State

Books are listed (`src/books.py:3`).
"""
TREE = """## Tree

1. Epic: Lending · depends on: none · key: —
   2. Ticket: A member borrows a book · depends on: none · key: —
   3. Ticket: A member returns a book · depends on: 2 (not linked) · key: —
"""
EPIC = """### 1. Epic: Lending

Intent: members borrow books
Outcome: members borrow and return books
Split into: A member borrows a book; A member returns a book
Depends on: —
"""
BORROW = """### 2. Ticket: A member borrows a book

Context: lending; part of Lending
Outcome:
- A paper book is lent from the book page. Check: the loan shows in the member's list
- An audio book is lent from the book page. Check: the loan shows in the member's list
Stays separate: reservations stay as they are
Already true: —
Decided: at most five books
Out of scope: returning is left to A member returns a book
Depends on: —
Open questions: —
"""
RETURN = """### 3. Ticket: A member returns a book

Context: lending; part of Lending
Outcome: a returned book can be lent again. Check: a second member borrows it
Stays separate: —
Already true: —
Decided: —
Out of scope: —
Depends on: A member borrows a book
Open questions: —
"""
SCOPE_BORROW = """#### Scope

| Outcome | Place | State | Proof or answer |
|---|---|---|---|
| 1 | book page | do | |
| 2 | book page | there already | `src/audio.py:12` |
| 2 | shelf list | not done | "not there" (2026-01-05) |
"""
SCOPE_RETURN = """#### Scope

| Outcome | Place | State | Proof or answer |
| --- | --- | --- | --- |
| 1 | book page | do | — |
"""
READER = """#### Reader

- the limit has no number — fixed: five, under Decided
- the shelf list is silent — asked: left out
"""
NONE = """#### Reader

none
"""
NOTES = {"epic": NONE, "borrow": SCOPE_BORROW + "\n" + READER, "ret": SCOPE_RETURN + "\n" + NONE}


def build(head=HEAD, added=ADDED, state=STATE, tree=TREE, epic=EPIC, borrow=BORROW, ret=RETURN, notes=None):
    notes = dict(NOTES, **(notes or {}))
    issues = [f"{text}\n{notes[key]}" for key, text in (("epic", epic), ("borrow", borrow), ("ret", ret)) if text]
    return "\n".join([head, added, state, tree, "## Issues\n", "\n".join(issues)])


def created(tree, number, key="PROJ-7"):
    return re.sub(rf"(?m)^(\s*{number}\. .*)key: —", rf"\g<1>key: {key}", tree)


class Base(unittest.TestCase):
    def setUp(self):
        self.root = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        self.path = os.path.join(self.root, "2026-01-05-lending.md")

    def put(self, text, eol="\n"):
        with open(self.path, "wb") as handle:
            handle.write(text.replace("\n", eol).encode("utf-8"))

    def raw(self):
        with open(self.path, "rb") as handle:
            return handle.read()

    def text(self):
        return self.raw().decode("utf-8")

    def run_it(self, *args):
        done = subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True, cwd=self.root)
        self.assertNotIn("Traceback", done.stdout + done.stderr)
        return done

    def check(self, who="reader", number=None, text=None):
        if text is not None:
            self.put(text)
        return self.run_it("check", self.path, "--for", who, *([str(number)] if number else []))

    def ok(self, who="reader", number=None, text=None):
        done = self.check(who, number, text)
        self.assertEqual((done.returncode, done.stdout), (0, "ok\n"), done.stdout + done.stderr)

    def faults(self, *wanted, who="reader", number=None, text=None):
        done = self.check(who, number, text)
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        for each in wanted:
            self.assertRegex(done.stdout, each)
        return done.stdout.splitlines()

    def approve(self, *numbers):
        for number in numbers:
            done = self.run_it("approve", self.path, str(number))
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)

    def all_approved(self, **parts):
        self.put(build(**parts))
        self.approve(1, 2, 3)

    def edit(self, old, new):
        text = self.text()
        self.assertIn(old, text)
        self.put(text.replace(old, new, 1))


class Added(Base):
    def test_a_whole_file_passes_for_the_reader_and_the_owner(self):
        self.ok(text=build())
        self.ok("owner")

    def test_nothing_added_with_the_owners_words(self):
        self.ok(text=build(added="## Added by the session\n\nNothing added; the owner's words that hold every leaf:\n> members borrow books\n"))

    def test_faults_of_the_section(self):
        for added, wanted in (
                ("", "Added by the session.*add"),
                ("## Added by the session\n", "Added by the session"),
                ("## Added by the session\n\nNothing added; the owner's words that hold every leaf:\n", "quote"),
                ("## Added by the session\n\nNothing added; the owner's words that hold every leaf:\n>\n", "quote"),
                (ADDED.replace("> five is right\n", ""), "quote"),
                (ADDED.replace(" (2026-01-05)", ""), "Owner's answer"),
                (ADDED.replace("2026-01-05", "2026-13-05"), "Owner's answer"),
                (ADDED.replace(" — follows: a sixth loan is refused", ""), "follows"),
                (ADDED.split("**Owner")[0], "Owner's answer"),
                (ADDED.replace("**Owner", "and more\n\n**Owner"), "and more"),
                ("```\n" + ADDED + "```\n", "Added by the session"),
                (ADDED + ADDED, "twice")):
            with self.subTest(added=added):
                self.faults(wanted, text=build(added=added))

    def test_it_stands_before_current_state(self):
        self.faults("before `## Current State`", text=build(added=STATE, state=ADDED))


class Form(Base):
    def test_every_section_in_order(self):
        for old, new, wanted in (
                ("Stays separate: reservations stay as they are\n", "", "issue 2, Stays separate: missing"),
                ("Already true: —\n", "", "issue 2, Already true: missing"),
                ("Open questions: —\n", "", "issue 2, Open questions: missing"),
                ("Decided: at most five books\n", "Decided:\n", "issue 2, Decided: empty"),
                ("Decided: at most five books\n", "Decided: at most five books\nDecided: —\n", "issue 2, Decided: twice"),
                ("Already true: —\nDecided: at most five books\n", "Decided: at most five books\nAlready true: —\n", "issue 2.*order"),
                ("Already true: —\n", "Already true: —\nNotes: x\n", "issue 2.*Notes: x"),
                ("Already true: —\n", "**Already true:** —\n", "issue 2, Already true: missing"),
                ("Context: lending", "a stray line\nContext: lending", "issue 2.*stray"),
                ("Decided: at most five books\n", "Decided: at most five books\nIntent: x\n", "issue 2.*Intent")):
            with self.subTest(new=new, old=old):
                self.faults(wanted, text=build(borrow=BORROW.replace(old, new)))

    def test_outcome(self):
        items = BORROW[BORROW.index("Outcome:"):BORROW.index("Stays separate:")]
        for new, wanted in (
                ("Outcome: —\n", "issue 2, Outcome: empty"),
                ("Outcome:\n", "issue 2, Outcome: empty"),
                ("Outcome:\n- a book is lent\n", "item 1 has no `Check:`"),
                ("Outcome:\n- a book is lent. Check:\n", "item 1 has no `Check:`"),
                ("Outcome:\n- a book is lent. Check: —\n", "item 1 has no `Check:`"),
                ("Outcome:\n- Check: a list\n", "item 1"),
                ("Outcome:\n- a book is lent. Check: x\n- another\n", "item 2 has no `Check:`"),
                ("Outcome:\n- a book is lent with the `Check:` label\n", "item 1 has no `Check:`"),
                ("Outcome:\n- a book is lent\n  > Check: quoted\n", "item 1 has no `Check:`"),
                ("Outcome:\n- a book is lent\n  ```\n  Check: fenced\n  ```\n", "item 1 has no `Check:`"),
                ("Outcome: two things\n- a. Check: x\n- b. Check: y\n", "issue 2, Outcome"),
                ("Outcome:\n- a. Check: x\nand b works too\n", "and b works too"),
                ("Outcome:\n* a. Check: x\n", "issue 2")):
            with self.subTest(new=new):
                self.faults(wanted, text=build(borrow=BORROW.replace(items, new)))

    def test_a_check_on_a_line_below_and_one_item_on_the_labels_line(self):
        below = BORROW.replace("from the book page. Check:", "from the book page.\n  Check:", 1)
        self.ok(text=build(borrow=below))
        self.ok(text=build())

    def test_text_as_items_below_any_label(self):
        self.ok(text=build(borrow=BORROW.replace("Decided: at most five books", "Decided:\n- at most five\n  books\n\n- no fees")))

    def test_structure_words_inside_a_quotation_or_a_fence(self):
        said = "Decided: the owner said\n> Outcome: none\n> #### Scope\n> ### 9. Ticket: x\n> ## Tree\n```\n## Issues\n#### Reader\nDecided: x\n**Approved**: x\n```"
        self.ok("owner", text=build(borrow=BORROW.replace("Decided: at most five books", said)))
        self.faults("issue 2, Already true: missing", text=build(borrow=BORROW.replace("Already true: —\n", "> Already true: —\n")))

    def test_a_fence_never_closed(self):
        self.faults("code block.*never closed", text=build(ret=RETURN + "```\n"))

    def test_a_container(self):
        for old, new, wanted in (
                ("Intent: members borrow books\n", "", "issue 1, Intent: missing"),
                ("Split into: A member borrows a book; A member returns a book\n", "", "issue 1, Split into: missing"),
                ("Outcome: members borrow and return books", "Outcome: —", "issue 1, Outcome: empty"),
                ("Depends on: —", "Depends on: —\nDecided: —", "issue 1.*Decided")):
            with self.subTest(new=new, old=old):
                self.faults(wanted, text=build(epic=EPIC.replace(old, new)))

    def test_a_leaf_cannot_pass_in_a_containers_form(self):
        borrow = "### 2. Ticket: A member borrows a book\n\nIntent: x\nOutcome: y\nSplit into: z\nDepends on: —\n"
        self.faults("issue 2, Context: missing", text=build(borrow=borrow))

    def test_a_ticket_with_subtasks_is_a_container(self):
        tree = TREE.replace("   3. Ticket:", "      3. Subtask:")
        ret = RETURN.replace("3. Ticket:", "3. Subtask:")
        borrow = "### 2. Ticket: A member borrows a book\n\nIntent: x\nOutcome: y\nSplit into: z\nDepends on: —\n"
        self.ok("owner", text=build(tree=tree, borrow=borrow, ret=ret, notes={"borrow": NONE}))
        self.faults("issue 2, Intent: missing", text=build(tree=tree, ret=ret))

    def test_a_version_1_89_file_says_what_is_missing(self):
        old = BORROW.replace("Stays separate: reservations stay as they are\nAlready true: —\n", "")
        text = build(added="", borrow=old, notes={"borrow": "", "ret": "", "epic": ""})
        self.faults("Added by the session", "issue 2, Stays separate: missing", "issue 2, Already true: missing", text=text)
        self.faults("issue 3, #### Scope: missing", "issue 3, #### Reader: missing", "issue 1, #### Reader: missing", who="owner", text=text)


class TreeAndIssues(Base):
    def test_two_issues_with_one_number(self):
        self.faults("issue 2.*twice", text=build(ret=RETURN.replace("### 3.", "### 2.")))
        self.faults("Tree.*2 stands twice", text=build(tree=TREE.replace("   3.", "   2.")))

    def test_a_tree_line_without_a_text_and_the_reverse(self):
        self.faults("issue 3.*no text under `## Issues`", text=build(ret=""))
        self.faults("issue 3.*no line in `## Tree`", text=build(tree=TREE[:TREE.index("   3.")]))

    def test_tree_and_heading_name_the_same_issue(self):
        self.faults("issue 3.*title", text=build(ret=RETURN.replace("returns a book", "returns every book", 1)))
        self.faults("issue 3.*Subtask", text=build(ret=RETURN.replace("3. Ticket", "3. Subtask")))

    def test_an_existing_issue_has_no_text(self):
        tree = TREE.replace("   3. Ticket: A member returns a book · depends on: 2 (not linked) · key: —", "   3. Ticket: PROJ-4 Returns · existing")
        self.ok("owner", text=build(tree=tree, ret=""))
        self.approve(1, 2)
        self.ok("create")
        self.faults("issue 3.*existing", who="create", number=3)
        self.faults("issue 3.*existing", text=build(tree=tree))

    def test_existing_without_a_key_is_no_existing_issue(self):
        tree = TREE.replace("A member returns a book · depends on: 2 (not linked) · key: —", "A member returns a book · existing")
        self.faults("issue 3.*starts with its key", text=build(tree=tree, ret=""))

    def test_what_the_tree_cannot_be_read_as(self):
        for old, new, wanted in (
                ("key: —\n   2.", "key: pending\n   2.", "key"),
                ("2 (not linked) · key: —", "2 · something · key: —", "something"),
                ("## Tree\n\n", "## Tree\n\nand a fourth one\n", "fourth"),
                ("## Tree\n\n", "## Tree\n\n```\n", "code block")):
            with self.subTest(new=new):
                self.faults(wanted, text=build(tree=TREE.replace(old, new)))

    def test_missing_sections_of_the_file(self):
        self.faults("## Tree", text=build(tree=""))
        self.faults("## Issues", text=build().replace("## Issues\n", ""))
        self.faults("## Extra", text=build(ret=RETURN + "\n## Extra\n\nmore\n"))

    def test_stray_text_before_the_first_issue(self):
        self.faults("stray", text=build().replace("## Issues\n", "## Issues\n\nstray\n"))
        self.faults("### Notes", text=build().replace("## Issues\n", "## Issues\n\n### Notes\n"))


class Notes(Base):
    def owner(self, key, notes, *wanted):
        return self.faults(*wanted, who="owner", text=build(notes={key: notes}))

    def test_notes_are_not_asked_of_the_reader(self):
        self.ok(text=build(notes={"borrow": "", "ret": "", "epic": ""}))

    def test_the_scope_table(self):
        good = NOTES["borrow"]
        for old, new, wanted in (
                ("#### Scope", "#### Other", "Other"),
                ("| Outcome | Place | State | Proof or answer |", "| Outcome | Place | State |", "header"),
                ("| 1 | book page | do | |\n", "", "issue 2, #### Scope: no row for outcome 1"),
                ("| 1 | book page", "| 3 | book page", "outcome 3"),
                ("| 1 | book page", "| first | book page", "first"),
                ("| 1 | book page", "| 1 | ", "place"),
                ("| do |", "| later |", "later"),
                ("| do |", "| |", "state"),
                ("`src/audio.py:12`", "it is there", "file:line"),
                ("`src/audio.py:12`", "since 10:30", "file:line"),
                ('"not there" (2026-01-05)', "not there (2026-01-05)", "quote"),
                ('"not there" (2026-01-05)', '"not there"', "date"),
                ('"not there" (2026-01-05)', "", "quote"),
                ("| do | |", "| do |", "cells"),
                ("| 1 | book page | do | |\n", "| 1 | book page | do | |\nand more\n", "and more")):
            with self.subTest(new=new, old=old):
                self.owner("borrow", good.replace(old, new), wanted)

    def test_a_table_in_a_fence_or_a_quotation_is_none(self):
        for notes in ("#### Scope\n\n```\n" + SCOPE_RETURN[12:] + "```\n\n" + NONE,
                      "#### Scope\n\n> " + SCOPE_RETURN[12:].strip().replace("\n", "\n> ") + "\n\n" + NONE):
            self.owner("ret", notes, "issue 3, #### Scope")

    def test_the_readers_lines(self):
        for lines, wanted in (
                ("", "issue 3, #### Reader"),
                ("- a finding\n", "a finding"),
                ("- a finding — fixed:\n", "a finding"),
                ("- a finding — done\n", "a finding"),
                ("- a finding — not true: it is not\n", "file:line"),
                ("none\n- a finding — left: small\n", "none"),
                ("more text\n", "more text")):
            with self.subTest(lines=lines):
                self.owner("ret", SCOPE_RETURN + "\n#### Reader\n\n" + lines, wanted)
        self.ok("owner", text=build(notes={"ret": SCOPE_RETURN + "\n#### Reader\n\n- a — b — not true: src/a.py:4 says so\n- c — left: small,\n  and rare\n"}))
        self.ok("owner", text=build(notes={"ret": SCOPE_RETURN + "\n#### Reader\n\n- none\n"}))

    def test_one_issue_only(self):
        self.put(build(notes={"ret": ""}))
        self.ok("owner", 2)
        self.faults("issue 3", who="owner", number=3)
        self.faults("issue 3", who="owner")


class Approval(Base):
    def test_approve_writes_one_line_and_prints_it(self):
        self.put(build())
        before = self.text()
        done = self.run_it("approve", self.path, "2")
        self.assertEqual(done.returncode, 0, done.stdout)
        line = done.stdout.rstrip("\n")
        covered = BORROW.rstrip("\n")
        digest = hashlib.sha256(covered.encode("utf-8")).hexdigest()[:12]
        self.assertRegex(line, rf"^\*\*Approved\*\*: \d{{4}}-\d\d-\d\d · {digest}$")
        after = self.text().split("\n")
        after.remove(line)
        self.assertEqual("\n".join(after), before)

    def test_create_needs_a_valid_approval(self):
        self.put(build())
        self.faults("issue 1.*not approved", "issue 2.*not approved", "issue 3.*not approved", who="create")
        self.approve(1, 2, 3)
        self.ok("create")
        for number in (1, 2, 3):
            self.ok("create", number)

    def test_the_containers_above_are_asked_too(self):
        self.put(build())
        self.approve(2)
        self.faults("issue 1.*not approved", who="create", number=2)
        self.approve(1)
        self.ok("create", 2)
        self.faults("issue 3.*not approved", who="create")

    def test_text_edited_after_the_approval(self):
        for old, new in (("most five", "most six"), ("### 2. Ticket: A member borrows", "### 2. Ticket:  A member borrows"),
                         ("Open questions: —\n\n#### Scope", "Open questions: —\n- who pays\n\n#### Scope"),
                         ("reservations stay", " reservations stay")):
            with self.subTest(new=new):
                self.all_approved()
                self.edit(old, new)
                self.faults("issue 2.*changed since the approval", who="create")

    def test_trailing_blanks_blank_lines_and_notes_keep_the_approval(self):
        self.all_approved()
        self.edit("Decided: at most five books\n", "Decided: at most five books  \n")
        self.edit("Open questions: —\n\n#### Scope", "Open questions: —\n\n\n\n#### Scope")
        self.edit("five, under Decided", "five")
        self.ok("create")

    def test_an_approval_copied_to_another_issue(self):
        self.put(build())
        self.approve(1, 2)
        line = re.findall(r"\*\*Approved\*\*.*", self.text())[-1]
        self.put(self.text().rstrip("\n") + "\n" + line + "\n")
        self.faults("issue 3.*changed since the approval", who="create")

    def test_text_after_the_approval_line(self):
        self.all_approved()
        self.put(self.text().rstrip("\n") + "\n- one more outcome. Check: x\n")
        self.faults("issue 3.*after the `\\*\\*Approved\\*\\*` line", who="create")

    def test_an_approval_line_written_by_hand_or_twice(self):
        self.put(build(notes={"ret": NOTES["ret"] + "\n**Approved**: yes\n"}))
        self.faults("issue 3.*not approved", who="create")
        self.all_approved()
        line = re.findall(r"\*\*Approved\*\*.*", self.text())[-1]
        self.put(self.text() + line + "\n")
        self.faults("issue 3.*twice", who="create")

    def test_an_approval_before_the_notes_does_not_cover_them(self):
        self.put(build(notes={"ret": ""}))
        digest = hashlib.sha256(RETURN.rstrip("\n").encode("utf-8")).hexdigest()[:12]
        self.put(self.text() + f"**Approved**: 2026-01-05 · {digest}\n")
        self.faults("issue 3, #### Scope: missing", who="create", number=3)

    def test_approve_again_replaces_the_line(self):
        self.all_approved()
        self.edit("most five", "most six")
        self.approve(2)
        self.assertEqual(self.text().count("**Approved**"), 3)
        self.ok("create")

    def test_approve_refuses_what_the_owner_check_refuses(self):
        for text in (build(notes={"borrow": READER}), build(added=""), build(borrow=BORROW.replace("Stays separate: reservations stay as they are\n", ""))):
            self.put(text)
            before = self.raw()
            done = self.run_it("approve", self.path, "2")
            self.assertEqual(done.returncode, 1, done.stdout)
            self.assertEqual(self.raw(), before)

    def test_approve_keeps_crlf_the_mode_and_a_missing_last_newline(self):
        self.put(build().rstrip("\n"), eol="\r\n")
        os.chmod(self.path, 0o640)
        before = self.raw()
        self.approve(3)
        after = self.raw()
        self.assertTrue(after.startswith(before))
        self.assertRegex(after[len(before):].decode("utf-8"), r"^\r\n\*\*Approved\*\*: [^\r\n]+\r\n$")
        self.assertEqual(stat.S_IMODE(os.stat(self.path).st_mode), 0o640)
        self.assertEqual(sorted(os.listdir(self.root)), [os.path.basename(self.path)])
        self.approve(3, 1, 2)
        self.assertNotRegex(self.raw().decode("utf-8"), r"[^\r]\n")
        self.ok("create")

    def test_the_checksum_is_the_same_with_either_line_end(self):
        self.all_approved()
        self.put(self.text(), eol="\r\n")
        self.ok("create")

    def test_an_issue_that_is_created(self):
        self.all_approved()
        self.put(self.text().replace(TREE, created(TREE, 2)))
        self.edit("most five", "PROJ-1 sent text")
        self.edit("Stays separate: reservations stay as they are\n", "")
        self.ok("create")
        self.faults("issue 2.*created.*PROJ-7", who="create", number=2)
        done = self.run_it("approve", self.path, "2")
        self.assertEqual(done.returncode, 1, done.stdout)

    def test_a_file_partly_created(self):
        self.put(build(tree=created(created(TREE, 1, "#41"), 2, "#42"), notes={"borrow": "", "epic": ""}))
        self.ok("owner")
        self.faults("issue 3.*not approved", who="create")
        self.approve(3)
        self.ok("create")
        self.ok("create", 3)


class WrongOk(Base):
    def test_two_keys_on_one_tree_line(self):
        self.faults("issue 2.*twice", text=build(tree=TREE.replace("key: —\n   3.", "key: — · key: PROJ-7\n   3.")))

    def test_a_new_epic_with_no_ticket_under_it(self):
        tree = TREE[:TREE.index("   2.")]
        self.faults("issue 1.*no ticket under it", text=build(tree=tree, borrow="", ret=""))

    def test_a_check_in_a_comment_is_none(self):
        self.faults("item 1 has no `Check:`", text=build(ret=RETURN.replace("Check: a second member borrows it", "<!-- Check: x -->")))

    def test_approve_never_takes_out_a_line_of_the_sections(self):
        for said in ("Open questions: —\n  **Approved**: by the desk", "Open questions:\n- who\n  **Approved** by the desk"):
            with self.subTest(said=said):
                self.put(build(ret=RETURN.replace("Open questions: —", said)))
                self.approve(1, 2, 3)
                self.assertIn("by the desk", self.text())
                self.ok("create")
        self.put(build(ret=RETURN + "**Approved** by the desk\n"))
        self.assertEqual(self.run_it("approve", self.path, "3").returncode, 1)


class Repairs(Base):
    RETURNS = "   3. Ticket: A member returns a book · depends on: 2 (not linked) · key: —"

    def existing(self, line):
        return build(tree=TREE.replace(self.RETURNS, "   3. Ticket: " + line), ret="")

    def test_an_existing_line_with_its_part_and_a_dot_in_its_title(self):
        for line in ("PROJ-4 Returns · existing · part: web front end", "PROJ-4 Returns · part: web · existing",
                     "PROJ-4 Returns · part unknown · existing", "PROJ-4 Returns · late fees · existing · part unknown",
                     "#4 Returns · late fees · depends on: none · existing"):
            with self.subTest(line=line):
                self.ok("owner", text=self.existing(line))
        done = self.run_it("status", self.path)
        self.assertIn("3. Ticket: #4 Returns · late fees: existing", done.stdout)
        for line, wanted in (("PROJ-4 Returns · existing · something", "something"), ("PROJ-4 Returns · existing · part: a · part unknown", "twice"),
                             ("Returns · late · existing", "starts with its key")):
            with self.subTest(line=line):
                self.faults(wanted, text=self.existing(line))
        self.faults("part: web", text=build(tree=TREE.replace("· key: —\n   3.", "· part: web · key: —\n   3.")))

    def test_a_missing_reader_says_to_run_it(self):
        lines = self.faults("issue 3, #### Reader: missing.*run the reader.*PHASE 4", who="owner", text=build(notes={"ret": SCOPE_RETURN}))
        self.assertNotIn("add it", "\n".join(lines))

    def test_depends_on_a_number_that_is_not_there_or_its_own(self):
        for new, wanted in (("depends on: 9", "issue 3.*depends on 9"), ("depends on: 2, 3", "issue 3.*itself")):
            with self.subTest(new=new):
                self.faults(wanted, text=build(tree=TREE.replace("depends on: 2 (not linked)", new)))
        self.faults("issue 3.*depends on 9", text=self.existing("PROJ-4 Returns · depends on: 9 · existing"))

    def test_a_subtask_with_no_ticket_above_it(self):
        ret = RETURN.replace("3. Ticket:", "3. Subtask:")
        borrow = BORROW.replace("2. Ticket:", "2. Subtask:")
        tree = TREE.replace("2. Ticket:", "2. Subtask:").replace("3. Ticket:", "3. Subtask:")
        self.faults("issue 2: a subtask with no ticket above it", "issue 3: a subtask with no ticket", text=build(tree=tree, borrow=borrow, ret=ret))

    def test_a_tree_with_nothing_to_create(self):
        tree = "## Tree\n\n1. Ticket: PROJ-4 Returns · existing\n"
        self.faults("no issue to create", text=build(tree=tree, epic="", borrow="", ret=""))
        self.ok(text=build(tree=created(created(created(TREE, 1), 2), 3)))

    def test_a_path_in_backticks_is_a_file_line(self):
        for proof in ("`Procfile:3`", "`LICENSE`:3", "`bin/run`:12", "src/a.py:4"):
            with self.subTest(proof=proof):
                self.ok("owner", text=build(notes={"borrow": SCOPE_BORROW.replace("`src/audio.py:12`", proof) + "\n" + READER}))
        for proof in ("`10:30`", "`LICENSE`", "Procfile:3"):
            with self.subTest(proof=proof):
                self.faults("file:line", who="owner", text=build(notes={"borrow": SCOPE_BORROW.replace("`src/audio.py:12`", proof) + "\n" + READER}))

    def test_an_apostrophe_typed_as_a_backtick(self):
        said = "Check: a second member borrows it"
        self.ok(text=build(ret=RETURN.replace("a returned book can be lent again. " + said, "the member`s book is free. Check: the `loans` list")))
        self.faults("item 1 has no `Check:`", text=build(ret=RETURN.replace(said, "the label `Check:` with the reader`s name")))

    def test_a_check_that_is_only_a_code_block(self):
        ret = RETURN.replace("Check: a second member borrows it", "Check:\n  ```\n  run it\n  ```")
        self.faults("item 1 is only a code block -> say in words", text=build(ret=ret))

    def test_several_dated_answers(self):
        more = ADDED + "\n**Owner's answer** (2026-01-06):\n> and no fees\n"
        self.ok(text=build(added=more))
        self.faults("quote", text=build(added=more.replace("> and no fees\n", "")))
        self.faults("quote", text=build(added=more.replace("> five is right\n", "")))
        self.faults("Owner's answer", text=build(added=more.replace("2026-01-06", "2026-02-30")))
        self.faults("2\\. late", text=build(added=more + "\n2. late — follows: x\n"))

    def test_an_impossible_date_in_the_approval_line(self):
        self.all_approved()
        self.put(re.sub(r"(\*\*Approved\*\*: )\d{4}-\d\d-\d\d", r"\g<1>2026-02-30", self.text()))
        self.faults("issue 1: not approved", who="create")

    def test_two_rows_for_one_outcome_and_place(self):
        notes = SCOPE_BORROW.replace("| 2 | shelf list |", "| 2 | book page |")
        self.faults("two rows for outcome 2 and book page", who="owner", text=build(notes={"borrow": notes + "\n" + READER}))

    def test_one_approved_ticket_is_created_while_others_wait(self):
        open_cell = SCOPE_RETURN.replace("| do |", "| |")
        self.put(build(notes={"ret": open_cell}))
        self.approve(1, 2)
        self.ok("create", 2)
        self.faults("issue 3", who="create")
        self.put(build())
        self.approve(2, 3)
        self.faults("issue 1: not approved", who="create", number=2)
        self.put(build(tree=created(TREE, 1), notes={"epic": ""}))
        self.approve(2)
        self.ok("create", 2)

    def test_a_ticket_waits_for_the_one_it_depends_on(self):
        self.put(build())
        self.approve(1, 3)
        self.faults("issue 3: depends on 2, which is not approved", who="create", number=3)
        self.approve(2)
        self.ok("create", 3)
        self.put(build(tree=created(TREE, 2), notes={"borrow": ""}))
        self.approve(1, 3)
        self.ok("create", 3)

    def test_a_ticket_waits_through_another(self):
        more = TREE + "   4. Ticket: A member extends a loan · depends on: 3 · key: —\n"
        extend = RETURN.replace("### 3. Ticket: A member returns a book", "### 4. Ticket: A member extends a loan")
        self.put(build(tree=more) + "\n" + extend + "\n" + SCOPE_RETURN + "\n" + NONE)
        self.approve(1, 3, 4)
        self.faults("issue 4: depends on 2, which is not approved", who="create", number=4)

    def test_an_open_check_stops_its_own_ticket_and_what_leans_on_it(self):
        """It is an allowed state of a ticket that waits: the reader and the showing of all tickets go on."""
        says = "issue 2, Outcome: the check of item 1 is open -> the ticket waits for who decides it"
        waits = BORROW.replace("Check: the loan shows in the member's list", "Check: open, the client decides", 1)
        for args in (("reader",), ("owner",), ("owner", 2)):
            self.ok(*args, text=build(borrow=waits))
        before = self.text()
        done = self.run_it("approve", self.path, "2")
        self.assertEqual((done.returncode, done.stdout, self.text()), (1, says + "\n", before))
        self.approve(1, 3)
        # approved by an earlier version
        digest = hashlib.sha256(waits.rstrip("\n").encode("utf-8")).hexdigest()[:12]
        self.edit("\n### 3. Ticket", f"\n**Approved**: 2026-01-01 · {digest}\n\n### 3. Ticket")
        self.assertIn("2. Ticket: A member borrows a book: approved", self.run_it("status", self.path).stdout)
        self.faults(says, who="create", number=2)
        self.faults(says, who="create")
        self.faults("issue 3: depends on 2, which has an open check -> it waits for that one", who="create", number=3)
        self.ok("create", 1)
        self.put(build(borrow=waits, tree=created(TREE, 2)))
        self.approve(1, 3)
        self.ok("create", 3)

    def test_the_form_of_another_ticket_does_not_stop_an_approval(self):
        self.put(build(ret=RETURN.replace(". Check: a second member borrows it", "")))
        self.faults("issue 3, Outcome", who="owner")
        self.approve(1, 2)
        self.assertEqual(self.run_it("approve", self.path, "3").returncode, 1)


ONE = BORROW.replace("### 2.", "### 1.")


class TicketFile(Base):
    def ticket(self, *args):
        return self.run_it("ticket", self.path, *args)

    def says(self, code, *wanted, owner=False, text=None, eol="\n"):
        if text is not None:
            self.put(text, eol)
        done = self.ticket(*(["--for", "owner"] if owner else []))
        self.assertEqual(done.returncode, code, done.stdout + done.stderr)
        for each in wanted:
            self.assertRegex(done.stdout, each)
        return done.stdout

    def test_form_then_approval(self):
        for eol in ("\n", "\r\n"):
            with self.subTest(eol=eol):
                self.assertEqual(self.says(0, owner=True, text=ONE + "\n" + SCOPE_BORROW, eol=eol), "ok\n")
                self.says(1, "^ticket: not approved -> .*approve " + re.escape(self.path) + " 1")
                self.approve(1)
                self.assertEqual(self.says(0), "ok\n")

    def test_edited_after_the_approval(self):
        self.put(ONE + "\n" + SCOPE_BORROW)
        self.approve(1)
        self.edit("most five", "most six")
        self.says(1, "ticket: changed since the approval")
        self.says(0, owner=True)

    def test_the_scope_table_is_approved_too(self):
        """The table is the scope of the one ticket: a place cannot leave it after the yes."""
        for eol in ("\n", "\r\n"):
            with self.subTest(eol=eol):
                self.put(ONE + "\n" + SCOPE_BORROW, eol)
                self.approve(1)
                self.says(0)
                self.edit("| do | |", '| not done | "later" (2026-12-31) |')
                self.says(1, "ticket: changed since the approval")
                self.approve(1)
                self.assertEqual(self.says(0), "ok\n")

    def test_a_row_added_below_the_approval_is_approved_in_one_go(self):
        self.put(ONE + "\n" + SCOPE_BORROW)
        self.approve(1)
        self.put(self.text().rstrip("\n") + "\n| 1 | list page | do | |\n")
        self.says(1, "changed since the approval")
        self.approve(1)
        self.assertEqual(self.says(0), "ok\n")

    def test_a_ticket_with_an_open_check_waits(self):
        old, good = "Check: the loan shows in the member's list", ONE + "\n" + SCOPE_BORROW
        for check in ("open, Anna decides", "Open, Anna decides", "open: Anna decides", "open", "open."):
            with self.subTest(check=check):
                self.says(1, "the check of item 1 is open", owner=True, text=good.replace(old, "Check: " + check))
        self.says(0, owner=True, text=good.replace(old, "Check: open the list, the loan is in it"))

    def test_the_form_and_the_table(self):
        good = ONE + "\n" + SCOPE_BORROW
        for old, new, wanted in (
                ("Already true: —\n", "", "ticket, Already true: missing"),
                (". Check: the loan shows in the member's list", "", "item 1 has no `Check:`"),
                ("| do |", "| |", "has the state ``"),
                ("| 1 | book page | do | |\n", "", "no row for outcome 1"),
                ("#### Scope", "#### Reader", "Reader.*no note"),
                ("### 1. Ticket", "### 2. Ticket", "### 1. Ticket: <title>"),
                ("### 1. Ticket", "### 1. Epic", "### 1. Ticket: <title>"),
                ("### 1. Ticket", "A word first.\n\n### 1. Ticket", "A word first"),
                ("### 1. Ticket", "# Ticket\n\n### 1. Ticket", "# Ticket"),
                ("#### Scope", "## Notes\n\n#### Scope", "## Notes"),
                ("#### Scope", "### 2. Ticket: another\n\n#### Scope", "one ticket"),
                ("Open questions: —\n", "Open questions: —\n```\n", "never closed")):
            with self.subTest(new=new):
                self.says(1, wanted, owner=True, text=good.replace(old, new))
                before = self.raw()
                self.assertEqual(self.run_it("approve", self.path, "1").returncode, 1)
                self.assertEqual(self.raw(), before)
        self.says(1, "no `### 1. Ticket: <title>`", text="")
        self.says(1, "#### Scope: missing", owner=True, text=ONE)

    def test_the_kind_of_the_file_is_not_guessed(self):
        self.says(1, "a decomposition file.*check", text=build())
        self.says(1, "a decomposition file", owner=True)
        self.put(ONE + "\n" + SCOPE_BORROW)
        for args in (("check", self.path, "--for", "owner"), ("check", self.path, "--for", "create", "1"), ("status", self.path)):
            done = self.run_it(*args)
            self.assertEqual(done.returncode, 1, done.stdout)
            self.assertRegex(done.stdout, "a ticket file.*`ticket ")
        self.assertEqual(self.run_it("approve", self.path, "2").returncode, 2)

    def test_wrong_calls(self):
        self.put(ONE)
        for args in (("ticket",), ("ticket", self.path, "--for", "create"), ("ticket", self.path + "x"), ("ticket", self.path, "1")):
            self.assertEqual(self.run_it(*args).returncode, 2, args)


class Status(Base):
    def test_one_line_for_each_issue(self):
        self.put(build())
        self.approve(2, 3)
        self.edit("a returned book", "every returned book")
        self.put(self.text().replace(TREE, created(TREE, 1)))
        done = self.run_it("status", self.path)
        self.assertEqual((done.returncode, done.stdout.splitlines()), (0, [
            "1. Epic: Lending: created (PROJ-7)",
            "2. Ticket: A member borrows a book: approved",
            "3. Ticket: A member returns a book: changed since the approval"]))

    def test_not_approved_and_existing(self):
        tree = TREE.replace("   3. Ticket: A member returns a book · depends on: 2 (not linked) · key: —", "   3. Ticket: PROJ-4 Returns · existing")
        self.put(build(tree=tree, ret=""))
        done = self.run_it("status", self.path)
        self.assertEqual(done.stdout.splitlines()[1:], ["2. Ticket: A member borrows a book: not approved", "3. Ticket: PROJ-4 Returns: existing"])

    def test_a_file_that_cannot_be_read_as_a_tree(self):
        self.put(build(ret=RETURN.replace("### 3.", "### 2.")))
        done = self.run_it("status", self.path)
        self.assertEqual(done.returncode, 1, done.stdout)
        self.assertNotIn("approved", done.stdout)


class Calls(Base):
    def test_wrong_calls_and_unreadable_files(self):
        self.put(build())
        for args in ((), ("check", self.path), ("check", self.path, "--for", "all"), ("check", self.path, "--for", "reader", "2"),
                     ("check", self.path, "--for", "owner", "x"), ("check", self.path, "--for", "owner", "9"),
                     ("check", self.path, "--for", "owner", "1", "2"), ("approve", self.path), ("approve", self.path, "9"),
                     ("check", os.path.join(self.root, "none.md"), "--for", "reader"), ("status", self.root)):
            with self.subTest(args=args):
                self.assertEqual(self.run_it(*args).returncode, 2)
        with open(self.path, "wb") as handle:
            handle.write(b"\xff\xfe\x00")
        self.assertEqual(self.run_it("status", self.path).returncode, 2)

    def test_an_empty_file(self):
        self.faults("## Added by the session", "## Tree", "## Issues", text="")

    def test_crlf_and_a_byte_order_mark(self):
        self.put("\ufeff" + build(), eol="\r\n")
        self.ok("owner")


if __name__ == "__main__":
    unittest.main()
