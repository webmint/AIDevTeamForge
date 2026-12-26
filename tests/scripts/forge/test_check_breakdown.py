#!/usr/bin/env python3
"""Tests for scripts/forge/check-breakdown.py (stdlib unittest; Python 3.9+): what it reports, what it leaves to the
reviewer as `cannot tell`, and that a sound breakdown passes. All names are invented.

Run: python3 -m unittest discover -s tests/scripts/forge -v
"""
from __future__ import annotations

import importlib.util
import io
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
_spec = importlib.util.spec_from_file_location("check_breakdown", os.path.join(REPO, "scripts", "forge", "check-breakdown.py"))
checker = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(checker)

FEATURE = "specs/900-totals"


def task(number, criteria="AC-1", depends="None", files=("src/a.ts",), agent="backend-engineer", checkpoint="No"):
    rows = "".join(f"| `{name}` | Modify | x |\n" for name in files)
    return (f"# Task {number:03d}: T{number}\n\n**Feature**: 900-totals\n**Agent**: {agent}\n**Status**: Pending\n**Depends on**: {depends}\n"
            f"**Spec criteria**: {criteria}\n**Review checkpoint**: {checkpoint}\n\n## Files\n\n| File | Action | Description |\n|---|---|---|\n{rows}\n"
            "## Description\n\n**Spec criteria**: AC-99 in prose\n")


