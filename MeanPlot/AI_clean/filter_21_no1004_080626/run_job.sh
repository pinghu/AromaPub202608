#!/usr/bin/env bash
#
# Job file: remove subject 1004 from the two RA data tables.
#
# For each ../AllIntimateSkin.metaphlan*.RA file it:
#   - reads the subject ID from the 3rd dot-separated token of each column
#     header (BodySite.Visit.SUBJECT.....),
#   - drops every column whose subject ID == 1004 (keeps all others and the
#     taxonomy column, values untouched),
#   - writes <name>.no1004.tsv into ./tsv,
#   - writes summary.tsv (machine-readable) and summary.txt (human-readable).
#
# Usage:  bash run_job.sh          (run from inside this results folder)
#
set -euo pipefail

# Resolve the folder this script lives in, so it works from any CWD.
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$HERE"

SUBJECT=1004         # subject ID to remove
OUTDIR="tsv"         # where per-file TSVs are written
SUMMARY="summary.tsv"
SUMMARY_TXT="summary.txt"

echo "== Removing subject ${SUBJECT} from RA tables =="
echo "Working directory: $HERE"
echo "Started: $(date)"

python3 remove_subject.py \
    --subject "$SUBJECT" \
    --outdir "$OUTDIR" \
    --summary "$SUMMARY" \
    --summary-txt "$SUMMARY_TXT"

echo "Finished: $(date)"
echo "Outputs in: $HERE/$OUTDIR"
echo "Summary   : $HERE/$SUMMARY"
