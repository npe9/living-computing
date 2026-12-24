#!/bin/sh
# usage: run.sh [NAME ...]
# Runs ref/native/shell_check.py's cases (default: rows 15, 49 and 50:
# gcdl passwd user baduser lis) at PIMOS's Shell>> on 4 PE threads and
# writes script_NAME.txt, out_NAME.txt and err_NAME.txt here.  Needs
# M5_CACHE (default ~/pim-checkpoints/pimos36-slim-c05ec9cb.pkl, the
# checkpoint these were recorded on).
W=$(cd "$(dirname "$0")" && pwd)
[ $# -eq 0 ] && set -- gcdl passwd user baduser lis
args=""
for c in "$@"; do args="$args --case $c"; done
cd "$W/../.."
M5_CACHE=${M5_CACHE:-$HOME/pim-checkpoints/pimos36-slim-c05ec9cb.pkl} timeout 1800 \
  python3 ref/native/shell_check.py --n 4 $args --out "$W"
