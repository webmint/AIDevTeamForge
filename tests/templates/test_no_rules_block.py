"""No shipped command keeps an "Important Rules" block.

Each rule of a command lives at the step it governs, or in the command's intro when it holds for
the whole run. A block of rules at the end restated the steps, and the rules only it held were read
last and lost first after a compaction. This test fails when such a heading comes back in a command
file that is installed into projects (`templateRepoOnly` files, such as `release.md`, are skipped).

Run: python3 -m unittest discover -s tests/templates -v
"""
import fnmatch
import glob
import json
import os
import re
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
COMMANDS = os.path.join(REPO, ".claude", "commands")
MANIFEST = os.path.join(REPO, ".claude", "template-manifest.json")

RULES_HEADING = re.compile(r"^#+\s*important rules\b", re.I | re.M)


def repo_only_patterns():
    with open(MANIFEST, encoding="utf-8") as handle:
        return json.load(handle)["templateRepoOnly"]["patterns"]


def shipped_commands():
    patterns = repo_only_patterns()
    for path in sorted(glob.glob(os.path.join(COMMANDS, "**", "*.md"), recursive=True)):
        rel = os.path.relpath(path, REPO)
        if not any(fnmatch.fnmatch(rel, pattern) for pattern in patterns):
            yield rel, path


class NoRulesBlockTest(unittest.TestCase):
    def test_commands_found(self):
        self.assertGreater(len(list(shipped_commands())), 30)

    def test_no_important_rules_heading(self):
        found = []
        for rel, path in shipped_commands():
            with open(path, encoding="utf-8") as handle:
                text = handle.read()
            for match in RULES_HEADING.finditer(text):
                line = text.count("\n", 0, match.start()) + 1
                found.append(f"{rel}:{line}")
        self.assertEqual(found, [], "move each rule to its step or the command's intro")


if __name__ == "__main__":
    unittest.main()
