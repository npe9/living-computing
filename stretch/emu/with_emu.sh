#!/bin/sh
# with_emu.sh -- run one of tests/'s own checkers (the ones that build
# programs and compare the results with the host tools) with the functional
# emulator in place of run_program.sh:
#
#     ./with_emu.sh check_smac7030.py [ARGS ...]
#     ./with_emu.sh run_ja_bm6a.sh UPPER
#
# How: a temporary directory laid out like stretch/, all symbolic links, in
# which tests/run_program.sh is run_deck.py.  Nothing in the repository is
# changed.  A PASS here says the emulator agrees, not that the model does.
set -e
EMU="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$EMU/.." && pwd)"
[ $# -ge 1 ] || { echo "usage: $0 CHECKER [ARGS ...]" >&2; exit 2; }
T="$(mktemp -d)"
trap 'rm -rf "$T"' EXIT INT TERM
mkdir "$T/tests" "$T/bsv" "$T/tmp"
for d in "$ROOT"/*; do
  case "${d##*/}" in tests|bsv) ;; *) ln -s "$d" "$T/${d##*/}" ;; esac
done
# bsv/ is a real directory: the checkers delete build products from it.
for f in "$ROOT"/tests/*; do ln -s "$f" "$T/tests/${f##*/}"; done
for f in "$ROOT"/bsv/*.bsv; do ln -s "$f" "$T/bsv/${f##*/}"; done
rm "$T/tests/run_program.sh"
# A bench exits 0 whether its checks pass or not ($finish), and the checkers
# rely on that; so exit 1 (a check failed) becomes 0 here.
printf '#!/bin/sh\npython3 "%s/run_deck.py" --cap=500000000 "$@" || [ $? -eq 1 ]\n' "$EMU" > "$T/tests/run_program.sh"
chmod +x "$T/tests/run_program.sh"
prog="$1"; shift
cd "$T/tests"
# -P: do not put the checker's REAL directory first on the path, or what it
# imports would find the real run_program.sh.
export TMPDIR="$T/tmp" PYTHONPATH="$T/strap:$T/tests"
case "$prog" in
  # bash: some use 8#... arithmetic, which macOS's sh has and dash has not.
  *.sh) bash "./$prog" "$@" ;;
  *) python3 -P "$prog" "$@" ;;
esac
