#!/usr/bin/env python3
"""The rules and the borders of a step of a light task (`/frg:light`), read from its page `light-plan.md` (Forge-owned).

Usage:
  python3 scripts/forge/light-step.py rules specs/<directory> [<step>]
      Writes `.claude/.gate-logs/<directory>-rules[-<step>].md`: the constitution's rules for the files of that step (without a step:
      of the whole plan), the test rules, the implementer rules and "Existing types", in a wrapper project the rules for the
      source repository too. Prints the path with the number of lines and tokens, and whether
      the whole plan's rules hold all of it. Made anew at every call.
  python3 scripts/forge/light-step.py check specs/<directory>
      Compares what differs from the page's **Base**, committed or not, with the files the plan names. Prints
      `planned: <n> files, changed: <m> files (<p> product files), <k> added lines`, then one line per file outside the plan. Not counted:
      Forge's records and scripts, `docs/`, and the files under **Not mine**. A file that "## Departures" names is explained.
      Exit 1 when a file lies outside.

The plan's files stand under `## Files` as `- <path> (new | changed) - ...`, in a plan of several steps below headings
`### Step <n>: ...`. A path may be a folder (`src/x/`) or a pattern (`src/**/*.ts`). In a wrapper project they are written
from the workspace or from the source repository.

Exit codes: 0 done; 1 files outside the plan; 2 bad input or git failed. Python 3.9+, standard library only.
"""
from __future__ import annotations

import argparse
import importlib
import os
import re
import subprocess
import sys
from typing import List

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import git_read  # noqa: E402  (sibling modules; path set above)
import quality_profile  # noqa: E402

code_state = importlib.import_module("code-state")
delivered = importlib.import_module("delivered-sizes")
COMMANDS = os.path.join(".claude", "commands")
SHARED = (("_test-rules.md", None), ("_implement-pipeline.md", "Implementer Rules"), ("_plan-checks.md", "Existing types"))
BESIDES = re.compile(r"(^|/)(migrations?|scripts)/", re.IGNORECASE)  # no product files on the scale of `_door.md`
ITEM = re.compile(r"^\s*- (?:`([^`]+)`|(\S+))")


class Problem(Exception):
    """Bad input; the text says what to do."""


def read(path: str) -> str:
    try:
        with open(path, encoding="utf-8") as handle:
            return handle.read()
    except (OSError, UnicodeDecodeError) as error:
        raise Problem(f"cannot read {path}: {error}") from error


def section(text: str, title: str, level: str = "##") -> str:
    """The section with this heading (a prefix is enough: `Step 2`), without the heading's own line; "" when missing."""
    found = None  # the last one: the ticket's own words stand above the plan and may hold the same heading
    for found in re.finditer(rf"(?m)^{level} {re.escape(title)}(?!\w).*$", text):
        pass
    if not found:
        return ""
    rest = text[found.end():]
    end = re.search(rf"(?m)^#{{1,{len(level)}}} ", rest)
    return rest[:end.start()] if end else rest


def field(text: str, name: str) -> str:
    found = re.search(rf"(?m)^\*\*{name}\*\*:[ \t]*(.*)$", text)
    return found.group(1).strip() if found else ""


def planned(page: str, step: str = "") -> List[str]:
    """The paths of the plan, or of one step of it."""
    files = section(page, "Files")
    if step:
        files = section(files, f"Step {step}", "###") or ("" if re.search(r"(?m)^### Step ", files) else files)
    paths = [(m.group(1) or m.group(2)).rstrip(",:") for m in map(ITEM.match, files.splitlines()) if m]
    if not paths:
        raise Problem(f"the page names no files for step {step}" if step else "the page names no files under ## Files")
    return paths


def in_source(path: str, root: str) -> str:
    """A path of the page, relative to the repository of the code."""
    path = path.removeprefix("./")
    return path.removeprefix(root + "/") if root != "." else path


def covers(entry: str, name: str) -> bool:
    if entry.endswith("/"):
        return name.startswith(entry)
    if "*" not in entry:
        return name == entry
    pattern = re.escape(entry).replace(r"\*\*/", "(?:.*/)?").replace(r"\*\*", ".*").replace(r"\*", "[^/]*")
    return re.fullmatch(pattern, name) is not None


def is_named(text: str, name: str, root: str) -> bool:
    """Whether the text names this file as a whole; in a wrapper project from the workspace or from the source."""
    names = [name] if root == "." else [name, f"{root}/{name}"]
    return any(re.search(rf"(?:^|[\s,;`\"'(]){re.escape(each)}(?=[.:)]*(?:[\s,;`\"']|$))", text) for each in names)


def selected(project: str, files: List[str]) -> str:
    """The constitution's rules for these files."""
    done = subprocess.run([sys.executable, os.path.join(project, "scripts", "forge", "rules-for.py"), "select", "--files", *files],
                          cwd=project, capture_output=True, text=True)
    if done.returncode:
        raise Problem(f"rules-for.py: {done.stderr.strip()}")
    return done.stdout


def rule_lines(block: str) -> "set[str]":
    """The lines from the first section on, without the note above them on what was picked."""
    found = re.search(r"(?m)^#{2,6} (?!Project rules)", block)
    return set(block[found.start():].splitlines()) if found else set()


