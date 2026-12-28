"""Tests for .claude/hooks/forge/push-guard.py (stdlib unittest; Python 3.9+).

The rule tables call check_command() in-process with the default config; the activation,
config and output tests run the hook as a subprocess against a throwaway project directory.
Nothing is pushed: the hook only analyses text.

Run: python3 -m unittest discover -s tests/hooks -v
"""
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HOOK = os.path.join(REPO, ".claude", "hooks", "forge", "push-guard.py")
FRAGMENT = os.path.join(REPO, ".claude", "hooks", "forge", "settings-hooks.json")

spec = importlib.util.spec_from_file_location("push_guard", HOOK)
guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guard)

LINE = re.compile(r"^push guard \[G[1-7]\]: [^\n]+\. [^\n]+\.$")

# (command, expected rule or None for allow). Ported from the source guard's table where the
# rule is one of G1-G7; branch names follow the Forge defaults.
ROWS = [
    # --- G1: remote, refspec and destination by name ---
    ("git push origin main", "G1"),
    ("git push origin HEAD:main", "G1"),
    ("git push origin x:refs/heads/main", "G1"),
    ("git push origin refs/heads/main", "G1"),
    ("git push", "G1"),
    ("git push origin", "G1"),
    ("git push -u origin", "G1"),
    ("git push origin HEAD", "G1"),
    ("git push upstream spec/new", "G1"),
    ("git push https://example.com/r.git spec/new", "G1"),
    ("git push --repo=origin spec/new", "G1"),
    ("git push --rep=/x origin spec/new", "G1"),
    ("git push --dry-run origin HEAD:main", "G1"),
    ("git push origin spec/../main", "G1"),
    ('git push origin "$B"', "G1"),
    ("git push origin feature/x", "G1"),
    ("git push origin spec/", "G1"),
    ("git push origin v1.0", "G1"),
    ("git push origin HEAD:backup/x", "G1"),
    ("git send-pack /x main", "G1"),
    ("git http-push /x main", "G1"),
    ("GIT push origin main", "G1"),
    ("Git push origin main", "G1"),
    ("/usr/bin/GIT push origin HEAD:main", "G1"),
    ("env GiT push origin main", "G1"),
    ("git push -u origin spec/new", None),
    ("git push origin HEAD:spec/x", None),
    ("git push --set-upstream origin spec/new", None),
    ("git push --dry-run origin spec/new", None),
    ("git push --no-verify -u origin spec/new", None),
    ("git push origin fix/new", None),
    ("git push origin refactor/new", None),
    ("git push origin chore/new", None),
    ("git push origin refs/heads/spec/new:refs/heads/spec/new", None),
    ("git push -u origin spec/new 2>&1", None),
    ("git push origin HEAD:spec/015-some-feature", None),
    ("Git push origin spec/new", None),
    # --- G2: force ---
    ("git push -f origin spec/new", "G2"),
    ("git push --force origin spec/new", "G2"),
    ("git push --force-with-lease origin spec/new", "G2"),
    ("git push --force-with-lease=spec/new origin spec/new", "G2"),
    ("git push --force-if-includes origin spec/new", "G2"),
    ("git push --force-w origin spec/new", "G2"),
    ("git push origin +spec/new", "G2"),
    ("git push origin +HEAD:spec/x", "G2"),
    ("git push -uf origin spec/new", "G2"),
    # --- G3: tags and bulk pushes ---
    ("git push --tags origin", "G3"),
    ("git push --tag origin spec/new", "G3"),
    ("git push --follow-tags origin spec/new", "G3"),
    ("git push --all origin", "G3"),
    ("git push --branches origin", "G3"),
    ("git push --mirror origin", "G3"),
    ("git push origin HEAD:refs/tags/v1", "G3"),
    ("gh release create v1", "G3"),
    ("gh release upload v1 file", "G3"),
    ("git tag x", None),
    ("git branch backup/x", None),
    ("gh release list", None),
    # --- G4: remote deletion ---
    ("git push -d origin spec/x", "G4"),
    ("git push --delete origin spec/x", "G4"),
    ("git push --dele origin spec/new", "G4"),
    ("git push origin :spec/x", "G4"),
    ("git push --prune origin spec/new", "G4"),
    ("git push --prun origin spec/new", "G4"),
    ("gh pr close 12 -d", "G4"),
    ("gh pr close 12 --delete-branch", "G4"),
    ("gH pr close 12 --delete-branch", "G4"),
    ("gh api -X DELETE repos/o/r/git/refs/heads/spec/x", "G4"),
    ("git branch -D spec/old", None),
    ('gh pr close 12 --comment "Superseded by a new pull request"', None),
    # --- G5: merge, gh api writes, repository and settings writes ---
    ("gh pr merge 12", "G5"),
    ("gh pr merge --auto --squash 12", "G5"),
    ("gh pr -R x merge 12", "G5"),
    ("GH pr merge 12", "G5"),
    ("Gh pr merge --auto 12", "G5"),
    ("gh api -X PUT repos/o/r/pulls/1/merge", "G5"),
    ("gh api -XPUT repos/o/r/x", "G5"),
    ("gh api -iXPUT repos/o/r/pulls/1/merge", "G5"),
    ("gh api --method=put repos/o/r/x", "G5"),
    ("gh api repos/o/r/x -f a=b", "G5"),
    ("gh api repos/o/r/x -F a=b", "G5"),
    ("gh api repos/o/r/x --input body.json", "G5"),
    ('gh api graphql -f query="mutation { x }"', "G5"),
    ("gh api graphql -f query='MUTATION { x }'", "G5"),
    ("gh api graphql -F query=@q.graphql", "G5"),
    ("gh api graphql --input q.json", "G5"),
    ('gh api graphql -f query="$Q"', "G5"),
    ('gh api --method "$M" repos/o/r', "G5"),
    ("gh api -X PATCH repos/o/r/branches/main/protection", "G5"),
    ("gh api -X POST repos/o/r/rulesets", "G5"),
    ("gh api -X DELETE repos/o/r/environments/x", "G5"),
    ("gh api -X GET repos/o/r -X POST", "G5"),
    ("gh repo edit --enable-auto-merge", "G5"),
    ("gh repo delete x", "G5"),
    ("gh repo rename y", "G5"),
    ("gh repo archive", "G5"),
    ("gh secret set X", "G5"),
    ("gh secret list", "G5"),
    ("gh variable set X --body y", "G5"),
    ("gh workflow disable x", "G5"),
    ("gh workflow enable x", "G5"),
    ("gh workflow run deploy.yml", "G5"),
    ("gh -R o/r workflow run deploy -f env=prod", "G5"),
    ("gh run rerun 123", "G5"),
    ("gh run rerun 123 --failed", "G5"),
    ("gh run cancel 123", "G5"),
    ('bash -c "gh workflow run deploy"', "G5"),
    ("gh run watch 123", None),
    ("gh workflow view deploy.yml", None),
    ("gh alias set p 'pr merge'", "G5"),
    ("gh extension install x/y", "G5"),
    ("gh config set editor vim", "G5"),
    ("gh api repos/o/r/branches/main/protection", None),
    ("gh api -X GET repos/o/r/environments/x", None),
    ("gh api repos/o/r --jq .allow_rebase_merge", None),
    ("gh api -X GET search/issues -f q=x", None),
    ("gh api repos/o/r/rulesets", None),
    ("gh api graphql -f query='query { viewer { login } }'", None),
    ("gh pr view 12 --json mergedBy", None),
    ("gh pr create --base main --title x", None),
    ("gh pr checks 12 --watch", None),
    ("gh pr edit 12 --body-file /tmp/body.md", None),
    ("gh repo view", None),
    ("gh repo create x --private", "G5"),
    ("gh gist create notes.md", "G5"),
    ("gh gist list", None),
    ("gh pr review 12 --approve", "G5"),
    ("gh pr review 12 -a", "G5"),
    ("gh pr review 12 -ab lgtm", "G5"),
    ("gh pr review 12 -c -b '-a'", None),
    ("gh pr review 12 -c -b'a safe change'", None),
    ("gh pr review 12 --comment -b 'a question'", None),
    ("git subtree push --prefix=a origin main", "G1"),
    ("git subtree pull --prefix=a origin main", None),
    ("gh run list", None),
    ("gh run view 1 --log", None),
    ("gh workflow list", None),
    ("gh alias list", None),
    ("gh config get git_protocol", None),
    ("gh ruleset list", None),
    # --- G6: credentials and tokens ---
    ("git credential fill", "G6"),
    ("git credential-osxkeychain get", "G6"),
    ("gh auth token", "G6"),
    ("gh auth status -t", "G6"),
    ("gh auth status --show-token", "G6"),
    ("gh auth login", "G6"),
    ("gh auth setup-git", "G6"),
    ("gh auth status", None),
    # --- G7: configuration that re-routes pushes or hooks ---
    ("GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=alias.p GIT_CONFIG_VALUE_0=push "
     "git push origin spec/new", "G7"),
    ("env GIT_CONFIG_COUNT=1 git status", "G7"),
    ("export GIT_CONFIG_COUNT=1; git status", "G7"),
    ("GIT_CONFIG_GLOBAL=/tmp/x git status", "G7"),
    ("git config include.path x", "G7"),
    ("git config core.hooksPath x", "G7"),
    ("git config alias.p push", "G7"),
    ("git config --add remote.origin.push x", "G7"),
    ("git config remote.origin.url x", "G7"),
    ("git config remote.pushDefault upstream", "G7"),
    ("git config branch.spec/x.pushRemote upstream", "G7"),
    ("git config push.default matching", "G7"),
    ("git config set alias.x y", "G7"),
    ("git config --global URL.x.pushInsteadOf y", "G7"),
    ("git -c alias.p=push p origin x", "G7"),
    ("git -c core.hooksPath=/x status", "G7"),
    ("git -ccore.hooksPath=/x status", "G7"),
    ("git --config-env=alias.p=VAR status", "G7"),
    ("git remote set-url origin x", "G7"),
    ("git remote add x y", "G7"),
    ("git remote rename a b", "G7"),
    ("git config user.name", None),
    ("git config user.name x", None),
    ("git config --get remote.origin.url", None),
    ("git remote -v", None),
    ("git -c color.ui=never log", None),
    ("GIT_CONFIG_COUNT=1 echo x", None),
    # --- wrappers, nesting and env-prefixed commands ---
    ("rtk git push origin main", "G1"),
    ("rtk proxy git push origin main", "G1"),
    ('bash -c "git push origin main"', "G1"),
    ('bash -c -l "git push origin main"', "G1"),
    ("bash -c 'bash -c \"git push origin main\"'", "G1"),
    ('sh -c "gh pr merge 3"', "G5"),
    ('env -S "git push origin main"', "G1"),
    ("eval git push origin main", "G1"),
    ("echo spec/x | xargs git push origin", "G1"),
    ("git -C /y push origin main", "G1"),
    ("git -C /y push --force origin spec/x", "G2"),
    ("git -C /y push -u origin spec/x", None),
    ("git --git-dir=/y/.git push origin spec/x", None),
    ("sudo git push origin main", "G1"),
    ("env FOO=1 git push origin main", "G1"),
    ("VAR=1 git push origin main", "G1"),
    ("FOO=1 BAR=2 git push -u origin spec/x", None),
    ("timeout 5 git push origin main", "G1"),
    ("nohup git push -f origin spec/x", "G2"),
    ("command git push origin main", "G1"),
    ("pnpm exec git push origin main", "G1"),
    ('npx sh -c "git push origin main"', "G1"),
    ('echo "git push origin main" | bash', "G1"),
    ("bash <<EOF\ngit push origin main\nEOF", "G1"),
    ('bash <<< "git push origin main"', "G1"),
    ("sh <<<'gh pr merge 3'", "G5"),
    ("X=git; $X push origin main", "G1"),
    ('g=git; FOO="$X" $g push origin main', "G1"),
    ("$G push origin main", "G1"),
    ("$(echo gh) pr merge 1", "G1"),
    ("echo $(git push origin main)", "G1"),
    ("echo `git push origin main`", "G1"),
    ("true && git push origin main", "G1"),
    ("git status; git push origin main", "G1"),
    ("git add -A && git commit -m x && git push -u origin spec/x", None),
    ("git status | cat && git push origin main", "G1"),
    ("if true; then git push origin main; fi", "G1"),
    ("rtk gh pr merge 3", "G5"),
    ('cat <<< "git push origin main"', None),
    ('FOO="$X" git status', None),
    ('GIT_AUTHOR_DATE="$d" git commit -m x', None),
    ("rtk git status", None),
    ('bash -c "git status"', None),
    ("echo hi | xargs echo", None),
    ("pnpm install", None),
    ("npm run build", None),
    # --- text that only mentions commands ---
    ('git commit -m "git push origin main"', None),
    ("git commit -m \"$(cat <<'EOF'\nfix: don't git push origin main\nEOF\n)\"", None),
    ('echo "gh pr merge 1"', None),
    ("cat <<EOF\ngit push origin main\nEOF", None),
    ("echo 'git push origin main' # git push origin main", None),
    # --- ordinary work ---
    ("git status", None),
    ("git log --oneline -5", None),
    ("git diff HEAD~1", None),
    ("git checkout -b spec/x", None),
    ('git commit -m "feat: x"', None),
    ("gh pr view 12", None),
    ("gh pr list", None),
    ("cd /tmp && git status", None),
    ("git fetch origin", None),
    ("git worktree list", None),
    ("git log --format='%H %s' | head", None),
    ("git merge --ff-only x", None),
    ("ls -la | head", None),
    ("$EDITOR file.txt", None),
    # --- unlisted wrappers: the words from a literal git/gh word are analysed ---
    ("find . -exec git push origin main \\;", "G1"),
    ("find . -exec git push -f origin spec/x {} +", "G2"),
    ("find . -name x -exec git status \\;", None),
    ("setsid git push origin main", "G1"),
    ("setsid git status", None),
    ("watch git push origin main", "G1"),
    ("watch 'git push origin main'", "G1"),
    ("watch -n 5 'gh pr checks 1'", None),
    ("arch -arm64 git push origin main", "G1"),
    ("arch -arm64 git push -u origin spec/x", None),
    ("ionice -c 3 git push origin main", "G1"),
    ("flock /tmp/l git push origin main", "G1"),
    ("flock /tmp/l -c 'git push origin main'", "G1"),
    ("su -c 'git push origin main' me", "G1"),
    ("su me -c 'git status'", None),
    ("script -q -c 'gh pr merge 1' /dev/null", "G5"),
    ("script -q /dev/null git push origin main", "G1"),
    ("parallel 'git push origin {}' ::: main", "G1"),
    ("chronic git push origin main", "G1"),
    ("chronic git push -u origin fix/x", None),
    ("python3 -m unittest discover -s tests", None),
    ("make test", None),
    ("echo git push origin main", None),
    ('grep -rn "git push origin main" docs', None),
    # --- unquoted heredoc bodies expand substitutions for any receiving command ---
    ("cat <<EOF\n$(git push origin main)\nEOF", "G1"),
    ("cat > notes.txt <<EOF\nx `gh pr merge 1` y\nEOF", "G5"),
    ("cat <<-EOF\n\t$(git push --force origin spec/x)\n\tEOF", "G2"),
    ("cat <<'EOF'\n$(git push origin main)\nEOF", None),
    ('cat <<"EOF"\n$(git push origin main)\nEOF', None),
    ("cat <<\\EOF\n$(git push origin main)\nEOF", None),
    ("cat <<EOF\nbranch: $(git log -1 --format=%h)\nEOF", None),
    # --- xargs supplying git or gh operands ---
    ("echo push origin main | xargs git", "G1"),
    ("echo origin main | xargs git push", "G1"),
    ("echo push | xargs git config alias.p", "G1"),
    ("echo 3 | xargs gh pr", "G5"),
    ("echo 3 | xargs gh pr close", "G5"),
    ("echo repos/o/r | xargs gh api", "G5"),
    ("echo 3 | xargs gh pr view", None),
    ("echo f | xargs git add", None),
    # --- non-literal gh group or verb ---
    ("V=merge; gh pr $V 3", "G5"),
    ("G=pr; gh $G merge 3", "G5"),
    ('gh pr view "$N"', None),
    ('gh api "repos/$O/r/pulls"', None),
    # --- shell options after -c ---
    ("bash -c -o pipefail 'git push origin main'", "G1"),
    ("bash -o pipefail -c 'git push origin main'", "G1"),
    ("bash -c -e 'gh pr merge 1'", "G5"),
    ("bash -ec -o pipefail 'git status'", None),
    # --- remote rewrites, keys, labels, run deletion, credential and tracking config ---
    ("gh repo sync", "G4"),
    ("gh repo sync o/r --force", "G4"),
    ("gh repo deploy-key add k.pub", "G6"),
    ("gh ssh-key add k.pub", "G6"),
    ("gh repo deploy-key list", None),
    ("gh ssh-key list", None),
    ("gh label create x", "G5"),
    ("gh label edit x", "G5"),
    ("gh label delete x", "G5"),
    ("gh label list", None),
    ("gh run delete 1", "G5"),
    ('git config core.sshCommand "ssh -i k"', "G7"),
    ("git config credential.helper store", "G7"),
    ("git config credential.https://example.com.helper x", "G7"),
    ("git config branch.spec/x.remote upstream", "G7"),
    ("git config branch.spec/x.merge refs/heads/main", "G7"),
    ("git -c core.sshCommand=x push origin spec/x", "G7"),
    ("git config core.editor vim", None),
    ("git config credential.username x", None),
    # --- the word pre-filter ignores -, . and / adjacency ---
    ("$PY tests/hooks/test-push-guard.py", None),
    ("$PY scripts/git-config-check.py", None),
    ("$PY .git/hooks/pre-commit", None),
    ("$X push origin main", "G1"),
    ("$X /usr/bin/git status", "G1"),
    # --- HEAD without a resolvable directory ---
    ("git push -u origin HEAD", "G1"),
    ('git push -u origin "$(git branch --show-current)"', "G1"),
]


