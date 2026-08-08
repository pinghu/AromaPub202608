#!/usr/bin/env bash
###############################################################################
# run_figure_docs.sh
#
# Job/runner script that (re)generates a Microsoft Word (.docx) figure document
# for every bubble-plot PNG in the project:
#
#   * ./output/*.bubbleplot.png                         -> ./figure_docs/
#   * ./SelectedSpecies/output/*.selected_species.*.png -> ./SelectedSpecies/figure_docs/
#
# Each .docx embeds the figure and provides a publication-ready title, legend
# and Methods section.
#
# Run interactively :  bash run_figure_docs.sh
# Run as SLURM job  :  sbatch run_figure_docs.sh
# (SLURM directives are ignored under plain bash, so one file serves both.)
###############################################################################
#SBATCH --job-name=figure_docs
#SBATCH --output=figure_docs_%j.log
#SBATCH --cpus-per-task=1
#SBATCH --mem=2G
#SBATCH --time=00:10:00

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

PY="${PYTHON:-python3}"
echo "[run] using interpreter: $($PY --version 2>&1)"

# python-docx (and pandas) are required; install on demand if missing.
if ! "$PY" -c "import docx, pandas" 2>/dev/null; then
    echo "[run] installing python dependencies (python-docx pandas) ..."
    "$PY" -m pip install --user --quiet python-docx pandas
fi

# The figures must already exist. Regenerate them first if they are missing.
if ! ls output/*.bubbleplot.png >/dev/null 2>&1; then
    echo "[run] figures not found - generating them first ..."
    "$PY" make_bubbleplots.py
fi

echo "[run] generating Word figure documents ..."
"$PY" make_figure_docs.py

echo "[run] done. Word documents are in:"
echo "        $SCRIPT_DIR/figure_docs"
echo "        $SCRIPT_DIR/SelectedSpecies/figure_docs"
