"""The autonomous point ids in `_autonomous-mode.md` match the ids the command steps name.

Each point's behaviour lives in the `**Autonomous mode**` line at the step that asks (`specify`,
`plan` and `pr` excepted, see NO_BEHAVIOUR_LINE);
`.claude/commands/_autonomous-mode.md` → "Interactive Points" is only an index of the ids. Nothing
else keeps the two in step, so this test fails when an index id has no step that names it, or when
a step names an id the index does not have.

Run: python3 -m unittest discover -s tests/templates -v
"""
import glob
import os
import re
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
COMMANDS = os.path.join(REPO, ".claude", "commands")
AUTONOMOUS = os.path.join(COMMANDS, "_autonomous-mode.md")
STORAGE_RULES = os.path.join(REPO, ".claude", "storage-rules.md")

# `pr` has no command step: its behaviour is "Pull Requests" in the same file and the closing prompt.
NO_STEP = {"pr"}
# Points whose behaviour is not an `**Autonomous mode**` line: `specify` and `plan` are
# `_approval.md` → "Conductor Mode"; `pr` is "Pull Requests".
NO_BEHAVIOUR_LINE = {"pr", "specify", "plan"}

POINT_MENTION = re.compile(r"point `([a-z-]+)`")
BEHAVIOUR_LINE = re.compile(r"\*\*Autonomous mode\*\* \(`_autonomous-mode\.md`, point `([a-z-]+)`\)")
INDEX_ROW = re.compile(r"^\| `([a-z-]+)` \|", re.M)


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def index_ids():
    text = read(AUTONOMOUS)
    start = text.index("## Interactive Points")
    end = text.index("\n## ", start + 1)
    return INDEX_ROW.findall(text[start:end])


def step_mentions(pattern=POINT_MENTION):
    """Every match of `pattern` outside `_autonomous-mode.md`, as {id: [file, …]}."""
    files = glob.glob(os.path.join(COMMANDS, "**", "*.md"), recursive=True) + [STORAGE_RULES]
    found = {}
    for path in files:
        if os.path.abspath(path) == os.path.abspath(AUTONOMOUS):
            continue
        for point in pattern.findall(read(path)):
            found.setdefault(point, []).append(os.path.relpath(path, REPO))
    return found


class AutonomousPointsTest(unittest.TestCase):
    def test_index_has_points(self):
        ids = index_ids()
        self.assertGreater(len(ids), 0, "no point rows found under \"Interactive Points\"")
        self.assertEqual(len(ids), len(set(ids)), f"duplicate point ids in the index: {ids}")

    def test_every_index_id_is_named_at_a_step(self):
        mentions = step_mentions()
        missing = [point for point in index_ids() if point not in NO_STEP and point not in mentions]
        self.assertEqual(missing, [], f"index ids that no step names as point `<id>`: {missing}")

    def test_every_index_id_has_its_behaviour_line(self):
        lines = step_mentions(BEHAVIOUR_LINE)
        missing = [point for point in index_ids() if point not in NO_BEHAVIOUR_LINE and point not in lines]
        self.assertEqual(missing, [], f"index ids with no `**Autonomous mode** (…, point `<id>`)` line: {missing}")

    def test_every_step_mention_is_in_the_index(self):
        ids = set(index_ids())
        unknown = {point: files for point, files in step_mentions().items() if point not in ids}
        self.assertEqual(unknown, {}, f"steps name point ids the index does not have: {unknown}")


if __name__ == "__main__":
    unittest.main()