def deny_of(command, cfg=None):
    """The Deny the guard raises for command, or None when it allows."""
    try:
        guard.check_command(command, cfg or guard.Config())
    except guard.Deny as d:
        return d
    return None


class RuleTableTest(unittest.TestCase):
    def test_rows(self):
        cfg = guard.Config()
        for command, rule in ROWS:
            with self.subTest(command=command):
                d = deny_of(command, cfg)
                self.assertEqual(d.rule if d else None, rule)
                if d:
                    line = d.line(cfg)
                    self.assertRegex(line, LINE)
                    self.assertIn("_autonomous-mode.md", line)
                    self.assertIn("only the user merges, force-pushes, tags or changes settings",
                                  line)

    def test_every_rule_has_allow_and_deny_rows(self):
        rules = {r for _c, r in ROWS if r}
        self.assertEqual(rules, {"G1", "G2", "G3", "G4", "G5", "G6", "G7"})
        self.assertTrue(any(r is None for _c, r in ROWS))

    def test_nesting_deeper_than_limit_is_refused(self):
        cmd = "git push origin main"
        for _ in range(guard.MAX_DEPTH + 2):
            cmd = "bash -c %s" % json.dumps(cmd)
        d = deny_of(cmd)
        self.assertIsNotNone(d)
        self.assertEqual(d.rule, "G1")


