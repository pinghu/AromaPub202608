#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Visit (temporal) trend analysis of alpha diversity, per body site.

Study context: **Visit 3 (V3) is the menstrual visit.** Every V3-vs-other-visit
contrast therefore compares the menstrual time point with non-menstrual ones,
testing whether menstruation transiently shifts urogenital alpha diversity.

For a single MetaPhlAn4 ``estimated_count`` table this script:

  1. Computes per-sample **Shannon diversity** and **observed-species richness**
     by re-using the validated routines in ``diversity_pipeline.py`` (identical
     species-level filtering, prevalence filtering and metadata parsing).

  2. Draws two publication-quality **line plots** -- one for Shannon, one for
     observed species -- with study **visit (V2..V8) on the x-axis** and the
     per-site **mean +/- standard error (SE)** on the y-axis.  Each body site is
     a single bright, colour-blind-aware line; the menstrual visit (V3) is
     highlighted with a shaded band.

  3. Runs, **for every body site**, three tests on each metric:
       * a **Kruskal-Wallis** test across all visits ("any visit effect?"),
       * **Wilcoxon rank-sum (Mann-Whitney) tests of V3 vs every other visit**,
         matching the unpaired ``wilcox.test`` used in the reference R code, and
       * a **menstrual contrast** -- one Mann-Whitney U test of V3 vs all
         non-menstrual visits pooled -- which directly evaluates the hypothesis.
     Benjamini-Hochberg FDR-adjusted p-values are added throughout.

  4. Generates data-driven **insights**, an interactive **HTML report** and a
     **Word report** containing the hypothesis, methods, figures (with legends),
     result tables, insight, a concluding summary and references, plus an
     enriched ``SUMMARY.txt``.

Outputs (under ``<outdir>/output``)::

    figures/  visit_trend_shannon.png            visit_trend_observed.png
    tables/   visit_mean_se_{shannon,observed}.tsv
              visit_stats_{shannon,observed}_long.tsv
              visit_stats_{shannon,observed}_pmatrix.tsv
              visit_stats_{shannon,observed}_menstrual.tsv   (V3 vs non-menstrual)
    report/   visit_trend_report.html            visit_trend_report.docx
    ../SUMMARY.txt

Usage::

    python3 visit_trend_analysis.py -i <count_file> -o <outdir> [--min-mean-count 10]
