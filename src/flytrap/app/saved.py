"""Saved yes rates the app shows (DEC-047, scaffold C7): one row per file x condition x profile x sweep point (x scene),
with n (taps counted; taps already singing are listed apart, C3b), k (those that said yes), the yes rate, a 95% Wilson interval, mean P1 and song spikes, and which seeds said yes, so a swipe can replay a
real saved tap."""
import math
from pathlib import Path

import pandas as pd

from flytrap.core import params
from flytrap.core.config import RESULTS

LADDER_F1 = RESULTS / "c2" / "ladder_f1"
VISION = RESULTS / "vision"
Z95 = 1.959964                                 # two-sided 95% normal quantile


def dopamine_mark() -> str:
    """The fitted dopamine state's modification label in a results table's model column (DEC-042)."""
    return f"edge_gain:mal->p1={params.get('dopamine.fitted_gain')}"


def wilson(k: int, n: int, z: float = Z95) -> tuple[float, float]:
    """Wilson score interval for k yes out of n taps."""
    if n <= 0:
        raise ValueError(f"a rate needs at least one tap; got n={n}")
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, centre - half), min(1.0, centre + half)


def _rows(file: str, table: pd.DataFrame) -> list[dict]:
    has_scene = "scene" in table
    keys = ["model", "condition", "profile", "sweep_point"] + (["scene"] if has_scene else [])
    out = []
    for key, cell in table.groupby(keys, sort=False):
        model, condition, profile, point = key[:4]
        scene = str(key[4]).split("@")[0] if has_scene else None
        counted = cell["yes"].notna().to_numpy()       # song_initiation leaves taps already singing as NaN (C3b)
        yes = cell["yes"].to_numpy() == 1.0
        n, k = int(counted.sum()), int(yes.sum())
        lo, hi = wilson(k, n) if n else (None, None)
        out.append({"file": file, "state": "dopamine" if dopamine_mark() in model else "wiring", "model": model,
                    "condition": condition, "profile": profile, "point": int(point), "scene": scene,
                    "n": n, "k": k, "yes": k / n if n else None, "ci_low": lo, "ci_high": hi,
                    "p1_mean": float(cell["p1_spikes"].mean()), "song_mean": float(cell["song_dn_spikes"].mean()),
                    "yes_seeds": cell["seed"][yes].astype(int).tolist(),
                    "no_seeds": cell["seed"][counted & ~yes].astype(int).tolist(),
                    "singing_seeds": cell["seed"][~counted].astype(int).tolist()})
    return out


def saved_rates(root: Path = LADDER_F1, vision: Path = VISION) -> list[dict]:
    """Every saved cell of the F1 ladder files and the held-out vision files."""
    rows = []
    folders = sorted(p for p in root.iterdir() if (p / "results.parquet").exists())
    folders += sorted(p for p in vision.glob("test_vision*") if (p / "results.parquet").exists())
    for folder in folders:
        rows += _rows(folder.name, pd.read_parquet(folder / "results.parquet"))
    return rows
