#!/usr/bin/env bash
#
# Job file: remove subjects 1004, 1001 and 1012 from the two RA data tables.
#
# For each ../AllIntimateSkin.metaphlan*.RA file it:
#   - reads the subject ID from the 3rd dot-separated token of each column
#     header (BodySite.Visit.SUBJECT.....),
#   - drops every column whose subject ID is 1004, 1001 or 1012 (keeps all
#     others and the taxonomy column, values untouched),
#   - writes <name>.no1004_1001_1012.tsv into ./tsv,
#   - writes summary.tsv (machine-readable) and summary.txt (human-readable).
#
# Usage:  bash run_job.sh          (run from inside this results folder)
#
set -euo pipefail

# Resolve the folder this script lives in, so it works from any CWD.
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$HERE"

SUBJECTS="1004 1001 1012"   # subject IDs to remove
OUTDIR="tsv"                # where per-file TSVs are written
SUMMARY="summary.tsv"
SUMMARY_TXT="summary.txt"

echo "== Removing subjects ${SUBJECTS} from RA tables =="
echo "Working directory: $HERE"
echo "Started: $(date)"

python3 remove_subjects.py \
    --subjects $SUBJECTS \
    --outdir "$OUTDIR" \
    --summary "$SUMMARY" \
    --summary-txt "$SUMMARY_TXT"

echo "Finished: $(date)"
echo "Outputs in: $HERE/$OUTDIR"
echo "Summary   : $HERE/$SUMMARY"
