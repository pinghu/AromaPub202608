#!/usr/bin/env bash
#
# Job file: re-order Site x Visit columns + draw stacked bar plots for every
# filtered table in THIS folder (*.max<cutoff>.sorted.tsv).
#
# For each filtered table it:
#   - re-orders the Site x Visit columns into the requested site order
#     (Vaginal, Introitus, Labia Minora, Labia Majora, Perineum, Perianal,
#      Mons Pubis, Bikini), visits V2..V8 within each site,
#     -> writes <name>.rearranged.tsv,
#   - draws a publication-quality stacked bar plot (bright, high-contrast
#     colours; space between sites; clear labels) -> <name>.stacked_bar.png,
#   - writes plot_summary.tsv / plot_summary.txt.
#
# Usage:  bash run_plot_job.sh      (run from inside this cutoff folder)
#
set -euo pipefail

# Resolve the folder this script lives in, so it works from any CWD.
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$HERE"

echo "== Re-order Site x Visit + stacked bar plots =="
echo "Working directory: $HERE"
echo "Started: $(date)"

python3 rearrange_and_plot.py

echo "Finished: $(date)"
echo "Outputs in: $HERE"
