"""Tests for scripts/forge/audit-register.py (stdlib unittest; needs git for line ages and merges)."""
import datetime
import importlib.util
import io
import os
import shutil
import subprocess
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
SCRIPT = os.path.join(REPO, "scripts", "forge", "audit-register.py")


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


reg = load("audit_register", SCRIPT)

R1 = "audits/2026-12-01-audit.md"
R2 = "audits/2026-12-20-audit.md"
SINCE = "2026-06-01"
LINE = "  return items.reduce((sum, i) => sum + i.price, 0);"
CODE = "export function total(items) {\n" + LINE + "\n}\n"
LEGACY = "export function legacyTotal(rows) {\n  return rows.map(r => r.amount).reduce((a, b) => a + b);\n}\n"
LEGACY_LINE = "  return rows.map(r => r.amount).reduce((a, b) => a + b);"


def finding(severity="High", file="src/total.js", evidence=LINE, rule="naming-lie", title="Total ignores quantity"):
    return {"severity": severity, "file": file, "evidence": evidence, "rule": rule, "title": title,
            "pattern": "Naming lie"}


@unittest.skipUnless(shutil.which("git"), "git not installed")
class Case(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.mkdtemp()
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "t@example.com")
        self.git("config", "user.name", "t")
        self.write("src/legacy.js", LEGACY)
        self.commit("legacy", "2020-01-01T10:00:00")
        self.write("src/total.js", CODE)
        self.commit("new code", "2026-11-01T10:00:00")

    def tearDown(self):
        shutil.rmtree(self.repo)

    def git(self, *args, env=None):
        return subprocess.run(["git", "-C", self.repo, *args], capture_output=True, text=True, check=False,
                              env={**os.environ, **(env or {})})

    def commit(self, message, date):
        self.git("add", "-A")
        self.git("commit", "-qm", message, env={"GIT_AUTHOR_DATE": date, "GIT_COMMITTER_DATE": date})

    def write(self, rel, text):
        path = os.path.join(self.repo, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)

    def read(self, rel):
        with open(os.path.join(self.repo, rel), encoding="utf-8") as handle:
            return handle.read()

    def add(self, findings, report=R1, read=None):
        return reg.cmd_add(self.repo, report, reg.report_date(report, None), findings, SINCE, read)

    def record(self, rid):
        return reg.Record(os.path.join(self.repo, "audits", "register", f"{rid}.md"),
                          self.read(f"audits/register/{rid}.md"))

    @staticmethod
    def first_id(result):
        return result["findings"][0]["id"]


