#!/bin/bash
# Tests for scripts/forge/gate.sh. Run: bash tests/scripts/test_gate.sh
set -uo pipefail

REPO="$(cd "$(dirname "$0")/../.." && pwd)"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
cd "$WORK" && git init -q .
mkdir -p scripts/forge && cp "$REPO/scripts/forge/gate.sh" scripts/forge/
GATE="$WORK/scripts/forge/gate.sh"

PASS=0; FAIL=0
check() { if eval "$2"; then PASS=$((PASS + 1)); echo "  ok    $1"; else FAIL=$((FAIL + 1)); echo "  FAIL  $1"; fi; }

export FORGE_LOG_DIR="$WORK/logs"

out="$("$GATE" ok -- bash -c 'for i in $(seq 1 100); do echo noise $i; done; echo "Tests: 5 passed"')"; rc=$?
check "success exit code" '[ $rc -eq 0 ]'
check "success prints name=0" 'echo "$out" | grep -q "^ok=0 "'
check "success prints the summary line only" 'echo "$out" | grep -q "5 passed" && ! echo "$out" | grep -q "noise 50"'
check "full output in the log" '[ "$(grep -c noise "$FORGE_LOG_DIR/ok.log")" = 100 ]'

out="$("$GATE" bad -- bash -c 'echo fine; echo "error TS2304: x"; echo more; exit 3')"; rc=$?
check "failure exit code passes through" '[ $rc -eq 3 ]'
check "failure prints error lines" 'echo "$out" | grep -q "error TS2304" && ! echo "$out" | grep -q "^fine"'

out="$("$GATE" quiet -- bash -c 'echo a; echo b; exit 1')"
check "failure without error lines prints the tail" 'echo "$out" | grep -q "^b$"'

# the lines of ratchet.py: a warning passes and is still shown, and one failed command hides no count that grew
out="$("$GATE" ratchet -- bash -c 'echo "a b=3 (baseline 3, delta 0) ok"; echo "dup=9 (baseline 8, delta +1) ABOVE BASELINE, place not known (x)"; echo "old=1 (baseline 2, delta -1) LOWER: commit it"')"; rc=$?
check "a count above its baseline is shown though the check passes" '[ $rc -eq 0 ] && echo "$out" | grep -q "^dup=9 .*ABOVE BASELINE" && echo "$out" | grep -q "^old=1 .*LOWER" && ! echo "$out" | grep -q " ok$"'
out="$("$GATE" ratchet -- bash -c 'echo "any=9 (baseline 8, delta +1) GREW on added lines: a.ts:3"; echo "dup=NOT MEASURED: count command failed (exit 2): error"; exit 1')"
check "a failed command does not hide a count that grew" 'echo "$out" | grep -q "^any=9 .*GREW" && echo "$out" | grep -q "^dup=NOT MEASURED"'
out="$("$GATE" ratchet -- bash -c 'echo "any=9 (baseline 8, delta +1) GREW on added lines: a.ts:3"; echo "b=1 (baseline 1, delta 0) ok"; echo "src/a.ts: error TS1"; exit 1')"
check "ratchet lines do not hide another tool's error" 'echo "$out" | grep -q "^any=9 .*GREW" && echo "$out" | grep -q "error TS1" && ! echo "$out" | grep -q "^b=1"'
out="$("$GATE" ratchet -- bash -c 'echo "any=1 (baseline 8, delta -7) LOWER: x"; echo "Tests: 5 passed"')"
check "nor its summary" 'echo "$out" | grep -q "^any=1 .*LOWER" && echo "$out" | grep -q "5 passed"'
awk -F"\t" '$3!="ratchet"' "$FORGE_LOG_DIR/gate-timing.tsv" > "$WORK/timing" && mv "$WORK/timing" "$FORGE_LOG_DIR/gate-timing.tsv"

