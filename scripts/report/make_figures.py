"""Figures for the final report and slides (2026-11-29). Reads the same saved cells and summaries the app's Mind page
reads (flytrap.app.mind.mind_payload over flytrap.app.saved.saved_rates), so every bar matches the verified numbers in
results/app/accuracy_check.md. Writes PDF (report) and PNG (slides) to results/report/figures/.
Run: .venv/Scripts/python scripts/report/make_figures.py"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

from flytrap.app import mind, saved
from flytrap.core import params
from flytrap.core.config import RESULTS

OUT = RESULTS / "report" / "figures"
BLUE, ORANGE = "#2a78d6", "#eb6834"            # validated categorical slots 1-2 (dataviz default palette)
INK, INK2, GRID, SURF = "#0b0b0b", "#52514e", "#e4e3df", "#ffffff"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": INK2, "axes.labelcolor": INK,
    "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "axes.grid.axis": "y", "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
    "legend.frameon": False, "figure.dpi": 100, "savefig.bbox": "tight", "savefig.facecolor": SURF,
})

PROFILE = {"virgin_female": "Virgin\nfemale", "or67d_female": "Or67d\nfemale", "mated_female": "Mated\nfemale",
           "male": "Male", "no_cue": "No cue"}


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / f"{name}.pdf")
    fig.savefig(OUT / f"{name}.png", dpi=300)
    plt.close(fig)


def cell(cells, **kw):
    hits = [c for c in cells if all(c[k] == v for k, v in kw.items())]
    assert len(hits) == 1, (kw, len(hits))
    return hits[0]


def bars(ax, groups, series, get, colors, labels):
    """Grouped bars with 95% Wilson intervals; rates in percent; a 2 px gap between neighbours."""
    n = len(series)
    width = 0.8 / n
    for j, s in enumerate(series):
        xs, ys, lo, hi = [], [], [], []
        for i, g in enumerate(groups):
            c = get(g, s)
            xs.append(i + (j - (n - 1) / 2) * width)
            ys.append(100 * c["yes"])
            lo.append(100 * (c["yes"] - c["ci_low"]))
            hi.append(100 * (c["ci_high"] - c["yes"]))
        ax.bar(xs, ys, width * 0.92, color=colors[j], label=labels[j], zorder=2)
        ax.errorbar(xs, ys, yerr=[lo, hi], fmt="none", ecolor=INK2, elinewidth=0.8, capsize=2, zorder=3)
        for x, y, h in zip(xs, ys, hi):
            ax.text(x, y + h + 1.2, f"{y:.0f}" if y >= 10 else f"{y:.1f}", ha="center",
                    va="bottom", fontsize=6.5, color=INK)
    ax.set_xticks(range(len(groups)))
    ax.set_ylabel("Song (yes) per tap, %")
    ax.set_ylim(0, 100)


def fig_h0(page):
    cells = page["h0"]["cells"]
    groups = ["virgin_female", "or67d_female", "mated_female", "male", "no_cue"]
    fig, ax = plt.subplots(figsize=(3.5, 2.4))
    bars(ax, groups, ["wiring", "dopamine"],
         lambda g, s: cell(cells, profile=g, state=s, condition="baseline"),
         [BLUE, ORANGE], ["Wiring alone", "+ dopamine mechanism"])
    ax.set_xticklabels([PROFILE[g] for g in groups], fontsize=7.5)
    ax.set_ylim(0, 70)
    ax.legend(loc="upper right", fontsize=7.5)
    save(fig, "fig_h0")


def fig_h4(page):
    h4 = page["h4"]
    pts = h4["sweep"]["point_1"]                     # [gain, k, n, rate, lo, hi]
    g = [p[0] for p in pts]
    r = [100 * p[3] for p in pts]
    lo = [100 * p[4] for p in pts]
    hi = [100 * p[5] for p in pts]
    fly = h4["fly"]
    fig, ax = plt.subplots(figsize=(3.5, 2.4))
    ax.fill_between(g, lo, hi, color=BLUE, alpha=0.18, linewidth=0, zorder=1)
    ax.plot(g, r, color=BLUE, linewidth=2, marker="o", markersize=4.5, zorder=3, label="Model, virgin female")
    for y, text, x, ha in [(100 * fly["target"], f"Fly, wild type ({100 * fly['target']:.1f}%)", 1.0, "right"),
                           (100 * fly["no_dopamine"], f"Fly, no dopamine ({100 * fly['no_dopamine']:.1f}%)", 0.0, "left")]:
        ax.axhline(y, color=INK2, linewidth=0.9, linestyle=(0, (4, 3)), zorder=2)
        ax.text(x, y + 1.2, text, ha=ha, va="bottom", fontsize=7, color=INK2)
    gain = params.get("dopamine.fitted_gain")
    ax.axvline(gain, color=ORANGE, linewidth=1.2, zorder=2)
    ax.text(gain + 0.02, 62, f"fitted gain {gain}", color=INK, fontsize=7, va="top")
    ax.set_xlabel("mAL → P1 inhibition (fraction of the wiring's weight)")
    ax.set_ylabel("Song (yes) per tap, %")
    ax.set_xlim(-0.03, 1.03)
    ax.set_ylim(0, 65)
    ax.annotate("wiring alone", (g[-1], r[-1]), (0.88, 18), fontsize=7, color=INK, ha="center", arrowprops=dict(arrowstyle="-", color=INK2, linewidth=0.7))
    save(fig, "fig_h4")


def fig_h2(page):
    cells = [c for c in page["h2"]["cells"] if c["file"] == "h2_lesions_m2_da_cva_f1" and c["point"] == 1]
    groups = ["baseline", "lesion:p1", "lesion:mal"]
    fig, ax = plt.subplots(figsize=(3.5, 2.4))
    bars(ax, groups, ["virgin_female", "male"],
         lambda g, s: cell(cells, condition=g, profile=s),
         [BLUE, ORANGE], ["Virgin female", "Male"])
    ax.set_xticklabels(["Intact", "P1 silenced", "mAL silenced"])
    ax.legend(loc="upper left", fontsize=7.5)
    save(fig, "fig_h2")


def fig_pipeline():
    """The modelled pathway: cues on sensory neurons -> relays -> P1 -> song neurons -> yes/no."""
    fig, ax = plt.subplots(figsize=(7.0, 2.3))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 32)
    ax.axis("off")
    ax.grid(False)

    def box(x, y, w, h, title, sub, edge=INK2, fill="#f4f3f0"):
        x += 1
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4,rounding_size=1.2",
                                    linewidth=1, edgecolor=edge, facecolor=fill))
        ax.text(x + w / 2, y + h - 2.2, title, ha="center", va="top", fontsize=8.5, weight="bold", color=INK)
        ax.text(x + w / 2, y + h - 6.2 - 3.6 * title.count(chr(10)), sub, ha="center", va="top", fontsize=7, color=INK2, linespacing=1.3)

    def arrow(x0, y0, x1, y1, color=INK2, style="-|>"):
        ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle=style, mutation_scale=9, linewidth=1.1,
                                     color=color, shrinkA=0, shrinkB=0))

    box(0, 8, 15, 18, "Her cues", "virgin, mated,\nmale, Or67d-\nfemale, none;\n15 mixtures")
    box(20, 8, 17, 18, "Sensory\nneurons", "F-cells, M-cells\n(foreleg), Gr32a,\nOr67d")
    box(42, 17, 15, 9, "Go relay", "vAB3 (excites)")
    box(42, 4, 15, 9, "Brake relay", "mAL (GABA)")
    box(62, 8, 13, 18, "P1 / pC1", "courtship\nhub", edge=ORANGE)
    box(80, 8, 13, 18, "Song\nneurons", "pIP10, pMP2\n→ yes / no")
    arrow(16.6, 17, 20.4, 17)
    arrow(38.6, 20, 42.4, 21.5)
    arrow(38.6, 14, 42.4, 8.5)
    arrow(58.6, 21.5, 62.4, 19)
    arrow(58.6, 10, 62.4, 10, style="-[")
    arrow(76.6, 17, 80.4, 17)
    ax.text(59.5, 1.2, "dopamine lowers P1's sensitivity to mAL (Zhang 2018)", ha="center", fontsize=7,
            color=ORANGE, style="italic")
    ax.text(50, 31.5, "All 166,700 MaleCNS neurons simulated (LIF, Shiu 2024); only sensory neurons are driven; "
            "song neurons are read", ha="center", va="top", fontsize=7.5, color=INK2)
    save(fig, "fig_pipeline")


def main():
    page = mind.mind_payload(saved.saved_rates())
    fig_h0(page)
    fig_h4(page)
    fig_h2(page)
    fig_pipeline()
    print("wrote", sorted(p.name for p in OUT.iterdir()))


if __name__ == "__main__":
    main()
