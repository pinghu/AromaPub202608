#!/usr/bin/env python3
"""
Publication-quality stacked bar plots for the filtered *.cst.filtered.tsv tables.

One PNG per body-site file. Each vertical bar is one sample (one visit of one
subject); the stack shows the relative abundance (%) of every kept taxon plus
the aggregate `Other` slice, so each bar sums to 100 %.

Layout (column order is preserved exactly as in the TSV):
  - visits of the same subject sit next to each other,
  - a small gap separates subjects,
  - a larger gap separates the CST groups (CST-I, CST-III, CST-IV),
  - CST groups are shaded and labelled; subject IDs label each group.

Colours are assigned per taxon *consistently across all 8 site files of a set*
(keyed by overall abundance rank) so the figures can be compared directly.
`Other` is always neutral grey. A bright, neighbour-distinct palette is built
with golden-angle hue stepping.

Usage:
    python3 plot_stacked_bars.py --tsvdir ../tsv --outdir . --label ">=3"
"""

import argparse
import colorsys
import glob
import os

import matplotlib
matplotlib.use("Agg")                       # headless / no display needed
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import pandas as pd

# ---- layout constants (data units; 1 unit = 1 bar step) --------------------
BAR_WIDTH = 0.90     # bar width relative to the 1.0 step
SUBJ_GAP = 1.3       # extra space between subjects
CST_GAP = 3.5        # extra space between CST groups
OTHER_GREY = (0.72, 0.72, 0.72)
CST_COLORS = {"CST-I": "#2C7FB8", "CST-III": "#31A354", "CST-IV": "#D95F0E"}


def bright_palette(n):
    """n bright, neighbour-distinct RGB colours (golden-angle hue stepping)."""
    golden = 0.6180339887498949
    sv = [(0.90, 0.95), (0.72, 0.88), (0.98, 0.74)]   # (sat, val) bands
    h, out = 0.06, []
    for i in range(n):
        s, v = sv[i % 3]
        out.append(colorsys.hsv_to_rgb(h % 1.0, s, v))
        h += golden
    return out


def parse_col(col):
    """'S1MonsPubis.CST-I-1.1001.V2' -> (cst='CST-I', subject='1001', visit='V2')."""
    _, cstidx, subject, visit = col.split(".")
    return cstidx.rsplit("-", 1)[0], subject, visit


def nice_label(tax):
    """Taxonomy string -> readable species name (e.g. 'Lactobacillus crispatus')."""
    if str(tax).lower() == "other":
        return "Other"
    sp = [p for p in tax.split(".") if p.startswith("s__")]
    name = (sp[0][3:] if sp else tax.split(".")[-1])
    return name.replace("_", " ")


def build_color_map(tsv_files):
    """Map each taxon -> colour, shared across all files of the set.

    Taxa are ranked by total abundance across the set so the most abundant get
    the first (well-separated) palette colours; `Other` is fixed grey.
    """
    totals = {}
    for f in tsv_files:
        df = pd.read_csv(f, sep="\t", index_col=0)
        means = df["row_mean"]
        for tax, m in means.items():
            if str(tax).lower() == "other":
                continue
            totals[tax] = totals.get(tax, 0.0) + float(m)
    ranked = sorted(totals, key=totals.get, reverse=True)
    palette = bright_palette(len(ranked))
    cmap = {tax: palette[i] for i, tax in enumerate(ranked)}
    cmap["other"] = OTHER_GREY
    return cmap


def compute_positions(cols):
    """x positions + per-subject / per-CST spans, preserving column order."""
    xs, x = [], 0.0
    prev_cst = prev_subj = None
    subj_spans, cst_spans = [], []      # (label, [x_positions...])
    for col in cols:
        cst, subj, _ = parse_col(col)
        if prev_cst is not None:
            x += 1.0
            if cst != prev_cst:
                x += CST_GAP
            elif subj != prev_subj:
                x += SUBJ_GAP
        xs.append(x)
        if not subj_spans or subj_spans[-1][0] != subj:
            subj_spans.append((subj, []))
        subj_spans[-1][1].append(x)
        if not cst_spans or cst_spans[-1][0] != cst:
            cst_spans.append((cst, []))
        cst_spans[-1][1].append(x)
        prev_cst, prev_subj = cst, subj
    return xs, subj_spans, cst_spans


