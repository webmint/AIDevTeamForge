#!/usr/bin/env python3
"""The `[WIP]` and `[checkpoint]` commits of a run or a feature: whose they are, undo them, squash them.

`/frg:implement` and `/frg:fix` commit after every step, in the workspace repository and, in a wrapper project, in the
source repository too. Undoing those commits and squashing them rewrites history, so both go through this script: it
looks at both repositories first, and when something is not as the run left it, it says what, changes nothing and exits 1.

Usage:
  python3 scripts/forge/wip-commits.py check
      May the interrupted run of `.claude/wip.md` be resumed or rolled back? Prints `ok`, or one block per obstacle:
      `branch` (another branch is checked out, or it is not known which one is the run's), `moved` (the checkpoint is not in the branch's
      history), `commits` (commits after the checkpoint that are not the run's), `pushed` (commits of the run are on a
      remote), `busy` (a git operation is open), `files` (uncommitted files that the run may not have changed, one per line:
      neither the marker, the task's `## Files`, the run's commits nor Forge's own records name them; a run over
      several findings writes the report its `Report:` names under `specs/<dir>/`, and that `reviews/accepted.md`).
  python3 scripts/forge/wip-commits.py claim --user|--run [<path> ...]
      The user's answer about the `files` of `check`: all of them, or these. `--user`: the marker lists them under `## Changed
      Before the Run`, so the run leaves them alone, and later tasks and `wave-preflight.py` know them until they are
      committed (without a marker: name the paths). In a `/frg:fix` named
      paths may also be files of the run that the user changed meanwhile. `--run`: the marker lists them under `## Files Being Modified`.
  python3 scripts/forge/wip-commits.py clean
      Is the source repository clean for a new run? Prints the files that `claim --user` recorded, for the marker's `## Changed
      Before the Run`, or `none`. Any other uncommitted file: exit 1.
  python3 scripts/forge/wip-commits.py branch [--feature specs/<dir>]
      Where the code goes in the source repository; it only looks. Without `--feature`: the feature of the workspace's branch
      `spec/<dir>`, else none. `make`: the base branch, or none, is checked out and holds no commit of this work, which gets a
      branch of its own. `stay`: the base branch holds commits of this work that are on no remote (a new branch would leave
      them out of the squash), or it is not known whether the branch is the base branch. `on`: any other branch, with what it
      holds beyond the base branch; whose that is, it does not say.
  python3 scripts/forge/wip-commits.py stage
      Stages everything in the source repository but the user's files.
  python3 scripts/forge/wip-commits.py rollback [--pushed-ok]
      Undoes that run in both repositories: what is uncommitted goes into a stash, the branch goes back to the
      checkpoint's base, and the edits the user had before the run come back from the stash. It names the stash and the
      commit each branch was at. Any obstacle stops it;
      `--pushed-ok`, after the user's yes, lets `pushed` pass. A rollback that died can be run again.
  python3 scripts/forge/wip-commits.py status --feature specs/<dir> [--base <ref>] [--source-base <ref>] [--again] [--all]
      The commits `/frg:finalize` would squash. Per repository a line `<repository>: <state>`, its `base:` and the
      commits. States: `squash`; `interrupted` (an earlier squash died before its commit; `squash` finishes it);
      `pushed` (some are on a remote: `squash` leaves them); `done` (squashed: the feature's summary, in the source
      repository its squash commit, is there and no work commit is left); `none`. Exit 1 with a `problem:` line when the
      base or the branch is not certain, when the verdict in the `verification.md` of a feature of the full path is not
      APPROVED, and when its product code is no longer what that file saw (`**Verified**`). Documents, Forge's records, what
      a rebase or a merge brought in and the source comments that `/frg:finalize` corrected are no such change. A committed line
      `**After the verify**: <files>: <what changed, and the user's words>` in that file covers the files it names. A line `not compared:` (it stops nothing): what
      cannot be told, a file that was not committed at the verify among it. Not asked with `--again`, nor once a squash of the feature has begun.
  python3 scripts/forge/wip-commits.py squash workspace|source (--feature specs/<dir> | --wip) -m <message>
      Makes one commit of them. `--wip`: the run of `.claude/wip.md` (`/frg:fix`), from its checkpoint; `--all`, after the
      user's yes, takes commits along that are not the run's. `--base` / `--source-base` as above; `--source-base HEAD`
      leaves the source repository as it is. Safe to run again. `--feature` with `--again` makes one commit again of a
      branch that was squashed and then got `/frg:fix` commits; one commit alone stays as it is. It stops at a commit
      that Forge did not make for this feature and names the choices: `--base` / `--source-base` with the newest such
      commit rewrites nothing up to it and makes one commit of what is after it; `--all`, after the user's yes, takes it along.
      What a merge of the integration branch brought in is not the feature's: the one commit comes on top of it. When it
      is not certain which commits are whose, it stops. Every reason to stop is named at once.
      A task of `/frg:light` is squashed only when its final review and its checks cover the code as it stands and each finding
      of the review above Info has its line in the plan, or its summary says why not (`unproven` in `light-step.py`); `status` shows what is still missing.
      A run of `/frg:fix` (`--wip`) that changed code is squashed only when its last code review (`task-review.py record`) covers
      that code and does not block, no product file but the user's is left uncommitted, and its checks passed on it, or the marker's `## Checks not run` says why not, in the
      lines `- Code review: ...`, `- After the review: <files>: ...`, `- Checks: <names of failed ones>: ...`, each with its
      reason. The squash prints them for the report.

A squash writes its commit down in `forge/squashed` in the git directory: for whom (the feature, or a fix on this workspace
branch), the author time and the subject, which an amend and a rebase keep. By that Forge knows its own commits again. A
feature's squash commit with work or fixes beside it turns `--again` on by itself; without a record the option is needed.

A run's own commits are known by their subject: `[WIP] Task <N>: `, `[WIP] Fix: `, `[checkpoint] Pre-...`, a runner's
`[WIP] Docs: <feature> ... run report`, and a revert of one. A commit that another branch, a tag or a remote also holds is not
lost by a rollback and is no obstacle.

The squash base of a feature: the merge base of HEAD with every base branch that resolves (`integrationRef`,
`<PUSH_REMOTE>/<DEFAULT_BRANCH>`, `<DEFAULT_BRANCH>`; the source repository: `sourceIntegrationRef` and its `origin/HEAD` too;
never the branch that is checked out). On `spec/<dir>` that is the base. Elsewhere commits of other work may come first, so
it moves up to the parent of the first work commit, and in the source repository to the first task's checkpoint
(`**Base**:` in `reviews/task-*.md`). With no base branch and no such record the base is asked for, never guessed.

While a squash is between its reset and its commit, `refs/forge/squash/<branch>` holds the old head. A commit that a hook of the
project refuses is undone: the branch is as it was.

Exit codes: 0 done; 1 stopped, nothing changed (what to do is in the lines); 2 bad input or git failed; 3 the same as 1,
and `files` is the only obstacle.
Python 3.9+, standard library only.
"""
from __future__ import annotations

import argparse
import datetime
import glob
import importlib
import json
import os
import re
import shlex
import sys
from typing import Callable, Dict, Iterator, List, NamedTuple, Optional, Set, Tuple

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import git_read  # noqa: E402  (sibling module; path set above)
import quality_profile  # noqa: E402

preflight = importlib.import_module("wave-preflight")

WORK = re.compile(r"^\[(WIP|checkpoint)\]")
# A subject as Forge writes it, not a client's own `[WIP] spike`; NAMED: the one that says its feature.
FORGE_WORK = re.compile(r"^(?:\[WIP\] [A-Z][\w -]*: |\[checkpoint\] Pre-)")
NAMED = re.compile(r"^\[WIP\] (?:Light|Docs|Feature docs): (\S+)")
HASH = r"\[?([0-9a-fA-F]{7,64})"
SHOWN = 20
FEATURE_DOCS = "[WIP] Feature docs: "  # finalize's own commit: documents, and source comments that the feature made wrong
VERDICT = re.compile(r"(?m)^#{1,6} .*\b[Vv]erdict\b(?:[^\w\n]*(APPROVED|NEEDS\s+WORK|REJECTED)\b)?(?:.*\n\s*[^\w\n]*(APPROVED|NEEDS\s+WORK|REJECTED)\b)?")
AFTER_VERIFY = re.compile(r"(?m)^(?:[-*+] +)?\*\*After the verify\*\*:[ \t]*(.+?):[ \t]+(?=.*[^\W\d_]{2})")  # its files
NO_SOURCE = "no source repository: SOURCE_ROOT is the project itself"
UNSQUASHED = "{}: run again with `--source-base HEAD`."
MARKER = ".claude/wip.md"
SNAPSHOT = "## Changed Before the Run"
FORGE_RECORDS = (MARKER, ".claude/session-state.md", ".claude/memory/MEMORY.md")
SECTIONS = {"workspace": "## Rollback Point", "source": "## Source Repo Checkpoint"}


class Stop(Exception):
    """Something is not as it should be; nothing was changed. `lines` say what and what to do. `first`: until that is done,
    nothing else can be told."""

    def __init__(self, lines: List[str], code: int = 1, first: bool = False):
        super().__init__("\n".join(lines))
        self.lines, self.code, self.first = lines, code, first


