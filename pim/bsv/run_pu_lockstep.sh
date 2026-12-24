#!/bin/sh
# U4a: the Bluespec PU (PimKl1Pu.bsv) in lockstep with ref/pu, held
# microinstruction by held microinstruction, on every pinned run of
# ref/pu/u3_goals.py (ref/pu/u4_lockstep.py has the method).
#   1. u4_lockstep.py record: the WCS and TGT hex from the held archive,
#      the harness's pokes and ref/pu's cycle records, into build/pu/
#      (gitignored; nothing of the held image is committed);
#   2. bsc: mkPimKl1PuTb, objects in build/pu/obj (never beside the
#      sources: a stale .bo there would reach the other benches);
#   3. the bench plays the script; u4_lockstep.py compare checks every
#      line against ref/pu's and the pinned table.
# PU_LOCKSTEP_KEEP=1 skips step 1 (a fault injection into the BSV alone).
set -eu
cd "$(dirname "$0")/.."

BSC=${BSC_BIN:-}
if [ -z "$BSC" ]; then
  BSC=$(ls -d /opt/homebrew/Cellar/bsc/*/bin/bsc 2>/dev/null | sort | tail -1)
fi
if [ -z "$BSC" ] || [ ! -x "$BSC" ]; then
  echo "bsc not found; set BSC_BIN to the 2026.01 bsc binary" >&2
  exit 1
fi
BLUESPECDIR=$(cd "$(dirname "$BSC")/../libexec/lib" && pwd)
export BLUESPECDIR
PATH=$(dirname "$BSC"):$PATH
export PATH

B=build/pu
O=${PU_LOCKSTEP_OBJ:-$B/obj}      # a fault injection builds its private copy elsewhere
if [ -z "${PU_LOCKSTEP_KEEP:-}" ] || [ ! -f $B/script.hex ]; then
  python3 ref/pu/u4_lockstep.py record $B
fi
mkdir -p $O
SRC=${PU_LOCKSTEP_SRC:-bsv}
"$BSC" +RTS -K2G -RTS -sim -u -g mkPimKl1PuTb -p "$SRC":+ -bdir $O -simdir $O -info-dir $O \
  "$SRC/PimKl1PuTb.bsv" > $O/bsc.log 2>&1 || { cat $O/bsc.log; exit 1; }
# bsc puts the C object beside its source's name in the current
# directory: link from inside $O
SRCA=$(cd "$SRC" && pwd)
(cd $O && "$BSC" -sim -e mkPimKl1PuTb -bdir . -simdir . -o sim_pu \
  "$SRCA/PimKl1PuMem.c" > link.log 2>&1) || { cat $O/link.log; exit 1; }
$O/sim_pu > $O/sim.out
python3 ref/pu/u4_lockstep.py compare $B $O/sim.out
