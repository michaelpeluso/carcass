"""Score the split's phenotype items against a results table (DEC-002's agreement rule; DEC-012's rules).

An item (core.split) compares two cells of the results, ``a`` and ``b``, in a stated direction on a stated measure,
at each listed sweep point. The tests copy the source studies' own choices for each kind of measure:
- yes rate (a per-tap binary outcome): one-sided Fisher's exact test on yes counts, as Zhang et al. 2018 and von
  Philipsborn et al. 2011 use for proportions; a bootstrap confidence interval of the rate difference, as Zhang et
  al. 2018 report for courtship probabilities;
- spike counts: one-sided Mann-Whitney U, as von Philipsborn et al. 2011 use for song amount.
An item passes when the test is significant at the split's alpha at every listed sweep point. The ratio a / b is
reported where the source gives one (DEC-005). Shuffled-wiring cells pool every shuffle seed's rows.
"""
import numpy as np
import pandas as pd
from scipy import stats

WIRING = "wiring"
COLUMN = {"yes_rate": "yes", "song_dn_spikes": "song_dn_spikes", "p1_spikes": "p1_spikes"}
ALTERNATIVE = {"greater": "greater", "less": "less"}
CI_LEVEL = 0.95


class Undecided(ValueError):
    """A cell has rows but no tap with a yes/no: every tap was made while the model already sang (C3b)."""


def select(rows: pd.DataFrame, cell: dict, sweep_point) -> pd.DataFrame:
    """Rows of one cell. A condition named without a value (e.g. shuffled_wiring) matches every value of it."""
    condition = rows["condition"].astype(str)
    match = (condition == cell["condition"]) | condition.str.startswith(cell["condition"] + "=")
    point = cell.get("sweep_point", sweep_point)
    match &= rows["profile"] == cell["profile"]
    match &= rows["sweep_point"].isna() if point is None else rows["sweep_point"] == point
    match &= rows["model"] == cell.get("model", WIRING) if "model" in rows else True
    return rows[match]


def _bootstrap_ci(a: np.ndarray, b: np.ndarray, resamples: int, seed: int) -> list[float]:
    rng = np.random.default_rng(seed)
    diffs = [rng.choice(a, a.size).mean() - rng.choice(b, b.size).mean() for _ in range(resamples)]
    tail = (1 - CI_LEVEL) / 2
    return [float(np.quantile(diffs, tail)), float(np.quantile(diffs, 1 - tail))]


def compare(a: np.ndarray, b: np.ndarray, direction: str, measure: str, settings: dict) -> dict:
    """One comparison of cell a against cell b."""
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    if a.size == 0 or b.size == 0:
        raise ValueError("a cell has no rows; was it run?")
    if measure == "yes_rate":               # taps made while the model already sang carry no yes/no (C3b)
        a, b = a[~np.isnan(a)], b[~np.isnan(b)]
        if a.size == 0 or b.size == 0:
            raise Undecided("a cell has no tap with a yes/no (every tap was already singing)")
    alternative = ALTERNATIVE[direction]
    if measure == "yes_rate":
        ka, kb = int(a.sum()), int(b.sum())
        p = float(stats.fisher_exact([[ka, a.size - ka], [kb, b.size - kb]], alternative=alternative)[1])
    elif (a == a[0]).all() and (b == a[0]).all():
        p = 1.0                                   # identical constant samples: no evidence either way
    else:
        p = float(stats.mannwhitneyu(a, b, alternative=alternative).pvalue)
    mean_a, mean_b = float(a.mean()), float(b.mean())
    return {"n_a": int(a.size), "n_b": int(b.size), "a": mean_a, "b": mean_b, "difference": mean_a - mean_b,
            "ratio": mean_a / mean_b if mean_b else None, "p": p, "passes": p < settings["alpha"],
            "ci": _bootstrap_ci(a, b, settings["bootstrap_resamples"], settings["bootstrap_seed"])}


def score_item(rows: pd.DataFrame, item: dict, settings: dict, sweep_points=None, model: str = WIRING) -> dict:
    """Score one item at its sweep points (or a subset, e.g. the ceiling rule's) for one model (the rows' ``model``
    column, e.g. the wiring alone or wiring + C5); a cell that names its own model keeps it."""
    points = item["sweep_points"] if sweep_points is None else [p for p in item["sweep_points"] if p in sweep_points]
    column = COLUMN[item["measure"]]
    a, b = ({"model": model, **item[side]} for side in ("a", "b"))
    per_point = {p: compare(select(rows, a, p)[column], select(rows, b, p)[column],
                            item["direction"], item["measure"], settings) for p in points}
    return {"id": item["id"], "model": model, "phenotype": item["phenotype"], "source": item["source"],
            "direction": item["direction"], "measure": item["measure"], "points": per_point,
            "scored": bool(points), "passes": bool(points) and all(r["passes"] for r in per_point.values())}


def ceiling_points(calibration_scores: list[dict], settings: dict) -> list:
    """Sweep points where the ceiling item passed: the only points the H0 test is scored at (DEC-012)."""
    item = next(s for s in calibration_scores if s["id"] == settings["ceiling_item"])
    return [p for p, r in item.get("points", {}).items() if r["passes"]]


def saturated(rows: pd.DataFrame, cell: dict, sweep_points, settings: dict) -> dict:
    """Yes rate of a cell per sweep point and whether it reaches the split's saturation rate (C3a's trigger). A cell
    with no rows raises, as in compare: an empty mean (NaN) would read as "not saturated" and skip the fallback. A
    cell whose taps were all already singing (C3b) has no yes rate (None) and is not saturated: C3a's threshold
    rescores only taps with a yes/no, so it has nothing to act on."""
    rates = {}
    for p in sweep_points:
        yes = select(rows, cell, p)["yes"]
        if yes.empty:
            raise ValueError(f"{cell} at sweep point {p} has no rows; was it run?")
        rates[p] = None if yes.isna().all() else float(yes.mean())
    return {"rates": rates, "saturated": all(r is not None and r >= settings["saturation_yes_rate"]
                                             for r in rates.values())}


def apply_threshold(rows: pd.DataFrame, k: int) -> pd.DataFrame:
    """Rows re-scored with a song-spike threshold k (C3a's fallback): yes = song spikes >= k."""
    out = rows.copy()
    counted = out["yes"].notna()           # taps already singing (C3b) stay without a yes/no
    out.loc[counted, "yes"] = (out.loc[counted, "song_dn_spikes"] >= k).astype(float)
    return out
