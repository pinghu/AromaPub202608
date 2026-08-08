#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
correlation_cross_site.py
=========================

Cross-body-site correlation analysis for the wide ``combined.*.data`` matrices.

Question answered
-----------------
For **every measurement (row)** and **every unordered pair of the 8 body sites**
(Introitus, Vaginal, MonsPubis, BikiniLegCrease, OutLabiaMajora, OutLabiaMinora,
Perineum, Perianal), do the measured values co-vary between the two sites?

To compare two sites fairly we only use samples that come from the **same
subject** and the **same visit**, i.e. we *pair* a site-1 sample with a site-2
sample when they share ``(subject ID, visit)``.  For each measurement we then
correlate the two paired vectors with BOTH Spearman and Pearson.

Data layout
-----------
``combined.*.data`` is a tab-separated matrix::

    Category__name <TAB> col_title_1 <TAB> col_title_2 <TAB> ...
    measurement_1  <TAB> value       <TAB> value       <TAB> ...
    measurement_2  <TAB> value       <TAB> value       <TAB> ...

* The first column (``Category__name``) holds the measurement names and is the
  row index.
* Every other column header is a dot-separated sample title, e.g.::

        P4S7Introitus.V2.1002.Y.NoBV.N.NotHispanic.Overweight.28.Y.P4.FC2.S62
        |-----------| |  |
        site token    |  +-- subject ID  (field index 2)
                      +----- visit V2..V8 (field index 1)

  So field 0 = site token, field 1 = visit, field 2 = subject ID.

Reporting rule (what gets written out)
--------------------------------------
A measurement / site-pair result is written **only** when it passes ALL of:

  1. Spearman and Pearson agree in DIRECTION -> both rho > 0, or both rho < 0.
  2. Spearman p-value <= alpha   (default alpha = 0.05).
  3. Pearson  p-value <= alpha   (default alpha = 0.05).

Output (one TSV per input file) has the columns::

    measurement  site1  site2  matched_samples
    spearman_rho  pearson_rho  spearman_p  pearson_p

Usage
-----
    # Analyse the three project files (defaults):
    python3 correlation_cross_site.py

    # Analyse specific files with a custom significance threshold:
    python3 correlation_cross_site.py combined.22.data --alpha 0.05

    python3 correlation_cross_site.py --help