def together(*steps: Callable[[], None]) -> None:
    """Do every step; the reasons of all that stopped, in one Stop."""
    lines: List[str] = []
    for step in steps:
        try:
            step()
        except Stop as stop:
            lines += stop.lines
    if lines:
        raise Stop(lines)


class BadInput(Exception):
    """The marker, a path or an option is unusable: exit code 2."""


# --- git, one repository ---------------------------------------------------------------------------------------------

class Repo(NamedTuple):
    name: str  # workspace | source
    path: str  # its top folder
    inside: str = ""  # the source repository's folder as the marker writes it, relative to the workspace: `shop/`

    def text(self, *args: str) -> str:
        return git_read.text(self.path, *args).strip()

    def ask(self, *args: str) -> Optional[str]:
        out = git_read.try_text(self.path, *args)
        return None if out is None else out.strip()

    def commit(self, name: str) -> Optional[str]:
        return self.ask("rev-parse", "--verify", "--quiet", f"{name}^{{commit}}") if name else None

    def branch(self) -> str:
        return self.text("branch", "--show-current")

    def holds(self, older: str, newer: str) -> bool:
        """Whether `older` is `newer` or in its history."""
        return self.ask("merge-base", "--is-ancestor", older, newer) is not None

    def log(self, *args: str) -> List[Tuple[str, str]]:
        """(hash, subject), newest first."""
        lines = self.text("log", "--format=%H%x09%s", *args).splitlines()
        return [(line.partition("\t")[0], line.partition("\t")[2]) for line in lines]

    def count(self, *args: str) -> int:
        return int(self.text("rev-list", "--count", *args))

    def on_remote(self, span: str) -> int:
        """How many commits of `span` a remote branch holds, as last fetched."""
        return self.count(span) - self.count(span, "--not", "--remotes")

    def shown(self, command: str) -> str:
        return f"`git -C {shlex.quote(self.path)} {command}`"


def repositories(project: str) -> List[Repo]:
    top = git_read.text(project, "rev-parse", "--show-toplevel").strip()
    found = [Repo("workspace", top)]
    source = quality_profile.source_root(project)
    source_top = git_read.text(source, "rev-parse", "--show-toplevel").strip()
    if source_top != top:
        found.append(Repo("source", source_top, os.path.relpath(source_top, top).replace(os.sep, "/") + "/"))
    return found


def listed(commits: List[Tuple[str, str]], shown: int = SHOWN) -> List[str]:
    more = len(commits) - shown
    return [f"  {sha[:10]} {subject}" for sha, subject in commits[:shown]] + ([f"  +{more} more"] if more > 0 else [])


# --- the marker of a run ---------------------------------------------------------------------------------------------

class Point(NamedTuple):
    commit: str  # the checkpoint
    branch: Optional[str]  # None: the marker names none
    clean: bool  # the source repository was clean at the start and got no checkpoint commit


class Marker(NamedTuple):
    fix: bool
    task: str
    feature: str
    scope: str  # the text of `## Files Being Modified` and the task's or the bug's files
    before: Optional[Dict[str, str]]  # path -> status, `## Changed Before the Run`; None without that section
    points: Dict[str, Point]
    records: Tuple[str, ...]  # files and folders of the workspace that Forge itself writes
    written: Tuple[str, ...]  # exact files of the workspace that a run over several findings writes


def in_scope(marker: Marker, repo: Repo, path: str, prefix: str) -> bool:
    """Whether the marker names the path. Its paths are relative to the project, which may be a folder (`prefix`) of the
    repository, and, for the source repository, also to that repository."""
    name = path[len(prefix):] if path.startswith(prefix) and not repo.inside else path
    return any(re.search(rf"(?<![\w./-]){re.escape(one)}(?![\w/-]|\.\w)", marker.scope) for one in {name, repo.inside + name})


def users_files(repo: Repo, before: Optional[Dict[str, str]]) -> Dict[str, str]:
    """The user's files among `## Changed Before the Run` that lie in this repository, relative to it."""
    return {path[len(repo.inside):]: state for path, state in (before or {}).items() if path.startswith(repo.inside)}


def read_marker(path: str) -> Marker:
    try:
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
    except OSError as exc:
        raise BadInput(f"no work-in-progress file at {path}") from exc

    def section(name: str) -> Optional[str]:
        found = re.search(r"(?ms)^## " + re.escape(name) + r"[ \t]*$(.*?)(?=^## |\Z)", text)
        return found.group(1) if found else None

    def point(name: str) -> Point:
        body = section(name) or ""
        commit = re.search(r"(?m)^Commit:[ \t]*" + HASH, body)
        branch = re.search(r"(?m)^Branch:[ \t]*(.*?)[ \t]*$", body)
        value = branch.group(1).strip("`[]") if branch else None
        return Point(commit.group(1) if commit else "", None if value == "N/A" else value,
                     re.search(r"(?m)^\[?Clean start: yes", body) is not None)

    command = (section("Command") or "").strip().strip("[]")
    task = re.search(r"(?m)^Task:\s*\[?(\d+)", text)
    feature = re.search(r"(?m)^Feature:\s*\[?([^\]\n]+?)\]?\s*$", text)
    snapshot = section("Changed Before the Run")
    # A copy of the status output often loses the first line's leading space.
    lines = [re.match(r"\s*([MADRCTU?!]{1,2})\s+(\S.*)$", line) for line in (snapshot or "").splitlines()]
    before = None if snapshot is None else {git_read.unquote(line.group(2).split(" -> ")[-1]): line.group(1) for line in lines if line}
    name = feature.group(1).strip().removeprefix("specs/").strip("/") if feature else ""
    scope = [section("Files Being Modified") or "", *re.findall(r"(?m)^(?:Bug file|Test):.*$", section("Fix") or "")]
    spec = name or "".join(re.findall(r"(?m)^Spec:.*?\bspecs/([^/\s\]]+)", text)[:1])
    report = re.search(r"(?m)^Report:[ \t]*[\[`]*(specs/[^/\s]+/)([^\s\]`]+)", section("Fix") or "")
    written = (report.group(1) + report.group(2), report.group(1) + "reviews/accepted.md") if report else ()
    folder = os.path.join(os.path.dirname(os.path.dirname(path)), "specs", glob.escape(name), "tasks")
    for task_file in glob.glob(os.path.join(folder, f"{int(task.group(1)):03d}*.md")) if task and name else []:
        with open(task_file, encoding="utf-8") as handle:
            scope += re.findall(r"(?ms)^## Files[ \t]*$(.*?)(?=^## |\Z)", handle.read())
    return Marker(command in ("fix", "refactor"), task.group(1) if task else "",
                  name, "\n".join(scope), before,
                  {repo: point(title[len("## "):]) for repo, title in SECTIONS.items()},
                  tuple(FORGE_RECORDS) + ((f"specs/{spec}/",) if spec else ()), written)


def is_own(subject: str, marker: Marker) -> bool:
    """Whether a commit with this subject was made by the marker's run."""
    while subject.startswith('Revert "'):
        subject = subject[len('Revert "'):]
    if re.match(rf"\[WIP\] Docs: {re.escape(marker.feature)}.*\brun report", subject):
        return True
    label = r"\[WIP\] Fix: |\[checkpoint\] Pre-fix\b" if marker.fix else \
        rf"\[WIP\] Task 0*{int(marker.task or 0)}\b|\[checkpoint\] Pre-task 0*{int(marker.task or 0)}\b"
    return re.match(label, subject) is not None


def base_of(repo: Repo, point: Point) -> str:
    """Where a rollback or a squash of the run goes back to: the commit before an empty checkpoint, else the checkpoint
    (the source repository gets no checkpoint commit; one made before 1.67.0 may hold what was staged then)."""
    parent = repo.commit(f"{point.commit}^")
    if (repo.name == "source" and point.clean) or not parent:
        return repo.commit(point.commit) or ""
    same = repo.text("rev-parse", f"{parent}^{{tree}}") == repo.text("rev-parse", f"{point.commit}^{{tree}}")
    return parent if same else (repo.commit(point.commit) or "")


def not_own(repo: Repo, marker: Marker, commits: List[Tuple[str, str]]) -> List[Tuple[str, str]]:
    """The commits the run did not make. Its checkpoint may be one that an earlier run left, with that run's subject."""
    point = repo.commit(marker.points[repo.name].commit)
    return [(sha, subject) for sha, subject in commits if sha != point and not is_own(subject, marker)]


def held_elsewhere(repo: Repo, branch: str) -> List[str]:
    return ["--not", *([f"--exclude={branch}"] if branch else []), "--branches", "--tags", "--remotes"]


def busy(repo: Repo) -> List[str]:
    return [f"busy: {repo.name}: git operation in progress: {name}. Finish or abort it, then run the command again."
            for name in preflight.operations_in_progress(repo.path)]


