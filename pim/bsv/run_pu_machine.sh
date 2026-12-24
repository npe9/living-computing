#!/bin/sh
# F5: build the machine around the Bluespec PU (PimKl1MachineTb.bsv) and run
# ref/pu/f5_machine.py on it (its arguments are passed on; none: the bounded
# check run_tests.sh makes).  Objects in build/f5_machine/obj; the decode
# table and the stores in build/f5_machine/tables, from the held archive at
# run time, never committed.
#   bsv/run_pu_machine.sh                        the bounded check
#   bsv/run_pu_machine.sh --counted --check      the whole boot to Shell>>,
#       compared with ref/pu's checkpoints (needs f4_count.py --boot's set)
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
O=${PU_MACHINE_OBJ:-build/f5_machine/obj}
SRC=${PU_MACHINE_SRC:-bsv}
mkdir -p "$O"
"$BSC" +RTS -K2G -RTS -sim -u -aggressive-conditions -g mkPimKl1MachineTb -p "$SRC":+ -bdir "$O" -simdir "$O" -info-dir "$O" \
  "$SRC/PimKl1MachineTb.bsv" > "$O/bsc.log" 2>&1 || { cat "$O/bsc.log"; exit 1; }
cp "$SRC/PimKl1PuMem.c" "$SRC/PimKl1Bridge.c" "$O"     # bsc puts a C object beside its source
(cd "$O" && "$BSC" -sim -Xc -O2 -e mkPimKl1MachineTb -bdir . -simdir . -o sim_machine \
  PimKl1PuMem.c PimKl1Bridge.c > link.log 2>&1) || { cat "$O/link.log"; exit 1; }
[ "${1:-}" = --build ] && exit 0
PU_MACHINE_OBJ=$O
export PU_MACHINE_OBJ
PY=$(command -v pypy3 || echo python3)
exec "$PY" ref/pu/f5_machine.py "$@"
