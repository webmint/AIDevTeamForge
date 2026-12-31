#!/bin/bash
# Installer contract tests: install.sh, update.sh, template checksums, Forge hook merge.
# Run from anywhere:  bash tests/installer/test_install_update.sh
# Needs: git, jq, perl. Works on scratch copies only; never touches a real project.

set -uo pipefail

REPO="$(cd "$(dirname "$0")/../.." && pwd)"
LEGACY_REF="${LEGACY_REF:-9eeff96}"   # v1.28.0 — last release without checksums
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
export HOME="$WORK/home"; mkdir -p "$HOME"; unset CLAUDE_CONFIG_DIR   # update.sh reads ~/.claude.json

PASS=0
FAIL=0
ok()   { PASS=$((PASS + 1)); printf "  ok    %s\n" "$1"; }
bad()  { FAIL=$((FAIL + 1)); printf "  FAIL  %s\n" "$1"; }
check() { if eval "$2"; then ok "$1"; else bad "$1"; fi; }
sha()  { if command -v shasum >/dev/null 2>&1; then shasum -a 256 "$1" | cut -d' ' -f1; else sha256sum "$1" | cut -d' ' -f1; fi; }
tree_sum() { (cd "$1" && find . -type f -not -path './.git/*' | sort | while read -r f; do printf "%s %s\n" "$(sha "$f")" "$f"; done) | sha /dev/stdin; }

# Template copy = tracked + untracked-not-ignored files of the working tree
TPL="$WORK/template"
mkdir -p "$TPL"
(cd "$REPO" && git ls-files -co --exclude-standard -z | xargs -0 tar cf - 2>/dev/null) | (cd "$TPL" && tar xf -)

echo "== checksums file is current"
cp "$TPL/.claude/template-checksums" "$WORK/sums.committed"
(cd "$TPL" && ./update.sh --write-checksums >/dev/null)
check "template-checksums matches the tree (run ./update.sh --write-checksums)" \
  'cmp -s "$WORK/sums.committed" "$TPL/.claude/template-checksums"'