def obstacles(repo: Repo, marker: Marker) -> List[Tuple[str, List[str]]]:
    """(kind, lines) of everything that makes this repository differ from how the run left it."""
    point = marker.points[repo.name]
    again = "then run the command again."
    if not point.commit or not repo.commit(point.commit):
        return [("branch", [f"branch: {repo.name}: the checkpoint hash in {MARKER} is missing or not a commit here. Find the "
                            f"checkpoint with {repo.shown('log --oneline')} and correct the `Commit:` line, {again}"])]
    now = repo.branch() or "(detached HEAD)"
    if point.branch is None:  # a marker written before 1.73.1
        holders = repo.text("for-each-ref", "--format=%(refname:lstrip=2)", f"--contains={point.commit}", "refs/heads").splitlines()
        if len(holders) != 1:
            held = f"these branches hold its checkpoint: {', '.join(holders)}" if holders else "no branch holds its checkpoint"
            return [("branch", [f"branch: {repo.name}: {MARKER} does not say which branch the run was on; {held}; `{now}` is checked "
                                f"out. Add the line `Branch: <the run's branch>` (without a name when none was checked out) below "
                                f"`Commit:` under `{SECTIONS[repo.name]}`, {again}"])]
        point = point._replace(branch=holders[0])
    if now != (point.branch or "(detached HEAD)"):
        return [("branch", [f"branch: {repo.name}: `{now}` is checked out, the run was on `{point.branch}`. Check out "
                            f"`{point.branch}` (when it was renamed: correct `Branch:` in {MARKER}), {again}"])]
    base, head = base_of(repo, point), repo.text("rev-parse", "HEAD")
    if head == base:
        return []  # no commit of the run, or a rollback that already moved the branch
    if not repo.holds(point.commit, head):
        return [("moved", [f"moved: {repo.name}: the checkpoint {point.commit[:10]} is not in the history of `{now}`: squashed, "
                           "rebased or reset since. Undo that, or keep the changes and clear the marker."])]
    found = []
    foreign = not_own(repo, marker, repo.log(f"{base}..{head}", *held_elsewhere(repo, point.branch)))
    if foreign:
        found.append(("commits", [
            f"commits: {repo.name}: on `{now}` since the checkpoint, not made by the run:", *listed(foreign),
            f"  To roll back and keep them: {repo.shown(f'tag keep-{head[:7]}')}, choose the rollback again, then "
            f"{repo.shown('cherry-pick <commit>')}."]))
    pushed = repo.on_remote(f"{base}..{head}")
    if pushed:
        found.append(("pushed", [f"pushed: {repo.name}: {pushed} commit(s) since the checkpoint are on a remote; after a "
                                 "rollback that branch is ahead of the local one. Only on the user's word: `--pushed-ok`."]))
    return found


def check(project: str, path: str, passed: Tuple[str, ...] = ()) -> None:
    marker = read_marker(path)
    lines: List[str] = []
    files: List[str] = []
    for repo in repositories(project):
        found = obstacles(repo, marker)
        lines += busy(repo) + [line for kind, text in found if kind not in passed for line in text]
        if not {"branch", "moved"} & {kind for kind, _ in found}:
            files += [repo.inside + name for name in foreign_files(project, repo, marker)]
    if files:
        lines += ["files: uncommitted, and nothing says that the run changed them:", *(f"  {name}" for name in files),
                  "  Ask the user whose they are, then `wip-commits.py claim --user` or `claim --run`. Change none of them before."]
    if lines:
        raise Stop(lines, 3 if lines[0].startswith("files: ") else 1)


# --- uncommitted files: the run's or the user's ----------------------------------------------------------------------

def foreign_files(project: str, repo: Repo, marker: Marker) -> List[str]:
    """The uncommitted files that cannot be attributed: not the user's from before, and nothing says they are the run's."""
    prefix = git_read.text(project, "rev-parse", "--show-prefix").strip()
    users, base = users_files(repo, marker.before), base_of(repo, marker.points[repo.name])
    committed = set(git_read.changed_paths(repo.path, base, saved_head(repo) or "HEAD"))
    records = () if repo.inside else tuple(prefix + name for name in marker.records)
    written = set() if repo.inside else {prefix + name for name in marker.written}
    return sorted(path for path in uncommitted(repo) if path not in users and path not in committed and path not in written
                  and not path.startswith(records or "\0") and not in_scope(marker, repo, path, prefix))


def add_lines(path: str, title: str, lines: List[str]) -> None:
    """Add lines at the end of a section of the marker, which is made when it is missing; a lone `none` goes."""
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    found = re.search(r"(?ms)^" + re.escape(title) + r"[ \t]*$\n?(.*?)(?=^## |\Z)", text)
    old = [line for line in (found.group(1) if found else "").splitlines() if line.strip() and line.strip().strip("[]") != "none"]
    body = title + "\n" + "\n".join(old + lines) + "\n"
    text = text[:found.start()] + body + ("\n" if text[found.end():] else "") + text[found.end():] if found else \
        text.rstrip("\n") + "\n\n" + body
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


def quoted(path: str) -> str:
    """As `git status --porcelain` prints a path."""
    return json.dumps(path, ensure_ascii=False) if re.search(r'[\s"\\]', path) else path


def claim(project: str, path: str, users: bool, names: List[str]) -> Iterator[str]:
    marker = read_marker(path) if os.path.exists(path) else None
    if marker is None and not (users and names):
        raise BadInput(f"no {MARKER}: only `claim --user <path> ...` works without a run")
    if marker is not None:
        try:
            check(project, path)
        except Stop as stop:
            if any(line.startswith(("branch: ", "moved: ")) for line in stop.lines):
                raise
    repos, found = repositories(project), {}
    own = marker is not None and marker.fix and users and bool(names)  # the close of a fix asks about every file that is not committed
    for repo in repos:
        states = uncommitted(repo)
        for name in foreign_files(project, repo, marker) if marker and not own else states:
            found[repo.inside + name] = (repo, name, states[name])
    unknown = [name for name in names if name not in found]
    if unknown:
        raise BadInput(f"{'not uncommitted' if own else 'not in the list of `check`'}: {', '.join(unknown)}")
    chosen = {name: found[name] for name in names or found}
    if not chosen:
        yield "nothing to claim"
        return
    if not users:
        add_lines(path, "## Files Being Modified", [f"- {name}" for name in chosen])
        yield f"the run's: {', '.join(chosen)}"
        return
    both = [name for name, (_, _, state) in chosen.items() if " " not in state and state != "??"]
    if both:  # unstaging would lose the staged version
        raise Stop([f"problem: staged, and changed again since: {', '.join(both)}. Ask the user to unstage or commit them, then "
                    "run the command again."])
    for repo in repos:
        on_paths(repo, [name for one, name, state in chosen.values() if one == repo and state[0] not in " ?"], "reset", "--quiet")
    states = {repo.inside + name: state for repo in repos for name, state in uncommitted(repo).items()}
    if marker:
        add_lines(path, SNAPSHOT, [f"{states[name]} {quoted(name)}" for name in chosen if name in states])
    preflight.write_user_files(repos[0].path, sorted({*preflight.user_files(repos[0].path), *chosen}))
    yield f"the user's, left alone from here on: {', '.join(chosen)}"


def source_of(project: str) -> Repo:
    repo = repositories(project)[-1]
    if not repo.inside:
        raise BadInput(NO_SOURCE)
    return repo


def clean(project: str) -> Iterator[str]:
    repo, top = source_of(project), repositories(project)[0]
    states = {repo.inside + name: state for name, state in uncommitted(repo).items()}
    users = [name for name in preflight.user_files(top.path) if name in states or not name.startswith(repo.inside)]
    other = [name for name in states if name not in users]
    if other:
        raise Stop([f"source: uncommitted changes: {', '.join(other)}"])
    preflight.write_user_files(top.path, users)
    yield "\n".join(f"{states[name]} {quoted(name)}" for name in users if name in states) or "none"


def stage(project: str, path: str) -> None:
    repo = source_of(project)
    users = users_files(repo, read_marker(path).before if os.path.exists(path) else None)
    on_paths(repo, [name for name, state in uncommitted(repo).items() if name not in users and state[1] != " "], "add", "-A")


# --- rollback --------------------------------------------------------------------------------------------------------

def uncommitted(repo: Repo) -> Dict[str, str]:
    """path -> its two status letters; a rename gives both paths. The files inside a submodule are its own repository's."""
    fields = git_read.text(repo.path, "status", "--porcelain=v1", "-z", "--untracked-files=all", "--ignore-submodules=dirty").split("\0")
    found, index = {}, 0
    while index < len(fields):
        entry = fields[index]
        index += 1
        if len(entry) < 4:
            continue
        found[entry[3:]] = entry[:2]
        if entry[0] in "RC" or entry[1] in "RC":
            found[fields[index]] = entry[:2]
            index += 1
    return found


def on_paths(repo: Repo, paths: List[str], *args: str) -> None:
    """Run a git command on these paths, taken literally."""
    if paths:
        git_read.run(repo.path, "--literal-pathspecs", *args, "--pathspec-from-file=-", "--pathspec-file-nul",
                     data=b"\0".join(os.fsencode(path) for path in paths))


