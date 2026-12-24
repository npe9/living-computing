#!/bin/sh
# usage: run.sh NAME [N] [FILE]
# Runs script_NAME.txt at PIMOS's Shell>> on N (default 4) PE threads
# through ref/native/shell_check.py --script and writes out_NAME.txt and
# err_NAME.txt here, local paths written <repo> and ~.  FILE (default
# where.kl1, here) is the home file PIMOS reads.  NAME check_node or
# check_trace runs shell_check.py's `node` or `trace` case instead (its
# checks; PASS or FAIL).
# Needs M5_CACHE (default ~/pim-checkpoints/slim.pkl), as in
# pim/MULTICORE.md.
W=$(cd "$(dirname "$0")" && pwd)
name=$1; n=${2:-4}; file=${3:-where.kl1}
cd "$W/../.."
REPO=$(cd .. && pwd)
export M5_CACHE=${M5_CACHE:-$HOME/pim-checkpoints/slim.pkl}
case "$name" in check_*) c=${name#check_} ;; *) c= ;; esac
if [ -n "$c" ]; then
  T=$(mktemp -d)
  timeout 900 python3 ref/native/shell_check.py --n "$n" --case "$c" --out "$T"
  for k in script out err; do cp "$T/${k}_$c.txt" "$W/${k}_$name.txt"; done
  rm -rf "$T"
else
  timeout 900 python3 ref/native/shell_check.py --n "$n" --where "$W/$file" \
    --script "$W/script_$name.txt" "$name" --out "$W"
fi
for k in script out err; do
  f="$W/${k}_$name.txt"
  [ -f "$f" ] || continue
  sed -e "s#$REPO#<repo>#g" -e "s#$HOME#~#g" -e "s#/var/folders/[^ ]*/T/tmp\.[A-Za-z0-9]*#<tmp>#g" "$f" > "$f.tmp" && mv "$f.tmp" "$f"
done