def write_rules(project: str, directory: str, page: str, step: str) -> str:
    chosen = selected(project, planned(page, step))
    parts = [chosen]
    for name, title in SHARED:
        text = read(os.path.join(project, COMMANDS, name))
        parts.append(f"## {title}\n{section(text, title)}" if title else text)
    if quality_profile.source_root(project) != project:
        parts.append(read(os.path.join(project, COMMANDS, "_source-repo.md")))
    folder = os.path.join(".claude", ".gate-logs")
    os.makedirs(os.path.join(project, folder), exist_ok=True)
    target = os.path.join(folder, f"{os.path.basename(directory)}-rules{'-' + step if step else ''}.md")
    text = "\n\n".join(part.strip() for part in parts) + "\n"
    with open(os.path.join(project, target), "w", encoding="utf-8") as handle:
        handle.write(text)
    held = bool(step) and not rule_lines(chosen) - rule_lines(selected(project, planned(page)))
    end = "held by the whole plan's rules" if held else "read it to its end"
    return f"{target}: {text.count(chr(10))} lines, about {len(text) // 4000 + 1}k tokens; {end}"


def check(project: str, page: str) -> int:
    repo = quality_profile.source_root(project)
    root = os.path.relpath(repo, project).replace(os.sep, "/")
    base = field(page, "Base").strip("`").split(" ")[0]
    if not base or git_read.try_text(repo, "rev-parse", "--verify", "--quiet", f"{base}^{{commit}}") is None:
        raise Problem(f"**Base** of the page is no commit of {root}: {base or 'missing'}")
    paths = code_state.code_paths(project, repo)
    if repo == project:
        paths += [":(exclude)docs", ":(exclude)scripts/forge"]
    names = {*git_read.changed_paths(repo, base, "--", *paths), *git_read.untracked(repo, *paths)}
    changed = {in_source(name, root) for name in names}
    changed |= beside(repo, base) if repo == project else set()
    theirs, inside = field(page, "Not mine"), git_read.text(project, "rev-parse", "--show-prefix").strip()
    folders = [in_source(quoted or plain, root) for quoted, plain in re.findall(r"[\"`]([^\"`]+/)[\"`]|([^\s,;`\"']+/)(?=[\s,;`\"']|$)", theirs)]
    for name in sorted(changed):  # the user's: named from the project, or from the top of the repository as `git status` does
        names = {name, os.path.normpath(os.path.join(inside, name)).replace(os.sep, "/")} if inside else {name}
        if any(is_named(theirs, each, root) or each.startswith(tuple(folders)) for each in names):
            changed.discard(name)
    plan = [in_source(path, root) for path in planned(page)]
    told = section(page, "Departures")
    outside = sorted(name for name in changed if not is_named(told, name, root) and not any(covers(entry, name) for entry in plan))
    binding = os.path.join(project, ".claude", quality_profile.BINDING_NAME)
    generated = (quality_profile.load(binding) if os.path.isfile(binding) else {}).get("generatedDirs") or []
    product = sum(delivered.is_product(name, generated) and not BESIDES.search(name) for name in changed)
    print(f"planned: {len(plan)} files, changed: {len(changed)} files ({product} product files), {added_lines(repo, base, changed, root)} added lines")
    for name in outside:
        print(f"outside the plan: {name}")
    return 1 if outside else 0


def beside(project: str, base: str) -> "set[str]":
    """Changed files of a larger repository beside the folder that holds the project."""
    inside = git_read.text(project, "rev-parse", "--show-prefix").strip()
    if not inside:
        return set()
    top = os.path.normpath(os.path.join(project, *[".."] * inside.rstrip("/").count("/"), ".."))
    names = {*git_read.changed_paths(top, base), *git_read.untracked(top)}
    return {os.path.relpath(os.path.join(top, name), project).replace(os.sep, "/") for name in names if not name.startswith(inside)}


def added_lines(repo: str, base: str, names: "set[str]", root: str) -> int:
    count = 0
    for line in git_read.text(repo, "-c", "core.quotepath=off", "diff", "--no-renames", "--numstat", base).splitlines():
        added, _, name = line.split("\t", 2)
        count += int(added) if in_source(name, root) in names and added.isdigit() else 0
    for name in git_read.untracked(repo):
        if in_source(name, root) in names:
            count += len(git_read.file_lines(os.path.join(repo, name)) or [])
    return count


def main() -> int:
    parser = argparse.ArgumentParser(description="Rules and borders of a step of a light task.")
    parser.add_argument("what", choices=("rules", "check"))
    parser.add_argument("directory", help="specs/<directory>")
    parser.add_argument("step", nargs="?", default="")
    parser.add_argument("--project", default=quality_profile.REPO, help=argparse.SUPPRESS)
    args = parser.parse_args()
    try:
        project = os.path.abspath(args.project)
        page = read(os.path.join(project, args.directory.rstrip("/"), "light-plan.md"))
        if args.what == "check":
            return check(project, page)
        print(write_rules(project, args.directory.rstrip("/"), page, args.step))
        return 0
    except (Problem, git_read.GitError, quality_profile.ProfileError) as error:
        print(f"light-step: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
