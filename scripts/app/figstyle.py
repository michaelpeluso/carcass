"""The Home style shared by the app's drawn figures (make_stage_images.py, make_home_figures.py): each page style's
background, text and line colours (app/src/theme.css) and group colours (app/src/theme.ts; tests/app/test_figures.py
keeps them equal), serif type, one set of line weights, no panel. Every figure is 6.4 in wide at 200 dpi and saved
without a tight box, so each PNG is 1280 px wide and the type comes out the same size in every figure on the page.

Display constants only; no model number lives here.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import to_hex, to_rgb  # noqa: E402
from matplotlib.figure import Figure  # noqa: E402

STYLES = {
    "journal": {"bg": "#f1f0ec", "ink": "#1d1f23", "muted": "#5f646b", "line": "#d9d7d1", "accent": "#24518f",
                "cells": "#b4b8bd", "edge": "#8a8f97",
                "groups": {"f_cells_fore": "#2a78d6", "m_cells_fore": "#eb6834", "gr32a_grn": "#eda100",
                           "or67d_orn": "#1baf7a", "vab3": "#6250d6", "mal": "#e34948", "p1": "#1d1f23",
                           "song_dn": "#008300"}},
    "instrument": {"bg": "#1e2227", "ink": "#e3e6ea", "muted": "#98a1ab", "line": "#3a414a", "accent": "#78a6d4",
                   "cells": "#4a525d", "edge": "#6b737d",
                   "groups": {"f_cells_fore": "#3987e5", "m_cells_fore": "#d95926", "gr32a_grn": "#c98500",
                              "or67d_orn": "#199e70", "vab3": "#9085e9", "mal": "#e66767", "p1": "#e3e6ea",
                              "song_dn": "#0ca30c"}},
}

# The circuit's four stages, in the Circuit diagram's wording (app/src/components/FlowChart.tsx STAGES).
STAGES = [("1 · Sense", "Sensory neurons", ["f_cells_fore", "m_cells_fore", "gr32a_grn", "or67d_orn"]),
          ("2 · Weigh", "Go and brake relays", ["vab3", "mal"]),
          ("3 · Decide", "Decision centre", ["p1"]),
          ("4 · Act", "Song command", ["song_dn"])]
SENSORY = set(STAGES[0][2])
# Drawing order: the male-scent cells' sites overlap the female-scent cells' in the foreleg neuromere, so the
# female-scent cells (the study's main cue) are drawn after them.
DRAW_FIRST = ["m_cells_fore", "f_cells_fore", "gr32a_grn", "or67d_orn", "vab3", "mal", "p1", "song_dn"]

WIDTH_IN, DPI = 6.4, 200          # every Home figure: 1280 px wide
LW, LW_AX = 1.4, 0.8              # data lines, axes and ticks

# Connectome drawings (display only): at most MAX_SITES output sites per sensory group, drawn from SEED; point size
# and opacity of every cell body, of a group with fewer than SMALL points, of sensory sites and of other groups.
MAX_SITES, SEED, SMALL = 6000, 0, 40
DOT = {"cells": (0.12, 0.25), "small": (12, 1.0), "sensory": (0.7, 0.8), "group": (2.5, 0.8)}


def mix(colour: str, toward: str, share: float) -> str:
    """``colour`` moved ``share`` of the way toward ``toward`` (e.g. a lighter step of the accent on the page)."""
    a, b = to_rgb(colour), to_rgb(toward)
    return to_hex(tuple(x + (y - x) * share for x, y in zip(a, b)))


def apply(style: str) -> None:
    s = STYLES[style]
    plt.rcParams.update({
        "font.family": "serif", "font.serif": ["IBM Plex Serif", "Georgia", "DejaVu Serif"], "font.size": 9,
        "axes.titlesize": 9.5, "text.color": s["ink"], "figure.facecolor": s["bg"], "axes.facecolor": s["bg"],
        "savefig.facecolor": s["bg"], "axes.edgecolor": s["muted"], "axes.linewidth": LW_AX,
        "axes.labelcolor": s["ink"], "axes.titlecolor": s["ink"], "xtick.color": s["muted"], "ytick.color": s["muted"],
        "xtick.labelsize": 8, "ytick.labelsize": 8, "xtick.major.width": LW_AX, "ytick.major.width": LW_AX,
        "axes.spines.top": False, "axes.spines.right": False, "grid.color": s["line"], "grid.linewidth": 0.6,
        "grid.linestyle": (0, (3, 3)), "axes.axisbelow": True, "legend.frameon": False, "legend.fontsize": 8,
        "legend.labelcolor": s["ink"], "lines.linewidth": LW,
    })


def new_figure(style: str, height_in: float, **kw) -> Figure:
    apply(style)
    return plt.figure(figsize=(WIDTH_IN, height_in), dpi=DPI, **kw)


def save(fig: Figure, path: Path, style: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=DPI, facecolor=STYLES[style]["bg"])
    plt.close(fig)
