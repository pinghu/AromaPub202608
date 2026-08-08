#!/usr/bin/env bash
#
# Job file: row-max filter (CUTOFF = 3) + sort of the mean Site x Visit tables,
# with an aggregate 'other' row appended to each result.
#
# For each ../mean_by_site_visit/*.mean_site_visit.tsv file it:
#   - computes each taxon row's max across all Site x Visit columns,
#   - keeps only rows whose row max >= THRESHOLD (=3),
#   - sorts kept rows by row max (largest -> smallest),
#   - appends an 'other' row (per column: 100 - sum of kept taxa),
#   - appends a 'row_max' column,
#   - writes <name>.max3.sorted.tsv into THIS folder,
#   - writes summary.tsv (machine-readable) and summary.txt (human-readable).
#
# Usage:  bash run_maxfilter_job.sh     (run from inside this cutoff folder)
#
set -euo pipefail

# Resolve the folder this script lives in, so it works from any CWD.
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$HERE"

THRESHOLD=3          # row-max cut-off (percent): keep taxa peaking at >= 3%

echo "== Row-max filter (>= ${THRESHOLD}) + sort + 'other' row =="
echo "Working directory: $HERE"
echo "Started: $(date)"

# Outputs default to this folder (code + result + summary together).
python3 maxfilter_sort.py --threshold "$THRESHOLD"

echo "Finished: $(date)"
echo "Outputs in: $HERE"
