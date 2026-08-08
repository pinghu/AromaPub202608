#!/bin/bash
# ===========================================================================
#  run_all_ra_stats.sh
# ---------------------------------------------------------------------------
#  Compute per-species SITE x VISIT statistics for all THREE relative-abundance
#  (.RA) tables, writing each dataset's results into its own folder:
#
#      Species.19no1004_1001_1012.max1.RA  ->  RA_stats_19no1004_1001_1012/
#      Species.21no1004.max1.RA            ->  RA_stats_21no1004/
#      Species.subj22.max1.RA             ->  RA_stats_subj22/
#
#  Each folder already contains a copy of the analysis code
#  (ra_site_visit_stats.py) and a SLURM job file (run_stats.job).  This driver
#  simply runs them interactively.
#
#  Usage:  bash run_all_ra_stats.sh
#
#  On an HPC cluster you can instead submit the three SLURM jobs:
#      for d in RA_stats_19no1004_1001_1012 RA_stats_21no1004 RA_stats_subj22; do
#          ( cd "$d" && sbatch run_stats.job )
#      done
# ===========================================================================
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"

# folder  ->  input .RA file (in this directory)
declare -A DATASETS=(
  [RA_stats_19no1004_1001_1012]=Species.19no1004_1001_1012.max1.RA
  [RA_stats_21no1004]=Species.21no1004.max1.RA
  [RA_stats_subj22]=Species.subj22.max1.RA
)

for folder in "${!DATASETS[@]}"; do
  data="${DATASETS[$folder]}"
  echo "=============================================================="
  echo " Analysing $data  ->  $folder/"
  echo "=============================================================="
  ( cd "$folder" && python3 ra_site_visit_stats.py --input "../$data" --outdir . )
done

echo "All datasets complete. See each RA_stats_*/ folder for the"
echo "*.site_visit_stats.tsv result plus summary.txt / summary.tsv."
