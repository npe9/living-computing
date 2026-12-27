#!/bin/sh
# SIMPOS live on the native engine (OURS; README.md "How to run it"):
#   ref/psinative/simpos.sh [simpos_live.py live options]     SIMPOS alone
#   ref/psinative/simpos.sh --with-pimos [--n N] [options]    PIMOS on N PEs beside it
# tools/simpos.sh's session and options (psi/README.md "Using SIMPOS live"),
# the instructions run by ref/psinative instead of psi/kl0.py.  Builds what
# is missing: the engine, the viewer (tools/winview, SDL2) and, with PIMOS,
# ref/native.  SIMPOS_PY names the python3 (3.12 or later).
set -eu
cd "$(dirname "$0")/../.."
PY=${SIMPOS_PY:-python3}
both=
if [ "${1:-}" = --with-pimos ]; then both=1; shift; fi
PYO3_PYTHON=$(command -v "$PY") cargo build --release --quiet --manifest-path ref/psinative/Cargo.toml
[ -z "$both" ] || cargo build --release --quiet --manifest-path ref/native/Cargo.toml
[ -x "${WINVIEW:-bsv/build-win/winview/winview}" ] || tools/winview/build.sh
export PSI_ENGINE=native
# the packages loaded and the stand-ins compiled, kept between runs (psinative.py)
export PSINATIVE_CACHE="${PSINATIVE_CACHE-${XDG_CACHE_HOME:-$HOME/.cache}/psinative}"
if [ -n "$both" ]; then
    exec "$PY" ref/psinative/both.py live "$@"
fi
exec "$PY" -I tools/simpos_live.py live "$@"