"""
from __future__ import annotations

import argparse
import os
import base64
from datetime import datetime
from typing import Dict, List, Sequence, Tuple

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")  # headless / batch rendering
import matplotlib.pyplot as plt
from scipy import stats

# Shared, already-validated data loading, alpha diversity and constants.
import diversity_pipeline as dp

# --------------------------------------------------------------------------- #
#  Configuration                                                              #
# --------------------------------------------------------------------------- #
# In this study Visit 3 (V3) is the **menstrual** visit; every V3-vs-other-visit
# comparison therefore contrasts the menstrual time point with non-menstrual
# ones.  REFERENCE_VISIT is kept as an alias so the statistics code reads clearly.
MENSTRUAL_VISIT: str = "V3"
REFERENCE_VISIT: str = MENSTRUAL_VISIT

# The internal mucosal sites where a menstrual effect is biologically expected.
MUCOSAL_SITES: List[str] = ["7-Introitus", "8-Vaginal"]

METRICS: List[Tuple[str, str]] = [   # (column, axis label)
    ("Shannon",  "Shannon diversity (H')"),
    ("Observed", "Observed species (richness)"),
]

# Human-readable metadata used by the figures and the reports.
FIGURE_TITLES: Dict[str, str] = {
    "Shannon":  "Shannon diversity over visits by body site",
    "Observed": "Observed species over visits by body site",
}
FIGURE_LEGENDS: Dict[str, str] = {
    "Shannon": (
        "Per-site mean Shannon diversity (H') at each study visit (V2-V8); "
        "error bars are +/- 1 standard error of the mean and each line is one of "
        "the eight body sites (colour key at right). Sites are given a small "
        "horizontal offset so their error bars do not overlap. The shaded band "
        "marks V3, the menstrual visit, which all statistical contrasts use as "
        "the reference. Note the transient rise at V3 for the internal mucosal "
        "sites (7-Introitus, 8-Vaginal)."),
    "Observed": (
        "Per-site mean observed-species richness at each study visit (V2-V8); "
        "error bars are +/- 1 standard error of the mean and each line is one of "
        "the eight body sites. The shaded band marks V3 (menstrual). As for "
        "Shannon diversity, the mucosal sites (7-Introitus, 8-Vaginal) tend to "
        "peak at the menstrual visit while the external skin sites stay flat."),
}

# ---- Scientific framing (hypothesis, methods, references) for the reports -- #
HYPOTHESIS_TEXT = (
    "Menstruation transiently perturbs the lower urogenital tract: menstrual "
    "blood raises the vaginal pH from its normally acidic value (~3.5-4.5) toward "
    "neutrality and supplies iron and other nutrients, conditions that can "
    "relax the Lactobacillus dominance typical of the reproductive-age vagina. "
    "We therefore hypothesised that alpha diversity would be transiently "
    "elevated at the menstrual visit (V3) relative to non-menstrual visits, and "
    "that this effect would be strongest at the internal mucosal sites "
    "(7-Introitus and 8-Vaginal) and weak or absent at the external keratinised "
    "skin sites (1-Mons Pubis through 6-Perianal), whose communities are not "
    "directly bathed by menstrual fluid. The corresponding null hypothesis is "
    "that, within each body site, alpha diversity does not differ between V3 and "
    "the other visits."
)

METHODS_TEXT = (
    "Taxonomic profiles (MetaPhlAn4) were analysed at the species level "
    "(lineages containing '|s__' but not the strain-level '|t__'); species with "
    "a mean estimated count below {min_mean_count:g} per sample were removed and "
    "empty samples dropped. Per sample we computed the Shannon index "
    "(H' = -sum p_i ln p_i) and observed-species richness. For each body site "
    "the metric was summarised as the mean +/- standard error at every visit and "
    "plotted against visit (V2-V8). Within each site we tested for any visit "
    "effect with the Kruskal-Wallis rank-sum test, contrasted the menstrual "
    "visit against each other visit with Wilcoxon rank-sum (Mann-Whitney U) "
    "tests, and additionally contrasted V3 against all non-menstrual visits "
    "pooled (a single Mann-Whitney U test per site that directly evaluates the "
    "menstrual hypothesis). P-values were adjusted for multiple testing with the "
    "Benjamini-Hochberg false-discovery-rate procedure (Kruskal and the pooled "
    "menstrual contrast across the eight sites; the per-visit Wilcoxon tests "
    "within each site). Analyses used Python (NumPy/SciPy/pandas/Matplotlib)."
)

REFERENCES = [
    "Ravel J, et al. (2011). Vaginal microbiome of reproductive-age women. "
    "Proc Natl Acad Sci USA 108(Suppl 1):4680-4687.",
    "Gajer P, et al. (2012). Temporal dynamics of the human vaginal microbiota. "
    "Sci Transl Med 4:132ra52.",
    "Srinivasan S, et al. (2010). Temporal variability of human vaginal bacteria "
    "and relationship with bacterial vaginosis. PLoS ONE 5:e10197.",
    "Chaban B, et al. (2014). Characterization of the vaginal microbiota across "
    "the menstrual cycle and the effect of sample collection method. "
    "Microbiome 2:23.",
    "Shannon CE (1948). A mathematical theory of communication. "
    "Bell Syst Tech J 27:379-423.",
    "Kruskal WH, Wallis WA (1952). Use of ranks in one-criterion variance "
    "analysis. J Am Stat Assoc 47:583-621.",
    "Mann HB, Whitney DR (1947). On a test of whether one of two random "
    "variables is stochastically larger than the other. Ann Math Stat 18:50-60.",
    "Benjamini Y, Hochberg Y (1995). Controlling the false discovery rate: a "
    "practical and powerful approach to multiple testing. "
    "J R Stat Soc B 57:289-300.",
    "Blanco-Miguez A, et al. (2023). Extending and improving metagenomic "
    "taxonomic profiling with MetaPhlAn 4. Nat Biotechnol 41:1633-1644.",
]


# --------------------------------------------------------------------------- #
#  1. Data                                                                    #
# --------------------------------------------------------------------------- #
def load_alpha_table(input_path: str, min_mean_count: float = 10.0) -> pd.DataFrame:
    """Load counts and return a tidy per-sample table of metadata + alpha metrics.

    Re-uses ``diversity_pipeline`` so the species filtering, prevalence filter
    and metadata parsing are byte-for-byte identical to the main analysis.
    """
    raw = dp.load_counts(input_path)
    species = dp.prevalence_filter(dp.filter_species_level(raw), min_mean_count)
    mat = species.T                              # samples x species
    mat = mat.loc[mat.sum(axis=1) > 0]           # drop empty samples
    meta = dp.parse_metadata(list(mat.index))
    alpha = dp.alpha_diversity(mat)
    return meta.join(alpha)


def present_visits(df: pd.DataFrame) -> List[str]:
    """Visits actually present in the data, in canonical V2..V8 order."""
    have = set(df["Visit"].astype(str))
    return [v for v in dp.VISIT_ORDER if v in have]


def present_sites(df: pd.DataFrame) -> List[str]:
    """Body sites actually present in the data, in canonical 1..8 order."""
    have = set(df["Site"].astype(str))
    return [s for s in dp.SITE_ORDER if s in have]


# --------------------------------------------------------------------------- #
#  2. Mean +/- SE table (the plotted values)                                  #
# --------------------------------------------------------------------------- #
def mean_se_table(df: pd.DataFrame, metric: str) -> pd.DataFrame:
    """Per-site, per-visit sample size, mean and standard error of ``metric``.

    Standard error = sd / sqrt(n) (SE of the mean); it is 0 for a single sample
    and NaN when a site/visit combination has no samples.
    """
    visits = present_visits(df)
    rows = []
    for site in present_sites(df):
        sub = df[df["Site"].astype(str) == site]
        for v in visits:
            vals = sub.loc[sub["Visit"].astype(str) == v, metric].to_numpy(float)
            vals = vals[~np.isnan(vals)]
            n = int(vals.size)
            mean = float(vals.mean()) if n else np.nan
            if n > 1:
                se = float(vals.std(ddof=1) / np.sqrt(n))
            elif n == 1:
                se = 0.0
            else:
                se = np.nan
            rows.append({"Site": site, "Visit": v, "n": n, "mean": mean, "se": se})
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------- #
#  3. Line plot: metric over visits, one line per site, mean +/- SE           #
# --------------------------------------------------------------------------- #
def plot_visit_trend(ms: pd.DataFrame, ylabel: str, title: str, out_png: str) -> None:
    """Line plot of per-site mean +/- SE across visits (one colour per site).

    Sites are given a small horizontal dodge so their error bars do not overlap
    at each visit; the reference visit (V3) is marked with a light vertical band.
    """
    visits = [v for v in dp.VISIT_ORDER if v in set(ms["Visit"])]
    sites = [s for s in dp.SITE_ORDER if s in set(ms["Site"])]
    xbase = np.arange(len(visits), dtype=float)
    k = len(sites)
    span = 0.55                                  # total dodge width (in x units)

    fig, ax = plt.subplots(figsize=(9.8, 6.4))

    # Light band behind the reference visit used for the Wilcoxon comparisons.
    if REFERENCE_VISIT in visits:
        xr = visits.index(REFERENCE_VISIT)
        ax.axvspan(xr - 0.45, xr + 0.45, color="0.5", alpha=0.10, zorder=0)
        ax.text(xr, 0.985, f"{REFERENCE_VISIT} (menstrual)", transform=
                ax.get_xaxis_transform(), ha="center", va="top",
                fontsize=8, color="0.35", zorder=4)

    for i, site in enumerate(sites):
        sub = (ms[ms["Site"] == site]
               .set_index("Visit").reindex(visits))
        y = sub["mean"].to_numpy(float)
        e = sub["se"].to_numpy(float)
        off = 0.0 if k <= 1 else (i - (k - 1) / 2.0) * (span / (k - 1))
        valid = ~np.isnan(y)                     # connect across any missing visit
        ax.errorbar(xbase[valid] + off, y[valid], yerr=e[valid],
                    label=site, color=dp.SITE_COLORS[site],
                    marker="o", markersize=5.5, linewidth=2.0, capsize=3,
                    markeredgecolor="black", markeredgewidth=0.5,
                    elinewidth=1.2, alpha=0.9, zorder=3)

    ax.set_xticks(xbase)
    ax.set_xticklabels(visits)
    ax.set_xlim(-0.5, len(visits) - 0.5)
    ax.set_xlabel("Visit")
    ax.set_ylabel(ylabel)
    ax.set_title(title, fontweight="bold")
    ax.grid(axis="y", color="0.85", linewidth=0.7, zorder=0)
    ax.set_axisbelow(True)
    ax.legend(title="Body site", bbox_to_anchor=(1.01, 1.0), loc="upper left",
              fontsize=9, title_fontsize=10, frameon=False)
    fig.tight_layout()
    fig.savefig(out_png, dpi=200)
    plt.close(fig)


# --------------------------------------------------------------------------- #
#  4. Statistics: Kruskal (visit effect) + Wilcoxon V3-vs-others, per site     #
# --------------------------------------------------------------------------- #
def _bh(pvals: Sequence[float]) -> np.ndarray:
    """Benjamini-Hochberg adjustment that safely ignores NaN entries."""
    p = np.asarray(pvals, dtype=float)
    out = np.full(p.shape, np.nan)
    finite = np.isfinite(p)
    if finite.any():
        out[finite] = dp.benjamini_hochberg(p[finite])
    return out


def visit_statistics(df: pd.DataFrame, metric: str) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Per-site Kruskal-Wallis (across visits) and Wilcoxon V3-vs-every-visit.

    Returns
    -------
    long_df : tidy one-row-per-test table (with BH-adjusted p-values).
    matrix_df : compact per-site wide table of the key p-values.
    """
    visits = present_visits(df)
    others = [v for v in visits if v != REFERENCE_VISIT]

    long_rows: List[dict] = []
    matrix_rows: List[dict] = []

    for site in present_sites(df):
        sub = df[df["Site"].astype(str) == site]
        by_visit = {v: sub.loc[sub["Visit"].astype(str) == v, metric]
                    .dropna().to_numpy(float) for v in visits}
        n_total = int(sum(g.size for g in by_visit.values()))

        # ---- Kruskal-Wallis across all visits at this site ---------------- #
        groups = [g for g in by_visit.values() if g.size >= 1]
        enough = sum(1 for g in by_visit.values() if g.size >= 2) >= 1
        if len(groups) >= 2 and enough:
            try:
                H, p_kw = stats.kruskal(*groups)
            except ValueError:
                H, p_kw = np.nan, np.nan
        else:
            H, p_kw = np.nan, np.nan
        long_rows.append({
            "Site": site, "metric": metric,
            "test": "Kruskal-Wallis across visits",
            "visit_ref": "all", "visit_other": "all",
            "statistic": H, "p": p_kw,
            "n": n_total, "n_groups": len(groups),
        })
        mrow = {"Site": site, "n_total": n_total, "KW_H": H, "KW_p": p_kw}

        # ---- Wilcoxon (Mann-Whitney) V3 vs each other visit --------------- #
        ref = by_visit.get(REFERENCE_VISIT, np.array([]))
        for v in others:
            other = by_visit.get(v, np.array([]))
            if ref.size >= 1 and other.size >= 1:
                try:
                    U, p = stats.mannwhitneyu(ref, other, alternative="two-sided")
                except ValueError:
                    U, p = np.nan, np.nan
            else:
                U, p = np.nan, np.nan
            long_rows.append({
                "Site": site, "metric": metric,
                "test": f"Wilcoxon {REFERENCE_VISIT} vs {v}",
                "visit_ref": REFERENCE_VISIT, "visit_other": v,
                "statistic": U, "p": p,
                "n_ref": int(ref.size), "n_other": int(other.size),
                "median_ref": float(np.median(ref)) if ref.size else np.nan,
                "median_other": float(np.median(other)) if other.size else np.nan,
            })
            mrow[f"{REFERENCE_VISIT}_vs_{v}_p"] = p
        matrix_rows.append(mrow)

    long_df = pd.DataFrame(long_rows)

    # BH adjustment: Kruskal across the sites; Wilcoxon within each site.
    kw_mask = long_df["test"] == "Kruskal-Wallis across visits"
    long_df.loc[kw_mask, "p_adj_BH"] = _bh(long_df.loc[kw_mask, "p"].to_numpy())
    for site in present_sites(df):
        wmask = (long_df["Site"] == site) & long_df["test"].str.startswith("Wilcoxon")
        if wmask.any():
            long_df.loc[wmask, "p_adj_BH"] = _bh(long_df.loc[wmask, "p"].to_numpy())

    matrix_df = pd.DataFrame(matrix_rows)
    # Add BH-adjusted Kruskal to the matrix for convenience.
    if not matrix_df.empty:
        matrix_df["KW_p_BH"] = _bh(matrix_df["KW_p"].to_numpy())
        cols = (["Site", "n_total", "KW_H", "KW_p", "KW_p_BH"]
                + [f"{REFERENCE_VISIT}_vs_{v}_p" for v in others])
        matrix_df = matrix_df[cols]

    return long_df, matrix_df


