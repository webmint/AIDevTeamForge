#!/usr/bin/env python3
"""The state of the code: what changed since a report was written, and whether a check already passed on this very code.

`/frg:review` and `/frg:verify` write into their reports which code they saw (`mark`). A later run asks `since` and
looks only at what changed. `gate.sh` writes down, for each build and test run, the code it ran on (`start`, `record`);
`gate.sh --reuse` skips a run when the last run of the same command on the same code passed (`passed`).

Usage:
  python3 scripts/forge/code-state.py mark [--base <ref>]
      Prints `commit <hash>, base <hash>, code <hash>` for the repository that holds the product code (in a wrapper project
      the source repository). `--base`: the commit the feature is compared with (default: the merge base with the binding's
      ref or the default branch); `none` when there is none. Uncommitted and untracked files count in `code`.
  python3 scripts/forge/code-state.py since <report> [--base <ref>]
      Reads the first `**Reviewed**:` or `**Verified**:` line of the report. Prints one of:
        `same: ...`                          the code is byte for byte what the report saw;
        `changed since <commit>: <n> files`  then one path per line, relative to the repository of the product code, without
                                             Forge's own folders; `git diff <commit>` there is the change. After a rebase
                                             <commit> is the one that holds the same changes as the reviewed one;
        `full: <reason>`                     nothing can be said: look at everything (an older report without the line, a
                                             commit that is gone, a rebase that changed the reviewed changes).
  python3 scripts/forge/code-state.py start --log-dir <dir> --name <gate> --dir <run directory> -- <command>
      Notes that the run began and prints `<whole> <code>`, the two hashes `record` needs; `unknown: <reason>` (exit 1).
  python3 scripts/forge/code-state.py record --log-dir <dir> --name <gate> --dir <run directory> --exit <n> --tree "<whole> <code>" -- <command>
  python3 scripts/forge/code-state.py passed --log-dir <dir> --dir <run directory> -- <command>
      Exits 0 and prints the gate and the time of the run that proves the pass; otherwise exit 1 with the reason.
      These three are for `gate.sh`.

The code hash covers every file of the workspace and, in a wrapper project, of the source repository: path, mode and
content, committed or not, untracked files included, whoever changed them. It leaves out what Forge itself writes between two
checks: `specs/`, `bugs/`, `.claude/memory/` and the session files in `.claude/`.

A pass counts again only when all of this holds; in any doubt the check runs:
  - the command is the same, word for word, in the same directory: a part of the tests proves nothing for all of them, and a
    run without a build tool's cache-bypass flag nothing for one with it;
  - its last run on this code ended with exit 0. A run that failed, was stopped or never ended is the last run too;
  - no file changed during that run;
  - the files that .gitignore covers (installed packages, `.env`, generated code, build output) are untouched since: path,
    size and time of change. Only caches and test reports (CACHES) may differ: they are no input;
  - the environment variables are the same but for those of the terminal and the session: another `PATH` is another tool;
  - only code counts, or Forge's records are the same too: when they differ, no file of the project may name their folders
    or collect Markdown files by a pattern, or a test may read them;
  - the command neither lints nor formats: such a command reads whatever lies in the tree, so it is never recorded.
There is no answer (`unknown`, never a guess) when git is told to ignore changes of a file (`assume-unchanged`,
`skip-worktree`), when a submodule or another repository inside has changes, and above MAX_IGNORED ignored files.
A service outside the machine's files (a database, an API) is not seen: do not pass `--reuse` for a check of one, nor for
a run that has to show a test failing.

Exit codes: 0 done; 1 `start`: unknown, `passed`: no proof; 2 bad input or git failed.
Python 3.9+, standard library only.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import re
import stat
import sys
from typing import Dict, List, Optional, Sequence, Tuple

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import git_read  # noqa: E402  (sibling module; path set above)
import quality_profile  # noqa: E402

RECORDS = ("specs/", "bugs/", ".claude/memory/", ".claude/session-state.md", ".claude/wip.md", ".claude/delivery-status.md")
# As `/frg:review` PHASE 1 step 6 leaves them out of a standalone project's changed files.
NOT_CODE = ("specs", "bugs", "research", "audits", "decompositions", ".claude", "CLAUDE.md", "constitution.md")
LINE = re.compile(r"(?m)^\*\*(?:Reviewed|Verified)\*\*:.*?commit ([0-9a-f]{7,64}), base ([0-9a-f]{7,64}|none), code ([0-9a-f]{16})\b")
READS_TREE = re.compile(r"lint|format|prettier|\bfmt\b", re.I)
NAMES_RECORDS = r"(^|[^A-Za-z0-9_-])(specs|bugs)[/'\"`]|\.claude/memory"
COLLECTS_MARKDOWN = r"\*\.mdx?|\*\.(\{|\()[^})]*md"
FORGE_FILES = (":(exclude,top)specs", ":(exclude,top)bugs", ":(exclude,top).claude", ":(exclude,top)scripts/forge",
               ":(exclude,top,glob)**/*.md", ":(exclude,top,glob)**/.*ignore")
CONFIG_FILES = tuple(f":(exclude,top,glob)**/*.{kind}" for kind in ("json", "yml", "yaml", "toml"))
CACHES = re.compile(r"(^|/)(\.cache|\.turbo|\.eslintcache|\.stylelintcache|\.pytest_cache|\.mypy_cache|\.ruff_cache|__pycache__|\.nyc_output|"
                    r"coverage|test-results|playwright-report|\.gate-logs|\.DS_Store)(/|$)|\.tsbuildinfo$|\.log$")
MAX_IGNORED = 400_000
SESSION_ENV = re.compile(r"(_|PWD|OLDPWD|SHLVL|TMPDIR|COLUMNS|LINES|(TERM|CLAUDE|SSH|FORGE|ITERM|ORCA|TMUX|XPC|OTEL)\w*|AI_AGENT|SECURITYSESSIONID)")
RUNS = "gate-trees.jsonl"
MAX_COMMITS = 200


class Unknown(Exception):
    """The state cannot be told for certain; the text says why."""


# --- hashes ----------------------------------------------------------------------------------------------------------

def entries(top: str) -> Dict[str, str]:
    """path -> `<mode> <blob>` of every file of the repository as it is on disk now."""
    for line in git_read.run(top, "ls-files", "-v", "-z").split(b"\0"):
        if line[:1] == b"S" or line[:1].islower():
            raise Unknown(f"git is told to ignore changes of {os.fsdecode(line[2:])}")
    found = {}
    for entry in git_read.run(top, "ls-tree", "-r", "-z", "--full-tree", "HEAD").split(b"\0"):
        if entry:
            meta, _, name = entry.partition(b"\t")
            mode, _, blob = meta.decode().split()
            found[os.fsdecode(name)] = f"{mode} {blob}"
    out = git_read.run(top, "status", "--porcelain=v1", "-z", "--untracked-files=all", "--no-renames")
    changed = [os.fsdecode(entry[3:]) for entry in out.split(b"\0") if entry]
    files = []
    for name in changed:
        full = os.path.join(top, name)
        if os.path.islink(full):
            blob = git_read.run(top, "hash-object", "--stdin", data=os.fsencode(os.readlink(full))).decode().strip()
            found[name] = f"120000 {blob}"
        elif os.path.isfile(full):
            files.append(name)
        elif os.path.exists(full):
            raise Unknown(f"{name} is a repository of its own with changes")
        else:
            found.pop(name, None)
    for name, blob in git_read.blobs(top, files).items():
        mode = "100755" if os.stat(os.path.join(top, name)).st_mode & stat.S_IXUSR else "100644"
        found[name] = f"{mode} {blob}"
    return found


def repositories(project: str) -> List[Tuple[str, Tuple[str, ...]]]:
    """(top folder, the prefixes that are Forge's records there) of the workspace and, in a wrapper project, the source."""
    top = git_read.text(project, "rev-parse", "--show-toplevel").strip()
    prefix = git_read.text(project, "rev-parse", "--show-prefix").strip()
    found = [(top, tuple(prefix + name for name in RECORDS))]
    source = git_read.text(quality_profile.source_root(project), "rev-parse", "--show-toplevel").strip()
    return found if source == top else [*found, (source, ())]


def hashes(project: str) -> Tuple[str, str]:
    """(everything, everything but Forge's records), 64 hex digits each."""
    whole, code = hashlib.sha256(), hashlib.sha256()
    for top, records in repositories(project):
        for name, value in sorted(entries(top).items()):
            line = f"{value} {name}\n".encode("utf-8", "surrogateescape")
            whole.update(line)
            if not (records and name.startswith(records)):
                code.update(line)
        whole.update(b"--\n")
        code.update(b"--\n")
    return whole.hexdigest(), code.hexdigest()


def ignored(project: str, log_dir: str) -> str:
    """A hash of the files that .gitignore covers: path, size and time of change; caches, test reports and the logs of
    `gate.sh` left out."""
    digest, count = hashlib.sha256(), 0
    tops, logs = [top for top, _ in repositories(project)], os.path.realpath(log_dir) + os.sep
    for top in tops:
        real = os.path.realpath(top)
        for name in sorted(git_read.paths(top, "ls-files", "--others", "--ignored", "--exclude-standard")):
            if CACHES.search(name) or name.startswith(RECORDS):
                continue
            full = os.path.join(top, name)
            if name.endswith("/"):  # a repository of its own, a Forge worktree among them
                if os.path.realpath(full) in map(os.path.realpath, tops) or name.startswith(".claude/"):
                    continue
                raise Unknown(f"{name} is another repository")
            if os.path.join(real, name).startswith(logs):
                continue
            count += 1
            if count > MAX_IGNORED:
                raise Unknown(f"more than {MAX_IGNORED} ignored files")
            try:
                info = os.lstat(full)
            except FileNotFoundError:
                continue
            digest.update(f"{info.st_size} {info.st_mtime_ns} {name}\n".encode("utf-8", "surrogateescape"))
        digest.update(b"--\n")
    return digest.hexdigest()


def environment() -> str:
    lines = sorted(f"{name}={value}" for name, value in os.environ.items() if not SESSION_ENV.fullmatch(name))
    return hashlib.sha256("\n".join(lines).encode("utf-8", "surrogateescape")).hexdigest()


# --- a report's code and the code now --------------------------------------------------------------------------------

def base_commit(project: str, repo: str, ref: Optional[str]) -> Optional[str]:
    """The commit the feature starts from; None when no ref is given and none resolves."""
    if ref is None:
        profile_path = os.path.join(project, ".claude", quality_profile.BINDING_NAME)
        profile = quality_profile.load(profile_path) if os.path.isfile(profile_path) else {}
        for name in (quality_profile.source_ref(profile, project), quality_profile.default_ref({}, project)):
            if name and git_read.try_text(repo, "rev-parse", "--verify", "--quiet", f"{name}^{{commit}}") is not None:
                ref = name
                break
        else:
            return None
    return git_read.merge_base(repo, ref)


def code_paths(project: str, repo: str) -> List[str]:
    """The pathspecs of the product code, as `/frg:review` takes them."""
    return [".", *(f":(exclude){name}" for name in NOT_CODE)] if os.path.samefile(repo, project) else ["."]


def patch(repo: str, old: str, new: str, paths: Sequence[str]) -> str:
    """The change between two commits without the line numbers and blob names, which a rebase moves."""
    out = git_read.text(repo, "diff", "--no-color", "--no-ext-diff", "--no-textconv", "--no-renames", "--binary", old, new, "--", *paths)
    return "\n".join("@@" if line.startswith("@@ ") else line for line in out.split("\n") if not line.startswith("index "))


def rebased(repo: str, old: str, old_base: str, base: str, paths: Sequence[str]) -> Optional[str]:
    """The newest commit since `base` that holds the same changes as `old` held since `old_base`."""
    wanted = patch(repo, old_base, old, paths)
    if not wanted:
        return None
    for commit in git_read.text(repo, "rev-list", f"--max-count={MAX_COMMITS}", f"{base}..HEAD").split():
        if patch(repo, base, commit, paths) == wanted:
            return commit
    return None


def since(project: str, report: str, ref: Optional[str]) -> List[str]:
    with open(report, encoding="utf-8") as handle:
        found = LINE.search(handle.read())
    if not found:
        return ["full: the report does not say which code it saw"]
    commit, old_base, code = found.groups()
    try:
        if hashes(project)[1].startswith(code):
            return [f"same: the code is what the report saw ({commit})"]
    except Unknown:
        pass  # the commits can still be compared
    repo = quality_profile.source_root(project)
    known = [git_read.try_text(repo, "rev-parse", "--verify", "--quiet", f"{name}^{{commit}}") for name in (commit, old_base)]
    if known[0] is None:
        return [f"full: the commit {commit} is not in this repository"]
    start, note, paths = known[0].strip(), "", code_paths(project, repo)
    if git_read.try_text(repo, "merge-base", "--is-ancestor", start, "HEAD") is None:
        base = base_commit(project, repo, ref)
        same = rebased(repo, start, known[1].strip(), base, paths) if known[1] and base else None
        if same is None:
            return [f"full: {commit} is no longer in the history of this branch, and no commit holds the same changes"]
        start, note = same, f" (after a rebase; it holds the same changes as {commit})"
    names = sorted({*git_read.changed_paths(repo, start, "--", *paths), *git_read.untracked(repo, *paths)})
    return [f"changed since {start[:12]}: {len(names)} files{note}", *names]


# --- runs of a check -------------------------------------------------------------------------------------------------

def may_read_records(project: str) -> Optional[str]:
    """A file of the workspace that may make a check depend on Forge's records, or None."""
    top = repositories(project)[0][0]
    for pattern, left_out in ((NAMES_RECORDS, FORGE_FILES), (COLLECTS_MARKDOWN, FORGE_FILES + CONFIG_FILES)):
        try:
            out = git_read.text(top, "grep", "--untracked", "-I", "-l", "-E", "-e", pattern, "--", ".", *left_out)
        except git_read.GitError as exc:
            if exc.said or not str(exc).endswith("exit 1"):  # exit 1 without a word: nothing found
                raise
            continue
        return out.splitlines()[0]
    return None


def runs(log_dir: str, run_dir: str, command: List[str]) -> List[dict]:
    """The recorded runs of this command in this directory, oldest first."""
    found = []
    try:
        with open(os.path.join(log_dir, RUNS), encoding="utf-8") as handle:
            lines = handle.read().splitlines()
    except OSError:
        return []
    for line in lines:
        try:
            run = json.loads(line)
        except ValueError:
            continue  # a line cut off by a crash proves nothing
        if isinstance(run, dict) and run.get("dir") == run_dir and run.get("command") == command:
            found.append(run)
    return found


def inside(project: str, run_dir: str) -> bool:
    real = os.path.realpath(run_dir)
    return any(os.path.commonpath([real, os.path.realpath(top)]) == os.path.realpath(top) for top, _ in repositories(project))


def refused(project: str, run_dir: str, command: List[str]) -> Optional[str]:
    if READS_TREE.search(" ".join(command)):
        return "a lint or format command"
    return None if inside(project, run_dir) else "it runs outside the project"


def note(log_dir: str, **values: object) -> None:
    values["time"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with open(os.path.join(log_dir, RUNS), "a", encoding="utf-8") as handle:
        handle.write(json.dumps(values) + "\n")


def start(project: str, log_dir: str, name: str, run_dir: str, command: List[str]) -> str:
    """Note a run without a result, which a run that is stopped keeps, and return the two hashes."""
    why = refused(project, run_dir, command)
    if why:
        raise Unknown(why)
    whole, code = hashes(project)
    note(log_dir, name=name, dir=run_dir, command=command, exit=None, code=code)
    return f"{whole} {code}"


def record(project: str, log_dir: str, name: str, run_dir: str, code: int, before: str, command: List[str]) -> str:
    whole, tree = before.split()
    try:
        steady = hashes(project) == (whole, tree)
        rest = ignored(project, log_dir) if steady and code == 0 else ""
    except Unknown:
        steady, rest = False, ""
    if not steady:
        return "not recorded: files changed during the run"  # the note of `start` stays: a run without a result
    note(log_dir, name=name, dir=run_dir, command=command, exit=code, code=tree, whole=whole, ignored=rest, env=environment())
    return "recorded"


def passed(project: str, log_dir: str, run_dir: str, command: List[str]) -> Tuple[bool, str]:
    known = runs(log_dir, run_dir, command)
    if not known:
        return False, "no recorded run of this command"
    whole, code = hashes(project)
    same = [run for run in known if run.get("code") == code]
    if not same:
        return False, "the code changed since the recorded runs"
    last = same[-1]
    if last.get("exit") != 0:
        return False, "the last run on this code did not pass"
    if last.get("env") != environment():
        return False, "the environment changed"
    if last.get("ignored") != ignored(project, log_dir):
        return False, "files that .gitignore covers changed"
    if last.get("whole") != whole:
        reader = may_read_records(project)
        if reader:
            return False, f"Forge's records changed, and the check may read them ({reader})"
    return True, f"the run {last.get('name')} of {last.get('time')}"


def main(argv: Optional[List[str]] = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    command = argv[argv.index("--") + 1:] if "--" in argv else []
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("--project", default=quality_profile.REPO, help="default: the project this script is in")
    verbs = parser.add_subparsers(dest="verb", required=True)
    verbs.add_parser("mark").add_argument("--base")
    changed = verbs.add_parser("since")
    changed.add_argument("report")
    changed.add_argument("--base")
    for name in ("start", "record", "passed"):
        verb = verbs.add_parser(name)
        verb.add_argument("--log-dir", required=True)
        verb.add_argument("--dir", required=True)
        if name != "passed":
            verb.add_argument("--name", required=True)
        if name == "record":
            verb.add_argument("--exit", type=int, required=True)
            verb.add_argument("--tree", required=True)
    args = parser.parse_args(argv[:argv.index("--")] if "--" in argv else argv)
    project = os.path.abspath(args.project)
    try:
        if args.verb in ("start", "record", "passed") and not command:
            raise ValueError(f"{args.verb} needs `-- <command>`")
        if args.verb == "mark":
            repo = quality_profile.source_root(project)
            base = base_commit(project, repo, args.base)
            head = git_read.text(repo, "rev-parse", "HEAD").strip()
            print(f"commit {head[:12]}, base {base[:12] if base else 'none'}, code {hashes(project)[1][:16]}")
        elif args.verb == "since":
            print("\n".join(since(project, args.report, args.base)))
        elif args.verb == "start":
            print(start(project, args.log_dir, args.name, args.dir, command))
        elif args.verb == "record":
            print(record(project, args.log_dir, args.name, args.dir, args.exit, args.tree, command))
        else:
            proven, reason = passed(project, args.log_dir, args.dir, command)
            print(reason)
            return 0 if proven else 1
        return 0
    except Unknown as exc:
        print(f"unknown: {exc}")
        return 1
    except (git_read.GitError, quality_profile.ProfileError, OSError, ValueError) as exc:
        print(f"code-state: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
