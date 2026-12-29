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
OLD_CLAUDE="$(bash "$TEMPLATE_DIR/tools/claude-version.sh")"
[ -z "$OLD_CLAUDE" ] || warn "$OLD_CLAUDE"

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

if [ -f "$TEMPLATE_DIR/CHANGELOG.md" ] && [ "$TARGET_VERSION" != "(unknown)" ] && version_lt "$TARGET_VERSION" "$TEMPLATE_VERSION"; then
  info "What changed since $TARGET_VERSION: $TEMPLATE_DIR/CHANGELOG.md"
  [ "${TARGET_VERSION%%.*}" = "${TEMPLATE_VERSION%%.*}" ] || warn "This is a major version upgrade: read its breaking changes first."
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
# What this script cannot settle, one JSON record per line; tools/finish_update.py makes one file with one question of it.
# While files change the records are in the project ($OPEN_FILE), so that a stop loses none: the next run goes on with them.
PLAN_LEFT="$(mktemp)"; LEFT="$PLAN_LEFT"
OPEN_FILE="$TARGET_DIR/.claude/.update-backup/open.jsonl"
PREVIEW="$(mktemp -d)"
left() { local kind="$1"; shift; jq -nc --arg kind "$kind" '$ARGS.named' "$@" >> "$LEFT"; }
APPLYING=false
finish() {
  rm -f "$WORK_CONFIG" "$WORK_QP" "$PLAN_LEFT"
  [ ! -d "$PREVIEW" ] || rm -rf "$PREVIEW"
  [ "$APPLYING" = false ] || err "The update stopped before it finished, and the project's version marker still says $TARGET_VERSION. Fix the error above and run the same command again: it is safe to repeat."
}
trap finish EXIT
# A file that this run does not bring up to date: said here, and again in the list at the end.
undone() { warn "Not updated: $1: $2"; left undone --arg file "$1" --arg text "$2"; }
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
  # A change to the whole repository may have reached the saved text too: take the text Forge shipped that is nearest.
  if [ -f "$saved" ]; then python3 "$TEMPLATE_DIR/tools/merge_derived.py" --nearest "$TEMPLATE_DIR" "$1" "$saved" > "$2"; return; fi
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
# One line per file only in a dry run; the update itself is asked about with the numbers.
each() { [ "$DRY_RUN" != true ] || "$@"; }
count_of() { grep -cE "$1" <<< "$2" || true; }
if [ "$DRY_RUN" != true ]; then
  info "Forge's own files: $(count_of '^ADD' "$OWNED_STATUS") new, $(count_of '^(UPDATE|LOCAL|UNKNOWN|KEEP)' "$OWNED_STATUS") changed, $(count_of '^REMOVE' "$REMOVED_STATUS") removed"
  info "Files made from Forge's templates: $(count_of . "$DERIVED_UPDATE"); each takes the update around your own text"
  info "Every file by name: the same command with --dry-run"
fi

# templateOwned
echo "$OWNED_STATUS" | while IFS="$(printf '\t')" read -r st f; do
  [ -z "$f" ] && continue
  case "$st" in
    ADD)       each added   "ADD (template)  $f" ;;
    UPDATE)    each overwrt "OVERWRITE  $f" ;;
    LOCAL)     warn    "OVERWRITE (local edit → backup; list it in $LOCAL_EDITS_REL to keep it)  $f" ;;
    TAKEN)     warn    "NOT INSTALLED  $f: the project has its own agent of that name (.claude/agents/$(own_agent "$f")). It stays, and Forge's commands use a general-purpose agent instead. Rename yours to get Forge's." ;;
    YIELD)     warn    "REMOVE (→ backup)  $f: the project has its own agent of that name (.claude/agents/$(own_agent "$f")), and Forge's commands use a general-purpose agent instead. Rename yours to get Forge's." ;;
    KEEP)      each merged  "KEEP (recorded local edit, three-way merge)  $f" ;;
    UNKNOWN)   each warn    "OVERWRITE (no checksum record, differs → backup)  $f" ;;
  esac
done
UNCHANGED_COUNT="$(echo "$OWNED_STATUS" | grep -c '^UNCHANGED' || true)"
[ "$UNCHANGED_COUNT" -eq 0 ] || each skipped "UNCHANGED  $UNCHANGED_COUNT template-owned file(s)"
# Files Forge removed
echo "$REMOVED_STATUS" | while IFS='|' read -r st f to; do
  [ -z "$f" ] && continue
  case "$st" in
    REMOVE)        each overwrt "REMOVE  $f${to:+  (now $to)}" ;;
    REMOVE_BACKUP) warn    "REMOVE (local edit → backup)  $f${to:+  (now $to)}" ;;
  esac
done
if [ "$QP_CHANGED" = true ]; then
  each merged "MIGRATE (moved command paths)  .claude/quality-profile.json"
