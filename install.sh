#!/bin/bash
# Install AIDevTeamForge into a target project directory
#
# Usage:
#   install.sh <target-directory>
#   install.sh --wrapper <target-directory> <inner-project-folder>

set -euo pipefail

TEMPLATE_DIR="$(cd "$(dirname "$0")" && pwd)"

# Parse arguments
WRAPPER_MODE=false
TARGET_DIR=""
INNER_FOLDER=""

while [ $# -gt 0 ]; do
  case "$1" in
    --wrapper) WRAPPER_MODE=true; shift ;;
    -*) echo "Unknown flag: $1"; exit 1 ;;
    *)
      if [ -z "$TARGET_DIR" ]; then
        TARGET_DIR="$1"
      elif [ -z "$INNER_FOLDER" ]; then
        INNER_FOLDER="$1"
      fi
      shift
      ;;
  esac
done

if [ -z "$TARGET_DIR" ] || [ "$TARGET_DIR" = "." ]; then
  echo "Usage: install.sh [--wrapper] <target-directory> [inner-project-folder]"
  echo ""
  echo "Examples:"
  echo "  ./install.sh ~/Projects/my-app"
  echo "  ./install.sh --wrapper ~/Projects/my-workspace client-project"
  exit 1
fi

if [ ! -d "$TARGET_DIR" ]; then
  echo "Directory '$TARGET_DIR' does not exist. Create it first."
  exit 1
fi

# Wrapper mode validation
# `./apps/shop`, `apps//shop` and `apps/shop/` are all `apps/shop`: git ignores nothing for the other spellings.
if [ -n "$INNER_FOLDER" ]; then
  INNER_FOLDER="$(python3 -c 'import os, sys; print(os.path.normpath(sys.argv[1]))' "$INNER_FOLDER")"
fi
if [ "$WRAPPER_MODE" = true ]; then
  if [ -z "$INNER_FOLDER" ]; then
    echo "Wrapper mode requires an inner project folder name."
    echo "Usage: install.sh --wrapper <target-directory> <inner-project-folder>"
    exit 1
  fi
  if [ ! -d "$TARGET_DIR/$INNER_FOLDER" ]; then
    echo "Inner project folder '$TARGET_DIR/$INNER_FOLDER' does not exist."
    exit 1
  fi
  if [ ! -e "$TARGET_DIR/$INNER_FOLDER/.git" ]; then
    echo "Warning: '$INNER_FOLDER' does not appear to be a git repository (no .git/ found)."
    echo "Continuing anyway..."
  fi
fi

if [ -f "$TARGET_DIR/.claude/template-version" ]; then
  echo "'$TARGET_DIR' already has AIDevTeamForge $(cat "$TARGET_DIR/.claude/template-version")."
  printf 'Update it instead:  %q %q\n' "$TEMPLATE_DIR/update.sh" "$TARGET_DIR"
  exit 1
fi

# Forge's hooks and scripts need it, and so does this script: say so before the first copy.
if ! python3 -c '' >/dev/null 2>&1; then
  echo "python3 is required but was not found, or does not run. Nothing was installed."
  exit 1
fi

OWN_RULES="$TARGET_DIR/.claude/rules/forge.md"
if [ -f "$OWN_RULES" ] && ! cmp -s "$OWN_RULES" "$TEMPLATE_DIR/.claude/rules/forge.md"; then
  echo "'$OWN_RULES' exists, and Forge installs its own file under that name. Rename yours, then run this again."
  exit 1
fi

echo "Installing AIDevTeamForge into: $TARGET_DIR"

