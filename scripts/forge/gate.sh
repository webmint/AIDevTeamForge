#!/usr/bin/env bash
# Run a quality check with its output kept out of the agent's context.
#
# Usage: scripts/forge/gate.sh <name> [-C <dir>] -- <command> [args...]
#   e.g. scripts/forge/gate.sh 003-typecheck -- npx tsc --noEmit
#        scripts/forge/gate.sh 003-lint -C app/packages/web -- npx eslint src
#
# -C runs the command inside <dir>: relative to <project> (the directory that holds scripts/forge/), never to
# the caller's cwd, so a wrapper project runs checks in its source repo whatever directory the session is in.
#
# Full output goes to $FORGE_LOG_DIR/<name>.log (default <project>/.claude/.gate-logs, gitignored;
# <project> is the directory that holds scripts/forge/, so logs stay out of a wrapped source repo).
# Printed: "<name>=<exit> (waited Ns, ran Ns)  (log: <path>)"; on success up to 3 summary lines,
# on failure the first <= 20 error lines (or the last 20 lines when none match). What ratchet.py says about a count that is
# not simply `ok` is always printed: a warning there passes, and an error line would hide a count that grew.
# Exits with the command's exit code, with one exception. Read the log further only with a targeted grep.
#
# A test command that ends with 0 although no test ran is no pass: "<name>=NOT MEASURED: no test ran (<the runner's line>)", exit 1.
# Only when the output says so in the words of a known runner and nowhere shows a test that ran; what no pattern knows stays what
# the exit code says. Every test skipped: exit 0 and a line. The command itself allows an empty run (`--passWithNoTests` and its
# like): exit 0 and a line.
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
#   ISO time, run directory, gate name, heavy 0/1, waited s, ran s, exit code, and the code the run saw
#   (`code-state.py snapshot`: two fields; `-` and the reason when it cannot be read). The close of a light task and of a fix reads them.
set -uo pipefail