echo "== command file size budget"
# The Claude Code docs say that after a compaction only the first 5,000 tokens (about 20,000 bytes)
# of each invoked command come back. Measured on 2.1.352 (2026-12-17), commands came back whole;
# the budget is a margin for when the documented cap applies.
# New files stay within CMD_BUDGET; the files already over it may not grow past their ceiling.
# A file that shrinks gets a lower ceiling here; one back within the budget leaves the list.
CMD_BUDGET=20000
cmd_ceiling() {
  case "$1" in
    audit.md) echo 48096 ;; setup-wizard.md) echo 39889 ;;
    conduct.md) echo 23912 ;;
    *) echo "$CMD_BUDGET" ;;
  esac
}
over=""; stale=""; measured=0
for f in "$TPL/.claude/commands/"*.md "$TPL/.claude/commands/frg/"*.md; do
  case "$f" in */frg/*) measured=$((measured + 1)) ;; esac
  n="$(basename "$f")"; size="$(wc -c < "$f" | tr -d ' ')"; cap="$(cmd_ceiling "$n")"
  [ "$size" -gt "$cap" ] && over="$over $n($size>$cap)"
  [ "$cap" -gt "$CMD_BUDGET" ] && [ "$size" -le "$CMD_BUDGET" ] && stale="$stale $n"
done
check "the size check measured the 21 commands in frg/ (found $measured)" '[ "$measured" = 21 ]'
check "no command file over its size ceiling:${over:- none}" '[ -z "$over" ]'
check "no ceiling kept for a file back within the budget:${stale:- none}" '[ -z "$stale" ]'

echo "== fresh install"
P2="$WORK/fresh"; mkdir -p "$P2"
"$TPL/install.sh" "$P2" >/dev/null
check "storage-rules at .claude/storage-rules.md" '[ -f "$P2/.claude/storage-rules.md" ]'
check "template-checksums installed" 'cmp -s "$TPL/.claude/template-checksums" "$P2/.claude/template-checksums"'
check "forge hook fragment installed" '[ -f "$P2/.claude/hooks/forge/settings-hooks.json" ]'
check "gate.sh installed executable" '[ -x "$P2/scripts/forge/gate.sh" ]'
check "context guard installed" '[ -f "$P2/.claude/hooks/forge/context-guard.py" ]'
check "the script that starts the hooks installed" '[ -f "$P2/.claude/hooks/forge/run-hook.sh" ]'
check "Forge's rules installed, and nothing else in .claude/rules" 'cmp -s "$TPL/.claude/rules/forge.md" "$P2/.claude/rules/forge.md" && [ "$(ls -A "$P2/.claude/rules")" = forge.md ]'
check "rules check registered for SessionStart" 'jq -e "[.hooks.SessionStart[].hooks[].command] | any(contains(\"rules-check.py\"))" "$P2/.claude/hooks/forge/settings-hooks.json" >/dev/null'
check "tests/ not installed" '[ ! -d "$P2/tests" ]'
check "five gate checklists installed" '[ "$(ls "$P2/.claude/checklists/"*.md | wc -l | tr -d " ")" = 5 ]'
check "independent gate partial installed" '[ -f "$P2/.claude/commands/_independent-gate.md" ]'
check "intent check partial installed" '[ -f "$P2/.claude/commands/_intent-check.md" ]'
check "writing partial installed" '[ -f "$P2/.claude/commands/_writing.md" ]'
check "plan checks partial installed" '[ -f "$P2/.claude/commands/_plan-checks.md" ]'
check "plan templates partial installed" '[ -f "$P2/.claude/commands/_plan-templates.md" ]'
check "research report partial installed" '[ -f "$P2/.claude/commands/_research-report.md" ]'
check "specify checks partial installed" '[ -f "$P2/.claude/commands/_specify-checks.md" ]'
check "test rules partial installed" '[ -f "$P2/.claude/commands/_test-rules.md" ]'
check "decompose parts and earlier work partials installed" '[ -f "$P2/.claude/commands/_decompose-parts.md" ] && [ -f "$P2/.claude/commands/_decompose-earlier.md" ]'
check "the ticket form, the reader of a tree, the form of its file and the script of the approvals installed" '[ -f "$P2/.claude/commands/_ticket-form.md" ] && [ -f "$P2/.claude/commands/_decompose-reader.md" ] && [ -f "$P2/.claude/commands/_decompose-file.md" ] && [ -x "$P2/scripts/forge/decomposition.py" ]'
check "fix change partial installed" '[ -f "$P2/.claude/commands/_fix-change.md" ]'
check "several findings, second pass and their scripts installed" '(for f in commands/_fix-findings commands/_fix-handover commands/_fix-docs commands/_second-pass commands/_serious-defect commands/_review-report commands/_verify-issues commands/_code-review; do [ -f "$P2/.claude/$f.md" ] || exit 1; done) && [ -x "$P2/scripts/forge/code-state.py" ] && [ -x "$P2/scripts/forge/check-breakdown.py" ]'
check "implement pipeline partial installed" '[ -f "$P2/.claude/commands/_implement-pipeline.md" ]'
check "source repo partial installed" '[ -f "$P2/.claude/commands/_source-repo.md" ]'
# partials are read by path, never run as commands: hidden from the / menu and from the model's skill listing
check "every partial is hidden from users and the model" '(for f in "$P2/.claude/commands/"_*.md; do fm="$(awk "NR==1&&!/^---\$/{exit} NR>1&&/^---\$/{exit} NR>1" "$f")"; echo "$fm" | grep -qx "disable-model-invocation: true" && echo "$fm" | grep -qx "user-invocable: false" || exit 1; done)'
check "quality scripts installed executable" 'for f in quality_profile ratchet audit-gate hub-files new-exports count-tools check-canonical-sources check-enforcement-map check-task-evidence check-decision-records; do [ -x "$P2/scripts/forge/$f.py" ] || exit 1; done'
check "no python caches installed" '[ -z "$(find "$P2" -name __pycache__ -o -name "*.pyc")" ]'
# what /setup-wizard 3.9 runs, then the gate on a fresh repo
(cd "$P2" && git init -q . && python3 scripts/forge/quality_profile.py init --integration-ref origin/main >/dev/null 2>&1)
check "binding init + validate" '(cd "$P2" && python3 scripts/forge/quality_profile.py validate >/dev/null 2>&1)'
check "binding consumers hold" '(cd "$P2" && python3 scripts/forge/quality_profile.py consumers >/dev/null 2>&1)'
check "release.md not installed" '[ ! -f "$P2/.claude/commands/release.md" ]'
check "light command, its plan form and the door installed" '(for f in frg/light _light-plan _scout _light-close _door; do [ -f "$P2/.claude/commands/$f.md" ] || exit 1; done; [ -f "$P2/.claude/agents/scout.md" ] && [ -f "$P2/.claude/hooks/forge/light_task.py" ] && [ -f "$P2/scripts/forge/light-step.py" ])'
check "review-pr command installed" '[ -f "$P2/.claude/commands/frg/review-pr.md" ]'
check "decompose command installed" '[ -f "$P2/.claude/commands/frg/decompose.md" ]'
check "evaluate command and its script installed" '[ -f "$P2/.claude/commands/frg/evaluate.md" ] && [ -x "$P2/scripts/forge/delivered-sizes.py" ]'
check "21 commands installed under frg/" '[ "$(ls "$P2/.claude/commands/frg/"*.md | wc -l | tr -d " ")" = 21 ]'
check "no file the manifest lists as removed is installed" '! jq -r ".removed.files[].path" "$TPL/.claude/template-manifest.json" | while IFS= read -r f; do [ -e "$P2/$f" ] && echo "$f"; done | grep -q .'
check "templateOwned lists exactly the commands in frg/" '[ "$(jq -r ".templateOwned.patterns[]" "$TPL/.claude/template-manifest.json" | grep "^\.claude/commands/frg/" | sort)" = "$(cd "$TPL" && ls .claude/commands/frg/*.md | sort)" ]'
check "every removed command with a new home names a file Forge ships" 'jq -r ".removed.files[] | .movedTo // empty" "$TPL/.claude/template-manifest.json" | while IFS= read -r f; do [ -f "$TPL/$f" ] || exit 1; done'
check "every template .gitignore line is in the installed .gitignore" '(while IFS= read -r l; do [ -z "$l" ] || grep -qxF -- "$l" "$P2/.gitignore" || exit 1; done < "$TPL/.gitignore")'
check "maintainer ignore lines not installed" '! grep -qxE "\.idea/|\.npm-cache/" "$P2/.gitignore"'
check "research/ not installed" '[ ! -d "$P2/research" ]'
GUARDED="audit breakdown conduct implement fix light plan review-pr review security specify verify"
check "constitution guards check a string the stub contains" 'grep -q "to populate_" "$TPL/.claude/templates/constitution.template.md" && for c in $GUARDED; do grep -qF "\`to populate_\`" "$P2/.claude/commands/frg/$c.md" || exit 1; done'
check "no guard checks the old backtick-less string" '! grep -lF "contains \`_Run /constitute to populate_\`" "$P2/.claude/commands/"*.md "$P2/.claude/commands/frg/"*.md >/dev/null'
# update.sh on settings.json shapes with no local hook paths must not stop (set -e, pipefail)
cp "$P2/.claude/hooks/forge/settings-hooks.json" "$P2/.claude/settings.json"
"$TPL/update.sh" --dry-run "$P2" < /dev/null > "$WORK/dup-forge-only.txt" 2>&1; rc=$?
check "update dry run with only Forge hooks completes" '[ $rc -eq 0 ] && grep -q "Dry run complete" "$WORK/dup-forge-only.txt"'
echo '{"permissions": {"allow": ["Read"]}}' > "$P2/.claude/settings.json"
"$TPL/update.sh" --dry-run "$P2" < /dev/null > "$WORK/dup-no-hooks.txt" 2>&1; rc=$?
check "update dry run with no hooks key completes" '[ $rc -eq 0 ] && grep -q "Dry run complete" "$WORK/dup-no-hooks.txt"'
check "autoCompactWindow is suggested with what it brings, not written" 'grep -q "SUGGESTION.*autoCompactWindow.*goes on without a stop.*still stops a session at 212k" "$WORK/dup-no-hooks.txt"'
check "new installs compact by themselves only near 250k" '[ "$(jq .autoCompactWindow "$TPL/.claude/templates/settings.template.json")" = 285000 ] && grep -q "SUGGESTION.*285000" "$WORK/dup-no-hooks.txt"'
# the permission rules of new projects: offered once with the project's own servers in them, never written
check "new installs name their MCP servers, refuse secrets and ask before a force push" 'jq -e "(has(\"enableAllProjectMcpServers\") | not) and .enabledMcpjsonServers == [\"context7\", \"chrome-devtools\"] and .permissions.deny[0:3] == [\"Read(.env)\", \"Read(.env.*)\", \"Read(!.env*.example)\"] and ([\"Bash(git push* --force*)\", \"Bash(git push* -uf*)\"] - .permissions.ask == [])" "$TPL/.claude/templates/settings.template.json" >/dev/null'
check "every MCP server Forge ships is named" '[ "$(jq -r ".mcpServers | keys[]" "$TPL/.mcp.json")" = context7 ]'
cp "$P2/.claude/template-version" "$WORK/version"; cp "$P2/.mcp.json" "$WORK/mcp.json"
echo 1.84.0 > "$P2/.claude/template-version"
jq '.mcpServers.tracker = {"command": "x"}' "$WORK/mcp.json" > "$P2/.mcp.json"
echo '{"enableAllProjectMcpServers": true, "permissions": {"allow": ["Read"]}}' > "$P2/.claude/settings.json"
before="$(tree_sum "$P2")"
"$TPL/update.sh" --dry-run "$P2" < /dev/null > "$WORK/offer.txt" 2>&1
check "an older project is offered them, with its own servers" 'grep "NEW DEFAULTS" "$WORK/offer.txt" | grep -F "[\"context7\",\"tracker\"]" | grep -F "\"Read(.env)\"" | grep -qF "Bash(git push* --force*)" && [ "$before" = "$(tree_sum "$P2")" ]'
echo '{"permissions": {"deny": ["Read(./.env)"], "ask": ["Bash(git push *)"]}}' > "$P2/.claude/settings.json"
"$TPL/update.sh" --dry-run "$P2" < /dev/null > "$WORK/offer.txt" 2>&1
check "a project with its own rules is offered nothing" 'grep -q "Dry run complete" "$WORK/offer.txt" && ! grep -q "NEW DEFAULTS" "$WORK/offer.txt"'
echo 1.85.0 > "$P2/.claude/template-version"
echo '{"enableAllProjectMcpServers": true}' > "$P2/.claude/settings.json"
"$TPL/update.sh" --force --dry-run "$P2" < /dev/null > "$WORK/offer.txt" 2>&1
check "they are offered once only" 'grep -q "Dry run complete" "$WORK/offer.txt" && ! grep -q "NEW DEFAULTS" "$WORK/offer.txt"'
cp "$WORK/version" "$P2/.claude/template-version"; cp "$WORK/mcp.json" "$P2/.mcp.json"
echo 1.85.0 > "$P2/.claude/template-version"
echo '{"autoCompactWindow": 400000}' > "$P2/.claude/settings.json"
"$TPL/update.sh" --dry-run "$P2" < /dev/null > "$WORK/own-limit.txt" 2>&1; rc=$?
check "no suggestion beside an own window" '[ $rc -eq 0 ] && grep -q "Dry run complete" "$WORK/own-limit.txt" && ! grep -q "SUGGESTION" "$WORK/own-limit.txt"'
echo '{"autoCompactWindow": 50000}' > "$P2/.claude/settings.json"
"$TPL/update.sh" --dry-run "$P2" < /dev/null > "$WORK/own-limit.txt" 2>&1
check "a window that Claude Code does not accept counts as none" 'grep -q "Dry run complete" "$WORK/own-limit.txt" && grep -q "SUGGESTION.*285000" "$WORK/own-limit.txt"'
for v in FORGE_CONTEXT_WARN FORGE_CONTEXT_STOP; do
  echo "{\"env\": {\"$v\": \"600000\"}}" > "$P2/.claude/settings.json"
  "$TPL/update.sh" --dry-run "$P2" < /dev/null > "$WORK/own-limit.txt" 2>&1; rc=$?
  check "the window is suggested once beside $v, which a light task ignores" '[ $rc -eq 0 ] && grep -q "Dry run complete" "$WORK/own-limit.txt" && [ "$(grep -c "autoCompactWindow" "$WORK/own-limit.txt")" = 1 ] && grep -q "SUGGESTION.*285000.*this project only.*sets $v, which a light task .* does not stop at.*To keep that stop, leave the key out" "$WORK/own-limit.txt" && ! grep -q "212k" "$WORK/own-limit.txt"'
done
check "a stop of the project's own without a window still stops: nothing is said" '! grep -q "CONTEXT LIMIT" "$WORK/own-limit.txt"'
echo '{"autoCompactWindow": 400000}' > "$P2/.claude/settings.json"; echo '{"env": {"FORGE_CONTEXT_STOP": "350000"}}' > "$P2/.claude/settings.local.json"
"$TPL/update.sh" --dry-run "$P2" < /dev/null > "$WORK/own-limit.txt" 2>&1
check "a stop that the window beside it takes away is named" 'grep -q "Dry run complete" "$WORK/own-limit.txt" && grep -q "CONTEXT LIMIT.*no longer stopped" "$WORK/own-limit.txt"'
rm -f "$P2/.claude/settings.local.json"; echo '{"autoCompactWindow": 400000, "env": {"FORGE_CONTEXT_STOP": "350000"}}' > "$P2/.claude/settings.json"
"$TPL/update.sh" --dry-run "$P2" < /dev/null > "$WORK/own-limit.txt" 2>&1
check "it is named without a settings.local.json too" 'grep -q "Dry run complete" "$WORK/own-limit.txt" && grep -q "CONTEXT LIMIT.*no longer stopped" "$WORK/own-limit.txt"'
echo 1.86.0 > "$P2/.claude/template-version"
"$TPL/update.sh" --force --dry-run "$P2" < /dev/null > "$WORK/own-limit.txt" 2>&1
check "it is named once only" 'grep -q "Dry run complete" "$WORK/own-limit.txt" && ! grep -q "CONTEXT LIMIT" "$WORK/own-limit.txt"'
rm -f "$P2/.claude/settings.local.json"
cp "$WORK/version" "$P2/.claude/template-version"
# the old wizard's 1M answer, in either settings file, as a number or with a suffix; an own limit in the local file counts too
echo '{"permissions": {"allow": ["Read"]}}' > "$P2/.claude/settings.json"
for v in 1000000 1M 400k; do
  echo "{\"env\": {\"FORGE_CONTEXT_WINDOW\": \"$v\"}}" > "$P2/.claude/settings.local.json"
  before="$(tree_sum "$P2")"
  "$TPL/update.sh" --dry-run "$P2" < /dev/null > "$WORK/big-window.txt" 2>&1; rc=$?
  check "a window of $v is named with what to take out, and nothing changes" '[ $rc -eq 0 ] && grep -q "CONTEXT LIMIT  .claude/settings.local.json sets FORGE_CONTEXT_WINDOW to $v.*take FORGE_CONTEXT_WINDOW out" "$WORK/big-window.txt" && ! grep -q SUGGESTION "$WORK/big-window.txt" && [ "$before" = "$(tree_sum "$P2")" ]'
done
echo '{"env": {"FORGE_CONTEXT_WINDOW": "200000"}}' > "$P2/.claude/settings.local.json"
"$TPL/update.sh" --dry-run "$P2" < /dev/null > "$WORK/small-window.txt" 2>&1
check "a window of 250k or less is left alone, and the compaction window suggested" '! grep -q "CONTEXT LIMIT" "$WORK/small-window.txt" && [ "$(grep -c "SUGGESTION.*autoCompactWindow" "$WORK/small-window.txt")" = 1 ]'
rm -f "$P2/.claude/settings.json" "$P2/.claude/settings.local.json"
# ratchets that cannot say where they count are named once
[ ! -f "$P2/.claude/quality-profile.json" ] || cp "$P2/.claude/quality-profile.json" "$WORK/profile.json"
echo '{"baselineFile": "b.json", "ratchets": [{"name": "alpha", "countCommand": "x"}, {"name": "beta", "countCommand": "x", "locationsCommand": "y"}, {"name": "gamma", "countCommand": "x"}]}' > "$P2/.claude/quality-profile.json"
for v in 1.87.0 1.88.0; do
  echo "$v" > "$P2/.claude/template-version"
  "$TPL/update.sh" --force --dry-run "$P2" < /dev/null > "$WORK/ratchets-$v.txt" 2>&1
done
check "ratchets without a locationsCommand are named" 'grep -q "RATCHETS .*for: alpha, gamma\. " "$WORK/ratchets-1.87.0.txt" && grep -q "Dry run complete" "$WORK/ratchets-1.87.0.txt"'
check "they are named once only" 'grep -q "Dry run complete" "$WORK/ratchets-1.88.0.txt" && ! grep -q "RATCHETS" "$WORK/ratchets-1.88.0.txt"'
rm -f "$P2/.claude/quality-profile.json"; [ ! -f "$WORK/profile.json" ] || cp "$WORK/profile.json" "$P2/.claude/quality-profile.json"
cp "$WORK/version" "$P2/.claude/template-version"
# an old Claude Code is named and blocks nothing
mkdir -p "$WORK/old-bin" "$WORK/old-claude"; printf '#!/bin/sh\necho "2.1.300 (Claude Code)"\n' > "$WORK/old-bin/claude"; chmod +x "$WORK/old-bin/claude"
PATH="$WORK/old-bin:$PATH" "$TPL/install.sh" "$WORK/old-claude" > "$WORK/old-install.txt" 2>&1; rc=$?
check "install names an old Claude Code and finishes" '[ $rc -eq 0 ] && grep -q "Claude Code 2.1.300 is older than" "$WORK/old-install.txt" && grep -q "^Done\." "$WORK/old-install.txt"'
PATH="$WORK/old-bin:$PATH" "$TPL/update.sh" --force "$WORK/old-claude" < /dev/null > "$WORK/old-update.txt" 2>&1; rc=$?
check "update names an old Claude Code and finishes" '[ $rc -eq 0 ] && grep -q "Claude Code 2.1.300 is older than" "$WORK/old-update.txt"'
check "conduct command and autonomous partial installed" '[ -f "$P2/.claude/commands/frg/conduct.md" ] && [ -f "$P2/.claude/commands/_autonomous-mode.md" ]'
check "push guard and wave preflight installed" '[ -f "$P2/.claude/hooks/forge/push-guard.py" ] && [ -x "$P2/scripts/forge/wave-preflight.py" ]'
check "nested-wait guard and nested-pending installed" '[ -f "$P2/.claude/hooks/forge/nested-wait-guard.py" ] && [ -x "$P2/scripts/forge/nested-pending.py" ]'
check "nested-wait guard registered for agent launches and hand-backs" 'jq -e "[.hooks.PreToolUse[] | select(.matcher == \"Agent|SubagentHandback\") | .hooks[].command] | any(contains(\"nested-wait-guard.py\"))" "$P2/.claude/hooks/forge/settings-hooks.json" >/dev/null'
check "push guard registered in the hook fragment" 'jq -e "[.hooks.PreToolUse[].hooks[].command] | any(contains(\"push-guard.py\"))" "$P2/.claude/hooks/forge/settings-hooks.json" >/dev/null'
check "session-model hook and session-tier installed and registered for Bash" '[ -f "$P2/.claude/hooks/forge/session-model.py" ] && [ -x "$P2/scripts/forge/session-tier.py" ] && jq -e "[.hooks.PreToolUse[] | select(.matcher | test(\"Bash\")) | .hooks[].command] | any(contains(\"session-model.py\"))" "$P2/.claude/hooks/forge/settings-hooks.json" >/dev/null'
TIER='{"session_id":"tier1","model":"claude-sonnet-5-6","effort":{"level":"medium"},"tool_input":{"command":"python3 scripts/forge/session-tier.py plan"}}'
check "the installed hook and script stop a session below the planning tier" '(printf %s "$TIER" | CLAUDE_PROJECT_DIR="$P2" python3 "$P2/.claude/hooks/forge/session-model.py"; CLAUDE_CODE_SESSION_ID=tier1 python3 "$P2/scripts/forge/session-tier.py" plan > "$WORK/tier.txt"; [ $? -eq 1 ] && grep -q "claude --model" "$WORK/tier.txt"); r=$?; rm -f "$P2"/.claude/.gate-logs/session-*-tier1.json; [ $r -eq 0 ]'
check "conductor start note registered for SessionStart, no matcher" 'jq -e "[.hooks.SessionStart[] | select(has(\"matcher\") | not) | .hooks[].command] | any(contains(\"conductor-start.py\"))" "$P2/.claude/hooks/forge/settings-hooks.json" >/dev/null'
FORCE='{"tool_name":"Bash","tool_input":{"command":"git push --force origin spec/001-x"}}'
check "push guard inactive in interactive mode" '(printf %s "$FORCE" | CLAUDE_PROJECT_DIR="$P2" python3 "$P2/.claude/hooks/forge/push-guard.py" >/dev/null 2>&1)'
echo '{"DELIVERY_MODE": "autonomous", "DEFAULT_BRANCH": "main"}' > "$P2/.claude/project-config.json"
check "push guard denies a force push in autonomous mode" '! (printf %s "$FORCE" | CLAUDE_PROJECT_DIR="$P2" python3 "$P2/.claude/hooks/forge/push-guard.py" >/dev/null 2>&1)'
rm -f "$P2/.claude/project-config.json"

echo "== update from a legacy (pre-checksum) install"
LEG="$WORK/legacy"; mkdir -p "$LEG"
(cd "$REPO" && git archive "$LEGACY_REF") | (cd "$LEG" && tar xf -)
P1="$WORK/project"; mkdir -p "$P1"
"$LEG/install.sh" "$P1" >/dev/null
# what /setup-wizard and the project would have added
mkdir -p "$P1/.claude/hooks"
cat > "$P1/.claude/settings.json" <<'JSON'
{
  "hooks": {
    "PreToolUse": [
      { "matcher": "Bash", "hooks": [ { "type": "command", "command": "python3 .claude/hooks/project-guard.py" } ] },
      { "matcher": "Read", "hooks": [ { "type": "command", "command": "python3 .claude/hooks/forge/retired.py" } ] },
      { "matcher": "Edit", "hooks": [ { "type": "command", "command": "python3 .claude/hooks/forge/fake-guard.py" },
                                      { "type": "prompt", "prompt": "project prompt hook" } ] }
    ],
    "PostToolUse": [
      { "matcher": "*", "hooks": [ { "type": "command", "command": "python3 \"$CLAUDE_PROJECT_DIR/.claude/hooks/context-guard.py\" || true" } ] },
      { "matcher": "Edit|Write", "hooks": [ { "type": "command", "async": true, "command": "npx tsc --noEmit --pretty 2>&1 | head -20" },
                                            { "type": "command", "async": true, "command": "npx eslint --fix src" },
                                            { "type": "command", "async": true, "command": "python3 .claude/hooks/project-note.py" } ] }
    ],
    "SessionStart": [
      { "hooks": [ { "type": "command", "command": "python3 .claude/hooks/project-start.py" } ] }
    ]
  },
  "permissions": { "allow": ["Read"] }
}
JSON
echo "print('project')" > "$P1/.claude/hooks/project-guard.py"
cat > "$P1/.claude/project-config.json" <<'JSON'
{"PROJECT_NAME": "demo", "PR_VIEW_COMMAND": "gh pr view <N> --json title", "PR_SEARCH_COMMAND": "gh pr list --search \"<KEY> in:title\"", "ISSUE_TRACKER": "jira"}
JSON
review_keys() { jq -c '[.PR_VIEW_COMMAND, .PR_SEARCH_COMMAND, .ISSUE_TRACKER]' "$1"; }
review_keys_before="$(review_keys "$P1/.claude/project-config.json")"
echo "echo project tool" > "$P1/scripts/my-tool.sh"
echo "# hand-ported copy" > "$P1/scripts/gate.sh"
echo "<!-- local edit -->" >> "$P1/.claude/commands/fix.md"
echo "a project command" > "$P1/.claude/commands/my-cmd.md"
# a project .gitignore without a final newline, and a template line it lacks (union_lines)
printf 'node_modules/\nproject-local.tmp' > "$P1/.gitignore"
printf '\n.forge-test-ignore/\n' >> "$TPL/.gitignore"
# a template that ships one Forge hook
cat > "$TPL/.claude/hooks/forge/settings-hooks.json" <<'JSON'
{
  "hooks": {
    "PreToolUse": [
      { "matcher": "Bash", "hooks": [ { "type": "command", "command": "python3 .claude/hooks/forge/fake-guard.py" } ] }
    ],
    "SessionStart": [
      { "hooks": [ { "type": "command", "command": "python3 .claude/hooks/forge/fake-start.py" } ] }
    ]
  }
}
JSON
echo "print('forge')" > "$TPL/.claude/hooks/forge/fake-guard.py"
(cd "$TPL" && ./update.sh --write-checksums >/dev/null)

cfg_before="$(sha "$P1/.claude/project-config.json")"
echo n | "$TPL/update.sh" "$P1" > "$WORK/abort.txt" 2>&1
check "answering N leaves project-config unchanged" '[ "$cfg_before" = "$(sha "$P1/.claude/project-config.json")" ]'
before="$(tree_sum "$P1")"
"$TPL/update.sh" --dry-run "$P1" < /dev/null > "$WORK/dry.txt" 2>&1
check "dry run changes nothing" '[ "$before" = "$(tree_sum "$P1")" ]'
check "dry run flags the edited old command for backup before removal" 'grep -qF "REMOVE (local edit → backup)  .claude/commands/fix.md  (now .claude/commands/frg/fix.md)" "$WORK/dry.txt"'

"$TPL/update.sh" --force "$P1" < /dev/null > "$WORK/up1.txt" 2>&1; rc=$?
check "update 1 exits 0" '[ $rc -eq 0 ]'
check "local hook duplicating a Forge hook is reported" 'grep -q "DUPLICATE  settings.json runs .*\.claude/hooks/context-guard.py" "$WORK/up1.txt"'
check "a background per-edit type check is reported, once and only it" '[ "$(grep -c "IDLE HOOK  settings.json" "$WORK/up1.txt")" = 1 ] && grep -q "IDLE HOOK.*npx tsc --noEmit" "$WORK/up1.txt" && jq -e "[.hooks.PostToolUse[].hooks[].command] | any(contains(\"tsc --noEmit\"))" "$P1/.claude/settings.json" >/dev/null'
check "local script duplicating a Forge script is reported" 'grep -q "DUPLICATE  scripts/gate.sh" "$WORK/up1.txt"'
check "duplicates are only reported, never removed" '[ -f "$P1/scripts/gate.sh" ] && jq -e "[.hooks.PostToolUse[].hooks[].command] | any(contains(\"hooks/context-guard.py\"))" "$P1/.claude/settings.json" >/dev/null'
check "a project hook without a Forge counterpart is not reported" '! grep -q "DUPLICATE.*project-guard" "$WORK/up1.txt" && ! grep -q "DUPLICATE  scripts/my-tool.sh" "$WORK/up1.txt"'
check "project script untouched" 'grep -q "project tool" "$P1/scripts/my-tool.sh"'
check "project hook untouched" '[ -f "$P1/.claude/hooks/project-guard.py" ]'
check "old fix.md removed, frg/fix.md equals the template" '[ ! -e "$P1/.claude/commands/fix.md" ] && cmp -s "$TPL/.claude/commands/frg/fix.md" "$P1/.claude/commands/frg/fix.md"'
B1="$(ls -d "$P1"/.claude/.update-backup/*/ 2>/dev/null | head -1)"
check "edited fix.md backed up with the edit" '[ -n "$B1" ] && grep -q "local edit" "$B1/.claude/commands/fix.md"'
check "no removed command left after an update from a legacy install" '! jq -r ".removed.files[].path" "$TPL/.claude/template-manifest.json" | while IFS= read -r f; do [ -e "$P1/$f" ] && echo "$f"; done | grep -q .'
check "the project's own command kept" 'grep -q "a project command" "$P1/.claude/commands/my-cmd.md"'
check "storage-rules added" '[ -f "$P1/.claude/storage-rules.md" ]'
check "checksums written" 'cmp -s "$TPL/.claude/template-checksums" "$P1/.claude/template-checksums"'
check "project hook group kept" '[ "$(jq "[.hooks.PreToolUse[].hooks[] | select((.command? // \"\") | contains(\"project-guard\"))] | length" "$P1/.claude/settings.json")" = 1 ]'
check "retired forge hook group removed" '[ "$(jq "[.hooks.PreToolUse[].hooks[] | select((.command? // \"\") | contains(\"retired.py\"))] | length" "$P1/.claude/settings.json")" = 0 ]'
check "forge hook entry present exactly once" '[ "$(jq "[.hooks.PreToolUse[].hooks[] | select((.command? // \"\") | contains(\"fake-guard\"))] | length" "$P1/.claude/settings.json")" = 1 ]'
check "project prompt hook in a shared group kept" '[ "$(jq "[.hooks.PreToolUse[].hooks[] | select(.type == \"prompt\")] | length" "$P1/.claude/settings.json")" = 1 ]'
check "review keys with <N>/<KEY> kept verbatim" '[ "$(review_keys "$P1/.claude/project-config.json")" = "$review_keys_before" ]'
check "review keys raise no placeholder warning" '! grep -q "unresolved placeholders" "$WORK/up1.txt"'
check "DEFAULT_BRANCH added to project-config" '[ "$(jq -r .DEFAULT_BRANCH "$P1/.claude/project-config.json")" = main ]'
check "other settings keys kept" '[ "$(jq -c .permissions.allow "$P1/.claude/settings.json")" = "[\"Read\"]" ]'
check "checklists added on update" '[ "$(ls "$P1/.claude/checklists/"*.md | wc -l | tr -d " ")" = 5 ]'
check "quality scripts added on update" '[ -x "$P1/scripts/forge/quality_profile.py" ] && [ -x "$P1/scripts/forge/audit-gate.py" ]'
check ".gitignore: last project line kept whole, before the added lines" 'grep -qxF "project-local.tmp" "$P1/.gitignore"'
check ".gitignore: new template line added as its own line" 'grep -qxF ".forge-test-ignore/" "$P1/.gitignore"'
check ".gitignore: every template line present" '! grep -v "^$" "$TPL/.gitignore" | while IFS= read -r l; do grep -qxF -- "$l" "$P1/.gitignore" || echo "$l"; done | grep -q .'
gi_lines="$(wc -l < "$P1/.gitignore")"

