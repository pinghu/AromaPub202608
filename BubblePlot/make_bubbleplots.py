#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
make_bubbleplots.py
===================

Publication-quality bubble plots of taxon relative abundance across body sites
for the "AllIntimateSkin" MetaPhlAn RA tables.

WHAT IS PLOTTED
---------------
* Y-axis : taxa (species for MetaPhlAn 4.7 tables, genera for 4.6 tables)
* X-axis : the 8 intimate-skin / vaginal body sites
* Bubble : one bubble per (taxon, site). The bubble SIZE encodes the mean
           relative abundance (RA, %) of that taxon at that site, averaged over
           the 7 study visits (V2-V8). The mean RA value is also printed above
           each bubble. Each taxon row is drawn in its own bright colour.

HOW "MEAN RA" IS COMPUTED
-------------------------
Every input column is named ``<Site>.V<visit>`` and already holds the mean RA
for that site x visit. For each taxon and each site we average the 7 visit
columns (V2..V8) to obtain a single "mean RA (%)" value that drives the bubble.
Cells with mean RA == 0 are left blank (no bubble), exactly like the reference
figure.

BUBBLE SIZE = CATEGORY (not a raw linear scale)
-----------------------------------------------
RA is heavily right-skewed (median ~0.3 %, max ~57 %), so a linear size scale
would make small-but-real taxa invisible. Instead RA is binned into 9 fixed
categories (see ``RA_BINS``) and each category is mapped to a fixed bubble size
(``RA_SIZES``). The same categories are used for every plot so bubbles are
directly comparable across the 6 figures, and they are shown in the size legend.

OUTPUTS (written to ``output/``)
--------------------------------
* ``<name>.bubbleplot.png``  - the A4 (portrait, 300 dpi) figure
* ``<name>.mean_RA_per_site.tsv`` - the taxon x site mean-RA matrix behind it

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
OUTDIR = os.path.join(HERE, "output")
SELECTED_SPECIES_FILE = os.path.join(HERE, "selected_species.txt")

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
# Marker AREA (points^2) for each of the 9 categories -- increasing, tuned so the
# largest bubble still fits one row on a 37-row A4 page without heavy overlap.
RA_SIZES = [7, 16, 30, 50, 78, 112, 155, 195, 240]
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

# Only print the numeric value above bubbles whose mean RA is >= this threshold
# (keeps trace-level bubbles visible but unlabelled so the figure stays clean).
LABEL_MIN_RA = 0.1

# A4 portrait canvas (inches) and resolution.
A4_W, A4_H = 8.27, 11.69
DPI = 300

