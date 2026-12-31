"""The light path: the sentences on which safety and the flow rest (stdlib unittest; Python 3.9+).

Run: python3 tests/templates/test_light.py
"""
import glob
import importlib.util
import os
import re
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
COMMANDS = os.path.join(REPO, ".claude", "commands")


def read(*parts):
    with open(os.path.join(REPO, *parts), encoding="utf-8") as handle:
        return handle.read()


def section(text, title):
    return text.split(f"\n## {title}\n", 1)[1].split("\n## ", 1)[0]


LIGHT = read(".claude", "commands", "frg", "light.md")
PLAN = read(".claude", "commands", "_light-plan.md")
DOOR = read(".claude", "commands", "_door.md")
CLOSE = read(".claude", "commands", "_light-close.md")
FORMING = read(".claude", "commands", "_task-forming.md")
SCOUT = read(".claude", "commands", "_scout.md")


def row(state):
    """The next step of one state in the door's table."""
    return next(line for line in DOOR.splitlines() if line.startswith(f"| {state} |")).split("|")[3]


class TheCommand(unittest.TestCase):
    def test_it_comes_back_whole_after_a_compaction_and_the_session_may_start_it(self):
        """The first 5,000 tokens of an invoked command return (code.claude.com/docs/en/skills, "Skill content lifecycle")."""
        self.assertLessEqual(len(LIGHT.encode()), 12886)
        self.assertNotIn("disable-model-invocation", LIGHT.split("---", 2)[1])

    def test_no_code_before_the_yes(self):
        plan, build = section(LIGHT, "Step 3: Plan"), section(LIGHT, "Step 4: Build")
        self.assertIn("**HARD GATE**: no code before the user's yes", plan)
        self.assertIn("every assumption as a numbered list", plan)
        self.assertRegex(plan, r"Yes: \*\*Status\*\* `Approved by user \(<date>\)`, commit\. No: \*\*Status\*\* `Declined")
        self.assertRegex(build, r"^\nFor each step of the plan, one after the other; \*\*Status\*\* is `Approved by user`:\n")
        self.assertIn("findings you rejected, with the reason; a check that did not happen", plan)
        self.assertIn("what stays as it is today although the request touches it", plan)
        self.assertRegex(plan, r"A criterion, a limit, who has access or what is stored changes after the readers' check, whoever changed it: the two readers check that part .*none is needed for a change of looks alone.* Every change is shown again before a yes counts")

    def test_a_request_changed_after_the_yes_needs_a_yes_to_the_difference(self):
        rule = next(line for line in LIGHT.splitlines() if "**The user changes the request**" in line)
        self.assertRegex(rule, r"the order of Step 3\.6.*the next yes draws new borders\. The two readers check it as Step 3\.6 says; no code before the yes to the difference")

    def test_the_rules_are_read_before_code_in_every_session_and_step(self):
        """What must hold while building stands once, in the plan page; the start, a new session and a compaction pass there."""
        said = next(line for line in PLAN.splitlines() if line.startswith("**Before code**"))
        self.assertRegex(said, r"in every session, after every compaction and at every step: `python3 scripts/forge/light-step\.py rules specs/<directory> <step>`, then read the file it names to its end")
        going_on = next(line for line in LIGHT.splitlines() if line.startswith("- **Going on**"))
        self.assertRegex(going_on, r"do what its \*\*Before code\*\* line says before anything else")
        self.assertRegex(section(LIGHT, "Step 3: Plan"), r"^\n1\. Write \*\*Files\*\*, by steps, and do what the \*\*Before code\*\* line says")

    def test_each_step_ends_checked_inside_its_borders_and_committed(self):
        build = section(LIGHT, "Step 4: Build")
        self.assertRegex(build, r"(?s)^\nFor each step of the plan.*\n1\. Do what \*\*Before code\*\* says, with the number of the step.*\n4\. \*\*The borders\*\*: `python3 scripts/forge/light-step\.py check .*\n5\. Commit")
        self.assertRegex(build, r"changes behaviour that nobody agreed to: ask, or take it back")
        self.assertIn("\n### Step 1: ", PLAN)

    def test_the_page_never_asks_the_user_for_a_compaction(self):
        self.assertIn("ever ask for a compaction or a new session", section(LIGHT, "What Holds to the End"))
        self.assertNotIn("/compact", LIGHT + PLAN + CLOSE)

    def test_the_one_stop_for_a_full_context_is_named(self):
        rule = next(line for line in LIGHT.splitlines() if line.startswith("- **The context fills up**"))
        self.assertRegex(rule, r"automatic compaction is switched off; then the guard's stop holds")

    def test_each_part_of_the_source_repository_steps_is_read_at_its_step(self):
        """The rules file holds only what building needs."""
        rule = next(line for line in LIGHT.splitlines() if line.startswith("- **Commits**"))
        named = re.findall(r'"([^"]+)"', rule.split("_source-repo.md` →", 1)[1]) + re.findall(r'_source-repo\.md` → "([^"]+)"', CLOSE)
        self.assertLessEqual({"Source Root", "Clean Start", "WIP Commit", "Isolation", "Squash", "Push"}, set(named))
        steps = read(".claude", "commands", "_source-repo.md")
        self.assertEqual([title for title in named if f"\n## {title}\n" not in steps], [])

    def test_the_users_own_work_stays_out(self):
        rule = next(line for line in LIGHT.splitlines() if line.startswith("- **Commits**"))
        self.assertRegex(rule, r"never `git add -A`: `git commit -m \"[^\"]+\" -- <your files>`")
        self.assertIn("Something is staged", section(LIGHT, "Step 1: Look"))
        self.assertIn("`.claude/wip.md`", section(LIGHT, "Step 1: Look"))
        self.assertIn("\n**Not mine**: ", PLAN)

    def test_each_write_is_taken_through_its_bad_cases(self):
        for text in (section(FORMING, "2. The Questions"), section(PLAN, "The Check")):
            for case in ("answer is lost after the other side did the work", "it runs twice", "two run at once", "it is interrupted or it never ends"):
                self.assertIn(case, text)

    def test_the_rule_documents_need_a_yes_of_their_own(self):
        rule = next(line for line in LIGHT.splitlines() if line.startswith("- **`constitution.md`, `CLAUDE.md`"))
        self.assertRegex(rule, r"only after the user's yes to the exact new words.*approval of the plan is not that yes")

    def test_the_scout_reads_the_code_before_anything_is_asked(self):
        look = section(LIGHT, "Step 1: Look")
        self.assertRegex(look, r"The scout reads the code, not you, and no read-only codebase searches by the built-in `Explore`.*[Ll]aunch `scout` \(not installed or the project's own: `general-purpose`\)")
        self.assertRegex(look, r"read yourself only the files that the decision hangs on")
        self.assertLess(look.index("write the plan file down to Ticket"), look.index("launch `scout`"))
        form = read(".claude", "commands", "_research-report.md")
        for heading in ("### Existing Code", "### Definitions and Copies", "### Missing", "### Must Change", "### From Outside", "## Open Points (S)"):
            self.assertIn(f"\n{heading}\n", form)
        self.assertIn("No proposal and no class of size", SCOUT)

    def test_one_scout_and_one_report_serve_light_and_research(self):
        research = read(".claude", "commands", "frg", "research.md")
        for text in (LIGHT, research):
            self.assertIn("Read `.claude/commands/_scout.md` in full and do it.", text)
            self.assertRegex(text, r"(`research-report\.md` there that covers the request and is not stale|A report is there already.*covers this request, and nothing it looked at has changed)")
        self.assertIn("You search the code no more: a gap goes back to the scout", research)
        self.assertIn("by `.claude/commands/_research-report.md`: the parts it marks as yours", SCOUT)

    def test_the_scout_keeps_every_duty_that_found_defects(self):
        for duty in ("**What is missing**, and what would have to know it", "**Registered definitions**", "**Near duplicates**", "**Repeated blocks**", "**Package checks**, always"):
            self.assertIn(f"\n- {duty}", SCOUT)
        self.assertRegex(SCOUT, r"Read what `constitution\.md` rules for this area")
        self.assertRegex(section(SCOUT, "4. Report"), r"also when a general instruction tells you to write no report files.*A refused write: give the whole report as your answer")
        self.assertRegex(read(".claude", "commands", "frg", "research.md"), r"\*\*Constitution check\*\*: the report's Constitution Constraints names")

    def test_the_scout_is_forges_changes_nothing_and_runs_on_the_sessions_model(self):
        _, head, body = read(".claude", "agents", "scout.md").split("---\n", 2)
        self.assertRegex(head, r"^# Forge-owned: update\.sh replaces this file\nname: scout\n")
        self.assertRegex(head, r"(?m)^model: inherit$")
        self.assertRegex(head, r"(?m)^disallowedTools: Edit, NotebookEdit, Agent$")
        self.assertNotIn("effort:", head)
        self.assertIn("no solution, no way of working, no estimate of size", body)

    def test_the_user_sees_the_reach_and_one_recommended_way_first(self):
        asking, way = section(FORMING, "2. The Questions"), section(FORMING, "3. The Retelling and the Way")
        self.assertRegex(asking, r"The first question also shows what was found so far: what is missing, what changes in how many places, what depends on it, what stays")
        self.assertRegex(way, r"(?s)\*\*The task\*\* in one paragraph, no list.*\*\*What was left to us\*\*, the costly points first.*only those that somebody would plausibly want otherwise\. The rest is recorded as not shown.*\*\*The reach\*\*, corrected by the answers.*what was found so far.*\*\*ONE recommended way\*\* by `_door\.md` → \"The Scale\", with the class and the reason")
        self.assertLess(FORMING.index("## 2. The Questions"), FORMING.index("**ONE recommended way**"))
        self.assertRegex(way, r"One message, one answer")
        self.assertRegex(asking, r"First how far the task goes: which places and parts belong to it, what comes first")
        self.assertRegex(asking, r"An answer brings in an area that nobody has read: the scout reads it alone, only when the way or a costly question depends on it; otherwise mark it `check in the plan`")
        self.assertRegex(way, r"The user takes another than you recommend: ask why")
        self.assertIn("\n**Way**: <", PLAN)
        self.assertRegex(section(CLOSE, "1. Close"), r"`### Key decisions`: first the user's reason when \*\*Way\*\* says that the user took another way than the recommended one")

    def test_the_scale_stands_in_one_place(self):
        scale = DOOR.split("\n## 4. The Scale\n")[1]
        for row_text in ("| small | up to 5 | light |", "| middle | up to 25 | light |", "| large | up to 60 | light |", "| very large | more | the foundation exists: the full path; it is missing: divide"):
            self.assertIn(row_text, scale)
        self.assertRegex(scale, r"\| Class \| Changed in the end \| Way \|(?s:.*)\*\*The files a scout names\*\* are a lower number, not in the table: from 30 named on the task is very large.*A plan's files count as changed")
        for text in (FORMING, PLAN, read(".claude", "commands", "frg", "decompose.md"), read(".claude", "commands", "frg", "evaluate.md"), read(".claude", "commands", "_research-report.md")):
            self.assertRegex(text, r"_door\.md` → \"The Scale\"")
            self.assertNotRegex(text, r"up to (5|25|60)\b")
        self.assertIn("the files the scout named beside the product files changed in the end", CLOSE)

    def test_very_large_work_shows_both_ways_whatever_is_recommended(self):
        self.assertRegex(section(FORMING, "3. The Retelling and the Way"), r"\*\*Very large\*\*: name the missing parts and what builds on each, and set the full path and dividing side by side")
        self.assertRegex(DOOR, r"\*\*A foundation is missing\*\* when the code has it in no form.*most of the rest of the request builds on it; it comes first\. A part usable alone, for which the rest need not wait, is none")

    def test_the_plan_is_measured_against_the_way_twice(self):
        self.assertRegex(section(LIGHT, "Step 3: Plan"), r"The plan's files make another class of it than \*\*Way\*\* says, with another way: `_task-forming\.md` section 3 again")
        self.assertRegex(section(PLAN, "The Check"), r"\*\*Way\*\* fits the files the plan now names, by `_door\.md`")

    def test_nobody_asks_the_questions_about_size(self):
        for path in glob.glob(os.path.join(COMMANDS, "**", "*.md"), recursive=True) + [os.path.join(REPO, ".claude", "storage-rules.md")]:
            self.assertNotRegex(read(path), r'"The Size"|[Oo]ffer to divide|size questions', os.path.basename(path))

    def test_two_readers_check_the_plan_and_both_are_asked_what_no_run_shows(self):
        self.assertRegex(section(LIGHT, "Step 3: Plan"), r"Launch `spec-reviewer` .* and `security-reviewer` in one message")
        check = section(PLAN, "The Check")
        self.assertRegex(check, r"(?m)^8\. After delivery, does the correct result depend on something that no run in this working copy can show\?")
        self.assertIn("The `security-reviewer` answers 8 and 9 first", check)

    def test_the_final_review_is_whole_and_changes_after_it_are_checked(self):
        review = section(LIGHT, "Step 5: The Final Review")
        self.assertRegex(review, r"Read `\.claude/commands/_final-review\.md` and run it whole.*for every task, also a small one")
        after = review.split("**After every change from here on**", 1)[1]
        always, once = after.split("**Once, when all repairs are in**", 1)
        for sign in ("as often as there is one", "in the running application", "each write and each wait that it touches"):
            self.assertIn(sign, always)
        self.assertIn("run the final review once more", once)
        self.assertIn("Each finding but Info, Low and Suggestion gets its line under Findings, with its id and its outcome", review)

    def test_the_report_leaves_nothing_out(self):
        self.assertIn("Read `.claude/commands/_light-close.md` and do it to its end", section(LIGHT, "Step 6: Close and Report"))
        report = section(CLOSE, "2. Report")
        for sign in ("every finding of the final review and what became of it", "every departure", "**Not checked**", "not from memory"):
            self.assertIn(sign, report)

    def test_the_border_is_the_approved_plan(self):
        self.assertRegex(section(LIGHT, "Step 4: Build"), r"those of the approved plan\. A file outside is needed for the agreed behaviour: name it under Departures, with the reason")
        self.assertRegex(PLAN, r"compares the change with this list as it was approved: each file by its whole path, none in words")
        self.assertRegex(section(CLOSE, "2. Report"), r"every file added since the approval, by the script's lines")

    def test_a_repair_that_another_check_forbids_is_the_users_to_decide(self):
        self.assertRegex(section(LIGHT, "Step 5: The Final Review"), r"Another check forbids the repair: find one that satisfies both\. None: it stays open and is the user's to decide, with both checks named")

    def test_what_stops_the_changed_action_has_its_place_from_the_scout_to_the_retelling(self):
        self.assertIn("\n### What Stops It\n", read(".claude", "commands", "_research-report.md"))
        self.assertIn("\n- **What stops it**: ", SCOUT)
        self.assertRegex(section(SCOUT, "3. Go Through the Points"), r"What stops the changed action, and the request does not say whether it goes on, is always an Open Point")
        self.assertRegex(section(FORMING, "3. The Retelling and the Way"), r"\*\*Numbered lines\*\*\. First what stops the changed action today \(What Stops It, else look it up\), and what still will; nothing: half a sentence in the task")
        self.assertRegex(section(PLAN, "The Check"), r"each line of its What Stops It is settled in Task or Answers")

    def test_the_pull_request_is_asked_and_the_review_after_it_follows_the_settings(self):
        hand_over = section(CLOSE, "3. Hand Over")
        self.assertRegex(hand_over, r"ask whether to push the branch and open the pull request, whatever `PR_APPROVAL` says")
        self.assertRegex(hand_over, r"by the same keys .*`\.claude/commands/_review-after-pr\.md`, with its \"On the Light Path\"")
        self.assertIn("\n## On the Light Path\n", read(".claude", "commands", "_review-after-pr.md"))

    def test_the_end_is_committed_before_the_squash(self):
        close = section(CLOSE, "1. Close")
        self.assertRegex(close, r"(?s)light-step\.py check .*### Checks not run.*\*\*Status\*\* `Complete`.*a change spec that this task built.*Commit both.*wip-commits\.py squash workspace")

    def test_the_summary_has_the_headings_of_the_full_path(self):
        """Later work and the pull request read them; the close names them itself, so that nothing has to be opened for it."""
        form = read(".claude", "commands", "frg", "finalize.md").split("## PHASE 1.4", 1)[1].split("## PHASE 1.5", 1)[0]
        headings = re.findall(r"(?m)^   (### .+)$", form)
        self.assertGreaterEqual(len(headings), 9)
        self.assertEqual([h for h in headings if f"`{h}`" not in section(CLOSE, "1. Close")], [])

    def test_the_state_stands_in_the_file(self):
        rules = section(LIGHT, "What Holds to the End")
        self.assertRegex(rules, r"\*\*Next\*\* line names the step to do")
        self.assertRegex(rules, r"\*\*Going on\*\*, in a new session or after a compaction: read the plan file")

    def test_the_plan_holds_every_heading_the_final_review_reads(self):
        table = read(".claude", "commands", "_final-review.md").split("## How the Phases Run")[0]
        asked = set(re.findall(r"`## ([^`]+)`", table))
        self.assertGreaterEqual(len(asked), 6)
        self.assertEqual({h for h in asked if f"\n## {h}\n" not in PLAN}, set())
        self.assertIn("**Base**: ", PLAN)

    def test_a_reviewer_gets_the_rules_for_the_files_of_the_plan(self):
        spec = importlib.util.spec_from_file_location("rules_for", os.path.join(REPO, "scripts", "forge", "rules-for.py"))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as root:
            os.makedirs(os.path.join(root, "specs", "001-a"))
            with open(os.path.join(root, "specs", "001-a", "light-plan.md"), "w", encoding="utf-8") as handle:
                handle.write("# a\n\n## Files\n- src/db/orders.ts (new) \u2014 x\n")
            self.assertEqual(module.spec_files("The plan: specs/001-a/light-plan.md.", root), ["src/db/orders.ts"])


