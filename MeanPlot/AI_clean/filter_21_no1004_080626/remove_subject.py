#!/usr/bin/env python3
"""
Remove all sample columns belonging to one subject ID from RA data tables.

Context
-------
Each RA (relative-abundance) table has taxa in ROWS and samples in COLUMNS:

    Genus/Species   <sample_1>   <sample_2>   ...   <sample_N>
    <taxon_1>       0.12         0.00         ...   3.45
    ...

Every sample column header encodes the metadata as dot-separated tokens, e.g.

    P4S7Introitus.V2.1004.Y.NoBV.N.NotHispanic.Obese.34.Y.P4.FC4.S40.metaphlan4
    |___________|  |__| |__|
      body site   visit  subject ID  (3rd token, 1-based)

The subject ID is always the 3rd token. To drop a subject we therefore remove
every column whose 3rd token equals the requested ID (default 1004). The first
column (the taxonomy/identifier column) is never a sample and is always kept.

Why operate on raw text instead of pandas
------------------------------------------
The abundance values are kept BYTE-FOR-BYTE identical (no float re-formatting,
no precision loss). We only ever *select whole columns*, so a simple split on
tab characters is both the safest and the clearest approach.

Output
------
For every input file `X` we write `X.no<ID>.tsv` containing the same rows but
with the target subject's columns removed. A machine-readable `summary.tsv`
plus a human-readable `summary.txt` document what was removed.

Usage
-----
    python3 remove_subject.py                     # defaults: subject 1004, ../*.RA
    python3 remove_subject.py --subject 1004 \
        --outdir tsv --summary summary.tsv FILE1 FILE2
"""

import argparse
import glob
import os
import sys

# ----------------------------- configuration ------------------------------ #
SUBJECT_ID = "1004"   # subject to remove (matched against the sample-ID token)
ID_FIELD = 3          # 1-based position of the subject-ID token in the header
DELIM = "\t"          # the RA tables are tab-delimited


def subject_of(column_name: str, id_field: int = ID_FIELD) -> str:
    """Return the subject-ID token of a sample-column header, or '' if absent.

    The header is dot-separated; the subject ID sits at position `id_field`
    (1-based). Columns that are too short (e.g. the taxonomy column 'Genus')
    return '' and are therefore never treated as belonging to any subject.
    """
    tokens = column_name.split(".")
    if len(tokens) >= id_field:
        return tokens[id_field - 1]
    return ""


