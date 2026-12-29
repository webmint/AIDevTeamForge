#!/usr/bin/env python3
"""Loader and validator of the per-project quality binding `.claude/quality-profile.json`.

The structural-quality mechanisms of the harness are generic: role files, checklists and scripts name concepts only.
Every project-specific value they need (search scopes, glob patterns, thresholds, the integration ref) lives in this
one file, so the same mechanisms run unchanged on any project and any stack.

A key this module does not know is the project's own: `validate` names it and Forge ignores it. One that looks like a
misspelled Forge key is a problem. A script validates only the keys it reads, so a mistake in one section does not
stop the others.

A key whose value is empty (`[]`, `{}` or `""`) is unset: its mechanism runs in its manual form, and the run report
says so. `/frg:setup-wizard` writes every key empty (`init`); `/frg:constitute` and `/frg:onboard` fill them.

Binding consumers: `CONSUMERS` lists, per key, the harness files that read it. Each consumer names the binding file
and the key at the step where it reads them, and scripts load the binding only through this module.

Source root (wrapper projects): `.claude/project-config.json` → `SOURCE_ROOT` names the directory, inside the project,
that holds the product code; `.` (the default, also when the file or the key is absent) is a standalone project. In
wrapper mode it is a git repository of its own, nested in the wrapper repository that holds `.claude/`, specs, docs
and audits. `source_root()` resolves it, and every script follows one contract:
  - Scripts that inspect product code run their git commands in the source root: `new-exports.py`, `ratchet.py copies`
    (the added lines), `count-tools.py matches`, `hub-files.py`, `comment_lint.py`. Any `--base`/`--ref` revision is
    resolved there. The default is `sourceIntegrationRef`, and `integrationRef` when that is unset (`source_ref()`):
    the two repositories have branches of their own, for example `origin/main` and `origin/develop`.
  - Product paths those scripts read from the binding are relative to the source root: `newExports.patterns` globs,
    `hubFiles.paths` and `ignore`, `ratchets[].redefinitions.files`, and the paths given to `count-tools.py matches`.
    Paths given on a command line (`--files`) are relative to the source root too.
    A path that starts with `<SOURCE_ROOT>/` (the workspace-relative form specs and tasks use) is accepted and
    read without that prefix (`source_path()`).
  - Every script calls git through `git_read.py`, which no setting of the developer's git changes.
  - Scripts about wrapper artifacts stay in the wrapper root: `audit-gate.py` (specs, audits),
    `check-task-evidence.py`, `check-decision-records.py`, `check-canonical-sources.py`, `check-enforcement-map.py`.
    Ratchet commands (`countCommand`, `locationsCommand`, `groupsCommand`) run in the wrapper root, so
    `scripts/forge/...` resolves; a command that runs a product tool changes into the source root itself
    (`cd <SOURCE_ROOT> && ...`).
  - `searchScopes` and `generatedDirs` are paths that agents search from the workspace root, and they may name
    wrapper directories such as `docs/`. They are workspace-relative (`app/src/`); an entry
    that exists only under the source root (`src/`) is read there, and wildcards are expanded (`packages/*/src/`); `check-canonical-sources.py
    --forbidden` is the one script that hands them to git, and it translates them for the source repository.
A git call that fails, for example because a revision or a path is in neither repository, exits 2 with git's reason;
the script never prints a count of 0 in that case.

Usage:
  python3 scripts/forge/quality_profile.py validate [--profile <path>]
  python3 scripts/forge/quality_profile.py consumers [--profile <path>]
  python3 scripts/forge/quality_profile.py scopes [--profile <path>]
  python3 scripts/forge/quality_profile.py init [--profile <path>] [--integration-ref <ref>]

`consumers` checks the harness files, not the values: a missing binding counts as every key unset (the template
repository itself has none).

Exit codes: 0 valid / consumers hold / skeleton written / scopes printed (none, with a note on stderr, when the file
is missing); 1 invalid, a consumer problem (one line each) or the file exists already (init); 2 the file is missing
(validate) or is not JSON.

A missing binding file (a project updated from a Forge release without one) counts as every key unset: every harness
script that loads it prints one line, `<prefix>: no .claude/quality-profile.json; run python3
scripts/forge/quality_profile.py init`, and exits 0 (`MISSING`); an existing but invalid file still exits 2. Only
`validate` exits 2 on a missing file.
"""
from __future__ import annotations

import argparse
import ast
import difflib
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import git_read  # noqa: E402  (sibling module; path set above)

# This file sits in <project>/scripts/forge/, so the project root is three levels up.
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BINDING_NAME = "quality-profile.json"
DEFAULT_PROFILE = os.path.join(REPO, ".claude", BINDING_NAME)
# The project configuration next to the binding; its `SOURCE_ROOT` names the source root (see `source_root`).
PROJECT_CONFIG_NAME = "project-config.json"
# The harness scripts directory (relative to the repository root): scripts there load the binding through this module.
HARNESS_SCRIPTS = os.path.relpath(os.path.dirname(os.path.abspath(__file__)), REPO).replace(os.sep, "/")

# Top-level keys and their JSON types. A key this list does not name is the project's own and Forge ignores it, unless
# it looks like a misspelled key of ours: that is a problem, so a typo cannot silently disable a mechanism.
TOP_LEVEL = {
    "$comment": str,
    "searchScopes": list,
    "generatedDirs": list,
    "integrationRef": str,
    "sourceIntegrationRef": str,
    "auditGate": dict,
    "baselineFile": str,
    "ratchets": list,
    "enforcementMap": dict,
    "catalogTests": list,
    "layers": dict,
    "planningSources": list,
    "canonicalSources": dict,
    "newExports": dict,
    "decisionRecords": dict,
    "semanticClones": dict,
    "hubFiles": dict,
}

# ratchets: each entry is a named metric and the shell command that prints its current value.
RATCHET = {
    "name": str,
    "countCommand": str,
}
# Optional ratchet keys: `locationsCommand` prints the locations behind the count, one per line, largest first
# (the duplicate detector's clone list, the suppression entries); the audit's structural lens reports them.
# `groupsCommand` (the copy trigger) prints one line per copy group of a clone-detector ratchet,
# `<copies> <lines> <file>:<start>-<end> ...` (`scripts/forge/count-tools.py clone-groups`); `ratchet.py copies`
# reads it.
RATCHET_OPTIONAL = {
    "locationsCommand": str,
    "groupsCommand": str,
    "redefinitions": dict,
}
# ratchets[].redefinitions: for a clone-detector ratchet, the files where a later definition of an object supersedes
# an earlier one (database migrations), and the regex whose one capture group is the defined object's qualified name.
# A clone pair whose two sides define the same object is a redefinition, not a duplicate
# (`count-tools.py clone-lines` / `clone-rows`).
REDEFINITIONS = {
    "files": list,
    "definition": str,
}

