#!/bin/sh
# The Bluespec PSI-III PU (Psi3Pu.bsv) in lockstep with ref/psi3, held KL0
# microinstruction by held microinstruction (gap G4; docs/psi3_hw_spec.md;
# ref/psi3/kl0_bsv.py has the method and the pins).
#   bsv/run_psi3_lockstep.sh [JOB ...]     check synth sweep simpos held rest
#                                          (default: check synth, under 2 min)
# Each job: kl0_bsv.py record (the harness's pokes and ref/psi3's records),
# the bench, kl0_bsv.py compare.  The jobs run side by side.  Everything
# goes to build/psi3 (gitignored): the held WCS and tag table are written
# there from the archive and never committed.
#   PSI3_KEEP=1          keep the recorded scripts (a change to the BSV alone)
#   PSI3_SRC, PSI3_OBJ   other sources and object directory (an injection)
#   BSC_BIN              the bsc binary
set -eu
cd "$(dirname "$0")/.."

BSC=${BSC_BIN:-$(ls -d /opt/homebrew/Cellar/bsc/*/bin/bsc 2>/dev/null | sort | tail -1)}
[ -n "$BSC" ] || BSC=$(command -v bsc || ls /opt/bsc/bin/bsc 2>/dev/null || true)
if [ -z "$BSC" ] || [ ! -x "$BSC" ]; then
  echo "bsc not found; set BSC_BIN to the bsc binary" >&2
  exit 1
fi
PATH=$(dirname "$BSC"):$PATH
export PATH
D=$(dirname "$BSC")/../libexec/lib       # the Homebrew layout (as run_pu_lockstep.sh)
if [ -d "$D" ]; then BLUESPECDIR=$(cd "$D" && pwd); export BLUESPECDIR; fi

B=build/psi3
O=${PSI3_OBJ:-$B/obj}
SRC=${PSI3_SRC:-bsv}
P=$SRC:+
[ "$SRC" = bsv ] || P=$SRC:bsv:+
[ $# -gt 0 ] || set -- check synth
mkdir -p "$O"

[ -f $B/wcs.hex ] && [ -f $B/tgt.hex ] && [ -n "${PSI3_KEEP:-}" ] || python3 ref/psi3/kl0_bsv.py images $B

build() {
  "$BSC" +RTS -K2G -RTS -sim -u -g mkPsi3PuTb -p "$P" -bdir "$O" -simdir "$O" -info-dir "$O" \
    "$SRC/Psi3PuTb.bsv" > "$O/bsc.log" 2>&1 || { cat "$O/bsc.log"; return 1; }
  # bsc puts each C object beside its source: link copies, inside $O
  cp bsv/Psi3PuMem.c bsv/PimKl1PuMem.c "$O"
  (cd "$O" && "$BSC" -sim -parallel-sim-link 4 -e mkPsi3PuTb -bdir . -simdir . -o sim_psi3 \
    Psi3PuMem.c PimKl1PuMem.c > link.log 2>&1) || { cat "$O/link.log"; return 1; }
}
build &
BUILD=$!
PIDS=
for J in "$@"; do
  if [ -z "${PSI3_KEEP:-}" ] || [ ! -f "$B/$J.meta" ]; then
    python3 ref/psi3/kl0_bsv.py record "$J" $B &
    PIDS="$PIDS $!"
  fi
done
wait $BUILD
for P in $PIDS; do wait "$P"; done

PIDS=
for J in "$@"; do
  { PSI3_SCRIPT=$B/$J.script "$O/sim_psi3" > "$O/$J.out" 2>&1
    python3 ref/psi3/kl0_bsv.py compare "$J" $B "$O/$J.out"; } &
  PIDS="$PIDS $!"
done
BAD=0
for P in $PIDS; do wait "$P" || BAD=1; done
exit $BAD
