"""The `<base>` ref chain stays the same words in every command that resolves it.

Six commands find the ref they diff or take a merge base against: the binding's `integrationRef`, then
`origin/[DEFAULT_BRANCH]`, then the local `[DEFAULT_BRANCH]` (a repository with no remote). They load no
common part, so each carries its own copy; this test fails when one copy drifts or an older form returns.

Run: python3 -m unittest discover -s tests/templates -v
"""
import os
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
COMMANDS = os.path.join(REPO, ".claude", "commands")

CHAIN = ("the first that resolves (`git rev-parse --verify -q`): the binding's `integrationRef`, "
         "`origin/[DEFAULT_BRANCH]`, `[DEFAULT_BRANCH]`")
COPIES = ["frg/review.md", "_intent-check.md", "_plan-checks.md", "frg/research.md", "frg/specify.md", "frg/audit.md"]
OLD_FORM = "else `origin/[DEFAULT_BRANCH]`"


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


class BaseRefChain(unittest.TestCase):
    def test_every_copy_has_the_chain(self):
        for name in COPIES:
            with self.subTest(command=name):
                self.assertIn(CHAIN, read(os.path.join(COMMANDS, name)))

    def test_no_command_keeps_the_old_form(self):
        for root, _, files in os.walk(COMMANDS):
            for name in files:
                if name.endswith(".md"):
                    path = os.path.join(root, name)
                    with self.subTest(command=os.path.relpath(path, COMMANDS)):
                        self.assertNotIn(OLD_FORM, read(path))


if __name__ == "__main__":
    unittest.main()
