"""Every checklist id that another shipped file cites exists, and no checklist uses an id twice.

A command, agent template, script or doc that names an item (`TR-28`, `TL-07`, `PG-Q07`) sends the
reader to a checklist; an id that was removed or mistyped sends it nowhere. `CHANGELOG.md` is
history and is not read.

Run: python3 -m unittest discover -s tests/templates -v
"""
import glob
import os
import re
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CHECKLISTS = os.path.join(REPO, ".claude", "checklists")
CITING = (".claude/commands/**/*.md", ".claude/templates/**/*.md", ".claude/checklists/*.md",
          ".claude/storage-rules.md", "scripts/forge/*.py", "docs/*.md", "DEVELOPMENT-STATUS.md")

DEFINED = re.compile(r"^- \*\*((?:SG|PG-[ASQ]|BG|TR|TL)-?\d{2})\*\*", re.M)
CITED = re.compile(r"(?<![\w-])((?:SG|BG|TR|TL)-\d+|PG-[ASQ]-?\d+)(?![\w-])", re.I)


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def defined_ids():
    return [i for path in sorted(glob.glob(os.path.join(CHECKLISTS, "*.md"))) for i in DEFINED.findall(read(path))]


class ChecklistIdsTest(unittest.TestCase):
    def test_ids_found_in_every_checklist(self):
        for path in glob.glob(os.path.join(CHECKLISTS, "*.md")):
            self.assertGreater(len(DEFINED.findall(read(path))), 5, os.path.basename(path))

    def test_no_id_is_used_twice(self):
        ids = defined_ids()
        self.assertEqual(sorted({i for i in ids if ids.count(i) > 1}), [])

    def test_every_cited_id_exists(self):
        ids, missing = set(defined_ids()), []
        for pattern in CITING:
            for path in glob.glob(os.path.join(REPO, pattern), recursive=True):
                missing += [f"{os.path.relpath(path, REPO)}: {i}" for i in CITED.findall(read(path)) if i not in ids]
        self.assertEqual(missing, [])

    def test_a_gate_reviewer_is_given_every_file_its_checklist_reads(self):
        """The prompt is built from the "Reviewers" table; the checklist's Inputs line promises the same files."""
        table = read(os.path.join(REPO, ".claude", "commands", "_independent-gate.md"))
        for gate in ("spec-gate", "plan-gate", "breakdown-gate"):
            row = re.search(rf"^\| {gate} \|.*$", table, re.M).group(0)
            inputs = re.search(r"^\*\*Inputs\*\*:.*$", read(os.path.join(CHECKLISTS, f"{gate}.md")), re.M).group(0)
            for name in ("CLAUDE.md", "constitution.md", "history.md", "contracts.md", "data-model.md", "docs/architecture.md",
                         "quality-profile.json", "_agent-assignment.md", "CI configuration"):
                self.assertEqual(name in inputs, name in row, f"{gate}: {name}")


if __name__ == "__main__":
    unittest.main()
