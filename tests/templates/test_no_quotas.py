"""No quotas in the texts of commands, agents, templates and checklists (stdlib unittest; Python 3.9+).

An agent works to satisfy a number: "8 to 20 points" yields eight weak points or hides the twenty-first. So a
text says what belongs and when to stop. A number may stay when it bounds a resource, is a limit of a tool, or
picks a path; each one stands in ALLOWED with its reason. The search knows the usual forms (ranges, "up to N",
"exactly N", a verb before "N items") and the messages of scripts/forge/*.py. It cannot find every wording.

"at least one", "at most one" and references ("steps 3–5", "rules 2–11") are no quotas and are not searched for.

Run: python3 tests/templates/test_no_quotas.py
"""
import ast
import fnmatch
import glob
import os
import re
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

N = r"(?:\d+|one(?= or )|two|three|four|five|six|seven|eight|nine|ten|twelve)"
UNIT = (r"(?:[a-z-]+ ){0,2}?(?:sentences?|lines?|words?|bullets?|paragraphs?|items?|entries|points?|files?|documents?|docs?"
        r"|references?|alternatives?|candidates?|terms?|questions?|options?|statements?|findings?|decisions?|constraints?"
        r"|follow-ups?|examples?|symbols?|splits?|tasks?|tests?|rounds?|minutes?|searches|reads?|layers?|issues?|priorities|takeaways|most important)")
QUOTA = re.compile(
    r"(?<![\w.§-])(?:"
    r"(?:up to|at most|no more than|maximum(?: of)?|max\.?|cap(?:ped)? at|top) ~?(?:about )?%(n)s\b"
    r"|(?:under|within|about|fewer than|over) ~?(?:about )?%(n)s\b(?=[ -]+%(u)s\b)"
    r"|%(n)s ?(?:-|–|—|to|or) ?%(n)s\b(?=[ -]+%(u)s\b)"
    r"|(?:exactly|at least|keep it to|limit(?:ed)? to) %(n)s\b(?=[ -]+%(u)s\b)"
    r"|(?:list|give|name|return|write|add|find|propose|ask|show|pick|extract|suggest|report) (?:the )?%(n)s\b(?=[ -]+%(u)s\b)"
    r")" % {"n": N, "u": UNIT}, re.IGNORECASE)