def process_file(in_path: str, out_path: str, subject: str,
                 id_field: int = ID_FIELD) -> dict:
    """Remove the target subject's columns from one file; write the TSV.

    Returns a summary dict describing the input and what was removed.
    """
    with open(in_path, "r", newline="") as fh:
        # Strip stray carriage returns so token/tab parsing is never corrupted;
        # keep everything else exactly as-is (values are untouched).
        lines = fh.read().replace("\r", "").split("\n")

    # Drop a possible trailing empty line from the final newline.
    if lines and lines[-1] == "":
        lines.pop()
    if not lines:
        raise ValueError(f"{in_path} is empty")

    header = lines[0].split(DELIM)
    id_col_name = header[0]                 # e.g. "Genus" or "Species"
    sample_cols = header[1:]                # everything after column 0

    # Decide which columns to KEEP. Column 0 (taxonomy) is always kept; a
    # sample column is kept unless its subject-ID token matches `subject`.
    keep_mask = [True]                      # index 0 -> taxonomy column
    removed_headers = []
    subjects_all = set()
    for col in sample_cols:
        sid = subject_of(col, id_field)
        subjects_all.add(sid)
        if sid == subject:
            keep_mask.append(False)
            removed_headers.append(col)
        else:
            keep_mask.append(True)

    keep_idx = [i for i, keep in enumerate(keep_mask) if keep]

    # Write the filtered table, selecting the kept columns from every row.
    n_rows = 0
    with open(out_path, "w", newline="") as out:
        for line in lines:
            fields = line.split(DELIM)
            out.write(DELIM.join(fields[i] for i in keep_idx) + "\n")
            if line is not lines[0]:
                n_rows += 1

    subjects_in = sorted(s for s in subjects_all if s)
    subjects_out = sorted(s for s in subjects_in if s != subject)
    return {
        "file": os.path.basename(in_path),
        "output": os.path.basename(out_path),
        "id_col": id_col_name,
        "rows_taxa": n_rows,
        "sample_cols_in": len(sample_cols),
        "subjects_in": len(subjects_in),
        "removed_cols": len(removed_headers),
        "sample_cols_out": len(keep_idx) - 1,   # minus the taxonomy column
        "subjects_out": len(subjects_out),
        "_removed_headers": removed_headers,     # for the human-readable log
    }


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="*",
                    help="RA files to filter (default: ../AllIntimateSkin.metaphlan*.RA)")
    ap.add_argument("-s", "--subject", default=SUBJECT_ID,
                    help=f"subject ID to remove (default: {SUBJECT_ID})")
    ap.add_argument("-f", "--id-field", type=int, default=ID_FIELD,
                    help=f"1-based token position of the subject ID (default: {ID_FIELD})")
    ap.add_argument("-o", "--outdir", default="tsv",
                    help="output directory for the filtered TSVs (default: tsv)")
    ap.add_argument("--summary", default="summary.tsv",
                    help="machine-readable summary TSV path (default: summary.tsv)")
    ap.add_argument("--summary-txt", default="summary.txt",
                    help="human-readable summary path (default: summary.txt)")
    args = ap.parse_args()

    # Default inputs: the RA tables one directory up from this script.
    here = os.path.dirname(os.path.abspath(__file__))
    inputs = args.inputs or sorted(glob.glob(
        os.path.join(here, "..", "AllIntimateSkin.metaphlan*.RA")))
    if not inputs:
        print("No input .RA files found.", file=sys.stderr)
        return 1

    os.makedirs(args.outdir, exist_ok=True)
    rows = []
    for in_path in inputs:
        out_name = os.path.basename(in_path) + f".no{args.subject}.tsv"
        out_path = os.path.join(args.outdir, out_name)
        info = process_file(in_path, out_path, args.subject, args.id_field)
        rows.append(info)
        print(f"[ok] {info['file']}: removed {info['removed_cols']} column(s) "
              f"for subject {args.subject} "
              f"({info['sample_cols_in']} -> {info['sample_cols_out']} samples, "
              f"{info['subjects_in']} -> {info['subjects_out']} subjects) -> {out_path}")

    # ---- machine-readable summary (TSV) ---- #
    cols = ["file", "output", "id_col", "rows_taxa", "sample_cols_in",
            "subjects_in", "removed_cols", "sample_cols_out", "subjects_out"]
    with open(args.summary, "w") as sfh:
        sfh.write(DELIM.join(cols) + "\n")
        for info in rows:
            sfh.write(DELIM.join(str(info[c]) for c in cols) + "\n")
    print(f"\nSummary (TSV) written to {args.summary}")

    # ---- human-readable summary (documents the steps + removed samples) ---- #
    with open(args.summary_txt, "w") as tfh:
        tfh.write("Remove subject %s from RA data tables\n" % args.subject)
        tfh.write("=" * 48 + "\n\n")
        tfh.write("What the code does:\n")
        tfh.write("  1. Read each RA table (taxa in rows, samples in columns).\n")
        tfh.write("  2. Read the subject ID from token %d of each sample header\n"
                  "     (dot-separated, e.g. BodySite.Visit.SUBJECT.....).\n" % args.id_field)
        tfh.write("  3. Drop every column whose subject ID == %s; keep all\n"
                  "     other columns and the taxonomy column unchanged.\n" % args.subject)
        tfh.write("  4. Write the reduced table as a tab-delimited .tsv.\n\n")
        for info in rows:
            tfh.write("-" * 48 + "\n")
            tfh.write("Input : %s\n" % info["file"])
            tfh.write("Output: %s\n" % info["output"])
            tfh.write("Taxa (rows)          : %d\n" % info["rows_taxa"])
            tfh.write("Sample columns in    : %d (%d subjects)\n"
                      % (info["sample_cols_in"], info["subjects_in"]))
            tfh.write("Columns removed (%s) : %d\n"
                      % (args.subject, info["removed_cols"]))
            tfh.write("Sample columns out   : %d (%d subjects)\n"
                      % (info["sample_cols_out"], info["subjects_out"]))
            tfh.write("Removed sample headers:\n")
            for h in info["_removed_headers"]:
                tfh.write("    %s\n" % h)
            tfh.write("\n")
    print(f"Summary (text) written to {args.summary_txt}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
