#!/bin/sh
# usage: run.sh [NAME ...]
# Runs ref/native/shell_check.py's cases (default: the two of rows 10
# and 33: windows winmsg) at PIMOS's Shell>> on 4 PE threads and writes
# script_NAME.txt, out_NAME.txt and err_NAME.txt here.  Needs M5_CACHE
# (default ~/pim-checkpoints/slim.pkl), as in pim/MULTICORE.md.
W=$(cd "$(dirname "$0")" && pwd)
[ $# -eq 0 ] && set -- windows winmsg
args=""
for c in "$@"; do args="$args --case $c"; done
cd "$W/../.."
M5_CACHE=${M5_CACHE:-$HOME/pim-checkpoints/slim.pkl} timeout 1800 \
  python3 ref/native/shell_check.py --n 4 $args --out "$W"
