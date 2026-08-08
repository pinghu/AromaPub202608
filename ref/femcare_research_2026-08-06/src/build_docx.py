"""
build_docx.py
=============
Builds the Word (.docx) edition of the report from ``data.py`` using python-docx.

Structure mirrors the HTML report so the two stay content-equivalent:
  Title / disclaimer -> Executive KPIs -> section-by-section prose & tables ->
  embedded matplotlib figures -> numbered reference list.

Citations appear inline as bracketed numbers "[n]" that match the numbered
reference list at the end (same numbering scheme as the HTML report).
"""

import os
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT

import data as D
import charts

OUT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "femcare_report.docx"))

# Shared brand colours (match the HTML palette).
PLUM = RGBColor(0x7A, 0x49, 0x88)
ROSE = RGBColor(0xC0, 0x57, 0x80)
MUTED = RGBColor(0x6B, 0x66, 0x75)

# 1-based reference numbering in definition order (identical to the HTML report).
REF_INDEX = {k: i + 1 for i, k in enumerate(D.REFERENCES.keys())}


def cites(keys):
    """Return an inline citation string like ' [3, 7]' for a list of ref keys."""
    nums = sorted(REF_INDEX[k] for k in keys)
    return " [" + ", ".join(str(n) for n in nums) + "]"


# --- low-level styling helpers ---------------------------------------------
def _style_base(doc):
    """Set a clean default font for the whole document."""
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10.5)


def heading(doc, text, level=1):
    """Add a coloured heading and return the paragraph."""
    h = doc.add_heading(text, level=level)
    for run in h.runs:
        run.font.color.rgb = PLUM if level == 1 else ROSE
    return h


def para(doc, text, cite_keys=None, italic=False, muted=False, size=10.5):
    """Add a body paragraph, optionally appending an inline citation marker."""
    p = doc.add_paragraph()
    run = p.add_run(text + (cites(cite_keys) if cite_keys else ""))
    run.italic = italic
    run.font.size = Pt(size)
    if muted:
        run.font.color.rgb = MUTED
    return p


def bullet(doc, text, cite_keys=None, bold_lead=None):
    """Add a bulleted list item; ``bold_lead`` is emphasised at the start."""
    p = doc.add_paragraph(style="List Bullet")
    if bold_lead:
        r = p.add_run(bold_lead + ": ")
        r.bold = True
    p.add_run(text + (cites(cite_keys) if cite_keys else ""))
    return p


def add_table(doc, headers, rows):
    """Add a styled table. ``rows`` is a list of cell-string tuples."""
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Light Grid Accent 4"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = table.rows[0].cells
    for i, h in enumerate(headers):
        hdr[i].text = ""
        run = hdr[i].paragraphs[0].add_run(h)
        run.bold = True
        run.font.size = Pt(9)
    for row in rows:
        cells = table.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = ""
            run = cells[i].paragraphs[0].add_run(str(val))
            run.font.size = Pt(9)
    return table


def add_figure(doc, path, caption):
    """Embed a PNG centred, with an italic caption beneath."""
    doc.add_picture(path, width=Inches(6.0))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = cap.add_run(caption)
    r.italic = True
    r.font.size = Pt(8.5)
    r.font.color.rgb = MUTED


