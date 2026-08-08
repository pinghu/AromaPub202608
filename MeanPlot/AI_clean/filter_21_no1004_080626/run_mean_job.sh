#!/usr/bin/env bash
#
# Job file: compute the mean of each variable (taxon row) per Site x Visit
# combination for every TSV in ./tsv.
#
# For each ./tsv/*.tsv file it:
#   - groups sample columns by "<Site>.<Visit>" (tokens 1 & 2 of each header),
#   - averages every taxon row across the subjects in each group,
#   - writes <name>.mean_site_visit.tsv into ./mean_by_site_visit,
#   - writes summary.tsv (machine-readable) and summary.txt (human-readable).
#
# Usage:  bash run_mean_job.sh          (run from inside this results folder)
#
set -euo pipefail

# Resolve the folder this script lives in, so it works from any CWD.
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$HERE"

OUTDIR="mean_by_site_visit"

echo "== Mean per Site x Visit for ./tsv/*.tsv =="
echo "Working directory: $HERE"
echo "Started: $(date)"

python3 mean_site_visit.py --outdir "$OUTDIR"

echo "Finished: $(date)"
echo "Outputs in: $HERE/$OUTDIR"
