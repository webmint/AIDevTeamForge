#!/bin/bash
# Update a project that was installed from AIDevTeamForge.
#
# Usage:
#   ./update.sh /path/to/target-project
#   ./update.sh --dry-run /path/to/target-project
#   ./update.sh --force /path/to/target-project
#   ./update.sh --write-checksums            (template repo only: regenerate .claude/template-checksums)

set -euo pipefail

# ── Colors ──────────────────────────────────────────────────────────────────
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
BOLD='\033[1m'
NC='\033[0m' # No Color

# ── Helpers ─────────────────────────────────────────────────────────────────
info()    { printf "${CYAN}ℹ${NC}  %b\n" "$*"; }
added()   { printf "${GREEN}+${NC}  %b\n" "$*"; }
merged()  { printf "${YELLOW}~${NC}  %b\n" "$*"; }
skipped() { printf "${BLUE}⊘${NC}  %b\n" "$*"; }
overwrt() { printf "${RED}↻${NC}  %b\n" "$*"; }
warn()    { printf "${YELLOW}⚠${NC}  %b\n" "$*"; }
err()     { printf "${RED}✖${NC}  %b\n" "$*" >&2; }
header()  { printf "\n${BOLD}%b${NC}\n" "$*"; }

# True when version $1 is older than $2; an unknown version counts as older.
version_lt() {
  [ "$1" = "(unknown)" ] && return 0
  awk -v a="$1" -v b="$2" 'BEGIN { split(a, x, "."); split(b, y, ".")
    for (i = 1; i <= 3; i++) { if (x[i] + 0 < y[i] + 0) exit 0; if (x[i] + 0 > y[i] + 0) exit 1 }
    exit 1 }'
}

# ── Parse arguments ─────────────────────────────────────────────────────────
DRY_RUN=false
FORCE=false
WRITE_CHECKSUMS=false
TARGET_DIR=""

while [ $# -gt 0 ]; do
  case "$1" in
    --dry-run) DRY_RUN=true; shift ;;
    --force)   FORCE=true; shift ;;
    --write-checksums) WRITE_CHECKSUMS=true; shift ;;
    -*)        err "Unknown flag: $1"; exit 1 ;;
    *)         TARGET_DIR="$1"; shift ;;
  esac
done

TEMPLATE_DIR="$(cd "$(dirname "$0")" && pwd)"

# ── Expand glob patterns to file lists ─────────────────────────────────────
# Given a base dir and a newline-separated list of glob patterns on stdin,
# print matching files (one per line). Uses find for ** patterns, direct
# listing otherwise. Compatible with bash 3.x / macOS.
expand_patterns() {
  local base_dir="$1"
  while IFS= read -r pattern; do
    [ -z "$pattern" ] && continue
    case "$pattern" in
      *"**"*)
        # Convert glob ** pattern to find arguments
        # e.g. ".claude/templates/**" → find .claude/templates -type f
        local dir_part="${pattern%%/\*\*}"
        if [ -d "$base_dir/$dir_part" ]; then
          find "$base_dir/$dir_part" -type f -not -name '.DS_Store' -not -name '*.pyc' -not -path '*/__pycache__/*' -not -path '*/.pytest_cache/*' 2>/dev/null | while IFS= read -r fp; do
            # Strip base_dir prefix to get relative path
            echo "${fp#$base_dir/}"
          done
        fi
        ;;
      *)
        # Direct file path (no wildcards)
        if [ -f "$base_dir/$pattern" ]; then
          echo "$pattern"
        fi
        ;;
    esac
  done | LC_ALL=C sort -u
}

# sha256 of a file (macOS shasum or GNU sha256sum)
sha256_of() {
  if command -v shasum >/dev/null 2>&1; then
    shasum -a 256 "$1" | cut -d' ' -f1
  else
    sha256sum "$1" | cut -d' ' -f1
  fi
}

# Checksums file shipped with the template: one "<sha256>  <path>" line per
# template-owned file. update.sh compares a target's file with the checksum
# recorded by the version the target was installed/updated from, to tell a
# local edit from an older template version.
CHECKSUMS_REL=".claude/template-checksums"

write_checksums() {
  local base="$1" manifest="$2" out="$3"
  jq -r '.templateOwned.patterns[]' "$manifest" | expand_patterns "$base" \
    | grep -vxF "$CHECKSUMS_REL" | while IFS= read -r f; do
        [ -z "$f" ] && continue
        printf "%s  %s\n" "$(sha256_of "$base/$f")" "$f"
      done > "$out"
}

if [ "$WRITE_CHECKSUMS" = true ]; then
  command -v jq >/dev/null 2>&1 || { err "jq is required"; exit 1; }
  write_checksums "$TEMPLATE_DIR" "$TEMPLATE_DIR/.claude/template-manifest.json" "$TEMPLATE_DIR/$CHECKSUMS_REL"
  info "Wrote $CHECKSUMS_REL ($(grep -c . "$TEMPLATE_DIR/$CHECKSUMS_REL") files)"
  exit 0
fi


if [ -z "$TARGET_DIR" ]; then
  echo "Usage: update.sh [--dry-run] [--force] <target-project-directory>"
  echo ""
  echo "Flags:"
  echo "  --dry-run   Show what would change without making modifications"
  echo "  --force     Skip confirmation prompt"
  exit 1
fi

# Resolve to absolute path
TARGET_DIR="$(cd "$TARGET_DIR" 2>/dev/null && pwd)" || {
  err "Directory '$TARGET_DIR' does not exist."
  exit 1
}

# ── Validate target ────────────────────────────────────────────────────────
if [ ! -d "$TARGET_DIR/.claude" ]; then
  err "Target does not look like a project installed from this template."
  err "Missing .claude/ directory in: $TARGET_DIR"
  exit 1
fi

# ── Check for jq (required for JSON merging) ───────────────────────────────
if ! command -v jq >/dev/null 2>&1; then
  err "jq is required for JSON merging but was not found."
  err "Install it with:  brew install jq  (macOS)  or  apt install jq  (Linux)"
  exit 1
fi

# ── Check for python3 (Forge's hooks, scripts and this updater) ─────────────
if ! python3 -c '' >/dev/null 2>&1; then
  err "python3 is required but was not found, or does not run. Nothing was changed."
  exit 1
fi

# ── Check for perl (required for placeholder substitution) ───────────────
if ! command -v perl >/dev/null 2>&1; then
  err "perl is required for placeholder substitution but was not found."
  exit 1
fi

# ── Load manifest ──────────────────────────────────────────────────────────
MANIFEST="$TEMPLATE_DIR/.claude/template-manifest.json"
if [ ! -f "$MANIFEST" ]; then
  err "Template manifest not found at: $MANIFEST"
  exit 1
fi

TEMPLATE_VERSION="$(jq -r '.version' "$MANIFEST")"
TARGET_VERSION_FILE="$TARGET_DIR/.claude/template-version"

if [ -f "$TARGET_VERSION_FILE" ]; then
  TARGET_VERSION="$(tr -d '[:space:]' < "$TARGET_VERSION_FILE")"
else
  TARGET_VERSION="(unknown)"
fi

# ── Version info ───────────────────────────────────────────────────────────
header "AIDevTeamForge — Update"
info "Template version: ${BOLD}$TEMPLATE_VERSION${NC}"
info "Target version:   ${BOLD}$TARGET_VERSION${NC}"
info "Target path:      $TARGET_DIR"

if [ "$TEMPLATE_VERSION" = "$TARGET_VERSION" ]; then
  warn "Target is already on version $TEMPLATE_VERSION."
  if [ "$FORCE" != true ] && [ "$DRY_RUN" != true ]; then
    echo ""
    printf "Continue anyway? [y/N] "
    read -r confirm
    case "$confirm" in [Yy]*) ;; *) info "Aborted."; exit 0 ;; esac
  fi
fi

if [ "$TARGET_VERSION" != "(unknown)" ] && version_lt "$TEMPLATE_VERSION" "$TARGET_VERSION"; then
  warn "The project is on a newer version than this checkout: updating would take it back to $TEMPLATE_VERSION."
  warn "Get the latest Forge first (git pull)."
  if [ "$DRY_RUN" != true ]; then
    [ "$FORCE" = true ] || { info "Aborted. Use --force to go back anyway."; exit 1; }
  fi
fi

# Show changelog excerpt if available
CHANGELOG="$TEMPLATE_DIR/CHANGELOG.md"
if [ -f "$CHANGELOG" ] && [ "$TARGET_VERSION" != "(unknown)" ] && [ "$TARGET_VERSION" != "$TEMPLATE_VERSION" ]; then
  header "Changelog (since $TARGET_VERSION)"
  awk -v from="$TARGET_VERSION" -v to="$TEMPLATE_VERSION" '
    /^## \[/ {
      v = $0; gsub(/^## \[|\] .*/, "", v)
      if (v == to) { printing = 1 }
      if (v == from) { printing = 0 }
    }
    printing { print }
  ' "$CHANGELOG"
  echo ""
fi

# ── Project config ────────────────────────────────────────────────────────
PROJECT_CONFIG="$TARGET_DIR/.claude/project-config.json"
HAS_CONFIG=false
# Migrations edit a working copy; it replaces project-config.json only after the
# user confirms (never on --dry-run or "N").
WORK_CONFIG="$(mktemp)"
CONFIG_CHANGED=false
trap 'rm -f "$WORK_CONFIG"' EXIT

