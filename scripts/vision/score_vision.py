"""Score the vision items (experiments/ladder/vision_items.yaml, pinned; DEC-027, DEC-046) on runs of the vision files.

    .venv/Scripts/python scripts/vision/score_vision.py calibration      # CAL items per gain, and the fitted gain
    .venv/Scripts/python scripts/vision/score_vision.py test             # TEST items at the fitted gain

Rules (vision_items.yaml, as DEC-046 applies them; fixed before any vision run):
- CAL-VIS-LC10A: right LC10a spikes per tap, no cue, dot_right@g above empty, one-sided Mann-Whitney at alpha.
- CAL-VIS-INDIFFERENT: yes rate, no cue, dot_right@g not greater than empty (one-sided Fisher at alpha); reported
  with the rate difference.
- The gain (C15c): the largest vision.gain_points value where both pass in the fitted dopamine state; if
  CAL-VIS-INDIFFERENT fails wherever CAL-VIS-LC10A passes, the smallest where CAL-VIS-LC10A passes. Printed; the
  ledger value vision.gain_hz is set by review, not here.
- TEST-VIS-GAIN: right LC10a, (p1a_activation dot - empty) minus (no cue dot - empty), sweep point 0, at the fitted
  gain; passes if the bootstrap interval's lower bound exceeds 0 (analysis.decision.dot_state_interaction).
- TEST-VIS-INIT: virgin female, z(yes | dot) - z(yes | empty) at each sweep point, with its interval, read by
  analysis.decision.verdict against analysis.smallest_change_z ("unchanged" = little).
Scored in the dopamine-state files; the wiring-alone twins are reported the same way, descriptively (DEC-046).
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import fisher_exact, mannwhitneyu

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from flytrap.analysis import decision            # noqa: E402
from flytrap.core import params                  # noqa: E402
from flytrap.core import split as split_rules    # noqa: E402

FILES = {"calibration": {"dopamine state (scored)": "calibration_vision_da", "wiring alone": "calibration_vision"},
         "test": {"dopamine state (scored)": "test_vision_da", "wiring alone": "test_vision"}}
LC10A = "lc10a_right_spikes"


def settings() -> dict:
    return split_rules.load(ROOT / "experiments" / "ladder" / "split.yaml")["settings"]


def cell(rows, profile, scene, point=0):
    return rows[(rows["profile"] == profile) & (rows["scene"] == scene) & (rows["sweep_point"] == point)]


def calibration_items(rows, gain, alpha) -> dict:
    dot, empty = cell(rows, "no_cue", f"dot_right@{gain:g}"), cell(rows, "no_cue", "empty")
    p_lc = mannwhitneyu(dot[LC10A], empty[LC10A], alternative="greater").pvalue
    yd, ye = dot["yes"].dropna(), empty["yes"].dropna()
    table = [[int(yd.sum()), int(yd.size - yd.sum())], [int(ye.sum()), int(ye.size - ye.sum())]]
    p_in = fisher_exact(table, alternative="greater").pvalue
    return {"gain": gain, "lc10a_dot": float(dot[LC10A].mean()), "lc10a_empty": float(empty[LC10A].mean()),
            "CAL-VIS-LC10A_p": float(p_lc), "CAL-VIS-LC10A": bool(p_lc < alpha),
            "yes_dot": float(yd.mean()), "yes_empty": float(ye.mean()), "decided": [int(yd.size), int(ye.size)],
            "CAL-VIS-INDIFFERENT_p": float(p_in), "CAL-VIS-INDIFFERENT": bool(p_in >= alpha)}


def fit(results: list[dict]) -> tuple[float | None, str]:
    both = [r["gain"] for r in results if r["CAL-VIS-LC10A"] and r["CAL-VIS-INDIFFERENT"]]
    if both:
        return max(both), "largest gain where both calibration items pass"
    lc = [r["gain"] for r in results if r["CAL-VIS-LC10A"]]
    if lc:
        return min(lc), "CAL-VIS-INDIFFERENT fails wherever CAL-VIS-LC10A passes: smallest gain where CAL-VIS-LC10A passes"
    return None, "CAL-VIS-LC10A passes at no gain: no gain can be fitted (DEC-046: report it)"


def z_change(dot, empty, s) -> tuple[float, list[float]]:
    """z(yes | dot) - z(yes | empty), rates corrected as in analysis.decision, with a 1 - 2 alpha bootstrap interval
    over the taps of each cell (NaN taps, already singing, leave the sample)."""
    d, e = (np.asarray(x, dtype=float) for x in (dot, empty))
    d, e = d[~np.isnan(d)], e[~np.isnan(e)]

    def stat(a, b):
        return float(decision.z_rate(a.sum(), a.size) - decision.z_rate(b.sum(), b.size))

    rng = np.random.default_rng(s["bootstrap_seed"])
    boot = [stat(rng.choice(d, d.size), rng.choice(e, e.size)) for _ in range(s["bootstrap_resamples"])]
    return stat(d, e), [float(np.quantile(boot, s["alpha"])), float(np.quantile(boot, 1 - s["alpha"]))]


def test_items(rows, gain, s) -> dict:
    g = f"dot_right@{gain:g}"
    gain_item = decision.dot_state_interaction(
        s, cell(rows, "p1a_activation", g)[LC10A], cell(rows, "p1a_activation", "empty")[LC10A],
        cell(rows, "no_cue", g)[LC10A], cell(rows, "no_cue", "empty")[LC10A])
    song = decision.dot_state_interaction(
        s, cell(rows, "p1a_activation", g)["yes"], cell(rows, "p1a_activation", "empty")["yes"],
        cell(rows, "no_cue", g)["yes"], cell(rows, "no_cue", "empty")["yes"], scale="probit")
    init = {}
    margin = params.get("analysis.smallest_change_z")
    for point in sorted(rows.loc[rows["profile"] == "virgin_female", "sweep_point"].unique()):
        d, e = cell(rows, "virgin_female", g, point)["yes"], cell(rows, "virgin_female", "empty", point)["yes"]
        change, ci = z_change(d, e, s)
        init[int(point)] = {"change_z": change, "ci": ci, "reading": decision.verdict(change, ci, margin),
                            "yes_dot": float(d.mean()), "yes_empty": float(e.mean())}
    return {"gain": gain, "TEST-VIS-GAIN": gain_item["greater"], "lc10a_interaction": gain_item,
            "song_interaction_z": song, "TEST-VIS-INIT": init}


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("stage", choices=["calibration", "test"])
    parser.add_argument("--root", default=str(ROOT / "runs" / "c2" / "ladder"))
    parser.add_argument("--gain", type=float, help="the fitted gain (test stage; default vision.gain_hz)")
    parser.add_argument("--out", default=str(ROOT / "results" / "vision"))
    args = parser.parse_args()
    s, out = settings(), {}
    for state, name in FILES[args.stage].items():
        path = Path(args.root) / name / "results.parquet"
        if not path.exists():
            print(f"{state}: {path} missing, skipped")
            continue
        rows = pd.read_parquet(path)
        if args.stage == "calibration":
            results = [calibration_items(rows, g, s["alpha"]) for g in params.get("vision.gain_points")]
            gain, why = fit(results)
            out[state] = {"items": results, "fitted_gain": gain, "rule": why}
            print(f"\n{state}: fitted gain {gain} ({why})")
            print(pd.DataFrame(results).to_string(index=False))
        else:
            gain = args.gain if args.gain is not None else params.get("vision.gain_hz")
            out[state] = test_items(rows, gain, s)
            print(f"\n{state}:", json.dumps(out[state], indent=1, default=float))
    Path(args.out).mkdir(parents=True, exist_ok=True)
    (Path(args.out) / f"{args.stage}.json").write_text(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()
