#!/usr/bin/env python3
"""Table-driven tests of the per-language comment and string rules of scripts/forge/comment_lint.py (stdlib unittest).

In each source text a real comment holds `AC-1` and text inside a string, a heredoc or a block scalar holds `AC-9`: a
line is a hit when `comment_blocks` reads a comment on it that `line_findings` judges to hold `AC-1`. All code is
invented.

Run: python3 -m unittest discover -s tests/scripts/forge -v
"""
from __future__ import annotations

import datetime
import importlib.util
import os
import time
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
_spec = importlib.util.spec_from_file_location("comment_lint_languages", os.path.join(REPO, "scripts", "forge", "comment_lint.py"))
cl = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cl)

TODAY = datetime.date(2026, 12, 22)

CASES = {
    "js: strings, regex-free code and nested template literals": ("js", [
        "const a = `x ${ `y // AC-9` } z`; // AC-1",
        "const b = '// AC-9'; /* AC-1 */",
        "const c = \"it's // AC-9\"; // AC-1",
        "const d = `multi",
        "// AC-9 inside the template",
        "line`; // AC-1",
        "const e = `[x=\"${name.replace(/\"/g, '\\\\\"')}\"]`; // AC-1",
        "const g = `\"${name.replace(/\"/g, '\"\"')}\"`; // AC-1",
        "const f = `usage: ${Object.entries(F)",
        "  .map(([s, g]) => `${s} ${g.join(' ')}`)",
        "  .join('; ')}`; // AC-1",
        "const h = `${JSON.stringify(\"{\")}`; // AC-1",
        "const k = `${a ? '{' : '}'} // AC-9`; // AC-1",
    ]),
    "js: a misread `${ }` does not hide the comments after it": ("js", [
        "const a = `${ s.replace(/{/g, '') } // AC-9`; // AC-1",
        "// AC-1",
        "const b = 1; // AC-1",
    ]),
    "rust: raw strings, characters, lifetimes and nested comments": ("rs", [
        "let a = r#\"{\"note\": \"// AC-9 in json\"}\"#; // AC-1",
        "let b = '\"'; // AC-1",
        "fn f<'a>(x: &'a str) {} // AC-1",
        "/* outer /* inner */ AC-1 still comment */ let c = 1;",
        "let s = br##\"// AC-9 \"# still\"##; // AC-1",
        "let t = \"// AC-9\";",
    ]),
    "swift: hashed raw strings and multi-line strings": ("swift", [
        "let a = #\"{\"n\": \"// AC-9\"}\"#",
        "let b = \"\"\"",
        "// AC-9",
        "\"\"\"",
        "let c = 1 // AC-1",
        "/* a /* b */ AC-1 */",
    ]),
    "c#: raw, verbatim and multi-line verbatim strings": ("cs", [
        "var a = \"\"\"",
        "// AC-9 raw",
        "\"\"\";",
        "var b = @\"line1",
        "// AC-9 inside verbatim",
        "line3\";",
        "var c = @\"C:\\dir\\\"; // AC-1",
        "var d = @\"say \"\"// AC-9\"\"\"; // AC-1",
    ]),
    "dart: raw strings do not escape": ("dart", [
        "var a = r'raw \\'; // AC-1",
        "var b = '''",
        "// AC-9",
        "'''; // AC-1",
    ]),
    "go: raw strings and characters": ("go", [
        "var a = `",
        "// AC-9",
        "`",
        "var b = '\"' // AC-1",
        "var c = \"x\" // AC-1",
    ]),
    "java: text blocks and characters": ("java", [
        "String a = \"\"\"",
        "    // AC-9",
        "    \"\"\"; // AC-1",
        "char q = '\"'; // AC-1",
    ]),
    "kotlin: nested block comments and raw strings": ("kt", [
        "val a = \"\"\"// AC-9\"\"\"",
        "/* a /* b */ AC-1 */ val x = 1",
        "val c = 1 // AC-1",
    ]),
    "c++: digit separators and raw strings": ("cpp", [
        "int a = 1'000; // AC-1",
        "int b = 0x1'F; /* AC-1 */",
        "auto r = R\"x(// AC-9)x\"; // AC-1",
        "char c = '\"'; // AC-1",
    ]),
    "php: hash comments, attributes and heredocs": ("php", [
        "# AC-1",
        "#[Route('/AC-9')]",
        "$a = 1; // AC-1",
        "$h = <<<EOT",
        "# AC-9",
        "// AC-9",
        "EOT; // AC-1",
        "$s = 'a # AC-9';",
    ]),
    "css: block comments only": ("css", [
        "/* AC-1 */",
        "a { content: \"/* AC-9 */\"; }",
        "b { color: red; } /* AC-1 */",
    ]),
    "scss: line and block comments": ("scss", [
        "// AC-1",
        "a { content: \"// AC-9\"; } // AC-1",
        "/* AC-1 */",
    ]),
    "vue: template, script and style": ("vue", [
        "<template>",
        "  <!-- AC-1 -->",
        "</template>",
        "<script>",
        "const a = '// AC-9'; // AC-1",
        "</script>",
        "<style>",
        "/* AC-1 */",
        "a { content: \"/* AC-9 */\"; }",
        "</style>",
        "<style lang=\"scss\">",
        "// AC-1",
        "</style>",
    ]),
    "svelte: style": ("svelte", [
        "<style>",
        "/* AC-1 style */",
        "</style>",
    ]),
    "sql: backslash ends a standard string, not an E string; COMMENT ON in three forms": ("sql", [
        "SELECT 'C:\\'; -- AC-1",
        "SELECT E'it\\'s -- AC-9'; -- AC-1",
        "SELECT 'a -- AC-9';",
        "COMMENT ON TABLE t IS $$AC-1$$;",
        "COMMENT ON TABLE t IS E'AC-1';",
        "COMMENT ON TABLE t IS 'AC-1';",
        "COMMENT ON TABLE t IS $doc$",
        "AC-1 on a second line",
        "$doc$;",
        "SELECT 1; /* AC-1 */",
    ]),
    "lua: long comments and long strings": ("lua", [
        "--[[ AC-1",
        "AC-1 more ]] x = 1",
        "x = \"-- AC-9\" -- AC-1",
        "s = [[",
        "-- AC-9",
        "]]",
        "y = 1 /* AC-9 */",
        "--[==[ AC-1 ]] still ]==]",
    ]),
    "shell: `#` starts a word, heredocs are text": ("sh", [
        "echo a#AC-9",
        "echo $# AC-9",
        "echo ${#a} AC-9",
        "echo \"x\" # AC-1",
        "cat <<EOF",
        "# AC-9",
        "EOF",
        "cat <<-'END'",
        "# AC-9",
        "END",
        "echo $((1 << n)) # AC-1",
        "echo it\\'s # AC-1",
        "echo $'a\\'b # AC-9' # AC-1",
        "cat <<EOF",
        "# AC-9",
        "  EOF",
        "# AC-9 still text",
        "EOF",
        "echo x # AC-1",
        "cat <<-EOF",
        "# AC-9",
        "\tEOF",
        "echo y # AC-1",
    ]),
    "yaml: plain scalars, quoted scalars, block scalars": ("yml", [
        "desc: it's fine # AC-1",
        "b: a#AC-9",
        "c: http://x/#AC-9",
        "d: |",
        "  # AC-9 text",
        "",
        "  more # AC-9",
        "e: 1 # AC-1",
        "f: 'it''s # AC-9'",
        "g: \"a # AC-9\" # AC-1",
        "- >-",
        "  # AC-9",
        "- h # AC-1",
        "i: !!str 'x # AC-9' # AC-1",
        "j: &x \"y # AC-9\" # AC-1",
        "k: &a |",
        "  # AC-9",
        "l: !Sub |",
        "  # AC-9",
        "m: 1 # AC-1",
    ]),
    "toml: multi-line strings": ("toml", [
        "a = \"x # AC-9\" # AC-1",
        "b = '''",
        "# AC-9",
        "'''",
        "c = 'it' # AC-1",
    ]),
    "ruby: heredocs": ("rb", [
        "x = \"a # AC-9\" # AC-1",
        "y = <<~EOS",
        "  # AC-9",
        "EOS",
        "z = 1 # AC-1",
    ]),
    "terraform: three openers and heredocs": ("tf", [
        "// AC-1",
        "/* AC-1 */",
        "# AC-1",
        "a = \"x // AC-9\"",
        "b = <<EOT",
        "# AC-9",
        "EOT",
    ]),
    "powershell: block comments, here-strings": ("ps1", [
        "<# AC-1",
        "AC-1 more #>",
        "# AC-1",
        "$a = \"x # AC-9\"",
        "$b = @\"",
        "# AC-9",
        "\"@",
        "$c = 'it''s' # AC-1",
        "Write-Host a#AC-9",
        "$d = 1;# AC-1",
        "if (# AC-1",
        "& {# AC-1",
    ]),
    "dockerfile: hash comments": ("dockerfile", [
        "# AC-1",
        "RUN echo a#AC-9",
        "RUN echo \"x\" # AC-1",
    ]),
    "perl: `$#` and `s###`": ("pl", [
        "my $n = $#a; # AC-1",
        "s#a#AC-9#;",
    ]),
    "r: hash in strings": ("r", [
        "x <- \"#AC-9\" # AC-1",
    ]),
}