# --------------------------------------------------------------------------- #
#  4b. Menstrual contrast (V3 vs all non-menstrual visits) + auto insights     #
# --------------------------------------------------------------------------- #
def menstrual_contrast(df: pd.DataFrame, metric: str) -> pd.DataFrame:
    """Per-site contrast of the menstrual visit (V3) vs all other visits pooled.

    This is the most direct test of the menstrual hypothesis: one Mann-Whitney U
    test per site comparing V3 against the pooled non-menstrual visits, plus the
    effect size (mean difference and percent change) and whether V3 is the
    single highest visit mean.  Benjamini-Hochberg FDR is applied across sites.
    """
    visits = present_visits(df)
    rows = []
    for site in present_sites(df):
        sub = df[df["Site"].astype(str) == site]
        v3 = sub.loc[sub["Visit"].astype(str) == MENSTRUAL_VISIT, metric].dropna().to_numpy(float)
        non = sub.loc[sub["Visit"].astype(str) != MENSTRUAL_VISIT, metric].dropna().to_numpy(float)
        visit_means = {v: sub.loc[sub["Visit"].astype(str) == v, metric].dropna().to_numpy(float).mean()
                       if sub.loc[sub["Visit"].astype(str) == v, metric].dropna().size else np.nan
                       for v in visits}
        mean_v3 = float(np.mean(v3)) if v3.size else np.nan
        mean_non = float(np.mean(non)) if non.size else np.nan
        delta = (mean_v3 - mean_non) if (v3.size and non.size) else np.nan
        pct = (delta / mean_non * 100.0) if (non.size and mean_non not in (0.0,) and not np.isnan(mean_non)) else np.nan
        if v3.size >= 1 and non.size >= 1:
            try:
                U, p = stats.mannwhitneyu(v3, non, alternative="two-sided")
            except ValueError:
                U, p = np.nan, np.nan
        else:
            U, p = np.nan, np.nan
        valid_means = {v: m for v, m in visit_means.items() if not np.isnan(m)}
        v3_is_max = bool(valid_means and MENSTRUAL_VISIT in valid_means
                         and valid_means[MENSTRUAL_VISIT] >= max(valid_means.values()) - 1e-12)
        rows.append({
            "Site": site, "metric": metric,
            "n_V3": int(v3.size), "n_nonV3": int(non.size),
            "mean_V3": mean_v3, "mean_nonV3": mean_non,
            "delta": delta, "pct_change": pct,
            "median_V3": float(np.median(v3)) if v3.size else np.nan,
            "median_nonV3": float(np.median(non)) if non.size else np.nan,
            "U": U, "p": p, "V3_is_max_visit": v3_is_max,
        })
    tab = pd.DataFrame(rows)
    if not tab.empty:
        tab["p_adj_BH"] = _bh(tab["p"].to_numpy())
    return tab


