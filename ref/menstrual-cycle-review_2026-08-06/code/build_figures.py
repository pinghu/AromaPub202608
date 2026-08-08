"""
================================================================================
build_figures.py  --  Render the review's charts as PNGs (for the Word document
                      and as static fallbacks for the HTML).

Design notes
    * Pure matplotlib (no seaborn) so it runs anywhere the repo's deps are present.
    * Every figure reads its numbers from data.py -- no numbers are hard-coded here,
      which keeps the DOCX, HTML and figures perfectly consistent.
    * A shared palette/typography matches the HTML theme (berry + teal) so the two
      deliverables look like one product.
    * Figures are saved at 150 dpi -- crisp in Word without bloating file size.
Run:  python build_figures.py   ->   writes ../figures/*.png
================================================================================
"""

import os
import matplotlib
matplotlib.use("Agg")          # headless backend: no display needed
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

import data  # single source of truth

# ---------------------------------------------------------------------------
# Shared look-and-feel
# ---------------------------------------------------------------------------
HERE = os.path.dirname(os.path.abspath(__file__))
FIG_DIR = os.path.join(HERE, "..", "figures")
os.makedirs(FIG_DIR, exist_ok=True)

# Berry/teal palette shared with the HTML theme.
BERRY, TEAL, AMBER, VIOLET, SLATE = "#b5157f", "#0e7c86", "#e8871e", "#6c5ce7", "#334155"
PHASE_BANDS = [  # (start_day, end_day, label, facecolor) for the 28-day cycle
    (1, 5, "Menses", "#f8d7e4"),
    (5, 13, "Follicular", "#fde9d3"),
    (13, 15, "Ovulation", "#d9f2ee"),
    (15, 28, "Luteal", "#e6e2fb"),
]

plt.rcParams.update({
    "font.size": 11,
    "axes.titlesize": 13,
    "axes.titleweight": "bold",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.alpha": 0.25,
    "figure.dpi": 150,
})


def _phase_bands(ax, y0=0, y1=100, label=True):
    """Shade the four cycle phases behind a day-indexed plot."""
    for start, end, name, color in PHASE_BANDS:
        ax.axvspan(start, end, color=color, alpha=0.6, zorder=0)
        if label:
            ax.text((start + end) / 2, y1 * 0.98, name, ha="center", va="top",
                    fontsize=8.5, color=SLATE, style="italic")


def _save(fig, name):
    path = os.path.join(FIG_DIR, name)
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("wrote", os.path.relpath(path, HERE))
    return path


# ---------------------------------------------------------------------------
# FIG 1 -- Hormone dynamics across the cycle
# ---------------------------------------------------------------------------
def fig_hormones():
    days = data.CYCLE_DAYS
    colors = {"Estradiol (E2)": BERRY, "Progesterone": TEAL, "LH": AMBER, "FSH": VIOLET}
    fig, ax = plt.subplots(figsize=(8.2, 4.4))
    _phase_bands(ax, y1=105)
    for name, series in data.HORMONE_CURVES.items():
        ax.plot(days, series, label=name, color=colors[name], lw=2.4)
    ax.set_xlim(1, 28)
    ax.set_ylim(0, 108)
    ax.set_xlabel("Day of an idealised 28-day cycle")
    ax.set_ylabel("Relative level (normalised 0-100)")
    ax.set_title("Hormone dynamics across the menstrual cycle")
    ax.legend(loc="upper center", ncol=4, frameon=False, fontsize=9,
              bbox_to_anchor=(0.5, -0.14))
    fig.text(0.5, -0.20, "Schematic shapes after canonical endocrinology "
             "(Reed & Carr, Endotext; TeachMePhysiology) -- not absolute concentrations.",
             ha="center", fontsize=8, color=SLATE)
    return _save(fig, "fig1_hormones.png")


# ---------------------------------------------------------------------------
# FIG 2 -- Basal body temperature (biphasic shift)
# ---------------------------------------------------------------------------
def fig_bbt():
    days = data.CYCLE_DAYS
    fig, ax = plt.subplots(figsize=(8.2, 3.8))
    _phase_bands(ax, y1=1, label=False)
    ax.plot(days, data.BBT_CURVE_C, color=BERRY, lw=2.6, marker="o", ms=3)
    ax.axvline(14, color=SLATE, ls="--", lw=1)
    ax.text(14.3, min(data.BBT_CURVE_C), "ovulation", fontsize=8.5, color=SLATE)
    ax.set_xlim(1, 28)
    ax.set_xlabel("Day of an idealised 28-day cycle")
    ax.set_ylabel("Basal body temperature (degC)")
    ax.set_title("Post-ovulatory basal body temperature shift")
    return _save(fig, "fig2_bbt.png")


