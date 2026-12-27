#!/bin/sh
# SIMPOS live in a window, one command (OURS, 2026-12-08):
#   pim/tools/simpos.sh [simpos_live.py live options]
# e.g. `tools/simpos.sh` (the debugger's listener), `tools/simpos.sh --start none`
# (the bare screen: open the system menu yourself), `tools/simpos.sh --program exshow`.
# Builds the viewer (tools/winview) on first use, then runs
# tools/simpos_live.py live under pypy3 when it is installed (about 4x
# faster per key once warm, the same steps and frames: psi/README.md
# "Using SIMPOS live"), else python3.  SIMPOS_PY=python3 picks the
# interpreter by hand.
# Files saved in SIMPOS are kept in ~/simpos-disk (--disk DIR, --no-disk;
# the apps' sources are in the tree, --no-sources leaves them out; --held
# boots without your edits): psi/readme/simpos_disk.md.
# SIMPOS_PRINTER=DIR: each page printed in SIMPOS is written there as a PNG
# (psi/readme/spooler.md).
set -eu
cd "$(dirname "$0")/.."
VIEWER=${WINVIEW:-bsv/build-win/winview/winview}
if [ ! -x "$VIEWER" ]; then
    tools/winview/build.sh
fi
# --pimos (PIMOS itself: from a PROMPT.pkl with --program mendels, from
# LINK.pkl alone for KL1 development, psi/kl1dev.py) has not been run under pypy3
# (its tests skip their checkpoint legs here): python3 for it
case " $* " in *" --pimos "*) SIMPOS_PY=${SIMPOS_PY:-python3} ;; esac
if [ -z "${SIMPOS_PY:-}" ]; then
    if command -v pypy3 >/dev/null 2>&1; then SIMPOS_PY=pypy3; else SIMPOS_PY=python3; fi
fi
echo "simpos: $SIMPOS_PY tools/simpos_live.py live $*" >&2
exec "$SIMPOS_PY" -I tools/simpos_live.py live "$@"