def git(cwd, *args):
    """Run git in a fixture repository (no global or system config)."""
    env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull)
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com"] + list(args),
                   cwd=cwd, env=env, check=True, capture_output=True)


class CurrentBranchTest(unittest.TestCase):
    """HEAD and `$(git branch --show-current)` refspecs resolve to the checked-out branch."""

    @classmethod
    def setUpClass(cls):
        cls.base = os.path.realpath(tempfile.mkdtemp(prefix="push-guard-git-"))
        cls.repos = {}
        for name, branch in (("spec", "spec/x"), ("main", None), ("detached", "detached")):
            d = os.path.join(cls.base, name)
            os.makedirs(d)
            git(d, "init", "-q", "-b", "main")
            git(d, "commit", "-q", "--allow-empty", "-m", "root")
            if branch == "detached":
                git(d, "checkout", "-q", "--detach")
            elif branch:
                git(d, "checkout", "-q", "-b", branch)
            cls.repos[name] = d
        cls.repos["none"] = os.path.join(cls.base, "not-a-repo")
        os.makedirs(cls.repos["none"])

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.base, True)

    def rule(self, command, where):
        try:
            guard.check_command(command, guard.Config(), self.repos[where])
        except guard.Deny as d:
            return d.rule, d.refused
        return None, ""

    def test_allowed_current_branch(self):
        for cmd in ("git push -u origin HEAD", "git push origin HEAD",
                    'git push -u origin "$(git branch --show-current)"',
                    "git push origin $(git rev-parse --abbrev-ref HEAD)",
                    'git push origin "$(git symbolic-ref --short HEAD)"',
                    "git push -u origin `git branch --show-current`",
                    "git -C %s push origin HEAD" % self.repos["spec"],
                    "cd %s && git push origin HEAD" % self.repos["spec"]):
            with self.subTest(command=cmd):
                where = "main" if self.repos["spec"] in cmd else "spec"
                self.assertEqual(self.rule(cmd, where), (None, ""))

    def test_denied_current_branch(self):
        cases = [("git push origin HEAD", "main", "default branch"),
                 ('git push -u origin "$(git branch --show-current)"', "main", "default branch"),
                 ("git -C %s push origin HEAD" % self.repos["main"], "spec", "default branch"),
                 ("cd %s && git push origin HEAD" % self.repos["main"], "spec", "default branch"),
                 ("git push origin HEAD", "detached", "detached"),
                 ("git push origin HEAD", "none", "could not be resolved"),
                 ("cd ~/x && git push origin HEAD", "spec", "cannot be determined"),
                 ("git --git-dir=/x/.git push origin HEAD", "spec", "cannot be determined"),
                 ("GIT_DIR=/x/.git git push origin HEAD", "spec", "cannot be determined"),
                 ('git push origin "$(git branch)"', "spec", "not a literal"),
                 ("git push -f origin HEAD", "spec", "force"),
                 ("git push", "spec", "without an explicit remote")]
        for cmd, where, text in cases:
            with self.subTest(command=cmd):
                rule, refused = self.rule(cmd, where)
                self.assertIn(rule, ("G1", "G2"))
                self.assertIn(text, refused)

    def test_hook_uses_payload_cwd(self):
        stdin = json.dumps({"tool_name": "Bash", "cwd": self.repos["spec"],
                            "tool_input": {"command": "git push -u origin HEAD"}})
        env = dict(os.environ, FORGE_PUSH_GUARD="1")
        proc = subprocess.run([sys.executable, HOOK], input=stdin, capture_output=True,
                              text=True, env=env, timeout=30)
        self.assertEqual((proc.returncode, proc.stderr), (0, ""))
        stdin = stdin.replace(self.repos["spec"], self.repos["main"])
        proc = subprocess.run([sys.executable, HOOK], input=stdin, capture_output=True,
                              text=True, env=env, timeout=30)
        self.assertEqual(proc.returncode, 2)


