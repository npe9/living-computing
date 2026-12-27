#!/bin/bash
# suite_parallel.sh -- run the WHOLE regression suite in N parts at once, and merge one log.
#
#   tests/suite_parallel.sh PREFIX [N]     N parts (default 4); every section runs exactly once
#
# Writes PREFIX.log / .status / .done in suite_bg.sh's format; the log holds the sections in
# run_tests.sh's own order, so `grep '^HALTREPORT_ALL'` diffs against a serial run's log.
#
# Why (2026-12-25): a serial run took 5 h 03 m to 5 h 34 m on the shared machine.  The sections
# do not depend on each other, but they share bsv/build and the generated Stretch*Tb files
# (docs/concurrent_runs.md), so each part gets its own copy of stretch/ (an APFS clone, which
# costs no disk until written), its own lock, build directory and tape.  Off APFS the copy
# keeps the file times (cp -Rp): with new times bsc rebuilds the core in every part at once.
#
# How: each part runs a generated copy of run_tests.sh whose run() first claims the section's
# block with an atomic mkdir, and skips a block another part holds.  Everything between the
# sections (cd, computed check lists) runs in every part, as in a serial run.  run_tests.sh
# itself is not changed.
#
# GREEN needs all of: every section that run_tests.sh reaches has a finished output file, all
# parts counted the same number of sections, no part's shell died, no section failed, and no FAIL
# line but the expected UNREPRODUCED ones.  Anything missing is RED, never skipped quietly.
# Keep N small: the machine is shared.
set -u
P=${1:-}; N=${2:-4}
[ -n "$P" ] || { sed -n '4p' "$0"; exit 2; }
here=$(cd "$(dirname "$0")" && pwd -P); src=$(cd "$here/.." && pwd -P)
mkdir -p "$(dirname "$P")"; P=$(cd "$(dirname "$P")" && pwd -P)/$(basename "$P")
W=$P.parts
[ -e "$W" ] && { echo "suite_parallel: $W exists; use a new PREFIX" >&2; exit 2; }
[ -z "$(git -C "$src" status --porcelain -- . 2>/dev/null)" ] || { echo "suite_parallel: commit first; the tree is not clean" >&2; exit 2; }
mkdir -p "$W/claims" "$W/out"; rm -f "$P.done"
{ echo "pid=$$"; echo "start=$(date '+%F %T')"; echo "tree=$here"
  echo "head=$(git -C "$src" rev-parse --short HEAD)"; echo "parts=$N"; } > "$P.status"

killtree() { local c; for c in $(pgrep -P "$1"); do killtree "$c"; done; kill -TERM "$1" 2>/dev/null; }
pids=()
on_sig() {
  for p in ${pids[@]+"${pids[@]}"}; do killtree "$p"; done
  { echo "end=$(date '+%F %T')"; echo "exit=signal $1"; echo "verdict=KILLED"; } > "$P.done"; exit 143
}
trap 'on_sig TERM' TERM; trap 'on_sig INT' INT; trap 'on_sig HUP' HUP

for i in $(seq 1 "$N"); do
  mkdir -p "$W/s$i"
  cp -Rc "$src" "$W/s$i/stretch" 2>/dev/null || { rm -rf "$W/s$i/stretch"; cp -Rp "$src" "$W/s$i/stretch"; } || exit 1
  # rename the suite's run() and put the claiming run() in front of it
  awk '/^run\(\) \{$/ && !d { d = 1
    print "SEC=0; MYBLOCK=-1"
    print "run() {"
    print "  SEC=$((SEC + 1)); blk=$(((SEC - 1) / 4))"
    print "  if [ \"$blk\" != \"$MYBLOCK\" ]; then"
    print "    mkdir \"$SP_W/claims/$blk\" 2>/dev/null || return 0"
    print "    MYBLOCK=$blk"
    print "  fi"
    print "  sp_o=\"$SP_W/out/$(printf %05d \"$SEC\")\"; sp_t0=$(date +%s)"
    print "  run_section \"$@\" > \"$sp_o.part\" 2>&1"
    print "  mv \"$sp_o.part\" \"$sp_o\""
    print "  echo \"$(($(date +%s) - sp_t0)) $SEC $1\" >> \"$SP_W/times.$SP_I\""
    print "}"
    print "run_section() {"; next }
    /^if \[ "\$FAILED" -ne 0 \]; then$/ { print "echo \"$SEC\" > \"$SP_W/count.$SP_I\"" }
    { print }' "$here/run_tests.sh" > "$W/s$i/stretch/tests/run_tests_part.sh"
  grep -q '^run_section() {$' "$W/s$i/stretch/tests/run_tests_part.sh" && grep -q 'SP_W/count' "$W/s$i/stretch/tests/run_tests_part.sh" \
    || { echo "suite_parallel: run_tests.sh's shape changed; fix the awk above" >&2; exit 2; }
done
for i in $(seq 1 "$N"); do
  ( cd "$W/s$i/stretch/tests" && SP_W=$W SP_I=$i STRETCH_TAPE=$W/s$i/part.tape \
      STRETCH_HALT_REPORT=${STRETCH_HALT_REPORT:-1} exec sh ./run_tests_part.sh > "$W/part$i.log" 2>&1 ) &
  pids+=($!)
done
bad=0; why=
for i in $(seq 1 "$N"); do
  wait "${pids[$((i - 1))]}"; rc=$?
  [ -s "$W/count.$i" ] || { bad=1; why="$why part$i-died(exit$rc)"; }
  [ "$rc" = 0 ] || { bad=1; why="$why part$i-exit$rc"; }
done
want=$(cat "$W"/count.* 2>/dev/null | sort -nu)
have=$(ls "$W/out" | grep -vc '\.part$')
case $want in ''|*[!0-9]*) bad=1; why="$why part-counts-differ($(echo $want))";; esac
[ "$have" = "$want" ] || { bad=1; why="$why sections-$have-of-$(echo $want)"; }
{ for f in "$W"/out/*; do cat "$f"; done; for i in $(seq 1 "$N"); do sed 's/^/part '"$i"': /' "$W/part$i.log"; done; } > "$P.log"
u=$(grep '^FAIL' "$P.log" | grep -vc 'UNREPRODUCED, expected'); e=$(grep -c 'UNREPRODUCED, expected' "$P.log")
[ "$u" = 0 ] && [ "$bad" = 0 ] && v=GREEN || v=RED
[ $v = GREEN ] && echo "All regression tests passed." >> "$P.log" || echo "*** ONE OR MORE TESTS FAILED ***$why" >> "$P.log"
{ echo "end=$(date '+%F %T')"; echo "verdict=$v"; echo "sections=$have"; echo "unexpected=$u"; echo "expected=$e"; echo "why=$why"
  echo "last=$(tail -1 "$P.log" | cut -c1-160)"; } > "$P.done"
sort -rn "$W"/times.* > "$P.times"
[ $v = GREEN ] && rm -rf "$W"/s[0-9]*      # the copies this run made; kept when RED
cat "$P.done"; [ $v = GREEN ]
