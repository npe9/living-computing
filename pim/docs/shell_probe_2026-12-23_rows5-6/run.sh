#!/bin/sh
# usage: run.sh NAME N [extra args]
# Runs script_NAME.txt at PIMOS's Shell>> on N PE threads with a fresh,
# empty home for the user's files (--home, a new directory under $TMPDIR,
# removed afterwards), and writes out_NAME.txt, err_NAME.txt and
# files_NAME.txt (what the session left in that home: each file's path
# under it and its text) here.  Needs M5_CACHE (default
# ~/pim-checkpoints/slim.pkl), as in pim/MULTICORE.md.  Local paths in
# the outputs are written as <repo>, <tmp> and ~.
W=$(cd "$(dirname "$0")" && pwd)
name=$1; n=$2; shift 2
cd "$W/../.."
REPO=$(pwd)
H=$(mktemp -d "${TMPDIR:-/tmp}/pimhome.XXXXXX")
M5_CACHE=${M5_CACHE:-$HOME/pim-checkpoints/slim.pkl} timeout 900 \
  python3 -u ref/native/demo.py none --shell --n "$n" --home "$H" "$@" \
  < "$W/script_$name.txt" > "$W/out_$name.txt" 2> "$W/err_$name.txt"
st=$?
( cd "$H" && find . -mindepth 1 | LC_ALL=C sort | while read -r f; do
    if [ -d "$f" ]; then echo "== $f/"
    elif [ "$(head -c 3 "$f" | od -An -c | tr -d ' ')" = '033$B' ]; then
      echo "== $f  (kept as raw JIS behind ESC \$ B, $(wc -c < "$f" | tr -d ' ') bytes)"
    else echo "== $f"; cat "$f"; fi; done ) > "$W/files_$name.txt"
rm -rf "$H"
for f in "$W/out_$name.txt" "$W/err_$name.txt"; do
  sed -e "s|$H|<home>|g" -e "s|$REPO|<repo>|g" -e "s|${TMPDIR:-/tmp}|<tmp>|g" -e "s|$HOME|~|g" "$f" > "$f.tmp" && mv "$f.tmp" "$f"
done
echo "exit $st"