# Substitute {{PLACEHOLDER}} variables in a file using project config.
# Uses perl for safe multi-line replacement via environment variables.
substitute_placeholders() {
  local file="$1"
  local config="$2"

  local keys
  keys="$(jq -r 'keys[]' "$config")"

  for key in $keys; do
    local value
    value="$(jq -r --arg k "$key" '.[$k]' "$config")"
    export "TPL_$key=$value"
    perl -i -0pe "s/\\{\\{${key}\\}\\}/\$ENV{\"TPL_${key}\"}/g" "$file"
    unset "TPL_$key"
  done
}

# One-time migration: extract project config from existing CLAUDE.md.
# Called when project-config.json doesn't exist yet.
migrate_project_config() {
  local claude_md="$TARGET_DIR/CLAUDE.md"
  local config_out="$WORK_CONFIG"

  if [ ! -f "$claude_md" ]; then
    warn "No CLAUDE.md found — cannot extract project config."
    warn "Run /frg:setup-wizard in your project to generate .claude/project-config.json"
    return 1
  fi

  info "Migrating: extracting project config from existing CLAUDE.md..."

  # Extract simple key-value pairs from the known **Key**: value format
  local proj_name proj_type framework language build_tool build_cmd source_root
  local architecture error_handling api_layer state_mgmt styling monorepo
  local type_check_cmd lint_cmd project_mode

  proj_name="$(grep '^\*\*Name\*\*:' "$claude_md" | sed 's/\*\*Name\*\*: *//' | head -1)"
  proj_type="$(grep '^\*\*Type\*\*:' "$claude_md" | sed 's/\*\*Type\*\*: *//' | head -1)"
  framework="$(grep '^\*\*Framework\*\*:' "$claude_md" | sed 's/\*\*Framework\*\*: *//' | head -1)"
  language="$(grep '^\*\*Language\*\*:' "$claude_md" | sed 's/\*\*Language\*\*: *//' | head -1)"
  build_tool="$(grep '^\*\*Build Tool\*\*:' "$claude_md" | sed 's/\*\*Build Tool\*\*: *//' | head -1)"
  build_cmd="$(grep '^\*\*Build Command\*\*:' "$claude_md" | sed 's/\*\*Build Command\*\*: *//' | head -1)"
  type_check_cmd="$(grep '^\*\*Type Check Command\*\*:' "$claude_md" | sed 's/\*\*Type Check Command\*\*: *//' | head -1)"
  lint_cmd="$(grep '^\*\*Lint Command\*\*:' "$claude_md" | sed 's/\*\*Lint Command\*\*: *//' | head -1)"
  source_root="$(grep '^\*\*Source Root\*\*:' "$claude_md" | sed 's/\*\*Source Root\*\*: *//' | head -1)"
  architecture="$(grep '^\*\*Pattern\*\*:' "$claude_md" | sed 's/\*\*Pattern\*\*: *//' | head -1)"
  error_handling="$(grep '^\*\*Error Handling\*\*:' "$claude_md" | sed 's/\*\*Error Handling\*\*: *//' | head -1)"
  api_layer="$(grep '^\*\*API Layer\*\*:' "$claude_md" | sed 's/\*\*API Layer\*\*: *//' | head -1)"
  state_mgmt="$(grep '^\*\*State Management\*\*:' "$claude_md" | sed 's/\*\*State Management\*\*: *//' | head -1)"
  styling="$(grep '^\*\*Styling\*\*:' "$claude_md" | sed 's/\*\*Styling\*\*: *//' | head -1)"
  monorepo="$(grep '^\*\*Monorepo\*\*:' "$claude_md" | sed 's/\*\*Monorepo\*\*: *//' | head -1)"

  # Detect project mode: check if project-config.json hint exists, else infer from source file count
  project_mode="existing"
  local src_root="${source_root:-.}"
  if [ "$src_root" != "." ]; then
    src_root="$TARGET_DIR/$src_root"
  else
    src_root="$TARGET_DIR"
  fi
  local src_count
  src_count="$(find "$src_root" -maxdepth 3 -type f \( -name '*.ts' -o -name '*.js' -o -name '*.py' -o -name '*.go' -o -name '*.rs' -o -name '*.vue' -o -name '*.tsx' -o -name '*.jsx' -o -name '*.svelte' \) -not -path '*/node_modules/*' -not -path '*/.git/*' -not -path '*/dist/*' -not -path '*/build/*' 2>/dev/null | wc -l | tr -d ' ')"
  if [ "$src_count" -le 5 ] 2>/dev/null; then
    project_mode="greenfield"
  fi

  # Fallback for type check/lint commands based on language if not found in CLAUDE.md
  if [ -z "$type_check_cmd" ] || [ "$type_check_cmd" = "N/A" ]; then
    case "$(echo "$language" | tr '[:upper:]' '[:lower:]')" in
      *typescript*) type_check_cmd="npx tsc --noEmit" ;;
      *go*)         type_check_cmd="go vet ./..." ;;
      *rust*)       type_check_cmd="cargo check" ;;
      *)            type_check_cmd="N/A" ;;
    esac
  fi
  if [ -z "$lint_cmd" ] || [ "$lint_cmd" = "N/A" ]; then
    lint_cmd="N/A"
  fi

  # Extract PROJECT_PATHS from an existing agent file (agents have ## Project Paths section)
  local project_paths=""
  local sample_agent
  sample_agent="$(find "$TARGET_DIR/.claude/agents" -name '*.md' -type f -exec grep -L '^# Forge-owned' {} + 2>/dev/null | head -1 || true)"
  if [ -n "$sample_agent" ]; then
    project_paths="$(awk '/^## Project Paths/{found=1; next} /^## /{found=0} found{print}' "$sample_agent" | sed '/^$/d')"
  fi

  # Extract multi-line sections from CLAUDE.md
  local project_structure dev_commands agent_list
  project_structure="$(awk '/^## Project Structure/{found=1; next} /^## /{found=0} found{print}' "$claude_md")"
  dev_commands="$(awk '/^## Development Commands/{found=1; next} /^## /{found=0} found{print}' "$claude_md")"
  agent_list="$(awk '/^## Available Agents/{found=1; next} /^## /{found=0} found{print}' "$claude_md")"

  # Detect testing framework from existing agent or CLAUDE.md
  local testing=""
  if [ -f "$TARGET_DIR/.claude/agents/qa-engineer.md" ]; then
    testing="$(grep '^\*\*Testing\*\*:' "$TARGET_DIR/.claude/agents/qa-engineer.md" | sed 's/\*\*Testing\*\*: *//' | head -1)"
  fi

  # Extract agent model tiers from existing agent frontmatter
  # Think tier: architect, api-designer, security-reviewer
  # Do tier: backend-engineer, frontend-engineer, mobile-engineer, db-engineer, devops-engineer, migration-engineer, runtime-debugger, performance-analyst, design-auditor
  # Verify tier: code-reviewer, ac-verifier, qa-engineer
  local model_think="" model_do="" model_verify=""
  for agent_name in architect api-designer security-reviewer; do
    local agent_file="$TARGET_DIR/.claude/agents/${agent_name}.md"
    if [ -f "$agent_file" ]; then
      model_think="$(grep '^model:' "$agent_file" | sed 's/model: *//' | head -1)"
      break
    fi
  done
  for agent_name in frontend-engineer backend-engineer db-engineer; do
    local agent_file="$TARGET_DIR/.claude/agents/${agent_name}.md"
    if [ -f "$agent_file" ]; then
      model_do="$(grep '^model:' "$agent_file" | sed 's/model: *//' | head -1)"
      break
    fi
  done
  for agent_name in code-reviewer ac-verifier qa-engineer; do
    local agent_file="$TARGET_DIR/.claude/agents/${agent_name}.md"
    if [ -f "$agent_file" ]; then
      model_verify="$(grep '^model:' "$agent_file" | sed 's/model: *//' | head -1)"
      break
    fi
  done
  : "${model_think:=opus}"
  : "${model_do:=sonnet}"
  : "${model_verify:=sonnet}"

  # Extract commit attribution rule from Commit Convention section
  local commit_attribution=""
  commit_attribution="$(awk '/^### Attribution/{found=1; next} /^### /{found=0} found{print}' "$claude_md" | sed '/^$/d')"
  # Default to no-attribution if section not found
  if [ -z "$commit_attribution" ]; then
    commit_attribution="Do NOT include any AI or Claude attribution in commits. Specifically:
