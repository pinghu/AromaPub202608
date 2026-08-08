#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
summarize_correlations.py
=========================

Summarise the cross-body-site correlation results and build publication-grade
deliverables from the three ``*.cross_site_corr.tsv`` files produced by
``correlation_cross_site.py``.

For every result file this script:

  1. Counts, **for each of the 28 body-site pairs**, how many measurements
     showed a significant correlation, in FOUR ways:
        * total    — every reported measurement
        * genus    — measurement name contains ``g__``
        * species  — measurement name contains ``s__``
        * pathway  — measurement name contains ``path__``
     (Species names nest inside a genus, so they also carry ``g__``; the
     "genus" count is therefore inclusive of species. For composition plots we
     additionally use the mutually-exclusive buckets Species / Genus-only /
     Pathway, which sum to the total.)

  2. Writes tidy count tables (TSV).

  3. Draws publication-grade figures (PNG, 300 dpi):
        * a 4-panel per-pair heat-map (total / genus / species / pathway)
        * a ranked horizontal bar chart of the total per pair
        * a stacked composition bar chart (Species / Genus-only / Pathway)
     plus one cross-dataset comparison figure.

  4. Builds an interactive HTML report (Plotly) and a detailed Word report
     (python-docx) with background, methods, insights and linked references.

Run:  python3 summarize_correlations.py
"""

import os
import re
import shutil

import numpy as np
import pandas as pd

import matplotlib
matplotlib.use("Agg")                      # headless / no display needed
import matplotlib.pyplot as plt
from matplotlib.colors import Normalize
import seaborn as sns

import plotly.graph_objects as go
import plotly.io as pio
from plotly.offline import get_plotlyjs

import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.opc.constants import RELATIONSHIP_TYPE
from docx.oxml.shared import OxmlElement, qn


# ===========================================================================
#  CONFIGURATION
# ===========================================================================

# Where this script lives -> the report package root is its parent folder.
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)                       # correlation_report/
DIR_RESULTS = os.path.join(ROOT, "results")
DIR_FIGURES = os.path.join(ROOT, "figures")
DIR_REPORTS = os.path.join(ROOT, "reports")
DIR_SUMMARY = os.path.join(ROOT, "summary")

# The three result files (already copied into results/) and their descriptions.
DATASETS = [
    {"tsv": "combined.22.cross_site_corr.tsv",
     "label": "Full cohort",
     "note": "All 22 subjects retained."},
    {"tsv": "combined.21no1004.cross_site_corr.tsv",
     "label": "Subject 1004 excluded",
     "note": "21 subjects (1004 removed)."},
    {"tsv": "combined.19no1004_1001_1012.cross_site_corr.tsv",
     "label": "Subjects 1001/1004/1012 excluded",
     "note": "19 subjects (1001, 1004, 1012 removed)."},
]

# Anatomical order (internal -> external) for a story-telling heat-map layout.
SITE_ORDER = ["Vaginal", "Introitus", "OutLabiaMinora", "OutLabiaMajora",
              "Perineum", "Perianal", "MonsPubis", "BikiniLegCrease"]

# Pretty display names used on axes, tables and in prose.
DISPLAY = {
    "Vaginal": "Vaginal", "Introitus": "Introitus",
    "OutLabiaMinora": "Outer Labia Minora", "OutLabiaMajora": "Outer Labia Majora",
    "Perineum": "Perineum", "Perianal": "Perianal",
    "MonsPubis": "Mons Pubis", "BikiniLegCrease": "Bikini/Leg Crease",
}

# Colours used consistently across all figures.
CMAP = sns.color_palette("rocket_r", as_cmap=True)          # sequential heat-map
COMP_COLORS = {"Species": "#2A6F97",                        # exclusive buckets
               "Genus-only": "#89C2D9",
               "Pathway": "#E5A100"}

ALPHA = 0.05   # significance threshold that was applied when generating results

# --- Narrative text shared by the HTML and Word reports --------------------
BACKGROUND = (
    "The female uro-genital tract is a spatially structured ecosystem. In this "
    "study the vulvovaginal microbiome of a cohort of reproductive-age women "
    "was sampled at eight anatomically distinct body sites \u2014 the vagina and "
    "introitus, the outer labia minora and majora, the perineum, the perianal "
    "region, the mons pubis and the bikini/leg crease \u2014 across repeated study "
    "visits (V2\u2013V8). Each sample was profiled for microbial composition and "
    "function, yielding measurements at genus level (g__) and species level "
    "(s__), as well as inferred metabolic pathways (path__). Understanding how "
    "strongly a measurement co-varies between two body sites reveals the "
    "spatial connectivity of this microbial landscape \u2014 which niches share a "
    "community and which are comparatively independent."
)

METHODS = (
    "Starting from the wide feature\u00d7sample matrices, samples from two body "
    "sites were paired only when they originated from the SAME subject and the "
    "SAME visit, guaranteeing a like-for-like comparison. For every measurement "
    "and every one of the C(8,2)=28 unordered site pairs, both the Spearman "
    "rank correlation (rho_s) and the Pearson linear correlation (rho_p) were "
    "computed across the matched pairs. A measurement/site-pair was reported "
    "only when the two coefficients agreed in direction (both positive or both "
    "negative) AND both p-values were \u2264 0.05; measurements that were constant "
    "(e.g. all-zero) at either site were skipped. This dual-method, "
    "direction-consistent criterion is a deliberately conservative safeguard "
    "against method-specific artefacts. Reported hits were then tallied per "
    "site pair overall and by lineage marker (genus g__, species s__, pathway "
    "path__). Because tens of thousands of tests are performed, p-values are "
    "nominal (uncorrected); the requirement that two independent correlation "
    "methods agree substantially reduces the false-positive rate, but readers "
    "applying a strict family-wise or FDR correction should treat marginal "
    "hits with caution."
)

# Numbered references (real, with resolvable links).
REFERENCES = [
    ("Ravel J, Gajer P, Abdo Z, et al. Vaginal microbiome of reproductive-age "
     "women. PNAS. 2011;108(Suppl 1):4680\u20134687.",
     "https://doi.org/10.1073/pnas.1002611107"),
    ("Gajer P, Brotman RM, Bai G, et al. Temporal dynamics of the human vaginal "
     "microbiota. Sci Transl Med. 2012;4(132):132ra52.",
     "https://doi.org/10.1126/scitranslmed.3003605"),
    ("Human Microbiome Project Consortium. Structure, function and diversity of "
     "the healthy human microbiome. Nature. 2012;486:207\u2013214.",
     "https://doi.org/10.1038/nature11234"),
    ("Beghini F, McIver LJ, Blanco-M\u00edguez A, et al. Integrating taxonomic, "
     "functional, and strain-level profiling with bioBakery 3. eLife. "
     "2021;10:e65088.",
     "https://doi.org/10.7554/eLife.65088"),
    ("Caspi R, Billington R, Keseler IM, et al. The MetaCyc database of "
     "metabolic pathways and enzymes \u2014 a 2019 update. Nucleic Acids Res. "
     "2020;48(D1):D445\u2013D453.",
     "https://doi.org/10.1093/nar/gkz862"),
    ("Spearman C. The proof and measurement of association between two things. "
     "Am J Psychol. 1904;15(1):72\u2013101.",
     "https://doi.org/10.2307/1412159"),
    ("Benjamini Y, Hochberg Y. Controlling the false discovery rate. J R Stat "
     "Soc B. 1995;57(1):289\u2013300.",
     "https://doi.org/10.1111/j.2517-6161.1995.tb02031.x"),
    ("Virtanen P, Gommers R, Oliphant TE, et al. SciPy 1.0: fundamental "
     "algorithms for scientific computing in Python. Nat Methods. "
     "2020;17:261\u2013272.",
     "https://doi.org/10.1038/s41592-019-0686-2"),
]


# ===========================================================================
#  1. COUNTING
# ===========================================================================

def summarise_dataset(tsv_path):
    """
    Load one result TSV and return per-pair counts plus dataset-level totals.

    Returns
    -------
    pairs : DataFrame  one row per site pair with the count columns.
    info  : dict       dataset-level totals and simple derived insights.
    """
    df = pd.read_csv(tsv_path, sep="\t")

    # Flag each reported measurement by the marker(s) in its name.
    name = df["measurement"]
    df["is_genus"] = name.str.contains("g__", regex=False)
    df["is_species"] = name.str.contains("s__", regex=False)
    df["is_pathway"] = name.str.contains("path__", regex=False)
    df["genus_only"] = df["is_genus"] & ~df["is_species"]

    # Count per unordered site pair.
    grp = df.groupby(["site1", "site2"], sort=False)
    pairs = grp.agg(
        total=("measurement", "size"),
        genus=("is_genus", "sum"),
        species=("is_species", "sum"),
        pathway=("is_pathway", "sum"),
        genus_only=("genus_only", "sum"),
        positive=("spearman_rho", lambda s: int((s > 0).sum())),
        negative=("spearman_rho", lambda s: int((s < 0).sum())),
        matched_samples=("matched_samples", "first"),
    ).reset_index()

    # Readable pair label, e.g. "Vaginal \u2194 Introitus".
    pairs["pair"] = [f"{DISPLAY[a]} \u2194 {DISPLAY[b]}"
                     for a, b in zip(pairs["site1"], pairs["site2"])]

    # Dataset-level totals (summed over the 28 pairs = significant hit instances).
    info = {
        "n_matched": int(pairs["matched_samples"].iloc[0]),
        "n_subjects": int(pairs["matched_samples"].iloc[0] // 7),  # 7 visits
        "n_pairs": len(pairs),
        "total": int(pairs["total"].sum()),
        "genus": int(pairs["genus"].sum()),
        "species": int(pairs["species"].sum()),
        "pathway": int(pairs["pathway"].sum()),
        "genus_only": int(pairs["genus_only"].sum()),
        "positive": int(pairs["positive"].sum()),
        "negative": int(pairs["negative"].sum()),
    }
    info["pct_positive"] = 100.0 * info["positive"] / max(info["total"], 1)

    top = pairs.sort_values("total", ascending=False).head(3)
    low = pairs.sort_values("total", ascending=True).head(1)
    info["top_pairs"] = list(zip(top["pair"], top["total"]))
    info["low_pair"] = (low["pair"].iloc[0], int(low["total"].iloc[0]))
    return pairs, info


def to_matrix(pairs, column):
    """Turn a per-pair count column into a symmetric 8x8 DataFrame (diag=NaN)."""
    n = len(SITE_ORDER)
    m = np.full((n, n), np.nan)
    idx = {s: i for i, s in enumerate(SITE_ORDER)}
    for _, r in pairs.iterrows():
        i, j = idx[r["site1"]], idx[r["site2"]]
        m[i, j] = m[j, i] = r[column]
    labels = [DISPLAY[s] for s in SITE_ORDER]
    return pd.DataFrame(m, index=labels, columns=labels)


# ===========================================================================
#  2. FIGURES (matplotlib / seaborn, publication grade)
# ===========================================================================

def _draw_heatmap(ax, matrix, title, cmap=CMAP):
    """Contrast-aware annotated heat-map on a given axis (diagonal blanked)."""
    data = matrix.to_numpy(dtype=float)
    vmax = np.nanmax(data) if np.isfinite(np.nanmax(data)) else 1
    norm = Normalize(vmin=0, vmax=vmax)
    im = ax.imshow(data, cmap=cmap, norm=norm)

    labels = list(matrix.columns)
    ax.set_xticks(range(len(labels)))
    ax.set_yticks(range(len(labels)))
    ax.set_xticklabels(labels, rotation=45, ha="right", fontsize=10)
    ax.set_yticklabels(labels, fontsize=10)
    ax.set_title(title, fontsize=14, fontweight="bold", pad=10)

    # Annotate each cell; pick black/white text for readability.
    for i in range(data.shape[0]):
        for j in range(data.shape[1]):
            if np.isnan(data[i, j]):
                continue
            shade = norm(data[i, j])
            colour = "white" if shade > 0.55 else "black"
            ax.text(j, i, f"{int(data[i, j])}", ha="center", va="center",
                    color=colour, fontsize=9)
    ax.set_xticks(np.arange(-.5, len(labels), 1), minor=True)
    ax.set_yticks(np.arange(-.5, len(labels), 1), minor=True)
    ax.grid(which="minor", color="white", linewidth=1.5)
    ax.tick_params(which="minor", length=0)
    cbar = ax.figure.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    cbar.set_label("significant measurements", fontsize=9)
    return im


def figure_heatmaps(pairs, info, ds, out_png):
    """4-panel heat-map: total / genus / species / pathway."""
    panels = [("Total", "total"), ("Genus (g__)", "genus"),
              ("Species (s__)", "species"), ("Pathway (path__)", "pathway")]
    fig, axes = plt.subplots(2, 2, figsize=(15, 13))
    for ax, (title, col) in zip(axes.ravel(), panels):
        _draw_heatmap(ax, to_matrix(pairs, col), title)
    fig.suptitle(
        f"Significant cross-site correlations \u2014 {ds['label']}\n"
        f"(n = {info['n_matched']} matched samples per pair; both p \u2264 {ALPHA})",
        fontsize=16, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(out_png, dpi=300, bbox_inches="tight")
    plt.close(fig)


def figure_total_bar(pairs, info, ds, out_png):
    """Ranked horizontal bar chart of total significant hits per site pair."""
    d = pairs.sort_values("total", ascending=True)
    colours = CMAP(Normalize(d["total"].min(), d["total"].max())(d["total"]))
    fig, ax = plt.subplots(figsize=(11, 9))
    bars = ax.barh(d["pair"], d["total"], color=colours, edgecolor="white")
    ax.bar_label(bars, padding=3, fontsize=9)
    ax.set_xlabel("Number of significant measurements", fontsize=12)
    ax.set_title(f"Significant correlations per body-site pair \u2014 {ds['label']}",
                 fontsize=14, fontweight="bold")
    ax.margins(x=0.12)
    sns.despine(ax=ax)
    fig.tight_layout()
    fig.savefig(out_png, dpi=300, bbox_inches="tight")
    plt.close(fig)


def figure_composition(pairs, ds, out_png):
    """Stacked bar of the exclusive buckets (Species / Genus-only / Pathway)."""
    d = pairs.sort_values("total", ascending=True)
    fig, ax = plt.subplots(figsize=(12, 9))
    left = np.zeros(len(d))
    for name, col in [("Species", "species"), ("Genus-only", "genus_only"),
                      ("Pathway", "pathway")]:
        ax.barh(d["pair"], d[col], left=left, label=name,
                color=COMP_COLORS[name], edgecolor="white")
        left = left + d[col].to_numpy()
    ax.set_xlabel("Number of significant measurements", fontsize=12)
    ax.set_title(f"Composition of significant hits per pair \u2014 {ds['label']}",
                 fontsize=14, fontweight="bold")
    ax.legend(title="Feature type", frameon=False, fontsize=10)
    sns.despine(ax=ax)
    fig.tight_layout()
    fig.savefig(out_png, dpi=300, bbox_inches="tight")
    plt.close(fig)


def figure_cross_dataset(all_pairs, out_png):
    """Side-by-side total heat-maps for the three datasets (shared scale)."""
    mats = [(d["ds"]["label"], to_matrix(d["pairs"], "total")) for d in all_pairs]
    vmax = max(np.nanmax(m.to_numpy()) for _, m in mats)
    fig, axes = plt.subplots(1, len(mats), figsize=(7.6 * len(mats), 7))
    axes = np.atleast_1d(axes)
    for k, (ax, (label, m)) in enumerate(zip(axes, mats)):
        norm = Normalize(0, vmax)
        im = ax.imshow(m.to_numpy(), cmap=CMAP, norm=norm)
        labels = list(m.columns)
        ax.set_xticks(range(len(labels))); ax.set_yticks(range(len(labels)))
        ax.set_xticklabels(labels, rotation=45, ha="right", fontsize=9)
        # Only the leftmost panel keeps y-labels (avoids overlap between panels).
        ax.set_yticklabels(labels if k == 0 else [], fontsize=9)
        ax.set_title(label, fontsize=13, fontweight="bold")
        for i in range(len(labels)):
            for j in range(len(labels)):
                v = m.to_numpy()[i, j]
                if np.isnan(v):
                    continue
                colour = "white" if norm(v) > 0.55 else "black"
                ax.text(j, i, f"{int(v)}", ha="center", va="center",
                        color=colour, fontsize=8)
    fig.suptitle("Total significant cross-site correlations across datasets",
                 fontsize=16, fontweight="bold")
    # Explicit margins + a dedicated colorbar axis avoid any overlap/clipping.
    fig.subplots_adjust(left=0.06, right=0.9, top=0.88, bottom=0.2, wspace=0.08)
    cax = fig.add_axes([0.915, 0.2, 0.012, 0.68])
    fig.colorbar(im, cax=cax, label="significant measurements (total)")
    fig.savefig(out_png, dpi=300)
    plt.close(fig)


# ===========================================================================
#  3. INTERACTIVE HTML REPORT (Plotly)
# ===========================================================================

def _plotly_heatmap_with_dropdown(pairs):
    """Heat-map figure whose metric can be switched via a dropdown menu."""
    metrics = [("Total", "total"), ("Genus (g__)", "genus"),
               ("Species (s__)", "species"), ("Pathway (path__)", "pathway")]
    labels = [DISPLAY[s] for s in SITE_ORDER]
    fig = go.Figure()
    for k, (title, col) in enumerate(metrics):
        m = to_matrix(pairs, col)
        fig.add_trace(go.Heatmap(
            z=m.to_numpy(), x=labels, y=labels, colorscale="Tealrose",
            visible=(k == 0), zmin=0, hoverongaps=False,
            colorbar=dict(title="hits"),
            hovertemplate="%{y} \u2194 %{x}<br>%{z} significant<extra></extra>"))
    buttons = []
    for k, (title, _) in enumerate(metrics):
        vis = [i == k for i in range(len(metrics))]
        buttons.append(dict(label=title, method="update",
                            args=[{"visible": vis},
                                  {"title": f"Significant measurements per "
                                            f"site pair \u2014 {title}"}]))
    fig.update_layout(
        updatemenus=[dict(buttons=buttons, x=1.02, xanchor="left", y=1.0)],
        title="Significant measurements per site pair \u2014 Total",
        yaxis=dict(autorange="reversed"), width=760, height=640,
        template="plotly_white")
    return fig


def _plotly_total_bar(pairs):
    d = pairs.sort_values("total", ascending=True)
    fig = go.Figure(go.Bar(
        x=d["total"], y=d["pair"], orientation="h",
        marker=dict(color=d["total"], colorscale="Tealrose",
                    colorbar=dict(title="hits")),
        hovertemplate="%{y}<br>%{x} significant<extra></extra>"))
    fig.update_layout(title="Total significant correlations per body-site pair",
                      xaxis_title="significant measurements",
                      template="plotly_white", height=640, width=820,
                      margin=dict(l=220))
    return fig


def build_html(ds, pairs, info, fig_dir_rel, out_html, plotly_ready=False):
    """Assemble a self-contained interactive HTML report for one dataset."""
    heat = _plotly_heatmap_with_dropdown(pairs)
    bar = _plotly_total_bar(pairs)
    heat_div = pio.to_html(heat, full_html=False, include_plotlyjs=False)
    bar_div = pio.to_html(bar, full_html=False, include_plotlyjs=False)

    # Per-pair count table (readable pair labels).
    table = pairs[["pair", "total", "genus", "species", "pathway",
                   "positive", "negative"]].sort_values("total", ascending=False)
    table = table.rename(columns={"pair": "Site pair", "total": "Total",
                                  "genus": "Genus (g__)", "species": "Species (s__)",
                                  "pathway": "Pathway (path__)",
                                  "positive": "Positive", "negative": "Negative"})
    table_html = table.to_html(index=False, classes="tbl", border=0)

    refs = "".join(
        f'<li>{txt} <a href="{url}" target="_blank">{url}</a></li>'
        for txt, url in REFERENCES)
    insights = "".join(f"<li>{x}</li>" for x in insight_bullets(info))

    html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>Cross-site correlation report \u2014 {ds['label']}</title>
<script src="plotly.min.js"></script>
<style>
 body {{ font-family: 'Segoe UI', Arial, sans-serif; margin: 0; color: #1b262c;
        background: #f7f9fb; }}
 header {{ background: linear-gradient(120deg,#2A6F97,#014f86); color: white;
          padding: 28px 40px; }}
 header h1 {{ margin: 0 0 6px; font-size: 26px; }}
 header p {{ margin: 0; opacity: .9; }}
 main {{ max-width: 1050px; margin: 0 auto; padding: 24px 32px 60px; }}
 section {{ background: white; border-radius: 10px; padding: 22px 28px;
           margin: 20px 0; box-shadow: 0 1px 4px rgba(0,0,0,.08); }}
 h2 {{ color: #014f86; border-bottom: 2px solid #e0e6eb; padding-bottom: 6px; }}
 .cards {{ display: flex; flex-wrap: wrap; gap: 14px; }}
 .card {{ flex: 1 1 150px; background: #eef4f8; border-radius: 8px;
         padding: 14px 16px; text-align: center; }}
 .card .n {{ font-size: 26px; font-weight: 700; color: #014f86; }}
 .card .l {{ font-size: 13px; color: #52616b; }}
 table.tbl {{ border-collapse: collapse; width: 100%; font-size: 14px; }}
 table.tbl th {{ background: #2A6F97; color: white; padding: 8px 10px;
                text-align: right; }}
 table.tbl th:first-child, table.tbl td:first-child {{ text-align: left; }}
 table.tbl td {{ padding: 6px 10px; border-bottom: 1px solid #e6ecf0;
                text-align: right; }}
 table.tbl tr:nth-child(even) {{ background: #f4f8fb; }}
 ul {{ line-height: 1.6; }} a {{ color: #2A6F97; }}
</style></head>
<body>
<header>
  <h1>Cross-body-site correlation \u2014 {ds['label']}</h1>
  <p>{ds['note']} &nbsp;|&nbsp; {info['n_matched']} matched samples per pair
     ({info['n_subjects']} subjects \u00d7 7 visits) &nbsp;|&nbsp;
     both Spearman &amp; Pearson p \u2264 {ALPHA}, same direction</p>
</header>
<main>
  <section>
    <h2>At a glance</h2>
    <div class="cards">
      <div class="card"><div class="n">{info['total']:,}</div>
           <div class="l">total significant hits</div></div>
      <div class="card"><div class="n">{info['genus']:,}</div>
           <div class="l">with g__ (genus)</div></div>
      <div class="card"><div class="n">{info['species']:,}</div>
           <div class="l">with s__ (species)</div></div>
      <div class="card"><div class="n">{info['pathway']:,}</div>
           <div class="l">with path__ (pathway)</div></div>
      <div class="card"><div class="n">{info['pct_positive']:.1f}%</div>
           <div class="l">positive correlations</div></div>
    </div>
  </section>
  <section><h2>Background</h2><p>{BACKGROUND}</p></section>
  <section><h2>Methods</h2><p>{METHODS}</p></section>
  <section><h2>Per-pair heat-map (interactive)</h2>
    <p>Use the dropdown to switch between total, genus, species and pathway
       counts. Hover any cell for the exact number.</p>{heat_div}</section>
  <section><h2>Ranked by site pair (interactive)</h2>{bar_div}</section>
  <section><h2>Key insights</h2><ul>{insights}</ul></section>
  <section><h2>Full per-pair counts</h2>{table_html}</section>
  <section><h2>References</h2><ol>{refs}</ol></section>
</main>
</body></html>"""
    with open(out_html, "w", encoding="utf-8") as fh:
        fh.write(html)


