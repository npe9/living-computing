#!/bin/sh
# F5 clear_D_Cache (2026-12-29): build and run the CU's directed test
# (bsv/PimKl1CuClearTb.bsv; ref/pu/readme/f5_cu.md "clear_D_Cache").
#   bsv/run_cu_clear.sh            the test: PASS / FAIL lines, exit 1 on a FAIL
#   bsv/run_cu_clear.sh --inject   each injection below in a private copy of
#       PimKl1Cu.bsv: prints its FAIL lines' count and whether it was caught;
#       exit 1 if one is not caught
# Objects in build/cu_clear (gitignored), or $CU_CLEAR_OBJ.
#
# Injections, OBSERVED 2026-12-30: cu_clear_off 18 FAIL lines, cu_clear_no_wb
# 12, cu_clear_idx_tag 8, cu_i_through_d 4 (each listed in
# PimKl1CuClearTb.bsv's header).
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
O=${CU_CLEAR_OBJ:-build/cu_clear}

# run SRC OBJ -> the simulator's output on stdout
run() {
  mkdir -p "$2"
  "$BSC" +RTS -K2G -RTS -sim -u -aggressive-conditions -g mkPimKl1CuClearTb -p "$1":+ -bdir "$2" -simdir "$2" \
    -info-dir "$2" "$1/PimKl1CuClearTb.bsv" > "$2/bsc.log" 2>&1 || { cat "$2/bsc.log"; return 1; }
  cp "$1/PimKl1PuMem.c" "$2"
  (cd "$2" && "$BSC" -sim -Xc -O2 -e mkPimKl1CuClearTb -bdir . -simdir . -o sim_cu_clear PimKl1PuMem.c \
    > link.log 2>&1) || { cat "$2/link.log"; return 1; }
  (cd "$2" && ./sim_cu_clear)
}

if [ "${1:-}" != --inject ]; then
  out=$(run bsv "$O") || { echo "$out"; echo "FAIL bsv/run_cu_clear.sh: the build or the simulator failed"; exit 1; }
  echo "$out" | grep -v '^PASS ' || true
  echo "$out" | grep -q '^cu_clear: PASS$' && ! echo "$out" | grep -q '^FAIL' || exit 1
  exit 0
fi

# the injections: name, old text, new text (each must be in PimKl1Cu.bsv once)
bad=0
inject() {
  name=$1; old=$2; new=$3
  src=$O/inj_$name/src
  rm -rf "$O/inj_$name"; mkdir -p "$src"
  cp bsv/PimKl1Cu.bsv bsv/PimKl1Pu.bsv bsv/PimKl1PuShow.bsv bsv/PimKl1PuWords.bsv bsv/PimKl1PuMem.c \
     bsv/PimKl1CuClearTb.bsv "$src"
  python3 - "$src/PimKl1Cu.bsv" "$old" "$new" <<'EOF'
import sys
p, old, new = sys.argv[1:4]
s = open(p).read()
if s.count(old) != 1:
    sys.exit('injection text found %d times' % s.count(old))
open(p, 'w').write(s.replace(old, new))
EOF
  out=$(run "$src" "$O/inj_$name/obj") || { echo "$name: BUILD FAILED"; bad=1; return; }
  n=$(echo "$out" | grep -c '^FAIL' || true)
  if [ "$n" -gt 0 ]; then echo "$name: caught, $n FAIL lines:"; echo "$out" | grep '^FAIL' | sed 's/^/  /'
  else echo "$name: NOT caught"; bad=1; fi
}
inject cu_clear_off "Bool held = mcr == 3 ? dm.v : dLine;" "Bool held = False;"
inject cu_clear_no_wb "              if (dm.dirty) begin
                let h <- storeLine(dx, dm);" "              if (dm.dirty) begin
                Bit#(2) h = 0;"
inject cu_clear_idx_tag "Bool held = mcr == 3 ? dm.v : dLine;" "Bool held = dLine;"
inject cu_i_through_d "          ln[i] = unpackCell(c);" "          ln[i] = dLineI && idm.wv[i] ? dData[i].sub(idx) : unpackCell(c);"
exit $bad
