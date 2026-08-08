"""
================================================================================
build_docx.py  --  Assemble the review as a Microsoft Word (.docx) document.

Structure (a conventional narrative-review layout):
    Title block -> Abstract -> auto Table of Contents field -> numbered sections
    with embedded figures and tables -> numbered, hyperlinked reference list.

Implementation notes
    * Content/tables/figures/refs all come from data.py + ../figures/*.png so the
      Word file always matches the HTML.
    * python-docx has no high-level hyperlink or TOC helper, so two small helpers
      (`add_hyperlink`, `add_toc`) drop the required WordprocessingML directly.
    * Inline [Rn] tags in the prose are converted to superscript hyperlinks that
      jump to the reference list.
Run:  python build_docx.py   ->   ../output/menstrual_cycle_review.docx
================================================================================
"""

import os
import re
import docx
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

import data

HERE = os.path.dirname(os.path.abspath(__file__))
FIG_DIR = os.path.join(HERE, "..", "figures")
OUT_DIR = os.path.join(HERE, "..", "output")
os.makedirs(OUT_DIR, exist_ok=True)
OUT = os.path.join(OUT_DIR, "menstrual_cycle_review.docx")

BERRY = RGBColor(0xB5, 0x15, 0x7F)
TEAL = RGBColor(0x0E, 0x7C, 0x86)
SLATE = RGBColor(0x33, 0x41, 0x5B)

# Map every reference id to its list position (1-based) for superscript numbering.
REF_INDEX = {r[0]: i + 1 for i, r in enumerate(data.REFERENCES)}
TAG_RE = re.compile(r"\[(R\d+)\]")


# ---------------------------------------------------------------------------
# Low-level Word helpers
# ---------------------------------------------------------------------------
def add_hyperlink(paragraph, url, text, color="0563C1", underline=True, superscript=False):
    """Append a clickable hyperlink run to `paragraph` (python-docx lacks this)."""
    part = paragraph.part
    r_id = part.relate_to(url, docx.opc.constants.RELATIONSHIP_TYPE.HYPERLINK,
                          is_external=True)
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), r_id)
    new_run = OxmlElement("w:r")
    rpr = OxmlElement("w:rPr")
    if color:
        c = OxmlElement("w:color"); c.set(qn("w:val"), color); rpr.append(c)
    if underline:
        u = OxmlElement("w:u"); u.set(qn("w:val"), "single"); rpr.append(u)
    if superscript:
        va = OxmlElement("w:vertAlign"); va.set(qn("w:val"), "superscript"); rpr.append(va)
    new_run.append(rpr)
    t = OxmlElement("w:t"); t.text = text; new_run.append(t)
    hyperlink.append(new_run)
    paragraph._p.append(hyperlink)
    return hyperlink


def add_toc(document):
    """Insert an auto-updating Table of Contents field (levels 1-2)."""
    p = document.add_paragraph()
    run = p.add_run()
    fldStart = OxmlElement("w:fldChar"); fldStart.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText"); instr.set(qn("xml:space"), "preserve")
    instr.text = 'TOC \\o "1-2" \\h \\z \\u'
    fldSep = OxmlElement("w:fldChar"); fldSep.set(qn("w:fldCharType"), "separate")
    tmp = OxmlElement("w:t"); tmp.text = "Right-click and 'Update Field' to build the contents."
    fldEnd = OxmlElement("w:fldChar"); fldEnd.set(qn("w:fldCharType"), "end")
    for el in (fldStart, instr, fldSep, tmp, fldEnd):
        run._r.append(el)


def add_rich(paragraph, text):
    """Add `text` to a paragraph, turning [Rn] tags into superscript ref-number links."""
    pos = 0
    for m in TAG_RE.finditer(text):
        if m.start() > pos:
            paragraph.add_run(text[pos:m.start()])
        rid = m.group(1)
        num = REF_INDEX.get(rid)
        if num:
            url = next((u for i, _c, u in data.REFERENCES if i == rid), None)
            add_hyperlink(paragraph, url, str(num), superscript=True)
        pos = m.end()
    if pos < len(text):
        paragraph.add_run(text[pos:])


def body(document, text, italic=False, space_after=8):
    p = document.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after)
    add_rich(p, text)
    if italic:
        for r in p.runs:
            r.italic = True
    return p


def h1(document, text):
    document.add_heading(text, level=1)


def h2(document, text):
    document.add_heading(text, level=2)


def bullet(document, text):
    p = document.add_paragraph(style="List Bullet")
    add_rich(p, text)
    return p


def add_figure(document, filename, caption):
    """Insert a centred figure with an italic caption, if the PNG exists."""
    path = os.path.join(FIG_DIR, filename)
    if not os.path.exists(path):
        return
    document.add_picture(path, width=Inches(6.2))
    document.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap = document.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = cap.add_run(caption)
    run.italic = True
    run.font.size = Pt(9)
    run.font.color.rgb = SLATE
    cap.paragraph_format.space_after = Pt(12)


