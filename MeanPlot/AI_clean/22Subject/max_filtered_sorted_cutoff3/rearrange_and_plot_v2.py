#!/usr/bin/env python3
"""
Stacked bar plots -- VERSION 2 (bottom legend, narrow, A4-friendly).

This is a SECOND rendering of exactly the same data as `rearrange_and_plot.py`
(version 1). The numbers, the taxa, the colours and the site/visit order are
identical; only the *layout* changes so the figure is easier to publish:

  * the legend is moved BELOW the plot (a wide, multi-column block) instead of
    to the right -- this lets the plotting area itself be much NARROWER, which
    reads better when the figure is shrunk to fit a paper column;
  * the legend text is a little LARGER so it stays legible even after the figure
    is scaled down onto an A4 page;
  * the visit labels (V2, V4, V5 ...) are dropped DOWN so they sit on the very
    same line as the word "Visit" and the red blood-drop icon (which marks the
    menstruation visit, V3).

Every output file carries a `_v2` tag so it never collides with the version-1
files that live in the same folder.

Inputs (found automatically in THIS folder)
-------------------------------------------
`*.max<cutoff>.sorted.tsv` -- the filtered mean tables from the previous step:
taxa in ROWS (kept taxa sorted by row max, with an aggregate `other` row last),
one column per Site x Visit group named `<SiteToken>.<Visit>`, plus a trailing
`row_max` column. Every Site x Visit column sums to 100.

Outputs (written next to the inputs, all `_v2`)
-----------------------------------------------
For each input `X.tsv`:
  * `X.stacked_bar_v2.png`  -- the re-styled figure (300 dpi),
  * `X.figure_v2.docx`      -- a Word file with the figure title, the figure
                               legend (caption) and the methods paragraph,
and once per folder:
  * `plot_summary_v2.tsv` / `plot_summary_v2.txt`.

Usage
-----
    python3 rearrange_and_plot_v2.py            # auto: ./*.max*.sorted.tsv
    python3 rearrange_and_plot_v2.py FILE ...   # explicit inputs
"""

import argparse
import colorsys
import glob
import io
import os
import re
import sys

import matplotlib
matplotlib.use("Agg")                       # headless backend, no display needed
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.path import Path
import pandas as pd

# =====================================================================
# CONFIG -- body-site order, visit order and a few layout constants.
# =====================================================================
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

MAX_COL = "row_max"          # trailing helper column in the input (never plotted)
OTHER_LABEL = "other"        # pooled-taxa row label in the input
OTHER_GREY = (0.72, 0.72, 0.72)
DELIM = "\t"

# ---- plot geometry (data units; 1 unit = 1 bar step) -----------------
BAR_WIDTH = 0.86
# Gap between two sites, in bar-step units. The blank between the last bar of one
# site and the first bar of the next is (1.0 + SITE_GAP) - BAR_WIDTH ~= 0.74 units,
# i.e. a little less than one bar width, as requested.
SITE_GAP = 0.60

# ---- bottom-label vertical positions (axes fraction; negative = below axis) --
# The visit labels, the "Visit" tag and the blood-drop icon ALL share Y_VISIT so
# they line up on a single row; the site names sit one row lower.
Y_VISIT = -0.055
Y_SITE = -0.120

# ---- legend appearance (bigger than v1 for A4 readability) -----------
LEGEND_FONTSIZE = 11.0
LEGEND_TITLE_FONTSIZE = 13.0
NSUBJECT=22
# =====================================================================
# SMALL HELPERS
# =====================================================================
def bright_palette(n):
    """Return n bright, neighbour-distinct RGB colours (golden-angle stepping)."""
    golden = 0.6180339887498949
    sv = [(0.92, 0.96), (0.70, 0.86), (0.99, 0.72), (0.82, 0.62)]  # sat/val bands
    h, out = 0.03, []
    for _ in range(n):
        s, v = sv[len(out) % len(sv)]
        out.append(colorsys.hsv_to_rgb(h % 1.0, s, v))
        h += golden
    return out


