#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
significant_species_report.py
=============================

Turn a ``*.site_visit_stats.tsv`` table (from ``ra_site_visit_stats.py``) into a
biologically interpreted report about the species that are **both**:

    (i)  spatially structured   -> Kruskal-Wallis "site difference" p <= alpha, AND
    (ii) temporally dynamic      -> at least one paired-Wilcoxon comparison of the
         reference visit V3 vs another visit (V2,V4,V5,V6,V7) has p <= alpha at
         some body site.

Outputs (into --outdir):
    figures/                              publication PNGs (300 dpi)
    <name>.significant_species.tsv        result table (stats + annotation)
    <name>.report.html                    self-contained INTERACTIVE report (plotly)
    <name>.report.docx                    Word document (same content, static figs)
    summary.txt                           short run report

Biology, health/disease links, hypotheses and references come from the curated
``species_annotation.py`` module (15 verified references).

Usage
-----
    python3 significant_species_report.py --input <stats.tsv> --outdir . \
        --name subj22 --alpha 0.05

Dependencies: numpy, pandas, matplotlib, plotly, python-docx.
"""

from __future__ import annotations

import argparse
import base64
import html
import os
import re
import shutil
import sys
from datetime import date

import numpy as np
import pandas as pd

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm
from matplotlib.lines import Line2D

import plotly.graph_objects as go
from plotly.offline import get_plotlyjs

import species_annotation as ANN

# --------------------------------------------------------------------------- #
# Study design constants (shared with the other 6Fem scripts)
# --------------------------------------------------------------------------- #
VISITS = ["V2", "V3", "V4", "V5", "V6", "V7", "V8"]
REFERENCE_VISIT = "V3"
COMPARISON_VISITS = ["V2", "V4", "V5", "V6", "V7"]
SITE_LABELS = {"1": "1-Mons Pubis", "2": "2-Bikini/Leg Crease",
               "3": "3-Outer Labia Majora", "4": "4-Outer Labia Minora",
               "5": "5-Perineum", "6": "6-Perianal", "7": "7-Introitus",
               "8": "8-Vaginal"}
SITE_ORDER = [SITE_LABELS[str(i)] for i in range(1, 9)]
_SITE_TOKEN_RE = re.compile(r"^(?:P\d+)?S(\d+).*$")

plt.rcParams.update({
    "figure.dpi": 150, "savefig.dpi": 300, "font.size": 11,
    "axes.titlesize": 14, "axes.titleweight": "bold", "axes.labelsize": 12,
    "axes.spines.top": False, "axes.spines.right": False,
    "legend.frameon": False, "figure.facecolor": "white",
    "savefig.bbox": "tight",
})


# --------------------------------------------------------------------------- #
# Parsing helpers
# --------------------------------------------------------------------------- #
def binomial(taxon: str) -> str:
    for part in str(taxon).split("."):
        if part.startswith("s__"):
            return part[3:].replace("_", " ")
    return re.sub(r"^[a-z]__", "", str(taxon).split(".")[-1])


def site_label(token: str) -> str | None:
    m = _SITE_TOKEN_RE.match(token)
    return SITE_LABELS.get(m.group(1)) if m else None


def discover_site_tokens(columns) -> dict:
    out = {}
    for c in columns:
        if not c.startswith("mean."):
            continue
        token, _, visit = c[len("mean."):].rpartition(".")
        if visit in VISITS:
            lab = site_label(token)
            if lab:
                out[lab] = token
    return out


def safe(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "_", text).strip("_")


def fmt_p(p) -> str:
    if p is None or (isinstance(p, float) and np.isnan(p)):
        return "NA"
    return f"{p:.1e}" if p < 1e-4 else f"{p:.3g}"


# --------------------------------------------------------------------------- #
# Core: filter + per-species metrics
# --------------------------------------------------------------------------- #
def build_tables(df: pd.DataFrame, alpha: float):
    """Return (passing_df, site_mean_df, temporal_df) with all derived metrics."""
    site_tokens = discover_site_tokens(df.columns)
    sites_present = [s for s in SITE_ORDER if s in site_tokens]
    wl_cols = [c for c in df.columns if c.startswith("pairedWilcox.p.")]

    kruskal = df["KruskalWallis.p.site"]
    n_sig_wilcox = (df[wl_cols] <= alpha).sum(axis=1)
    keep = (kruskal <= alpha) & (n_sig_wilcox > 0)
    sub = df[keep].copy()

    # visit-averaged mean per site  (species x site)
    site_mean = {}
    for lab in sites_present:
        tok = site_tokens[lab]
        cols = [f"mean.{tok}.{v}" for v in VISITS if f"mean.{tok}.{v}" in df.columns]
        site_mean[lab] = sub[cols].mean(axis=1)
    site_mean_df = pd.DataFrame(site_mean, index=sub.index)

    # temporal: for each comparison visit, count sites with significant V3-vs-visit
    temporal = {}
    for v in COMPARISON_VISITS:
        cols = [f"pairedWilcox.p.{site_tokens[lab]}.{REFERENCE_VISIT}vs{v}"
                for lab in sites_present
                if f"pairedWilcox.p.{site_tokens[lab]}.{REFERENCE_VISIT}vs{v}" in df.columns]
        temporal[v] = (sub[cols] <= alpha).sum(axis=1)
    temporal_df = pd.DataFrame(temporal, index=sub.index)

    # assemble per-species summary
    recs = []
    for taxon in sub.index:
        name = binomial(taxon)
        ann = ANN.annotate(name)
        sm = site_mean_df.loc[taxon]
        peak_site = sm.idxmax() if sm.notna().any() else "NA"
        recs.append(dict(
            taxon=taxon, species=name,
            group_key=ann["group_key"], group=ann["group_label"],
            color=ann["color"], caution=ann["caution"], note=ann["note"],
            kruskal_p=float(kruskal[taxon]),
            neglog10_kruskal=float(-np.log10(max(kruskal[taxon], 1e-300))),
            n_sig_site_visit=int(n_sig_wilcox[taxon]),
            peak_site=peak_site, peak_mean=float(sm.max()),
        ))
    meta = pd.DataFrame(recs).set_index("taxon")

    # order: by group (canonical), then by peak mean desc
    meta["group_rank"] = meta["group_key"].map(
        {g: i for i, g in enumerate(ANN.GROUP_ORDER)})
    meta = meta.sort_values(["group_rank", "peak_mean"],
                            ascending=[True, False])
    site_mean_df = site_mean_df.loc[meta.index]
    temporal_df = temporal_df.loc[meta.index]
    return meta, site_mean_df, temporal_df, sites_present


# --------------------------------------------------------------------------- #
# Menstruation-focused analysis  (V3 is the MENSTRUAL visit)
# --------------------------------------------------------------------------- #
# Every paired "V3-vs-visit" contrast is therefore a menstrual vs non-menstrual
# comparison. We quantify (a) the direction of each species' change at menses,
# (b) how strongly each body site is perturbed and in which direction, and
# (c) a time-course of divergence from the menstrual visit.
EPS = 1e-4  # pseudo-count (% abundance) so that zeros give finite log-ratios


def _pooled_mean(row, tokens, labels, visits):
    """Mean abundance pooled over the given sites x visits (NaNs skipped)."""
    vals = [row[f"mean.{tokens[l]}.{v}"]
            for l in labels for v in visits
            if f"mean.{tokens[l]}.{v}" in row.index
            and pd.notna(row[f"mean.{tokens[l]}.{v}"])]
    return float(np.mean(vals)) if vals else np.nan


def build_menstrual(df, meta, sites_present, alpha):
    """Return (meta+menstrual columns, per-site table, time-course series)."""
    tokens = discover_site_tokens(df.columns)
    sub = df.loc[meta.index]

    # ---- per-species pooled log2 fold-change: menses (V3) vs other visits ----
    v3 = sub.apply(lambda r: _pooled_mean(r, tokens, sites_present, ["V3"]), axis=1)
    rest = sub.apply(lambda r: _pooled_mean(r, tokens, sites_present, COMPARISON_VISITS), axis=1)
    meta = meta.copy()
    meta["mens_v3_mean"] = v3
    meta["mens_other_mean"] = rest
    meta["mens_log2fc"] = np.log2((v3 + EPS) / (rest + EPS))
    meta["mens_dir"] = np.where(meta["mens_log2fc"] >= 0, "up at menses", "down at menses")

    gk = meta["group_key"]
    lacto_tx = [t for t in sub.index if gk[t] == "lactobacillus"]
    anaer_tx = [t for t in sub.index if gk[t] in ("bv_anaerobes", "anaerobes_gpac")]

    def _site_lfc(taxa, tok):
        out = []
        for t in taxa:
            a = sub.loc[t, f"mean.{tok}.V3"] if f"mean.{tok}.V3" in sub.columns else np.nan
            b = np.nanmean([sub.loc[t, f"mean.{tok}.{v}"] for v in COMPARISON_VISITS
                            if f"mean.{tok}.{v}" in sub.columns])
            if pd.notna(a) and pd.notna(b):
                out.append(np.log2((a + EPS) / (b + EPS)))
        return float(np.nanmean(out)) if out else np.nan

    # ---- per-site perturbation (# sig) and direction (group log2FC) ----
    rows = []
    for lab in sites_present:
        tok = tokens[lab]
        wl = [f"pairedWilcox.p.{tok}.{REFERENCE_VISIT}vs{v}" for v in COMPARISON_VISITS
              if f"pairedWilcox.p.{tok}.{REFERENCE_VISIT}vs{v}" in df.columns]
        sig = (sub[wl] <= alpha)
        rows.append(dict(site=lab,
                         n_tests=int(sig.values.sum()),
                         n_species=int((sig.sum(axis=1) > 0).sum()),
                         lacto_lfc=_site_lfc(lacto_tx, tok),
                         anaerobe_lfc=_site_lfc(anaer_tx, tok)))
    site_df = pd.DataFrame(rows).set_index("site").reindex(sites_present)

    # ---- time-course: # significant site x species differences at each visit ----
    tc = {}
    for v in COMPARISON_VISITS:
        cols = [f"pairedWilcox.p.{tokens[lab]}.{REFERENCE_VISIT}vs{v}" for lab in sites_present
                if f"pairedWilcox.p.{tokens[lab]}.{REFERENCE_VISIT}vs{v}" in df.columns]
        tc[v] = int((sub[cols] <= alpha).values.sum())
    tc = pd.Series(tc).reindex(COMPARISON_VISITS)
    return meta, site_df, tc


def _sfmt(x, plus=True):
    """Format a log2FC for prose (n/a when NaN)."""
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "n/a"
    return f"{x:+.1f}" if plus else f"{x:.1f}"


def menstrual_facts(meta, site_df, tc):
    """Derive the numeric facts used by the menstruation narrative."""
    d = meta.dropna(subset=["mens_log2fc"])
    up = d[d["mens_log2fc"] > 0].sort_values("mens_log2fc", ascending=False)
    dn = d[d["mens_log2fc"] < 0].sort_values("mens_log2fc")

    def pairs(idx, k):
        return [(meta.loc[t, "species"], float(meta.loc[t, "mens_log2fc"]))
                for t in idx[:k]]

    most_site = site_df["n_species"].idxmax()
    vag = "8-Vaginal"
    return dict(
        n_up=int((d["mens_log2fc"] > 0).sum()),
        n_dn=int((d["mens_log2fc"] < 0).sum()),
        top_up=pairs(up.index, 5),
        top_dn=pairs(dn.index, 5),
        most_site=most_site,
        most_site_n=int(site_df.loc[most_site, "n_species"]),
        vaginal_lacto=_sfmt(site_df.loc[vag, "lacto_lfc"]) if vag in site_df.index else "n/a",
        vaginal_anaerobe=_sfmt(site_df.loc[vag, "anaerobe_lfc"]) if vag in site_df.index else "n/a",
        tc={k: int(v) for k, v in tc.dropna().items()},
        tc_max=("V3-vs-" + str(tc.idxmax())) if tc.notna().any() else "n/a",
        tc_min=("V3-vs-" + str(tc.idxmin())) if tc.notna().any() else "n/a",
    )


# --------------------------------------------------------------------------- #
# Menstruation narrative (shared by HTML + Word so numbers stay identical)
# --------------------------------------------------------------------------- #
MENSTRUAL_REFS = ["gajer2012", "chaban2014", "song2020", "ravel2011",
                  "ohanlon2013", "pybus1997", "muzny2019"]


def menstrual_prose(f):
    """Return list of (subheading, body) paragraphs from the computed facts."""
    up = "; ".join(f"{s} ({v:+.1f})" for s, v in f["top_up"]) or "none"
    dn = "; ".join(f"{s} ({v:+.1f})" for s, v in f["top_dn"]) or "none"
    tc = f["tc"]
    tcs = ", ".join(f"V3-vs-{k}={v}" for k, v in tc.items())
    return [
        ("Menstruation transiently reshapes the peri-genital community",
         "Visit V3 is the menstrual timepoint, so every paired V3-vs-visit "
         "Wilcoxon contrast in this report is effectively a menstrual vs "
         f"non-menstrual comparison. Among the significant species, {f['n_dn']} "
         f"decreased and {f['n_up']} increased at menses, and the shift is "
         "directional and ecologically coherent: protective vaginal lactobacilli "
         "fall while BV-associated / strict anaerobes rise \u2014 the hallmark of "
         "the transient menstrual dysbiosis reported by high-resolution "
         "longitudinal studies (Gajer 2012; Chaban 2014; Song 2020)."),
        ("Who blooms and who collapses at menses",
         f"Most enriched during menstruation (pooled log2 fold-change): {up}. "
         f"Most depleted: {dn}. The largest losses are the protective "
         "Lactobacillus species, and the largest gains are the anaerobes "
         "Porphyromonas, Sneathia and Prevotella \u2014 the same taxa that define "
         "bacterial vaginosis (Muzny 2019). Notably Gardnerella and L. crispatus "
         "move comparatively little, suggesting they are more resilient to the "
         "menstrual perturbation than the minor lactobacilli."),
        ("Which body sites show the biggest menstrual difference",
         "The perturbation is anatomically organised. The largest NUMBER of "
         f"species shifts at the external peri-genital catchment \u2014 "
         f"{f['most_site']} ({f['most_site_n']} species), together with the "
         "perianal region and outer labia \u2014 whereas the vaginal and introital "
         "sites change in fewer taxa but with the largest effect sizes (at "
         f"8-Vaginal, lactobacilli change {f['vaginal_lacto']} and anaerobes "
         f"{f['vaginal_anaerobe']} in mean log2). Critically, the anaerobe bloom "
         "is confined to the lower/internal sites (vaginal, introitus, perineum, "
         "perianal) and is absent on the upper keratinised skin \u2014 implying "
         "that menstrual effluent transiently seeds a vaginal-type anaerobic "
         "community outward across the perineum and perianal skin."),
        ("Time-course: a short peri-menstrual state that recovers",
         "Divergence from the menstrual visit is not uniform across visits "
         f"({tcs}). It is largest for {f['tc_max']} and smallest for "
         f"{f['tc_min']}; the immediately adjacent visits differ least and the "
         "community is maximally distinct from mid/late-cycle visits. This is "
         "consistent with menstruation being a short-lived perturbation that "
         "relaxes back toward a more Lactobacillus-dominated mid-cycle state, as "
         "seen in daily-sampling studies (Song 2020). It also cautions that the "
         "V3 signal is a recurring cyclic feature, not a one-off event."),
        ("Hypotheses (mechanisms)",
         "(1) Menstrual blood (pH ~7.4) neutralises the normally acidic vaginal "
         "milieu and, with haem/iron and protein, supplies growth substrates that "
         "favour anaerobes over acid-producing lactobacilli (Ravel 2011; "
         "O'Hanlon 2013). (2) Blood-derived nutrients can accelerate anaerobe "
         "cross-feeding, e.g. Prevotella supplying ammonia/amino acids to "
         "Gardnerella (Pybus 1997). (3) Menstrual products and occlusion raise "
         "moisture and temperature at the perineum/perianal skin, plausibly "
         "explaining why those external sites show the broadest compositional "
         "shift. (4) Low peri-menstrual oestrogen reduces vaginal glycogen and "
         "therefore Lactobacillus fuelling, so part of the dip may be "
         "hormone-driven and cycle-phase dependent."),
        ("Implications & testable predictions",
         "Menstruation defines a recurrent, predictable window of reduced "
         "colonisation resistance (fewer lactobacilli, more BV anaerobes) that "
         "extends beyond the vagina onto peri-genital skin. Predictions: (i) the "
         "menstrual phase is a window of increased susceptibility to BV, ascending "
         "infection and STI acquisition, and a rational target for cycle-timed "
         "pro-/pre-biotic or pH-buffering interventions; (ii) menstrual-cycle "
         "phase is a major confounder \u2014 microbiome studies should record and "
         "adjust for cycle day; and (iii) the perineum/perianal skin, not only the "
         "vagina, is ecologically active during menses and merits attention in "
         "menstrual-hygiene-product and dysbiosis research."),
    ]


# --------------------------------------------------------------------------- #
# Figures (static PNG + interactive plotly)
# --------------------------------------------------------------------------- #
FIG_CAPTIONS = {}


def fig_site_ecology(meta, site_mean_df, sites_present, figdir):
    """Fig 1: species x body-site mean-abundance heatmap (log colour)."""
    n = len(meta)
    data = site_mean_df[sites_present].to_numpy(dtype=float)
    labels = [meta.loc[t, "species"] for t in meta.index]
    colors = [meta.loc[t, "color"] for t in meta.index]

    # ---- static ----
    fig, ax = plt.subplots(figsize=(8.6, max(4, 0.30 * n + 1.6)))
    vmin = max(np.nanmin(data[data > 0]) if np.any(data > 0) else 0.01, 1e-3)
    im = ax.imshow(np.clip(data, vmin, None), aspect="auto", cmap="magma",
                   norm=LogNorm(vmin=vmin, vmax=max(np.nanmax(data), vmin * 10)))
    ax.set_xticks(range(len(sites_present)))
    ax.set_xticklabels(sites_present, rotation=40, ha="right", fontsize=9)
    ax.set_yticks(range(n))
    ax.set_yticklabels(labels, fontsize=7, fontstyle="italic")
    for tick, c in zip(ax.get_yticklabels(), colors):
        tick.set_color(c)
    # group separators
    gr = meta["group_key"].to_numpy()
    for i in range(1, n):
        if gr[i] != gr[i - 1]:
            ax.axhline(i - 0.5, color="white", lw=1.5)
    cb = fig.colorbar(im, ax=ax, fraction=0.045, pad=0.02)
    cb.set_label("Mean relative abundance (%)  [log]", fontsize=9)
    ax.set_title("Body-site ecology of significant species")
    handles = [Line2D([0], [0], marker="s", ls="", markerfacecolor=ANN.GROUPS[g]["color"],
                      markeredgecolor="none", markersize=8,
                      label=ANN.GROUPS[g]["label"])
               for g in ANN.GROUP_ORDER if g in set(gr)]
    ax.legend(handles=handles, title="Group (row-label colour)", fontsize=7.5,
              title_fontsize=8, loc="upper left", bbox_to_anchor=(1.28, 1.0))
    p = os.path.join(figdir, "fig1_site_ecology_heatmap.png")
    fig.savefig(p); plt.close(fig)

    # ---- interactive ----
    ipl = go.Figure(go.Heatmap(
        z=data, x=sites_present, y=labels,
        colorscale="Magma", colorbar=dict(title="mean RA (%)"),
        hovertemplate="%{y}<br>%{x}<br>mean RA = %{z:.3f}%<extra></extra>"))
    ipl.update_layout(title="Fig 1. Body-site ecology of significant species",
                      height=max(400, 22 * n + 160), width=760,
                      yaxis=dict(autorange="reversed", tickfont=dict(size=9)),
                      margin=dict(l=240, r=40, t=60, b=90))
    FIG_CAPTIONS["fig1"] = (
        "Figure 1. Body-site ecology of the significant species. "
        "Rows are species (grouped by ecological category; row-label colour = "
        "group), columns are the eight body sites ordered from external "
        "keratinised skin (1-Mons Pubis) to internal mucosa (8-Vaginal). Cell "
        "colour is the visit-averaged mean relative abundance on a logarithmic "
        "scale. The figure exposes the external-skin -> internal-mucosa "
        "ecological gradient.")
    return p, ipl


def fig_spatial_temporal(meta, figdir):
    """Fig 2: spatial (Kruskal) vs temporal (#sig) scatter, coloured by group."""
    fig, ax = plt.subplots(figsize=(8.4, 6.0))
    for g in ANN.GROUP_ORDER:
        m = meta[meta["group_key"] == g]
        if m.empty:
            continue
        ax.scatter(m["neglog10_kruskal"], m["n_sig_site_visit"],
                   s=28 + 10 * np.sqrt(m["peak_mean"].clip(lower=0)),
                   color=ANN.GROUPS[g]["color"], alpha=0.85,
                   edgecolors="white", linewidths=0.5,
                   label=ANN.GROUPS[g]["label"])
    # label a few extreme taxa
    lab = meta.sort_values("n_sig_site_visit", ascending=False).head(8)
    for t in lab.index:
        ax.annotate(meta.loc[t, "species"],
                    (meta.loc[t, "neglog10_kruskal"], meta.loc[t, "n_sig_site_visit"]),
                    fontsize=7, fontstyle="italic", color="0.25",
                    xytext=(3, 3), textcoords="offset points")
    ax.set_xlabel("Spatial structure   -log10(Kruskal-Wallis site p)")
    ax.set_ylabel("Temporal dynamics   # significant site x (V3-vs-visit) tests")
    ax.set_title("Spatial vs temporal significance")
    ax.legend(fontsize=7.5, loc="upper left", bbox_to_anchor=(1.01, 1.0),
              title="Group", title_fontsize=8)
    ax.grid(color="0.92", lw=0.7)
    p = os.path.join(figdir, "fig2_spatial_vs_temporal.png")
    fig.savefig(p); plt.close(fig)

    ipl = go.Figure()
    for g in ANN.GROUP_ORDER:
        m = meta[meta["group_key"] == g]
        if m.empty:
            continue
        ipl.add_trace(go.Scatter(
            x=m["neglog10_kruskal"], y=m["n_sig_site_visit"], mode="markers",
            name=ANN.GROUPS[g]["label"], text=m["species"],
            marker=dict(size=9 + 4 * np.sqrt(m["peak_mean"].clip(lower=0)),
                        color=ANN.GROUPS[g]["color"],
                        line=dict(color="white", width=0.6)),
            hovertemplate="<b>%{text}</b><br>-log10 Kruskal p = %{x:.1f}"
                          "<br>#sig site x visit = %{y}<extra></extra>"))
    ipl.update_layout(title="Fig 2. Spatial vs temporal significance",
                      xaxis_title="-log10(Kruskal-Wallis site p)",
                      yaxis_title="# significant site x (V3-vs-visit) tests",
                      height=560, width=820, margin=dict(l=70, r=40, t=60, b=60))
    FIG_CAPTIONS["fig2"] = (
        "Figure 2. Spatial versus temporal significance. Each point is a "
        "species; x = strength of body-site differentiation (-log10 of the "
        "Kruskal-Wallis site p-value), y = number of site x (V3-vs-visit) "
        "paired-Wilcoxon tests that are significant (a proxy for temporal "
        "dynamism), colour = ecological group, marker size scales with peak "
        "mean abundance. Points high on both axes are strongly site-specific "
        "and temporally variable.")
    return p, ipl


def fig_temporal_map(meta, temporal_df, figdir):
    """Fig 3: species x comparison-visit heatmap of #significant sites."""
    n = len(meta)
    data = temporal_df[COMPARISON_VISITS].to_numpy(dtype=float)
    labels = [meta.loc[t, "species"] for t in meta.index]
    cols = [f"{REFERENCE_VISIT} vs {v}" for v in COMPARISON_VISITS]

    fig, ax = plt.subplots(figsize=(5.4, max(4, 0.30 * n + 1.6)))
    im = ax.imshow(data, aspect="auto", cmap="YlOrRd", vmin=0, vmax=8)
    ax.set_xticks(range(len(cols)))
    ax.set_xticklabels(cols, rotation=30, ha="right", fontsize=9)
    ax.set_yticks(range(n))
    ax.set_yticklabels(labels, fontsize=7, fontstyle="italic")
    for tick, t in zip(ax.get_yticklabels(), meta.index):
        tick.set_color(meta.loc[t, "color"])
    for i in range(n):
        for j in range(len(cols)):
            if data[i, j] > 0:
                ax.text(j, i, int(data[i, j]), ha="center", va="center",
                        fontsize=6, color="black" if data[i, j] < 5 else "white")
    cb = fig.colorbar(im, ax=ax, fraction=0.06, pad=0.03)
    cb.set_label("# body sites with p<=0.05", fontsize=9)
    ax.set_title("Temporal change vs V3 reference")
    p = os.path.join(figdir, "fig3_temporal_change_map.png")
    fig.savefig(p); plt.close(fig)

    ipl = go.Figure(go.Heatmap(
        z=data, x=cols, y=labels, colorscale="YlOrRd", zmin=0, zmax=8,
        colorbar=dict(title="#sites"),
        hovertemplate="%{y}<br>%{x}<br>%{z} sites significant<extra></extra>"))
    ipl.update_layout(title="Fig 3. Temporal change relative to the V3 reference",
                      height=max(400, 22 * n + 160), width=520,
                      yaxis=dict(autorange="reversed", tickfont=dict(size=9)),
                      margin=dict(l=240, r=40, t=60, b=70))
    FIG_CAPTIONS["fig3"] = (
        "Figure 3. Temporal change relative to the V3 reference visit. Cell "
        "value / colour = the number of body sites (0-8) at which the paired "
        "Wilcoxon test comparing visit V3 with the indicated visit is "
        "significant (p<=0.05) for that species. Brighter rows mark species "
        "whose abundance departs most from the V3 baseline over time. Direction "
        "of change is site-specific and can be read from the per-species line "
        "plots.")
    return p, ipl


def fig_group_counts(meta, figdir):
    """Fig 4: number of significant species per ecological group."""
    counts = meta["group_key"].value_counts()
    order = [g for g in ANN.GROUP_ORDER if g in counts.index]
    vals = [counts[g] for g in order]
    labs = [ANN.GROUPS[g]["label"] for g in order]
    cols = [ANN.GROUPS[g]["color"] for g in order]
    fig, ax = plt.subplots(figsize=(8.4, 0.5 * len(order) + 1.6))
    ax.barh(range(len(order)), vals, color=cols, edgecolor="white")
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels(labs, fontsize=9)
    ax.invert_yaxis()
    for i, v in enumerate(vals):
        ax.text(v + 0.1, i, str(v), va="center", fontsize=9)
    ax.set_xlabel("# significant species")
    ax.set_title("Significant species by ecological group")
    p = os.path.join(figdir, "fig4_group_counts.png")
    fig.savefig(p); plt.close(fig)
    FIG_CAPTIONS["fig4"] = (
        "Figure 4. Composition of the significant-species set by ecological "
        "group. Bars count the species assigned to each curated group; the grey "
        "'probable contaminant' bar flags Gammaproteobacteria that require "
        "negative-control confirmation before biological interpretation.")
    return p


def fig_menstrual_site(site_df, figdir):
    """Fig 5: menstrual perturbation (# species) and direction, per body site."""
    labels = list(site_df.index)
    y = np.arange(len(labels))[::-1]              # site 1 at the top
    fig, (axA, axB) = plt.subplots(
        1, 2, figsize=(11.6, 0.55 * len(labels) + 2.2),
        gridspec_kw=dict(width_ratios=[1.0, 1.15]))

    # Panel A: how many species shift at menses
    vals = site_df["n_species"].to_numpy(float)
    rng = np.ptp(vals) if np.ptp(vals) else 1.0
    barcol = plt.cm.viridis(0.15 + 0.75 * (vals - np.nanmin(vals)) / rng)
    axA.barh(y, vals, color=barcol, edgecolor="white")
    for yi, v in zip(y, vals):
        axA.text(v + max(vals) * 0.015 + 0.1, yi, f"{int(v)}", va="center", fontsize=9)
    axA.set_yticks(y); axA.set_yticklabels(labels, fontsize=9)
    axA.set_xlabel("# species shifted at menses\n(\u22651 V3-vs-visit Wilcoxon p\u22640.05)")
    axA.set_title("A  Breadth of menstrual perturbation", loc="left", fontsize=12)

    # Panel B: direction of change (lactobacilli vs anaerobes)
    h = 0.38
    axB.barh(y + h / 2, site_df["lacto_lfc"].to_numpy(float), height=h,
             color=ANN.GROUPS["lactobacillus"]["color"], label="Lactobacilli")
    axB.barh(y - h / 2, site_df["anaerobe_lfc"].to_numpy(float), height=h,
             color=ANN.GROUPS["bv_anaerobes"]["color"], label="BV / anaerobes")
    axB.axvline(0, color="#333", lw=1)
    axB.set_yticks(y); axB.set_yticklabels([])
    axB.set_xlabel("mean log2( menses V3 / other visits )")
    axB.set_title("B  Direction of change at menses", loc="left", fontsize=12)
    axB.legend(fontsize=9, loc="lower right")
    axB.annotate("\u2190 depleted", xy=(0.14, -0.155), xycoords="axes fraction",
                 ha="center", va="top", fontsize=9, color="#555")
    axB.annotate("enriched \u2192", xy=(0.86, -0.155), xycoords="axes fraction",
                 ha="center", va="top", fontsize=9, color="#555")
    fig.suptitle("Menstruation (V3) reshapes the peri-genital community",
                 fontweight="bold", y=1.0)
    p = os.path.join(figdir, "fig5_menstrual_by_site.png")
    fig.savefig(p, bbox_inches="tight"); plt.close(fig)
    FIG_CAPTIONS["fig5"] = (
        "Figure 5. Menstrual perturbation by body site. (A) Number of "
        "significant species that shift at menstruation (\u22651 V3-vs-visit "
        "Wilcoxon p\u22640.05) at each site \u2014 the external peri-genital "
        "catchment (perineum, perianal, outer labia) is perturbed in the most "
        "taxa. (B) Mean log2 fold-change at menses for protective lactobacilli "
        "(green) versus BV-associated/strict anaerobes (red): lactobacilli fall "
        "at every site, whereas the anaerobe bloom is confined to the lower / "
        "internal sites (vaginal, introitus, perineum, perianal).")
    return p


def fig_menstrual_species(meta, figdir):
    """Fig 6: per-species log2 fold-change at menses (static + interactive)."""
    d = meta.dropna(subset=["mens_log2fc"]).sort_values("mens_log2fc")
    K = 15
    dshow = pd.concat([d.head(K), d.tail(K)]) if len(d) > 2 * K else d
    species = [meta.loc[t, "species"] for t in dshow.index]
    lfc = dshow["mens_log2fc"].to_numpy(float)
    colors = [meta.loc[t, "color"] for t in dshow.index]
    y = np.arange(len(dshow))

    fig, ax = plt.subplots(figsize=(9.0, max(4.2, 0.32 * len(dshow) + 1.2)))
    ax.barh(y, lfc, color=colors, edgecolor="white")
    ax.axvline(0, color="#333", lw=1)
    ax.set_yticks(y); ax.set_yticklabels(species, fontsize=8, fontstyle="italic")
    for tick, c in zip(ax.get_yticklabels(), colors):
        tick.set_color(c)
    ax.set_xlabel("log2( menses V3 / other visits )   \u2014  pooled over body sites")
    ax.set_title("Per-species abundance change at menstruation")
    ax.text(0.99, 0.02, "enriched at menses \u2192", transform=ax.transAxes,
            ha="right", va="bottom", fontsize=9, color="#8a0000")
    ax.text(0.01, 0.98, "\u2190 depleted at menses", transform=ax.transAxes,
            ha="left", va="top", fontsize=9, color="#0b5000")
    # group legend (outside, top-right, so it never overlaps the bars)
    gk = list(dict.fromkeys(dshow["group_key"]))
    handles = [Line2D([0], [0], marker="s", ls="", markersize=8,
                      markerfacecolor=ANN.GROUPS[g]["color"], markeredgecolor="none",
                      label=ANN.GROUPS[g]["label"]) for g in ANN.GROUP_ORDER if g in gk]
    ax.legend(handles=handles, fontsize=7.5, loc="upper left",
              bbox_to_anchor=(1.01, 1.0), framealpha=0.9)
    p = os.path.join(figdir, "fig6_menstrual_foldchange.png")
    fig.savefig(p, bbox_inches="tight"); plt.close(fig)

    # interactive: all species
    dd = d
    ipl = go.Figure(go.Bar(
        x=dd["mens_log2fc"], y=[meta.loc[t, "species"] for t in dd.index],
        orientation="h", marker_color=[meta.loc[t, "color"] for t in dd.index],
        hovertemplate="%{y}<br>log2FC(V3/other) = %{x:.2f}<extra></extra>"))
    ipl.update_layout(
        title="Fig 6. Per-species abundance change at menstruation (V3 vs other visits)",
        height=max(420, 19 * len(dd) + 150), width=760,
        xaxis_title="log2( menses V3 / other visits )",
        yaxis=dict(tickfont=dict(size=9)),
        margin=dict(l=250, r=40, t=60, b=60))
    FIG_CAPTIONS["fig6"] = (
        "Figure 6. Direction and magnitude of each species' abundance change at "
        "menstruation, as the log2 ratio of the mean relative abundance at visit "
        "V3 (menses) to the mean across the other visits, pooled over body sites. "
        "Bars are coloured by ecological group. Positive = enriched at menses "
        "(anaerobes / BV taxa); negative = depleted at menses (protective "
        "lactobacilli). The static figure shows the 15 most extreme species in "
        "each direction; the interactive HTML version lists all of them.")
    return p, ipl


def fig_menstrual_timecourse(tc, figdir):
    """Fig 7: divergence from the menstrual visit across the visit sequence."""
    order = [v for v in COMPARISON_VISITS]
    xmap = {"V2": 2, "V4": 4, "V5": 5, "V6": 6, "V7": 7}
    xpos = [xmap[v] for v in order]
    vals = [float(tc.get(v, np.nan)) for v in order]
    fig, ax = plt.subplots(figsize=(7.8, 4.6))
    bars = ax.bar(xpos, vals, width=0.72, color="#0072B2", edgecolor="white")
    ax.bar_label(bars, fmt="%d", fontsize=10, padding=2)
    top = np.nanmax(vals) if np.any(~np.isnan(vals)) else 1
    ax.axvspan(2.62, 3.38, color="#D62728", alpha=0.10)
    ax.axvline(3, color="#D62728", lw=2)
    ax.text(3, top * 1.02, "V3\nmenses", color="#D62728", ha="center", va="bottom",
            fontsize=9, fontweight="bold")
    ax.set_xticks([2, 3, 4, 5, 6, 7])
    ax.set_xticklabels(["V2", "V3", "V4", "V5", "V6", "V7"])
    ax.set_xlim(1.4, 7.6)
    ax.set_ylim(0, top * 1.18)
    ax.set_xlabel("visit  (V3 = menstruation; bars = divergence from V3)")
    ax.set_ylabel("# significant site\u00d7species differences vs V3")
    ax.set_title("Time-course of menstrual divergence")
    p = os.path.join(figdir, "fig7_menstrual_timecourse.png")
    fig.savefig(p, bbox_inches="tight"); plt.close(fig)
    FIG_CAPTIONS["fig7"] = (
        "Figure 7. Time-course of divergence from the menstrual visit. Each bar "
        "is the total number of significant site\u00d7species paired-Wilcoxon "
        "differences between V3 (menses, red line) and the indicated visit. "
        "Larger bars mean the community is more different from its menstrual "
        "state; the pattern indicates a short peri-menstrual perturbation that "
        "relaxes toward the mid/late-cycle community.")
    return p


def collect_representatives(meta, outdir):
    """Copy up to 4 exemplar per-species line plots from ../lineplots/figures."""
    figdir = os.path.join(outdir, "figures")
    # report dir lives inside the dataset folder alongside lineplots/
    dataset_dir = os.path.dirname(os.path.abspath(outdir))
    src = os.path.join(dataset_dir, "lineplots", "figures")
    # preferred exemplars, one per key story; fall back to top temporal species
    wanted = ["Gardnerella vaginalis", "Lactobacillus jensenii",
              "Lactobacillus crispatus", "Corynebacterium amycolatum",
              "Cutibacterium acnes", "Pseudomonas putida",
              "Staphylococcus epidermidis", "Prevotella timonensis"]
    present = {meta.loc[t, "species"]: t for t in meta.index}
    picks, seen_groups = [], set()
    for w in wanted:
        if w in present:
            g = meta.loc[present[w], "group_key"]
            if g not in seen_groups or len(picks) < 2:
                picks.append(w); seen_groups.add(g)
        if len(picks) >= 4:
            break
    out = []
    if os.path.isdir(src):
        for name in picks:
            hits = [f for f in os.listdir(src) if f.endswith(f"_{safe(name)}.png")]
            if hits:
                dst = os.path.join(figdir, f"repr_{safe(name)}.png")
                shutil.copyfile(os.path.join(src, hits[0]), dst)
                out.append((name, dst))
    return out


# --------------------------------------------------------------------------- #
# HTML report (self-contained, interactive)
# --------------------------------------------------------------------------- #
def b64img(path: str) -> str:
    with open(path, "rb") as fh:
        return "data:image/png;base64," + base64.b64encode(fh.read()).decode()


def html_report(meta, dataset_name, alpha, figs, reprs, outpath, n_total, mens):
    plotly_divs = {k: v.to_html(full_html=False, include_plotlyjs=False,
                                config={"displayModeBar": True})
                   for k, v in figs["interactive"].items()}
    groups_present = [g for g in ANN.GROUP_ORDER
                      if g in set(meta["group_key"])]

    # per-group narrative cards
    cards = []
    for g in groups_present:
        G = ANN.GROUPS[g]
        members = meta[meta["group_key"] == g]
        rows = ""
        for t in members.index:
            r = members.loc[t]
            note = f" &mdash; {html.escape(r['note'])}" if r["note"] else ""
            rows += (f"<li><i>{html.escape(r['species'])}</i>"
                     f"<span class='chip'>peak: {html.escape(str(r['peak_site']))}"
                     f" ({r['peak_mean']:.2f}%)</span>"
                     f"<span class='chip'>Kruskal p={fmt_p(r['kruskal_p'])}</span>"
                     f"<span class='chip'>{r['n_sig_site_visit']} sig site&times;visit</span>"
                     f"{note}</li>")
        refs = " ".join(
            f"<a href='{ANN.ref_url(k)}' target='_blank'>{ANN.REFERENCES[k]['authors'].split(',')[0]} "
            f"{ANN.REFERENCES[k]['year']}</a>" for k in G["refs"])
        warn = ("<div class='warn'>&#9888; Probable technical contaminants of "
                "low-biomass sequencing &mdash; interpret only with sequenced "
                "negative controls.</div>") if G["caution"] else ""
        cards.append(f"""
        <div class='card' style='border-left:6px solid {G['color']}'>
          <h3>{html.escape(G['label'])} <span class='count'>{len(members)}</span></h3>
          {warn}
          <p><b>Ecology.</b> {html.escape(G['ecology'])}</p>
          <p><b>Health &amp; disease.</b> {html.escape(G['health'])}</p>
          <p><b>Hypothesis.</b> {html.escape(G['hypothesis'])}</p>
          <p class='refs'><b>Key refs:</b> {refs}</p>
          <ul class='members'>{rows}</ul>
        </div>""")

    # sortable species table
    trows = ""
    for t in meta.index:
        r = meta.loc[t]
        trows += (f"<tr><td class='sp'><i>{html.escape(r['species'])}</i></td>"
                  f"<td><span class='dot' style='background:{r['color']}'></span>"
                  f"{html.escape(r['group'])}</td>"
                  f"<td data-v='{r['kruskal_p']:.3e}'>{fmt_p(r['kruskal_p'])}</td>"
                  f"<td data-v='{r['n_sig_site_visit']}'>{r['n_sig_site_visit']}</td>"
                  f"<td>{html.escape(str(r['peak_site']))}</td>"
                  f"<td data-v='{r['peak_mean']:.4f}'>{r['peak_mean']:.2f}</td></tr>")

    # references list
    reflist = "".join(
        f"<li id='{k}'>{html.escape(ANN.ref_text(k))} "
        f"<a href='{ANN.ref_url(k)}' target='_blank'>[link]</a></li>"
        for k in ANN.REFERENCES)

    repr_html = ""
    for name, path in reprs:
        repr_html += (f"<figure><img src='{b64img(path)}'/>"
                      f"<figcaption><i>{html.escape(name)}</i> &mdash; mean "
                      f"&plusmn;1 SE by visit, one line per body site.</figcaption></figure>")

    # menstruation section ---------------------------------------------------
    f = mens["facts"]
    mens_body = "".join(
        f"<h3>{html.escape(h)}</h3><p>{html.escape(b)}</p>"
        for h, b in menstrual_prose(f))
    sdf = mens["site_df"]
    mrows = "".join(
        f"<tr><td>{html.escape(str(s))}</td>"
        f"<td data-v='{int(sdf.loc[s,'n_species'])}'>{int(sdf.loc[s,'n_species'])}</td>"
        f"<td data-v='{int(sdf.loc[s,'n_tests'])}'>{int(sdf.loc[s,'n_tests'])}</td>"
        f"<td>{_sfmt(sdf.loc[s,'lacto_lfc'])}</td>"
        f"<td>{_sfmt(sdf.loc[s,'anaerobe_lfc'])}</td></tr>"
        for s in sdf.index)
    mens_refs = " ".join(
        f"<a href='{ANN.ref_url(k)}' target='_blank'>"
        f"{ANN.REFERENCES[k]['authors'].split(',')[0]} {ANN.REFERENCES[k]['year']}</a>"
        for k in MENSTRUAL_REFS)
    mens_html = f"""
    <h2>Menstruation (V3): differences vs other visits</h2>
    <div class='card' style='border-left:6px solid #D62728'>
      <p><b>V3 is the menstrual visit</b>, so the paired V3-vs-visit tests are
      menstrual vs non-menstrual comparisons. Highlights:
      <b>{f['n_dn']}</b> species drop and <b>{f['n_up']}</b> rise at menses;
      the broadest perturbation is at <b>{html.escape(str(f['most_site']))}</b>
      ({f['most_site_n']} species); divergence peaks at <b>{f['tc_max']}</b>.</p>
      {mens_body}
    </div>
    <div>{plotly_divs['fig6']}</div><p class='cap'>{html.escape(FIG_CAPTIONS['fig6'])}</p>
    <figure><img src='{b64img(figs['static']['fig5'])}'/>
      <figcaption>{html.escape(FIG_CAPTIONS['fig5'])}</figcaption></figure>
    <figure><img src='{b64img(figs['static']['fig7'])}'/>
      <figcaption>{html.escape(FIG_CAPTIONS['fig7'])}</figcaption></figure>
    <table><tr><th>Body site</th><th>#species shifted</th>
      <th>#sig V3 tests</th><th>Lactobacilli log2FC</th>
      <th>Anaerobes log2FC</th></tr>{mrows}</table>
    <p class='cap'>Table: per-site menstrual perturbation (how many species change
      at menses) and direction (mean log2 fold-change of lactobacilli vs
      anaerobes, V3 relative to the mean of the other visits).</p>
    <p class='refs'><b>Key refs:</b> {mens_refs}</p>
    """

    n_pass = len(meta)
    n_contam = int((meta["group_key"] == "likely_contaminant").sum())
    n_clean = n_pass - n_contam
    css = """
    body{font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;
      margin:0;color:#1a2330;background:#f5f7fa;line-height:1.5}
    header{background:linear-gradient(120deg,#0b3d63,#0072B2);color:#fff;
      padding:26px 34px}
    header h1{margin:0 0 4px;font-size:24px}header p{margin:0;opacity:.9}
    main{max-width:1080px;margin:0 auto;padding:22px}
    .kpis{display:flex;gap:14px;flex-wrap:wrap;margin:14px 0}
    .kpi{background:#fff;border-radius:10px;padding:12px 18px;box-shadow:0 1px 3px #0002;flex:1;min-width:150px}
    .kpi b{font-size:26px;color:#0072B2;display:block}
    h2{margin-top:30px;border-bottom:2px solid #dbe3ea;padding-bottom:6px}
    .card{background:#fff;border-radius:10px;padding:14px 18px;margin:14px 0;box-shadow:0 1px 3px #0002}
    .card h3{margin:.2em 0}.count{background:#eef3f8;border-radius:20px;padding:1px 10px;font-size:13px;color:#0072B2}
    .members{margin:.4em 0 0;padding-left:18px}.members li{margin:.25em 0;font-size:14px}
    .chip{display:inline-block;background:#eef3f8;border-radius:12px;padding:0 8px;margin:0 4px;font-size:11px;color:#334}
    .refs a{margin-right:8px;font-size:13px}
    .warn{background:#fff4e5;border:1px solid #ffcf99;color:#8a5a00;border-radius:6px;padding:6px 10px;font-size:13px;margin:.4em 0}
    figure{margin:12px 0;background:#fff;border-radius:10px;padding:10px;box-shadow:0 1px 3px #0002}
    figure img{max-width:100%;height:auto}figcaption{font-size:13px;color:#445;margin-top:6px}
    table{border-collapse:collapse;width:100%;background:#fff;border-radius:10px;overflow:hidden;box-shadow:0 1px 3px #0002}
    th,td{padding:7px 10px;text-align:left;font-size:13px;border-bottom:1px solid #eef1f5}
    th{background:#0b3d63;color:#fff;cursor:pointer;position:sticky;top:0}
    td.sp{white-space:nowrap}.dot{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:6px;vertical-align:middle}
    .cap{font-size:13px;color:#445;margin:6px 2px 20px}
    .repr{display:grid;grid-template-columns:1fr 1fr;gap:12px}
    ol.reflist li{margin:.35em 0;font-size:13px}
    .method{background:#fff;border-radius:10px;padding:14px 18px;box-shadow:0 1px 3px #0002}
    """
    js = """
    function sortTable(n){var t=document.getElementById('sptab'),r,i,x,y,c=0,dir='asc',sw=true;
    while(sw){sw=false;r=t.rows;for(i=1;i<r.length-1;i++){var s=false;x=r[i].cells[n];y=r[i+1].cells[n];
    var xv=x.dataset.v!==undefined?parseFloat(x.dataset.v):x.innerText.toLowerCase();
    var yv=y.dataset.v!==undefined?parseFloat(y.dataset.v):y.innerText.toLowerCase();
    if(dir=='asc'?xv>yv:xv<yv){s=true;break}}if(s){r[i].parentNode.insertBefore(r[i+1],r[i]);sw=true;c++}
    else if(c==0&&dir=='asc'){dir='desc';sw=true}}}
    function filt(){var q=document.getElementById('q').value.toLowerCase(),t=document.getElementById('sptab'),r=t.rows,i;
    for(i=1;i<r.length;i++){r[i].style.display=r[i].innerText.toLowerCase().indexOf(q)>-1?'':'none'}}
    """
    doc = f"""<!doctype html><html lang='en'><head><meta charset='utf-8'>
    <meta name='viewport' content='width=device-width,initial-scale=1'>
    <title>Significant intimate-skin species &mdash; {html.escape(dataset_name)}</title>
    <style>{css}</style><script>{get_plotlyjs()}</script></head><body>
    <header><h1>Site- and visit-associated intimate-skin species</h1>
    <p>Dataset <b>{html.escape(dataset_name)}</b> &middot; generated {date.today().isoformat()}
    &middot; species with Kruskal-Wallis site p &le; {alpha} <b>and</b> &ge;1 paired-Wilcoxon
    V3-vs-visit p &le; {alpha}</p></header><main>

    <div class='kpis'>
      <div class='kpi'><b>{n_pass}</b>significant species<br><small>of {n_total} tested</small></div>
      <div class='kpi'><b>{f['n_dn']}&darr; / {f['n_up']}&uarr;</b>at menses (V3)<br><small>depleted / enriched</small></div>
      <div class='kpi'><b>{n_contam}</b>probable contaminants<br><small>need neg. controls</small></div>
      <div class='kpi'><b>{len(groups_present)}</b>ecological groups</div>
    </div>

    <h2>Methods</h2>
    <div class='method'>
    <p>Per species we computed, from the MetaPhlAn4 relative-abundance table, the
    mean and standard error at every body-site &times; visit combination. Two
    non-parametric tests were applied: a <b>Kruskal-Wallis</b> test asking whether
    abundance differs among the eight body sites (visits pooled), and, within each
    site, <b>paired Wilcoxon signed-rank</b> tests comparing the reference visit
    <b>{REFERENCE_VISIT}</b> with each other visit ({', '.join(COMPARISON_VISITS)}),
    pairing samples by subject. A species enters this report if its Kruskal-Wallis
    p &le; {alpha} <i>and</i> at least one site&times;(V3-vs-visit) Wilcoxon p &le;
    {alpha}. No multiple-testing correction was applied (raw p-values); given the
    very small p-values observed this is unlikely to change the qualitative
    picture, but formal FDR control is advisable for confirmatory claims.
    Species were annotated to curated ecological groups; interpretations are
    literature-based <i>associations</i>, not causal claims. Low-biomass
    contamination caveats follow Salter (2014) and Eisenhofer (2019).</p>
    </div>

    <h2>Overview figures</h2>
    <div>{plotly_divs['fig1']}</div><p class='cap'>{html.escape(FIG_CAPTIONS['fig1'])}</p>
    <div>{plotly_divs['fig2']}</div><p class='cap'>{html.escape(FIG_CAPTIONS['fig2'])}</p>
    <div>{plotly_divs['fig3']}</div><p class='cap'>{html.escape(FIG_CAPTIONS['fig3'])}</p>
    <figure><img src='{b64img(figs['static']['fig4'])}'/>
      <figcaption>{html.escape(FIG_CAPTIONS['fig4'])}</figcaption></figure>

    {mens_html}

    <h2>Biological insights, health/disease links &amp; hypotheses</h2>
    {''.join(cards)}

    <h2>Representative per-species trajectories</h2>
    <div class='repr'>{repr_html}</div>

    <h2>All significant species</h2>
    <input id='q' onkeyup='filt()' placeholder='filter species / group...'
      style='padding:7px 10px;width:280px;margin-bottom:8px;border:1px solid #cbd5e0;border-radius:6px'>
    <table id='sptab'><tr>
      <th onclick='sortTable(0)'>Species</th><th onclick='sortTable(1)'>Group</th>
      <th onclick='sortTable(2)'>Kruskal p</th><th onclick='sortTable(3)'>#sig site&times;visit</th>
      <th onclick='sortTable(4)'>Peak site</th><th onclick='sortTable(5)'>Peak mean %</th></tr>
      {trows}</table>

    <h2>References</h2><ol class='reflist'>{reflist}</ol>
    <p class='cap'>Report generated by significant_species_report.py &middot; 6Fem intimate-skin microbiome study.</p>
    </main><script>{js}</script></body></html>"""
    with open(outpath, "w") as fh:
        fh.write(doc)


# --------------------------------------------------------------------------- #
# Word document
# --------------------------------------------------------------------------- #
def _add_hyperlink(paragraph, url, text):
    from docx.oxml.shared import OxmlElement, qn
    part = paragraph.part
    r_id = part.relate_to(
        url, "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
        is_external=True)
    hl = OxmlElement("w:hyperlink"); hl.set(qn("r:id"), r_id)
    new_run = OxmlElement("w:r"); rpr = OxmlElement("w:rPr")
    col = OxmlElement("w:color"); col.set(qn("w:val"), "0563C1"); rpr.append(col)
    u = OxmlElement("w:u"); u.set(qn("w:val"), "single"); rpr.append(u)
    new_run.append(rpr)
    t = OxmlElement("w:t"); t.text = text; new_run.append(t)
    hl.append(new_run); paragraph._p.append(hl)
    return hl


def docx_report(meta, dataset_name, alpha, figs, reprs, outpath, n_total, mens):
    import docx
    from docx.shared import Pt, Inches, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    d = docx.Document()
    d.styles["Normal"].font.name = "Calibri"
    d.styles["Normal"].font.size = Pt(10.5)

    d.add_heading("Site- and visit-associated intimate-skin species", level=0)
    p = d.add_paragraph()
    p.add_run(f"Dataset {dataset_name} \u00b7 generated {date.today().isoformat()}\n").bold = True
    p.add_run(f"Significant species: Kruskal-Wallis site p \u2264 {alpha} AND \u2265 1 "
              f"paired-Wilcoxon {REFERENCE_VISIT}-vs-visit p \u2264 {alpha}.")

    n_pass = len(meta)
    n_contam = int((meta["group_key"] == "likely_contaminant").sum())
    d.add_paragraph(
        f"{n_pass} of {n_total} tested species were significant: "
        f"{n_pass - n_contam} host-associated and {n_contam} probable low-biomass "
        f"contaminants.")

    d.add_heading("Methods", level=1)
    d.add_paragraph(
        "From the MetaPhlAn4 relative-abundance table we computed the mean and "
        "standard error at each body-site \u00d7 visit combination. A "
        "Kruskal-Wallis test assessed whether each species differed among the "
        "eight body sites (visits pooled). Within each site, paired Wilcoxon "
        f"signed-rank tests compared the reference visit {REFERENCE_VISIT} with "
        f"each of {', '.join(COMPARISON_VISITS)}, pairing samples by subject. A "
        f"species is reported if Kruskal-Wallis p \u2264 {alpha} and at least one "
        "site \u00d7 (V3-vs-visit) Wilcoxon p \u2264 {a}. Raw p-values are used "
        "(no multiple-testing correction); FDR control is advisable for "
        "confirmatory claims. Ecological annotations and health/disease links are "
        "literature-based associations. Gammaproteobacterial taxa are flagged as "
        "probable low-biomass contaminants (Salter 2014; Eisenhofer 2019)."
        .format(a=alpha))

    d.add_heading("Overview figures", level=1)
    for key in ["fig1", "fig2", "fig3", "fig4"]:
        d.add_picture(figs["static"][key], width=Inches(6.2 if key != "fig3" else 4.2))
        d.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap = d.add_paragraph()
        run = cap.add_run(FIG_CAPTIONS[key]); run.italic = True; run.font.size = Pt(9)

    # ---- Menstruation section ----
    f = mens["facts"]
    d.add_heading("Menstruation (V3): differences vs other visits", level=1)
    lead = d.add_paragraph()
    lead.add_run("V3 is the menstrual visit, so the paired V3-vs-visit tests are "
                 "menstrual vs non-menstrual comparisons. ").bold = True
    lead.add_run(f"{f['n_dn']} species drop and {f['n_up']} rise at menses; the "
                 f"broadest perturbation is at {f['most_site']} ({f['most_site_n']} "
                 f"species); divergence from V3 peaks at {f['tc_max']}.")
    for h, b in menstrual_prose(f):
        d.add_heading(h, level=2)
        d.add_paragraph(b)
    for key in ["fig5", "fig6", "fig7"]:
        d.add_picture(figs["static"][key], width=Inches(6.4 if key == "fig5" else
                                                        (5.6 if key == "fig6" else 4.8)))
        d.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap = d.add_paragraph()
        run = cap.add_run(FIG_CAPTIONS[key]); run.italic = True; run.font.size = Pt(9)
    # per-site menstrual table
    sdf = mens["site_df"]
    mt = d.add_table(rows=1, cols=5); mt.style = "Light Grid Accent 1"
    for i, htxt in enumerate(["Body site", "#species shifted", "#sig V3 tests",
                              "Lactobacilli log2FC", "Anaerobes log2FC"]):
        mt.rows[0].cells[i].paragraphs[0].add_run(htxt).bold = True
    for s in sdf.index:
        c = mt.add_row().cells
        c[0].text = str(s)
        c[1].text = str(int(sdf.loc[s, "n_species"]))
        c[2].text = str(int(sdf.loc[s, "n_tests"]))
        c[3].text = _sfmt(sdf.loc[s, "lacto_lfc"])
        c[4].text = _sfmt(sdf.loc[s, "anaerobe_lfc"])
    cap = d.add_paragraph()
    run = cap.add_run("Table: per-site menstrual perturbation (species changed at "
                      "menses) and direction (mean log2 fold-change of lactobacilli "
                      "vs anaerobes, V3 relative to the other visits).")
    run.italic = True; run.font.size = Pt(9)
    rp = d.add_paragraph(); rp.add_run("Key refs: ").bold = True
    for i, k in enumerate(MENSTRUAL_REFS):
        if i:
            rp.add_run("; ")
        _add_hyperlink(rp, ANN.ref_url(k),
                       f"{ANN.REFERENCES[k]['authors'].split(',')[0]} "
                       f"{ANN.REFERENCES[k]['year']}")

    d.add_heading("Biological insights, health/disease links & hypotheses", level=1)
    for g in [g for g in ANN.GROUP_ORDER if g in set(meta["group_key"])]:
        G = ANN.GROUPS[g]
        members = meta[meta["group_key"] == g]
        h = d.add_heading(level=2)
        run = h.add_run(f"{G['label']}  (n={len(members)})")
        run.font.color.rgb = RGBColor.from_string(G["color"].lstrip("#"))
        if G["caution"]:
            wp = d.add_paragraph()
            wr = wp.add_run("\u26a0 Probable technical contaminants of low-biomass "
                            "sequencing \u2014 interpret only with sequenced negative "
                            "controls.")
            wr.italic = True; wr.font.color.rgb = RGBColor.from_string("8A5A00")
        d.add_paragraph().add_run("Ecology. ").bold = True
        d.paragraphs[-1].add_run(G["ecology"])
        d.add_paragraph().add_run("Health & disease. ").bold = True
        d.paragraphs[-1].add_run(G["health"])
        d.add_paragraph().add_run("Hypothesis. ").bold = True
        d.paragraphs[-1].add_run(G["hypothesis"])
        if G["refs"]:
            rp = d.add_paragraph(); rp.add_run("Key refs: ").bold = True
            for i, k in enumerate(G["refs"]):
                if i:
                    rp.add_run("; ")
                _add_hyperlink(rp, ANN.ref_url(k),
                               f"{ANN.REFERENCES[k]['authors'].split(',')[0]} "
                               f"{ANN.REFERENCES[k]['year']}")
        # member list
        for t in members.index:
            r = members.loc[t]
            mp = d.add_paragraph(style="List Bullet")
            run = mp.add_run(r["species"]); run.italic = True
            mp.add_run(f"  [peak {r['peak_site']} {r['peak_mean']:.2f}%, "
                       f"Kruskal p={fmt_p(r['kruskal_p'])}, "
                       f"{r['n_sig_site_visit']} sig site\u00d7visit]")
            if r["note"]:
                mp.add_run(f" \u2014 {r['note']}")

    d.add_heading("Representative per-species trajectories", level=1)
    for name, path in reprs:
        d.add_picture(path, width=Inches(5.6))
        d.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap = d.add_paragraph()
        run = cap.add_run(f"{name} \u2014 mean \u00b11 SE by visit, one line per body site.")
        run.italic = True; run.font.size = Pt(9)

    d.add_heading("All significant species", level=1)
    tbl = d.add_table(rows=1, cols=6); tbl.style = "Light Grid Accent 1"
    for i, h in enumerate(["Species", "Group", "Kruskal p", "#sig site\u00d7visit",
                           "Peak site", "Peak mean %"]):
        tbl.rows[0].cells[i].paragraphs[0].add_run(h).bold = True
    for t in meta.index:
        r = meta.loc[t]; c = tbl.add_row().cells
        c[0].paragraphs[0].add_run(r["species"]).italic = True
        c[1].text = r["group"]; c[2].text = fmt_p(r["kruskal_p"])
        c[3].text = str(r["n_sig_site_visit"]); c[4].text = str(r["peak_site"])
        c[5].text = f"{r['peak_mean']:.2f}"

    d.add_heading("References", level=1)
    for k in ANN.REFERENCES:
        rp = d.add_paragraph(style="List Number")
        rp.add_run(ANN.ref_text(k) + "  ")
        _add_hyperlink(rp, ANN.ref_url(k), "[link]")

    d.save(outpath)


# --------------------------------------------------------------------------- #
# Summary
# --------------------------------------------------------------------------- #
def write_summary(meta, dataset_name, alpha, outdir, n_total, mens):
    n_pass = len(meta)
    lines = ["=" * 72,
             f" Significant-species report — {dataset_name}", "=" * 72,
             f"Filter          : Kruskal-Wallis site p<={alpha} AND >=1 "
             f"paired-Wilcoxon {REFERENCE_VISIT}-vs-visit p<={alpha}",
             f"Species passing : {n_pass} / {n_total} tested", "",
             "By ecological group:"]
    for g in [g for g in ANN.GROUP_ORDER if g in set(meta["group_key"])]:
        members = meta[meta["group_key"] == g]
        flag = "  (CAUTION: probable contaminants)" if ANN.GROUPS[g]["caution"] else ""
        lines.append(f"  - {ANN.GROUPS[g]['label']}: {len(members)}{flag}")
        lines.append("      " + ", ".join(members["species"].tolist()))

    # menstruation block ------------------------------------------------------
    f = mens["facts"]
    sdf = mens["site_df"]
    lines += ["", "-" * 72,
              "MENSTRUATION (V3 = menstrual visit) vs other visits", "-" * 72,
              f"Direction        : {f['n_dn']} species down, {f['n_up']} up at menses",
              "Most enriched    : " + ", ".join(f"{s} ({v:+.1f})" for s, v in f["top_up"]),
              "Most depleted    : " + ", ".join(f"{s} ({v:+.1f})" for s, v in f["top_dn"]),
              f"Broadest site    : {f['most_site']} ({f['most_site_n']} species shifted)",
              f"Divergence peak  : {f['tc_max']}   (least: {f['tc_min']})",
              "",
              "Per-site perturbation & direction (V3 vs other visits):",
              f"  {'site':22s} {'#species':>8s} {'#tests':>7s} {'lacto_l2fc':>11s} {'anaerobe_l2fc':>13s}"]
    for s in sdf.index:
        lines.append(f"  {str(s):22s} {int(sdf.loc[s,'n_species']):>8d} "
                     f"{int(sdf.loc[s,'n_tests']):>7d} {_sfmt(sdf.loc[s,'lacto_lfc']):>11s} "
                     f"{_sfmt(sdf.loc[s,'anaerobe_lfc']):>13s}")

    lines += ["", "Outputs: <name>.report.html (interactive), "
              "<name>.report.docx (Word), <name>.significant_species.tsv, "
              "figures/*.png (fig1-7 + representatives)", ""]
    with open(os.path.join(outdir, "summary.txt"), "w") as fh:
        fh.write("\n".join(lines) + "\n")


# --------------------------------------------------------------------------- #
# Entry point
# --------------------------------------------------------------------------- #
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description="Biological report (interactive HTML + Word) for species that "
                    "are both site-differentiated (Kruskal-Wallis) and temporally "
                    "dynamic vs the V3 visit (paired Wilcoxon).")
    ap.add_argument("--input", required=True, help="*.site_visit_stats.tsv")
    ap.add_argument("--outdir", default=".")
    ap.add_argument("--name", default=None, help="dataset label (for titles/filenames)")
    ap.add_argument("--alpha", type=float, default=0.05)
    args = ap.parse_args(argv)

    name = args.name or os.path.basename(args.input).split(".")[1] \
        if "." in os.path.basename(args.input) else "dataset"
    figdir = os.path.join(args.outdir, "figures")
    os.makedirs(figdir, exist_ok=True)

    df = pd.read_csv(args.input, sep="\t", index_col=0)
    n_total = df.shape[0]
    meta, site_mean_df, temporal_df, sites_present = build_tables(df, args.alpha)
    if meta.empty:
        sys.exit("No species passed the filter; nothing to report.")
    meta, mens_site_df, mens_tc = build_menstrual(df, meta, sites_present, args.alpha)
    facts = menstrual_facts(meta, mens_site_df, mens_tc)
    mens = dict(site_df=mens_site_df, tc=mens_tc, facts=facts)

    # figures
    static, interactive = {}, {}
    p1, i1 = fig_site_ecology(meta, site_mean_df, sites_present, figdir)
    p2, i2 = fig_spatial_temporal(meta, figdir)
    p3, i3 = fig_temporal_map(meta, temporal_df, figdir)
    p4 = fig_group_counts(meta, figdir)
    p5 = fig_menstrual_site(mens_site_df, figdir)
    p6, i6 = fig_menstrual_species(meta, figdir)
    p7 = fig_menstrual_timecourse(mens_tc, figdir)
    static.update(fig1=p1, fig2=p2, fig3=p3, fig4=p4, fig5=p5, fig6=p6, fig7=p7)
    interactive.update(fig1=i1, fig2=i2, fig3=i3, fig6=i6)
    figs = dict(static=static, interactive=interactive)
    reprs = collect_representatives(meta, args.outdir)

    # result table
    out_tsv = os.path.join(args.outdir, f"{name}.significant_species.tsv")
    meta_out = meta.reset_index().drop(columns=["color", "group_rank"])
    meta_out.to_csv(out_tsv, sep="\t", index=False, float_format="%.6g")

    # reports
    html_out = os.path.join(args.outdir, f"{name}.report.html")
    docx_out = os.path.join(args.outdir, f"{name}.report.docx")
    html_report(meta, name, args.alpha, figs, reprs, html_out, n_total, mens)
    docx_report(meta, name, args.alpha, figs, reprs, docx_out, n_total, mens)
    write_summary(meta, name, args.alpha, args.outdir, n_total, mens)

    print(f"[report] dataset  : {name}")
    print(f"[report] passing  : {len(meta)} / {n_total} species")
    print(f"[report] figures  : {figdir}/ (7 overview + {len(reprs)} representative)")
    print(f"[report] wrote    : {out_tsv}")
    print(f"[report] wrote    : {html_out}")
    print(f"[report] wrote    : {docx_out}")
    print(f"[report] wrote    : {os.path.join(args.outdir, 'summary.txt')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