echo "== second update: local edit vs template change, idempotent hooks"
sleep 1   # distinct backup timestamp
echo "<!-- second local edit -->" >> "$P1/.claude/commands/frg/verify.md"
sed -i.bak 's/^\*\*Gate\*\*: on/**Gate**: off/' "$P1/.claude/checklists/breakdown-gate.md" && rm -f "$P1/.claude/checklists/breakdown-gate.md.bak"
rm "$P1/.claude/checklists/test-lens.md"
echo "<!-- template change -->" >> "$TPL/.claude/commands/frg/breakdown.md"
(cd "$TPL" && ./update.sh --write-checksums >/dev/null)
"$TPL/update.sh" --force "$P1" < /dev/null > "$WORK/up2.txt" 2>&1; rc=$?
check "update 2 exits 0" '[ $rc -eq 0 ]'
B2="$(ls -d "$P1"/.claude/.update-backup/*/ | sort | tail -1)"
check "second backup dir is new" '[ "$B1" != "$B2" ]'
check "locally edited verify.md backed up" 'grep -q "second local edit" "$B2/.claude/commands/frg/verify.md"'
check "every file that changes is backed up, edited or not" '[ -f "$B2/.claude/commands/frg/breakdown.md" ]'
check "breakdown.md updated" 'grep -q "template change" "$P1/.claude/commands/frg/breakdown.md"'
check "unchanged fix.md not backed up again" '[ ! -f "$B2/.claude/commands/frg/fix.md" ] && [ ! -e "$P1/.claude/commands/fix.md" ]'
check "forge hook entry still once" '[ "$(jq "[.hooks.PreToolUse[].hooks[] | select((.command? // \"\") | contains(\"fake-guard\"))] | length" "$P1/.claude/settings.json")" = 1 ]'
check "project-edited checklist kept" 'grep -q "^\*\*Gate\*\*: off" "$P1/.claude/checklists/breakdown-gate.md"'
check "deleted checklist restored" '[ -f "$P1/.claude/checklists/test-lens.md" ]'
check "project hook group still once" '[ "$(jq "[.hooks.PreToolUse[].hooks[] | select((.command? // \"\") | contains(\"project-guard\"))] | length" "$P1/.claude/settings.json")" = 1 ]'
check "forge and project SessionStart hooks each once after two updates" '[ "$(jq "[.hooks.SessionStart[].hooks[] | select(.command | contains(\"fake-start\"))] | length" "$P1/.claude/settings.json")" = 1 ] && [ "$(jq "[.hooks.SessionStart[].hooks[] | select(.command | contains(\"project-start\"))] | length" "$P1/.claude/settings.json")" = 1 ]'
check ".gitignore unchanged by a second update" '[ "$(wc -l < "$P1/.gitignore")" = "$gi_lines" ]'
check "update keeps an existing research/" '[ -d "$P1/research" ]'

if [ "$(git -C "$REPO" rev-parse --is-shallow-repository 2>/dev/null)" = false ]; then
  echo "== a checklist item that resembles one of the project's own"
  TH="$WORK/template-with-history"; PC="$WORK/close-items"
  git clone -q --no-checkout "$REPO" "$TH" && cp -R "$TPL/." "$TH/" && cp -R "$P1" "$PC"
  rm -f "$PC/.claude/checklists/.delivered"
  # the project has given TR-31 to a rule of its own, and has the first half of Forge's text under TR-40
  awk '/^- \*\*TR-31\*\* /{n=split($0,w," "); s="- **TR-40**"; for(i=3;i<=n/2;i++) s=s" "w[i]; print "- **TR-31** Ledger totals add up. — escape PROJ-1/E1"; print s" — escape PROJ-1/E2"; next} {print}' \
    "$TPL/.claude/checklists/task-review.md" > "$PC/.claude/checklists/task-review.md"
  cp "$PC/.claude/checklists/task-review.md" "$WORK/close-before.md"
  "$TH/update.sh" --force "$PC" < /dev/null > "$WORK/close.txt" 2>&1; rc=$?
  NOTE_PATH="$(sed -n 's/.*Follow \(.*to-finish.md\)$/\1/p' "$WORK/close.txt")"
  check "update exits 0 and adds neither text" '[ $rc -eq 0 ] && cmp -s "$WORK/close-before.md" "$PC/.claude/checklists/task-review.md"'
  check "one line points to the note, which holds the pair" '[ "$(printf "%s\n" "$NOTE_PATH" | wc -l | tr -d " ")" = 1 ] && grep -q "^TR-31 TR-40$" "$PC/$NOTE_PATH" && grep -q "Beside ours: .TR-31 TR-931." "$PC/$NOTE_PATH"'
  echo "TR-31 TR-40" >> "$PC/.claude/checklists/.delivered"
  sleep 1
  "$TH/update.sh" --force "$PC" < /dev/null > "$WORK/close2.txt" 2>&1
  check "an answered pair does not come back" '! grep -rq "^TR-31 TR-40" "$PC/$(sed -n "s/.*Follow \(.*to-finish.md\)$/\1/p" "$WORK/close2.txt")"'
