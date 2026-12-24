#!/bin/sh
# usage: run_all.sh [NAME ...]
# Runs the named sessions (default: every line of sessions.txt), one at a
# time, through run.sh with their --file arguments, and prints one line
# each: the exit status and the last line of err_NAME.txt.  A fourth
# field and after in sessions.txt are more demo.py arguments (--heap N).
W=$(cd "$(dirname "$0")" && pwd)
D=docs/shell_probe_2026-12-23_rows8-22
names="$*"
[ -n "$names" ] || names=$(grep -v '^#' "$W/sessions.txt" | cut -d' ' -f1)
for name in $names; do
  line=$(grep "^$name " "$W/sessions.txt")
  n=$(echo "$line" | cut -d' ' -f2); files=$(echo "$line" | cut -d' ' -f3)
  args=$(echo "$line" | cut -d' ' -f4-)
  [ "$files" = "-" ] || for f in $(echo "$files" | tr ',' ' '); do args="$args --file $D/$f"; done
  st=$("$W/run.sh" "$name" "$n" $args)
  echo "$name: $st | $(grep -v '^ *$' "$W/err_$name.txt" | tail -1 | cut -c1-160)"
done
