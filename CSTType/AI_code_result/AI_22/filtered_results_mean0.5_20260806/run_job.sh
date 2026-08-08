#!/usr/bin/env bash
#
# Job file: filter *.rearranged relative-abundance tables (row-mean >= 0.5).
#
# Steps performed for every ../*.rearranged file:
#   - compute each row's mean across all sample columns
#   - keep rows whose row mean >= THRESHOLD, sorted largest -> smallest
#   - append an "other" row = 100 - column sum of kept rows (per column)
#   - write a .filtered.tsv and a combined summary.tsv
#
# Usage:  bash run_job.sh          (run from inside this results folder)
#
set -euo pipefail

# Resolve the folder this script lives in, so it works from any CWD.
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$HERE"

THRESHOLD=0.5          # minimum row mean to keep a taxon
OUTDIR="tsv"         # where per-file TSVs are written
SUMMARY="summary.tsv"

echo "== Filtering .rearranged tables (row-mean >= ${THRESHOLD}) =="
echo "Working directory: $HERE"
echo "Started: $(date)"

python3 filter_rearranged.py \
    --threshold "$THRESHOLD" \
    --outdir "$OUTDIR" \
    --summary "$SUMMARY"

echo "Finished: $(date)"
echo "Outputs in: $HERE/$OUTDIR"
echo "Summary   : $HERE/$SUMMARY"
