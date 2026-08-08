#!/usr/bin/env python3
"""
Re-order Site x Visit columns and draw publication-quality stacked bar plots.

Input
-----
The filtered mean tables from the previous step (in THIS folder):
`*.max<cutoff>.sorted.tsv` — taxa in ROWS (kept taxa sorted by row max, with an
aggregate `other` row last), one column per Site x Visit group named
`<SiteToken>.<Visit>` (e.g. P4S8Vaginal.V2), plus a trailing `row_max` column.
Every Site x Visit column sums to 100.

What the code does
------------------
  1. Clean the first column (the taxonomy identifier): every row keeps only its
     LAST taxonomy level, with the rank prefix removed and underscores turned
     into spaces (e.g. '...g__Cutibacterium' -> 'Cutibacterium';
     '...s__Cutibacterium_acnes' -> 'Cutibacterium acnes'). The 'other' row
     becomes 'Other'. These last-level names are unique per file.
  2. Re-order the Site x Visit columns into the requested SITE order
        Vaginal, Introitus, Labia Minora, Labia Majora,
        Perineum, Perianal, Mons Pubis, Bikini
     and, within each site, visits V2 -> V8. Writes `*.rearranged.tsv`
     (cleaned row names, same values, columns re-ordered; `row_max` kept as the
     last column of the table but NOT drawn in the plot).
  3. Draw one stacked bar plot per file (`*.stacked_bar.png`, 300 dpi):
       - one bar per Site x Visit (bar = mean composition across subjects,
         summing to 100 %); the `row_max` column is excluded,
       - taxa stacked most-abundant at the bottom, `Other` (grey) on top,
       - a bright, neighbour-distinct palette (golden-angle hue stepping) so
         adjacent species/genus are easy to tell apart,
       - a small gap between sites (a little less than one bar width), light
         alternating site bands, bold site labels placed close to the visit row,
         and V2..V8 visit ticks (V3 shown as a red blood-drop icon = menses),
       - a side legend naming every taxon (all names in italic, 'Other' upright)
         stretched to fill the full plot height.

Output
------
For each input `X.tsv` -> `X.rearranged.tsv` + `X.stacked_bar.png`, plus
`plot_summary.tsv` / `plot_summary.txt`, all written into this folder.

Usage
-----
    python3 rearrange_and_plot.py            # auto: ./*.max*.sorted.tsv
    python3 rearrange_and_plot.py FILE ...   # explicit inputs
"""

import argparse
import colorsys
import glob
import io
import math
import os
import re

import matplotlib
matplotlib.use("Agg")                       # headless backend, no display needed
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.path import Path
import pandas as pd

# ------------------------------------------------------------------ config ---
# Requested body-site order (raw column token -> readable display name).
SITE_SEQUENCE = [
    ("P4S8Vaginal",       "Vaginal"),
    ("P4S7Introitus",     "Introitus"),
    ("S4OutLabiaMinora",  "Labia Minora"),
    ("S3OutLabiaMajora",  "Labia Majora"),
    ("S5Perineum",        "Perineum"),
    ("S6Perianal",        "Perianal"),
    ("S1MonsPubis",       "Mons Pubis"),
    ("S2BikiniLegCrease", "Bikini"),
]
VISIT_SEQUENCE = ["V2", "V3", "V4", "V5", "V6", "V7", "V8"]

SITE_DISPLAY = dict(SITE_SEQUENCE)
SITE_RANK = {tok: i for i, (tok, _) in enumerate(SITE_SEQUENCE)}
VISIT_RANK = {v: i for i, v in enumerate(VISIT_SEQUENCE)}

MAX_COL = "row_max"
OTHER_LABEL = "other"
OTHER_GREY = (0.72, 0.72, 0.72)

# ---- plot layout (data units; 1 unit = 1 bar step) --------------------------
BAR_WIDTH = 0.86
# Gap between two sites, in bar-step units. The blank between the last bar of one
# site and the first bar of the next is (1.0 + SITE_GAP) - BAR_WIDTH; with these
# values that is ~0.74 units, i.e. a little less than one bar width, as requested.
SITE_GAP = 0.60         # blank space inserted between two sites (< 1 bar width)
DELIM = "\t"
NSUBJECT =22
EXCLUDESBJ="None"
# ------------------------------------------------------------- helpers -------
def bright_palette(n):
    """Return n bright, neighbour-distinct RGB colours (golden-angle stepping)."""
    golden = 0.6180339887498949
    sv = [(0.92, 0.96), (0.70, 0.86), (0.99, 0.72), (0.82, 0.62)]  # sat/val bands
    h, out = 0.03, []
    for i in range(n):
        s, v = sv[i % len(sv)]
        out.append(colorsys.hsv_to_rgb(h % 1.0, s, v))
        h += golden
    return out


