#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ra_site_visit_stats.py
======================

Per-species site x visit statistics for a MetaPhlAn4 **relative-abundance**
(``.RA``) table from the female intimate-skin microbiome study
(8 body sites x 7 visits x N subjects).

INPUT
-----
A tab-separated matrix with:

    * row 1  : header. First cell ``Species``; every other cell is a sample
               name encoded as ``SITE.VISIT.SUBJECT.<...other metadata...>``,
               e.g. ``P4S7Introitus.V2.1002.Y.NoBV.N.NotHispanic.....metaphlan4``
    * col 1  : species (full taxonomy string)
    * body   : numeric relative abundances (0-100), one value per sample.

The three tokens that matter are the **first three** dot-separated fields of
every sample name:

    field 1 = SITE     (8 body sites, e.g. P4S7Introitus, S1MonsPubis, ...)
    field 2 = VISIT    (V2 .. V8)
    field 3 = SUBJECT  (4-digit subject id, e.g. 1002)

WHAT THIS SCRIPT COMPUTES (one row per species)
-----------------------------------------------
1. MEAN and STANDARD ERROR for every SITE x VISIT combination
       * mean = arithmetic mean of the abundances of that site+visit
       * SE   = sample standard deviation (ddof=1) / sqrt(n)   [pandas .sem]
       * 8 sites x 7 visits = 56 mean columns + 56 SE columns.

2. PAIRED WILCOXON signed-rank p-value, computed WITHIN EACH SITE, comparing
   the reference visit **V3** against every other visit **V2, V4, V5, V6, V7**.
       * Samples are paired by SUBJECT: only subjects that have a sample in
         BOTH V3 and the comparison visit (for that site) are used.
       * 8 sites x 5 comparisons = 40 p-value columns.

3. KRUSKAL-WALLIS p-value testing, for every species, whether abundance
   differs AMONG the 8 body sites (all visits pooled).
       * 1 p-value column per species.

OUTPUT (written into --outdir)
------------------------------
    <stem>.site_visit_stats.tsv   one row per species; columns, in order:
                                   mean.* , SE.* , KruskalWallis.p.site ,
                                   pairedWilcox.p.*
    summary.txt                    human-readable run report (methods, sizes,
                                   pairing sample sizes, significant-hit counts)
    summary.tsv                    tidy per-test summary table

Missing / undefined results are written as ``NA``:
    * SE  when a site+visit has < 2 samples,
    * paired Wilcoxon when there are 0 usable pairs or all paired
      differences are zero,
    * Kruskal-Wallis when fewer than 2 sites have data or all values are equal.

Usage
-----
    python3 ra_site_visit_stats.py --input <file.RA> --outdir <folder>