def styled_table(document, headers, rows, widths=None):
    """Build a bordered 'Light Grid Accent'-style table with a coloured header row."""
    table = document.add_table(rows=1, cols=len(headers))
    table.style = "Light List Accent 1"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = table.rows[0].cells
    for i, htext in enumerate(headers):
        hdr[i].text = ""
        run = hdr[i].paragraphs[0].add_run(htext)
        run.bold = True
        run.font.size = Pt(9.5)
    for row in rows:
        cells = table.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = ""
            # Support inline reference tags inside table cells too.
            add_rich(cells[i].paragraphs[0], str(val))
            for r in cells[i].paragraphs[0].runs:
                r.font.size = Pt(9)
    if widths:
        for row in table.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Inches(w)
    document.add_paragraph().paragraph_format.space_after = Pt(6)
    return table


# ---------------------------------------------------------------------------
# Document assembly
# ---------------------------------------------------------------------------
def build():
    doc = Document()

    # Base typography
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(11)

    # Colour the heading styles to match the theme.
    for lvl, color in ((1, BERRY), (2, TEAL)):
        st = doc.styles[f"Heading {lvl}"]
        st.font.color.rgb = color
        st.font.name = "Calibri"

    # ---- Title block ----
    t = doc.add_paragraph()
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = t.add_run(data.META["title"])
    run.bold = True
    run.font.size = Pt(24)
    run.font.color.rgb = BERRY

    sub = doc.add_paragraph()
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = sub.add_run(data.META["subtitle"])
    run.font.size = Pt(13)
    run.font.color.rgb = SLATE

    meta = doc.add_paragraph()
    meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    meta.add_run(f'{data.META["byline"]}  |  {data.META["date"]}').italic = True

    # Disclaimer call-out
    disc = doc.add_paragraph()
    disc.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = disc.add_run("Disclaimer: " + data.META["disclaimer"])
    r.italic = True
    r.font.size = Pt(9)
    r.font.color.rgb = SLATE

    # ---- Abstract ----
    h1(doc, "Abstract")
    body(doc, data.META["scope"])
    body(doc, "How to read this review: " + data.META["how_to_read"], italic=True)

    # ---- Table of contents ----
    h1(doc, "Contents")
    add_toc(doc)
    doc.add_page_break()

    # ---- 1. Introduction ----
    h1(doc, "1. Introduction: the cycle as a vital sign")
    body(doc, "The menstrual cycle is a coordinated neuro-endocrine program that "
              "prepares the body for possible pregnancy roughly once a month from menarche "
              "to menopause. Modern clinical guidance treats it as a 'fifth vital sign': "
              "its frequency, regularity, duration and volume are informative about "
              "reproductive and general health, and clear deviations warrant evaluation. "
              "[R33][R34] This review connects four often-siloed strands -- physiology, the "
              "microbiome, menstrual care/products, and the research gaps that link them.")
    styled_table(
        doc,
        ["Parameter", "Normal range", "Notes"],
        [[param, normal, note] for param, normal, note in data.CYCLE_PARAMETERS],
        widths=[1.9, 1.4, 3.0],
    )
    body(doc, data.CYCLE_PARAMETERS_NOTE, italic=True)

    # ---- 2. Physiology ----
    h1(doc, "2. Physiology of the menstrual cycle")
    body(doc, "The hypothalamic-pituitary-ovarian (HPO) axis couples an ovarian cycle "
              "(follicular -> ovulation -> luteal) to a uterine cycle (menstrual -> "
              "proliferative -> secretory). Pulsatile GnRH drives pituitary FSH and LH; "
              "ovarian estradiol and progesterone feed back to shape the next step. [R32][R35]")
    styled_table(
        doc,
        ["Phase", "Days", "Dominant hormones", "Key events"],
        [[p["name"], p["days"], p["hormones"], p["hallmarks"]] for p in data.PHASES],
        widths=[1.4, 0.9, 1.7, 2.6],
    )
    add_figure(doc, "fig1_hormones.png",
               "Figure 1. Schematic hormone dynamics across an idealised 28-day cycle "
               "(normalised levels). Estradiol peaks pre-ovulation; an LH surge triggers "
               "ovulation; luteal progesterone dominates the second half.")
    add_figure(doc, "fig2_bbt.png",
               "Figure 2. Post-ovulatory rise in basal body temperature (~0.3-0.5 degC), "
               "the basis of temperature-based fertility awareness.")

    # ---- 3. Whole-body changes ----
    h1(doc, "3. Whole-body and health changes across the cycle")
    body(doc, "Cyclic sex-steroid swings are felt well beyond the uterus. The table below "
              "summarises system-level changes many people experience.")
    for item in data.BODY_SYSTEMS:
        p = doc.add_paragraph(style="List Bullet")
        run = p.add_run(item[0] + ": "); run.bold = True
        add_rich(p, item[1])

    # ---- 4. Vaginal microbiome ----
    h1(doc, "4. The vaginal microbiome: Community State Types")
    body(doc, "Unlike the gut, a healthy vaginal community is typically LOW in diversity "
              "and dominated by a single Lactobacillus species that acidifies the niche via "
              "lactic acid (pH < 4.5). Ravel's five Community State Types (CSTs) remain the "
              "field's shared vocabulary. [R1]")
    styled_table(
        doc,
        ["CST", "Dominant taxon", "pH", "Diversity", "Risk", "Prev.%"],
        [[c["cst"], c["dominant"], c["ph"], c["diversity"], c["risk"],
          str(c["prevalence_pct"])] for c in data.CSTS],
        widths=[0.7, 2.1, 0.8, 1.0, 1.1, 0.6],
    )
    body(doc, data.CST_NOTE, italic=True)
    add_figure(doc, "fig3_csts.png",
               "Figure 3. Illustrative CST distribution in reproductive-age women; "
               "L. crispatus (CST I) is most protective, CST IV is dysbiotic.")

    # ---- 5. Microbiome across the cycle ----
    h1(doc, "5. How the microbiome changes across the cycle")
    for item in data.MICROBIOME_CYCLE:
        h2(doc, item[0])
        body(doc, item[1])
    add_figure(doc, "fig4_vmb_stability.png",
               "Figure 4. The vaginal community is least stable during menstruation and "
               "most stable mid-cycle (schematic rendering of temporal-dynamics studies).")

    # ---- 6. Gut microbiome ----
    h1(doc, "6. The gut microbiome and the estrobolome")
    for item in data.GUT_ESTROBOLOME:
        p = doc.add_paragraph(style="List Bullet")
        run = p.add_run(item[0] + ": "); run.bold = True
        add_rich(p, item[1])

    # ---- 7. Care & products ----
    h1(doc, "7. Menstrual care and products")
    body(doc, data.PRODUCTS_NOTE)
    styled_table(
        doc,
        ["Product", "Reusable", "Internal", "Wear (h)", "Lifespan", "Pros", "Cons"],
        [[p["product"], p["reusable"], p["internal"], p["wear_h"], p["lifespan"],
          p["pros"], p["cons"]] for p in data.PRODUCTS],
        widths=[1.0, 0.7, 0.7, 0.7, 1.0, 1.6, 1.6],
    )
    add_figure(doc, "fig6_product_footprint.png",
               "Figure 5. Illustrative single-use burden vs a reusable cup over ~10 years.")

    # ---- 8. Product & care safety ----
    h1(doc, "8. Product and care safety")
    for item in data.CARE_SAFETY:
        h2(doc, item[0])
        body(doc, item[1])
    add_figure(doc, "fig5_tampon_metals.png",
               "Figure 6. Geometric-mean concentrations of three toxic metals measured in "
               "tampons; all 16 assayed metals were detectable (Shearston et al. 2024). "
               "Whether they reach the bloodstream is not yet known.")

    # ---- 9. Equity & sustainability ----
    h1(doc, "9. Equity, access and sustainability")
    for item in data.EQUITY_SUSTAINABILITY:
        p = doc.add_paragraph(style="List Bullet")
        run = p.add_run(item[0] + ": "); run.bold = True
        add_rich(p, item[1])

    # ---- 10. Practical care points ----
    h1(doc, "10. Practical, evidence-informed care points")
    for tip in data.CARE_TIPS:
        bullet(doc, tip)

    # ---- 11. Key publications ----
    h1(doc, "11. Landmark publications at a glance")
    for item in data.KEY_PUBLICATIONS:
        p = doc.add_paragraph(style="List Bullet")
        run = p.add_run(item[0] + " -- "); run.bold = True
        add_rich(p, item[1])

    # ---- 12. Research gaps ----
    h1(doc, "12. Research gaps and future directions")
    for item in data.GAPS:
        h2(doc, item[0])
        body(doc, item[1])

    # ---- 13. Conclusion ----
    h1(doc, "13. Conclusion")
    body(doc, "The menstrual cycle is a whole-body, whole-ecosystem phenomenon: hormones "
              "orchestrate not only the uterus but metabolism, mood, temperature and the "
              "microbial communities of the vagina and gut, while everyday menstrual care "
              "sits at the intersection of biology, equity and the environment. The evidence "
              "base is maturing quickly, yet it remains fragmented, under-funded and "
              "unevenly representative. Closing the gaps -- causal microbiome studies, "
              "product-safety biomonitoring, inclusive cohorts and standardised methods -- "
              "would convert today's associations into tomorrow's better, fairer care.")

    # ---- References ----
    doc.add_page_break()
    h1(doc, "References")
    for i, (rid, citation, url) in enumerate(data.REFERENCES, start=1):
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(4)
        num = p.add_run(f"{i}. "); num.bold = True
        p.add_run(citation + " ")
        if url:
            add_hyperlink(p, url, url)

    doc.save(OUT)
    print("wrote", os.path.relpath(OUT, HERE),
          f"({os.path.getsize(OUT) // 1024} KB, {len(data.REFERENCES)} references)")
    return OUT


if __name__ == "__main__":
    build()
