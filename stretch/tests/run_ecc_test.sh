#!/bin/sh
# run_ecc_test.sh -- the storage word's ECC code, tested alone and
# exhaustively: ../bsv/StretchEccTest.bsv (its header has the checks; the
# observed injection failure sets are in run_tests.sh above its run line).
# 2026-11-30, docs/fidelity_plan.md A10.  Own -bdir/-simdir, like
# run_fixture_test.sh.
set -e
TESTS_DIR="$(cd "$(dirname "$0")" && pwd)"
BSV_DIR="$TESTS_DIR/../bsv"
export BLUESPECDIR=/opt/homebrew/Cellar/bsc/2026.01/libexec/lib
export PATH=/opt/homebrew/Cellar/bsc/2026.01/bin:$PATH
BSC=/opt/homebrew/Cellar/bsc/2026.01/bin/bsc
cd "$BSV_DIR"
mkdir -p build-ecc simbuild-ecc
"$BSC" -sim -simdir simbuild-ecc -bdir build-ecc \
       -info-dir build-ecc \
       -g mkEccTb -u StretchEccTest.bsv +RTS -K512m -RTS
"$BSC" -sim -simdir simbuild-ecc -bdir build-ecc \
       -e mkEccTb -o ecc_sim +RTS -K512m -RTS
./ecc_sim
