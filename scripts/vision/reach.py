"""The reach test, DEC-027's gate (DEC-046; descriptive): read runs of experiments/ladder/reach_vision.yaml and write
results/vision/reach.md. Each scene against the empty scene, one-sided Mann-Whitney (greater) at the split's alpha,
on the cells the scene should drive: the right dot on right LC10a, the left dot on left LC10a, the loom on right LC4,
right LPLC2 and the giant fibre. Song and P1 are shown too. The gate passes if the right dot raises right LC10a at
either gain.

    .venv/Scripts/python scripts/vision/reach.py [--root runs/c2/ladder]
"""
import argparse
import sys
from pathlib import Path

import pandas as pd
from scipy.stats import mannwhitneyu

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from flytrap.core import split as split_rules   # noqa: E402

READS = {"dot_right": ["lc10a_right_spikes"], "dot_left": ["lc10a_left_spikes"],
         "loom": ["lc4_right_spikes", "lplc2_right_spikes", "giant_fibre_spikes"]}
SHOWN = ["lc10a_left_spikes", "lc10a_right_spikes", "lc4_right_spikes", "lplc2_right_spikes", "giant_fibre_spikes",
         "p1_spikes", "song_dn_spikes", "yes", "already_singing"]


def table(df: pd.DataFrame) -> str:
    """A markdown table without tabulate."""
    head = "| " + " | ".join([df.index.name or ""] + list(df.columns)) + " |"
    rule = "|" + "---|" * (len(df.columns) + 1)
    body = ["| " + " | ".join([str(i)] + [f"{v:g}" for v in r]) + " |" for i, r in zip(df.index, df.to_numpy())]
    return "\n".join([head, rule] + body)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--root", default=str(ROOT / "runs" / "c2" / "ladder"))
    parser.add_argument("--out", default=str(ROOT / "results" / "vision" / "reach.md"))
    args = parser.parse_args()
    alpha = split_rules.load(ROOT / "experiments" / "ladder" / "split.yaml")["settings"]["alpha"]
    rows = pd.read_parquet(Path(args.root) / "reach_vision" / "results.parquet")
    empty = rows[rows["scene"] == "empty"]
    lines = ["# Reach test (DEC-027 gate; DEC-046)", "",
             f"Runs: `{args.root}/reach_vision` (F1 wiring alone, ambient, no cue, {empty['seed'].nunique()} taps per "
             f"scene). One-sided Mann-Whitney, each scene above the empty scene, alpha {alpha}. Descriptive.", "",
             "## Means per tap", "", table(rows.groupby("scene")[SHOWN].mean().round(3)), "",
             "## Tests", "", "| Scene | Cell | Scene mean | Empty mean | p | Above empty |", "|---|---|---|---|---|---|"]
    gate = False
    for label in sorted(set(rows["scene"]) - {"empty"}):
        cell = rows[rows["scene"] == label]
        for col in READS[label.split("@")[0]]:
            p = mannwhitneyu(cell[col], empty[col], alternative="greater").pvalue
            above = p < alpha
            gate |= above and col == "lc10a_right_spikes"
            lines.append(f"| {label} | {col} | {cell[col].mean():.3f} | {empty[col].mean():.3f} | {p:.2g} | "
                         f"{'yes' if above else 'no'} |")
    lines += ["", f"**Gate:** {'passes' if gate else 'fails'}: the right dot "
              f"{'raises' if gate else 'does not raise'} right LC10a above the empty scene at "
              f"{'one gain at least' if gate else 'either gain'}."]
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
