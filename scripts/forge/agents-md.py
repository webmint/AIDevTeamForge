#!/usr/bin/env python3
"""The AGENTS.md files whose rules reach no session, each with what makes Claude Code read it. (Forge-owned)

    python3 scripts/forge/agents-md.py [--root <project>]

By default, Claude Code reads AGENTS.md by itself only where no CLAUDE.md stands in the working directory or above it, and a Forge project
has one (code.claude.com/docs/en/memory.md, "AGENTS.md"). Writes nothing. One entry per file:

    AGENTS.md -> CLAUDE.md: @AGENTS.md                        a line of its own in CLAUDE.md
    pkg/AGENTS.md -> new file pkg/CLAUDE.md: @AGENTS.md       loaded when Claude works in that folder
    client/pkg/AGENTS.md -> new file .claude/rules/<name>.md: and the file's text, indented by four spaces: the same for
                                                              the source repository of a wrapper, which holds no file of Claude's

Not named: a file that is imported already (also through another file, or from a rule), one that is the same file as a
CLAUDE.md through a link, and one beside or below a CLAUDE.md of the team's own, which Claude Code read instead before too.
A file above the project counts up to the top of its git repository. Without `.claude/project-config.json` the source
repository of a wrapper is not known: a line says so, and nothing is called read. Exit 0; 2 when the project cannot be read.
"""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import git_read  # noqa: E402  (sibling module; path set above)
import quality_profile  # noqa: E402
import spec_refs  # noqa: E402

NAME = "AGENTS.md"
OWN = ("CLAUDE.md", os.path.join(".claude", "CLAUDE.md"))  # CLAUDE.local.md is one developer's
IMPORT = re.compile(r"(?<!\S)[*_-]*@((?:\\ |[^\s`])+)")
HOPS = 4  # how deep Claude Code follows imports
UNKNOWN = ("agents-md: SOURCE_ROOT is not known yet (no .claude/project-config.json), so the source repository of a wrapper "
           "is not looked into. Run this again once that file is written.")


def imports(path):
    """The files that this one imports, not through code or comments."""
    with open(path, encoding="utf-8", errors="replace") as handle:
        text = re.sub(r"<!--.*?-->", "", handle.read(), flags=re.S)
    fence = None
    for line in text.splitlines():
        before, fence = fence, spec_refs.fence_update(fence, line)
        if before is not None or fence is not None:
            continue
        for start, end, _ in reversed(spec_refs.code_spans(line)):
            line = line[:start] + "`" + line[end:]
        for found in IMPORT.finditer(line):
            name = os.path.join(os.path.dirname(os.path.realpath(path)), os.path.expanduser(found.group(1).replace("\\ ", " ")))
            yield next((one for one in (name, name.rstrip(".,;:!?)\"'*_")) if os.path.isfile(one)), "")


def loaded(paths):
    """These files and what they import, as real paths."""
    found, now = set(), {os.path.realpath(path) for path in paths if os.path.isfile(path)}
    for _ in range(HOPS + 1):
        found |= now
        now = {os.path.realpath(one) for path in now for one in imports(path) if one} - found
    return found


def below(folder):
    """The folders under this one with an AGENTS.md that git does not ignore."""
    listed = git_read.try_text(folder, "ls-files", "-z", "-c", "-o", "--exclude-standard", "--", f":(glob)**/{NAME}")
    if listed is not None:
        names = {os.path.dirname(one) for one in listed.split("\0") if one}
    else:
        names = set()
        for at, folders, files in os.walk(folder):
            folders[:] = [one for one in folders if one != "node_modules" and not one.startswith(".")]
            names |= {os.path.relpath(at, folder)} if NAME in files else set()
    return sorted(one for one in names if one not in ("", ".") and ".claude" not in one.split(os.sep) and os.path.isfile(os.path.join(folder, one, NAME)))


def has_own(folder):
    return any(os.path.isfile(os.path.join(folder, one)) for one in OWN)


def above(root):
    """The folders over the project in its repository, the highest first; none when the team has a CLAUDE.md there."""
    top = (git_read.try_text(root, "rev-parse", "--show-toplevel") or "").strip()
    found, at = [], root
    while top and at != os.path.realpath(top) and os.path.dirname(at) != at:
        at = os.path.dirname(at)
        found.insert(0, at)
    return [] if any(map(has_own, found)) else found


def unread(root, source):
    """(the AGENTS.md, where to write, the text) of each one that no session reads."""
    if not has_own(root):
        return
    rules = [os.path.join(at, one) for at, _, files in os.walk(os.path.join(root, ".claude", "rules"), followlinks=True) for one in files if one.endswith(".md")]
    known = loaded([os.path.join(root, one) for one in OWN] + rules)
    wrapped = source != root and not has_own(source)
    shown = lambda path, start=root: os.path.relpath(path, start).replace(os.sep, "/")
    at_start = [os.path.join(one, name) for one in (*above(root), root, *([source] if wrapped else [])) for name in (NAME, os.path.join(".claude", NAME))]
    others = [os.path.join(root, one) for one in below(root)]
    inside = [(one, False) for one in others if source == root or not (one + os.sep).startswith(source + os.sep)] + [(os.path.join(source, one), True) for one in (below(source) if wrapped else ())]
    line = lambda path, start: "@" + shown(path, start).replace(" ", "\\ ")
    for path in at_start:
        if os.path.isfile(path) and os.path.realpath(path) not in known:
            known.add(os.path.realpath(path))
            yield shown(path), "CLAUDE.md", line(path, root)
    for folder, clients in inside:
        path = os.path.join(folder, NAME)
        if os.path.realpath(path) in known or has_own(folder):
            continue
        if not clients:
            yield shown(path), "new file " + shown(os.path.join(folder, "CLAUDE.md")), "@" + NAME
            continue
        rule = os.path.join(root, ".claude", "rules", "agents-md-" + "-".join(re.findall(r"[^\W_]+", shown(folder))).lower() + ".md")
        pattern = re.sub(r"([\[\]*?{}])", r"\\\1", shown(folder)).replace("'", "''")
        yield shown(path), "new file " + shown(rule), "\n".join(("---", "paths:", f"  - '{pattern}/**'", "---", line(path, os.path.dirname(rule))))


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--root", default=".")
    root = os.path.realpath(parser.parse_args().root)
    try:
        found = list(unread(root, os.path.realpath(quality_profile.source_root(root))))
    except (OSError, quality_profile.ProfileError, git_read.GitError) as error:
        print(f"agents-md: {error}", file=sys.stderr)
        return 2
    for path, where, text in found:
        print(f"{path} -> {where}:" + (" " + text if "\n" not in text else "".join("\n    " + one for one in text.split("\n"))))
    if not os.path.isfile(os.path.join(root, ".claude", quality_profile.PROJECT_CONFIG_NAME)):
        print(UNKNOWN)
    elif not found:
        print("agents-md: Claude Code reads every AGENTS.md here")
    return 0


if __name__ == "__main__":
    sys.exit(main())