class AgeTests(Case):
    def test_new_code_finding_is_registered_with_union_attributes(self):
        result = self.add([finding()])
        self.assertEqual((result["new"], result["findings"][0]["age"]), (1, "new"))
        rec = self.record(self.first_id(result))
        self.assertEqual((rec.state, rec.fields["Rule"], rec.quote), ("open", "naming-lie", reg.norm(LINE)))
        self.assertIn("register/*.md merge=union", self.read("audits/.gitattributes"))

    def test_old_code_finding_is_debt_per_file(self):
        old = finding(file="src/legacy.js", evidence=LEGACY_LINE, rule="error-handling")
        result = self.add([old, dict(old, severity="Critical", rule="validation")])
        self.assertEqual(result["new"], 0)
        self.assertEqual([f["age"] for f in result["findings"]], ["old", "old"])
        rec = self.record(self.first_id(result))
        self.assertEqual((rec.state, rec.counts()), ("debt", (1, 1, "error-handling,validation")))
        data = reg.summary(self.repo)
        self.assertEqual((data["debt"]["files"], data["open"]), (1, []))

    def test_uncommitted_and_untracked_lines_are_new(self):
        self.write("src/legacy.js", LEGACY.replace("rows.map", "rows.flatMap"))
        changed = finding(file="src/legacy.js", evidence=LEGACY_LINE.replace("rows.map", "rows.flatMap"))
        self.write("src/fresh.js", "const fresh = computeSomethingLong(1, 2, 3);\n")
        fresh = finding(file="src/fresh.js", evidence="const fresh = computeSomethingLong(1, 2, 3);")
        self.assertEqual([f["age"] for f in self.add([changed, fresh])["findings"]], ["new", "new"])

    def test_read_file_without_old_findings_clears_its_debt(self):
        rid = self.first_id(self.add([finding(file="src/legacy.js", evidence=LEGACY_LINE)]))
        self.add([], report=R2, read=["src/legacy.js", "src/total.js"])
        self.assertEqual(self.record(rid).state, "cleared")
        self.assertFalse(os.path.exists(os.path.join(self.repo, "audits", "register",
                                                     f"debt-{reg.sha('src/total.js')}.md")))


    def test_a_renamed_file_keeps_its_record_and_its_acceptance(self):
        rid = self.first_id(self.add([finding()]))
        reg.set_state(self.repo, rid, "accepted", "known", "2026-12-02")
        self.git("mv", "src/total.js", "src/sum.js")
        self.commit("rename", "2026-12-03T10:00:00")
        self.assertEqual(reg.cmd_check(self.repo, R2, "2026-12-20")["closed"], [])
        self.assertEqual((self.record(rid).state, self.record(rid).file), ("accepted", "src/sum.js"))
        again = self.add([finding(file="src/sum.js")], report=R2)
        self.assertEqual((again["new"], again["accepted"], self.first_id(again)), (0, 1, rid))

    def test_a_finding_reopened_on_the_day_it_was_closed_is_open(self):
        rid = self.first_id(self.add([finding()]))
        reg.set_state(self.repo, rid, "closed", "fixed", "2026-12-20")
        self.assertEqual(self.add([finding()], report=R2)["reopened"], 1)
        self.assertEqual(self.record(rid).state, "open")

    def test_one_file_has_one_path_form_in_a_wrapper(self):
        os.makedirs(os.path.join(self.repo, "app"))
        self.write(".claude/project-config.json", '{"SOURCE_ROOT": "app"}')
        self.assertEqual(reg.norm_path(self.repo, "app/src/a.js"), reg.norm_path(self.repo, "src/a.js"))

    def test_a_blame_setting_for_a_missing_file_does_not_make_old_code_new(self):
        settings = os.path.join(self.repo, ".git", "developer-config")
        with open(settings, "w", encoding="utf-8") as handle:
            handle.write("[blame]\n\tignoreRevsFile = .no-such-file\n")
        with mock.patch.dict(os.environ, {"GIT_CONFIG_GLOBAL": settings}):
            result = self.add([finding(file="src/legacy.js", evidence=LEGACY_LINE)])
        self.assertEqual(result["findings"][0]["age"], "old")

    def test_reindented_old_line_stays_old(self):
        self.write("src/legacy.js", LEGACY.replace("  return", "\t\treturn"))
        self.commit("reformat", "2026-11-20T10:00:00")
        result = self.add([finding(file="src/legacy.js", evidence=LEGACY_LINE)])
        self.assertEqual(result["findings"][0]["age"], "old")

    def test_missing_file_is_not_registered(self):
        result = self.add([finding(file="src/gone.js")])
        self.assertEqual((result["new"], result["not_registered"]["file not found"]), (0, 1))

    def test_shallow_clone_is_refused_without_since(self):
        clone = tempfile.mkdtemp()
        try:
            subprocess.run(["git", "clone", "-q", "--depth", "1", f"file://{self.repo}", clone], check=True)
            self.assertTrue(reg.shallow(clone))
            with redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
                findings = os.path.join(clone, "f.json")
                with open(findings, "w") as handle:
                    handle.write("[]")
                self.assertEqual(reg.main(["add", "--report", R1, "--findings", findings], repo=clone), 2)
                self.assertEqual(reg.main(["add", "--report", R1, "--findings", findings, "--since", SINCE],
                                          repo=clone), 0)
        finally:
            shutil.rmtree(clone)


