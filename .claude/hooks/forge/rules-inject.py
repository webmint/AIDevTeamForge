#!/usr/bin/env python3
"""Rules delivery (Forge-owned hook on PreToolUse Agent, SubagentStart, PostToolUse Agent and PostToolBatch).

A writer or reviewer agent starts with the constitution's rules for the files its prompt names, and those of the area
documents (`rules-for.py`), already in its context, so it does not depend on the agent opening them. The hook changes no tool input and takes no permission
decision: the user's permission rules and auto mode judge every launch as before.

    rules-inject.py record   PreToolUse: notes the files an agent's prompt names (SubagentStart gets no prompt)
    rules-inject.py part N   SubagentStart: part N of the agent's rules as additionalContext (one hook may add 10,000
                             characters, so settings register parts 1 to 15)
    rules-inject.py done     PostToolUse marks a background launch; PostToolBatch forgets the notes of every finished
                             or refused call of the batch

The first part to run builds all parts and stores them under the agent's id; every part, also after a resume, reads
that one copy. Agents of one type started at the same time each get the rules for the files of all of them.

Which agents: a project agent (by the `name` of any file under `.claude/agents/`) that may write (Edit or Write among
its tools) or whose name ends in `-reviewer`; never tech-writer, Forge's own `runner` or a built-in type. The project is the nearest
folder above the working directory that holds `constitution.md` and `.claude/`, else CLAUDE_PROJECT_DIR; the script
that reads it is always this installation's own.

Nothing is printed to block or decide anything, and every run exits 0. A failure is told to the agent and the user.
FORGE_RULES_INJECT=0 turns the delivery off.
"""
import contextlib
import importlib.util
import json
import os
import re
import shutil
import sys
import tempfile
import time

PARTS = 15
NEVER = ("tech-writer",)
LENSES = ("architect", "qa-engineer")  # they review plans, with or without a write tool
GATE = re.compile(r"^Independent gate reviewer\.", re.MULTILINE)  # the first line of _independent-gate.md's prompt
REPEAT = re.compile(r"^(Re-check only|Correct citations only):", re.MULTILINE)
NOTE_SECONDS = 6 * 3600  # a note left behind by an interrupted session
BACKGROUND_SECONDS = 60  # a background agent can start after its launch call has returned
SESSION_SECONDS = 7 * 86400  # stored parts are kept this long for resumed agents
SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "scripts", "forge", "rules-for.py")