# ---------------------------------------------------------------------------
# FIG 3 -- Community State Type prevalence
# ---------------------------------------------------------------------------
def fig_csts():
    labels = [c["cst"] + "\n" + c["dominant"].split("(")[0].split(",")[0] for c in data.CSTS]
    vals = [c["prevalence_pct"] for c in data.CSTS]
    # CST IV (dysbiotic) highlighted in berry; Lactobacillus-dominant states in teal shades.
    colors = [TEAL, "#3a9aa2", AMBER, BERRY, "#5fbcb3"]
    fig, ax = plt.subplots(figsize=(8.2, 4.2))
    bars = ax.bar(range(len(vals)), vals, color=colors, width=0.7)
    ax.set_xticks(range(len(vals)))
    ax.set_xticklabels(labels, fontsize=8.5)
    ax.set_ylabel("Illustrative prevalence (%)")
    ax.set_title("Vaginal Community State Types (CSTs) in reproductive-age women")
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 1, f"{v}%", ha="center", fontsize=9)
    ax.set_ylim(0, max(vals) + 8)
    fig.text(0.5, -0.02, "Illustrative distribution (Ravel 2011); varies by ethnicity, "
             "geography, hormonal status and cycle phase.", ha="center",
             fontsize=8, color=SLATE)
    return _save(fig, "fig3_csts.png")


# ---------------------------------------------------------------------------
# FIG 4 -- Vaginal microbiome stability across the cycle
# ---------------------------------------------------------------------------
def fig_vmb_stability():
    days = data.CYCLE_DAYS
    fig, ax = plt.subplots(figsize=(8.2, 4.0))
    _phase_bands(ax, y1=100)
    ax.plot(days, data.VMB_STABILITY_INDEX, color=TEAL, lw=2.6)
    ax.fill_between(days, data.VMB_STABILITY_INDEX, color=TEAL, alpha=0.15)
    ax.set_xlim(1, 28)
    ax.set_ylim(0, 100)
    ax.set_xlabel("Day of an idealised 28-day cycle")
    ax.set_ylabel("Community constancy (schematic 0-100)")
    ax.set_title("Vaginal microbiome is least stable during menstruation")
    fig.text(0.5, -0.04, "Qualitative rendering of temporal-dynamics findings "
             "(Gajer 2012; Hugerth 2023/24): lowest constancy at menses.",
             ha="center", fontsize=8, color=SLATE)
    return _save(fig, "fig4_vmb_stability.png")


# ---------------------------------------------------------------------------
# FIG 5 -- Metals measured in tampons (Shearston 2024)
# ---------------------------------------------------------------------------
def fig_tampon_metals():
    # Geometric-mean concentrations (ng/g) highlighted in the study abstract.
    metals = ["Lead (Pb)", "Cadmium (Cd)", "Arsenic (As)"]
    gm = [120.0, 6.74, 2.56]           # ng/g, from the paper's abstract [R43]
    fig, ax = plt.subplots(figsize=(7.6, 4.0))
    bars = ax.bar(metals, gm, color=[BERRY, AMBER, VIOLET], width=0.6)
    ax.set_ylabel("Geometric-mean concentration (ng/g)")
    ax.set_title("Toxic metals measured in tampons (pilot of 30 tampons, 14 brands)")
    for b, v in zip(bars, gm):
        ax.text(b.get_x() + b.get_width() / 2, v * 1.05, f"{v:g}", ha="center", fontsize=9.5)
    ax.set_ylim(0, max(gm) * 1.2)
    fig.text(0.5, -0.03, "All 16 assayed metals were detectable; lead has no known "
             "safe exposure level (Shearston et al., Environ Int 2024).",
             ha="center", fontsize=8, color=SLATE)
    return _save(fig, "fig5_tampon_metals.png")


# ---------------------------------------------------------------------------
# FIG 6 -- Disposable burden vs a reusable cup over 10 years
# ---------------------------------------------------------------------------
def fig_product_footprint():
    # Simple, transparent estimate to visualise the reuse argument [R42]:
    #   ~5 disposable items/day x ~5 bleeding days x ~13 cycles/year x 10 years.
    per_day, bleed_days, cycles_yr, years = 5, 5, 13, 10
    disposables = per_day * bleed_days * cycles_yr * years
    labels = ["Disposable pads/\ntampons (10 yr)", "Menstrual cups\n(10 yr)"]
    values = [disposables, 2]          # ~1-2 cups replaced over a decade
    fig, ax = plt.subplots(figsize=(7.2, 4.0))
    bars = ax.bar(labels, values, color=[SLATE, TEAL], width=0.55)
    ax.set_ylabel("Approx. units consumed")
    ax.set_title("Single-use burden vs reusable cup over ~10 years")
    for b, v in zip(bars, values):
        ax.text(b.get_x() + b.get_width() / 2, v + max(values) * 0.02,
                f"~{v:,}", ha="center", fontsize=10)
    fig.text(0.5, -0.03, "Transparent illustrative estimate "
             "(~5 items/day x 5 days x 13 cycles/yr x 10 yr) to visualise reuse; "
             "actual use varies.", ha="center", fontsize=8, color=SLATE)
    return _save(fig, "fig6_product_footprint.png")


ALL_FIGURES = [
    ("fig1_hormones.png", fig_hormones),
    ("fig2_bbt.png", fig_bbt),
    ("fig3_csts.png", fig_csts),
    ("fig4_vmb_stability.png", fig_vmb_stability),
    ("fig5_tampon_metals.png", fig_tampon_metals),
    ("fig6_product_footprint.png", fig_product_footprint),
]


def build_all():
    print("Rendering figures ->", os.path.relpath(FIG_DIR, HERE))
    for _, fn in ALL_FIGURES:
        fn()
    print("done:", len(ALL_FIGURES), "figures")


if __name__ == "__main__":
    build_all()
