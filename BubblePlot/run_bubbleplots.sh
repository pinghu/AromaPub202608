#!/usr/bin/env bash
###############################################################################
# run_bubbleplots.sh
#
# Job/runner script that (re)generates the intimate-skin bubble plots from the
# MetaPhlAn RA tables in this folder.
#
# It can be executed:
#   * interactively on a workstation :  bash run_bubbleplots.sh
#   * as a SLURM batch job           :  sbatch run_bubbleplots.sh
#
# The SLURM directives below are ignored when the script is run with plain bash,
# so a single file works in both settings.
###############################################################################
#SBATCH --job-name=bubbleplots
#SBATCH --output=bubbleplots_%j.log
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=00:15:00

set -euo pipefail

# Resolve the directory that contains this script so it works from anywhere.
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# --- pick a Python interpreter --------------------------------------------- #
PY="${PYTHON:-python3}"
echo "[run_bubbleplots] using interpreter: $($PY --version 2>&1)"

# --- make sure the required libraries are importable ----------------------- #
# (pandas, numpy and matplotlib are the only third-party dependencies)
if ! "$PY" -c "import pandas, numpy, matplotlib" 2>/dev/null; then
    echo "[run_bubbleplots] installing python dependencies (pandas numpy matplotlib) ..."
    "$PY" -m pip install --user --quiet pandas numpy matplotlib
fi

# --- run the plotting pipeline --------------------------------------------- #
echo "[run_bubbleplots] generating figures ..."
"$PY" make_bubbleplots.py

echo "[run_bubbleplots] done. PNGs and tables are in: $SCRIPT_DIR/output"
