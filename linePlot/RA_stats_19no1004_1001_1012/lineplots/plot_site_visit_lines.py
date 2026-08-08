#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
plot_site_visit_lines.py
========================

Publication-quality **line plots**, one PNG per species, built from the
``*.site_visit_stats.tsv`` table produced by ``ra_site_visit_stats.py``.

For every species the figure shows, as a function of VISIT (x-axis, V2..V8):

    * one coloured line per BODY SITE (8 sites, colour-blind-safe Okabe-Ito
      palette, identical to the rest of the 6Fem publication),
    * markers at every visit joined by the line == the temporal TREND,
    * ``+/- 1 standard error`` drawn as error bars at each point,
    * the reference visit **V3** (used by the paired Wilcoxon tests) marked
      with a light vertical guide,
    * the per-species Kruskal-Wallis "site difference" p-value annotated.

INPUT  : <stem>.site_visit_stats.tsv  (columns mean.<site>.<visit>,
         SE.<site>.<visit>, KruskalWallis.p.site, ...)
OUTPUT : <outdir>/figures/<NN>_<Genus_species>.png   (one per species)
         <outdir>/plot_summary.txt                    run report
         <outdir>/plot_summary.tsv                    one row per figure

Usage
-----
    python3 plot_site_visit_lines.py --input <stats.tsv> --outdir <folder>