def clean_taxon_name(tax):
    """Reduce a full lineage string to a clean, readable last-level name.

    Rules (as requested):
      - the aggregate row 'other' -> 'Other';
      - otherwise keep only the LAST taxonomy level (last dot-separated token),
        drop its rank prefix (g__/s__/f__/...), and turn '_' into spaces.
    Examples:
      'k__Bacteria...g__Cutibacterium'        -> 'Cutibacterium'
      'k__Bacteria...s__Cutibacterium_acnes'  -> 'Cutibacterium acnes'
    """
    if str(tax).lower() == OTHER_LABEL:
        return "Other"
    last = str(tax).split(".")[-1]              # e.g. g__Lactobacillus / s__L_iners
    name = re.sub(r"^[a-z]__", "", last)        # drop the rank prefix (g__/s__/...)
    return name.replace("_", " ")


def desired_column_order(value_cols):
    """Return `value_cols` re-ordered by (site rank, visit rank).

    Any column whose site/visit is not in the requested sequences is placed
    after the known ones (sorted, so nothing is silently dropped).
    """
    def sort_key(col):
        site, visit = col.split(".")[0], col.split(".")[1]
        return (SITE_RANK.get(site, len(SITE_RANK)),
                VISIT_RANK.get(visit, len(VISIT_RANK)), col)
    return sorted(value_cols, key=sort_key)


def compute_positions(ordered_cols):
    """x position of every bar + per-site spans, inserting SITE_GAP between sites."""
    xs, x = [], 0.0
    site_spans = []                             # list of (display_name, [xs...])
    prev_site = None
    for col in ordered_cols:
        site = col.split(".")[0]
        if prev_site is not None:
            x += 1.0 + (SITE_GAP if site != prev_site else 0.0)
        xs.append(x)
        if not site_spans or site_spans[-1][0] != site:
            site_spans.append((site, []))
        site_spans[-1][1].append(x)
        prev_site = site
    return xs, site_spans


def parse_meta(basename):
    """Pull (cutoff, removed-subjects) from a filename for the plot title."""
    cutoff = re.search(r"\.max([0-9.]+)\.sorted", basename)
    removed = re.search(r"\.no([0-9_]+)\.", basename)
    return (cutoff.group(1) if cutoff else "?",
            removed.group(1).replace("_", ", ") if removed else "None")


def blood_drop_path():
    """A small teardrop / blood-drop shape (apex up, rounded bottom), centred on
    the origin. Used as a scatter marker in place of the 'V3' tick label, since
    V3 is the menstruation visit."""
    verts = [
        (0.00,  0.90),      # apex (top point)
        (0.62,  0.10),      # right control
        (0.52, -0.55),      # right control
        (0.00, -0.72),      # bottom (rounded tip)
        (-0.52, -0.55),     # left control
        (-0.62,  0.10),     # left control
        (0.00,  0.90),      # back to apex (closes the outline)
    ]
    codes = [Path.MOVETO, Path.CURVE4, Path.CURVE4, Path.CURVE4,
             Path.CURVE4, Path.CURVE4, Path.CURVE4]
    return Path(verts, codes)


# --------------------------------------------------------------- core --------
def rearrange(in_path, out_path):
    """Write a column-re-ordered copy of the table. Return (DataFrame, id_col)."""
    with open(in_path, "r", newline="") as fh:
        text = fh.read().replace("\r", "")
    df = pd.read_csv(io.StringIO(text), sep=DELIM, index_col=0)

    value_cols = [c for c in df.columns if c != MAX_COL]
    ordered = desired_column_order(value_cols)
    # Re-ordered value columns first, then keep row_max (if present) at the end.
    new_cols = ordered + ([MAX_COL] if MAX_COL in df.columns else [])
    out = df[new_cols].copy()

    # Clean the first column (the taxonomy identifier): keep only the last
    # taxonomy level per row, drop the rank prefix and underscores. The kept
    # taxa are guaranteed unique at their last level in these tables, so no
    # collisions are introduced.
    id_name = df.index.name or "Taxon"
    out.index = [clean_taxon_name(t) for t in out.index]
    out.index.name = id_name
    out.to_csv(out_path, sep=DELIM)
    return out, id_name


