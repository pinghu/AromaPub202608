#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
make_figure_docs.py
===================

Generate a **Microsoft Word (.docx) figure document for every bubble-plot PNG**
produced in this project. Each document is publication-ready and contains:

    1. the figure image (embedded, scaled to the page),
    2. a bold, journal-style **figure title**,
    3. a complete **figure legend** (caption), and
    4. a **Methods** section describing how the data and figure were produced.

TWO PLOT SETS ARE HANDLED (outputs go to the *relevant* directory):

    * main plots      : ./output/*.bubbleplot.png
                        -> Word docs written to  ./figure_docs/
    * curated-species : ./SelectedSpecies/output/*.selected_species.bubbleplot.png
                        -> Word docs written to  ./SelectedSpecies/figure_docs/

For every PNG the matching ``*.mean_RA_per_site.tsv`` table (same folder) is read
to obtain the exact number of taxa, so the legend text is always accurate.

Dependency: python-docx (``pip install python-docx``).

Author: generated for the 6Fem intimate-skin microbiome publication.
"""

import os
import re
import sys
import glob
import platform

import pandas as pd

from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION

# version strings embedded into the Methods for reproducibility
try:
    import numpy as _np
    import matplotlib as _mpl
    NUMPY_VER, MPL_VER = _np.__version__, _mpl.__version__
except Exception:                                   # pragma: no cover
    NUMPY_VER = MPL_VER = "unknown"
PANDAS_VER = pd.__version__
PYVER = platform.python_version()

# --------------------------------------------------------------------------- #
# 1. CONFIGURATION                                                            #
# --------------------------------------------------------------------------- #

HERE = os.path.dirname(os.path.abspath(__file__))

# (png glob, backing-table suffix, output figure_docs dir) for each plot set
PLOT_SETS = [
    {
        "name": "main",
        "png_glob": os.path.join(HERE, "output", "*.bubbleplot.png"),
        "png_suffix": ".bubbleplot.png",
        "table_suffix": ".mean_RA_per_site.tsv",
        "docdir": os.path.join(HERE, "figure_docs"),
    },
    {
        "name": "curated-species",
        "png_glob": os.path.join(HERE, "SelectedSpecies", "output",
                                 "*.selected_species.bubbleplot.png"),
        "png_suffix": ".selected_species.bubbleplot.png",
        "table_suffix": ".selected_species.mean_RA_per_site.tsv",
        "docdir": os.path.join(HERE, "SelectedSpecies", "figure_docs"),
    },
]

# the 8 body sites, spelled out for the legend
SITE_SENTENCE = ("the introitus, vaginal wall, mons pubis, bikini/leg crease, "
                 "outer labia majora, outer labia minora, perineum and "
                 "perianal region")

# the nine bubble-size categories, for the legend
SIZE_CATEGORIES = ("\u22640.1, 0.1\u20130.5, 0.5\u20131, 1\u20132.5, 2.5\u20135, "
                   "5\u201310, 10\u201325, 25\u201350 and 50\u2013100%")


# --------------------------------------------------------------------------- #
# 2. METADATA FROM FILE NAME + BACKING TABLE                                  #
# --------------------------------------------------------------------------- #

def parse_meta(png_path, plot_set):
    """Derive level, cohort, MetaPhlAn version and taxon count for one PNG."""
    base = os.path.basename(png_path)[: -len(plot_set["png_suffix"])]
    folder = os.path.dirname(png_path)

    mp_ver = "4.7" if "metaphlan4.7" in base else "4.6"
    level = "species" if mp_ver == "4.7" else "genus"
    curated = (level == "species")          # species plots use the curated list

    if "no1004_1001_1012" in base:
        cohort = "excl_1004_1001_1012"
    elif "no1004" in base:
        cohort = "excl_1004"
    else:
        cohort = "all"

    # exact taxon count from the backing table (rows minus header)
    table = os.path.join(folder, base + plot_set["table_suffix"])
    n_taxa = None
    if os.path.exists(table):
        n_taxa = pd.read_csv(table, sep="\t", index_col=0).shape[0]

    return {
        "base": base,
        "level": level,
        "mp_ver": mp_ver,
        "curated": curated,
        "cohort": cohort,
        "n_taxa": n_taxa,
        "png": png_path,
    }


def cohort_phrase(cohort, short=False):
    if cohort == "all":
        return "all study subjects" if not short else "all subjects"
    if cohort == "excl_1004":
        return ("all study subjects except subject 1004 (sensitivity analysis)"
                if not short else "excl. subject 1004")
    return ("all study subjects except subjects 1004, 1001 and 1012 "
            "(sensitivity analysis)" if not short else "excl. 1004, 1001, 1012")


def assign_labels(metas):
    """Assign figure labels within one plot set: cohort 'all' -> main figures
    (Figure 1, 2, ...), the exclusion cohorts -> Supplementary (Figure S1, ...).
    Species are ordered before genus so numbering is deterministic."""
    level_rank = {"species": 0, "genus": 1}
    cohort_rank = {"all": 0, "excl_1004": 1, "excl_1004_1001_1012": 2}

    mains = sorted([m for m in metas if m["cohort"] == "all"],
                   key=lambda m: level_rank[m["level"]])
    supps = sorted([m for m in metas if m["cohort"] != "all"],
                   key=lambda m: (cohort_rank[m["cohort"]], level_rank[m["level"]]))

    for i, m in enumerate(mains, 1):
        m["label"] = f"Figure {i}"
    for i, m in enumerate(supps, 1):
        m["label"] = f"Supplementary Figure S{i}"
    return metas


# --------------------------------------------------------------------------- #
# 3. TEXT TEMPLATES                                                           #
# --------------------------------------------------------------------------- #

def make_title(meta):
    if meta["curated"]:
        subject = (f"{meta['n_taxa']} selected bacterial species")
    else:
        subject = f"{meta['n_taxa']} bacterial genera"
    tail = ("" if meta["cohort"] == "all"
            else f" ({cohort_phrase(meta['cohort'], short=True)})")
    return (f"Mean relative abundance of {subject} across eight female "
            f"intimate-skin body sites{tail}.")


def make_legend(meta):
    curated_clause = (
        f"the {meta['n_taxa']} vaginal and intimate-skin bacterial species "
        f"selected a priori for this analysis"
        if meta["curated"] else
        f"the {meta['n_taxa']} bacterial genera detected"
    )
    return (
        f"Bubble plot showing the mean relative abundance (RA, %) of "
        f"{curated_clause} (rows) across eight body sites (columns): "
        f"{SITE_SENTENCE}. For each taxon and site, RA was averaged across the "
        f"seven longitudinal study visits (V2\u2013V8). Bubble area is "
        f"proportional to the mean RA, discretised into nine categories "
        f"({SIZE_CATEGORIES}; see size key at right); for clarity the "
        f"corresponding mean RA value is printed above each bubble when "
        f"\u22650.1%. Sites at which a taxon had 0% mean RA are shown without a "
        f"bubble. Each taxon is drawn in a distinct colour to aid row tracking. "
        f"Taxonomic profiles were generated with MetaPhlAn {meta['mp_ver']} at "
        f"the {meta['level']} level. "
        f"Data represent {cohort_phrase(meta['cohort'])}."
    )


def make_methods(meta):
    """Return a list of (heading_or_None, text) methods paragraphs."""
    taxa_word = "species" if meta["level"] == "species" else "genus"
    curated_sentence = (
        " Rows were restricted to a curated list of "
        f"{meta['n_taxa']} bacterial species of interest, plotted in the "
        "predefined list order."
        if meta["curated"] else
        f" All {meta['n_taxa']} genera passing the abundance filter are shown, "
        "ordered by overall abundance."
    )
    return [
        (None,
         "Taxonomic profiling. Shotgun metagenomic sequencing reads from each "
         f"sample were taxonomically profiled with MetaPhlAn {meta['mp_ver']} to "
         f"obtain per-sample relative abundances at the {taxa_word} level. "
         "[Sample collection, DNA extraction and sequencing were performed as "
         "described elsewhere in the Methods \u2014 authors to complete.]"),
        (None,
         "Data aggregation. For each body site, per-sample relative abundances "
         "were summarised as the mean across the seven longitudinal study visits "
         "(V2\u2013V8), yielding a taxon \u00d7 site matrix of mean relative "
         "abundance (%) for the analysed cohort (" +
         cohort_phrase(meta["cohort"]) + ")." + curated_sentence),
        (None,
         "Visualisation. Bubble plots were produced in Python "
         f"{PYVER} using pandas {PANDAS_VER}, NumPy {NUMPY_VER} and Matplotlib "
         f"{MPL_VER}. Bubble area encodes the mean relative abundance discretised "
         f"into nine fixed size categories ({SIZE_CATEGORIES}), a scheme shared "
         "by all panels so that bubble sizes are directly comparable across "
         "figures; mean values \u22650.1% are annotated above their bubble. Each "
         "row is assigned a distinct, high-contrast colour generated with "
         "golden-angle hue spacing. Figures were rendered on an A4 portrait "
         "canvas at 300 dpi and exported as PNG."),
    ]


# --------------------------------------------------------------------------- #
# 4. DOCX BUILDER                                                             #
# --------------------------------------------------------------------------- #

def build_doc(meta, out_path):
    doc = Document()

    # base body font
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)

    # A4 page with sensible margins
    sec = doc.sections[0]
    sec.page_height = Inches(11.69)
    sec.page_width = Inches(8.27)
    for m in ("top_margin", "bottom_margin", "left_margin", "right_margin"):
        setattr(sec, m, Inches(0.8))

    usable_w = 8.27 - 0.8 - 0.8  # inches available for the image

    # --- figure image ------------------------------------------------------ #
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.add_run().add_picture(meta["png"], width=Inches(usable_w))

    # --- title + legend (single caption paragraph) ------------------------- #
    cap = doc.add_paragraph()
    cap.paragraph_format.space_before = Pt(6)
    cap.paragraph_format.line_spacing = 1.4
    run_lab = cap.add_run(f"{meta['label']}. ")
    run_lab.bold = True
    run_title = cap.add_run(make_title(meta) + " ")
    run_title.bold = True
    cap.add_run(make_legend(meta))

    # --- methods on a fresh page ------------------------------------------- #
    doc.add_page_break()
    h = doc.add_paragraph()
    hr = h.add_run("Methods")
    hr.bold = True
    hr.font.size = Pt(13)

    for _, text in make_methods(meta):
        # bold the leading "Xxx." lead-in of each methods paragraph
        para = doc.add_paragraph()
        para.paragraph_format.line_spacing = 1.4
        para.paragraph_format.space_after = Pt(6)
        m = re.match(r"^([A-Z][A-Za-z ]+?\.)\s+(.*)$", text, re.S)
        if m:
            lead = para.add_run(m.group(1) + " ")
            lead.bold = True
            para.add_run(m.group(2))
        else:
            para.add_run(text)

    # --- reproducibility footer ------------------------------------------- #
    foot = doc.add_paragraph()
    foot.paragraph_format.space_before = Pt(10)
    fr = foot.add_run(
        "Source figure: " + os.path.basename(meta["png"]) +
        ". Generated automatically by make_figure_docs.py.")
    fr.italic = True
    fr.font.size = Pt(8)
    fr.font.color.rgb = RGBColor(0x70, 0x70, 0x70)

    doc.save(out_path)


# --------------------------------------------------------------------------- #
# 5. DRIVER                                                                   #
# --------------------------------------------------------------------------- #

def main():
    total = 0
    for pset in PLOT_SETS:
        pngs = sorted(glob.glob(pset["png_glob"]))
        if not pngs:
            print(f"[i] no PNGs for set '{pset['name']}' "
                  f"({pset['png_glob']}) \u2014 skipping")
            continue

        os.makedirs(pset["docdir"], exist_ok=True)
        metas = [parse_meta(p, pset) for p in pngs]
        metas = assign_labels(metas)

        print(f"[+] {pset['name']}: {len(metas)} figure document(s) "
              f"-> {os.path.relpath(pset['docdir'], HERE)}/")
        for meta in metas:
            out_doc = os.path.join(pset["docdir"], meta["base"] + ".docx")
            build_doc(meta, out_doc)
            print(f"    {meta['label']:<24} {os.path.basename(out_doc)}")
            total += 1

    print(f"[done] wrote {total} Word document(s).")


if __name__ == "__main__":
    if "docx" not in sys.modules:
        pass
    main()
