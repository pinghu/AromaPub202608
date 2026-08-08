# -*- coding: utf-8 -*-
"""Generate illustrative figures for the intimate-skin review.

All figures are synthesised illustrations of the cited literature, not primary
data. Output PNGs go to ../assets/ for embedding in the HTML and DOCX reports.
"""
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.normpath(os.path.join(HERE, "..", "assets"))
os.makedirs(ASSETS, exist_ok=True)

# ---- shared style -------------------------------------------------------
PLUM = "#7b2d5e"
TEAL = "#2a7f8e"
CORAL = "#d1495b"
GOLD = "#e0a458"
INK = "#2b2b33"
GREY = "#9aa0a6"
BG = "#ffffff"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 11,
    "axes.edgecolor": INK,
    "axes.labelcolor": INK,
    "text.color": INK,
    "xtick.color": INK,
    "ytick.color": INK,
    "figure.facecolor": BG,
    "axes.facecolor": BG,
    "savefig.facecolor": BG,
})


def _save(fig, name):
    path = os.path.join(ASSETS, name)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print("wrote", path)


def fig1_timeline():
    # Evenly spaced slots (avoids label collisions from same-year events);
    # the year is shown in the label.
    events = [
        ("2011", "CST framework\nRavel, PNAS"),
        ("2020", "VIRGO + VALENCIA\nstrain & function"),
        ("2020", "LACTIN-V RCT\nNEJM"),
        ("2021", "Sham-controlled\nlaser RCT, JAMA"),
        ("2022", "Vagina-on-a-chip\nMicrobiome"),
        ("2023", "mgCSTs; PFAS in\nperiod products"),
        ("2024", "Metals in tampons;\nAI multi-omics"),
    ]
    n = len(events)
    fig, ax = plt.subplots(figsize=(12, 3.8))
    ax.axhline(0, color=GREY, lw=2, zorder=1)
    palette = [PLUM, TEAL, CORAL, GOLD]
    for i, (yr, label) in enumerate(events):
        x = i
        up = i % 2 == 0
        y = 0.9 if up else -0.9
        col = palette[i % 4]
        ax.plot([x, x], [0, y], color=col, lw=2, zorder=2)
        ax.scatter([x], [0], s=110, color=col, zorder=3, edgecolor="white")
        ax.text(x, y + (0.16 if up else -0.16), yr, ha="center",
                va="bottom" if up else "top", fontweight="bold",
                color=col, fontsize=12)
        ax.text(x, y + (0.52 if up else -0.52), label, ha="center",
                va="bottom" if up else "top", fontsize=9.5, color=INK)
    ax.set_ylim(-2.3, 2.3)
    ax.set_xlim(-0.8, n - 0.2)
    ax.axis("off")
    ax.set_title("Milestones enabling intimate-skin research",
                 fontsize=14, fontweight="bold", color=PLUM, pad=12)
    _save(fig, "fig1_timeline.png")


def fig2_methods_radar():
    axes_labels = ["Maturity", "Resolution", "In-vivo\nrelevance",
                   "Throughput", "Standardisation"]
    families = {
        "Biophysics": ([4.2, 2.6, 4.5, 4.3, 2.2], PLUM),
        "Imaging (RCM/OCT)": ([3.2, 4.6, 4.2, 2.4, 2.6], TEAL),
        "Omics": ([3.8, 4.7, 3.4, 3.0, 2.8], CORAL),
        "Organ-chip / in vitro": ([2.4, 4.2, 2.8, 2.0, 2.0], GOLD),
    }
    N = len(axes_labels)
    angles = np.linspace(0, 2 * np.pi, N, endpoint=False).tolist()
    angles += angles[:1]
    fig, ax = plt.subplots(figsize=(7.2, 6.4),
                           subplot_kw=dict(polar=True))
    ax.set_theta_offset(np.pi / 2)
    ax.set_theta_direction(-1)
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(axes_labels, fontsize=10)
    ax.set_ylim(0, 5)
    ax.set_yticks([1, 2, 3, 4, 5])
    ax.set_yticklabels(["1", "2", "3", "4", "5"], color=GREY, fontsize=8)
    for name, (vals, col) in families.items():
        v = vals + vals[:1]
        ax.plot(angles, v, color=col, lw=2, label=name)
        ax.fill(angles, v, color=col, alpha=0.12)
    ax.set_title("Method families: comparative profile\n(illustrative expert "
                 "scoring, 1\u20135)", fontsize=12, fontweight="bold",
                 color=PLUM, pad=18)
    ax.legend(loc="upper right", bbox_to_anchor=(1.28, 1.12), fontsize=9,
              frameon=False)
    _save(fig, "fig2_methods_radar.png")


