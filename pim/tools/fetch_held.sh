#!/bin/sh
# Place the pim/ disk-only inputs from the PRIVATE repo npe9/pim-held, with
# every SHA-256 checked.  For cloud sessions and fresh clones: the held ICOT
# archives are tracked in this repo already; what a clone lacks is
#
#   $PIM_CHECKPOINTS/PROMPT.pkl, LINK.pkl, SHA256SUMS   (default ~/pim-checkpoints;
#       docs/oracle_suite.md "The checkpoint rebuilt"; MENDELS_LIVE, mendels_retape,
#       oracle_suite --run, kl1dev, espc ...)
#   pim/docs/nonlocal/cmu/meta/                          (CMU_MANIFEST.md)
#
# Not fetched: slim.pkl (public release pimos36-slim-2026-12-22, MULTICORE.md),
# lit/ ocr/ retypeset/ (literature PDFs and derived text; retypeset is in
# npe9/icot-retypeset), ref/pimf/u3e_boundaries*.pkl (made by record_u3e.py),
# the f4_count checkpoints (F4_CKPT=record makes them), ~/.cache/simpos-live
# (a cache) and ~/simpos-disk (the user's own saved files).
#
#   pim/tools/fetch_held.sh [HELD_DIR]
#
# HELD_DIR (or $PIM_HELD): an existing checkout of npe9/pim-held, e.g. the
# cloud's /home/user/pim-held when the trigger lists it as a source.  Without
# one, /home/user/pim-held is used if present, else the repo is cloned with
# gh (gh auth, or GH_TOKEN/GITHUB_TOKEN) into $TMPDIR.
# A file already in place with the right SHA-256 is kept; one with a different
# SHA-256 is never overwritten (the script stops; move it away first).
# Needs zstd (apt-get install zstd / brew install zstd).
set -eu

PIM=$(cd "$(dirname "$0")/.." && pwd)
DEST=${PIM_CHECKPOINTS:-$HOME/pim-checkpoints}
HELD=${1:-${PIM_HELD:-}}

# full sums of the uncompressed pickles (their prefixes are in docs/oracle_suite.md)
PROMPT_SHA=ae5b1415f2b2e4f41ca9bc6ced620daf2dedec92098564c43f6edd9af230529f
LINK_SHA=0f15d680de0ad50616c24e5bd16757d743674f06e7e1eb9c7dc1937631e03e80
# cmu/meta/SHA256SUMS itself (156 files listed, every file of meta/ but this one)
META_SUMS_SHA=0c235e9a25b41761e9de3cdcf69d4e5a9dc31d46f5c87ff0f5601a68bab798b6

die() { echo "fetch_held: $*" >&2; exit 1; }
if command -v sha256sum >/dev/null 2>&1; then
    sha() { sha256sum "$1" | cut -d' ' -f1; }
    shacheck() { sha256sum -c --quiet "$1"; }
else
    sha() { shasum -a 256 "$1" | cut -d' ' -f1; }
    shacheck() { shasum -a 256 -c --quiet "$1"; }
fi
command -v zstd >/dev/null 2>&1 || die "zstd not found (apt-get install -y zstd, or brew install zstd)"

if [ -z "$HELD" ] && [ -d /home/user/pim-held/pim-checkpoints ]; then
    HELD=/home/user/pim-held
fi
if [ -z "$HELD" ]; then
    HELD=$(mktemp -d "${TMPDIR:-/tmp}/pim-held.XXXXXX")/pim-held
    if command -v gh >/dev/null 2>&1; then
        gh repo clone npe9/pim-held "$HELD" -- -q --depth 1
    else
        T=${GH_TOKEN:-${GITHUB_TOKEN:-}}
        [ -n "$T" ] || die "no HELD_DIR, no gh and no GH_TOKEN/GITHUB_TOKEN"
        git -c credential.helper= -c "http.extraheader=Authorization: Basic $(printf 'x-access-token:%s' "$T" | base64 | tr -d '\n')" \
            clone -q --depth 1 https://github.com/npe9/pim-held.git "$HELD"
    fi
fi
[ -d "$HELD/pim-checkpoints" ] || die "$HELD is not a pim-held checkout"

# the parts as committed
(cd "$HELD/pim-checkpoints" && shacheck PARTS.SHA256SUMS) || die "a part's SHA-256 differs"

mkdir -p "$DEST"
for name in PROMPT LINK; do
    eval want=\$${name}_SHA
    out=$DEST/$name.pkl
    if [ -e "$out" ]; then
        got=$(sha "$out")
        if [ "$got" = "$want" ]; then
            echo "fetch_held: $out already in place (sha256 ok)"
            continue
        fi
        die "$out exists with sha256 $got, not $want; not overwriting"
    fi
    LC_ALL=C cat "$HELD/pim-checkpoints/$name.pkl.zst.part-"* | zstd -q -d --long=30 -o "$out.tmp"
    got=$(sha "$out.tmp")
    [ "$got" = "$want" ] || { rm -f "$out.tmp"; die "$name.pkl decompressed to sha256 $got, not $want"; }
    mv "$out.tmp" "$out"
    echo "fetch_held: $out placed (sha256 ok)"
done
[ -e "$DEST/SHA256SUMS" ] || cp "$HELD/pim-checkpoints/SHA256SUMS" "$DEST/SHA256SUMS"

M=$PIM/docs/nonlocal/cmu/meta
[ "$(sha "$HELD/pim/docs/nonlocal/cmu/meta/SHA256SUMS")" = "$META_SUMS_SHA" ] \
    || die "pim-held's cmu/meta/SHA256SUMS is not the pinned one"
mkdir -p "$M"
(cd "$HELD/pim/docs/nonlocal/cmu/meta" && find . -type f) | while read -r f; do
    src=$HELD/pim/docs/nonlocal/cmu/meta/$f
    if [ -e "$M/$f" ]; then
        cmp -s "$src" "$M/$f" || die "$M/$f differs from pim-held's; not overwriting"
    else
        mkdir -p "$(dirname "$M/$f")"
        cp "$src" "$M/$f"
    fi
done
(cd "$M" && shacheck SHA256SUMS) || die "cmu/meta SHA256SUMS check failed"
n=$(cd "$M" && find . -type f ! -name SHA256SUMS ! -name .DS_Store | wc -l | tr -d ' ')
[ "$n" = "$(wc -l <"$M/SHA256SUMS" | tr -d ' ')" ] || die "cmu/meta holds $n files, SHA256SUMS lists another count"
echo "fetch_held: cmu/meta placed (SHA256SUMS ok)"
echo "fetch_held: done; checkpoints in $DEST"
