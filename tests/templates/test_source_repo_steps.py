"""Wrapper mode: the steps in the source repository that the commands share, their git commands run as written (stdlib
unittest; Python 3.9+).

Run: python3 tests/templates/test_source_repo_steps.py
"""
import os
import re
import shutil
import subprocess
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def read(*parts):
    with open(os.path.join(REPO, ".claude", "commands", *parts), encoding="utf-8") as handle:
        return handle.read()


def section(text, title):
    return text.split(f"\n## {title}\n", 1)[1].split("\n## ", 1)[0]


STEPS = read("_source-repo.md")


class Wrapper(unittest.TestCase):
    """A workspace with a source repository of its own in it, one commit in each."""

    def setUp(self):
        self.top = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.top)
        self.source = os.path.join(self.top, "inner app")
        os.makedirs(self.source)
        with open(os.path.join(self.top, ".gitignore"), "w", encoding="utf-8") as handle:
            handle.write("/inner app/\n")
        with open(os.path.join(self.source, "a.ts"), "w", encoding="utf-8") as handle:
            handle.write("1\n")
        for folder in (self.top, self.source):
            self.shell("git init -q && git symbolic-ref HEAD refs/heads/main && git add -A && git commit -qm a", folder)

    def shell(self, command, folder=None):
        env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "SOURCE_ROOT": "inner app",
               **{f"GIT_{who}_{what}": "a@b.c" for who in ("AUTHOR", "COMMITTER") for what in ("NAME", "EMAIL")}}
        done = subprocess.run(["bash", "-c", command], cwd=folder or self.top, env=env, capture_output=True, text=True, check=False)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout.strip()


class WorkBranch(unittest.TestCase):
    """What the script decides is tested in tests/scripts/forge/test_wip_commits.py."""

    def test_the_text_handles_each_answer_of_the_script_and_no_other(self):
        with open(os.path.join(REPO, "scripts", "forge", "wip-commits.py"), encoding="utf-8") as handle:
            code = handle.read().split("def work_branch(", 1)[1].split("\n# --- ", 1)[0]
        given = set(re.findall(r'f"source: ([a-z ]+): ', code))
        self.assertEqual(given, {"make", "stay", "on"})
        named = re.findall(r"(?m)^- (`.*?`): ", section(STEPS, "Work Branch"))
        self.assertEqual({one for line in named for one in re.findall(r"`([a-z]+)`", line)}, given)

    def test_each_command_does_it_before_the_checkpoint_that_records_the_branch(self):
        implement, fix, light = (read("frg", name) for name in ("implement.md", "fix.md", "light.md"))
        checkpoint = 'run `_implement-pipeline.md` → "Checkpoint"'
        self.assertLess(implement.index("**Contract preconditions**"), implement.index('then "Work Branch"'))
        self.assertLess(implement.index('then "Work Branch"'), implement.index(checkpoint))
        self.assertLess(fix.index("check out the source branch agreed"), fix.index(checkpoint))
        self.assertIn('"Work Branch"', section(light, "Step 3: Plan"))

    def test_what_was_agreed_has_its_line_where_a_new_session_reads(self):
        for text in (read("frg", "fix.md"), read("_fix-change.md")):
            self.assertRegex(text, r"(?m)^\*\*Source branch\*\*: ")
            self.assertRegex(text, r"(?m)^Source branch: ")
        self.assertRegex(read("frg", "implement.md"), r"(?m)^\*\*Source branch\*\*: ")
        same = next(line for line in read("frg", "fix.md").splitlines() if line.startswith("Source branch: "))
        self.assertRegex(read("_fix-findings.md"), rf"(?s)\n## Fix\nType: findings\n[^#]*\n{re.escape(same)}\n")


class LightTask(Wrapper):
    def test_going_on_reads_both_repositories(self):
        rule = next(line for line in read("frg", "light.md").splitlines() if line.startswith("- **Going on**"))
        self.assertIn("`git status` in both repositories", rule)
        command = re.search(r'`(git -C "<Source Root>" diff --stat <Base>)`', rule).group(1)
        base = self.shell("git rev-parse HEAD", self.source)
        with open(os.path.join(self.source, "a.ts"), "w", encoding="utf-8") as handle:
            handle.write("2\n")
        self.assertIn("a.ts", self.shell(command.replace("<Source Root>", "inner app").replace("<Base>", base)))

    def test_a_refused_commit_stops_a_task_without_a_marker_too(self):
        self.assertRegex(section(STEPS, "WIP Commit"), r"stop with the marker in place \(`/frg:light` has none: its \*\*Next\*\* names this step\)")

    def test_the_close_says_which_base_goes_with_which_command(self):
        rule = next(line for line in read("_light-close.md").splitlines() if line.startswith("In this order."))
        self.assertRegex(rule, r"wrapper mode.*the source's .*`ratchet\.py`.*the workspace's .*`project-docs\.py`")


if __name__ == "__main__":
    unittest.main()