# enforcementMap: where the rule table is and where its `lint:` and `gate:` references must resolve.
ENFORCEMENT_MAP = {
    "doc": str,
    "heading": str,
    "rulePattern": str,
    "lintConfigs": list,
    "gateFiles": list,
}
# Optional enforcementMap keys: `rulesDoc` is the document that declares the rule ids (`rulePattern`) when the map
# lives in a document of its own; when unset, `doc` declares them.
ENFORCEMENT_MAP_OPTIONAL = {
    "rulesDoc": str,
}

# layers: the layer directions of a feature-sliced module, enforced by the module-boundary lint.
# `scope` is one directory glob (a string) or a list of them; it is validated apart.
LAYERS = {
    "layers": list,
    "sharedDirs": list,
}
LAYER = {
    "name": str,
    "dirs": list,
    "mayImport": list,
}

# canonicalSources: where the canonical sources registry table is (a markdown table under a heading of a doc).
CANONICAL_SOURCES = {
    "doc": str,
    "heading": str,
}

# decisionRecords: the frozen decision history log, its freeze date, and the directory and name pattern of the
# per-unit fragment files that take new decision rows (`scripts/forge/check-decision-records.py`).
DECISION_RECORDS = {
    "log": str,
    "frozenOn": str,
    "fragments": str,
    "fragmentName": str,
}

# semanticClones: the optional `/frg:audit` step that lists semantic (Type-4) clone candidates with jscpd `--semantic`.
# `enabled` switches the step on; `paths` are the directories scanned (they exist); `scope` is the kinds of pair
# reported; `model` is the embedding model, downloaded once by the user. Optional: `ignore` (file globs left out),
# `threshold` (the lowest cosine similarity reported, in (0, 1]).
SEMANTIC_CLONES = {
    "enabled": bool,
    "paths": list,
    "scope": str,
    "model": str,
}
SEMANTIC_CLONES_OPTIONAL = {
    "ignore": list,
    "threshold": (int, float),
    "$comment": str,
}
SEMANTIC_SCOPES = ("all", "same", "cross")

# hubFiles (structural check): a hub is a file that most feature changes edit (a composition root, a route list, a
# shared seed), the Open/Closed smell the per-spec structural check looks for (`scripts/forge/hub-files.py`).
# `commitPattern` is a regex on the subject of the integration ref's feature commits (one squashed commit per
# feature); `window` is how many of the newest such commits are read; `threshold` is how many of them must edit a file
# for it to be a hub; `paths` are the directories counted (they exist). Optional: `ignore` (file globs left out, e.g.
# generated files).
HUB_FILES = {
    "commitPattern": str,
    "window": int,
    "threshold": int,
    "paths": list,
}
HUB_FILES_OPTIONAL = {
    "ignore": list,
    "$comment": str,
}

# newExports: which declarations count as exports, per language, for the reviewer's new-exports check
# (`scripts/forge/new-exports.py`). Each entry names its files (globs as git's `:(glob)` pathspec reads them),
# optional exclusions, and either a regex whose first group is the exported name or `"kind": "file"` (every added
# file is one export, named by its stem).
NEW_EXPORT_PATTERN = {
    "files": list,
}
NEW_EXPORT_OPTIONAL = {
    "exclude": list,
    "regex": str,
    "kind": str,
    "$comment": str,
}

# auditGate: every key is required when the section is present, except `blockingIssues`.
AUDIT_GATE = {
    "every": int,
    "auditReports": str,
    "triageHeading": str,
    "mergedSpecMarker": str,
    "specFile": str,
}
# `mode` is "blocking" (the default) or "advisory": the gate then prints its reasons and never refuses.
AUDIT_GATE_OPTIONAL = {
    "blockingIssues": dict,
    "mode": str,
}
AUDIT_GATE_MODES = ("blocking", "advisory")

# auditGate.blockingIssues: a command printing a JSON array of issues ({number, title, labels}) and the labels an open
# issue must all carry to block. The section absent, or its command empty (`""`), means the project has no issue
# tracker: there are no blocking issues, the triage table is the record, and `labels` is not required.
BLOCKING_ISSUES = {
    "command": str,
    "labels": list,
}


# The keys Forge reads in each object of the binding ("" is the top level; `[]` is every entry of a list).
KNOWN_KEYS = {
    "": TOP_LEVEL,
    "auditGate": {**AUDIT_GATE, **AUDIT_GATE_OPTIONAL},
    "auditGate.blockingIssues": BLOCKING_ISSUES,
    "enforcementMap": {**ENFORCEMENT_MAP, **ENFORCEMENT_MAP_OPTIONAL},
    "layers": {**LAYERS, "scope": object},
    "layers.layers[]": LAYER,
    "canonicalSources": CANONICAL_SOURCES,
    "decisionRecords": DECISION_RECORDS,
    "semanticClones": {**SEMANTIC_CLONES, **SEMANTIC_CLONES_OPTIONAL},
    "hubFiles": {**HUB_FILES, **HUB_FILES_OPTIONAL},
    "newExports": {"patterns": list},
    "newExports.patterns[]": {**NEW_EXPORT_PATTERN, **NEW_EXPORT_OPTIONAL},
    "ratchets[]": {**RATCHET, **RATCHET_OPTIONAL},
    "ratchets[].redefinitions": REDEFINITIONS,
}


