#!/usr/bin/env python3
"""
Mean abundance of each variable (taxon row) per Site x Visit combination.

Input
-----
Tab-delimited RA tables with taxa in ROWS and samples in COLUMNS. Every sample
column header is dot-separated metadata whose first two tokens are the body
Site and the Visit:

    <Site>.<Visit>.<Subject>.....
    P4S8Vaginal.V2.1005.N.NoBV.Y.NotHispanic.Normal.21.Y.P4.FC4.S35.metaphlan4
    |________|  |_|
       Site     Visit

What the code does
------------------
  1. Read a table (taxa in rows, samples in columns).
  2. For each sample column, derive its group key "<Site>.<Visit>"
     (token 1 + token 2 of the header).
  3. For every taxon row, average the values across all samples that share the
     same Site x Visit group (i.e. the mean across subjects for that Site/Visit,
     e.g. P4S8Vaginal.V2, P4S8Vaginal.V3, ...).
  4. Write a TSV: taxa in rows, one column per Site x Visit group, values = mean.

The group columns keep their first-appearance order (each Site block, then its
visits V2..V8), which is the natural order already present in the input header.

Because every input sample column is a relative-abundance profile summing to
~100, each output Site x Visit mean column also sums to ~100 (reported in the
summary as a sanity check).

Output
------
For each input `X.tsv` -> `X.mean_site_visit.tsv` in the output directory, plus
`summary.tsv` (machine-readable) and `summary.txt` (human-readable).

Usage
-----
    python3 mean_site_visit.py                       # default: ./tsv/*.tsv
    python3 mean_site_visit.py -o OUTDIR FILE1 FILE2  # explicit inputs
"""

import argparse
import glob
import io
import os
import sys

import pandas as pd

# ----------------------------- configuration ------------------------------ #
SITE_FIELD = 1     # 1-based token position of the body Site in the header
VISIT_FIELD = 2    # 1-based token position of the Visit in the header
DELIM = "\t"


def group_key(column_name: str) -> str:
    """Return the "<Site>.<Visit>" group key for a sample-column header."""
    tokens = column_name.split(".")
    site = tokens[SITE_FIELD - 1]
    visit = tokens[VISIT_FIELD - 1]
    return f"{site}.{visit}"


