# -*- coding: utf-8 -*-
"""Build a formatted Microsoft Word (.docx) version of the review from
content.py, mirroring the HTML report: title page, abstract, sections with
sub-headings, lists, tables, callouts, embedded figures, superscript [n]
citations, and a hyperlinked reference list.
"""
import os
import re

from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

import content as C

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
ASSETS = os.path.join(ROOT, "assets")
OUT = os.path.join(ROOT, "report", "intimate-skin-review.docx")

PLUM = RGBColor(0x7B, 0x2D, 0x5E)
PLUM2 = RGBColor(0xA2, 0x3C, 0x78)
TEAL = RGBColor(0x2A, 0x7F, 0x8E)
INK = RGBColor(0x2B, 0x2B, 0x33)
GREY = RGBColor(0x6B, 0x64, 0x72)

FIG_AFTER = {
    "biology": ["fig3_barrier_bars.png"],
    "approaches": ["fig2_methods_radar.png"],
    "progress": ["fig1_timeline.png", "fig4_lactinv.png"],
    "limitations": ["fig5_funding.png"],
}
FIG_CAPTION = {f["file"]: f["caption"] for f in C.FIGURES}

CALLOUT_FILL = {"info": "E8F2F4", "success": "E6F4EC",
                "warn": "FBEFD8", "danger": "F7E1E4"}
CALLOUT_ICON = {"info": "\u2139", "success": "\u2714",
                "warn": "\u26a0", "danger": "\u2716"}

CIT_RE = re.compile(r"(\[\d+(?:\s*,\s*\d+)*\])")


# ---- low-level helpers --------------------------------------------------
def shade_cell(cell, hexfill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hexfill)
    tcPr.append(shd)


def set_cell_margins(cell, top=80, bottom=80, left=120, right=120):
    tcPr = cell._tc.get_or_add_tcPr()
    m = OxmlElement("w:tcMar")
    for tag, val in (("top", top), ("bottom", bottom),
                     ("start", left), ("end", right)):
        e = OxmlElement(f"w:{tag}")
        e.set(qn("w:w"), str(val))
        e.set(qn("w:type"), "dxa")
        m.append(e)
    tcPr.append(m)


def add_hyperlink(paragraph, url, text, color="2A7F8E"):
    part = paragraph.part
    r_id = part.relate_to(
        url, "http://schemas.openxmlformats.org/officeDocument/2006/"
        "relationships/hyperlink", is_external=True)
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), r_id)
    new_run = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    c = OxmlElement("w:color")
    c.set(qn("w:val"), color)
    rPr.append(c)
    u = OxmlElement("w:u")
    u.set(qn("w:val"), "single")
    rPr.append(u)
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), "18")
    rPr.append(sz)
    new_run.append(rPr)
    t = OxmlElement("w:t")
    t.text = text
    new_run.append(t)
    hyperlink.append(new_run)
    paragraph._p.append(hyperlink)


def add_citation_runs(paragraph, text, size=11, color=INK, italic=False,
                      bold=False):
    """Add text to paragraph, rendering [n] markers as superscript teal."""
    for chunk in CIT_RE.split(text):
        if not chunk:
            continue
        if CIT_RE.fullmatch(chunk):
            r = paragraph.add_run(chunk)
            r.font.superscript = True
            r.font.size = Pt(size - 2)
            r.font.color.rgb = TEAL
            r.font.bold = True
        else:
            r = paragraph.add_run(chunk)
            r.font.size = Pt(size)
            r.font.color.rgb = color
            r.italic = italic
            r.bold = bold


def hrule(paragraph):
    p = paragraph._p
    pPr = p.get_or_add_pPr()
    pbdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "12")
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), "7B2D5E")
    pbdr.append(bottom)
    pPr.append(pbdr)