class ConfigTest(unittest.TestCase):
    def test_remote_from_config(self):
        cfg = guard.Config(remote="upstream")
        self.assertIsNone(deny_of("git push -u upstream spec/x", cfg))
        self.assertEqual(deny_of("git push -u origin spec/x", cfg).rule, "G1")
        self.assertIn("git push -u upstream <branch>", deny_of("git push", cfg).line(cfg))

    def test_prefixes_from_config(self):
        cfg = guard.Config(prefixes=guard.parse_prefixes("feat/ hotfix/"))
        self.assertIsNone(deny_of("git push origin HEAD:feat/x", cfg))
        self.assertIsNone(deny_of("git push origin hotfix/y", cfg))
        self.assertEqual(deny_of("git push origin spec/x", cfg).rule, "G1")

    def test_default_branch_is_never_a_destination(self):
        cfg = guard.Config(prefixes=("release/",), default_branch="release/main")
        self.assertIsNone(deny_of("git push origin release/1.2", cfg))
        d = deny_of("git push origin HEAD:release/main", cfg)
        self.assertEqual(d.rule, "G1")
        self.assertIn("default branch", d.refused)

    def test_parse_prefixes(self):
        self.assertEqual(guard.parse_prefixes("a/  b/ "), ("a/", "b/"))
        self.assertEqual(guard.parse_prefixes(["a/", " b/", 3]), ("a/", "b/"))
        self.assertEqual(guard.parse_prefixes(""), guard.DEFAULT_PREFIXES)
        self.assertEqual(guard.parse_prefixes(None), guard.DEFAULT_PREFIXES)
        self.assertEqual(guard.parse_prefixes({"a": 1}), guard.DEFAULT_PREFIXES)
        self.assertEqual(guard.DEFAULT_PREFIXES, ("spec/", "fix/", "refactor/", "chore/"))


