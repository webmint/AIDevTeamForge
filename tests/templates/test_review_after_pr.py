"""The independent review of a finished feature: its shell blocks, run as written (stdlib unittest; Python 3.9+).

Run: python3 tests/templates/test_review_after_pr.py
"""
import os
import re
import shutil
import subprocess
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
COMMANDS = os.path.join(REPO, ".claude", "commands")


def read(name):
    with open(os.path.join(COMMANDS, name), encoding="utf-8") as handle:
        return handle.read()


TEXT = read("_review-after-pr.md")
BLOCKS = re.findall(r"```bash\n(.*?)```", TEXT, re.S)


def block(sign):
    return next(b for b in BLOCKS if sign in b)


class Temporary(unittest.TestCase):
    def setUp(self):
        self.top = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.top)

    def write(self, path, text="x\n"):
        path = os.path.join(self.top, path)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)

    def run_in(self, folder, command):
        env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
        return subprocess.run(["bash", "-c", command], cwd=os.path.join(self.top, folder), env=env, capture_output=True, text=True, check=False)


class TheRequest(Temporary):
    def test_the_command_writes_the_request(self):
        self.write("specs/f/light-plan.md", "# T\n\n## Ticket\n> Show it.\n\n## Answers\n- Q-1 Where? \u2014 here\n")
        command = block("review-request.py").replace("<feature>", "f").replace("<start>", "HEAD").replace("<report folder>", ".").replace("scripts/forge", os.path.join(REPO, "scripts", "forge"))
        done = self.run_in("", command)
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        with open(os.path.join(self.top, "f-request.md"), encoding="utf-8") as handle:
            text = handle.read()
        for heading in ("## Answers", "## Copies"):  # what the review takes as settled is what the script prints
            self.assertIn(f"`{heading}`", text)
            self.assertIn(f"`{heading}`", read("_review-pr-config.md"))


class TheTree(Temporary):
    """The project is the whole repository or a folder in it, with its source inside it or in a repository of its own."""

    def git(self, folder, *arguments):
        done = self.run_in(folder, "git -c user.name=a -c user.email=a@b.c " + " ".join(arguments))
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout.strip()

    def commit(self, folder):
        self.git(folder, "init", "-q")
        self.git(folder, "add", "-A")
        self.git(folder, "commit", "-qm", "a")
        return self.git(folder, "rev-parse", "HEAD")

    def tree(self, prefix, source):
        project = os.path.join("repo", prefix)
        self.write(os.path.join(project, ".claude/commands/frg/review-pr.md"))
        if source != ".":
            self.write(os.path.join(project, ".gitignore"), f"/{source}/\n")
        start = self.commit("repo")
        base = ""
        if source != ".":
            self.write(os.path.join(project, source, "src/a.ts"))
            base = self.commit(os.path.join(project, source))
        shown = self.git(project, "rev-parse", "--show-prefix")
        self.assertIn("what `git rev-parse --show-prefix` prints at the project root, without the `/` at the end", TEXT)
        folder = os.path.join(self.top, "tree")
        place = os.path.join(folder, shown).rstrip("/")
        lines = [line for line in block("worktree add").splitlines()
                 if "git fetch" not in line and (source != "." or "# wrapper mode" not in line)]
        command = "\n".join(lines)
        for name, value in (("<dir>", folder), ("<project>", place), ("$SOURCE_ROOT", source), ("<start>", start),
                            ("<base>", base), ("<report folder>/<feature>", os.path.join(self.top, "report"))):
            command = command.replace(name, value)
        for _ in range(2):  # the second run clears what an earlier one left
            done = self.run_in(project, command)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertTrue(os.path.isfile(os.path.join(place, ".claude/commands/frg/review-pr.md")))
            if source != ".":
                self.assertTrue(os.path.isfile(os.path.join(place, source, "src/a.ts")))
                self.assertEqual(self.git(os.path.join(place, source), "rev-parse", "HEAD"), base)
            self.assertEqual(self.git(folder, "status", "--porcelain"), "")

    def test_a_standalone_project(self):
        self.tree("", ".")

    def test_a_standalone_project_in_a_folder_of_its_repository(self):
        self.tree("apps/one", ".")

    def test_a_wrapper(self):
        self.tree("", "inner app")

    def test_a_wrapper_in_a_folder_of_its_repository(self):
        self.tree("tools/wrap", "inner app")

    def test_a_tree_that_would_show_the_records_is_told_by_its_script(self):
        """`pr-tree.py` before 1.88.0 knew no project in a folder of its repository."""
        sign = re.search(r"grep -q '([^']+)' \"<project>/scripts/forge/pr-tree\.py\"", TEXT).group(1)
        with open(os.path.join(REPO, "scripts", "forge", "pr-tree.py"), encoding="utf-8") as handle:
            self.assertIn(sign, handle.read())

    def test_the_session_starts_where_the_project_is(self):
        self.assertIn('cd "<project>" && FORGE_CONDUCTOR=0', block("claude -p"))


class Refuted(unittest.TestCase):
    def test_a_finding_the_code_refutes_is_shown_and_not_asked_about(self):
        step = next(line for line in TEXT.splitlines() if line.startswith("4. **Findings.**"))
        self.assertRegex(step, r"One that the code refutes is shown with the `file:line` that refutes it.*only the others are asked about")
        self.assertRegex(step, r"The conductor reads no source")  # frg/conduct.md, "The Conductor's Role"
        self.assertRegex(TEXT, r"(?m)^- Refuted by the code: .*`_fix-findings\.md`")


if __name__ == "__main__":
    unittest.main()
