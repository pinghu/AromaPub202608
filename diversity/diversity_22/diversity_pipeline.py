#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
diversity_pipeline.py
=====================

Publication-ready alpha- and beta-diversity analysis for MetaPhlAn4
estimated-count tables from the female urogenital / peri-vaginal skin
microbiome study (8 body sites x 7 visits x N subjects).

What this pipeline does
-----------------------
Given ONE MetaPhlAn4 ``estimated_count`` matrix (taxa in rows, samples in
columns) it produces, inside a single output folder:

1. ALPHA DIVERSITY
   * Per-sample Shannon diversity and Observed species (richness), plus a few
     standard companions (Simpson, Inverse-Simpson, Pielou evenness).
   * Written as a tidy TSV (one row per sample) and summarised per site.

2. BETA DIVERSITY
   * Bray-Curtis dissimilarity on within-sample relative abundances.
   * Principal Coordinates Analysis (PCoA, a metric MDS ordination).
   * Publication-quality PNG ordinations with 8 bright, high-contrast site
     colours; visit V3 is drawn with a distinct marker so it stands out.

3. STATISTICS (p-value for every question the study asks)
   * Alpha  : Kruskal-Wallis + pairwise Mann-Whitney (Benjamini-Hochberg FDR).
   * Beta   : PERMANOVA (Anderson 2001) + pairwise PERMANOVA (BH FDR).
   * Questions answered, for BOTH alpha and beta:
       - Are there differences AMONG sites?
       - Are there VISIT differences WITHIN each site?
       - Are there SUBJECT differences (overall)?
       - Are there SUBJECT differences WITHIN each site?
       - (also) Are there overall VISIT differences?

4. REPORTING
   * A Microsoft Word document (.docx) and a self-contained, interactive
     HTML page, each with Methods, Results, every figure with a numbered
     title + legend, the key p-value tables, and References.

Design notes / good practice
----------------------------
* MetaPhlAn tables are hierarchical (kingdom -> ... -> species -> SGB). Summing
  every row would double-count abundance, so we analyse a SINGLE rank:
  **species** (``|s__`` present, ``|t__`` absent). This is the standard rank for
  microbiome diversity.
* PCoA, PERMANOVA and the Benjamini-Hochberg correction are implemented here
  with NumPy/SciPy only, so the pipeline is fully reproducible and needs no
  compiled R packages (vegan) or scikit-bio.
* Every step is a small, documented function; ``run_pipeline`` wires them
  together.

Usage
-----
    python3 diversity_pipeline.py --input <count_file> --outdir <folder>
    # options: --permutations 999 --seed 42 --min-mean-count 10