def clean_taxon_name(tax):
    """Reduce a full lineage string to a clean, readable last-level name.

      - the aggregate row 'other'                -> 'Other';
      - '...g__Cutibacterium'                     -> 'Cutibacterium';
      - '...s__Cutibacterium_acnes'               -> 'Cutibacterium acnes'
        (keep only the last rank, drop the g__/s__ prefix, '_' -> space).
    """
    if str(tax).lower() == OTHER_LABEL:
        return "Other"
    last = str(tax).split(".")[-1]
    name = re.sub(r"^[a-z]__", "", last)        # drop the rank prefix (g__/s__/...)
    return name.replace("_", " ")


def desired_column_order(value_cols):
    """Re-order Site x Visit columns by (site rank, visit rank)."""
    def sort_key(col):
        site, visit = col.split(".")[0], col.split(".")[1]
        return (SITE_RANK.get(site, len(SITE_RANK)),
                VISIT_RANK.get(visit, len(VISIT_RANK)), col)
    return sorted(value_cols, key=sort_key)


def compute_positions(ordered_cols):
    """x position of every bar + per-site spans, inserting SITE_GAP between sites."""
    xs, x = [], 0.0
    site_spans = []                             # list of (site_token, [xs...])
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
    """Pull (cutoff, [removed subject ids], metaphlan version) from a filename."""
    cutoff = re.search(r"\.max([0-9.]+)\.sorted", basename)
    removed = re.search(r"\.no([0-9_]+)\.", basename)
    ver = re.search(r"metaphlan(\d+\.\d+)", basename)
    removed_list = removed.group(1).split("_") if removed else "None"
    return (cutoff.group(1) if cutoff else "?", removed_list,
            ver.group(1) if ver else "?")


def blood_drop_path():
    """A small teardrop / blood-drop outline (apex up, rounded bottom), centred
    on the origin. Used as a scatter marker in place of the 'V3' visit label."""
    verts = [
        (0.00,  0.90),      # apex (top point)
        (0.62,  0.10), (0.52, -0.55), (0.00, -0.72),    # right side -> bottom tip
        (-0.52, -0.55), (-0.62, 0.10), (0.00, 0.90),    # left side -> back to apex
    ]
    codes = [Path.MOVETO, Path.CURVE4, Path.CURVE4, Path.CURVE4,
             Path.CURVE4, Path.CURVE4, Path.CURVE4]
    return Path(verts, codes)


def bottom_legend_ncol(labels, fig_w):
    """Choose how many legend columns fit across a figure of width `fig_w` inches,
    given the longest label and the (larger) legend font size."""
    maxlen = max((len(str(l)) for l in labels), default=1)
    entry_in = 0.55 + maxlen * LEGEND_FONTSIZE * 0.0072   # swatch + gap + text
    usable = fig_w - 0.6
    return max(1, min(len(labels), int(usable / entry_in)))


# =====================================================================
# DATA PREP -- clean names + re-order columns (kept in memory; the on-disk
# `*.rearranged.tsv` written by version 1 already holds the same table).
# =====================================================================
def prepare_table(in_path):
    """Read one filtered table, clean the taxon names and re-order the Site x Visit
    columns. Return (DataFrame with a trailing row_max column, id_col name)."""
    with open(in_path, "r", newline="") as fh:
        text = fh.read().replace("\r", "")
    df = pd.read_csv(io.StringIO(text), sep=DELIM, index_col=0)

    value_cols = [c for c in df.columns if c != MAX_COL]
    ordered = desired_column_order(value_cols)
    new_cols = ordered + ([MAX_COL] if MAX_COL in df.columns else [])
    out = df[new_cols].copy()

    id_name = df.index.name or "Taxon"
    out.index = [clean_taxon_name(t) for t in out.index]
    out.index.name = id_name
    return out, id_name