def hits(ext, lines):
    blocks, _ts = cl.comment_blocks("f." + ext, "\n".join(lines) + "\n")
    found = set()
    for block in blocks:
        for number, text in block.lines:
            blocking, _advisory = cl.line_findings(text, None, today=TODAY)
            for code, matched in blocking:
                if code == "C1" and matched == "AC-1":
                    found.add(number)
                if code == "C1" and matched == "AC-9":
                    found.add(-number)  # a text that is no comment was read as one
    return found


class Languages(unittest.TestCase):
    def test_each_language_reads_its_own_comments_and_strings(self):
        for name, (ext, lines) in CASES.items():
            with self.subTest(name):
                expected = {n for n, line in enumerate(lines, 1) if "AC-1" in line}
                self.assertEqual(hits(ext, lines), expected)

    def test_every_language_of_the_table_has_a_case_or_is_a_variant(self):
        covered = {ext for ext, _l in CASES.values()} | {"ts", "tsx", "jsx", "mjs", "cjs", "mts", "cts", "kts", "scala",
                                                       "c", "h", "cc", "hpp", "m", "less", "bash", "zsh", "yaml", "py"}
        self.assertEqual(sorted(set(cl.LANGS) - covered), [])

    def test_html_and_xml_comments(self):
        self.assertEqual(hits("html", ["<!-- AC-1 -->", "<p>AC-9</p>"]), {1})