Dependencies: numpy, pandas, matplotlib.
Author: generated for the 6Fem line-plot task.
"""

from __future__ import annotations

import argparse
import os
import re
import sys

import numpy as np
import pandas as pd

import matplotlib
matplotlib.use("Agg")                    # headless / batch rendering
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

# --------------------------------------------------------------------------- #
# Study-wide constants (kept identical to diversity_pipeline.py for a
# consistent publication look).
# --------------------------------------------------------------------------- #
VISITS = ["V2", "V3", "V4", "V5", "V6", "V7", "V8"]
REFERENCE_VISIT = "V3"

# site number -> pretty label
SITE_LABELS = {
    "1": "1-Mons Pubis",
    "2": "2-Bikini/Leg Crease",
    "3": "3-Outer Labia Majora",
    "4": "4-Outer Labia Minora",
    "5": "5-Perineum",
    "6": "6-Perianal",
    "7": "7-Introitus",
    "8": "8-Vaginal",
}
# pretty label -> Okabe-Ito colour (colour-blind safe)
SITE_COLORS = {
    "1-Mons Pubis":         "#E69F00",  # orange
    "2-Bikini/Leg Crease":  "#56B4E9",  # sky blue
    "3-Outer Labia Majora": "#009E73",  # bluish green
    "4-Outer Labia Minora": "#F0E442",  # yellow
    "5-Perineum":           "#0072B2",  # blue
    "6-Perianal":           "#D55E00",  # vermillion
    "7-Introitus":          "#CC79A7",  # reddish purple
    "8-Vaginal":            "#111111",  # near-black (distinct mucosal site)
}
# canonical display order (1..8)
SITE_ORDER = [SITE_LABELS[str(i)] for i in range(1, 9)]

# leading site token, e.g. "P4S7Introitus" -> 7, "S1MonsPubis" -> 1
_SITE_TOKEN_RE = re.compile(r"^(?:P\d+)?S(\d+).*$")

# publication-oriented global style
plt.rcParams.update({
    "figure.dpi": 150,
    "savefig.dpi": 300,
    "font.size": 12,
    "axes.titlesize": 15,
    "axes.titleweight": "bold",
    "axes.labelsize": 13,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "legend.frameon": False,
    "figure.facecolor": "white",
    "savefig.bbox": "tight",
})


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def site_token_to_label(token: str) -> str | None:
    """Map a raw site token (column suffix) to its pretty, ordered label."""
    m = _SITE_TOKEN_RE.match(token)
    if not m:
        return None
    return SITE_LABELS.get(m.group(1))


def discover_site_tokens(columns) -> dict:
    """Return {pretty_label: raw_token} for every site present in the table."""
    mapping = {}
    for col in columns:
        if not col.startswith("mean."):
            continue
        # column == mean.<token>.<visit> ; strip prefix and trailing .<visit>
        body = col[len("mean."):]
        token, _, visit = body.rpartition(".")
        if visit not in VISITS:
            continue
        label = site_token_to_label(token)
        if label:
            mapping[label] = token
    return mapping


def species_binomial(taxon: str) -> str:
    """Turn a full taxonomy string into a readable 'Genus species' label."""
    sp = None
    for part in str(taxon).split("."):
        if part.startswith("s__"):
            sp = part[3:]
            break
    if not sp:                                   # fall back to last rank
        sp = str(taxon).split(".")[-1]
        sp = re.sub(r"^[a-z]__", "", sp)
    return sp.replace("_", " ").strip()


def safe_filename(text: str) -> str:
    """File-system-safe token from an arbitrary label."""
    return re.sub(r"[^A-Za-z0-9]+", "_", text).strip("_")


def fmt_p(p: float) -> str:
    """Compact p-value formatting for annotations."""
    if p is None or (isinstance(p, float) and np.isnan(p)):
        return "NA"
    if p < 1e-4:
        return f"{p:.1e}"
    return f"{p:.4g}"


# --------------------------------------------------------------------------- #
# Plotting
# --------------------------------------------------------------------------- #
def plot_species(row: pd.Series, taxon: str, site_tokens: dict,
                 out_png: str) -> dict:
    """
    Draw and save one species' site x visit line plot.

    Returns a small dict of facts for the summary table.
    """
    x = np.arange(len(VISITS))
    binomial = species_binomial(taxon)
    kruskal_p = row.get("KruskalWallis.p.site", np.nan)

    fig, ax = plt.subplots(figsize=(9.6, 6.2))

    # light vertical guide at the reference visit V3
    if REFERENCE_VISIT in VISITS:
        ax.axvline(VISITS.index(REFERENCE_VISIT), color="0.75", lw=1.2,
                   ls="--", zorder=0)

    overall_max = 0.0
    lower_min = 0.0
    peak_site, peak_val = None, -np.inf
    for label in SITE_ORDER:
        token = site_tokens.get(label)
        if token is None:
            continue
        means = np.array([row.get(f"mean.{token}.{v}", np.nan) for v in VISITS],
                         dtype=float)
        ses = np.array([row.get(f"SE.{token}.{v}", np.nan) for v in VISITS],
                       dtype=float)
        yerr = np.where(np.isfinite(ses), ses, 0.0)   # NaN SE -> no bar
        color = SITE_COLORS[label]
        is_vaginal = label == "8-Vaginal"
        ax.errorbar(
            x, means, yerr=yerr,
            color=color, ecolor=color,
            lw=2.2, marker="o", markersize=5.5,
            markeredgecolor="white", markeredgewidth=0.6,
            capsize=2.6, elinewidth=1.0,
            alpha=0.95 if is_vaginal else 0.9,
            zorder=4 if is_vaginal else 3,
            label=label,
        )
        with np.errstate(invalid="ignore"):
            overall_max = np.nanmax([overall_max, np.nanmax(means + yerr)])
            lower_min = np.nanmin([lower_min, np.nanmin(means - yerr)])
            mmax = np.nanmax(means)
        if np.isfinite(mmax) and mmax > peak_val:
            peak_val, peak_site = mmax, label

    # axes cosmetics
    ax.set_xticks(x)
    ax.set_xticklabels(VISITS)
    ax.set_xlabel("Visit")
    ax.set_ylabel("Mean relative abundance (%)")
    ax.set_xlim(-0.35, len(VISITS) - 0.65)
    top = overall_max * 1.08 if overall_max > 0 else 1.0
    ax.set_ylim(min(0.0, lower_min * 1.05), top)
    ax.grid(axis="y", color="0.9", lw=0.8, zorder=0)
    ax.margins(x=0.02)

    # title (italic binomial) + Kruskal-Wallis annotation
    ax.set_title(binomial, style="italic")
    ax.annotate(
        f"Kruskal-Wallis (site) p = {fmt_p(kruskal_p)}",
        xy=(0.99, 0.97), xycoords="axes fraction", ha="right", va="top",
        fontsize=10, color="0.25",
        bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="0.8", alpha=0.85),
    )
    # small methods note
    ax.annotate(
        f"Error bars: \u00b11 SE   |   dashed line = {REFERENCE_VISIT} (paired-test reference)",
        xy=(0.0, -0.13), xycoords="axes fraction", ha="left", va="top",
        fontsize=8.5, color="0.4",
    )

    # legend outside on the right, in canonical site order
    ax.legend(title="Body site", loc="center left",
              bbox_to_anchor=(1.01, 0.5), fontsize=10, title_fontsize=11,
              handlelength=1.8)

    fig.savefig(out_png)
    plt.close(fig)

    return dict(
        species=binomial,
        figure=os.path.basename(out_png),
        kruskal_p_site=kruskal_p,
        peak_site=peak_site if peak_site else "NA",
        peak_mean=round(float(peak_val), 4) if np.isfinite(peak_val) else np.nan,
    )


# --------------------------------------------------------------------------- #
# Reporting
# --------------------------------------------------------------------------- #
def write_summaries(records: list[dict], site_tokens: dict, input_path: str,
                    outdir: str) -> None:
    summ = pd.DataFrame.from_records(records)
    summ.to_csv(os.path.join(outdir, "plot_summary.tsv"), sep="\t", index=False,
                na_rep="NA", float_format="%.6g")

    n = len(records)
    sig = int((pd.to_numeric(summ["kruskal_p_site"], errors="coerce") < 0.05).sum())
    lines = [
        "=" * 74,
        " Site x Visit line plots — run summary",
        "=" * 74,
        f"Input stats file : {os.path.abspath(input_path)}",
        f"Output folder    : {os.path.abspath(outdir)}",
        f"Figures folder   : {os.path.abspath(os.path.join(outdir, 'figures'))}",
        "",
        f"Figures written  : {n}  (one PNG per species)",
        f"Sites per figure : {len(site_tokens)}  ({', '.join(SITE_ORDER)})",
        f"Visits (x-axis)  : {', '.join(VISITS)}",
        "",
        "FIGURE DESIGN",
        "-" * 74,
        "* One coloured line per body site (Okabe-Ito colour-blind-safe palette,",
        "  identical to the study's diversity/ordination figures).",
        "* Markers joined by the line show the temporal trend across visits.",
        "* Error bars are +/- 1 standard error (SE = sd/sqrt(n)) from the stats table.",
        f"* A dashed vertical guide marks {REFERENCE_VISIT}, the reference visit of the",
        "  paired Wilcoxon tests.",
        "* Each figure is annotated with the per-species Kruskal-Wallis p-value",
        "  testing abundance differences among the 8 sites.",
        "* PNGs are 300 dpi, white background, tight bounding box (publication ready).",
        "",
        f"Kruskal-Wallis site difference significant (p<0.05): {sig}/{n} species.",
        "See plot_summary.tsv for the per-species peak site and p-value.",
        "",
    ]
    with open(os.path.join(outdir, "plot_summary.txt"), "w") as fh:
        fh.write("\n".join(lines) + "\n")


# --------------------------------------------------------------------------- #
# Entry point
# --------------------------------------------------------------------------- #
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description="Per-species site x visit line plots (mean +/- SE) from a "
                    "site_visit_stats.tsv table.")
    ap.add_argument("--input", required=True,
                    help="*.site_visit_stats.tsv produced by ra_site_visit_stats.py")
    ap.add_argument("--outdir", default=".", help="output folder (default: .)")
    args = ap.parse_args(argv)

    figdir = os.path.join(args.outdir, "figures")
    os.makedirs(figdir, exist_ok=True)

    df = pd.read_csv(args.input, sep="\t", index_col=0)
    site_tokens = discover_site_tokens(df.columns)
    if not site_tokens:
        sys.exit("ERROR: no 'mean.<site>.<visit>' columns found in input.")

    records = []
    for i, (taxon, row) in enumerate(df.iterrows(), start=1):
        binomial = species_binomial(taxon)
        fname = f"{i:02d}_{safe_filename(binomial)}.png"
        rec = plot_species(row, taxon, site_tokens, os.path.join(figdir, fname))
        records.append(rec)

    write_summaries(records, site_tokens, args.input, args.outdir)

    print(f"[plot_site_visit_lines] input   : {args.input}")
    print(f"[plot_site_visit_lines] species : {len(records)}")
    print(f"[plot_site_visit_lines] figures : {figdir}/ ({len(records)} PNG)")
    print(f"[plot_site_visit_lines] wrote   : {os.path.join(args.outdir, 'plot_summary.txt')}")
    print(f"[plot_site_visit_lines] wrote   : {os.path.join(args.outdir, 'plot_summary.tsv')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
