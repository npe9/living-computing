#!/bin/sh
# FLIB compiled by PDSS's own compiler: SRC>ROOT/flib/*.sav (OURS; the
# manual's Makefile, p. 2, does the same with its `make`)
#   ref/flib/build.sh PDSSROOT        (ref/pdss/modern.sh native makes it)
HERE=$(cd "$(dirname "$0")" && pwd); ROOT=$1; W=$ROOT/flib
[ -x "$ROOT/emulator/pdss" ] || { echo "flib: no $ROOT/emulator/pdss"; exit 2; }
rm -rf "$W"; mkdir -p "$W/home"
for m in list matrix par string util vect; do cp "$HERE/src/$m.kl1" "$W/"; done
cp "$HERE/src/pdss_fel.kl1" "$W/fel.kl1"
{ for f in "$W"/*.kl1; do b=$(basename "$f" .kl1); echo "compile('../flib/$b')."; done; echo "halt."; } > "$W/make.in"
cd "$ROOT/emulator" && HOME="$W/home" ./pdss < "$W/make.in" > "$W/make.log" 2>&1
grep -iE "error|warning|undefined|illegal" "$W/make.log"
n=$(ls "$W"/*.sav 2>/dev/null | wc -l | tr -d " "); k=$(ls "$W"/*.kl1 | wc -l | tr -d " ")  # BSD wc pads its count
echo "flib: $n of $k modules saved"