# reason -> [(file under .claude/, text that holds the number)]
ALLOWED = {
    "bounds the context or the work of a run": [
        ("commands/_autonomous-mode.md", "entire final message, at most 9 lines"),
        ("commands/_context-maintenance.md", "Max ~40 lines"),
        ("commands/_context-maintenance.md", "over 40 lines"),
        ("commands/_context-maintenance.md", "until under 40 lines"),
        ("commands/_context-maintenance.md", "Keep the file under 40 lines"),
        ("commands/frg/evaluate.md", "groups of at most 8"),
        ("commands/frg/finalize.md", "Max ~40 lines"),
        ("commands/frg/specify.md", "Max ~40 lines"),
        ("rules/forge.md", "at most ~40 lines and always overwritten whole"),
        ("commands/_decompose-parts.md", "Read at most 10 files in all"),
        ("commands/_decompose-parts.md", "at most 10 files per path"),
        ("commands/frg/decompose.md", "Read at most 10 files in all"),
        ("commands/_docs-run.md", "written once and whole, at most 40 lines"),
        ("commands/_independent-gate.md", "a range spans at most 300 lines"),
        ("commands/_project-docs.md", "more than about 100 source files"),
        ("commands/_project-docs.md", "under about 150 lines"),
        ("commands/_project-docs.md", "Up to about 400 lines together"),
        ("commands/frg/audit.md", "At most 30 findings, by severity"),
        ("commands/frg/audit.md", "at most about 20). Before a cluster"),
        ("commands/frg/audit.md", "consumers, at most about 40"),
        ("commands/frg/implement.md", "whole up to about 500 lines"),
        ("commands/frg/onboard.md", "a brief of at most 50 lines"),
        ("commands/frg/onboard.md", "up to about 100 source files"),
        ("commands/frg/onboard.md", "Return at most 30 lines"),
        ("commands/frg/refresh-docs.md", "Up to 20 to read"),
        ("commands/frg/refresh-docs.md", "up to 50 changed"),
        ("commands/frg/refresh-docs.md", "1-2 lines each"),  # MEMORY.md is read by most commands
        ("commands/frg/verify.md", "An entry has 1-2 lines"),
        ("commands/frg/research.md", "excludes), at most 5"),
        ("commands/frg/review-pr.md", "its comments name, at most 5"),
        ("commands/frg/review.md", "to fix now, up to six in a run"),  # the rest goes to the next run
    ],
    "agents that run at the same time": [
        ("commands/frg/audit.md", "up to three in parallel"),
        ("commands/frg/audit.md", "up to three `architect` passes in parallel"),
        ("commands/frg/evaluate.md", "up to 4 at the same time"),
        ("commands/frg/onboard.md", "at most 8 at the same time"),
        ("commands/frg/refresh-docs.md", "Run up to 3 in parallel"),
        ("commands/frg/security.md", "Up to 4 agents run at once"),
    ],
    "attempts before a stop": [
        ("commands/_implement-pipeline.md", "self-repair loop (max 3"),
        ("commands/_multi-task-continuation.md", "(max 3 attempts)"),
        ("commands/_test-rules.md", "a repair agent up to three times"),
        ("commands/frg/conduct.md", "a fresh one, at most two"),
    ],
    "the limit of a tool": [
        ("commands/_approval.md", "two to four options (the dialog's limit)"),
        ("commands/_plan-checks.md", "rounds of up to 4 questions"),
        ("commands/_specify-checks.md", "rounds of up to 4 questions"),
        ("commands/frg/decompose.md", "call of at most 4 questions"),
    ],
    "picks a path, no content follows from it": [
        ("commands/_specify-checks.md", "At most 5 source files change"),
        ("commands/_specify-checks.md", "At most two layers change"),
        ("commands/frg/fix.md", "at most 5 files and two layers"),
        ("commands/frg/constitute.md", "If 0-5 source files"),
        ("commands/frg/setup-wizard.md", "If 0-5 source files"),
        ("commands/frg/audit.md", "50–200 files"),
        ("commands/frg/security.md", "50-200 files"),
        ("commands/frg/security.md", "Over 200 files"),
        ("commands/_project-docs.md", "any other area of one or two files"),
        ("commands/frg/decompose.md", "at most 20 acceptance criteria, fewer than 3 parts"),  # the user decides on a split
    ],
    "the measured size of a step, a task or a wave": [
        ("commands/frg/plan.md", "in 1–3 files"),
        ("commands/frg/breakdown.md", "At most 1-3 files"),
        ("commands/frg/breakdown.md", "takes 5-30 minutes"),
        ("commands/frg/breakdown.md", "waves of up to 4 consecutive"),
        ("checklists/breakdown-gate.md", "Waves group up to 4 consecutive"),
        ("templates/constitution.template.md", "touches 1–3 files"),
    ],
    "a view of a list that is reported whole": [
        ("commands/frg/audit.md", "Top 5 (not Top 10)"),
        ("commands/frg/audit.md", "Top 5 Priorities"),
        ("commands/frg/audit.md", "Force-rank the Top 10"),
        ("commands/frg/audit.md", "Take the top 10 (or top 5"),
        ("commands/frg/audit.md", "Top 10 Priorities"),
    ],
    "the form of a comment, which comment_lint.py checks, or of a name": [
        ("commands/_implement-pipeline.md", "1–2 lines (about 6 for a contract or invariant)"),
        ("templates/constitution.template.md", "1–2 lines on an exported"),
        ("templates/constitution.template.md", "up to about 6 lines only for a contract"),
        ("templates/agents/*.template.md", "1–2 lines (up to about 6 for a contract or invariant)"),
        ("templates/agents/code-reviewer.template.md", "1–2 lines (about 6 for a contract or invariant)"),
        ("templates/agents/code-reviewer.template.md", "3–6-line doc comment"),
        ("templates/agents/performance-analyst.template.md", "in one or two lines"),
        ("templates/agents/runtime-debugger.template.md", "in one or two lines"),
        ("commands/frg/decompose.md", "2–4 English words"),
        ("commands/frg/report-bug.md", "2-4 words"),
        ("storage-rules.md", "2-4 words"),
        ("templates/agents/security-reviewer.template.md", "OWASP Top 10"),
    ],
    "a reference": [
        ("commands/_recovery.md", "the phases below up to 5"),
    ],
}