def plot_file(tsv_path, out_path, color_map, label):
    df = pd.read_csv(tsv_path, sep="\t", index_col=0)
    taxa = list(df.index)                       # file's own order (desc, 'other' last)
    samples = [c for c in df.columns if c != "row_mean"]
    data = df[samples]

    xs, subj_spans, cst_spans = compute_positions(samples)
    n_taxa = len(taxa)

    # Figure size scales with #bars (width) and #taxa in the legend (height).
    fig_w = max(16.0, (xs[-1] + 2) * 0.135 + 3.2)
    fig_h = max(7.5, n_taxa * 0.30 + 3.0)
    fig, ax = plt.subplots(figsize=(fig_w, fig_h))

    # Shade alternating CST bands behind the bars.
    for i, (cst, pos) in enumerate(cst_spans):
        ax.axvspan(min(pos) - 0.7, max(pos) + 0.7, ymin=0, ymax=1,
                   color="0.90" if i % 2 else "0.96", zorder=0)

    # Stacked bars (bottom = first/most-abundant taxon, 'Other' on top).
    bottom = pd.Series(0.0, index=samples)
    for tax in taxa:
        ax.bar(xs, data.loc[tax].values, width=BAR_WIDTH, bottom=bottom.values,
               color=color_map.get(tax, OTHER_GREY), edgecolor="white",
               linewidth=0.15, zorder=3)
        bottom += data.loc[tax]

    # ---- axes cosmetics --------------------------------------------------
    # Reserve the 100–107 band as a header strip for the CST group bars, so
    # the title never collides with them regardless of figure height.
    ax.set_ylim(0, 107)
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.set_xlim(xs[0] - 1.2, xs[-1] + 1.2)
    ax.set_ylabel("Relative abundance (%)", fontsize=13)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    site = os.path.basename(tsv_path).split(".")[1]
    ax.set_title(f"{site} — taxa with row mean {label}", fontsize=15,
                 weight="bold", pad=12)

    # ---- horizontal CST group bar on top of the stack -------------------
    y0, y1 = 101.5, 105.5
    for cst, pos in cst_spans:
        x0, x1 = min(pos) - 0.7, max(pos) + 0.7
        ax.add_patch(plt.Rectangle((x0, y0), x1 - x0, y1 - y0,
                                   color=CST_COLORS.get(cst, "0.4"),
                                   zorder=5, linewidth=0))
        ax.text((x0 + x1) / 2, (y0 + y1) / 2, cst, ha="center", va="center",
                color="white", fontsize=12, weight="bold", zorder=6)

    # ---- two-row x labels: visit numbers, then subject IDs --------------
    trans = ax.get_xaxis_transform()            # x in data, y in axes fraction
    visits = [parse_col(c)[2].lstrip("V") for c in samples]
    ax.set_xticks(xs)
    ax.set_xticklabels(visits, fontsize=6.5, rotation=0)          # horizontal
    ax.tick_params(axis="x", length=0, pad=1.5)
    for subj, pos in subj_spans:                # subject IDs, horizontal, 2nd row
        ax.text(sum(pos) / len(pos), -0.055, subj, transform=trans,
                ha="center", va="top", fontsize=8.5)
    # Row descriptors on the far left.
    ax.text(-0.004, -0.020, "Visit", transform=ax.transAxes, ha="right",
            va="center", fontsize=8, style="italic", color="0.35")
    ax.text(-0.004, -0.055, "Subject", transform=ax.transAxes, ha="right",
            va="top", fontsize=8, style="italic", color="0.35")

    # Legend at the side: only taxa present in this file, species names italic.
    handles = [Patch(facecolor=color_map.get(t, OTHER_GREY),
                     edgecolor="white", linewidth=0.3) for t in taxa]
    labels = [nice_label(t) for t in taxa]
    leg = ax.legend(handles, labels, title="Taxon", loc="upper left",
                    bbox_to_anchor=(1.005, 1.0), fontsize=9, title_fontsize=11,
                    frameon=False, handlelength=1.1, handleheight=1.1,
                    labelspacing=0.35, borderaxespad=0.0)
    for txt, lab in zip(leg.get_texts(), labels):
        if lab != "Other":
            txt.set_fontstyle("italic")

    fig.subplots_adjust(left=0.05, right=0.80, top=0.90, bottom=0.10)
    fig.savefig(out_path, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return {"file": os.path.basename(tsv_path), "png": os.path.basename(out_path),
            "n_taxa": n_taxa, "n_bars": len(samples)}


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tsvdir", default=os.path.join(here, "..", "tsv"),
                    help="folder with *.filtered.tsv files")
    ap.add_argument("--outdir", default=here, help="folder for the PNG outputs")
    ap.add_argument("--label", default=">=3",
                    help="threshold label used in titles (e.g. '>=3')")
    args = ap.parse_args()

    tsv_files = sorted(glob.glob(os.path.join(args.tsvdir, "*.filtered.tsv")))
    if not tsv_files:
        raise SystemExit(f"No *.filtered.tsv in {args.tsvdir}")
    os.makedirs(args.outdir, exist_ok=True)

    color_map = build_color_map(tsv_files)      # shared colours across the set
    for f in tsv_files:
        base = os.path.basename(f).replace(".filtered.tsv", ".stacked_bar.png")
        info = plot_file(f, os.path.join(args.outdir, base), color_map, args.label)
        print(f"[ok] {info['file']}: {info['n_bars']} bars x {info['n_taxa']} taxa -> {info['png']}")


if __name__ == "__main__":
    main()