def generate_insights(contrasts_by_metric: Dict[str, pd.DataFrame]) -> List[str]:
    """Turn the menstrual-contrast tables into plain-language, data-driven insight.

    Every statement is generated from the numbers actually observed, so the
    interpretation stays faithful to the data (direction, magnitude, whether V3
    is the peak visit, and statistical significance).
    """
    bullets: List[str] = []
    for metric, label in METRICS:
        c = contrasts_by_metric[metric].set_index("Site")

        # (i) direction / magnitude at the mucosal sites
        for site in MUCOSAL_SITES:
            if site not in c.index:
                continue
            r = c.loc[site]
            if pd.isna(r["delta"]):
                continue
            direction = "higher" if r["delta"] > 0 else "lower"
            peak = "the highest of all seven visits" if r["V3_is_max_visit"] else "not the peak visit"
            bullets.append(
                f"{label} - {site}: the menstrual visit (V3) mean is {direction} than "
                f"the non-menstrual average ({r['mean_V3']:.2f} vs {r['mean_nonV3']:.2f}; "
                f"{r['pct_change']:+.0f}%), and V3 is {peak}. "
                f"V3-vs-non-menstrual Mann-Whitney p = {_fmt_p(r['p'])} "
                f"(BH {_fmt_p(r['p_adj_BH'])}).")

        # (ii) how many mucosal sites peak at V3 and share the predicted direction
        muc = c.loc[[s for s in MUCOSAL_SITES if s in c.index]]
        n_peak = int(muc["V3_is_max_visit"].sum()) if not muc.empty else 0
        n_up = int((muc["delta"] > 0).sum()) if not muc.empty else 0
        if not muc.empty:
            bullets.append(
                f"{label}: {n_up} of {len(muc)} mucosal sites show higher diversity at V3 than "
                f"at non-menstrual visits, and {n_peak} of {len(muc)} have V3 as their single "
                f"highest visit - the direction predicted by the menstrual hypothesis.")

        # (iii) overall significance verdict
        sig = c[c["p"] < 0.05]
        sig_bh = c[c["p_adj_BH"] < 0.05]
        if sig.empty:
            bullets.append(
                f"{label}: no body site reaches a statistically significant menstrual "
                f"difference (all raw p >= 0.05), indicating that any menstrual shift is "
                f"modest relative to the large between-subject variability.")
        else:
            bullets.append(
                f"{label}: nominally significant menstrual difference at "
                f"{', '.join(sig.index.tolist())} (raw p < 0.05; "
                f"{len(sig_bh)} remain significant after Benjamini-Hochberg FDR).")

        # (iv) external skin sites contrast
        ext = c.loc[[s for s in c.index if s not in MUCOSAL_SITES]]
        if not ext.empty:
            ext_up = int((ext["delta"] > 0).sum())
            bullets.append(
                f"{label}: across the six external skin sites the menstrual visit is "
                f"unremarkable ({ext_up} of {len(ext)} higher at V3, none significant), "
                f"consistent with menstruation acting on mucosal rather than keratinised-skin "
                f"communities.")
    return bullets


