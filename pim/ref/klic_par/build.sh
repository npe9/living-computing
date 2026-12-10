#!/bin/sh
# OURS. Build KLIC 3.002 (ICOT Free Software, held, not in git) from the
# held archive, on macOS arm64 with clang, into a scratch directory:
# the sequential runtime, the distributed runtime over the `shm`
# transport, and the shared-memory runtime.
#
# Usage: build.sh WORKDIR
#   WORKDIR must not exist or be empty; the archive is extracted there.
#   KLIC_TGZ overrides the archive path.
#
# Configure is not run (it scans a libc.a, which macOS does not have,
# and it only knows SPARC/Alpha/i386 for shared memory). Its outputs
# (include/klic/config.h, Makefile, runtime/Makefile, include/Makefile)
# are written here from its own templates (Configure:1011-1262, and
# runtime/config/shm/*.sh), as the KLIC 2.002 recipe in
# docs/pkl1/klic_oracle/README.md does.
set -eu

HERE=$(cd "$(dirname "$0")" && pwd)
PIM=$(cd "$HERE/../.." && pwd)
WORK=${1:?usage: build.sh WORKDIR}
TGZ=${KLIC_TGZ:-}
if [ -z "$TGZ" ]; then
  # this tree, else the main checkout (a worktree may lack the held files)
  MAIN=$(cd "$PIM" 2>/dev/null && cd "$(git rev-parse --git-common-dir 2>/dev/null)/.." 2>/dev/null && pwd) || MAIN=
  for c in "$PIM/docs/nonlocal/icot-other/pub/klic/v3.0/klic-3.002.tgz" \
           "$MAIN/pim/docs/nonlocal/icot-other/pub/klic/v3.0/klic-3.002.tgz"; do
    if [ -f "$c" ]; then TGZ=$c; break; fi
  done
fi
[ -n "$TGZ" ] && [ -f "$TGZ" ] || { echo "klic-3.002.tgz not found (set KLIC_TGZ)"; exit 2; }
SHA=a69b46164091577f52535cb00e661181deb9ba5031751a000ee4249b403fbc40
got=$(shasum -a 256 "$TGZ" | cut -d' ' -f1)
[ "$got" = "$SHA" ] || { echo "checksum mismatch: $got"; exit 2; }

mkdir -p "$WORK"
[ -z "$(ls -A "$WORK")" ] || { echo "$WORK is not empty"; exit 2; }
WORK=$(cd "$WORK" && pwd)
tar -xzf "$TGZ" -C "$WORK"
K=$WORK/klic-3.002
PREFIX=$WORK/prefix

# --- the patches (OURS): clang fixes, and the ARM64 lock/barrier branches
patch -s -p1 -d "$K" < "$HERE/klic-3.002-arm64.diff"
cp "$HERE/lock_arm64.c" "$K/runtime/config/shm/lock.c"

# --- include/klic/config.h (Configure:1011-1105 + shm config.h.sh)
CCOPTS="-std=gnu89 -w -Wno-error -Wno-implicit-function-declaration -Wno-int-conversion -Wno-incompatible-pointer-types -Wno-return-type -Wno-return-mismatch -Wno-implicit-int -fcommon"
sed -e "s|PREFIXDIR|$PREFIX|g" -e "s|CCOPTS|$CCOPTS|" \
  "$HERE/config.h.in" > "$K/include/klic/config.h"

# --- Makefile (Configure:1120-1218, root.mk.sh of the shm transport)
{
  sed -e "s|PREFIXDIR|$PREFIX|g" -e "s|CCOPTS|$CCOPTS|" "$HERE/Makefile.head.in"
  printf '\nKL1SELFCOMP=kl1cmp\n\nall:\tself\n\ninstall:\tinstall-basics\n\n'
  cat "$K/Makefile.tail"
} > "$K/Makefile"
# KLIC_ARCHIVES (optional) narrows the libraries, e.g. "libklic.a libklict.a libklicd.a"
if [ -n "${KLIC_ARCHIVES:-}" ]; then
  sed -i '' -e "s|^ARCHIVES = .*|ARCHIVES = $KLIC_ARCHIVES|" "$K/Makefile"
fi

# --- runtime/Makefile (Configure:1223-1246)
{
  cat "$K/runtime/Makefile.head"
  # runtime/config/shm/runtime.mk.sh, with lock.s -> lock.c (OURS lock)
  ( cd "$K" && sh runtime/config/shm/runtime.mk.sh ) | sed -e 's/lock\.s/lock.c/g' \
    -e 's|\$(CC) -c lock.c|$(CC) $(CFLAGS) -c lock.c|'
  cat "$K/runtime/Makefile.tail"
  cat "$K/runtime/config/shm/runtimedep.mk"
} > "$K/runtime/Makefile"

# --- include/Makefile (Configure:1250-1254)
{ ( cd "$K" && sh runtime/config/shm/include.mk.sh ); cat "$K/include/Makefile.tail"; } > "$K/include/Makefile"

# --- setupcomm shm: link the transport's .c/.h into runtime/ and include/klic/
( cd "$K/runtime" && LN="ln -s" ./setupcomm -install shm )
printf "DEF_LN='ln -s'\n" > "$K/config.sh"

# --- build. The runtime sub-make sets ARCHIVES; the seq, dist (libklicd)
# and shm (libklics) libraries are all built.
mkdir -p "$PREFIX"
( cd "$K" && make all >"$WORK/make_all.log" 2>&1 ) || { tail -30 "$WORK/make_all.log"; exit 1; }
echo "built: $K"