# --- document sections ------------------------------------------------------
def build():
    D.validate()                 # fail fast on orphan citations
    figs = charts.build_all()    # regenerate PNGs so they match current data

    doc = Document()
    _style_base(doc)

    # ---- Title block ----
    title = doc.add_heading(D.REPORT_TITLE, level=0)
    for run in title.runs:
        run.font.color.rgb = PLUM
    sub = doc.add_paragraph()
    sr = sub.add_run(D.REPORT_SUBTITLE)
    sr.italic = True
    sr.font.size = Pt(11)
    sr.font.color.rgb = MUTED
    doc.add_paragraph(f"Compiled {D.REPORT_DATE.strftime('%B %d, %Y')}")

    disc = doc.add_paragraph()
    dr = disc.add_run("Disclaimer: " + D.DISCLAIMER)
    dr.italic = True
    dr.font.size = Pt(8.5)
    dr.font.color.rgb = MUTED

    # ---- Executive snapshot ----
    heading(doc, "1. Executive snapshot", 1)
    para(doc,
         "Feminine (\u201cfem\u201d) care spans menstrual products, external intimate cleansing and "
         "vaginal-health therapeutics. It is a large, fast-growing market being reshaped by "
         "sustainability, transparency and femtech, while research increasingly links intimate-care "
         "practices \u2014 especially douching \u2014 to vaginal disease, and shows that a \u201chealthy\u201d "
         "baseline differs by ethnicity and life stage.")
    bullet(doc, f"Estimated at USD {D.MARKET_SIZE['low'][0]:.0f}\u2013{D.MARKET_SIZE['high'][0]:.0f} billion in 2024, "
                f"growing ~{D.MARKET_SIZE['cagr_pct_range'][0]}\u2013{D.MARKET_SIZE['cagr_pct_range'][1]}% CAGR.",
           ["GVR", "FBI"], bold_lead="Market")
    bullet(doc, "Sanitary pads (~42%) lead; reusables (cups, period underwear) grow fastest.",
           ["GVR", "NONWOVENS"], bold_lead="Categories")
    bullet(doc, "Douching \u2192 bacterial vaginosis is the clearest product/practice\u2013disease link; "
                "talc\u2013ovarian-cancer remains contested and heavily litigated.",
           ["NIJRMS_DOUCHE", "IARC_TALC"], bold_lead="Health")
    bullet(doc, "\u201cHealthy = Lactobacillus-dominant\u201d is a European-descent-derived benchmark; "
                "Black and Hispanic women more often carry diverse (CST IV) microbiomes.",
           ["EVVY_RACE", "PUBMED_DIVERSE"], bold_lead="Equity")
    add_figure(doc, figs["market"], "Figure 1. Global market-size estimate envelope, 2024\u20132032.")

    # ---- Categories ----
    heading(doc, "2. Product categories, usage & the problems they address", 1)
    para(doc, "Menstrual care dominates revenue; intimate washes and deodorants sell largely on "
              "\u201cfreshness\u201d and face clinical scepticism.")
    add_table(doc,
              ["Category", "Share", "Usage", "Problem addressed", "Notes"],
              [(c["name"], f"{c['share']}%", c["usage"], c["problem"], c["notes"] + cites(c["cites"]))
               for c in D.CATEGORIES])
    add_figure(doc, figs["categories"], "Figure 2. Approximate revenue share by product category.")

    # ---- Claims ----
    heading(doc, "3. Marketing claims vs the evidence", 1)
    para(doc, "The recurring clinical message (e.g. ACOG): the vagina is self-cleaning; if a product "
              "is used it should be external, unscented and pH-appropriate.", ["ACOG_HYGIENE"])
    add_table(doc,
              ["Claim", "Implies", "Evidence", "Verdict"],
              [(c["claim"], c["meaning"], c["evidence"] + cites(c["cites"]), c["verdict"])
               for c in D.CLAIMS])

    # ---- Safety ----
    heading(doc, "4. Special concerns & safety evaluations", 1)
    para(doc, "Safety debate centres on chemical exposure (PFAS, fragrance, talc), device risk (TSS) "
              "and practices (douching). A 2026 FDA study found heavy-metal release from tampons to be "
              "negligible, tempering 2024 headlines.", ["RAPS_FDA", "RIGHTASRAIN"])
    for s in sorted(D.SAFETY, key=lambda x: -x["severity"]):
        p = doc.add_paragraph()
        r = p.add_run(f"{s['topic']} \u2014 {s['level']}. ")
        r.bold = True
        p.add_run(s["finding"] + cites(s["cites"]))
        sp = doc.add_paragraph()
        sr = sp.add_run("Status: " + s["status"])
        sr.italic = True
        sr.font.size = Pt(9)
        sr.font.color.rgb = MUTED
    add_figure(doc, figs["safety"], "Figure 3. Safety topics ranked by a heuristic concern level.")
    heading(doc, "Regulatory snapshot", 2)
    for name, text, c in D.REGULATION:
        bullet(doc, text, c, bold_lead=name)

    # ---- Disease links ----
    heading(doc, "5. Links to vaginal & women\u2019s-health disease", 1)
    add_table(doc,
              ["Condition", "Link to products / practices", "Downstream impact"],
              [(d["disease"], d["link"] + cites(d["cites"]), d["downstream"]) for d in D.DISEASE_LINKS])

    # ---- Ethnicity & populations ----
    heading(doc, "6. Ethnicity, global market & special populations", 1)
    heading(doc, "Ethnicity & the vaginal microbiome", 2)
    para(doc, D.ETHNICITY_NOTES, D.ETHNICITY_BV["cites"])
    e = D.ETHNICITY_BV
    add_table(doc,
              ["Group", "BV prevalence*", "Typical microbiome"],
              [(g, f"{p}%", m) for g, p, m in zip(e["groups"], e["bv_prevalence_pct"], e["dominant_microbiome"])])
    para(doc, "*Illustrative US prevalence; varies by diagnostic definition and geography.", muted=True, size=8.5)
    add_figure(doc, figs["ethnicity"], "Figure 4. Illustrative BV prevalence by ethnicity (US studies).")

    heading(doc, "Special populations (incl. overweight / obesity)", 2)
    for p in D.SPECIAL_POPULATIONS:
        bullet(doc, p["finding"], p["cites"], bold_lead=p["group"])

    heading(doc, "Global market & regional differences", 2)
    para(doc, "Asia-Pacific is the largest and fastest-growing region (~33% of value), driven by rising "
              "awareness and access programmes; North America and Europe skew premium, organic and reusable.",
         ["GVR", "SMR"])
    add_figure(doc, figs["regional"], "Figure 5. Regional share of global market value (2024, approx.).")
    heading(doc, "Global equity & period poverty", 2)
    for stat, desc, c in D.PERIOD_POVERTY:
        bullet(doc, desc, c, bold_lead=stat)

    # ---- Market, brands, consumers, trends ----
    heading(doc, "7. Major brands, consumer needs & market trends", 1)
    heading(doc, "Major brands & companies", 2)
    add_table(doc,
              ["Company", "Key brands", "Position"],
              [(name, brands, note + cites(c)) for name, brands, note, c in D.BRANDS])
    heading(doc, "Main consumer needs", 2)
    for n, desc, c in D.CONSUMER_NEEDS:
        bullet(doc, desc, c, bold_lead=n)
    heading(doc, "Where the market is heading", 2)
    for t, desc, c in D.TRENDS:
        bullet(doc, desc, c, bold_lead=t)

    # ---- Gaps ----
    heading(doc, "8. Research & market gaps", 1)
    para(doc, "Despite the market\u2019s size, the underlying science is under-resourced. The biggest "
              "opportunities sit at the intersection of funding, diagnostics, diversity and transparency.")
    for t, desc, c in D.GAPS:
        bullet(doc, desc, c, bold_lead=t)

    # ---- References ----
    doc.add_page_break()
    heading(doc, "References", 1)
    para(doc, f"{len(D.REFERENCES)} sources, numbered in order of first appearance.", muted=True, size=9)
    for k, meta in D.REFERENCES.items():
        p = doc.add_paragraph()
        num = p.add_run(f"[{REF_INDEX[k]}] ")
        num.bold = True
        num.font.color.rgb = ROSE
        num.font.size = Pt(9)
        t = p.add_run(f"{meta['title']}. ")
        t.bold = True
        t.font.size = Pt(9)
        src = p.add_run(f"{meta['source']}, {meta['year']}. ")
        src.italic = True
        src.font.size = Pt(9)
        url = p.add_run(meta["url"])
        url.font.size = Pt(8.5)
        url.font.color.rgb = MUTED

    doc.save(OUT)
    return OUT


if __name__ == "__main__":
    path = build()
    print(f"Wrote Word report: {path} ({os.path.getsize(path)/1024:.1f} KB)")
