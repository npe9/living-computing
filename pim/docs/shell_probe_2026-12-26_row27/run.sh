#!/bin/sh
# usage: run.sh
# Runs ref/native/shell_check.py's case strio (row 27) at PIMOS's
# Shell>> on 4 PE threads and writes script_strio.txt, out_strio.txt and
# err_strio.txt here.  Needs M5_CACHE (default
# ~/pim-checkpoints/slim.pkl), as in pim/MULTICORE.md.
W=$(cd "$(dirname "$0")" && pwd)
cd "$W/../.."
M5_CACHE=${M5_CACHE:-$HOME/pim-checkpoints/slim.pkl} timeout 1800 \
  python3 ref/native/shell_check.py --n 4 --case strio --out "$W"
R=$(cd "$W/../../.." && pwd)
sed -i.bak "s|$R|<repo>|g; s|$HOME|<home>|g" "$W/out_strio.txt" "$W/err_strio.txt"
rm -f "$W/out_strio.txt.bak" "$W/err_strio.txt.bak"
