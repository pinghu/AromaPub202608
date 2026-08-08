"""
build_report.py
Generates:
  * figures/*.png  (matplotlib charts, used by the Word document)
  * ../report.docx (comprehensive Word report via python-docx)

Run:  python3 build_report.py
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import data  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
FIG = os.path.join(ROOT, "figures")
os.makedirs(FIG, exist_ok=True)

# Palette (accessible, warm/berry theme)
PLUM = "#7b2d5e"
BERRY = "#b23a72"
ROSE = "#e07a9c"
BLUSH = "#f2c4d6"
TEAL = "#2a9d8f"
AMBER = "#e9a13b"
SLATE = "#3d3a4b"
GREY = "#8a8594"

# =========================================================================
# FIGURES
# =========================================================================
def fig_cst_prevalence():
    csts = data.CSTS
    labels = [c["cst"] + "\n" + c["dominant"].replace("Lactobacillus", "L.").split("(")[0].strip()
              for c in csts]
    sizes = [c["prevalence_pct"] for c in csts]
    colors = [PLUM, BERRY, AMBER, GREY, ROSE]
    fig, ax = plt.subplots(figsize=(6.4, 5.0), subplot_kw=dict(aspect="equal"))
    wedges, _ = ax.pie(sizes, colors=colors, startangle=90,
                       wedgeprops=dict(width=0.42, edgecolor="white", linewidth=2))
    ax.legend(wedges, [f"{l}  ({s}%)" for l, s in zip(labels, sizes)],
              loc="center left", bbox_to_anchor=(0.98, 0.5), frameon=False, fontsize=9)
    ax.set_title("Illustrative distribution of vaginal Community State Types\n"
                 "(reproductive age; varies by ethnicity & hormonal status)",
                 fontsize=11, color=SLATE, weight="bold")
    fig.tight_layout()
    p = os.path.join(FIG, "cst_prevalence.png")
    fig.savefig(p, dpi=170, bbox_inches="tight")
    plt.close(fig)
    return p


def fig_cst_ph():
    csts = data.CSTS
    # midpoints parsed from pH strings like "3.8-4.5" / "5.0-6.0+"
    def mid(s):
        s = s.replace("+", "")
        lo, hi = s.split("-")
        return (float(lo) + float(hi)) / 2, float(lo), float(hi)
    names = [c["cst"] for c in csts]
    mids = [mid(c["ph"]) for c in csts]
    centers = [m[0] for m in mids]
    lows = [m[0] - m[1] for m in mids]
    highs = [m[2] - m[0] for m in mids]
    colors = [PLUM, BERRY, AMBER, GREY, ROSE]
    fig, ax = plt.subplots(figsize=(7.2, 3.8))
    ax.bar(names, centers, yerr=[lows, highs], capsize=6, color=colors,
           edgecolor="white", linewidth=1.5)
    ax.axhline(4.5, ls="--", color=TEAL, lw=1.6)
    ax.text(4.35, 4.55, "pH 4.5 — protective threshold", color=TEAL, fontsize=9,
            ha="right", va="bottom")
    ax.set_ylabel("Vaginal pH", color=SLATE)
    ax.set_ylim(3.0, 6.2)
    ax.set_title("Vaginal pH rises as protective Lactobacillus is lost (CST I \u2192 IV)",
                 fontsize=11, color=SLATE, weight="bold")
    for spine in ["top", "right"]:
        ax.spines[spine].set_visible(False)
    fig.tight_layout()
    p = os.path.join(FIG, "cst_ph.png")
    fig.savefig(p, dpi=170)
    plt.close(fig)
    return p


def fig_conditions():
    conds = sorted(data.CONDITIONS, key=lambda c: c["signal"])
    names = [c["condition"] for c in conds]
    vals = [c["signal"] for c in conds]
    cmap = {5: PLUM, 4: BERRY, 3: ROSE, 2: BLUSH}
    colors = [cmap[v] for v in vals]
    fig, ax = plt.subplots(figsize=(8.2, 5.6))
    ax.barh(names, vals, color=colors, edgecolor="white", linewidth=1.2)
    ax.set_xlim(0, 5.6)
    ax.set_xlabel("Relative strength / consistency of association with dysbiosis (illustrative)",
                  color=SLATE, fontsize=9)
    ax.set_title("Conditions linked to vaginal dysbiosis (low-Lactobacillus / CST IV)",
                 fontsize=12, color=SLATE, weight="bold")
    for spine in ["top", "right"]:
        ax.spines[spine].set_visible(False)
    legend = [Patch(facecolor=PLUM, label="Very strong"),
              Patch(facecolor=BERRY, label="Strong"),
              Patch(facecolor=ROSE, label="Moderate"),
              Patch(facecolor=BLUSH, label="Emerging")]
    ax.legend(handles=legend, loc="lower right", frameon=False, fontsize=9)
    fig.tight_layout()
    p = os.path.join(FIG, "conditions.png")
    fig.savefig(p, dpi=170)
    plt.close(fig)
    return p


# =========================================================================
# WORD DOCUMENT HELPERS
# =========================================================================
def set_cell_bg(cell, hex_color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tcPr.append(shd)


def shade_header(row, hex_color=PLUM.lstrip("#")):
    for cell in row.cells:
        set_cell_bg(cell, hex_color)
        for p in cell.paragraphs:
            for r in p.runs:
                r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
                r.font.bold = True
                r.font.size = Pt(9.5)


def add_hyperlink(paragraph, url, text):
    part = paragraph.part
    r_id = part.relate_to(url,
        "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
        is_external=True)
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), r_id)
    new_run = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    color = OxmlElement("w:color")
    color.set(qn("w:val"), "1155CC")
    rPr.append(color)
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
    return hyperlink


def style_base(doc):
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10.5)
    for lvl, sz, col in [("Heading 1", 16, PLUM), ("Heading 2", 13, BERRY),
                         ("Heading 3", 11.5, SLATE)]:
        st = doc.styles[lvl]
        st.font.name = "Calibri"
        st.font.size = Pt(sz)
        st.font.color.rgb = RGBColor.from_string(col.lstrip("#"))
        st.font.bold = True


def bullet(doc, text, bold_lead=None):
    p = doc.add_paragraph(style="List Bullet")
    if bold_lead:
        r = p.add_run(bold_lead)
        r.bold = True
        p.add_run(text)
    else:
        p.add_run(text)
    return p


def make_table(doc, headers, rows, widths=None, header_fill=PLUM):
    t = doc.add_table(rows=1, cols=len(headers))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.style = "Light Grid Accent 1"
    for i, h in enumerate(headers):
        t.rows[0].cells[i].paragraphs[0].add_run(h)
    shade_header(t.rows[0], header_fill.lstrip("#"))
    for row in rows:
        cells = t.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = ""
            para = cells[i].paragraphs[0]
            run = para.add_run(str(val))
            run.font.size = Pt(9)
    if widths:
        for i, w in enumerate(widths):
            for r in t.rows:
                r.cells[i].width = Inches(w)
    return t


# =========================================================================
# BUILD DOCUMENT
# =========================================================================
def build_docx(figs):
    d = data
    doc = Document()
    style_base(doc)

    sec = doc.sections[0]
    sec.top_margin = Inches(0.8)
    sec.bottom_margin = Inches(0.8)
    sec.left_margin = Inches(0.9)
    sec.right_margin = Inches(0.9)

    # ---- Title block ----
    t = doc.add_paragraph()
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = t.add_run(d.META["title"])
    r.font.size = Pt(24)
    r.font.bold = True
    r.font.color.rgb = RGBColor.from_string(PLUM.lstrip("#"))

    sub = doc.add_paragraph()
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rs = sub.add_run(d.META["subtitle"])
    rs.font.size = Pt(12.5)
    rs.italic = True
    rs.font.color.rgb = RGBColor.from_string(BERRY.lstrip("#"))

    meta = doc.add_paragraph()
    meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    meta.add_run(f"Compiled {d.META['date']}   |   Research synthesis 2011\u20132026").font.size = Pt(10)

    doc.add_paragraph()
    box = doc.add_paragraph()
    box.add_run("Scope.  ").bold = True
    box.add_run(d.META["scope"]).font.size = Pt(10)
    dis = doc.add_paragraph()
    rr = dis.add_run("Disclaimer.  ")
    rr.bold = True
    rr.font.color.rgb = RGBColor.from_string(BERRY.lstrip("#"))
    dis.add_run(d.META["disclaimer"]).font.size = Pt(9)

    # ---- Contents ----
    doc.add_heading("Contents", level=2)
    toc = ["1. Executive summary",
           "2. Anatomy: the intimate area is several microbiomes",
           "3. Community State Types (CSTs)",
           "4. Key learnings",
           "5. Clinical conditions & associations",
           "6. Populations specifically studied",
           "7. Therapeutics & interventions",
           "8. Key researchers & groups",
           "9. Tools & public resources",
           "10. Limitations",
           "11. Research needs / future directions",
           "12. How this helps women's care",
           "13. References"]
    for item in toc:
        p = doc.add_paragraph(item)
        p.paragraph_format.space_after = Pt(1)
        p.runs[0].font.size = Pt(10)

    # ---- 1. Executive summary ----
    doc.add_page_break()
    doc.add_heading("1. Executive summary", level=1)
    summary = (
        "The female intimate area is not one microbiome but several distinct niches \u2014 the "
        "vagina, the vulvar skin, and the cervix/cervicovaginal interface (with the low-biomass "
        "endometrium above). Uniquely in human biology, a HEALTHY vagina is LOW in microbial "
        "diversity and dominated by a single Lactobacillus species that acidifies the environment "
        "(pH < 4.5) through lactic acid, hydrogen peroxide and bacteriocins. Loss of that "
        "dominance \u2014 a shift to a high-diversity, anaerobe-rich community (Community State Type "
        "IV) \u2014 is the shared risk state behind bacterial vaginosis, sexually transmitted "
        "infections and HIV acquisition, HPV persistence and cervical cancer, infertility and poor "
        "IVF outcomes, and spontaneous preterm birth. Landmark work since Ravel's 2011 Community "
        "State Type framework, powered by culture-independent sequencing, reference catalogues "
        "(VIRGO), classifiers (VALENCIA) and citizen-science cohorts (Isala), has transformed the "
        "field. Yet major gaps remain: non-standardised methods, non-representative cohorts, a "
        "neglected vulvar niche, correlation-not-causation evidence, and few approved therapeutics. "
        "The translational promise \u2014 risk stratification in pregnancy, better recurrent-BV care "
        "with live biotherapeutics and vaginal microbiota transplantation, HPV/HIV prevention, "
        "menopause and fertility support, and a more equitable, personalised model of women's "
        "health \u2014 is large but still maturing."
    )
    doc.add_paragraph(summary)

    doc.add_heading("Headline numbers", level=3)
    for txt in [
        ("~50%+ ", "of bacterial-vaginosis cases recur within 6\u201312 months of standard antibiotics. [R19]"),
        ("~4\u00d7 ", "higher HIV-acquisition risk with high-diversity, Lactobacillus-deficient communities in young African women. [R15]"),
        (">3,000 ", "women self-sampled in the Isala citizen-science catalogue. [R18]"),
        ("5 ", "canonical Community State Types (I\u2013V); CST I = L. crispatus is the most protective. [R1]"),
    ]:
        bullet(doc, txt[1], bold_lead=txt[0])

    # ---- 2. Anatomy ----
    doc.add_heading("2. Anatomy: the intimate area is several microbiomes", level=1)
    doc.add_paragraph(
        "Grouping the 'intimate area' as one ecosystem is misleading. Each niche has a different "
        "environment, a different characteristic community, and different clinical stakes.")
    make_table(doc,
               ["Niche", "Environment", "Typical dominant microbes", "Health signature / note"],
               [[n["niche"], n["environment"], n["typical_dominants"],
                 n["signature"] + " " + n["notes"]] for n in d.NICHES],
               widths=[0.9, 1.7, 1.9, 2.4])

    # ---- 3. CSTs ----
    doc.add_heading("3. Community State Types (CSTs)", level=1)
    doc.add_paragraph(
        "The dominant framework (Ravel 2011) classifies vaginal communities into five CSTs. "
        "Four are dominated by a single protective Lactobacillus species; CST IV is a diverse, "
        "low-Lactobacillus state often called 'molecular BV'. [R1][R2]")
    make_table(doc,
               ["CST", "Dominant taxon", "pH", "Diversity", "Risk", "Implication"],
               [[c["cst"], c["dominant"], c["ph"], c["diversity"], c["risk"], c["implication"]]
                for c in d.CSTS],
               widths=[0.55, 1.7, 0.6, 0.8, 0.7, 2.9])
    note = doc.add_paragraph()
    note.add_run("Note: " + d.CST_PREVALENCE_NOTE).font.size = Pt(8.5)

    doc.add_picture(figs["cst_prevalence"], width=Inches(5.3))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_picture(figs["cst_ph"], width=Inches(6.2))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER

    # ---- 4. Key learnings ----
    doc.add_heading("4. Key learnings", level=1)
    for title, text in d.KEY_LEARNINGS:
        bullet(doc, text, bold_lead=title + " \u2014 ")

    # ---- 5. Conditions ----
    doc.add_heading("5. Clinical conditions & associations", level=1)
    doc.add_paragraph(
        "Vaginal dysbiosis behaves as a common upstream risk factor across a strikingly wide range "
        "of gynaecological, obstetric and infectious outcomes.")
    doc.add_picture(figs["conditions"], width=Inches(6.4))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    make_table(doc,
               ["Condition", "Microbiome driver", "Key point", "Refs"],
               [[c["condition"], c["driver"], c["metric"], c["refs"]] for c in d.CONDITIONS],
               widths=[1.8, 1.7, 2.6, 0.8])

    # ---- 6. Populations ----
    doc.add_heading("6. Populations specifically studied", level=1)
    for p in d.POPULATIONS:
        h = doc.add_paragraph()
        rr = h.add_run(p["group"])
        rr.bold = True
        rr.font.color.rgb = RGBColor.from_string(BERRY.lstrip("#"))
        rr.font.size = Pt(10.5)
        why = doc.add_paragraph()
        why.paragraph_format.space_after = Pt(1)
        why.add_run("Why it matters: ").italic = True
        why.add_run(p["why"]).font.size = Pt(10)
        f = doc.add_paragraph()
        f.add_run("Findings: ").italic = True
        f.add_run(p["finding"] + " " + p["refs"]).font.size = Pt(10)

    # ---- 7. Therapeutics ----
    doc.add_heading("7. Therapeutics & interventions", level=1)
    make_table(doc,
               ["Intervention", "Status", "Evidence summary", "Refs"],
               [[t["intervention"], t["status"], t["evidence"], t["refs"]]
                for t in d.THERAPEUTICS],
               widths=[1.9, 1.2, 3.0, 0.8])

    # ---- 8. Researchers ----
    doc.add_heading("8. Key researchers & groups", level=1)
    make_table(doc,
               ["Researcher(s)", "Affiliation", "Key contribution", "Refs"],
               [[r["name"], r["affil"], r["contrib"], r["refs"]] for r in d.RESEARCHERS],
               widths=[1.5, 1.9, 2.7, 0.7])

    # ---- 9. Resources ----
    doc.add_heading("9. Tools & public resources", level=1)
    for res in d.RESOURCES:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(res["name"] + " \u2014 ").bold = True
        p.add_run(res["what"] + "  ")
        add_hyperlink(p, res["link"], res["link"])

    # ---- 10. Limitations ----
    doc.add_heading("10. Limitations", level=1)
    for title, text in d.LIMITATIONS:
        bullet(doc, text, bold_lead=title + " \u2014 ")

    # ---- 11. Needs ----
    doc.add_heading("11. Research needs / future directions", level=1)
    for n in d.NEEDS:
        bullet(doc, n)

    # ---- 12. Impact ----
    doc.add_heading("12. How this helps women's care", level=1)
    for title, text in d.IMPACT:
        bullet(doc, text, bold_lead=title + " \u2014 ")

    # ---- 13. References ----
    doc.add_heading("13. References", level=1)
    doc.add_paragraph(
        "Links point to the primary article, DOI, or public resource. Foundational landmark papers "
        "(e.g. Ravel 2011, Fettweis 2019, Cohen 2020, Lev-Sagie 2019, Gosmann 2017) are cited with "
        "DOIs; other entries link to the publisher or PubMed/PMC record.").runs[0].font.size = Pt(9)
    for rid, cite, url in d.REFERENCES:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(3)
        lead = p.add_run(f"[{rid}] ")
        lead.bold = True
        lead.font.color.rgb = RGBColor.from_string(PLUM.lstrip("#"))
        p.add_run(cite + "  ").font.size = Pt(9)
        add_hyperlink(p, url, url)

    foot = doc.add_paragraph()
    foot.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fr = foot.add_run("\nGenerated by build_report.py \u00b7 data source: code/data.py \u00b7 "
                      + d.META["compiled"])
    fr.font.size = Pt(8)
    fr.font.color.rgb = RGBColor.from_string(GREY.lstrip("#"))

    out = os.path.join(ROOT, "report.docx")
    doc.save(out)
    return out


def main():
    figs = {
        "cst_prevalence": fig_cst_prevalence(),
        "cst_ph": fig_cst_ph(),
        "conditions": fig_conditions(),
    }
    print("Figures:", ", ".join(os.path.basename(v) for v in figs.values()))
    out = build_docx(figs)
    print("Wrote", os.path.realpath(out))


if __name__ == "__main__":
    main()
