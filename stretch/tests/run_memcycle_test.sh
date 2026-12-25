#!/bin/sh
# run_memcycle_test.sh -- the memory unit's cycle and read time on mkMBCU alone:
# ../bsv/StretchMemCycleTest.bsv (its header has the phases; the observed
# injections are in run_tests.sh above its run line).  fidelity_plan.md A11a.
# Own -bdir/-simdir, like run_ecc_test.sh.
set -e
TESTS_DIR="$(cd "$(dirname "$0")" && pwd)"
BSV_DIR="$TESTS_DIR/../bsv"
export BLUESPECDIR=/opt/homebrew/Cellar/bsc/2026.01/libexec/lib
export PATH=/opt/homebrew/Cellar/bsc/2026.01/bin:$PATH
BSC=/opt/homebrew/Cellar/bsc/2026.01/bin/bsc
cd "$BSV_DIR"
mkdir -p build-memcycle simbuild-memcycle
"$BSC" -sim -simdir simbuild-memcycle -bdir build-memcycle \
       -info-dir build-memcycle \
       -g mkMemCycleTb -u StretchMemCycleTest.bsv +RTS -K512m -RTS
"$BSC" -sim -simdir simbuild-memcycle -bdir build-memcycle \
       -e mkMemCycleTb -o memcycle_sim +RTS -K512m -RTS
./memcycle_sim
