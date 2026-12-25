#!/usr/bin/env bash
# Run a quality check with its output kept out of the agent's context.
#
# Usage: scripts/forge/gate.sh <name> [-C <dir>] [--reuse] -- <command> [args...]
#   e.g. scripts/forge/gate.sh 003-typecheck -- npx tsc --noEmit
#        scripts/forge/gate.sh 003-lint -C app/packages/web -- npx eslint src
#
# -C runs the command inside <dir>: relative to <project> (the directory that holds scripts/forge/), never to
# the caller's cwd, so a wrapper project runs checks in its source repo whatever directory the session is in.
#
# --reuse: when the same command last passed in the same directory on exactly the same code (code-state.py says what counts;
# in any doubt the command runs), it is not run again: "<name>=0 (not run: ...)" names the run that proves it. Never pass it
# for a run that has to show a test failing.
#
# Full output goes to $FORGE_LOG_DIR/<name>.log (default <project>/.claude/.gate-logs, gitignored;
# <project> is the directory that holds scripts/forge/, so logs stay out of a wrapped source repo).
# Printed: "<name>=<exit> (waited Ns, ran Ns)  (log: <path>)"; on success up to 3 summary lines,
# on failure the first <= 20 error lines (or the last 20 lines when none match).
# Exits with the command's exit code. Read the log further only with a targeted grep.
#
# Heavy commands (builds and test runs) first take one of FORGE_HEAVY_SLOTS machine-wide slots
# (default 2; directories under <git-common-dir>/forge-gate-slots/, shared by every worktree and
# session of the repository; slots of dead processes are reclaimed) and run at lower CPU priority.
#   FORGE_GATE_SLOT_DIR=<dir>        share the slots through <dir> instead (e.g. ~/.cache/forge-gate-slots for
#                                    several clones or projects building on one machine)
#   FORGE_GATE_HEAVY=0|1             override the heavy classification
#   FORGE_GATE_HEAVY_RE=<regex>      override the heavy-command pattern (extended regex)
#   FORGE_HEAVY_SLOTS=<n>            slot count (default 2)
#   FORGE_GATE_MAX_WAIT=<s>          give up waiting for a slot after s seconds and run anyway (default 1800)
#   FORGE_GATE_QOS=utility|background|none   macOS taskpolicy clamp (default utility; nice -n 10 elsewhere)
# One TSV line per gate is appended to $FORGE_LOG_DIR/gate-timing.tsv:
#   ISO time, run directory, gate name, heavy 0/1, waited s, ran s, exit code.
set -uo pipefail

usage() {
  echo "usage: scripts/forge/gate.sh <name> [-C <dir>] [--reuse] -- <command> [args...]" >&2
  exit 2
}

