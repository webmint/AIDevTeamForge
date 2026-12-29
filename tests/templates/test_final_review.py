"""One final review for every path (stdlib unittest; Python 3.9+).

`_final-review.md` holds the phases; `/frg:review` and the light path give it their values. A phase that asks for a value
no caller provides, or a second copy of a phase in a caller, would let the paths drift apart.

Run: python3 tests/templates/test_final_review.py
"""
import os
import re
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
COMMANDS = os.path.join(REPO, ".claude", "commands")


def read(*parts):
    with open(os.path.join(COMMANDS, *parts), encoding="utf-8") as handle:
        return handle.read()


SHARED = read("_final-review.md")
TABLE, PHASES = SHARED.split("## How the Phases Run\n", 1)


def phase(title):
    return SHARED.split(f"## {title}", 1)[1].split("\n## ", 1)[0]


class FinalReview(unittest.TestCase):
    def values(self):
        return {m[0]: m[1:] for m in re.findall(r"(?m)^\| `(<[^`]+>)` \| (.+?) \| (.+) \|$", TABLE)}

    def test_every_value_a_phase_uses_comes_from_both_callers(self):
        values = self.values()
        used = set(re.findall(r"`(<(?:base|changed|[A-Z][A-Z ]+)>)`", PHASES + read("_review-report.md"))) - {"<RECORD>"}  # of _code-review.md
        self.assertGreaterEqual(len(used), 9)
        self.assertEqual(used - set(values), set())
        for name, columns in values.items():
            self.assertTrue(all(c.strip() for c in columns), name)

    def test_review_calls_it_and_holds_no_phase_of_its_own(self):
        text = read("frg", "review.md")
        self.assertIn("Read `.claude/commands/_final-review.md` and run it whole, with the values of its column `/frg:review`", text)
        for title in re.findall(r"(?m)^## PHASE [234][.\d]*: (.+)$", SHARED):
            self.assertNotIn(title, text)
        self.assertRegex(text, r"\*\*Change spec\*\*.*`<PLAN>` is .*`<PROOF>` ")

    def test_the_whole_change_is_code_reviewed_only_where_no_task_was(self):
        text = phase("PHASE 4.8")
        self.assertRegex(TABLE, r"(?m)^\| `<TASK REVIEWS>` \| yes \| no: Phase 4\.8 runs \|$")
        self.assertIn("Only when `<TASK REVIEWS>` is no", text)
        inputs = read("_code-review.md").split("## The Review\n", 1)[1]
        for number, sign in ((1, "`Docs:` lines"), (2, "`<ASKED>`"), (3, "`constitution.md`"), (4, "MEMORY.md"), (5, "task-review.md"), (7, "Existing types")):
            self.assertRegex(inputs, rf"(?m)^{number}\. .*{re.escape(sign)}")
        self.assertRegex(text, r"its inputs 1–4, 5 \(.*\) and 7 \(the generated type files that [^)]*\);")
        self.assertIn("the rest of that file (verdict, repair) is not for here", text)
        self.assertRegex(PHASES, r"\"do it yourself\" for a missing agent, the light path launches `general-purpose`")

    def test_no_way_around_a_finding(self):
        """What a reviewer must raise whatever the caller's plan says, and where a decision counts instead."""
        self.assertIn("a constitution rule violation, mark it Critical regardless of other severity factors", phase("PHASE 2"))
        self.assertRegex(PHASES, r"A bypass in this spec's code .*: \*\*Critical\*\*")
        self.assertRegex(PHASES, r"A `GREW` line is \*\*Critical\*\* .*, except growth that is only copies .*only repetition in test files .*or suppressions the user keeps")
        self.assertRegex(PHASES, r"It is \*\*Critical\*\* unless `<PLAN>` decided it \(`not a copy: <reason>` that the code bears out")
        for script in ("ratchet.py check", "ratchet.py copies", "hub-files.py check", "comment_lint.py", "comment-claims.py"):
            self.assertIn(f"python3 scripts/forge/{script} ", PHASES.replace("check`", "check `"))

    def test_growth_is_measured_on_the_lines_of_the_change(self):
        for folder, _, files in os.walk(os.path.join(REPO, ".claude", "commands")):
            for name in files:
                with open(os.path.join(folder, name), encoding="utf-8") as handle:
                    for call in re.findall(r"ratchet\.py check[^`]*`", handle.read()):
                        self.assertRegex(call, r"ratchet\.py check --added-since \S", name)
        rule = phase("PHASE 4.6")
        self.assertRegex(rule, r"An `ABOVE BASELINE` line is a \*\*Warning\*\*.*The spec did not cause it: drop it with the reason\. It did: the exceptions of `GREW` hold here too")
        self.assertRegex(rule, r"A `NOT MEASURED` line.* is no finding.*\"Checks not run\"")

    def test_what_the_code_review_skips_is_checked_by_another_phase(self):
        text = phase("PHASE 4.8")
        skipped = text.split("so skip only", 1)[1].split("All else is yours", 1)[0]
        scripts = re.findall(r"`([a-z_-]+\.py(?: \w+)?)`", skipped)
        self.assertGreaterEqual(len(scripts), 3)
        others = phase("PHASE 4.5") + phase("PHASE 4.6")
        for script in scripts:
            self.assertRegex(others, rf"python3 scripts/forge/{re.escape(script)} [^`]*--", script)
        self.assertEqual(len(scripts), skipped.count("`") // 2, "nothing is skipped that no script lists")

    def test_an_agent_runs_only_the_scripts_it_is_given(self):
        self.assertIn("Of `scripts/forge` run only what this prompt gives you as a command, and what prints a rule or a document", PHASES)
        self.assertIn("the command that prints it, which the agent runs", phase("PHASE 4.7"))
        self.assertIn("read its row (`python3 scripts/forge/check-canonical-sources.py --rows", phase("PHASE 4.5"))

    def test_the_report_holds_a_section_for_it(self):
        self.assertIn("## Code Review\n\n[Only when Phase 4.8 ran", read("_review-report.md"))

    def test_who_takes_a_phase_from_it_names_this_file(self):
        text = read("frg", "review-pr.md")
        self.assertIn("`.claude/commands/_final-review.md` → PHASE 4.7", text)
        self.assertIn("`.claude/commands/_final-review.md` PHASE 3 item 5", text)
        self.assertIn('5. The scale questions: "', phase("PHASE 3"))


if __name__ == "__main__":
    unittest.main()
