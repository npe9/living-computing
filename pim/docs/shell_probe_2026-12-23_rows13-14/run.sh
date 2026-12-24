#!/bin/sh
# usage: run.sh NAME [N]
# Runs script_NAME.txt at PIMOS's Shell>> on N (default 4) PE threads
# through ref/native/shell_check.py --script (which understands <^C>,
# <sleep S>, <wait TEXT S>, <wait-exit S> and <kill-stopped>) and writes out_NAME.txt
# and err_NAME.txt here.  Needs M5_CACHE (default
# ~/pim-checkpoints/slim.pkl), as in pim/MULTICORE.md.
W=$(cd "$(dirname "$0")" && pwd)
name=$1; n=${2:-4}
f=where.kl1
cd "$W/../.."
M5_CACHE=${M5_CACHE:-$HOME/pim-checkpoints/slim.pkl} timeout 900 \
  python3 ref/native/shell_check.py --n "$n" --where "$W/../shell_probe_2026-12-23/$f" \
  --script "$W/script_$name.txt" "$name" --out "$W"
