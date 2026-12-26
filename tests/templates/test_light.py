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
        self.assertRegex(plan, r"When the answer alters what is built, change the plan, have the two readers check that part .* show it again before a yes counts")

    def test_a_request_changed_after_the_yes_needs_a_yes_to_the_difference(self):
        rule = next(line for line in LIGHT.splitlines() if "**The user changes the request**" in line)
        self.assertRegex(rule, r"have the two readers check the changed part.*`Open` again until the user has said yes to the difference")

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
        self.assertIn("ever ask the user for a compaction or a new session", section(LIGHT, "What Holds to the End"))
        self.assertNotIn("/compact", LIGHT + PLAN + CLOSE)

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
        self.assertRegex(asking, r"With the first question show the reach in plain words.*what is missing, what changes and in how many places, what depends on it, what is left alone")
        self.assertRegex(way, r"how much it reaches, the scout's count corrected by the answers .*and ONE recommended way by `_door\.md` → \"The Scale\", with the class and the reason first")
        self.assertLess(FORMING.index("## 2. The Questions"), FORMING.index("ONE recommended way"))
        self.assertRegex(way, r"The way is chosen now and not earlier.*One message, one answer")
        self.assertRegex(asking, r"parts of the request can be delivered separately, ask first what is included and what comes first")
        self.assertRegex(asking, r"opens an area that the scout has not read: it reads that area only")
        self.assertRegex(way, r"Another way than the recommended one: ask for the reason")
        self.assertIn("\n**Way**: <", PLAN)
        self.assertRegex(section(CLOSE, "1. Close"), r"another way than the recommended one: that line, with the reason, is the first of `summary\.md`")

    def test_the_scale_stands_in_one_place(self):
        scale = DOOR.split("\n## 4. The Scale\n")[1]
        for row_text in ("| small | up to 5 | light |", "| middle | up to 25 | light |", "| large | up to 60 | light |", "| very large | more | the foundation exists: the full path; what the work builds on does not exist: divide"):
            self.assertIn(row_text, scale)
        self.assertRegex(scale, r"\*\*Reading a scout's count\*\*: .*from 30 named files on the task is very large")
        for text in (FORMING, PLAN, read(".claude", "commands", "frg", "decompose.md"), read(".claude", "commands", "frg", "evaluate.md"), read(".claude", "commands", "_research-report.md")):
            self.assertRegex(text, r"_door\.md` → \"The Scale\"")
            self.assertNotRegex(text, r"up to (5|25|60)\b")
        self.assertIn("the scout's count beside the product files changed in the end", CLOSE)

    def test_very_large_work_shows_both_ways_whatever_is_recommended(self):
        self.assertRegex(section(FORMING, "3. The Retelling and the Way"), r"\*\*Very large\*\*: whichever you recommend, name the missing parts and what builds on each, and set the full path and dividing side by side")
        self.assertRegex(DOOR, r"a missing part on which other missing parts build counts for dividing, not against it")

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

    def test_the_report_leaves_nothing_out(self):
        self.assertIn("Read `.claude/commands/_light-close.md` and do what it says", section(LIGHT, "Step 6: Close and Report"))
        report = section(CLOSE, "2. Report")
        for sign in ("every finding of the final review and what became of it", "every departure", "**Not checked**", "not from memory"):
            self.assertIn(sign, report)

    def test_the_pull_request_is_asked_and_the_review_after_it_follows_the_settings(self):
        hand_over = section(CLOSE, "3. Hand Over")
        self.assertRegex(hand_over, r"ask whether to push the branch and open the pull request, whatever `PR_APPROVAL` says")
        self.assertRegex(hand_over, r"by the same keys .*`\.claude/commands/_review-after-pr\.md`, with its \"On the Light Path\"")
        self.assertIn("\n## On the Light Path\n", read(".claude", "commands", "_review-after-pr.md"))

    def test_the_end_is_committed_before_the_squash(self):
        close = section(CLOSE, "1. Close")
        self.assertRegex(close, r"(?s)Between 2\.5 and 3:.*\*\*Status\*\* `Complete`.*a change spec that this task built.*Commit both")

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
    def test_intent_is_never_assumed(self):
        rule = section(FORMING, "1. Who Decides What")
        self.assertRegex(rule, r"\*\*Intent is the user's\*\*: what the work is for, for whom, what counts as done, what is left out, what is given up for what; and whatever a user or a caller can observe, what data means and what happens to it\. It is never assumed, however good the recommendation")
        self.assertRegex(rule, r"\*\*How it is built is yours\*\*, as far as nobody outside can observe it")
        self.assertRegex(rule, r"\*\*Never asked\*\*: what the request, an earlier answer, a recorded decision, a document or the code answers")
        self.assertRegex(PLAN, r"taken without asking, never a point of intent")
        self.assertRegex(section(PLAN, "The Check"), r"decisions that Task and Answers do not contain.*a question for the user, also when it stands under Assumptions")
        self.assertNotIn("**Assume** your recommendation", LIGHT + FORMING)

    def test_questions_are_collected_widely_and_then_struck(self):
        asking = section(FORMING, "2. The Questions")
        self.assertLess(asking.index("**Collect widely**"), asking.index("**Strike**"))
        self.assertRegex(asking, r"answered already \(name the line that answers it\) and each whose different answers change nothing that anybody can observe")
        self.assertRegex(asking, r"the user sees neither the list nor these headings")

    def test_every_way_forms_the_task_in_the_one_place(self):
        for name in ("frg/light.md", "frg/research.md", "frg/decompose.md", "frg/conduct.md", "_door.md", "_specify-checks.md", "_autonomous-mode.md"):
            self.assertIn("_task-forming.md", read(".claude", "commands", *name.split("/")), name)
        for text in (LIGHT, read(".claude", "commands", "frg", "research.md"), read(".claude", "commands", "frg", "decompose.md")):
            self.assertNotRegex(text, r"two run at once|Save this research|An open point changes the result")

    def test_the_user_confirms_the_retelling_and_nobody_asks_it_again(self):
        way = section(FORMING, "3. The Retelling and the Way")
        self.assertRegex(way, r"Tell the task back in a few sentences, in the user's words")
        self.assertRegex(way, r"The user confirms or corrects; correct the retelling and show it again")
        self.assertRegex(way, r"\*\*No stop of its own\*\*: nothing had to be asked and the way is light")
        self.assertIn("A task that carries a confirmation is not formed again", FORMING)
        self.assertRegex(section(FORMING, "4. The Record"), r"The retelling as the user saw it, nothing shortened.*so that no size check asks again")
        self.assertRegex(read(".claude", "commands", "_approval.md"), r"no item above asks it and the confirmed task does not say it")
        self.assertRegex(read(".claude", "commands", "frg", "research.md"), r"a light plan that hands over holds it confirmed: copy its Task and Answers")

    def test_not_knowing_is_an_answer(self):
        self.assertRegex(section(FORMING, "2. The Questions"), r"\*\*\"I do not know\" is an answer\.\*\* Record who decides\. A mere value .* gets no default and stops nothing\. What else depends on the answer is not built before that")

    def test_a_ticket_that_changed_goes_back_to_the_user(self):
        self.assertRegex(section(FORMING, "5. When the Work Is Taken Up Again"), r"read the ticket again\..*show what changed and ask whether it changes the task")
        self.assertRegex(DOOR, r"Unfinished work in a new session: `_task-forming\.md` section 5 first")

    def test_a_runner_without_a_confirmed_task_invents_nothing(self):
        self.assertRegex(section(FORMING, "6. Nobody Is There to Answer"), r"(?s)invents nothing.*in words you can quote.*return `blocked \(user gate task\)`")
        self.assertRegex(read(".claude", "commands", "_specify-checks.md"), r"a point of intent .* goes back to the user \(`blocked \(user gate task\)`")
        self.assertRegex(read(".claude", "commands", "frg", "conduct.md"), r"`task` in a task run: ask and confirm by `_task-forming\.md`")

    def test_the_approval_says_first_what_the_user_decides(self):
        plan = section(LIGHT, "Step 3: Plan")
        self.assertRegex(plan, r"\*\*What the user decides\*\*, short: what is done and what it reaches.*what is not done.*what is given up, and what is hard to undo")
        self.assertLess(plan.index("**What the user decides**"), plan.index("**Details** below"))
        self.assertRegex(plan, r"An assumption that is a point of intent is no detail: ask it first")

    def test_the_reviews_judge_by_the_confirmed_task(self):
        for name in ("_final-review.md", "_intent-check.md", "_review-after-pr.md"):
            self.assertIn("## Task", read(".claude", "commands", name), name)