check "timing line per gate" '[ "$(wc -l < "$FORGE_LOG_DIR/gate-timing.tsv" | tr -d " ")" = 3 ]'
check "without the script that reads it, the code is unknown, with the reason" 'awk -F"\t" "\$3==\"ok\"{print NF \$8 \$9}" "$FORGE_LOG_DIR/gate-timing.tsv" | grep -q "^9-.*code-state.py"'
check "light command not heavy" '[ "$(awk -F"\t" "\$3==\"ok\"{print \$4}" "$FORGE_LOG_DIR/gate-timing.tsv")" = 0 ]'

FORGE_GATE_QOS=none "$GATE" hv -- bash -c 'true # npm run build' >/dev/null
check "build command is heavy" '[ "$(awk -F"\t" "\$3==\"hv\"{print \$4}" "$FORGE_LOG_DIR/gate-timing.tsv")" = 1 ]'
check "slot released after the run" '[ -z "$(ls -A "$(git rev-parse --git-common-dir)/forge-gate-slots" 2>/dev/null)" ]'

FORGE_GATE_HEAVY=0 "$GATE" forced -- bash -c 'true # npm test' >/dev/null
check "heavy override" '[ "$(awk -F"\t" "\$3==\"forced\"{print \$4}" "$FORGE_LOG_DIR/gate-timing.tsv")" = 0 ]'

# two heavy runs with one slot run one after the other
start=$(date +%s)
FORGE_HEAVY_SLOTS=1 FORGE_GATE_QOS=none "$GATE" s1 -- bash -c 'sleep 2 # build' >/dev/null &
sleep 0.5
FORGE_HEAVY_SLOTS=1 FORGE_GATE_QOS=none "$GATE" s2 -- bash -c 'sleep 2 # build' >/dev/null
wait
check "one slot serializes heavy runs" '[ $(( $(date +%s) - start )) -ge 4 ]'

# default log dir is anchored at the project root, not the current directory
mkdir -p sub && (cd sub && unset FORGE_LOG_DIR && "$GATE" sublog -- true >/dev/null)
check "default logs under <project>/.claude/.gate-logs" '[ -f "$WORK/.claude/.gate-logs/sublog.log" ] && [ ! -d "$WORK/sub/.claude" ]'

check "npm run build:prod is heavy" 'FORGE_GATE_QOS=none "$GATE" bp -- bash -c "true # npm run build:prod" >/dev/null; [ "$(awk -F"\t" "\$3==\"bp\"{print \$4}" "$FORGE_LOG_DIR/gate-timing.tsv")" = 1 ]'
heavy_of() { awk -F"\t" -v n="$1" '$3==n{print $4}' "$FORGE_LOG_DIR/gate-timing.tsv"; }
for c in "npm run test-unit -w @ap/functions:tu" "npm run build-prod:bd" "firebase emulators:exec --only firestore x:fe" "firebase emulators:start:fs"; do
  FORGE_GATE_QOS=none "$GATE" "${c##*:}" -- bash -c "true # ${c%:*}" >/dev/null
done
check "dash-suffixed scripts and emulators are heavy" '[ "$(heavy_of tu)$(heavy_of bd)$(heavy_of fe)$(heavy_of fs)" = 1111 ]'
FORGE_GATE_QOS=none "$GATE" ln -- bash -c "true # npm run lint; git status; ./latest-build.sh" >/dev/null
check "lint, git and a word ending in -build stay light" '[ "$(heavy_of ln)" = 0 ]'

# a held slot does not block forever
slots="$(git rev-parse --git-common-dir)/forge-gate-slots"; mkdir -p "$slots/slot.1"; echo $$ > "$slots/slot.1/pid"
start=$(date +%s)
out="$(FORGE_HEAVY_SLOTS=1 FORGE_GATE_MAX_WAIT=1 FORGE_GATE_QOS=none "$GATE" mw -- bash -c 'true # build' 2>&1)"; rc=$?
check "max wait gives up and runs" '[ $rc -eq 0 ] && echo "$out" | grep -q "no free slot" && [ $(( $(date +%s) - start )) -lt 10 ]'
rm -rf "$slots/slot.1"