def roll(repo: Repo, marker: Marker, wip: str, prefix: str) -> List[str]:
    """Undo the run in one repository, already checked. `prefix`: the project's folder below the repository's top."""
    point = marker.points[repo.name]
    base, head, was = base_of(repo, point), repo.text("rev-parse", "HEAD"), saved_head(repo)
    users = users_files(repo, marker.before)

    # `git stash` fails on a staged deletion or rename, on `git add -N` and on a conflict: unstage those, the files stay.
    on_paths(repo, [path for path, state in uncommitted(repo).items()
                    if state[0] in "DRC" or "U" in state or state in (" A", "AA")], "reset", "--quiet")
    # The user's untracked files that a commit of the run took along.
    kept = {path for path, state in users.items() if state == "??"}
    kept &= set(git_read.changed_paths(repo.path, "--diff-filter=A", base, was or head))

    save, nested = [], []
    states = uncommitted(repo)
    # Where the run deleted a file, the reset writes over what lies there now, an ignored file too.
    deleted = set(git_read.changed_paths(repo.path, "--diff-filter=D", base, head))
    save += [path for path in deleted if path not in states and os.path.isfile(os.path.join(repo.path, path))]
    for path, state in states.items():
        if os.path.join(repo.path, path) == wip:
            continue
        if path.endswith("/"):  # git lists a folder only for a repository inside this one
            nested.append(path)
        elif path in kept or state == "??" and path in users:
            continue  # the user's, and the reset leaves it alone
        else:
            save.append(path)
    name = point.commit[:10]
    on_paths(repo, save, "stash", "push", "--quiet", "--all", "-m", f"forge rollback {datetime.date.today()} {name}")
    # Untracked again, so the reset does not delete them.
    on_paths(repo, sorted(kept.intersection(git_read.paths(repo.path, "ls-files"))), "rm", "--quiet", "--cached", "--force")
    repo.text("reset", "--quiet", "--hard", base)
    repo.ask("update-ref", "-d", saved_ref(repo))
    stashes = [line.split("\t")[0] for line in repo.text("stash", "list", "--format=%H%x09%gs").splitlines()
               if re.search(rf"forge rollback \S+ {name}$", line)]  # one of a rollback that died among them
    undone = "" if (was or head) == base else f"; it was at {(was or head)[:10]}, which still holds what was undone"
    out = [f"{repo.name}: `{repo.branch() or 'detached HEAD'}` is back at {base[:10]}{undone}"]
    for stash in stashes:
        new = git_read.paths(repo.path, "ls-tree", "-r", "--name-only", f"{stash}^3") if repo.commit(f"{stash}^3") else []
        out.append(f"{repo.name}: stash {stash[:10]} holds what was uncommitted: "
                   f"{', '.join(sorted({*new, *git_read.changed_paths(repo.path, f'{stash}^1', stash)}))}")
    out += restore(repo, base, stashes, [path for path, state in users.items() if state != "??"],
                   lambda path: in_scope(marker, repo, path, prefix))
    if kept:
        out.append(f"{repo.name}: yours before the run, in place with what the run changed in them: {', '.join(sorted(kept))}")
    if nested:
        out.append(f"{repo.name}: left in place, a git repository of its own: {', '.join(sorted(nested))}. When the run "
                   "created it, delete it before a retry.")
    return out


def restore(repo: Repo, base: str, stashes: List[str], users: List[str], listed_by_run: Callable[[str], bool]) -> List[str]:
    """The user's own edits to tracked files, back from this checkpoint's stashes, the newest first."""
    back, mixed = [], {}
    for path in users:
        for stash in stashes:
            if path not in git_read.changed_paths(repo.path, f"{stash}^1", stash):
                continue
            if listed_by_run(path) or path in git_read.changed_paths(repo.path, base, f"{stash}^1"):
                mixed[path] = stash
            elif repo.ask("rev-parse", "--verify", "--quiet", f"{stash}:{path}") is None:
                full = os.path.join(repo.path, path)  # the user had deleted it
                if os.path.lexists(full):
                    os.remove(full)
                back.append(path)
            else:
                git_read.run(repo.path, "--literal-pathspecs", "restore", f"--source={stash}", "--worktree", "--", path)
                back.append(path)
            break
    lines = [f"{repo.name}: your own edits are back: {', '.join(sorted(back))}"] if back else []
    return lines + [f"{repo.name}: only in the stash, your edits and the run's together: {path} "
                    f"({repo.shown(f'diff {stash[:10]}^1 {stash[:10]} -- {shlex.quote(path)}')})"
                    for path, stash in sorted(mixed.items())]


def rollback(project: str, path: str, pushed_ok: bool) -> Iterator[str]:
    """The lines of each repository as soon as it is done, so that a failure in the second hides nothing of the first."""
    check(project, path, ("pushed",) if pushed_ok else ())
    marker, wip = read_marker(path), os.path.realpath(path)
    prefix = git_read.text(project, "rev-parse", "--show-prefix").strip()
    for repo in reversed(repositories(project)):
        yield from roll(repo, marker, wip, prefix)


# --- squash ----------------------------------------------------------------------------------------------------------

class Span(NamedTuple):
    state: str  # squash | interrupted | pushed | done | none
    base: str
    tip: str
    commits: List[Tuple[str, str]]


def settings(project: str) -> dict:
    try:
        with open(os.path.join(project, ".claude", quality_profile.PROJECT_CONFIG_NAME), encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def binding(project: str) -> Dict[str, object]:
    """The quality profile; empty without one."""
    try:
        return quality_profile.load(os.path.join(project, ".claude", quality_profile.BINDING_NAME))
    except quality_profile.MissingProfile:
        return {}


def base_branches(project: str, repo: Repo) -> List[str]:
    """Every ref that names a base branch and resolves, without the branch that is checked out."""
    config = settings(project)
    remote, default = config.get("PUSH_REMOTE") or "origin", config.get("DEFAULT_BRANCH") or "main"
    profile = binding(project)
    names = [profile.get("integrationRef") or "", f"{remote}/{default}", default]
    if repo.name == "source":
        own = profile.get("sourceIntegrationRef") or ""
        names = [own, own.split("/", 1)[-1], "refs/remotes/origin/HEAD", *names]
    return [name for name in dict.fromkeys(names) if name and name != repo.branch() and repo.commit(name)]


def records(project: str) -> Dict[str, List[Tuple[str, str]]]:
    """feature -> (Base, Branch) of the last block of each of its task review records, in task order."""
    found: Dict[str, List[Tuple[str, str]]] = {}
    for path in sorted(glob.glob(os.path.join(glob.escape(project), "specs", "*", "reviews", "task-*.md"))):
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        bases = re.findall(r"(?m)^\*\*Base\*\*:[ \t]*" + HASH, text)
        branches = re.findall(r"(?m)^\*\*Branch\*\*:[ \t]*(\S+)", text)
        if bases:
            found.setdefault(path.split(os.sep)[-3], []).append((bases[-1], branches[-1] if branches else ""))
    return found


def saved_ref(repo: Repo) -> str:
    return f"refs/forge/squash/{repo.branch() or 'HEAD'}"


def saved_head(repo: Repo) -> Optional[str]:
    """The old head of a squash that died between its reset and its commit; None when there was none."""
    saved, head = repo.commit(saved_ref(repo)), repo.text("rev-parse", "HEAD")
    return saved if saved and saved != head and repo.holds(head, saved) else None


def staged(repo: Repo, saved: Optional[str]) -> None:
    """Stop on staged changes: the squash would take them along."""
    names = git_read.changed_paths(repo.path, "--cached", saved or "HEAD")
    if names and saved:
        raise Stop([f"problem: {repo.name}: a squash of `{repo.branch()}` was interrupted, and what it had staged was changed "
                    f"since: {', '.join(names[:SHOWN])}. {repo.shown(f'reset {saved[:10]}')} brings its commits back (your files "
                    f"stay as they are); then run the command again. You undid it yourself: {repo.shown(f'update-ref -d {saved_ref(repo)}')}."])
    if names:
        raise Stop([f"problem: {repo.name}: staged changes: {', '.join(names[:SHOWN])}. Commit or unstage them, then run the "
                    "command again."])


def squashed_path(repo: Repo) -> str:
    return os.path.join(repo.path, repo.text("rev-parse", "--git-common-dir"), "forge", "squashed")


def fixes_of(project: str) -> str:
    """The owner of the commits that `/frg:fix` squashes on this workspace branch."""
    return f"fix on {repositories(project)[0].branch()}"


def write_down(repo: Repo, owner: str) -> None:
    """HEAD is a squash commit made for `owner`. Not written: a later squash asks about the commit."""
    path = squashed_path(repo)
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "a", encoding="utf-8", errors="surrogateescape") as handle:
            handle.write(f"{owner}\t{repo.text('log', '-1', '--format=%at%x09%s')}\n")
    except OSError:
        pass


def written_down(repo: Repo, owners: Set[str], span: str) -> List[Tuple[str, str]]:
    """The squash commits of these owners in `span`, newest first."""
    try:
        with open(squashed_path(repo), encoding="utf-8", errors="surrogateescape") as handle:
            lines = [line.partition("\t") for line in handle.read().split("\n")]
    except OSError:
        return []
    known = {mark for owner, _, mark in lines if owner in owners}
    rows = [line.partition("\t") for line in repo.text("log", "--format=%H%x09%at%x09%s", span).splitlines()] if known else []
    return [(sha, mark.partition("\t")[2]) for sha, _, mark in rows if mark in known]


