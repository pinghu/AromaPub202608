#!/bin/bash
# ===========================================================================
#  run_all_visit_trend.sh
# ---------------------------------------------------------------------------
#  Per-site VISIT (temporal) trend analysis of alpha diversity for all three
#  MetaPhlAn4 count files, writing each dataset's results into its own folder.
#
#  For each dataset this produces, under <folder>/output/:
#    figures/  visit_trend_shannon.png, visit_trend_observed.png
#              (per-site mean +/- SE of the metric across visits V2..V8)
#    tables/   visit_mean_se_*.tsv      (the plotted values)
#              visit_stats_*_long.tsv   (Kruskal-Wallis per site + Wilcoxon
#                                        V3-vs-every-visit, tidy, BH-adjusted)
#              visit_stats_*_pmatrix.tsv(compact per-site p-value matrix)
#  plus <folder>/SUMMARY.txt.
#
#  Usage:  bash run_all_visit_trend.sh
#
#  On an HPC cluster submit the SLURM jobs instead:
#      for d in visit_trend_22 visit_trend_21no1004 visit_trend_19no1004_1001_1012; do
#          ( cd "$d" && sbatch run_visit_trend.job )
#      done
# ===========================================================================
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"

declare -A DATASETS=(
  [visit_trend_22]=metaphlan4.estimated_count.22
  [visit_trend_21no1004]=metaphlan4.estimated_count.21no1004
  [visit_trend_19no1004_1001_1012]=metaphlan4.estimated_count.19no1004_1001_1012
)

for folder in "${!DATASETS[@]}"; do
  data="${DATASETS[$folder]}"
  echo "=============================================================="
  echo " Visit-trend analysis of $data  ->  $folder/"
  echo "=============================================================="
  ( cd "$folder" && python3 visit_trend_analysis.py \
        --input "../$data" --outdir . --min-mean-count 10 )
done

echo "All datasets complete. See each visit_trend_*/output/ folder."