"$GATE" 2>/dev/null; rc=$?
check "usage error exits 2" '[ $rc -eq 2 ]'

# -C runs inside a directory relative to the project root, whatever the caller's cwd
mkdir -p src/pkg other
out="$(cd other && "$GATE" cdir -C src/pkg -- bash -c 'pwd')"; rc=$?
check "-C runs in <project>/<dir> from another cwd" '[ $rc -eq 0 ] && grep -q "/src/pkg$" "$FORGE_LOG_DIR/cdir.log"'
check "-C run directory in the timing line" '[ "$(awk -F"\t" "\$3==\"cdir\"{print \$2}" "$FORGE_LOG_DIR/gate-timing.tsv")" = "$(cd src/pkg && pwd)" ]'
"$GATE" cabs -C "$WORK/src" -- bash -c 'pwd' >/dev/null
check "-C accepts an absolute directory" 'grep -q "/src$" "$FORGE_LOG_DIR/cabs.log"'
"$GATE" cmiss -C nope -- true 2>/dev/null; rc=$?
check "-C on a missing directory exits 2" '[ $rc -eq 2 ] && [ ! -f "$FORGE_LOG_DIR/cmiss.log" ]'
"$GATE" cbad -C 2>/dev/null; rc=$?
check "-C without a directory is a usage error" '[ $rc -eq 2 ]'
"$GATE" cempty -C "" -- true 2>/dev/null; rc=$?
check "-C with an empty directory is a usage error" '[ $rc -eq 2 ]'
"$GATE" -C src -- true 2>/dev/null; rc=$?
check "a gate name starting with - is a usage error" '[ $rc -eq 2 ]'
"$GATE" nodash true 2>/dev/null; rc=$?
check "missing -- is a usage error" '[ $rc -eq 2 ]'

# FORGE_GATE_SLOT_DIR moves the slots out of the repository
shared="$WORK/shared-slots"
FORGE_GATE_SLOT_DIR="$shared" FORGE_HEAVY_SLOTS=1 FORGE_GATE_QOS=none "$GATE" sd1 -- bash -c 'ls "'"$shared"'" > "'"$WORK"'/held.txt" # build' >/dev/null
check "FORGE_GATE_SLOT_DIR holds the slot during the run" 'grep -q "slot.1" "$WORK/held.txt"'
check "FORGE_GATE_SLOT_DIR slot released" '[ -z "$(ls -A "$shared")" ]'

"$GATE" a/b -- true 2>/dev/null; rc=$?
check "a gate name with a slash is a usage error" '[ $rc -eq 2 ]'

# a stale slot is taken over by one waiter only
stale="$WORK/stale-slots"; mkdir -p "$stale/slot.1"; echo 999999 > "$stale/slot.1/pid"; : > "$WORK/busy.log"
printf '#!/bin/bash\necho 1 >> "%s/busy.log"; sleep 1; echo -1 >> "%s/busy.log"\n' "$WORK" "$WORK" > "$WORK/busy.sh"; chmod +x "$WORK/busy.sh"
for n in 1 2 3 4; do FORGE_GATE_SLOT_DIR="$stale" FORGE_HEAVY_SLOTS=1 FORGE_GATE_HEAVY=1 FORGE_GATE_QOS=none "$GATE" "race$n" -- "$WORK/busy.sh" >/dev/null 2>&1 & done; wait
check "waiters never share a slot that was stale" '[ "$(awk "{c+=\$1; if(c>m)m=c} END{print m}" "$WORK/busy.log")" = 1 ] && [ "$(grep -c "^1" "$WORK/busy.log")" = 4 ]'
echo piped | "$GATE" stdin -- cat >/dev/null
check "a gated command reads its stdin" 'grep -qx piped "$FORGE_LOG_DIR/stdin.log"'
FORGE_GATE_SLOT_DIR="$stale" FORGE_GATE_HEAVY=1 FORGE_GATE_QOS=none "$GATE" stopped -- bash -c "sleep 7341 & sleep 7342; wait" >/dev/null 2>&1 & gate_pid=$!
sleep 1; kill -TERM "$gate_pid"; wait "$gate_pid" 2>/dev/null; rc=$?
sleep 0.3; check "a stopped gate leaves no process of its command" '! pgrep -f "sleep 734[12]" >/dev/null'
check "a stopped gate ends at once and frees its slot" '[ $rc -eq 143 ] && [ -z "$(ls -A "$stale")" ]'

