"""Tests for scripts/forge/audit-register.py (stdlib unittest)."""
import importlib.util
import io
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
SCRIPT = os.path.join(REPO, "scripts", "forge", "audit-register.py")


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


reg = load("audit_register", SCRIPT)

REPORT1 = "audits/2026-12-01-audit.md"
REPORT2 = "audits/2026-12-20-audit.md"
CODE = "export function total(items) {\n  return items.reduce((sum, i) => sum + i.price, 0);\n}\n"


def finding(severity="High", file="src/total.js", evidence="  return items.reduce((sum, i) => sum + i.price, 0);",
            title="Total ignores quantity", pattern="Naming lie"):
    return {"severity": severity, "file": file, "evidence": evidence, "title": title, "pattern": pattern}


class RegisterCase(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.mkdtemp()
        self.write("src/total.js", CODE)

    def tearDown(self):
        shutil.rmtree(self.repo)

    def write(self, rel, text):
        path = os.path.join(self.repo, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)

    def read(self, rel):
        with open(os.path.join(self.repo, rel), encoding="utf-8") as handle:
            return handle.read()

    def add(self, findings, report=REPORT1):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as handle:
            json.dump(findings, handle)
        try:
            return reg.cmd_add(self.repo, report, reg.report_date(report, None), reg.load_findings(handle.name))
        finally:
            os.remove(handle.name)

    def entry(self, fid):
        return reg.Entry(os.path.join(self.repo, "audits", "register", f"{fid}.md"),
                         self.read(f"audits/register/{fid}.md"))


class AddTests(RegisterCase):
    def test_new_high_finding_gets_a_file_and_union_attributes(self):
        result = self.add([finding()])
        self.assertEqual(len(result["new"]), 1)
        fid = result["new"][0]
        entry = self.entry(fid)
        self.assertTrue(entry.open)
        self.assertEqual(entry.fields["Severity"], "High")
        self.assertEqual(entry.quote, "return items.reduce((sum, i) => sum + i.price, 0);")
        self.assertEqual(entry.events, [("seen", "2026-12-01", REPORT1)])
        self.assertIn("register/*.md merge=union", self.read("audits/.gitattributes"))

    def test_medium_and_info_are_not_registered(self):
        result = self.add([finding(severity="Medium"), finding(severity="Info")])
        self.assertEqual(result["new"], [])
        self.assertEqual(result["skipped"], 2)
        self.assertFalse(os.path.exists(os.path.join(self.repo, "audits", "register")))

    def test_same_finding_from_another_audit_is_seen_not_duplicated(self):
        fid = self.add([finding()])["new"][0]
        result = self.add([finding(title="Different words, same code")], report=REPORT2)
        self.assertEqual(result["new"], [])
        self.assertEqual(result["seen"], [fid])
        self.assertEqual(len(os.listdir(os.path.join(self.repo, "audits", "register"))), 1)
        self.assertEqual([e[1] for e in self.entry(fid).events], ["2026-12-01", "2026-12-20"])

    def test_wider_evidence_containing_the_quote_matches_the_open_entry(self):
        fid = self.add([finding()])["new"][0]
        wider = "export function total(items) {\n  return items.reduce((sum, i) => sum + i.price, 0);\n}"
        result = self.add([finding(evidence=wider)], report=REPORT2)
        self.assertEqual(result["seen"], [fid])
        self.assertEqual(result["new"], [])

    def test_one_seen_per_report(self):
        fid = self.add([finding()])["new"][0]
        self.add([finding()])
        self.assertEqual(len(self.entry(fid).events), 1)

    def test_severity_is_never_raised_by_sightings(self):
        fid = self.add([finding()])["new"][0]
        for n, report in enumerate(["audits/2026-12-0%d-audit.md" % d for d in range(2, 8)]):
            self.add([finding(severity="Critical")], report=report)
        self.assertEqual(self.entry(fid).fields["Severity"], "High")

    def test_closed_finding_found_again_is_reopened(self):
        fid = self.add([finding()])["new"][0]
        reg.Entry.append(self.entry(fid), "closed", "2026-12-10", "audits/2026-12-10-audit.md")
        result = self.add([finding()], report=REPORT2)
        self.assertEqual(result["reopened"], [fid])
        self.assertTrue(self.entry(fid).open)

    def test_short_quote_is_not_registered_and_absorbs_nothing(self):
        result = self.add([finding(evidence="}\n  return x;\n}")])
        self.assertEqual((result["new"], result["short"]), ([], 1))
        self.write("src/total.js", CODE + "function f() {\n  return x;\n}\n")
        fid = self.add([finding()])["new"][0]
        other = finding(evidence="  return items.reduce((sum, i) => sum + i.price, 0); // second rule here",
                        title="Another finding")
        self.assertEqual(self.add([other], report=REPORT2)["seen"], [fid])  # long quote still matches by containment

    def test_path_forms_give_one_id(self):
        a = self.add([finding(file="src/total.js")])["new"][0]
        b = self.add([finding(file="./src/total.js")], report=REPORT2)
        c = self.add([finding(file=os.path.join(self.repo, "src", "total.js"))], report="audits/2026-12-21-audit.md")
        self.assertEqual((b["new"], b["seen"], c["new"], c["seen"]), ([], [a], [], [a]))

    def test_bad_findings_input_is_an_error(self):
        path = os.path.join(self.repo, "bad.json")
        with open(path, "w") as handle:
            json.dump([{"severity": "High", "file": "x"}], handle)
        with self.assertRaises(reg.InputError):
            reg.load_findings(path)


class CheckTests(RegisterCase):
    def test_quote_still_present_is_seen(self):
        fid = self.add([finding()])["new"][0]
        result = reg.cmd_check(self.repo, REPORT2, "2026-12-20")
        self.assertEqual(result, {"seen": [fid], "closed": []})
        self.assertTrue(self.entry(fid).open)

    def test_quote_gone_is_closed(self):
        fid = self.add([finding()])["new"][0]
        self.write("src/total.js", "export function total(items) {\n  return items.reduce((s, i) => s + i.price * i.qty, 0);\n}\n")
        result = reg.cmd_check(self.repo, REPORT2, "2026-12-20")
        self.assertEqual(result["closed"], [fid])
        self.assertFalse(self.entry(fid).open)

    def test_deleted_file_closes(self):
        fid = self.add([finding()])["new"][0]
        os.remove(os.path.join(self.repo, "src", "total.js"))
        self.assertEqual(reg.cmd_check(self.repo, REPORT2, "2026-12-20")["closed"], [fid])

    def test_whitespace_changes_do_not_close(self):
        fid = self.add([finding()])["new"][0]
        self.write("src/total.js", CODE.replace("  return", "\treturn   "))
        self.assertEqual(reg.cmd_check(self.repo, REPORT2, "2026-12-20")["seen"], [fid])

    def test_source_root_paths_resolve(self):
        self.write(".claude/project-config.json", json.dumps({"SOURCE_ROOT": "app"}))
        self.write("app/src/total.js", CODE)
        os.remove(os.path.join(self.repo, "src", "total.js"))
        fid = self.add([finding()])["new"][0]
        self.assertEqual(reg.cmd_check(self.repo, REPORT2, "2026-12-20")["seen"], [fid])


class CompactCloseListTests(RegisterCase):
    def test_compact_removes_closed_and_trims_events(self):
        fid = self.add([finding()])["new"][0]
        for d in range(2, 9):
            reg.cmd_check(self.repo, f"audits/2026-12-0{d}-audit.md", f"2026-12-0{d}")
        other = self.add([finding(file="src/total.js", evidence="export function total(items) {")])["new"][0]
        reg.cmd_close(self.repo, other, "fixed above the quoted line", "2026-12-09")
        self.assertNotIn(f"removed {other} (closed 2026-12-09)", reg.cmd_compact(self.repo, "2026-12-20"))
        out = reg.cmd_compact(self.repo, "2027-01-20")
        self.assertIn(f"removed {other} (closed 2026-12-09)", out)
        events = self.entry(fid).events
        self.assertEqual(len(events), 4)
        self.assertEqual(events[0][1], "2026-12-01")
        self.assertEqual(events[-1][1], "2026-12-08")
        self.assertEqual(reg.open_rows(self.repo)[0]["first_seen"], "2026-12-01")

    def test_state_follows_dates_not_line_order(self):
        fid = self.add([finding()])["new"][0]
        path = os.path.join(self.repo, "audits", "register", f"{fid}.md")
        with open(path, "a") as handle:  # a merge put the later sighting before the earlier close
            handle.write("- seen 2026-12-12 audits/2026-12-12-audit.md\n- closed 2026-12-09 audits/2026-12-09-audit.md\n")
        self.assertTrue(self.entry(fid).open)
        with open(path, "a") as handle:
            handle.write("- closed 2026-12-12 manual: same day\n- seen 2026-12-12 audits/2026-12-12-audit.md\n")
        self.assertFalse(self.entry(fid).open)  # closed wins a tie; the repeated line counts once
        self.assertEqual(sum(1 for e in self.entry(fid).events if e[1] == "2026-12-12"), 2)

    def test_close_unknown_id_is_an_error(self):
        with self.assertRaises(reg.InputError):
            reg.cmd_close(self.repo, "0000000000", "x", "2026-12-01")

    def test_list_orders_critical_first(self):
        high = self.add([finding()])["new"][0]
        crit = self.add([finding(severity="Critical", evidence="export function total(items) {")],
                        report=REPORT2)["new"][0]
        self.assertEqual([r["id"] for r in reg.open_rows(self.repo)], [crit, high])
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(reg.main(["list"], repo=self.repo), 0)
        self.assertIn(f"| {crit} | Critical |", buf.getvalue())

    def test_cli_bad_date_exits_2(self):
        with redirect_stderr(io.StringIO()):
            self.assertEqual(reg.main(["check", "--report", REPORT1, "--date", "yesterday"], repo=self.repo), 2)


@unittest.skipUnless(shutil.which("git"), "git not installed")
class UnionMergeTests(RegisterCase):
    def git(self, *args):
        return subprocess.run(["git", "-C", self.repo, *args], capture_output=True, text=True, check=False)

    def test_two_developers_append_to_the_same_finding_without_conflict(self):
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "t@example.com")
        self.git("config", "user.name", "t")
        fid = self.add([finding()])["new"][0]
        self.git("add", "-A")
        self.git("commit", "-qm", "base")
        self.git("checkout", "-qb", "dev-a")
        reg.cmd_check(self.repo, "audits/2026-12-10-audit.md", "2026-12-10")
        self.git("commit", "-qam", "a")
        self.git("checkout", "-q", "main")
        self.git("checkout", "-qb", "dev-b")
        reg.cmd_check(self.repo, "audits/2026-12-11-audit.md", "2026-12-11")
        self.git("commit", "-qam", "b")
        merged = self.git("merge", "-q", "dev-a", "-m", "merge")
        self.assertEqual(merged.returncode, 0, merged.stdout + merged.stderr)
        dates = [e[1] for e in self.entry(fid).events]
        self.assertEqual(dates, ["2026-12-01", "2026-12-10", "2026-12-11"])

    def test_both_developers_add_the_same_new_finding(self):
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "t@example.com")
        self.git("config", "user.name", "t")
        self.write("audits/.gitattributes", "register/*.md merge=union\n")
        self.git("add", "-A")
        self.git("commit", "-qm", "base")
        self.git("checkout", "-qb", "dev-a")
        fid = self.add([finding(title="Words of developer A")], report="audits/2026-12-10-audit.md")["new"][0]
        self.git("add", "-A")
        self.git("commit", "-qm", "a")
        self.git("checkout", "-q", "main")
        self.git("checkout", "-qb", "dev-b")
        self.assertEqual(self.add([finding(title="Words of developer B")],
                                  report="audits/2026-12-11-audit.md")["new"], [fid])
        self.git("add", "-A")
        self.git("commit", "-qm", "b")
        merged = self.git("merge", "-q", "dev-a", "-m", "merge")
        self.assertEqual(merged.returncode, 0, merged.stdout + merged.stderr)
        entry = self.entry(fid)
        self.assertTrue(entry.open)
        self.assertEqual([e[1] for e in entry.events], ["2026-12-10", "2026-12-11"])
        self.assertEqual(reg.open_rows(self.repo)[0]["first_seen"], "2026-12-10")


if __name__ == "__main__":
    unittest.main()