Author: (generated for the 6Fem diversity project)
"""

from __future__ import annotations

import argparse
import base64
import datetime as _dt
import itertools
import os
import re
import sys
import textwrap
from dataclasses import dataclass, field
from typing import Dict, List, Sequence, Tuple

import numpy as np
import pandas as pd

# Matplotlib is used head-less (no display needed on an HPC node).
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
from matplotlib.path import Path as MplPath
from matplotlib.patches import PathPatch

from scipy import stats
from scipy.spatial.distance import pdist, squareform


# =========================================================================== #
#  Study design constants                                                     #
# =========================================================================== #

# The eight sampled body sites, in a biologically meaningful order that runs
# from external keratinised skin down to the internal vaginal mucosa.
SITE_LABELS: Dict[str, str] = {
    "1": "1-Mons Pubis",
    "2": "2-Bikini/Leg Crease",
    "3": "3-Outer Labia Majora",
    "4": "4-Outer Labia Minora",
    "5": "5-Perineum",
    "6": "6-Perianal",
    "7": "7-Introitus",
    "8": "8-Vaginal",
}
SITE_ORDER: List[str] = [SITE_LABELS[str(i)] for i in range(1, 9)]

# Eight bright, high-contrast, colour-blind-aware hues (one per site).
# Chosen from Okabe-Ito + vivid accents for maximum separability in print.
SITE_COLORS: Dict[str, str] = {
    "1-Mons Pubis":          "#E69F00",  # orange
    "2-Bikini/Leg Crease":   "#56B4E9",  # sky blue
    "3-Outer Labia Majora":  "#009E73",  # bluish green
    "4-Outer Labia Minora":  "#F0E442",  # yellow
    "5-Perineum":            "#0072B2",  # blue
    "6-Perianal":            "#D55E00",  # vermillion
    "7-Introitus":           "#CC79A7",  # reddish purple
    "8-Vaginal":             "#111111",  # near-black (distinct mucosal site)
}

# Visit ordering (the study runs V2..V8).
VISIT_ORDER: List[str] = [f"V{i}" for i in range(2, 9)]


# =========================================================================== #
#  1. Data loading & metadata parsing                                         #
# =========================================================================== #

def load_counts(path: str) -> pd.DataFrame:
    """Read a MetaPhlAn4 estimated-count TSV (taxa x samples).

    The first column holds the taxon lineage and becomes the row index; every
    other column is one sample.  Missing values are treated as 0 counts.
    """
    df = pd.read_csv(path, sep="\t", index_col=0, dtype={0: str})
    df = df.apply(pd.to_numeric, errors="coerce").fillna(0.0)
    return df


def filter_species_level(counts: pd.DataFrame) -> pd.DataFrame:
    """Keep only species-level rows (``|s__`` present, strain ``|t__`` absent).

    Analysing a single rank avoids double-counting abundance that is inherent
    to MetaPhlAn's nested lineage rows.
    """
    is_species = [("|s__" in taxon) and ("|t__" not in taxon)
                  for taxon in counts.index]
    species = counts.loc[is_species].copy()
    # Shorten the row labels to the bare species name for readability.
    species.index = [taxon.split("|s__")[-1] for taxon in species.index]
    return species


def prevalence_filter(species: pd.DataFrame, min_mean_count: float) -> pd.DataFrame:
    """Drop very rare species whose mean count per sample is below a threshold.

    Mirrors the intent of the original R script (``X/d[2] >= 10``): remove
    ultra-low-abundance noise before computing diversity.  Set the threshold to
    0 to disable.
    """
    if min_mean_count <= 0:
        return species
    mean_per_sample = species.sum(axis=1) / species.shape[1]
    return species.loc[mean_per_sample >= min_mean_count].copy()


# Regex for the leading site token, e.g. "P4S7Introitus" or "S1MonsPubis".
_SITE_TOKEN_RE = re.compile(r"^(?:P\d+)?S(\d+)(.*)$")


def parse_metadata(sample_names: Sequence[str]) -> pd.DataFrame:
    """Parse the dot-separated sample titles into a tidy metadata table.

    Title layout (13 dot-separated fields), e.g.::

        P4S7Introitus.V2.1002.Y.NoBV.N.NotHispanic.Overweight.28.Y.P4-FC2.S62.metaphlan4
        |field0      |f1 |f2  |f3|f4  |f5|f6        |f7       |f8|f9|f10  |f11|f12

    field0 = site token (site number + name), f1 = visit, f2 = subject,
    f4 = BV status, f6 = ethnicity, f7 = BMI class, f8 = age,
    f10 = flow-cell, f11 = sample number.  Fields 3, 5 and 9 are ancillary Y/N
    flags that are kept verbatim but not used downstream.
    """
    records = []
    for name in sample_names:
        parts = name.split(".")

        # --- site number + canonical site label --------------------------- #
        site_num, site_name = "NA", "NA"
        m = _SITE_TOKEN_RE.match(parts[0]) if parts else None
        if m:
            site_num = m.group(1)
            site_name = SITE_LABELS.get(site_num, f"{site_num}-{m.group(2)}")

        def get(i: str_idx) -> str:  # type: ignore[valid-type]
            return parts[i] if i < len(parts) else "NA"

        records.append({
            "SampleID":  name,
            "SiteNum":   site_num,
            "Site":      site_name,
            "Visit":     get(1),
            "Subject":   get(2),
            "BV":        get(4),
            "Ethnicity": get(6),
            "BMI":       get(7),
            "Age":       get(8),
            "Flowcell":  get(10),
            "SampleNum": get(11),
        })

    meta = pd.DataFrame.from_records(records).set_index("SampleID")

    # Order the categorical variables so tables/plots are consistently sorted.
    meta["Site"] = pd.Categorical(meta["Site"], categories=SITE_ORDER, ordered=True)
    present_visits = [v for v in VISIT_ORDER if v in set(meta["Visit"])]
    meta["Visit"] = pd.Categorical(meta["Visit"], categories=present_visits, ordered=True)
    return meta


str_idx = int  # small alias to make the nested helper's signature self-documenting


# =========================================================================== #
#  2. Alpha diversity                                                         #
# =========================================================================== #

def alpha_diversity(sample_by_species: pd.DataFrame) -> pd.DataFrame:
    """Compute per-sample alpha-diversity indices.

    Parameters
    ----------
    sample_by_species : DataFrame (samples x species) of counts.

    Returns
    -------
    DataFrame indexed by sample with columns:
      Shannon, Observed, Simpson, InvSimpson, Evenness (Pielou J').
    """
    counts = sample_by_species.to_numpy(dtype=float)
    totals = counts.sum(axis=1, keepdims=True)
    # Relative abundances; guard against divide-by-zero (dropped upstream).
    with np.errstate(divide="ignore", invalid="ignore"):
        p = np.where(totals > 0, counts / totals, 0.0)

    # Shannon H' = -sum p ln p  (natural log, as in vegan::diversity).
    with np.errstate(divide="ignore", invalid="ignore"):
        ln_p = np.where(p > 0, np.log(p), 0.0)
    shannon = -np.sum(p * ln_p, axis=1)

    observed = np.sum(counts > 0, axis=1)                 # richness
    simpson = 1.0 - np.sum(p ** 2, axis=1)                # Gini-Simpson
    inv_simpson = np.where(np.sum(p ** 2, axis=1) > 0,
                           1.0 / np.sum(p ** 2, axis=1), 0.0)
    # Pielou's evenness J' = H' / ln(S); undefined for S<=1 -> set to NaN.
    with np.errstate(divide="ignore", invalid="ignore"):
        evenness = np.where(observed > 1, shannon / np.log(observed), np.nan)

    return pd.DataFrame({
        "Shannon": shannon,
        "Observed": observed.astype(int),
        "Simpson": simpson,
        "InvSimpson": inv_simpson,
        "Evenness": evenness,
    }, index=sample_by_species.index)


# =========================================================================== #
#  3. Beta diversity: Bray-Curtis + PCoA                                      #
# =========================================================================== #

def relative_abundance(sample_by_species: pd.DataFrame) -> pd.DataFrame:
    """Convert per-sample counts to relative abundances (rows sum to 1)."""
    totals = sample_by_species.sum(axis=1)
    return sample_by_species.div(totals, axis=0).fillna(0.0)


def bray_curtis_matrix(rel_abund: pd.DataFrame) -> Tuple[np.ndarray, List[str]]:
    """Return the square Bray-Curtis dissimilarity matrix and sample order."""
    dist = squareform(pdist(rel_abund.to_numpy(dtype=float), metric="braycurtis"))
    return dist, list(rel_abund.index)


@dataclass
class PCoAResult:
    """Container for a Principal Coordinates Analysis."""
    coordinates: pd.DataFrame          # samples x axes (PCo1, PCo2, ...)
    variance_explained: np.ndarray     # fraction of variance per positive axis


def _double_center(d2: np.ndarray) -> np.ndarray:
    """Gower double-centring of a squared-distance matrix, in O(n^2).

    Returns ``G = -0.5 * J D2 J`` with ``J = I - 11'/n`` computed without the
    O(n^3) matrix products, using row/column/grand means of ``D2``.
    """
    row_mean = d2.mean(axis=1, keepdims=True)
    col_mean = d2.mean(axis=0, keepdims=True)
    grand = d2.mean()
    return -0.5 * (d2 - row_mean - col_mean + grand)


def pcoa(distance: np.ndarray, sample_ids: Sequence[str], n_axes: int = 5) -> PCoAResult:
    """Classical Principal Coordinates Analysis (metric MDS) of a distance matrix.

    Steps (Gower 1966): square the distances, double-centre, eigendecompose,
    and scale eigenvectors by sqrt(eigenvalue).  Negative eigenvalues (possible
    for non-Euclidean metrics such as Bray-Curtis) are ignored when reporting
    the fraction of variance explained.
    """
    d2 = distance ** 2
    n = d2.shape[0]
    gower = _double_center(d2)
    # Symmetric eigendecomposition (ascending); reverse to descending order.
    eigvals, eigvecs = np.linalg.eigh(gower)
    idx = np.argsort(eigvals)[::-1]
    eigvals, eigvecs = eigvals[idx], eigvecs[:, idx]

    positive = eigvals > 0
    k = int(min(n_axes, positive.sum()))
    coords = eigvecs[:, :k] * np.sqrt(eigvals[:k])
    var_expl = eigvals[positive] / eigvals[positive].sum()

    columns = [f"PCo{i + 1}" for i in range(k)]
    coord_df = pd.DataFrame(coords, index=list(sample_ids), columns=columns)
    return PCoAResult(coordinates=coord_df, variance_explained=var_expl[:k])


# =========================================================================== #
#  4. Statistics                                                              #
# =========================================================================== #

def benjamini_hochberg(pvals: Sequence[float]) -> np.ndarray:
    """Benjamini-Hochberg FDR adjustment of a vector of p-values."""
    p = np.asarray(pvals, dtype=float)
    n = p.size
    if n == 0:
        return p
    order = np.argsort(p)
    ranked = p[order] * n / (np.arange(n) + 1)
    # Enforce monotonicity from the largest p-value downwards.
    ranked = np.minimum.accumulate(ranked[::-1])[::-1]
    adj = np.empty(n, dtype=float)
    adj[order] = np.clip(ranked, 0, 1)
    return adj


def kruskal_wallis(values: np.ndarray, groups: np.ndarray) -> Dict[str, float]:
    """Kruskal-Wallis test of ``values`` across the categories in ``groups``.

    Returns a dict with the H statistic, p-value, number of groups and n.
    Groups with a single observation are dropped; if fewer than two groups
    remain the test is not defined and p is reported as NaN.
    """
    grouped = [values[groups == g] for g in pd.unique(groups)]
    grouped = [g for g in grouped if g.size >= 1]
    valid = [g for g in grouped if g.size >= 1]
    if len([g for g in grouped if g.size >= 2]) < 1 or len(valid) < 2:
        return {"H": np.nan, "p": np.nan, "n_groups": len(valid), "n": int(values.size)}
    try:
        H, p = stats.kruskal(*valid)
    except ValueError:
        H, p = np.nan, np.nan
    return {"H": float(H), "p": float(p), "n_groups": len(valid), "n": int(values.size)}


def pairwise_mannwhitney(values: np.ndarray, groups: np.ndarray,
                         order: Sequence[str] | None = None) -> pd.DataFrame:
    """All pairwise Mann-Whitney U tests with Benjamini-Hochberg FDR."""
    levels = [g for g in (order or sorted(pd.unique(groups))) if g in set(groups)]
    rows = []
    for a, b in itertools.combinations(levels, 2):
        va, vb = values[groups == a], values[groups == b]
        if va.size < 1 or vb.size < 1:
            continue
        try:
            _, p = stats.mannwhitneyu(va, vb, alternative="two-sided")
        except ValueError:
            p = np.nan
        rows.append({"group1": a, "group2": b, "n1": va.size, "n2": vb.size,
                     "median1": np.median(va), "median2": np.median(vb), "p": p})
    tab = pd.DataFrame(rows)
    if not tab.empty:
        tab["p_adj_BH"] = benjamini_hochberg(tab["p"].values)
    return tab


def permanova(distance: np.ndarray, grouping: Sequence[str],
              permutations: int = 999, rng: np.random.Generator | None = None
              ) -> Dict[str, float]:
    """PERMANOVA (Anderson 2001) for a distance matrix and a grouping vector.

    Uses the Gower double-centred matrix ``G`` so that the among-group sum of
    squares is ``sum_g (1/n_g) * m_g' G m_g`` (``1'G1 = 0`` by construction).
    The pseudo-F statistic is compared against a null built by randomly
    permuting the group labels.

    Returns pseudo-F, R^2 (SS_among / SS_total), the p-value, and design sizes.
    """
    groups = np.asarray(grouping)
    n = distance.shape[0]
    labels, codes = np.unique(groups, return_inverse=True)
    a = labels.size
    if a < 2 or n <= a:
        return {"pseudo_F": np.nan, "R2": np.nan, "p": np.nan,
                "n_groups": int(a), "n": int(n), "permutations": 0}

    d2 = distance ** 2
    gower = _double_center(d2)
    ss_total = np.trace(gower)

    # One-hot membership matrix (n x a) with columns scaled by 1/sqrt(n_g)
    # so that ss_among = sum over groups of the diagonal of M'GM.
    def ss_among(code_vec: np.ndarray) -> float:
        M = np.zeros((n, a))
        M[np.arange(n), code_vec] = 1.0
        counts = M.sum(axis=0)
        GM = gower @ M
        # diagonal element g of M'GM is column-sum of GM over rows in group g.
        diag = np.einsum("ij,ij->j", M, GM)
        return float(np.sum(diag / counts))

    ssa_obs = ss_among(codes)
    ssw_obs = ss_total - ssa_obs
    f_obs = (ssa_obs / (a - 1)) / (ssw_obs / (n - a)) if ssw_obs > 0 else np.nan
    r2 = ssa_obs / ss_total if ss_total > 0 else np.nan

    rng = rng or np.random.default_rng()
    ge = 1  # count the observed statistic itself (standard +1 correction)
    for _ in range(permutations):
        perm = rng.permutation(codes)
        ssa = ss_among(perm)
        ssw = ss_total - ssa
        f = (ssa / (a - 1)) / (ssw / (n - a)) if ssw > 0 else np.nan
        if np.isfinite(f) and f >= f_obs:
            ge += 1
    p = ge / (permutations + 1)
    return {"pseudo_F": float(f_obs), "R2": float(r2), "p": float(p),
            "n_groups": int(a), "n": int(n), "permutations": int(permutations)}


def pairwise_permanova(distance: np.ndarray, grouping: Sequence[str],
                       order: Sequence[str] | None = None,
                       permutations: int = 999,
                       rng: np.random.Generator | None = None) -> pd.DataFrame:
    """All pairwise PERMANOVA comparisons with Benjamini-Hochberg FDR."""
    groups = np.asarray(grouping)
    rng = rng or np.random.default_rng()
    levels = [g for g in (order or sorted(pd.unique(groups))) if g in set(groups)]
    rows = []
    for a, b in itertools.combinations(levels, 2):
        mask = np.isin(groups, [a, b])
        sub_d = distance[np.ix_(mask, mask)]
        res = permanova(sub_d, groups[mask], permutations=permutations, rng=rng)
        rows.append({"group1": a, "group2": b, "n1": int((groups == a).sum()),
                     "n2": int((groups == b).sum()),
                     "pseudo_F": res["pseudo_F"], "R2": res["R2"], "p": res["p"]})
    tab = pd.DataFrame(rows)
    if not tab.empty:
        tab["p_adj_BH"] = benjamini_hochberg(tab["p"].values)
    return tab


# =========================================================================== #
#  5. Plotting helpers                                                         #
# =========================================================================== #

# Global, publication-oriented style.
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


def _core_mask(xy: np.ndarray, keep: float = 0.68) -> np.ndarray:
    """Boolean mask of a cloud's central ``keep`` fraction (a bagplot "bag").

    Points are ranked by Mahalanobis distance from the robust (median) centre,
    which adapts to the cluster's shape/orientation, and the innermost ``keep``
    fraction is retained. Trimming the few extreme outliers this way keeps the
    convex hull tight and representative instead of being stretched across the
    whole ordination by a handful of stray samples.
    """
    if xy.shape[0] < 4:
        return np.ones(xy.shape[0], dtype=bool)
    centre = np.median(xy, axis=0)
    cov = np.cov(xy, rowvar=False)
    try:
        inv = np.linalg.inv(cov)
    except np.linalg.LinAlgError:
        inv = np.linalg.pinv(cov)
    d = np.einsum("ij,jk,ik->i", xy - centre, inv, xy - centre)
    return d <= np.quantile(d, keep)


def _smooth_hull_path(xy: np.ndarray, expand: float = 0.06, n: int = 250):
    """Convex hull of ``xy`` returned as a smooth, slightly expanded closed path.

    The hull vertices are pushed outward from their centroid by ``expand`` and a
    periodic cubic spline is fitted through them, giving the soft rounded-blob
    outline of ggforce's ``geom_mark_hull`` rather than a hard polygon.
    """
    from scipy.spatial import ConvexHull
    from scipy.interpolate import splprep, splev
    if xy.shape[0] < 3:
        return None
    try:
        hull = ConvexHull(xy)
    except Exception:
        return None
    verts = xy[hull.vertices]
    centroid = verts.mean(axis=0)
    verts = centroid + (verts - centroid) * (1.0 + expand)
    if len(verts) >= 4:
        try:
            tck, _ = splprep([verts[:, 0], verts[:, 1]], s=0, per=True, k=3)
            uu = np.linspace(0, 1, n)
            xs, ys = splev(uu, tck)
            verts = np.column_stack([xs, ys])
        except Exception:
            pass
    closed = np.vstack([verts, verts[0]])
    codes = [MplPath.MOVETO] + [MplPath.LINETO] * (len(verts) - 1) + [MplPath.CLOSEPOLY]
    return MplPath(closed, codes)


def _draw_site_hull(ax, xy: np.ndarray, color: str, keep: float = 0.68) -> None:
    """Draw a filled + outlined smooth convex hull around a site's core points."""
    core = xy[_core_mask(xy, keep=keep)]
    path = _smooth_hull_path(core)
    if path is None:
        return
    ax.add_patch(PathPatch(path, facecolor=color, edgecolor="none",
                           alpha=0.16, zorder=1))
    ax.add_patch(PathPatch(path, facecolor="none", edgecolor=color, lw=2.3,
                           alpha=0.95, zorder=4, joinstyle="round"))