fi

echo "== agents Forge owns"
forge_agents="$(cd "$TPL/.claude/agents" && ls *.md)"
check "the manifest lists exactly the agents Forge owns, each with its mark" '[ "$(jq -r ".templateOwned.patterns[]" "$TPL/.claude/template-manifest.json" | grep "^\.claude/agents/" | sort)" = "$(cd "$TPL" && ls .claude/agents/*.md | sort)" ] && ! grep -L "^# Forge-owned" "$TPL/.claude/agents/"*.md | grep -q .'
check "a fresh install has them and the runner's hook" '(for a in $forge_agents; do cmp -s "$TPL/.claude/agents/$a" "$P2/.claude/agents/$a" || exit 1; done) && [ -f "$P2/.claude/hooks/forge/runner-guard.py" ]'
P9="$WORK/own-agent"; mkdir -p "$P9/.claude/agents/team"
printf -- '---\nname: runner\ndescription: Runs the tests.\n---\nMine.\n' > "$P9/.claude/agents/team/tests.md"
"$TPL/install.sh" "$P9" > "$WORK/own-install.txt"
check "install keeps a project's own runner and says so" '[ ! -e "$P9/.claude/agents/runner.md" ] && grep -q "own agent named .runner. (.claude/agents/team/tests.md)" "$WORK/own-install.txt"'
printf -- '---\nname: x\ndescription: y\n---\nMine.\n' > "$P9/.claude/agents/runner.md"; rm -r "$P9/.claude/agents/team"
cp "$P9/.claude/agents/runner.md" "$P9/.claude/agents/a.md"; sed -i.bak 's/^name: x/name: runner/' "$P9/.claude/agents/a.md"; rm -f "$P9/.claude/agents/a.md.bak"
"$TPL/update.sh" --force "$P9" < /dev/null > "$WORK/own-update.txt" 2>&1; rc=$?
check "update keeps it, backs nothing up and says so" '[ $rc -eq 0 ] && grep -q "^Mine" "$P9/.claude/agents/runner.md" && grep -q "NOT INSTALLED.*runner.md" "$WORK/own-update.txt" && ! grep -q "NOT INSTALLED.*spec-reviewer.md" "$WORK/own-update.txt"'
rm "$P9/.claude/agents/runner.md" "$P9/.claude/agents/a.md"
"$TPL/update.sh" --force "$P9" < /dev/null > "$WORK/own-update2.txt" 2>&1; rc=$?
check "once it is gone the update adds Forge's and asks for a restart" '[ $rc -eq 0 ] && cmp -s "$TPL/.claude/agents/runner.md" "$P9/.claude/agents/runner.md" && grep -q "agents changed, and only" "$WORK/own-update2.txt"'
printf -- '---\nname: runner\ndescription: Runs the tests.\n---\nMine.\n' > "$P9/.claude/agents/tests.md"
"$TPL/update.sh" --dry-run "$P9" < /dev/null > "$WORK/own-dry.txt" 2>&1
check "the dry run says that Forge's file will go, and it stays until then" 'grep -q "REMOVE.*runner.md.*tests.md" "$WORK/own-dry.txt" && [ -f "$P9/.claude/agents/runner.md" ]'
"$TPL/update.sh" --force "$P9" < /dev/null > "$WORK/own-both.txt" 2>&1; rc=$?
check "a project's runner added later takes the name: Forge's file is backed up and removed" '[ $rc -eq 0 ] && [ ! -e "$P9/.claude/agents/runner.md" ] && [ -f "$P9/.claude/agents/tests.md" ] && [ -n "$(find "$P9/.claude/.update-backup" -path "*agents/runner.md")" ] && [ -f "$P9/.claude/agents/spec-reviewer.md" ]'
rm "$P9/.claude/agents/tests.md"; "$TPL/update.sh" --force "$P9" < /dev/null >/dev/null 2>&1
mkdir -p "$WORK/nopy" "$WORK/nopy-target"; printf '#!/bin/sh\nexit 127\n' > "$WORK/nopy/python3"; chmod +x "$WORK/nopy/python3"
PATH="$WORK/nopy:$PATH" "$TPL/install.sh" "$WORK/nopy-target" > "$WORK/nopy.txt" 2>&1; rc=$?
check "install without python3 says so and copies nothing" '[ $rc -ne 0 ] && grep -q "python3 is required" "$WORK/nopy.txt" && [ -z "$(ls -A "$WORK/nopy-target")" ]'
before="$(tree_sum "$P9")"; PATH="$WORK/nopy:$PATH" "$TPL/update.sh" --force "$P9" < /dev/null > "$WORK/nopy2.txt" 2>&1; rc=$?
check "update without python3 says so and changes nothing" '[ $rc -ne 0 ] && grep -q "python3 is required" "$WORK/nopy2.txt" && [ "$before" = "$(tree_sum "$P9")" ]'
printf '\nEdited.\n' >> "$P9/.claude/agents/runner.md"
"$TPL/update.sh" --force "$P9" < /dev/null > "$WORK/own-update3.txt" 2>&1
check "an edited Forge agent is backed up and replaced" 'cmp -s "$TPL/.claude/agents/runner.md" "$P9/.claude/agents/runner.md" && grep -rq "^Edited" "$P9/.claude/.update-backup/"'

echo "== agents: project notes after the template's last line, and one line changed by both"
TA="$WORK/agents-template"; cp -R "$TPL" "$TA"   # agents are compared with the template's git history
(cd "$TA" && git init -q && git add -A && git -c user.name=t -c user.email=t@t commit -qm old)
P5="$WORK/agents"; mkdir -p "$P5"
"$TA/install.sh" "$P5" >/dev/null
AG="$P5/.claude/agents"; mkdir -p "$AG/.baseline"
echo '{"PROJECT_PATHS": "src/", "MODEL_DO": "sonnet", "MODEL_VERIFY": "sonnet", "DEFAULT_BRANCH": "main"}' > "$P5/.claude/project-config.json"
fill() { sed -e 's/{{PROJECT_PATHS}}/src\//g; s/{{MODEL_DO}}/sonnet/g; s/{{MODEL_VERIFY}}/sonnet/g; s/{{DEFAULT_BRANCH}}/main/g' "$1"; }
for a in devops-engineer migration-engineer design-auditor; do
  fill "$TA/.claude/templates/agents/$a.template.md" > "$AG/.baseline/$a.md"
  awk 1 "$AG/.baseline/$a.md" > "$AG/$a.md"
done
printf '\n## Project notes\n\n- Deploys go through the release job.\n' >> "$AG/devops-engineer.md"
sed -i.bak 's/^tools: .*/tools: Read, ProjectTool/' "$AG/design-auditor.md" && rm -f "$AG/design-auditor.md.bak"
for a in devops-engineer migration-engineer; do
  t="$TA/.claude/templates/agents/$a.template.md"
  awk 1 "$t" | sed '$ s/$/ CHANGED-LAST-LINE/' > "$t.new" && mv "$t.new" "$t"
done
sed -i.bak 's/^tools: .*/tools: Read, TemplateTool/' "$TA/.claude/templates/agents/design-auditor.template.md" && rm -f "$TA/.claude/templates/agents/design-auditor.template.md.bak"
(cd "$TA" && ./update.sh --write-checksums >/dev/null)
"$TA/update.sh" --force "$P5" < /dev/null > "$WORK/agents.txt" 2>&1; rc=$?
check "agents: update exits 0" '[ $rc -eq 0 ]'
check "agents: a changed last line arrives under project notes" 'grep -q "CHANGED-LAST-LINE" "$AG/devops-engineer.md" && [ "$(tail -1 "$AG/devops-engineer.md")" = "- Deploys go through the release job." ]'
check "agents: a changed last line arrives without notes" 'grep -q "CHANGED-LAST-LINE" "$AG/migration-engineer.md"'
check "agents: no conflict marker in an installed agent" '! grep -lE "^(<<<<<<<|>>>>>>>)" "$AG"/*.md | grep -q .'
check "agents: a tools line that both changed stays the project'\''s, and the baseline moves on" 'grep -q "^tools: Read, ProjectTool$" "$AG/design-auditor.md" && grep -q TemplateTool "$AG/.baseline/design-auditor.md"'
check "agents: no attempt with conflict marks is left behind" '[ -z "$(find "$P5/.claude/.update-backup" -name conflicts 2>/dev/null)" ]'
sed -n '/^merge_kept() {/,/^}/p' "$TPL/update.sh" > "$WORK/merge.sh"
merge_case() { printf "$1" > "$WORK/c"; printf "$2" > "$WORK/b"; printf "$3" > "$WORK/n"; rm -f "$WORK/x"; rc=0; (. "$WORK/merge.sh"; merge_kept "$WORK/c" "$WORK/b" "$WORK/n" "$WORK/x") || rc=$?; }
merge_case 'a\nend\nnote\nend\nmore\n' 'a\nend\n' 'a\nEND\n'
check "merge: notes that repeat the last line are kept in order" '[ $rc = 0 ] && [ "$(tr "\n" , < "$WORK/c")" = "a,END,note,end,more," ]'
merge_case 'a\n```\nb\nc\nEDITED\n' 'a\n```\nb\nc\n```\n' 'a\n```\nB2\nc\n```\n'
check "merge: an edited last line and a change elsewhere merge" '[ $rc = 0 ] && grep -qx EDITED "$WORK/c" && grep -qx B2 "$WORK/c"'
merge_case 'a\nmine\n' 'a\nend\n' 'a\ntheirs\n'
check "merge: a real conflict leaves the file and saves the attempt" '[ $rc = 1 ] && [ "$(tr "\n" , < "$WORK/c")" = "a,mine," ] && grep -q "^<<<<<<< project" "$WORK/x"'
merge_case 'a\r\nend\r\nnote\r\n' 'a\r\nend\r\n' 'A\r\nEND\r\n'
check "merge: Windows line ends stay" '[ $rc = 0 ] && [ "$(grep -c "$(printf "\r")" "$WORK/c")" = 3 ]'
mkdir -p "$WORK/fakebin"; printf '#!/bin/sh\nexit 255\n' > "$WORK/fakebin/git"; chmod +x "$WORK/fakebin/git"
OLDPATH="$PATH"; PATH="$WORK/fakebin:$PATH"; merge_case 'a\nmine\n' 'a\nend\n' 'a\ntheirs\n'; PATH="$OLDPATH"
check "merge: a merge that cannot run is not called a conflict" '[ $rc = 2 ] && [ ! -e "$WORK/x" ] && grep -qx mine "$WORK/c"'
check "tools/ not installed" '[ ! -d "$P5/tools" ]'

