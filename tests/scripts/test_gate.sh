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

echo ""; echo "passed: $PASS  failed: $FAIL"; [ "$FAIL" -eq 0 ]
