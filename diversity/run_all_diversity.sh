#!/bin/bash
# ===========================================================================
#  run_all_diversity.sh
# ---------------------------------------------------------------------------
#  Run the alpha/beta diversity pipeline for all three MetaPhlAn4 count files,
#  writing each dataset's results into its own folder.
#
#  Usage:  bash run_all_diversity.sh
#
#  On an HPC cluster you can instead submit the three SLURM jobs:
#      for d in diversity_22 diversity_21no1004 diversity_19no1004_1001_1012; do
#          ( cd "$d" && sbatch run_diversity.job )
#      done
# ===========================================================================
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"

declare -A DATASETS=(
  [diversity_22]=metaphlan4.estimated_count.22
  [diversity_21no1004]=metaphlan4.estimated_count.21no1004
  [diversity_19no1004_1001_1012]=metaphlan4.estimated_count.19no1004_1001_1012
)

for folder in "${!DATASETS[@]}"; do
  data="${DATASETS[$folder]}"
  echo "=============================================================="
  echo " Analysing $data  ->  $folder/"
  echo "=============================================================="
  ( cd "$folder" && python3 diversity_pipeline.py \
        --input "../$data" --outdir . \
        --permutations 999 --seed 42 --min-mean-count 10 )
done

echo "All datasets complete. See each diversity_*/output/ folder."
