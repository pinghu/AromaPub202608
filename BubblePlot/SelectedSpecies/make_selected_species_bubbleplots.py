#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
make_selected_species_bubbleplots.py
=====================================

Publication-quality bubble plots restricted to the **curated species list**
(``selected_species.txt``) for every *species-level* MetaPhlAn table
(the MetaPhlAn 4.7 ``AllIntimateSkin.*`` files).

This is a self-contained deliverable: it reads its inputs from the parent
``BubblePlot`` folder and writes all figures + backing tables into ``output/``
next to this script.

WHAT IS PLOTTED
---------------
* Y-axis : only the species listed in ``selected_species.txt`` (in that order).
           The ``Other`` catch-all entry is intentionally excluded.
* X-axis : the 8 intimate-skin / vaginal body sites.
* Bubble : one per (species, site). Bubble SIZE encodes the mean relative
           abundance (RA, %) of that species at that site, averaged over the 7
           study visits (V2-V8); the value is printed above each bubble. Each
           species row is drawn in its own bright colour.

HOW "MEAN RA" IS COMPUTED
-------------------------
Every input column is ``<Site>.V<visit>`` and already holds the mean RA for that
site x visit. For each species and site we average the 7 visit columns (V2..V8)
to obtain a single "mean RA (%)" value that drives the bubble. Cells whose mean
RA is 0 are left blank (no bubble).

BUBBLE SIZE = CATEGORY (not a raw linear scale)
-----------------------------------------------
RA is strongly right-skewed, so RA is binned into 9 fixed categories (see
``RA_BINS``) that are identical for every figure, making bubbles directly
comparable across the 3 plots. The categories are shown in the size legend.

OUTPUTS (written to ``output/``)
--------------------------------
* ``<name>.selected_species.bubbleplot.png``      - A4 portrait, 300 dpi figure
* ``<name>.selected_species.mean_RA_per_site.tsv``- species x site mean-RA matrix