echo "== a project's words survive an update, whatever else it changed"
if [ "$(git -C "$REPO" rev-parse --is-shallow-repository 2>/dev/null)" = false ]; then
  TW="$WORK/words"; git clone -q "$REPO" "$TW"; cp -R "$TPL/." "$TW/"; PW="$WORK/words-project"; cp -R "$P5" "$PW"; AW="$PW/.claude/agents"
  # a rename in the whole repository reached the baseline too
  OURS="- The pipeline runs on pull requests only"
  for f in "$AW/devops-engineer.md" "$AW/.baseline/devops-engineer.md"; do sed -i.bak "s/^- Pipeline runs on .*/$OURS/" "$f"; rm "$f.bak"; done
  echo '{"permissions": {"allow": ["Read"]}, "hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "python3 .claude/hooks/forge/push-guard.py", "timeout": 99}]}]}}' > "$PW/.claude/settings.json"
  echo '{"projects": {}}' > "$HOME/.claude.json"
  "$TW/update.sh" --force "$PW" < /dev/null > "$WORK/words.txt" 2>&1; rc=$?
  check "a project line that also stands in the baseline stays" '[ $rc -eq 0 ] && grep -qxF -- "$OURS" "$AW/devops-engineer.md"'
  check "a changed Forge hook entry that was replaced is named" 'grep -q "settings.json.: was .*\"timeout\":99" "$PW"/.claude/.update-backup/*/to-finish.md'
  check "a folder that is not trusted is named in one line" '[ "$(grep -c "whether you trust the folder" "$WORK/words.txt")" = 1 ]'
  jq -n --arg p "$(cd "$PW" && pwd -P)" --arg q "$PW" '{projects: {($p): {hasTrustDialogAccepted: true}, ($q): {hasTrustDialogAccepted: true}}}' > "$HOME/.claude.json"
  "$TW/update.sh" --force "$PW" < /dev/null > "$WORK/words2.txt" 2>&1
  check "a trusted folder is not named" '! grep -q "whether you trust" "$WORK/words2.txt"'
  rm "$HOME/.claude.json"
  PS="$WORK/stop-project"; cp -R "$P5" "$PS"; echo 1.72.0 > "$PS/.claude/template-version"
  cp "$AW/.baseline/architect.md" "$PS/.claude/agents/.baseline/" 2>/dev/null || true
  # the template of this agent does not change; code blocks and rule lines are easily lost
  OWNB="$(printf '\n## Deploy config\n\n```json\n{\n  "region": "eu"\n}\n```\n\n---\n\ngo() {\n  make\n}\n')"
  for a in architect api-designer; do
    fill "$TW/.claude/templates/agents/$a.template.md" | sed 's/{{[A-Z_]*}}/x/g' > "$PS/.claude/agents/.baseline/$a.md"
    { cat "$PS/.claude/agents/.baseline/$a.md"; printf '%s\n' "$OWNB"; } > "$PS/.claude/agents/$a.md"
  done
  jq 'reduce ("MODEL_THINK", "API_LAYER", "ARCHITECTURE", "ERROR_HANDLING", "FRAMEWORK", "LANGUAGE", "TESTING", "TYPE_SAFETY_RULES") as $k (.; .[$k] = "x")' "$PS/.claude/project-config.json" > "$WORK/cfg" && cp "$WORK/cfg" "$PS/.claude/project-config.json"
  sed -i.bak '$ s/$/ OUR WORDS/' "$PS/.claude/agents/migration-engineer.md"; rm "$PS/.claude/agents/migration-engineer.md.bak"
  sed -i.bak '$ s/.*/An older last line of Forge/' "$PS/.claude/agents/.baseline/migration-engineer.md"; rm "$PS/.claude/agents/.baseline/migration-engineer.md.bak"
  # and one agent has the text of an earlier release: it changes
  T_DB=.claude/templates/agents/db-engineer.template.md
  git -C "$TW" show "$(git -C "$TW" log --format=%H --skip=1 -1 -- "$T_DB"):$T_DB" | fill /dev/stdin | sed 's/{{[A-Z_]*}}/x/g' | tee "$PS/.claude/agents/.baseline/db-engineer.md" > "$PS/.claude/agents/db-engineer.md"
  echo "- a fact of ours" >> "$PS/.claude/rules/forge.md"
  sum="$(sha "$PS/.claude/agents/architect.md")"; before="$(tree_sum "$PS")"
  "$TW/update.sh" --dry-run "$PS" < /dev/null > "$WORK/stop-dry.txt" 2>&1
  check "the dry run merges the agents too, and changes nothing" '[ "$(tree_sum "$PS")" = "$before" ] && grep -q "you will be asked: .claude/agents/migration-engineer.md" "$WORK/stop-dry.txt"'
  grep -v "wip.md" "$PS/.gitignore" > "$WORK/no-wip"; cp "$WORK/no-wip" "$PS/.gitignore"; chmod 444 "$PS/.gitignore"
  "$TW/update.sh" --force "$PS" < /dev/null > "$WORK/stop1.txt" 2>&1; rc=$?
  check "an update that cannot write a file stops, and what is open is kept" '[ $rc -ne 0 ] && [ "$(cat "$PS/.claude/template-version")" = 1.72.0 ] && [ -s "$PS/.claude/.update-backup/open.jsonl" ]'
  chmod 644 "$PS/.gitignore"; printf '{"no": "kind"}\n{"kind": "line", "file": "x"}\n{"kind": "setting", "text": "one\342\200\250two"}\n{"kind": "cut' >> "$PS/.claude/.update-backup/open.jsonl"; echo "/run" > "$PS/closed.md"; chmod 000 "$PS/closed.md"; sleep 1
  "$TW/update.sh" --force "$PS" < /dev/null > "$WORK/stop2.txt" 2>&1; rc=$?; chmod 644 "$PS/closed.md"
  NOTE_S="$PS/$(sed -n 's/.*Follow \(.*to-finish.md\)$/\1/p' "$WORK/stop2.txt")"
  check "the second run asks what the first one had found" '[ $rc -eq 0 ] && grep -q "OUR WORDS" "$NOTE_S" && grep -q "rules/forge.md., our copy" "$NOTE_S" && grep -q "Close every Claude Code session" "$WORK/stop2.txt" && [ ! -e "$PS/.claude/.update-backup/open.jsonl" ]'
  check "what cannot be read of the first run is set aside and named" 'grep -q "\"no\": \"kind\"" "$PS/.claude/.update-backup/open-damaged.jsonl" && grep -q "open-damaged.jsonl" "$WORK/stop2.txt" && grep -q "^- one" "$NOTE_S"'
  "$TW/update.sh" --force "$PS" < /dev/null > "$WORK/stop3.txt" 2>&1; rm "$NOTE_S"; "$TW/update.sh" --force "$PS" < /dev/null > "$WORK/stop4.txt" 2>&1
  check "the next update names an unfinished file once, until it is deleted" '[ "$(grep -c "earlier update left is not finished: ${NOTE_S#$PS/}" "$WORK/stop3.txt")" = 1 ] && ! grep -q "left is not finished:.*${NOTE_S#$PS/}" "$WORK/stop4.txt"'
  [ "$(id -u)" = 0 ] || check "a file that cannot be read is named and hides nothing" 'grep -q "closed.md: Permission denied" "$WORK/stop2.txt"'
  check "an agent whose template did not change stays byte for byte" '[ "$(sha "$PS/.claude/agents/architect.md")" = "$sum" ] && grep -qxF "$(printf "\140\140\140json")" "$PS/.claude/agents/architect.md"'
  check "a changed agent is backed up" 'ls "$PS"/.claude/.update-backup/*/.claude/agents/db-engineer.md > /dev/null 2>&1 && ! cmp -s "$PS"/.claude/.update-backup/*/.claude/agents/db-engineer.md "$PS/.claude/agents/db-engineer.md"'
  # an agent older than its baseline, as an earlier updater left it
  PO="$WORK/older-project"; cp -R "$P5" "$PO"; echo 1.72.0 > "$PO/.claude/template-version"
  git -C "$TW" show "$(git -C "$TW" log --format=%H -- "$T_DB" | tail -1):$T_DB" | fill /dev/stdin | sed 's/{{[A-Z_]*}}/x/g' > "$PO/.claude/agents/db-engineer.md"
  cp "$PO/.claude/agents/db-engineer.md" "$WORK/older.md"; fill "$TW/$T_DB" > "$PO/.claude/agents/.baseline/db-engineer.md"
  "$TW/update.sh" --force "$PO" < /dev/null > "$WORK/older.txt" 2>&1
  OLDER_AT="$(sed -n '/What is left/,$p' "$WORK/older.txt" | sed -n 's/^ *- \.claude\/agents\/db-engineer\.md, as it was before: //p')"
  check "the list at the end names a file whose older Forge text was replaced, with its copy" \
    '[ -n "$OLDER_AT" ] && cmp -s "$WORK/older.md" "$PO/$OLDER_AT" && ! cmp -s "$WORK/older.md" "$PO/.claude/agents/db-engineer.md" && ! grep -q "Your own texts stayed" "$WORK/older.txt"'
  # Forge from an archive: nothing to compare with
  PA="$WORK/archive-project"; cp -R "$P5" "$PA"; echo 1.72.0 > "$PA/.claude/template-version"; sumA="$(cat "$PA"/.claude/agents/*.md | sha /dev/stdin)"
  "$TPL/update.sh" --force "$PA" < /dev/null > "$WORK/archive.txt" 2>&1; rc=$?
  check "without Forge's history the agents and checklists stay, and the list at the end names them" \
    '[ $rc -eq 0 ] && sed -n "/What is left/,\$p" "$WORK/archive.txt" | grep -q "agents/devops-engineer.md.*: .*no full git history" && sed -n "/What is left/,\$p" "$WORK/archive.txt" | grep -q "checklists: .*no full git history"'
fi

echo "== attribution off in settings.json when CLAUDE.md forbids AI attribution"
P3="$WORK/attribution"; mkdir -p "$P3"
"$TPL/install.sh" "$P3" >/dev/null
printf '# Demo\n\n### Attribution\n\nDo NOT include any AI or Claude attribution in commits. Specifically:\n- No `Co-Authored-By` trailers\n\n### Other\n\ntext\n' > "$P3/CLAUDE.md"
echo '{"permissions": {"allow": ["Read"]}}' > "$P3/.claude/settings.json"
before="$(tree_sum "$P3")"
"$TPL/update.sh" --dry-run "$P3" < /dev/null > "$WORK/attr-dry.txt" 2>&1
check "dry run previews the attribution key" 'grep -q "MERGE (attribution)  .claude/settings.json" "$WORK/attr-dry.txt"'
check "dry run leaves the tree unchanged" '[ "$before" = "$(tree_sum "$P3")" ]'
"$TPL/update.sh" --force "$P3" < /dev/null > "$WORK/attr-add.txt" 2>&1; rc=$?
check "no-attribution CLAUDE.md and no key: key added" '[ $rc -eq 0 ] && [ "$(jq -c .attribution "$P3/.claude/settings.json")" = "{\"commit\":\"\",\"pr\":\"\",\"sessionUrl\":false}" ] && grep -q "Merged: attribution off in .claude/settings.json (CLAUDE.md forbids AI attribution)" "$WORK/attr-add.txt"'
check "other settings keys kept beside the attribution key" '[ "$(jq -c .permissions.allow "$P3/.claude/settings.json")" = "[\"Read\"]" ]'
echo '{"attribution": {"commit": "project trailer"}}' > "$P3/.claude/settings.json"
"$TPL/update.sh" --force "$P3" < /dev/null > "$WORK/attr-kept.txt" 2>&1
check "an existing attribution key is kept" '[ "$(jq -c .attribution "$P3/.claude/settings.json")" = "{\"commit\":\"project trailer\"}" ] && ! grep -q "attribution off" "$WORK/attr-kept.txt"'
printf '# Demo\n\n### Attribution\n\nInclude AI attribution in every commit by appending this trailer.\n' > "$P3/CLAUDE.md"
echo '{"permissions": {"allow": ["Read"]}}' > "$P3/.claude/settings.json"
"$TPL/update.sh" --force "$P3" < /dev/null > "$WORK/attr-allowed.txt" 2>&1
check "a CLAUDE.md that allows attribution: no key added" '[ "$(jq "has(\"attribution\")" "$P3/.claude/settings.json")" = false ] && ! grep -qE "MERGE \(attribution\)|attribution off" "$WORK/attr-allowed.txt"'

echo "== install merges Forge's .gitignore lines"
P4="$WORK/gi"; mkdir -p "$P4"
printf 'node_modules/\nlocal.tmp' > "$P4/.gitignore"
"$TPL/install.sh" "$P4" >/dev/null
check "a project .gitignore without a final newline keeps its last line whole" 'grep -qx "local.tmp" "$P4/.gitignore" && grep -qx ".claude/wip.md" "$P4/.gitignore"'
echo "project note" > "$P4/.claude/memory/note.md"; before4="$(tree_sum "$P4")"
"$TPL/install.sh" "$P4" > "$WORK/again.txt" 2>&1; rc=$?
check "a second install refuses, names update.sh and changes nothing" \
  '[ $rc -eq 1 ] && grep -q "update.sh $P4" "$WORK/again.txt" && [ "$(tree_sum "$P4")" = "$before4" ]'

echo "== install into a project that already has a .claude folder"
P10="$WORK/own"; mkdir -p "$P10/.claude/memory" "$P10/.claude/commands" "$P10/.claude/hooks" "$P10/scripts"
echo '{"permissions":{"allow":["Bash(npm:*)"]}}' > "$P10/.claude/settings.local.json"
echo '{"hooks":{}}' > "$P10/.claude/settings.json"
echo "mine" | tee "$P10/.claude/memory/note.md" "$P10/.claude/commands/release.md" "$P10/.claude/hooks/own.py" "$P10/scripts/own.sh" >/dev/null
echo '{"mcpServers":{"tracker":{"command":"x"},"context7":{"command":"pinned"}},"other":1}' > "$P10/.mcp.json"
own_sum() { (cd "$P10" && cat .claude/settings.local.json .claude/settings.json .claude/memory/note.md .claude/commands/release.md .claude/hooks/own.py scripts/own.sh) | sha /dev/stdin; }
own10="$(own_sum)"
mkdir -p "$TPL/.claude/worktrees/x" "$TPL/.claude/.gate-logs"
echo "developer" | tee "$TPL/.claude/worktrees/x/f" "$TPL/.claude/.gate-logs/f" "$TPL/.claude/settings.local.json" "$TPL/.claude/wip.md" >/dev/null
"$TPL/install.sh" "$P10" >/dev/null
check "the project's settings, memory, commands, hooks and scripts stay" '[ "$(own_sum)" = "$own10" ]'
check "the project's MCP servers stay and Forge's are added" \
  '[ "$(jq -c "[.mcpServers.tracker.command, .mcpServers.context7.command, .other]" "$P10/.mcp.json")" = "[\"x\",\"pinned\",1]" ]'
P11="$WORK/clean"; mkdir -p "$P11"; "$TPL/install.sh" "$P11" >/dev/null
check "the developer's own files of the Forge checkout are not installed" \
  '[ ! -e "$P11/.claude/worktrees" ] && [ ! -e "$P11/.claude/.gate-logs" ] && [ ! -e "$P11/.claude/settings.local.json" ] && [ ! -e "$P11/.claude/wip.md" ] && [ ! -e "$P11/.claude/commands/release.md" ]'