# Files to skip when auto-discovering *.tsv inputs.
NON_DATA_TSV = set()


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
    'Corynebacterium_sp_HMSC08D02', 'other') into a display label."""
    if last_rank.lower() in ("other", "others", "unclassified"):
        return "Other"
    s = last_rank.replace("_", " ")
    s = re.sub(r"\bsp\b", "sp.", s)          # 'sp' -> 'sp.'
    return s.strip()


def bright_palette(n):
    """Return *n* bright, well-separated RGB colours.

    Hues are stepped by the golden angle (~137.5 deg) so that consecutive rows
    always contrast strongly; saturation/value are kept high for vivid colours.
    """
    colors = []
    h = 0.11  # starting hue
    for i in range(n):
        # alternate the value a little to further separate similar hues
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
    """Read selected_species.txt -> ordered list of curated display names."""
    with open(SELECTED_SPECIES_FILE) as fh:
        names = [ln.strip() for ln in fh if ln.strip()]
    return names


# --------------------------------------------------------------------------- #
# 3. DATA PREP                                                                #
# --------------------------------------------------------------------------- #

def build_mean_ra_matrix(tsv_path):
    """Read a MetaPhlAn RA table and return:

    matrix : DataFrame (taxa x sites) of mean RA (%) over visits V2..V8
    level  : 'Species' or 'Genus' (from the first column header)
    """
    df = pd.read_csv(tsv_path, sep="\t")
    level = df.columns[0]

    # leaf token of the lineage = last '.'-separated field, minus rank prefix
    def leaf(lineage):
        tok = str(lineage).split(".")[-1]
        return re.sub(r"^[a-z]__", "", tok)

    df["_leaf"] = df[level].map(leaf)

    value_cols = [c for c in df.columns
                  if c not in (level, "row_max", "_leaf")]

    # average the visit columns belonging to each site
    site_means = {}
    for site in SITE_ORDER:
        cols = [c for c in value_cols if re.sub(r"\.V\d+$", "", c) == site]
        if cols:
            site_means[SITE_LABELS[site]] = df[cols].mean(axis=1)

    matrix = pd.DataFrame(site_means)
    matrix.index = df["_leaf"].values
    return matrix, level


def order_taxa(matrix, level):
    """Choose which taxa (rows) to display and in which order.

    * Species tables (4.7): use the curated selected_species.txt list/order.
    * Genus  tables (4.6): keep every genus, in the file's own (abundance-
      sorted) order, with 'other' moved to the bottom.
    """
    leaf_key = {clean_taxon_key(pretty_taxon(ix)): ix for ix in matrix.index}

    if level == "Species":
        wanted = load_selected_species()
        rows, labels = [], []
        for name in wanted:
            if name.strip().lower() in ("other", "others"):
                continue                          # 'Other' row excluded by request
            key = clean_taxon_key(name)
            src = leaf_key.get(key)
            if src is None:                       # tolerate near-misses
                for k, ix in leaf_key.items():
                    if k == key:
                        src = ix
                        break
            if src is not None:
                rows.append(src)
                labels.append(pretty_taxon(src))
            else:
                print(f"  [warn] selected species not found in table: {name}")
        sub = matrix.loc[rows].copy()
        sub.index = labels
        return sub

    # genus table: keep every genus except the 'other' catch-all (excluded by request)
    idx = list(matrix.index)
    ordered = [i for i in idx if i.lower() not in ("other", "others")]
    sub = matrix.loc[ordered].copy()
    sub.index = [pretty_taxon(i) for i in ordered]
    return sub


# --------------------------------------------------------------------------- #
# 4. PLOTTING                                                                 #
# --------------------------------------------------------------------------- #

def make_plot(matrix, level, title, out_png):
    n_taxa = matrix.shape[0]
    n_site = matrix.shape[1]
    sites = list(matrix.columns)

    colors = bright_palette(n_taxa)

    fig = plt.figure(figsize=(A4_W, A4_H), dpi=DPI)
    # margins leave room for long taxa names (left), rotated site labels
    # (bottom) and the size legend (right). The plotting box always ends at
    # x=0.80 so the legend on the right is never clipped on the A4 canvas.
    left = 0.285 if level == "Species" else 0.245
    ax = fig.add_axes([left, 0.115, 0.80 - left, 0.80])
    label_fs = 5.2 if n_taxa <= 30 else 4.6

    # faint guide grid so the eye can track rows/columns across the page
    ax.set_axisbelow(True)
    ax.grid(True, which="major", color="0.90", linewidth=0.5, zorder=0)

    # draw bubbles row by row (so each taxon keeps its own colour)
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
                            fontsize=label_fs, color="0.15", zorder=4)

    # axes limits / ticks
    ax.set_xlim(-0.6, n_site - 0.4)
    ax.set_ylim(-0.7, n_taxa - 0.3)
    ax.invert_yaxis()                       # first taxon at the top
    ax.xaxis.set_major_locator(MultipleLocator(1))
    ax.yaxis.set_major_locator(MultipleLocator(1))

    ax.set_xticks(range(n_site))
    ax.set_xticklabels(sites, rotation=40, ha="right",
                       rotation_mode="anchor", fontsize=8)
    ax.set_yticks(range(n_taxa))
    ax.set_yticklabels(matrix.index, fontsize=7 if n_taxa > 30 else 8)

    # italicise taxa names (species/genus), but not the 'Other' catch-all
    for lab in ax.get_yticklabels():
        if lab.get_text() != "Other":
            lab.set_fontstyle("italic")

    ax.tick_params(axis="both", length=0)   # ticks off, keep labels
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for spine in ("left", "bottom"):
        ax.spines[spine].set_color("0.5")

    ax.set_xlabel("Body site", fontsize=10, labelpad=8, weight="bold")
    ax.set_ylabel("Species" if level == "Species" else "Genus",
                  fontsize=10, labelpad=8, weight="bold")
    ax.set_title(title, fontsize=11, weight="bold", pad=12)

    # ---- size legend (bubble size = mean RA category) -------------------- #
    handles = [
        Line2D([0], [0], marker="o", linestyle="none",
               markerfacecolor="0.35", markeredgecolor="0.2",
               markeredgewidth=0.35,
               markersize=np.sqrt(sz),            # pts diameter ~ sqrt(area)
               label=lab)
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
    ver = "4.7 (species)" if "metaphlan4.7" in fname else "4.6 (genus)"
    if "no1004_1001_1012" in fname:
        cohort = "excl. subjects 1004, 1001, 1012"
    elif "no1004" in fname:
        cohort = "excl. subject 1004"
    else:
        cohort = "all subjects"
    return ("Mean relative abundance of intimate-skin taxa across body sites\n"
            f"MetaPhlAn {ver} \u2014 {cohort}")


def main():
    os.makedirs(OUTDIR, exist_ok=True)
    tsvs = sorted(glob.glob(os.path.join(HERE, "*.tsv")))
    tsvs = [f for f in tsvs if os.path.basename(f) not in NON_DATA_TSV]

    for tsv in tsvs:
        base = os.path.splitext(os.path.basename(tsv))[0]
        print(f"[+] {base}")
        matrix, level = build_mean_ra_matrix(tsv)
        matrix = order_taxa(matrix, level)

        # save the numeric matrix that backs the figure
        tsv_out = os.path.join(OUTDIR, base + ".mean_RA_per_site.tsv")
        matrix.round(4).to_csv(tsv_out, sep="\t")

        png_out = os.path.join(OUTDIR, base + ".bubbleplot.png")
        make_plot(matrix, level, title_for(base), png_out)
        print(f"    -> {os.path.relpath(png_out, HERE)}  "
              f"({matrix.shape[0]} taxa x {matrix.shape[1]} sites)")

    print("[done] all figures written to", os.path.relpath(OUTDIR, HERE))


if __name__ == "__main__":
    main()
