#!/bin/sh
# F5 fit and timing: synthesize the Bluespec PU with its D, A, R and S stages
# and the machine bench's orchestration (PimKl1Fit.bsv, PimKl1FitParts.bsv,
# kl1_fit_src.py) for the ECP5 85F (CABGA381, speed 6), at the working tree
# or at any commit, and report size, logic depth, the deepest paths and Fmax.
# MANUAL; not in run_tests.sh; touches no board.  Results and how to read
# them: ref/pu/readme/f5_timing.md.
#
#   bsv/run_kl1_fit.sh                 this tree: bsc, yosys, paths, nextpnr
#   bsv/run_kl1_fit.sh --rev 011ed0fb  that commit's PU / stages / bench,
#                                      with this tree's flow files
#   ... --no-pnr                       stop after yosys and the path report
#   ... --pnr                          nextpnr again only (KL1_FIT_SEED=n).
#                                      Placement only, Fmax from nextpnr's
#                                      estimate: KL1_FIT_ROUTE=1 to route
#                                      (router2, or KL1_FIT_ROUTER=router1;
#                                      neither converged in 40-60 min)
#   ... --yosys                        yosys and the path report again only
#   KL1_FIT_NOSTOP=1                   the no-stops build: E's loud stops
#                                      (bench instrumentation) made false
#                                      (kl1_fit_src.py --nostop); to
#                                      build/kl1_fit/<rev or tree>-nostop
#   KL1_FIT_ABC=1                      synth_ecp5 -noabc9 (the other
#                                      mapping); directory suffix -abc
#
# Everything goes to build/kl1_fit/<rev or tree> (gitignored).  The tables
# (the held WCS and decode table) come from the tree's own
# ref/pu/f5_machine.tables(), so every netlist, config and log there holds
# held words: never commit any of them (the repository is public).
# A --rev tree is a git archive of the commit's pim/ (docs/nonlocal linked
# to this tree's, read only) in build/kl1_fit/<rev>/tree; delete
# build/kl1_fit/<rev>* when done.
set -eu
cd "$(dirname "$0")/.."
PIM=$(pwd)
REV=
MODE=all
while [ $# -gt 0 ]; do
  case "$1" in
    --rev) REV=$2; shift 2 ;;
    --no-pnr) MODE=nopnr; shift ;;
    --pnr) MODE=pnr; shift ;;
    --yosys) MODE=yosys; shift ;;
    *) echo "usage: $0 [--rev REV] [--no-pnr | --pnr | --yosys]" >&2; exit 2 ;;
  esac
done
BSC=${BSC_BIN:-/opt/homebrew/Cellar/bsc/2026.01/bin/bsc}
LIBV=$(cd "$(dirname "$BSC")/../libexec/lib/Verilog" && pwd)
PATH=$(dirname "$BSC"):$PATH
export PATH
SEED=${KL1_FIT_SEED:-1}
# placement only, the timing from nextpnr's delay estimate (the default: the
# routers did not converge on this design in 40-60 min, f5_timing.md);
# KL1_FIT_ROUTE=1 routes too
NOROUTE=--no-route
[ "${KL1_FIT_ROUTE:-0}" = 1 ] && NOROUTE=
NOSTOP=
SYNTH=
SUF=
[ "${KL1_FIT_NOSTOP:-0}" = 1 ] && NOSTOP=--nostop && SUF=$SUF-nostop
[ "${KL1_FIT_ABC:-0}" = 1 ] && SYNTH=-noabc9 && SUF=$SUF-abc
if [ -n "$REV" ]; then
  B=$PIM/build/kl1_fit/$REV$SUF
  T=$PIM/build/kl1_fit/$REV/tree     # one archive per commit, shared by the variants
else
  B=$PIM/build/kl1_fit/tree$SUF
  T=$PIM
fi
mkdir -p "$B"