class FormingTheTask(unittest.TestCase):
    """The sentences whose loss leads to wrong work: who decides, the stops, and what one command leaves to the next."""

    def command(self, name):
        return read(".claude", "commands", *name.split("/"))

    def test_what_is_asked_stands_once_and_the_others_point_to_it(self):
        rule = section(FORMING, "1. Who Decides What")
        self.assertRegex(rule, r"\*\*Asked\*\*, never assumed, .*what the work is for, for whom, when it counts as done, what is left out, what is given up for what; and what is costly to get wrong: data lost, doubled or given another meaning, money, a contract, a new dependency, behaviour that stops somebody, and \*\*who may see, edit or start something\*\*, also when the code has a rule for its like")
        self.assertRegex(rule, r"\*\*Shown\*\*, not asked: .*as a numbered line")
        self.assertRegex(rule, r"Later steps too: an asked point stops the work with its question")
        for name in ("frg/light.md", "_light-plan.md", "_approval.md", "_specify-checks.md", "_plan-checks.md"):
            self.assertRegex(self.command(name), r"`(\.claude/commands/)?_task-forming\.md` section 1", name)

    def test_the_task_is_confirmed_before_anything_is_built_on_it(self):
        self.assertIn("Nothing is planned, specified or divided before the task is confirmed", FORMING)
        self.assertRegex(section(FORMING, "3. The Retelling and the Way"), r"\*\*No stop of its own\*\*: nothing had to be asked, or only what the approved ticket holds, and the way is light.*that yes confirms it")
        self.assertRegex(section(DOOR, "1. What Is There Already"), r"\*\*Before the full path or a division, the task is confirmed\*\*.*Otherwise form it here.*commit what is changed in the directory and take the recorded \*\*Way\*\*")
        self.assertRegex(section(LIGHT, "Step 2: Form the Task"), r"(?s)Do `_task-forming\.md` to its end.*The way is not light: commit the files, then go there")
        self.assertRegex(self.command("frg/research.md"), r"The Request block says `confirmed by the user`: go on\. Otherwise do `\.claude/commands/_task-forming\.md`")

    def test_an_answer_is_read_for_what_it_says_and_written_down_at_once(self):
        asking = section(FORMING, "2. The Questions")
        self.assertRegex(asking, r"\"I do not know\": record who decides.*What else depends on the answer is not built before that")
        self.assertRegex(asking, r"\"Do as you think\" answers that one question.*Of the rest only what is costly is still asked.*Purpose and \"done\" are asked once more")
        self.assertRegex(asking, r"First how far the task goes.*Offer a part usable alone, for which the rest need not wait, as a task of its own\..*ask whether it belongs here before how to close it.*what must be true before it goes live")
        self.assertRegex(asking, r"(?s)An option holds one decision.*After two bare agreements: one open question without a recommendation")
        self.assertRegex(asking, r"ask nothing until it has reported.*end your turn until it comes")
        self.assertRegex(section(FORMING, "4. The Record"), r"\*\*When it comes\*\*, each question with its options and each answer; then the retelling.*Quotations, whatever language the project's files are in: copied as the user saw them, never translated or shortened")

    def test_an_unclear_line_goes_back_to_its_owner_before_the_plan(self):
        """Measured: with an unclear ticket the scope differed from run to run, also after an answer in the session."""
        asking = section(FORMING, "2. The Questions")
        rule = asking.split("**An unclear line**", 1)[1].split("**The order.**", 1)[0]
        self.assertRegex(section(FORMING, "1. Who Decides What"), r"\*\*Asked\*\*[^\n]*an unclear line \(section 2\)")
        self.assertRegex(rule, r"in two ways that differ in the kinds, places or layers covered, or nobody can say how it is seen to be done")
        self.assertRegex(rule, r"the lines? of the request that it does not meet.*what becomes of the rest")
        self.assertRegex(rule, r"None is recommended.*\"Do as you think\" does not answer it")
        self.assertRegex(rule, r"No reading adds what no line asks for")
        self.assertRegex(rule, r"cannot decide it.*ready to send.*stop before the plan")
        self.assertRegex(rule, r"The issue in the tracker changes only on a yes of its own")
        self.assertRegex(rule, r"under Answers of the light plan.*under `## Questions` of the report.*[Ww]ho gets the answer.*takes the question out")
        self.assertRegex(asking, r"\"I do not know\": record who decides; an unclear line stops there")
        self.assertRegex(LIGHT, r'\(section 2\) and commit it')
        self.assertRegex(LIGHT, r"without the \*\*Request\*\* line")  # judged after the scout only
        self.assertRegex(LIGHT, r"\*\*A change of what `ticket.md` says\*\*, from Step 3 on, goes there first and is approved anew")
        for name in ("_independent-gate.md", "_intent-check.md", "frg/specify.md"):
            with open(os.path.join(REPO, ".claude", "commands", name), encoding="utf-8") as handle:
                self.assertIn("`ticket.md`", handle.read(), name)
        # three plans from one approved ticket differed where a line said "described once" and not what the description holds
        self.assertRegex(rule, r"makes something one, shared or the same without saying what of it is an unclear line too")
        self.assertRegex(rule, r"the request's own words quoted again settle nothing")
        # two of three live runs marked a scope option as recommended while two rules spoke of that question
        self.assertRegex(rule, r"How far the task goes is one whenever the request does not settle it")
        self.assertRegex(rule, r"\*\*None is recommended\*\*, neither by a mark on an option nor in words, also in the message of a stop")
        self.assertRegex(asking, r"the recommended one first \(an unclear line has none\)")
        self.assertRegex(asking, r"First how far the task goes: [^\n]*not settled by the request, it is an unclear line")
        self.assertRegex(asking, r"\"Do as you think\" answers that one question, never an unclear line")
        self.assertRegex(section(FORMING, "5. When the Work Is Taken Up Again"), r"unclear line still open is asked first: without its answer nothing goes on")
        self.assertRegex(self.command("frg/research.md"), r"After a stop at an unclear line name no next command")
        self.assertRegex(section(LIGHT, "What Holds to the End"), r"Nothing answered under Answers is asked again")
        self.assertRegex(section(FORMING, "6. Nobody Is There to Answer"), r"An asked point, an unclear line too, stays open: .*`blocked \(user gate task\)`")
        self.assertRegex(section(LIGHT, "Step 2: Form the Task"), r"Nobody here can decide it: .*\*\*Next\*\*.*stop")

    def test_the_request_is_judged_in_writing_before_anything_is_asked(self):
        """Three live runs asked the question and then went on without the ticket: a rule in a partial did not reach the step."""
        form = section(LIGHT, "Step 2: Form the Task")
        self.assertRegex(form, r"\n1\. Before anything is asked, write the \*\*Request\*\* line")
        self.assertRegex(form, r"Clear: say nothing of it")
        for text in (PLAN, FORMING):
            self.assertRegex(text, r"\*\*Request\*\*: <?clear — <")
            self.assertRegex(text, r"unclear — <the line, quoted>")
        self.assertIn("\n**Request**: ", self.command("_research-report.md"))

    def test_an_answer_becomes_an_approved_ticket_before_the_task_is_told_back(self):
        form = section(LIGHT, "Step 2: Form the Task")
        call = "python3 scripts/forge/decomposition.py ticket specs/<directory>/ticket.md"
        self.assertRegex(form, r"\n2\. Unclear: .*" + re.escape(call) + r".*only `ok` ends this, an answer alone does not")
        self.assertLess(form.index(call), form.index("the retelling"))
        rule = section(FORMING, "2. The Questions").split("**An unclear line**", 1)[1].split("**The order.**", 1)[0]
        self.assertRegex(rule, r"After each answer the same test again: a result whose places are not all settled is still unclear")
        self.assertRegex(rule, r"`ticket\.md` .*by `_ticket-form\.md`.*empty state.*one in a message.*ticket <file> --for owner`.*a message of its own.*full text and the scope table.*\*\*approve\*\* or \*\*change\*\*, none recommended.*approve <file> 1`")
        self.assertRegex(rule, r"The criteria come from it and go no further")
        self.assertRegex(rule, r"changed later is approved again")

    def test_the_ticket_of_a_request_has_its_form_in_one_place(self):
        form = section(self.command("_ticket-form.md"), "The Ticket of a Request")
        self.assertIn("### 1. Ticket: <title>", form)
        self.assertIn("| Outcome | Place | State | Proof or answer |", form)
        self.assertRegex(form, r"[Nn]othing else stands in the file")
        self.assertRegex(form, r"a row for each result and each place")
        self.assertNotIn("approved lines", PLAN + FORMING + self.command("_research-report.md"))

    def test_the_plan_does_not_start_while_the_script_refuses(self):
        self.assertRegex(section(LIGHT, "Step 3: Plan"), r"^\n1\. Write \*\*Files\*\*[^\n]*refuses while the request is not settled: back to Step 2")

    def test_who_checks_and_who_builds_on_the_request_reads_its_ticket(self):
        self.assertRegex(section(PLAN, "The Check"), r"Ticket, Task and Answers, `ticket\.md` when it is there")
        asked = next(line for line in self.command("_final-review.md").splitlines() if line.startswith("| `<ASKED>` |"))
        self.assertEqual(asked.count("`ticket.md`"), 2)
        self.assertIn("`ticket.md`", next(line for line in self.command("_intent-check.md").splitlines() if line.startswith("- **The light path**")))
        self.assertIn("    ticket.md ", read(".claude", "storage-rules.md"))

    def test_the_full_path_settles_the_same_ticket_before_the_spec(self):
        call = "python3 scripts/forge/decomposition.py ticket specs/<directory>/ticket.md"
        research, specify = self.command("frg/research.md"), self.command("frg/specify.md")
        self.assertIn(call, section(research, "PHASE 5: Form the Task and Save"))
        self.assertRegex(research, r"git add specs/<directory>/research-report\.md \[[^\n]*ticket\.md")
        self.assertLess(specify.index(call), specify.index("### 0.2: Detect Default Branch"))
        self.assertRegex(specify, r"\*\*Request\*\* line says `unclear`[^\n]*" + re.escape(call) + r"[^\n]*nothing is written before it says `ok`[^\n]*`blocked \(user gate task\)`")

    def test_a_struck_point_that_can_hurt_reaches_the_plan(self):
        self.assertRegex(section(FORMING, "2. The Questions"), r"A struck point that can still hurt .* is marked `check in the plan` in the report's Open Points")
        for name in ("_light-plan.md", "frg/plan.md"):
            self.assertIn("marked `check in the plan` is answered", self.command(name), name)

    def test_nobody_there_invents_nothing(self):
        alone = section(FORMING, "6. Nobody Is There to Answer")
        self.assertRegex(alone, r"(?s)`not confirmed, from the sources`.*`blocked \(user gate task\)`.*\*\*Scope\*\* is recorded.*`blocked \(user gate scope\)`.*commit as `frg/research\.md` Phase 5 says, branch included")
        self.assertIn("a task in it marked `not confirmed` settles nothing", self.command("_intent-check.md"))
        self.assertIn("A task marked `not confirmed` is always one: the retelling", self.command("_approval.md"))
        for name in ("_specify-checks.md", "_plan-checks.md"):
            self.assertRegex(self.command(name), r"\*\*Autonomous mode\*\* \(`_autonomous-mode\.md`, point `clarify`\).*goes back to the user.*`blocked \(user gate task\)`", name)
        self.assertRegex(self.command("frg/conduct.md"), r"a user gate \(`task`, `specify`, `plan`, `pr`\).*are asked at once")

    def test_a_ticket_that_changed_goes_back_to_the_user(self):
        self.assertRegex(section(FORMING, "5. When the Work Is Taken Up Again"), r"read the ticket again\..*ask whether it changes the task")
        for name in ("_door.md", "frg/specify.md", "frg/conduct.md"):
            self.assertIn("`_task-forming.md` section 5", self.command(name), name)

    def test_the_approval_says_first_what_the_user_decides(self):
        plan = section(LIGHT, "Step 3: Plan")
        self.assertLess(plan.index("**What the user decides**"), plan.index("**Details** below"))
        self.assertRegex(plan, r"that somebody will notice and that the user has not seen yet stands in the first part")

    def test_the_reviews_judge_by_the_confirmed_task(self):
        for name in ("_final-review.md", "_intent-check.md"):
            self.assertIn("## Task", self.command(name), name)


