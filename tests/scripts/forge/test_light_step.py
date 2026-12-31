"""Tests for scripts/forge/light-step.py (stdlib unittest; Python 3.9+).

Run: python3 tests/scripts/forge/test_light_step.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
PAGE = """# a
**Status**: Approved by user (2026-01-01)
**Base**: {base} (start)
**Not mine**: {mine}

## Files
### Step 1: orders can be read
- src/orders.ts (changed) — x
- `src/new/` (new) — x
### Step 2: they are shown
- web/**/*.vue (changed) — 3 places

## Departures
{departures}
"""


class LightStep(unittest.TestCase):
    def setUp(self):
        self.root = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        self.code = self.root
        self.start(self.root)

    def start(self, repo):
        self.git(repo, "init", "-q")
        for rel in ("src/orders.ts", "src/other.ts", "web/a/b.vue"):
            self.write(rel, "one\n", repo)
        self.git(repo, "add", "-A")
        self.git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x")
        self.base = self.git(repo, "rev-parse", "--short", "HEAD").strip()

    def git(self, repo, *args):
        return subprocess.run(["git", "-C", repo, *args], check=True, capture_output=True, text=True).stdout

    def write(self, rel, text, root=None):
        path = os.path.join(root or self.root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)

    def run_it(self, *args, mine="none", departures="none", base=None):
        self.write("specs/001-a/light-plan.md", PAGE.format(base=base or self.base, mine=mine, departures=departures))
        os.makedirs(os.path.join(self.root, ".claude"), exist_ok=True)
        return subprocess.run([sys.executable, os.path.join(REPO, "scripts", "forge", "light-step.py"), *args, "--project", self.root],
                              capture_output=True, text=True)

    def check(self, **page):
        done = self.run_it("check", "specs/001-a", **page)
        return done.returncode, [line.split(": ", 1)[1] for line in done.stdout.splitlines() if line.startswith("outside")]

    def test_files_folders_and_patterns_of_the_plan_are_inside(self):
        for rel in ("src/orders.ts", "src/new/deep/a.ts", "web/a/b.vue", "web/top.vue", "docs/a.md", ".claude/x.md", "scripts/forge/x.py"):
            self.write(rel, "one\ntwo\n")
        self.assertEqual(self.check(), (0, []))
        self.assertIn("planned: 3 files, changed: 4 files (4 product files), 6 added lines", self.run_it("check", "specs/001-a").stdout)

    def test_product_files_are_counted_as_the_scale_does(self):
        for rel in ("src/orders.ts", "src/new/a.test.ts", "src/new/README.md", "src/new/migrations/1.sql", "src/new/scripts/x.ts"):
            self.write(rel, "two\n")
        self.assertIn("changed: 5 files (1 product files)", self.run_it("check", "specs/001-a").stdout)

    def test_a_file_outside_is_named_committed_or_not(self):
        self.write("src/other.ts", "two\n")
        self.git(self.root, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qam", "y")
        self.write("src/newer.ts", "x\n")
        self.assertEqual(self.check(), (1, ["src/newer.ts", "src/other.ts"]))

    def test_the_users_files_and_explained_ones_are_not_named(self):
        self.write("src/other.ts", "two\n")
        self.write("src/newer.ts", "x\n")
        self.assertEqual(self.check(mine="src/other.ts", departures="- `src/newer.ts`: the reader needs it."), (0, []))
        self.assertEqual(self.check(departures="- src/newer.ts.bak was dropped")[1], ["src/newer.ts", "src/other.ts"])

    def test_in_a_wrapper_project_the_source_repository_is_compared(self):
        source = os.path.join(self.root, "app")
        os.makedirs(source)
        self.start(source)
        self.write(".claude/project-config.json", json.dumps({"SOURCE_ROOT": "app"}))
        self.write("src/orders.ts", "two\n", source)
        self.write("src/other.ts", "two\n", source)
        self.assertEqual(self.check(), (1, ["src/other.ts"]))
        self.assertEqual(self.check(departures="- app/src/other.ts: needed"), (0, []))

    def wrapper(self):
        source = os.path.join(self.root, "app")
        os.makedirs(source)
        self.write("client.txt", "x\n", source)  # else both first commits are the same one
        self.start(source)
        self.write(".gitignore", "app/\n")
        self.write(".claude/project-config.json", json.dumps({"SOURCE_ROOT": "app", "DEFAULT_BRANCH": "main"}))
        self.git(self.root, "branch", "-M", "main")
        self.write("docs/earlier.md", "other work\n")
        self.save("other work")
        self.git(self.root, "switch", "-qc", "spec/001-a")
        return source

    def save(self, message):
        self.git(self.root, "add", "-A")
        self.git(self.root, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", message)

    def test_a_change_of_documents_only_is_counted_in_a_wrapper_project(self):
        self.wrapper()
        self.with_page("Approved by user (2026-01-01)", "Open", self.commit_page)
        self.write("docs/guide.md", "one\ntwo\n")
        self.save("[WIP] Light: 001-a \u2014 the guide")
        self.write("docs/more/new.md", "x\n")
        self.write("README.md", "x\n")
        self.write("specs/001-a/notes.md", "x\n")
        done = self.files("- docs/guide.md, docs/more/ (new) \u2014 x")
        self.assertIn("planned: 2 files, changed: 3 files (0 product files), 4 added lines", done.stdout)
        self.assertEqual([line for line in done.stdout.splitlines() if "outside" in line], ["outside the plan: README.md"])
        self.assertNotIn("earlier", done.stdout)
        done = self.files("- README.md (new) \u2014 x")
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertIn("changed: 1 files", done.stdout)
        self.assertIn("\ndocuments changed beside the plan, not counted: docs/guide.md, docs/more/new.md\n", done.stdout)

    def test_a_colleagues_document_that_a_merge_brought_is_not_the_tasks(self):
        self.wrapper()
        self.with_page("Approved by user (2026-01-01)", "Open", self.commit_page)
        self.write("docs/guide.md", "one\n")
        self.save("the guide")
        self.git(self.root, "switch", "-q", "main")
        self.write("docs/theirs.md", "x\n")
        self.write("THEIRS.md", "x\n")
        self.save("a colleague's")
        self.git(self.root, "switch", "-q", "spec/001-a")
        self.git(self.root, "-c", "user.name=t", "-c", "user.email=t@t", "merge", "-q", "--no-ff", "-m", "Merge main", "main")
        done = self.files("- docs/guide.md (new) \u2014 x")
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertNotRegex(done.stdout, "(?i)theirs")
        self.assertIn("changed: 1 files", done.stdout)

    def test_a_planned_document_counts_in_a_standalone_project_too(self):
        self.write("docs/guide.md", "one\n")
        self.write("docs/b.md", "one\n")
        done = self.files("- docs/guide.md (new) \u2014 x")
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertIn("changed: 1 files (0 product files), 1 added lines", done.stdout)
        self.assertIn("beside the plan, not counted: docs/b.md\n", done.stdout)

    def test_before_the_plan_is_written_nothing_is_wrong(self):
        page = "# a\n**Status**: Open\n**Request**: clear — the ticket names every page\n\n## Ticket\n> words\n"
        self.write("specs/001-a/light-plan.md", page)
        call = lambda *args: subprocess.run([sys.executable, os.path.join(REPO, "scripts", "forge", "light-step.py"), *args, "--project", self.root], capture_output=True, text=True)
        done = call("check", "specs/001-a")
        self.assertEqual((done.returncode, done.stdout.count("\n"), done.stderr), (0, 1, ""), done.stdout)
        self.assertIn("no ## Files yet", done.stdout)
        for name in ("_test-rules.md", "_implement-pipeline.md", "_plan-checks.md"):
            self.write(f".claude/commands/{name}", f"FROM {name}\n")
        self.write("scripts/forge/rules-for.py", "import sys\nprint('ARGS', *sys.argv[1:])\nprint('## 2 General')\n")
        for step in ((), ("1",)):
            done = call("rules", "specs/001-a", *step)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertRegex(done.stdout, r"^\.claude/\.gate-logs/001-a-rules\.md: .*; read it to its end\n.*no ## Files yet.*run it again")
        with open(os.path.join(self.root, ".claude", ".gate-logs", "001-a-rules.md"), encoding="utf-8") as handle:
            self.assertIn("ARGS select\n", handle.read())
        self.write("specs/001-a/light-plan.md", page.replace("Open", "Approved by user (2026-01-01)"))
        self.assertEqual([call(what, "specs/001-a").returncode for what in ("check", "rules")], [2, 2])  # an approved page has lost its list
        self.write("specs/001-a/light-plan.md", page + "\n## Files\nnone\n")
        self.assertEqual(call("rules", "specs/001-a").returncode, 2)

    def test_a_path_with_brackets_and_two_files_in_one_line_can_be_explained(self):
        for rel in ("app/(shop)/[id]/page.tsx", "src/x.ts", "src/y.ts"):
            self.write(rel, "x\n")
        self.assertEqual(self.check(departures="- app/(shop)/[id]/page.tsx: needed\n- `src/x.ts` and (src/y.ts), both for the reader"), (0, []))

    def test_a_files_heading_in_the_ticket_is_not_the_plan(self):
        self.write("src/orders.ts", "two\n")
        page = PAGE
        try:
            globals()["PAGE"] = page.replace("## Files", "## Ticket\nwords\n\n## Files\n- src/theirs.ts\n\n## Files", 1)
            self.assertEqual(self.check(), (0, []))
        finally:
            globals()["PAGE"] = page

    def test_a_changed_file_beside_a_project_in_a_larger_repository_is_named(self):
        project = os.path.join(self.root, "app")
        self.write("app/src/orders.ts", "x\n")
        self.write("app/.claude/x", "x")
        self.write("app/specs/001-a/light-plan.md", PAGE.format(base=self.base, mine="none", departures="none"))
        self.write("src/other.ts", "two\n")
        done = subprocess.run([sys.executable, os.path.join(REPO, "scripts", "forge", "light-step.py"), "check", "specs/001-a", "--project", project], capture_output=True, text=True)
        self.assertEqual((done.returncode, [line for line in done.stdout.splitlines() if line.startswith("outside")]), (1, ["outside the plan: ../src/other.ts"]), done.stderr)
        for mine in ("../src/other.ts", "`src/other.ts`", "../src/", '"../src/"'):  # from the project, or as git names it
            self.write("app/specs/001-a/light-plan.md", PAGE.format(base=self.base, mine=mine, departures="none"))
            done = subprocess.run([sys.executable, os.path.join(REPO, "scripts", "forge", "light-step.py"), "check", "specs/001-a", "--project", project], capture_output=True, text=True)
            self.assertNotIn("outside", done.stdout, mine)

    def files(self, *lines, **page):
        """The check with these lines as the plan's files."""
        whole = globals()["PAGE"]
        self.addCleanup(globals().__setitem__, "PAGE", whole)
        globals()["PAGE"] = whole[:whole.index("### Step 1")] + "\n".join(lines).replace("{", "{{").replace("}", "}}") + "\n\n" + whole[whole.index("## Departures"):]
        try:
            return self.run_it("check", "specs/001-a", **page)
        finally:
            globals()["PAGE"] = whole

    def test_every_path_of_a_line_is_read(self):
        for rel in ("a/1.vue", "a/2.vue", "a/3.vue", "b/x.md", "b/y.md", "c/one/z.ts", "db/20260101_new.sql", "Makefile", "app/(shop)/[id]/page.tsx", "with space/a b.ts"):
            self.write(rel, "x\n")
        done = self.files("- a/1.vue, a/2.vue and `a/3.vue` (changed) \u2014 the forms", "- b/{x,y}.md (new, by hand)", "- c/{one,two}/*.ts (new),",
                          "  db/<timestamp>_new.sql (new) \u2014 made by a command", "- Makefile (changed): a target", "- app/(shop)/[id]/page.tsx (new) - x", "- `with space/a b.ts` \u2014 x")
        self.assertEqual((done.returncode, "outside" in done.stdout, "cannot read" in done.stdout), (0, False, False), done.stdout + done.stderr)

    def test_a_line_that_cannot_be_read_whole_is_named(self):
        self.write("src/orders.ts", "two\n")
        for line in ("- src/orders.ts and the tests of every file above (changed) \u2014 x", "- the two forms \u2014 x", "- src/orders.ts, other.ts (changed) \u2014 x",
                     "- src/orders.ts (changed) \u2014 x; src/other.ts (changed) \u2014 y", "Also src/other.ts."):
            done = self.files("- src/orders.ts (changed) \u2014 x", line)
            self.assertEqual((done.returncode, done.stdout.count("cannot read")), (1, 1), line + done.stdout)
            self.assertIn(line.lstrip("- "), done.stdout)
        done = self.files("- src/orders.ts (changed) \u2014 as `src/other.ts` does", "The generated ones are not listed.")
        self.assertEqual((done.returncode, "cannot read" in done.stdout), (0, False), done.stdout)

    def test_two_unread_lines_are_two_lines(self):
        done = self.files("- the first forms \u2014 x", "- the second forms \u2014 x", "- src/orders.ts \u2014 x")
        said = done.stdout.splitlines()
        self.assertEqual([line.split("): ")[1].split(" \u2014")[0] for line in said if line.startswith("cannot read")], ["the first forms", "the second forms"])
        self.assertTrue(done.stdout.endswith("line of its own\n"), done.stdout)

    def test_words_in_brackets_after_the_dash_are_no_second_entry(self):
        for line in ("- src/orders.ts (changed) \u2014 a field (new), types (generated from the schema)", "* src/orders.ts (changed) \u2014 `read()` (changed)"):
            done = self.files(line)
            self.assertEqual((done.returncode, "cannot read" in done.stdout), (0, False), done.stdout)
        for more in ("`src/other.ts` (new)", "src/deep/ (changed)"):
            self.assertIn("a second entry", self.files("- src/orders.ts (changed) \u2014 x; " + more).stdout)

    def test_a_star_bullet_is_no_pattern(self):
        self.write("top.ts", "x\n")
        self.assertIn("outside the plan: top.ts", self.files("* src/orders.ts (changed) \u2014 x").stdout)

    def test_a_top_file_behind_a_path_gets_its_remedy_said(self):
        self.assertIn("a file of the top folder on a line of its own", self.files("- src/orders.ts, package.json (changed) \u2014 x").stdout)

    def commit_page(self, **page):
        self.run_it("check", "specs/001-a", **page)
        self.git(self.root, "add", "specs")
        self.git(self.root, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "page")
        return self.git(self.root, "rev-parse", "--short", "HEAD").strip()

    def with_page(self, old, new, call):
        whole = globals()["PAGE"]
        globals()["PAGE"] = whole.replace(old, new)
        try:
            return call()
        finally:
            globals()["PAGE"] = whole

    def test_the_border_is_the_approved_plan_not_the_present_one(self):
        self.with_page("Approved by user (2026-01-01)", "Open", lambda: self.commit_page())
        approved = self.commit_page()
        for rel in ("src/other.ts", "src/more.ts", "src/new/a.ts"):
            self.write(rel, "two\n")
        grown = ("- src/orders.ts (changed) \u2014 x", "- src/orders.ts (changed) \u2014 x\n- src/other.ts, src/more.ts (changed) \u2014 x")
        self.with_page(*grown, lambda: self.commit_page())  # the page follows the change, committed
        done = self.with_page(*grown, lambda: self.run_it("check", "specs/001-a", departures="- src/other.ts \u2014 the reader needs it"))
        self.assertEqual(done.returncode, 1, done.stdout)
        self.assertIn(f"compared with the plan approved in {approved}", done.stdout)
        self.assertIn("\nadded since the approval: src/other.ts \u2014 the reader needs it\n", done.stdout)
        self.assertIn("\noutside the plan: src/more.ts\n", done.stdout)
        self.assertNotIn("src/new/a.ts", done.stdout)
        closed = self.with_page("Approved by user (2026-01-01)", "Complete", lambda: self.with_page(*grown, lambda: self.run_it("check", "specs/001-a", departures="- src/{other,more}.ts \u2014 both read it")))
        self.assertEqual((closed.returncode, "added since the approval: src/more.ts, src/other.ts <- src/{other,more}.ts \u2014 both read it" in closed.stdout), (0, True), closed.stdout)

    def test_a_second_approval_draws_the_border_again(self):
        self.commit_page()
        self.with_page("Approved by user (2026-01-01)", "Open", lambda: self.commit_page())
        self.write("src/other.ts", "two\n")
        grown = ("- src/orders.ts (changed) \u2014 x", "- src/orders.ts (changed) \u2014 x\n- src/other.ts (changed) \u2014 x")
        second = self.with_page(*grown, lambda: self.commit_page())
        done = self.with_page(*grown, lambda: self.run_it("check", "specs/001-a"))
        self.assertEqual((done.returncode, second in done.stdout, "added since" in done.stdout), (0, True, False), done.stdout)

    def test_a_second_approval_on_another_day_counts_without_an_open_page_between(self):
        first = self.commit_page()
        self.write("src/other.ts", "two\n")
        grown = ("- src/orders.ts (changed) \u2014 x", "- src/orders.ts (changed) \u2014 x\n- src/other.ts (changed) \u2014 x")
        check = lambda: self.with_page(*grown, lambda: self.run_it("check", "specs/001-a"))
        self.with_page(*grown, lambda: self.commit_page())  # the same approval: the list alone draws no border
        self.assertEqual((check().returncode, first in check().stdout), (1, True))
        second = self.with_page("(2026-01-01)", "(2026-01-02)", lambda: self.with_page(*grown, lambda: self.commit_page()))
        self.with_page("(2026-01-01)", "(2026-01-02), noted", lambda: self.with_page(*grown, lambda: self.commit_page(departures="- x")))
        done = check()
        self.assertEqual((done.returncode, second in done.stdout), (0, True), done.stdout)

    def test_without_an_approval_in_git_it_says_what_it_compared_with(self):
        self.assertIn("no approved plan is committed: compared with the page as it stands", self.run_it("check", "specs/001-a").stdout)

    def test_an_open_plan_says_whether_the_request_is_clear(self):
        head = "# a\n**Status**: {status}\n{line}\n## Ticket\n> words, unclear or not\n> **Request**: clear — x\n\n## Task\n> unclear — too\n"
        self.write("scripts/forge/rules-for.py", "print('## 2 General')\n")
        for name in ("_test-rules.md", "_implement-pipeline.md", "_plan-checks.md"):
            self.write(f".claude/commands/{name}", "x\n")

        def calls(line, status="Open", eol="\n"):
            self.write("specs/001-a/light-plan.md", head.format(status=status, line=line).replace("\n", eol))
            found = []
            for what in ("rules", "check"):
                done = subprocess.run([sys.executable, os.path.join(REPO, "scripts", "forge", "light-step.py"), what, "specs/001-a", "--project", self.root],
                                      capture_output=True, text=True)
                self.assertNotIn("Traceback", done.stderr)
                found.append((done.returncode, done.stderr))
            self.assertEqual(found[0][0], found[1][0], found)
            return found[0]

        def refused(wanted, line, **more):
            code, said = calls(line, **more)
            self.assertEqual((code, said.count("\n")), (1, 1), said)
            self.assertRegex(said, wanted)

        clear, unclear = "**Request**: clear — the ticket names every page\n", '**Request**: unclear — "added once"\n'
        for eol in ("\n", "\r\n"):
            self.assertEqual(calls(clear, eol=eol)[0], 0)
        refused(r"no \*\*Request\*\* line.*write under \*\*Status\*\*: `\*\*Request\*\*: clear", "")
        refused(r"no \*\*Request\*\* line", "", status="")
        for line in ("**Request**:\n", "**Request**: clear\n", "**Request**: clear - x\n", "**Request**: maybe — x\n",
                     "**Request**: clear — <what settles it>\n", clear + unclear):
            for status in ("Open", "Approved by user (2026-01-01)"):
                with self.subTest(line=line, status=status):
                    code, said = calls(line, status=status)
                    if status == "Open":
                        self.assertEqual(code, 1, said)
                    self.assertIn("**Request**", said)
        for status in ("Approved by user (2026-01-01)", "Complete", "Declined (2026-01-01): no", "Full path (2026-01-01)"):
            self.assertNotIn("**Request**", calls("", status=status)[1])
        approval = r".*approved by the user: on their yes `python3 scripts/forge/decomposition\.py approve specs/001-a/ticket\.md 1`"
        refused("specs/001-a/ticket.md is missing" + approval, unclear)
        self.assertEqual(calls(clear)[0], 0)
        # a live run answered the question, rewrote the line to clear and planned without a ticket
        calls(unclear)
        self.git(self.root, "add", "specs/001-a/light-plan.md")
        self.git(self.root, "commit", "-q", "-m", "asked")
        refused("specs/001-a/ticket.md is missing -> the request was unclear, an answer alone does not settle it" + approval, clear)
        refused("the request was unclear", "", status="Approved by user (2026-01-01)")  # the line taken out
        ticket = ("### 1. Ticket: x\n\nContext: c\nOutcome: it works. Check: it is seen\nStays separate: —\nAlready true: —\nDecided: —\n"
                  "Out of scope: —\nDepends on: —\nOpen questions: —\n\n#### Scope\n\n| Outcome | Place | State | Proof or answer |\n|---|---|---|---|\n| 1 | page | do | |\n")
        self.write("specs/001-a/ticket.md", ticket)
        for status in ("Open", "Approved by user (2026-01-01)", "Complete"):
            refused(r"specs/001-a/ticket.md: ticket: not approved.*approve specs/001-a/ticket.md 1", unclear, status=status)
        subprocess.run([sys.executable, os.path.join(REPO, "scripts", "forge", "decomposition.py"), "approve", "specs/001-a/ticket.md", "1"],
                       cwd=self.root, check=True, capture_output=True)
        for status in ("Open", "Approved by user (2026-01-01)"):
            code, said = calls(unclear, status=status)
            self.assertNotIn("ticket", said)
            self.assertNotIn("**Request**", said)
        self.assertEqual(calls(unclear)[0], 0)
        with open(os.path.join(self.root, "specs/001-a/ticket.md"), encoding="utf-8") as handle:
            approved = handle.read()
        self.write("specs/001-a/ticket.md", approved.replace("it works", "it half works"))
        for line in (unclear, clear):  # the line rewritten to clear does not take the check of the file away
            refused("changed since the approval", line)
        self.write("specs/001-a/ticket.md", approved.replace("Context: c\n", ""))
        refused(r"ticket, Context: missing.*and 1 more: `python3 scripts/forge/decomposition.py ticket specs/001-a/ticket.md`", unclear)

    def test_bad_input_is_said(self):
        done = self.run_it("check", "specs/001-a", base="nothing")
        self.assertEqual((done.returncode, "**Base**" in done.stderr), (2, True))
        self.assertEqual(self.run_it("rules", "specs/001-a", "7").returncode, 2)

    def test_the_rules_of_area_documents_are_among_them_and_need_no_file_per_step(self):
        for name in ("_test-rules.md", "_implement-pipeline.md", "_plan-checks.md"):
            self.write(f".claude/commands/{name}", "x\n")
        self.write("constitution.md", "## 2. A\n\n- GENERAL\n")
        for name, source in (("orders", "src/orders.ts"), ("web", "web/a/b.vue")):
            self.write(f"docs/{name}.md", f"# T\n\n**Covers**: x\n**Sources**: `{source}`\n**Entry points**: none\n\n## Rules\n\n- {name}-RULE\n")
        folder = os.path.join(self.root, "scripts", "forge")
        os.makedirs(folder)
        for name in os.listdir(os.path.join(REPO, "scripts", "forge")):
            if name.endswith(".py"):
                shutil.copy(os.path.join(REPO, "scripts", "forge", name), folder)
        for step in ("1", "2"):
            self.assertIn(f"it holds every rule for step {step}", self.run_it("rules", "specs/001-a", step).stdout)
        with open(os.path.join(self.root, ".claude", ".gate-logs", "001-a-rules.md"), encoding="utf-8") as handle:
            rules = handle.read()
        self.assertLess(rules.index("GENERAL"), rules.index("- orders-RULE"))
        self.write("constitution.md", "## 2. A\n\n- " + "word " * 14000 + "\n")
        hint = "tell the user once, with your next message: no section of constitution.md says for which files"
        self.assertNotIn(hint, self.run_it("rules", "specs/001-a", "1").stdout)  # the task has its file already
        shutil.rmtree(os.path.join(self.root, ".claude", ".gate-logs"))
        self.assertEqual([hint in self.run_it("rules", "specs/001-a", step).stdout for step in ("1", "2")], [True, False])
        shutil.rmtree(os.path.join(self.root, ".claude", ".gate-logs"))
        os.environ["FORGE_RULES_TOKENS"] = "16000"
        self.addCleanup(os.environ.pop, "FORGE_RULES_TOKENS", None)
        self.assertNotIn(hint, self.run_it("rules", "specs/001-a", "1").stdout)
        self.assertIn("- web-RULE", rules)

    def test_the_rules_are_those_of_the_step_and_every_shared_part(self):
        os.makedirs(os.path.join(self.root, ".claude", "commands"))
        for name in ("_test-rules.md", "_implement-pipeline.md", "_plan-checks.md", "_source-repo.md"):
            shutil.copy(os.path.join(REPO, ".claude", "commands", name), os.path.join(self.root, ".claude", "commands"))
        self.write("scripts/forge/rules-for.py", "import sys\nfiles = sys.argv[3:]\nprint('RULES FOR', *files)\nprint('## 2 General')\n"
                   "if files == ['web/**/*.vue']:\n    print('## 3 Left out of the larger list for size')\n")
        done = self.run_it("rules", "specs/001-a", "2")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertRegex(done.stdout, r"^\.claude/\.gate-logs/001-a-rules-2\.md: .*; read it to its end\n$")
        self.assertIn("it holds every rule for step 1 and has new ones: read it to its end\n", self.run_it("rules", "specs/001-a", "1").stdout)
        held = self.run_it("rules", "specs/001-a", "1").stdout  # one file for every step that the whole plan's rules hold
        self.assertRegex(held, r"^\.claude/\.gate-logs/001-a-rules\.md: .*; it holds every rule for step 1: read it to its end, unless you have done so in this session since the last compaction\n$")
        self.assertFalse(os.path.exists(os.path.join(self.root, ".claude", ".gate-logs", "001-a-rules-1.md")))
        with open(os.path.join(self.root, ".claude", ".gate-logs", "001-a-rules-2.md"), encoding="utf-8") as handle:
            rules = handle.read()
        self.assertIn("RULES FOR web/**/*.vue\n", rules)
        for sign in ("# Test Rules: What a Test Must Prove", "## Implementer Rules", "11. Add no option", "## Existing types"):
            self.assertIn(sign, rules)
        self.assertNotIn("## Reuse Section", rules)
        self.assertNotIn("Isolation", rules)
        os.makedirs(os.path.join(self.root, "app"))
        self.write(".claude/project-config.json", json.dumps({"SOURCE_ROOT": "app"}))
        self.run_it("rules", "specs/001-a", "2")
        with open(os.path.join(self.root, ".claude", ".gate-logs", "001-a-rules-2.md"), encoding="utf-8") as handle:
            rules = handle.read()
        for title in ("Source Root", "WIP Commit", "Isolation"):  # what building needs, each with its text
            self.assertRegex(rules, rf"\n## {title}\n+[^\s#]")
        for title in ("Clean Start", "Checkpoint", "Scope", "Squash", "Base Branch", "Rebase", "Push"):
            self.assertNotIn(f"\n## {title}\n", rules)
        self.assertIn("`$SOURCE_CHECKPOINT` is the page's **Base**", rules)
        os.remove(os.path.join(self.root, ".claude", "project-config.json"))
        self.run_it("rules", "specs/001-a")
        with open(os.path.join(self.root, ".claude", ".gate-logs", "001-a-rules.md"), encoding="utf-8") as handle:
            self.assertIn("RULES FOR src/orders.ts src/new/ web/**/*.vue\n", handle.read())
        long = "print('## 4 Long')\nfor n in range(1000):\n    print('rule', n, 'x' * 90)\n"
        with open(os.path.join(self.root, "scripts", "forge", "rules-for.py"), "a", encoding="utf-8") as handle:
            handle.write(long)
        said = self.run_it("rules", "specs/001-a", "1").stdout
        self.assertRegex(said, r"; it holds every rule for step 1 and has new ones: read it to its end\n")
        with open(os.path.join(self.root, ".claude", ".gate-logs", "001-a-rules.md"), encoding="utf-8") as handle:
            text = handle.read()
        self.assertIn(f"about {round(len(text) / 2500)}k tokens", said)
        parts = [tuple(map(int, part.split("-"))) for part in said.split("in parts, by line: ")[1].strip().split(", ")]
        lines = text.splitlines(keepends=True)
        self.assertEqual((parts[0][0], parts[-1][1]), (1, len(lines)))
        self.assertTrue(all(before[1] + 1 == after[0] for before, after in zip(parts, parts[1:])))
        self.assertTrue(all(len("".join(lines[a - 1:b])) <= 50000 for a, b in parts), parts)


if __name__ == "__main__":
    unittest.main()