# =====================================================================
# PLOT (version 2 layout)
# =====================================================================
def plot_file_v2(df, id_col, basename, out_png):
    """Draw the version-2 stacked bar plot (bottom legend, narrow, big labels)."""
    # Only the Site x Visit means are plotted -- the trailing row_max is dropped.
    value_cols = [c for c in df.columns if c != MAX_COL]
    taxa = list(df.index)                       # cleaned names; 'Other' last
    data = df[value_cols]

    xs, site_spans = compute_positions(value_cols)
    n_taxa = len(taxa)

    # ---- narrow figure: width driven ONLY by the bars (no side legend now) ---
    # A slightly larger per-bar factor + margin keeps neighbouring visit labels
    # from touching, while the figure stays far narrower than the v1 (side-legend)
    # version so it still fits comfortably on a portrait A4 page.
    fig_w = round(xs[-1] * 0.170 + 2.2, 2)       # ~12.3 in for 56 bars
    ncol = bottom_legend_ncol(taxa, fig_w)
    n_rows = -(-n_taxa // ncol)                  # ceil division = legend rows

    # Absolute heights (inches) of the stacked regions that make up the canvas.
    # Pinning them (rather than using a bars/rest ratio) keeps the bar panel a
    # constant, sensible height instead of ballooning when the legend is short.
    title_h  = 0.75                              # bold title above the bars
    bars_h   = 5.0                               # the stacked-bar plotting area
    labels_h = 1.05                              # visit row + site row + footnote
    legend_h = n_rows * (LEGEND_FONTSIZE / 72.0) * 2.0 + 0.45   # bottom legend
    fig_h = round(title_h + bars_h + labels_h + legend_h, 2)

    fig, ax = plt.subplots(figsize=(fig_w, fig_h))

    # Colour map: bright palette for real taxa, fixed grey for 'Other'.
    real = [t for t in taxa if str(t).lower() != OTHER_LABEL]
    palette = bright_palette(len(real))
    color_map = {t: palette[i] for i, t in enumerate(real)}
    for t in taxa:
        if str(t).lower() == OTHER_LABEL:
            color_map[t] = OTHER_GREY

    # Light alternating bands behind each site block for visual grouping.
    for i, (_site, pos) in enumerate(site_spans):
        ax.axvspan(min(pos) - 0.6, max(pos) + 0.6,
                   color="0.94" if i % 2 else "0.985", zorder=0)

    # Stacked bars: most-abundant taxon at the bottom, 'Other' (grey) on top.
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

    cutoff, removed, _ver = parse_meta(basename)
    n_subjects = infer_subject_count(basename)
    removed_str = ", ".join(removed) if removed else "\u2014"
    ax.set_title(
        f"{id_col} \u2014 mean relative abundance by Site \u00d7 Visit\n"
        f"{n_subjects} subjects (excluded {removed_str}); "
        f"taxa with row-max \u2265 {cutoff}%",
        fontsize=15, weight="bold", pad=12)

    # ---- x labels: visit row + site row, on their own lines ---------------
    trans = ax.get_xaxis_transform()            # x in data units, y in axes frac
    visits = [c.split(".")[1] for c in value_cols]
    ax.set_xticks(xs)
    ax.set_xticklabels([""] * len(xs))          # blank ticks; we draw text below
    ax.tick_params(axis="x", length=0)

    # Visit labels (and the blood-drop for V3) all sit on the SAME line, Y_VISIT.
    drop = blood_drop_path()
    for x, v in zip(xs, visits):
        if v == "V3":
            ax.scatter([x], [Y_VISIT], marker=drop, s=150,
                       facecolor="#c81e1e", edgecolor="#7a0000", linewidth=0.4,
                       transform=trans, clip_on=False, zorder=6)
        else:
            ax.text(x, Y_VISIT, v, transform=trans, ha="center", va="center",
                    fontsize=9)

    # Site names one row lower, centred under each block.
    for site, pos in site_spans:
        ax.text(sum(pos) / len(pos), Y_SITE, SITE_DISPLAY.get(site, site),
                transform=trans, ha="center", va="center",
                fontsize=12, weight="bold")

    # Left-hand row descriptors, aligned with their rows.
    ax.text(-0.006, Y_VISIT, "Visit", transform=ax.transAxes, ha="right",
            va="center", fontsize=10, style="italic", color="0.35")
    ax.text(-0.006, Y_SITE, "Site", transform=ax.transAxes, ha="right",
            va="center", fontsize=10, style="italic", color="0.35")

    # ---- bottom legend: wide, multi-column, bigger italic labels ----------
    handles = [Patch(facecolor=color_map[t], edgecolor="white", linewidth=0.3)
               for t in taxa]
    labels = list(taxa)                          # already cleaned
    leg = ax.legend(handles, labels, title=id_col, loc="upper center",
                    bbox_to_anchor=(0.5, Y_SITE - 0.06), ncol=ncol,
                    fontsize=LEGEND_FONTSIZE, title_fontsize=LEGEND_TITLE_FONTSIZE,
                    frameon=False, handlelength=1.2, handleheight=1.2,
                    labelspacing=0.5, columnspacing=1.4, borderaxespad=0.0)
    # Italicise every taxon name (scientific names); leave 'Other' upright.
    for txt, lab in zip(leg.get_texts(), labels):
        if str(lab).lower() != OTHER_LABEL:
            txt.set_fontstyle("italic")

    # Footnote explaining the blood-drop icon.
    ax.text(0.0, Y_SITE - 0.05, "Blood-drop icon marks Visit 3 (menses).",
            transform=ax.transAxes, ha="left", va="top",
            fontsize=9, style="italic", color="0.4")

    # Pin the axes so its height == bars_h; the reserved space below holds the
    # visit/site labels and the bottom legend (bbox_inches='tight' trims the rest).
    top_frac    = 1.0 - title_h / fig_h
    bottom_frac = (labels_h + legend_h) / fig_h
    fig.subplots_adjust(left=0.06, right=0.98, top=top_frac, bottom=bottom_frac)
    fig.savefig(out_png, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return {"n_taxa": n_taxa, "n_bars": len(value_cols),
            "n_sites": len(site_spans), "n_visits": len(VISIT_SEQUENCE),
            "ncol": ncol, "fig_w_in": fig_w, "fig_h_in": fig_h}


# =====================================================================
# WORD DOCUMENT -- one .docx per figure (title + legend + methods).
# =====================================================================
def infer_subject_count(basename):
    """Subject count is encoded in the parent folder name (filter_21 / filter19)."""
    here = os.path.dirname(os.path.abspath(basename)) if os.path.sep in basename \
        else os.getcwd()
    parent = os.path.basename(os.path.dirname(here)) or os.path.basename(here)
    m = re.search(r"filter_?(\d+)", parent)
    return m.group(1) if m else NSUBJECT


def make_figure_doc(out_docx, id_col, basename, info, fig_index=None):
    """Write a Word document describing ONE figure: title, legend, methods."""
    from docx import Document
    from docx.shared import Pt

    cutoff, removed, ver = parse_meta(basename)
    n_subjects = infer_subject_count(basename)
    level = id_col.lower()                        # 'genus' or 'species'
    level_plural = "genera" if level == "genus" else level   # for prose
    n_shown = info["n_taxa"] - 1                   # minus the 'Other' row
    removed_txt = ", ".join(removed) if removed else "none"
    fig_tag = f"Figure {fig_index}. " if fig_index else "Figure. "

    py_ver = ".".join(map(str, sys.version_info[:3]))
    mpl_ver = matplotlib.__version__
    pd_ver = pd.__version__

    doc = Document()
    doc.add_heading("Figure title", level=1)
    p = doc.add_paragraph()
    r = p.add_run(
        f"{fig_tag}Mean relative abundance of the most abundant bacterial "
        f"{level_plural} across intimate-skin body sites and study visits "
        f"({n_subjects} subjects; row-max \u2265 {cutoff}%).")
    r.bold = True

    doc.add_heading("Figure legend", level=1)
    doc.add_paragraph(
        f"Stacked bar plot of the mean relative abundance (%) of bacterial "
        f"{level_plural} across eight intimate-skin body sites (Vaginal, Introitus, "
        f"Labia Minora, Labia Majora, Perineum, Perianal, Mons Pubis and Bikini) "
        f"and seven study visits (V2\u2013V8). Each bar is the mean composition "
        f"across N = {n_subjects} subjects (subject(s) removed: {removed_txt}) "
        f"for one site and visit, and sums to 100%. Only {level_plural} whose "
        f"maximum mean abundance across all site\u2013visit groups was "
        f"\u2265 {cutoff}% are shown individually ({n_shown} {level_plural}); "
        f"all remaining {level_plural} are pooled into \u201cOther\u201d (grey). "
        f"Taxa are stacked from most to "
        f"least abundant (bottom to top). The red blood-drop icon marks Visit 3 "
        f"(menstruation). {id_col} names are given in italics. Body sites are "
        f"ordered anatomically and, within each site, by visit (V2\u2013V8).")

    doc.add_heading("Methods (figure generation)", level=1)
    doc.add_paragraph(
        f"Taxonomic relative-abundance profiles were produced with MetaPhlAn "
        f"(database version {ver}) at the {level} level. For every taxon, the "
        f"mean relative abundance was computed across all retained subjects "
        f"(N = {n_subjects}; subject(s) removed: {removed_txt}) within each "
        f"body-site \u00d7 visit group, so that the values within each group sum "
        f"to 100%. Taxa were then filtered to those with a maximum mean abundance "
        f"\u2265 {cutoff}% across all site\u2013visit groups, sorted in "
        f"descending order of that maximum; the remaining taxa were aggregated "
        f"into an \u201cOther\u201d category so each group still sums to 100%. "
        f"Body-site columns were arranged in anatomical order (Vaginal \u2192 "
        f"Bikini) and, within each site, by visit (V2\u2013V8). Full taxon "
        f"lineages were reduced to their lowest assigned rank and italicised. "
        f"The stacked bar plot was drawn in Python {py_ver} with matplotlib "
        f"{mpl_ver} and pandas {pd_ver}, and exported as a 300-dpi PNG "
        f"(width {info['fig_w_in']} in; legend below the plot in "
        f"{info['ncol']} columns).")

    # Make the body text a comfortable, uniform size.
    for para in doc.paragraphs:
        for run in para.runs:
            if run.font.size is None:
                run.font.size = Pt(11)

    doc.save(out_docx)


# =====================================================================
# MAIN
# =====================================================================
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

    rows = []
    for idx, in_path in enumerate(sorted(inputs), start=1):
        base = os.path.basename(in_path)
        stem = base[:-4] if base.endswith(".tsv") else base
        png_path = os.path.join(args.outdir, stem + ".stacked_bar_v2.png")
        docx_path = os.path.join(args.outdir, stem + ".figure_v2.docx")

        df, id_col = prepare_table(in_path)
        info = plot_file_v2(df, id_col, in_path, png_path)
        make_figure_doc(docx_path, id_col, in_path, info, fig_index=idx)

        rows.append({"file": base, "png": os.path.basename(png_path),
                     "docx": os.path.basename(docx_path), "id_col": id_col, **info})
        print(f"[ok] {base}: {info['n_bars']} bars x {info['n_taxa']} taxa "
              f"-> {os.path.basename(png_path)} (+ {os.path.basename(docx_path)}); "
              f"figure {info['fig_w_in']}x{info['fig_h_in']} in, legend {info['ncol']} col")

    # ---- summaries --------------------------------------------------------
    cols = ["file", "png", "docx", "id_col", "n_bars", "n_sites", "n_visits",
            "n_taxa", "ncol", "fig_w_in", "fig_h_in"]
    with open(os.path.join(args.outdir, "plot_summary_v2.tsv"), "w") as fh:
        fh.write(DELIM.join(cols) + "\n")
        for r in rows:
            fh.write(DELIM.join(str(r[c]) for c in cols) + "\n")

    with open(os.path.join(args.outdir, "plot_summary_v2.txt"), "w") as fh:
        fh.write("Stacked bar plots -- VERSION 2 (bottom legend, A4-friendly)\n")
        fh.write("=" * 58 + "\n\n")
        fh.write("Differences vs version 1:\n")
        fh.write("  - legend moved below the plot (wide, multi-column);\n")
        fh.write("  - narrower plotting area for better print scaling;\n")
        fh.write("  - larger legend text for A4 legibility;\n")
        fh.write("  - visit labels dropped onto the 'Visit'/blood-drop line.\n\n")
        fh.write("Site order: " + " -> ".join(d for _, d in SITE_SEQUENCE) + "\n")
        fh.write("Within each site: " + ", ".join(VISIT_SEQUENCE) + "\n")
        fh.write("Each bar = mean composition across subjects (sums to 100%).\n")
        fh.write("Bars stacked most-abundant at bottom; 'Other' (grey) on top.\n")
        fh.write("V3 shown as a red blood-drop icon (menstruation visit).\n\n")
        fh.write("Per-figure outputs:\n")
        for r in rows:
            fh.write(f"  - {r['png']}  ({r['n_taxa']} taxa, legend {r['ncol']} col)\n")
            fh.write(f"    {r['docx']}  (title + legend + methods)\n")

    print("\nSummaries written: plot_summary_v2.tsv / plot_summary_v2.txt")


if __name__ == "__main__":
    main()
