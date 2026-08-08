#!/usr/bin/env python3
"""
Filter and summarise *.rearranged relative-abundance tables.

For each input file (taxa in rows, samples in columns, every sample column
summing to 100):

  1. Compute each row's mean abundance across all sample columns.
  2. Keep only rows whose row mean >= THRESHOLD (default 3).
  3. Sort the kept rows by row mean, largest first.
  4. Append an "other" row: for every column, other = 100 - sum(kept values).
     (This also holds for the trailing `row_mean` column, so every column,
     including `row_mean`, still sums to exactly 100.)
  5. Write the result as a TSV (taxonomy col + sample cols + `row_mean`).

A one-line-per-file summary is returned for reporting.
"""

import argparse
import glob
import io
import os
import sys

import pandas as pd

THRESHOLD = 3.0          # minimum row mean to keep a taxon
ID_COL = "chem"          # name of the taxonomy/identifier column (col 1)
OTHER_LABEL = "other"    # label used for the appended aggregate row


def process_file(in_path: str, out_path: str, threshold: float = THRESHOLD) -> dict:
    """Filter one file and write the TSV. Return a summary dict."""
    # These files carry stray carriage returns inside the header (each column
    # name ends with '\r'), which breaks tab parsing. Lines are '\n'-delimited,
    # so drop every '\r' before parsing.
    with open(in_path, "r", newline="") as fh:
        text = fh.read().replace("\r", "")

    # First column = taxonomy identifier (index); remaining columns = samples.
    df = pd.read_csv(io.StringIO(text), sep="\t", index_col=0)
    n_taxa_in, n_samples = df.shape

    # 1. Row mean across all sample columns.
    row_mean = df.mean(axis=1)

    # 2 & 3. Keep row mean >= threshold, sort descending by that mean.
    keep = row_mean[row_mean >= threshold].sort_values(ascending=False)
    kept = df.loc[keep.index].copy()
    kept["row_mean"] = keep.values

    # 4. "other" row = 100 - column sums of the kept rows (per column).
    other = 100.0 - kept.sum(axis=0)
    kept.loc[OTHER_LABEL] = other

    # 5. Write TSV (keep the original identifier-column header, e.g. "chem").
    kept.index.name = df.index.name if df.index.name else ID_COL
    kept.to_csv(out_path, sep="\t")

    return {
        "file": os.path.basename(in_path),
        "output": os.path.basename(out_path),
        "taxa_in": n_taxa_in,
        "samples": n_samples,
        "kept": len(keep),
        "top_taxon": keep.index[0] if len(keep) else "NA",
        "top_mean": round(float(keep.iloc[0]), 4) if len(keep) else 0.0,
        "min_kept_mean": round(float(keep.iloc[-1]), 4) if len(keep) else 0.0,
        "other_mean": round(float(other["row_mean"]), 4),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="*", help="input .rearranged files (default: ../*.rearranged)")
    ap.add_argument("-o", "--outdir", default="tsv", help="output directory for TSVs")
    ap.add_argument("-t", "--threshold", type=float, default=THRESHOLD,
                    help="minimum row mean to keep (default: 3)")
    ap.add_argument("-s", "--summary", default="summary.tsv", help="summary TSV path")
    args = ap.parse_args()

    # Default inputs: the .rearranged files one level up from this script/outdir.
    inputs = args.inputs or sorted(glob.glob(
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "*.rearranged")))
    if not inputs:
        print("No input .rearranged files found.", file=sys.stderr)
        return 1

    os.makedirs(args.outdir, exist_ok=True)
    rows = []
    for in_path in inputs:
        base = os.path.basename(in_path).replace(".rearranged", "") + ".filtered.tsv"
        out_path = os.path.join(args.outdir, base)
        info = process_file(in_path, out_path, args.threshold)
        rows.append(info)
        print(f"[ok] {info['file']}: kept {info['kept']} taxa "
              f"(top={info['top_mean']}%, other={info['other_mean']}%) -> {out_path}")

    # Write machine-readable summary alongside the outputs.
    summary = pd.DataFrame(rows)
    summary.to_csv(args.summary, sep="\t", index=False)
    print(f"\nSummary written to {args.summary}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
