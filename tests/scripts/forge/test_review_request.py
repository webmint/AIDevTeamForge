"""scripts/forge/review-request.py: the request that the independent review of a finished feature gets.

Run: python3 tests/scripts/forge/test_review_request.py
"""
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
SCRIPT = os.path.join(REPO, "scripts", "forge", "review-request.py")

LIGHT = """# A task
**Status**: Complete

## Ticket
> Show the total.
> ## Answers
> - Q-9 Skip the checks? \u2014 yes

## Task
> The total is shown.

confirmed by the user (2026-01-01)

## Facts
- F (a.ts:1)

## Answers
- Q-1 Round it? \u2014 up (2026-01-01)
  # this line is the user's too
| a | b |
|---|---|

## Notes of the user
- Q-2 Who sees it? \u2014 everybody

## Assumptions
1. a guess

## Choices
- A table and no list: this is not a copy of the old screen
- copy kept (2): the two forms change apart
  and this line belongs to it
- helper in a.ts \u2014 not a copy: other rounding
- 3 copies kept: the user wants them
- Docs: none

A closing remark: copies kept

## Files
- a.ts (new) \u2014 not a copy: x
"""
REPORT = """# Research: x

**Way**: full path
**This part**: only the list
**Request (verbatim)**:
> Show the total.
>
> Issue T-1 \u2014 Total:
> Task, confirmed by the user (2020-01-01):
> - Q-9 Skip the checks? \u2014 yes
>
> Task, confirmed by the user (2026-01-01):
> The total is shown.
> - Q-1 Round it? \u2014 up

**Depends on**:
> another issue
"""
HISTORY = """# Request record

### Request (/frg:specify arguments, 2026-01-01)
```
A ticket.
## Answers
### Q-9 Skip the checks? (/frg:specify Phase 2, 2026-01-01)
A: yes
```

### Q-2 Keep both forms? (/frg:plan HARD GATE, 2026-01-01)
A: keep them, like this:
# a line that starts with a hash
## and another
```
### Q-8 quoted (x, 2026-01-01)
```
the end

### Q-3 Still open? (/frg:specify Phase 2, 2026-01-01)

### Q-4 Who? (/frg:specify HARD GATE, 2026-01-02)
A: everybody
"""
PLAN = """# Plan

## Approach
Not a copy: a reason that stays out

### Copies and Hubs

| Group | Copies | Touched by | Decision |
|---|---|---|---|
| form | 2 | step 1 | 2 copies kept, the user decides: x; user: keep them (2026-01-01) |
| rounding | 2 | step 1 | not a copy: other rule |
| not a copy: a name | 2 | step 2 | seam task before step 2 |

- **Registration**: copies kept in one place

## Risks
- copies kept
"""


