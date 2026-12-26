#!/bin/sh
# usage: run.sh [NAME ...]
# Runs the sessions of this directory again on N (default 4) PE threads,
# through ref/native/shell_check.py, and writes script_, out_ and
# err_NAME.txt here, local paths written <repo> and ~.  noderep,
# killstop, back, sf and profint are its cases (PASS or FAIL); bgheld is
# a script (no checks).  noderep_noprio is the case noderep with PIM/m's
# priorities off (PE_NATIVE_INJECT=no_prio): row 2's hang, on purpose,
# so it prints FAIL.
# Needs M5_CACHE (default ~/pim-checkpoints/slim.pkl), as in
# pim/MULTICORE.md.
W=$(cd "$(dirname "$0")" && pwd)
cd "$W/../.."
REPO=$(cd .. && pwd)
export M5_CACHE=${M5_CACHE:-$HOME/pim-checkpoints/slim.pkl}
for name in ${@:-noderep noderep_noprio killstop back sf profint bgheld}; do
  T=$(mktemp -d)
  c=$name; inj=${PE_NATIVE_INJECT:-}
  case "$name" in
    bgheld) set -- --where "$W/bg.kl1" --script "$W/script_bgheld.txt" bgheld ;;
    noderep_noprio) c=noderep; inj=no_prio; set -- --case noderep ;;
    *) set -- --case "$name" ;;
  esac
  PE_NATIVE_INJECT=$inj timeout 300 python3 ref/native/shell_check.py --n "${N:-4}" "$@" --out "$T" | head -1
  for k in script out err; do
    sed -e "s#$REPO#<repo>#g" -e "s#$HOME#~#g" -e "s#$T#<tmp>#g" "$T/${k}_$c.txt" > "$W/${k}_$name.txt"
  done
  rm -rf "$T"
done