class IdentityTests(Case):
    def test_same_finding_again_is_seen_not_duplicated(self):
        rid = self.first_id(self.add([finding()]))
        result = self.add([finding(title="Other words")], report=R2)
        self.assertEqual((result["new"], result["seen"], self.first_id(result)), (0, 1, rid))
        self.assertEqual([e[1] for e in self.record(rid).events], ["2026-12-01", "2026-12-20"])

    def test_rule_is_part_of_the_identity(self):
        self.assertNotEqual(self.first_id(self.add([finding(rule="naming-lie")])),
                            self.first_id(self.add([finding(rule="dead-code")])))

    def test_unknown_rule_becomes_other(self):
        rid = self.first_id(self.add([finding(rule="Some Free Text")]))
        self.assertEqual(self.record(rid).fields["Rule"], "other")

    def test_path_forms_give_one_id(self):
        a = self.first_id(self.add([finding(file="src/total.js")]))
        b = self.add([finding(file="./src/total.js")], report=R2)
        c = self.add([finding(file=os.path.join(self.repo, "src", "total.js"))], report="audits/2026-12-21-audit.md")
        self.assertEqual((self.first_id(b), self.first_id(c), b["new"], c["new"]), (a, a, 0, 0))

    def test_wider_evidence_matches_the_open_record(self):
        rid = self.first_id(self.add([finding()]))
        result = self.add([finding(evidence="export function total(items) {\n" + LINE + "\n}")], report=R2)
        self.assertEqual((result["new"], self.first_id(result)), (0, rid))

    def test_short_quote_is_report_only(self):
        self.write("src/short.js", "if (a) {\n  return x;\n}\n")
        result = self.add([finding(file="src/short.js", evidence="  return x;\n}")])
        self.assertEqual((result["new"], result["not_registered"]["short quote"]), (0, 1))

    def test_severity_never_rises_with_sightings(self):
        rid = self.first_id(self.add([finding()]))
        for day in range(2, 9):
            self.add([finding(severity="Critical")], report=f"audits/2026-12-0{day}-audit.md")
        self.assertEqual(self.record(rid).fields["Severity"], "High")

    def test_medium_is_not_registered(self):
        result = self.add([finding(severity="Medium")])
        self.assertEqual((result["new"], result["not_registered"]["below High"]), (0, 1))


class LimitTests(Case):
    def many(self, n, prefix):
        lines = [f"const {prefix}{i} = computeValue({i}, 'a long enough literal');" for i in range(n)]
        self.write(f"src/{prefix}.js", "\n".join(lines) + "\n")
        return [finding(file=f"src/{prefix}.js", evidence=line, rule="dead-code") for line in lines]

    def test_at_most_15_new_high_per_audit_critical_always(self):
        highs = self.many(20, "h")
        crit = dict(highs[19], severity="Critical", rule="security")
        result = self.add(highs + [crit])
        self.assertEqual((result["new"], result["not_registered"]["limit"]), (16, 5))

    def test_at_most_60_open_high(self):
        for n in range(4):
            self.add(self.many(15, f"b{n}"), report=f"audits/2026-12-0{n + 1}-audit.md")
        self.assertEqual(len(reg.summary(self.repo)["open"]), 60)
        result = self.add(self.many(3, "c"), report=R2)
        self.assertEqual((result["new"], result["not_registered"]["limit"]), (0, 3))


