#!/usr/bin/env bash
###############################################################################
# run_selected_species_bubbleplots.sh
#
# Job/runner script that (re)generates the curated-species bubble plots.
# It processes every species-level MetaPhlAn table (the MetaPhlAn 4.7
# AllIntimateSkin.* files) found in the parent BubblePlot folder, keeping only
# the species listed in selected_species.txt.
#
# It can be executed:
#   * interactively on a workstation :  bash run_selected_species_bubbleplots.sh
#   * as a SLURM batch job           :  sbatch run_selected_species_bubbleplots.sh
#
# The SLURM directives below are ignored when the script is run with plain bash,
# so a single file works in both settings.
###############################################################################
#SBATCH --job-name=sel_species_bubbleplots
#SBATCH --output=sel_species_bubbleplots_%j.log
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=00:15:00

set -euo pipefail

# Resolve the directory that contains this script so it works from anywhere.
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# --- pick a Python interpreter --------------------------------------------- #
PY="${PYTHON:-python3}"
echo "[run] using interpreter: $($PY --version 2>&1)"

# --- make sure the required libraries are importable ----------------------- #
if ! "$PY" -c "import pandas, numpy, matplotlib" 2>/dev/null; then
    echo "[run] installing python dependencies (pandas numpy matplotlib) ..."
    "$PY" -m pip install --user --quiet pandas numpy matplotlib
fi

# --- run the plotting pipeline --------------------------------------------- #
echo "[run] generating curated-species figures ..."
"$PY" make_selected_species_bubbleplots.py

echo "[run] done. PNGs and tables are in: $SCRIPT_DIR/output"