def squashed_before(project: str, repo: Repo, feature: str, base: str, tip: str) -> bool:
    """Whether the range holds the feature's squash commit and more that Forge made for it."""
    span = f"{base}..{tip}"
    if not written_down(repo, {feature}, span):
        return False
    made = {sha for sha, _ in written_down(repo, {feature, fixes_of(project)}, span)}
    return len(made | {sha for sha, subject in repo.log(span) if WORK.match(subject)}) > 1


def integrated(project: str, repo: Repo, tip: str) -> List[str]:
    """The newest commits of the integration branches that the branch holds, none of them in the history of another."""
    tips = {repo.ask("merge-base", tip, ref) or "" for ref in base_branches(project, repo)} - {""}
    return sorted(one for one in tips if not any(one != other and repo.holds(one, other) for other in tips))


def past_merges(project: str, repo: Repo, feature: str, base: str, tip: str) -> str:
    """`base`, moved up to what a merge of the integration branch brought in: that is not the feature's, and stays as it is. It
    stays put when the integration branch holds work of the feature itself: then it says nothing about whose the rest is."""
    tips = integrated(project, repo, tip)
    if len(tips) != 1 or not repo.holds(base, tips[0]):
        return base
    span = f"{base}..{tips[0]}"
    ours = any(WORK.match(subject) for _, subject in repo.log(span)) or written_down(repo, {feature, fixes_of(project)}, span)
    return base if ours else tips[0]


def swallowed(project: str, repo: Repo, feature: str, base: str, tip: str, option: str) -> Tuple[Set[str], List[str]]:
    """(the commits of the integration branches that one commit from `base` would take along, what to say about them)."""
    tips, caught = integrated(project, repo, tip), []
    for one in tips:
        inside = repo.log(f"{base}..{one}")
        ours = {sha for sha, _ in written_down(repo, {feature, fixes_of(project)}, f"{base}..{one}")}
        if inside and (not repo.holds(base, one) or any(sha not in ours and not WORK.match(subject) for sha, subject in inside)):
            caught.append(one)
    if not caught:
        return set(), []
    taken = {sha for one in caught for sha, _ in repo.log(f"{base}..{one}")}
    choice = f"Ask the user: run again with `{option} {tips[0][:10]}`, and the one commit comes on top of them, with everything on this branch that is not on " \
             f"the integration branch, the commits up to {base[:10]} too; or leave the commits as they are." if len(tips) == 1 else \
        "They are of several integration branches, and no base leaves them all out: leave the commits as they are."
    return taken, [f"problem: {repo.name}: {base[:10]} is the base, and a merge after it brought in {len(taken)} commit(s) of the integration branch; one "
                   f"commit from there would hold them as the feature's own. {choice}"]


def bringing(repo: Repo, base: str, tip: str) -> Set[str]:
    """The merges after `base` that brought in commits which are not in its history."""
    rows = [line.split() for line in repo.text("log", "--merges", "--format=%H %P", f"{base}..{tip}").splitlines()]
    return {sha for sha, *parents in rows if sum(not repo.holds(parent, base) for parent in parents) > 1}


def refuse(lines: List[str]) -> None:
    if lines:
        raise Stop(lines)


def not_ours(project: str, repo: Repo, feature: str, base: str, tip: str, option: str) -> Tuple[Set[str], List[str]]:
    """(the commits after the base that Forge did not make for this feature, what to say about them)."""
    commits = repo.log(f"{base}..{tip}")
    ours = {sha for sha, _ in written_down(repo, {feature, fixes_of(project)}, f"{base}..{tip}")}
    prefix = git_read.text(project, "rev-parse", "--show-prefix").strip()
    records = tuple(prefix + name for name in (".claude/memory/MEMORY.md", f"specs/{feature}/", "bugs/"))

    def is_record(sha: str) -> bool:
        """A commit of the workspace that changes only what Forge writes itself; a merge or an empty commit is none."""
        names = git_read.paths(repo.path, "diff-tree", "-r", "--no-commit-id", "--name-only", sha)
        return bool(names) and all(name.startswith(records) for name in names)

    brought = bringing(repo, base, tip)
    harmless = {sha for sha, _ in repo.log("--merges", f"{base}..{tip}")} - brought  # of what stands before the base
    foreign = [(sha, subject) for sha, subject in commits if sha not in ours and not WORK.match(subject)
               and (repo.inside or not is_record(sha)) and sha not in harmless]
    theirs = {sha for sha, _ in foreign}
    if foreign:
        keep = next((sha for sha, _ in repo.log("--first-parent", f"{base}..{tip}") if sha in theirs), tip)
        after = repo.count(f"{keep}..{tip}")
        work = sum(1 for _, subject in repo.log(f"{base}..{keep}") if WORK.match(subject))
        rest = {0: "None is after them: nothing is squashed.", 1: "The one after them stays one commit."}.get(
            after, f"The {after} after them become one commit.")
        stay = (f"  - They stay, with the ids they have: run again with `{option} {keep[:10]}`. The commits before them stay as they "
                f"are too, fixes included{f', {work} of them `[WIP]` or `[checkpoint]`' if work else ''}. {rest}")
        if repo.on_remote(f"{base}..{tip}"):
            fold = "  - Taking them into the feature's commit is no choice: commits here are on a remote."
        elif brought:
            fold = "  - Taking them into the feature's commit is no choice: it would swallow what a merge brought in."
        else:
            fold = "  - They go into the feature's one commit and are gone as commits of their own: run again with `--all`."
        return theirs, [f"problem: {repo.name}: commits after {base[:10]} that Forge did not make for this feature:", *listed(foreign),
                        "  Nothing was changed. Ask the user what happens to them:", stay, fold]
    return theirs, []


def feature_start(project: str, repo: Repo, feature: str, tip: str, given: Optional[str], again: bool,
                  everything: bool) -> Tuple[str, List[Tuple[str, str]]]:
    """(the squash base, the work commits after it) of a feature; no work commit: (the base branch's merge base, [])."""
    option = "--source-base" if repo.name == "source" else "--base"
    if given:
        base = repo.ask("merge-base", tip, given) if repo.commit(given) else None
        if not base:
            raise Stop([f"problem: {repo.name}: {option} {given} is no commit or branch with a common history here."])
        base = past_merges(project, repo, feature, base, tip)
        commits = repo.log(f"{base}..{tip}")
        again = again or squashed_before(project, repo, feature, base, tip)
        if (again or everything) and len(commits) > 1:
            if not everything:
                foreign, lines = not_ours(project, repo, feature, base, tip, option)
                fold = not lines or any("`--all`" in line for line in lines)
                taken, more = swallowed(project, repo, feature, base, tip, option)
                together(lambda: refuse(lines), lambda: refuse(more),
                         lambda: doubts(repo, records(project), feature, base, tip, option, foreign | taken, fold))
            else:
                refuse(swallowed(project, repo, feature, base, tip, option)[1])
            return base, commits
        if any(WORK.match(subject) for _, subject in commits):
            refuse(swallowed(project, repo, feature, base, tip, option)[1])
        return base, [entry for entry in commits if WORK.match(entry[1])]
    refs = base_branches(project, repo)
    base = repo.ask("merge-base", tip, *refs) if refs else None
    for ref in refs if base else ():
        full = repo.ask("rev-parse", "--symbolic-full-name", ref) or ""
        # The base branch was force-pushed: its log knows the commit it held when this branch left it.
        left = repo.ask("merge-base", "--fork-point", full, tip) if full.startswith("refs/remotes/") else None
        if left and repo.holds(base, left):
            base = left
    known = records(project)
    own = [repo.commit(one) for one, _ in known.get(feature, [])] if repo.name == "source" else []
    first = None
    if own and all(one and repo.holds(one, tip) for one in own):  # a rebase makes these stale, all or the first ones
        first = max(own, key=lambda one: repo.count(f"{one}..{tip}"))
    if not base and not first and own and own[0] and repo.holds(own[0], tip) \
            and not any(WORK.match(subject) for _, subject in repo.log(f"{own[0]}..{tip}")):
        base = own[0]  # squashed: the later tasks' checkpoints are gone, the first one's is the base
        if not (again or everything):
            return base, []
    if not base and not first:
        raise Stop([f"problem: {repo.name}: no base branch resolves (tried the integration ref, the remote's and the local "
                    f"default branch), so where the feature starts is not known. Ask for the branch it was cut from, or the "
                    f"commit before its first one, and run again with `{option} <that>`."])
    base = base or first
    if again or everything or squashed_before(project, repo, feature, base, tip):  # from the first commit that is the feature's: its squash, or a work commit
        commits = repo.log(f"{base}..{tip}")
        ours = {*written_down(repo, {feature}, f"{base}..{tip}"), *(entry for entry in commits if WORK.match(entry[1]))}
        oldest = next((sha for sha, subject in reversed(commits) if (sha, subject) in ours), None)
        if not oldest:
            return base, []
        on_its_branch = repo.name == "workspace" and repo.branch() == f"spec/{feature}"
        start = base if on_its_branch else repo.commit(f"{oldest}^") or base
        return feature_start(project, repo, feature, tip, start, True, everything)
    before: List[str] = []
    work = [entry for entry in repo.log(f"{base}..{tip}") if WORK.match(entry[1])]
    if work and not (repo.name == "workspace" and repo.branch() == f"spec/{feature}"):
        for start in (repo.commit(f"{work[-1][0]}^"), first):
            if start and repo.holds(base, start):
                base = start
        earlier = repo.log(f"{base}..{work[-1][0]}^") if repo.commit(f"{work[-1][0]}^") else []
        if earlier:  # a merge came after them, so no base has them before it and the merged commits too
            leave = "leave the commits as they are" + (", with `--source-base HEAD`." if repo.name == "source" else ".")
            ask = f"Ask whether they belong to the feature. Yes: run again with `{option} {base[:10]} --all`. No: {leave}" if not bringing(repo, base, tip) else \
                f"It would hold what the merge brought in too: {leave}"
            before = [f"problem: {repo.name}: commits before the feature's first one, and a merge of the integration branch after them:", *listed(earlier),
                      f"  One commit would take them along. {ask}"]
        work = [entry for entry in repo.log(f"{base}..{tip}") if WORK.match(entry[1])]
    if work:
        taken, more = swallowed(project, repo, feature, base, tip, option)
        together(lambda: refuse(before), lambda: refuse(more), lambda: doubts(repo, known, feature, base, tip, option, taken))
    return base, work


