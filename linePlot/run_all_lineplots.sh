#!/bin/bash
# ===========================================================================
#  run_all_lineplots.sh
# ---------------------------------------------------------------------------
#  Render the per-species SITE x VISIT line plots (mean +/- SE, one coloured
#  line per body site) for all THREE datasets, using each dataset's own
#  statistics table. Figures + summaries are written inside each dataset's
#  RA_stats_*/lineplots/ folder.
#
#      RA_stats_19no1004_1001_1012/lineplots/
#      RA_stats_21no1004/lineplots/
#      RA_stats_subj22/lineplots/
#
#  Prerequisite: run_all_ra_stats.sh has produced the *.site_visit_stats.tsv
#  tables (this driver reads them).
#
#  Usage:  bash run_all_lineplots.sh
#
#  On an HPC cluster you can instead submit the three SLURM jobs:
#      for d in RA_stats_19no1004_1001_1012 RA_stats_21no1004 RA_stats_subj22; do
#          ( cd "$d/lineplots" && sbatch run_plot.job )
#      done
# ===========================================================================
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"

# dataset folder  ->  stats-table stem
declare -A DATASETS=(
  [RA_stats_19no1004_1001_1012]=Species.19no1004_1001_1012.max1.site_visit_stats.tsv
  [RA_stats_21no1004]=Species.21no1004.max1.site_visit_stats.tsv
  [RA_stats_subj22]=Species.subj22.max1.site_visit_stats.tsv
)

for folder in "${!DATASETS[@]}"; do
  stats="${DATASETS[$folder]}"
  echo "=============================================================="
  echo " Plotting $folder/  (from $stats)"
  echo "=============================================================="
  ( cd "$folder/lineplots" && \
      python3 plot_site_visit_lines.py --input "../$stats" --outdir . )
done

echo "All datasets complete. See each RA_stats_*/lineplots/figures/ folder"
echo "for the per-species PNGs plus plot_summary.txt / plot_summary.tsv."
