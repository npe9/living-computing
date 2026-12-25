#!/bin/sh
# Tools for ./run_tests.sh on Ubuntu 24.04 x86_64 (a cloud sandbox), as
# root.  Python 3.11+, a C/C++ compiler and make are assumed present.
#
#   pim/tools/cloud_setup.sh [PREFIX]      (default PREFIX: /opt)
#   . PREFIX/pim-env.sh
#   cd pim && nohup ./run_tests.sh >LOG 2>&1 &
#
# Measured 2026-12-24 at ab71a8f5 on 4 cores and 15 GB with no swap: about
# 13.5 h (f4_count --boot 6 h, one process; --injections 3 h).  Run it
# detached: it outlives a tool's time limit.
#
# pim-env.sh sets F4_JOBS=4: at the default 6 the kernel killed three
# injection runs for lack of memory, which the suite reports as FAIL rows.
# At 4: 1257 of 1257 as pinned in 3 h 01 m, no kills, 4.8 GB free at the
# lowest sample.
# z3 is oss-cad-suite's (4.15.5): Ubuntu's 4.8.12 did not finish
# asm/pu_smt.py --check in 10 minutes (34 s with 4.15.5).
set -eu
PREFIX=${1:-/opt}
BSC_VERSION=2026.01
OSS_DATE=2026-12-01

apt-get update
DEBIAN_FRONTEND=noninteractive apt-get install -y \
    pypy3 tcl itcl3 m4 pkg-config libsdl2-dev

mkdir -p "$PREFIX/bsc" "$PREFIX/oss"
B=$PREFIX/bsc/bsc-$BSC_VERSION-ubuntu-24.04
if [ ! -x "$B/bin/bsc" ]; then
    curl -sSfL "https://github.com/B-Lang-org/bsc/releases/download/$BSC_VERSION/bsc-$BSC_VERSION-ubuntu-24.04.tar.gz" \
        | tar xz -C "$PREFIX/bsc"
fi
# the bsv/*.sh scripts expect Homebrew's libexec/lib beside bin/
mkdir -p "$B/libexec"
ln -sfn ../lib "$B/libexec/lib"

O=$PREFIX/oss/oss-cad-suite
if [ ! -x "$O/bin/sby" ]; then
    curl -sSfL "https://github.com/YosysHQ/oss-cad-suite-build/releases/download/$OSS_DATE/oss-cad-suite-linux-x64-$(echo $OSS_DATE | tr -d -).tgz" \
        | tar xz -C "$PREFIX/oss"
fi

# oss-cad-suite goes last on PATH, so its own tools do not shadow the system's
cat >"$PREFIX/pim-env.sh" <<EOF
export BSC_BIN=$B/bin/bsc
export Z3=$O/bin/z3
export PATH=\$PATH:$O/bin
export F4_JOBS=4
EOF
echo "cloud_setup: done; now:  . $PREFIX/pim-env.sh"
