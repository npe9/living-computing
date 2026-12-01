#!/bin/sh
# run_maint_console_test.sh -- the 7101 maintenance console's built
# controls on a real mkStretchCore: ../bsv/StretchMaintConsoleTest.bsv (its
# header has the sequence and sources; the observed injection failure sets
# are in run_tests.sh above its run line).  2026-11-30, fidelity_plan.md
# A12, docs/console.md §2.  Same build/ and simbuild/ as run_program.sh,
# so the core's .bo is shared rather than rebuilt.
set -e
TESTS_DIR="$(cd "$(dirname "$0")" && pwd)"
BSV_DIR="$TESTS_DIR/../bsv"
export BLUESPECDIR=/opt/homebrew/Cellar/bsc/2026.01/libexec/lib
export PATH=/opt/homebrew/Cellar/bsc/2026.01/bin:$PATH
BSC=/opt/homebrew/Cellar/bsc/2026.01/bin/bsc
cd "$BSV_DIR"
mkdir -p build simbuild
"$BSC" -sim -simdir simbuild -bdir build -info-dir build \
       -g mkMaintConsoleTb -u StretchMaintConsoleTest.bsv +RTS -K512m -RTS
"$BSC" -sim -simdir simbuild -bdir build \
       -e mkMaintConsoleTb -o maint_console_sim +RTS -K512m -RTS
./maint_console_sim | tee /dev/stderr | grep -q "^ALL TESTS PASSED$"