# Binding consumers: per key, the harness files that read it (Forge commands, agents, role files, harness scripts;
# the same paths on every project). A markdown consumer names the binding file and the key in backticks at the step
# where it reads it; a Python script imports this module and names the key; another script names the binding file and
# the key. A consumer file that does not exist is skipped (agents are generated per stack, and some harness scripts
# are listed ahead of being shipped), but a key that is set must have at least one existing consumer, and every key
# of TOP_LEVEL must be listed here.
# Per-task agents (implementers, the per-task code reviewer) are not consumers: the runner that launches them resolves
# `searchScopes` into the prompt, and they consult the registry through the lookup of check-canonical-sources.py
# (`--concepts`, `--rows`), so they never read the binding file.
# Files that only write a key (`/frg:setup-wizard`, `/frg:constitute`, `/frg:onboard` fill the binding) are not consumers.
# A key that nothing reads yet has an empty list.
CONSUMERS: dict[str, list[str]] = {
    "searchScopes": [
        "scripts/forge/quality_profile.py",
        ".claude/commands/_decompose-parts.md",
        ".claude/commands/_implement-pipeline.md",
        ".claude/commands/_final-review.md",
        ".claude/commands/frg/audit.md",
        ".claude/commands/frg/decompose.md",
        ".claude/commands/frg/evaluate.md",
        ".claude/commands/frg/fix.md",
        ".claude/commands/frg/plan.md",
        ".claude/commands/_scout.md",
        ".claude/commands/frg/specify.md",
        ".claude/commands/frg/verify.md",
    ],
    "generatedDirs": [
        "scripts/forge/quality_profile.py",
        "scripts/forge/delivered-sizes.py",
        ".claude/commands/_decompose-parts.md",
        ".claude/commands/_plan-checks.md",
        ".claude/commands/_implement-pipeline.md",
        ".claude/commands/_final-review.md",
        ".claude/commands/frg/audit.md",
        ".claude/commands/frg/decompose.md",
        ".claude/commands/frg/plan.md",
        ".claude/commands/_scout.md",
        ".claude/commands/frg/specify.md",
        ".claude/commands/frg/verify.md",
    ],
    "integrationRef": [
        "scripts/forge/audit-gate.py",
        "scripts/forge/check-decision-records.py",
        "scripts/forge/check-task-evidence.py",
        "scripts/forge/delivered-sizes.py",
        "scripts/forge/hub-files.py",
        "scripts/forge/new-exports.py",
        ".claude/commands/_decompose-parts.md",
        ".claude/commands/_research-report.md",
        ".claude/commands/frg/audit.md",
        ".claude/commands/frg/review.md",
        ".claude/commands/frg/specify.md",
    ],
    "sourceIntegrationRef": [
        "scripts/forge/quality_profile.py",
        "scripts/forge/delivered-sizes.py",
        ".claude/commands/_decompose-parts.md",
        ".claude/commands/_plan-checks.md",
        ".claude/commands/_research-report.md",
        ".claude/commands/frg/review.md",
        ".claude/commands/frg/specify.md",
    ],
    "auditGate": [
        "scripts/forge/audit-gate.py",
        ".claude/commands/frg/audit.md",
        ".claude/commands/frg/plan.md",
        ".claude/commands/frg/specify.md",
    ],
    "baselineFile": [
        "scripts/forge/ratchet.py",
        ".claude/commands/frg/audit.md",
        ".claude/commands/frg/finalize.md",
    ],
    "ratchets": [
        "scripts/forge/ratchet.py",
        "scripts/forge/count-tools.py",
        "scripts/forge/check-enforcement-map.py",
        ".claude/commands/_code-review.md",
        ".claude/commands/_final-review.md",
        ".claude/commands/_light-close.md",
        ".claude/commands/frg/audit.md",
        ".claude/commands/frg/finalize.md",
        ".claude/commands/frg/fix.md",
        ".claude/commands/frg/plan.md",
        ".claude/commands/frg/specify.md",
        ".claude/commands/frg/verify.md",
    ],
    "enforcementMap": [
        "scripts/forge/check-enforcement-map.py",
        ".claude/commands/frg/audit.md",
    ],
    "catalogTests": [],
    "layers": [
        ".claude/commands/_plan-checks.md",
        ".claude/commands/frg/audit.md",
        ".claude/commands/frg/plan.md",
    ],
    "planningSources": [
        ".claude/commands/frg/audit.md",
        ".claude/commands/frg/plan.md",
    ],
    "canonicalSources": [
        "scripts/forge/check-canonical-sources.py",
        ".claude/commands/_implement-pipeline.md",
        ".claude/commands/_final-review.md",
        ".claude/commands/_scout.md",
        ".claude/commands/frg/audit.md",
        ".claude/commands/frg/plan.md",
        ".claude/commands/frg/specify.md",
    ],
    "newExports": [
        "scripts/forge/new-exports.py",
        ".claude/commands/_code-review.md",
        ".claude/commands/_final-review.md",
    ],
    "decisionRecords": [
        "scripts/forge/check-decision-records.py",
    ],
    "semanticClones": [
        ".claude/commands/frg/audit.md",
    ],
    "hubFiles": [
        "scripts/forge/hub-files.py",
        ".claude/commands/_final-review.md",
        ".claude/commands/_light-plan.md",
        ".claude/commands/frg/plan.md",
    ],
}

# Scripts other than Python that read the binding file themselves, with the reason they cannot use the loader.
NON_PYTHON_READERS: dict[str, str] = {}


class ProfileError(Exception):
    """The profile file is missing or is not valid JSON."""


class MissingProfile(ProfileError):
    """The profile file does not exist (a project updated from a Forge release that had no binding)."""


# What a script prints, on one line with its prefix, when the binding file is missing: every key counts as unset, and
# the script exits 0 (its manual form). `validate` alone still exits 2.
MISSING = f"no .claude/{BINDING_NAME}; run python3 scripts/forge/quality_profile.py init"