class TheDoor(unittest.TestCase):
    def test_the_hand_over_to_the_full_path_starts_with_research(self):
        full = section(DOOR, "3. The Full Path")
        self.assertRegex(full, r"no report with a filled `\*\*Request \(verbatim\)\*\*` block \(a light task's has none\): `/frg:research`\. A report: `/frg:specify`")
        research = read(".claude", "commands", "frg", "research.md")
        self.assertRegex(research, r"its \*\*Way\*\*, \*\*Scope\*\* and \*\*Request\*\* lines go into the report's header")
        self.assertRegex(research, r"\*\*Commit\*\* the report, with a `light-plan\.md` that step 7 changed")

    def test_other_work_on_the_branch_of_an_unapproved_plan_gets_its_own(self):
        self.assertRegex(section(DOOR, "2. New Work"), r"light plan without the user's yes, and this is other work: it goes on a branch of its own")

    def test_everything_that_no_earlier_line_takes_is_light(self):
        lines = re.findall(r"(?m)^(\d)\. (.+)$", DOOR)
        self.assertEqual([n for n, _ in lines], list("1234"))
        for (_, text), sign in zip(lines, (r"^\*\*The full path\*\*, when the user asks for it or nobody is there to answer .*section 3",
                                           r"^\*\*Only text, colour or spacing\*\*.*change it here",
                                           r"^\*\*Something does not do what it was built to do\*\*: `/frg:fix`\.",
                                           r"^\*\*Everything else\*\*, large or small: `/frg:light \"<the user's words>\"`")):
            self.assertRegex(text, sign)

    def test_every_state_of_a_directory_has_its_next_step(self):
        states = [line.split("|")[1].strip() for line in DOOR.splitlines() if line.startswith("| ")][1:]
        self.assertEqual(states[0], "Divided")  # before every row that would go on with it
        self.assertLess(states.index("Light complete"), states.index("The full path is wanted"))
        self.assertLess(states.index("The full path is wanted"), states.index("Light open"))  # the user's word wins
        for state, step in (("Divided", "Stop as"), ("Light complete", "History"), ("Full path finished", "History"),
                            ("The full path is wanted", "Section 3, with this directory"), ("Light chosen", "`/frg:light specs/<directory>`"), ("Light declined", "ask whether to take it up again"),
                            ("Light waiting for the yes", "shows the plan and asks"), ("Light open", "goes on at **Next**"),
                            ("Change spec, not built", "/frg:light specs/<directory>"), ("Full path begun", "Section 3")):
            self.assertIn(step, row(state), state)
        self.assertRegex(DOOR, r"\*\*History\*\* is never written over\. .*a directory of its own beside the old one")
        self.assertIn("`.claude/commands/_door.md` section 1 says its state", section(LIGHT, "Step 1: Look"))

    def test_the_full_path_takes_over_the_answers(self):
        research = read(".claude", "commands", "frg", "research.md")
        self.assertRegex(research, r"An unfinished `light-plan\.md` in it, .*its `## Task` and `## Answers` go word for word into the Request block")

    def test_a_light_task_without_a_ticket_is_found_by_its_branch(self):
        """Not found, its page stays `Open`, and the guards refuse the code of the whole task."""
        step = next(line for line in read(".claude", "commands", "frg", "research.md").splitlines() if line.startswith("7. **Existing spec**"))
        self.assertRegex(step, r"An unfinished `light-plan\.md` in it, or in the directory of the checked-out `spec/<directory>` when it is the same request")

    def test_who_starts_work_names_the_door_and_holds_no_rule_of_its_own(self):
        for parts in ((".claude", "rules", "forge.md"), (".claude", "hooks", "forge", "conductor-start.py"),
                      (".claude", "commands", "frg", "decompose.md"), (".claude", "commands", "frg", "evaluate.md")):
            self.assertIn("_door.md", read(*parts), parts[-1])

    def test_nobody_offers_a_change_spec_or_a_change_to_fix(self):
        for path in glob.glob(os.path.join(COMMANDS, "**", "*.md"), recursive=True):
            text = read(path)
            self.assertNotRegex(text, r"`/frg:fix specs/<(KEY\|NNN|directory)>[^`/]*`(?! stops)", os.path.basename(path))
            self.assertNotRegex(text, r'"Small Change"|small-change signal|A change spec, built by', os.path.basename(path))
        self.assertIn('start `/frg:light "<the request>"` in its place', read(".claude", "commands", "frg", "fix.md"))


if __name__ == "__main__":
    unittest.main()
