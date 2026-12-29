#!/usr/bin/env python3
"""Tests for scripts/forge/ratchet.py (stdlib unittest; Python 3.9+).

Each test builds a throwaway repository root with its own `.claude/quality-profile.json`; the ratchet commands are tiny
`cat` calls reading a counter file, so the metric is controlled by the test. All names are invented.

Run: python3 -m unittest discover -s tests/scripts/forge -v
"""
from __future__ import annotations

import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
SCRIPTS = os.path.join(REPO, "scripts", "forge")
sys.path.insert(0, SCRIPTS)
import ratchet  # noqa: E402
import quality_profile  # noqa: E402


class RatchetCase(unittest.TestCase):
    def setUp(self) -> None:
        self.repo = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.repo)
        os.makedirs(os.path.join(self.repo, ".claude"))
        self.profile = os.path.join(self.repo, ".claude", "quality-profile.json")
        self.set_profile([{"name": "alpha", "countCommand": "cat alpha.count"}])
        self.counter("alpha", 10)

    def set_profile(self, ratchets: list[dict]) -> None:
        with open(self.profile, "w", encoding="utf-8") as handle:
            json.dump({"baselineFile": ".quality/baseline.json", "ratchets": ratchets}, handle)

    def counter(self, name: str, value: int) -> None:
        with open(os.path.join(self.repo, f"{name}.count"), "w", encoding="utf-8") as handle:
            handle.write(f"noise line\n{value}\n")

    def baselines(self) -> dict:
        with open(os.path.join(self.repo, ".quality", "baseline.json"), encoding="utf-8") as handle:
            return json.load(handle)["baselines"]

    def run_ratchet(self, mode: str, *names: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = ratchet.run(mode, list(names), self.profile)
        return code, out.getvalue(), err.getvalue()


class CheckTests(RatchetCase):
    def test_missing_baseline_fails_and_names_the_fix(self) -> None:
        code, out, _ = self.run_ratchet("check")
        self.assertEqual(code, 1)
        self.assertIn("MISSING", out)

    def test_update_sets_a_missing_baseline_then_check_passes(self) -> None:
        self.assertEqual(self.run_ratchet("update")[0], 0)
        self.assertEqual(self.baselines(), {"alpha": 10})
        code, out, _ = self.run_ratchet("check")
        self.assertEqual(code, 0)
        self.assertIn("alpha=10 (baseline 10, delta 0) ok", out)

    def test_growth_fails(self) -> None:
        self.run_ratchet("update")
        self.counter("alpha", 11)
        code, out, _ = self.run_ratchet("check")
        self.assertEqual(code, 1)
        self.assertIn("GREW", out)

    def test_a_drop_passes_and_asks_for_the_new_baseline(self) -> None:
        self.run_ratchet("update")
        self.counter("alpha", 7)
        code, out, _ = self.run_ratchet("check")
        self.assertEqual(code, 0)
        self.assertIn("LOWER", out)
        self.assertEqual(self.baselines(), {"alpha": 10})

    def test_update_lowers_but_never_raises(self) -> None:
        self.run_ratchet("update")
        self.counter("alpha", 7)
        self.assertEqual(self.run_ratchet("update")[0], 0)
        self.assertEqual(self.baselines(), {"alpha": 7})
        self.counter("alpha", 9)
        code, _, _ = self.run_ratchet("update")
        self.assertEqual(code, 1)
        self.assertEqual(self.baselines(), {"alpha": 7})

    def test_update_writes_what_it_prints_when_another_ratchet_grew(self) -> None:
        self.set_profile([
            {"name": "alpha", "countCommand": "cat alpha.count"},
            {"name": "beta", "countCommand": "cat beta.count"},
        ])
        self.counter("beta", 5)
        self.run_ratchet("update")
        self.counter("alpha", 7)
        self.counter("beta", 6)
        code, out, _ = self.run_ratchet("update")
        self.assertEqual(code, 1)
        self.assertIn("alpha=7 (baseline 10 -> 7) LOWERED", out)
        self.assertIn("beta=6 (baseline 5, delta +1) GREW", out)
        self.assertEqual(self.baselines(), {"alpha": 7, "beta": 5})

    def test_a_command_that_cannot_run_is_not_measured_and_no_growth(self) -> None:
        self.set_profile([{"name": "alpha", "countCommand": "exit 3"}, {"name": "beta", "countCommand": "no-such-tool-here --json"}])
        code, out, _ = self.run_ratchet("check")
        self.assertEqual(code, 1)
        first, second = out.splitlines()
        self.assertRegex(first, r"^alpha=NOT MEASURED: count command failed \(exit 3\): exit 3\b.*no growth is shown.*did not run$")
        self.assertRegex(second, r"^beta=NOT MEASURED: a tool of the count command is not installed or not on the PATH \(exit 127\): no-such-tool-here --json")
        self.assertNotRegex(out, "ERROR|GREW")

    def test_a_command_without_an_integer_fails(self) -> None:
        self.set_profile([{"name": "alpha", "countCommand": "echo not-a-number"}])
        self.assertEqual(self.run_ratchet("check")[0], 1)

    def test_a_negative_count_fails_and_is_never_a_baseline(self) -> None:
        self.run_ratchet("update")
        self.counter("alpha", -2)
        code, out, _ = self.run_ratchet("update")
        self.assertEqual((code, self.baselines()), (1, {"alpha": 10}))
        self.assertIn("printed a negative number", out)

    def test_selecting_one_ratchet_leaves_the_others_alone(self) -> None:
        self.set_profile([
            {"name": "alpha", "countCommand": "cat alpha.count"},
            {"name": "beta", "countCommand": "cat beta.count"},
        ])
        self.counter("beta", 5)
        self.run_ratchet("update")
        self.counter("beta", 6)
        self.assertEqual(self.run_ratchet("check", "alpha")[0], 0)
        self.assertEqual(self.run_ratchet("check", "beta")[0], 1)

    def test_an_unknown_name_is_unusable(self) -> None:
        self.assertEqual(self.run_ratchet("check", "nope")[0], 2)

    def test_unset_ratchets_print_one_line_and_exit_0_in_every_mode(self) -> None:
        # The init-only binding (`ratchets` and `baselineFile` empty) and a binding without the key are the manual form.
        for binding in ({"baselineFile": "", "ratchets": []}, {}):
            with open(self.profile, "w", encoding="utf-8") as handle:
                json.dump(binding, handle)
            for mode in ("check", "update", "report", "copies"):
                with self.subTest(binding=binding, mode=mode):
                    out, err = io.StringIO(), io.StringIO()
                    with redirect_stdout(out), redirect_stderr(err):
                        if mode == "report":
                            code = ratchet.report([], self.profile, None, 5)
                        elif mode == "copies":
                            code = ratchet.copies([], self.profile, ["src/a.ts"], 2, None, False)
                        else:
                            code = ratchet.run(mode, [], self.profile)
                    self.assertEqual((code, out.getvalue().splitlines(), err.getvalue()), (0, [ratchet.UNSET], ""))
            self.assertFalse(os.path.exists(os.path.join(self.repo, ".quality")))

    def test_an_invalid_binding_exits_2_without_a_traceback(self) -> None:
        # A ratchet entry without `name` used to raise KeyError; the binding is validated first.
        self.set_profile([{"countCommand": "cat alpha.count"}])
        for mode in ("check", "update"):
            code, _, err = self.run_ratchet(mode)
            self.assertEqual(code, 2)
            self.assertIn("ratchets[0].name", err)
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as err:
            self.assertEqual(ratchet.report([], self.profile, None, 5), 2)
            self.assertEqual(ratchet.copies([], self.profile, ["a"], 2, None, False), 2)

    def test_a_corrupt_baseline_file_is_unusable(self) -> None:
        os.makedirs(os.path.join(self.repo, ".quality"))
        with open(os.path.join(self.repo, ".quality", "baseline.json"), "w", encoding="utf-8") as handle:
            handle.write('{"baselines": {"alpha": "ten"}}')
        self.assertEqual(self.run_ratchet("check")[0], 2)


class GrowthOfAChange(RatchetCase):
    """`check --added-since`: a count above its baseline is the change's only when a counted place lies on its lines."""

    def setUp(self) -> None:
        super().setUp()
        self.source = self.repo
        self.start()

    def start(self) -> None:
        self.write("src/old.ts", "".join(f"line {n}\n" for n in range(1, 31)))
        self.write("src/app/(shop)/[id]/a b.ts", "one\ntwo\n")
        self.git("init", "-q")
        self.base = self.commit()

    def git(self, *args: str) -> str:
        return subprocess.run(["git", "-C", self.source, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false", *args],
                              check=True, capture_output=True, text=True).stdout.strip()

    def commit(self) -> str:
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", "-m", "x")
        return self.git("rev-parse", "HEAD")

    def write(self, rel: str, text: str) -> None:
        path = os.path.join(self.source, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)

    def above(self, *places: str, command: str | None = "cat places.txt", stamp: str | None = None, base: str | None = None) -> tuple[int, str]:
        """The check of a count two above its baseline, whose locations command prints `places`."""
        entry = {"name": "alpha", "countCommand": "cat alpha.count"}
        self.set_profile([{**entry, "locationsCommand": command} if command else entry])
        with open(os.path.join(self.repo, "places.txt"), "w", encoding="utf-8") as handle:
            handle.write("".join(f"{place}\n" for place in places))
        ratchet.write_baselines(os.path.join(self.repo, ".quality", "baseline.json"), {"alpha": 8}, {"sourceSha": stamp} if stamp else None)
        out = io.StringIO()
        with redirect_stdout(out), redirect_stderr(out):
            code = ratchet.main(["check", "--profile", self.profile, "--added-since", base or self.base])
        return code, out.getvalue()

    def test_growth_on_an_added_line_names_the_files(self) -> None:
        self.write("src/old.ts", "".join(f"line {n}\n" for n in range(1, 31)) + "added\n")
        self.write("src/new.ts", "a\nb\n")  # untracked
        self.write("src/app/(shop)/[id]/a b.ts", "one\ntwo\nthree\n")
        full = os.path.join(self.source, "src", "new.ts")
        for place, named in (("src/old.ts:31:5: error no-x", "src/old.ts:31"), ("src/old.ts(31,5): error TS1", "src/old.ts:31"), (f"{full}:2:1", "src/new.ts:2"),
                             ("app/(shop)/[id]/a b.ts:3", "src/app/(shop)/[id]/a b.ts:3"), ("12 src/old.ts 3 src/old.ts 25", "src/old.ts:31"),
                             ("8 0.91 src/old.ts 2 src/new.ts 1", "src/new.ts:1"), ("3 11 src/old.ts:1-9 src/new.ts:1-9", "src/new.ts:1"), ("src/new.ts 2 no-x", "src/new.ts:2"), ("old.ts:31", "src/old.ts:31")):
            code, out = self.above("src/old.ts:4", place)
            self.assertEqual(code, 1, place + out)
            self.assertEqual(out, f"alpha=10 (baseline 8, delta +2) GREW on added lines: {named}\n", place)

    def test_an_old_number_is_no_growth_of_the_change(self) -> None:
        self.write("src/old.ts", "".join(f"line {n}\n" for n in range(1, 31)) + "added\n")
        code, out = self.above("src/old.ts:4", "old.ts:30", "3 src/old.ts 2 src/old.ts 10")
        self.assertEqual(code, 0, out)
        self.assertEqual(out, "alpha=10 (baseline 8, delta +2) ABOVE BASELINE, none of the counted places on added lines; at which commit the baseline was measured is not "
                         "known: look at the added lines, and at what the change removed or made longer\n")

    def test_growth_away_from_the_added_lines_is_the_changes_when_the_baseline_is_of_the_base(self) -> None:
        self.write("src/old.ts", "".join(f"line {n}\n" for n in range(1, 31)) + "added\n")  # the function that starts in line 4 got longer
        for places, command, said in ((("src/old.ts:4",), "cat places.txt", "none of the counted places on added lines"), ((), None, "place not known (no locationsCommand)")):
            code, out = self.above(*places, command=command, stamp=self.base)
            self.assertEqual((code, out), (1, f"alpha=10 (baseline 8, delta +2) GREW since the base, where the baseline was measured; {said}: look at the added "
                                              "lines, and at what the change removed or made longer\n"))

    def test_a_place_whose_file_is_not_found_is_not_read(self) -> None:
        self.write("src/b.ts", "x\n")
        self.commit()
        self.write("src/new.ts", "a\n")
        for place in ("/container/src/new.ts:1", "packages/x/src/new.ts:1", "src/no such/b.ts:1", "3 11 src/no such/b.ts:1-2 src/old.ts:1-2", "3 src/old.ts 1 gone.ts 1",
                      "src/old.ts:1 gone/x.ts:2"):
            code, out = self.above("src/old.ts:4", place)
            self.assertEqual(code, 0, out)
            self.assertIn("ABOVE BASELINE, place not known (1 of 2 lines of the locationsCommand", out, place)

    def test_a_moved_file_brings_no_growth_with_its_old_lines(self) -> None:
        os.rename(os.path.join(self.source, "src", "old.ts"), os.path.join(self.source, "src", "moved.ts"))
        self.write("src/moved.ts", "".join(f"line {n}\n" for n in range(1, 31)) + "added\n")
        self.commit()
        self.assertIn("none of the counted places", self.above("src/moved.ts:4")[1])
        self.assertIn("GREW on added lines: src/moved.ts:31\n", self.above("src/moved.ts:4", "src/moved.ts:31")[1])

    def test_places_that_are_not_known_are_said_with_the_age_of_the_baseline(self) -> None:
        self.write("src/new.ts", "a\n")
        later = self.commit()
        for places, command, why in (((), None, "no locationsCommand"), ((), "cat places.txt", "prints nothing"), ((), "no-such-tool-here", "not installed"),
                                     (("3 src/new.ts :: no-x", "src/old.ts:1"), "cat places.txt", "1 of 2 lines")):
            code, out = self.above(*places, command=command)
            self.assertEqual(code, 0, out)
            self.assertRegex(out, r"^alpha=10 \(baseline 8, delta \+2\) ABOVE BASELINE, place not known \(.*" + why)
            self.assertIn("at which commit the baseline was measured is not known", out)
            self.assertIn("look at the added lines, and at what the change removed", out)
        self.assertIn(f"the baseline was measured at another commit ({later[:10]})", self.above(command=None, stamp=later)[1])

    def test_one_place_on_an_added_line_is_enough_beside_unread_ones(self) -> None:
        self.write("src/new.ts", "a\n")
        self.assertEqual(self.above("10 problems", "src/new.ts:1")[0], 1)

    def test_a_base_that_is_no_commit_there_exits_2(self) -> None:
        code, out = self.above(base="nowhere")
        self.assertEqual(code, 2)
        self.assertIn("--added-since nowhere is no commit of", out)

    def test_without_the_option_nothing_changes(self) -> None:
        self.above("src/old.ts:4")
        self.assertEqual(self.run_ratchet("check")[:2], (1, "alpha=10 (baseline 8, delta +2) GREW\n"))
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            ratchet.main(["update", "--added-since", "HEAD"])


class GrowthInAWrapper(GrowthOfAChange):
    """The base and the added lines are those of the source repository; the commands run in the workspace."""

    def start(self) -> None:
        self.source = os.path.join(self.repo, "app")
        super().start()
        with open(os.path.join(self.repo, ".claude", "project-config.json"), "w", encoding="utf-8") as handle:
            json.dump({"SOURCE_ROOT": "app"}, handle)

    def test_a_place_written_from_the_workspace(self) -> None:
        self.write("src/new.ts", "a\n")
        self.assertIn("GREW on added lines: src/new.ts:1", self.above("app/src/new.ts:1")[1])


class ReportTests(RatchetCase):
    """`report`: the Structure measurements of an audit, with the trend against the previous audit."""

    def run_report(self, *names: str, previous: str | None = None, top: int = 20) -> tuple[int, str]:
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = ratchet.report(list(names), self.profile, previous, top)
        return code, out.getvalue()

    def previous_report(self, rows: str) -> str:
        path = os.path.join(self.repo, "previous-audit.md")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("# Audit\n\n## Structure\n\n" + ratchet.TABLE_HEADER + "\n|---|---:|---:|---:|---|\n" + rows
                         + "\n## Other\n\n| Ratchet | Count |\n| alpha | 999 |\n")
        return path

    def test_first_measurement_without_a_previous_audit(self) -> None:
        self.run_ratchet("update")
        code, out = self.run_report()
        self.assertEqual(code, 0)
        self.assertIn("| alpha | 10 | 10 | - | first measurement |", out)

    def test_trend_against_the_previous_audit_ignores_other_sections(self) -> None:
        self.set_profile([
            {"name": "alpha", "countCommand": "cat alpha.count"},
            {"name": "beta", "countCommand": "cat beta.count"},
            {"name": "gamma", "countCommand": "cat gamma.count"},
            {"name": "delta", "countCommand": "cat delta.count"},
        ])
        for name, value in (("beta", 4), ("gamma", 0), ("delta", 3)):
            self.counter(name, value)
        previous = self.previous_report(
            "| alpha | 8 | 8 | - | first measurement |\n| beta | 6 | 6 | - | x |\n| gamma | 2 | 2 | - | x |\n"
            "| `delta` | 3 | 3 | - | x |\n")
        code, out = self.run_report(previous=previous)
        self.assertEqual(code, 0)
        self.assertIn("| alpha | 10 | - | 8 | grown (+2) |", out)
        self.assertIn("| beta | 4 | - | 6 | shrinking (-2) |", out)
        self.assertIn("| gamma | 0 | - | 2 | fixed (-2) |", out)
        self.assertIn("| delta | 3 | - | 3 | unchanged |", out)

    def test_locations_are_capped_and_counted(self) -> None:
        with open(os.path.join(self.repo, "where.txt"), "w", encoding="utf-8") as handle:
            handle.write("9 a.ts\n\n5 b.ts\n1 c.ts\n")
        self.set_profile([{"name": "alpha", "countCommand": "cat alpha.count", "locationsCommand": "cat where.txt"}])
        code, out = self.run_report(top=2)
        self.assertEqual(code, 0)
        self.assertIn("Locations of alpha (top 2 of 3):\n- 9 a.ts\n- 5 b.ts", out)
        self.assertNotIn("c.ts", out)

    def test_a_failing_command_is_reported_and_fails(self) -> None:
        self.set_profile([{"name": "alpha", "countCommand": "cat alpha.count", "locationsCommand": "exit 4"}])
        code, out = self.run_report()
        self.assertEqual(code, 1)
        self.assertIn("Locations of alpha: ERROR", out)
        self.set_profile([{"name": "alpha", "countCommand": "exit 3"}])
        self.assertEqual(self.run_report()[0], 1)

    def test_unknown_name_is_unusable(self) -> None:
        self.assertEqual(self.run_report("nope")[0], 2)

    def test_previous_counts_reads_only_the_structure_table(self) -> None:
        text = "## Structure\n\nprose 12\n\n| Ratchet | Count |\n|---|---:|\n| a | 3 |\n| b | ERROR |\n\n## Next\n| a | 9 |\n"
        self.assertEqual(ratchet.previous_counts(text), {"a": 3})
        self.assertEqual(ratchet.previous_counts("# no structure here\n"), {})


class ProfileTests(unittest.TestCase):
    """The ratchet entries of the binding, as quality_profile validates them."""

    def test_ratchets_need_a_baseline_file_and_unique_names(self) -> None:
        entry = {"name": "a", "countCommand": "x"}
        self.assertEqual(quality_profile._validate_ratchets({"ratchets": [entry]}), ["baselineFile: required by ratchets"])
        found = quality_profile._validate_ratchets({"baselineFile": "b.json", "ratchets": [entry, dict(entry), 3]})
        self.assertIn("ratchets: duplicate name: a", found)
        self.assertIn("ratchets[2]: expected object", found)

    def test_locations_command_is_optional_but_never_empty(self) -> None:
        base = {"baselineFile": "b.json"}
        ok = {**base, "ratchets": [{"name": "a", "countCommand": "x", "locationsCommand": "y"}]}
        self.assertEqual(quality_profile._validate_ratchets(ok), [])
        empty = {**base, "ratchets": [{"name": "a", "countCommand": "x", "locationsCommand": ""}]}
        self.assertEqual(quality_profile._validate_ratchets(empty),
                         ["ratchets[0].locationsCommand: expected non-empty str"])

    def test_semantic_clones_section_is_validated(self) -> None:
        repo = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, repo)
        os.makedirs(os.path.join(repo, "src"))
        good = {"enabled": False, "paths": ["src"], "scope": "same", "model": "m", "ignore": ["**/x"], "threshold": 0.5}
        self.assertEqual(quality_profile._validate_semantic_clones({"semanticClones": good}, repo), [])
        bad = {"enabled": "no", "paths": ["no/such/dir"], "scope": "both", "model": "m", "threshold": 1.5, "extra": 1}
        found = quality_profile._validate_semantic_clones({"semanticClones": bad}, repo)
        self.assertIn("semanticClones.enabled: expected bool", found)
        self.assertIn("semanticClones.paths: no/such/dir does not exist", found)
        self.assertIn("semanticClones.scope: must be one of all, same, cross", found)
        self.assertIn("semanticClones.threshold: must be in (0, 1]", found)
        self.assertEqual(len(quality_profile._validate_semantic_clones({"semanticClones": {}}, repo)), 4)

    def test_the_redefinitions_entry_is_validated(self) -> None:
        base = {"baselineFile": "b.json"}
        good = {**base, "ratchets": [{"name": "a", "countCommand": "x",
                                      "redefinitions": {"files": ["db/*.sql"], "definition": "create (\\w+)"}}]}
        self.assertEqual(quality_profile._validate_ratchets(good), [])
        bad = {**base, "ratchets": [{"name": "a", "countCommand": "x",
                                     "redefinitions": {"files": [], "definition": "create \\w+", "extra": 1}}]}
        found = quality_profile._validate_ratchets(bad)
        self.assertIn("ratchets[0].redefinitions.files: expected non-empty list", found)
        self.assertIn("ratchets[0].redefinitions.definition: needs exactly one capture group (the object name)", found)


class CopyGroupTests(unittest.TestCase):
    """`ratchet.py copies`, the third-copy trigger: copy groups that have a copy in the given files."""

    # The `groupsCommand` output shape: `<copies> <lines> <file>:<start>-<end> ...`, one line per copy group.
    GROUPS = [
        "3 11 src/a.ts:10-22 src/b.ts:1-11 src/c.ts:5-15",
        "2 9 src/d.ts:1-9 src/e.ts:1-9",
        "2 9 src/f.ts:1-9 src/g.ts:1-9",
    ]

    def test_parse_group_reads_the_groups_command_shape(self) -> None:
        self.assertEqual(ratchet.parse_group(self.GROUPS[1]), (2, 9, [("src/d.ts", 1, 9), ("src/e.ts", 1, 9)]))
        self.assertIsNone(ratchet.parse_group("copies: none"))
        self.assertIsNone(ratchet.parse_group("2 9 src/d.ts"))

    def test_copies_lists_groups_in_the_given_files_and_the_added_ones(self) -> None:
        repo = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, repo)
        git = lambda *a: subprocess.run(["git", "-C", repo, *a], check=True, capture_output=True)  # noqa: E731
        git("init", "-q")
        git("config", "user.email", "test@example.invalid")
        git("config", "user.name", "test")
        os.makedirs(os.path.join(repo, ".claude"))
        os.makedirs(os.path.join(repo, "src"))
        for name in ("a", "b", "d"):
            with open(os.path.join(repo, "src", f"{name}.ts"), "w", encoding="utf-8") as handle:
                handle.write("".join(f"line {n}\n" for n in range(30)))
        with open(os.path.join(repo, "groups.txt"), "w", encoding="utf-8") as handle:
            handle.write("\n".join(self.GROUPS) + "\n")
        profile = os.path.join(repo, ".claude", "quality-profile.json")
        with open(profile, "w", encoding="utf-8") as handle:
            json.dump({"baselineFile": "b.json", "ratchets": [
                {"name": "dup", "countCommand": "echo 1", "groupsCommand": "cat groups.txt"}]}, handle)
        git("add", "-A")
        git("-c", "commit.gpgsign=false", "commit", "-q", "-m", "base")

        def copies(*args: str) -> tuple[int, str]:
            out = io.StringIO()
            with redirect_stdout(out), redirect_stderr(out):
                code = ratchet.main(["copies", "--profile", profile, *args])
            return code, out.getvalue()

        code, out = copies("--files", "src/b.ts", "--min-copies", "3", "--fail")
        self.assertEqual(code, 1)
        self.assertIn("dup copies=3 lines=11 src/a.ts:10-22 src/b.ts:1-11 src/c.ts:5-15", out)
        code, out = copies("--files", "src/d.ts", "--min-copies", "3", "--fail")
        self.assertEqual(code, 0)
        self.assertIn("copies: 0 group(s) with >= 3 copies in the 1 given file(s)", out)
        self.assertIn("dup copies=2", copies("--files", "src/d.ts")[1])
        # nothing added since HEAD in a.ts: the group is old; an edit inside the copied lines makes it an added copy
        code, out = copies("--files", "src/a.ts", "--min-copies", "3", "--added-since", "HEAD", "--fail")
        self.assertEqual(code, 0, out)
        with open(os.path.join(repo, "src", "a.ts"), "a", encoding="utf-8") as handle:
            handle.write("tail\n")
        self.assertEqual(copies("--files", "src/a.ts", "--min-copies", "3", "--added-since", "HEAD", "--fail")[0], 0)
        with open(os.path.join(repo, "src", "a.ts"), encoding="utf-8") as handle:
            lines = handle.read().splitlines()
        lines[14] = "changed"
        with open(os.path.join(repo, "src", "a.ts"), "w", encoding="utf-8") as handle:
            handle.write("\n".join(lines) + "\n")
        code, out = copies("--files", "src/a.ts", "--min-copies", "3", "--added-since", "HEAD", "--fail")
        self.assertEqual(code, 1, out)
        self.assertIn("dup copies=3 lines=11 added src/a.ts:10-22", out)
        # a path that names no file is an error, never "no copies"; a file the change deletes is known
        for since in ((), ("--added-since", "HEAD")):
            code, out = copies("--files", "src/a.ts", "src/typo.ts", *since)
            self.assertEqual(code, 2)
            self.assertIn("nor in its working tree: src/typo.ts; correct the path", out)
        git("rm", "-q", "src/d.ts")
        self.assertEqual(copies("--files", "src/d.ts")[0], 0)

    def test_a_clone_detector_that_cannot_run_hides_nothing_of_the_others(self) -> None:
        repo = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, repo)
        os.makedirs(os.path.join(repo, ".claude"))
        profile = os.path.join(repo, ".claude", "quality-profile.json")
        for name, text in (("a.ts", "x\n"), ("groups.txt", "2 9 a.ts:1-9 b.ts:1-9\n"),
                           (".claude/quality-profile.json", json.dumps({"baselineFile": "b.json", "ratchets": [
                               {"name": "dup", "countCommand": "echo 1", "groupsCommand": "no-such-tool-here"},
                               {"name": "similar", "countCommand": "echo 1", "groupsCommand": "cat groups.txt"}]}))):
            with open(os.path.join(repo, name), "w", encoding="utf-8") as handle:
                handle.write(text)
        out = io.StringIO()
        with redirect_stdout(out):
            code = ratchet.main(["copies", "--profile", profile, "--files", "a.ts"])
        lines = out.getvalue().splitlines()
        self.assertEqual(code, 1)
        self.assertRegex(lines[0], r"^dup=NOT MEASURED: a tool of the groups command is not installed")
        self.assertIn("similar copies=2", lines[1])
        self.assertEqual(lines[2], "copies: 1 group(s) with >= 2 copies in the 1 given file(s); not measured: dup")

    def test_copies_needs_files_and_a_groups_command(self) -> None:
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            ratchet.main(["copies"])
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            ratchet.main(["check", "--files", "x"])

    def test_groups_command_is_optional_but_never_empty(self) -> None:
        entry = {"name": "dup", "countCommand": "echo 1", "groupsCommand": ""}
        found = quality_profile.validate({"baselineFile": "b.json", "ratchets": [entry]})
        self.assertIn("ratchets[0].groupsCommand: expected non-empty str", found)


class BaselineFileTests(unittest.TestCase):
    def test_what_else_the_baseline_file_holds_stays(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "baseline.json")
            with open(path, "w", encoding="utf-8") as handle:
                json.dump({"sourceSha": "abc", "baselines": {"b": 2}}, handle)
            ratchet.write_baselines(path, {"b": 1, "a": 3})
            with open(path, encoding="utf-8") as handle:
                self.assertEqual(json.load(handle), {"sourceSha": "abc", "baselines": {"a": 3, "b": 1}})


if __name__ == "__main__":
    unittest.main()