def plot_file(df, id_col, basename, out_png, n_subjects):
    """Draw the stacked bar plot from an already re-ordered table."""
    # Exclude the trailing `row_max` column: only the Site x Visit means are
    # plotted (the row-max value is never drawn as a bar).
    value_cols = [c for c in df.columns if c != MAX_COL]   # 56 Site x Visit means
    taxa = list(df.index)                                   # clean names; 'Other' last
    data = df[value_cols]

    xs, site_spans = compute_positions(value_cols)
    n_taxa = len(taxa)

    # Colour map: bright palette for real taxa (file order = abundance desc),
    # fixed neutral grey for the 'Other' aggregate row.
    real = [t for t in taxa if str(t).lower() != OTHER_LABEL]
    palette = bright_palette(len(real))
    color_map = {t: palette[i] for i, t in enumerate(real)}
    for t in taxa:
        if str(t).lower() == OTHER_LABEL:
            color_map[t] = OTHER_GREY

    # Legend column count grows with taxa count to keep the figure compact.
    ncol = 1 if n_taxa <= 26 else (2 if n_taxa <= 52 else 3)
    fig_w = max(18.0, xs[-1] * 0.24 + 4.0 + 2.6 * ncol)
    fig_h = max(8.5, (n_taxa / ncol) * 0.34 + 3.2)
    fig, ax = plt.subplots(figsize=(fig_w, fig_h))

    # Light alternating bands behind each site block for visual grouping.
    for i, (site, pos) in enumerate(site_spans):
        ax.axvspan(min(pos) - 0.6, max(pos) + 0.6,
                   color="0.94" if i % 2 else "0.985", zorder=0)

    # Stacked bars: most-abundant taxon at the bottom, 'Other' on top.
    bottom = pd.Series(0.0, index=value_cols)
    for tax in taxa:
        ax.bar(xs, data.loc[tax].values, width=BAR_WIDTH, bottom=bottom.values,
               color=color_map[tax], edgecolor="white", linewidth=0.2, zorder=3)
        bottom += data.loc[tax]

    # ---- axes cosmetics ---------------------------------------------------
    ax.set_ylim(0, 100)
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.set_xlim(xs[0] - 1.2, xs[-1] + 1.2)
    ax.set_ylabel("Mean relative abundance (%)", fontsize=13)
    ax.tick_params(axis="y", labelsize=11)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)

    cutoff, removed = parse_meta(basename)
    ax.set_title(
        f"{id_col} — mean relative abundance by Site \u00d7 Visit\n"
        f"{n_subjects} subjects (excluded {removed}); taxa with row-max \u2265 {cutoff}%",
        fontsize=15, weight="bold", pad=12)

    # ---- x labels: visit ticks (row 1) + bold site names (row 2) ----------
    trans = ax.get_xaxis_transform()            # x in data units, y in axes frac
    visits = [c.split(".")[1] for c in value_cols]
    # V3 (the menstruation visit) is shown as a red blood-drop icon rather than
    # a text label: blank its tick text and draw the droplet just below the axis.
    tick_labels = ["" if v == "V3" else v for v in visits]
    ax.set_xticks(xs)
    ax.set_xticklabels(tick_labels, fontsize=8.5, rotation=0)
    ax.tick_params(axis="x", length=0, pad=2)

    drop = blood_drop_path()
    v3_xs = [xs[i] for i, v in enumerate(visits) if v == "V3"]
    ax.scatter(v3_xs, [-0.030] * len(v3_xs), marker=drop, s=210,
               facecolor="#c81e1e", edgecolor="#7a0000", linewidth=0.4,
               transform=trans, clip_on=False, zorder=6)

    for site, pos in site_spans:                # site name centred under block
        ax.text(sum(pos) / len(pos), -0.050, SITE_DISPLAY.get(site, site),
                transform=trans, ha="center", va="top",
                fontsize=12, weight="bold")
    # Row descriptors on the far left (Site sits just under the Visit row).
    ax.text(-0.006, -0.028, "Visit", transform=ax.transAxes, ha="right",
            va="center", fontsize=9, style="italic", color="0.35")
    ax.text(-0.006, -0.050, "Site", transform=ax.transAxes, ha="right",
            va="top", fontsize=9, style="italic", color="0.35")
    # Footnote explaining the blood-drop icon.
    ax.text(0.0, -0.105, "Blood-drop icon marks Visit 3 (menses).",
            transform=ax.transAxes, ha="left", va="top",
            fontsize=8.5, style="italic", color="0.4")

    # ---- side legend: all taxon names italic; stretched to fill plot height --
    handles = [Patch(facecolor=color_map[t], edgecolor="white", linewidth=0.3)
               for t in taxa]
    labels = list(taxa)                          # index is already cleaned

    # Pick labelspacing so the legend column(s) span the whole plotting height.
    rows_per_col = math.ceil(n_taxa / ncol)
    fs_in = 9 / 72.0                             # entry font size, in inches
    axes_h_in = fig_h * (0.90 - 0.14)            # plotting-area height (see adjust)
    avail_in = 0.98 * axes_h_in - (12 * 1.5 / 72.0)     # minus the legend title
    base_in = rows_per_col * 1.1 * fs_in         # rows at handleheight = 1.1
    gaps = max(rows_per_col - 1, 1)
    labelspacing = min(max((avail_in - base_in) / (gaps * fs_in), 0.3), 4.0)

    leg = ax.legend(handles, labels, title=id_col, loc="upper left",
                    bbox_to_anchor=(1.005, 1.0), ncol=ncol, fontsize=9,
                    title_fontsize=12, frameon=False, handlelength=1.1,
                    handleheight=1.1, labelspacing=labelspacing, columnspacing=1.0,
                    borderaxespad=0.0)
    # Italicise every taxon name (scientific names); leave 'Other' upright.
    for txt, lab in zip(leg.get_texts(), labels):
        if str(lab).lower() != OTHER_LABEL:
            txt.set_fontstyle("italic")

    fig.subplots_adjust(left=0.05, right=0.99, top=0.90, bottom=0.14)
    fig.savefig(out_png, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return {"n_taxa": n_taxa, "n_bars": len(value_cols),
            "n_sites": len(site_spans), "n_visits": len(VISIT_SEQUENCE)}


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="*",
                    help="filtered tables (default: ./*.max*.sorted.tsv)")
    ap.add_argument("-o", "--outdir", default=here, help="output folder (default: here)")
    args = ap.parse_args()

    inputs = args.inputs or sorted(glob.glob(os.path.join(here, "*.max*.sorted.tsv")))
    if not inputs:
        raise SystemExit("No *.max*.sorted.tsv files found.")
    os.makedirs(args.outdir, exist_ok=True)

    # Subject count is encoded in the parent folder name (filter_21 / filter19).
    parent = os.path.basename(os.path.dirname(here))
    msub = re.search(r"filter_?(\d+)", parent)
    n_subjects = msub.group(1) if msub else NSUBJECT

    rows = []
    for in_path in inputs:
        base = os.path.basename(in_path)
        stem = base[:-4] if base.endswith(".tsv") else base
        reorder_path = os.path.join(args.outdir, stem + ".rearranged.tsv")
        png_path = os.path.join(args.outdir, stem + ".stacked_bar.png")

        df, id_col = rearrange(in_path, reorder_path)
        info = plot_file(df, id_col, base, png_path, n_subjects)
        rows.append({"file": base, "rearranged": os.path.basename(reorder_path),
                     "png": os.path.basename(png_path), "id_col": id_col, **info})
        print(f"[ok] {base}: {info['n_bars']} bars "
              f"({info['n_sites']} sites x {info['n_visits']} visits) x "
              f"{info['n_taxa']} taxa -> {os.path.basename(png_path)}")

    # ---- summaries --------------------------------------------------------
    cols = ["file", "rearranged", "png", "id_col", "n_bars", "n_sites",
            "n_visits", "n_taxa"]
    with open(os.path.join(args.outdir, "plot_summary.tsv"), "w") as fh:
        fh.write(DELIM.join(cols) + "\n")
        for r in rows:
            fh.write(DELIM.join(str(r[c]) for c in cols) + "\n")

    with open(os.path.join(args.outdir, "plot_summary.txt"), "w") as fh:
        fh.write("Re-order Site x Visit columns + stacked bar plots\n")
        fh.write("=" * 50 + "\n\n")
        fh.write("Site order: " + " -> ".join(d for _, d in SITE_SEQUENCE) + "\n")
        fh.write("Within each site: " + ", ".join(VISIT_SEQUENCE) + "\n")
        fh.write("Each bar = mean composition across subjects (sums to 100%).\n")
        fh.write("Bars stacked most-abundant at bottom; 'Other' (grey) on top.\n\n")
        for r in rows:
            fh.write("-" * 50 + "\n")
            fh.write("Input      : %s\n" % r["file"])
            fh.write("Rearranged : %s\n" % r["rearranged"])
            fh.write("Plot (PNG) : %s\n" % r["png"])
            fh.write("Level      : %s\n" % r["id_col"])
            fh.write("Bars       : %d (%d sites x %d visits)\n"
                     % (r["n_bars"], r["n_sites"], r["n_visits"]))
            fh.write("Taxa (incl. Other): %d\n\n" % r["n_taxa"])
    print("\nSummaries written: plot_summary.tsv / plot_summary.txt")


if __name__ == "__main__":
    main()