Author: generated for the 6Fem intimate-skin microbiome publication.
"""

import os
import re
import glob
import colorsys

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")  # headless / cluster-safe backend
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import MultipleLocator

# --------------------------------------------------------------------------- #
# 1. CONFIGURATION                                                            #
# --------------------------------------------------------------------------- #

HERE = os.path.dirname(os.path.abspath(__file__))
# Inputs (TSV tables + curated list) live one directory up, in BubblePlot/.
INPUT_DIR = os.path.abspath(os.path.join(HERE, ".."))
OUTDIR = os.path.join(HERE, "output")

# Curated species list: use a local copy if present, else the one in INPUT_DIR.
SELECTED_SPECIES_FILE = (
    os.path.join(HERE, "selected_species.txt")
    if os.path.exists(os.path.join(HERE, "selected_species.txt"))
    else os.path.join(INPUT_DIR, "selected_species.txt")
)

# Body sites in anatomical order, with publication-friendly display labels.
# Keys are the raw column prefixes (everything before ".V<n>").
SITE_ORDER = [
    "P4S7Introitus",
    "P4S8Vaginal",
    "S1MonsPubis",
    "S2BikiniLegCrease",
    "S3OutLabiaMajora",
    "S4OutLabiaMinora",
    "S5Perineum",
    "S6Perianal",
]
SITE_LABELS = {
    "P4S7Introitus": "Introitus",
    "P4S8Vaginal": "Vaginal",
    "S1MonsPubis": "Mons pubis",
    "S2BikiniLegCrease": "Bikini / leg crease",
    "S3OutLabiaMajora": "Outer labia majora",
    "S4OutLabiaMinora": "Outer labia minora",
    "S5Perineum": "Perineum",
    "S6Perianal": "Perianal",
}

# RA (%) size categories -- shared by every figure for cross-plot comparability.
# A value v is placed in bin i when RA_BINS[i] < v <= RA_BINS[i+1].
RA_BINS = [0.0, 0.1, 0.5, 1.0, 2.5, 5.0, 10.0, 25.0, 50.0, 100.0]
# Marker AREA (points^2) per category. Tuned for a ~29-row A4 page: bold and
# readable, yet without vertical overlap between adjacent rows.
RA_SIZES = [9, 20, 38, 62, 95, 135, 185, 232, 280]
# Legend text for each category.
RA_LABELS = [
    "\u2264 0.1",
    "0.1 \u2013 0.5",
    "0.5 \u2013 1",
    "1 \u2013 2.5",
    "2.5 \u2013 5",
    "5 \u2013 10",
    "10 \u2013 25",
    "25 \u2013 50",
    "50 \u2013 100",
]

# Only print the numeric value above bubbles whose mean RA is >= this threshold.
LABEL_MIN_RA = 0.1

# A4 portrait canvas (inches) and resolution.
A4_W, A4_H = 8.27, 11.69
DPI = 300


# --------------------------------------------------------------------------- #
# 2. HELPERS                                                                  #
# --------------------------------------------------------------------------- #

def clean_taxon_key(name):
    """Normalise a taxon name for fuzzy matching between the curated list and
    the MetaPhlAn lineage strings (handles 'spp.'/'sp.'/underscores/case)."""
    s = name.lower().strip()
    s = s.replace("_", " ")
    s = re.sub(r"\bspp\.?\b", "sp", s)      # 'spp.' / 'spp' -> 'sp'
    s = s.replace(".", " ")                  # drop remaining dots
    s = re.sub(r"\s+", " ", s).strip()
    return s


def pretty_taxon(last_rank):
    """Turn a MetaPhlAn leaf token (e.g. 'Lactobacillus_iners',
    'Corynebacterium_sp_HMSC08D02') into a display label."""
    s = last_rank.replace("_", " ")
    s = re.sub(r"\bsp\b", "sp.", s)          # 'sp' -> 'sp.'
    return s.strip()


def bright_palette(n):
    """Return *n* bright, well-separated RGB colours.

    Hues are stepped by the golden angle (~137.5 deg) so consecutive rows always
    contrast strongly; saturation/value are kept high for vivid colours.
    """
    colors = []
    h = 0.11  # starting hue
    for i in range(n):
        v = 0.92 if (i % 2 == 0) else 0.80
        s = 0.78 if (i % 3) else 0.66
        colors.append(colorsys.hsv_to_rgb(h % 1.0, s, v))
        h += 0.61803398875  # golden-ratio conjugate -> golden-angle hue steps
    return colors


def size_for(ra):
    """Map a mean-RA value to a marker area (points^2); 0 -> None (no bubble)."""
    if ra <= 0:
        return None
    idx = int(np.digitize(ra, RA_BINS[1:], right=True))
    idx = min(idx, len(RA_SIZES) - 1)
    return RA_SIZES[idx]


def fmt_value(v):
    """Compact numeric label for a bubble."""
    if v >= 10:
        return f"{v:.0f}"
    return f"{v:.1f}"


def load_selected_species():
    """Read selected_species.txt -> ordered list of curated species names,
    dropping the 'Other' catch-all entry (excluded from these figures)."""
    with open(SELECTED_SPECIES_FILE) as fh:
        names = [ln.strip() for ln in fh if ln.strip()]
    return [n for n in names if n.lower() not in ("other", "others")]


# --------------------------------------------------------------------------- #
# 3. DATA PREP                                                                #
# --------------------------------------------------------------------------- #

def build_mean_ra_matrix(tsv_path):
    """Read a species-level MetaPhlAn RA table and return a DataFrame
    (species x sites) of mean RA (%) averaged over visits V2..V8."""
    df = pd.read_csv(tsv_path, sep="\t")
    level = df.columns[0]

    def leaf(lineage):                       # last '.'-field, minus rank prefix
        tok = str(lineage).split(".")[-1]
        return re.sub(r"^[a-z]__", "", tok)

    df["_leaf"] = df[level].map(leaf)
    value_cols = [c for c in df.columns
                  if c not in (level, "row_max", "_leaf")]

    site_means = {}
    for site in SITE_ORDER:
        cols = [c for c in value_cols if re.sub(r"\.V\d+$", "", c) == site]
        if cols:
            site_means[SITE_LABELS[site]] = df[cols].mean(axis=1)

    matrix = pd.DataFrame(site_means)
    matrix.index = df["_leaf"].values
    return matrix, level


def select_curated_species(matrix):
    """Keep only the curated species, in the list's order. Returns the ordered
    sub-matrix with pretty display names as the index."""
    leaf_key = {clean_taxon_key(pretty_taxon(ix)): ix for ix in matrix.index}

    rows, labels = [], []
    for name in load_selected_species():
        src = leaf_key.get(clean_taxon_key(name))
        if src is not None:
            rows.append(src)
            labels.append(pretty_taxon(src))
        else:
            print(f"  [warn] selected species not found in table: {name}")

    sub = matrix.loc[rows].copy()
    sub.index = labels
    return sub


# --------------------------------------------------------------------------- #
# 4. PLOTTING                                                                 #
# --------------------------------------------------------------------------- #

def make_plot(matrix, title, out_png):
    n_taxa = matrix.shape[0]
    n_site = matrix.shape[1]
    sites = list(matrix.columns)
    colors = bright_palette(n_taxa)

    fig = plt.figure(figsize=(A4_W, A4_H), dpi=DPI)
    # Fixed margins: long species names on the left, rotated site labels on the
    # bottom, and the size legend on the right (plot box ends at x=0.80 so the
    # legend is never clipped on the A4 canvas).
    left = 0.285
    ax = fig.add_axes([left, 0.115, 0.80 - left, 0.80])

    # faint guide grid so the eye can track rows / columns across the page
    ax.set_axisbelow(True)
    ax.grid(True, which="major", color="0.90", linewidth=0.5, zorder=0)

    for r, taxon in enumerate(matrix.index):
        for c, site in enumerate(sites):
            ra = float(matrix.iloc[r, c])
            s = size_for(ra)
            if s is None:
                continue
            ax.scatter(c, r, s=s, color=colors[r], edgecolors="0.25",
                       linewidths=0.35, zorder=3)
            if ra >= LABEL_MIN_RA:
                r_pts = np.sqrt(s / np.pi)
                ax.annotate(fmt_value(ra), (c, r),
                            textcoords="offset points",
                            xytext=(0, r_pts + 1.2),
                            ha="center", va="bottom",
                            fontsize=5.2, color="0.15", zorder=4)

    ax.set_xlim(-0.6, n_site - 0.4)
    ax.set_ylim(-0.7, n_taxa - 0.3)
    ax.invert_yaxis()                        # first species at the top
    ax.xaxis.set_major_locator(MultipleLocator(1))
    ax.yaxis.set_major_locator(MultipleLocator(1))

    ax.set_xticks(range(n_site))
    ax.set_xticklabels(sites, rotation=40, ha="right",
                       rotation_mode="anchor", fontsize=8)
    ax.set_yticks(range(n_taxa))
    ax.set_yticklabels(matrix.index, fontsize=8)
    for lab in ax.get_yticklabels():         # italic species names
        lab.set_fontstyle("italic")

    ax.tick_params(axis="both", length=0)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for spine in ("left", "bottom"):
        ax.spines[spine].set_color("0.5")

    ax.set_xlabel("Body site", fontsize=10, labelpad=8, weight="bold")
    ax.set_ylabel("Species", fontsize=10, labelpad=8, weight="bold")
    ax.set_title(title, fontsize=11, weight="bold", pad=12)

    # ---- size legend (bubble size = mean RA category) -------------------- #
    handles = [
        Line2D([0], [0], marker="o", linestyle="none",
               markerfacecolor="0.35", markeredgecolor="0.2",
               markeredgewidth=0.35, markersize=np.sqrt(sz), label=lab)
        for sz, lab in zip(RA_SIZES, RA_LABELS)
    ]
    leg = fig.legend(handles=handles, title="Mean relative\nabundance (%)",
                     loc="upper left", bbox_to_anchor=(0.815, 0.88),
                     frameon=False, labelspacing=1.15, handletextpad=0.9,
                     borderpad=0.8, fontsize=7.5, title_fontsize=8.5)
    leg._legend_box.align = "left"

    fig.savefig(out_png, dpi=DPI)
    plt.close(fig)


# --------------------------------------------------------------------------- #
# 5. DRIVER                                                                   #
# --------------------------------------------------------------------------- #

def title_for(fname):
    """Human-readable title derived from the file name."""
    if "no1004_1001_1012" in fname:
        cohort = "excl. subjects 1004, 1001, 1012"
    elif "no1004" in fname:
        cohort = "excl. subject 1004"
    else:
        cohort = "all subjects"
    return ("Curated species relative abundance across body sites\n"
            f"MetaPhlAn 4.7 \u2014 {cohort}")


def is_species_table(tsv_path):
    """True if the table is species-level (first column header == 'Species')."""
    with open(tsv_path) as fh:
        first = fh.readline().split("\t", 1)[0].strip()
    return first.lower() == "species"


def main():
    os.makedirs(OUTDIR, exist_ok=True)

    all_tsvs = sorted(glob.glob(os.path.join(INPUT_DIR, "*.tsv")))
    species_tsvs = [f for f in all_tsvs if is_species_table(f)]
    if not species_tsvs:
        raise SystemExit(f"No species-level *.tsv tables found in {INPUT_DIR}")

    print(f"[i] curated species list : {SELECTED_SPECIES_FILE}")
    print(f"[i] species tables found : {len(species_tsvs)}")

    for tsv in species_tsvs:
        base = os.path.splitext(os.path.basename(tsv))[0]
        print(f"[+] {base}")
        matrix, _ = build_mean_ra_matrix(tsv)
        matrix = select_curated_species(matrix)

        tsv_out = os.path.join(OUTDIR, base + ".selected_species.mean_RA_per_site.tsv")
        matrix.round(4).to_csv(tsv_out, sep="\t")

        png_out = os.path.join(OUTDIR, base + ".selected_species.bubbleplot.png")
        make_plot(matrix, title_for(base), png_out)
        print(f"    -> {os.path.relpath(png_out, HERE)}  "
              f"({matrix.shape[0]} species x {matrix.shape[1]} sites)")

    print("[done] all figures written to", os.path.relpath(OUTDIR, HERE))


if __name__ == "__main__":
    main()