class HookProcessTest(unittest.TestCase):
    def setUp(self):
        self.project = tempfile.mkdtemp(prefix="push-guard-")
        self.addCleanup(shutil.rmtree, self.project, True)
        os.makedirs(os.path.join(self.project, ".claude"))

    def config(self, data=None, raw=None):
        with open(os.path.join(self.project, ".claude", "project-config.json"), "w") as f:
            f.write(raw if raw is not None else json.dumps(data))

    def run_hook(self, command=None, stdin=None, tool="Bash", cwd=None, project_env=True,
                 **env):
        full = {k: v for k, v in os.environ.items()
                if k not in ("FORGE_PUSH_GUARD", "CLAUDE_PROJECT_DIR")}
        if project_env:
            full["CLAUDE_PROJECT_DIR"] = self.project
        full.update(env)
        if stdin is None:
            stdin = json.dumps({"tool_name": tool, "tool_input": {"command": command},
                                "cwd": cwd or self.project})
        proc = subprocess.run([sys.executable, HOOK], input=stdin, capture_output=True,
                              text=True, env=full, timeout=30)
        return proc.returncode, proc.stderr, proc.stdout

    def test_autonomous_denies_with_one_line(self):
        self.config({"DELIVERY_MODE": "autonomous"})
        code, err, out = self.run_hook("git push origin main")
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertEqual(len(err.splitlines()), 1)
        self.assertRegex(err.strip(), LINE)
        self.assertTrue(err.startswith("push guard [G1]: "))

    def test_autonomous_allows_feature_branch(self):
        self.config({"DELIVERY_MODE": "autonomous"})
        self.assertEqual(self.run_hook("git push -u origin spec/x"), (0, "", ""))

    def test_the_clients_repository_is_never_pushed_by_agents(self):
        client = os.path.join(self.project, "client")
        os.makedirs(os.path.join(client, "src"))
        config = {"DELIVERY_MODE": "autonomous", "SOURCE_ROOT": "client", "PUSH_BRANCH_PREFIXES": "spec/ feature/"}
        self.config(config)
        self.assertEqual(self.run_hook("git -C client push origin spec/x")[0], 0)  # a folder of the same repository
        git(client, "init", "-q", "-b", "main")
        for command, cwd in (("git -C client push origin spec/x", None), ("cd client && git push origin feature/K-1", None),
                             ("git push origin feature/K-1", os.path.join(client, "src")), ("cd client && gh pr create --fill", None)):
            code, err, _out = self.run_hook(command, cwd=cwd)
            self.assertEqual((code, err.startswith("push guard [G8]: ")), (2, True), command)
        git(client, "commit", "-q", "--allow-empty", "-m", "root")
        git(client, "remote", "add", "origin", "git@host.example:Org/Client.git")
        git(client, "worktree", "add", "-q", "-b", "wt", os.path.join(self.project, "linked"))
        for command in ("git -C linked push origin spec/x", "env -C client git push origin spec/x", 'git -C "$PWD/client" push origin spec/x',
                        "git --git-dir=client/.git push origin spec/x", "gh pr create -R org/client --fill", "gh pr create --repo=org/client"):
            self.assertEqual(self.run_hook(command)[1][:16], "push guard [G8]:", command)
        for command in ("git push origin spec/x", "gh pr create --fill", "gh pr create -R org/wrapper --fill", "env -C client ls && git push origin spec/x"):
            self.assertEqual(self.run_hook(command), (0, "", ""), command)
        self.config(dict(config, SOURCE_ROOT="./"))
        git(self.project, "init", "-q", "-b", "main")
        self.assertEqual(self.run_hook("git push origin spec/x"), (0, "", ""))
        self.config(dict(config, SOURCE_REPO_PUSH="allow"))
        self.assertEqual(self.run_hook("git -C client push origin feature/K-1"), (0, "", ""))
        self.assertEqual(self.run_hook("git -C client push origin main")[0], 2)

    def test_interactive_is_inactive(self):
        self.config({"DELIVERY_MODE": "interactive"})
        self.assertEqual(self.run_hook("git push --force origin main"), (0, "", ""))

    def test_missing_config_is_inactive(self):
        self.assertEqual(self.run_hook("gh pr merge 1"), (0, "", ""))

    def test_a_damaged_config_is_a_failure(self):
        for raw in ("{not json", '["autonomous"]', ""):
            self.config(raw=raw)
            code, err, _ = self.run_hook("ls")
            self.assertEqual((code, len(err.splitlines())), (1, 1), raw)
            self.assertIn("project-config.json is not a readable JSON object", err)
        self.assertEqual(self.run_hook("ls", FORGE_PUSH_GUARD="1")[0], 0)  # forced on: the defaults hold

    def test_a_mode_that_is_no_text_is_inactive(self):
        self.config({"DELIVERY_MODE": 1})
        self.assertEqual(self.run_hook("gh pr merge 1"), (0, "", ""))

    def test_env_forces_on(self):
        self.config({"DELIVERY_MODE": "interactive"})
        code, err, _ = self.run_hook("gh pr merge 1", FORGE_PUSH_GUARD="1")
        self.assertEqual(code, 2)
        self.assertTrue(err.startswith("push guard [G5]: "))

    def test_env_forces_on_without_config_uses_defaults(self):
        code, err, _ = self.run_hook("git push origin main", FORGE_PUSH_GUARD="1")
        self.assertEqual(code, 2)
        self.assertIn("spec/* fix/* refactor/* chore/*", err)
        code, _, _ = self.run_hook("git push origin refactor/x", FORGE_PUSH_GUARD="1")
        self.assertEqual(code, 0)

    def test_env_forces_off(self):
        self.config({"DELIVERY_MODE": "autonomous"})
        self.assertEqual(self.run_hook("git push --force origin main", FORGE_PUSH_GUARD="0"),
                         (0, "", ""))

    def test_config_values_are_strings(self):
        self.config({"DELIVERY_MODE": "autonomous", "PUSH_REMOTE": "fork",
                     "PUSH_BRANCH_PREFIXES": "feat/ docs/", "DEFAULT_BRANCH": "develop"})
        self.assertEqual(self.run_hook("git push -u fork feat/x")[0], 0)
        self.assertEqual(self.run_hook("git push -u fork docs/y")[0], 0)
        code, err, _ = self.run_hook("git push -u origin feat/x")
        self.assertEqual(code, 2)
        self.assertIn("only fork is allowed", err)
        self.assertEqual(self.run_hook("git push fork spec/x")[0], 2)
        self.assertEqual(self.run_hook("git push fork HEAD:develop")[0], 2)

    def test_prefixes_as_json_list(self):
        self.config({"DELIVERY_MODE": "autonomous", "PUSH_BRANCH_PREFIXES": ["feat/"]})
        self.assertEqual(self.run_hook("git push origin feat/x")[0], 0)
        self.assertEqual(self.run_hook("git push origin spec/x")[0], 2)

    def test_blank_values_fall_back_to_defaults(self):
        self.config({"DELIVERY_MODE": "autonomous", "PUSH_REMOTE": " ",
                     "PUSH_BRANCH_PREFIXES": "", "DEFAULT_BRANCH": ""})
        self.assertEqual(self.run_hook("git push origin chore/x")[0], 0)
        self.assertEqual(self.run_hook("git push origin main")[0], 2)

    def test_config_found_walking_up_to_git_toplevel(self):
        self.config({"DELIVERY_MODE": "autonomous"})
        os.makedirs(os.path.join(self.project, ".git"))
        sub = os.path.join(self.project, "a", "b")
        os.makedirs(sub)
        code, err, _ = self.run_hook("gh pr merge 1", cwd=sub, project_env=False)
        self.assertEqual(code, 2)
        self.assertTrue(err.startswith("push guard [G5]: "))

    def test_config_above_git_toplevel_is_ignored(self):
        self.config({"DELIVERY_MODE": "autonomous"})
        inner = os.path.join(self.project, "inner")
        os.makedirs(os.path.join(inner, ".git"))
        self.assertEqual(self.run_hook("gh pr merge 1", cwd=inner, project_env=False),
                         (0, "", ""))

    def test_other_tools_are_allowed_and_a_bad_payload_is_a_failure(self):
        self.config({"DELIVERY_MODE": "autonomous"})
        self.assertEqual(self.run_hook("git push origin main", tool="Write")[0], 0)
        self.assertEqual(self.run_hook("git push origin main", tool="Monitor")[0], 2)
        for payload in ("not json", "git push origin main {", "[1]"):
            code, err, _ = self.run_hook(stdin=payload)
            self.assertEqual((code, err.startswith("push guard failed: ")), (1, True), payload)
        bad = json.dumps({"tool_name": "Bash", "tool_input": "git push origin main"})
        self.assertEqual(self.run_hook(stdin=bad)[0], 0)
        self.assertEqual(self.run_hook("")[0], 0)

    def test_unparsable_guarded_command_is_denied(self):
        self.config({"DELIVERY_MODE": "autonomous"})
        for cmd in ('git push origin "main', "gh pr merge 'x", "git push origin main; echo $("):
            with self.subTest(command=cmd):
                code, err, _ = self.run_hook(cmd)
                self.assertEqual(code, 2)
                self.assertTrue(err.startswith("push guard [G1]: "))
        self.assertEqual(self.run_hook('echo "unbalanced')[0], 0)


