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


RULES = """- change, `docs/billing.md`
  - today: An invoice is due after 14 days.
  - new: An invoice is due after 30 days,
    counted from the day it is sent.
- add, `constitution.md` (code of every area keeps it)
  - new: An amount is never rounded twice.
- drop, `constitution.md` (stays in `docs/billing.md`)
  - today: A total has two places.
"""
PRINTED = """- change, `docs/billing.md`
  - today: An invoice is due after 14 days.
  - new: An invoice is due after 30 days, counted from the day it is sent.
- add, `constitution.md`
  - new: An amount is never rounded twice.
- drop, `constitution.md` (stays in `docs/billing.md`)
  - today: A total has two places.
"""
RULED = "\n## Rules agreed for this change\n"
DOCS = "\n## Documents from before the change\n"
SPEC = "# Spec\n\n## 3a. Business Rules\n\n" + RULES + "\n## 4. Affected Areas\n- a reason that stays out\n"


def page_with(rules):
    return f"# T\n\n## Ticket\n> Show it.\n> ## Business Rules\n> - add, `docs/a.md`\n>   - new: The ticket's.\n\n## Task\n> It is shown.\n\n## Business Rules\n{rules}\n## Choices\n- A design reason\n"


class AgreedRules(unittest.TestCase):
    def setUp(self):
        self.top = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.top)

    def run_it(self, **files):
        for name, text in files.items():
            with open(os.path.join(self.top, name.replace("_", "-") + ".md"), "w", encoding="utf-8") as handle:
                handle.write(text)
        done = subprocess.run([sys.executable, "-B", SCRIPT, self.top], capture_output=True, text=True, encoding="utf-8", check=False)
        self.assertNotIn("Traceback", done.stderr)
        return done

    def test_the_rules_of_the_light_page_word_for_word(self):
        done = self.run_it(light_plan=page_with(RULES))
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        section = done.stdout.partition(RULED)[2]
        self.assertTrue(section.endswith(PRINTED), section)
        self.assertEqual(done.stdout.count("## Rules agreed"), 1)
        for sign in ("every area", "A design reason", DOCS):
            self.assertNotIn(sign, done.stdout)

    def test_no_entry_no_section(self):
        for rules in ("none\n", ""):
            done = self.run_it(light_plan=page_with(rules))
            self.assertEqual((done.returncode, done.stderr), (0, ""))
            self.assertNotIn(RULED, done.stdout)

    def test_the_rules_of_the_spec_on_the_full_path(self):
        for files in ({"research_report": REPORT, "spec": SPEC},
                      {"research_report": REPORT, "spec": SPEC, "light_plan": "**Status**: Full path (2026-01-01)\n## Business Rules\n- add, `docs/x.md`\n  - new: The old page's.\n"}):
            done = self.run_it(**files)
            self.assertEqual((done.returncode, done.stderr), (0, ""))
            self.assertTrue(done.stdout.endswith(PRINTED), done.stdout)
            self.assertNotIn("stays out", done.stdout)
            self.assertNotIn("The old page's", done.stdout)

    def test_a_line_that_cannot_be_read_is_said_and_not_printed(self):
        done = self.run_it(light_plan=page_with(RULES + "We chose this because it is simpler.\n"))
        self.assertEqual(done.returncode, 1)
        self.assertIn("cannot read", done.stderr)
        self.assertNotIn("simpler", done.stdout)
        self.assertIn(PRINTED, done.stdout)