def doubts(repo: Repo, known: Dict[str, List[Tuple[str, str]]], feature: str, base: str, tip: str, option: str,
           foreign: Optional[Set[str]] = None, fold: bool = True) -> None:
    """Stop when the range holds commits that belong to other work as well. `foreign`: those already asked about; `fold`: whether
    taking all of them along is a choice."""
    span = f"{base}..{tip}"
    fold = fold and not bringing(repo, base, tip)
    settle = f"Ask which commit the feature starts after, and run again with `{option} <that>`" + (", or with `--all` when all are its own." if fold else ".")
    commits, lines = repo.log(span), []
    for branch in (repo.ask("for-each-ref", "--format=%(refname)", "refs/heads") or "").splitlines():
        alone = repo.log(span, "--not", branch)
        if branch != f"refs/heads/{repo.branch()}" and len(alone) < len(commits):
            shared = [entry for entry in commits if entry not in alone]
            if all(sha in (foreign or ()) for sha, _ in shared):
                continue
            lines += [f"problem: {repo.name}: {len(shared)} of the {len(commits)} commits to squash are on "
                      f"`{branch[len('refs/heads/'):]}` too:", *listed(shared), f"  {settle}"]
    for other, points in known.items():
        inside = [one for one, _ in points if repo.commit(one) and repo.holds(one, tip) and not repo.holds(one, base)]
        if other != feature and inside:
            leave = f" {UNSQUASHED.format('To leave the commits of both as they are')}" if repo.name == "source" else ""
            lines.append(f"problem: {repo.name}: `{repo.branch()}` also holds tasks of specs/{other} after {base[:10]}; one commit "
                         f"would mix both features. {settle} The squash takes every commit after it.{leave}")
    if lines:
        raise Stop(lines)


def feature_span(project: str, repo: Repo, feature: str, given: Optional[str], again: bool, everything: bool) -> Span:
    if busy(repo):
        raise Stop(busy(repo), first=True)
    if not repo.branch():
        raise Stop([f"problem: {repo.name}: no branch is checked out. Check out the feature's branch, then run again."], first=True)
    saved = saved_head(repo)
    tip = saved or repo.text("rev-parse", "HEAD")
    if saved:
        staged(repo, saved)
    if saved and not os.path.exists(os.path.join(project, *MARKER.split("/"))):  # else a fix's squash died
        base = repo.text("rev-parse", "HEAD")  # the one that squash had, whatever was asked for then
        return Span("interrupted", base, tip, repo.log(f"{base}..{tip}"))
    found: List[Tuple[str, List[Tuple[str, str]]]] = []
    together(lambda: None if saved else staged(repo, saved),
             lambda: found.append(feature_start(project, repo, feature, tip, given, again, everything)))
    base, work = found[0]
    if not work:
        summary = git_read.changed_paths(repo.path, base, tip, "--", f":(glob)**/specs/{feature}/summary.md")
        if repo.name == "workspace":
            return Span("done" if summary else "none", base, tip, [])
        made = written_down(repo, {feature}, f"{base}..{tip}")
        if made:
            return Span("done", repo.commit(f"{made[-1][0]}^") or base, tip, made)
        if not given:
            built_here(repo, records(project).get(feature, []))
        return Span("none", base, tip, [])
    return Span(state_of(repo, base, tip, saved), base, tip, repo.log(f"{base}..{tip}"))


def built_here(repo: Repo, points: List[Tuple[str, str]]) -> None:
    """No work commit in the source repository: right when no task changed it, wrong when another branch is out."""
    branch, now = points[-1][1] if points else "", repo.branch()
    if branch != now:
        said = f"its last task was built on `{branch}`" if branch else "no record says on which branch it was built"
        raise Stop([f"problem: source: no work commits of this feature on `{now}`; {said}. Check out the feature's source branch "
                    f"and run again. {UNSQUASHED.format('When the feature changed no source file')}"], first=True)


def run_span(project: str, repo: Repo, path: str, everything: bool) -> Span:
    marker = read_marker(path)
    saved = saved_head(repo)
    found = dict(obstacles(repo, marker))
    lines = busy(repo) + found.get("branch", [])
    if lines:
        raise Stop(lines)
    staged(repo, saved)
    base, tip = base_of(repo, marker.points[repo.name]), saved or repo.text("rev-parse", "HEAD")
    commits = repo.log(f"{base}..{tip}")
    if repo.holds(base, tip) and not any(WORK.match(subject) for _, subject in commits):
        return Span("none", base, tip, [])  # squashed already: the checkpoint is no longer in the history
    if "moved" in found:
        raise Stop(found["moved"])
    foreign = not_own(repo, marker, commits)
    if foreign and not everything:
        raise Stop([f"problem: {repo.name}: commits since the checkpoint that the run did not make:", *listed(foreign),
                    "  The squash would take them along. Ask whether they belong to it: yes: run again with `--all`; no: the "
                    f"commits stay as they are, delete {MARKER}."])
    return Span(state_of(repo, base, tip, saved), base, tip, commits)


def state_of(repo: Repo, base: str, tip: str, saved: Optional[str]) -> str:
    if saved:
        return "interrupted"
    return "pushed" if repo.on_remote(f"{base}..{tip}") else "squash"


def same_tree(repo: Repo, one: str, other: str) -> bool:
    return repo.text("rev-parse", f"{one}^{{tree}}") == repo.text("rev-parse", f"{other}^{{tree}}")


def describe(repo: Repo, span: Span) -> List[str]:
    told = {"squash": f"{len(span.commits)} commit(s) to squash",
            "interrupted": f"a squash of {len(span.commits)} commit(s) died before its commit",
            "pushed": f"{repo.on_remote(f'{span.base}..{span.tip}')} of {len(span.commits)} commit(s) on a remote, not squashed",
            "done": "squashed already", "none": "no work commits"}[span.state]
    empty = " (no change in them: the squash needs no message)" if span.commits and same_tree(repo, span.base, span.tip) else ""
    return [f"{repo.name}: {span.state}: {told} on `{repo.branch()}`{empty}", f"  base: {span.base}", *listed(span.commits)]


def squash(repo: Repo, span: Span, message: str, owner: str) -> str:
    if span.state in ("none", "done"):
        repo.ask("update-ref", "-d", saved_ref(repo))  # left when the commit ended after its script was killed
        return f"{repo.name}: nothing to squash"
    if span.state == "pushed":
        return describe(repo, span)[0]
    change = not same_tree(repo, span.base, span.tip)
    if change and not message:
        raise BadInput("squash needs -m <message>")
    ref = saved_ref(repo)
    repo.text("update-ref", ref, span.tip)
    repo.text("reset", "--quiet", "--soft", span.base)
    if change:
        try:
            git_read.run(repo.path, "commit", "--quiet", "-m", message, timeout=None)
        except git_read.GitError as exc:
            repo.text("reset", "--quiet", "--soft", span.tip)
            repo.text("update-ref", "-d", ref)
            raise Stop([f"problem: {repo.name}: git refused the commit, the branch is as it was:",
                        *(f"  {line}" for line in exc.said or [str(exc)])]) from exc
        write_down(repo, owner)
    repo.text("update-ref", "-d", ref)
    now = repo.text("log", "-1", "--format=%h %s")
    return f"{repo.name}: {len(span.commits)} commit(s) squashed into {now}" if change else \
        f"{repo.name}: {len(span.commits)} commit(s) without a change dropped; HEAD is {now}"


# --- the branch of the work in the source repository ------------------------------------------------------------------