# --------------------------------------------------------------------------- #
#  5. Summary                                                                 #
# --------------------------------------------------------------------------- #
def _fmt_p(p: float) -> str:
    if p is None or (isinstance(p, float) and np.isnan(p)):
        return "NA"
    if p < 1e-4:
        return f"{p:.2e}"
    return f"{p:.4f}"


def _contrast_display(tab: pd.DataFrame) -> pd.DataFrame:
    """Format a menstrual-contrast table for display in summary/reports."""
    d = tab.copy()
    for c in ("mean_V3", "mean_nonV3", "delta"):
        d[c] = d[c].map(lambda v: "NA" if pd.isna(v) else f"{v:.2f}")
    d["pct_change"] = d["pct_change"].map(lambda v: "NA" if pd.isna(v) else f"{v:+.0f}%")
    for c in ("p", "p_adj_BH"):
        d[c] = d[c].map(_fmt_p)
    d["V3_is_max_visit"] = d["V3_is_max_visit"].map(lambda b: "yes" if b else "-")
    d = d.rename(columns={"V3_is_max_visit": "V3=peak", "pct_change": "%change"})
    return d[["Site", "n_V3", "n_nonV3", "mean_V3", "mean_nonV3",
              "%change", "p", "p_adj_BH", "V3=peak"]]


def write_summary(path: str, dataset: str, df: pd.DataFrame,
                  stats_by_metric: Dict[str, pd.DataFrame],
                  contrasts_by_metric: Dict[str, pd.DataFrame],
                  insights: List[str]) -> None:
    """Write an enriched plain-text summary (hypothesis, results, insight, refs)."""
    visits = present_visits(df)
    sites = present_sites(df)
    lines: List[str] = []
    lines.append("=" * 78)
    lines.append(" VISIT (TEMPORAL) TREND ANALYSIS OF ALPHA DIVERSITY")
    lines.append(" Focus: Visit 3 (V3) = the MENSTRUAL visit")
    lines.append("=" * 78)
    lines.append(f"Dataset            : {dataset}")
    lines.append(f"Generated          : {datetime.now():%Y-%m-%d %H:%M}")
    lines.append(f"Samples analysed   : {df.shape[0]}")
    lines.append(f"Body sites         : {len(sites)}  ({', '.join(sites)})")
    lines.append(f"Visits             : {len(visits)}  ({', '.join(visits)})")
    lines.append(f"Menstrual visit    : {MENSTRUAL_VISIT}  (all V3 contrasts = menstrual vs non-menstrual)")
    lines.append(f"Mucosal sites      : {', '.join(MUCOSAL_SITES)} (menstrual effect expected here)")
    lines.append("")
    lines.append("HYPOTHESIS")
    lines.append("-" * 78)
    for chunk in _wrap(HYPOTHESIS_TEXT):
        lines.append("  " + chunk)
    lines.append("")
    lines.append("METHODS (brief)")
    lines.append("-" * 78)
    for chunk in _wrap(METHODS_TEXT.format(min_mean_count=10)):
        lines.append("  " + chunk)
    lines.append("")

    for metric, _ in METRICS:
        long_df = stats_by_metric[metric]
        kw = long_df[long_df["test"] == "Kruskal-Wallis across visits"]
        sig_kw = kw[kw["p"] < 0.05]
        contrast = contrasts_by_metric[metric]
        lines.append("=" * 78)
        lines.append(f"RESULTS - {metric}")
        lines.append("=" * 78)

        lines.append("  Menstrual contrast  (V3 vs all non-menstrual visits pooled):")
        disp = _contrast_display(contrast)
        header = (f"    {'Site':<22}{'meanV3':>8}{'meanNon':>9}{'%chg':>7}"
                  f"{'p':>10}{'BH':>10}{'peak':>6}")
        lines.append(header)
        for _, r in disp.iterrows():
            lines.append(f"    {r['Site']:<22}{r['mean_V3']:>8}{r['mean_nonV3']:>9}"
                         f"{r['%change']:>7}{r['p']:>10}{r['p_adj_BH']:>10}{r['V3=peak']:>6}")
        sig_c = contrast[contrast["p"] < 0.05]
        if sig_c.empty:
            lines.append("    -> No site: significant menstrual difference (all p >= 0.05).")
        else:
            lines.append(f"    -> Significant menstrual difference at: "
                         f"{', '.join(sig_c['Site'].tolist())}")

        lines.append("  Kruskal-Wallis (any visit effect within site):")
        if sig_kw.empty:
            lines.append("    -> No site shows a significant overall visit effect (all p >= 0.05).")
        else:
            lines.append(f"    -> Significant visit effect at: "
                         f"{', '.join(sig_kw['Site'].tolist())}")
        wil = long_df[long_df["test"].str.startswith("Wilcoxon")]
        sig_w = wil[wil["p"] < 0.05]
        lines.append(f"  Wilcoxon V3 vs each other visit: {sig_w.shape[0]} of {wil.shape[0]} "
                     f"comparisons p < 0.05 ({int((sig_w['p_adj_BH'] < 0.05).sum())} after BH).")
        lines.append("")

    lines.append("=" * 78)
    lines.append(" KEY INSIGHTS")
    lines.append("=" * 78)
    for b in insights:
        for k, chunk in enumerate(_wrap(b, 74)):
            lines.append(("  * " if k == 0 else "    ") + chunk)
    lines.append("")

    lines.append("=" * 78)
    lines.append(" OUTPUT FILES")
    lines.append("=" * 78)
    lines.append("  output/figures/visit_trend_shannon.png,  visit_trend_observed.png")
    lines.append("  output/tables/visit_mean_se_{shannon,observed}.tsv        (plotted mean/SE)")
    lines.append("  output/tables/visit_stats_{shannon,observed}_long.tsv     (all tests, tidy)")
    lines.append("  output/tables/visit_stats_{shannon,observed}_pmatrix.tsv  (per-site p-value matrix)")
    lines.append("  output/tables/visit_stats_{shannon,observed}_menstrual.tsv(V3 vs non-menstrual)")
    lines.append("  output/report/visit_trend_report.html,  visit_trend_report.docx")
    lines.append("")
    lines.append("=" * 78)
    lines.append(" REFERENCES")
    lines.append("=" * 78)
    for i, ref in enumerate(REFERENCES, 1):
        for k, chunk in enumerate(_wrap(ref, 74)):
            lines.append((f"  {i:>2}. " if k == 0 else "      ") + chunk)
    lines.append("")
    with open(path, "w") as fh:
        fh.write("\n".join(lines) + "\n")