def process_file(in_path: str, out_path: str) -> dict:
    """Compute per-(Site x Visit) row means for one file; write the TSV.

    Returns a summary dict describing the input and the grouping result.
    """
    # Guard against any stray carriage returns in the header; keep values as-is.
    with open(in_path, "r", newline="") as fh:
        text = fh.read().replace("\r", "")

    # First column = taxonomy identifier (row index); the rest are samples.
    df = pd.read_csv(io.StringIO(text), sep=DELIM, index_col=0)
    n_taxa, n_samples = df.shape

    # Map every sample column to its Site x Visit group key (aligned by column).
    keys = pd.Series([group_key(c) for c in df.columns], index=df.columns)

    # Mean across the samples of each group, per taxon row.
    # Transpose so samples become the index, group + mean, then transpose back
    # so the result is taxa (rows) x Site.Visit groups (columns).
    # sort=False keeps the groups in first-appearance order (Site block, V2..V8).
    mean_df = df.T.groupby(keys, sort=False).mean().T

    # Preserve the taxonomy column header (e.g. "Genus"/"Species").
    mean_df.index.name = df.index.name

    # Round for a compact, readable table (values are percentages).
    mean_df = mean_df.round(6)
    mean_df.to_csv(out_path, sep=DELIM)

    # --- diagnostics for the summary --------------------------------------- #
    group_sizes = keys.value_counts()                 # samples per group
    col_sums = mean_df.sum(axis=0)                     # per-group column totals
    sites = sorted({k.split(".")[0] for k in keys})
    visits = sorted({k.split(".")[1] for k in keys})

    return {
        "file": os.path.basename(in_path),
        "output": os.path.basename(out_path),
        "taxa_rows": n_taxa,
        "sample_cols_in": n_samples,
        "site_visit_groups": mean_df.shape[1],
        "n_sites": len(sites),
        "n_visits": len(visits),
        "min_samples_per_group": int(group_sizes.min()),
        "max_samples_per_group": int(group_sizes.max()),
        "colsum_min": round(float(col_sums.min()), 4),
        "colsum_max": round(float(col_sums.max()), 4),
        "_sites": sites,
        "_visits": visits,
        "_groups": list(mean_df.columns),
    }


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="*",
                    help="input TSV files (default: ./tsv/*.tsv next to this script)")
    ap.add_argument("-o", "--outdir", default="mean_by_site_visit",
                    help="output directory (default: mean_by_site_visit)")
    ap.add_argument("--summary", default=None,
                    help="machine-readable summary TSV (default: <outdir>/summary.tsv)")
    ap.add_argument("--summary-txt", default=None,
                    help="human-readable summary (default: <outdir>/summary.txt)")
    args = ap.parse_args()

    here = os.path.dirname(os.path.abspath(__file__))
    inputs = args.inputs or sorted(glob.glob(os.path.join(here, "tsv", "*.tsv")))
    if not inputs:
        print("No input .tsv files found.", file=sys.stderr)
        return 1

    os.makedirs(args.outdir, exist_ok=True)
    summary_tsv = args.summary or os.path.join(args.outdir, "summary.tsv")
    summary_txt = args.summary_txt or os.path.join(args.outdir, "summary.txt")

    rows = []
    for in_path in inputs:
        base = os.path.basename(in_path)
        stem = base[:-4] if base.endswith(".tsv") else base
        out_path = os.path.join(args.outdir, stem + ".mean_site_visit.tsv")
        info = process_file(in_path, out_path)
        rows.append(info)
        print(f"[ok] {info['file']}: {info['sample_cols_in']} samples -> "
              f"{info['site_visit_groups']} Site x Visit means "
              f"({info['n_sites']} sites x {info['n_visits']} visits, "
              f"{info['min_samples_per_group']}-{info['max_samples_per_group']} "
              f"samples/group) -> {out_path}")

    # ---- machine-readable summary (TSV) ---- #
    cols = ["file", "output", "taxa_rows", "sample_cols_in", "site_visit_groups",
            "n_sites", "n_visits", "min_samples_per_group", "max_samples_per_group",
            "colsum_min", "colsum_max"]
    with open(summary_tsv, "w") as sfh:
        sfh.write(DELIM.join(cols) + "\n")
        for info in rows:
            sfh.write(DELIM.join(str(info[c]) for c in cols) + "\n")
    print(f"\nSummary (TSV) written to {summary_tsv}")

    # ---- human-readable summary ---- #
    with open(summary_txt, "w") as tfh:
        tfh.write("Mean abundance per Site x Visit combination\n")
        tfh.write("=" * 44 + "\n\n")
        tfh.write("What the code does:\n")
        tfh.write("  1. Read each RA table (taxa in rows, samples in columns).\n")
        tfh.write("  2. Group sample columns by '<Site>.<Visit>' (tokens 1 & 2\n")
        tfh.write("     of each dot-separated header).\n")
        tfh.write("  3. For each taxon, average across the subjects in each group.\n")
        tfh.write("  4. Write taxa x (Site.Visit) mean table as a TSV.\n\n")
        for info in rows:
            tfh.write("-" * 44 + "\n")
            tfh.write("Input : %s\n" % info["file"])
            tfh.write("Output: %s\n" % info["output"])
            tfh.write("Taxa (rows)            : %d\n" % info["taxa_rows"])
            tfh.write("Sample columns in      : %d\n" % info["sample_cols_in"])
            tfh.write("Site x Visit groups    : %d (%d sites x %d visits)\n"
                      % (info["site_visit_groups"], info["n_sites"], info["n_visits"]))
            tfh.write("Samples per group      : %d-%d\n"
                      % (info["min_samples_per_group"], info["max_samples_per_group"]))
            tfh.write("Column sum (sanity ~100): %.4f - %.4f\n"
                      % (info["colsum_min"], info["colsum_max"]))
            tfh.write("Sites  : %s\n" % ", ".join(info["_sites"]))
            tfh.write("Visits : %s\n" % ", ".join(info["_visits"]))
            tfh.write("Group columns (in order):\n")
            for g in info["_groups"]:
                tfh.write("    %s\n" % g)
            tfh.write("\n")
    print(f"Summary (text) written to {summary_txt}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