# what scripts may say with a number, with the reason
SCRIPTS = {("spec_lint.py", "two to four"): "the options of one dialog question, a limit of the tool"}

GOES = ("extract 3-7 search terms", "List 2-3 alternatives with facts", "Pick 0-5 candidates by meaning",
        "(up to 10 in the first scan)", "up to 2 documents that", "the 2-4 most important from plan.md",
        "[up to 5 items that", "[3-5 sentences: what", "each section 1–5 lines", "usually 8 to 20 points",
        "Read 10-15 representative source files", "in one or two sentences", "Maximum 2 doc references",
        "List 3 alternatives", "exactly three findings", "at least 8 points", "keep it to two sentences",
        "Return five findings", "3-5 key takeaways", "at least 2 statements for the user",
        "up to five inputs or failures", "[top 3 findings, exploitable", "2 or 3 statements about")
STAYS = ("steps 3–5 below apply", "rules 2–11, pasted verbatim", "At least one test", "append at most ONE generic item",
         "Phases 2–4 run per bug", "STOP 1 or 2", "each criterion, and when to stop")


def texts():
    """Yield (path under .claude/, text without bold marks) for every text Forge ships to agents."""
    base = os.path.join(REPO, ".claude")
    for pattern in ("commands/*.md", "commands/frg/*.md", "checklists/*.md", "templates/*.md", "templates/agents/*.md",
                    "rules/*.md", "storage-rules.md"):
        for path in sorted(glob.glob(os.path.join(base, pattern))):
            if os.path.basename(path) == "release.md":  # this repository only
                continue
            with open(path, encoding="utf-8") as f:
                yield os.path.relpath(path, base), f.read().replace("**", "")


def quotas(text):
    """Return (line number, line, match) for each number that an agent could satisfy."""
    return [(n, line, m) for n, line in enumerate(text.splitlines(), 1) for m in QUOTA.finditer(line)]


class NoQuotasTest(unittest.TestCase):
    def test_every_number_is_allowed_with_a_reason_and_no_entry_is_stale(self):
        entries = [entry for group in ALLOWED.values() for entry in group]
        used, unknown = set(), []
        for path, text in texts():
            own = [e for e in entries if fnmatch.fnmatch(path, e[0])]
            for n, line, m in quotas(text):
                hits = [e for e in own for s in re.finditer(re.escape(e[1]), line)
                        if s.start() < m.end() and m.start() < s.end()]
                used.update(hits)
                if not hits:
                    unknown.append("%s:%d: %s" % (path, n, line[max(0, m.start() - 40):m.end() + 40]))
        self.assertEqual(unknown, [], "say what belongs and when to stop, or add the number to ALLOWED with its reason")
        self.assertEqual([e for e in entries if e not in used], [], "stale entries of ALLOWED")

    def test_no_script_enforces_a_quota(self):
        """What a script prints about an artifact reaches the agent as an order, like a text."""
        for path in sorted(glob.glob(os.path.join(REPO, "scripts", "forge", "*.py"))):
            with open(path, encoding="utf-8") as f:
                tree = ast.parse(f.read())
            for node in ast.walk(tree):
                if isinstance(node, ast.Constant) and isinstance(node.value, str) and "\n" not in node.value:
                    for _n, line, m in quotas(node.value):
                        name = os.path.basename(path)
                        self.assertIn((name, m.group()), SCRIPTS, "%s:%d: %s" % (name, node.lineno, line[:200]))

    def test_the_search_finds_quotas_and_leaves_references(self):
        for text in GOES:
            with self.subTest(text=text):
                self.assertTrue(quotas(text))
        for text in STAYS:
            with self.subTest(text=text):
                self.assertEqual(quotas(text), [])


if __name__ == "__main__":
    unittest.main()
