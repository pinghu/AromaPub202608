#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
filter_subjects_multi.py
========================

Remove every column belonging to **any of several subjects** from a wide,
tab-separated data matrix (``combined.data``), based on the **column title**.

This is the multi-subject companion of ``filter_subject.py``. Where that script
drops a single subject, this one drops a whole *set* of subjects in one pass
(default: ``1001``, ``1004`` and ``1012``).

Background / data layout
------------------------
``combined.data`` is a tab-separated (TSV) matrix::

    Category__name <TAB> col_title_1 <TAB> col_title_2 <TAB> ...
    feature_row_1  <TAB> value       <TAB> value       <TAB> ...
    ...

* The **first column** (header ``Category__name``) holds the row/feature
  identifiers and is ALWAYS kept.
* Every **other column header** is a dot-separated sample title, e.g.::

        P4S7Introitus.V2.1004.Y.NoBV.N.NotHispanic.Obese.34.Y.P4.FC4.S40
                      |  |
             visit ---+  +--- subject ID  <-- field index 2 (0-based, 3rd field)

  i.e. the **subject ID is the 3rd dot-separated field (index 2)**.

What this script does
---------------------
It drops every column whose title identifies *any* of the target subjects
(default ``{1001, 1004, 1012}``) and writes the surviving columns to a new
file, keeping ``Category__name`` and every data row intact.

Matching is performed on the parsed subject field (exact match) by default,
which is the safest option: a column is removed only when its subject field is
exactly one of the requested IDs — never because those digits merely appear
elsewhere in the title. A permissive ``substring`` mode is also available.

Values are never parsed or reformatted: the file is streamed line by line and
only whole columns are selected, so surviving values are written back exactly
as they appear in the input (byte-for-byte).

Usage
-----
    # Defaults: read combined.data, remove subjects 1001 1004 1012,
    #           write combined.filtered_multi.data + filter_multi_summary.txt
    python3 filter_subjects_multi.py

    # Explicit / custom run
    python3 filter_subjects_multi.py \
        --input    combined.data \
        --output   combined.filtered_multi.data \
        --subjects 1001 1004 1012 \
        --summary  filter_multi_summary.txt

    # Remove a different set, or use substring matching
    python3 filter_subjects_multi.py --subjects 1002 1005
    python3 filter_subjects_multi.py --subjects 1001 1004 1012 --match substring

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
from collections import OrderedDict
from typing import Dict, List, Tuple

# --------------------------------------------------------------------------- #
# Constants describing the file format.                                        #
# --------------------------------------------------------------------------- #
FIELD_DELIM = "\t"            # columns are separated by TAB
TITLE_DELIM = "."            # sub-fields inside a column title are '.'-separated
ID_COLUMN_INDEX = 0          # first column ("Category__name") is the row-ID column
DEFAULT_SUBJECT_FIELD = 2    # subject ID is the 3rd dot-separated field (0-based)
DEFAULT_SUBJECTS = ["1001", "1004", "1012"]  # subjects removed unless overridden


# --------------------------------------------------------------------------- #
# Command-line interface.                                                      #
# --------------------------------------------------------------------------- #
def parse_args(argv: List[str] | None = None) -> argparse.Namespace:
    """Define and parse command-line options."""
    parser = argparse.ArgumentParser(
        description="Remove all columns of one or more subjects from a wide TSV "
                    "matrix, matching on the column title.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "-i", "--input", default="combined.data",
        help="Path to the input tab-separated matrix.",
    )
    parser.add_argument(
        "-o", "--output", default="combined.filtered_multi.data",
        help="Path for the filtered output matrix.",
    )
    parser.add_argument(
        "-s", "--subjects", nargs="+", default=DEFAULT_SUBJECTS,
        metavar="SUBJECT",
        help="One or more subject IDs whose columns must be removed "
             "(space-separated).",
    )
    parser.add_argument(
        "--subject-field", type=int, default=DEFAULT_SUBJECT_FIELD,
        help="0-based index of the subject ID within the dot-separated "
             "column title.",
    )
    parser.add_argument(
        "--match", choices=("field", "substring"), default="field",
        help="How to decide whether a column belongs to a subject. "
             "'field' = exact match on the parsed subject field (safe, "
             "recommended). 'substring' = the subject string appears anywhere "
             "in the title (permissive).",
    )
    parser.add_argument(
        "--summary", default="filter_multi_summary.txt",
        help="Path for the human-readable run summary. Use '' to skip writing "
             "a summary file (a summary is always printed to stdout).",
    )
    return parser.parse_args(argv)