usage() {
  echo "usage: scripts/forge/gate.sh <name> [-C <dir>] -- <command> [args...]" >&2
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

state=(python3 "$project_root/scripts/forge/code-state.py" snapshot)
seen="$("${state[@]}" 2>/dev/null)" || seen=$'-\t'"$("${state[@]}" 2>&1 | tail -n 1 | tr '\t' ' ' | sed 's/^unknown: //')"
[[ "$seen" == *$'\t'?* ]] || seen=$'-\t-'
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

# --- a test command that ran no test --------------------------------------------------------------
# Reads the log, prints "none <the line that says so>", "skipped <n>" or nothing. A test that ran, passed or failed, decides for
# the whole output: one empty package beside others is a pass. The words count wherever they stand in the line, since a tool that
# starts others writes something before them. In doubt nothing is printed.
tests_run() {
  LC_ALL=C awk '
    # the first number in the first part of the line that matches
    function num(re,   part) {
      if (!match(line, re)) return 0
      part = substr(line, RSTART, RLENGTH)
      match(part, /[0-9]+/)
      return substr(part, RSTART, RLENGTH) + 0
    }
    # the first numbers of all parts that match, added
    function sum(re,   rest, part, n) {
      for (rest = line; match(rest, re); rest = substr(rest, RSTART + RLENGTH)) {
        part = substr(rest, RSTART, RLENGTH)
        at = RSTART; long = RLENGTH
        match(part, /[0-9]+/); n += substr(part, RSTART, RLENGTH)
        RSTART = at; RLENGTH = long
      }
      return n + 0
    }
    function most(a, b) { return a > b ? a : b }
    {
      line = $0
      gsub(/\033\[[0-9;]*[A-Za-z]/, "", line); gsub(/\r/, "", line)
      if (line ~ /# SKIP/) next
      if (line ~ /No test(s| files) found, exiting with code 0|(^|[^0-9.])0 passing( |$)|(#|\342\204\271) tests 0 *$|Ran 0 tests in |No tests to run\.|Tests run: 0,|Executed 0 tests|Test run with 0 tests|running 0 tests *$|\[no test files\]|\[no tests to run\]|No test is available in |No test matches the given testcase filter|No tests executed!|No examples found\.|(^|[^0-9.])0 examples, 0 failures|No tasks were executed as part of this run|No projects matched the filters in /) {
        if (zero == "") zero = line
        if (line ~ /\[no tests to run\]/) next
      }
      if (line ~ /[1-9][0-9]* (tests? )?(skipped|pending|todo|ignored)|(skipped|todo)[:= ] *[1-9]/) doubt = 1
      if (line ~ /Tests run: [0-9]+/) {                                           # surefire: a line per class, then the sum; Ant: no sum
        if (line ~ /Time elapsed/) { class += num("run: [0-9]+") - num("Skipped: [0-9]+"); classskipped += num("Skipped: [0-9]+") }
        else { jvm += num("run: [0-9]+") - num("Skipped: [0-9]+"); jvmskipped += num("Skipped: [0-9]+") }
      } else if (line ~ /Executed [0-9]+ tests?, with/) {                         # XCTest: a line per suite, the largest is the sum
        xc = most(xc, num("Executed [0-9]+")); xcskipped = most(xcskipped, num("with [0-9]+ tests? skipped"))
      } else if (line ~ /Test run with [0-9]+ tests?/) { ran += num("with [0-9]+")
      } else if (line ~ /(^|[^A-Za-z])Test .*\) skipped/) { ran--; skipped++        # Swift Testing counts it as run
      } else if (line ~ /Ran [0-9]+ tests? in /) { ran += num("Ran [0-9]+")
      } else if (line ~ /(OK|FAILED) \(.*skipped=[0-9]+/) { ran -= num("skipped=[0-9]+"); skipped += num("skipped=[0-9]+")
      } else if (line ~ /[0-9]+ examples?, [0-9]+ failures?/) { ran += num("[0-9]+ examples?") - num("[0-9]+ pending"); skipped += num("[0-9]+ pending")
      } else if (line ~ /Tests: [0-9]+, Assertions: /) { ran += num("Tests: [0-9]+") - num("Skipped: [0-9]+"); skipped += num("Skipped: [0-9]+")
      } else if (line ~ /Failed: +[0-9]+, Passed: +[0-9]+, Skipped: /) {
        ran += num("Failed: +[0-9]+") + num("Passed: +[0-9]+"); skipped += num("Skipped: +[0-9]+")
      } else if (line ~ /(#|\342\204\271) (pass|fail) [0-9]+ *$/) { ran += num("(pass|fail) [0-9]+ *$")
      } else if (line ~ /(#|\342\204\271) (skipped|todo) [0-9]+ *$/) { skipped += num("(skipped|todo) [0-9]+ *$")
      } else {
        ran += sum("[0-9]+ (tests? )?(x?pass(ed|ing)?|x?fail(ed|ing)?|flaky)") + num("[Pp]assed[:=] *[0-9]+") + num("OK \\([0-9]+")
        if (line ~ /(^|[^A-Za-z0-9])ok[ \t]+[^ \t]+[ \t]+(\(cached\)|[0-9.]+s)/ || line ~ /(^|[^A-Za-z0-9])ok [0-9]+( |$)/ || line ~ /--- (PASS|FAIL): /) ran++
        if (line ~ /Test (Files|Suites):? /) next                                  # skipped files are no skipped tests
        # a count of its own, not one in a list whose other counts are not known
        if (line ~ /Tests:? +[0-9]+ skipped/ || line ~ /(^|[^A-Za-z0-9, ]) *[0-9]+ ((tests? )?skipped( in [0-9.]+s.*|,.* in [0-9.]+s.*)?|pending) *$/) skipped += num("[0-9]+ ((tests? )?skipped|pending)")
        if (line ~ /test result: /) skipped += num("[0-9]+ ignored")
      }
    }
    END {
      ran += xc - xcskipped + most(jvm, class); skipped += xcskipped + most(jvmskipped, classskipped)
      if (ran > 0) exit
      if (skipped > 0) print "skipped " skipped
      else if (zero != "" && !doubt) { sub(/^[ \t]+/, "", zero); print "none " substr(zero, 1, 160) }
    }' "$1"
}
test_re='(^|[^[:alnum:]])(tests?|e2e|vitest|jest|mocha|ava|pytest|unittest|tox|nox|playwright|cypress|phpunit|rspec|nextest)([-:][^[:space:]]+)?([[:space:];&|)]|$)'
empty_ok_re='pass-?with-?no-?tests|fail(ifno|-if-no-)[a-z]*tests=false'
tests_line=""
lower_cmd="$(printf '%s' "$cmd_text" | tr '[:upper:]' '[:lower:]')"
if [[ $code -eq 0 && "$lower_cmd" =~ $test_re ]]; then
  verdict="$(tests_run "$log")"
  case "$verdict" in
    skipped\ *) tests_line="all ${verdict#skipped } tests skipped: nothing is proven by them" ;;
    none\ *)
      if [[ "$lower_cmd" =~ $empty_ok_re ]]; then
        tests_line="no test ran; the command allows that, nothing is proven by it"
      else
        tests_line="$name=NOT MEASURED: no test ran (${verdict#none })"
        code=1
      fi ;;
  esac
fi

printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$run_dir" "$name" "$heavy" "$waited" "$ran" "$code" "$seen" \
  >>"$log_dir/gate-timing.tsv"

echo "$name=$code (waited ${waited}s, ran ${ran}s)  (log: $log)"
count_line='^[^=]+=(NOT MEASURED: |[0-9]+ \((no baseline|baseline [0-9]+, delta [+-]?[0-9]+)\) )'
counts=$(grep -E '^[^=]+=(NOT MEASURED: |[0-9]+ \((no baseline|baseline [0-9]+, delta [+-][0-9]+)\) (GREW|ABOVE BASELINE|LOWER|MISSING))' "$log" | head -n 40 | cut -c1-600)
[[ -z "$counts" ]] || echo "$counts"
[[ -z "$tests_line" ]] || echo "$tests_line"
[[ "$tests_line" != "$name=NOT MEASURED"* ]] || exit 1
if [[ $code -eq 0 ]]; then
  tail -n 40 "$log" | grep -v -E "$count_line" \
    | grep -E -i '(passed|failed|skipped|successful|total|tests?[: ]|errors?|warnings?|problems?)' \
    | tail -n 3 | cut -c1-200
else
  matches=$(grep -v -E "$count_line" "$log" | grep -E -i -m 20 '(error|fail|✘|✗|×|ERR!|not ok|panic)' | cut -c1-200)
  if [[ -n "$matches" ]]; then
    echo "$matches"
  elif [[ -z "$counts" ]]; then
    tail -n 20 "$log" | cut -c1-200
  fi
fi
exit $code