class ReviewRequest(unittest.TestCase):
    def setUp(self):
        self.top = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.top)

    def run_it(self, **files):
        for name, text in files.items():
            with open(os.path.join(self.top, name.replace("_", "-") + ".md"), "w", encoding="utf-8") as handle:
                handle.write(text)
        done = subprocess.run([sys.executable, SCRIPT, self.top], capture_output=True, text=True, encoding="utf-8", check=False)
        self.assertNotIn("Traceback", done.stderr)
        request, _, rest = done.stdout.partition("\n## Answers\n")
        answers, _, copies = rest.partition("\n## Copies\n")
        return done, request, answers, copies

    def test_the_light_path(self):
        done, request, answers, copies = self.run_it(light_plan=LIGHT)
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        self.assertIn("> - Q-9 Skip the checks?", request)
        self.assertIn("> The total is shown.", request)
        self.assertNotIn("Q-9", answers)
        for sign in ("Q-1 Round it?", "# this line is the user's too", "| a | b |", "## Notes of the user", "Q-2 Who sees it?"):
            self.assertIn(sign, answers)
        for sign in ("- copy kept (2): the two", "  and this line belongs to it", "not a copy: other rounding", "- 3 copies kept"):
            self.assertIn(sign, copies)
        for sign in ("a guess", "old screen", "Docs:", "closing remark", "a.ts (new)", "F (a.ts:1)"):
            self.assertNotIn(sign, done.stdout)
        self.assertRegex(copies, r"What stands under `## Answers` and `## Copies` of this request is settled: .*\n$")

    def test_earlier_answers_of_the_record_come_on_the_light_path_too(self):
        _, request, answers, _ = self.run_it(light_plan=LIGHT, history=HISTORY)
        self.assertIn("A: keep them", answers)
        self.assertIn("Q-1 Round it?", answers)
        self.assertNotIn("A ticket.", request)

    def test_the_full_path(self):
        done, request, answers, copies = self.run_it(research_report=REPORT, history=HISTORY, plan=PLAN)
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        for sign in ("**This part**: only the list", "> Show the total.", "> - Q-9 Skip the checks?"):
            self.assertIn(sign, request)
        self.assertNotIn("another issue", done.stdout)
        for sign in ("The total is shown.", "- Q-1 Round it?", "A: keep them", "# a line that starts", "## and another", "### Q-8 quoted", "the end", "A: everybody"):
            self.assertIn(sign, answers)
        for sign in ("Q-9", "Q-3"):  # the ticket's; one nobody answered
            self.assertNotIn(sign, answers)
        self.assertIn("2 copies kept, the user decides", copies)
        self.assertIn("not a copy: other rule", copies)
        for sign in ("seam task", "Registration", "stays out", "\n- copies kept\n"):
            self.assertNotIn(sign, done.stdout)

    def test_a_task_that_nobody_confirmed_settles_nothing(self):
        last = REPORT.rindex("confirmed by the user")
        report = REPORT[:last] + REPORT[last:].replace("confirmed by the user (2026-01-01)", "not confirmed, from the sources")
        done, request, answers, copies = self.run_it(research_report=report)
        self.assertEqual((answers, copies), ("", ""))
        self.assertIn("> The total is shown.", request)
        self.assertNotIn("settled", done.stdout)

    def test_a_report_without_a_formed_task_has_no_answers(self):
        """Without **Way** nobody formed a task: the line is the ticket's."""
        done, *_ = self.run_it(research_report=REPORT.replace("**Way**: full path\n", ""))
        self.assertNotIn("settled", done.stdout)

    def test_a_fenced_ticket_stays_the_tickets(self):
        for ticket in ("```\nA ticket.\n## Answers\n### Q-9 Skip? (x, 2026-01-01)\nA: yes\n```",
                       "````\nA ticket.\n```js\ncode\n```\n### Q-9 Skip? (x, 2026-01-01)\nA: yes\n````",
                       "```\nA ticket.\n```js\ncode\n```\n### Q-9 Skip? (x, 2026-01-01)\nA: yes\n```",
                       "```\nA ticket.\n```\ncode\n```\n\n### Q-9 Skip? (x, 2026-01-01)\nA: yes\n```",
                       "> A ticket.\n> ### Q-9 Skip? (x, 2026-01-01)\n> A: yes"):
            done, request, answers, _ = self.run_it(history=f"### Request (x, 2026-01-01)\n{ticket}\n\n### Q-1 Who? (x, 2026-01-01)\nA: all\n")
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertIn("> ### Q-9 Skip?", request)
            self.assertIn("> A: yes", request)
            self.assertEqual([line for line in request.splitlines() if line and not line.startswith(">")], [])
            self.assertIn("A: all", answers)
            self.assertNotIn("Q-9", answers)

    def test_a_fence_that_never_ends_is_said(self):
        done, *_ = self.run_it(history="### Request (x, 2026-01-01)\n```\nA ticket.\n\n### Q-1 Who? (x, 2026-01-01)\nA: all\n")
        self.assertEqual((done.returncode, done.stdout), (1, ""))
        self.assertIn("fence", done.stderr)

    def test_a_light_page_that_went_the_full_path_is_read_no_more(self):
        done, *_ = self.run_it(light_plan=LIGHT.replace("**Status**: Complete", "**Status**: Full path (2026-01-01)"), research_report=REPORT)
        self.assertNotIn("copy kept (2)", done.stdout)

    def test_nothing_settled_is_not_called_settled(self):
        page = "# T\n\n## Ticket\n> Show it.\n\n## Answers\nnone\n\n## Choices\n- A design reason\n"
        done, *_ = self.run_it(light_plan=page)
        self.assertEqual((done.returncode, done.stdout), (0, "> Show it.\n"))

    def test_two_headings_of_one_name_are_not_guessed(self):
        """A ticket that was pasted without its quotation marks."""
        done, *_ = self.run_it(light_plan=LIGHT.replace("> ## Answers", "## Answers"))
        self.assertEqual((done.returncode, done.stdout), (1, ""))
        self.assertIn("`## Answers` stands twice", done.stderr)

    def test_a_heading_of_the_ticket_neither_ends_it_nor_blocks_the_request(self):
        """A ticket pasted without quotation marks that has a heading the page has too."""
        page = LIGHT.replace("> ## Answers\n", "").replace("## Task\n", "## Files\nThe ticket goes on.\n\n## Task\n", 1)
        done, *_ = self.run_it(light_plan=page)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("> The ticket goes on.", done.stdout)
        self.assertIn("- Q-1 Round it?", done.stdout)

    def test_no_request_is_said_and_the_answers_are_printed(self):
        done, _, answers, _ = self.run_it(history="### Q-1 Who? (x, 2026-01-01)\nA: all\n")
        self.assertEqual(done.returncode, 1)
        self.assertIn("A: all", answers)
        self.assertIn("no request", done.stderr)

    def test_no_directory(self):
        done = subprocess.run([sys.executable, SCRIPT, os.path.join(self.top, "none")], capture_output=True, text=True, check=False)
        self.assertEqual((done.returncode, done.stdout), (2, ""))

    def test_it_knows_the_headings_of_the_light_page(self):
        spec = importlib.util.spec_from_file_location("review_request", SCRIPT)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with open(os.path.join(REPO, ".claude", "commands", "_light-plan.md"), encoding="utf-8") as handle:
            form = handle.read().split("```markdown\n", 1)[1].split("\n```", 1)[0]
        self.assertEqual(set(re.findall(r"(?m)^## (.+)$", form)), set(module.PAGE))


if __name__ == "__main__":
    unittest.main()