# ---- block renderers ----------------------------------------------------
def add_paragraph(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(8)
    p.paragraph_format.line_spacing = 1.25
    add_citation_runs(p, text)
    return p


def add_subheading(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run(text)
    r.bold = True
    r.font.size = Pt(12.5)
    r.font.color.rgb = TEAL
    return p


def add_list(doc, items, numbered=False):
    style = "List Number" if numbered else "List Bullet"
    for it in items:
        p = doc.add_paragraph(style=style)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.2
        add_citation_runs(p, it)


def add_callout(doc, kind, text):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    shade_cell(cell, CALLOUT_FILL.get(kind, "EEEEEE"))
    set_cell_margins(cell, 120, 120, 160, 160)
    cell.paragraphs[0].text = ""
    p = cell.paragraphs[0]
    icon = p.add_run(CALLOUT_ICON.get(kind, "\u2139") + "  ")
    icon.bold = True
    icon.font.size = Pt(12)
    icon.font.color.rgb = PLUM
    add_citation_runs(p, text)
    # spacing after
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def add_table_block(doc, spec):
    headers = spec["headers"]
    rows = spec["rows"]
    tbl = doc.add_table(rows=1, cols=len(headers))
    tbl.style = "Table Grid"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = tbl.rows[0].cells
    for i, h in enumerate(headers):
        shade_cell(hdr[i], "7B2D5E")
        set_cell_margins(hdr[i])
        para = hdr[i].paragraphs[0]
        run = para.add_run(h)
        run.bold = True
        run.font.size = Pt(9.5)
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    for r in rows:
        cells = tbl.add_row().cells
        for i, val in enumerate(r):
            set_cell_margins(cells[i])
            para = cells[i].paragraphs[0]
            add_citation_runs(para, val, size=9.5)
    cap = spec.get("caption")
    if cap:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(3)
        p.paragraph_format.space_after = Pt(10)
        add_citation_runs(p, cap, size=9, color=GREY, italic=True)


def add_figures_after(doc, section_id):
    for f in FIG_AFTER.get(section_id, []):
        path = os.path.join(ASSETS, f)
        if not os.path.exists(path):
            continue
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(8)
        run = p.add_run()
        run.add_picture(path, width=Inches(5.9))
        cap = doc.add_paragraph()
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap.paragraph_format.space_after = Pt(12)
        add_citation_runs(cap, FIG_CAPTION.get(f, ""), size=9, color=GREY,
                          italic=True)


# ---- document assembly --------------------------------------------------
def build():
    doc = Document()
    # base style
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(11)
    normal.font.color.rgb = INK

    # ---- title page ----
    eyebrow = doc.add_paragraph()
    r = eyebrow.add_run("CRITICAL FIELD REVIEW  \u00b7  INTIMATE (ANO-GENITAL) SKIN")
    r.bold = True
    r.font.size = Pt(10)
    r.font.color.rgb = TEAL

    title = doc.add_paragraph()
    title.paragraph_format.space_after = Pt(2)
    r = title.add_run(C.META["title"])
    r.bold = True
    r.font.size = Pt(26)
    r.font.color.rgb = PLUM

    sub = doc.add_paragraph()
    r = sub.add_run(C.META["subtitle"])
    r.font.size = Pt(14)
    r.font.color.rgb = INK
    hrule(sub)

    meta = doc.add_paragraph()
    meta.paragraph_format.space_before = Pt(6)
    r = meta.add_run(
        f"{C.META['date']}    \u2022    {C.META['author']}    \u2022    "
        f"{len(C.REFERENCES)} references    \u2022    {len(C.FIGURES)} figures")
    r.font.size = Pt(10.5)
    r.font.color.rgb = GREY

    kw = doc.add_paragraph()
    r = kw.add_run("Keywords: ")
    r.bold = True
    r.font.size = Pt(10)
    r2 = kw.add_run(" \u00b7 ".join(C.META["keywords"]))
    r2.font.size = Pt(10)
    r2.font.color.rgb = TEAL

    # ---- abstract ----
    ah = doc.add_paragraph()
    ah.paragraph_format.space_before = Pt(10)
    r = ah.add_run("Abstract")
    r.bold = True
    r.font.size = Pt(15)
    r.font.color.rgb = PLUM
    abox = doc.add_table(rows=1, cols=1)
    acell = abox.cell(0, 0)
    shade_cell(acell, "F5EEF3")
    set_cell_margins(acell, 140, 140, 180, 180)
    ap = acell.paragraphs[0]
    add_citation_runs(ap, C.ABSTRACT)
    scope = doc.add_paragraph()
    scope.paragraph_format.space_before = Pt(6)
    add_citation_runs(scope, C.META["scope_note"], size=10, color=GREY,
                      italic=True)

    doc.add_page_break()

    # ---- sections ----
    for s in C.SECTIONS:
        h = doc.add_heading(level=1)
        run = h.add_run(s["title"])
        run.font.color.rgb = PLUM
        run.font.size = Pt(17)
        for b in s["blocks"]:
            t = b["t"]
            v = b["v"]
            if t == "p":
                add_paragraph(doc, v)
            elif t == "h":
                add_subheading(doc, v)
            elif t == "ul":
                add_list(doc, v, numbered=False)
            elif t == "ol":
                add_list(doc, v, numbered=True)
            elif t == "callout":
                add_callout(doc, v.get("kind", "info"), v["text"])
            elif t == "table":
                add_table_block(doc, v)
        add_figures_after(doc, s["id"])

    # ---- references ----
    doc.add_page_break()
    h = doc.add_heading(level=1)
    run = h.add_run("References")
    run.font.color.rgb = PLUM
    run.font.size = Pt(17)
    note = doc.add_paragraph()
    add_citation_runs(note, ("Compiled 6 August 2026 via structured literature "
                             "search; anchor primary sources individually "
                             "verified. Every entry carries a resolvable link."),
                      size=9.5, color=GREY, italic=True)
    for ref in C.REFERENCES:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.left_indent = Inches(0.35)
        p.paragraph_format.first_line_indent = Inches(-0.35)
        num = p.add_run(f"[{ref['n']}] ")
        num.bold = True
        num.font.color.rgb = PLUM
        num.font.size = Pt(10)
        a = p.add_run(f"{ref['authors']} ")
        a.bold = True
        a.font.size = Pt(10)
        yt = p.add_run(f"({ref['year']}). {ref['title']}. ")
        yt.font.size = Pt(10)
        ven = p.add_run(f"{ref['venue']}. ")
        ven.italic = True
        ven.font.size = Pt(10)
        add_hyperlink(p, ref["url"], ref["url"])

    # ---- footer note ----
    doc.add_paragraph()
    fp = doc.add_paragraph()
    add_citation_runs(
        fp,
        ("Transparency & disclaimer. This is an interpretive, deliberately "
         "critical scholarly synthesis, not systematic-review-grade evidence, "
         "and not clinical advice. Figures are illustrative syntheses of the "
         "cited literature, not primary data."),
        size=9, color=GREY, italic=True)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    doc.save(OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    build()
