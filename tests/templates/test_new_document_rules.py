"""How a new document under `docs/` is researched and written stands in one place.

`/frg:onboard` and `/frg:refresh-docs` launch the same agent for it. Two copies of the steps drifted
apart, and the documents refresh created were poorer. The steps are in `.claude/commands/_project-docs.md`
("A New Document"); whoever creates a document points there. These tests fail when a caller loses the
pointer, when the section loses a step, or when a caller grows a copy of its own.

The same holds for a run with several agents: its files, prompt and report stand in "A Run with Several Agents", so that
neither command passes shared text or whole reports through the main session again.

Run: python3 -m unittest discover -s tests/templates -v
"""
import os
import re
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
COMMANDS = os.path.join(REPO, ".claude", "commands")
SHARED = os.path.join(COMMANDS, "_project-docs.md")
ONBOARD = os.path.join(COMMANDS, "frg", "onboard.md")
REFRESH = os.path.join(COMMANDS, "frg", "refresh-docs.md")
FINALIZE = os.path.join(COMMANDS, "frg", "finalize.md")
FIX = os.path.join(COMMANDS, "frg", "fix.md")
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
        self.run = read(SHARED).split("## A Run with Several Agents\n", 1)[1].split("## A Document in Free Form\n", 1)[0]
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

    def test_whoever_creates_a_document_points_to_the_section(self):
        for name, text in {**self.prompts, "finalize.md": section(read(FINALIZE), "## PHASE 2: Feature Documentation"),
                           "tech-writer.template.md": read(TECH_WRITER)}.items():
            self.assertIn("_project-docs.md", text, name)
            self.assertRegex(text, f"[\"']{TITLE}[\"']", name)

    def test_the_fix_prompt_lets_the_agent_create_a_document(self):
        launch = read(FIX).split("### 7.5.1: Launch Tech-Writer", 1)[1].split("```")[1]
        self.assertRegex(launch, r"write one for a new area, as `\.claude/commands/_project-docs\.md` says")

    def test_nobody_keeps_a_copy(self):
        rules = word_runs(self.rules, REPEAT_WORDS)
        for path in (ONBOARD, REFRESH, FINALIZE, FIX, TECH_WRITER):
            self.assertEqual(sorted(word_runs(read(path), REPEAT_WORDS) & rules)[:1], [], os.path.basename(path))

    def test_both_prompts_give_the_agent_what_the_section_needs(self):
        for name, text in self.prompts.items():
            self.assertIn("## Prior Notes", text, name)
            self.assertRegex(text, r"(?i)## (?:All|New) Documents of", name)

    def test_area_agents_leave_the_overview_to_the_last_agent(self):
        self.assertRegex(self.run, r"`docs/overview\.md` and `docs/architecture\.md` are another agent's")

    def test_refresh_plans_its_new_documents(self):
        plan = section(read(REFRESH), "### 1.3: Map to Documents")
        for sign in ("project-docs.py place ", "project-docs.py removed", "docs/api/<resource>.md", "docs/guides/<topic>.md", "DOCS_LAYOUT"):
            self.assertIn(sign, plan)

    def test_both_commands_run_several_agents_by_the_shared_text(self):
        for name, text in self.batched.items():
            self.assertIn('"A Run with Several Agents"', text, name)
            self.assertIn('"Continuing a Run"', text, name)
            self.assertEqual(sorted(word_runs(text, REPEAT_WORDS) & word_runs(self.run, REPEAT_WORDS))[:1], [], name)
        for name, path in {"onboard.md": ONBOARD, "refresh-docs.md": REFRESH}.items():
            text = read(path)
            self.assertIn("When `.docs-run/plan.md` exists", text, name)
            self.assertIn("rm -rf .docs-run", text, name)

    def test_no_report_passes_through_the_main_session(self):
        for name, path in {"onboard.md": ONBOARD, "refresh-docs.md": REFRESH, "_project-docs.md": SHARED}.items():
            self.assertNotRegex(read(path), r"(?i)reports, whole", name)

    def test_a_run_with_one_agent_uses_no_run_files(self):
        for name, text in self.prompts.items():
            self.assertNotIn(".docs-run", text, name)
            self.assertIn("## Instructions", text, name)

    def test_the_sections_a_command_reads_are_in_the_report(self):
        form = self.run.rsplit("```", 2)[1]
        headings = set(re.findall(r"^## (.+)$", form, re.M))
        printed = set(re.search(r"\^## \((.+?)\)\$", self.run).group(1).split("|"))
        self.assertLessEqual(printed, headings)
        for name, text in self.batched.items():
            line = next(line for line in text.splitlines() if "**From the reports**" in line)
            wanted = set(re.findall(r"`([A-Z][^`]+)`", line))
            self.assertTrue(wanted, name)
            self.assertLessEqual(wanted, headings, name)

    def test_the_run_folder_is_not_one_that_claude_code_protects(self):
        folder = re.search(r"mkdir -p (\S+) && echo '\*' > \1/\.gitignore", self.run).group(1)
        self.assertNotRegex(folder, r"^(\.git|\.claude|docs)(/|$)")


if __name__ == "__main__":
    unittest.main()