def rules_for():
    spec = importlib.util.spec_from_file_location("rules_for", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.dont_write_bytecode = True
    spec.loader.exec_module(module)
    return module


def find_project(cwd, env):
    """The folder with constitution.md and .claude/: up from cwd, else CLAUDE_PROJECT_DIR, else None."""
    folder = os.path.abspath(cwd)
    candidates = []
    while True:
        candidates.append(folder)
        parent = os.path.dirname(folder)
        if parent == folder:
            break
        folder = parent
    candidates.append(env.get("CLAUDE_PROJECT_DIR") or "")
    return next((c for c in candidates if c and os.path.isfile(os.path.join(c, "constitution.md"))
                 and os.path.isdir(os.path.join(c, ".claude"))), None)


def field(front, key):
    """A frontmatter value with its `- item` lines, or None when the key is absent."""
    found = re.search(rf"^{key}:(.*(?:\n[ \t]*-.*)*)", front, re.MULTILINE)
    return found.group(1) if found else None


def takes_rules(project, name):
    if not isinstance(name, str) or name in NEVER:
        return False
    for folder, _, files in os.walk(os.path.join(project, ".claude", "agents")):
        for file in sorted(files):
            if not file.endswith(".md"):
                continue
            try:
                with open(os.path.join(folder, file), encoding="utf-8") as handle:
                    front = re.match(r"---\n(.*?)\n---", handle.read(), re.DOTALL)
            except (OSError, UnicodeDecodeError):
                continue
            if not front or (field(front.group(1), "name") or "").strip(" \"'") != name:
                continue
            if name in LENSES or name.endswith("-reviewer"):
                return True
            if front.group(1).startswith("# Forge-owned"):  # Forge's `runner`: its specialists change the code
                return False
            tools, denied = field(front.group(1), "tools"), field(front.group(1), "disallowedTools") or ""
            return any(re.search(rf"\b{tool}\b", tools if tools is not None else tool)
                       and not re.search(rf"\b{tool}\b", denied) for tool in ("Edit", "Write"))
    return False


def safe(name):
    return re.sub(r"[^\w-]", "_", str(name))


def state_root(env):
    user = os.getuid() if hasattr(os, "getuid") else "user"
    return env.get("FORGE_RULES_STATE") or os.path.join(tempfile.gettempdir(), f"forge-rules-{user}")


def session_dir(data, env):
    return os.path.join(state_root(env), safe(data.get("session_id")))


def note_path(data, env, call):
    return os.path.join(session_dir(data, env), "note-" + safe(call))


def save(path, value):
    """Writes the whole file or nothing; returns the temporary file's name."""
    handle, temporary = tempfile.mkstemp(dir=os.path.dirname(path))
    with os.fdopen(handle, "w", encoding="utf-8") as out:
        json.dump(value, out)
    return temporary


def load(path):
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return None


def sweep(root):
    for name in os.listdir(root):
        folder = os.path.join(root, name)
        with contextlib.suppress(FileNotFoundError):
            if time.time() - os.path.getmtime(folder) > SESSION_SECONDS:
                shutil.rmtree(folder, ignore_errors=True)


def record(data, env, project):
    call = data.get("tool_input")
    if not isinstance(call, dict) or not takes_rules(project, call.get("subagent_type")):
        return
    prompt, agent = str(call.get("prompt", "")), call["subagent_type"]
    if REPEAT.search(prompt):  # single findings are looked at again: no rules
        return
    root = state_root(env)
    os.makedirs(root, mode=0o700, exist_ok=True)
    os.chmod(root, 0o700)  # fails when another user owns the folder
    sweep(root)
    folder = session_dir(data, env)
    os.makedirs(folder, mode=0o700, exist_ok=True)
    for name in os.listdir(folder):
        old = load(os.path.join(folder, name)) if name.startswith("note-") else None
        if old and old.get("until", 0) <= time.time():
            with contextlib.suppress(FileNotFoundError):  # another launch removed it
                os.remove(os.path.join(folder, name))
    path = note_path(data, env, data.get("tool_use_id"))
    module = rules_for()
    reviews = agent in LENSES or agent.endswith("-reviewer")
    # a gate prompt pastes example paths, so its spec folder goes first; any other prompt's own files do
    gate = reviews and GATE.search(prompt) and module.spec_files(prompt, project)
    files = gate or module.code_files(prompt, project) or (module.spec_files(prompt, project) if reviews else [])
    note = {"type": agent, "files": files, "work": module.work_in(prompt),
            "until": time.time() + NOTE_SECONDS, "prompt": data.get("prompt_id")}
    os.replace(save(path, note), path)


def done(data, env):
    if not os.path.isdir(session_dir(data, env)):
        return
    if data.get("hook_event_name") == "PostToolUse":
        response, path = data.get("tool_response"), note_path(data, env, data.get("tool_use_id"))
        note = load(path)
        if note and isinstance(response, dict) and response.get("status") == "async_launched":
            os.replace(save(path, dict(note, background=True, until=time.time() + BACKGROUND_SECONDS)), path)
        return
    for call in data.get("tool_calls") or []:
        path = note_path(data, env, call.get("tool_use_id"))
        note = load(path)
        if note and not note.get("background"):
            os.remove(path)


def noted_files(folder, agent_type, prompt_id):
    """(whether a launch of this type is noted under this user prompt, the files and the `specs/` directories of all of them). An interrupted
    launch sends no event that would remove its note, so a note does not outlive its prompt."""
    found, files, work = False, [], []
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        note = load(os.path.join(folder, name)) if name.startswith("note-") else None
        if note and note.get("type") == agent_type and note.get("prompt") == prompt_id \
                and note.get("until", 0) > time.time():
            found = True
            files += [f for f in note.get("files", []) if f not in files]
            work += [w for w in note.get("work", []) if w not in work]
    return found, files, work


def build(data, env, project):
    """{"parts": [...], "failed": ""} for a starting agent, from the notes of its type."""
    found, files, work = noted_files(session_dir(data, env), data.get("agent_type"), data.get("prompt_id"))
    if not found:
        return {"parts": [], "failed": ""}
    try:
        module = rules_for()
        with open(os.path.join(project, "constitution.md"), encoding="utf-8") as handle:
            sections = module.parse(handle.read(), project)
        return {"parts": module.parts_for(sections, files, module.token_limit(env), project, PARTS, work), "failed": ""}
    except Exception as error:  # whatever breaks, the agent is told to read the file
        failed = type(error).__name__
    return {"parts": [f"## Project rules (not added)\n\nForge could not add the constitution's rules: {failed}. Read "
                      "`constitution.md` → the sections that govern the files you change."], "failed": failed}


def part(data, env, project, number):
    if not takes_rules(project, data.get("agent_type")):
        return None
    folder = session_dir(data, env)
    if not os.path.isdir(folder):
        return None
    path = os.path.join(folder, "agent-" + safe(data.get("agent_id")))
    if not os.path.exists(path):
        temporary = save(path, build(data, env, project))
        try:
            os.link(temporary, path)  # the first one wins; every part then reads the same copy
        except FileExistsError:
            pass
        finally:
            os.remove(temporary)
    stored = load(path) or {}
    parts = stored.get("parts") or []
    if number > len(parts):
        return None
    answer = {"hookSpecificOutput": {"hookEventName": "SubagentStart", "additionalContext": parts[number - 1].strip()}}
    if stored.get("failed") and number == 1:
        answer["systemMessage"] = f"rules-inject: the rules were not added to an agent: {stored['failed']}"
    return answer


def act(mode, number, raw, env):
    """The hook's JSON answer, or None."""
    if env.get("FORGE_RULES_INJECT") == "0":
        return None
    try:
        data = json.loads(raw)
    except ValueError:
        return None
    if not isinstance(data, dict):
        return None
    if mode == "done":
        done(data, env)
        return None
    project = find_project(data["cwd"] if isinstance(data.get("cwd"), str) else os.getcwd(), env)
    if not project:
        return None
    if mode == "record":
        record(data, env, project)
        return None
    return part(data, env, project, number) if mode == "part" else None


def main(argv):
    mode = argv[0] if argv else ""
    try:
        number = int(argv[1]) if len(argv) > 1 else 1
        answer = act(mode, number, sys.stdin.read(), os.environ)
    except Exception as error:  # a bug here must never block, and must be seen
        said = f"rules-inject: the rules were not added to an agent: {type(error).__name__}"
        answer = {"systemMessage": said} if argv[1:] in ([], ["1"]) else None
    if answer:
        print(json.dumps(answer))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
