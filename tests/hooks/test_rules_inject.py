"""Tests for .claude/hooks/forge/rules-inject.py (stdlib unittest; Python 3.9+).

The hook runs as a subprocess against throwaway project directories.

Run: python3 -m unittest discover -s tests/hooks -v
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HOOK = os.path.join(REPO, ".claude", "hooks", "forge", "rules-inject.py")
SCRIPT = os.path.join(REPO, "scripts", "forge", "rules-for.py")
FRAGMENT = os.path.join(REPO, ".claude", "hooks", "forge", "settings-hooks.json")
PROMPT = "## Files to Change\n- apps/api/a.ts\n"


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as handle:
        handle.write(text)


class RulesInjectTest(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.proj = os.path.join(self.tmp, "proj")
        write(os.path.join(self.proj, "constitution.md"), "## 2. Architecture\n\n### 2.0 Invariants\n\n- RULE-LINE\n")
        write(os.path.join(self.proj, "scripts", "forge", "rules-for.py"), open(SCRIPT).read())
        for name, tools in (("backend-engineer", "Read, Edit, Write"), ("code-reviewer", "Read, Grep"),
                            ("ac-verifier", "Read, Bash"), ("tech-writer", "Read, Write")):
            self.agent(name + ".md", f"name: {name}\ntools: {tools}")

    def agent(self, file, front):
        write(os.path.join(self.proj, ".claude", "agents", file), f"---\n{front}\n---\nbody\n")

    def areas(self, lines=1):
        body = lambda tag: "".join(f"- {tag}-{i} " + "word " * 30 + "\n" for i in range(lines))
        write(os.path.join(self.proj, "constitution.md"),
              "## 2. A\n\n### 2.1 Api\n\nApplies to: `apps/api/**`\n\n" + body("API") +
              "\n### 2.2 Web\n\nApplies to: `apps/web/**`\n\n" + body("WEB"))

    def hook(self, mode, payload, cwd=None, env_extra=None):
        env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR" and not k.startswith("FORGE_")}
        env["FORGE_RULES_STATE"] = os.path.join(self.tmp, "state")
        env.update(env_extra or {})
        payload = dict({"session_id": "s", "cwd": cwd or self.proj}, **payload)
        done = subprocess.run([sys.executable, HOOK, *mode.split()], input=json.dumps(payload), capture_output=True,
                              text=True, env=env, cwd=cwd or self.proj)
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout) if done.stdout.strip() else None

    def launch(self, agent="backend-engineer", prompt=PROMPT, call="t1", **kw):
        said = self.hook("record", {"tool_use_id": call, "hook_event_name": "PreToolUse",
                                    "tool_input": {"subagent_type": agent, "prompt": prompt}}, **kw)
        self.assertIsNone(said, "PreToolUse must print nothing: no decision, no changed input")

    def resolved(self, *calls):
        """The events Claude Code sends once calls have finished (or, the last one only, were refused)."""
        for call in calls:
            self.hook("done", {"hook_event_name": "PostToolUse", "tool_use_id": call,
                               "tool_response": {"status": "completed"}})
        self.hook("done", {"hook_event_name": "PostToolBatch",
                           "tool_calls": [{"tool_name": "Agent", "tool_use_id": c} for c in calls]})

    def start(self, agent="backend-engineer", part=1, agent_id="a", **kw):
        answer = self.hook(f"part {part}", {"agent_type": agent, "agent_id": agent_id}, **kw)
        return answer and answer["hookSpecificOutput"]["additionalContext"]

    def all_parts(self, **kw):
        return "\n".join(filter(None, (self.start(part=n, **kw) for n in range(1, 16))))

    def test_writer_and_reviewer_start_with_the_rules(self):
        for agent in ("backend-engineer", "code-reviewer"):
            self.launch(agent)
            self.assertIn("RULE-LINE", self.start(agent, agent_id=agent))
            self.assertIsNone(self.start(agent, part=2, agent_id=agent))

    def test_the_rules_of_the_area_documents_come_along(self):
        write(os.path.join(self.proj, "docs", "api", "orders.md"),
              "# Orders\n\n**Covers**: orders\n**Sources**: `apps/api/`\n**Entry points**: none\n\n## Rules\n\n- AREA-LINE\n")
        self.launch()
        said = self.start()
        self.assertLess(said.index("RULE-LINE"), said.index("AREA-LINE"))

    def test_the_rules_the_work_changes_come_along(self):
        write(os.path.join(self.proj, "specs", "001-x", "light-plan.md"),
              "# T\n**Status**: Approved by user (2026-01-02)\n\n## Business Rules\n- add, `docs/x.md`\n  - new: NEW-RULE\n")
        self.launch(prompt=PROMPT)
        self.assertNotIn("NEW-RULE", self.all_parts(agent_id="a"))
        self.launch(prompt="Feature: specs/001-x\n" + PROMPT, call="t2")
        self.assertIn("NEW-RULE", self.all_parts(agent_id="b"))

    def test_other_agents_get_nothing(self):
        for agent in ("ac-verifier", "tech-writer", "general-purpose", "Explore", "../x"):
            self.launch(agent)
            self.assertIsNone(self.start(agent, agent_id="x" + agent), agent)
        self.assertIsNone(self.start(agent_id="never"), "no launch was noted")
        self.launch(env_extra={"FORGE_RULES_INJECT": "0"})
        self.assertIsNone(self.start(agent_id="off", env_extra={"FORGE_RULES_INJECT": "0"}))

    def test_a_writer_whose_prompt_names_no_code_file_gets_the_general_rules(self):
        self.launch(prompt="fix the failing build")
        self.assertIn("RULE-LINE", self.start())

    def test_an_agent_is_found_by_its_name_and_denied_tools_count(self):
        self.agent(os.path.join("team", "api.md"), "name: api-dev\ntools:\n  - Read\n  - Edit")
        self.agent("reader.md", "name: reader\ndisallowedTools: Edit, Write")
        self.launch("api-dev")
        self.assertIn("RULE-LINE", self.start("api-dev", agent_id="1"))
        self.launch("reader", call="t2")
        self.assertIsNone(self.start("reader", agent_id="2"))

    def test_the_parts_of_one_agent_come_from_one_copy(self):
        self.areas(150)
        self.launch(call="web", prompt="fix apps/web/b.ts")
        self.launch(call="api")
        first = self.start(part=1)
        self.resolved("api")
        parts = [first] + [self.start(part=n) for n in range(2, 9)]
        parts = [p for p in parts if p]
        total = int(parts[0].split("part 1 of ")[1].split("\n")[0])
        self.assertEqual(len(parts), total)
        self.assertLessEqual(max(map(len, parts)), 10000)
        whole = "\n".join(parts)
        for i in range(150):
            self.assertIn(f"WEB-{i} ", whole)
        self.assertIn("continued)", whole)

    def test_a_block_of_33000_tokens_arrives_whole(self):
        self.areas(825)
        self.launch()
        limit = {"FORGE_RULES_TOKENS": "34000"}
        parts = [p for p in (self.start(part=n, env_extra=limit) for n in range(1, 16)) if p]
        self.assertGreater(len("".join(parts)) // 4, 33000)
        self.assertGreater(len(parts), 12)
        self.assertEqual(len(parts), int(parts[0].split("part 1 of ")[1].split("\n")[0]))
        self.assertLessEqual(max(map(len, parts)), 10000)
        whole = "\n".join(parts)
        self.assertEqual([i for i in range(825) if f"API-{i} " not in whole], [])
        self.assertNotIn("Left out for size", whole)

    def test_a_refused_launch_does_not_steer_the_next_agent(self):
        self.areas()
        self.launch(call="refused")
        self.hook("done", {"hook_event_name": "PostToolBatch",
                           "tool_calls": [{"tool_name": "Agent", "tool_use_id": "refused"}]})
        self.launch(call="web", prompt="fix apps/web/b.ts")
        text = self.start()
        self.assertIn("WEB-0", text)
        self.assertNotIn("API-0", text)

    def test_a_resumed_agent_gets_its_own_rules_again(self):
        self.areas()
        self.launch(call="web", prompt="fix apps/web/b.ts")
        first = self.start(agent_id="w")
        self.resolved("web")
        self.launch(call="api")
        self.assertEqual(self.start(agent_id="w"), first)

    def test_a_background_launch_returns_before_its_agent_starts(self):
        self.launch()
        self.hook("done", {"tool_use_id": "t1", "hook_event_name": "PostToolUse",
                           "tool_response": {"status": "async_launched"}})
        self.resolved("t1")
        self.assertIn("RULE-LINE", self.start())

    def test_an_expired_note_is_deleted_at_the_next_launch(self):
        self.launch(call="old")
        note = os.path.join(self.tmp, "state", "s", "note-old")
        with open(note, "w") as handle:
            json.dump({"type": "backend-engineer", "files": [], "until": 0}, handle)
        self.launch(call="new")
        self.assertFalse(os.path.exists(note))

    def test_two_launches_of_one_type_share_the_rules_of_both(self):
        self.areas()
        self.launch(call="t1")
        self.launch(prompt="fix apps/web/b.ts", call="t2")
        text = self.start()
        self.assertIn("API-0", text)
        self.assertIn("WEB-0", text)

    def test_the_notes_are_private_and_hold_no_prompt(self):
        self.launch(prompt="SECRET-TEXT apps/api/a.ts", env_extra={"FORGE_RULES_STATE": "", "TMPDIR": self.tmp})
        root = os.path.join(self.tmp, f"forge-rules-{os.getuid()}")
        self.assertEqual(os.stat(root).st_mode & 0o777, 0o700)
        for folder, _, files in os.walk(root):
            for file in files:
                with open(os.path.join(folder, file)) as handle:
                    self.assertNotIn("SECRET-TEXT", handle.read())

    def test_the_project_folders_script_is_not_run(self):
        ran = os.path.join(self.tmp, "ran")
        write(os.path.join(self.proj, "scripts", "forge", "rules-for.py"), f"open({ran!r}, 'w')\n")
        self.launch()
        self.assertIn("RULE-LINE", self.start())
        self.assertFalse(os.path.exists(ran))

    def test_a_folder_inside_the_project_and_a_worktree_copy(self):
        inner = os.path.join(self.proj, "client", "src")
        os.makedirs(inner)
        self.launch(cwd=inner)
        self.assertIn("RULE-LINE", self.start(cwd=inner, agent_id="1"))
        tree = os.path.join(self.proj, ".claude", "worktrees", "w")
        shutil.copytree(self.proj, tree, ignore=shutil.ignore_patterns("worktrees"))
        write(os.path.join(tree, "constitution.md"), "## 2. A\n\n### 2.0 I\n\n- TREE-LINE\n")
        self.assertIn("TREE-LINE", self.start(cwd=tree, agent_id="2", env_extra={"CLAUDE_PROJECT_DIR": self.proj}))

    def test_an_unreadable_constitution_is_visible_and_never_blocks(self):
        self.launch()
        with open(os.path.join(self.proj, "constitution.md"), "wb") as handle:
            handle.write(b"\xff\xfe\x00")
        answer = self.hook("part 1", {"agent_type": "backend-engineer", "agent_id": "a"})
        self.assertIn("were not added", answer["systemMessage"])
        self.assertIn("could not add", answer["hookSpecificOutput"]["additionalContext"])
        self.assertIsNone(self.hook("part 2", {"agent_type": "backend-engineer", "agent_id": "a"}))

    def test_a_missing_hook_file_blocks_nothing(self):
        with open(FRAGMENT) as handle:
            hooks = json.load(handle)["hooks"]
        commands = [h["command"] for groups in hooks.values() for g in groups for h in g["hooks"]
                    if "rules-inject.py" in h["command"]]
        for command in commands:
            done = subprocess.run(["sh", "-c", command], input="{}", capture_output=True, text=True,
                                  env=dict(os.environ, CLAUDE_PROJECT_DIR=self.tmp))
            self.assertEqual(done.returncode, 0, command)

    def test_a_launch_interrupted_under_an_earlier_prompt_steers_nothing(self):
        self.areas()
        for call, prompt_id, path in (("t1", "p1", "apps/api/a.ts"), ("t2", "p2", "apps/web/b.ts")):
            self.hook("record", {"tool_use_id": call, "prompt_id": prompt_id, "tool_input": {
                "subagent_type": "backend-engineer", "prompt": "Change " + path}})
        answer = self.hook("part 1", {"agent_type": "backend-engineer", "agent_id": "a", "prompt_id": "p2"})
        text = answer["hookSpecificOutput"]["additionalContext"]
        self.assertIn("WEB-0", text)
        self.assertNotIn("API-0", text)

    def spec_folder(self):
        folder = os.path.join(self.proj, "specs", "007-x")
        write(os.path.join(folder, "spec.md"), "## 4. Affected Areas\n\n| API | `apps/api/a.ts` |\n")
        write(os.path.join(folder, "plan.md"), "### File Impact\n\n| T1 | `apps/api/b.ts` |\n")
        write(os.path.join(folder, "runs", "plan.md"), "## Files\n\n- apps/web/run.ts\n")

    def test_a_reviewer_of_a_spec_folder_gets_the_rules_of_the_files_its_documents_name(self):
        self.areas()
        self.spec_folder()
        self.agent("architect.md", "name: architect\ntools: Read")
        for agent in ("code-reviewer", "architect"):
            self.launch(agent, "Gate: plan-gate. Feature: specs/007-x. Read specs/007-x/plan.md.", call=agent)
            text = self.start(agent, agent_id=agent)
            self.assertIn("API-0", text, agent)
            self.assertNotIn("WEB-0", text, agent)

    def test_a_writer_naming_a_spec_folder_and_a_re_check(self):
        self.areas()
        self.spec_folder()
        self.launch(prompt="Task in specs/007-x/plan.md", call="w")
        self.assertNotIn("API-0", self.start(agent_id="w"))
        for n, line in enumerate(("Re-check only: CRIT-1", "Correct citations only: WARN-2")):
            self.launch("code-reviewer", f"Feature: specs/007-x.\n{line}", call=f"r{n}")
            self.assertIsNone(self.start("code-reviewer", agent_id=f"r{n}"), line)

    def test_a_gate_prompt_takes_the_spec_folder_over_the_example_paths_it_pastes(self):
        self.areas()
        self.spec_folder()
        prompt = "Independent gate reviewer. Gate: spec-gate. Feature: specs/007-x.\ne.g. `apps/web/dates.js:144`"
        self.launch("code-reviewer", prompt)
        text = self.start("code-reviewer")
        self.assertIn("API-0", text)
        self.assertNotIn("WEB-0", text)

    def test_of_forges_own_agents_the_reviewer_gets_rules_and_the_runner_none(self):
        for name in ("runner", "spec-reviewer"):
            with open(os.path.join(REPO, ".claude", "agents", name + ".md"), encoding="utf-8") as handle:
                write(os.path.join(self.proj, ".claude", "agents", name + ".md"), handle.read())
            self.launch(name, call=name)
        self.assertIsNone(self.start("runner", agent_id="r"))
        self.assertIn("RULE-LINE", self.start("spec-reviewer", agent_id="s"))
        self.agent("runner.md", "name: runner\ntools: Read, Edit")
        self.launch("runner", call="own")
        self.assertIn("RULE-LINE", self.start("runner", agent_id="own"), "a project's own agent of that name writes code")

    def test_registered_on_the_four_events(self):
        with open(FRAGMENT) as handle:
            hooks = json.load(handle)["hooks"]
        modes = {event: [h["command"].split("rules-inject.py\" ")[1].split(" ||")[0].split(";")[0] for g in groups for h in g["hooks"]
                         if "rules-inject.py" in h["command"]] for event, groups in hooks.items()}
        self.assertEqual(modes["PreToolUse"], ["record"])
        self.assertEqual(modes["SubagentStart"], [f"part {n}" for n in range(1, 16)])
        self.assertEqual(modes["PostToolUse"], ["done"])
        self.assertEqual(modes["PostToolBatch"], ["done"])


if __name__ == "__main__":
    unittest.main()
