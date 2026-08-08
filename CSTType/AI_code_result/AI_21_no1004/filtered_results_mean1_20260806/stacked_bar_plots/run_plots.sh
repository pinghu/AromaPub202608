#!/usr/bin/env bash
#
# Job file: render publication stacked bar plots for the mean1 set (row mean >=1)
# and write a matching Word (.docx) caption file for every figure.
# Outputs (PNG + DOCX) are written next to this script.
#
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$HERE"

echo "== Stacked bar plots + Word captions (row mean >=1) =="
echo "Started: $(date)"

python3 plot_stacked_bars.py --tsvdir ../tsv --outdir . --label ">=1"
python3 make_word_docs.py   --tsvdir ../tsv --outdir . --label ">=1"

echo "Finished: $(date)"
echo "PNG + DOCX in: $HERE"