rm -rf "$TPL/.claude/worktrees" "$TPL/.claude/.gate-logs" "$TPL/.claude/settings.local.json" "$TPL/.claude/wip.md"
"$TPL/update.sh" --dry-run "$P11" > "$WORK/complete.txt" 2>&1
check "a fresh install lacks nothing the updater would add or replace" '! grep -qE "ADD |OVERWRITE" "$WORK/complete.txt"'
echo 'not json' > "$P11/.mcp.json"; P12="$WORK/badmcp"; mkdir -p "$P12"; cp "$P11/.mcp.json" "$P12/"
"$TPL/install.sh" "$P12" > "$WORK/badmcp.txt" 2>&1; rc=$?
check "an unreadable .mcp.json is left and named by install" '[ $rc -eq 0 ] && [ "$(cat "$P12/.mcp.json")" = "not json" ] && grep -q "by hand" "$WORK/badmcp.txt"'

echo "== update survives an odd .mcp.json and does not go back silently"
for body in '{}' '{"mcpServers":null}' 'not json'; do
  echo "$body" > "$P11/.mcp.json"; echo "1.72.0" > "$P11/.claude/template-version"
  "$TPL/update.sh" --force "$P11" < /dev/null > "$WORK/mcp.txt" 2>&1; rc=$?
  check "update finishes with .mcp.json = $body" '[ $rc -eq 0 ] && [ "$(cat "$P11/.claude/template-version")" = "$(cat "$TPL/.claude/template-version")" ]'
done
check "an unreadable .mcp.json is left and named by update" '[ "$(cat "$P11/.mcp.json")" = "not json" ] && [ "$(grep -c ".mcp.json: invalid JSON" "$WORK/mcp.txt")" = 2 ]'

echo "== an update names the AGENTS.md files that no session reads, and writes nothing into CLAUDE.md"
mkdir -p "$P11/pkg"; echo "Rule." | tee "$P11/AGENTS.md" "$P11/pkg/AGENTS.md" >/dev/null
printf '{"PROJECT_NAME":"P","SOURCE_ROOT":".","DEFAULT_BRANCH":"main"}\n' > "$P11/.claude/project-config.json"
agents_update() { rm -rf "$P11/.claude/.update-backup"; echo "1.84.0" > "$P11/.claude/template-version"; "$TPL/update.sh" --force "$P11" < /dev/null > "$WORK/agents.txt" 2>&1; }
agents_update
check "no CLAUDE.md: Claude Code reads AGENTS.md by itself, nothing is said" '! grep -q "AGENTS.md  " "$WORK/agents.txt"'
echo "# Mine" > "$P11/CLAUDE.md"; cp "$P11/CLAUDE.md" "$WORK/mine.md"; agents_update
check "the case and the line are named, in the plan and in what is left" '[ "$(grep -c "on a line of its own: @AGENTS.md$" "$WORK/agents.txt")" = 1 ] && grep -q "does not read 1 such file(s) in folders" "$WORK/agents.txt" && grep -q "on a line of its own: @AGENTS.md$" "$P11"/.claude/.update-backup/*/to-finish.md'
check "CLAUDE.md gets no import by itself" '! grep -q "@AGENTS.md" "$P11/CLAUDE.md" && [ ! -e "$P11/pkg/CLAUDE.md" ]'
printf '\n## Project Instructions\n\n@AGENTS.md\n' >> "$P11/CLAUDE.md"; echo "@AGENTS.md" > "$P11/pkg/CLAUDE.md"; agents_update
check "once imported nothing is said, and the update keeps the line" '! grep -q "AGENTS.md  " "$WORK/agents.txt" && [ "$(grep -c "^@AGENTS.md$" "$P11/CLAUDE.md")" = 1 ]'
rm -rf "$P11/CLAUDE.md" "$P11/AGENTS.md" "$P11/pkg" "$P11/.claude/project-config.json"

echo "== the MCP servers Forge starts have exact versions, and an update raises only Forge's own entry"
check "no server of .mcp.json and no script starts a package without an exact version" \
  '[ -z "$(jq -r ".mcpServers[].args[]" "$TPL/.mcp.json" | grep "^[^-]" | grep -vE "@[0-9]+\.[0-9]+\.[0-9]+$")" ] && grep -qE "chrome-devtools-mcp@[0-9]+\.[0-9]+\.[0-9]+ " "$TPL/scripts/chrome-devtools-mcp.sh" && ! git -C "$REPO" grep -nE "@latest" -- .mcp.json scripts .claude ":!.claude/template-manifest.json" ":!.claude/commands/release.md"'
check "the manifest lists every entry of .mcp.json that an earlier commit shipped" \
  '(cd "$REPO" && for c in $(git log --format=%h -- .mcp.json); do git show "$c:.mcp.json"; done) | jq -es --slurpfile now "$TPL/.mcp.json" --slurpfile m "$TPL/.claude/template-manifest.json" "[.[].mcpServers.context7 | select(. != \$now[0].mcpServers.context7)] - \$m[0].mergeFiles.files[\".mcp.json\"].replaces.context7 == []" >/dev/null'
now7="$(jq -Sc .mcpServers.context7 "$TPL/.mcp.json")"
mcp_update() { echo "$1" > "$P11/.mcp.json"; echo "1.84.0" > "$P11/.claude/template-version"; "$TPL/update.sh" --force "$P11" < /dev/null > "$WORK/mcp.txt" 2>&1; }
mcp_update '{"mcpServers":{"own":{"command":"x"},"context7":{"args":["-y","@upstash/context7-mcp@latest"],"command":"npx"}},"other":1}'
check "Forge's old entry is replaced, the project's others stay" '[ "$(jq -Sc .mcpServers.context7 "$P11/.mcp.json")" = "$now7" ] && [ "$(jq -c "[.mcpServers.own.command, .other]" "$P11/.mcp.json")" = "[\"x\",1]" ] && ! grep -q "MCP SERVER" "$WORK/mcp.txt"'
for own7 in '{"command":"npx","args":["-y","@upstash/context7-mcp@3.0.0"]}' '{"type":"http","url":"https://mcp.example.com"}' '{"command":"npx","args":["-y","@upstash/context7-mcp@latest"],"env":{"A":"b"}}'; do
  mcp_update "{\"mcpServers\":{\"context7\":$own7}}"
  check "an entry the project changed is left and named: $own7" '[ "$(jq -Sc .mcpServers.context7 "$P11/.mcp.json")" = "$(jq -Sc . <<< "$own7")" ] && [ "$(grep -c "MCP SERVER  .mcp.json has its own entry .context7" "$WORK/mcp.txt")" = 1 ]'
done
echo "99.0.0" > "$P11/.claude/template-version"; before11="$(tree_sum "$P11")"
"$TPL/update.sh" "$P11" < /dev/null > "$WORK/back.txt" 2>&1; rc=$?
check "an older checkout does not take a newer project back" '[ $rc -eq 1 ] && [ "$(tree_sum "$P11")" = "$before11" ] && grep -q "git pull" "$WORK/back.txt"'
echo "1.72.0" > "$P11/.claude/template-version"; rm -rf "$P11/.claude/templates"; echo "a file in the way" > "$P11/.claude/templates"
"$TPL/update.sh" --force "$P11" < /dev/null > "$WORK/stopped.txt" 2>&1; rc=$?
check "an update that stops midway says so and keeps the old version marker" \
  '[ $rc -ne 0 ] && grep -q "stopped before it finished" "$WORK/stopped.txt" && [ "$(cat "$P11/.claude/template-version")" = "1.72.0" ]'

echo "== recorded local edits, leftovers and hook hints"
TG="$WORK/tagged"; cp -R "$TPL" "$TG"; cp "$REPO/.claude/hooks/forge/settings-hooks.json" "$TG/.claude/hooks/forge/"; G="git -C $TG -c user.name=t -c user.email=t@t"
echo "an old command" > "$TG/.claude/commands/audit.md"
$G init -q && $G add -A && $G commit -qm old && $G tag "v$(cat "$TG/.claude/template-version")"
P13="$WORK/kept"; mkdir -p "$P13"; "$TG/install.sh" "$P13" >/dev/null; from="$(cat "$P13/.claude/template-version")"
rm "$TG/.claude/commands/audit.md"
F13=".claude/storage-rules.md"; O13=".claude/commands/_recovery.md"; X13=".claude/commands/_writing.md"
for f in "$F13" "$O13" "$X13"; do printf '\nPROJECT LINE\n' >> "$P13/$f"; done
sed -i.bak 's/^- \*\*A gate report\*\*/- **PROJECT TEXT**/' "$P13/$X13"; rm "$P13/$X13.bak"
printf '# kept on purpose\n%s\n%s\n' "$F13" "$X13" > "$P13/.claude/forge-local-edits"
bump() { sed -i.bak "s/\"version\": \"[^\"]*\"/\"version\": \"$1\"/" "$TG/.claude/template-manifest.json"; rm -f "$TG/.claude/template-manifest.json.bak"; echo "$1" > "$TG/.claude/template-version"; "$TG/update.sh" --write-checksums >/dev/null; $G add -A; $G commit -qm "$1"; $G tag "v$1"; }
{ echo "TEMPLATE LINE"; cat "$TG/$F13"; } > "$WORK/t" && cat "$WORK/t" > "$TG/$F13"
sed -i.bak 's/^- \*\*A gate report\*\*/- **TEMPLATE TEXT**/' "$TG/$X13"; rm "$TG/$X13.bak"; echo "TEMPLATE LINE" >> "$TG/$O13"
bump 90.0.0
echo "an old command" > "$P13/.claude/commands/audit.md"; echo "my own" > "$P13/.claude/commands/verify.md"
"$TG/update.sh" --dry-run "$P13" > "$WORK/keep-dry.txt" 2>&1
check "the dry run announces a recorded local edit and names the list for the others" \
  'grep -q "KEEP (recorded local edit, three-way merge)  $F13" "$WORK/keep-dry.txt" && grep -q "forge-local-edits to keep it)  $O13" "$WORK/keep-dry.txt"'
"$TG/update.sh" --force "$P13" < /dev/null > "$WORK/keep.txt" 2>&1; rc=$?
check "a recorded edit is merged with the update" '[ $rc -eq 0 ] && grep -q "^TEMPLATE LINE" "$P13/$F13" && grep -q "^PROJECT LINE" "$P13/$F13"'
check "an edit that is not recorded is overwritten and backed up" '! grep -q "PROJECT LINE" "$P13/$O13" && grep -q "PROJECT LINE" "$P13"/.claude/.update-backup/*/"$O13"'
check "a recorded edit that conflicts stays, with the attempt and the new text saved" \
  'grep -q "PROJECT TEXT" "$P13/$X13" && ! grep -q "TEMPLATE TEXT" "$P13/$X13" && grep -q "<<<<<<<" "$P13"/.claude/.update-backup/*/conflicts/"$X13" && grep -q "TEMPLATE TEXT" "$P13"/.claude/.update-backup/*/conflicts/"$X13".baseline'
check "an unedited file of a removed command is cleared after a hand-made update" '[ ! -e "$P13/.claude/commands/audit.md" ] && grep -q "my own" "$P13/.claude/commands/verify.md"'
{ echo "SECOND TEMPLATE LINE"; cat "$TG/$X13"; } > "$WORK/t" && cat "$WORK/t" > "$TG/$X13"
bump 91.0.0
rm -rf "$P13/.claude/.update-backup"; "$TG/update.sh" --force "$P13" < /dev/null > "$WORK/keep2.txt" 2>&1
check "the next update merges a file left in conflict from its old text: the missed change is offered again" \
  'grep -q "PROJECT TEXT" "$P13/$X13" && grep -q "TEMPLATE TEXT" "$P13"/.claude/.update-backup/*/conflicts/"$X13" && grep -q "SECOND TEMPLATE LINE" "$P13"/.claude/.update-backup/*/conflicts/"$X13"'
check "a merged edit survives the next update" 'grep -q "^PROJECT LINE" "$P13/$F13" && grep -q "^TEMPLATE LINE" "$P13/$F13"'
# an edit removed and added again must not be merged from the text of an old update
top() { sed -i.bak "1s/.*/# $1/" "$TG/$F13"; rm "$TG/$F13.bak"; }
P14="$WORK/again"; mkdir -p "$P14"; "$TG/install.sh" "$P14" >/dev/null; printf '  \n%s  \n' "$F13" > "$P14/.claude/forge-local-edits"
printf "\nPROJECT LINE\n" >> "$P14/$F13"; top two; bump 92.0.0; "$TG/update.sh" --force "$P14" < /dev/null >/dev/null 2>&1
cp "$TG/$F13" "$P14/$F13"; top three; bump 93.0.0; "$TG/update.sh" --force "$P14" < /dev/null >/dev/null 2>&1
printf "\nPROJECT LINE\n" >> "$P14/$F13"; top two; bump 94.0.0; "$TG/update.sh" --force "$P14" < /dev/null >/dev/null 2>&1
check "an edit removed and added again still gets a template line that returned" '[ "$(head -1 "$P14/$F13")" = "# two" ] && grep -q "^PROJECT LINE" "$P14/$F13"'
# a base that is not known: the file waits, also in the update after
rm "$P14/.claude/template-version"; rm -rf "$P14/.claude/.baseline"; top five; bump 95.0.0
"$TG/update.sh" --force "$P14" < /dev/null > "$WORK/nobase1.txt" 2>&1; echo "TAIL" >> "$TG/$F13"; bump 96.0.0
"$TG/update.sh" --force "$P14" < /dev/null > "$WORK/nobase2.txt" 2>&1
check "an update missed for want of a base is not reported as merged later" \
  'grep -q "Not merged: $F13" "$WORK/nobase1.txt" && grep -q "Not merged: $F13" "$WORK/nobase2.txt" && ! grep -q "Kept your edit" "$WORK/nobase2.txt" && grep -q "^PROJECT LINE" "$P14/$F13"'
{ cat "$TG/$F13"; printf "\nPROJECT LINE\n"; } > "$P14/$F13"; cp "$TG/$F13" "$P14/.claude/.baseline/$F13"; top seven; bump 97.0.0
"$TG/update.sh" --force "$P14" < /dev/null > "$WORK/nobase3.txt" 2>&1
check "merged by hand with its baseline saved, the file follows updates again" '[ "$(head -1 "$P14/$F13")" = "# seven" ] && grep -q "^PROJECT LINE" "$P14/$F13" && [ ! -e "$P14/.claude/.baseline/$F13.unmerged" ]'
cat > "$P13/.claude/settings.json" <<'JSON'
{"hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": "python3 .claude/hooks/conductor-start.py"}]}], "PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "python3 .claude/hooks/push-guard.py"}]}],
 "PostToolUse": [{"matcher": "Edit|Write", "hooks": [{"type": "command", "async": true, "command": "python3 .claude/hooks/web-typecheck.py"},
  {"type": "command", "async": true, "command": "npx prettier --write x"}]}, {"matcher": "Bash", "hooks": [{"type": "command", "async": true, "command": "log.sh"}]},
  {"matcher": "*", "hooks": [{"type": "command", "async": true, "command": "npx tsc --noEmit"}]}, {"matcher": "Edit", "hooks": [{"type": "command", "async": true, "command": "git checkout -- build/"}]}]}}
