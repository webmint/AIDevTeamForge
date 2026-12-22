"""The project config as the Forge hooks read it (imported by the hooks next to it, not a hook itself)."""
import json
import os

CONFIG_FILE = os.path.join(".claude", "project-config.json")


def load_config(project_dir):
    """The parsed config of project_dir when it is a JSON object, else None."""
    try:
        with open(os.path.join(project_dir, CONFIG_FILE), encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def find_config(start):
    """The config found walking up from start to the git toplevel, or None."""
    folder = os.path.abspath(start)
    while True:
        if os.path.isfile(os.path.join(folder, CONFIG_FILE)):
            return load_config(folder)
        parent = os.path.dirname(folder)
        if os.path.exists(os.path.join(folder, ".git")) or parent == folder:
            return None
        folder = parent


def project_config(env, cwd):
    """The config of $CLAUDE_PROJECT_DIR, or without it the one found from cwd; {} when there is none."""
    project = env.get("CLAUDE_PROJECT_DIR")
    return (load_config(project) if project else find_config(cwd)) or {}


def is_autonomous(data):
    """Whether the config sets DELIVERY_MODE to autonomous."""
    mode = data.get("DELIVERY_MODE")
    return isinstance(mode, str) and mode.strip().lower() == "autonomous"
