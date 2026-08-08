#!/usr/bin/env python3
"""
Filter + sort mean Site x Visit tables by row max, and append an 'other' row.

Input
-----
Tab-delimited tables from the previous step: taxa in ROWS, one column per
Site x Visit group (e.g. P4S8Vaginal.V2, P4S8Vaginal.V3, ...); values are mean
relative abundances (percent). Over the FULL (unfiltered) table, every
Site x Visit column sums to 100.

    Genus/Species   P4S7Introitus.V2   P4S7Introitus.V3   ...
    <taxon_1>       0.0                0.0018             ...
    ...

What the code does
------------------
  1. Read a table (taxa in rows, Site x Visit means in columns).
  2. For every taxon row, compute the ROW MAX = the largest mean across all
     Site x Visit columns.
  3. Keep only rows whose row max >= THRESHOLD  (set per run; here 1 or 3).
  4. Sort the kept rows by row max, largest -> smallest.
  5. Append an aggregate 'other' row: for EACH Site x Visit column,
        other = 100 - (sum of the kept taxa in that column).
     Because the full table's columns each sum to 100, this 'other' value is
     exactly the pooled abundance of all the taxa that were dropped by the
     threshold. It restores every Site x Visit column to a total of 100
     (kept taxa + other = 100), so the filtered table stays compositional.
  6. Append a `row_max` column. For every row (each kept taxon AND the 'other'
     row) this is the max across that row's Site x Visit values, so the column
     name stays truthful. For kept taxa this equals the value used in steps 2-4;
     for 'other' it is the largest pooled-remainder across the groups.
     (The 'other' row is always written LAST as an aggregate; it is not part of
     the ranked list.)
  7. Write the result as a TSV.

Only whole rows are selected/re-ordered and a single aggregate row is added; the
individual mean values of the kept taxa are never modified.

Output
------
For each input `X.tsv` -> `X.max<THRESHOLD>.sorted.tsv` in the output directory
(by default the folder this script lives in), plus `summary.tsv`
(machine-readable) and `summary.txt` (human-readable).

Usage
-----
    python3 maxfilter_sort.py --threshold 3            # inputs auto-discovered
    python3 maxfilter_sort.py -t 1 -o OUTDIR FILE1 ...  # explicit
"""

import argparse
import glob
import io
import os
import sys

import pandas as pd

# ----------------------------- configuration ------------------------------ #
THRESHOLD = 1.0          # minimum row max (percent) required to keep a taxon
MAX_COL = "row_max"      # name of the appended per-row maximum column
OTHER_LABEL = "other"    # label of the appended aggregate row
DELIM = "\t"