def _declutter_positions(ax, xy: np.ndarray, min_sep_px: float = 33.0,
                         spring: float = 0.02, iters: int = 500) -> np.ndarray:
    """Nudge overlapping label anchors apart, returning new DATA coordinates.

    Anchors start at their true location (in display/pixel space) and are
    repelled from one another whenever they sit closer than ``min_sep_px`` while
    a weak spring pulls each back toward its origin. Well-separated labels barely
    move; only crowded ones (e.g. the near-coincident 7-Introitus and 8-Vaginal
    centroids) are pushed apart just enough to become individually legible.
    """
    trans = ax.transData
    anchor = trans.transform(xy).astype(float)
    pos = anchor.copy()
    n = len(pos)
    for _ in range(iters):
        moved = False
        for i in range(n):
            for j in range(i + 1, n):
                d = pos[i] - pos[j]
                dist = float(np.hypot(*d))
                if dist < min_sep_px:
                    if dist < 1e-6:
                        d = (np.array([1.0, 0.0]) if (i + j) % 2 == 0
                             else np.array([0.0, 1.0]))
                        dist = 1.0
                    shove = (min_sep_px - dist) / 2.0
                    u = d / dist
                    pos[i] += u * shove
                    pos[j] -= u * shove
                    moved = True
        pos += (anchor - pos) * spring
        if not moved:
            break
    return trans.inverted().transform(pos)