# --------------------------------------------------------------------------- #
# Core logic.                                                                  #
# --------------------------------------------------------------------------- #
def subject_of_column(title: str, subjects: set, subject_field: int,
                      match: str) -> str | None:
    """
    Return which subject a column *title* belongs to, or ``None`` if it belongs
    to none of the requested *subjects*.

    Parameters
    ----------
    title:          raw column header, e.g. "P4S7Introitus.V2.1004.Y.NoBV...".
    subjects:       set of subject IDs to match, e.g. {"1001", "1004", "1012"}.
    subject_field:  0-based index of the subject inside the dotted title.
    match:          "field"     -> exact match on title.split('.')[subject_field]
                    "substring" -> a subject appears anywhere in the title.
    """
    if match == "substring":
        # Return the first subject found inside the title (if any).
        for s in subjects:
            if s in title:
                return s
        return None

    # match == "field": compare the subject slot exactly. Guard against titles
    # that have fewer fields than expected (they cannot be any subject -> keep).
    fields = title.split(TITLE_DELIM)
    if subject_field < len(fields):
        candidate = fields[subject_field]
        if candidate in subjects:
            return candidate
    return None


def select_columns(header_fields: List[str], subjects: List[str],
                   subject_field: int, match: str
                   ) -> Tuple[List[int], "OrderedDict[str, List[str]]"]:
    """
    Decide which columns to keep.

    Returns
    -------
    keep_indices:  ordered list of column indices to keep (always includes the
                   ID column at index 0).
    removed:       OrderedDict mapping each requested subject -> list of the
                   column titles removed for that subject (preserves request
                   order, so the summary is grouped per subject).
    """
    subject_set = set(subjects)
    keep_indices: List[int] = []
    # Pre-seed the dict so every requested subject appears in the report,
    # even if it matched zero columns.
    removed: "OrderedDict[str, List[str]]" = OrderedDict((s, []) for s in subjects)

    for idx, title in enumerate(header_fields):
        # Always keep the leading row-identifier column ("Category__name").
        if idx == ID_COLUMN_INDEX:
            keep_indices.append(idx)
            continue

        owner = subject_of_column(title, subject_set, subject_field, match)
        if owner is None:
            keep_indices.append(idx)          # keep it
        else:
            removed[owner].append(title)      # drop it, record under its subject

    return keep_indices, removed


def filter_file(input_path: str, output_path: str, keep_indices: List[int]) -> int:
    """
    Stream *input_path* to *output_path*, keeping only *keep_indices* columns.

    The file is processed one line at a time so memory stays flat even for very
    wide/long matrices, and every surviving value is copied verbatim.

    Returns the number of data rows written (excluding the header).
    """
    data_rows = 0
    with open(input_path, "r", encoding="utf-8", newline="") as fin, \
            open(output_path, "w", encoding="utf-8", newline="") as fout:
        for line_no, line in enumerate(fin):
            # Strip only the trailing line terminator (CR/LF); keep every other
            # character (including internal/trailing tabs) untouched.
            row = line.rstrip("\r\n").split(FIELD_DELIM)
            kept = [row[i] if i < len(row) else "" for i in keep_indices]
            fout.write(FIELD_DELIM.join(kept))
            fout.write("\n")
            if line_no > 0:
                data_rows += 1
    return data_rows


# --------------------------------------------------------------------------- #
# Reporting.                                                                   #
# --------------------------------------------------------------------------- #
def build_summary(args: argparse.Namespace, total_cols: int,
                  removed: "OrderedDict[str, List[str]]", kept_cols: int,
                  data_rows: int) -> str:
    """Assemble a human-readable summary of the run."""
    now = _dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    total_removed = sum(len(v) for v in removed.values())

    lines = [
        "=" * 70,
        " Multi-subject column filtering summary",
        "=" * 70,
        f" Run at              : {now}",
        f" Input file          : {args.input}",
        f" Output file         : {args.output}",
        f" Subjects removed    : {', '.join(args.subjects)}",
        f" Match mode          : {args.match}"
        + (f" (title field index {args.subject_field})"
           if args.match == "field" else ""),
        "-" * 70,
        f" Total columns in    : {total_cols}",
        f"   - ID column kept  : 1  (Category__name)",
        f"   - columns removed : {total_removed}",
        f"   - columns kept    : {kept_cols}  (includes the ID column)",
        f" Data rows written   : {data_rows}  (header not counted)",
        "-" * 70,
        " Removed columns per subject:",
    ]
    for subj, titles in removed.items():
        lines.append(f"   subject {subj}: {len(titles)} column(s)")
    lines.append("-" * 70)

    # Full per-subject listing of the dropped titles.
    for subj, titles in removed.items():
        lines.append(f" [{subj}] removed column titles ({len(titles)}):")
        if titles:
            lines.extend(f"   {i:>3}. {t}" for i, t in enumerate(titles, 1))
        else:
            lines.append("   (none matched)")
        lines.append("")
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
    keep_indices, removed = select_columns(
        header_fields, args.subjects, args.subject_field, args.match
    )
    kept_cols = len(keep_indices)

    # ---- write the filtered matrix ----------------------------------------- #
    data_rows = filter_file(args.input, args.output, keep_indices)

    # ---- report ------------------------------------------------------------ #
    summary = build_summary(args, total_cols, removed, kept_cols, data_rows)
    print(summary)
    if args.summary:
        with open(args.summary, "w", encoding="utf-8") as fsum:
            fsum.write(summary + "\n")
        print(f"Summary written to: {args.summary}")
    print(f"Filtered matrix written to: {args.output}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
