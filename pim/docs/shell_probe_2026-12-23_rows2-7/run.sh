#!/bin/sh
# usage: run.sh NAME [N]
# Runs script_NAME.txt at PIMOS's Shell>> on N (default 4) PE threads
# through ref/native/shell_check.py --script and writes out_NAME.txt and
# err_NAME.txt here, local paths written <repo> and ~.  NAME check_node
# runs shell_check.py's `node` case instead (its checks; PASS or FAIL).
# Needs M5_CACHE (default ~/pim-checkpoints/slim.pkl), as in
# pim/MULTICORE.md.
W=$(cd "$(dirname "$0")" && pwd)
name=$1; n=${2:-4}
cd "$W/../.."
REPO=$(cd .. && pwd)
export M5_CACHE=${M5_CACHE:-$HOME/pim-checkpoints/slim.pkl}
if [ "$name" = check_node ]; then
  T=$(mktemp -d)
  timeout 900 python3 ref/native/shell_check.py --n "$n" --case node --out "$T"
  for k in script out err; do cp "$T/${k}_node.txt" "$W/${k}_check_node.txt"; done
  rm -rf "$T"
else
  timeout 900 python3 ref/native/shell_check.py --n "$n" --where "$W/where.kl1" \
    --script "$W/script_$name.txt" "$name" --out "$W"
fi
for k in out err; do
  f="$W/${k}_$name.txt"
  sed -e "s#$REPO#<repo>#g" -e "s#$HOME#~#g" "$f" > "$f.tmp" && mv "$f.tmp" "$f"
done
