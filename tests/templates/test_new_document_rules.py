"""How a new document under `docs/` is researched and written stands in one place.

`/frg:onboard` and `/frg:refresh-docs` launch the same agent for it. Two copies of the steps drifted
apart, and the documents refresh created were poorer. The steps are in `.claude/commands/_project-docs.md`
("A New Document"); whoever creates a document points there. These tests fail when a caller loses the
pointer, when the section loses a step, or when a caller grows a copy of its own.

The same holds for a run with several agents: its files, prompt and report stand in `_docs-run.md`, which
only the launching session reads, so that neither command passes shared text or whole reports through the main session again.

Run: python3 -m unittest discover -s tests/templates -v
"""
import importlib.util
import os
import re
import subprocess
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
COMMANDS = os.path.join(REPO, ".claude", "commands")
SHARED = os.path.join(COMMANDS, "_project-docs.md")
RUN = os.path.join(COMMANDS, "_docs-run.md")
ONBOARD = os.path.join(COMMANDS, "frg", "onboard.md")
REFRESH = os.path.join(COMMANDS, "frg", "refresh-docs.md")
FINALIZE = os.path.join(COMMANDS, "frg", "finalize.md")
FIX = os.path.join(COMMANDS, "frg", "fix.md")
FIX_DOCS = os.path.join(REPO, ".claude", "commands", "_fix-docs.md")
TECH_WRITER = os.path.join(REPO, ".claude", "templates", "agents", "tech-writer.template.md")

TITLE = "A New Document"
REPEAT_WORDS = 15


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def section(text, heading):
    """The text below a heading, up to the next one of the same or a higher level."""
    level = len(heading) - len(heading.lstrip("#"))
    return re.split(r"^#{1,%d} " % level, text.split(heading + "\n", 1)[1], maxsplit=1, flags=re.M)[0]


def prompt(path, mode):
    """The fenced prompt that selects this mode of the tech-writer."""
    return next(block for block in read(path).split("```")[1::2] if f"**{mode}**" in block)


def word_runs(text, size):
    words = re.findall(r"[\w§/.-]+", text.lower())
    return {" ".join(words[i:i + size]) for i in range(len(words) - size + 1)}