JSON
"$TG/update.sh" --dry-run "$P13" > "$WORK/hints.txt" 2>&1
check "a local copy of a Forge hook: the hint names the tools its matcher misses" 'grep "DUPLICATE" "$WORK/hints.txt" | grep -q "add to its matcher: Monitor"'
check "a silent background check behind a script of the project is found too" \
  '[ "$(grep -c "IDLE HOOK" "$WORK/hints.txt")" = 2 ] && grep "IDLE HOOK" "$WORK/hints.txt" | grep -q "web-typecheck.py" && ! grep -q "git checkout" "$WORK/hints.txt"'
check "a local copy of a hook without a matcher is reported" 'grep "DUPLICATE" "$WORK/hints.txt" | grep -q "conductor-start.py"'

echo "== Forge's rules move out of CLAUDE.md"
RULES_REF="${RULES_REF:-6718c21}"   # v1.81.2: CLAUDE.md still held them
TH="$WORK/history"; git clone -q "$REPO" "$TH"; cp -R "$TPL/." "$TH/"; cp "$REPO/.claude/hooks/forge/settings-hooks.json" "$TH/.claude/hooks/forge/"
echo 98.0.0 > "$TH/.claude/template-version"; sed -i.bak 's/"version": "[^"]*"/"version": "98.0.0"/' "$TH/.claude/template-manifest.json"; rm "$TH/.claude/template-manifest.json.bak"
"$TH/update.sh" --write-checksums >/dev/null
OLDT="$WORK/oldrules"; mkdir -p "$OLDT"; (cd "$REPO" && git archive "$RULES_REF") | (cd "$OLDT" && tar xf -)
rules_project() {   # $1 a directory: an install of the old version as the wizard leaves it, in wrapper mode
  mkdir -p "$1/.claude/.baseline"; "$OLDT/install.sh" "$1" >/dev/null
  perl -ne 'print qq("$1": "value of $1",\n) while /\{\{([A-Z_]+)\}\}/g' "$OLDT/.claude/templates/CLAUDE.template.md" | sort -u \
    | { echo '{'; cat; echo '"DEFAULT_BRANCH": "main"}'; } | jq '.SOURCE_ROOT = "client-app"' > "$1/.claude/project-config.json"
  fill_claude "$OLDT" "$1" > "$1/CLAUDE.md"; cp "$1/CLAUDE.md" "$1/.claude/.baseline/CLAUDE.md"
}
fill_claude() { CFG="$2/.claude/project-config.json" perl -MJSON::PP -0pe 'BEGIN { local $/; open F, "<", $ENV{CFG}; $c = decode_json(<F>) } s/\{\{([A-Z_]+)\}\}/$c->{$1}/g' "$1/.claude/templates/CLAUDE.template.md"; }
PR="$WORK/rules-clean"; rules_project "$PR"; beforeR="$(tree_sum "$PR")"
"$TH/update.sh" --dry-run "$PR" < /dev/null > "$WORK/rules-dry.txt" 2>&1
check "the dry run lists the parts that move and changes nothing" \
  'grep -q "MOVE (now in .claude/rules/forge.md)  CLAUDE.md: Key Rules → Never" "$WORK/rules-dry.txt" && ! grep -q "KEEP (you" "$WORK/rules-dry.txt" && [ "$(tree_sum "$PR")" = "$beforeR" ]'
"$TH/update.sh" --force "$PR" < /dev/null > "$WORK/rules-up.txt" 2>&1; rc=$?
check "an unedited CLAUDE.md becomes the new template, its baseline too" \
  '[ $rc -eq 0 ] && [ "$(fill_claude "$TH" "$PR")" = "$(cat "$PR/CLAUDE.md")" ] && [ "$(cat "$PR/CLAUDE.md")" = "$(cat "$PR/.claude/.baseline/CLAUDE.md")" ] && cmp -s "$TH/.claude/rules/forge.md" "$PR/.claude/rules/forge.md"'
check "nothing is left to do by hand, and the old file is backed up" '! grep -qE "to-finish.md" "$WORK/rules-up.txt" && grep -q "^## Key Rules" "$PR"/.claude/.update-backup/*/CLAUDE.md'
sumR="$(sha "$PR/CLAUDE.md")"; "$TH/update.sh" --force "$PR" < /dev/null > "$WORK/rules-up2.txt" 2>&1
check "a second update changes nothing" '[ "$(sha "$PR/CLAUDE.md")" = "$sumR" ] && ! grep -q "rules moved from CLAUDE.md" "$WORK/rules-up2.txt"'
PH="$WORK/rules-refused"; rules_project "$PH"; sumH="$(sha "$PH/CLAUDE.md")"; cp "$PH/.claude/project-config.json" "$WORK/whole.json"
jq 'del(.PROJECT_NAME)' "$WORK/whole.json" > "$PH/.claude/project-config.json"
"$TH/update.sh" --force "$PH" < /dev/null > "$WORK/refused1.txt" 2>&1
check "a CLAUDE.md refused for a missing value is not half done" '[ "$(sha "$PH/CLAUDE.md")" = "$sumH" ] && grep -q "CLAUDE.md: unresolved placeholders" "$WORK/refused1.txt"'
cp "$WORK/whole.json" "$PH/.claude/project-config.json"; "$TH/update.sh" --force "$PH" < /dev/null > "$WORK/refused2.txt" 2>&1
check "after the repair no rule counts as deleted by the project" '[ "$(cat "$PH/CLAUDE.md")" = "$(cat "$PR/CLAUDE.md")" ] && ! grep -q "Follow .*to-finish.md" "$WORK/refused2.txt"'
# a stop after the file and before its baseline
fill_claude "$OLDT" "$PH" > "$PH/.claude/.baseline/CLAUDE.md"; "$TH/update.sh" --force "$PH" < /dev/null > "$WORK/refused3.txt" 2>&1
check "nor after a stop between the file and its baseline" '[ "$(cat "$PH/CLAUDE.md")" = "$(cat "$PR/CLAUDE.md")" ] && ! grep -q "Follow .*to-finish.md" "$WORK/refused3.txt"'
PE="$WORK/rules-edited"; rules_project "$PE"
perl -i -pe 's/^5\. \*\*Never guess\*\*.*/5. **Never guess** OUR WORDS/; s/^## References/## Deploy\n\nOUR SECTION\n\n## References/' "$PE/CLAUDE.md"
perl -0 -i -pe 's/## Prompts for Agents.*?(?=\n## )//s' "$PE/CLAUDE.md"
# and a checklist where TR-31 is the project's own and TR-40 holds the first half of Forge's text for it
awk '/^- \*\*TR-31\*\* /{n=split($0,w," "); s="- **TR-40**"; for(i=3;i<=n/2;i++) s=s" "w[i]; print "- **TR-31** Ledger totals add up. — escape PROJ-1/E1"; print s" — escape PROJ-1/E2"; next} {print}' \
  "$TH/.claude/checklists/task-review.md" > "$PE/.claude/checklists/task-review.md"
echo "OUR RULE" > "$WORK/team.md"; mkdir -p "$PE/.claude/rules"; cp "$WORK/team.md" "$PE/.claude/rules/team.md"
"$TH/update.sh" --force "$PE" < /dev/null > "$WORK/rules-ed.txt" 2>&1; rc=$?
check "the project's lines stay, Forge's rules leave, no conflict mark" \
  '[ $rc -eq 0 ] && grep -q "^5\. \*\*Never guess\*\* OUR WORDS" "$PE/CLAUDE.md" && ! grep -q "Never modify outside scope" "$PE/CLAUDE.md" && grep -q "OUR SECTION" "$PE/CLAUDE.md" && ! grep -q "^### Always" "$PE/CLAUDE.md" && ! grep -q "^## Session Continuity" "$PE/CLAUDE.md" && ! grep -qE "^(<<<<<<<|>>>>>>>)" "$PE/CLAUDE.md"'
NOTE_E="$(sed -n 's/.*Follow \(.*to-finish.md\)$/\1/p' "$WORK/rules-ed.txt")"
check "one file holds the changed rule beside Forge's, the deleted part and the checklist pair, under one question" \
  '[ -n "$NOTE_E" ] && [ "$(grep -c "^## .*One question" "$PE/$NOTE_E")" = 1 ] && grep -A1 "^- ours: 5. \*\*Never guess\*\* OUR WORDS" "$PE/$NOTE_E" | grep -q "^- Forge.s: 5. \*\*Never guess\*\* — " && grep -q "^- When a Forge command gives an agent" "$PE/$NOTE_E" && grep -q "^TR-31 TR-40$" "$PE/$NOTE_E"'
check "the report ends with one numbered list" \
  '[ "$(grep -c "What is left for you" "$WORK/rules-ed.txt")" = 1 ] && tail -1 "$WORK/rules-ed.txt" | grep -q "^  [0-9]\. Look at the changes" && [ "$(grep -c "to-finish.md" "$WORK/rules-ed.txt")" = 1 ]'
check "the project's own rules file is not touched" 'cmp -s "$WORK/team.md" "$PE/.claude/rules/team.md"'
sumE="$(sha "$PE/CLAUDE.md")"; echo "edited" >> "$PE/.claude/rules/forge.md"; "$TH/update.sh" --force "$PE" < /dev/null > "$WORK/rules-ed2.txt" 2>&1
check "the next update changes nothing in CLAUDE.md and does not ask again; the edited forge.md is named" '[ "$(sha "$PE/CLAUDE.md")" = "$sumE" ] && NOTE_E2="$(sed -n "s/.*Follow \(.*to-finish.md\)$/\1/p" "$WORK/rules-ed2.txt")" && ! grep -q "OUR WORDS" "$PE/$NOTE_E2" && grep -q "forge.md., our copy: " "$PE/$NOTE_E2"'
check "an edited forge.md is replaced, with a backup" 'cmp -s "$TH/.claude/rules/forge.md" "$PE/.claude/rules/forge.md" && grep -q "^edited" "$PE"/.claude/.update-backup/*/.claude/rules/forge.md'
rm "$PE/.claude/rules/forge.md"; git -C "$PE" init -q; echo ".claude/rules/" >> "$PE/.gitignore"
"$TH/update.sh" --force "$PE" < /dev/null > "$WORK/rules-ign.txt" 2>&1
check "a missing forge.md comes back, and an ignore rule over it is named" '[ -s "$PE/.claude/rules/forge.md" ] && grep -q "Git ignores .claude/rules/forge.md" "$WORK/rules-ign.txt"'
keptC="$(cat "$PE/constitution.md" 2>/dev/null || true)"; printf '# C\n\n## 5. Domain Rules [project-specific]\n\n- An order has one owner.\n' > "$PE/constitution.md"; echo 1.83.0 > "$PE/.claude/template-version"; sumC="$(sha "$PE/constitution.md")"
"$TH/update.sh" --force "$PE" < /dev/null > "$WORK/rules-ign2.txt" 2>&1
check "a constitution with business rules is left alone, and nothing is asked for them" '[ "$(sha "$PE/constitution.md")" = "$sumC" ] && ! grep -qi "move-rules\|business rules\|constitution.md" "$WORK/rules-ign2.txt"'
printf '%s\n' "$keptC" > "$PE/constitution.md"
check "the ignore rule is named once, not on every update" '! grep -q "Git ignores" "$WORK/rules-ign2.txt"'
# every part of the rules delivery is registered once after an update
P15="$WORK/parts"; mkdir -p "$P15"; "$TH/install.sh" "$P15" > /dev/null
jq '{hooks: (.hooks | .SubagentStart[0].hooks |= .[:12] | .SubagentStart += [{hooks: [{type: "command", command: "own.sh"}]}])}' \
  "$TH/.claude/hooks/forge/settings-hooks.json" > "$P15/.claude/settings.json"
