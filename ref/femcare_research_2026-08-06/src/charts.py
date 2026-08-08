"""
charts.py
=========
Generates static PNG figures (via matplotlib) that are embedded in the Word
report. The interactive HTML report renders its own charts client-side with
Plotly.js, so these PNGs are only needed for the .docx.

Each function returns the path of the figure it wrote into ``figures/``.
All data is pulled from ``data.py`` so the figures never drift from the text.
"""

import os
import matplotlib
matplotlib.use("Agg")  # headless backend - no display needed
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

import data as D

# A calm, professional palette (teal / plum family suits the subject matter).
PALETTE = ["#7A4988", "#C05780", "#FF828B", "#E7A977", "#4C9F9C", "#3D6A8A", "#9AA5B1"]
ACCENT = "#7A4988"

FIG_DIR = os.path.join(os.path.dirname(__file__), "..", "figures")


def _ensure_dir():
    os.makedirs(FIG_DIR, exist_ok=True)


def _save(fig, name):
    """Save a figure at print resolution and return its absolute path."""
    _ensure_dir()
    path = os.path.abspath(os.path.join(FIG_DIR, name))
    fig.savefig(path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path


def market_size_chart():
    """Line + shaded band showing the market-size low/high envelope over time."""
    m = D.MARKET_SIZE
    years = m["years"]
    fig, ax = plt.subplots(figsize=(7, 4))
    # Shaded uncertainty band between vendor low & high estimates.
    ax.fill_between(years, m["low"], m["high"], color=ACCENT, alpha=0.15,
                    label="Vendor estimate range")
    ax.plot(years, m["mid"], marker="o", color=ACCENT, linewidth=2.5,
            label="Representative mid-point")
    for x, y in zip(years, m["mid"]):
        ax.annotate(f"${y:.0f}B", (x, y), textcoords="offset points",
                    xytext=(0, 10), ha="center", fontsize=9, color="#333")
    ax.set_title("Global feminine care market size (USD billion)", fontsize=12, weight="bold")
    ax.set_xlabel("Year")
    ax.set_ylabel("USD billion")
    ax.set_xticks(years)
    ax.grid(axis="y", linestyle=":", alpha=0.5)
    ax.legend(fontsize=8, frameon=False)
    ax.text(0.5, -0.22, f"CAGR ~{m['cagr_pct_range'][0]}-{m['cagr_pct_range'][1]}%",
            transform=ax.transAxes, ha="center", fontsize=9, color="#666")
    return _save(fig, "market_size.png")


def category_chart():
    """Horizontal bar chart of approximate category revenue share."""
    cats = sorted(D.CATEGORIES, key=lambda c: c["share"])
    names = [c["name"] for c in cats]
    shares = [c["share"] for c in cats]
    fig, ax = plt.subplots(figsize=(7, 4.5))
    bars = ax.barh(names, shares, color=[PALETTE[i % len(PALETTE)] for i in range(len(names))])
    for b, s in zip(bars, shares):
        ax.text(b.get_width() + 0.5, b.get_y() + b.get_height() / 2,
                f"{s}%", va="center", fontsize=9, color="#333")
    ax.set_title("Approximate revenue share by product category", fontsize=12, weight="bold")
    ax.set_xlabel("Share of category revenue (%)")
    ax.set_xlim(0, max(shares) + 6)
    ax.grid(axis="x", linestyle=":", alpha=0.5)
    return _save(fig, "categories.png")


def regional_chart():
    """Donut chart of regional value share."""
    r = D.REGIONAL_SHARE
    labels = [k for k in r if k != "cites"]
    values = [r[k] for k in labels]
    fig, ax = plt.subplots(figsize=(6, 5))
    wedges, _texts, autotexts = ax.pie(
        values, labels=labels, autopct="%1.0f%%", startangle=90,
        colors=PALETTE, wedgeprops=dict(width=0.42, edgecolor="white"),
        textprops={"fontsize": 9},
    )
    for at in autotexts:
        at.set_color("white")
        at.set_fontsize(8)
    ax.set_title("Regional share of global market value (2024, approx.)",
                 fontsize=12, weight="bold")
    return _save(fig, "regional.png")


def ethnicity_chart():
    """Bar chart: illustrative BV prevalence by ethnic group (US studies)."""
    e = D.ETHNICITY_BV
    fig, ax = plt.subplots(figsize=(6.5, 4))
    bars = ax.bar(e["groups"], e["bv_prevalence_pct"],
                  color=[PALETTE[1], PALETTE[3], PALETTE[0]])
    for b, v in zip(bars, e["bv_prevalence_pct"]):
        ax.text(b.get_x() + b.get_width() / 2, v + 1, f"{v}%",
                ha="center", fontsize=10, color="#333")
    ax.set_title("Illustrative bacterial vaginosis prevalence by ethnicity\n(US studies; varies by definition)",
                 fontsize=11, weight="bold")
    ax.set_ylabel("BV prevalence (%)")
    ax.set_ylim(0, max(e["bv_prevalence_pct"]) + 12)
    ax.grid(axis="y", linestyle=":", alpha=0.5)
    return _save(fig, "ethnicity_bv.png")


def safety_chart():
    """Diverging-style bar of a heuristic 'concern level' per safety topic."""
    items = sorted(D.SAFETY, key=lambda s: s["severity"])
    labels = [s["topic"] for s in items]
    sev = [s["severity"] for s in items]
    # Colour ramps from calmer to hotter with severity.
    ramp = {1: "#4C9F9C", 2: "#7FB27E", 3: "#E7A977", 4: "#C05780", 5: "#B23A48"}
    colors = [ramp[v] for v in sev]
    fig, ax = plt.subplots(figsize=(7, 4))
    bars = ax.barh(labels, sev, color=colors)
    for b, s, item in zip(bars, sev, items):
        ax.text(b.get_width() + 0.05, b.get_y() + b.get_height() / 2,
                item["level"], va="center", fontsize=8, color="#333")
    ax.set_title("Safety topics by heuristic concern level (1=low, 5=high)",
                 fontsize=12, weight="bold")
    ax.set_xlim(0, 6.8)
    ax.set_xlabel("Heuristic concern level")
    ax.grid(axis="x", linestyle=":", alpha=0.5)
    return _save(fig, "safety.png")


def build_all():
    """Generate every figure and return a name->path dict for the docx builder."""
    return {
        "market": market_size_chart(),
        "categories": category_chart(),
        "regional": regional_chart(),
        "ethnicity": ethnicity_chart(),
        "safety": safety_chart(),
    }


if __name__ == "__main__":
    paths = build_all()
    for k, v in paths.items():
        print(f"{k:12s} -> {v}")