class InternalErrorTest(unittest.TestCase):
    def run_main(self, stdin):
        err = io.StringIO()
        with mock.patch.object(sys, "stdin", io.StringIO(stdin)), \
                mock.patch.object(sys, "stderr", err):
            code = guard.main()
        return code, err.getvalue()

    def payload(self, command):
        return json.dumps({"tool_name": "Bash", "tool_input": {"command": command}})

    def test_crash_in_analysis_is_a_failure(self):
        with mock.patch.dict(os.environ, {"FORGE_PUSH_GUARD": "1"}), \
                mock.patch.object(guard, "analyse_text", side_effect=RuntimeError("bug")):
            self.assertEqual(self.run_main(self.payload("git push origin main")), (1, "push guard failed: RuntimeError: bug\n"))

    def test_an_analysis_that_never_ends_is_a_failure(self):
        with mock.patch.dict(os.environ, {"FORGE_PUSH_GUARD": "1"}), mock.patch.object(guard, "DEADLINE", 1), \
                mock.patch.object(guard, "analyse_text", side_effect=lambda *_: time.sleep(20)):
            self.assertEqual(self.run_main(self.payload("ls")), (1, "push guard failed: RuntimeError: no answer after 1 seconds\n"))

    def test_crash_in_settings_is_a_failure(self):
        with mock.patch.object(guard, "settings", side_effect=KeyError("x")):
            self.assertEqual(self.run_main(self.payload("gh pr merge 1"))[0], 1)

    def test_main_denies_in_process(self):
        with mock.patch.dict(os.environ, {"FORGE_PUSH_GUARD": "1"}):
            code, err = self.run_main(self.payload("gh pr merge 1"))
        self.assertEqual(code, 2)
        self.assertTrue(err.startswith("push guard [G5]: "))


