#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
filter_subject.py
=================

Remove every column belonging to a given *subject* from a wide,
tab-separated data matrix (``combined.data``) based on the **column title**.

Background / data layout
------------------------
``combined.data`` is a tab-separated (TSV) matrix that looks like::

    Category__name <TAB> col_title_1 <TAB> col_title_2 <TAB> ...
    feature_row_1  <TAB> value       <TAB> value       <TAB> ...
    feature_row_2  <TAB> value       <TAB> value       <TAB> ...
    ...

* The **first column** (header ``Category__name``) holds the row/feature
  identifiers and is ALWAYS kept.
* Every **other column header** is a "sample title" made of dot-separated
  fields, for example::

        P4S7Introitus.V2.1004.Y.NoBV.N.NotHispanic.Obese.34.Y.P4.FC4.S40
        |------------| |  |   |
        site/region    |  |   +-- rest of the metadata (BV status, ethnicity,
                       |  |       BMI class, age, feature-cluster, sample #, ...)
                       |  +------ subject ID   <-- field index 2 (0-based)
                       +--------- visit (V2..V8)

  i.e. the **subject ID is the 3rd dot-separated field (index 2)**.

What this script does
---------------------
It drops every column whose title identifies the target subject
(default ``1004``) and writes the remaining columns to a new file, keeping
the ``Category__name`` column and every data row intact.

Matching is done on the parsed subject field (exact match) by default, which
is the safest option: it will not accidentally drop a column just because the
digits ``1004`` happen to appear elsewhere in the title (e.g. inside a sample
number such as ``S1004``). A permissive ``substring`` mode is also provided.

The values themselves are never parsed or reformatted: the file is streamed
line by line and only whole columns are selected, so the surviving numbers /
strings are written back exactly as they appear in the input (byte-for-byte).

Usage
-----
    # Defaults: read combined.data, remove subject 1004,
    #           write combined.filtered.data + filter_summary.txt
    python3 filter_subject.py

    # Explicit / custom run
    python3 filter_subject.py \
        --input  combined.data \
        --output combined.filtered.data \
        --subject 1004 \
        --summary filter_summary.txt

    # Remove a different subject, or use substring matching
    python3 filter_subject.py --subject 1012
    python3 filter_subject.py --subject 1004 --match substring

Exit status
-----------
0  success
1  usage / IO error (missing input, bad arguments, etc.)

Author: (generated)  |  License: use freely within the project.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import os
import sys
from typing import List, Tuple

# --------------------------------------------------------------------------- #
# Constants describing the file format.                                        #
# --------------------------------------------------------------------------- #
FIELD_DELIM = "\t"        # columns are separated by TAB
TITLE_DELIM = "."         # sub-fields inside a column title are separated by '.'
ID_COLUMN_INDEX = 0       # the first column ("Category__name") is the row-ID column
DEFAULT_SUBJECT_FIELD = 2  # subject ID is the 3rd dot-separated field (0-based)


# --------------------------------------------------------------------------- #
# Command-line interface.                                                      #
# --------------------------------------------------------------------------- #
def parse_args(argv: List[str] | None = None) -> argparse.Namespace:
    """Define and parse command-line options."""
    parser = argparse.ArgumentParser(
        description="Remove all columns of a given subject from a wide TSV "
                    "matrix, matching on the column title.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "-i", "--input", default="combined.data",
        help="Path to the input tab-separated matrix.",
    )
    parser.add_argument(
        "-o", "--output", default="combined.filtered.data",
        help="Path for the filtered output matrix.",
    )
    parser.add_argument(
        "-s", "--subject", default="1004",
        help="Subject ID whose columns must be removed.",
    )
    parser.add_argument(
        "--subject-field", type=int, default=DEFAULT_SUBJECT_FIELD,
        help="0-based index of the subject ID within the dot-separated "
             "column title.",
    )
    parser.add_argument(
        "--match", choices=("field", "substring"), default="field",
        help="How to decide whether a column belongs to the subject. "
             "'field' = exact match on the parsed subject field (safe, "
             "recommended). 'substring' = the subject string appears anywhere "
             "in the title (permissive).",
    )
    parser.add_argument(
        "--summary", default="filter_summary.txt",
        help="Path for the human-readable run summary. Use '' to skip writing "
             "a summary file (a summary is always printed to stdout).",
    )
    return parser.parse_args(argv)


# --------------------------------------------------------------------------- #
# Core logic.                                                                  #
# --------------------------------------------------------------------------- #
def column_belongs_to_subject(title: str, subject: str,
                              subject_field: int, match: str) -> bool:
    """
    Return True if a column *title* belongs to *subject*.

    Parameters
    ----------
    title:          the raw column header, e.g.
                    "P4S7Introitus.V2.1004.Y.NoBV.N...."
    subject:        the subject ID to match, e.g. "1004".
    subject_field:  0-based index of the subject inside the dotted title.
    match:          "field"     -> exact match on title.split('.')[subject_field]
                    "substring" -> subject appears anywhere in the title.
    """
    if match == "substring":
        return subject in title

    # match == "field": parse the dotted title and compare the subject slot
    # exactly. Guard against titles that have fewer fields than expected
    # (those simply cannot be this subject, so we keep them).
    fields = title.split(TITLE_DELIM)
    if subject_field < len(fields):
        return fields[subject_field] == subject
    return False


def select_columns(header_fields: List[str], subject: str,
                   subject_field: int, match: str) -> Tuple[List[int], List[str]]:
    """
    Decide which columns to keep.

    Returns
    -------
    keep_indices:   sorted list of column indices to keep (always includes the
                    ID column at index 0).
    removed_titles: list of the column titles that were dropped (for the report).
    """
    keep_indices: List[int] = []
    removed_titles: List[str] = []

    for idx, title in enumerate(header_fields):
        # Always keep the leading row-identifier column ("Category__name").
        if idx == ID_COLUMN_INDEX:
            keep_indices.append(idx)
            continue

        if column_belongs_to_subject(title, subject, subject_field, match):
            removed_titles.append(title)      # drop it
        else:
            keep_indices.append(idx)          # keep it

    return keep_indices, removed_titles


def filter_file(input_path: str, output_path: str, keep_indices: List[int]) -> int:
    """
    Stream *input_path* to *output_path*, keeping only *keep_indices* columns.

    The file is processed one line at a time so memory use stays flat even for
    very wide/long matrices, and every surviving value is copied verbatim.

    Returns the number of data rows written (excluding the header).
    """
    keep_set = keep_indices  # already ordered; used directly for fast slicing
    data_rows = 0

    with open(input_path, "r", encoding="utf-8", newline="") as fin, \
            open(output_path, "w", encoding="utf-8", newline="") as fout:
        for line_no, line in enumerate(fin):
            # Strip only the trailing line terminator (CR/LF); keep every
            # other character (including internal/trailing tabs) untouched.
            row = line.rstrip("\r\n").split(FIELD_DELIM)
            # Select the surviving columns in their original order.
            kept = [row[i] if i < len(row) else "" for i in keep_set]
            fout.write(FIELD_DELIM.join(kept))
            fout.write("\n")
            if line_no > 0:
                data_rows += 1

    return data_rows


# --------------------------------------------------------------------------- #
# Reporting.                                                                   #
# --------------------------------------------------------------------------- #
def build_summary(args: argparse.Namespace, total_cols: int,
                  removed_titles: List[str], kept_cols: int,
                  data_rows: int) -> str:
    """Assemble a human-readable summary of the run."""
    now = _dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines = [
        "=" * 70,
        " Subject-column filtering summary",
        "=" * 70,
        f" Run at              : {now}",
        f" Input file          : {args.input}",
        f" Output file         : {args.output}",
        f" Subject removed     : {args.subject}",
        f" Match mode          : {args.match}"
        + (f" (title field index {args.subject_field})"
           if args.match == "field" else ""),
        "-" * 70,
        f" Total columns in    : {total_cols}",
        f"   - ID column kept  : 1  (Category__name)",
        f"   - columns removed : {len(removed_titles)}",
        f"   - columns kept    : {kept_cols}  "
        f"(includes the ID column)",
        f" Data rows written   : {data_rows}  (header not counted)",
        "-" * 70,
        f" Removed column titles ({len(removed_titles)}):",
    ]
    if removed_titles:
        lines.extend(f"   {i:>3}. {t}" for i, t in enumerate(removed_titles, 1))
    else:
        lines.append("   (none matched — nothing was removed)")
    lines.append("=" * 70)
    return "\n".join(lines)


# --------------------------------------------------------------------------- #
# Entry point.                                                                 #
# --------------------------------------------------------------------------- #
def main(argv: List[str] | None = None) -> int:
    args = parse_args(argv)

    # ---- validate input ---------------------------------------------------- #
    if not os.path.isfile(args.input):
        print(f"ERROR: input file not found: {args.input}", file=sys.stderr)
        return 1

    # ---- read the header (first line only) --------------------------------- #
    with open(args.input, "r", encoding="utf-8", newline="") as fin:
        header_line = fin.readline().rstrip("\r\n")
    if not header_line:
        print(f"ERROR: input file is empty: {args.input}", file=sys.stderr)
        return 1
    header_fields = header_line.split(FIELD_DELIM)
    total_cols = len(header_fields)

    # ---- decide which columns survive -------------------------------------- #
    keep_indices, removed_titles = select_columns(
        header_fields, args.subject, args.subject_field, args.match
    )
    kept_cols = len(keep_indices)

    # ---- write the filtered matrix ----------------------------------------- #
    data_rows = filter_file(args.input, args.output, keep_indices)

    # ---- report ------------------------------------------------------------ #
    summary = build_summary(args, total_cols, removed_titles, kept_cols, data_rows)
    print(summary)
    if args.summary:
        with open(args.summary, "w", encoding="utf-8") as fsum:
            fsum.write(summary + "\n")
        print(f"\nSummary written to: {args.summary}")
    print(f"Filtered matrix written to: {args.output}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
