#!/usr/bin/env python3
"""
Create a matching Word (.docx) file for every stacked-bar figure.

Each document contains the three publication elements requested:
  * Figure title
  * Figure legend (caption, with the displayed taxa and per-group sample counts)
  * Method (how the data were filtered and how the figure was produced)

One .docx is written per body-site TSV, named like the PNG it accompanies, e.g.
`Species.S1MonsPubis.cst.stacked_bar.docx`.

Usage:
    python3 make_word_docs.py --tsvdir ../tsv --outdir . --label ">=3"
"""

import argparse
import glob
import os
import platform
import collections

import matplotlib
import pandas as pd
from docx import Document
from docx.shared import Pt, RGBColor

from plot_stacked_bars import parse_col, nice_label   # reuse the shared helpers

# Human-readable body-site names keyed by the code embedded in the file name.
SITE_NAMES = {
    "S1MonsPubis": "mons pubis",
    "S2BikiniLegCrease": "bikini / leg crease",
    "S3OutLabiaMajora": "outer labia majora",
    "S4OutLabiaMinora": "outer labia minora",
    "S5Perineum": "perineum",
    "S6Perianal": "perianal region",
    "S7Introitus": "vaginal introitus",
    "S8Vaginal": "vaginal wall",
}


def label_to_number(label):
    """'>=3' -> '3'  (the threshold as a percentage string)."""
    return label.replace(">=", "").replace("≥", "").strip()


def group_counts(samples):
    """Return (ordered CST->#subjects, n_visits, n_samples)."""
    cst_subj = collections.OrderedDict()
    visits = set()
    for c in samples:
        cst, subj, visit = parse_col(c)
        cst_subj.setdefault(cst, set()).add(subj)
        visits.add(visit)
    return ([(k, len(v)) for k, v in cst_subj.items()], len(visits), len(samples))


def add_label(doc, text):
    """Bold section label paragraph."""
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.bold = True
    run.font.size = Pt(12)
    return p


def add_taxa_runs(paragraph, taxa, means):
    """Append 'Species (mean), …; Other (mean)' with species names italicised."""
    ordered = [t for t in taxa if str(t).lower() != "other"] + \
              [t for t in taxa if str(t).lower() == "other"]
    for i, tax in enumerate(ordered):
        if i:
            paragraph.add_run("; " if str(tax).lower() == "other" else ", ")
        name = nice_label(tax)
        r = paragraph.add_run(name)
        r.italic = name != "Other"
        paragraph.add_run(f" ({means[tax]:.1f})")


def build_doc(tsv_path, out_path, label):
    df = pd.read_csv(tsv_path, sep="\t", index_col=0)
    taxa = list(df.index)
    means = df["row_mean"].to_dict()
    samples = [c for c in df.columns if c != "row_mean"]
    n_disp = len([t for t in taxa if str(t).lower() != "other"])

    code = os.path.basename(tsv_path).split(".")[1]        # e.g. S1MonsPubis
    site = SITE_NAMES.get(code, code)
    thr = label_to_number(label)
    cst_counts, n_visits, n_samples = group_counts(samples)
    cst_txt = ", ".join(f"{c} (n = {n})" for c, n in cst_counts)
    png_name = os.path.basename(out_path).replace(".docx", ".png")

    doc = Document()
    # Reference line linking the doc to its figure.
    ref = doc.add_paragraph()
    rr = ref.add_run(f"Matching figure file: {png_name}")
    rr.italic = True
    rr.font.size = Pt(9)
    rr.font.color.rgb = RGBColor(0x80, 0x80, 0x80)

    # 1) Figure title -------------------------------------------------------
    add_label(doc, "Figure title")
    doc.add_paragraph(
        f"Species-level microbiota composition of the {site} across community "
        f"state types (CST) and clinical visits (species with mean relative "
        f"abundance \u2265 {thr}%).")

    # 2) Figure legend ------------------------------------------------------
    add_label(doc, "Figure legend")
    leg = doc.add_paragraph()
    leg.add_run(
        "Each vertical bar represents one sample. Within each subject, bars are "
        "ordered by clinical visit (V2\u2013V8, left to right, labelled 2\u20138 "
        "below the axis); subjects are grouped by community state type "
        "(CST-I, CST-III and CST-IV), indicated by the coloured horizontal bar "
        "above each group. Stacked segments show the relative abundance (%) of "
        f"the {n_disp} species with a mean relative abundance \u2265 {thr}% across "
        "all samples, coloured as in the side legend and stacked in order of "
        "decreasing mean abundance. All remaining taxa are combined into "
        "\u2018Other\u2019 (grey), computed per sample as 100 minus the sum of the "
        "displayed species, so that every bar totals 100%. Colours are consistent "
        "for each species across all body-site figures of this dataset. Body site: "
        f"{site}; {cst_txt}; {n_visits} visits per subject; {n_samples} samples in "
        "total. Displayed taxa (mean % across samples): ")
    add_taxa_runs(leg, taxa, means)
    leg.add_run(".")

    # 3) Method -------------------------------------------------------------
    add_label(doc, "Method")
    doc.add_paragraph(
        "Species-level relative-abundance tables were compiled for each body site "
        "(columns, samples; rows, taxa; each sample summing to 100%). For every "
        "site the mean relative abundance of each taxon across all samples was "
        f"calculated, and taxa with a mean of at least {thr}% were retained and "
        "ordered by decreasing mean. The remaining taxa were aggregated into an "
        "\u2018Other\u2019 category, obtained for each sample as 100 minus the summed "
        "abundance of the retained taxa. Stacked bar charts were produced in "
        f"Python {platform.python_version()} with matplotlib {matplotlib.__version__}, "
        "preserving the original sample order. Bars were grouped by subject (small "
        "gaps) and by CST (larger gaps); a coloured header bar denotes each CST "
        "group, and two label rows beneath the x-axis give the visit number and "
        "the subject identifier. Each taxon was assigned a fixed, high-contrast "
        "colour (a bright golden-angle HSV palette) shared across all body-site "
        "figures, with \u2018Other\u2019 shown in grey. Figures were exported as "
        "300-dpi PNG images.")

    doc.save(out_path)
    return os.path.basename(out_path)


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tsvdir", default=os.path.join(here, "..", "tsv"))
    ap.add_argument("--outdir", default=here)
    ap.add_argument("--label", default=">=3")
    args = ap.parse_args()

    tsv_files = sorted(glob.glob(os.path.join(args.tsvdir, "*.filtered.tsv")))
    if not tsv_files:
        raise SystemExit(f"No *.filtered.tsv in {args.tsvdir}")
    os.makedirs(args.outdir, exist_ok=True)

    for f in tsv_files:
        base = os.path.basename(f).replace(".filtered.tsv", ".stacked_bar.docx")
        name = build_doc(f, os.path.join(args.outdir, base), args.label)
        print(f"[ok] {os.path.basename(f)} -> {name}")


if __name__ == "__main__":
    main()
