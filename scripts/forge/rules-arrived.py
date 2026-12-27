#!/usr/bin/env python3
"""Were the project's rules in an agent's context before its first write? (Forge-owned)

    rules-arrived.py <transcript.jsonl> [...] [--section 3.2 ...] [--section docs/orders.md] [--root <project>]

A subagent's transcript is `~/.claude/projects/<project>/<session>/subagents/agent-<id>.jsonl`. Counted is the text of
prompts, attachments and tool results up to the first Edit, Write or writing shell command (the whole transcript when
the agent wrote nothing), however it got there. A section of `<root>/constitution.md` is there when each of its lines
is; so are the Rules of an area document, named by its path. A block delivered in parts must have all of them. With --section each named section (subsections included)
must be there; without it, at least the block `rules-for.py` adds, or one whole section. One line per file; exit 0 when arrived, 1 when not, 2 on an error.
"""
import argparse
import importlib.util
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("rules_for", os.path.join(HERE, "rules-for.py"))
rules_for = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rules_for)

SHELL_WRITE = re.compile(r"(?<![<>=&\d-])>{1,2}(?!\s*(?:&|/dev/null))|\bsed\s+(?:-\w+\s+)*-i|\btee\b|write_text\(")


def strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from strings(item)


def is_write(block):
    if block.get("name") in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
        return True
    command = block.get("input", {}).get("command") if block.get("name") == "Bash" else None
    return isinstance(command, str) and bool(SHELL_WRITE.search(command))


def context_before_write(path):
    """(the text given to the agent before its first write, the writing tool's name or None)."""
    given = []
    with open(path, encoding="utf-8", errors="replace") as handle:
        for line in handle:
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            kind = entry.get("type")
            message = entry.get("message") if isinstance(entry.get("message"), dict) else {}
            if kind == "assistant":
                for block in message.get("content", []):
                    if isinstance(block, dict) and block.get("type") == "tool_use" and is_write(block):
                        return "\n".join(given), block["name"]
            elif kind == "user":
                given += strings(message.get("content"))
            elif kind == "attachment":
                attached = entry.get("attachment") if isinstance(entry.get("attachment"), dict) else {}
                # a hook's own record (its stdout) is not in the model's context; the text it adds there is
                if not str(attached.get("type")).startswith("hook_") or attached["type"] == "hook_additional_context":
                    given += strings(attached)
    return "\n".join(given), None


def present(section, text):
    return all(line.strip() in text for line in section.body if line.strip())


def judge(path, sections, wanted, areas=()):
    """(arrived, what to print)."""
    text, tool = context_before_write(path)
    when = f"before the first write ({tool})" if tool else "(the agent wrote nothing)"
    code = [s for s in sections if rules_for.is_copied(s)]
    there = [s.number or s.title for s in code if present(s, text)]
    said = f"{len(there)} of {len(code)} sections with rules whole ({', '.join(there) or 'none'})"
    if areas:
        said += f", the rules of {len([a for a in areas if present(a, text)])} of {len(areas)} area documents " \
                f"({', '.join(a.title for a in areas if present(a, text)) or 'none'})"
    given = {}
    for i, n in re.findall(re.escape(rules_for.MARKER) + r", part (\d+) of (\d+)", text):
        given.setdefault(int(n), set()).add(int(i))
    lost = [f"{i} of {n}" for n, seen in given.items() for i in range(1, n + 1) if i not in seen]
    if lost:
        return False, f"NOT arrived {when}: part {', '.join(lost)} is missing; {said}"
    if not wanted:
        return rules_for.MARKER in text or bool(there), f"{said} {when}"
    missing = [n for n in wanted if n not in [a.title for a in areas if present(a, text)]
               and (not all(present(s, text) for s in sections if s.number == n or s.number.startswith(n + "."))
               or not any(s.number == n or s.number.startswith(n + ".") for s in sections))]
    if missing:
        return False, f"NOT arrived {when}: § {', § '.join(missing)}; {said}"
    return True, f"arrived {when}: § {', § '.join(wanted)}; {said}"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("transcripts", nargs="+")
    parser.add_argument("--section", action="append", default=[])
    parser.add_argument("--root", default=os.path.dirname(os.path.dirname(HERE)))
    args = parser.parse_args(argv)
    code = 0
    try:
        with open(os.path.join(args.root, "constitution.md"), encoding="utf-8") as handle:
            sections = rules_for.parse(handle.read(), args.root)
        areas = rules_for.areas_for(args.root, []).every
        for path in args.transcripts:
            arrived, line = judge(path, sections, args.section, areas)
            print(f"{path}: {line}")
            code = code or (0 if arrived else 1)
    except (OSError, UnicodeDecodeError) as error:
        print(f"rules-arrived: {error}", file=sys.stderr)
        return 2
    return code


if __name__ == "__main__":
    sys.exit(main())
