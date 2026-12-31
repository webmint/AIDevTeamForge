"""Every command that plans asks first what the session runs on (stdlib unittest; Python 3.9+).

Run: python3 tests/templates/test_session_tier_texts.py
"""
import os
import re
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
COMMANDS = os.path.join(REPO, ".claude", "commands")
CALL = "python3 scripts/forge/session-tier.py "


def read(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as handle:
        return handle.read()


def section(text, title):
    return text.split(f"\n## {title}\n", 1)[1].split("\n## ", 1)[0]


LIGHT = read(COMMANDS, "frg", "light.md")


class TheCall(unittest.TestCase):
    FIRST = {"light": "## Step 1", "decompose": "## Arguments", "research": "## PHASE 1", "specify": "## PHASE 0", "plan": "## Prerequisites",
             "fix": "## Shared Steps"}

    def test_it_stands_before_anything_is_read(self):
        for name, heading in self.FIRST.items():
            with self.subTest(name):
                text = read(COMMANDS, "frg", f"{name}.md")
                line = next(line for line in text.splitlines() if CALL + name in line)
                self.assertRegex(line, r"[Ff]irst|[Bb]efore")
                before = text[:text.index(line)].split("\n## Usage\n")[1]
                self.assertNotRegex(before, r"(?m)^(\d+\. |- |\*\*[^*]+\*\*: )?(Read|Run|Check|Verify) ")
                self.assertLess(text.index(line), text.index("constitution.md` contains") if "constitution.md` contains" in text else len(text))

    def test_exit_1_waits_and_going_on_is_the_users_word(self):
        for name in self.FIRST:
            with self.subTest(name):
                line = next(line for line in read(COMMANDS, "frg", f"{name}.md").splitlines() if CALL + name in line)
                self.assertRegex(line, r"Exit 2: repair the call, never skip it")
                self.assertRegex(line, r"Exit 1: show its text, stop, wait")
                self.assertRegex(line, r"`--as-is='<their words, each ' written as ’>'` only when the user says to go on as it is, never by your own decision")

    def test_no_text_gives_the_words_to_the_shell_in_double_quotes(self):
        for folder in (COMMANDS, os.path.join(REPO, "docs"), os.path.join(REPO, "scripts", "forge")):
            for root, _, files in os.walk(folder):
                for name in files:
                    if name.endswith((".md", ".py")):
                        self.assertNotRegex(read(root, name), r"--as-is[ =]\"", name)

    def test_the_heads_of_the_commands_are_valid_yaml(self):
        """An unquoted value ends at " #", and a ": " in it is an error."""
        for folder in (COMMANDS, os.path.join(REPO, ".claude", "agents")):
            for root, _, files in os.walk(folder):
                for name in (n for n in files if n.endswith(".md")):
                    text = read(root, name)
                    for line in text.split("---\n", 2)[1].splitlines() if text.startswith("---\n") else ():
                        value = re.match(r"[\w-]+: +([^\"'\s].*)$", line)
                        if value:
                            self.assertNotRegex(value.group(1), r": |:$| #|^[\[{*&!|>%@`]", f"{name}: {line}")

    def test_fix_asks_only_while_the_cause_is_unknown(self):
        line = next(line for line in read(COMMANDS, "frg", "fix.md").splitlines() if CALL in line)
        self.assertRegex(line, r"cause is not known yet")


class TheHandOverOfAFix(unittest.TestCase):
    FIX, PART = read(COMMANDS, "frg", "fix.md"), read(COMMANDS, "_fix-handover.md")

    def test_the_offer_stands_with_the_diagnosis(self):
        self.assertLess(len(self.FIX.encode()), 20000)
        gate = self.FIX.split("### 2.4: Present Diagnosis", 1)[1].split("## PHASE 3", 1)[0]
        rule = next(line for line in gate.splitlines() if "**HARD GATE**" in line)
        self.assertRegex(rule, r"`python3 scripts/forge/session-tier\.py fix \[<bug file>\] --handover`.*`_fix-handover\.md` \u2192 \"Handing Over\"")

    def test_a_new_session_reads_the_part_before_it_asks_for_the_planning_tier(self):
        rule = next(line for line in self.FIX.splitlines() if CALL + "fix`" in line)
        self.assertRegex(rule, r"^\*\*First\*\*.*`## Approved Diagnosis`, and no `\.claude/wip\.md`.*`\.claude/commands/_fix-handover\.md` \u2192 \"Going On\"")

    def test_the_section_holds_every_line_of_the_diagnosis_and_of_the_marker(self):
        form = re.sub(r"(?m)^ +", "", self.PART.split("```markdown\n", 1)[1].split("```", 1)[0])
        diagnosis = self.FIX.split("```\n## Diagnosis\n", 1)[1].split("```", 1)[0]
        for name in re.findall(r"(?m)^\*\*([^*]+)\*\*:", diagnosis):
            self.assertRegex(form, rf"(?m)^\*\*{re.escape(name)}\*\*: ")
        marker = self.FIX.split("```markdown\n## Fix\n", 1)[1].split("```", 1)[0]
        for name in re.findall(r"(?m)^([A-Z][\w ]+): ", marker):
            if name not in ("Bug file", "Type"):  # the file itself; always a bug
                self.assertRegex(form, rf"(?m)^\*\*{re.escape(name)}\*\*: ")
        for name in ("Approved", "Code", "Answers"):
            self.assertRegex(form, rf"(?m)^\*\*{name}\*\*: ")

    def test_when_it_does_not_count(self):
        going = section(self.PART, "Going On")
        self.assertRegex(going, r"`git diff --stat <Code> -- <")
        self.assertRegex(going, r"`git cat-file -e \"<Code>:\./<path>\"`")
        for what in ("changed", "missing", "`Fixed`", "without their line numbers"):
            self.assertIn(what, going)
        self.assertRegex(going, r"(?s)does not count.*`## Earlier Diagnosis`.*PHASE 0")
        self.assertRegex(going, r"reading shows that the diagnosis is wrong.*`## Earlier Diagnosis`")
        self.assertRegex(going, r"(?s)does not count.*the tier check of \"Shared Steps\"")
        self.assertRegex(going, r"1\.1 and 1\.2.*1\.3 and 2\.1 to 2\.4 do not")

    def test_a_compaction_and_several_findings(self):
        self.assertRegex(next(l for l in self.FIX.splitlines() if "After a compaction, read again" in l), r"`_fix-handover\.md`")
        gate = next(l for l in self.FIX.splitlines() if "**HARD GATE**" in l)
        self.assertRegex(gate, r"for one bug.*--handover`")

    def test_whom_it_is_not_for(self):
        self.assertRegex(self.PART, r"(?i)different behaviour.*several findings.*autonomous mode")


class TheLightPath(unittest.TestCase):
    def test_the_directory_goes_with_the_call_and_the_line_into_the_plan(self):
        line = next(line for line in section(LIGHT, "Step 1: Look").splitlines() if CALL in line)
        self.assertIn(CALL + "light <specs/<directory> or ticket key>` (`#7`: `GH-7`)", line)
        self.assertRegex(line, r"at every start")
        self.assertRegex(line, r"new work on a finished plan or without a ticket: only `light`")
        self.assertRegex(line, r"line goes into the plan's head as printed")
        plan = read(COMMANDS, "_light-plan.md")
        self.assertRegex(plan, r"\n<the line `\*\*Planned by\*\*: …` that `session-tier\.py light` printed, as printed; .*`\*\*Built by\*\*: …`.*\n\*\*Not mine\*\*|\*\*Planned by\*\*")
        self.assertLess(plan.index("**Planned by**"), plan.index("\n## Ticket\n"))

    def test_after_the_yes_a_new_session_is_recommended_not_forced(self):
        gate = section(LIGHT, "Step 3: Plan").split("**HARD GATE**", 1)[1]
        self.assertRegex(gate, r"`python3 scripts/forge/session-tier\.py light specs/<directory> --handover`\. A new session recommended: show it, wait; \"go on here\" is a normal answer.*Step 1's first call once more, for \*\*Built by\*\*")

    def test_the_approval_has_its_words_under_next_and_a_change_takes_them_out(self):
        plan = section(LIGHT, "Step 3: Plan")
        self.assertIn("**Next**: `Step 3.6: the user's approval`", plan)
        self.assertRegex(plan, r"Every change of the plan.*in this order: commit what is done; \*\*Status\*\* `Open` and, in \*\*Next\*\* in place of the approval, what has to be "
                               r"decided, and commit them; Step 1's first call; then the page")

    def test_the_order_of_a_change_is_said_once(self):
        rules = [line for line in section(LIGHT, "Step 4: Build").splitlines() if line.startswith(("**The user changes", "**Back to"))]
        self.assertEqual(len(rules), 2)
        for rule in rules:
            self.assertIn("the order of Step 3.6", rule)
            self.assertNotRegex(rule, r"\*\*(?:Status|Next)\*\*|first call|commit")

    def test_names_without_a_path_have_a_place(self):
        self.assertIn("`_x.md` and `frg/x.md` without a path lie in `.claude/commands/`", LIGHT.split("\n## Usage\n")[0])

    def test_what_belongs_to_the_planner_goes_back_to_it(self):
        build = section(LIGHT, "Step 4: Build")
        rule = next(line for line in build.splitlines() if line.startswith("**Back to the planner**"))
        for what in ("the scope", "a contract", "stored data", "who has access"):
            self.assertIn(what, rule)
        self.assertRegex(rule, r"in a repair too")
        self.assertRegex(rule, r"No code for it: say that this belongs to the planning tier.*the order of Step 3\.6.*yes to the difference")
        self.assertRegex(rule, r"Anything else is corrected in the plan")


if __name__ == "__main__":
    unittest.main()