# Only what Forge ships, by name: this checkout's .claude/ also holds the developer's own files, and the project may
# already have a .claude/ with its settings, memory, commands and hooks.
SRC="$TEMPLATE_DIR/.claude"
DST="$TARGET_DIR/.claude"
mkdir -p "$DST/commands" "$DST/hooks" "$DST/memory" "$TARGET_DIR/scripts" "$TARGET_DIR/specs" "$TARGET_DIR/bugs"
cp "$SRC"/commands/_*.md "$DST/commands/"
cp -R "$SRC/commands/frg" "$DST/commands/"
cp -R "$SRC/hooks/forge" "$DST/hooks/"
cp -R "$SRC/templates" "$SRC/checklists" "$DST/"
mkdir -p "$DST/rules" && cp "$SRC/rules/forge.md" "$DST/rules/"   # the only file here that is Forge's
cp "$SRC/storage-rules.md" "$SRC/template-manifest.json" "$SRC/template-checksums" "$DST/"
cp -R "$TEMPLATE_DIR/scripts/forge" "$TARGET_DIR/scripts/"
# The agents Forge owns. A project's own agent of the same name stays, and the commands use general-purpose instead.
mkdir -p "$DST/agents"
for agent in "$SRC"/agents/*.md; do
  name="$(basename "$agent" .md)"
  OWN="$(python3 "$TEMPLATE_DIR/.claude/hooks/forge/own_agent.py" "$DST/agents" "$name")"
  if [ -z "$OWN" ]; then
    cp "$agent" "$DST/agents/"
  else
    echo "Your project has its own agent named '$name' (.claude/agents/$OWN): it stays, and Forge's is not installed."
    echo "Forge's commands use a general-purpose agent in its place. Rename yours and run update.sh to get Forge's."
  fi
done
cp "$TEMPLATE_DIR/scripts/chrome-devtools-mcp.sh" "$TARGET_DIR/scripts/"
cp "$TEMPLATE_DIR/specs/.gitkeep" "$TARGET_DIR/specs/"
cp "$TEMPLATE_DIR/bugs/.gitkeep" "$TARGET_DIR/bugs/"
find "$DST/hooks/forge" "$DST/templates" "$TARGET_DIR/scripts/forge" -depth \( -name __pycache__ -o -name .pytest_cache \) \
  -type d -exec rm -rf {} +   # interpreter caches are not template files

# A project's own MCP servers stay; Forge's are added beside them.
if [ ! -f "$TARGET_DIR/.mcp.json" ]; then
  cp "$TEMPLATE_DIR/.mcp.json" "$TARGET_DIR/"
elif MCP="$(jq -s '.[0] as $t | .[1] | .mcpServers = ($t.mcpServers + (.mcpServers // {}))' \
    "$TEMPLATE_DIR/.mcp.json" "$TARGET_DIR/.mcp.json" 2>/dev/null)"; then
  printf '%s\n' "$MCP" > "$TARGET_DIR/.mcp.json"
else
  echo "Your .mcp.json was left as it is (jq is missing or the file is not valid JSON)."
  echo "Add the servers of $TEMPLATE_DIR/.mcp.json to it by hand."
fi

# Forge's ignore lines (wip.md, session-state.md, gate logs): add each one the project's .gitignore lacks.
# Same rule as merge_union_lines in update.sh: skip empty lines, newline first when the file lacks a final one.
if [ -f "$TEMPLATE_DIR/.gitignore" ]; then
  GITIGNORE="$TARGET_DIR/.gitignore"
  touch "$GITIGNORE"
  while IFS= read -r line || [ -n "$line" ]; do
    [ -z "$line" ] && continue
    if ! grep -qxF -- "$line" "$GITIGNORE"; then
      if [ -s "$GITIGNORE" ] && [ -n "$(tail -c 1 "$GITIGNORE")" ]; then
        printf '\n' >> "$GITIGNORE"
      fi
      printf '%s\n' "$line" >> "$GITIGNORE"
    fi
  done < "$TEMPLATE_DIR/.gitignore"
fi

# Write template version for future updates
TEMPLATE_VERSION="$(cat "$TEMPLATE_DIR/.claude/template-version" 2>/dev/null || echo "1.0.0")"
echo "$TEMPLATE_VERSION" > "$TARGET_DIR/.claude/template-version"

# Forge's rules reach a teammate's clone and a new worktree only through git.
if git -C "$TARGET_DIR" check-ignore -q .claude/rules/forge.md 2>/dev/null; then
  echo "Warning: git ignores .claude/rules/forge.md here, so a clone or a new worktree has no Forge rules."
  echo "Let git track it: change the ignore line that covers it."
fi

bash "$TEMPLATE_DIR/tools/claude-version.sh"

# Wrapper mode: add inner folder to .gitignore
if [ "$WRAPPER_MODE" = true ]; then
  GITIGNORE="$TARGET_DIR/.gitignore"
  ENTRY="$INNER_FOLDER/"
  if [ -f "$GITIGNORE" ] && grep -qxF "$ENTRY" "$GITIGNORE" 2>/dev/null; then
    echo "Inner folder '$INNER_FOLDER/' already in .gitignore"
  else
    echo "" >> "$GITIGNORE"
    echo "# Inner project (separate git repo)" >> "$GITIGNORE"
    echo "$ENTRY" >> "$GITIGNORE"
    echo "Added '$INNER_FOLDER/' to .gitignore"
  fi
  echo ""
  echo "Done. Template version $TEMPLATE_VERSION installed (wrapper mode)."
  echo "Source root: $INNER_FOLDER/"
  echo "Open the project in Claude Code and run /frg:setup-wizard"
else
  echo ""
  echo "Done. Template version $TEMPLATE_VERSION installed."
  echo "Open the project in Claude Code and run /frg:setup-wizard"
fi