class Scale(unittest.TestCase):
    def timed(self, ext, text, limit=5.0):
        started = time.perf_counter()
        cl.comment_blocks("f." + ext, text)
        self.assertLess(time.perf_counter() - started, limit)

    def test_yaml_line_with_many_quotes(self):
        self.timed("yml", "a: " + "it's 'x' " * 100000 + "# AC-1\n")

    def test_shell_heredoc_openers_without_a_terminator(self):
        text = "".join(f"x=$((1<<N)) # AC-1 {k}\n" for k in range(20000))
        self.timed("sh", text)
        blocks, _ts = cl.comment_blocks("f.sh", text)
        self.assertEqual(len(blocks), 20000)

    def test_mysql_dump_escapes_with_a_backslash_other_sql_does_not(self):
        mysql = ["CREATE TABLE `t` (a int) ENGINE=InnoDB;", "SELECT 'it\\'s -- AC-9'; -- AC-1"]
        standard = ["SELECT 'C:\\'; -- AC-1", "SELECT 'it' -- AC-1"]
        self.assertEqual(hits("sql", mysql), {2})
        self.assertEqual(hits("sql", standard), {1, 2})


class Sentences(unittest.TestCase):
    def blocking(self, text, today=TODAY):
        return [(code, m) for code, m in cl.line_findings(text, None, today=today)[0]]

    def codes(self, text):
        return sorted({code for code, _m in self.blocking(text)})

    def test_section_sign_after_a_standard_is_no_citation(self):
        for text in ("see RFC 7231 §6.5.4", "ECMA-262 §13.2", "POSIX.1 §4.2", "Art. § 203 StGB", "NIST SP 800-63 §5.1.1"):
            self.assertEqual(self.codes(text), [], text)
        for text in ("the rule of §3", "constitution §2.1", "RFC 7231 §6.5 and §4", "Encoding (spec §3.8): UTF-8 marks", "TLS (OIDC Core §3.1)", "spec.md § Test Assessment"):
            self.assertEqual(self.codes(text), ["C2"], text)

    def test_a_month_in_a_date_is_no_label(self):
        self.assertEqual(self.codes("TO_DATE('31-DEC-2999','DD-MON-YYYY')"), [])
        self.assertEqual(self.codes("Resolves DEC-2999 of the spec"), ["C1"])

    def test_spec_and_task_numbers(self):
        for text in ("OpenAPI spec 3.1", "USB spec 3.2", "the spec 2.0 parser", "spec 10 workers", "wait for task 3 times",
                     "task 404 returns not found", "a task 12 chars long", "tasks 5 seconds apart"):
            self.assertEqual(self.codes(text), [], text)
        for text in ("task 001 adds it", "spec 054", "task 1 runs before task 2", "see task 3.", "tasks 2 and 3", "spec #14"):
            self.assertEqual(self.codes(text), ["C1"], text)

    def test_technology_names_after_a_cue_word_are_no_ids(self):
        for text in ("finding S3 objects", "finding EC2 instances", "finding MD5 collisions", "Decision D3 charts",
                     "plan A4 paper", "finding V8 engine"):
            self.assertEqual(self.codes(text), [], text)
        for text in ("plan B2 for the fallback", "plan K14", "decision Q11", "finding P1", "plan P-15", "plan D-3", "plan K8"):
            self.assertEqual(self.codes(text), ["C1"], text)

    def test_later_work_is_skipped_for_jobs_queues_and_released_features(self):
        for text in ("follow-up task is enqueued on failure", "subsequent tasks in the pipeline are skipped",
                     "a job runs a later task", "will be removed in a later release", "supported in a later release",
                     "shipped in a later change"):
            self.assertEqual(self.codes(text), [], text)
        for text in ("do it in a later task", "later tasks handle it", "follow-up PR for the rest", "the later task of the pair",
                     "in a later release we add retries"[:0] + "move this in a later release"):
            self.assertEqual(self.codes(text), ["C5"], text)

    def test_dates(self):
        for text in ("@since 2020-02-17", "access token expired on 2000-01-01", "expires on 2099-12-31",
                     "until 2026-12-30 only", "valid until 2026-12-22 plus"[:0] + "starts on 2030-01-01"):
            self.assertEqual(self.codes(text), [], text)
        for text in ("verified 2026-09-23", "updated on 2025-05-05", "verified on 2099-12-31", "as of 2026-01-02",
                     "falls on 2026-03-29", "until 2026-12-22", "checked 2020-01-01"):
            self.assertEqual(self.codes(text), ["C3"], text)
        self.assertEqual(self.codes("until 2026-12-30 only"), [])
        self.assertEqual([c for c, _m in self.blocking("until 2026-12-30 only", datetime.date(2027, 1, 5))], ["C3"])


if __name__ == "__main__":
    unittest.main()
