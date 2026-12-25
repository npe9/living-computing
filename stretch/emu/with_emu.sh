#!/bin/sh
# with_emu.sh -- run one of tests/'s own checkers or runners with the
# functional emulator in place of the Bluespec model:
#
#     ./with_emu.sh check_smac7030.py [ARGS ...]
#     ./with_emu.sh run_ja_bm6a.sh UPPER
#     ./with_emu.sh run_mcp_start_test.sh
#     ./with_emu.sh check_bss_mcp_go.py
#
# How: a temporary directory laid out like stretch/, nearly all symbolic
# links, in which tests/run_program.sh is run_deck.py, tests/gen_tb.py writes
# the emulator's input (bench_tb.py), and "bsc" is fake_bsc.sh: a file of
# tests/ that names the real toolchain's directory is a copy that names the
# fake one's.  Nothing in the repository is changed, and no bench is treated
# specially.  A PASS here says the emulator agrees, not that the model does.
#
# Exit status: the checker's own, except that a "TEST(S) FAILED" or an
# UNSUPPORTED in its output is never 0 (run_tests.sh's rule for the first).
set -e
{   # read whole before it runs, so that an edit does not reach a running copy
EMU="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$EMU/.." && pwd)"
[ $# -ge 1 ] || { echo "usage: $0 CHECKER [ARGS ...]" >&2; exit 2; }
T="$(mktemp -d "${TMPDIR:-/tmp}/with_emu.XXXXXX")"
trap 'rm -rf "$T"' EXIT INT TERM
mkdir "$T/tests" "$T/bsv" "$T/strap" "$T/tmp" "$T/bsc" "$T/bsc/bin"
for d in "$ROOT"/*; do
  case "${d##*/}" in tests|bsv|strap) ;; *) ln -s "$d" "$T/${d##*/}" ;; esac
done
# bsv/ is a real directory: the checkers delete build products from it.
ln -s "$ROOT"/tests/* "$T/tests/"
ln -s "$ROOT"/strap/* "$T/strap/"
rm -f "$T/tests/__pycache__" "$T/strap/__pycache__" "$T/strap/strap_asm.py" "$T/strap/mcp_image.py"
# The real assembler and page merger, their results remembered (asm_cache.py).
for m in strap_asm mcp_image; do cat > "$T/strap/$m.py" <<PY
import runpy, sys
if __name__ == "__main__":
    runpy.run_path("$ROOT/strap/$m.py", run_name="__main__")
else:
    sys.path.append("$EMU")
    import asm_cache
    asm_cache.install("$m", "$ROOT/strap")
PY
done
ln -s "$ROOT"/bsv/*.bsv "$ROOT"/bsv/host_tape.c "$T/bsv/"
rm "$T/tests/run_program.sh" "$T/tests/gen_tb.py"
REAL=/opt/homebrew/Cellar/bsc/2026.01
for f in $(grep -lsF "$REAL" "$ROOT"/tests/*.sh "$ROOT"/tests/*.py); do
  n="$T/tests/${f##*/}"
  [ -L "$n" ] || continue
  rm "$n"
  sed "s|$REAL|$T/bsc|g" "$f" > "$n"
  [ ! -x "$f" ] || chmod +x "$n"
done
ln -s "$EMU/fake_bsc.sh" "$T/bsc/bin/bsc"
cat > "$T/tests/gen_tb.py" <<PY
exec(compile(open("$EMU/bench_tb.py").read(), "$EMU/bench_tb.py", "exec"), {"__name__": "bench_tb", "__file__": "$EMU/bench_tb.py", "NS": globals()})
PY
# A bench exits 0 whether its checks pass or not ($finish), and the checkers
# rely on that; so exit 1 (a check failed) becomes 0 here.
printf '#!/bin/sh\npython3 "%s/run_deck.py" --cap=500000000 "$@" || [ $? -eq 1 ]\n' "$EMU" > "$T/tests/run_program.sh"
chmod +x "$T/tests/run_program.sh"
[ "$1" != --manual ] || { export STRETCH_EMU_MANUAL=1; shift; }
prog="$1"; shift
cd "$T/tests"
# PYTHONSAFEPATH: do not put a script's REAL directory first on the path, or
# what it imports would find the real gen_tb.py and run_program.sh.
export TMPDIR="$T/tmp" PYTHONPATH="$T/strap:$T/tests" PYTHONSAFEPATH=1
export STRETCH_EMU_BINARY="$EMU/target/release/stretch-emu"
s=0
{
  s=0
  case "$prog" in
    # bash: some use 8#... arithmetic, which macOS's sh has and dash has not.
    *.sh) bash "./$prog" "$@" || s=$? ;;
    *) python3 "$prog" "$@" || s=$? ;;
  esac
  echo $s > "$T/status"
} 2>&1 | tee "$T/log"
s="$(cat "$T/status")"
if [ "$s" -eq 0 ] && grep -q "TEST(S) FAILED" "$T/log"; then s=1; fi
if grep -q "^UNSUPPORTED" "$T/log"; then s=3; fi
exit "$s"
}