def base_refs(project: str, repo: Repo) -> List[Tuple[str, str]]:
    """(ref, its branch name without the remote's) of what may be the base branch, the most certain first:
    `sourceIntegrationRef`, else the source's own `origin/HEAD` and the first of the workspace's names that resolves."""
    config, profile = settings(project), binding(project)
    remote, default = config.get("PUSH_REMOTE") or "origin", config.get("DEFAULT_BRANCH") or "main"
    remotes = sorted(repo.text("remote").splitlines(), key=len, reverse=True)

    def named(ref: object) -> Optional[Tuple[str, str]]:
        full = (repo.ask("rev-parse", "--symbolic-full-name", str(ref)) or "") if ref and repo.commit(str(ref)) else ""
        kind, _, name = full.removeprefix("refs/").partition("/")
        if kind == "heads":
            return name, name
        return next(((name, name[len(one) + 1:]) for one in remotes if kind == "remotes" and name.startswith(f"{one}/")), None)

    own = named(profile.get("sourceIntegrationRef"))
    if own:
        return [own]
    workspace = next(filter(None, (named(ref) for ref in (profile.get("integrationRef"), f"{remote}/{default}", default))), None)
    return list(dict.fromkeys(filter(None, (named("refs/remotes/origin/HEAD"), workspace))))


def feature_of(owner: str) -> str:
    """The directory of a squash's owner; a fix on the branch of a feature is that feature's. Empty: a fix outside any."""
    found = re.match(r"fix on (?:spec/(.+?)(?:-r\d+)?$)?", owner)
    return (found.group(1) or "") if found else owner


def on_the_base(project: str, repo: Repo, feature: str) -> Tuple[List[Tuple[str, str]], ...]:
    """Forge's commits on the base branch that are on no remote: (of this feature, perhaps of it, the rest). A task's work commit does
    not name its feature: the workspace has the same subject on the feature's branch, or a review record names the branch."""
    try:
        with open(squashed_path(repo), encoding="utf-8", errors="surrogateescape") as handle:
            squashes = {mark: feature_of(owner) for owner, _, mark in (line.partition("\t") for line in handle.read().split("\n"))}
    except OSError:
        squashes = {}
    top, folder = repositories(project)[0], os.path.join(project, "specs", feature)
    here = {subject for _, subject in top.log("HEAD")} if feature and feature_of(f"fix on {top.branch()}") == feature else set()
    recorded = repo.branch() in {name for _, name in records(project).get(feature, [])}
    found: Tuple[List[Tuple[str, str]], ...] = ([], [], [])
    for line in repo.text("log", "--format=%H%x09%at%x09%s", "HEAD", "--not", "--remotes").splitlines():
        sha, _, mark = line.partition("\t")
        subject = mark.partition("\t")[2]
        named = NAMED.match(subject)
        owner = squashes.get(mark, named.group(1) if named else None)
        if owner is None and not FORGE_WORK.match(subject):
            continue
        if owner is None and feature and (recorded or subject in here):
            owner = feature
        maybe = owner is None and feature and (subject.startswith("[WIP] Fix: ") or os.path.isdir(os.path.join(folder, "tasks")))
        found[0 if feature and owner == feature else 1 if maybe else 2].append((sha, subject))
    return found


def work_branch(project: str, repo: Repo, feature: str) -> List[str]:
    """The lines of `branch`."""
    if busy(repo):
        raise Stop(busy(repo))
    now, refs = repo.branch(), base_refs(project, repo)
    if now and not refs:
        return [f"source: stay: it is not known whether `{now}` is the base branch: no name of one resolves."]
    if now and now not in [name for _, name in refs]:
        base = refs[0][0]
        beyond = repo.log(f"{base}..HEAD")
        return [f"source: on: `{now}`: " + (f"{len(beyond)} commit(s) beyond `{base}`:" if beyond else
                                            f"nothing beyond `{base}`, and {repo.count(f'HEAD..{base}')} behind it."), *listed(beyond, 5)]
    make = repo.shown("checkout -q -b <name>")
    names = sorted({name for _, name in records(project).get(feature, []) if name and name != now and repo.commit(f"refs/heads/{name}")})
    built = [f"  The earlier tasks of this feature were built on `{name}`: {repo.shown(f'checkout -q {name}')} in place of a new branch."
             for name in names if repo.count(f"{refs[0][0] if refs else 'HEAD'}..refs/heads/{name}")]
    if not now:
        return [f"source: make: no branch is checked out: {make}.", *built]
    own, maybe, rest = on_the_base(project, repo, feature)
    if own or maybe:
        whose = "of this work" if own else "that may be of this work"
        return [f"source: stay: `{now}` is the base branch and holds {len(own or maybe)} commit(s) {whose}; a new branch would leave them out of "
                "the squash.", *listed(own or maybe)]
    left = [f"  It also holds {len(rest)} work commit(s), on no remote, that nothing assigns to this work:", *listed(rest)] if rest else []
    return [f"source: make: `{now}` is the base branch, and no commit of this work is there: {make}.", *built, *left]


# --- command line ----------------------------------------------------------------------------------------------------

def feature_name(project: str, value: str) -> str:
    name = os.path.basename(os.path.normpath(value))
    if not os.path.isdir(os.path.join(project, "specs", name)):
        raise BadInput(f"no such feature directory: specs/{name}")
    return name


def light_close(project: str, feature: str) -> Tuple[List[str], List[str]]:
    """(what the close of a light task still lacks, what to know about its checks); nothing for any other feature."""
    light_step = importlib.import_module("light-step")
    folder = f"specs/{feature}"
    try:
        return light_step.unproven(project, folder) if light_step.is_light(project, folder) else ([], [])
    except light_step.Problem as exc:
        raise BadInput(str(exc)) from exc


def verdict_of(report: str) -> str:
    """The verdict of a `verification.md`: the word right after "Verdict" in a heading, or the one that begins the line below; a heading
    without either says nothing. "" when none can be read, and when several do not say the same: older reports hold more than one run, in either order."""
    found = {" ".join((beside or below).split()) for beside, below in VERDICT.findall(report) if beside or below}
    return found.pop() if len(found) == 1 else ""


def verify_close(project: str, feature: str, spans: List[Tuple[Repo, Span]]) -> Tuple[List[str], List[str]]:
    """(why a feature of the full path has to be verified again, what cannot be told): its verdict, which has to be APPROVED (a
    verify that fails after an approved one leaves the spec Complete), and the product code as committed against the code that
    `verification.md` saw. Nothing without that file: a feature that was never verified has no Complete spec, and `/frg:finalize` stops.
    Nothing once the feature was squashed: what comes later has a review of its own."""
    light_step, code_state = (importlib.import_module(name) for name in ("light-step", "code-state"))
    folder = f"specs/{feature}"
    report = os.path.join(project, folder, "verification.md")
    if spans[0][1].state not in ("squash", "pushed") or not os.path.isfile(report) or light_step.is_light(project, folder) \
            or any(span.state == "done" or written_down(repo, {feature}, f"{span.base}..{span.tip}") for repo, span in spans):
        return [], []
    with open(report, encoding="utf-8") as handle:
        text = handle.read()
    seen, verdict, unread = code_state.LINE.search(text), verdict_of(text), []
    if verdict and verdict != "APPROVED":
        way = f"Repair what it lists (`/frg:fix`) and run `/frg:verify {folder}` again" if verdict == "NEEDS WORK" else \
            "The spec itself needs revisiting: start the rework as a new task, `/frg:light`, that names this report"
        return [f"problem: the last verify did not approve this feature: {folder}/verification.md says {verdict}, whatever the status of the spec. "
                f"{way}."], []
    if not verdict:
        unread = [f"not compared: {folder}/verification.md has no single verdict that can be read (APPROVED, NEEDS WORK or REJECTED under "
                  "\"Overall Verdict\"). Read the file: go on only when it approves the feature."]
    dirty = seen.group(4) or "" if seen else ""  # the files that were not committed then, joined by "; "
    if dirty and code_state.since(project, report, None)[0].startswith("same:"):
        return [], unread
    if re.search(r"(?:^|; )and \d+ more$", dirty):
        why, names = f"files were not committed when it was written: {dirty}", []
    else:
        why, names = code_state.changed_after_review(project, report, None)
    if why:
        return [], [*unread, f"not compared: whether the code changed after {folder}/verification.md cannot be told: {why}. Say so in the summary."]
    code = quality_profile.source_root(project)
    root = os.path.relpath(code, project).replace(os.sep, "/")
    decided = AFTER_VERIFY.findall(git_read.try_text(project, "show", f"HEAD:./{folder}/verification.md") or "")

    # The commit that wrote the verdict down: after a rebase the code it saw is no ancestor any more, and the feature's own commits
    # would count as later ones. In wrapper mode it is in the other repository.
    written = (git_read.try_text(project, "log", "-1", "--format=%H", f"-S{seen.group(1)}", "HEAD", "--", f"./{folder}/verification.md") or "").strip()
    start = written if written and git_read.try_text(code, "merge-base", "--is-ancestor", written, "HEAD") is not None else seen.group(1)

    def by_finalize(name: str) -> bool:
        subjects = git_read.text(code, "log", "--format=%s", f"{start}..HEAD", "--", f":(literal){name}").splitlines()
        return bool(subjects) and all(subject.startswith(FEATURE_DOCS) for subject in subjects)

    names = [name for name in names if not any(light_step.is_named(text, name, root) for text in decided) and not by_finalize(name)]
    inside = git_read.text(code, "rev-parse", "--show-prefix").strip()
    unsure = [name for name in names if f"; {' '.join((inside + name).split())}; " in f"; {dirty}; "]
    notes = unread + ([f"not compared: not committed when {folder}/verification.md was written, so whether they changed since cannot be told: "
             f"{', '.join(unsure)}. Say so in the summary."] if unsure else [])
    names = [name for name in names if name not in unsure]
    if not names:
        return [], notes
    # all of them: the way out has to name each
    return [f"problem: the code changed after its verdict: {', '.join(names)}. {folder}/verification.md does not hold for it. Run `/frg:verify {folder}` again. "
            "Only when the user, shown these files, says to go on without it: add the line `**After the verify**: <each of these files>: <what "
            "changed, and the user's words>` to that file, commit it, and run the command again."], notes


