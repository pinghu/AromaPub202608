#!/usr/bin/env bash
#
# Job file -- VERSION 2 stacked bar plots (bottom legend, narrow, A4-friendly).
#
# Runs rearrange_and_plot_v2.py on every filtered table in THIS folder
# (*.max<cutoff>.sorted.tsv). For each table it writes, next to the inputs:
#   - <name>.stacked_bar_v2.png   the re-styled figure (legend below the plot,
#                                 narrower panel, larger legend text, visit
#                                 labels on the 'Visit'/blood-drop line),
#   - <name>.figure_v2.docx       a Word file: figure title + legend + methods,
# and once per folder:
#   - plot_summary_v2.tsv / plot_summary_v2.txt.
#
# All outputs carry a `_v2` tag so they do NOT overwrite the version-1 files.
#
# Usage:  bash run_plot_job_v2.sh      (run from inside this cutoff folder)
#
set -euo pipefail

# Resolve the folder this script lives in, so it works from any CWD.
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$HERE"

echo "== Stacked bar plots v2 (bottom legend, A4-friendly) =="
echo "Working directory: $HERE"
echo "Started: $(date)"

python3 rearrange_and_plot_v2.py

echo "Finished: $(date)"
echo "Outputs (*_v2) in: $HERE"
