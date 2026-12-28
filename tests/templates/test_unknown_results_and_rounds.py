"""Rules of 1.80.0 that sit in several files: a write whose result is unknown, what research always looks at, the later
approval rounds, the crash marker before the agent, and no probe that strains the user's machine.

Run: python3 -m unittest discover -s tests/templates -v
"""
import os
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
COMMANDS = os.path.join(REPO, ".claude", "commands")
TEMPLATES = os.path.join(REPO, ".claude", "templates")


def read(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as handle:
        return handle.read()


def section(text, heading):
    """The text under one heading, up to the next heading of any level."""
    return text.split(heading + "\n", 1)[1].split("\n#", 1)[0]


def line(text, start):
    """The one line that starts so."""
    found = [row for row in text.split("\n") if row.strip().startswith(start)]
    assert len(found) == 1, f"{len(found)} lines start with {start!r}"
    return found[0]


class WriteWithAnUnknownResult(unittest.TestCase):
    def test_the_spec_asks_what_the_user_sees(self):
        rule = line(read(COMMANDS, "_specify-checks.md"), "Also what the user sees when a **write's result is unknown**")
        self.assertRegex(rule, r"One question per kind of write .* not per button")
        self.assertRegex(rule, r'only says "error" .* not this case')
        self.assertRegex(rule, r"Recommended: a neutral state .* never a blind rollback")
        self.assertRegex(rule, r"reloads or leaves the page.*Out of Scope line .* names that risk")
        self.assertRegex(line(read(REPO, ".claude", "checklists", "spec-gate.md"), "- **SG-03**"), r"result is unknown .* leaves it open")

    def test_the_plan_decides_the_new_read_and_the_gate_reads_the_rule(self):
        text = read(COMMANDS, "_plan-checks.md")
        self.assertRegex(line(text, "3. **Failure**"), r"result is unknown .* how the state is read again")
        runtime = text.split("## Runtime\n", 1)[1].split("\n## ", 1)[0]  # the part pasted into the architect lens
        rule = line(runtime, "- **A client feature that calls a write**")
        self.assertRegex(rule, r"three answers: .*what the user sees when it fails, or hangs with no time limit; .* which read that is and what starts it")
        self.assertRegex(rule, r"rolls back or sends the write again before that read is a Warning")
        self.assertIn("column or answer for a path", runtime)


class ResearchFacts(unittest.TestCase):
    def test_what_it_searches_has_its_place_in_the_report(self):
        text = read(COMMANDS, "_scout.md")
        search = section(text, "## 2. Search")
        self.assertRegex(line(search, "- **Package checks**, always"), r"by search: its test runner.*CI job.*switched off")
        self.assertRegex(line(search, "- **Page, session, build**, only"), r"gets one line with the reason")
        self.assertRegex(line(search, "- **Facts in the documents**"), r"once the code confirms it")
        self.assertIn("the documents whose facts it uses", line(read(COMMANDS, "_research-report.md"), "**Scoped paths** (S)"))
        self.assertIn("the last three points of the list below also read outside them", search)
        self.assertEqual([row[4:].split("**")[0] for row in search.split("\n") if row.startswith("- **")][-3:],
                         ["Package checks", "Page, session, build", "Facts in the documents"])
        for heading in ("### Package Checks", "### Page, Session, Build"):
            self.assertIn("\n" + heading + "\n", read(COMMANDS, "_research-report.md"))

    def test_the_points_come_before_the_code_and_end_in_the_report(self):
        text = read(COMMANDS, "_scout.md")
        first = section(text, "## 1. The Points of Such Work")
        self.assertRegex(first, r"Before the first command that shows code, write `# Points of such work` into the report file")
        self.assertRegex(first, r"belongs when leaving it out could change .*stop when a further one would change none of these")
        through = section(text, "## 3. Go Through the Points")
        for end in ("Exists", "Differs", "Missing", "Not concerned"):
            line(through, f"- **{end}**")
        self.assertIn("stays open and names both sides", line(through, "- **Differs**"))
        self.assertLess(text.index("## 1. The Points"), text.index("## 2. Search"))
        self.assertIn(".claude/commands/_research-report.md", section(text, "## 4. Report"))
        self.assertIn("\n## Open Points (S)\n", read(COMMANDS, "_research-report.md"))

    def test_a_claim_from_knowledge_is_checked_or_marked(self):
        research = section(read(COMMANDS, "frg", "research.md"), "### Step 2: Research")
        for end in ("- Confirmed: ", "- Refuted: ", "- No source answers"):
            line(research, end)
        self.assertIn("`unverified`", line(research, "- No source answers"))
        self.assertIn("`checked: <link>`; `unverified`", read(COMMANDS, "_research-report.md"))

    def test_an_open_point_decides_nothing_later(self):
        rule = read(COMMANDS, "_specify-checks.md").split("**The report's Open Points.**", 1)[1].split("**Stop by coverage.**", 1)[0]
        for end in ("Asked", "Assumed", "Out of scope", "No line in the spec"):
            line(rule, f"- **{end}**")
        assumed = line(rule, "- **Assumed**")
        self.assertRegex(assumed, r"only the user can know or arrange .* and an `unverified` row are asked")
        self.assertNotIn("is assumed too", rule)
        self.assertIn("`assumed, not asked`", line(read(COMMANDS, "_specify-checks.md"), "**Stop by coverage.**"))
        self.assertIn("its mark `from code, not confirmed`", read(COMMANDS, "_research-report.md"))
        self.assertIn("Open Points settle nothing", read(COMMANDS, "frg", "plan.md"))


class LaterRounds(unittest.TestCase):
    def test_only_what_is_new_is_asked(self):
        text = read(COMMANDS, "_approval.md")
        rule = section(text, "### Later Rounds")
        self.assertRegex(rule, r"changed part is the sentence or table cell .* never the whole criterion")
        self.assertRegex(line(rule, "- **The kinds of section 1**"), r"without its statements.*comes again only when.*An open Critical always comes back")
        self.assertIn("No item left: write `No items.` into the file and approve", rule)
        self.assertRegex(line(text, "- **When every item is answered or dropped**"), r"an open Critical the user has not accepted is not approved")
        self.assertRegex(line(rule, "- **An applied answer**"), r"only when it can be read two ways, or contradicts")
        self.assertRegex(line(rule, "- **A fix that no review has covered**"), r"is no item")
        self.assertIn("`--later-round`", section(text, "## 2. The Reader's Version"))
        self.assertIn("the fixes no review has covered", line(read(COMMANDS, "_independent-gate.md"), "- When the user's change requests"))

    def test_every_addition_is_compared_and_gets_a_source(self):
        text = read(COMMANDS, "_approval.md")
        rule = section(text, "### What Was Added")
        self.assertIn("In every round", rule)
        self.assertRegex(line(rule, "1. **Compare**"), r"git diff --no-index .*`<dir>/gates/<a>\.asked\.md`.*ls -tr <dir>/gates/spec\.reviewed-.*earlier additions were not checked")
        self.assertRegex(line(rule, "2. **Find the additions**"), r"security rule .*name the user's words that say it.*recommendation is not the user's words")
        self.assertIn("cp <dir>/<a>.md <dir>/gates/<a>.asked.md", section(text, "## 4. The Answers Are the Approval"))
        self.assertNotIn(".asked.md", section(text, "## 2. The Reader's Version"))  # copied before the answers, it hides an interrupted round
        self.assertRegex(rule, r"unanswered items .* is asked again from its items file while the artifact is the one they were written for.*are rebuilt")

    def test_a_round_is_answered_whole_before_anything_changes(self):
        text = read(COMMANDS, "_approval.md")
        self.assertRegex(line(text, "Change nothing in the artifact"), r"before the round's last answer.*drops that item")
        self.assertIn("After the round's last answer apply them all", line(text, "- **A change request**"))

    def test_a_fix_that_changes_what_the_user_approved_is_asked_and_the_rest_is_named(self):
        text = read(COMMANDS, "_approval.md")
        rule = line(text, "3. **Ask or name**")
        self.assertRegex(rule, r"only when it contradicts or changes what the user answered or confirmed, or when `_task-forming\.md` section 1 asks it\. Everything else is \*\*named\*\*")
        self.assertRegex(line(text, "- **Chosen without asking you**"), r"`assumed, not asked`.*one numbered list.*what the user would notice.*change any of them by its number, and need not answer")
        self.assertRegex(line(text, "- **When every item is answered or dropped**"), r"The message that reports the approval carries the list .* whole, .*alternatives.*no reply is awaited.*change request.*`\*\*Status\*\*: Rejected` in `tasks/README\.md`.*with a task started, change nothing, stop")
        self.assertIn("`Rejected`: STOP", read(COMMANDS, "frg", "implement.md"))
        self.assertRegex(line(text, "- **Nothing more**"), r"no behaviour, order or limit that the artifact does not state")
        self.assertRegex(line(text, "- **Chosen without asking**"), r"under `Taken without asking:`.*copies it whole into one message, at the end of the turn")
        self.assertRegex(line(read(COMMANDS, "frg", "conduct.md"), "3. Accept its result block."), r"`Taken without asking:` list \(show it whole\)")


class CrashMarker(unittest.TestCase):
    def test_it_is_there_before_the_agent(self):
        rule = line(read(COMMANDS, "_implement-pipeline.md"), "3. Write `.claude/wip.md`")
        self.assertRegex(rule, r"read it back\. Only in a later response launch the agent")
        self.assertRegex(rule, r'Refused, or not there: `_recovery\.md` → "No Marker"')
        way = read(COMMANDS, "_recovery.md").split("## No Marker\n", 1)[1].split("\n## ", 1)[0]
        self.assertRegex(line(way, "- **implement**"), r"stop before the agent is launched.*`blocked \(permission denied: ")
        self.assertRegex(line(way, "- **fix**"), r"go on.*at the end of the turn that launches the agent.*closing report.*cannot be resumed after a crash.*checkpoint commit.*Skip the squash.*nothing squashes them later")
        self.assertRegex(line(way, "- **fix**"), r"wrapper mode stop, as above, when `python3 scripts/forge/wip-commits\.py clean` lists a file")
        self.assertIn('Exception: `_recovery.md` → "No Marker"', line(read(COMMANDS, "_autonomous-mode.md"), "- **Permission denied**"))


class UsersMachine(unittest.TestCase):
    def test_every_agent_reads_the_limit_and_the_security_reviewer_is_told(self):
        rule = line(read(REPO, ".claude", "rules", "forge.md"), "7. **Never strain the user's machine**")
        self.assertRegex(rule, r"no random fuzzing, load test or stress test unless the user asked.*one after another.*time limit.*memory passes 2 GB")
        self.assertRegex(line(read(TEMPLATES, "agents", "security-reviewer.template.md"), "8. "), r"Never 7; a fuzz or load test is a proposal")


class LimitsAreVisibleAndOneFixScope(unittest.TestCase):
    def test_fix_asks_about_reach_everywhere_in_the_same_terms(self):
        fix = read(COMMANDS, "frg", "fix.md")
        self.assertRegex(fix, r"- The bug has one cause .*in however many files\n- Its repair needs no design or architecture decision, changes no "
                              r"contract others use, stored data or permission, and stays in the module of the cause")
        self.assertRegex(fix, r"point `fix-scope`\): a contract, stored data, a permission or another module: return `blocked \(user gate fix-scope\)`")
        self.assertNotIn("Multiple components", fix)
        self.assertNotIn("counted per finding", read(COMMANDS, "_fix-findings.md"))
        self.assertIn("`user gate fix-scope`: attended, ask; autonomous, `ask`", read(COMMANDS, "_fix-findings.md"))

    def test_what_an_audit_leaves_out_is_in_the_report(self):
        audit = read(COMMANDS, "frg", "audit.md")
        self.assertIn("# Finding count: N\n# Left out: N\n", audit)
        self.assertEqual(audit.count("t most 30 findings, by severity, then confidence") + audit.count("At most 30 findings**, by severity, then confidence"), 2)
        self.assertNotIn("lowest-confidence", audit)
        self.assertRegex(audit, r"## Not Audited\n- Left out by a limit .*`# Left out:`.*clusters not reviewed; concepts not examined")

    def test_security_bounds_the_related_files_and_names_the_rest(self):
        security = read(COMMANDS, "frg", "security.md")
        self.assertRegex(security, r"The callers that bring outside input .*More than 20: choose as for a directory; the rest go under \"Not Checked\"")
        self.assertIn("name those you did not read", security)

    def test_only_the_guards_message_pauses_a_run_for_the_context(self):
        conduct = read(COMMANDS, "frg", "conduct.md").split("## Context Limit")[1].split("\n## ")[0]
        self.assertIn("Do what a `CONTEXT GUARD` message says; without one, neither stop nor ask the user to compact or clear", conduct)
        self.assertIn("`--report`; from a `phase boundary` it names on: \"Stop\"", conduct)
        self.assertIn("names a `phase boundary` it has reached", read(COMMANDS, "_autonomous-mode.md"))
        batch = read(COMMANDS, "_multi-task-continuation.md").split("**Context health**")[1].split("**Loop back**")[0]
        self.assertIn("never pause for the context", batch)
        self.assertLess(batch.index("Only the context guard hook"), batch.index("pause execution"))

    def test_a_batch_goes_on_from_its_files_after_a_compaction(self):
        state = read(COMMANDS, "_context-maintenance.md")
        self.assertIn("- Run: /frg:implement [the batch's argument as given", state)
        self.assertIn("the task just completed joins that line", state)
        load = read(COMMANDS, "frg", "implement.md").split("### 1.2: Load Context")[1]
        self.assertLess(load.index("**A batch**: write its line `- Run: /frg:implement"), load.index("3. Read the task index"))
        with open(os.path.join(COMMANDS, "..", "rules", "forge.md"), encoding="utf-8") as handle:
            after = handle.read().split("### After a Compaction")[1].split("\n### ")[0]
        self.assertIn("`.claude/session-state.md`, whose **Run** line is the run's argument", after)
        self.assertIn("its ledger, `.claude/delivery-status.md`", after)


if __name__ == "__main__":
    unittest.main()
