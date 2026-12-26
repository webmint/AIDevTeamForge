"""Tests for .claude/hooks/forge/runner-guard.py and its registration in settings-hooks.json (stdlib unittest;
Python 3.9+).

The hook runs as a subprocess against throwaway repositories: standalone, a worktree, a wrapper project, no git.

Run: python3 -m unittest discover -s tests/hooks -v
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HOOK = os.path.join(REPO, ".claude", "hooks", "forge", "runner-guard.py")
AGENT = os.path.join(REPO, ".claude", "agents", "runner.md")
FRAGMENT = os.path.join(REPO, ".claude", "hooks", "forge", "settings-hooks.json")
CODE_STATE = os.path.join(REPO, "scripts", "forge", "code-state.py")


def git(*args, cwd):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True,
                   env={**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
                        "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com"})


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


class RunnerGuardTest(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp())
        self.proj = os.path.join(self.tmp, "proj")
        self.repository(self.proj)
        self.agent(self.proj)

    def agent(self, project):
        os.makedirs(os.path.join(project, ".claude", "agents"), exist_ok=True)
        shutil.copy(AGENT, os.path.join(project, ".claude", "agents"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def repository(self, folder):
        os.makedirs(folder)
        git("init", "-q", cwd=folder)
        git("commit", "-q", "--allow-empty", "-m", "start", cwd=folder)

    def write(self, name, text, folder=None):
        path = os.path.join(folder or self.proj, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
        return path

    def config(self, **values):
        self.write(".claude/project-config.json", json.dumps(values))

    def run_hook(self, path, agent="runner", tool="Write", raw=None, env=None, **more):
        key = "notebook_path" if tool == "NotebookEdit" else "file_path"
        data = {"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": {key: path}, "cwd": self.proj,
                "agent_id": "A1", "agent_type": agent, **more}
        full = {k: v for k, v in os.environ.items() if k != "FORGE_RUNNER_GUARD"}
        full.update({"CLAUDE_PROJECT_DIR": self.proj, **(env or {})})
        return subprocess.run([sys.executable, HOOK], input=json.dumps(data) if raw is None else raw,
                              capture_output=True, text=True, env=full, cwd=self.proj)

    def assertRefused(self, path, folder=None, **more):
        done = self.run_hook(os.path.join(folder or self.proj, path), **more)
        self.assertEqual(done.returncode, 2, (path, done.stdout, done.stderr))
        self.assertIn("_agent-assignment.md", done.stderr)
        return done.stderr

    def assertAllowed(self, path, folder=None, **more):
        done = self.run_hook(os.path.join(folder or self.proj, path), **more)
        self.assertEqual((done.returncode, done.stdout, done.stderr), (0, "", ""), path)

    def test_source_files_are_refused_with_the_way_to_go(self):
        for path in ("src/app.ts", "tests/app.test.ts", "db/migrations/1.sql", "package.json", ".github/workflows/ci.yml"):
            said = self.assertRefused(path)
            self.assertIn(path, said)
            self.assertRegex(said, r"[Ll]aunch the specialist")

    def test_every_editing_tool_is_covered(self):
        self.assertRefused("src/app.ts", tool="Edit")
        self.assertRefused("src/a.ipynb", tool="NotebookEdit")
        self.assertAllowed("src/app.ts", tool="Read")

    def test_forge_records_and_documents_are_allowed(self):
        for path in ("specs/001-x/runs/plan.md", "specs/001-x/gates/spec-lint.txt", "bugs/001-x.md", "audits/a.md",
                     "decompositions/a.md", ".claude/wip.md", ".claude/quality-profile.json", "docs/architecture.md",
                     "docs/api/schema.json", "CLAUDE.md", "constitution.md", "CHANGELOG.md", "packages/a/README.md"):
            self.assertAllowed(path)

    def test_the_folders_are_those_of_code_state(self):
        names = re.search(r"^NOT_CODE = \((.*)\)$", read(CODE_STATE), re.M).group(1)
        mine = re.search(r"^RECORDS = \((.*)\)$", read(HOOK), re.M).group(1)
        self.assertEqual([n for n in names.split(", ") if not n.endswith('.md"')], mine.split(", "))

    def test_markdown_inside_a_search_scope_is_source(self):
        self.write(".claude/quality-profile.json", json.dumps({"searchScopes": ["src/", "packages/*/lib/", "docs/site/", "docs/"]}))
        for path in ("src/prompts/a.md", "packages/a/lib/b.md", "docs/site/theme.md"):
            self.assertRefused(path)
        for path in ("packages/a/README.md", "docs/overview.md", "src/CLAUDE.md"):
            self.assertAllowed(path)

    def test_a_file_the_binding_names_as_a_record_is_allowed(self):
        """`/frg:finalize` and `/frg:fix` have the runner raise a count in `baselineFile` by hand."""
        self.write(".claude/quality-profile.json", json.dumps({
            "searchScopes": ["src/"], "baselineFile": "./.quality/baseline.json", "decisionRecords": {"fragments": "src/decisions/"},
            "canonicalSources": {"doc": "src/registry.md"}, "enforcementMap": {"doc": "src/rules.md", "gateFiles": ["ci/a.yml"]}}))
        for path in (".quality/baseline.json", "src/decisions/001-x.md", "src/registry.md", "src/rules.md"):
            self.assertAllowed(path)
        for path in (".quality/other.json", "src/a.md", "ci/a.yml"):
            self.assertRefused(path)
        self.write(".claude/quality-profile.json", json.dumps({"baselineFile": "", "decisionRecords": None, "searchScopes": 3}))
        self.assertRefused("src/a.ts")

    def test_other_agents_and_the_main_session_are_never_touched(self):
        for agent in ("general-purpose", "backend-engineer", "", None):
            self.assertAllowed("src/app.ts", agent=agent)
        self.assertAllowed("src/app.ts", agent_id="")  # claude --agent runner: the main session

    def test_a_projects_own_runner_is_never_refused(self):
        """The hook sees only the type's name; Forge's definition is the one that carries its mark."""
        self.write(".claude/agents/runner.md", "---\nname: runner\ndescription: Runs the tests.\n---\n# Forge-owned: no\n")
        self.assertAllowed("src/app.ts")
        self.agent(self.proj)  # Forge's file is there too: nothing says which of the two Claude Code loaded
        own = self.write(".claude/agents/team/tests.md", "---\nname: runner\ndescription: Runs the tests.\n---\n")
        self.assertAllowed("src/app.ts")
        os.remove(own)
        self.assertRefused("src/app.ts")
        os.remove(os.path.join(self.proj, ".claude", "agents", "runner.md"))  # theirs stands in another file
        self.assertAllowed("src/app.ts")

    def test_another_agent_costs_no_import(self):
        """The hook runs before every edit of every agent: only a runner's may load more than the interpreter does."""
        data = json.dumps({"tool_name": "Write", "tool_input": {"file_path": "a"}, "agent_id": "A", "agent_type": "x"})
        done = subprocess.run([sys.executable, "-X", "importtime", "-S", HOOK], input=data, capture_output=True, text=True)
        self.assertNotRegex(done.stderr, r"(?m)\| +(json|subprocess|re|forge_config|typing)$")

    def test_files_outside_the_project_are_allowed(self):
        self.assertAllowed("notes.txt", folder=self.tmp)
        other = os.path.join(self.tmp, "other")
        self.repository(other)
        self.assertAllowed("src/app.ts", folder=other)

    def test_git_internals_and_ignored_files_are_allowed(self):
        self.write(".gitignore", "tmp/\n")
        self.assertAllowed(".git/forge/wip-001.md")
        self.assertAllowed("tmp/out.json")
        self.repository(os.path.join(self.proj, "tmp", "clone"))
        self.assertAllowed("tmp/clone/src/app.ts")
        self.repository(os.path.join(self.proj, "libs", "nested"))
        self.assertRefused("libs/nested/a.ts")

    def test_a_worktree_is_judged_as_the_project(self):
        self.write(".gitignore", ".claude/worktrees/\n")
        for tree in (os.path.join(self.tmp, "tree"), os.path.join(self.proj, ".claude", "worktrees", "a")):
            git("worktree", "add", "-q", "--detach", tree, cwd=self.proj)
            self.assertRefused("src/app.ts", folder=tree)
            self.assertAllowed("specs/001-x/spec.md", folder=tree)

    def test_a_project_in_a_folder_of_a_larger_repository(self):
        inner = os.path.join(self.proj, "apps", "shop")
        os.makedirs(inner)
        self.agent(inner)
        env = {"CLAUDE_PROJECT_DIR": inner}
        self.assertAllowed("specs/001-x/spec.md", folder=inner, env=env)
        self.assertRefused("src/app.ts", folder=inner, env=env)
        self.assertRefused("libs/a.ts", env=env)
        for path in ("README.md", "docs/x.md", "specs/a.md"):
            self.assertAllowed(path, env=env)

    def test_a_source_root_that_is_no_repository_of_its_own(self):
        self.config(SOURCE_ROOT="app")
        tree = os.path.join(self.tmp, "tree")
        git("worktree", "add", "-q", "--detach", tree, cwd=self.proj)
        for folder in (self.proj, tree):
            os.makedirs(os.path.join(folder, "app"))
            self.assertRefused("app/a.ts", folder=folder)
            self.assertAllowed("scripts/tool.sh", folder=folder)

    def test_wrapper_mode(self):
        self.config(SOURCE_ROOT="./client app/")
        self.write(".gitignore", "client app/\n")
        source = os.path.join(self.proj, "client app")
        self.repository(source)
        self.write(".gitignore", "dist/\n", folder=source)
        git("add", ".gitignore", cwd=source)
        git("commit", "-q", "-m", "ignore", cwd=source)
        tree = os.path.join(self.tmp, "source tree")
        git("worktree", "add", "-q", "--detach", tree, cwd=source)
        for folder in (source, tree):
            for path in ("src/app.ts", "docs/guide.md", "specs/a.spec.ts", "README.md"):
                self.assertRefused(path, folder=folder)
            self.assertAllowed("dist/a.js", folder=folder)
        for path in ("specs/001-x/spec.md", "docs/architecture.md", "scripts/tool.sh"):
            self.assertAllowed(path)

    def test_a_project_without_git(self):
        plain = os.path.join(self.tmp, "plain")
        os.makedirs(plain)
        self.agent(plain)
        env = {"CLAUDE_PROJECT_DIR": plain}
        self.assertRefused("src/app.ts", folder=plain, env=env)
        self.assertAllowed("specs/001-x/spec.md", folder=plain, env=env)

    def test_a_relative_path_and_a_link_are_resolved(self):
        self.write("src/app.ts", "x")
        os.symlink(os.path.join(self.proj, "src"), os.path.join(self.proj, "specs"))
        self.assertRefused("specs/app.ts")
        self.assertEqual(self.run_hook("src/app.ts").returncode, 2)

    def test_the_switch(self):
        self.assertAllowed("src/app.ts", env={"FORGE_RUNNER_GUARD": "0"})

    def test_an_own_error_allows_with_a_visible_line(self):
        base = {"agent_type": "runner", "agent_id": "A", "tool_name": "Write"}
        for raw in (json.dumps({**base, "tool_input": 5}), json.dumps(base), '{"agent_type": "runner", '):
            done = self.run_hook("", raw=raw)
            self.assertEqual(done.returncode, 0)
            said = json.loads(done.stdout)
            self.assertIn("runner-guard", said["systemMessage"])
            self.assertIn("not checked", said["hookSpecificOutput"]["additionalContext"])

    # --- a light task without the user's yes ---

    def light(self, status, way="light, the foundation is there; recommended"):
        subprocess.run(["git", "-C", self.proj, "symbolic-ref", "HEAD", "refs/heads/spec/001-a"], check=True)
        self.write("specs/001-a/light-plan.md", f"# a\n**Status**: {status}\n**Way**: {way}\n**Not mine**: src/theirs.ts\n")

    def edit(self, rel, agent=None):
        data = {"tool_name": "Write", "tool_input": {"file_path": os.path.join(self.proj, rel)}, "cwd": self.proj}
        data.update({"agent_id": "A1", "agent_type": agent} if agent else {})
        return self.run_hook("", raw=json.dumps(data))

    def test_nobody_edits_source_in_a_light_task_without_the_yes(self):
        self.light("Open")
        for agent in (None, "backend-engineer", "general-purpose"):
            done = self.edit("src/app.ts", agent)
            self.assertEqual((done.returncode, "lacks the user's yes" in done.stderr), (2, True), agent)
        for rel in ("specs/001-a/light-plan.md", "specs/001-a/scout.md", "docs/a.md", ".claude/memory/MEMORY.md"):
            self.assertEqual(self.edit(rel).returncode, 0, rel)

    def test_the_way_must_stand_on_the_page_too(self):
        for way in ("", "<the way taken>"):
            self.light("Approved by user (2026-01-01)", way)
            done = self.edit("src/app.ts")
            self.assertEqual((done.returncode, "**Way**" in done.stderr), (2, True))

    def test_other_states_and_branches_are_left_alone(self):
        for status in ("Approved by user (2026-01-01)", "Complete", "Declined (2026-01-01): no", "Full path (2026-01-01)"):
            self.light(status)
            self.assertEqual(self.edit("src/app.ts").returncode, 0, status)
        self.light("Open")
        subprocess.run(["git", "-C", self.proj, "symbolic-ref", "HEAD", "refs/heads/main"], check=True)
        self.assertEqual(self.edit("src/app.ts").returncode, 0)

    def test_another_worktree_has_its_own_branch(self):
        self.write("a.txt", "x")
        for args in (("add", "a.txt"), ("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x"), ("worktree", "add", "-q", "-b", "other", os.path.join(self.tmp, "wt"))):
            subprocess.run(["git", "-C", self.proj, *args], check=True, capture_output=True)
        self.light("Open")
        self.assertEqual(self.edit(os.path.join(self.tmp, "wt", "src", "app.ts")).returncode, 0)

    def commit(self, command="git commit -m x"):
        hook = os.path.join(os.path.dirname(HOOK), "task-review-guard.py")
        data = {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": self.proj}
        return subprocess.run([sys.executable, hook], input=json.dumps(data), capture_output=True, text=True,
                              env={**os.environ, "CLAUDE_PROJECT_DIR": self.proj})

    def test_a_commit_is_refused_when_the_shell_wrote_source_without_the_yes(self):
        self.light("Open")
        self.write("src/theirs.ts", "x\n")  # the user's own, named under **Not mine**
        self.assertEqual(self.commit().returncode, 0)
        self.write("src/by-shell.ts", "x\n")
        done = self.commit()
        self.assertEqual((done.returncode, "src/by-shell.ts was changed" in done.stderr), (2, True), done.stderr)
        self.assertEqual(self.commit("git status").returncode, 0)
        self.light("Approved by user (2026-01-01)")
        self.assertEqual(self.commit().returncode, 0)

    def folder(self, *path):
        """A project in this folder of a repository, with a light task that waits for the yes."""
        self.repository(os.path.join(self.tmp, "large"))
        project = os.path.join(self.tmp, "large", *path)
        os.makedirs(os.path.join(project, "specs", "001-a"))
        return project

    def page(self, project, mine="none"):
        top = subprocess.run(["git", "-C", project, "rev-parse", "--show-toplevel"], capture_output=True, text=True).stdout.strip()
        subprocess.run(["git", "-C", top, "symbolic-ref", "HEAD", "refs/heads/spec/001-a"], check=True)
        with open(os.path.join(project, "specs", "001-a", "light-plan.md"), "w", encoding="utf-8") as handle:
            handle.write(f"# a\n**Status**: Open\n**Way**: light\n**Not mine**: {mine}\n")

    def commit_in(self, project, command="git commit -m x", cwd=None):
        hook = os.path.join(os.path.dirname(HOOK), "task-review-guard.py")
        data = {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": cwd or project}
        return subprocess.run([sys.executable, hook], input=json.dumps(data), capture_output=True, text=True,
                              env={**os.environ, "CLAUDE_PROJECT_DIR": project}).returncode

    def test_a_divided_task_is_not_under_way(self):
        self.light("Open")
        self.write("specs/001-a/light-plan.md", "# a\n**Status**: Open\n**Way**: divide\n**Scope**: divided, 2026-01-01, decompositions/a.md\n")
        self.assertEqual(self.edit("src/app.ts").returncode, 0)

    def test_a_users_file_with_a_space_in_its_name_can_be_registered(self):
        self.write("src/my file.ts", "x\n")
        for mine in ("src/my file.ts", "`src/my file.ts`, src/b.ts", '"src/my file.ts" src/b.ts'):
            self.page_of_proj(mine)
            self.assertEqual(self.commit_in(self.proj), 0, mine)
        self.write("src/new dir/a.ts", "x\n")
        self.page_of_proj('src/my file.ts, "src/new dir/"')
        self.assertEqual(self.commit_in(self.proj), 0)
        self.page_of_proj("src/my")
        self.assertEqual(self.commit_in(self.proj), 2)

    def page_of_proj(self, mine):
        os.makedirs(os.path.join(self.proj, "specs", "001-a"), exist_ok=True)
        self.page(self.proj, mine)

    def test_a_commit_in_another_repository_is_not_judged(self):
        self.page_of_proj("none")
        self.write("src/a.ts", "x\n")
        other = os.path.join(self.tmp, "other")
        self.repository(other)
        self.assertEqual(self.commit_in(self.proj, cwd=other), 0)
        for command in (f"git -C {other} commit -m x", f"cd {other} && git commit -m x", f'git -C "{other}" -c a.b=c commit -m x'):
            self.assertEqual(self.commit_in(self.proj, command), 0, command)
        for command in ('cd "$ROOT" && git commit -m x', f"P={other}; cd $P && git commit -m x", f"cd {other} && git status; cd - && git commit -m x",
                        f"(cd {other} && git log -1); git commit -m x"):  # not known where, or back in the project
            self.assertEqual(self.commit_in(self.proj, command), 2, command)
        self.assertEqual(self.commit_in(self.proj, f"(cd {other} && git commit -m x)"), 0)
        for command in ("git -C . commit -m x", "cd src && git commit -m x", "git -c a.b=c commit -m x", "git \\\n  commit -m x"):
            self.assertEqual(self.commit_in(self.proj, command), 2, command)

    def test_only_the_commit_command_counts(self):
        self.page_of_proj("none")
        self.write("src/a.ts", "x\n")
        for command in ("git log --grep commit", "git show HEAD^{commit}", "git commit --dry-run", "git log -1 commit.ts"):
            self.assertEqual(self.commit_in(self.proj, command), 0, command)

    def test_a_project_in_a_folder_of_a_larger_repository(self):
        project = self.folder("app")
        os.makedirs(os.path.join(project, ".claude"))
        os.makedirs(os.path.join(project, "src"))
        for path in (os.path.join(project, ".claude", "session-state.json"), os.path.join(project, "specs", "001-a", "data.json"),
                     os.path.join(self.tmp, "large", "beside.ts")):
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("x\n")
        self.page(project)
        self.assertEqual(self.commit_in(project), 0)
        with open(os.path.join(project, "src", "a.ts"), "w", encoding="utf-8") as handle:
            handle.write("x\n")
        self.assertEqual(self.commit_in(project), 2)
        for mine in ("src/a.ts", "app/src/a.ts"):
            self.page(project, mine)
            self.assertEqual(self.commit_in(project), 0, mine)

    def test_a_wrapper_projects_source_repository_is_judged(self):
        code = os.path.join(self.proj, "code")
        self.repository(code)
        self.write(".claude/project-config.json", json.dumps({"SOURCE_ROOT": "code"}))
        self.write("code/a.ts", "x\n")
        self.page_of_proj("none")
        for cwd in (self.proj, code):
            self.assertEqual(self.commit_in(self.proj, cwd=cwd), 2)
        for mine in ("code/a.ts", "a.ts"):
            self.page_of_proj(mine)
            self.assertEqual(self.commit_in(self.proj), 0, mine)

    def test_a_light_task_in_a_worktree_is_guarded_there(self):
        self.write("a.txt", "x")
        tree = os.path.join(self.tmp, "tree")
        for args in (("add", "a.txt"), ("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x"), ("worktree", "add", "-q", "-b", "spec/001-a", tree)):
            subprocess.run(["git", "-C", self.proj, *args], check=True, capture_output=True)
        os.makedirs(os.path.join(tree, "specs", "001-a"))
        with open(os.path.join(tree, "specs", "001-a", "light-plan.md"), "w", encoding="utf-8") as handle:
            handle.write("# a\n**Status**: Open\n")
        data = {"tool_name": "Write", "tool_input": {"file_path": os.path.join(tree, "src", "a.ts")}, "cwd": tree}
        done = subprocess.run([sys.executable, "-S", HOOK], input=json.dumps(data), capture_output=True, text=True, env={**os.environ, "CLAUDE_PROJECT_DIR": tree})
        self.assertEqual(done.returncode, 2)

    # --- the registration ---

    def command(self):
        groups = [g for g in json.loads(read(FRAGMENT))["hooks"]["PreToolUse"] if "runner-guard.py" in json.dumps(g)]
        self.assertEqual([g["matcher"] for g in groups], ["Edit|Write|NotebookEdit"])
        return groups[0]["hooks"][0]["command"]

    def shell(self, agent="runner"):
        data = {"tool_name": "Write", "tool_input": {"file_path": "src/a.ts"}, "cwd": self.proj, "agent_id": "A1", "agent_type": agent}
        done = subprocess.run(["sh", "-c", self.command()], input=json.dumps(data), capture_output=True, text=True,
                              env={**os.environ, "CLAUDE_PROJECT_DIR": self.proj})
        return done.returncode

    def test_it_is_registered_in_one_place(self):
        self.command()
        self.assertNotIn("hooks:", read(AGENT).split("---", 2)[1])

    def test_only_the_refusal_blocks(self):
        """`python3 <missing file>` exits 2, which would refuse every edit in the project."""
        self.assertEqual(self.shell(), 0)
        shutil.copytree(os.path.dirname(HOOK), os.path.join(self.proj, ".claude", "hooks", "forge"))
        self.assertEqual((self.shell(), self.shell("backend-engineer")), (2, 0))


if __name__ == "__main__":
    unittest.main()
