#!/bin/sh
# Build and run mkStoreTimingTb: the second store word's LAAR period of a
# VFL field that crosses a word boundary (bsv/StretchStoreTiming.bsv;
# Perf. Char. Vol. 1 printed pp.3-20/3-21, Table A-2; Vol. 2 PDF 151;
# fidelity_plan.md A6 step 1, 2026-11-30).  The pattern and the private
# build directories are run_branch_timing_test.sh's.
set -e
TESTS_DIR="$(cd "$(dirname "$0")" && pwd)"
BSV_DIR="$TESTS_DIR/../bsv"
export BLUESPECDIR=/opt/homebrew/Cellar/bsc/2026.01/libexec/lib
export PATH=/opt/homebrew/Cellar/bsc/2026.01/bin:$PATH
BSC=/opt/homebrew/Cellar/bsc/2026.01/bin/bsc
cd "$BSV_DIR"
mkdir -p build-storetiming simbuild-storetiming
"$BSC" -sim -simdir simbuild-storetiming -bdir build-storetiming -info-dir build-storetiming \
       -g mkStoreTimingTb -u StretchStoreTiming.bsv +RTS -K512m -RTS
"$BSC" -sim -simdir simbuild-storetiming -bdir build-storetiming -e mkStoreTimingTb \
       -o storetiming_sim +RTS -K512m -RTS
./storetiming_sim