def fix_close(project: str, path: str) -> List[str]:
    """What the close of a `/frg:fix` run still lacks; only uncommitted code when its commits change nothing but Forge's records."""
    light_step, code_state, task_review = (importlib.import_module(name) for name in ("light-step", "code-state", "task-review"))
    marker, repo = read_marker(path), repositories(project)[-1]
    base, code = base_of(repo, marker.points[repo.name]), quality_profile.source_root(project)
    users, inside = users_files(repo, marker.before), git_read.text(code, "rev-parse", "--show-prefix").strip()

    def theirs(names: List[str]) -> Set[str]:
        return {name for name in names if inside + name in users}

    lacks = light_step.not_committed(project, theirs, "`python3 scripts/forge/wip-commits.py claim --user <the files>`", repo.inside + inside)
    records = [f":(exclude){name}" for name in code_state.RECORDS] if os.path.samefile(code, project) else []
    if not git_read.changed_paths(code, base, "HEAD", "--", ".", *records):
        return lacks
    root = os.path.relpath(code, project).replace(os.sep, "/")
    said = light_step.kinds_of(fix_words(path))
    place = f'under "## Checks not run" of {MARKER}'
    found = task_review.blocks(path)
    last = found[-1] if found else None
    review = 'the code review (`_implement-pipeline.md`, "Code Review"), which ends with `python3 scripts/forge/task-review.py record --verdict <verdict>`'
    if "code review" not in said:
        if last is None:
            lacks.append(f"no code review of this code is recorded. Run {review}. Only when it cannot run, or the user said that it is not wanted: "
                         f"`- Code review: <not run, and why>` {place}")
        elif last["verdict"] not in ("APPROVE", "WARNINGS"):
            lacks.append("the last code review blocks. Repair what it found and run its one re-review, which records again. What blocked was taken back, "
                         f"or repaired after the re-review: `- Code review: <what blocked, and what became of it>` {place}")
        elif repo.commit(last["commit"]) is None:
            lacks.append(f"the commit that the last code review saw is not in this repository: {last['commit'] or 'none named'}. Run {review}")
        else:
            names = git_read.changed_paths(code, last["commit"], "HEAD", "--", *code_state.product_paths(project, code))
            names = light_step.unnamed(names, said.get("after the review", []), root)
            if names:
                lacks.append(f"changed after the last code review: {', '.join(names)}. Run it over them, and it records again. A repair that needs no "
                             "second review (`_code-review.md`, \"Warning\"), once the checks have passed: `python3 scripts/forge/task-review.py repair`. "
                             f"Otherwise: `- After the review: <these files>: <what changed, and why nobody else has read it>` {place}")
    top = repositories(project)[0]
    began = top.ask("log", "-1", "--format=%at", marker.points["workspace"].commit)
    start = datetime.datetime.fromtimestamp(int(began), datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if began else ""
    return lacks + light_step.checks_lack(project, base, start, theirs, said, place, '`_implement-pipeline.md`, "Verify",')[0]


def users_versions(project: str, path: str) -> str:
    """The line about files that the fix committed and that the user changed since."""
    code_state = importlib.import_module("code-state")
    marker, repo = read_marker(path), repositories(project)[-1]
    base, code = base_of(repo, marker.points[repo.name]), quality_profile.source_root(project)
    users, inside = users_files(repo, marker.before), git_read.text(code, "rev-parse", "--show-prefix").strip()
    committed = git_read.changed_paths(code, base, "HEAD")
    names = [repo.inside + inside + name for name in code_state.uncommitted(project) if name in committed and inside + name in users]
    return f"- {', '.join(names)}: changed by the user meanwhile and left uncommitted. The commit holds the version of the fix; the checks may " \
           "have seen the user's." if names else ""


def fix_words(path: str) -> str:
    """The lines of the marker about checks that did not run."""
    with open(path, encoding="utf-8") as handle:
        return importlib.import_module("light-step").section(handle.read(), "Checks not run").strip()


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    verbs = parser.add_subparsers(dest="verb", required=True)
    for name in ("check", "claim", "clean", "branch", "stage", "rollback", "status", "squash"):
        verb = verbs.add_parser(name)
        verb.add_argument("--root", default=quality_profile.REPO, help="the project (default: the one this script is in)")
        if name == "claim":
            whose = verb.add_mutually_exclusive_group(required=True)
            whose.add_argument("--user", action="store_true")
            whose.add_argument("--run", action="store_true")
            verb.add_argument("paths", nargs="*")
        if name == "branch":
            verb.add_argument("--feature", default="")
        if name == "rollback":
            verb.add_argument("--pushed-ok", action="store_true")
        if name in ("status", "squash"):
            verb.add_argument("--base")
            verb.add_argument("--source-base")
            verb.add_argument("--again", action="store_true")
            verb.add_argument("--all", action="store_true")
        if name == "status":
            verb.add_argument("--feature", required=True)
        if name == "squash":
            verb.add_argument("repository", choices=("workspace", "source"))
            what = verb.add_mutually_exclusive_group(required=True)
            what.add_argument("--feature")
            what.add_argument("--wip", action="store_true")
            verb.add_argument("-m", "--message", default="")
    args = parser.parse_args(argv)
    project = os.path.realpath(args.root)
    path = os.path.join(project, *MARKER.split("/"))
    try:
        if args.verb == "check":
            check(project, path)
            print("ok")
        elif args.verb == "stage":
            stage(project, path)
        elif args.verb == "branch":
            repos = repositories(project)
            if len(repos) < 2:
                raise BadInput(NO_SOURCE)
            here = feature_of(f"fix on {repos[0].branch()}")
            feature = feature_name(project, args.feature) if args.feature else \
                here if here and os.path.isdir(os.path.join(project, "specs", here)) else ""
            print("\n".join(work_branch(project, repos[1], feature)))
        elif args.verb in ("rollback", "claim", "clean"):
            for line in rollback(project, path, args.pushed_ok) if args.verb == "rollback" else \
                    claim(project, path, args.user, args.paths) if args.verb == "claim" else clean(project):
                print(line, flush=True)
        else:
            given = {"workspace": args.base, "source": args.source_base}
            repos = repositories(project)
            if args.verb == "status":
                feature, stopped, open_work = feature_name(project, args.feature), False, False
                spans: List[Tuple[Repo, Span]] = []
                for repo in repos:
                    try:
                        span = feature_span(project, repo, feature, given[repo.name], args.again, args.all)
                        print("\n".join(describe(repo, span)))
                        spans.append((repo, span))
                        open_work = open_work or span.state in ("squash", "pushed")
                    except Stop as stop:
                        print("\n".join(stop.lines))
                        stopped, open_work = True, open_work or not stop.first
                if open_work:
                    lacks, notes = light_close(project, feature)
                    print(*notes, *(f"before the squash: {line}" for line in lacks), sep="\n", end="\n" if lacks or notes else "")
                if not stopped and not args.again:
                    problems, notes = verify_close(project, feature, spans)
                    print(*problems, *notes, sep="\n", end="\n" if problems or notes else "")
                    stopped = bool(problems)
                return 1 if stopped else 0
            repo = next((one for one in repos if one.name == args.repository), None)
            if repo is None:
                raise BadInput(NO_SOURCE)
            owner = fixes_of(project) if args.wip else feature_name(project, args.feature)
            refused = None
            try:
                span = run_span(project, repo, path, args.all) if args.wip else \
                    feature_span(project, repo, owner, given[repo.name], args.again, args.all)
            except Stop as stop:
                if args.wip or stop.first:
                    raise
                refused = stop.lines
            asked = refused is not None or span.state in ("squash", "pushed")
            lacks = [] if not asked else fix_close(project, path) if args.wip else light_close(project, owner)[0]
            if refused and not lacks:
                raise Stop(refused)
            if lacks:
                raise Stop([*(refused or []), f"problem: {'the fix' if args.wip else f'the light task specs/{owner}'} cannot be closed yet. Nothing was changed.", *(f"  - {line}" for line in lacks),
                            f"  {'Then' if args.wip else 'Commit what you add, then'} run the command again. Such a line stands in the report to the user too."])
            print(squash(repo, span, args.message, owner))
            words = "\n".join(filter(None, (fix_words(path), users_versions(project, path)))) if args.wip else ""
            if words:
                print(f"say in the report to the user, under Not checked:\n{words}")
        return 0
    except Stop as stop:
        print("\n".join(stop.lines))
        return stop.code
    except (BadInput, OSError, git_read.GitError, quality_profile.ProfileError) as exc:
        print(f"wip-commits: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