# --- a test command that ran no test ---------------------------------------------------------------
# The outputs are excerpts. "run": printed by that runner on 2026-12-31 (vitest 5.1.2, jest 30.5.2, mocha 12.0.3, ava 8.6.1, node
# 24.22.1, playwright 1.66.1, pytest 9.0.3, unittest of Python 3.9 and 3.13, surefire 3.5.6, swift 6.2.1, turbo 2.11.19, pnpm 12.31.0).
# "quoted": put together from the runner's source or documentation, that runner was not run here.
export FORGE_GATE_HEAVY=0
# of <what is expected: none | skipped N | plain> <title> <output>, for the command `npm test`
of() {
  printf "$3" > "$WORK/output"
  out="$("$GATE" of -- bash -c "cat '$WORK/output' # npm test")"; rc=$?
  recorded="$(tail -n 1 "$FORGE_LOG_DIR/gate-timing.tsv" | cut -f7)"
  case "$1" in
    none) check "nothing ran: $2" '[ $rc -eq 1 ] && [ "$recorded" = 1 ] && echo "$out" | grep -q "^of=1 " && echo "$out" | grep -q "^of=NOT MEASURED: no test ran"' ;;
    plain) check "as the exit code says: $2" '[ $rc -eq 0 ] && [ "$recorded" = 0 ] && ! echo "$out" | grep -q "NOT MEASURED\|nothing is proven"' ;;
    *) check "all skipped: $2" '[ $rc -eq 0 ] && [ "$recorded" = 0 ] && echo "$out" | grep -qx "all '"${1#* }"' tests skipped: nothing is proven by them" && ! echo "$out" | grep -q "NOT MEASURED"' ;;
  esac
}
# run
of none "vitest, no file" '\033[1m RUN \033[22m v5.1.2\n\nNo test files found, exiting with code 0\n'
of none "jest, no file" 'No tests found, exiting with code 0\n'
of none "mocha, a file without a test or a filter that hits nothing" '\n\n  0 passing (1ms)\n\n'
of none "node" '\xe2\x84\xb9 tests 0\n\xe2\x84\xb9 suites 0\n\xe2\x84\xb9 pass 0\n\xe2\x84\xb9 fail 0\n\xe2\x84\xb9 skipped 0\n'
of none "node, tap" 'TAP version 13\n1..0\n# tests 0\n# pass 0\n# skipped 0\n'
of none "unittest before 3.12" 'Ran 0 tests in 0.000s\n\nOK\n'
of none "surefire, no file" '[INFO] No tests to run.\n[INFO] BUILD SUCCESS\n'
of none "surefire, a file without a test" '[INFO] Results:\n[INFO] Tests run: 0, Failures: 0, Errors: 0, Skipped: 0\n[INFO] BUILD SUCCESS\n'
of none "swift" "Test Suite 'All tests' passed at 2026-12-31 16:28:32.577.\n\t Executed 0 tests, with 0 failures (0 unexpected) in 0.000 (0.003) seconds\n\xe2\x9c\x94 Test run with 0 tests in 0 suites passed after 0.001 seconds.\n"
of none "turbo, every package empty" 'a:test: No test files found, exiting with code 0\nb:test: No test files found, exiting with code 0\n\n Tasks:    2 successful, 2 total\n'
of none "turbo, no package has the script" ' WARNING  No tasks were executed as part of this run.\n\n Tasks:    0 successful, 0 total\n'
of none "pnpm, no package matches" 'Scope: 0 of 3 workspace projects\nNo projects matched the filters in "/x"\n'
of "skipped 1" "vitest, coloured" ' \033[2mTest Files \033[22m \033[33m1 skipped\033[39m\033[90m (1)\033[39m\n\033[2m      Tests \033[22m \033[33m1 skipped\033[39m\033[90m (1)\033[39m\n'
of "skipped 1" "jest" 'Test Suites: 1 skipped, 0 of 1 total\nTests:       1 skipped, 1 total\nSnapshots:   0 total\n'
of "skipped 1" "mocha" '  - later\n\n  0 passing (1ms)\n  1 pending\n'
of "skipped 1" "ava" '  - [skip] later\n  \xe2\x94\x80\n\n  1 test skipped\n'
of "skipped 1" "node" '\xef\xb9\xa3 later (0.299916ms) # SKIP\n\xe2\x84\xb9 tests 1\n\xe2\x84\xb9 pass 0\n\xe2\x84\xb9 fail 0\n\xe2\x84\xb9 skipped 1\n\xe2\x84\xb9 todo 0\n'
of "skipped 1" "playwright" 'Running 1 test using 1 worker\n\n  -  1 tests/a.spec.js:2:6 later\n\n  1 skipped\n'
of "skipped 1" "pytest" 'collected 1 item\n\ntest_a.py s    [100%%]\n\n===== 1 skipped in 0.00s =====\n'
of "skipped 1" "pytest -q" 's    [100%%]\n1 skipped in 0.00s\n'
of "skipped 1" "unittest" 'Ran 1 test in 0.000s\n\nOK (skipped=1)\n'
of "skipped 1" "surefire" '[WARNING] Tests run: 1, Failures: 0, Errors: 0, Skipped: 1, Time elapsed: 0.029 s -- in ATest\n[INFO] Results:\n[WARNING] Tests run: 1, Failures: 0, Errors: 0, Skipped: 1\n'
of "skipped 1" "swift, XCTest" '\t Executed 1 test, with 1 test skipped and 0 failures (0 unexpected) in 0.004 (0.004) seconds\n\t Executed 1 test, with 1 test skipped and 0 failures (0 unexpected) in 0.004 (0.006) seconds\n\xe2\x9c\x94 Test run with 0 tests in 0 suites passed after 0.001 seconds.\n'
of "skipped 1" "swift, Testing" '\t Executed 0 tests, with 0 failures (0 unexpected) in 0.000 (0.001) seconds\n\xe2\x9e\x9c Test later() skipped: "later"\n\xe2\x9c\x94 Test run with 1 test in 0 suites passed after 0.001 seconds.\n'
of "skipped 1" "pnpm, a filter that hits nothing in one package, no file in the other" 'packages/a test:       Tests  1 skipped (1)\npackages/b test: No test files found, exiting with code 0\n'
of plain "vitest, some skipped" ' Test Files  1 passed | 1 skipped (2)\n      Tests  1 passed | 1 skipped (2)\n'
of plain "jest, a pass" 'Test Suites: 1 passed, 1 total\nTests:       1 passed, 1 total\nSnapshots:   0 total\n'
of plain "mocha, some skipped" '  1 passing (1ms)\n  1 pending\n'
of plain "mocha, ten passed" '  10 passing (1ms)\n'
of plain "ava, some skipped" '  1 test passed\n  1 test skipped\n'
of plain "node, some skipped" '\xe2\x84\xb9 tests 2\n\xe2\x84\xb9 pass 1\n\xe2\x84\xb9 skipped 1\n'
of plain "node, a file without a test counts as a passed one" '\xe2\x9c\x94 a.test.mjs (25ms)\n\xe2\x84\xb9 tests 1\n\xe2\x84\xb9 pass 1\n'
of plain "playwright, some skipped" '  1 skipped\n  1 passed (353ms)\n'
of plain "pytest, some skipped" '===== 1 passed, 1 skipped in 0.00s =====\n'
of plain "unittest, some skipped" 'Ran 2 tests in 0.000s\n\nOK (skipped=1)\n'
of plain "surefire, one module of two empty" '[INFO] Tests run: 1, Failures: 0, Errors: 0, Skipped: 0\n[INFO] No tests to run.\n[INFO] BUILD SUCCESS\n'
of plain "swift, XCTest only" '\t Executed 1 test, with 0 failures (0 unexpected) in 0.001 (0.001) seconds\n\xe2\x9c\x94 Test run with 0 tests in 0 suites passed after 0.001 seconds.\n'
of plain "swift, Testing only" '\t Executed 0 tests, with 0 failures (0 unexpected) in 0.000 (0.001) seconds\n\xe2\x9c\x94 Test run with 1 test in 0 suites passed after 0.001 seconds.\n'
of plain "turbo, one package of two empty, coloured" 'a:test: \033[2m      Tests \033[22m \033[1m\033[32m1 passed\033[39m\033[22m\033[90m (1)\033[39m\nb:test: No test files found, exiting with code 0\n'
of plain "surefire -q, prints nothing" ''
# put together: what a tool that starts others writes before the line changes nothing, in either direction
of plain "node behind a name in brackets, one of two empty" '[a]: \xe2\x84\xb9 tests 5\n[a]: \xe2\x84\xb9 pass 5\n[b]: \xe2\x84\xb9 tests 0\n[b]: \xe2\x84\xb9 pass 0\n'
of plain "node behind a name" 'a: \xe2\x84\xb9 pass 5\nb: \xe2\x84\xb9 tests 0\n'
of plain "go behind a container name" 'tests-1  | ?   \texample/b\t[no test files]\ntests-1  | ok  \texample/a\t0.3s\n'
of plain "unittest behind a name" '[a] Ran 3 tests in 0.1s\n[a] OK\n[b] Ran 0 tests in 0.0s\n[b] OK\n'
of plain "rspec behind a name" '[a] 3 examples, 0 failures\n[b] 0 examples, 0 failures\n'
of plain "tap behind a name" '[a] ok 1 - adds\n[b] # tests 0\n'
of plain "phpunit behind a name" '[a] OK (3 tests, 3 assertions)\n[b] No tests executed!\n'
of plain "zero failed before the passed ones" 'b: No tests found, exiting with code 0\na: 0 failed, 5 passed\n'
of plain "lines per class only" '[junit] Tests run: 5, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.05 sec\n[junit] Tests run: 0, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.01 sec\n'
of plain "JUnit without a word about skipped" 'Tests run: 5,  Failures: 0\nTests run: 0,  Failures: 0\n'
of plain "a skip that cannot be counted is a doubt" 'suite a 2 skipped\nb: No tests found, exiting with code 0\n'
of none "node behind a name, empty" 'web-1  | \xe2\x84\xb9 tests 0\nweb-1  | \xe2\x84\xb9 pass 0\n'
of none "go behind a container name, empty" 'tests-1  | ok  \texample/a\t0.3s [no tests to run]\n'
of none "mocha behind a name, empty" 'pass-1  | 0 passing (1ms)\n'
of none "unittest behind a name, empty" '[a] Ran 0 tests in 0.0s\n[a] OK\n'
of none "rspec behind a name, empty" '[a] 0 examples, 0 failures\n'
of "skipped 1" "mocha behind a name" 'web-1  | 0 passing (1ms)\nweb-1  | 1 pending\n'
of "skipped 2" "lines per class only" '[junit] Tests run: 2, Failures: 0, Errors: 0, Skipped: 2, Time elapsed: 0.05 sec\n'
# quoted
of none "go, no test files" '?   \texample/a\t[no test files]\n'
of none "go, a filter that hits nothing" 'testing: warning: no tests to run\nPASS\nok  \texample/a\t0.003s [no tests to run]\n'
of plain "go, one package without tests" '?   \texample/a\t[no test files]\nok  \texample/b\t0.003s\nok  \texample/c\t(cached)\n'
of none "cargo" 'running 0 tests\n\ntest result: ok. 0 passed; 0 failed; 0 ignored; 0 measured; 3 filtered out; finished in 0.00s\n'
of "skipped 2" "cargo" 'running 2 tests\n\ntest result: ok. 0 passed; 0 failed; 2 ignored; 0 measured; 0 filtered out; finished in 0.00s\n\nrunning 0 tests\n'
of plain "cargo, an empty block beside a full one" 'running 0 tests\ntest result: ok. 0 passed; 0 failed; 0 ignored; 0 measured\nrunning 3 tests\ntest result: ok. 3 passed; 0 failed; 0 ignored; 0 measured\n'
of none "dotnet" 'No test is available in a.dll. Make sure that installed test discoverers\n'
of none "dotnet, a filter that hits nothing" 'No test matches the given testcase filter `x` in a.dll\n'
of "skipped 2" "dotnet" 'Skipped! - Failed:     0, Passed:     0, Skipped:     2, Total:     2, Duration: 5 ms\n'
of plain "dotnet, one project of two empty" 'No test is available in a.dll. Make sure\nPassed!  - Failed:     0, Passed:     5, Skipped:     0, Total:     5, Duration: 5 ms\n'
of none "phpunit" 'No tests executed!\n'
of "skipped 2" "phpunit" 'OK, but some tests were skipped!\nTests: 2, Assertions: 0, Skipped: 2.\n'
of plain "phpunit, some skipped" 'OK, but some tests were skipped!\nTests: 3, Assertions: 1, Skipped: 2.\n'
of none "rspec" 'No examples found.\n\n0 examples, 0 failures\n'
of "skipped 3" "rspec" '3 examples, 0 failures, 3 pending\n'
of plain "rspec, some pending" '3 examples, 0 failures, 1 pending\n'
of plain "cypress, one file of two without a test" '  0 passing (1ms)\n  3 passing (2s)\n'
# what no pattern knows stays what the exit code says
of plain "a script that only prints a text" 'all good\n'
of plain "a counter of its own" '40 ok, 3 skipped\n'
of plain "a title that holds the words" '\xe2\x9c\x93 says "No tests found, exiting with code 0" (3 ms)\nTests:       4 passed, 4 total\n'

