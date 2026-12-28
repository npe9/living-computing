#!/bin/sh
# run_disk_arc_end_test.sh -- THE LAST ARC OF A WHOLE 353 (Reference Manual printed
# p.159).  decks/io_disk_arc_end.strap itself, its two arc addresses changed from 1
# and 2 to 4095 and 4096, in a host build (-D HOST_TAPE, mkDiskSourceFile, 2^21
# words); run_program.sh's build of the same deck is the two-arc disk.  The expected
# values are the deck's own.
#
# Usage: ./run_disk_arc_end_test.sh [ModuleName] CHECK...
set -e
TESTS_DIR="$(cd "$(dirname "$0")" && pwd)"
BSV_DIR="$TESTS_DIR/../bsv"
PYTHONPATH="$TESTS_DIR/../strap:$TESTS_DIR"; export PYTHONPATH
export BLUESPECDIR=/opt/homebrew/Cellar/bsc/2026.01/libexec/lib
export PATH=/opt/homebrew/Cellar/bsc/2026.01/bin:$PATH
BSC=/opt/homebrew/Cellar/bsc/2026.01/bin/bsc
MODULE="${1:-StretchDiskArc4095Tb}"; shift
unset STRETCH_DISK STRETCH_DISK_SAVE
W=$(mktemp -d "${TMPDIR:-/tmp}/disk_arc.XXXXXX")
trap 'rm -rf "$W"' EXIT
sed -e 's/LVI, \$X3, 1\.0 /LVI, $X3, 4095.0 /' -e 's/LVI, \$X4, 2\.0 /LVI, $X4, 4096.0 /' \
  "$TESTS_DIR/../decks/io_disk_arc_end.strap" > "$W/deck.strap"
[ "$(grep -c 'LVI, \$X[34], 409[56]\.0 ' "$W/deck.strap")" = 2 ] \
  || { echo "FAIL disk_arc_4095: the deck's arc addresses were not found"; exit 1; }
cd "$TESTS_DIR"
python3 gen_tb.py "$W/deck.strap" "$MODULE" "$@" > "$BSV_DIR/$MODULE.bsv"
cd "$BSV_DIR"
mkdir -p build-hosttape simbuild-hosttape
"$BSC" -sim -D HOST_TAPE -simdir simbuild-hosttape -bdir build-hosttape \
       -info-dir build-hosttape -g "mk$MODULE" -u "$MODULE.bsv" \
       +RTS -K512m -RTS > "$W/bsc.log" 2>&1 || { cat "$W/bsc.log"; exit 1; }
"$BSC" -sim -D HOST_TAPE -simdir simbuild-hosttape -bdir build-hosttape \
       -e "mk$MODULE" -o "${MODULE}_sim" host_tape.c +RTS -K512m -RTS \
       > "$W/bsc.log" 2>&1 || { cat "$W/bsc.log"; exit 1; }
"./${MODULE}_sim"
