"""The courtship circuit's four stages drawn on the whole male CNS, for the Circuit page's cell groups and Home Fig. 3.
Descriptive, from data only, no server needed.

Every placed cell body (MaleCNS v1.0 somaLocation) is drawn faintly; each stage's groups are drawn on top in their
colours. Sensory neurons have no cell body in the CNS, so they are drawn at their presynaptic (T-bar) output sites,
streamed from the raw T-bar table (flytrap.app.layout.stage_points). Front view: left-right across, the brain above
the nerve cord.

    .venv/Scripts/python scripts/app/make_stage_images.py
    # -> app/public/circuit/stage-{1..4}-{journal,instrument}.png, app/public/home/stages-{journal,instrument}.png
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import figstyle as fs  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

from flytrap.app.layout import stage_points  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "app" / "public"


def draw(ax, pts: dict, groups: list[str], style: str) -> None:
    s = fs.STYLES[style]
    cells = pts["cells"]
    ax.set_facecolor(s["bg"]); ax.set_aspect("equal"); ax.axis("off")
    size, alpha = fs.DOT["cells"]
    ax.scatter(cells[:, 0], -cells[:, 2], s=size, c=s["cells"], linewidths=0, alpha=alpha, rasterized=True)
    for g in sorted(groups, key=fs.DRAW_FIRST.index):
        p = pts["groups"][g]
        kind = "small" if len(p) < fs.SMALL else "sensory" if g in fs.SENSORY else "group"
        size, alpha = fs.DOT[kind]
        ax.scatter(p[:, 0], -p[:, 2], s=size, c=s["groups"][g], linewidths=0, alpha=alpha, rasterized=True)
    pad = 0.02
    ax.set_xlim(cells[:, 0].min() - pad, cells[:, 0].max() + pad)
    ax.set_ylim(-cells[:, 2].max() - pad, -cells[:, 2].min() + pad)


def main() -> None:
    pts = stage_points(fs.MAX_SITES, fs.SEED)
    for style in fs.STYLES:
        for n, (_, _, groups) in enumerate(fs.STAGES, start=1):
            fs.apply(style)
            fig = plt.figure(figsize=(2.6, 3.6), dpi=fs.DPI)
            draw(fig.add_axes((0, 0, 1, 1)), pts, groups, style)
            fs.save(fig, OUT / "circuit" / f"stage-{n}-{style}.png", style)
        fig = fs.new_figure(style, 2.6)
        axes = fig.subplots(1, 4, gridspec_kw={"wspace": 0.04, "left": 0.01, "right": 0.99, "bottom": 0.01, "top": 0.88})
        for ax, (label, plain, groups) in zip(axes, fs.STAGES):
            draw(ax, pts, groups, style)
            ax.set_title(f"{label}\n{plain}", fontsize=8, color=fs.STYLES[style]["muted"])
        fs.save(fig, OUT / "home" / f"stages-{style}.png", style)
    print("stage images written to", OUT / "circuit", "and", OUT / "home")


if __name__ == "__main__":
    main()