"""

import argparse
import os
import re
import sys
import warnings
from itertools import combinations

import numpy as np
import pandas as pd
from scipy.stats import pearsonr, spearmanr

# The three project matrices analysed when no input file is given on the CLI.
DEFAULT_INPUTS = [
    "combined.19no1004_1001_1012.data",
    "combined.21no1004.data",
    "combined.22.data",
]

# A sample title starts with a position code (P4S7, P4S8, S1 .. S6) glued to a
# readable site name.  This regex strips that leading code so, e.g.,
# "P4S7Introitus" -> "Introitus" and "S1MonsPubis" -> "MonsPubis".
SITE_CODE_RE = re.compile(r"^(P4)?S\d+")


def friendly_site(site_token):
    """Return a clean site name for output ('P4S8Vaginal' -> 'Vaginal')."""
    return SITE_CODE_RE.sub("", site_token)


def parse_sample_columns(columns):
    """
    Split each data column title into its ``(site, visit, subject)`` fields.

    Returns
    -------
    dict : column_name -> (site_token, visit, subject)
        Columns whose title has fewer than 3 dotted fields (e.g. the
        ``Category__name`` index, which pandas already removed) are ignored.
    """
    parsed = {}
    for col in columns:
        fields = col.split(".")
        if len(fields) < 3:
            continue  # not a sample title
        site, visit, subject = fields[0], fields[1], fields[2]
        parsed[col] = (site, visit, subject)
    return parsed


def analyze_file(in_path, out_path, alpha=0.05, min_samples=3):
    """
    Run the cross-site correlation analysis for a single input matrix.

    Parameters
    ----------
    in_path : str   path to a combined.*.data TSV matrix.
    out_path : str  path of the TSV result file to write.
    alpha : float   significance threshold applied to BOTH p-values.
    min_samples : int  minimum number of matched sample pairs required before a
                       site-pair is tested (a correlation needs at least 3).

    Returns
    -------
    dict : small summary (counts) used to build the run summary report.
    """
    # --- Load the wide matrix; first column becomes the row index -----------
    df = pd.read_csv(in_path, sep="\t", index_col=0)
    measurements = df.index.to_numpy()
    # One float matrix we can slice quickly by column position.
    data = df.to_numpy(dtype=float)
    col_pos = {col: i for i, col in enumerate(df.columns)}

    # --- Group columns by body site, keyed by their (subject, visit) --------
    # site_token -> { (subject, visit): column_name }
    site_samples = {}
    for col, (site, visit, subject) in parse_sample_columns(df.columns).items():
        site_samples.setdefault(site, {})[(subject, visit)] = col

    sites = sorted(site_samples)  # deterministic site order (8 tokens)

    results = []            # rows that pass the reporting rule
    pairs_tested = 0        # site-pairs that had enough matched samples

    # --- Every unordered pair of body sites --------------------------------
    for s1, s2 in combinations(sites, 2):
        # Matched samples = (subject, visit) keys present at BOTH sites.
        matched_keys = sorted(set(site_samples[s1]) & set(site_samples[s2]))
        if len(matched_keys) < min_samples:
            continue
        pairs_tested += 1

        # Column positions for the two sites, aligned by matched key order.
        cols1 = [col_pos[site_samples[s1][k]] for k in matched_keys]
        cols2 = [col_pos[site_samples[s2][k]] for k in matched_keys]

        # Aligned sub-matrices: rows = measurements, columns = matched samples.
        m1 = data[:, cols1]
        m2 = data[:, cols2]
        n_matched = len(matched_keys)

        # A constant vector (e.g. all-zero measurement) has no defined
        # correlation, so skip rows that do not vary at BOTH sites.
        varies = (m1.max(axis=1) > m1.min(axis=1)) & \
                 (m2.max(axis=1) > m2.min(axis=1))

        for i in np.nonzero(varies)[0]:
            x, y = m1[i], m2[i]
            spearman_rho, spearman_p = spearmanr(x, y)
            pearson_rho, pearson_p = pearsonr(x, y)

            # Guard against any NaN result before applying the rule.
            if np.isnan(spearman_rho) or np.isnan(pearson_rho):
                continue

            # Rule: same direction AND both correlations significant.
            same_direction = (spearman_rho > 0 and pearson_rho > 0) or \
                             (spearman_rho < 0 and pearson_rho < 0)
            if same_direction and spearman_p <= alpha and pearson_p <= alpha:
                results.append((
                    measurements[i], friendly_site(s1), friendly_site(s2),
                    n_matched, spearman_rho, pearson_rho, spearman_p, pearson_p,
                ))

    # Sort for readability: by site pair, then most-significant first.
    results.sort(key=lambda r: (r[1], r[2], r[6]))

    # --- Write the TSV result file -----------------------------------------
    header = ["measurement", "site1", "site2", "matched_samples",
              "spearman_rho", "pearson_rho", "spearman_p", "pearson_p"]
    with open(out_path, "w") as fh:
        fh.write("\t".join(header) + "\n")
        for meas, a, b, n, srho, prho, sp, pp in results:
            fh.write("%s\t%s\t%s\t%d\t%.6g\t%.6g\t%.6g\t%.6g\n"
                     % (meas, a, b, n, srho, prho, sp, pp))

    return {
        "input": in_path,
        "output": out_path,
        "n_sites": len(sites),
        "n_measurements": len(measurements),
        "pairs_tested": pairs_tested,
        "n_results": len(results),
    }


def write_summary(summary_path, runs, alpha, min_samples):
    """Write a short, human-readable report covering every processed file."""
    with open(summary_path, "w") as fh:
        fh.write("Cross-body-site correlation analysis — summary\n")
        fh.write("=" * 60 + "\n\n")
        fh.write("Pairing        : samples matched by identical (subject ID, visit)\n")
        fh.write("Correlations   : Spearman rho and Pearson r per measurement/site-pair\n")
        fh.write("Reporting rule : both rho same sign (both + or both -) AND\n")
        fh.write("                 spearman_p <= %s AND pearson_p <= %s\n" % (alpha, alpha))
        fh.write("Min matched n  : %d\n\n" % min_samples)
        for r in runs:
            fh.write("-" * 60 + "\n")
            fh.write("Input          : %s\n" % r["input"])
            fh.write("Output (TSV)   : %s\n" % r["output"])
            fh.write("Body sites     : %d  ->  %d site-pairs tested\n"
                     % (r["n_sites"], r["pairs_tested"]))
            fh.write("Measurements   : %d\n" % r["n_measurements"])
            fh.write("Reported hits  : %d\n" % r["n_results"])
        fh.write("-" * 60 + "\n")


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Cross-body-site Spearman/Pearson correlation analysis.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "inputs", nargs="*", default=DEFAULT_INPUTS,
        help="Input combined.*.data matrix/matrices (TSV).",
    )
    parser.add_argument(
        "--alpha", type=float, default=0.05,
        help="Significance threshold applied to BOTH p-values.",
    )
    parser.add_argument(
        "--min-samples", type=int, default=3,
        help="Minimum matched sample pairs required to test a site-pair.",
    )
    parser.add_argument(
        "--summary", default="correlation_summary.txt",
        help="Path of the run summary report to write.",
    )
    args = parser.parse_args(argv)

    # scipy warns on the rare degenerate input; we already skip those rows, so
    # keep the log clean.
    warnings.filterwarnings("ignore")

    runs = []
    for in_path in args.inputs:
        if not os.path.isfile(in_path):
            sys.stderr.write("WARNING: skipping missing file: %s\n" % in_path)
            continue
        # Result name: "<base without .data>.cross_site_corr.tsv"
        base = in_path[:-5] if in_path.endswith(".data") else in_path
        out_path = base + ".cross_site_corr.tsv"
        print("Analysing %s -> %s" % (in_path, out_path))
        summary = analyze_file(in_path, out_path,
                               alpha=args.alpha, min_samples=args.min_samples)
        print("  sites=%d  pairs=%d  measurements=%d  reported=%d"
              % (summary["n_sites"], summary["pairs_tested"],
                 summary["n_measurements"], summary["n_results"]))
        runs.append(summary)

    if runs:
        write_summary(args.summary, runs, args.alpha, args.min_samples)
        print("Summary written to %s" % args.summary)


if __name__ == "__main__":
    main()
