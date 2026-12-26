#!/bin/sh
# usage: run.sh [NAME ...]
# Runs ref/native/shell_check.py's row 47 cases (default: rmon amon pmon
# prdev) at PIMOS's Shell>> on 4 PE threads, writes script_NAME.txt,
# out_NAME.txt and err_NAME.txt here (local paths as <repo> and ~), and
# prints each meter's samples decoded into samples_NAME.txt
# (ref/native/meter.py).  Needs M5_CACHE (default
# ~/pim-checkpoints/slim.pkl, the release's pimos36-slim-c05ec9cb.pkl)
# and about 5 GB of memory.
W=$(cd "$(dirname "$0")" && pwd)
[ $# -eq 0 ] && set -- rmon amon pmon prdev
args=""
for c in "$@"; do args="$args --case $c"; done
cd "$W/../.."
REPO=$(cd .. && pwd)
M5_CACHE=${M5_CACHE:-$HOME/pim-checkpoints/slim.pkl} timeout 1800 \
  python3 ref/native/shell_check.py --n 4 $args --out "$W"
status=$?
for c in "$@"; do
  for f in out err; do
    sed "s|$REPO|<repo>|g; s|$HOME|~|g" "$W/${f}_$c.txt" > "$W/tmp.$$" && mv "$W/tmp.$$" "$W/${f}_$c.txt"
  done
  case $c in prdev) ;; *) python3 ref/native/meter.py "$W/err_$c.txt" > "$W/samples_$c.txt" ;; esac
done
exit $status
