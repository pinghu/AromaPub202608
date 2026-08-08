#!/bin/bash
# ===========================================================================
#  run_all_reports.sh
# ---------------------------------------------------------------------------
#  Build the biological-significance report (interactive HTML + Word .docx +
#  overview/representative figures + filtered TSV + summary) for all THREE
#  datasets. For every dataset we keep the species that are BOTH spatially
#  structured (Kruskal-Wallis site p<=0.05) AND temporally dynamic (at least
#  one paired-Wilcoxon V3-vs-visit p<=0.05), annotate them with curated
#  ecological / health context and references, and write everything inside
#  each dataset's RA_stats_*/report/ folder.
#
#      RA_stats_19no1004_1001_1012/report/
#      RA_stats_21no1004/report/
#      RA_stats_subj22/report/
#
#  Prerequisite: run_all_ra_stats.sh has produced the *.site_visit_stats.tsv
#  tables, and run_all_lineplots.sh has produced lineplots/figures/ (the
#  report copies a few of those per-species trajectories as representatives).
#
#  Requires: python3 with pandas, numpy, scipy, matplotlib, plotly, jinja2,
#            python-docx.
#
#  Usage:  bash run_all_reports.sh
#
#  On an HPC cluster you can instead submit the three SLURM jobs:
#      for d in RA_stats_19no1004_1001_1012 RA_stats_21no1004 RA_stats_subj22; do
#          ( cd "$d/report" && sbatch run_report.job )
#      done
# ===========================================================================
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"

# dataset folder  ->  short name (== stats-table tag)
declare -A DATASETS=(
  [RA_stats_19no1004_1001_1012]=19no1004_1001_1012
  [RA_stats_21no1004]=21no1004
  [RA_stats_subj22]=subj22
)

ALPHA=0.05   # significance threshold for both filters

for folder in "${!DATASETS[@]}"; do
  name="${DATASETS[$folder]}"
  stats="Species.${name}.max1.site_visit_stats.tsv"
  echo "=============================================================="
  echo " Report $folder/  (from $stats, alpha=$ALPHA)"
  echo "=============================================================="
  ( cd "$folder/report" && \
      python3 significant_species_report.py \
        --input  "../$stats" \
        --outdir . \
        --name   "$name" \
        --alpha  "$ALPHA" )
done

echo "All datasets complete. Each RA_stats_*/report/ folder now contains:"
echo "  <name>.report.html            interactive HTML report"
echo "  <name>.report.docx            Word report"
echo "  <name>.significant_species.tsv filtered results table"
echo "  figures/                      overview + representative PNGs"
echo "  summary.txt                   plain-text summary"