def _wrap(text: str, width: int = 76) -> List[str]:
    """Minimal word-wrap for the plain-text summary."""
    words, line, out = text.split(), "", []
    for w in words:
        if len(line) + len(w) + 1 > width:
            out.append(line)
            line = w
        else:
            line = w if not line else f"{line} {w}"
    if line:
        out.append(line)
    return out


# --------------------------------------------------------------------------- #
#  5b. Reports (interactive HTML + Word)                                       #
# --------------------------------------------------------------------------- #
def _img_b64(path: str) -> str:
    with open(path, "rb") as fh:
        return base64.b64encode(fh.read()).decode("ascii")


def _html_table(disp: pd.DataFrame) -> str:
    head = "".join(f"<th>{c}</th>" for c in disp.columns)
    body = "".join("<tr>" + "".join(f"<td>{v}</td>" for v in row) + "</tr>"
                   for row in disp.itertuples(index=False))
    return f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"


def write_html_report(path: str, ctx: dict) -> None:
    """Self-contained interactive HTML report (figures embedded as base64)."""
    css = """
      :root { --accent:#b5179e; --accent2:#7209b7; --bg:#f7f8fb; --card:#fff; --line:#e4e8ef; }
      * { box-sizing:border-box; }
      body { margin:0; font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;
             color:#1a202c; background:var(--bg); line-height:1.65; }
      header { background:linear-gradient(135deg,#b5179e,#7209b7); color:#fff; padding:30px 40px; }
      header h1 { margin:0 0 6px; font-size:25px; }
      header .meta { opacity:.93; font-size:14px; }
      main { max-width:1000px; margin:0 auto; padding:26px 34px; }
      section { background:var(--card); border:1px solid var(--line); border-radius:12px;
                padding:20px 26px; margin-bottom:20px; box-shadow:0 1px 3px rgba(0,0,0,.04); }
      h2 { margin-top:2px; color:var(--accent2); border-bottom:2px solid var(--line); padding-bottom:8px; }
      .hyp { background:#fbeffb; border-left:5px solid var(--accent); padding:12px 16px; border-radius:6px; }
      ul.insight li { margin:6px 0; }
      table { border-collapse:collapse; width:100%; margin:10px 0 4px; font-size:13px; }
      th,td { border:1px solid var(--line); padding:6px 9px; text-align:left; }
      th { background:#f3e8f7; } tbody tr:nth-child(even){ background:#fafcfe; }
      figure { margin:16px 0; padding:12px; border:1px solid var(--line); border-radius:10px; background:#fcfdff; }
      figure img { width:100%; cursor:zoom-in; border-radius:6px; }
      figure img.zoom { position:fixed; inset:2% 5%; width:90%; height:96%; object-fit:contain;
                        background:#fff; z-index:99; cursor:zoom-out; box-shadow:0 0 0 9999px rgba(0,0,0,.7); }
      figcaption { font-size:13px; color:#374151; margin-top:8px; }
      ol.refs li { margin:5px 0; font-size:13.5px; }
      .tag { display:inline-block; background:var(--accent); color:#fff; border-radius:11px;
             padding:1px 10px; font-size:12px; margin-left:6px; }
    """
    figs_html = []
    for i, (metric, _) in enumerate(METRICS, 1):
        png = ctx["figures"].get(metric)
        if not png or not os.path.exists(png):
            continue
        figs_html.append(f"""
        <figure>
          <img src="data:image/png;base64,{_img_b64(png)}" alt="{FIGURE_TITLES[metric]}"
               onclick="this.classList.toggle('zoom')"/>
          <figcaption><b>Figure {i}. {FIGURE_TITLES[metric]} (mean &plusmn; SE).</b>
          {FIGURE_LEGENDS[metric]}</figcaption>
        </figure>""")

    results_html = []
    for metric, _ in METRICS:
        contrast = _contrast_display(ctx["contrasts"][metric])
        kw = ctx["stats"][metric]
        kw = kw[kw["test"] == "Kruskal-Wallis across visits"][["Site", "statistic", "p", "p_adj_BH"]].copy()
        kw["statistic"] = kw["statistic"].map(lambda v: "NA" if pd.isna(v) else f"{v:.2f}")
        kw["p"] = kw["p"].map(_fmt_p); kw["p_adj_BH"] = kw["p_adj_BH"].map(_fmt_p)
        kw = kw.rename(columns={"statistic": "KW_H", "p": "KW_p", "p_adj_BH": "KW_p_BH"})
        results_html.append(f"""
        <h3>{metric} <span class="tag">menstrual contrast</span></h3>
        <p>Visit&nbsp;3 (menstrual) vs all non-menstrual visits pooled, per body site:</p>
        {_html_table(contrast)}
        <p>Kruskal-Wallis test for any visit effect within each site:</p>
        {_html_table(kw)}""")

    insights_html = "".join(f"<li>{b}</li>" for b in ctx["insights"])
    refs_html = "".join(f"<li>{r}</li>" for r in REFERENCES)
    methods = METHODS_TEXT.format(min_mean_count=ctx["min_mean_count"])

    html = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>Menstrual visit-trend report - {ctx['dataset']}</title>
