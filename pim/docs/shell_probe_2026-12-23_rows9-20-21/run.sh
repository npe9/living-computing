#!/bin/sh
# usage: run.sh NAME N [extra args]
# Runs script_NAME.txt at PIMOS's Shell>> on N PE threads and writes
# out_NAME.txt and err_NAME.txt here.  Needs M5_CACHE (default
# ~/pim-checkpoints/pimos36-slim-c05ec9cb.pkl, the released slim.pkl).
# Test modules in this directory are passed with --file by the caller,
# e.g.  run.sh sh1 4 --file shtest.kl1
W=$(cd "$(dirname "$0")" && pwd)
name=$1; n=$2; shift 2
cd "$W/../.."
M5_CACHE=${M5_CACHE:-$HOME/pim-checkpoints/pimos36-slim-c05ec9cb.pkl} timeout 900 \
  python3 -u ref/native/demo.py none --shell --n "$n" "$@" \
  < "$W/script_$name.txt" > "$W/out_$name.txt" 2> "$W/err_$name.txt"
echo "exit $?"