printf 'No tests found, exiting with code 0\n' > "$WORK/output"
none() { out="$("$GATE" of -- bash -c "cat '$WORK/output' # $1")"; rc=$?; }
for word in "npm run test:unit" "npx vitest related src/a.ts" "node --test" "python3 -m unittest" "npx mocha" "cd app; npm test; true" "node_modules/.bin/jest src" "./gradlew :app:test"; do
  none "$word"; check "a test command: $word" '[ $rc -eq 1 ]'
done
for word in "npm run build" "npx eslint src/tests/a.ts" "npm run typecheck" "mvn package -DskipTests"; do
  none "$word"; check "no test command: $word" '[ $rc -eq 0 ] && ! echo "$out" | grep -q "no test ran"'
done
for word in "jest --passWithNoTests" "playwright test --pass-with-no-tests" "mvn test -DfailIfNoTests=false"; do
  none "$word"; check "the command allows an empty run: $word" '[ $rc -eq 0 ] && echo "$out" | grep -q "^no test ran.*allows"'
done
printf 'No tests found, exiting with code 1\n' > "$WORK/output"
out="$("$GATE" of -- bash -c "cat '$WORK/output'; exit 5 # npm test")"; rc=$?
check "a run that failed keeps its exit code" '[ $rc -eq 5 ] && ! echo "$out" | grep -q "NOT MEASURED"'
unset FORGE_GATE_HEAVY

echo ""; echo "passed: $PASS  failed: $FAIL"; [ "$FAIL" -eq 0 ]