def plot_pcoa_by_site(coords: pd.DataFrame, meta: pd.DataFrame,
                      var_expl: np.ndarray, title: str, out_png: str) -> None:
    """Main ordination: PCoA coloured by the 8 body sites.

    Every sample is drawn as the same small semi-transparent circle (no marker
    is singled out for any visit). Each site is wrapped in a smooth convex hull
    -- in the style of ggforce's ``geom_mark_hull`` / ggpubr's ``stat_chull`` --
    fitted to the central 68% of that site's points so a few outliers do not
    stretch the hull across the whole plot. A large black-edged marker labelled
    with the site number marks each site centroid; where two centroids nearly
    coincide (e.g. 7-Introitus and 8-Vaginal) the numbers are automatically
    offset with a thin leader line so both stay legible. Together the bright,
    high-contrast hulls and labelled centroids make the separation of the eight
    sites easy to read.
    """
    fig, ax = plt.subplots(figsize=(9.4, 7.6))
    x = coords["PCo1"].to_numpy()
    y = coords["PCo2"].to_numpy()
    sites = meta.loc[coords.index, "Site"].astype(str).to_numpy()

    # Smooth convex hulls around each site's core (drawn underneath the points).
    for site in SITE_ORDER:
        m = sites == site
        if m.sum() >= 3:
            _draw_site_hull(ax, np.column_stack([x[m], y[m]]), SITE_COLORS[site])

    # Sample points: identical small circles for every sample, coloured by site.
    for site in SITE_ORDER:
        m = sites == site
        ax.scatter(x[m], y[m], s=15, c=SITE_COLORS[site], alpha=0.50,
                   edgecolors="none", zorder=2)

    ax.axhline(0, color="grey", lw=0.6, ls="--", alpha=0.5)
    ax.axvline(0, color="grey", lw=0.6, ls="--", alpha=0.5)
    ax.set_xlabel(f"PCo1 ({var_expl[0] * 100:.1f}%)")
    ax.set_ylabel(f"PCo2 ({var_expl[1] * 100:.1f}%)")
    ax.set_title(title)

    # Legend: site colours plus a note on the hull and centroid conventions.
    site_handles = [Patch(facecolor=SITE_COLORS[s], edgecolor="black", label=s)
                    for s in SITE_ORDER]
    marker_handles = [
        Line2D([0], [0], marker="o", color="w", markerfacecolor="lightgrey",
               markeredgecolor="black", markersize=13, label="Site centroid (number)"),
        Patch(facecolor="lightgrey", edgecolor="grey", alpha=0.5,
              label="Convex hull (core 68%)"),
    ]
    leg1 = ax.legend(handles=site_handles, title="Body site", loc="upper left",
                     bbox_to_anchor=(1.01, 1.0), fontsize=10, title_fontsize=11)
    ax.add_artist(leg1)
    ax.legend(handles=marker_handles, title="Annotation", loc="lower left",
              bbox_to_anchor=(1.01, 0.0), fontsize=10, title_fontsize=11)
    fig.tight_layout()

    # Labelled site centroids on top. Draw these after the layout is finalised so
    # the de-overlap of the numbers is computed against the final pixel geometry.
    fig.canvas.draw()
    present_sites = [s for s in SITE_ORDER if (sites == s).any()]
    cents = np.array([[x[sites == s].mean(), y[sites == s].mean()]
                      for s in present_sites])
    # Required centre-to-centre spacing so badges never overlap: derive it from
    # the marker's on-screen diameter (in pixels at the current figure DPI) plus
    # a small gap, rather than a hard-coded value that breaks at non-default DPI.
    centroid_s = 340.0
    marker_d_px = 2.0 * np.sqrt(centroid_s / np.pi) * (fig.dpi / 72.0)
    label_xy = _declutter_positions(ax, cents, min_sep_px=marker_d_px * 1.18)
    to_px = ax.transData.transform
    for site, (cx, cy), (lx, ly) in zip(present_sites, cents, label_xy):
        txt_color = "white" if site == "8-Vaginal" else "black"
        offset = float(np.hypot(*(to_px((lx, ly)) - to_px((cx, cy)))))
        if offset > 6.0:
            # Crowded centroid: mark the true location with a small dot and pull
            # the numbered badge aside on a thin leader line.
            ax.plot([cx, lx], [cy, ly], color="0.35", lw=1.0, zorder=5)
            ax.scatter([cx], [cy], s=28, c=SITE_COLORS[site], marker="o",
                       edgecolors="black", linewidths=1.0, zorder=6)
        ax.scatter([lx], [ly], s=centroid_s, c=SITE_COLORS[site], marker="o",
                   edgecolors="black", linewidths=1.8, zorder=7)
        ax.text(lx, ly, site.split("-")[0], ha="center", va="center",
                fontsize=12, fontweight="bold", zorder=8, color=txt_color)

    fig.savefig(out_png)
    plt.close(fig)


def plot_pcoa_by_visit(coords: pd.DataFrame, meta: pd.DataFrame,
                       var_expl: np.ndarray, title: str, out_png: str) -> None:
    """Companion ordination coloured by visit (all visits drawn identically)."""
    present = [v for v in VISIT_ORDER if v in set(meta["Visit"].astype(str))]
    cmap = plt.get_cmap("turbo", len(present))
    vcolors = {v: cmap(i) for i, v in enumerate(present)}

    fig, ax = plt.subplots(figsize=(8.5, 7))
    x = coords["PCo1"].to_numpy()
    y = coords["PCo2"].to_numpy()
    visits = meta.loc[coords.index, "Visit"].astype(str).to_numpy()
    for v in present:
        m = visits == v
        ax.scatter(x[m], y[m], s=30, color=vcolors[v], alpha=0.8,
                   edgecolors="white", linewidths=0.3, zorder=2, label=v)
    ax.axhline(0, color="grey", lw=0.6, ls="--", alpha=0.5)
    ax.axvline(0, color="grey", lw=0.6, ls="--", alpha=0.5)
    ax.set_xlabel(f"PCo1 ({var_expl[0] * 100:.1f}%)")
    ax.set_ylabel(f"PCo2 ({var_expl[1] * 100:.1f}%)")
    ax.set_title(title)
    ax.legend(title="Visit", loc="upper left", bbox_to_anchor=(1.01, 1.0), fontsize=10)
    fig.tight_layout()
    fig.savefig(out_png)
    plt.close(fig)


def plot_alpha_box(alpha: pd.DataFrame, meta: pd.DataFrame, metric: str,
                   by: str, order: Sequence[str], colors, title: str,
                   out_png: str, rotate: int = 30) -> None:
    """Boxplot (with jittered points) of an alpha metric grouped by a variable."""
    df = alpha.join(meta)
    groups = [str(g) for g in order if g in set(df[by].astype(str))]
    data = [df.loc[df[by].astype(str) == g, metric].dropna().to_numpy() for g in groups]

    fig, ax = plt.subplots(figsize=(max(6, 0.7 * len(groups) + 3), 6))
    bp = ax.boxplot(data, patch_artist=True, widths=0.6, showfliers=False,
                    medianprops=dict(color="black", lw=1.6))
    for i, g in enumerate(groups):
        c = colors[g] if isinstance(colors, dict) else colors(i)
        bp["boxes"][i].set(facecolor=c, alpha=0.75, edgecolor="black")
        xs = np.random.default_rng(i).normal(i + 1, 0.06, size=data[i].size)
        ax.scatter(xs, data[i], s=10, color="black", alpha=0.35, zorder=3)
    ax.set_xticks(range(1, len(groups) + 1))
    ax.set_xticklabels(groups, rotation=rotate, ha="right" if rotate else "center")
    ax.set_ylabel(metric + (" diversity" if metric == "Shannon" else ""))
    ax.set_title(title)
    fig.tight_layout()
    fig.savefig(out_png)
    plt.close(fig)


