#!/bin/sh
# Build and run mkModifyTimingTb: the MOD sequencer's cycle of an indexed
# index-arithmetic instruction (bsv/StretchModifyTiming.bsv; R23-9732 Figs
# 3.1.10, 3.1.15; Perf. Char. Vol. 1 printed p.3-18; Vol. 2 PDF 109-110;
# fidelity_plan.md A8 (b), 2026-11-30).  The pattern and the private
# build directories are run_branch_timing_test.sh's.
set -e
TESTS_DIR="$(cd "$(dirname "$0")" && pwd)"
BSV_DIR="$TESTS_DIR/../bsv"
export BLUESPECDIR=/opt/homebrew/Cellar/bsc/2026.01/libexec/lib
export PATH=/opt/homebrew/Cellar/bsc/2026.01/bin:$PATH
BSC=/opt/homebrew/Cellar/bsc/2026.01/bin/bsc
cd "$BSV_DIR"
mkdir -p build-modifytiming simbuild-modifytiming
"$BSC" -sim -simdir simbuild-modifytiming -bdir build-modifytiming -info-dir build-modifytiming \
       -g mkModifyTimingTb -u StretchModifyTiming.bsv +RTS -K512m -RTS
"$BSC" -sim -simdir simbuild-modifytiming -bdir build-modifytiming -e mkModifyTimingTb \
       -o modifytiming_sim +RTS -K512m -RTS
./modifytiming_sim