class WrapperDocuments(unittest.TestCase):
    def setUp(self):
        self.top = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.top)

    def git(self, *args, where=""):
        subprocess.run(["git", "-C", os.path.join(self.top, where), "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                        *args], check=True, capture_output=True)

    def write(self, path, text="Words.\n"):
        full = os.path.join(self.top, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as handle:
            handle.write(text)

    def commit(self, message, where=""):
        self.git("add", "-A", where=where)
        self.git("commit", "-q", "--allow-empty", "-m", message, where=where)

    def project(self, source):
        self.git("init", "-q", "-b", "main")
        self.write(".claude/project-config.json", '{"SOURCE_ROOT": "%s", "DEFAULT_BRANCH": "main"}' % source)
        self.write("docs/billing.md")
        self.write("docs/old.md")
        self.write("docs/other.md")
        self.write("constitution.md")
        if source != ".":
            self.write(".gitignore", source + "/\n")
            os.makedirs(os.path.join(self.top, source))
            self.git("init", "-q", "-b", "main", where=source)
            self.commit("start", source)
        self.commit("start")
        self.git("checkout", "-q", "-b", "spec/001-due")
        self.write("specs/001-due/light-plan.md", page_with(RULES))
        self.commit("[WIP] Light: plan")

    def run_it(self, *options):
        done = subprocess.run([sys.executable, "-B", SCRIPT, "specs/001-due", *options], cwd=self.top, capture_output=True, text=True, check=False)
        self.assertNotIn("Traceback", done.stderr)
        return done

    def named(self, out):
        return [line for line in out.partition(DOCS)[2].partition(RULED)[0].splitlines() if line.startswith("- ")]

    def said(self, *options):
        done = self.run_it(*options)
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        return done.stdout

    def change_documents(self):
        self.write("docs/billing.md", "New words.\n")
        self.write("docs/new one.md")
        os.remove(os.path.join(self.top, "docs/old.md"))
        self.write("constitution.md", "New words.\n")
        self.commit("[WIP] Light: documents")

    def test_the_documents_the_task_changed_are_named(self):
        self.project("client")
        self.change_documents()
        out = self.said()
        section = out.partition(DOCS)[2].partition(RULED)[0]
        self.assertIn("from before the change", section)
        self.assertIn("is no finding", section)
        self.assertEqual([line for line in section.splitlines() if line.startswith("- ")],
                         ["- constitution.md", "- docs/billing.md", "- docs/new one.md", "- docs/old.md"])
        self.assertNotIn("other.md", out)
        self.assertIn(PRINTED, out)

    def test_after_the_squash_too(self):
        self.project("client")
        self.change_documents()
        self.git("reset", "-q", "--soft", "main")
        self.git("commit", "-q", "-m", "feat: due date")
        self.assertIn("\n- docs/billing.md\n", self.said())

    def test_no_document_changed(self):
        self.project("client")
        section = self.said().partition(DOCS)[2].partition(RULED)[0]
        self.assertIn("from before the change", section)
        self.assertNotIn("\n- ", section)
        self.assertNotIn("is no finding", section)

    def test_in_one_repository_only_what_the_review_tree_exchanges(self):
        """`docs/`, the scripts and the settings: the tree has the change, or they are no documents."""
        self.project(".")
        self.change_documents()
        section = self.said().partition(DOCS)[2].partition(RULED)[0]
        self.assertEqual([line for line in section.splitlines() if line.startswith("- ")], ["- constitution.md"])
        for path in ("CLAUDE.md", "client/AGENTS.md", "client/claude.local.md", ".claude/rules/money.md", ".claude/settings.json",
                     "scripts/forge/a.py", "src/notes.md"):
            self.write(path, "New words.\n")
        self.commit("[WIP] Light: rules")
        out = self.said()
        section = out.partition(DOCS)[2].partition(RULED)[0]
        self.assertEqual([line for line in section.splitlines() if line.startswith("- ")],
                         ["- .claude/rules/money.md", "- CLAUDE.md", "- client/AGENTS.md", "- client/claude.local.md", "- constitution.md"])
        self.assertIn("is no finding", section)
        self.assertNotIn("The workspace", section)

    def test_in_one_repository_a_change_of_docs_alone_is_not_named(self):
        self.project(".")
        self.write("docs/billing.md", "New words.\n")
        self.commit("[WIP] Light: documents")
        self.assertNotIn(DOCS, self.said())

    def test_in_a_folder_of_the_repository(self):
        """Git names the files from the repository's top, as the review does."""
        self.git("init", "-q", "-b", "main")
        self.write("app/.claude/project-config.json", '{"SOURCE_ROOT": ".", "DEFAULT_BRANCH": "main"}')
        self.write("app/constitution.md")
        self.write("constitution.md")
        self.commit("start")
        self.git("checkout", "-q", "-b", "spec/001-due")
        self.write("app/specs/001-due/light-plan.md", page_with(RULES))
        for path in ("app/constitution.md", "constitution.md", "AGENTS.md"):
            self.write(path, "New words.\n")
        self.commit("[WIP] Light: all")
        done = subprocess.run([sys.executable, "-B", SCRIPT, "specs/001-due"], cwd=os.path.join(self.top, "app"), capture_output=True, text=True, check=False)
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        section = done.stdout.partition(DOCS)[2].partition(RULED)[0]
        self.assertEqual([line for line in section.splitlines() if line.startswith("- ")], ["- AGENTS.md", "- app/constitution.md"])

    def test_what_cannot_be_told_is_said_and_does_not_stop_the_review(self):
        for source, general in (("client", "The workspace's documents"), (".", "not known here")):
            self.setUp()
            self.project(source)
            self.change_documents()
            self.write("staged.txt")
            self.git("add", "staged.txt")
            done = self.run_it()
            self.assertEqual(done.returncode, 0, done.stderr)
            section = done.stdout.partition(DOCS)[2].partition(RULED)[0]
            self.assertIn(general, section)
            self.assertIn("not known here", section)
            self.assertIn("is no finding", section)
            self.assertEqual(self.named(done.stdout), [])
            self.assertIn("staged changes: staged.txt", done.stderr)
            self.assertNotIn("..", done.stderr)
            self.assertNotIn("run this again", done.stderr)
            self.assertIn(PRINTED, done.stdout)

    def test_a_given_base_needs_nothing_else(self):
        """The base of the tree: a staged file, a commit of the user's and a base branch that does not resolve are no matter."""
        self.project(".")
        self.git("branch", "-q", "-m", "main", "master")
        base = subprocess.run(["git", "-C", self.top, "rev-parse", "HEAD~1"], capture_output=True, text=True, check=True).stdout.strip()
        self.change_documents()
        self.write("staged.txt")
        self.git("add", "staged.txt")
        done = self.run_it("--base", base)
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        self.assertEqual(self.named(done.stdout), ["- constitution.md"])

    def test_a_base_that_is_no_commit_is_said(self):
        self.project("client")
        self.change_documents()
        done = self.run_it("--base", "nothing")
        self.assertEqual(done.returncode, 0)
        self.assertIn("nothing", done.stderr)
        self.assertIn("not known here", done.stdout)

    def test_the_lines_of_a_stop_stay_apart(self):
        self.project("client")
        self.git("branch", "-q", "-m", "main", "other")
        done = self.run_it()
        self.assertEqual(done.returncode, 0, done.stderr)
        self.write("specs/001-due/light-plan.md", page_with(RULES + "Because.\nAnd more.\n"))
        done = self.run_it()
        self.assertEqual(done.returncode, 1)
        self.assertEqual(len([line for line in done.stderr.splitlines() if "cannot read:" in line]), 2, done.stderr)
        self.assertNotIn("..", done.stderr)

    def test_the_agents_files_of_the_workspace_are_named_too(self):
        self.project("client")
        for path in (".claude/rules/money.md", "AGENTS.md", "CLAUDE.local.md", ".claude/settings.json", "docs/data.json", "notes.md"):
            self.write(path, "New words.\n")
        self.git("add", "-f", ".claude/rules/money.md", "CLAUDE.local.md")
        self.commit("[WIP] Light: rules")
        self.assertEqual(self.named(self.said()), ["- .claude/rules/money.md", "- AGENTS.md", "- CLAUDE.local.md", "- docs/data.json"])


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

    def test_the_approved_ticket_comes_whole_above_the_scope_table(self):
        ticket = ("### 1. Ticket: totals\n\nContext: c\nOutcome: the total is shown. Check: it is on the page\nStays separate: the old report\n"
                  "Already true: —\nDecided: —\nOut of scope: —\nDepends on: —\nOpen questions: —\n\n#### Scope\n\n"
                  "| Outcome | Place | State | Proof or answer |\n|---|---|---|---|\n| 1 | the secret page | do | |\n")
        plain = self.run_it(light_plan=LIGHT)[0]
        self.assertNotIn("## Ticket the user approved", plain.stdout)
        done = self.run_it(ticket=ticket)[0]
        self.assertEqual(done.returncode, 1)
        self.assertRegex(done.stderr, r"ticket.md has no valid approval, so the request does not hold it: .*not approved")
        self.assertEqual(done.stdout, plain.stdout)
        approve = [sys.executable, os.path.join(REPO, "scripts", "forge", "decomposition.py"), "approve", os.path.join(self.top, "ticket.md"), "1"]
        subprocess.run(approve, check=True, capture_output=True)
        done = self.run_it()[0]
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        wanted = ticket.split("\n\n#### Scope")[0].split("\n")
        self.assertIn("\n## Ticket the user approved\n" + "".join(f"> {line}".rstrip() + "\n" for line in wanted), done.stdout)
        self.assertNotIn("secret page", done.stdout)
        self.assertNotIn("**Approved**", done.stdout)
        with open(os.path.join(self.top, "ticket.md"), encoding="utf-8") as handle:
            approved = handle.read()
        os.remove(os.path.join(self.top, "light-plan.md"))
        done = self.run_it(history=HISTORY)[0]  # the full path
        self.assertIn("\n## Ticket the user approved\n> ### 1. Ticket: totals\n", done.stdout)
        done = self.run_it(ticket=approved.replace("the old report", "nothing"))[0]
        self.assertEqual((done.returncode, "## Ticket the user approved" in done.stdout), (1, False))
        self.assertIn("changed since the approval", done.stderr)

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