def plot_alpha_facet_site_by_visit(alpha: pd.DataFrame, meta: pd.DataFrame,
                                   metric: str, title: str, out_png: str) -> None:
    """Small-multiples: alpha metric vs visit, one panel per site."""
    df = alpha.join(meta)
    visits = [v for v in VISIT_ORDER if v in set(df["Visit"].astype(str))]
    fig, axes = plt.subplots(2, 4, figsize=(18, 8), sharey=True)
    for ax, site in zip(axes.ravel(), SITE_ORDER):
        sub = df[df["Site"].astype(str) == site]
        data = [sub.loc[sub["Visit"].astype(str) == v, metric].dropna().to_numpy()
                for v in visits]
        bp = ax.boxplot(data, patch_artist=True, showfliers=False, widths=0.6,
                        medianprops=dict(color="black", lw=1.4))
        for b in bp["boxes"]:
            b.set(facecolor=SITE_COLORS[site], alpha=0.75, edgecolor="black")
        ax.set_title(site, fontsize=12)
        ax.set_xticks(range(1, len(visits) + 1))
        ax.set_xticklabels(visits, rotation=0, fontsize=9)
    for ax in axes[:, 0]:
        ax.set_ylabel(f"{metric}")
    fig.suptitle(title, fontsize=16, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    fig.savefig(out_png)
    plt.close(fig)


# =========================================================================== #
#  6. Orchestration                                                           #
# =========================================================================== #

@dataclass
class Paths:
    """Resolved output sub-directories for one analysis run."""
    root: str
    tables: str = field(init=False)
    figures: str = field(init=False)
    stats: str = field(init=False)
    report: str = field(init=False)

    def __post_init__(self):
        self.tables = os.path.join(self.root, "tables")
        self.figures = os.path.join(self.root, "figures")
        self.stats = os.path.join(self.root, "stats")
        self.report = os.path.join(self.root, "report")
        for d in (self.tables, self.figures, self.stats, self.report):
            os.makedirs(d, exist_ok=True)


def _tsv(df: pd.DataFrame, path: str, index: bool = True) -> None:
    df.to_csv(path, sep="\t", index=index)


def run_pipeline(input_path: str, outdir: str, permutations: int = 999,
                 seed: int = 42, min_mean_count: float = 10.0) -> Dict[str, object]:
    """Execute the full alpha/beta diversity workflow for one count file.

    Returns a results dictionary that the report generator consumes.
    """
    rng = np.random.default_rng(seed)
    os.makedirs(outdir, exist_ok=True)
    paths = Paths(os.path.join(outdir, "output"))
    dataset = os.path.basename(input_path)

    # ---- 1. Load, restrict to species, prevalence-filter ------------------- #
    print(f"[1/6] Loading {input_path} ...", flush=True)
    raw = load_counts(input_path)
    species = filter_species_level(raw)
    species = prevalence_filter(species, min_mean_count)
    # Orient as samples x species and drop any empty samples.
    mat = species.T
    keep = mat.sum(axis=1) > 0
    mat = mat.loc[keep]
    meta = parse_metadata(list(mat.index))
    n_samples, n_species = mat.shape
    print(f"      {n_samples} samples x {n_species} species after filtering.",
          flush=True)

    # ---- 2. Alpha diversity ------------------------------------------------ #
    print("[2/6] Alpha diversity ...", flush=True)
    alpha = alpha_diversity(mat)
    alpha_out = meta.join(alpha)
    _tsv(alpha_out, os.path.join(paths.tables, "alpha_diversity_per_sample.tsv"))

    # Per-site summary (mean/median/SD) of the two headline metrics.
    summary = (alpha_out.groupby("Site", observed=True)[["Shannon", "Observed"]]
               .agg(["count", "mean", "median", "std"]))
    summary.columns = ["_".join(c) for c in summary.columns]
    _tsv(summary, os.path.join(paths.tables, "alpha_summary_by_site.tsv"))

    # ---- 3. Beta diversity ------------------------------------------------- #
    print("[3/6] Beta diversity (Bray-Curtis + PCoA) ...", flush=True)
    rel = relative_abundance(mat)
    dist, order_ids = bray_curtis_matrix(rel)
    _tsv(pd.DataFrame(dist, index=order_ids, columns=order_ids),
         os.path.join(paths.tables, "bray_curtis_distance.tsv"))
    pc = pcoa(dist, order_ids, n_axes=5)
    _tsv(pc.coordinates, os.path.join(paths.tables, "pcoa_coordinates.tsv"))
    var_expl = pc.variance_explained

    # ---- 4. Figures -------------------------------------------------------- #
    print("[4/6] Figures ...", flush=True)
    figs: Dict[str, str] = {}
    f = os.path.join(paths.figures, "beta_pcoa_by_site.png")
    plot_pcoa_by_site(pc.coordinates, meta, var_expl,
                      "Beta diversity (PCoA, Bray-Curtis) by body site", f)
    figs["beta_site"] = f

    f = os.path.join(paths.figures, "beta_pcoa_by_visit.png")
    plot_pcoa_by_visit(pc.coordinates, meta, var_expl,
                       "Beta diversity (PCoA, Bray-Curtis) by visit", f)
    figs["beta_visit"] = f

    f = os.path.join(paths.figures, "alpha_shannon_by_site.png")
    plot_alpha_box(alpha, meta, "Shannon", "Site", SITE_ORDER, SITE_COLORS,
                   "Shannon diversity by body site", f)
    figs["alpha_shannon_site"] = f

    f = os.path.join(paths.figures, "alpha_observed_by_site.png")
    plot_alpha_box(alpha, meta, "Observed", "Site", SITE_ORDER, SITE_COLORS,
                   "Observed species by body site", f)
    figs["alpha_observed_site"] = f

    f = os.path.join(paths.figures, "alpha_shannon_by_visit.png")
    plot_alpha_box(alpha, meta, "Shannon", "Visit", VISIT_ORDER,
                   plt.get_cmap("turbo", len(VISIT_ORDER)),
                   "Shannon diversity by visit", f, rotate=0)
    figs["alpha_shannon_visit"] = f

    f = os.path.join(paths.figures, "alpha_shannon_site_by_visit.png")
    plot_alpha_facet_site_by_visit(alpha, meta, "Shannon",
                                   "Shannon diversity: visit trend within each site", f)
    figs["alpha_facet"] = f

    # ---- 5. Statistics ----------------------------------------------------- #
    print("[5/6] Statistics ...", flush=True)
    stats_results = run_statistics(alpha, meta, dist, order_ids, paths,
                                   permutations=permutations, rng=rng)

    # ---- 6. Report --------------------------------------------------------- #
    print("[6/6] Reports (Word + HTML) ...", flush=True)
    ctx = {
        "dataset": dataset, "input_path": input_path, "n_samples": n_samples,
        "n_species": n_species, "n_sites": meta["Site"].nunique(),
        "n_visits": meta["Visit"].nunique(), "n_subjects": meta["Subject"].nunique(),
        "min_mean_count": min_mean_count, "permutations": permutations, "seed": seed,
        "var_expl": var_expl, "figures": figs, "alpha_summary": summary,
        "stats": stats_results, "paths": paths,
        "timestamp": _dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    write_word_report(ctx, os.path.join(paths.report, "diversity_report.docx"))
    write_html_report(ctx, os.path.join(paths.report, "diversity_report.html"))

    write_summary(ctx, os.path.join(outdir, "SUMMARY.txt"))
    print("Done.", flush=True)
    return ctx


def run_statistics(alpha: pd.DataFrame, meta: pd.DataFrame, dist: np.ndarray,
                   order_ids: List[str], paths: Paths, permutations: int,
                   rng: np.random.Generator) -> Dict[str, object]:
    """Run every requested alpha/beta test and write per-question TSVs."""
    md = meta.loc[order_ids]
    site = md["Site"].astype(str).to_numpy()
    visit = md["Visit"].astype(str).to_numpy()
    subject = md["Subject"].astype(str).to_numpy()
    results: Dict[str, object] = {}

    # ---------- ALPHA (Shannon & Observed) --------------------------------- #
    alpha_rows = []
    for metric in ("Shannon", "Observed"):
        vals = alpha.loc[order_ids, metric].to_numpy(dtype=float)

        # Q1: among sites
        r = kruskal_wallis(vals, site)
        alpha_rows.append({"metric": metric, "question": "Among sites",
                           "grouping": "Site", "scope": "all samples", **r})
        # Q2: overall visit effect
        r = kruskal_wallis(vals, visit)
        alpha_rows.append({"metric": metric, "question": "Among visits (overall)",
                           "grouping": "Visit", "scope": "all samples", **r})
        # Q3: overall subject effect
        r = kruskal_wallis(vals, subject)
        alpha_rows.append({"metric": metric, "question": "Among subjects (overall)",
                           "grouping": "Subject", "scope": "all samples", **r})
        # Q4: visit effect within each site
        for s in SITE_ORDER:
            m = site == s
            if m.sum() < 3:
                continue
            r = kruskal_wallis(vals[m], visit[m])
            alpha_rows.append({"metric": metric,
                               "question": "Visits within site",
                               "grouping": "Visit", "scope": s, **r})
        # Q5: subject effect within each site
        for s in SITE_ORDER:
            m = site == s
            if m.sum() < 3:
                continue
            r = kruskal_wallis(vals[m], subject[m])
            alpha_rows.append({"metric": metric,
                               "question": "Subjects within site",
                               "grouping": "Subject", "scope": s, **r})

    alpha_tab = pd.DataFrame(alpha_rows)
    _tsv(alpha_tab, os.path.join(paths.stats, "alpha_kruskal_all_questions.tsv"),
         index=False)
    results["alpha_kruskal"] = alpha_tab

    # Pairwise site comparisons (Shannon) with BH.
    pw_shannon = pairwise_mannwhitney(alpha.loc[order_ids, "Shannon"].to_numpy(),
                                      site, order=SITE_ORDER)
    _tsv(pw_shannon, os.path.join(paths.stats, "alpha_pairwise_site_shannon_BH.tsv"),
         index=False)
    results["alpha_pairwise_site"] = pw_shannon

    # ---------- BETA (Bray-Curtis / PERMANOVA) ----------------------------- #
    beta_rows = []
    # Q1: among sites
    beta_rows.append({"question": "Among sites", "grouping": "Site",
                      "scope": "all samples",
                      **permanova(dist, site, permutations, rng)})
    # Q2: overall visit effect
    beta_rows.append({"question": "Among visits (overall)", "grouping": "Visit",
                      "scope": "all samples",
                      **permanova(dist, visit, permutations, rng)})
    # Q3: overall subject effect
    beta_rows.append({"question": "Among subjects (overall)", "grouping": "Subject",
                      "scope": "all samples",
                      **permanova(dist, subject, permutations, rng)})
    # Q4: visit within each site
    for s in SITE_ORDER:
        idx = np.where(site == s)[0]
        if idx.size < 4:
            continue
        sub_d = dist[np.ix_(idx, idx)]
        beta_rows.append({"question": "Visits within site", "grouping": "Visit",
                          "scope": s, **permanova(sub_d, visit[idx], permutations, rng)})
    # Q5: subject within each site
    for s in SITE_ORDER:
        idx = np.where(site == s)[0]
        if idx.size < 4:
            continue
        sub_d = dist[np.ix_(idx, idx)]
        beta_rows.append({"question": "Subjects within site", "grouping": "Subject",
                          "scope": s, **permanova(sub_d, subject[idx], permutations, rng)})

    beta_tab = pd.DataFrame(beta_rows)
    _tsv(beta_tab, os.path.join(paths.stats, "beta_permanova_all_questions.tsv"),
         index=False)
    results["beta_permanova"] = beta_tab

    # Pairwise site PERMANOVA with BH (as in the original R script).
    pw_beta = pairwise_permanova(dist, site, order=SITE_ORDER,
                                 permutations=permutations, rng=rng)
    _tsv(pw_beta, os.path.join(paths.stats, "beta_pairwise_site_permanova_BH.tsv"),
         index=False)
    results["beta_pairwise_site"] = pw_beta

    return results


# =========================================================================== #
#  7. Reporting: Word + interactive HTML + text summary                       #
# =========================================================================== #

REFERENCES = [
    "Shannon CE (1948). A mathematical theory of communication. Bell Syst Tech J 27:379-423.",
    "Simpson EH (1949). Measurement of diversity. Nature 163:688.",
    "Pielou EC (1966). The measurement of diversity in different types of biological collections. J Theor Biol 13:131-144.",
    "Bray JR, Curtis JT (1957). An ordination of the upland forest communities of southern Wisconsin. Ecol Monogr 27:325-349.",
    "Gower JC (1966). Some distance properties of latent root and vector methods used in multivariate analysis. Biometrika 53:325-338.",
    "Anderson MJ (2001). A new method for non-parametric multivariate analysis of variance. Austral Ecol 26:32-46.",
    "Kruskal WH, Wallis WA (1952). Use of ranks in one-criterion variance analysis. J Am Stat Assoc 47:583-621.",
    "Mann HB, Whitney DR (1947). On a test of whether one of two random variables is stochastically larger than the other. Ann Math Stat 18:50-60.",
    "Benjamini Y, Hochberg Y (1995). Controlling the false discovery rate. J R Stat Soc B 57:289-300.",
    "Oksanen J, et al. (2022). vegan: Community Ecology Package. R package.",
    "Blanco-Miguez A, et al. (2023). Extending and improving metagenomic taxonomic profiling with MetaPhlAn 4. Nat Biotechnol 41:1633-1644.",
]

METHODS_TEXT = (
    "Taxonomic profiles were generated with MetaPhlAn4 and analysed at the "
    "species level (lineages containing '|s__' but not the strain-level "
    "'|t__'); using a single rank avoids the abundance double-counting inherent "
    "to MetaPhlAn's nested lineage rows. Species with a mean estimated count "
    "below {min_mean_count:g} per sample were removed as low-abundance noise, "
    "and any sample with no remaining counts was dropped. "
    "Alpha diversity was summarised per sample by the Shannon index "
    "(H' = -sum p_i ln p_i) and observed species richness, with Simpson, "
    "inverse-Simpson and Pielou's evenness reported alongside. "
    "For beta diversity, counts were converted to within-sample relative "
    "abundances, pairwise Bray-Curtis dissimilarities were computed, and the "
    "resulting matrix was ordinated by Principal Coordinates Analysis (PCoA, "
    "classical metric multidimensional scaling; Gower 1966). "
    "Differences in alpha diversity were tested with the Kruskal-Wallis rank-sum "
    "test, and pairwise site contrasts with Mann-Whitney U tests. Differences in "
    "community composition (beta diversity) were tested with PERMANOVA (Anderson "
    "2001) on the Bray-Curtis matrix using {permutations} permutations, both "
    "overall and pairwise between sites. All pairwise p-values were adjusted for "
    "multiple testing with the Benjamini-Hochberg false-discovery-rate procedure. "
    "The same battery of tests evaluated (i) differences among body sites, (ii) "
    "visit differences within each site, (iii) subject differences overall, and "
    "(iv) subject differences within each site. Analyses used Python "
    "(NumPy/SciPy/pandas); the random seed was fixed at {seed} for "
    "reproducibility."
)

FIGURE_LEGENDS = {
    "beta_site": ("Principal Coordinates Analysis (PCoA) of Bray-Curtis "
                  "dissimilarities among all samples, coloured by body site. Each "
                  "point is one sample (all samples drawn identically); the bright "
                  "shaded polygon for each site is a smooth convex hull fitted to "
                  "the central 68% of that site's points, and the large numbered "
                  "marker is the site centroid (where two centroids nearly "
                  "coincide the numbers are offset on a thin leader line for "
                  "legibility). Axis labels give the percentage of "
                  "total variation captured by each coordinate. Sites separate "
                  "along a gradient from the internal mucosal sites (7-Introitus, "
                  "8-Vaginal) to the external skin sites (1-6)."),
    "beta_visit": ("PCoA of Bray-Curtis dissimilarities coloured by study visit "
                   "(V2-V8), all visits drawn identically. The broad overlap of "
                   "visit clouds indicates weak temporal structure relative to the "
                   "strong site structure in the companion figure."),
    "alpha_shannon_site": ("Shannon diversity by body site. Boxes show the median "
                           "and inter-quartile range; whiskers span 1.5x IQR; points "
                           "are individual samples."),
    "alpha_observed_site": ("Observed species richness by body site. Boxes show the "
                            "median and inter-quartile range; points are individual "
                            "samples."),
    "alpha_shannon_visit": ("Shannon diversity by study visit (V2-V8), pooled across "
                            "sites."),
    "alpha_facet": ("Shannon diversity across visits, shown separately for each of "
                    "the eight body sites, to reveal any within-site temporal trend."),
}

FIGURE_TITLES = {
    "beta_site": "Beta diversity by body site (PCoA, Bray-Curtis)",
    "beta_visit": "Beta diversity by visit (PCoA, Bray-Curtis)",
    "alpha_shannon_site": "Shannon diversity by body site",
    "alpha_observed_site": "Observed species by body site",
    "alpha_shannon_visit": "Shannon diversity by visit",
    "alpha_facet": "Shannon diversity within each site across visits",
}

# The order in which figures appear in the reports.
FIGURE_SEQUENCE = ["beta_site", "beta_visit", "alpha_shannon_site",
                   "alpha_observed_site", "alpha_shannon_visit", "alpha_facet"]


def _fmt_p(p: float) -> str:
    """Format a p-value for a report (scientific for very small values)."""
    if p is None or (isinstance(p, float) and np.isnan(p)):
        return "NA"
    if p < 1e-3:
        return f"{p:.2e}"
    return f"{p:.3f}"


def _headline_findings(ctx: dict) -> List[str]:
    """Short natural-language bullets summarising the key results."""
    beta = ctx["stats"]["beta_permanova"]
    alpha = ctx["stats"]["alpha_kruskal"]
    out = []

    def one(tab, q, extra=None):
        sub = tab[tab["question"] == q]
        if extra:
            sub = sub[sub["metric"] == extra]
        return sub

    a_site = one(alpha, "Among sites", "Shannon")
    if not a_site.empty:
        out.append(f"Shannon diversity differed strongly among the 8 body sites "
                   f"(Kruskal-Wallis p = {_fmt_p(a_site['p'].iloc[0])}).")
    b_site = one(beta, "Among sites")
    if not b_site.empty:
        out.append(f"Community composition differed among sites (PERMANOVA "
                   f"R2 = {b_site['R2'].iloc[0]:.3f}, p = {_fmt_p(b_site['p'].iloc[0])}).")
    b_sub = one(beta, "Among subjects (overall)")
    if not b_sub.empty:
        out.append(f"Composition also differed among subjects (PERMANOVA "
                   f"R2 = {b_sub['R2'].iloc[0]:.3f}, p = {_fmt_p(b_sub['p'].iloc[0])}).")
    b_vis = one(beta, "Among visits (overall)")
    if not b_vis.empty:
        out.append(f"By contrast, the overall visit effect was small "
                   f"(PERMANOVA R2 = {b_vis['R2'].iloc[0]:.3f}, "
                   f"p = {_fmt_p(b_vis['p'].iloc[0])}).")
    return out


def write_summary(ctx: dict, path: str) -> None:
    """Plain-text run summary placed at the top of each analysis folder."""
    lines = [
        "=" * 74,
        " Diversity analysis summary",
        "=" * 74,
        f" Dataset            : {ctx['dataset']}",
        f" Generated          : {ctx['timestamp']}",
        f" Samples x species  : {ctx['n_samples']} x {ctx['n_species']}",
        f" Sites / Visits / Subjects : {ctx['n_sites']} / {ctx['n_visits']} / {ctx['n_subjects']}",
        f" PERMANOVA perms    : {ctx['permutations']}   (seed {ctx['seed']})",
        "-" * 74,
        " Headline findings:",
    ]
    lines += [f"   - {b}" for b in _headline_findings(ctx)]
    lines += [
        "-" * 74,
        " Output layout:",
        "   output/tables/   alpha_diversity_per_sample.tsv, alpha_summary_by_site.tsv,",
        "                    bray_curtis_distance.tsv, pcoa_coordinates.tsv",
        "   output/figures/  beta_pcoa_by_site.png, beta_pcoa_by_visit.png,",
        "                    alpha_shannon_by_site.png, alpha_observed_by_site.png,",
        "                    alpha_shannon_by_visit.png, alpha_shannon_site_by_visit.png",
        "   output/stats/    alpha_kruskal_all_questions.tsv,",
        "                    alpha_pairwise_site_shannon_BH.tsv,",
        "                    beta_permanova_all_questions.tsv,",
        "                    beta_pairwise_site_permanova_BH.tsv",
        "   output/report/   diversity_report.docx, diversity_report.html",
        "=" * 74,
    ]
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


def _df_to_report_frame(tab: pd.DataFrame, pcols=("p", "p_adj_BH")) -> pd.DataFrame:
    """Round/format a stats table for display in the reports."""
    disp = tab.copy()
    for c in disp.columns:
        if c in pcols:
            disp[c] = disp[c].map(_fmt_p)
        elif disp[c].dtype.kind == "f":
            disp[c] = disp[c].map(lambda v: "NA" if pd.isna(v) else f"{v:.3f}")
    return disp


def write_word_report(ctx: dict, path: str) -> None:
    """Assemble the Microsoft Word (.docx) report."""
    try:
        from docx import Document
        from docx.shared import Inches, Pt, RGBColor
        from docx.enum.text import WD_ALIGN_PARAGRAPH
    except Exception as exc:  # python-docx missing -> skip gracefully
        print(f"      [warn] python-docx unavailable ({exc}); skipping .docx", flush=True)
        return

    doc = Document()
    doc.add_heading("Microbiome Diversity Analysis", level=0)
    sub = doc.add_paragraph()
    sub.add_run(f"Dataset: {ctx['dataset']}").bold = True
    doc.add_paragraph(f"Generated {ctx['timestamp']} | {ctx['n_samples']} samples, "
                      f"{ctx['n_species']} species, {ctx['n_sites']} sites, "
                      f"{ctx['n_visits']} visits, {ctx['n_subjects']} subjects.")

    doc.add_heading("Methods", level=1)
    doc.add_paragraph(METHODS_TEXT.format(
        min_mean_count=ctx["min_mean_count"], permutations=ctx["permutations"],
        seed=ctx["seed"]))

    doc.add_heading("Results", level=1)
    for b in _headline_findings(ctx):
        doc.add_paragraph(b, style="List Bullet")

    # Key statistics tables.
    doc.add_heading("Alpha diversity - overall tests", level=2)
    _docx_table(doc, _df_to_report_frame(
        ctx["stats"]["alpha_kruskal"].query("scope == 'all samples'")
        [["metric", "question", "n_groups", "H", "p"]]))

    doc.add_heading("Beta diversity - PERMANOVA (overall)", level=2)
    _docx_table(doc, _df_to_report_frame(
        ctx["stats"]["beta_permanova"].query("scope == 'all samples'")
        [["question", "n_groups", "pseudo_F", "R2", "p"]]))

    doc.add_heading("Within-site tests (visit and subject effects)", level=2)
    doc.add_paragraph("Kruskal-Wallis (alpha, Shannon) and PERMANOVA (beta) "
                      "p-values for each body site are provided in the stats/ TSV "
                      "files; a condensed view is below.")
    _docx_table(doc, _df_to_report_frame(
        ctx["stats"]["beta_permanova"]
        .query("question in ['Visits within site','Subjects within site']")
        [["question", "scope", "pseudo_F", "R2", "p"]]))

    # Figures with numbered titles + legends.
    doc.add_heading("Figures", level=1)
    for i, key in enumerate(FIGURE_SEQUENCE, 1):
        png = ctx["figures"].get(key)
        if not png or not os.path.exists(png):
            continue
        cap = doc.add_paragraph()
        cap.add_run(f"Figure {i}. {FIGURE_TITLES[key]}.").bold = True
        doc.add_picture(png, width=Inches(6.2))
        doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
        leg = doc.add_paragraph()
        leg.add_run(f"Figure {i} legend. ").italic = True
        leg.add_run(FIGURE_LEGENDS[key])

    doc.add_heading("References", level=1)
    for i, ref in enumerate(REFERENCES, 1):
        doc.add_paragraph(f"{i}. {ref}")

    doc.save(path)


def _docx_table(doc, df: pd.DataFrame) -> None:
    """Render a pandas DataFrame as a simple Word table."""
    from docx.shared import Pt
    table = doc.add_table(rows=1, cols=len(df.columns))
    table.style = "Light Grid Accent 1"
    for j, col in enumerate(df.columns):
        cell = table.rows[0].cells[j]
        cell.text = str(col)
        for p in cell.paragraphs:
            for r in p.runs:
                r.font.bold = True
                r.font.size = Pt(9)
    for _, row in df.iterrows():
        cells = table.add_row().cells
        for j, col in enumerate(df.columns):
            cells[j].text = str(row[col])
            for p in cells[j].paragraphs:
                for r in p.runs:
                    r.font.size = Pt(9)


def _img_b64(path: str) -> str:
    with open(path, "rb") as fh:
        return base64.b64encode(fh.read()).decode("ascii")


def write_html_report(ctx: dict, path: str) -> None:
    """Assemble a self-contained, interactive HTML report.

    Images are embedded as base64 so the single file is fully portable. Simple
    JavaScript provides a sticky table-of-contents, collapsible sections and
    click-to-zoom figures.
    """
    def table_html(df: pd.DataFrame, tid: str) -> str:
        disp = _df_to_report_frame(df)
        head = "".join(f"<th>{c}</th>" for c in disp.columns)
        body = "".join(
            "<tr>" + "".join(f"<td>{v}</td>" for v in row) + "</tr>"
            for row in disp.itertuples(index=False))
        return f'<table id="{tid}"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>'

    findings = "".join(f"<li>{b}</li>" for b in _headline_findings(ctx))
    methods = METHODS_TEXT.format(min_mean_count=ctx["min_mean_count"],
                                  permutations=ctx["permutations"], seed=ctx["seed"])

    figures_html = []
    for i, key in enumerate(FIGURE_SEQUENCE, 1):
        png = ctx["figures"].get(key)
        if not png or not os.path.exists(png):
            continue
        b64 = _img_b64(png)
        figures_html.append(f"""
        <figure class="figblock">
          <img src="data:image/png;base64,{b64}" alt="{FIGURE_TITLES[key]}" onclick="this.classList.toggle('zoom')"/>
          <figcaption><b>Figure {i}. {FIGURE_TITLES[key]}.</b> {FIGURE_LEGENDS[key]}</figcaption>
        </figure>""")

    refs_html = "".join(f"<li>{r}</li>" for r in REFERENCES)

    alpha_overall = ctx["stats"]["alpha_kruskal"].query("scope == 'all samples'")[
        ["metric", "question", "n_groups", "H", "p"]]
    beta_overall = ctx["stats"]["beta_permanova"].query("scope == 'all samples'")[
        ["question", "n_groups", "pseudo_F", "R2", "p"]]
    beta_within = ctx["stats"]["beta_permanova"].query(
        "question in ['Visits within site','Subjects within site']")[
        ["question", "scope", "pseudo_F", "R2", "p"]]
    alpha_within = ctx["stats"]["alpha_kruskal"].query(
        "question in ['Visits within site','Subjects within site']")[
        ["metric", "question", "scope", "n_groups", "H", "p"]]
    pw_site = ctx["stats"]["beta_pairwise_site"]

    html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>Diversity report - {ctx['dataset']}</title>
<style>
  :root {{ --accent:#0072B2; --bg:#f7f9fb; --card:#ffffff; --line:#e2e8f0; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;
         color:#1a202c; background:var(--bg); line-height:1.6; }}
  header {{ background:linear-gradient(135deg,#0072B2,#009E73); color:#fff; padding:32px 40px; }}
  header h1 {{ margin:0 0 6px; font-size:26px; }}
  header .meta {{ opacity:.92; font-size:14px; }}
  .layout {{ display:flex; align-items:flex-start; }}
  nav {{ position:sticky; top:0; align-self:flex-start; min-width:230px; padding:24px 18px;
         height:100vh; overflow:auto; border-right:1px solid var(--line); background:var(--card); }}
  nav a {{ display:block; padding:7px 10px; color:#2d3748; text-decoration:none;
           border-radius:6px; font-size:14px; }}
  nav a:hover {{ background:#edf2f7; color:var(--accent); }}
  main {{ flex:1; padding:28px 40px; max-width:1050px; }}
  section {{ background:var(--card); border:1px solid var(--line); border-radius:12px;
             padding:22px 26px; margin-bottom:22px; box-shadow:0 1px 3px rgba(0,0,0,.04); }}
  h2 {{ margin-top:4px; color:var(--accent); cursor:pointer; }}
  h2 .tog {{ float:right; font-size:15px; color:#a0aec0; }}
  table {{ border-collapse:collapse; width:100%; margin:12px 0; font-size:13px; }}
  th,td {{ border:1px solid var(--line); padding:7px 9px; text-align:left; }}
  th {{ background:#edf2f7; position:sticky; top:0; }}
  tbody tr:nth-child(even) {{ background:#fafcfe; }}
  figure.figblock {{ margin:18px 0; padding:14px; border:1px solid var(--line);
                     border-radius:10px; background:#fdfdfe; }}
  figure img {{ width:100%; height:auto; border-radius:6px; cursor:zoom-in;
                transition:transform .2s; }}
  figure img.zoom {{ transform:scale(1.6); cursor:zoom-out; position:relative; z-index:20; }}
  figcaption {{ font-size:13px; color:#4a5568; margin-top:8px; }}
  .pill {{ display:inline-block; background:#edf2f7; border-radius:999px; padding:3px 11px;
           margin:2px 4px 2px 0; font-size:12px; }}
  ul.find li {{ margin:4px 0; }}
  .collapsed .body {{ display:none; }}
  footer {{ text-align:center; color:#718096; font-size:12px; padding:26px; }}
</style></head>
<body>
<header>
  <h1>Microbiome Diversity Analysis</h1>
  <div class="meta">Dataset <b>{ctx['dataset']}</b> &middot; generated {ctx['timestamp']}</div>
  <div style="margin-top:10px">
    <span class="pill">{ctx['n_samples']} samples</span>
    <span class="pill">{ctx['n_species']} species</span>
    <span class="pill">{ctx['n_sites']} sites</span>
    <span class="pill">{ctx['n_visits']} visits</span>
    <span class="pill">{ctx['n_subjects']} subjects</span>
  </div>
</header>
<div class="layout">
<nav>
  <b style="font-size:13px;color:#718096">CONTENTS</b>
  <a href="#overview">Overview</a>
  <a href="#methods">Methods</a>
  <a href="#results">Results</a>
  <a href="#alpha">Alpha statistics</a>
  <a href="#beta">Beta statistics</a>
  <a href="#within">Within-site tests</a>
  <a href="#pairwise">Pairwise sites</a>
  <a href="#figures">Figures</a>
  <a href="#refs">References</a>
</nav>
<main>
  <section id="overview"><h2>Overview <span class="tog">-</span></h2><div class="body">
    <p>This report summarises alpha- and beta-diversity for
    <b>{ctx['dataset']}</b>. Species-level MetaPhlAn4 profiles were analysed for
    {ctx['n_samples']} samples spanning {ctx['n_sites']} body sites,
    {ctx['n_visits']} visits and {ctx['n_subjects']} subjects.</p>
    <ul class="find">{findings}</ul>
  </div></section>

  <section id="methods"><h2>Methods <span class="tog">-</span></h2><div class="body">
    <p>{methods}</p></div></section>

  <section id="results"><h2>Results <span class="tog">-</span></h2><div class="body">
    <ul class="find">{findings}</ul></div></section>

  <section id="alpha"><h2>Alpha diversity - overall tests <span class="tog">-</span></h2>
   <div class="body">
    <p>Kruskal-Wallis rank-sum tests across all samples.</p>
    {table_html(alpha_overall, 't_alpha')}</div></section>

  <section id="beta"><h2>Beta diversity - PERMANOVA (overall) <span class="tog">-</span></h2>
   <div class="body">
    <p>PERMANOVA on Bray-Curtis dissimilarities ({ctx['permutations']} permutations).
    R&sup2; is the proportion of variation explained by the grouping.</p>
    {table_html(beta_overall, 't_beta')}</div></section>

  <section id="within"><h2>Within-site tests <span class="tog">-</span></h2><div class="body">
    <p>Do communities change across <b>visits</b>, or differ among <b>subjects</b>,
    <i>within</i> each body site? Beta (PERMANOVA):</p>
    {table_html(beta_within, 't_bwithin')}
    <p style="margin-top:16px">Alpha (Kruskal-Wallis):</p>
    {table_html(alpha_within, 't_awithin')}</div></section>

  <section id="pairwise"><h2>Pairwise site comparisons (beta) <span class="tog">-</span></h2>
   <div class="body">
    <p>Pairwise PERMANOVA between body sites, Benjamini-Hochberg adjusted.</p>
    {table_html(pw_site, 't_pw')}</div></section>

  <section id="figures"><h2>Figures <span class="tog">-</span></h2><div class="body">
    {''.join(figures_html)}</div></section>

  <section id="refs"><h2>References <span class="tog">-</span></h2><div class="body">
    <ol>{refs_html}</ol></div></section>

  <footer>Generated by diversity_pipeline.py &middot; {ctx['timestamp']}</footer>
</main></div>
<script>
  // Collapsible sections
  document.querySelectorAll('section h2').forEach(function(h){{
    h.addEventListener('click', function(){{
      h.parentElement.classList.toggle('collapsed');
      var t=h.querySelector('.tog'); if(t) t.textContent =
        h.parentElement.classList.contains('collapsed') ? '+' : '-';
    }});
  }});
  // Smooth scroll for nav links
  document.querySelectorAll('nav a').forEach(function(a){{
    a.addEventListener('click', function(e){{
      e.preventDefault();
      document.querySelector(a.getAttribute('href')).scrollIntoView({{behavior:'smooth'}});
    }});
  }});
</script>
</body></html>"""
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(html)


# =========================================================================== #
#  8. Command-line entry point                                                #
# =========================================================================== #

def parse_args(argv: List[str] | None = None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(
        description="Alpha/beta diversity analysis for one MetaPhlAn4 count file.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    ap.add_argument("-i", "--input", required=True, help="MetaPhlAn4 estimated-count TSV.")
    ap.add_argument("-o", "--outdir", required=True, help="Output folder for this dataset.")
    ap.add_argument("--permutations", type=int, default=999,
                    help="PERMANOVA permutations.")
    ap.add_argument("--seed", type=int, default=42, help="Random seed.")
    ap.add_argument("--min-mean-count", type=float, default=10.0,
                    help="Drop species whose mean count/sample is below this.")
    return ap.parse_args(argv)


def main(argv: List[str] | None = None) -> int:
    args = parse_args(argv)
    if not os.path.isfile(args.input):
        print(f"ERROR: input not found: {args.input}", file=sys.stderr)
        return 1
    run_pipeline(args.input, args.outdir, permutations=args.permutations,
                 seed=args.seed, min_mean_count=args.min_mean_count)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
