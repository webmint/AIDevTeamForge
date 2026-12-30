"""scripts/forge/agents-md.py: the AGENTS.md files that Claude Code does not read beside Forge's CLAUDE.md.

Run: python3 -m unittest discover -s tests/scripts/forge
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
SCRIPT = os.path.join(REPO, "scripts", "forge", "agents-md.py")
READ = "agents-md: Claude Code reads every AGENTS.md here\n"


class AgentsMd(unittest.TestCase):
    def setUp(self):
        self.top = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.top)
        self.root = os.path.join(self.top, "p")
        self.repo(self.root)
        self.write("CLAUDE.md", "# Project\n")
        self.write(".claude/project-config.json", json.dumps({"SOURCE_ROOT": "."}))

    def repo(self, path):
        os.makedirs(path, exist_ok=True)
        subprocess.run(["git", "init", "-q", path], check=True)

    def write(self, path, text="Rule.\n"):
        full = os.path.join(self.root, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as handle:
            handle.write(text)

    def link(self, path, target):
        os.symlink(target, os.path.join(self.root, path))

    def wrapper(self):
        self.write(".claude/project-config.json", json.dumps({"SOURCE_ROOT": "client"}))
        self.write(".gitignore", "client/\n")
        self.repo(os.path.join(self.root, "client"))

    def said(self):
        done = subprocess.run([sys.executable, "-B", SCRIPT, "--root", self.root], capture_output=True, text=True)
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        return done.stdout

    def test_before_the_project_config_is_written(self):
        os.remove(os.path.join(self.root, ".claude/project-config.json"))
        self.repo(os.path.join(self.root, "client"))
        self.write("client/AGENTS.md")
        out = self.said()
        self.assertIn("SOURCE_ROOT is not known yet", out)
        self.assertNotIn("reads every", out)
        self.write("AGENTS.md")
        out = self.said()
        self.assertTrue(out.startswith("AGENTS.md -> CLAUDE.md: @AGENTS.md\n"), out)
        self.assertIn("SOURCE_ROOT is not known yet", out)

    def test_none_and_no_claude_md(self):
        self.assertEqual(self.said(), READ)
        self.write("AGENTS.md")
        os.remove(os.path.join(self.root, "CLAUDE.md"))
        self.assertEqual(self.said(), READ, "without a CLAUDE.md Claude Code reads it by itself")

    def test_at_the_top(self):
        self.write("AGENTS.md")
        self.write(".claude/AGENTS.md")
        self.assertEqual(self.said(), "AGENTS.md -> CLAUDE.md: @AGENTS.md\n.claude/AGENTS.md -> CLAUDE.md: @.claude/AGENTS.md\n")

    def test_an_import_counts_wherever_claude_code_follows_it(self):
        self.write("AGENTS.md")
        for text in ("@AGENTS.md\n", "The team's rules: @./AGENTS.md.\n", "- rules @docs/all.md\n"):
            self.write("docs/all.md", "@../AGENTS.md\n")
            self.write("CLAUDE.md", text)
            self.assertEqual(self.said(), READ, text)
        self.write("CLAUDE.md", "# Project\n")
        self.write(".claude/CLAUDE.md", "@../AGENTS.md\n")
        self.assertEqual(self.said(), READ)

    def test_a_mention_is_no_import(self):
        self.write("AGENTS.md")
        for text in ("Read AGENTS.md first.\n", "Never write `@AGENTS.md` here.\n", "```\n@AGENTS.md\n```\n", "<!-- @AGENTS.md -->\n", "mail@AGENTS.md\n", 'Rules: "@AGENTS.md"\n', "'@AGENTS.md'\n", "(@AGENTS.md)\n"):
            self.write("CLAUDE.md", text)
            self.assertIn("@AGENTS.md", self.said(), text)

    def test_links(self):
        self.link("AGENTS.md", "CLAUDE.md")
        self.assertEqual(self.said(), READ)
        for name in ("AGENTS.md", "CLAUDE.md"):
            os.remove(os.path.join(self.root, name))
        self.write("AGENTS.md")
        self.link("CLAUDE.md", "AGENTS.md")
        self.assertEqual(self.said(), READ)

    def test_folders_below(self):
        self.write("AGENTS.md")
        self.write("CLAUDE.md", "@AGENTS.md\n")
        self.write(".gitignore", "out/\n")
        for path in ("pkg/a/AGENTS.md", "own/AGENTS.md", "own/CLAUDE.md", "out/AGENTS.md"):
            self.write(path)
        os.makedirs(os.path.join(self.root, "same"))
        self.link("same/AGENTS.md", "../AGENTS.md")
        self.assertEqual(self.said(), "pkg/a/AGENTS.md -> new file pkg/a/CLAUDE.md: @AGENTS.md\n")

    def test_above_the_project_in_its_repository(self):
        self.root = os.path.join(self.root, "apps", "shop")
        self.write("CLAUDE.md")
        self.write(".claude/project-config.json", json.dumps({"SOURCE_ROOT": "."}))
        self.write("../../AGENTS.md")
        self.write("../AGENTS.md")
        self.assertEqual(self.said(), READ, "a CLAUDE.md of the team's stands above")
        os.remove(os.path.join(self.root, "../../CLAUDE.md"))
        self.assertEqual(self.said(), "../../AGENTS.md -> CLAUDE.md: @../../AGENTS.md\n../AGENTS.md -> CLAUDE.md: @../AGENTS.md\n")

    def test_the_source_repository_of_a_wrapper(self):
        self.wrapper()
        self.write("client/AGENTS.md")
        self.write("client/pkg [a] b/AGENTS.md")
        out = self.said()
        self.assertEqual(out, "client/AGENTS.md -> CLAUDE.md: @client/AGENTS.md\n"
                              "client/pkg [a] b/AGENTS.md -> new file .claude/rules/agents-md-client-pkg-a-b.md:\n"
                              "    ---\n    paths:\n      - 'client/pkg \\[a\\] b/**'\n    ---\n    @../../client/pkg\\ [a]\\ b/AGENTS.md\n")
        self.write("CLAUDE.md", "@client/AGENTS.md\n")
        self.write(".claude/rules/agents-md-client-pkg-a-b.md", "\n".join(line[4:] for line in out.splitlines()[2:]) + "\n")
        self.assertEqual(self.said(), READ)
        shutil.rmtree(os.path.join(self.root, ".git"))
        self.assertEqual(self.said(), READ, "no file of Claude's inside the source, also without git around it")

    def test_a_source_repository_with_a_claude_md_of_its_own(self):
        self.wrapper()
        self.write("client/AGENTS.md")
        self.write("client/pkg/AGENTS.md")
        self.write("client/CLAUDE.md")
        self.assertEqual(self.said(), READ, "the team reads its CLAUDE.md, which loads by itself")

    def test_without_git(self):
        shutil.rmtree(os.path.join(self.root, ".git"))
        for path in ("pkg/AGENTS.md", "node_modules/x/AGENTS.md", ".cache/AGENTS.md"):
            self.write(path)
        self.assertEqual(self.said(), "pkg/AGENTS.md -> new file pkg/CLAUDE.md: @AGENTS.md\n")


class InTheWizard(unittest.TestCase):
    def test_the_step_comes_after_the_project_config_is_written(self):
        """Before that file a wrapper's source repository is not known."""
        with open(os.path.join(REPO, ".claude", "commands", "frg", "setup-wizard.md"), encoding="utf-8") as handle:
            text = handle.read()
        self.assertEqual(text.count("python3 scripts/forge/agents-md.py"), 1)
        self.assertLess(text.index("Write `.claude/project-config.json`"), text.index("python3 scripts/forge/agents-md.py"))


if __name__ == "__main__":
    unittest.main()