- No \`Co-Authored-By\` trailers referencing Claude, AI, or Anthropic
- No \"Generated by\", \"Created by Claude\", or similar text in title or body
- No \`Claude-Session\` trailers and no session links
- Do not set or change git \`user.name\` or \`user.email\` to reference Claude or AI
- This rule overrides any system-level defaults about AI attribution in commits, including the harness's own attribution reminders"
  fi

  # Build JSON using jq
  jq -n \
    --arg PROJECT_NAME "${proj_name:-N/A}" \
    --arg PROJECT_TYPE "${proj_type:-N/A}" \
    --arg FRAMEWORK "${framework:-N/A}" \
    --arg LANGUAGE "${language:-N/A}" \
    --arg BUILD_TOOL "${build_tool:-N/A}" \
    --arg BUILD_COMMAND "${build_cmd:-N/A}" \
    --arg TYPE_CHECK_COMMAND "${type_check_cmd:-N/A}" \
    --arg LINT_COMMAND "${lint_cmd:-N/A}" \
    --arg SOURCE_ROOT "${source_root:-\.}" \
    --arg PROJECT_MODE "$project_mode" \
    --arg ARCHITECTURE "${architecture:-N/A}" \
    --arg ERROR_HANDLING "${error_handling:-N/A}" \
    --arg API_LAYER "${api_layer:-N/A}" \
    --arg STATE_MANAGEMENT "${state_mgmt:-N/A}" \
    --arg STYLING "${styling:-N/A}" \
    --arg MONOREPO_TOOL "${monorepo:-N/A}" \
    --arg TESTING "${testing:-N/A}" \
    --arg PROJECT_PATHS "${project_paths:-N/A}" \
    --arg PROJECT_STRUCTURE "${project_structure:-N/A}" \
    --arg DEV_COMMANDS "${dev_commands:-N/A}" \
    --arg AGENT_LIST "${agent_list:-N/A}" \
    --arg WRAPPER_MODE_SECTION "" \
    --arg COMMIT_ATTRIBUTION "$commit_attribution" \
    --arg MODEL_THINK "$model_think" \
    --arg MODEL_DO "$model_do" \
    --arg MODEL_VERIFY "$model_verify" \
    '{
      PROJECT_NAME: $PROJECT_NAME,
      PROJECT_TYPE: $PROJECT_TYPE,
      FRAMEWORK: $FRAMEWORK,
      LANGUAGE: $LANGUAGE,
      BUILD_TOOL: $BUILD_TOOL,
      BUILD_COMMAND: $BUILD_COMMAND,
      TYPE_CHECK_COMMAND: $TYPE_CHECK_COMMAND,
      LINT_COMMAND: $LINT_COMMAND,
      SOURCE_ROOT: $SOURCE_ROOT,
      PROJECT_MODE: $PROJECT_MODE,
      ARCHITECTURE: $ARCHITECTURE,
      ERROR_HANDLING: $ERROR_HANDLING,
      API_LAYER: $API_LAYER,
      STATE_MANAGEMENT: $STATE_MANAGEMENT,
      STYLING: $STYLING,
      MONOREPO_TOOL: $MONOREPO_TOOL,
      TESTING: $TESTING,
      PROJECT_PATHS: $PROJECT_PATHS,
      PROJECT_STRUCTURE: $PROJECT_STRUCTURE,
      DEV_COMMANDS: $DEV_COMMANDS,
      AGENT_LIST: $AGENT_LIST,
      WRAPPER_MODE_SECTION: $WRAPPER_MODE_SECTION,
      COMMIT_ATTRIBUTION: $COMMIT_ATTRIBUTION,
      MODEL_THINK: $MODEL_THINK,
      MODEL_DO: $MODEL_DO,
      MODEL_VERIFY: $MODEL_VERIFY
    }' > "$config_out"

  CONFIG_CHANGED=true
  info "Extracted project config from CLAUDE.md — written to .claude/project-config.json on apply; review the values."
  return 0
}

# Check for project config — migrate if missing
if [ -f "$PROJECT_CONFIG" ]; then
  HAS_CONFIG=true
  cp "$PROJECT_CONFIG" "$WORK_CONFIG"
else
  warn "No .claude/project-config.json found in target project."
  if migrate_project_config; then
    HAS_CONFIG=true
  else
    warn "Skipping placeholder substitution for agents and CLAUDE.md."
    warn "Re-run /frg:setup-wizard to generate .claude/project-config.json"
  fi
fi

# Migrate old AGENT_MODEL → MODEL_THINK/MODEL_DO/MODEL_VERIFY
if [ "$HAS_CONFIG" = true ]; then
  old_model="$(jq -r '.AGENT_MODEL // empty' "$WORK_CONFIG" 2>/dev/null || true)"
  has_new_keys="$(jq -r '.MODEL_THINK // empty' "$WORK_CONFIG" 2>/dev/null || true)"
  if [ -n "$old_model" ] && [ -z "$has_new_keys" ]; then
    info "Migrating AGENT_MODEL → MODEL_THINK/MODEL_DO/MODEL_VERIFY (Think=$old_model, Do=sonnet, Verify=sonnet)"
    jq --arg model "$old_model" '
      . + {MODEL_THINK: $model, MODEL_DO: "sonnet", MODEL_VERIFY: "sonnet"}
      | del(.AGENT_MODEL)
    ' "$WORK_CONFIG" > "${WORK_CONFIG}.tmp" && mv "${WORK_CONFIG}.tmp" "$WORK_CONFIG"
    CONFIG_CHANGED=true
  fi
fi

# Add DEFAULT_BRANCH when missing (used by agent templates since 1.29.0)
if [ "$HAS_CONFIG" = true ]; then
  has_branch="$(jq -r '.DEFAULT_BRANCH // empty' "$WORK_CONFIG" 2>/dev/null || true)"
  if [ -z "$has_branch" ]; then
    branch="$(git -C "$TARGET_DIR" symbolic-ref --quiet --short refs/remotes/origin/HEAD 2>/dev/null | sed 's|^origin/||' || true)"
    if [ -z "$branch" ]; then
      for b in main master develop; do
        if git -C "$TARGET_DIR" show-ref --verify --quiet "refs/heads/$b" 2>/dev/null; then branch="$b"; break; fi
      done
    fi
    : "${branch:=main}"
    info "Adding DEFAULT_BRANCH=$branch to project-config.json on apply (detected; edit it if wrong)"
    jq --arg b "$branch" '. + {DEFAULT_BRANCH: $b}' "$WORK_CONFIG" > "${WORK_CONFIG}.tmp" && mv "${WORK_CONFIG}.tmp" "$WORK_CONFIG"
    CONFIG_CHANGED=true
  fi
fi

# Validate config values — warn about placeholder-in-placeholder
if [ "$HAS_CONFIG" = true ]; then
  bad_keys="$(jq -r 'to_entries[] | select((.value | type) == "string" and (.value | test("\\{\\{[A-Z_]+\\}\\}"))) | .key' "$WORK_CONFIG" 2>/dev/null || true)"
  if [ -n "$bad_keys" ]; then
    warn "project-config.json has unresolved placeholders in: $bad_keys"
    warn "These values will not substitute correctly. Fix them or re-run /frg:setup-wizard"
  fi
fi

# ── Read pattern lists from manifest ───────────────────────────────────────
TEMPLATE_OWNED_PATTERNS="$(jq -r '.templateOwned.patterns[]' "$MANIFEST")"
PROJECT_OWNED_PATTERNS="$(jq -r '.projectOwned.patterns[]' "$MANIFEST")"
COPY_IF_MISSING_PATTERNS="$(jq -r '.copyIfMissing.patterns[]' "$MANIFEST")"
MERGE_FILES="$(jq -r '.mergeFiles.files | keys[]' "$MANIFEST")"
DERIVED_COUNT="$(jq -r '.templateDerived.mappings | length' "$MANIFEST")"

# ── Build file lists ───────────────────────────────────────────────────────
TEMPLATE_OWNED_FILES="$(echo "$TEMPLATE_OWNED_PATTERNS" | expand_patterns "$TEMPLATE_DIR")"

# ── Files Forge removed (manifest "removed") ───────────────────────────────
# Each entry ("path|removedBy|movedTo") applies only when the project's version is older than removedBy (an unknown
# version counts as older), so a file of that name the project adds later is never removed. Only listed paths are
# ever removed; a file is never removed because the template lacks it.
pattern_hit() {   # $1 a path, $2 newline-separated manifest patterns (`**` and `*` match across `/`)
  local pat
  while IFS= read -r pat; do
    [ -z "$pat" ] && continue
    # shellcheck disable=SC2254
    case "$1" in $pat) return 0 ;; esac
  done <<< "$2"
  return 1
}
REMOVED_ENTRIES="$(jq -r '(.removed.files // [])[] | "\(.path // "")|\(.removedBy // "")|\(.movedTo // "")"' "$MANIFEST")"
while IFS='|' read -r rp rby rto; do
  [ -z "$rp$rby$rto" ] && continue
  case "$rp" in
    ""|/*|*..*|*'*'*|*'?'*|*'['*) err "Manifest: removed path '$rp' must be a plain relative file path"; exit 1 ;;
  esac
  [ -n "$rby" ] || { err "Manifest: removed path '$rp' has no removedBy version"; exit 1; }
  if pattern_hit "$rp" "$TEMPLATE_OWNED_PATTERNS" || pattern_hit "$rp" "$PROJECT_OWNED_PATTERNS" \
      || pattern_hit "$rp" "$COPY_IF_MISSING_PATTERNS" || pattern_hit "$rp" "$MERGE_FILES"; then
    err "Manifest: removed path '$rp' is also listed as a file Forge keeps"; exit 1
  fi
done <<< "$REMOVED_ENTRIES"

# Moves that apply to this project: {"<old path>": "<new path>"}, and the command names they rename
# ({"execute-task": "frg:implement"}) for text that names a command by its slash name.
MOVES_JSON="{}"
while IFS='|' read -r rp rby rto; do
  [ -n "$rp" ] && [ -n "$rto" ] || continue
  version_lt "$TARGET_VERSION" "$rby" || continue
  MOVES_JSON="$(jq -c --arg a "$rp" --arg b "$rto" '. + {($a): $b}' <<< "$MOVES_JSON")"
done <<< "$REMOVED_ENTRIES"
NAME_MOVES="$(jq -c '
  with_entries(select((.key | test("^\\.claude/commands/[^/]+\\.md$")) and (.value | test("^\\.claude/commands/.+\\.md$")))
    | {key: (.key | ltrimstr(".claude/commands/") | rtrimstr(".md")),
       value: (.value | ltrimstr(".claude/commands/") | rtrimstr(".md") | gsub("/"; ":"))})' <<< "$MOVES_JSON")"

# A wrapper install's WRAPPER_MODE_SECTION (written by /frg:setup-wizard, substituted into CLAUDE.md on every merge)
# names commands by their slash names: rename the moved ones in the working copy.
if [ "$HAS_CONFIG" = true ] && [ "$NAME_MOVES" != "{}" ]; then
  jq --argjson n "$NAME_MOVES" '
    if (.WRAPPER_MODE_SECTION | type) == "string" then
      .WRAPPER_MODE_SECTION |= reduce ($n | to_entries[]) as $e (.;
        gsub("(?<![A-Za-z0-9._/-])/" + $e.key + "(?![A-Za-z0-9-]|\\.md)"; "/" + $e.value))
    else . end' "$WORK_CONFIG" > "${WORK_CONFIG}.tmp"
  if ! jq -e --slurpfile a "$WORK_CONFIG" --slurpfile b "${WORK_CONFIG}.tmp" -n '$a == $b' >/dev/null; then
    mv "${WORK_CONFIG}.tmp" "$WORK_CONFIG"
    info "Renaming moved commands in WRAPPER_MODE_SECTION of project-config.json on apply"
    CONFIG_CHANGED=true
  else
    rm -f "${WORK_CONFIG}.tmp"
  fi
fi

# quality-profile.json (project-owned): enforcementMap.gateFiles and lintConfigs entries that are exactly a moved
# path get its new path, on a working copy applied only after the user confirms. No other value is touched.
QUALITY_PROFILE="$TARGET_DIR/.claude/quality-profile.json"
WORK_QP="$(mktemp)"
APPLYING=false
finish() {
  rm -f "$WORK_CONFIG" "$WORK_QP"
  [ "$APPLYING" = false ] || err "The update stopped before it finished, and the project's version marker still says $TARGET_VERSION. Fix the error above and run the same command again: it is safe to repeat."
}
trap finish EXIT
QP_CHANGED=false
if [ -f "$QUALITY_PROFILE" ] && [ "$MOVES_JSON" != "{}" ]; then
  if jq --argjson m "$MOVES_JSON" '
      if type == "object" and ((.enforcementMap | type) == "object") then
        .enforcementMap |= reduce ("gateFiles", "lintConfigs") as $k (.;
          if (.[$k] | type) == "array" then .[$k] |= map(if type == "string" then ($m[.] // .) else . end) else . end)
      else . end' "$QUALITY_PROFILE" > "$WORK_QP" 2>/dev/null; then
    if ! jq -e --slurpfile a "$QUALITY_PROFILE" --slurpfile b "$WORK_QP" -n '$a == $b' >/dev/null; then
      QP_CHANGED=true
    fi
  else
    warn "quality-profile.json is not valid JSON — its command paths are not migrated"
  fi
fi

# Classify each template-owned file (tab-separated "<status>\t<path>"):
#   ADD        — missing in target
#   UNCHANGED  — target already identical to the template
#   UPDATE     — target matches the checksum its installed version recorded (no local edit)
#   LOCAL      — target differs from its recorded checksum (local edit) → backup, then overwrite
#   UNKNOWN    — no checksum recorded (installed before 1.29.0) and target differs → backup, then overwrite
#   TAKEN      — an agent Forge owns, where the project has an agent of its own with that name → not installed
#   YIELD      — the same, but Forge's file is installed → backup, then remove: one agent per name
#   KEEP       — differs, and the project lists it in .claude/forge-local-edits → backup, then a three-way merge
LOCAL_EDITS_REL=".claude/forge-local-edits"   # one path per line; a line starting with # is a comment
kept_edit() { [ -f "$TARGET_DIR/$LOCAL_EDITS_REL" ] && sed 's/[[:space:]]*$//' "$TARGET_DIR/$LOCAL_EDITS_REL" | grep -xF -- "$1" >/dev/null; }
# The template text a listed file was last merged with: its saved baseline, else the file as the project's version
# shipped it (from this repository's tag). Fails when neither is known. `<baseline>.unmerged` marks a file that missed
# an update because its base was not known: the tag of the version it was then stamped with would hide that miss, so
# the file waits until somebody merges it by hand and saves its baseline.
local_edit_base() {   # $1 path, $2 output file
  local saved="$TARGET_DIR/.claude/.baseline/$1"
  if [ -f "$saved" ]; then cp "$saved" "$2"; return 0; fi
  [ ! -f "$saved.unmerged" ] || return 1
  git -C "$TEMPLATE_DIR" show "v$TARGET_VERSION:$1" > "$2" 2>/dev/null
}
OLD_CHECKSUMS="$TARGET_DIR/$CHECKSUMS_REL"
recorded_sum() {
  [ -f "$OLD_CHECKSUMS" ] || return 0
  awk -v f="$1" '$2 == f { print $1; exit }' "$OLD_CHECKSUMS"
}
# The project's own agent that has the name of the Forge agent file $1, relative to .claude/agents/; empty without one.
own_agent() { python3 "$TEMPLATE_DIR/.claude/hooks/forge/own_agent.py" "$TARGET_DIR/.claude/agents" "$(basename "$1" .md)"; }
OWNED_STATUS="$(echo "$TEMPLATE_OWNED_FILES" | while IFS= read -r f; do
  [ -z "$f" ] && continue
  if [ "$(dirname "$f")" = ".claude/agents" ] && [ -n "$(own_agent "$f")" ]; then
    if [ -f "$TARGET_DIR/$f" ] && sed -n 2p "$TARGET_DIR/$f" | grep '^# Forge-owned' >/dev/null; then printf "YIELD\t%s\n" "$f"
    else printf "TAKEN\t%s\n" "$f"; fi
    continue
  fi
  if [ ! -f "$TARGET_DIR/$f" ]; then
    printf "ADD\t%s\n" "$f"; continue
  fi
  cur="$(sha256_of "$TARGET_DIR/$f")"
  if [ "$cur" = "$(sha256_of "$TEMPLATE_DIR/$f")" ]; then
    printf "UNCHANGED\t%s\n" "$f"; continue
  fi
  rec="$(recorded_sum "$f")"
  if [ "$f" = "$CHECKSUMS_REL" ] || [ "$f" = ".claude/template-manifest.json" ]; then
    printf "UPDATE\t%s\n" "$f"
  elif [ "$rec" != "$cur" ] && kept_edit "$f"; then
    printf "KEEP\t%s\n" "$f"
  elif [ -z "$rec" ]; then
    printf "UNKNOWN\t%s\n" "$f"
  elif [ "$rec" = "$cur" ]; then
    printf "UPDATE\t%s\n" "$f"
  else
    printf "LOCAL\t%s\n" "$f"
  fi
done)"
# Classify removals now, before the templateOwned copy overwrites .claude/template-checksums ("<status>|<path>|<movedTo>"):
#   REMOVE         — matches the checksum its installed version recorded (no local edit)
#   REMOVE_BACKUP  — differs from it, or no checksum recorded → backup, then remove
REMOVED_STATUS="$(while IFS='|' read -r rp rby rto; do
  [ -n "$rp" ] && [ -f "$TARGET_DIR/$rp" ] || continue
  if ! version_lt "$TARGET_VERSION" "$rby"; then
    # The project is past that release, so the file may be its own. Remove it only when it is byte for byte a file
    # Forge once shipped under this path (a leftover of an update done by hand).
    blob="$(git -C "$TEMPLATE_DIR" hash-object --no-filters "$TARGET_DIR/$rp" 2>/dev/null || true)"
    shipped="$(git -C "$TEMPLATE_DIR" log --format= --raw --no-abbrev --no-renames -- "$rp" 2>/dev/null || true)"
    if [ -n "$blob" ] && grep -qF -- "$blob" <<< "$shipped"; then
      printf "REMOVE|%s|%s\n" "$rp" "$rto"
    fi
    continue
  fi
  rec="$(recorded_sum "$rp")"
  if [ -n "$rec" ] && [ "$rec" = "$(sha256_of "$TARGET_DIR/$rp")" ]; then
    printf "REMOVE|%s|%s\n" "$rp" "$rto"
  else
    printf "REMOVE_BACKUP|%s|%s\n" "$rp" "$rto"
  fi
done <<< "$REMOVED_ENTRIES")"
BACKUP_DIR="$TARGET_DIR/.claude/.update-backup/${TARGET_VERSION}-to-${TEMPLATE_VERSION}-$(date +%Y%m%d-%H%M%S)"

# Forge hook fragment → project settings.json
HOOK_SRC="$(jq -r '.hookFragments.source // empty' "$MANIFEST")"
HOOK_TGT="$(jq -r '.hookFragments.target // empty' "$MANIFEST")"
HOOK_PREFIX="$(jq -r '.hookFragments.ownedPrefix // empty' "$MANIFEST")"

# Attribution off in settings.json when CLAUDE.md forbids AI attribution. /frg:setup-wizard writes the key on a "No"
# answer; installs set up before it did lack it. Prints `add` (settings.json has no `attribution` key and the
# CLAUDE.md "### Attribution" section forbids attribution), `invalid` (settings.json is not a JSON object), or
# nothing. An existing `attribution` key is never changed; no Attribution section changes nothing.
ATTR_SETTINGS="$TARGET_DIR/.claude/settings.json"
attribution_action() {
  local section has_key
  [ -f "$ATTR_SETTINGS" ] && [ -f "$TARGET_DIR/CLAUDE.md" ] || return 0
  section="$(awk '/^### Attribution/{found=1; next} /^### /{found=0} found{print}' "$TARGET_DIR/CLAUDE.md")"
  case "$section" in *"Do NOT include any AI or Claude attribution"*) ;; *) return 0 ;; esac
  if ! has_key="$(jq 'if type == "object" then has("attribution") else error("not an object") end' \
      "$ATTR_SETTINGS" 2>/dev/null)"; then
    echo invalid
  elif [ "$has_key" = false ]; then
    echo add
  fi
  return 0
}
COPY_IF_MISSING_FILES="$(echo "$COPY_IF_MISSING_PATTERNS" | expand_patterns "$TEMPLATE_DIR")"

# Build templateDerived file list: source → target pairs (tab-separated)
# Only includes files where the target already exists in the project.
DERIVED_UPDATE="$(i=0
while [ "$i" -lt "$DERIVED_COUNT" ]; do
  src_path="$(jq -r ".templateDerived.mappings[$i].source" "$MANIFEST")"
  tgt_path="$(jq -r ".templateDerived.mappings[$i].target" "$MANIFEST")"
  strip="$(jq -r ".templateDerived.mappings[$i].strip_suffix // \"\"" "$MANIFEST")"

  if [ -f "$TEMPLATE_DIR/$src_path" ]; then
    # Single-file mapping (e.g., CLAUDE.template.md → CLAUDE.md)
    src_rel="$src_path"
    tgt_rel="$tgt_path"
    if [ -f "$TARGET_DIR/$tgt_rel" ]; then
      printf "%s\t%s\t%s\n" "$src_rel" "$tgt_rel" "$i"
    fi
  elif [ -d "$TEMPLATE_DIR/$src_path" ]; then
    # Directory-based mapping (e.g., agents/)
    find "$TEMPLATE_DIR/$src_path" -type f 2>/dev/null | while IFS= read -r src_file; do
      basename="$(basename "$src_file")"
      target_name="$(echo "$basename" | sed "s/$strip//")"
      src_rel="${src_file#$TEMPLATE_DIR/}"
      tgt_rel="$tgt_path/$target_name"

      if [ -f "$TARGET_DIR/$tgt_rel" ]; then
        printf "%s\t%s\t%s\n" "$src_rel" "$tgt_rel" "$i"
      fi
    done
  fi
  i=$((i + 1))
done)"

# Filter copyIfMissing to only files that are actually missing in target
COPY_IF_MISSING_ACTUAL="$(echo "$COPY_IF_MISSING_FILES" | while IFS= read -r f; do
  [ -z "$f" ] && continue
  if [ ! -e "$TARGET_DIR/$f" ]; then
    echo "$f"
  fi
done)"

# Filter merge files to only those that exist in both template and target
MERGE_ACTUAL="$(echo "$MERGE_FILES" | while IFS= read -r f; do
  [ -z "$f" ] && continue
  if [ -f "$TEMPLATE_DIR/$f" ] && [ -f "$TARGET_DIR/$f" ]; then
    echo "$f"
  fi
done)"
MERGE_ADD="$(echo "$MERGE_FILES" | while IFS= read -r f; do
  [ -z "$f" ] && continue
  if [ -f "$TEMPLATE_DIR/$f" ] && [ ! -f "$TARGET_DIR/$f" ]; then
    echo "$f"
  fi
done)"

# ── Dry-run report ─────────────────────────────────────────────────────────
header "Plan"

# templateOwned
echo "$OWNED_STATUS" | while IFS="$(printf '\t')" read -r st f; do
  [ -z "$f" ] && continue
  case "$st" in
    ADD)       added   "ADD (template)  $f" ;;
    UPDATE)    overwrt "OVERWRITE  $f" ;;
    LOCAL)     warn    "OVERWRITE (local edit → backup; list it in $LOCAL_EDITS_REL to keep it)  $f" ;;
    TAKEN)     warn    "NOT INSTALLED  $f: the project has its own agent of that name (.claude/agents/$(own_agent "$f")). It stays, and Forge's commands use a general-purpose agent instead. Rename yours to get Forge's." ;;
    YIELD)     warn    "REMOVE (→ backup)  $f: the project has its own agent of that name (.claude/agents/$(own_agent "$f")), and Forge's commands use a general-purpose agent instead. Rename yours to get Forge's." ;;
    KEEP)      merged  "KEEP (recorded local edit, three-way merge)  $f" ;;
    UNKNOWN)   warn    "OVERWRITE (no checksum record, differs → backup)  $f" ;;
  esac
done
UNCHANGED_COUNT="$(echo "$OWNED_STATUS" | grep -c '^UNCHANGED' || true)"
[ "$UNCHANGED_COUNT" -gt 0 ] && skipped "UNCHANGED  $UNCHANGED_COUNT template-owned file(s)"
# Files Forge removed
echo "$REMOVED_STATUS" | while IFS='|' read -r st f to; do
  [ -z "$f" ] && continue
  case "$st" in
    REMOVE)        overwrt "REMOVE  $f${to:+  (now $to)}" ;;
    REMOVE_BACKUP) warn    "REMOVE (local edit → backup)  $f${to:+  (now $to)}" ;;
  esac
done
if [ "$QP_CHANGED" = true ]; then
  merged "MIGRATE (moved command paths → backup)  .claude/quality-profile.json"
fi
BACKUP_COUNT="$(( $(echo "$OWNED_STATUS" | grep -cE '^(LOCAL|UNKNOWN|KEEP|YIELD)' || true) \
  + $(echo "$REMOVED_STATUS" | grep -c '^REMOVE_BACKUP' || true) + $([ "$QP_CHANGED" = true ] && echo 1 || echo 0) ))"
if [ "$BACKUP_COUNT" -gt 0 ]; then
  warn "$BACKUP_COUNT file(s) will be backed up to ${BACKUP_DIR#$TARGET_DIR/}/ before they change"
fi

# Forge hooks
if [ -n "$HOOK_SRC" ] && [ -f "$TEMPLATE_DIR/$HOOK_SRC" ]; then
  if [ -f "$TARGET_DIR/$HOOK_TGT" ]; then
    merged "MERGE (forge hooks)  $HOOK_TGT"
  else
    skipped "SKIP (forge hooks)  $HOOK_TGT does not exist yet — /frg:setup-wizard merges them"
  fi
fi

# Attribution
if [ "$(attribution_action)" = add ]; then
  merged "MERGE (attribution)  .claude/settings.json"
fi

# Merge
echo "$MERGE_ACTUAL" | while IFS= read -r f; do
  [ -z "$f" ] && continue
  strategy="$(jq -r --arg f "$f" '.mergeFiles.files[$f].strategy' "$MANIFEST")"
  merged "MERGE ($strategy)  $f"
done

# Merge files that don't exist in target yet — just copy
echo "$MERGE_ADD" | while IFS= read -r f; do
  [ -z "$f" ] && continue
  added "ADD (new)  $f"
done

# Copy if missing
echo "$COPY_IF_MISSING_ACTUAL" | while IFS= read -r f; do
  [ -z "$f" ] && continue
  added "ADD (missing)  $f"
done

# Template-derived (three-way merge)
echo "$DERIVED_UPDATE" | while IFS= read -r line; do
  [ -z "$line" ] && continue
  tgt="$(echo "$line" | cut -f2)"
  tgt_dirname="$(dirname "$tgt")"
  if [ "$tgt_dirname" = "." ]; then
    baseline_dir="$TARGET_DIR/.claude/.baseline"
  else
    baseline_dir="$TARGET_DIR/$tgt_dirname/.baseline"
  fi
  baseline_name="$(basename "$tgt")"
  if [ -f "$baseline_dir/$baseline_name" ] && old_text="$(git -C "$TEMPLATE_DIR" show "v$TARGET_VERSION:$(echo "$line" | cut -f1)" 2>/dev/null)"; then
    # Lines of the installed version's template that the saved baseline lacks (a line with a placeholder says nothing).
    missing="$(grep -v '{{' <<< "$old_text" | grep '[^[:space:]]' | grep -vxFf "$baseline_dir/$baseline_name" || true)"
    if [ -n "$missing" ]; then
      warn "OLD BASELINE  $tgt was not merged by an earlier update (a conflict left unresolved?); changes since then come again and may conflict"
    fi
  fi
  if [ -f "$baseline_dir/$baseline_name" ]; then
    merged "THREE-WAY MERGE  $tgt (template diff applied, project customizations preserved)"
  else
    info "BASELINE INIT  $tgt (agent unchanged — baseline saved for future three-way merges)"
  fi
done

# Skipped (projectOwned) — just list a summary
PROJECT_OWNED_FILES="$(echo "$PROJECT_OWNED_PATTERNS" | expand_patterns "$TARGET_DIR" 2>/dev/null || true)"
SKIP_COUNT="$(echo "$PROJECT_OWNED_FILES" | grep -c . || true)"
skipped "SKIP  $SKIP_COUNT project-owned file(s)"

# The tools Forge registers its hook $1 for that the project's matcher $2 leaves out, as the end of a sentence.
missed_tools() {
  local tool missed="" forge_matcher
  case "$2" in "-"|"*") return 0 ;; esac   # "-" stands for no matcher
  forge_matcher="$(jq -r --arg b "/$1" '[.hooks[]? | .[]? | select(any(.hooks[]?; .command | contains($b))) | .matcher // ""] | first // ""' "$TEMPLATE_DIR/$HOOK_SRC")"
  while IFS= read -r tool; do
    [ -n "$tool" ] || continue
    case "|$2|" in *"|$tool|"*) ;; *) missed="$missed $tool" ;; esac
  done <<< "$(printf '%s' "$forge_matcher" | tr '|' '\n')"
  [ -z "$missed" ] || printf '; if you keep it, add to its matcher:%s' "$missed"
}
# Project-local copies of Forge components (hand-ported before Forge shipped them): report only, never removed
if [ -f "$TARGET_DIR/.claude/settings.json" ]; then
  jq -r '(.hooks // {}) | .[]? | .[]? | ((.matcher // "") | if . == "" then "-" else . end) as $m | .hooks[]? | select(.command? | type == "string") | "\($m)\t\(.command | gsub("\\s+"; " "))"' \
      "$TARGET_DIR/.claude/settings.json" 2>/dev/null \
    | grep -v -F "${HOOK_PREFIX:-.claude/hooks/forge/}" \
    | while IFS="$(printf '\t')" read -r matcher command; do
        printf '%s\n' "$command" | grep -o -E '[^[:space:]"'"'"']+\.(py|sh|js)' | while IFS= read -r hook_path; do
          printf '%s\t%s\n' "$hook_path" "$matcher"
        done
      done | sort -u \
    | while IFS="$(printf '\t')" read -r hook_path matcher; do
        base="$(basename "$hook_path")"
        if [ -f "$TEMPLATE_DIR/.claude/hooks/forge/$base" ]; then
          warn "DUPLICATE  settings.json runs $hook_path; Forge ships .claude/hooks/forge/$base and registers it too — remove the local hook entry (move its settings into env) unless it does something else$(missed_tools "$base" "$matcher")"
        fi
      done || true  # no local hook paths: grep finds nothing, which must not end the update (set -e, pipefail)
fi
# The per-edit type check older wizards wrote (until 1.72.6): an async hook's plain output is never shown to Claude
if [ -f "$TARGET_DIR/.claude/settings.json" ]; then
  while IFS= read -r idle_hook; do
    [ -n "$idle_hook" ] || continue
    warn "IDLE HOOK  settings.json runs this in the background after every edit, and Claude never sees its output: ${idle_hook:0:100} — if it only checks, remove that PostToolUse entry; the commands run the check themselves"
  done < <(jq -r '(.hooks.PostToolUse // [])[]? | select((.matcher // "") | test("^$|^[*]$|Edit|Write")) | .hooks[]? | select(.async == true and .asyncRewake != true)
      | .command? // empty | select(test("\\btsc\\b|lint|\\bmypy\\b|py_compile|go vet|dart analyze|\\bmvn\\b|check(?!out)"; "i")) | select(test("--fix|--write") | not) | gsub("\\s+"; " ")' \
      "$TARGET_DIR/.claude/settings.json" 2>/dev/null || true)
fi
# The context limit: named only, never changed. A large window comes from the setup wizard's 1M answer (until 1.81.2).
own_limit=false
for settings in settings.json settings.local.json; do
  [ -f "$TARGET_DIR/.claude/$settings" ] || continue
  if jq -e 'has("autoCompactWindow") or any((.env // {}) | keys[]; startswith("FORGE_CONTEXT_"))' \
      "$TARGET_DIR/.claude/$settings" >/dev/null 2>&1; then own_limit=true; fi
  large="$(jq -r '(.env // {}) as $env | ($env.FORGE_CONTEXT_WINDOW // "" | tostring) as $value
      | ($value | ascii_downcase | gsub("[_, ]"; "") | capture("^(?<n>[0-9]+)(?<u>[km]?)$")
         | (.n | tonumber) * ({"": 1, "k": 1000, "m": 1000000}[.u // ""])) as $tokens
      | select($tokens > 250000)
      | "\($value): take \([$env | keys[] | select(startswith("FORGE_CONTEXT_"))] | join(" and "))"' \
      "$TARGET_DIR/.claude/$settings" 2>/dev/null || true)"
  if [ -n "$large" ]; then
    warn "CONTEXT LIMIT  .claude/$settings sets FORGE_CONTEXT_WINDOW to $large out of \"env\" to get Forge's limit (stop at 212k tokens), and set \"autoCompactWindow\": 285000. Earlier setup wizards wrote it for a 1M session; keep it only if you want the larger one"
  fi
done
if [ "$own_limit" = false ] && jq -e 'type == "object"' "$TARGET_DIR/.claude/settings.json" >/dev/null 2>&1; then
  info "SUGGESTION  add \"autoCompactWindow\": 285000 to .claude/settings.json, so Claude Code compacts by itself near 250k tokens, above the context guard's stop at 212k"
fi
if [ -d "$TARGET_DIR/scripts" ] && [ -d "$TEMPLATE_DIR/scripts/forge" ]; then
  for local_script in "$TARGET_DIR"/scripts/*; do
    [ -f "$local_script" ] || continue
    base="$(basename "$local_script")"
    if [ -f "$TEMPLATE_DIR/scripts/forge/$base" ]; then
      warn "DUPLICATE  scripts/$base next to Forge's scripts/forge/$base — remove the local copy (point its callers at scripts/forge/) unless it does something else"
    fi
  done
fi

# Meta files
added "WRITE  .claude/template-version → $TEMPLATE_VERSION"
if [ "$CONFIG_CHANGED" = true ]; then
  merged "WRITE  .claude/project-config.json (migrated keys, see above)"
fi

echo ""

# Forge's rules that an older CLAUDE.md still holds (tools/move_forge_rules.py): "MOVED|<part>", "KEPT|<part>", "MISSING|<part>"
if RULES_PLAN="$(python3 "$TEMPLATE_DIR/tools/move_forge_rules.py" "$TEMPLATE_DIR" "$TARGET_DIR" --dry-run 2>&1)"; then
  while IFS='|' read -r st part; do
    case "$st" in
      MOVED) merged "MOVE (now in .claude/rules/forge.md)  CLAUDE.md: $part" ;;
      KEPT)  warn   "KEEP (not in Forge's own words, see the end of the update)  CLAUDE.md: $part" ;;
      MISSING) warn "BACK (you no longer have it, .claude/rules/forge.md does)  CLAUDE.md: $part" ;;
    esac
  done <<< "$RULES_PLAN"
else
  warn "CLAUDE.md: Forge's rules cannot be moved out: $(printf '%s\n' "$RULES_PLAN" | tail -1)"
fi

if CHECKLIST_PLAN="$(python3 "$TEMPLATE_DIR/tools/merge_checklists.py" "$TEMPLATE_DIR" "$TARGET_DIR" --dry-run 2>&1)"; then
  [ -z "$CHECKLIST_PLAN" ] || while IFS= read -r line; do merged "CHECKLIST  $line"; done <<< "$CHECKLIST_PLAN"
else
  warn "CHECKLISTS cannot all be updated: $(printf '%s\n' "$CHECKLIST_PLAN" | tail -1)"
fi

if [ "$DRY_RUN" = true ]; then
  info "Dry run complete — no files were modified."
  exit 0
fi

# ── Confirmation ───────────────────────────────────────────────────────────
if [ "$FORCE" != true ]; then
  printf "Apply these changes? [y/N] "
  read -r confirm
  case "$confirm" in [Yy]*) ;; *) info "Aborted."; exit 0 ;; esac
fi

# Merge the template's change into a project's copy. A plain three-way merge first. When it conflicts, once more with
# the notes a project appended after the template's last line set aside and put back after it: git merge-file reports
# a conflict when the template changes the line they follow.
# Usage: merge_derived <current> <baseline> <new> <conflict-file>
#   0: <current> holds the merged file.  1: a conflict; <conflict-file> holds the attempt with both sides marked.
#   2: the merge could not run. <current> is unchanged unless the result is 0.
merge_derived() {
  local cur="$1" base="$2" new="$3" out="$4" dir last at f rc
  dir="$(mktemp -d)" || return 2
  cp "$cur" "$dir/cur" && cp "$base" "$dir/base" && cp "$new" "$dir/new" || return 2
  # A final newline in one file and not in another is a difference in the last line: give each one.
  for f in cur base new; do
    [ ! -s "$dir/$f" ] || [ -z "$(tail -c 1 "$dir/$f")" ] || printf '\n' >> "$dir/$f"
  done
  cp "$dir/cur" "$dir/plain"
  rc=0; git merge-file -L project -L before -L template "$dir/plain" "$dir/base" "$dir/new" 2>/dev/null || rc=$?
  if [ "$rc" -gt 127 ]; then rm -rf "$dir"; return 2; fi
  if [ "$rc" -gt 0 ]; then
    last="$(grep -v '^[[:space:]]*$' "$dir/base" | tail -1)"
    for at in $([ -z "$last" ] || grep -nxF -- "$last" "$dir/cur" | cut -d: -f1 | sort -rn); do
      [ -n "$(tail -n "+$((at + 1))" "$dir/cur" | grep '[^[:space:]]' || true)" ] || continue
      head -n "$at" "$dir/cur" > "$dir/head" && tail -n "+$((at + 1))" "$dir/cur" > "$dir/notes" || break
      if git merge-file -q "$dir/head" "$dir/base" "$dir/new" 2>/dev/null; then
        cat "$dir/head" "$dir/notes" > "$dir/plain" || break
        rc=0
        break
      fi
    done
  fi
  if [ "$rc" -eq 0 ]; then
    cat "$dir/plain" > "$cur" || rc=2
  else
    mkdir -p "$(dirname "$out")" && cat "$dir/plain" > "$out"
    rc=1
  fi
  rm -rf "$dir"
  return "$rc"
}

# ── Execute: templateOwned (overwrite) ─────────────────────────────────────
header "Applying updates..."
APPLYING=true

if [ "$CONFIG_CHANGED" = true ]; then
  cp "$WORK_CONFIG" "$PROJECT_CONFIG"
  merged "Written: .claude/project-config.json (migrated keys)"
fi

echo "$OWNED_STATUS" | while IFS="$(printf '\t')" read -r st f; do
  [ -z "$f" ] && continue
  [ "$st" != "TAKEN" ] || continue
  # A saved baseline is only true while the file is merged each time: once it follows the template again, drop it.
  [ "$st" = "KEEP" ] || rm -f "$TARGET_DIR/.claude/.baseline/$f" "$TARGET_DIR/.claude/.baseline/$f.unmerged"
  case "$st" in
    UNCHANGED) continue ;;
    LOCAL|UNKNOWN|KEEP|YIELD)
      mkdir -p "$BACKUP_DIR/$(dirname "$f")"
      cp "$TARGET_DIR/$f" "$BACKUP_DIR/$f"
      warn "Backed up: $f → ${BACKUP_DIR#$TARGET_DIR/}/$f"
      ;;
  esac
  if [ "$st" = "YIELD" ]; then
    rm -f "$TARGET_DIR/$f"
    overwrt "Removed: $f"
    continue
  fi
  if [ "$st" = "KEEP" ]; then
    edit_base="$(mktemp)"; keep_rc=2; base_known=false
    if local_edit_base "$f" "$edit_base"; then
      base_known=true
      keep_rc=0; merge_derived "$TARGET_DIR/$f" "$edit_base" "$TEMPLATE_DIR/$f" "$BACKUP_DIR/conflicts/$f" || keep_rc=$?
    fi
    mkdir -p "$TARGET_DIR/.claude/.baseline/$(dirname "$f")"
    if [ "$keep_rc" -eq 0 ]; then
      cp "$TEMPLATE_DIR/$f" "$TARGET_DIR/.claude/.baseline/$f"
      rm -f "$TARGET_DIR/.claude/.baseline/$f.unmerged"
      merged "Kept your edit and merged the update: $f"
    else
      # The base of this file is still the old one: save it, so the next update merges from the right text.
      if [ "$base_known" = true ]; then cp "$edit_base" "$TARGET_DIR/.claude/.baseline/$f"
      else : > "$TARGET_DIR/.claude/.baseline/$f.unmerged"; fi
      mkdir -p "$BACKUP_DIR/conflicts/$(dirname "$f")"
      [ -f "$BACKUP_DIR/conflicts/$f" ] || cp "$TARGET_DIR/$f" "$BACKUP_DIR/conflicts/$f"
      cp "$TEMPLATE_DIR/$f" "$BACKUP_DIR/conflicts/$f.baseline"
      if [ "$base_known" = true ] && [ "$keep_rc" -eq 2 ]; then warn "Not merged: $f — git merge-file could not run; your file is unchanged"
      elif [ "$keep_rc" -eq 1 ]; then warn "Merge conflicts in $f — not updated (see the end of this report)"
      else warn "Not merged: $f — the template text your edit started from is not known (see the end of this report)"; fi
    fi
    rm -f "$edit_base"
    continue
  fi
  mkdir -p "$TARGET_DIR/$(dirname "$f")"
  cp "$TEMPLATE_DIR/$f" "$TARGET_DIR/$f"
  if [ "$st" = "ADD" ]; then added "Added: $f"; else overwrt "Overwritten: $f"; fi
done

# ── Execute: files Forge removed (after the copy above, so a moved file's new copy is already in place) ─────────
echo "$REMOVED_STATUS" | while IFS='|' read -r st f to; do
  [ -z "$f" ] && continue
  if [ "$st" = "REMOVE_BACKUP" ]; then
    mkdir -p "$BACKUP_DIR/$(dirname "$f")"
    cp "$TARGET_DIR/$f" "$BACKUP_DIR/$f"
    warn "Backed up: $f → ${BACKUP_DIR#$TARGET_DIR/}/$f"
    if [ -n "$to" ]; then
      warn "  Forge moved it to $to; carry your edits over from the backup by hand"
    else
      warn "  Forge no longer ships it; your edits stay in the backup"
    fi
  fi
  rm -f "$TARGET_DIR/$f"
  overwrt "Removed: $f${to:+  (now $to)}"
done

if [ "$QP_CHANGED" = true ]; then
  mkdir -p "$BACKUP_DIR/.claude"
  cp "$QUALITY_PROFILE" "$BACKUP_DIR/.claude/quality-profile.json"
  cp "$WORK_QP" "$QUALITY_PROFILE"
  merged "Migrated moved command paths in: .claude/quality-profile.json (original in ${BACKUP_DIR#$TARGET_DIR/}/)"
fi

# ── Execute: Forge hook fragment → settings.json ───────────────────────────
# Remove every hook entry whose command contains the Forge prefix (a matcher
# group left empty goes too), then append the fragment's groups. Project
# entries, including non-command hooks in a shared group, are never touched.
merge_forge_hooks() {
  local frag="$1" settings="$2" prefix="$3" result
  result="$(jq -s --arg p "$prefix" '
    .[0] as $frag | .[1] as $set |
    def forge_hook: ((.command? // "") | type == "string" and contains($p));
    (($set.hooks // {})
      | with_entries(.value |= (map(.hooks |= map(select(forge_hook | not)))
                                | map(select((.hooks | length) > 0))))
      | with_entries(select(.value | length > 0))) as $clean |
    (reduce (($frag.hooks // {}) | to_entries[]) as $e ($clean;
      .[$e.key] = ((.[$e.key] // []) + $e.value))) as $merged |
    if ($merged | length) > 0 then $set | .hooks = $merged
    else $set | del(.hooks) end
  ' "$frag" "$settings")" || return 1
  echo "$result" > "$settings"
}

if [ -n "$HOOK_SRC" ] && [ -f "$TEMPLATE_DIR/$HOOK_SRC" ] && [ -f "$TARGET_DIR/$HOOK_TGT" ]; then
  if merge_forge_hooks "$TEMPLATE_DIR/$HOOK_SRC" "$TARGET_DIR/$HOOK_TGT" "$HOOK_PREFIX"; then
    merged "Merged Forge hooks into: $HOOK_TGT"
  else
    warn "Could not merge Forge hooks into $HOOK_TGT (invalid JSON?) — file unchanged"
  fi
fi

# ── Execute: attribution off → settings.json ───────────────────────────────
# The value /frg:setup-wizard writes on a "No" answer; see attribution_action.
case "$(attribution_action)" in
  add)
    if attr_result="$(jq '. + {attribution: {commit: "", pr: "", sessionUrl: false}}' "$ATTR_SETTINGS")"; then
      echo "$attr_result" > "$ATTR_SETTINGS"
      merged "Merged: attribution off in .claude/settings.json (CLAUDE.md forbids AI attribution)"
    else
      warn "Could not add attribution to .claude/settings.json (invalid JSON?) — file unchanged"
    fi
    ;;
  invalid)
    warn "Could not add attribution to .claude/settings.json (invalid JSON?) — file unchanged"
    ;;
esac

# ── Execute: Forge's rules out of CLAUDE.md ────────────────────────────────
# After .claude/rules/forge.md is in place, before the merge below: the parts leave the baseline too, so a part the
# project changed counts as the project's own text and cannot stop the merge.
rules_rc=0
RULES_MOVED="$(python3 "$TEMPLATE_DIR/tools/move_forge_rules.py" "$TEMPLATE_DIR" "$TARGET_DIR" --backup "$BACKUP_DIR" 2>&1)" || rules_rc=$?
if [ "$rules_rc" -ne 0 ]; then
  warn "CLAUDE.md: Forge's rules were not moved out: $(printf '%s\n' "$RULES_MOVED" | tail -1)"
elif grep -q '^MOVED|' <<< "$RULES_MOVED"; then
  merged "Moved to .claude/rules/forge.md: $(grep -c '^MOVED|' <<< "$RULES_MOVED") part(s) of CLAUDE.md (original in ${BACKUP_DIR#$TARGET_DIR/}/)"
fi

# ── Execute: templateDerived (update generated files from templates) ───────
# Three-way merge for template-derived files:
# - Generates a substituted "new" template
# - If baseline exists: applies only the template diff (baseline→new) to the current file,
#   preserving all project customizations (wizard-added items, manual edits)
# - If no baseline: saves baseline for future merges, leaves current file unchanged
# - Validates no unresolved {{PLACEHOLDER}} remain before writing
echo "$DERIVED_UPDATE" | while IFS= read -r line; do
  [ -z "$line" ] && continue
  src="$(echo "$line" | cut -f1)"
  tgt="$(echo "$line" | cut -f2)"
  mkdir -p "$TARGET_DIR/$(dirname "$tgt")"

  # Generate substituted template ("new" version)
  new_agent="$(mktemp)"
  cp "$TEMPLATE_DIR/$src" "$new_agent"
  if [ "$HAS_CONFIG" = true ]; then
    substitute_placeholders "$new_agent" "$WORK_CONFIG"
  fi

  # Validate substitution succeeded
  if grep -q '{{[A-Z_]*}}' "$new_agent"; then
    warn "Skipped $tgt — unresolved placeholders (check project-config.json)"
    rm -f "$new_agent"
    continue
  fi

  # Three-way merge with baseline
  # Baselines stored alongside the target: .claude/agents/.baseline/ for agents,
  # .claude/.baseline/ for top-level files like CLAUDE.md
  tgt_dirname="$(dirname "$tgt")"
  if [ "$tgt_dirname" = "." ]; then
    baseline_dir="$TARGET_DIR/.claude/.baseline"
  else
    baseline_dir="$TARGET_DIR/$tgt_dirname/.baseline"
  fi
  mkdir -p "$baseline_dir"
  baseline_name="$(basename "$tgt")"
  baseline="$baseline_dir/$baseline_name"

  if [ -f "$baseline" ]; then
    # Baseline exists → three-way merge
    tmp_current="$(mktemp)"
    cp "$TARGET_DIR/$tgt" "$tmp_current"
    merge_rc=0; merge_derived "$tmp_current" "$baseline" "$new_agent" "$BACKUP_DIR/conflicts/$tgt" || merge_rc=$?
    if [ "$merge_rc" -eq 0 ]; then
      mv "$tmp_current" "$TARGET_DIR/$tgt"
      merged "Three-way merged: $tgt"
      # Update baseline to new template version (only on successful merge)
      cp "$new_agent" "$baseline"
    elif [ "$merge_rc" -eq 2 ]; then
      rm -f "$tmp_current"
      warn "Not merged: $tgt — git merge-file could not run; the file and its baseline are unchanged"
    else
      # Conflicts — keep current agent AND baseline unchanged so next update retries the merge
      rm -f "$tmp_current"
      cp "$new_agent" "$BACKUP_DIR/conflicts/$tgt.baseline"
      warn "Merge conflicts in $tgt — not updated (see the end of this report)"
    fi
  else
    # No baseline → save it, leave agent unchanged
    cp "$new_agent" "$baseline"
    info "Baseline saved for $tgt (agent unchanged — future updates will three-way merge)"
  fi

  rm -f "$new_agent"
done

# ── Execute: mergeFiles ────────────────────────────────────────────────────

# Merge JSON files using union_keys strategy:
# For each top-level key specified by mergeKey, add keys from template that
# are missing in project. Project's existing keys are never touched.
merge_json_union_keys() {
  local template_file="$1"
  local target_file="$2"
  local merge_key="$3"

  # Merge: template * target, with target taking precedence.
  # jq's * (multiply/merge) recursively merges objects. By putting template
  # first and project second, project values win on conflicts.
  local result
  result="$(jq -s --arg key "$merge_key" '
    .[0] as $template | .[1] as $project |
    $project | .[$key] = ($template[$key] * ($project[$key] // {}))
  ' "$template_file" "$target_file" 2>/dev/null)" || return 1

  printf '%s\n' "$result" > "$target_file"
}

# Merge files using union_lines strategy:
# Add lines from template that are not already present in target.
# A target that does not end in a newline gets one first, or its last line and the first added line would join.
merge_union_lines() {
  local template_file="$1"
  local target_file="$2"

  while IFS= read -r line || [ -n "$line" ]; do
    [ -z "$line" ] && continue
    if ! grep -qxF -- "$line" "$target_file" 2>/dev/null; then
      if [ -s "$target_file" ] && [ -n "$(tail -c 1 "$target_file")" ]; then
        printf '\n' >> "$target_file"
      fi
      printf '%s\n' "$line" >> "$target_file"
    fi
  done < "$template_file"
}

echo "$MERGE_ACTUAL" | while IFS= read -r f; do
  [ -z "$f" ] && continue
  strategy="$(jq -r --arg f "$f" '.mergeFiles.files[$f].strategy' "$MANIFEST")"

  case "$strategy" in
    union_keys)
      merge_key="$(jq -r --arg f "$f" '.mergeFiles.files[$f].mergeKey' "$MANIFEST")"
      if merge_json_union_keys "$TEMPLATE_DIR/$f" "$TARGET_DIR/$f" "$merge_key"; then
        merged "Merged (union_keys on $merge_key): $f"
      else
        warn "Could not merge $f (invalid JSON?) — file unchanged; add the template's $merge_key by hand"
      fi
      ;;
    union_lines)
      merge_union_lines "$TEMPLATE_DIR/$f" "$TARGET_DIR/$f"
      merged "Merged (union_lines): $f"
      ;;
    *)
      warn "Unknown merge strategy '$strategy' for $f — skipping"
      ;;
  esac
done

# Merge files that don't exist in target — just copy
echo "$MERGE_ADD" | while IFS= read -r f; do
  [ -z "$f" ] && continue
  mkdir -p "$TARGET_DIR/$(dirname "$f")"
  cp "$TEMPLATE_DIR/$f" "$TARGET_DIR/$f"
  added "Added: $f"
done

# ── Execute: copyIfMissing ─────────────────────────────────────────────────
echo "$COPY_IF_MISSING_ACTUAL" | while IFS= read -r f; do
  [ -z "$f" ] && continue
  mkdir -p "$TARGET_DIR/$(dirname "$f")"
  cp "$TEMPLATE_DIR/$f" "$TARGET_DIR/$f"
  added "Added (was missing): $f"
done

# ── Write version marker ──────────────────────────────────────────────────
echo "$TEMPLATE_VERSION" > "$TARGET_VERSION_FILE"
added "Version marker updated: $TEMPLATE_VERSION"

# ── Report ─────────────────────────────────────────────────────────────────
# ── Execute: checklists ────────────────────────────────────────────────────
# Project-owned: only an item the project never changed follows the template (tools/merge_checklists.py).
checklist_rc=0
CHECKLIST_CHANGES="$(python3 "$TEMPLATE_DIR/tools/merge_checklists.py" "$TEMPLATE_DIR" "$TARGET_DIR" --backup "$BACKUP_DIR" 2>&1)" || checklist_rc=$?
if [ "$checklist_rc" -ne 0 ]; then
  warn "Checklists: not all were updated (their items are unchanged):"
  printf '%s\n' "$CHECKLIST_CHANGES" | tail -6 | sed 's/^/    /'
elif [ -n "$CHECKLIST_CHANGES" ]; then
  while IFS= read -r line; do case "$line" in "NOTE|"*) ;; *) merged "Checklist $line" ;; esac; done <<< "$CHECKLIST_CHANGES"
fi

APPLYING=false
header "Update complete"
info "Updated from ${BOLD}$TARGET_VERSION${NC} → ${BOLD}$TEMPLATE_VERSION${NC}"
info "Run 'git diff' in your project to review all changes."
if grep -E '^(ADD|UPDATE|LOCAL|UNKNOWN|KEEP|YIELD)' <<< "$OWNED_STATUS" | grep -qF ".claude/agents/"; then
  warn "Forge's own agents changed. An open session that does not find one uses general-purpose in its place: restart it."
fi
rules_note=""   # what is left to the user is asked for once, at the very end
checklist_note="$(sed -n 's/^NOTE|//p' <<< "$CHECKLIST_CHANGES")"
if [ "$NAME_MOVES" != "{}" ]; then
  header "Renamed commands"
  jq -r 'to_entries[] | "  /\(.key) → /\(.value)"' <<< "$NAME_MOVES"
  info "Not renamed by update: checklists copied earlier (.claude/checklists/), a CLAUDE.md whose merge stopped on a conflict, and your own notes."
fi

if [ "$rules_rc" -ne 0 ]; then
  header "CLAUDE.md may still hold Forge's old rules"
  info "They are now in .claude/rules/forge.md. Fix the error above and run the same command again."
elif grep -q '^NOTE|' <<< "$RULES_MOVED"; then
  header "Left to you: parts of CLAUDE.md that were not in Forge's own words"
  info "Forge's rules moved from CLAUDE.md to .claude/rules/forge.md."
  while IFS='|' read -r st part; do
    case "$st" in
      KEPT)    echo "  $part: still in CLAUDE.md, with your changes. It may contradict forge.md." ;;
      MISSING) echo "  $part: not in your CLAUDE.md any more. If you deleted it on purpose: forge.md has it again." ;;
      NOTE)    rules_note="$part" ;;
    esac
  done <<< "$RULES_MOVED"
fi
if [ -n "$checklist_note" ]; then
  header "Left to you: checklist items of Forge that resemble yours"
  info "They were not added; both texts are in $checklist_note."
fi
if grep -q "^ADD.*\.claude/rules/forge\.md$" <<< "$OWNED_STATUS" && git -C "$TARGET_DIR" check-ignore -q .claude/rules/forge.md 2>/dev/null; then
  warn "Git ignores .claude/rules/forge.md in this project: a teammate's clone and a new worktree have no Forge rules. Change the ignore line that covers it, and commit the file."
fi

CONFLICTS_DIR="$BACKUP_DIR/conflicts"
if [ -d "$CONFLICTS_DIR" ]; then
  header "Not updated: your edits and the template changed the same lines"
  (cd "$CONFLICTS_DIR" && find . -type f ! -name '*.baseline' | sed 's#^\./#  #' | sort)
  info "These files work as before, without this release's changes."
fi

# Check for major version bump and suggest migration guide
if [ "$TARGET_VERSION" != "(unknown)" ]; then
  OLD_MAJOR="${TARGET_VERSION%%.*}"
  NEW_MAJOR="${TEMPLATE_VERSION%%.*}"
  if [ "$NEW_MAJOR" -gt "$OLD_MAJOR" ] 2>/dev/null; then
    warn "This is a major version upgrade. Check CHANGELOG.md for breaking changes."
  fi
fi

# One message for everything left to the user. Conflicts first: resolving one writes the whole file.
STEPS=()
[ ! -d "$CONFLICTS_DIR" ] || STEPS+=("Resolve the files in ${CONFLICTS_DIR#$TARGET_DIR/}/: in each marked place keep our text (the 'project'
  side) and take the template's change where they do not contradict; ask me where they do. Check that no line with
  <<<<<<<, ======= or >>>>>>> is left, write the result to the same path in the project, then copy <file>.baseline
  (the new template text) over that file's baseline in .claude/agents/.baseline/ (CLAUDE.md: .claude/.baseline/;
  a file listed in $LOCAL_EDITS_REL: .claude/.baseline/<its path>).")
[ -z "$rules_note" ] || STEPS+=("Follow $rules_note")
[ -z "$checklist_note" ] || STEPS+=("Follow $checklist_note")
if [ "${#STEPS[@]}" -gt 0 ]; then
  header "To finish, open the project in Claude Code and say:"
  if [ "${#STEPS[@]}" -eq 1 ]; then
    echo "  ${STEPS[0]}"
  else
    echo "  Finish the Forge update, one step after the other:"
    n=0
    for step in "${STEPS[@]}"; do n=$((n + 1)); echo "  $n. $step"; done
  fi
fi