class TheDoor(unittest.TestCase):
    def test_the_hand_over_to_the_full_path_starts_with_research(self):
        full = section(DOOR, "3. The Full Path")
        self.assertRegex(full, r"no report with a filled `\*\*Request \(verbatim\)\*\*` block \(a light task's has none\): `/frg:research`\. A report: `/frg:specify`")
        research = read(".claude", "commands", "frg", "research.md")
        self.assertRegex(research, r"its `\*\*Scope\*\*` line goes into the report's header")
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
                            ("The full path is wanted", "the light plan's answers count as given"), ("Light declined", "ask whether to take it up again"),
                            ("Light waiting for the yes", "shows the plan and asks"), ("Light open", "goes on at **Next**"),
                            ("Change spec, not built", "/frg:light specs/<directory>"), ("Full path begun", "Section 3")):
            self.assertIn(step, row(state), state)
        self.assertRegex(DOOR, r"\*\*History\*\* is never written over\. .*a directory of its own beside the old one")
        self.assertIn("`.claude/commands/_door.md` section 1 says its state", section(LIGHT, "Step 1: Look"))

    def test_the_full_path_takes_over_the_answers(self):
        research = read(".claude", "commands", "frg", "research.md")
        self.assertRegex(research, r"An unfinished `light-plan\.md` in it: .*its `## Task` and `## Answers` go word for word into the Request block")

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
