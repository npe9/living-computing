#!/bin/sh
# Regenerate the file-system selector census of docs/simpos/subsystems/file_system.md §3
# (OURS tooling, 2026-12-14; read-only on the repo).  The held archives are read in memory
# from the main checkout's gitignored pim/docs/nonlocal (PIM_NONLOCAL overrides it).
# Outputs go to OUT (default a temporary directory: esp.pkl and the *.jsonl are ~90 MB and
# derived from third-party code, so they never go into git); then copy OUT/selectors.tsv and
# OUT/selectors_cesp.tsv over docs/simpos/subsystems/notes/file_system_selectors*.tsv.
# About 2 minutes.
#   sh docs/simpos/subsystems/tools/fs_selectors/run.sh [OUT]
set -e
D=$(cd "$(dirname "$0")" && pwd)
OUT=${1:-${TMPDIR:-/tmp}/fs_selectors}
mkdir -p "$OUT"
python3 -I "$D/inventory.py" "$OUT" 2>"$OUT/inv.log"     # esp.pkl, inventory.tsv, ptf_members.tsv
python3 -I "$D/esp_sends.py" "$OUT" 2>"$OUT/sends.log"   # esp_sends.jsonl, esp_stats.tsv
python3 -I "$D/ptf_sends.py" "$OUT" 2>"$OUT/ptf.log"     # ptf_sends.jsonl
python3 -I "$D/aggregate.py" "$OUT"                      # selectors.tsv, selectors_cesp.tsv, summary.txt
python3 -I "$D/prose.py" "$OUT"                          # prose.tsv
python3 -I "$D/recall.py" "$OUT"                         # recall check vs SIMPOS_MODELS
python3 -I "$D/stats.py" "$OUT"                          # report numbers