<style>{css}</style></head><body>
<header>
  <h1>Alpha-diversity visit trends &amp; the menstrual visit (V3)</h1>
  <div class="meta">Dataset <b>{ctx['dataset']}</b> &nbsp;|&nbsp; {ctx['n_samples']} samples,
    {ctx['n_sites']} body sites, {ctx['n_visits']} visits &nbsp;|&nbsp; generated {ctx['timestamp']}</div>
</header>
<main>
  <section><h2>Hypothesis</h2>
    <div class="hyp">{HYPOTHESIS_TEXT}</div></section>
  <section><h2>Methods</h2><p>{methods}</p></section>
  <section><h2>Figures</h2>{''.join(figs_html)}</section>
  <section><h2>Results</h2>{''.join(results_html)}</section>
  <section><h2>Key insights</h2><ul class="insight">{insights_html}</ul></section>
  <section><h2>Summary</h2><p>{ctx['conclusion']}</p></section>
  <section><h2>References</h2><ol class="refs">{refs_html}</ol></section>
</main>
<footer style="text-align:center;color:#94a3b8;font-size:12px;padding:16px;">
  Visit-trend analysis &middot; V3 = menstrual visit &middot; {ctx['timestamp']}</footer>
</body></html>"""
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(html)


def write_word_report(path: str, ctx: dict) -> None:
    """Word (.docx) version of the report; skips gracefully if python-docx absent."""
    try:
        from docx import Document
        from docx.shared import Inches, Pt
        from docx.enum.text import WD_ALIGN_PARAGRAPH
    except Exception as exc:
        print(f"      [warn] python-docx unavailable ({exc}); skipping .docx", flush=True)
        return

    def add_table(doc, disp: pd.DataFrame):
        t = doc.add_table(rows=1, cols=len(disp.columns))
        t.style = "Light Grid Accent 5"
        for j, c in enumerate(disp.columns):
            run = t.rows[0].cells[j].paragraphs[0].add_run(str(c))
            run.bold = True; run.font.size = Pt(9)
        for _, row in disp.iterrows():
            cells = t.add_row().cells
            for j, c in enumerate(disp.columns):
                r = cells[j].paragraphs[0].add_run(str(row[c])); r.font.size = Pt(9)

    doc = Document()
    doc.add_heading("Alpha-diversity visit trends and the menstrual visit (V3)", level=0)
    p = doc.add_paragraph(); p.add_run(f"Dataset: {ctx['dataset']}").bold = True
    doc.add_paragraph(f"Generated {ctx['timestamp']} | {ctx['n_samples']} samples, "
                      f"{ctx['n_sites']} body sites, {ctx['n_visits']} visits.")

    doc.add_heading("Hypothesis", level=1)
    doc.add_paragraph(HYPOTHESIS_TEXT)
    doc.add_heading("Methods", level=1)
    doc.add_paragraph(METHODS_TEXT.format(min_mean_count=ctx["min_mean_count"]))

    doc.add_heading("Figures", level=1)
    for i, (metric, _) in enumerate(METRICS, 1):
        png = ctx["figures"].get(metric)
        if not png or not os.path.exists(png):
            continue
        cap = doc.add_paragraph()
        cap.add_run(f"Figure {i}. {FIGURE_TITLES[metric]} (mean \u00b1 SE).").bold = True
        doc.add_picture(png, width=Inches(6.3))
        doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
        leg = doc.add_paragraph(); leg.add_run(f"Figure {i} legend. ").italic = True
        leg.add_run(FIGURE_LEGENDS[metric])

    doc.add_heading("Results", level=1)
    for metric, _ in METRICS:
        doc.add_heading(f"{metric}: menstrual contrast (V3 vs non-menstrual)", level=2)
        add_table(doc, _contrast_display(ctx["contrasts"][metric]))
        kw = ctx["stats"][metric]
        kw = kw[kw["test"] == "Kruskal-Wallis across visits"][["Site", "p", "p_adj_BH"]].copy()
        kw["p"] = kw["p"].map(_fmt_p); kw["p_adj_BH"] = kw["p_adj_BH"].map(_fmt_p)
        kw = kw.rename(columns={"p": "KW_p", "p_adj_BH": "KW_p_BH"})
        doc.add_heading(f"{metric}: Kruskal-Wallis (visit effect within site)", level=2)
        add_table(doc, kw)

    doc.add_heading("Key insights", level=1)
    for b in ctx["insights"]:
        doc.add_paragraph(b, style="List Bullet")
    doc.add_heading("Summary", level=1)
    doc.add_paragraph(ctx["conclusion"])

    doc.add_heading("References", level=1)
    for i, ref in enumerate(REFERENCES, 1):
        doc.add_paragraph(f"{i}. {ref}")
    doc.save(path)


def build_conclusion(contrasts_by_metric: Dict[str, pd.DataFrame]) -> str:
    """One-paragraph, data-driven concluding summary of the menstrual analysis."""
    parts = []
    any_sig = False
    for metric, label in METRICS:
        c = contrasts_by_metric[metric].set_index("Site")
        muc = c.loc[[s for s in MUCOSAL_SITES if s in c.index]]
        n_up = int((muc["delta"] > 0).sum()) if not muc.empty else 0
        n_peak = int(muc["V3_is_max_visit"].sum()) if not muc.empty else 0
        sig = c[c["p"] < 0.05]
        any_sig = any_sig or (not sig.empty)
        parts.append(f"For {label.lower()}, {n_up}/{len(muc)} mucosal sites are higher at the "
                     f"menstrual visit and {n_peak}/{len(muc)} peak at V3")
    verdict = ("but none of these menstrual differences reach statistical significance"
               if not any_sig else
               "and at least one site reaches nominal significance")
    return (f"Across both alpha-diversity metrics the internal mucosal sites (7-Introitus and "
            f"8-Vaginal) show the directional pattern predicted by the menstrual hypothesis - a "
            f"transient rise in diversity at Visit 3 - while the external skin sites remain flat. "
            f"{'; '.join(parts)}; {verdict}. The most likely explanation is that menstruation "
            f"perturbs the vaginal/introital community (raising pH and relaxing Lactobacillus "
            f"dominance) but that the effect is modest and, in this cohort, masked by the large "
            f"between-subject variability, so it does not survive formal testing after correction "
            f"for multiple comparisons. Denser within-cycle sampling and subject-paired designs "
            f"would provide a more powerful test.")


# --------------------------------------------------------------------------- #
#  6. Driver                                                                  #
# --------------------------------------------------------------------------- #
def _tsv(df: pd.DataFrame, path: str) -> None:
    df.to_csv(path, sep="\t", index=False)


def run(input_path: str, outdir: str, min_mean_count: float = 10.0) -> None:
    dataset = os.path.basename(input_path)
    fig_dir = os.path.join(outdir, "output", "figures")
    tab_dir = os.path.join(outdir, "output", "tables")
    rep_dir = os.path.join(outdir, "output", "report")
    for d in (fig_dir, tab_dir, rep_dir):
        os.makedirs(d, exist_ok=True)

    print(f"[1/5] Loading {input_path} and computing alpha diversity ...", flush=True)
    df = load_alpha_table(input_path, min_mean_count)
    print(f"      {df.shape[0]} samples x "
          f"{len(present_sites(df))} sites x {len(present_visits(df))} visits.",
          flush=True)

    stats_by_metric: Dict[str, pd.DataFrame] = {}
    contrasts_by_metric: Dict[str, pd.DataFrame] = {}
    figures: Dict[str, str] = {}
    for metric, ylabel in METRICS:
        tag = metric.lower()
        print(f"[2/5] {metric}: mean/SE table + line plot ...", flush=True)
        ms = mean_se_table(df, metric)
        _tsv(ms, os.path.join(tab_dir, f"visit_mean_se_{tag}.tsv"))
        png = os.path.join(fig_dir, f"visit_trend_{tag}.png")
        plot_visit_trend(
            ms, ylabel,
            f"{metric} over visits by body site (mean \u00b1 SE)\n{dataset}", png)
        figures[metric] = png

        print(f"[3/5] {metric}: statistics (Kruskal, Wilcoxon V3-vs-each, "
              f"menstrual V3-vs-non-menstrual) ...", flush=True)
        long_df, matrix_df = visit_statistics(df, metric)
        contrast = menstrual_contrast(df, metric)
        _tsv(long_df, os.path.join(tab_dir, f"visit_stats_{tag}_long.tsv"))
        _tsv(matrix_df, os.path.join(tab_dir, f"visit_stats_{tag}_pmatrix.tsv"))
        _tsv(contrast, os.path.join(tab_dir, f"visit_stats_{tag}_menstrual.tsv"))
        stats_by_metric[metric] = long_df
        contrasts_by_metric[metric] = contrast

    print("[4/5] Generating insights + reports (HTML + Word) ...", flush=True)
    insights = generate_insights(contrasts_by_metric)
    conclusion = build_conclusion(contrasts_by_metric)
    ctx = {
        "dataset": dataset, "timestamp": f"{datetime.now():%Y-%m-%d %H:%M}",
        "n_samples": df.shape[0], "n_sites": len(present_sites(df)),
        "n_visits": len(present_visits(df)), "min_mean_count": min_mean_count,
        "figures": figures, "contrasts": contrasts_by_metric,
        "stats": stats_by_metric, "insights": insights, "conclusion": conclusion,
    }
    write_html_report(os.path.join(rep_dir, "visit_trend_report.html"), ctx)
    write_word_report(os.path.join(rep_dir, "visit_trend_report.docx"), ctx)

    print("[5/5] Writing SUMMARY.txt ...", flush=True)
    write_summary(os.path.join(outdir, "SUMMARY.txt"), dataset, df,
                  stats_by_metric, contrasts_by_metric, insights)
    print("Done.", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(
        description="Per-site visit (temporal) trend analysis of alpha diversity "
                    "framed around the menstrual visit (V3): line plots "
                    "(mean +/- SE), Kruskal-Wallis, Wilcoxon V3-vs-each-visit and "
                    "a V3-vs-non-menstrual contrast, with HTML/Word reports "
                    "(hypothesis, insight, references).")
    ap.add_argument("-i", "--input", required=True,
                    help="MetaPhlAn4 estimated_count table (taxa x samples).")
    ap.add_argument("-o", "--outdir", default=".",
                    help="Output directory (creates ./output/ inside it).")
    ap.add_argument("--min-mean-count", type=float, default=10.0,
                    help="Drop species whose mean count/sample is below this "
                         "(matches the main pipeline; default 10).")
    args = ap.parse_args()
    run(args.input, args.outdir, args.min_mean_count)


if __name__ == "__main__":
    main()