[[ $# -ge 1 && -n "$1" && "$1" != -* && "$1" != */* ]] || usage   # the name is a file name: no slash
name="$1"
shift
project_root="$(cd "$(dirname "$0")/../.." && pwd)"
run_dir="$PWD"
if [[ "${1:-}" == "-C" ]]; then
  [[ $# -ge 2 && -n "$2" ]] || usage
  case "$2" in
    /*) run_dir="$2" ;;
    *) run_dir="$project_root/$2" ;;
  esac
  if [[ ! -d "$run_dir" ]]; then
    echo "gate.sh: -C $2: no such directory ($run_dir)" >&2
    exit 2
  fi
  run_dir="$(cd "$run_dir" && pwd)"
  shift 2
fi
reuse=0
if [[ "${1:-}" == "--reuse" ]]; then
  reuse=1
  shift
fi
[[ $# -ge 2 && "$1" == "--" ]] || usage
shift
log_dir="${FORGE_LOG_DIR:-$project_root/.claude/.gate-logs}"
log="$log_dir/$name.log"
mkdir -p "$log_dir"

# --- heavy classification ---------------------------------------------------------------------
cmd_text="$*"
default_heavy_re='(^|[[:space:]:/])(build|test|tests|e2e|playwright|vitest|jest|pytest|tox|nox|bench)([-:][^[:space:]]+)?([[:space:]]|$)|emulators:(exec|start)|(rspec|cypress|phpunit|nextest)([[:space:]]|$)|dotnet (build|test|publish)|cargo (build|test)|go (build|test)|gradlew?[[:space:]]|mvnw?[[:space:]]|xcodebuild|flutter (build|test)|docker (build|compose)'
heavy_re="${FORGE_GATE_HEAVY_RE:-$default_heavy_re}"
if [[ -n "${FORGE_GATE_HEAVY:-}" ]]; then
  heavy="$FORGE_GATE_HEAVY"
elif [[ "$cmd_text" =~ $heavy_re ]]; then
  heavy=1
else
  heavy=0
fi

# --- a pass on the same code -------------------------------------------------------------------
state="$project_root/scripts/forge/code-state.py"
[[ -f "$state" ]] && command -v python3 >/dev/null 2>&1 || state=""
if [[ "$reuse" == "1" && -n "$state" ]]; then
  if proof="$(python3 "$state" passed --log-dir "$log_dir" --dir "$run_dir" -- "$@" 2>/dev/null)"; then
    echo "$name=0 (not run: the same command passed on exactly the same code, $proof)"
    exit 0
  fi
fi

# --- machine-wide slot semaphore ---------------------------------------------------------------
slot_dir=""
waited=0
release_slot() {
  if [[ -n "$slot_dir" ]]; then
    rm -rf "$slot_dir"
    slot_dir=""
  fi
}
trap release_slot EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

# A slot is stale when its owner pid is dead, or when it has no pid file after a 10 s grace.
slot_is_stale() {
  local d="$1" pid age mtime
  if [[ -f "$d/pid" ]]; then
    pid=$(cat "$d/pid" 2>/dev/null || true)
    [[ -z "$pid" ]] && return 0
    { kill -0 "$pid" 2>/dev/null || ps -p "$pid" >/dev/null 2>&1; } && return 1   # `kill -0` fails for another user's
    return 0
  fi
  # GNU first: `stat -f` there means the file system, and prints it before it fails.
  mtime=$(stat -c %Y "$d" 2>/dev/null || stat -f %m "$d" 2>/dev/null || date +%s)
  age=$(( $(date +%s) - mtime ))
  [[ $age -gt 10 ]]
}

acquire_slot() {
  local root="$1" n="$2" i d
  mkdir -p "$root"
  # A `.reclaim` left by a waiter that was killed in that moment.
  [[ -z "$(find "$root/.reclaim" -maxdepth 0 -mmin +1 2>/dev/null)" ]] || rmdir "$root/.reclaim" 2>/dev/null
  for ((i = 1; i <= n; i++)); do
    d="$root/slot.$i"
    if mkdir "$d" 2>/dev/null; then
      echo $$ >"$d/pid"
      slot_dir="$d"
      return 0
    fi
    # One waiter at a time takes over a stale slot: checking and removing are two steps, and a second waiter would
    # otherwise remove the slot the first one has just made its own.
    if slot_is_stale "$d" && mkdir "$root/.reclaim" 2>/dev/null; then
      slot_is_stale "$d" && rm -rf "$d"
      if mkdir "$d" 2>/dev/null; then
        echo $$ >"$d/pid"
        slot_dir="$d"
        rmdir "$root/.reclaim"
        return 0
      fi
      rmdir "$root/.reclaim"
    fi
  done
  return 1
}

if [[ "$heavy" == "1" ]]; then
  slot_root="${FORGE_GATE_SLOT_DIR:-}"
  if [[ -z "$slot_root" ]]; then
    # Plain --git-common-dir works on every git version; make it absolute ourselves.
    common=$(cd "$project_root" && git rev-parse --git-common-dir 2>/dev/null || true)
    if [[ -n "$common" && "$common" != /* ]]; then
      common="$project_root/$common"
    fi
    if [[ -n "$common" && -d "$common" ]]; then
      slot_root="$common/forge-gate-slots"
    else
      slot_root="${TMPDIR:-/tmp}/forge-gate-slots-$(id -u)"   # not a git repository
    fi
  fi
  if [[ -n "$slot_root" ]]; then
    slots="${FORGE_HEAVY_SLOTS:-2}"
    [[ "$slots" =~ ^[1-9][0-9]*$ ]] || slots=2
    max_wait="${FORGE_GATE_MAX_WAIT:-1800}"
    [[ "$max_wait" =~ ^[0-9]+$ ]] || max_wait=1800
    wait_start=$(date +%s)
    until acquire_slot "$slot_root" "$slots"; do
      if (( $(date +%s) - wait_start >= max_wait )); then
        echo "gate.sh: no free slot after ${max_wait}s; running without one" >&2
        break
      fi
      sleep 3
    done
    waited=$(( $(date +%s) - wait_start ))
  fi
fi

# --- run with lower priority for heavy commands ------------------------------------------------
qos="${FORGE_GATE_QOS:-utility}"
prefix=()
if [[ "$heavy" == "1" && "$qos" != "none" ]]; then
  if command -v taskpolicy >/dev/null 2>&1; then
    prefix=(taskpolicy -c "$qos")
  else
    prefix=(nice -n 10)
  fi
fi

tree=""
if [[ -n "$state" && ( "$heavy" == "1" || "$reuse" == "1" ) ]]; then
  tree="$(python3 "$state" start --log-dir "$log_dir" --name "$name" --dir "$run_dir" -- "$@" 2>/dev/null)" || tree=""
fi
run_start=$(date +%s)
# In the background and waited for, so a signal is handled at once: bash runs a trap only between commands.
(cd "$run_dir" && exec "${prefix[@]+"${prefix[@]}"}" "$@") <&0 >"$log" 2>&1 &   # `<&0`: a background command would otherwise read nothing
child=$!
# The whole tree, children first listed: once a parent is gone its children cannot be found through it.
tree_of() { local p; for p in $(pgrep -P "$1" 2>/dev/null); do tree_of "$p"; done; echo "$1"; }
stop_child() { kill -TERM $(tree_of "$child") 2>/dev/null; wait "$child" 2>/dev/null; }
trap 'stop_child; exit 130' INT
trap 'stop_child; exit 143' TERM
wait "$child"
code=$?
ran=$(( $(date +%s) - run_start ))
release_slot
if [[ -n "$tree" ]]; then
  python3 "$state" record --log-dir "$log_dir" --name "$name" --dir "$run_dir" --exit "$code" --tree "$tree" -- "$@" >/dev/null 2>&1
fi

printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$run_dir" "$name" "$heavy" "$waited" "$ran" "$code" \
  >>"$log_dir/gate-timing.tsv"

echo "$name=$code (waited ${waited}s, ran ${ran}s)  (log: $log)"
if [[ $code -eq 0 ]]; then
  tail -n 40 "$log" \
    | grep -E -i '(passed|failed|skipped|successful|total|tests?[: ]|errors?|warnings?|problems?)' \
    | tail -n 3 | cut -c1-200
else
  matches=$(grep -E -i -m 20 '(error|fail|✘|✗|×|ERR!|not ok|panic)' "$log" | cut -c1-200)
  if [[ -n "$matches" ]]; then
    echo "$matches"
  else
    tail -n 20 "$log" | cut -c1-200
  fi
fi
exit $code