if [ "$MODE" = all ] || [ "$MODE" = nopnr ]; then
  if [ -n "$REV" ] && [ ! -d "$T/bsv" ]; then
    echo "== git archive $REV -> $T"
    mkdir -p "$T"
    top=$(git rev-parse --show-toplevel)
    (cd "$top" && git archive "$REV" pim/bsv pim/ref pim/asm pim/tools pim/psi \
        $(git ls-tree --name-only "$REV" pim/docs/ | grep -v '^pim/docs/nonlocal$')) \
      | tar -x -C "$T" --strip-components=1
    ln -s "$PIM/docs/nonlocal" "$T/docs/nonlocal"
  fi
  if [ ! -f "$T/build/f5_machine/tables/wcs.hex" ]; then
    echo "== tables (the tree's f5_machine.tables(): held words)"
    (cd "$T" && python3 -c "
import sys; sys.path.insert(0, 'ref/pu')
import f5_machine as M, f5_segments as SEG
p, m, o = M.at(SEG.counted(), 0)
M.tables(p)" > "$B/tables.log" 2>&1) || { tail -20 "$B/tables.log"; exit 1; }
  fi
  rm -rf "$B/src" "$B/bsc" "$B/v" "$B/work"
  rm -f "$B"/nextpnr_* "$B"/kl1_fit_top_*.config    # an older build's placement
  mkdir -p "$B/src" "$B/bsc" "$B/v" "$B/work/build" "$B/work/generated"
  printf '0\n0\n' > "$B/work/generated/program.hex"    # bsv/RegFileLoad.v's default image
  python3 bsv/kl1_fit_src.py "$T/bsv" bsv "$B/src" $NOSTOP
  ln -s "$T/build/f5_machine/tables" "$B/work/build/pu"   # RegFileLoad's build/pu/*.hex
  echo "== bsc -verilog mkKl1Fit"
  bsc +RTS -K2G -RTS -verilog -u -aggressive-conditions -show-schedule -show-rule-rel \* \* \
    -p "$B/src":+ -g mkKl1Fit -bdir "$B/bsc" -vdir "$B/v" -info-dir "$B/bsc" \
    "$B/src/PimKl1Fit.bsv" > "$B/bsc.log" 2>&1 || { tail -40 "$B/bsc.log"; exit 1; }
fi
if [ "$MODE" != pnr ]; then
  # the Verilog library modules mkKl1Fit instantiates (FIFO2, RegFile, RevertReg, ...)
  LIBS=$(sed -n 's/^ *\([A-Za-z_][A-Za-z0-9_]*\) *#*(.*$/\1/p' "$B/v/mkKl1Fit.v" | sort -u | \
         while read -r m; do [ -f "$LIBV/$m.v" ] && [ "$m" != RegFileLoad ] && echo "$LIBV/$m.v"; done | tr '\n' ' ')
  # (yosys's $scopeinfo cells, names of flattened modules, no logic: some
  # nextpnr builds, Ubuntu's 0.6-3build5 among them, stop trying to place them)
  echo "== yosys synth_ecp5 (mkKl1Fit, then the board shell kl1_fit_top)"
  (cd "$B/work" && yosys -q -l ../yosys.log -p "
    read_verilog ../v/mkKl1Fit.v $PIM/bsv/Kl1FitTop.v
    read_verilog $PIM/bsv/RegFileLoad.v $LIBS
    hierarchy -top kl1_fit_top
    synth_ecp5 $SYNTH -top kl1_fit_top
    delete */t:\$scopeinfo
    write_json ../kl1_fit_top.json
    tee -o ../stat.txt stat
" > ../yosys.console 2>&1) || { tail -40 "$B/yosys.console"; exit 1; }
  echo "== path report (bsv/kl1_fit_paths.py)"
  python3 bsv/kl1_fit_paths.py "$B/kl1_fit_top.json" > "$B/paths.txt"
fi
if [ "$MODE" = all ] || [ "$MODE" = pnr ]; then
  echo "== nextpnr-ecp5, seed $SEED"
  nextpnr-ecp5 --85k --package CABGA381 --speed 6 --json "$B/kl1_fit_top.json" \
    --lpf bsv/kl1_fit.lpf --textcfg "$B/kl1_fit_top_$SEED.config" --log "$B/nextpnr_$SEED.log" \
    --report "$B/nextpnr_$SEED.json" --detailed-timing-report \
    --seed "$SEED" --router "${KL1_FIT_ROUTER:-router2}" $NOROUTE --timing-allow-fail \
    > "$B/nextpnr_$SEED.console" 2>&1 \
    || { tail -40 "$B/nextpnr_$SEED.console"; exit 1; }
fi
echo "== results ($B)"
grep -E "^ +(LUT4|TRELLIS_FF|DP16KD|TRELLIS_DPR16X4|CCU2C|PFUMX|L6MUX21) " "$B/stat.txt" | tail -8 || true
head -4 "$B/paths.txt" 2>/dev/null || true
[ -f "$B/nextpnr_$SEED.log" ] && grep -E "Max frequency|Total LUT4s|Total DFFs" "$B/nextpnr_$SEED.log" | tail -4 || true