class NewDocumentRulesTest(unittest.TestCase):
    def setUp(self):
        self.rules = section(read(SHARED), f"## {TITLE}")
        self.launch = read(RUN)
        self.batched = {"onboard.md": section(read(ONBOARD), "### From 50 Source Files On"),
                        "refresh-docs.md": section(read(REFRESH), "### 3.2: Batched Invocation")}
        self.prompts = {"onboard.md": prompt(ONBOARD, "ONBOARDING MODE"), "refresh-docs.md": prompt(REFRESH, "REFRESH MODE")}

    def test_the_section_holds_every_step(self):
        steps = re.findall(r"^\d+\. .*$", self.rules, re.M)
        for name, signs in {"function bodies": ("bodies of the functions", "`.env`"), "callers": ("Search", "callers", "entry points"),
                            "earlier documents": ("project-docs.py removed", "Prior Notes"),
                            "reasons": ("git log -S", "git -C <Source Root>", "Pitfalls"),
                            "unread files": ('"Not here"', "did not read"),
                            "known elsewhere": ("line in `docs/overview.md`", "link from `docs/architecture.md`",
                                                "docs/api/<resource>.md", "another agent")}.items():
            found = [step for step in steps if all(sign in step for sign in signs)]
            self.assertEqual(len(found), 1, f"{name}: one step with {signs}")

    def test_the_rules_section_asks_for_business_rules_as_sentences(self):
        text = section(read(SHARED), "## The Rules Section")
        for sign in ("full sentence", "One rule per line", "the symbol and the file that decide it", "Where rules hide", "one of the Sources"):
            self.assertIn(sign, text)
        for kind in ("refusal", "constraint", "calculation", "change of state", "permission", "limit"):
            self.assertIn(kind, text)
        self.assertIn("which rule did it add, alter or end?", section(read(SHARED), "## An Update After a Change"))

    def test_whoever_updates_a_document_points_to_the_question(self):
        for path in (REFRESH, FINALIZE, FIX_DOCS, TECH_WRITER, os.path.join(COMMANDS, "_light-close.md")):
            self.assertIn("An Update After a Change", read(path), os.path.basename(path))

    def test_whoever_creates_a_document_points_to_the_section(self):
        for name, text in {**self.prompts, "finalize.md": section(read(FINALIZE), "## PHASE 2: Feature Documentation"),
                           "tech-writer.template.md": read(TECH_WRITER)}.items():
            self.assertIn("_project-docs.md", text, name)
            self.assertRegex(text, f"[\"']{TITLE}[\"']", name)

    def test_the_fix_prompt_lets_the_agent_create_a_document(self):
        launch = read(FIX_DOCS).split("## Launch Tech-Writer", 1)[1].split("```")[1]
        self.assertRegex(launch, r"write one for a new area, as `\.claude/commands/_project-docs\.md` says")

    def test_nobody_keeps_a_copy(self):
        rules = word_runs(self.rules, REPEAT_WORDS)
        for path in (ONBOARD, REFRESH, FINALIZE, FIX, FIX_DOCS, TECH_WRITER):
            self.assertEqual(sorted(word_runs(read(path), REPEAT_WORDS) & rules)[:1], [], os.path.basename(path))

    def test_both_prompts_give_the_agent_what_the_section_needs(self):
        for name, text in self.prompts.items():
            self.assertIn("## Prior Notes", text, name)
            self.assertRegex(text, r"(?i)## (?:All|New) Documents of", name)

    def test_area_agents_leave_the_overview_to_the_last_agent(self):
        self.assertRegex(self.for_agents(), r"`docs/overview\.md` and `docs/architecture\.md` are the last agent's")

    def test_refresh_plans_its_new_documents(self):
        plan = section(read(REFRESH), "### 1.3: Map to Documents")
        for sign in ("project-docs.py place ", "project-docs.py removed", "docs/api/<resource>.md", "docs/guides/<topic>.md", "DOCS_LAYOUT"):
            self.assertIn(sign, plan)

    def shell(self, start):
        """The one command of `_docs-run.md` that begins so, as it is printed there."""
        found = re.findall(r"`(%s[^`]+)`" % re.escape(start), self.launch)
        self.assertEqual(len(found), 1, start)
        return found[0]

    def for_agents(self):
        """What the command printed in `_docs-run.md` adds to the run file."""
        command = self.shell("sed -n ").split(" >> ")[0]
        return subprocess.run(["bash", "-c", command], cwd=REPO, capture_output=True, text=True, check=True).stdout

    def test_the_shell_commands_of_a_run_do_what_the_text_says(self):
        with tempfile.TemporaryDirectory() as root:
            def run(command):
                return subprocess.run(["bash", "-c", command], cwd=root, capture_output=True, text=True, check=True).stdout

            def write(name, text):
                with open(os.path.join(root, name), "w", encoding="utf-8") as handle:
                    handle.write(text)

            run("git init -q . && mkdir -p .claude/commands")
            write(".claude/commands/_docs-run.md", self.launch)
            run("git add -A")
            before = run("git status --porcelain -uall")
            run(self.shell("mkdir -p .docs-run"))
            write(".docs-run/plan.md", "# Run of /frg:onboard\n")
            run(self.shell("sed -n "))
            with open(os.path.join(root, ".docs-run", "plan.md"), encoding="utf-8") as handle:
                plan = handle.read()
            self.assertTrue(plan.startswith("# Run of /frg:onboard\n## For Every Agent of the Run\n"))
            self.assertIn("## For the project memory\n", plan)
            write(".docs-run/agent-1.md", "## Documents\nd1\n\n## Not covered\nn1\n\n## For the project memory\nm1\n")
            write(".docs-run/agent-2.md", "## Read\nr2\n\n## Not covered\nn2\n\n## For the project memory\nm2\n")
            printed = [line for line in run(self.shell("grep ")).splitlines() if line and line[0] not in "#-"]
            self.assertEqual(printed, ["n1", "m1", "n2", "m2"])
            run("git add -A")
            self.assertEqual(run("git status --porcelain -uall"), before, "the run files stay out of git")

    def test_no_agent_is_launched_twice(self):
        self.assertIn("**An agent has finished when its report is there**, and only then", self.launch)
        steps = re.findall(r"^\d+\. .*$", section(self.launch, "## Continuing a Run"), re.M)
        self.assertEqual(len(steps), 4)
        for step, signs in zip(steps, (("list `.docs-run/`", "proves nothing"),
                                       ("still runs", "wait for it", "Never launch a second agent", "/tasks"),
                                       ("No report and it does not run", "launch it", "only in step 4"),
                                       ("step 3", "step 4"))):
            for sign in signs:
                self.assertIn(sign, step)
        self.assertIn("none of its agents still runs", self.launch)
        self.assertIn("leave your report as it is", self.launch)

    def test_the_launch_shows_the_plan_and_the_last_agent_comes_last(self):
        steps = re.findall(r"^\d+\. .*$", section(self.launch, "## The Launch"), re.M)
        self.assertEqual(len(steps), 5)
        for step, signs in zip(steps, (("run file",), ("except the last", "message that ends the launching turn", "this text"), ("project-docs.py check", "goes back"),
                                       ("no correction runs", "last agent"), ("Only now", "memory"))):
            for sign in signs:
                self.assertIn(sign, step)
        text = section(self.launch, "## The Launch").split("```")[1]
        for sign in ("[document]", "agents", "source files", "model", "`/compact` is safe"):
            self.assertIn(sign, text)
        self.assertRegex(read(ONBOARD), r"the message that ends the launching turn does this")
        self.assertRegex(self.batched["refresh-docs.md"], r"message that ends the launching turn is the text")
        for name, text in self.batched.items():
            self.assertIn('"The Launch"', text, name)

    def test_no_command_has_a_wildcard_outside_quotes(self):
        for path in (RUN, ONBOARD, REFRESH):
            for command in re.findall(r"`((?:awk|sed|grep|rm|cat|ls|git|mkdir|python3) [^`]*)`", read(path)):
                self.assertNotRegex(re.sub(r"'[^']*'", "", command), r"[*?]", os.path.basename(path))

    def test_a_continued_refresh_keeps_its_baseline(self):
        text = read(REFRESH)
        self.assertRegex(section(text, "## Prerequisites"), r"goes on at 3\.2, with the baseline saved in `\.docs-run/baseline\.txt`")
        self.assertRegex(text, r"(?m)^A run that starts \(no `\.docs-run/plan\.md`\) takes the baseline")
        self.assertIn(".docs-run/baseline.txt", self.batched["refresh-docs.md"])
        self.assertNotIn("grep -lF", text)

    def test_both_commands_run_several_agents_by_the_shared_text(self):
        for name, text in self.batched.items():
            self.assertIn("_docs-run.md", text, name)
            self.assertIn('"Continuing a Run"', text, name)
            self.assertEqual(sorted(word_runs(text, REPEAT_WORDS) & word_runs(self.launch, REPEAT_WORDS))[:1], [], name)
        for name, path in {"onboard.md": ONBOARD, "refresh-docs.md": REFRESH}.items():
            text = read(path)
            self.assertRegex(text, r"When `\.docs-run/plan\.md` exists: read `\.claude/commands/_docs-run\.md`", name)
            self.assertIn("rm -rf .docs-run", text, name)

    def test_no_report_passes_through_the_main_session(self):
        for name, path in {"onboard.md": ONBOARD, "refresh-docs.md": REFRESH, "_docs-run.md": RUN}.items():
            self.assertNotRegex(read(path), r"(?i)reports, whole", name)

    def test_the_rows_of_an_agent_stand_only_in_the_run_file(self):
        text = next(block for block in self.launch.split("```")[1::2] if block.lstrip().startswith("You are operating in"))
        self.assertNotRegex(text, r"(?m)^#")
        for sign in (".claude/commands/_project-docs.md", ".docs-run/plan.md", "## Agent [n]", ".docs-run/agent-[n].md"):
            self.assertIn(sign, text)
        self.assertIn("## Agent 1\n", self.launch)

    def test_the_memory_step_of_several_agents_needs_no_document(self):
        memory = self.for_agents().split("## For the project memory\n", 1)[1]
        self.assertIn("Only what your documents do not already say", memory)
        for name, text in {"onboard.md": section(read(ONBOARD), "### 3.2: Update Memory"),
                           "refresh-docs.md": section(read(REFRESH), "## PHASE 6: Memory Update")}.items():
            self.assertRegex(text, r"(?m)^.*(?:Several agents|batched run): .*`For the project memory`, as it stands", name)
            for line in text.splitlines():
                if "Several agents" in line or "batched run" in line:
                    self.assertNotIn("not repeated", line, name)

    def test_a_run_with_one_agent_uses_no_run_files(self):
        for name, text in self.prompts.items():
            self.assertNotIn(".docs-run/plan.md", text, name)
            self.assertIn("## Instructions", text, name)
        self.assertNotIn("docs-run", read(SHARED))

    def test_every_close_asks_for_the_agreed_rules_and_names_what_is_left(self):
        for path, source, told in ((FINALIZE, r"agreed in its criteria and decisions and in the answers", "**Rules in no document**"),
                                   (os.path.join(COMMANDS, "_light-close.md"), r"agreed in the plan's Answers, Assumptions and Acceptance criteria", "**Rules in no document**"),
                                   (FIX_DOCS, r"the `## Fix` block of `\.claude/wip\.md`", None)):
            text, name = read(path), os.path.basename(path)
            self.assertRegex(text, source, name)
            self.assertRegex(text, r"[Aa]nswer for each agreed rule", name)
            self.assertIn("What the session does", text, name)
            if told:
                self.assertIn(told, text, name)
        self.assertIn("**Rules in no document**", read(FIX))

    def test_a_new_run_clears_what_an_earlier_one_left_but_no_unfinished_run(self):
        first, second = re.search(r"```\n(\[ -e [^\n]*)\n(mkdir -p \.docs-run[^\n]*)\n", read(REFRESH)).groups()
        with tempfile.TemporaryDirectory() as folder:
            os.mkdir(os.path.join(folder, ".docs-run"))
            for left, kept in (("agent-1.md", False), ("plan.md", True)):
                open(os.path.join(folder, ".docs-run", left), "w").close()
                subprocess.run(["sh", "-c", f"{first}\n{second}"], cwd=folder, check=True)
                self.assertIs(os.path.exists(os.path.join(folder, ".docs-run", left)), kept, left)

    def test_refresh_compares_every_listed_file_with_the_reports(self):
        text = read(REFRESH)
        self.assertRegex(text, r"project-docs\.py changed .* > \.docs-run/changed\.txt")
        self.assertRegex(self.prompts["refresh-docs.md"], r"`\.docs-run/changed\.txt`: read it whole\. Every file on it is yours to open and to answer for")
        self.assertIn("each of those stands in exactly one section", self.batched["refresh-docs.md"])
        report = section(read(SHARED), "## The Report")
        self.assertIn("project-docs.py answered <list> <your report>", report)
        for sign in ("not that the answer is true", "without narrowing what is to be read or answered", "waits until the writer has finished", "never writes or changes an answer itself"):
            self.assertIn(sign, report)
        self.assertIn("### Rules in no document:", text)
        self.assertIn("## Files", self.for_agents())

    def test_the_forms_of_the_report_are_those_the_script_reads(self):
        spec = importlib.util.spec_from_file_location("project_docs", os.path.join(REPO, "scripts", "forge", "project-docs.py"))
        docs = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(docs)
        forms = re.findall(r"^- `(file: .*?)`(?:: |\.$)", section(read(SHARED), "## The Report"), re.M)
        self.assertEqual(len(forms), 4)
        answers = [docs._ANSWER_RE.match(form).group(2) for form in forms]
        self.assertTrue(docs._CITED_RE.match(answers[0]))
        self.assertEqual((answers[1], bool(docs._BELONGS_RE.match(answers[2].replace('<document, or "no document">', "docs/x.md"))), answers[3][:8]), ("nothing", True, "not read"))

    def test_the_sections_a_command_reads_are_in_the_report(self):
        form = self.for_agents().split("```")[1]
        order = re.findall(r"^## (.+)$", form, re.M)
        self.assertEqual(order[-3:], ["Documents", "Not covered", "For the project memory"], "a command reads from one of them to the end")
        headings = set(order)
        self.assertIn(re.search(r"\^## (.+?)\$", self.shell("grep ")).group(1), headings)
        for name, text in self.batched.items():
            line = next(line for line in text.splitlines() if "**From the reports**" in line)
            wanted = set(re.findall(r"`([A-Z][^`]+)`", line))
            self.assertTrue(wanted, name)
            self.assertLessEqual(wanted, headings, name)

    def test_the_run_folder_is_not_one_that_claude_code_protects(self):
        folder = re.search(r"mkdir -p (\S+) && echo '\*' > \1/\.gitignore", self.launch).group(1)
        self.assertNotRegex(folder, r"^(\.git|\.claude|docs)(/|$)")


if __name__ == "__main__":
    unittest.main()
