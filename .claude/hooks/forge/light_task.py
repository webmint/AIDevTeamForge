"""The light task of the branch that is checked out, for the hooks beside this file (imported, not a hook itself).

`/frg:light` keeps its state in `specs/<directory>/light-plan.md` and works on the branch `spec/<directory>`. Only `os` is
imported: runner-guard.py asks before every edit of every agent. Python 3.9+, standard library only.
"""
import os

BRANCH = "ref: refs/heads/spec/"


def head(project):
    """The content of HEAD of the repository that holds `project`, "" when there is none."""
    folder = project
    while True:
        git = os.path.join(folder, ".git")
        try:
            if os.path.isfile(git):  # a worktree
                with open(git, encoding="utf-8") as handle:
                    git = os.path.join(folder, handle.read().partition(":")[2].strip())
            with open(os.path.join(git, "HEAD"), encoding="utf-8") as handle:
                return handle.read().strip()
        except (OSError, ValueError):
            parent = os.path.dirname(folder)
            if parent == folder:
                return ""
            folder = parent


def field(text, name):
    """The value of a `**<name>**: ...` line of the page, "" when it is missing or still the form's placeholder."""
    start = "**%s**:" % name
    value = next((line[len(start):].strip() for line in text.splitlines() if line.startswith(start)), "")
    return "" if value.startswith("<") else value


def open_page(project, states=("Open", "Approved")):
    """(name of the directory, path of the page, its text) of the light task under way, None when there is none.
    With "Complete" in `states` also of the one just closed, whose report or pull request may still be due. A divided
    task is finished: its parts are the work."""
    ref = head(project)
    if not ref.startswith(BRANCH):
        return None
    name = ref[len(BRANCH):]
    path = os.path.join(project, "specs", name, "light-plan.md")
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            text = handle.read()
    except OSError:
        return None
    under_way = field(text, "Status").startswith(states) and not field(text, "Scope").startswith("divided")
    return (name, path, text) if under_way else None


def missing_yes(project):
    """What the page of the light task under way still lacks before code may be written, "" when nothing (or no task)."""
    page = open_page(project)
    if page is None:
        return ""
    lacks = [] if field(page[2], "Status").startswith("Approved") else ["the user's yes (**Status**)"]
    lacks += [] if field(page[2], "Way") else ["the way that was chosen (**Way**)"]
    return "specs/%s/light-plan.md lacks %s" % (page[0], " and ".join(lacks)) if lacks else ""