def load(path: str = DEFAULT_PROFILE) -> dict:
    """Read the profile; raise ProfileError when it is missing or not a JSON object."""
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
    except FileNotFoundError as exc:
        raise MissingProfile(f"quality profile not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ProfileError(f"quality profile is not valid JSON: {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ProfileError(f"quality profile must be a JSON object: {path}")
    return data


def load_valid(path: str, *keys: str) -> dict:
    """Read the profile of the project that holds it (`<project>/.claude/`) and validate the `keys` the script reads;
    raise ProfileError when it is missing, not JSON, or invalid there (the problems joined on one line). Every script
    loads the binding this way: an invalid binding exits 2 with the reason instead of a traceback, and a mistake in
    one mechanism's section does not stop the check of another."""
    profile = load(path)
    problems = [p for p in validate(profile, repo=os.path.dirname(os.path.dirname(os.path.abspath(path))))
                if re.split(r"[^\w$]", p, maxsplit=1)[0] in keys]
    if problems:
        raise ProfileError("quality profile: " + "; ".join(problems))
    return profile


def source_root(repo: str | None = None) -> str:
    """The absolute source root of the project at `repo` (see the module docstring): `<repo>/.claude/
    project-config.json` → `SOURCE_ROOT`, `.` when the file or the key is absent; `repo` defaults to `REPO`. Raise
    ProfileError when the file is not JSON or the value is not an existing directory inside the project."""
    repo = os.path.abspath(REPO if repo is None else repo)
    path = os.path.join(repo, ".claude", PROJECT_CONFIG_NAME)
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
    except FileNotFoundError:
        return repo
    except ValueError as exc:
        raise ProfileError(f"project config is not valid JSON: {path}: {exc}") from exc
    value = data.get("SOURCE_ROOT", ".") if isinstance(data, dict) else None
    if value == "":
        value = "."
    if not isinstance(value, str) or os.path.isabs(value) or os.path.normpath(value).split(os.sep)[0] == "..":
        raise ProfileError(f"{path}: SOURCE_ROOT must be a directory inside the project, got {value!r}")
    root = os.path.normpath(os.path.join(repo, value))
    if not os.path.isdir(root):
        raise ProfileError(f"{path}: SOURCE_ROOT {value} does not exist")
    return root


def source_path(path: str, repo: str | None = None) -> str:
    """A product path (or glob) relative to the source root. A path that starts with `<SOURCE_ROOT>/` (the
    workspace-relative form) loses that prefix, and an absolute path is made relative to the source root. In a
    standalone project the path is returned unchanged, without a leading `./`."""
    repo = REPO if repo is None else repo
    root = source_root(repo)
    if os.path.isabs(path):
        return os.path.relpath(path, root).replace(os.sep, "/")
    prefix = os.path.relpath(root, os.path.abspath(repo)).replace(os.sep, "/")
    text = path.replace(os.sep, "/")
    while text.startswith("./"):
        text = text[2:]
    if prefix != ".":
        if text.rstrip("/") == prefix:
            return "."
        if text.startswith(prefix + "/"):
            return text[len(prefix) + 1:]
    return text


def source_ref(profile: dict, repo: str) -> str | None:
    """The ref the product code is compared against: `integrationRef`, or in a wrapper project, whose source repository
    has branches of its own, `sourceIntegrationRef` when it is set."""
    own = profile.get("sourceIntegrationRef") if source_root(repo) != os.path.abspath(repo) else None
    return own or profile.get("integrationRef") or None


def default_ref(profile: dict, repo: str) -> str | None:
    """The ref wrapper artifacts (specs, records) are compared against: `integrationRef`; when it is unset, the first of
    `origin/<DEFAULT_BRANCH>` and `<DEFAULT_BRANCH>` (project-config.json, else `main`) that resolves, as the commands do."""
    if profile.get("integrationRef"):
        return profile["integrationRef"]
    branch = "main"
    try:
        with open(os.path.join(repo, ".claude", PROJECT_CONFIG_NAME), encoding="utf-8") as handle:
            data = json.load(handle)
        branch = (isinstance(data, dict) and data.get("DEFAULT_BRANCH")) or "main"
    except (OSError, ValueError):
        pass
    return next((ref for ref in (f"origin/{branch}", branch)
                 if git_read.try_text(repo, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}") is not None), None)


def workspace_base(repo: str, base: str, directory: str = "") -> str | None:
    """The commit of the workspace that a work started from, for `base`, the commit of the repository of the code it started
    from. The workspace's own commits are compared with it: documents, rules, records. A commit of the workspace is itself;
    None when `base` is a commit of neither.

    By branch, not by date: the source's base is often older than what other work brought into the workspace since. It is
    where the branch left the default branch or, when it was cut from the branch of other work, the commit before the first
    one of the work's directory (`specs/<directory>`; default: by the branch, `spec/<directory>`). On the default branch
    itself: the workspace's last commit before the date of `base`."""
    def ask(where: str, *args: str) -> str:
        return (git_read.try_text(where, *args) or "").strip()

    own = ask(repo, "rev-parse", "--verify", "--quiet", f"{base}^{{commit}}")
    if own:
        return own
    date = ask(source_root(repo), "log", "-1", "--format=%cI", f"{base}^{{commit}}")
    if not date:
        return None
    path = os.path.join(repo, ".claude", BINDING_NAME)
    ref = default_ref(load(path) if os.path.isfile(path) else {}, repo)
    start, head, branch = ask(repo, "merge-base", ref, "HEAD") if ref else "", git_read.commit(repo, "HEAD"), ask(repo, "branch", "--show-current")
    if not start or start == head and branch in (ref, ref.partition("/")[2]):
        start = ask(repo, "rev-list", "-1", f"--before={date}", "HEAD") or ask(repo, "rev-list", "--max-parents=0", "HEAD").split()[-1]
    directory = directory or (f"specs/{branch[len('spec/'):]}" if branch.startswith("spec/") else "")
    first = ask(repo, "log", "--format=%H", f"{start}..HEAD", "--", directory).split() if directory else []
    before = ask(repo, "rev-parse", "--verify", "--quiet", f"{first[-1]}^") if first else ""
    # Not after a merge of the default branch: the commit before the work's first one then lacks what the merge brought.
    return before if before and git_read.try_text(repo, "merge-base", "--is-ancestor", start, before) is not None else start


def _expand(entry: str, base: str) -> list[str]:
    """The existing directories or files under `base` that `entry` names, relative to it; wildcards are expanded."""
    if os.path.exists(os.path.join(base, entry)):  # first: a route folder such as `[id]` is no wildcard
        return [entry]
    if not re.search(r"[*?\[]", entry):
        return []
    found = sorted(glob.glob(os.path.join(glob.escape(base), entry)))
    return [os.path.relpath(p, base).replace(os.sep, "/") + ("/" if entry.endswith("/") else "") for p in found]


def workspace_paths(entry: str, repo: str) -> list[str]:
    """The workspace-relative form of a `searchScopes` or `generatedDirs` entry. An entry is written from the
    workspace root; in a wrapper project one that does not exist there is read from the source root. Empty when it
    exists in neither."""
    source = source_root(repo)
    found = _expand(entry, repo)
    if not found and source != os.path.abspath(repo):
        prefix = os.path.relpath(source, os.path.abspath(repo)).replace(os.sep, "/")
        found = [f"{prefix}/{path}" for path in _expand(entry, source)]
    return found


def source_paths(entry: str, repo: str) -> list[str]:
    """The source-root-relative form of a `hubFiles.paths` entry, wildcards expanded; empty when it does not exist."""
    return _expand(source_path(entry, repo), source_root(repo))


def search_dirs(profile: dict, repo: str) -> tuple[list[str], list[str], list[str]]:
    """(search scopes, generated directories, generated entries inside no scope), workspace-relative. A generated
    directory need not exist: a fresh checkout has not built it yet."""
    scopes = [path for entry in profile.get("searchScopes") or [] if isinstance(entry, str)
              for path in workspace_paths(entry, repo) or [entry]]
    prefix = os.path.relpath(source_root(repo), os.path.abspath(repo)).replace(os.sep, "/")
    generated, outside = [], []
    for entry in profile.get("generatedDirs") or []:
        if not isinstance(entry, str):
            continue
        def inside_a_scope(form: str) -> bool:
            return any(form != scope and form.startswith(scope) for scope in scopes)
        found = workspace_paths(entry, repo)
        inside = [form for form in found or (entry, f"{prefix}/{entry}") if inside_a_scope(form)]
        if not found and not inside and re.search(r"[*?\[]", entry) and any(isinstance(scope, str) and entry != scope and entry.startswith(scope)
                                            for scope in profile.get("searchScopes") or []):
            continue  # a wildcard inside a wildcard scope, with nothing built yet: nothing to leave out
        generated += inside if found else inside[:1]
        if not inside:
            outside.append(entry)
    return scopes, generated, outside


def _objects(value: object, path: str, pattern: str) -> list[tuple[str, dict]]:
    """(label, object) for each object of the binding that a KNOWN_KEYS pattern names."""
    if not pattern:
        return [(path, value)] if isinstance(value, dict) else []
    head, _, rest = pattern.partition(".")
    name = head.removesuffix("[]")
    inner = value.get(name) if isinstance(value, dict) else None
    label = f"{path}.{name}" if path else name
    if not head.endswith("[]"):
        return _objects(inner, label, rest)
    return [found for i, item in enumerate(inner if isinstance(inner, list) else [])
            for found in _objects(item, f"{label}[{i}]", rest)]


def foreign_keys(profile: dict) -> tuple[list[str], list[str]]:
    """(problems, the project's own keys): a key Forge does not read is a problem only when it looks like a misspelled
    one that is missing or still empty in the same object."""
    problems, own = [], []
    for pattern, known in KNOWN_KEYS.items():
        for label, section in _objects(profile, "", pattern):
            at = f"{label}." if label else ""
            for key in section:
                if key in known or key == "$comment":
                    continue
                near = difflib.get_close_matches(key, [k for k in known if section.get(k) in (None, "", [], {})], n=1, cutoff=0.8)
                if near:
                    problems.append(f"{at}{near[0]}: misspelled as `{key}`")
                else:
                    own.append(f"{at}{key}")
    return problems, own


def is_unset(key: str, value: object) -> bool:
    """Whether a top-level value is empty of its own type (`[]`, `{}`, `""`): the key is not configured yet."""
    expected = TOP_LEVEL.get(key)
    return expected is not None and isinstance(value, expected) and not isinstance(value, bool) and len(value) == 0


def configured(profile: dict) -> dict:
    """The profile without its unset keys (see `is_unset`) and without `$comment`."""
    return {k: v for k, v in profile.items() if k != "$comment" and not is_unset(k, v)}


def validate(profile: dict, repo: str = REPO) -> list[str]:
    """Return one message per problem, each starting with its top-level key; an empty list means the profile is valid.
    Unset keys are not checked."""
    problems = foreign_keys(profile)[0]
    for key, value in profile.items():
        expected = TOP_LEVEL.get(key)
        if expected is not None and not isinstance(value, expected):
            problems.append(f"{key}: expected {expected.__name__}")
    profile = {k: v for k, v in profile.items() if not is_unset(k, v)}
    try:
        source_root(repo)
    except ProfileError as exc:
        return problems + [str(exc)]

    scopes = profile.get("searchScopes")
    if isinstance(scopes, list):
        for scope in scopes:
            if not isinstance(scope, str) or not scope.endswith("/"):
                problems.append(f"searchScopes: {scope!r} must be a directory path ending in '/'")
            elif not workspace_paths(scope, repo):
                problems.append(f"searchScopes: {scope} does not exist")

    problems.extend(_validate_generated_dirs(profile, repo))

    gate = profile.get("auditGate")
    if isinstance(gate, dict):
        for key, expected in AUDIT_GATE.items():
            if key not in gate:
                problems.append(f"auditGate.{key}: missing")
            # bool is a subclass of int; `true` is not a threshold.
            elif not isinstance(gate[key], expected) or isinstance(gate[key], bool):
                problems.append(f"auditGate.{key}: expected {expected.__name__}")
        for key, expected in AUDIT_GATE_OPTIONAL.items():
            if key in gate and not isinstance(gate[key], expected):
                problems.append(f"auditGate.{key}: expected {expected.__name__}")
        if isinstance(gate.get("mode"), str) and gate["mode"] not in AUDIT_GATE_MODES:
            problems.append(f"auditGate.mode: must be one of {', '.join(AUDIT_GATE_MODES)}")
        issues = gate.get("blockingIssues")
        if isinstance(issues, dict):
            command = issues.get("command")
            tracker = isinstance(command, str) and bool(command.strip())
            for key, expected in BLOCKING_ISSUES.items():
                # Without a tracker (`command` empty) the labels are not required.
                if (tracker or key in issues or key == "command") and not isinstance(issues.get(key), expected):
                    problems.append(f"auditGate.blockingIssues.{key}: expected {expected.__name__}")
            labels = issues.get("labels")
            if isinstance(labels, list) and not all(isinstance(x, str) for x in labels):
                problems.append("auditGate.blockingIssues.labels: must be a non-empty list of strings")
            elif tracker and isinstance(labels, list) and not labels:
                problems.append("auditGate.blockingIssues.labels: must be a non-empty list of strings")
        every = gate.get("every")
        if isinstance(every, int) and not isinstance(every, bool) and every < 1:
            problems.append("auditGate.every: must be at least 1")
        if "auditGate" in profile and "integrationRef" not in profile:
            problems.append("integrationRef: required by auditGate")

    problems.extend(_validate_ratchets(profile))
    problems.extend(_validate_enforcement_map(profile, repo))
    problems.extend(_validate_catalog_tests(profile, repo))
    problems.extend(_validate_layers(profile, repo))
    problems.extend(_validate_planning_sources(profile, repo))
    problems.extend(_validate_canonical_sources(profile, repo))
    problems.extend(_validate_new_exports(profile))
    problems.extend(_validate_decision_records(profile, repo))
    problems.extend(_validate_semantic_clones(profile, repo))
    problems.extend(_validate_hub_files(profile, repo))
    return problems


def _validate_generated_dirs(profile: dict, repo: str) -> list[str]:
    """`generatedDirs`: directories ending in '/', each strictly inside one of the `searchScopes`."""
    dirs = profile.get("generatedDirs")
    if not isinstance(dirs, list):
        return []
    outside = search_dirs(profile, repo)[2]
    problems: list[str] = []
    for entry in dirs:
        if not isinstance(entry, str) or not entry.endswith("/"):
            problems.append(f"generatedDirs: {entry!r} must be a directory path ending in '/'")
        elif entry in outside:
            problems.append(f"generatedDirs: {entry} must lie strictly inside one of searchScopes")
    return problems


def search_pathspecs(profile: dict, repo: str = REPO) -> list[str]:
    """Where agents search, from the workspace root: each search scope plus one `:(exclude)<dir>` per generated one."""
    scopes, generated, _outside = search_dirs(profile, repo)
    return scopes + [f":(exclude){d}" for d in generated] if scopes else []


def _is_str_list(value: object) -> bool:
    return isinstance(value, list) and bool(value) and all(isinstance(x, str) and x for x in value)


def _validate_ratchets(profile: dict) -> list[str]:
    problems: list[str] = []
    ratchets = profile.get("ratchets")
    if not isinstance(ratchets, list):
        return problems
    if not isinstance(profile.get("baselineFile"), str):
        problems.append("baselineFile: required by ratchets")
    names: set[str] = set()
    for index, entry in enumerate(ratchets):
        if not isinstance(entry, dict):
            problems.append(f"ratchets[{index}]: expected object")
            continue
        for key, expected in RATCHET.items():
            if not isinstance(entry.get(key), expected) or not entry.get(key):
                problems.append(f"ratchets[{index}].{key}: expected non-empty {expected.__name__}")
        for key, expected in RATCHET_OPTIONAL.items():
            if key in entry and (not isinstance(entry[key], expected) or not entry[key]):
                problems.append(f"ratchets[{index}].{key}: expected non-empty {expected.__name__}")
        if isinstance(entry.get("redefinitions"), dict):
            problems.extend(_validate_redefinitions(entry["redefinitions"], f"ratchets[{index}].redefinitions"))
        name = entry.get("name")
        if isinstance(name, str):
            if name in names:
                problems.append(f"ratchets: duplicate name: {name}")
            names.add(name)
    return problems


def _validate_redefinitions(section: dict, where: str) -> list[str]:
    problems: list[str] = []
    for key, expected in REDEFINITIONS.items():
        if not isinstance(section.get(key), expected) or not section.get(key):
            problems.append(f"{where}.{key}: expected non-empty {expected.__name__}")
    files = section.get("files")
    if isinstance(files, list) and files and not _is_str_list(files):
        problems.append(f"{where}.files: must be a list of strings")
    pattern = section.get("definition")
    if isinstance(pattern, str) and pattern:
        try:
            if re.compile(pattern).groups != 1:
                problems.append(f"{where}.definition: needs exactly one capture group (the object name)")
        except re.error as exc:
            problems.append(f"{where}.definition: invalid regex: {exc}")
    return problems


def _validate_enforcement_map(profile: dict, repo: str) -> list[str]:
    problems: list[str] = []
    section = profile.get("enforcementMap")
    if not isinstance(section, dict):
        return problems
    for key, expected in ENFORCEMENT_MAP.items():
        if key not in section:
            problems.append(f"enforcementMap.{key}: missing")
        elif not isinstance(section[key], expected):
            problems.append(f"enforcementMap.{key}: expected {expected.__name__}")
    for key, expected in ENFORCEMENT_MAP_OPTIONAL.items():
        if key in section and not isinstance(section[key], expected):
            problems.append(f"enforcementMap.{key}: expected {expected.__name__}")
    for key in ("doc", "rulesDoc"):
        doc = section.get(key)
        if isinstance(doc, str) and not os.path.isfile(os.path.join(repo, doc)):
            problems.append(f"enforcementMap.{key}: {doc} does not exist")
    pattern = section.get("rulePattern")
    if isinstance(pattern, str):
        try:
            if re.compile(pattern).groups < 1:
                problems.append("enforcementMap.rulePattern: needs a capture group (the rule id)")
        except re.error as exc:
            problems.append(f"enforcementMap.rulePattern: invalid regex: {exc}")
    for key in ("lintConfigs", "gateFiles"):
        patterns = section.get(key)
        if isinstance(patterns, list):
            if not _is_str_list(patterns):
                problems.append(f"enforcementMap.{key}: must be a non-empty list of strings")
            elif not any(glob.glob(os.path.join(repo, p), recursive=True) for p in patterns):
                problems.append(f"enforcementMap.{key}: no pattern matches a file")
    return problems


def _validate_new_exports(profile: dict) -> list[str]:
    problems: list[str] = []
    section = profile.get("newExports")
    if not isinstance(section, dict):
        return problems
    patterns = section.get("patterns")
    if not isinstance(patterns, list) or not patterns:
        return problems + ["newExports.patterns: must be a non-empty list"]
    for i, entry in enumerate(patterns):
        where = f"newExports.patterns[{i}]"
        if not isinstance(entry, dict):
            problems.append(f"{where}: expected dict")
            continue
        for key in ("files", "exclude"):
            if key in entry and (not _is_str_list(entry[key]) or (key == "files" and not entry[key])):
                problems.append(f"{where}.{key}: must be a non-empty list of strings" if key == "files"
                                else f"{where}.{key}: must be a list of strings")
        if "files" not in entry:
            problems.append(f"{where}.files: missing")
        kind, regex = entry.get("kind"), entry.get("regex")
        if kind is not None and kind != "file":
            problems.append(f"{where}.kind: the only kind is \"file\"")
        if (kind is None) == (regex is None):
            problems.append(f"{where}: give either a regex or \"kind\": \"file\"")
        elif isinstance(regex, str):
            try:
                if re.compile(regex).groups < 1:
                    problems.append(f"{where}.regex: needs a capture group for the exported name")
            except re.error as exc:
                problems.append(f"{where}.regex: does not compile: {exc}")
    return problems


def _validate_catalog_tests(profile: dict, repo: str) -> list[str]:
    problems: list[str] = []
    tests = profile.get("catalogTests")
    if not isinstance(tests, list):
        return problems
    for entry in tests:
        if not isinstance(entry, str) or not os.path.isfile(os.path.join(repo, entry)):
            problems.append(f"catalogTests: {entry!r} is not an existing file")
    return problems


def _validate_layers_scope(scope: object, repo: str) -> list[str]:
    """Validate `layers.scope`: a directory glob ending in '/', or a non-empty list of them.

    A single string must match a directory. In a list, every entry must end in '/' and at least one
    must match a directory: an entry may name a zone that a later task creates.
    """
    if scope is None:
        return ["layers.scope: missing"]
    if isinstance(scope, str):
        if not scope.endswith("/"):
            return ["layers.scope: must end in '/'"]
        if not glob.glob(os.path.join(repo, scope)):
            return [f"layers.scope: {scope} matches no directory"]
        return []
    if not isinstance(scope, list) or not scope or not all(isinstance(x, str) for x in scope):
        return ["layers.scope: expected a string or a non-empty list of strings"]
    problems = [f"layers.scope: {x} must end in '/'" for x in scope if not x.endswith("/")]
    if not problems and not any(glob.glob(os.path.join(repo, x)) for x in scope):
        problems.append("layers.scope: no entry matches a directory")
    return problems


def _validate_layers(profile: dict, repo: str) -> list[str]:
    problems: list[str] = []
    section = profile.get("layers")
    if not isinstance(section, dict):
        return problems
    for key, expected in LAYERS.items():
        if key not in section:
            problems.append(f"layers.{key}: missing")
        elif not isinstance(section[key], expected):
            problems.append(f"layers.{key}: expected {expected.__name__}")
    problems.extend(_validate_layers_scope(section.get("scope"), repo))
    shared = section.get("sharedDirs")
    if isinstance(shared, list) and not all(isinstance(x, str) for x in shared):
        problems.append("layers.sharedDirs: expected a list of strings")
    layers = section.get("layers")
    if not isinstance(layers, list):
        return problems
    names: list[str] = []
    dirs: list[str] = []
    for index, layer in enumerate(layers):
        if not isinstance(layer, dict):
            problems.append(f"layers.layers[{index}]: expected object")
            continue
        for key, expected in LAYER.items():
            if not isinstance(layer.get(key), expected):
                problems.append(f"layers.layers[{index}].{key}: expected {expected.__name__}")
        if isinstance(layer.get("name"), str):
            names.append(layer["name"])
        layer_dirs = layer.get("dirs")
        if isinstance(layer_dirs, list):
            if not _is_str_list(layer_dirs):
                problems.append(f"layers.layers[{index}].dirs: must be a non-empty list of strings")
            else:
                dirs.extend(layer_dirs)
    if len(set(names)) != len(names):
        problems.append("layers.layers: duplicate layer name")
    if len(set(dirs)) != len(dirs):
        problems.append("layers.layers: a directory belongs to two layers")
    for index, layer in enumerate(layers):
        if isinstance(layer, dict) and isinstance(layer.get("mayImport"), list):
            for target in layer["mayImport"]:
                if target not in names:
                    problems.append(f"layers.layers[{index}].mayImport: unknown layer: {target}")
                elif target == layer.get("name"):
                    problems.append(f"layers.layers[{index}].mayImport: a layer lists itself")
    if isinstance(shared, list) and set(shared) & set(dirs):
        problems.append("layers.sharedDirs: a shared directory is also a layer directory")
    return problems


def _validate_planning_sources(profile: dict, repo: str) -> list[str]:
    """planningSources: the documents that declare future variations (plans, briefs, open questions)."""
    problems: list[str] = []
    sources = profile.get("planningSources")
    if not isinstance(sources, list):
        return problems
    if not _is_str_list(sources):
        problems.append("planningSources: must be a non-empty list of strings")
        return problems
    for entry in sources:
        if not os.path.isfile(os.path.join(repo, entry)):
            problems.append(f"planningSources: {entry} does not exist")
    return problems


def _validate_canonical_sources(profile: dict, repo: str) -> list[str]:
    problems: list[str] = []
    section = profile.get("canonicalSources")
    if not isinstance(section, dict):
        return problems
    for key, expected in CANONICAL_SOURCES.items():
        if not isinstance(section.get(key), expected) or not section.get(key):
            problems.append(f"canonicalSources.{key}: expected a non-empty {expected.__name__}")
    doc = section.get("doc")
    if isinstance(doc, str) and doc and not os.path.isfile(os.path.join(repo, doc)):
        problems.append(f"canonicalSources.doc: {doc} does not exist")
    return problems


def _validate_decision_records(profile: dict, repo: str) -> list[str]:
    """decisionRecords: every key present and non-empty, the log exists, `fragments` is no file, the date and the pattern parse."""
    problems: list[str] = []
    section = profile.get("decisionRecords")
    if not isinstance(section, dict):
        return problems
    for key, expected in DECISION_RECORDS.items():
        if not isinstance(section.get(key), expected) or not section.get(key):
            problems.append(f"decisionRecords.{key}: expected a non-empty {expected.__name__}")
    log = section.get("log")
    if isinstance(log, str) and log and not os.path.isfile(os.path.join(repo, log)):
        problems.append(f"decisionRecords.log: {log} does not exist")
    fragments = section.get("fragments")
    path = os.path.join(repo, fragments) if isinstance(fragments, str) and fragments else ""
    if path and os.path.lexists(path) and not os.path.isdir(path):  # a missing one is empty: a clone has no empty directory
        problems.append(f"decisionRecords.fragments: {fragments} is not a directory")
    frozen = section.get("frozenOn")
    if isinstance(frozen, str) and frozen and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", frozen):
        problems.append("decisionRecords.frozenOn: expected a date YYYY-MM-DD")
    pattern = section.get("fragmentName")
    if isinstance(pattern, str) and pattern:
        try:
            re.compile(pattern)
        except re.error as exc:
            problems.append(f"decisionRecords.fragmentName: invalid pattern: {exc}")
    return problems


def _validate_hub_files(profile: dict, repo: str) -> list[str]:
    """hubFiles: the required keys have their types, `commitPattern` compiles, `1 <= threshold <= window`, `paths`
    exist under the source root, `ignore` is a list of strings."""
    problems: list[str] = []
    section = profile.get("hubFiles")
    if not isinstance(section, dict):
        return problems
    for key, expected in HUB_FILES.items():
        value = section.get(key)
        if not isinstance(value, expected) or isinstance(value, bool):
            problems.append(f"hubFiles.{key}: expected {expected.__name__}")
    pattern = section.get("commitPattern")
    if isinstance(pattern, str):
        try:
            re.compile(pattern)
        except re.error as exc:
            problems.append(f"hubFiles.commitPattern: {exc}")
    window, threshold = section.get("window"), section.get("threshold")
    if isinstance(window, int) and isinstance(threshold, int) and not 1 <= threshold <= window:
        problems.append("hubFiles.threshold: must be at least 1 and at most window")
    for key in ("paths", "ignore"):
        value = section.get(key)
        if key in section and (not isinstance(value, list) or not all(isinstance(x, str) and x for x in value)
                               or (key == "paths" and not value)):
            problems.append(f"hubFiles.{key}: must be a {'non-empty ' if key == 'paths' else ''}list of strings")
    paths = section.get("paths")
    if isinstance(paths, list):
        for path in paths:
            if isinstance(path, str) and path and not source_paths(path, repo):
                problems.append(f"hubFiles.paths: {path} does not exist under the source root")
    return problems


def _validate_semantic_clones(profile: dict, repo: str) -> list[str]:
    """semanticClones: the required keys have their types, `paths` exist, `scope` is one of the three scopes,
    `threshold` lies in (0, 1]."""
    problems: list[str] = []
    section = profile.get("semanticClones")
    if not isinstance(section, dict):
        return problems
    for key, expected in SEMANTIC_CLONES.items():
        if not isinstance(section.get(key), expected):
            problems.append(f"semanticClones.{key}: expected {expected.__name__}")
    for key, expected in SEMANTIC_CLONES_OPTIONAL.items():
        value = section.get(key)
        if key in section and (not isinstance(value, expected) or isinstance(value, bool)):
            problems.append(f"semanticClones.{key}: expected {'number' if key == 'threshold' else expected.__name__}")
    for key in ("paths", "ignore"):
        value = section.get(key)
        if isinstance(value, list) and (not all(isinstance(x, str) and x for x in value) or (key == "paths" and not value)):
            problems.append(f"semanticClones.{key}: must be a {'non-empty ' if key == 'paths' else ''}list of strings")
    paths = section.get("paths")
    if isinstance(paths, list):
        for path in paths:
            if isinstance(path, str) and path and not os.path.exists(os.path.join(repo, path)):
                problems.append(f"semanticClones.paths: {path} does not exist")
    scope = section.get("scope")
    if isinstance(scope, str) and scope not in SEMANTIC_SCOPES:
        problems.append(f"semanticClones.scope: must be one of {', '.join(SEMANTIC_SCOPES)}")
    threshold = section.get("threshold")
    if isinstance(threshold, (int, float)) and not isinstance(threshold, bool) and not 0 < threshold <= 1:
        problems.append("semanticClones.threshold: must be in (0, 1]")
    return problems


# The Forge default audit gate: active from the first feature spec. `init --integration-ref` writes it, so a new
# project audits after its first `every` merged feature specs instead of after an audit nobody scheduled. The blocking
# issues come from a profile command, so a project on another issue tracker replaces only the command, and a project
# without one sets it to `""` (the cadence and the triage check still run).
DEFAULT_AUDIT_GATE = {
    "every": 3,
    "auditReports": "audits/*-audit.md",
    "triageHeading": "## Theme triage",
    "mergedSpecMarker": "specs/*/summary.md",
    "specFile": "specs/*/spec.md",
    "blockingIssues": {
        "command": "gh issue list --state open --label source:audit --label severity:critical "
                   "--json number,title,labels --limit 200",
        "labels": ["source:audit", "severity:critical"],
    },
}


def skeleton(integration_ref: str = "", source_integration_ref: str = "") -> dict:
    """The binding of a new project: every key present and unset, for `/frg:constitute` and `/frg:onboard` to fill. With an
    integration ref, `integrationRef` and the default `auditGate` are set, so the audit gate runs from the first spec."""
    data: dict = {
        "$comment": "Project binding of the generic structural-quality mechanisms. Empty keys are unset (the mechanism "
        "runs in its manual form). /frg:constitute and /frg:onboard fill them; validate with: "
        "python3 scripts/forge/quality_profile.py validate",
    }
    for key, expected in TOP_LEVEL.items():
        if key != "$comment":
            data[key] = expected()
    if integration_ref:
        data["integrationRef"] = integration_ref
        data["auditGate"] = json.loads(json.dumps(DEFAULT_AUDIT_GATE))
        data["sourceIntegrationRef"] = source_integration_ref
    return data


def _references_key(text: str, key: str, markdown: bool) -> bool:
    if markdown:
        return re.search(r"`" + re.escape(key) + r"[`.]", text) is not None
    return re.search(r"\b" + re.escape(key) + r"\b", text) is not None


def _docstring_nodes(tree: ast.AST) -> set[int]:
    found: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and node.body:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
                found.add(id(first.value))
    return found


def _direct_reads(path: str) -> list[int]:
    """Lines of a Python script where a string other than a docstring names the binding file."""
    with open(path, encoding="utf-8") as handle:
        tree = ast.parse(handle.read(), filename=path)
    docstrings = _docstring_nodes(tree)
    return sorted({
        node.lineno for node in ast.walk(tree)
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and BINDING_NAME in node.value
        and id(node) not in docstrings
    })


def check_consumers(profile: dict, repo: str = REPO, consumers: dict[str, list[str]] | None = None,
                    readers: dict[str, str] | None = None, scripts_dir: str = HARNESS_SCRIPTS) -> list[str]:
    """Return one message per binding-consumer problem; an empty list means every consumer names its keys."""
    consumers = CONSUMERS if consumers is None else consumers
    readers = NON_PYTHON_READERS if readers is None else readers
    problems: list[str] = []
    for key in TOP_LEVEL:
        if key != "$comment" and key not in consumers:
            problems.append(f"consumers: {key}: no consumer declared (add it to CONSUMERS)")
    for key in consumers:
        if key not in TOP_LEVEL:
            problems.append(f"consumers: {key}: not a binding key")
    active = configured(profile)
    unnamed: set[str] = set()
    for key, files in consumers.items():
        existing = [f for f in files if os.path.isfile(os.path.join(repo, f))]
        if key in active and not existing:
            problems.append(f"consumers: {key}: set, but no consumer file exists")
        for rel in existing:
            with open(os.path.join(repo, rel), encoding="utf-8") as handle:
                text = handle.read()
            markdown = rel.endswith(".md")
            if rel.endswith(".py"):
                names_binding = rel == f"{scripts_dir}/quality_profile.py" or re.search(
                    r"^\s*import quality_profile\b", text, re.MULTILINE) is not None
            else:
                names_binding = BINDING_NAME in text
            if not names_binding and rel not in unnamed:
                unnamed.add(rel)
                how = "import quality_profile" if rel.endswith(".py") else BINDING_NAME
                problems.append(f"consumers: {rel}: reads the binding but does not name it ({how})")
            if not _references_key(text, key, markdown):
                form = f"`{key}`" if markdown else key
                problems.append(f"consumers: {rel}: does not name the key {form} at the step that reads it")
    root = os.path.join(repo, scripts_dir)
    for folder, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in ("tests", "node_modules", "__pycache__"))
        for name in sorted(files):
            path = os.path.join(folder, name)
            rel = os.path.relpath(path, repo).replace(os.sep, "/")
            if name.endswith(".py"):
                if name == "quality_profile.py":
                    continue
                try:
                    lines = _direct_reads(path)
                except (SyntaxError, UnicodeDecodeError) as exc:
                    problems.append(f"loader: {rel}: cannot parse: {exc}")
                    continue
                for line in lines:
                    problems.append(f"loader: {rel}:{line}: names the binding file; load it through quality_profile.load")
            elif name.endswith((".ts", ".js", ".cjs", ".mjs", ".sh")) and rel not in readers:
                try:
                    with open(path, encoding="utf-8") as handle:
                        if BINDING_NAME in handle.read():
                            problems.append(f"loader: {rel}: reads the binding but is not a declared non-Python reader")
                except UnicodeDecodeError:
                    continue
    return problems


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    for name, text in (("validate", "validate the profile"),
                       ("consumers", "check that every consumer names the keys it reads"),
                       ("scopes", "print the resolved search scopes: searchScopes plus an exclude per generatedDirs"),
                       ("init", "write the empty binding of a new project")):
        command = sub.add_parser(name, help=text)
        command.add_argument("--profile", default=DEFAULT_PROFILE)
        if name == "init":
            command.add_argument("--integration-ref", default="",
                                 help="set integrationRef and the default auditGate (active from the first spec)")
    args = parser.parse_args(argv)
    repo = os.path.dirname(os.path.dirname(os.path.abspath(args.profile)))

    if args.command == "init":
        if os.path.exists(args.profile):
            print(f"quality-profile: {args.profile} exists; init writes only a new binding")
            return 1
        try:
            source = source_root(repo)
        except ProfileError as exc:
            print(exc, file=sys.stderr)
            return 2
        # A wrapper's source repository has a default branch of its own.
        source_default = (git_read.try_text(source, "symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD") or ""
                       ).strip() if source != repo else ""
        os.makedirs(os.path.dirname(os.path.abspath(args.profile)), exist_ok=True)
        with open(args.profile, "w", encoding="utf-8") as handle:
            json.dump(skeleton(args.integration_ref, source_default), handle, indent=2)
            handle.write("\n")
        state = "integrationRef and auditGate set, other keys unset" if args.integration_ref else "all keys unset"
        print(f"quality-profile: wrote {args.profile} ({state})")
        if args.integration_ref and source != repo and not source_default:
            print("quality-profile: sourceIntegrationRef is unset, because the source repository names no default branch; "
                  "set it to the branch its changes are compared with, for example origin/develop")
        return 0
    try:
        profile = load(args.profile)
    except MissingProfile as exc:
        # `consumers` checks harness files, not values, and `scopes` prints the scopes: without a binding every key
        # is unset (`scopes` prints none, and says why on stderr so stdout stays a scope list). `validate` fails.
        if args.command == "validate":
            print(exc, file=sys.stderr)
            return 2
        if args.command == "scopes":
            print(f"quality-profile: {MISSING}", file=sys.stderr)
        profile = {}
    except ProfileError as exc:
        print(exc, file=sys.stderr)
        return 2
    if args.command == "scopes":
        try:
            scopes = search_pathspecs(profile, repo)
        except ProfileError as exc:
            print(exc, file=sys.stderr)
            return 2
        if scopes:
            print("\n".join(scopes))
        return 0
    if args.command == "consumers":
        problems = check_consumers(profile, repo=repo)
        for problem in problems:
            print(f"quality-profile: {problem}")
        if problems:
            return 1
        print(f"quality-profile: consumers ok ({len(CONSUMERS)} keys)")
        return 0
    problems, own = validate(profile, repo=repo), foreign_keys(profile)[1]
    for problem in problems:
        print(f"quality-profile: {problem}")
    if own:
        print(f"quality-profile: the project's own keys, not read by Forge: {', '.join(own)}")
    if problems:
        return 1
    unset = sorted(k for k, v in profile.items() if is_unset(k, v))
    print("quality-profile: valid" + (f" (unset: {', '.join(unset)})" if unset else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