class RegistrationTest(unittest.TestCase):
    def test_fragment_registers_the_guard(self):
        with open(FRAGMENT) as f:
            hooks = json.load(f)["hooks"]
        entries = [h for group in hooks.get("PreToolUse", []) if group.get("matcher") == "Bash|Monitor"
                   for h in group["hooks"]]
        found = [h for h in entries if "push-guard.py" in h.get("command", "")]
        self.assertEqual(len(found), 1)
        hook = found[0]
        self.assertEqual(hook["type"], "command")
        self.assertIn('"$CLAUDE_PROJECT_DIR/.claude/hooks/forge/push-guard.py"', hook["command"])
        self.assertEqual(hook["timeout"], 10)
        self.assertLess(guard.DEADLINE, hook["timeout"])
        self.assertNotIn("onFailure", hook)  # it would block an interactive project at the timeout


class HookEntryTest(unittest.TestCase):
    """The command of the hook entry, run by the shell as Claude Code does, in a project with its own copy of the guard."""

    PUSH = json.dumps({"tool_name": "Bash", "tool_input": {"command": "git push origin main"}})
    HARMLESS = json.dumps({"tool_name": "Bash", "tool_input": {"command": "ls"}})

    def setUp(self):
        self.project = tempfile.mkdtemp(prefix="push guard ")  # a space: the entry has to quote its paths
        self.addCleanup(shutil.rmtree, self.project, True)
        self.hooks = os.path.join(self.project, ".claude", "hooks", "forge")
        os.makedirs(self.hooks)
        for name in ("push-guard.py", "forge_config.py"):
            shutil.copy(os.path.join(os.path.dirname(HOOK), name), self.hooks)
        with open(FRAGMENT) as f:
            self.command = next(h["command"] for group in json.load(f)["hooks"]["PreToolUse"] for h in group["hooks"]
                                if "push-guard.py" in h["command"])

    def config(self, raw):
        with open(os.path.join(self.project, ".claude", "project-config.json"), "wb") as f:
            f.write(raw)

    def python(self, body):
        """A `python3` of our own first on the PATH; returns that PATH."""
        folder = os.path.join(self.project, "bin")
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, "python3")
        with open(path, "w") as f:
            f.write("#!/bin/sh\n" + body + "\n")
        os.chmod(path, 0o755)
        return folder + os.pathsep + os.environ["PATH"]

    def run_entry(self, payload=None, **env):
        full = {k: v for k, v in os.environ.items() if k != "FORGE_PUSH_GUARD"}
        full.update({"CLAUDE_PROJECT_DIR": self.project, "PYTHONDONTWRITEBYTECODE": "1"}, **env)
        done = subprocess.run(["/bin/sh", "-c", self.command], input=payload or self.HARMLESS, capture_output=True, text=True, env=full, timeout=30)
        self.assertEqual(done.stdout, "")
        return done.returncode, done.stderr

    def broken(self):
        """(name, what breaks it, the environment for it), one after another."""
        yield "crash", lambda: self.write("raise SystemExit(1)"), {}
        yield "syntax", lambda: self.write("def ("), {}
        yield "killed", lambda: None, {"PATH": self.python("kill -9 $$")}
        yield "no interpreter", lambda: None, {"PATH": self.python("exit 127")}
        yield "script cannot be opened", lambda: os.remove(os.path.join(self.hooks, "push-guard.py")), {}

    def write(self, text):
        with open(os.path.join(self.hooks, "push-guard.py"), "w") as f:
            f.write(text)

    def test_autonomous_the_guard_answers(self):
        for raw in (b'{"DELIVERY_MODE": "autonomous"}', b'{\n  "DELIVERY_MODE" :\n " Autonomous "\n}', b'{"X": "\xc3\xa9\xff", "DELIVERY_MODE":"autonomous"}'):
            self.config(raw)
            code, err = self.run_entry(self.PUSH)
            self.assertEqual(code, 2, raw)
        self.config(b'{"DELIVERY_MODE": "autonomous"}')
        refusal = self.run_entry(self.PUSH)[1]
        self.assertEqual((refusal[:16], len(refusal.splitlines())), ("push guard [G1]:", 1))
        self.assertEqual(self.run_entry(), (0, ""))

    def test_autonomous_a_failure_blocks(self):
        self.config(b'{"DELIVERY_MODE": "autonomous"}')
        for name, breaks, env in self.broken():
            with self.subTest(name):
                breaks()
                code, err = self.run_entry(**env)
                self.assertEqual(code, 2)
                self.assertIn("push guard: it could not check this command", err)
        self.assertIn("can't open file", err)  # Python's own exit code 2

    def test_autonomous_a_damaged_config_blocks(self):
        self.config(b'{"DELIVERY_MODE": "autonomous", ')
        code, err = self.run_entry()
        self.assertEqual(code, 2)
        self.assertIn("could not check this command", err)
        self.assertIn("project-config.json is not a readable JSON object", err)

    def test_interactive_is_never_blocked_and_starts_no_python(self):
        for raw in (b'{"DELIVERY_MODE": "interactive"}', b"{}", b"", b'{"DELIVERY_MODE": "interactive", ', b"\xff\xfe",
                    b'{"NOTE": "set \\"DELIVERY_MODE\\": \\"autonomous\\" later"}', None):
            if raw is not None:
                self.config(raw)
            else:
                os.remove(os.path.join(self.project, ".claude", "project-config.json"))
            self.assertEqual(self.run_entry(self.PUSH, PATH=self.python("exit 2")), (0, ""), raw)
        for name, breaks, env in self.broken():
            with self.subTest(name):
                breaks()
                self.assertEqual(self.run_entry(self.PUSH, **env), (0, ""))

    def test_the_environment_switch(self):
        self.config(b'{"DELIVERY_MODE": "interactive"}')
        self.assertEqual(self.run_entry(self.PUSH, FORGE_PUSH_GUARD="1")[0], 2)
        self.config(b'{"DELIVERY_MODE": "autonomous"}')
        self.assertEqual(self.run_entry(self.PUSH, FORGE_PUSH_GUARD="0", PATH=self.python("exit 1")), (0, ""))


if __name__ == "__main__":
    unittest.main()