"$TH/update.sh" --force "$P15" < /dev/null > "$WORK/parts.txt" 2>&1
check "twelve registered parts become fifteen, in order, and the project's own hook stays" \
  '[ "$(jq -r "[.hooks.SubagentStart[].hooks[].command | select(contains(\"rules-inject.py\")) | capture(\"part (?<n>[0-9]+) \").n] | join(\" \")" "$P15/.claude/settings.json")" = "1 2 3 4 5 6 7 8 9 10 11 12 13 14 15" ] && [ "$(jq "[.hooks.SubagentStart[].hooks[] | select(.command == \"own.sh\")] | length" "$P15/.claude/settings.json")" = 1 ]'
PO="$WORK/rules-own"; mkdir -p "$PO/.claude/rules"; echo "OURS" > "$PO/.claude/rules/forge.md"
"$TH/install.sh" "$PO" > "$WORK/rules-own.txt"; rc=$?
check "install stops before a project's own forge.md, with nothing written" '[ $rc -eq 1 ] && grep -q "Rename yours" "$WORK/rules-own.txt" && [ "$(cat "$PO/.claude/rules/forge.md")" = OURS ] && [ ! -e "$PO/scripts" ]'
PI="$WORK/rules-ignored"; mkdir -p "$PI"; git -C "$PI" init -q; echo ".claude/" > "$PI/.gitignore"
"$TH/install.sh" "$PI" > "$WORK/rules-inst.txt"
check "install names an ignore rule over forge.md" 'grep -q "git ignores .claude/rules/forge.md" "$WORK/rules-inst.txt"'

echo "== wrapper install"
P5="$WORK/wrap"; mkdir -p "$P5/inner/.git"
"$TPL/install.sh" --wrapper "$P5" inner >/dev/null
check "wrapper install adds Forge lines and the inner folder" 'grep -qx "inner/" "$P5/.gitignore" && grep -qx ".claude/wip.md" "$P5/.gitignore"'
for spelling in ./apps/shop apps//shop "apps/my shop/"; do
  P5B="$WORK/wrapper-spelling"; rm -rf "$P5B"; name="$(basename "$spelling")"; mkdir -p "$P5B/apps/$name"
  git -C "$P5B" init -q; git -C "$P5B/apps/$name" init -q; touch "$P5B/apps/$name/f"
  "$TPL/install.sh" --wrapper "$P5B" "$spelling" >/dev/null
  check "the source folder written as '$spelling' is ignored" 'git -C "$P5B" check-ignore -q "apps/$name/f"'
done
TPL2="$WORK/template-nogi"; cp -R "$TPL" "$TPL2"; rm -f "$TPL2/.gitignore"
P6="$WORK/nogi"; mkdir -p "$P6"
"$TPL2/install.sh" "$P6" >/dev/null 2>&1; rc=$?
check "an install from a template without .gitignore succeeds" '[ $rc -eq 0 ] && [ -f "$P6/.claude/storage-rules.md" ]'

echo "== update migrates a Python project without a type check command"
P7="$WORK/py"; mkdir -p "$P7"
"$TPL/install.sh" "$P7" >/dev/null
printf '# Demo\n\n**Name**: demo\n**Language**: Python\n' > "$P7/CLAUDE.md"
skip_n() { sed -n "s/.*SKIP  \([0-9]*\) project-owned.*/\1/p" "$1"; }
"$TPL/update.sh" --dry-run "$P7" < /dev/null > "$WORK/py-dry0.txt" 2>&1
mkdir -p "$P7/audits"; echo x > "$P7/audits/2026-01-01.md"; echo '{}' > "$P7/.claude/quality-profile.json"
"$TPL/update.sh" --dry-run "$P7" < /dev/null > "$WORK/py-dry.txt" 2>&1
check "project-owned SKIP counts quality-profile.json and audits/" '[ "$(skip_n "$WORK/py-dry.txt")" = "$(( $(skip_n "$WORK/py-dry0.txt") + 2 ))" ]'
"$TPL/update.sh" --force "$P7" < /dev/null > "$WORK/py-up.txt" 2>&1
check "Python fallback type check is N/A" '[ "$(jq -r .TYPE_CHECK_COMMAND "$P7/.claude/project-config.json")" = "N/A" ]'
check "default attribution is the wizard text" 'jq -r .COMMIT_ATTRIBUTION "$P7/.claude/project-config.json" | grep -q "Claude-Session"'

echo "== update restores and refreshes .claude/templates"
P9="$WORK/templates"; mkdir -p "$P9"
"$TPL/install.sh" "$P9" >/dev/null
rm -rf "$P9/.claude/templates/agents"; echo "old text" > "$P9/.claude/templates/constitution.template.md"
echo "1.0.0" > "$P9/.claude/template-version"
"$TPL/update.sh" --force "$P9" < /dev/null > "$WORK/templates-up.txt" 2>&1
check "deleted agent templates come back" '[ -f "$P9/.claude/templates/agents/architect.template.md" ]'
check "an old constitution template is refreshed" 'cmp -s "$TPL/.claude/templates/constitution.template.md" "$P9/.claude/templates/constitution.template.md"'

echo "== update removes the files the manifest lists as removed, once"
P8="$WORK/removed"; mkdir -p "$P8"
"$TPL/install.sh" "$P8" >/dev/null
P8_VERSION="$(cat "$P8/.claude/template-version")"
C="$P8/.claude/commands"
echo "old a" > "$C/old-a.md"; echo "old b" > "$C/old-b.md"; echo "old c" > "$C/old-c.md"
echo "keep" > "$C/keep-me.md"; echo "mine" > "$C/my-cmd.md"
printf '%s  .claude/commands/old-a.md\n%s  .claude/commands/old-b.md\n' "$(sha "$C/old-a.md")" \
  0000000000000000000000000000000000000000000000000000000000000000 >> "$P8/.claude/template-checksums"
cat > "$P8/.claude/quality-profile.json" <<'JSON'
{"ratchets": [], "enforcementMap": {"doc": "docs/map.md", "lintConfigs": [".eslintrc"],
 "gateFiles": [".claude/checklists/*.md", ".claude/commands/old-a.md", ".claude/commands/old-c.md"]}}
JSON
cat > "$P8/.claude/project-config.json" <<'JSON'
{"DEFAULT_BRANCH": "main", "WRAPPER_MODE_SECTION": "Run /old-a, then /old-b; specs/x/old-a.md and /old-a.md stay."}
JSON
mkdir -p "$P8/docs"; echo "Use /old-a, then /old-c." > "$P8/docs/guide.md"
TPL3="$WORK/template-removed"; cp -R "$TPL" "$TPL3"
mkdir -p "$TPL3/.claude/commands/frg" && echo "new a" > "$TPL3/.claude/commands/frg/a.md" && echo "new b" > "$TPL3/.claude/commands/frg/b.md"
jq --arg v "$P8_VERSION" '.version = "9.9.9"
  | .templateOwned.patterns += [".claude/commands/frg/a.md", ".claude/commands/frg/b.md"]
  | .removed.files = [
      {"path": ".claude/commands/old-a.md", "removedBy": "9.9.9", "movedTo": ".claude/commands/frg/a.md"},
      {"path": ".claude/commands/old-b.md", "removedBy": "9.9.9", "movedTo": ".claude/commands/frg/b.md"},
      {"path": ".claude/commands/old-c.md", "removedBy": "9.9.9"},
      {"path": ".claude/commands/keep-me.md", "removedBy": $v}]' \
  "$TPL3/.claude/template-manifest.json" > "$WORK/m.json" && mv "$WORK/m.json" "$TPL3/.claude/template-manifest.json"
echo 9.9.9 > "$TPL3/.claude/template-version"
(cd "$TPL3" && ./update.sh --write-checksums >/dev/null)
qp_rest() { jq -c 'del(.enforcementMap.gateFiles)' "$1"; }
qp_rest_before="$(qp_rest "$P8/.claude/quality-profile.json")"
before8="$(tree_sum "$P8")"
echo n | "$TPL3/update.sh" "$P8" > "$WORK/rm-abort.txt" 2>&1
check "answering N removes nothing and migrates nothing" '[ "$before8" = "$(tree_sum "$P8")" ]'
"$TPL3/update.sh" --dry-run "$P8" < /dev/null > "$WORK/rm-dry.txt" 2>&1
check "dry run removes nothing" '[ "$before8" = "$(tree_sum "$P8")" ]'
check "dry run lists an unedited removed file" 'grep -qF "REMOVE  .claude/commands/old-a.md  (now .claude/commands/frg/a.md)" "$WORK/rm-dry.txt"'
check "dry run lists an edited removed file for backup" 'grep -qF "REMOVE (local edit → backup)  .claude/commands/old-b.md" "$WORK/rm-dry.txt"'
check "dry run lists a removed file with no recorded checksum for backup" 'grep -qF "REMOVE (local edit → backup)  .claude/commands/old-c.md" "$WORK/rm-dry.txt"'
check "dry run never lists a file the project is new enough to keep, or an unlisted one" '! grep -qE "REMOVE.*(keep-me|my-cmd)" "$WORK/rm-dry.txt"'
check "dry run lists the quality-profile migration" 'grep -qF "MIGRATE (moved command paths)  .claude/quality-profile.json" "$WORK/rm-dry.txt"'
"$TPL3/update.sh" --force "$P8" < /dev/null > "$WORK/rm-up.txt" 2>&1; rc=$?
check "update with removals exits 0" '[ $rc -eq 0 ]'
check "listed files removed" '[ ! -e "$C/old-a.md" ] && [ ! -e "$C/old-b.md" ] && [ ! -e "$C/old-c.md" ]'
check "moved files in place" '[ -f "$C/frg/a.md" ] && [ -f "$C/frg/b.md" ]'
check "a project command and a file the project is new enough to keep stay" '[ -f "$C/my-cmd.md" ] && [ -f "$C/keep-me.md" ]'
B8="$(ls -d "$P8"/.claude/.update-backup/*/ 2>/dev/null | head -1)"
check "every removed file is backed up" '[ -n "$B8" ] && grep -q "old b" "$B8/.claude/commands/old-b.md" && grep -q "old c" "$B8/.claude/commands/old-c.md" && [ -e "$B8/.claude/commands/old-a.md" ]'
check "the file for the user names an edited removed file with its new home" 'grep -q "frg/b.md., our copy: .*old-b.md" "$B8/to-finish.md"'
check "quality-profile: a moved gate path gets its new path, an unmoved one stays" '[ "$(jq -c .enforcementMap.gateFiles "$P8/.claude/quality-profile.json")" = "[\".claude/checklists/*.md\",\".claude/commands/frg/a.md\",\".claude/commands/old-c.md\"]" ]'
check "quality-profile: every other value unchanged" '[ "$(qp_rest "$P8/.claude/quality-profile.json")" = "$qp_rest_before" ]'
check "quality-profile: original backed up" 'grep -qF ".claude/commands/old-a.md" "$B8/.claude/quality-profile.json"'
check "WRAPPER_MODE_SECTION: slash names renamed, paths kept" '[ "$(jq -r .WRAPPER_MODE_SECTION "$P8/.claude/project-config.json")" = "Run /frg:a, then /frg:b; specs/x/old-a.md and /old-a.md stay." ]'
check "a renamed command in the project's own text is listed with its place, the text stays" 'grep -qF -- "- \`docs/guide.md\`: \`/old-a\` → \`/frg:a\` (line 1); \`/old-c\` → gone (line 1)" "$B8/to-finish.md" && [ "$(cat "$P8/docs/guide.md")" = "Use /old-a, then /old-c." ]'
echo "my own old-a" > "$C/old-a.md"
"$TPL3/update.sh" --force "$P8" < /dev/null > "$WORK/rm-up2.txt" 2>&1; rc=$?
check "a second update keeps a file of a removed name the project added later" '[ $rc -eq 0 ] && grep -q "my own old-a" "$C/old-a.md" && ! grep -q "REMOVE" "$WORK/rm-up2.txt"'
bad_manifest() {   # $1 a removed path; prints update.sh's exit code
  local t="$WORK/template-bad"; rm -rf "$t"; cp -R "$TPL3" "$t"
  jq --arg p "$1" '.removed.files = [{"path": $p, "removedBy": "9.9.9"}]' "$t/.claude/template-manifest.json" > "$WORK/m.json" \
    && mv "$WORK/m.json" "$t/.claude/template-manifest.json"
  "$t/update.sh" --dry-run "$P8" < /dev/null > "$WORK/bad.txt" 2>&1; echo $?
}
check "a removed path that Forge still ships stops update" '[ "$(bad_manifest .claude/commands/frg/a.md)" != 0 ] && grep -q "also listed as a file Forge keeps" "$WORK/bad.txt"'
check "a removed path that is project-owned stops update" '[ "$(bad_manifest specs/x.md)" != 0 ]'
check "a removed path with .. stops update" '[ "$(bad_manifest ../outside.md)" != 0 ] && grep -q "plain relative file path" "$WORK/bad.txt"'
check "a removed glob stops update" '[ "$(bad_manifest ".claude/commands/*.md")" != 0 ]'

echo ""
echo "passed: $PASS  failed: $FAIL"
[ "$FAIL" -eq 0 ]