Dependencies: numpy, pandas, scipy  (no compiled R packages needed).
Author: generated for the 6Fem line-plot statistics task.
"""

from __future__ import annotations

import argparse
import os
import sys
import warnings

import numpy as np
import pandas as pd
from scipy.stats import kruskal, wilcoxon

# --------------------------------------------------------------------------- #
# Study design constants
# --------------------------------------------------------------------------- #
VISITS = ["V2", "V3", "V4", "V5", "V6", "V7", "V8"]  # all visits (for mean/SE)
REFERENCE_VISIT = "V3"                                 # paired-test reference
COMPARISON_VISITS = ["V2", "V4", "V5", "V6", "V7"]     # V3 is compared to these


# --------------------------------------------------------------------------- #
# I/O and metadata helpers
# --------------------------------------------------------------------------- #
def load_table(path: str) -> pd.DataFrame:
    """Read the .RA table; species become the row index, samples the columns."""
    df = pd.read_csv(path, sep="\t", index_col=0)
    df.index.name = "Species"
    # Coerce everything to float; the input is already numeric but this guards
    # against stray blanks and makes NaN handling explicit.
    df = df.apply(pd.to_numeric, errors="coerce")
    return df


def sample_metadata(columns) -> pd.DataFrame:
    """Split each sample name into its site / visit / subject tokens."""
    recs = []
    for c in columns:
        parts = str(c).split(".")
        recs.append((parts[0], parts[1], parts[2]))
    meta = pd.DataFrame(recs, columns=["site", "visit", "subject"], index=columns)
    return meta


def ordered_sites(meta: pd.DataFrame) -> list[str]:
    """Return the site names in their first-appearance order (stable, readable)."""
    seen = []
    for s in meta["site"]:
        if s not in seen:
            seen.append(s)
    return seen


# --------------------------------------------------------------------------- #
# Statistics
# --------------------------------------------------------------------------- #
def paired_wilcoxon_p(a: np.ndarray, b: np.ndarray) -> float:
    """
    Two-sided paired Wilcoxon signed-rank p-value for paired vectors a, b.

    Returns NaN when the test is undefined (no usable pairs, or all paired
    differences equal zero -- common with sparse microbiome data).
    """
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    ok = ~(np.isnan(a) | np.isnan(b))
    a, b = a[ok], b[ok]
    if a.size < 1 or np.all(a - b == 0):
        return np.nan
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")  # silence exact->approx notices
            _, p = wilcoxon(a, b)             # paired signed-rank
        return float(p)
    except ValueError:
        return np.nan


def kruskal_site_p(groups: list[np.ndarray]) -> float:
    """
    Kruskal-Wallis p-value across site groups (each group = one site's values).

    Returns NaN when fewer than two non-empty groups exist or every value is
    identical (Kruskal-Wallis is undefined in that case).
    """
    groups = [np.asarray(g, dtype=float) for g in groups]
    groups = [g[~np.isnan(g)] for g in groups]
    groups = [g for g in groups if g.size > 0]
    if len(groups) < 2:
        return np.nan
    try:
        _, p = kruskal(*groups)
        return float(p)
    except ValueError:  # e.g. all numbers identical
        return np.nan


# --------------------------------------------------------------------------- #
# Core computation
# --------------------------------------------------------------------------- #
def compute_stats(df: pd.DataFrame, meta: pd.DataFrame):
    """
    Build the per-species statistics table.

    Returns
    -------
    out        : DataFrame (species x result-columns) in the requested order.
    pair_sizes : dict {(site, visit): n_pairs} number of paired subjects used.
    site_sizes : dict {site: n_samples} used by the Kruskal-Wallis test.
    """
    sites = ordered_sites(meta)
    species = df.index

    # ---- 1. mean & SE per site x visit ----------------------------------- #
    mean_block: dict[str, pd.Series] = {}
    se_block: dict[str, pd.Series] = {}
    for site in sites:
        for visit in VISITS:
            cols = meta.index[(meta["site"] == site) & (meta["visit"] == visit)]
            sub = df[cols]
            mean_block[f"mean.{site}.{visit}"] = sub.mean(axis=1)
            # pandas .sem == std(ddof=1)/sqrt(n); NaN when n < 2.
            se_block[f"SE.{site}.{visit}"] = sub.sem(axis=1)

    # ---- 2. Kruskal-Wallis across the 8 sites (visits pooled) ------------ #
    site_cols = {site: meta.index[meta["site"] == site] for site in sites}
    site_mat = {site: df[site_cols[site]].to_numpy() for site in sites}  # sp x n
    site_sizes = {site: len(site_cols[site]) for site in sites}

    kruskal_p = np.empty(len(species), dtype=float)
    for i in range(len(species)):
        kruskal_p[i] = kruskal_site_p([site_mat[site][i] for site in sites])
    kruskal_series = pd.Series(kruskal_p, index=species, name="KruskalWallis.p.site")

    # ---- 3. paired Wilcoxon V3 vs {V2,V4,V5,V6,V7} within each site ------ #
    def subject_to_col(site: str, visit: str) -> dict:
        sel = meta[(meta["site"] == site) & (meta["visit"] == visit)]
        return dict(zip(sel["subject"], sel.index))

    wilcox_block: dict[str, pd.Series] = {}
    pair_sizes: dict[tuple, int] = {}
    for site in sites:
        ref_map = subject_to_col(site, REFERENCE_VISIT)
        for visit in COMPARISON_VISITS:
            cmp_map = subject_to_col(site, visit)
            common = sorted(set(ref_map) & set(cmp_map))
            colname = f"pairedWilcox.p.{site}.{REFERENCE_VISIT}vs{visit}"
            pair_sizes[(site, visit)] = len(common)
            if not common:
                wilcox_block[colname] = pd.Series(np.nan, index=species)
                continue
            A = df[[ref_map[s] for s in common]].to_numpy()  # species x pairs
            B = df[[cmp_map[s] for s in common]].to_numpy()
            pvals = np.array(
                [paired_wilcoxon_p(A[i], B[i]) for i in range(len(species))]
            )
            wilcox_block[colname] = pd.Series(pvals, index=species)

    # ---- assemble output in requested column order ----------------------- #
    # Build every column first, then concatenate once (avoids the pandas
    # "highly fragmented DataFrame" performance warning).
    ordered: dict[str, pd.Series] = {}
    ordered.update(mean_block)                       # 56 mean columns
    ordered.update(se_block)                         # 56 SE columns
    ordered["KruskalWallis.p.site"] = kruskal_series  # 1 Kruskal column
    ordered.update(wilcox_block)                     # 40 paired-Wilcoxon columns
    out = pd.concat(ordered, axis=1)
    out.index.name = "Species"
    return out, pair_sizes, site_sizes


# --------------------------------------------------------------------------- #
# Reporting
# --------------------------------------------------------------------------- #
def _count_sig(series: pd.Series, alpha: float = 0.05) -> tuple[int, int]:
    """Return (n_tested, n_significant) for a p-value series."""
    vals = series.dropna()
    return int(vals.size), int((vals < alpha).sum())


def write_summaries(out: pd.DataFrame, meta: pd.DataFrame, pair_sizes: dict,
                    site_sizes: dict, input_path: str, outdir: str,
                    alpha: float = 0.05) -> None:
    """Write summary.txt (narrative) and summary.tsv (tidy per-test table)."""
    sites = ordered_sites(meta)
    n_species = out.shape[0]
    n_samples = meta.shape[0]
    n_subjects = meta["subject"].nunique()

    # ---- tidy per-test summary (summary.tsv) ----------------------------- #
    rows = []
    n_tested, n_sig = _count_sig(out["KruskalWallis.p.site"], alpha)
    rows.append(dict(test="KruskalWallis", site="ALL_8_SITES",
                     comparison="among_sites(pooled_visits)",
                     n=sum(site_sizes.values()),
                     n_species_tested=n_tested,
                     n_species_p_lt_alpha=n_sig))
    for site in sites:
        for visit in COMPARISON_VISITS:
            col = f"pairedWilcox.p.{site}.{REFERENCE_VISIT}vs{visit}"
            nt, ns = _count_sig(out[col], alpha)
            rows.append(dict(test="pairedWilcoxon", site=site,
                             comparison=f"{REFERENCE_VISIT}vs{visit}",
                             n=pair_sizes[(site, visit)],
                             n_species_tested=nt,
                             n_species_p_lt_alpha=ns))
    summ = pd.DataFrame(rows, columns=["test", "site", "comparison", "n",
                                       "n_species_tested", "n_species_p_lt_alpha"])
    summ.to_csv(os.path.join(outdir, "summary.tsv"), sep="\t", index=False)

    # ---- narrative summary (summary.txt) --------------------------------- #
    lines = []
    lines.append("=" * 74)
    lines.append(" RA site x visit statistics — run summary")
    lines.append("=" * 74)
    lines.append(f"Input file      : {os.path.abspath(input_path)}")
    lines.append(f"Output folder   : {os.path.abspath(outdir)}")
    lines.append("")
    lines.append(f"Species (rows)  : {n_species}")
    lines.append(f"Samples (cols)  : {n_samples}")
    lines.append(f"Subjects        : {n_subjects}")
    lines.append(f"Sites ({len(sites)})       : {', '.join(sites)}")
    lines.append(f"Visits ({len(VISITS)})      : {', '.join(VISITS)}")
    lines.append("")
    lines.append("METHODS")
    lines.append("-" * 74)
    lines.append("* mean / SE : per SITE x VISIT; SE = sd(ddof=1)/sqrt(n) "
                 "(NA when n<2).")
    lines.append("* Paired Wilcoxon signed-rank test: within each site, "
                 f"{REFERENCE_VISIT} vs each of "
                 f"{', '.join(COMPARISON_VISITS)}; samples paired by subject "
                 "(only subjects present in both visits).")
    lines.append("* Kruskal-Wallis test: per species, abundance differences "
                 "AMONG the 8 body sites (all visits pooled).")
    lines.append("* Undefined tests are reported as NA. No multiple-testing "
                 "correction is applied; raw p-values are reported.")
    lines.append("")
    lines.append("PAIRED-SUBJECT SAMPLE SIZES  (n subject-pairs per site x comparison)")
    lines.append("-" * 74)
    header = "site".ljust(20) + "".join(
        f"{REFERENCE_VISIT}v{v}".rjust(8) for v in COMPARISON_VISITS)
    lines.append(header)
    for site in sites:
        row = site.ljust(20) + "".join(
            f"{pair_sizes[(site, v)]:>8d}" for v in COMPARISON_VISITS)
        lines.append(row)
    lines.append("")
    lines.append(f"SIGNIFICANT RESULTS  (raw p < {alpha})")
    lines.append("-" * 74)
    nt, ns = _count_sig(out["KruskalWallis.p.site"], alpha)
    lines.append(f"Kruskal-Wallis (site differences): {ns}/{nt} species significant.")
    tot_t = tot_s = 0
    for site in sites:
        for visit in COMPARISON_VISITS:
            col = f"pairedWilcox.p.{site}.{REFERENCE_VISIT}vs{visit}"
            t, s = _count_sig(out[col], alpha)
            tot_t += t
            tot_s += s
    lines.append(f"Paired Wilcoxon (all site x comparison columns): "
                 f"{tot_s}/{tot_t} species-tests significant.")
    lines.append("See summary.tsv for the per-test breakdown.")
    lines.append("")

    with open(os.path.join(outdir, "summary.txt"), "w") as fh:
        fh.write("\n".join(lines) + "\n")


# --------------------------------------------------------------------------- #
# Entry point
# --------------------------------------------------------------------------- #
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description="Per-species site x visit mean/SE, paired Wilcoxon "
                    "(V3 vs others) and Kruskal-Wallis (site differences) for a "
                    "MetaPhlAn4 relative-abundance (.RA) table.")
    ap.add_argument("--input", required=True, help="input .RA tab-separated file")
    ap.add_argument("--outdir", default=".", help="output folder (default: .)")
    ap.add_argument("--alpha", type=float, default=0.05,
                    help="significance threshold for the summary counts")
    args = ap.parse_args(argv)

    os.makedirs(args.outdir, exist_ok=True)

    df = load_table(args.input)
    meta = sample_metadata(df.columns)

    out, pair_sizes, site_sizes = compute_stats(df, meta)

    stem = os.path.basename(args.input)
    if stem.endswith(".RA"):
        stem = stem[:-3]
    out_tsv = os.path.join(args.outdir, f"{stem}.site_visit_stats.tsv")
    out.to_csv(out_tsv, sep="\t", na_rep="NA", float_format="%.6g")

    write_summaries(out, meta, pair_sizes, site_sizes,
                    args.input, args.outdir, alpha=args.alpha)

    print(f"[ra_site_visit_stats] input   : {args.input}")
    print(f"[ra_site_visit_stats] species : {out.shape[0]}")
    print(f"[ra_site_visit_stats] columns : {out.shape[1]} "
          "(56 mean + 56 SE + 1 Kruskal + 40 paired-Wilcoxon)")
    print(f"[ra_site_visit_stats] wrote   : {out_tsv}")
    print(f"[ra_site_visit_stats] wrote   : {os.path.join(args.outdir, 'summary.txt')}")
    print(f"[ra_site_visit_stats] wrote   : {os.path.join(args.outdir, 'summary.tsv')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