class Breakdown(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.write(".claude/agents/backend-engineer.md", "x")
        self.write(f"{FEATURE}/spec.md", "# S\n\n## 5. Acceptance Criteria\n\n- [ ] **AC-1**: one\n- [ ] **AC-2**: two\n- [ ] **AC-3**: three\n")

    def write(self, name, text):
        path = os.path.join(self.tmp.name, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)

    def tasks(self, tasks, waves="| W1 | 001–002 | fan-in |\n| W2 | 003 | end |\n", index=None, risks=""):
        """`tasks`: number -> keyword arguments of `task`; the index repeats them unless given."""
        rows = ""
        for number, values in tasks.items():
            self.write(f"{FEATURE}/tasks/{number:03d}-t{number}.md", task(number, **values))
            rows += f"| {number:03d} | T{number} | {values.get('agent', 'backend-engineer')} | {values.get('depends', 'None')} | Pending |\n"
        self.write(f"{FEATURE}/tasks/README.md",
                   "# Tasks: Totals\n\n**Status**: Draft\n\n## Dependency Graph\n\n```\n| not | a table |\n```\n\n## Task Index\n\n"
                   "| # | Title | Agent | Depends on | Status |\n|---|---|---|---|---|\n" + (rows if index is None else index)
                   + "\n## Waves\n\n| Wave | Tasks | Why it ends here |\n|---|---|---|\n" + waves
                   + "\n## Risk Assessment\n\n| Task | Risk | Reason |\n|---|---|---|\n" + risks)

    def sound(self):
        return {1: dict(files=("src/a.ts",)), 2: dict(criteria="AC-2", files=("src/b.ts",)),
                3: dict(criteria="AC-3", depends="001, 002", files=("src/c.ts",), checkpoint="Yes")}

    def run_cli(self):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = checker.main([FEATURE, "--project", self.tmp.name])
        return code, out.getvalue(), err.getvalue()

    def assert_only(self, code, *lines):
        """The FAIL and `cannot tell` lines are exactly these."""
        got, out, _ = self.run_cli()
        self.assertEqual([line for line in out.splitlines() if line.startswith(("FAIL", "cannot"))], list(lines), out)
        self.assertEqual(got, code)

    def test_a_sound_breakdown_passes_and_the_result_is_kept(self):
        self.tasks(self.sound())
        code, out, _ = self.run_cli()
        self.assertEqual((code, out), (0, "ok index criteria dependencies waves agents\nbreakdown-check: 0 failed, 0 cannot tell\n"))
        with open(os.path.join(self.tmp.name, FEATURE, "gates", "breakdown-check.txt"), encoding="utf-8") as handle:
            self.assertEqual(handle.read(), out)

    def test_a_criterion_without_a_task_and_one_the_spec_lacks(self):
        self.tasks({**self.sound(), 3: dict(criteria="AC-7", depends="001, 002", files=("src/c.ts",))})
        self.assert_only(1, "FAIL criteria task 003 names AC-7, which spec.md does not define",
                         "FAIL criteria AC-3 is in no task's `**Spec criteria**`")

    def test_a_part_of_a_criterion_is_for_the_reviewer(self):
        self.tasks({**self.sound(), 1: dict(criteria="AC-1 (server side), AC-3a"), 3: dict(criteria="none (seam from Copies and Hubs)", files=("src/c.ts",))})
        self.assert_only(0, "cannot tell criteria AC-1: the tasks name only parts of it: (server side) in task 001",
                         "cannot tell criteria AC-3: the tasks name only parts of it: a in task 001")

    def test_forms_of_criteria(self):
        named = checker.named_criteria
        for text, whole in (("AC-1, 2, 5", {1, 2, 5}), ("AC-1–AC-3", {1, 2, 3}), ("AC-1..3 and AC-7", {1, 2, 3, 7}), ("none (seam)", set()),
                            ("AC-1, and AC-2", {1, 2}), ("AC-3/AC-4.", {3, 4})):
            self.assertEqual((named(text).whole, named(text).unread, named(text).parts), (whole, [], {}), text)
        self.assertEqual(named("AC-9 (i), (ii)").parts, {9: {"(i)", "(ii)"}})
        self.assertEqual(named("AC-1, the time budget").unread, ["the time budget"])
        self.assertEqual(named("the doc half of AC-8").parts, {8: {"`the doc half of AC-8`"}})

    def test_a_field_on_two_lines_is_read_whole(self):
        self.tasks({**self.sound(), 1: dict(criteria="AC-1,\nAC-2"), 2: dict(criteria="none (seam)", files=("src/b.ts",))})
        self.assert_only(0)

    def test_a_criterion_in_another_form_is_no_guess(self):
        self.write(f"{FEATURE}/spec.md", "# S\n\n## Acceptance Criteria\n\n- [ ] **AC-1**: one\n- [ ] AC-2 two\n- [ ] **AC-3**: three\n")
        self.tasks(self.sound())
        self.assert_only(0, "cannot tell criteria spec.md:6 AC definition not in the `- [ ] **AC-N**:` form")

    def test_dependencies(self):
        self.tasks({1: dict(depends="002"), 2: dict(criteria="AC-2", depends="001", files=("src/b.ts",)),
                    3: dict(criteria="AC-3", depends="009", files=("src/c.ts",))})
        self.assert_only(1, "FAIL dependencies task 001 depends on task 002, which does not come before it",
                         "FAIL dependencies task 003 depends on task 009, which does not exist")

    def test_a_dependency_with_a_remark_is_not_read(self):
        self.tasks({**self.sound(), 3: dict(criteria="AC-3", depends="None (task 002 is built)", files=("src/c.ts",))})
        self.assert_only(0, "cannot tell dependencies task 003: `**Depends on**` reads `None (task 002 is built)`")

    def test_a_task_that_joins_two_others_starts_a_wave(self):
        self.tasks(self.sound() | {3: dict(criteria="AC-3", depends="001, 002", files=("src/c.ts",))}, waves="| W1 | 001-003 | end |\n")
        self.assert_only(1, "FAIL waves task 003 brings task 001 and task 002 together and does not start W1")

    def test_a_chain_that_names_every_link_joins_nothing(self):
        self.tasks({1: {}, 2: dict(criteria="AC-2", depends="001"), 3: dict(criteria="AC-3", depends="001, 002")}, waves="| W1 | 001-003 | end |\n")
        self.assert_only(0)

    def test_wave_order_size_and_membership(self):
        many = {n: dict(criteria="AC-1, AC-2, AC-3", files=(f"src/{n}.ts",)) for n in range(1, 7)}
        many[1]["depends"] = "None"
        many[2]["depends"] = "001"
        self.tasks(many, waves="| W1 | 002–006 | x |\n| W2 | 001 | x |\n")
        self.assert_only(1, "FAIL waves W1 holds 5 tasks, more than 4", "FAIL waves W2 holds task 001, which comes before task 006 of an earlier wave",
                         "FAIL waves task 002 runs in an earlier wave than task 001, on which it depends")
        self.tasks(many, waves="| W1 | 001, 003 | x |\n| W2 | 003, 004 | x |\n| W3 | 006 | x |\n")
        self.assert_only(1, "FAIL waves W1: its tasks are not consecutive (`001, 003`)", "FAIL waves task 003 is in two waves",
                         "FAIL waves task 002 is in no wave", "FAIL waves task 005 is in no wave")

    def test_checkpoint_risk_and_size(self):
        tasks = {1: dict(files=("a.ts", "b.ts", "c.ts", "d.ts", "d.test.ts")), 2: dict(criteria="AC-2", files=("e.ts",), checkpoint="Yes"),
                 3: dict(criteria="AC-3", files=("f.ts",))}
        self.tasks(tasks, waves="| W1 | 001–003 | end |\n", risks="| 002 | High | many build on it |\n")
        self.assert_only(1, "FAIL waves task 002 has a review checkpoint and does not start W1", "FAIL waves task 002 has a High risk and does not end W1",
                         "cannot tell waves task 001 names 4 files and does not end W1: is it a large task?")

    def test_two_tasks_of_a_wave_on_one_file(self):
        tasks = {1: {}, 2: dict(criteria="AC-2", files=("src/a.ts",)), 3: dict(criteria="AC-3", files=("src/c.ts",))}
        self.tasks(tasks)
        self.assert_only(1, "FAIL waves task 001 and task 002 both edit src/a.ts in W1, and neither depends on the other")
        self.tasks({**tasks, 2: dict(criteria="AC-2", depends="001", files=("src/a.ts",))})
        self.assert_only(0)

    def test_risk_and_checkpoint_cells_with_more_words(self):
        for task_cell, risk in (("002", "High — data loss"), ("002", "High: data"), ("002", "**High** (data)"), ("002 types", "High"), ("Task 002: types", "high")):
            tasks = {1: {}, 2: dict(criteria="AC-2", files=("src/b.ts",)), 3: dict(criteria="AC-3", files=("src/c.ts",))}
            self.tasks(tasks, waves="| W1 | 001–003 | end |\n", risks=f"| {task_cell} | {risk} | why |\n")
            self.assert_only(1, "FAIL waves task 002 has a High risk and does not end W1")
        self.tasks({**tasks, 2: dict(criteria="AC-2", files=("src/b.ts",), checkpoint="Yes — high risk")}, waves="| W1 | 001–003 | end |\n")
        self.assert_only(1, "FAIL waves task 002 has a review checkpoint and does not start W1")

    def test_risk_and_checkpoint_cells_that_cannot_be_read(self):
        self.tasks({**self.sound(), 1: dict(checkpoint="when needed")}, risks="| 001, 002 types | High | why |\n| 002 | severe | why |\n| none | - | - |\n")
        self.assert_only(0, "cannot tell waves the Risk Assessment row `001, 002 types` | `High` could not be read",
                         "cannot tell waves the Risk Assessment row `002` | `severe` could not be read",
                         "cannot tell waves task 001: `**Review checkpoint**` reads `when needed`")

    def test_waves_out_of_task_order(self):
        self.tasks({1: {}, 2: dict(criteria="AC-2", files=("src/b.ts",)), 3: dict(criteria="AC-3", files=("src/c.ts",))},
                   waves="| W1 | 002–003 | x |\n| W2 | 001 | x |\n")
        self.assert_only(1, "FAIL waves W2 holds task 001, which comes before task 003 of an earlier wave")

    def test_one_file_written_in_three_ways(self):
        for other in ("./src/a.ts", "src/a.ts:10", "src/a.ts:10-20"):
            self.tasks({1: {}, 2: dict(criteria="AC-2", files=(other,)), 3: dict(criteria="AC-3", files=("src/c.ts",))})
            self.assert_only(1, "FAIL waves task 001 and task 002 both edit src/a.ts in W1, and neither depends on the other")

    def test_brackets_inside_a_path_are_part_of_it(self):
        for one, other in (("app/(auth)/page.tsx", "app/(marketing)/page.tsx"), ("app/(tabs)/index.tsx", "app/index.tsx"), ("app/(auth)/page.tsx", "app/page.tsx"),
                           ("app/[id]/page.tsx", "app/[...slug]/page.tsx"), ("app/@slot/page.tsx", "app/page.tsx"), ("app/[id](.)x/a.ts", "app/id/a.ts")):
            self.tasks({1: dict(files=(one,)), 2: dict(criteria="AC-2", files=(other,)), 3: dict(criteria="AC-3", files=("src/c.ts",))})
            self.assert_only(0)

    def test_a_remark_or_a_link_around_a_path_is_not_part_of_it(self):
        read = checker.file_path
        for text in ("`app/(auth)/page.tsx`", "`app/(auth)/page.tsx` (new)", "app/(auth)/page.tsx (the sign-in page)", "[app/(auth)/page.tsx](../x.md)",
                     "**app/(auth)/page.tsx**", "**app/(auth)/page.tsx** (new)", "**app/(auth)/page.tsx (new)**", "[app/(auth)/page.tsx](../x.md) (new)", "./app/(auth)/page.tsx:12"):
            self.assertEqual(read(text), "app/(auth)/page.tsx", text)

    def test_an_error_leaves_no_earlier_result(self):
        self.tasks(self.sound())
        self.run_cli()
        os.remove(os.path.join(self.tmp.name, FEATURE, "tasks", "README.md"))
        self.assertEqual(self.run_cli()[0], 2)
        self.assertFalse(os.path.exists(os.path.join(self.tmp.name, FEATURE, "gates", "breakdown-check.txt")))

    def test_an_agent_without_a_file(self):
        self.tasks({**self.sound(), 2: dict(criteria="AC-2", files=("src/b.ts",), agent="db-engineer")})
        self.assert_only(1, "FAIL agents task 002 names the agent `db-engineer`, which has no file in .claude/agents/")

    def test_an_agent_forge_owns_gets_no_task(self):
        self.write(".claude/agents/runner.md", "---\n# Forge-owned: x\nname: runner\n---\n")
        self.tasks({**self.sound(), 2: dict(criteria="AC-2", files=("src/b.ts",), agent="runner")})
        self.assert_only(1, "FAIL agents task 002 names the agent `runner`, which is Forge's own and changes no code")

    def test_index_and_files_differ(self):
        self.tasks(self.sound(), index="| [001](001-t1.md) | T1 | `backend-engineer` | None | Pending |\n| 003 | T3 | architect | 001 | Pending |\n"
                                       "| 004 | T4 | architect | 001 | Pending |\n")
        self.assert_only(1, "FAIL index task 003: agent `architect` in the index, `backend-engineer` in the task file",
                         "FAIL index task 003: depends on `001` in the index, `001, 002` in the task file",
                         "FAIL index task 004 is in the Task Index and has no task file", "FAIL index task 002 has a file and no row in the Task Index")

    def test_nothing_to_check_is_an_error(self):
        code, _, err = self.run_cli()
        self.assertEqual(code, 2)
        self.assertIn("no task files", err)


if __name__ == "__main__":
    unittest.main()