def fig3_barrier_bars():
    metrics = ["Barrier loss\n(TEWL, relative)", "Hydration\n(relative)",
               "Surface pH"]
    forearm = [1.0, 1.0, 5.0]
    vulva = [1.6, 1.35, 5.6]
    x = np.arange(len(metrics))
    w = 0.36
    fig, ax = plt.subplots(figsize=(8.2, 4.8))
    b1 = ax.bar(x - w / 2, forearm, w, label="Reference (forearm)",
                color=TEAL)
    b2 = ax.bar(x + w / 2, vulva, w, label="Vulva / introitus", color=PLUM)
    ax.set_xticks(x)
    ax.set_xticklabels(metrics)
    ax.set_ylabel("Relative value (forearm = 1.0; pH on absolute scale)")
    ax.set_title("Directional biophysical contrast: vulva vs reference skin",
                 fontsize=12, fontweight="bold", color=PLUM)
    ax.legend(frameon=False)
    for b in list(b1) + list(b2):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.05,
                f"{b.get_height():.2f}", ha="center", fontsize=9, color=INK)
    ax.set_ylim(0, 6.3)
    ax.spines[["top", "right"]].set_visible(False)
    ax.text(0.5, -0.22, "Schematic synthesis of [11,12,13] \u2014 illustrative, "
            "not pooled data.", transform=ax.transAxes, ha="center",
            fontsize=8, color=GREY)
    _save(fig, "fig3_barrier_bars.png")


def fig4_lactinv():
    groups = ["LACTIN-V\n(n\u2248152)", "Placebo\n(n\u224876)"]
    vals = [30, 45]
    cols = [TEAL, GREY]
    fig, ax = plt.subplots(figsize=(6.4, 4.8))
    bars = ax.bar(groups, vals, color=cols, width=0.55)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 1, f"{v}%",
                ha="center", fontweight="bold", fontsize=12)
    ax.set_ylabel("BV recurrence by week 12 (%)")
    ax.set_ylim(0, 55)
    ax.set_title("LACTIN-V phase 2b trial: BV recurrence\n"
                 "RR 0.66 (95% CI 0.44\u20130.87); P = 0.01 [6]",
                 fontsize=12, fontweight="bold", color=PLUM)
    ax.spines[["top", "right"]].set_visible(False)
    ax.annotate("", xy=(1, 45), xytext=(0, 30),
                arrowprops=dict(arrowstyle="<->", color=CORAL, lw=1.5))
    ax.text(0.5, 39, "15-point\nabsolute\nreduction", ha="center",
            fontsize=9, color=CORAL)
    _save(fig, "fig4_lactinv.png")


def fig5_funding():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.6))
    # Left: share of R&D to female-specific conditions
    sizes = [4, 96]
    ax1.pie(sizes, labels=["Female-specific\nconditions (~4%)",
                           "Other (~96%)"],
            colors=[PLUM, "#e9e2e8"], startangle=90,
            wedgeprops=dict(width=0.42, edgecolor="white"),
            textprops=dict(fontsize=10))
    ax1.set_title("Est. share of health R&D on\nfemale-specific conditions [31]",
                  fontsize=11, fontweight="bold", color=INK)
    # Right: opportunity bar
    ax2.barh(["Annual macro-\nopportunity"], [1000], color=TEAL, height=0.5)
    ax2.set_xlim(0, 1200)
    ax2.set_xlabel("US$ billions / year by ~2040")
    ax2.text(1000, 0, "  ~$1T", va="center", fontweight="bold", color=TEAL,
             fontsize=13)
    ax2.set_title("Closing the women's health gap:\nestimated upside [32]",
                  fontsize=11, fontweight="bold", color=INK)
    ax2.spines[["top", "right"]].set_visible(False)
    fig.suptitle("Structural context: small investment, large opportunity",
                 fontsize=12.5, fontweight="bold", color=PLUM, y=1.02)
    _save(fig, "fig5_funding.png")


def main():
    fig1_timeline()
    fig2_methods_radar()
    fig3_barrier_bars()
    fig4_lactinv()
    fig5_funding()
    print("All figures generated in", ASSETS)


if __name__ == "__main__":
    main()