# ===========================================================================
#  4. WORD REPORT (python-docx)
# ===========================================================================

def _add_hyperlink(paragraph, url, text):
    """Insert a clickable hyperlink into a python-docx paragraph."""
    part = paragraph.part
    r_id = part.relate_to(url, RELATIONSHIP_TYPE.HYPERLINK, is_external=True)
    link = OxmlElement("w:hyperlink")
    link.set(qn("r:id"), r_id)
    run = OxmlElement("w:r")
    rpr = OxmlElement("w:rPr")
    col = OxmlElement("w:color"); col.set(qn("w:val"), "0563C1"); rpr.append(col)
    und = OxmlElement("w:u"); und.set(qn("w:val"), "single"); rpr.append(und)
    run.append(rpr)
    txt = OxmlElement("w:t"); txt.text = text; run.append(txt)
    link.append(run)
    paragraph._p.append(link)


def insight_bullets(info):
    """Compact, data-driven insight sentences reused by HTML and Word."""
    tops = "; ".join(f"{p} ({n:,})" for p, n in info["top_pairs"])
    return [
        f"Across the 28 body-site pairs, {info['total']:,} measurement/pair "
        f"correlations passed the dual-method, direction-consistent threshold.",
        f"Correlations are overwhelmingly positive ({info['pct_positive']:.1f}% "
        f"of hits; only {info['negative']:,} negative), i.e. shared taxa and "
        f"pathways tend to rise and fall together across sites.",
        f"The most tightly coupled site pairs are: {tops}.",
        f"The least coupled pair is {info['low_pair'][0]} "
        f"({info['low_pair'][1]:,} hits).",
        f"By feature type: {info['species']:,} carry a species marker (s__), "
        f"{info['genus_only']:,} are genus-level only, and {info['pathway']:,} "
        f"are metabolic pathways (path__).",
    ]


