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
# Product code has a repository, and so a ref, of its own in a wrapper project; audits live beside `.claude/`.
SOURCE_CHAIN = CHAIN.replace("`integrationRef`,", "`integrationRef` (wrapper mode, in the Source Root: its "
                             "`sourceIntegrationRef` first),")
COPIES = {"frg/review.md": SOURCE_CHAIN, "_intent-check.md": SOURCE_CHAIN, "_plan-checks.md": SOURCE_CHAIN,
          "_research-report.md": SOURCE_CHAIN, "frg/specify.md": SOURCE_CHAIN, "frg/audit.md": CHAIN}
OLD_FORM = "else `origin/[DEFAULT_BRANCH]`"


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


class BaseRefChain(unittest.TestCase):
    def test_every_copy_has_the_chain(self):
        for name, chain in COPIES.items():
            with self.subTest(command=name):
                self.assertIn(chain, read(os.path.join(COMMANDS, name)))

    def test_no_command_keeps_the_old_form(self):
        for root, _, files in os.walk(COMMANDS):
            for name in files:
                if name.endswith(".md"):
                    path = os.path.join(root, name)
                    with self.subTest(command=os.path.relpath(path, COMMANDS)):
                        self.assertNotIn(OLD_FORM, read(path))


if __name__ == "__main__":
    unittest.main()