def process_file(in_path: str, out_path: str, threshold: float) -> dict:
    """Filter+sort one file by row max, append the 'other' row, write the TSV.

    Returns a summary dict describing the input and the result.
    """
    # Guard against any stray carriage returns; keep the numbers exactly as-is.
    with open(in_path, "r", newline="") as fh:
        text = fh.read().replace("\r", "")

    # First column = taxonomy identifier (row index); the rest are value cols
    # (the Site x Visit groups).
    df = pd.read_csv(io.StringIO(text), sep=DELIM, index_col=0)
    n_taxa_in, n_groups = df.shape

    # 1 & 2. Row max across all Site x Visit columns.
    row_max = df.max(axis=1)

    # 3 & 4. Keep row max >= threshold, sort descending by that max.
    keep = row_max[row_max >= threshold].sort_values(ascending=False)
    kept = df.loc[keep.index].copy()          # Site x Visit columns only, sorted

    # 5. Aggregate 'other' row = 100 - column sum of the kept taxa, per column.
    #    (Equals the pooled abundance of all dropped taxa; makes every column
    #    sum back to 100.)
    other = 100.0 - kept.sum(axis=0)          # index = the Site x Visit columns
    kept.loc[OTHER_LABEL] = other

    # 6. row_max column for EVERY row (kept taxa + 'other') = max across the
    #    Site x Visit values. Computed now, while `kept` still holds only the
    #    Site x Visit columns, so it cannot pick up its own value.
    kept[MAX_COL] = kept.max(axis=1)

    # 7. Write TSV (preserve the id-column header, e.g. "Genus"/"Species").
    kept.index.name = df.index.name
    kept = kept.round(6)
    kept.to_csv(out_path, sep=DELIM)

    return {
        "file": os.path.basename(in_path),
        "output": os.path.basename(out_path),
        "site_visit_groups": n_groups,
        "taxa_in": n_taxa_in,
        "kept": int(len(keep)),
        "dropped": int(n_taxa_in - len(keep)),
        "threshold": threshold,
        "top_taxon": keep.index[0] if len(keep) else "NA",
        "top_max": round(float(keep.iloc[0]), 6) if len(keep) else 0.0,
        "min_kept_max": round(float(keep.iloc[-1]), 6) if len(keep) else 0.0,
        "other_min": round(float(other.min()), 6),
        "other_max": round(float(other.max()), 6),
    }


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="*",
                    help="input mean tables (default: ../mean_by_site_visit/*.mean_site_visit.tsv)")
    ap.add_argument("-t", "--threshold", type=float, default=THRESHOLD,
                    help=f"minimum row max to keep a taxon (default: {THRESHOLD})")
    ap.add_argument("-o", "--outdir", default=None,
                    help="output directory (default: the folder this script lives in)")
    ap.add_argument("--summary", default=None,
                    help="machine-readable summary TSV (default: <outdir>/summary.tsv)")
    ap.add_argument("--summary-txt", default=None,
                    help="human-readable summary (default: <outdir>/summary.txt)")
    args = ap.parse_args()

    here = os.path.dirname(os.path.abspath(__file__))
    outdir = args.outdir or here
    # Inputs live one level up (the mean tables), next to this cutoff folder.
    inputs = args.inputs or sorted(glob.glob(
        os.path.join(here, "..", "mean_by_site_visit", "*.mean_site_visit.tsv")))
    if not inputs:
        print("No input *.mean_site_visit.tsv files found.", file=sys.stderr)
        return 1

    os.makedirs(outdir, exist_ok=True)
    summary_tsv = args.summary or os.path.join(outdir, "summary.tsv")
    summary_txt = args.summary_txt or os.path.join(outdir, "summary.txt")

    # Compact threshold tag for filenames, e.g. 1.0 -> "1", 3.0 -> "3".
    tag = ("%g" % args.threshold)

    rows = []
    for in_path in inputs:
        base = os.path.basename(in_path)
        stem = base[:-4] if base.endswith(".tsv") else base
        out_path = os.path.join(outdir, f"{stem}.max{tag}.sorted.tsv")
        info = process_file(in_path, out_path, args.threshold)
        rows.append(info)
        print(f"[ok] {info['file']}: kept {info['kept']}/{info['taxa_in']} taxa "
              f"(row max >= {args.threshold}; top={info['top_taxon'].split('.')[-1]} "
              f"@ {info['top_max']}%); other={info['other_min']}-{info['other_max']}% "
              f"-> {out_path}")

    # ---- machine-readable summary (TSV) ---- #
    cols = ["file", "output", "site_visit_groups", "taxa_in", "kept", "dropped",
            "threshold", "top_taxon", "top_max", "min_kept_max",
            "other_min", "other_max"]
    with open(summary_tsv, "w") as sfh:
        sfh.write(DELIM.join(cols) + "\n")
        for info in rows:
            sfh.write(DELIM.join(str(info[c]) for c in cols) + "\n")
    print(f"\nSummary (TSV) written to {summary_tsv}")

    # ---- human-readable summary ---- #
    with open(summary_txt, "w") as tfh:
        tfh.write("Filter + sort mean Site x Visit tables by row max (cutoff %g)\n"
                  % args.threshold)
        tfh.write("=" * 60 + "\n\n")
        tfh.write("What the code does:\n")
        tfh.write("  1. Read each mean table (taxa in rows, Site.Visit means in cols).\n")
        tfh.write("  2. Compute each row's max across all Site x Visit columns.\n")
        tfh.write("  3. Keep rows whose row max >= %g.\n" % args.threshold)
        tfh.write("  4. Sort kept rows by row max, largest -> smallest.\n")
        tfh.write("  5. Append an 'other' row: per column, other = 100 - sum(kept),\n")
        tfh.write("     i.e. the pooled abundance of all dropped taxa, so every\n")
        tfh.write("     Site x Visit column sums back to 100.\n")
        tfh.write("  6. Append a 'row_max' column (max across Site x Visit values,\n")
        tfh.write("     for kept taxa and for the 'other' row).\n")
        tfh.write("  7. Write the TSV ('other' row written last as an aggregate).\n\n")
        for info in rows:
            tfh.write("-" * 60 + "\n")
            tfh.write("Input : %s\n" % info["file"])
            tfh.write("Output: %s\n" % info["output"])
            tfh.write("Site x Visit groups : %d\n" % info["site_visit_groups"])
            tfh.write("Taxa in             : %d\n" % info["taxa_in"])
            tfh.write("Kept (row max >= %g) : %d\n" % (args.threshold, info["kept"]))
            tfh.write("Dropped -> 'other'  : %d\n" % info["dropped"])
            tfh.write("Top taxon           : %s\n" % info["top_taxon"])
            tfh.write("Top row max (%%)     : %.6f\n" % info["top_max"])
            tfh.write("Min kept row max (%%): %.6f\n" % info["min_kept_max"])
            tfh.write("'other' per-col (%%) : %.6f - %.6f\n"
                      % (info["other_min"], info["other_max"]))
            tfh.write("\n")
    print(f"Summary (text) written to {summary_txt}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