def build_docx(ds, pairs, info, fig_paths, out_docx):
    """Detailed Word report with figures, tables, insights and references."""
    doc = docx.Document()
    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(11)

    title = doc.add_heading("Cross-Body-Site Correlation Analysis", level=0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub = doc.add_paragraph()
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = sub.add_run(f"{ds['label']} \u2014 {ds['note']}\n"
                    f"{info['n_matched']} matched samples per pair "
                    f"({info['n_subjects']} subjects \u00d7 7 visits)")
    r.italic = True

    doc.add_heading("Background", level=1)
    doc.add_paragraph(BACKGROUND)
    doc.add_heading("Methods", level=1)
    doc.add_paragraph(METHODS)

    doc.add_heading("Results", level=1)
    doc.add_paragraph(
        f"A total of {info['total']:,} significant measurement/site-pair "
        f"correlations were retained: {info['genus']:,} carrying a genus marker "
        f"(g__), {info['species']:,} a species marker (s__) and "
        f"{info['pathway']:,} metabolic pathways (path__). "
        f"{info['pct_positive']:.1f}% were positive.")

    # Figures.
    for cap, key in [("Figure 1. Significant measurements per site pair "
                      "(total, genus, species, pathway).", "heatmaps"),
                     ("Figure 2. Site pairs ranked by total significant "
                      "correlations.", "bar"),
                     ("Figure 3. Composition of significant hits by feature "
                      "type (Species / Genus-only / Pathway).", "comp")]:
        if os.path.exists(fig_paths[key]):
            doc.add_picture(fig_paths[key], width=Inches(6.3))
            doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
            c = doc.add_paragraph(); c.alignment = WD_ALIGN_PARAGRAPH.CENTER
            cr = c.add_run(cap); cr.italic = True; cr.font.size = Pt(9)

    # Per-pair count table.
    doc.add_heading("Per-pair counts", level=2)
    cols = ["Site pair", "Total", "Genus", "Species", "Pathway", "Pos", "Neg"]
    t = doc.add_table(rows=1, cols=len(cols))
    t.style = "Light Grid Accent 1"
    for c, h in zip(t.rows[0].cells, cols):
        c.paragraphs[0].add_run(h).bold = True
    for _, row in pairs.sort_values("total", ascending=False).iterrows():
        cells = t.add_row().cells
        vals = [row["pair"], row["total"], row["genus"], row["species"],
                row["pathway"], row["positive"], row["negative"]]
        for cell, v in zip(cells, vals):
            cell.text = str(v)

    doc.add_heading("Key insights", level=1)
    for b in insight_bullets(info):
        doc.add_paragraph(b, style="List Bullet")

    doc.add_heading("References", level=1)
    for i, (txt, url) in enumerate(REFERENCES, 1):
        p = doc.add_paragraph(style="List Number")
        p.add_run(txt + " ")
        _add_hyperlink(p, url, url)

    doc.save(out_docx)


# ===========================================================================
#  MAIN
# ===========================================================================

def main():
    for d in (DIR_FIGURES, DIR_REPORTS, DIR_SUMMARY):
        os.makedirs(d, exist_ok=True)

    sns.set_theme(style="white", context="talk")

    # Ship a local copy of plotly.js so the HTML reports work fully offline.
    with open(os.path.join(DIR_REPORTS, "plotly.min.js"), "w",
              encoding="utf-8") as fh:
        fh.write(get_plotlyjs())

    all_pairs = []
    summary_lines = ["Cross-body-site correlation \u2014 report summary",
                     "=" * 60, ""]

    for ds in DATASETS:
        tsv = os.path.join(DIR_RESULTS, ds["tsv"])
        base = ds["tsv"].replace(".cross_site_corr.tsv", "")
        print(f"Summarising {ds['tsv']} ...")

        pairs, info = summarise_dataset(tsv)
        all_pairs.append({"ds": ds, "pairs": pairs, "info": info})

        # Count table (tidy TSV).
        out_counts = os.path.join(DIR_RESULTS, base + ".paircounts.tsv")
        pairs[["site1", "site2", "pair", "matched_samples", "total", "genus",
               "species", "pathway", "genus_only", "positive", "negative"]] \
            .to_csv(out_counts, sep="\t", index=False)

        # Figures.
        fig_paths = {
            "heatmaps": os.path.join(DIR_FIGURES, base + ".fig1_heatmaps.png"),
            "bar": os.path.join(DIR_FIGURES, base + ".fig2_total_by_pair.png"),
            "comp": os.path.join(DIR_FIGURES, base + ".fig3_composition.png"),
        }
        figure_heatmaps(pairs, info, ds, fig_paths["heatmaps"])
        figure_total_bar(pairs, info, ds, fig_paths["bar"])
        figure_composition(pairs, ds, fig_paths["comp"])

        # Reports.
        build_html(ds, pairs, info, DIR_FIGURES,
                   os.path.join(DIR_REPORTS, base + ".report.html"))
        build_docx(ds, pairs, info, fig_paths,
                   os.path.join(DIR_REPORTS, base + ".report.docx"))

        summary_lines += [
            f"{ds['label']}  ({ds['tsv']})",
            f"  matched samples/pair : {info['n_matched']} "
            f"({info['n_subjects']} subjects x 7 visits)",
            f"  total significant    : {info['total']:,}",
            f"  with g__ (genus)     : {info['genus']:,}",
            f"  with s__ (species)   : {info['species']:,}",
            f"  with path__ (pathway): {info['pathway']:,}",
            f"  positive / negative  : {info['positive']:,} / {info['negative']:,}",
            f"  top pairs            : "
            + "; ".join(f"{p} ({n})" for p, n in info["top_pairs"]),
            "",
        ]

    # Cross-dataset comparison figure + landing page.
    figure_cross_dataset(all_pairs,
                         os.path.join(DIR_FIGURES, "all_datasets_total_heatmaps.png"))
    build_index(all_pairs, os.path.join(DIR_REPORTS, "index.html"))

    with open(os.path.join(DIR_SUMMARY, "correlation_report_summary.txt"),
              "w", encoding="utf-8") as fh:
        fh.write("\n".join(summary_lines))

    print("Done. Reports in:", DIR_REPORTS)


def build_index(all_pairs, out_html):
    """Simple landing page linking every dataset report + comparison figure."""
    rows = ""
    for d in all_pairs:
        ds, info = d["ds"], d["info"]
        base = ds["tsv"].replace(".cross_site_corr.tsv", "")
        rows += (f"<tr><td>{ds['label']}</td><td>{info['n_matched']}</td>"
                 f"<td>{info['total']:,}</td><td>{info['genus']:,}</td>"
                 f"<td>{info['species']:,}</td><td>{info['pathway']:,}</td>"
                 f"<td><a href='{base}.report.html'>HTML</a> &middot; "
                 f"<a href='{base}.report.docx'>Word</a></td></tr>")
    html = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<title>Cross-site correlation reports</title>
<style>
 body {{ font-family:'Segoe UI',Arial,sans-serif; background:#f7f9fb;
        color:#1b262c; max-width:960px; margin:0 auto; padding:30px; }}
 h1 {{ color:#014f86; }}
 table {{ border-collapse:collapse; width:100%; background:white;
         box-shadow:0 1px 4px rgba(0,0,0,.08); }}
 th {{ background:#2A6F97; color:white; padding:10px; }}
 td {{ padding:8px 10px; border-bottom:1px solid #e6ecf0; text-align:center; }}
 td:first-child {{ text-align:left; }} a {{ color:#2A6F97; }}
 img {{ width:100%; margin-top:24px; border-radius:8px;
        box-shadow:0 1px 4px rgba(0,0,0,.08); }}
</style></head><body>
<h1>Cross-body-site correlation reports</h1>
<p>Significant Spearman &amp; Pearson correlations (same direction, both
   p&nbsp;&le;&nbsp;{ALPHA}) between the eight vulvovaginal body sites, counted
   per site pair and by feature type.</p>
<table><tr><th>Dataset</th><th>Matched n</th><th>Total</th><th>Genus</th>
   <th>Species</th><th>Pathway</th><th>Reports</th></tr>{rows}</table>
<img src="../figures/all_datasets_total_heatmaps.png" alt="cross-dataset totals">
</body></html>"""
    with open(out_html, "w", encoding="utf-8") as fh:
        fh.write(html)


if __name__ == "__main__":
    main()
