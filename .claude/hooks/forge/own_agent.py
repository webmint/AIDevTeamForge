#!/usr/bin/env python3
"""Print the project's own agent that has the name of an agent Forge ships, if there is one.

Called by install.sh and update.sh, imported by runner-guard.py; not a hook itself.

Usage: python3 .claude/hooks/forge/own_agent.py <project>/.claude/agents <name>

Prints the path, relative to that folder, of a `<name>.md`, or of any agent file whose frontmatter says `name: <name>`,
that lacks Forge's mark (the frontmatter comment `# Forge-owned`); nothing when there is none. Exit code 0.
"""
import os
import re
import sys

FORGE_MARK = "# Forge-owned"


def own_agent(agents: str, agent: str) -> str:
    named = re.compile(rf"^name:\s*(['\"]?){re.escape(agent)}\1\s*(?:#.*)?$", re.M)
    for folder, folders, files in os.walk(agents):
        folders[:] = sorted(name for name in folders if not name.startswith("."))
        for name in sorted(files):
            if not name.endswith(".md"):
                continue
            path = os.path.join(folder, name)
            with open(path, encoding="utf-8-sig", errors="replace") as handle:
                text = handle.read()
            head = text.split("\n---", 1)[0] if text.startswith("---") else ""
            relative = os.path.relpath(path, agents)
            if FORGE_MARK not in head and (named.search(head) or relative == f"{agent}.md"):
                return relative
    return ""


if __name__ == "__main__":
    print(own_agent(sys.argv[1], sys.argv[2]))