class StateTests(Case):
    def test_quote_gone_closes_and_found_again_reopens(self):
        rid = self.first_id(self.add([finding()]))
        self.write("src/total.js", CODE.replace("i.price", "i.price * i.qty"))
        self.assertEqual(reg.cmd_check(self.repo, R2, "2026-12-20")["closed"], [rid])
        self.write("src/total.js", CODE)
        result = self.add([finding()], report="audits/2026-12-22-audit.md")
        self.assertEqual((result["reopened"], self.record(rid).state), (1, "open"))

    def test_whitespace_changes_keep_it_open(self):
        rid = self.first_id(self.add([finding()]))
        self.write("src/total.js", CODE.replace("  return", "\treturn   "))
        self.assertEqual(reg.cmd_check(self.repo, R2, "2026-12-20")["seen"], [rid])

    def test_accepted_is_not_counted_not_reopened_and_closes_when_its_line_goes(self):
        rid = self.first_id(self.add([finding()]))
        reg.set_state(self.repo, rid, "accepted", "kept on purpose", "2026-12-05")
        result = self.add([finding()], report=R2)
        self.assertEqual((result["accepted"], self.record(rid).state), (1, "accepted"))
        data = reg.summary(self.repo)
        self.assertEqual((data["accepted"], data["open"]), (1, []))
        os.remove(os.path.join(self.repo, "src", "total.js"))
        reg.cmd_check(self.repo, "audits/2026-12-22-audit.md", "2026-12-22")
        self.assertEqual(self.record(rid).state, "closed")

    def test_state_follows_dates_not_line_order(self):
        rid = self.first_id(self.add([finding()]))
        path = os.path.join(self.repo, "audits", "register", f"{rid}.md")
        with open(path, "a") as handle:
            handle.write(f"- seen 2026-12-12 {R2}\n- closed 2026-12-09 manual: x\n")
        self.assertEqual(self.record(rid).state, "open")
        with open(path, "a") as handle:
            handle.write(f"- closed 2026-12-12 manual: same day\n- seen 2026-12-12 {R2}\n")
        self.assertEqual(self.record(rid).state, "closed")

    def test_compact_keeps_closed_30_days_and_trims_logs(self):
        rid = self.first_id(self.add([finding()]))
        for day in range(2, 9):
            reg.cmd_check(self.repo, f"audits/2026-12-0{day}-audit.md", f"2026-12-0{day}")
        other = self.first_id(self.add([finding(rule="dead-code")]))
        reg.set_state(self.repo, other, "closed", "fixed above the line", "2026-12-09")
        self.assertEqual(reg.cmd_compact(self.repo, "2026-12-20"), [f"trimmed {rid} (8 -> 4 events)"])
        self.assertIn(f"removed {other} (closed 2026-12-09)", reg.cmd_compact(self.repo, "2027-01-20"))
        self.assertEqual(reg.summary(self.repo)["open"][0]["first_seen"], "2026-12-01")

    def test_cli(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(reg.main(["rules"], repo=self.repo), 0)
        self.assertIn("naming-lie:", buf.getvalue())
        self.add([finding()])
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(reg.main(["list", "--open"], repo=self.repo), 0)
        self.assertIn("| naming-lie | src/total.js |", buf.getvalue())
        self.assertNotIn("debt", buf.getvalue())
        with redirect_stderr(io.StringIO()):
            self.assertEqual(reg.main(["close", "0000000000", "--reason", "x"], repo=self.repo), 2)
            self.assertEqual(reg.main(["check", "--report", R1, "--date", "yesterday"], repo=self.repo), 2)

    def test_install_date_is_the_first_template_version_commit(self):
        self.assertEqual(reg.install_date(self.repo), datetime.date.today().isoformat())
        self.write(".claude/template-version", "1.0.0\n")
        self.commit("install forge", "2026-03-04T10:00:00")
        self.assertEqual(reg.install_date(self.repo), "2026-03-04")


class MergeTests(Case):
    def branch(self, name, report, findings=None):
        self.git("checkout", "-q", "main")
        self.git("checkout", "-qb", name)
        if findings is None:
            reg.cmd_check(self.repo, report, reg.report_date(report, None))
        else:
            self.add(findings, report=report)
        self.commit(name, "2026-12-15T10:00:00")

    def test_two_developers_append_to_one_record(self):
        rid = self.first_id(self.add([finding()]))
        self.commit("register", "2026-12-01T10:00:00")
        self.branch("dev-a", "audits/2026-12-10-audit.md")
        self.branch("dev-b", "audits/2026-12-11-audit.md")
        merged = self.git("merge", "-q", "dev-a", "-m", "merge")
        self.assertEqual(merged.returncode, 0, merged.stdout + merged.stderr)
        self.assertEqual([e[1] for e in self.record(rid).events], ["2026-12-01", "2026-12-10", "2026-12-11"])

    def test_both_developers_add_the_same_new_finding(self):
        self.write("audits/.gitattributes", "register/*.md merge=union\n")
        self.commit("attributes", "2026-12-01T10:00:00")
        self.branch("dev-a", "audits/2026-12-10-audit.md", [finding(title="Words of A")])
        self.branch("dev-b", "audits/2026-12-11-audit.md", [finding(title="Words of B")])
        merged = self.git("merge", "-q", "dev-a", "-m", "merge")
        self.assertEqual(merged.returncode, 0, merged.stdout + merged.stderr)
        data = reg.summary(self.repo)
        self.assertEqual(len(data["open"]), 1)
        self.assertEqual((data["open"][0]["first_seen"], data["open"][0]["times_seen"]), ("2026-12-10", 2))


if __name__ == "__main__":
    unittest.main()