fi
info "Every file is copied to ${BACKUP_DIR#$TARGET_DIR/}/ before it changes"

# Forge hooks
if [ -n "$HOOK_SRC" ] && [ -f "$TEMPLATE_DIR/$HOOK_SRC" ]; then
  if [ -f "$TARGET_DIR/$HOOK_TGT" ]; then
    each merged "MERGE (forge hooks)  $HOOK_TGT"
  else
    skipped "SKIP (forge hooks)  $HOOK_TGT does not exist yet — /frg:setup-wizard merges them"
  fi
fi

# Attribution
if [ "$(attribution_action)" = add ]; then
  each merged "MERGE (attribution)  .claude/settings.json"
fi

# Merge
echo "$MERGE_ACTUAL" | while IFS= read -r f; do
  [ -z "$f" ] && continue
  strategy="$(jq -r --arg f "$f" '.mergeFiles.files[$f].strategy' "$MANIFEST")"
  each merged "MERGE ($strategy)  $f"
done
# A server of Forge's that the project starts in its own way: it stays, so no update raises its version.
if [ -f "$TARGET_DIR/.mcp.json" ]; then
  jq -r --slurpfile now "$TEMPLATE_DIR/.mcp.json" --slurpfile m "$MANIFEST" '
      ($m[0].mergeFiles.files[".mcp.json"].replaces // {}) as $old | (.mcpServers // {}) | to_entries[] | .key as $name | .value as $value
      | $now[0].mcpServers[$name] | select(. != null and . != $value and (any($old[$name][]?; . == $value) | not))
      | "\($name)\t\(.command) \(.args | join(" "))"' "$TARGET_DIR/.mcp.json" 2>/dev/null \
    | while IFS="$(printf '\t')" read -r server start; do
        warn "MCP SERVER  .mcp.json has its own entry \`$server\`, which stays; Forge's now starts: $start"
      done || true
fi

# Merge files that don't exist in target yet — just copy
echo "$MERGE_ADD" | while IFS= read -r f; do
  [ -z "$f" ] && continue
  each added "ADD (new)  $f"
done

# Copy if missing
echo "$COPY_IF_MISSING_ACTUAL" | while IFS= read -r f; do
  [ -z "$f" ] && continue
  each added "ADD (missing)  $f"
done

# Skipped (projectOwned) — just list a summary
PROJECT_OWNED_FILES="$(echo "$PROJECT_OWNED_PATTERNS" | expand_patterns "$TARGET_DIR" 2>/dev/null || true)"
SKIP_COUNT="$(echo "$PROJECT_OWNED_FILES" | grep -c . || true)"
each skipped "SKIP  $SKIP_COUNT project-owned file(s)"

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
advise() { warn "$1"; left setting --arg text "$1"; }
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
          advise "DUPLICATE  settings.json runs $hook_path; Forge ships .claude/hooks/forge/$base and registers it too — remove the local hook entry (move its settings into env) unless it does something else$(missed_tools "$base" "$matcher")"
        fi
      done || true  # no local hook paths: grep finds nothing, which must not end the update (set -e, pipefail)
fi
# The per-edit type check older wizards wrote (until 1.72.6): an async hook's plain output is never shown to Claude
if [ -f "$TARGET_DIR/.claude/settings.json" ]; then
  while IFS= read -r idle_hook; do
    [ -n "$idle_hook" ] || continue
    advise "IDLE HOOK  settings.json runs this in the background after every edit, and Claude never sees its output: ${idle_hook:0:100} — if it only checks, remove that PostToolUse entry; the commands run the check themselves"
  done < <(jq -r '(.hooks.PostToolUse // [])[]? | select((.matcher // "") | test("^$|^[*]$|Edit|Write")) | .hooks[]? | select(.async == true and .asyncRewake != true)
      | .command? // empty | select(test("\\btsc\\b|lint|\\bmypy\\b|py_compile|go vet|dart analyze|\\bmvn\\b|check(?!out)"; "i")) | select(test("--fix|--write") | not) | gsub("\\s+"; " ")' \
      "$TARGET_DIR/.claude/settings.json" 2>/dev/null || true)
fi
# The context limit: named only, never changed. A large window comes from the setup wizard's 1M answer (until 1.81.2).
has_window=false own_limits="" large_window=false
for settings in settings.json settings.local.json; do
  [ -f "$TARGET_DIR/.claude/$settings" ] || continue
  # A smaller one Claude Code does not take: as if there were none.
  if jq -e '.autoCompactWindow | type == "number" and . >= 100000' "$TARGET_DIR/.claude/$settings" >/dev/null 2>&1; then has_window=true; fi
  own_limits="$own_limits $(jq -r '(.env // {}) | keys[] | select(startswith("FORGE_CONTEXT_"))' "$TARGET_DIR/.claude/$settings" 2>/dev/null || true)"
  large="$(jq -r '(.env // {}) as $env | ($env.FORGE_CONTEXT_WINDOW // "" | tostring) as $value
      | ($value | ascii_downcase | gsub("[_, ]"; "") | capture("^(?<n>[0-9]+)(?<u>[km]?)$")
         | (.n | tonumber) * ({"": 1, "k": 1000, "m": 1000000}[.u // ""])) as $tokens
      | select($tokens > 250000)
      | "\($value): take \([$env | keys[] | select(startswith("FORGE_CONTEXT_"))] | join(" and "))"' \
      "$TARGET_DIR/.claude/$settings" 2>/dev/null || true)"
  if [ -n "$large" ]; then
    large_window=true
    advise "CONTEXT LIMIT  .claude/$settings sets FORGE_CONTEXT_WINDOW to $large out of \"env\" to get Forge's limit (about 250k tokens), and set \"autoCompactWindow\": 285000. Earlier setup wizards wrote it for a 1M session; keep it only if you want the larger one"
  fi
done
own_limits="$(tr -s '[:space:]' '\n' <<< "$own_limits" | sort -u | sed '/^$/d' | paste -sd ' ' - | sed 's/ / and /g')"
# A large window is named above, with the same key to set.
if [ "$has_window" = false ] && [ "$large_window" = false ] && jq -e 'type == "object"' "$TARGET_DIR/.claude/settings.json" >/dev/null 2>&1; then
  window_hint="SUGGESTION  add \"autoCompactWindow\": 285000 to .claude/settings.json: long work then goes on without a stop, and Claude Code compacts the session by itself near 250k tokens. It holds for this project only. "
  hint_since=1.86.0
  if [ -z "$own_limits" ]; then
    window_hint="${window_hint}Without the key Forge still stops a session at 212k tokens and asks you to compact, and a light task (/frg:light), which is never stopped, can grow far beyond that"
  else
    window_hint="${window_hint}The project sets $own_limits, which a light task (/frg:light) does not stop at: without the key its session can grow far beyond that. With the key no other session is stopped there either; Claude is then told to write its state down. To keep that stop, leave the key out"
    hint_since=1.88.0
  fi
  if version_lt "$TARGET_VERSION" "$hint_since"; then advise "$window_hint"; else info "$window_hint"; fi
fi
# A stop of the project's own that the window beside it takes away since 1.86.0: said once.
if version_lt "$TARGET_VERSION" 1.86.0 && { cat "$TARGET_DIR/.claude/settings.json" "$TARGET_DIR/.claude/settings.local.json" 2>/dev/null || true; } \
    | jq -se 'any(.[]; .autoCompactWindow | type == "number" and . >= 100000) and any(.[]; .env // {} | has("FORGE_CONTEXT_STOP") or has("FORGE_CONTEXT_WARN"))' >/dev/null 2>&1; then
  advise "CONTEXT LIMIT  the project sets \"autoCompactWindow\" and a FORGE_CONTEXT_STOP or FORGE_CONTEXT_WARN. Since 1.86.0 a session with that window is no longer stopped: the stop value only says from where on Claude is told to write its state down. To keep the stop, take \"autoCompactWindow\" out"
fi
# Ratchets that cannot say where they count: since 1.88.0 growth is held against the lines a task added. Said once.
if version_lt "$TARGET_VERSION" 1.88.0; then
  unplaced="$(jq -r '[(.ratchets // [])[] | select(.locationsCommand == null) | .name] | join(", ")' "$TARGET_DIR/.claude/quality-profile.json" 2>/dev/null || true)"
  [ -z "$unplaced" ] || advise "RATCHETS  .claude/quality-profile.json has no \"locationsCommand\" for: $unplaced. Since 1.88.0 a count above its baseline is held against a task only when a counted place lies on a line it added; without the command nobody can tell, and it is a warning to look. Give each a command that prints one <file>:<line> per counted place, for example the tool of its countCommand with its list as output"
fi
# The permission rules new projects get since 1.85.0: offered once, never written. A project keeps its servers and its rules.
if version_lt "$TARGET_VERSION" 1.85.0 && jq -e 'type == "object"' "$TARGET_DIR/.claude/settings.json" >/dev/null 2>&1; then
  offer="$(jq -rn --slurpfile new "$TEMPLATE_DIR/.claude/templates/settings.template.json" --slurpfile old "$TARGET_DIR/.claude/settings.json" \
      --slurpfile mine <(cat "$TARGET_DIR/.claude/settings.local.json" 2>/dev/null || echo '{}') \
      --slurpfile ours "$TEMPLATE_DIR/.mcp.json" --slurpfile theirs <(cat "$TARGET_DIR/.mcp.json" 2>/dev/null || echo '{}') '
    def rules($kinds): [($old[0], ($mine[0] // {})).permissions // {} | .[$kinds[]] // [] | .[]];
    [ (if $old[0].enableAllProjectMcpServers == true then "replace \"enableAllProjectMcpServers\": true by \"enabledMcpjsonServers\": "
         + ([$ours[0], $theirs[0]] | map(.mcpServers // {} | keys) | add | unique | tojson)
         + ", all servers of .mcp.json, so that one added later is asked about" else empty end),
      (if any(rules(["deny", "ask"])[]; contains(".env")) then empty else "add to \"permissions\" \"deny\": " + ($new[0].permissions.deny | tojson)
         + ", so that Claude does not read .env and .env.* files" end),
      (if any(rules(["deny", "ask"])[]; contains("git push")) then empty else "add to \"permissions\" \"ask\": " + ($new[0].permissions.ask | tojson)
         + ", so that a force push asks you" end) ] | join("; ")' 2>/dev/null || true)"
  [ -z "$offer" ] || advise "NEW DEFAULTS  .claude/settings.json stays as it is. What new projects get, for you to take or leave, each by itself: $offer"
fi
# AGENTS.md files that Claude Code does not read, because the project has a CLAUDE.md: named, never written into CLAUDE.md
unread="$(python3 -B "$TEMPLATE_DIR/scripts/forge/agents-md.py" --root "$TARGET_DIR" 2>/dev/null | grep -E '^[^ ].* -> ' || true)"
if [ -n "$unread" ]; then
  while IFS= read -r line; do
    [ -z "$line" ] || advise "AGENTS.md  Claude Code does not read ${line%% -> *}, because the project has a CLAUDE.md (Claude Code's default). Add to CLAUDE.md, on a line of its own: ${line##*CLAUDE.md: }"
  done <<< "$(grep -F ' -> CLAUDE.md: ' <<< "$unread" || true)"
  below="$(grep -cF ' -> new file ' <<< "$unread" || true)"
  [ "$below" -eq 0 ] || advise "AGENTS.md  Claude Code does not read $below such file(s) in folders either: 'python3 scripts/forge/agents-md.py' names each one with the small file that loads it (this too is Claude Code's default)"
  advise "AGENTS.md  Where one of these files contradicts CLAUDE.md or .claude/rules/forge.md, Claude may follow either: the user decides which holds"
fi
if [ -d "$TARGET_DIR/scripts" ] && [ -d "$TEMPLATE_DIR/scripts/forge" ]; then
  for local_script in "$TARGET_DIR"/scripts/*; do
    [ -f "$local_script" ] || continue
    base="$(basename "$local_script")"
    if [ -f "$TEMPLATE_DIR/scripts/forge/$base" ]; then
      advise "DUPLICATE  scripts/$base next to Forge's scripts/forge/$base — remove the local copy (point its callers at scripts/forge/) unless it does something else"
    fi
  done
fi

# Meta files
each added "WRITE  .claude/template-version → $TEMPLATE_VERSION"
if [ "$CONFIG_CHANGED" = true ]; then
  each merged "WRITE  .claude/project-config.json (migrated keys, see above)"
fi

echo ""

# Forge's rules out of CLAUDE.md, then the template's changes into CLAUDE.md and the agents, around the project's own
# text. $1: the project, or a copy of these files for the dry run; $2: where to save a file before it changes. A file that
# cannot be merged stays as it is and is named, among them one with an unresolved {{PLACEHOLDER}}.
merge_templates() {
  local root="$1" backup="$2" said src tgt new baseline
  new="$(mktemp)"
  while IFS="$(printf '\t')" read -r src tgt _; do
    [ -n "$src" ] || continue
    cp "$TEMPLATE_DIR/$src" "$new"
    [ "$HAS_CONFIG" != true ] || substitute_placeholders "$new" "$WORK_CONFIG"
    if grep -q '{{[A-Z_]*}}' "$new"; then
      undone "$tgt" "unresolved placeholders, check .claude/project-config.json"
      continue
    fi
    case "$tgt" in */*) baseline="$(dirname "$tgt")/.baseline/$(basename "$tgt")" ;; *) baseline=".claude/.baseline/$tgt" ;; esac
    if ! said="$(python3 "$TEMPLATE_DIR/tools/merge_derived.py" "$TEMPLATE_DIR" "$root" "$src" "$tgt" --config "$WORK_CONFIG" \
        --baseline "$root/$baseline" --new "$new" --choices "$LEFT" --backup "$backup" 2>&1)"; then
      undone "$tgt" "$(tail -1 <<< "$said")"
      continue
    fi
    if grep -q '^CHANGED|' <<< "$said"; then
      each merged "MERGE (the template's changes, around your text)  $tgt"
      case "$tgt" in .claude/agents/*) left sessions ;; esac
    fi
    if grep -q '^OLDER|' <<< "$said"; then
      warn "$tgt still held an older text of Forge than its saved starting text said; the present one replaces it"
    fi
    if grep -q '^VALUE|' <<< "$said"; then
      warn "$tgt follows .claude/project-config.json, which gives another value than these lines had:"
      sed -n 's/^VALUE|/    /p' <<< "$said" | cut -c1-160
    fi
    each sed -nE -e 's/^MOVED\|/   MOVE (now in .claude\/rules\/forge.md)  CLAUDE.md: /p' -e 's/^KEPT\|/   MOVE (your own lines stay)  CLAUDE.md: /p' \
      -e 's/^BACK\|/   BACK (you had deleted a rule, .claude\/rules\/forge.md has it)  CLAUDE.md: /p' <<< "$said"
  done <<< "$DERIVED_UPDATE"
  rm -f "$new"
}

# The items that change and the ones that differ on purpose; what was not compared goes into the list at the end.
merge_checklists() { python3 "$TEMPLATE_DIR/tools/merge_checklists.py" "$TEMPLATE_DIR" "$TARGET_DIR" --choices "$LEFT" "$@" 2>&1 | sed 's/^/    CHECKLIST  /'; }

if [ "$DRY_RUN" = true ]; then
  # The same merge as in the update, on a copy.
  mkdir -p "$PREVIEW/.claude/rules" "$PREVIEW/.claude/agents"
  cp "$TEMPLATE_DIR/.claude/rules/forge.md" "$PREVIEW/.claude/rules/"
  for f in CLAUDE.md .claude/.baseline .claude/agents/.baseline $(cut -f2 <<< "$DERIVED_UPDATE"); do
    [ ! -e "$TARGET_DIR/$f" ] || cp -R "$TARGET_DIR/$f" "$PREVIEW/$(dirname "$f")/"
  done
  merge_templates "$PREVIEW" "$PREVIEW/backup"
  merge_checklists --dry-run || true
  jq -rs 'map(select(.kind == "line" or .kind == "value" or .kind == "rule" or .kind == "item")) | group_by(.file)[]
    | "\(length) text(s) of yours stay where Forge has another, and you will be asked: \(.[0].file)"' "$LEFT" | while IFS= read -r line; do info "$line"; done
  info "Dry run complete — no files were modified."
  exit 0
fi

# ── Confirmation ───────────────────────────────────────────────────────────
if [ "$FORCE" != true ]; then
  printf "Apply these changes? [y/N] "
  read -r confirm
  case "$confirm" in [Yy]*) ;; *) info "Aborted."; exit 0 ;; esac
fi

# Merge the template's change into a file of `.claude/forge-local-edits`. A plain three-way merge first. When it conflicts, once more with
# the notes a project appended after the template's last line set aside and put back after it: git merge-file reports
# a conflict when the template changes the line they follow.
# Usage: merge_kept <current> <baseline> <new> <conflict-file>
#   0: <current> holds the merged file.  1: a conflict; <conflict-file> holds the attempt with both sides marked.
#   2: the merge could not run. <current> is unchanged unless the result is 0.
merge_kept() {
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
mkdir -p "$(dirname "$OPEN_FILE")"
RESUMED=false
if [ -f "$OPEN_FILE" ]; then
  RESUMED=true
  info "Going on with an update that stopped before it finished"
  # Each line by itself: a kill may have cut the last one. What was not done is found again.
  jq -cR '{line: ["file", "yours", "forges"], value: ["file", "yours", "forges"], rule: ["file", "yours", "forges"], back: ["forges"],
      item: ["file", "key", "at", "new_id", "yours", "forges"], replaced: ["file", "at"], conflict: ["file", "at"], unmerged: ["file", "at"],
      hook: ["file", "text"], setting: ["text"], map: ["text"], name: ["old", "new"], path: ["old", "new"], moved: ["name"], sessions: [], older: ["file", "at"],
      undone: []} as $needs | fromjson? | select(type == "object") | . as $one | $needs[.kind | strings]
    | select(. != null and all(.[]; $one[.] | type == "string")) | $one' "$OPEN_FILE" > "$PREVIEW/open"
  if [ "$(grep -c . "$PREVIEW/open")" != "$(grep -c . "$OPEN_FILE")" ]; then
    cp "$OPEN_FILE" "${OPEN_FILE%.jsonl}-damaged.jsonl"
    warn "A part of what the stopped update had noted cannot be read. The whole is set aside as .claude/.update-backup/open-damaged.jsonl, and the readable rest is used"
  fi
  jq -c 'select(.kind != "undone")' "$PREVIEW/open" > "$OPEN_FILE"
fi
cat "$PLAN_LEFT" >> "$OPEN_FILE"
LEFT="$OPEN_FILE"

backup() {   # $1 a path in the project, saved once as it was before this run
  [ -f "$TARGET_DIR/$1" ] && [ ! -e "$BACKUP_DIR/$1" ] || return 0
  mkdir -p "$BACKUP_DIR/$(dirname "$1")"
  cp -p "$TARGET_DIR/$1" "$BACKUP_DIR/$1"
}
put() {   # $1 a path in the project, $2 the file with its new text
  if [ -f "$TARGET_DIR/$1" ] && cmp -s "$2" "$TARGET_DIR/$1"; then return 0; fi
  backup "$1"
  mkdir -p "$TARGET_DIR/$(dirname "$1")"
  cp "$2" "$TARGET_DIR/$1"
}
RESULT="$PREVIEW/result"   # the new text of a file that is put together here

# What the enforcement map check says before the update: only what is new afterwards is the update's doing.
if [ "$RESUMED" = false ] && [ -f "$TARGET_DIR/scripts/forge/check-enforcement-map.py" ]; then
  (cd "$TARGET_DIR" && python3 -B scripts/forge/check-enforcement-map.py 2>&1 || true) | while IFS= read -r line; do
    left map --arg text "$line"
  done
fi
# Forge's hook entries in settings.json are replaced below: name those that the project had changed.
if [ -n "$HOOK_SRC" ] && [ -f "$TARGET_DIR/$HOOK_SRC" ] && [ -f "$TARGET_DIR/$HOOK_TGT" ]; then
  jq -c --arg p "$HOOK_PREFIX" --arg file "$HOOK_TGT" --slurpfile was "$TARGET_DIR/$HOOK_SRC" --slurpfile now "$TEMPLATE_DIR/$HOOK_SRC" '
    def entries: [(.hooks // {}) | to_entries[] | .key as $event | .value[]? | (.matcher // "") as $matcher | .hooks[]?
      | select((.command? // "") | type == "string" and contains($p)) | {event: $event, matcher: $matcher, hook: .}];
    ($was[0] | entries) as $old | ($now[0] | entries) as $new | (entries - $old - $new)[]
      | {kind: "hook", file: $file, text: "was \(tojson)"}' "$TARGET_DIR/$HOOK_TGT" >> "$LEFT" 2>/dev/null || true
fi

if [ "$CONFIG_CHANGED" = true ]; then
  put .claude/project-config.json "$WORK_CONFIG"
  merged "Written: .claude/project-config.json (migrated keys)"
fi

echo "$OWNED_STATUS" | while IFS="$(printf '\t')" read -r st f; do
  [ -z "$f" ] && continue
  [ "$st" != "TAKEN" ] || continue
  # A saved baseline is only true while the file is merged each time: once it follows the template again, drop it.
  [ "$st" = "KEEP" ] || rm -f "$TARGET_DIR/.claude/.baseline/$f" "$TARGET_DIR/.claude/.baseline/$f.unmerged"
  case "$st" in
    UNCHANGED) continue ;;
    LOCAL|UNKNOWN) left replaced --arg file "$f" --arg at "${BACKUP_DIR#$TARGET_DIR/}/$f" ;;
  esac
  backup "$f"
  case "$f" in .claude/agents/*) left sessions ;; esac
  if [ "$st" = "YIELD" ]; then
    rm -f "$TARGET_DIR/$f"
    continue
  fi
  if [ "$st" = "KEEP" ]; then
    edit_base="$(mktemp)"; keep_rc=2; base_known=false
    if local_edit_base "$f" "$edit_base"; then
      base_known=true
      keep_rc=0; merge_kept "$TARGET_DIR/$f" "$edit_base" "$TEMPLATE_DIR/$f" "$BACKUP_DIR/conflicts/$f" || keep_rc=$?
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
      else
        warn "Not merged: $f, which you keep edited; it works as before, without this release's changes"
        left "$([ "$base_known" = true ] && echo conflict || echo unmerged)" --arg file "$f" --arg at "${BACKUP_DIR#$TARGET_DIR/}/conflicts/$f"
      fi
    fi
    rm -f "$edit_base"
    continue
  fi
  put "$f" "$TEMPLATE_DIR/$f"
done

# ── Execute: files Forge removed (after the copy above, so a moved file's new copy is already in place) ─────────
echo "$REMOVED_STATUS" | while IFS='|' read -r st f to; do
  [ -z "$f" ] && continue
  backup "$f"
  if [ "$st" = "REMOVE_BACKUP" ]; then
    left replaced --arg file "${to:-$f}" --arg at "${BACKUP_DIR#$TARGET_DIR/}/$f" --arg old "$f"
  fi
  rm -f "$TARGET_DIR/$f"
done

if [ "$QP_CHANGED" = true ]; then
  put .claude/quality-profile.json "$WORK_QP"
  merged "Migrated moved command paths in: .claude/quality-profile.json (original in ${BACKUP_DIR#$TARGET_DIR/}/)"
fi

# ── Execute: Forge hook fragment → settings.json ───────────────────────────
# Remove every hook entry whose command contains the Forge prefix (a matcher
# group left empty goes too), then append the fragment's groups. Project
# entries, including non-command hooks in a shared group, are never touched.
merge_forge_hooks() {
  local frag="$1" settings="$2" prefix="$3"
  jq -s --arg p "$prefix" '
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
  ' "$frag" "$TARGET_DIR/$settings" > "$RESULT" 2>/dev/null && put "$settings" "$RESULT"
}

if [ -n "$HOOK_SRC" ] && [ -f "$TEMPLATE_DIR/$HOOK_SRC" ] && [ -f "$TARGET_DIR/$HOOK_TGT" ]; then
  if merge_forge_hooks "$TEMPLATE_DIR/$HOOK_SRC" "$HOOK_TGT" "$HOOK_PREFIX"; then
    merged "Merged Forge hooks into: $HOOK_TGT"
  else
    undone "$HOOK_TGT" "Forge's hooks could not be merged in (invalid JSON?)"
  fi
fi

# ── Execute: attribution off → settings.json ───────────────────────────────
# The value /frg:setup-wizard writes on a "No" answer; see attribution_action.
case "$(attribution_action)" in
  add)
    jq '. + {attribution: {commit: "", pr: "", sessionUrl: false}}' "$ATTR_SETTINGS" > "$RESULT"
    put .claude/settings.json "$RESULT"
    merged "Merged: attribution off in .claude/settings.json (CLAUDE.md forbids AI attribution)"
    ;;
  invalid) undone .claude/settings.json "attribution could not be switched off (invalid JSON?)" ;;
esac

# ── Execute: CLAUDE.md and the agents, after .claude/rules/forge.md is in place ─
merge_templates "$TARGET_DIR" "$BACKUP_DIR"

# ── Execute: mergeFiles ────────────────────────────────────────────────────

# Merge JSON files using union_keys strategy:
# For each top-level key specified by mergeKey, add keys from template that
# are missing in project. A project's key stays as it is, unless its value is one that Forge wrote earlier (`replaces`).
merge_json_union_keys() {
  local template_file="$1"
  local target_file="$2"
  local merge_key="$3"

  # `+`, not `*`: a project's entry stays whole, and gets no part of the template's.
  jq -s --arg key "$merge_key" --argjson old "$4" '
    .[0] as $template | .[1] as $project |
    $project | .[$key] = ($template[$key] + (($project[$key] // {})
      | with_entries(select(.key as $name | .value as $value | any($old[$name][]?; . == $value) | not))))
  ' "$template_file" "$target_file" 2>/dev/null > "$RESULT" || return 1
  ! jq -en --slurpfile a "$RESULT" --slurpfile b "$target_file" '$a == $b' >/dev/null || cp "$target_file" "$RESULT"   # its layout is the project's
}

# Merge files using union_lines strategy:
# Add lines from template that are not already present in target.
# A target that does not end in a newline gets one first, or its last line and the first added line would join.
merge_union_lines() {
  local template_file="$1"
  local target_file="$RESULT"

  cat "$2" > "$RESULT"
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
      if merge_json_union_keys "$TEMPLATE_DIR/$f" "$TARGET_DIR/$f" "$merge_key" \
          "$(jq -c --arg f "$f" '.mergeFiles.files[$f].replaces // {}' "$MANIFEST")"; then
        put "$f" "$RESULT"
      else
        undone "$f" "invalid JSON? Add the template's $merge_key by hand"
      fi
      ;;
    union_lines)
      merge_union_lines "$TEMPLATE_DIR/$f" "$TARGET_DIR/$f"
      put "$f" "$RESULT"
      ;;
    *)
      warn "Unknown merge strategy '$strategy' for $f — skipping"
      ;;
  esac
done

# Merge files that don't exist in target — just copy
echo "$MERGE_ADD" | while IFS= read -r f; do
  [ -z "$f" ] && continue
  put "$f" "$TEMPLATE_DIR/$f"
done

# ── Execute: copyIfMissing ─────────────────────────────────────────────────
echo "$COPY_IF_MISSING_ACTUAL" | while IFS= read -r f; do
  [ -z "$f" ] && continue
  put "$f" "$TEMPLATE_DIR/$f"
done

# ── Execute: checklists ────────────────────────────────────────────────────
# Project-owned: only an item the project never changed follows the template (tools/merge_checklists.py).
merge_checklists --short --backup "$BACKUP_DIR" || true   # what could not be updated is in $LEFT

# ── Report: one message with everything left to the user ───────────────────
jq -c 'to_entries[] | select(.key | startswith("_") | not) | {kind: "name", old: .key, new: ("/" + .value)}' <<< "$NAME_MOVES" >> "$LEFT"
while IFS='|' read -r rp rby rto; do
  [ -n "$rp" ] && version_lt "$TARGET_VERSION" "$rby" || continue
  left path --arg old "$rp" --arg new "$rto"
  case "$rto|$rp" in
    "|.claude/commands/_"*) ;;
    "|.claude/commands/"*.md) left name --arg old "$(basename "$rp" .md)" --arg new "" ;;
  esac
done <<< "$REMOVED_ENTRIES"
EARLIER="$(cd "$TARGET_DIR" && find .claude/.update-backup -mindepth 2 -maxdepth 2 -name to-finish.md ! -path "${BACKUP_DIR#$TARGET_DIR/}/*" | sort | paste -sd, - | sed 's/,/, /g')"
FINISH="$(python3 "$TEMPLATE_DIR/tools/finish_update.py" "$TEMPLATE_DIR" "$TARGET_DIR" "$BACKUP_DIR" "$LEFT")"
UNDONE="$(jq -rs 'map(select(.kind == "undone")) | group_by(.text)[] | "\([.[].file] | unique | join(", ")): \(.[0].text)"' "$LEFT")"
UNREAD="$(sed -n 's/^UNREAD|//p' <<< "$FINISH")"
OLDER="$(jq -r 'select(.kind == "older") | "\(.file), as it was before: \(.at)"' "$LEFT" | sort -u)"
SESSIONS="$(jq -rn 'first(inputs | select(.kind == "sessions") | .kind)' "$LEFT")"
# Only now is nothing left that a second run would have to find again.
echo "$TEMPLATE_VERSION" > "$RESULT"; put .claude/template-version "$RESULT"
rm -f "$OPEN_FILE"
APPLYING=false

# Claude Code ignores a project's permission rules until its folder is trusted. The key is documented (docs: "What runs
# before you trust a folder"); where it cannot be read, nothing is said.
trust_needed() {
  local root state="$HOME/.claude.json"
  [ -z "${CLAUDE_CONFIG_DIR:-}" ] && [ -f "$state" ] || return 1
  jq -e '(.permissions.allow // []) + (.permissions.additionalDirectories // []) | length > 0' "$TARGET_DIR/.claude/settings.json" >/dev/null 2>&1 || return 1
  root="$(git -C "$TARGET_DIR" rev-parse --path-format=absolute --git-common-dir 2>/dev/null || true)"
  case "$root" in */.git) root="${root%/.git}" ;; *) root="$(git -C "$TARGET_DIR" rev-parse --show-toplevel 2>/dev/null || echo "$TARGET_DIR")" ;; esac
  jq -e --arg root "$root" '.projects | type == "object" and (.[$root].hasTrustDialogAccepted != true)' "$state" >/dev/null 2>&1
}

STEPS=()
if [ -n "$UNDONE" ]; then
  STEPS+=("These files were not updated: they still have the text of before, beside this version's commands and rules, and may lack or contradict what those say. Repair the reason, then run this command again and say yes:
$(sed 's/^/       - /' <<< "$UNDONE")")
fi
if [ -n "$OLDER" ]; then
  STEPS+=("These files held an older text of Forge than their saved starting text said, and the update replaced those places. If you had put the old text back on purpose, take it from the copy:
$(sed 's/^/       - /' <<< "$OLDER")")
fi
if [ -n "$UNREAD" ]; then
  STEPS+=("These files could not be read, so nobody looked for Forge's old names in them:
$(sed 's/^/       - /' <<< "$UNREAD")")
fi
if [ -n "$SESSIONS" ]; then
  STEPS+=("Close every Claude Code session that is open in this project: agents changed, and only a new session sees them.")
fi
if trust_needed; then
  STEPS+=("Start Claude Code in the project and say yes when it asks whether you trust the folder. Until then it ignores the project's permission rules.")
fi
if grep -q "^ADD.*\.claude/rules/forge\.md$" <<< "$OWNED_STATUS" && git -C "$TARGET_DIR" check-ignore -q .claude/rules/forge.md 2>/dev/null; then
  STEPS+=("Git ignores .claude/rules/forge.md in this project, so a teammate gets no Forge rules: change the ignore line that covers it.")
fi
if grep -q '^LEFT|' <<< "$FINISH"; then
  IFS='|' read -r _ n_pairs n_places note about <<< "$(grep '^LEFT|' <<< "$FINISH")"
  why=""
  [ "$n_places" -eq 0 ] || why=" It repairs old names in $n_places of your files."
  [ "$n_pairs" -eq 0 ] || why="$why It compares $n_pairs text(s) of yours with Forge's and asks one question; without an answer yours stay.${about:+
       The texts are in: $about}"
  STEPS+=("In Claude Code, in the project, write:
       Follow $note
    $why")
fi
[ -z "$EARLIER" ] || STEPS+=("What an earlier update left is not finished: $EARLIER. Give Claude the same sentence with it, or delete it.")
STEPS+=("Look at the changes with 'git diff' and commit them.")

header "Update complete: $TARGET_VERSION → $TEMPLATE_VERSION"
[ ! -d "$BACKUP_DIR" ] || info "$([ -n "$OLDER" ] || echo "Your own texts stayed. ")Copies of the replaced files: ${BACKUP_DIR#$TARGET_DIR/}/"
echo "  What is left for you:"
n=0
for step in "${STEPS[@]}"; do n=$((n + 1)); echo "  $n. $step"; done
