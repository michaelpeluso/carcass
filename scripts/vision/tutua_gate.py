"""The DEC-048 gate (scaffold C17, STIM-TONIC-01; descriptive, post-test-set DEC-032): read runs of
experiments/ladder/gate_tutua_da.yaml and gate_tutua.yaml and write results/vision/tutua_gate/. With the TuTuA cells
driven at their measured resting rates (background ambient_tutua), TuTuA_2 must fire inside the paper's interquartile
range at rest (no cue) and fall under P1a activation (one-sided Mann-Whitney, less, at the split's alpha), in the
dopamine state at sweep point 1. TuTuA_1 (expected to rise, Schretter et al. 2025 Fig. 5c) and LC10a are shown.

    .venv/Scripts/python scripts/vision/tutua_gate.py [--root runs/c2/ladder]
"""
import argparse
import json
import sys
from pathlib import Path

import pandas as pd
from scipy.stats import mannwhitneyu

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from flytrap.core import params                  # noqa: E402
from flytrap.connectome import populations      # noqa: E402
from flytrap.core import split as split_rules    # noqa: E402

FILES = {"dopamine state (scored)": "gate_tutua_da", "wiring alone": "gate_tutua"}
SCORED = "dopamine state (scored)"
CELLS = {"TuTuA_2": ["tutua_2_left_spikes", "tutua_2_right_spikes"],
         "TuTuA_1": ["tutua_1_left_spikes", "tutua_1_right_spikes"],
         "LC10a": ["lc10a_left_spikes", "lc10a_right_spikes"]}


def per_cell_hz(rows: pd.DataFrame, cell: str) -> pd.Series:
    """Window spikes of a TuTuA type per cell, as Hz over the tap window (one value per tap)."""
    window_s = params.get("courtship.tap_window_ms") / 1000
    n_cells = len(populations.indices(cell.lower()))   # both sides together
    return rows[CELLS[cell]].sum(axis=1) / n_cells / window_s


def gate(rows: pd.DataFrame, alpha: float) -> dict:
    out = {}
    for point in sorted(rows["sweep_point"].unique()):
        rest = rows[(rows["profile"] == "no_cue") & (rows["sweep_point"] == point)]
        p1a = rows[(rows["profile"] == "p1a_activation") & (rows["sweep_point"] == point)]
        cell = {}
        for name, direction in (("TuTuA_2", "less"), ("TuTuA_1", "greater")):
            a, b = per_cell_hz(p1a, name), per_cell_hz(rest, name)
            cell[name] = {"rest_hz": float(b.mean()), "p1a_hz": float(a.mean()),
                          f"p_{direction}": float(mannwhitneyu(a, b, alternative=direction).pvalue)}
        lc = CELLS["LC10a"]
        cell["LC10a_spikes"] = {"rest": float(rest[lc].sum(axis=1).mean()), "p1a": float(p1a[lc].sum(axis=1).mean())}
        cell["p1_spikes"] = {"rest": float(rest["p1_spikes"].mean()), "p1a": float(p1a["p1_spikes"].mean())}
        lo, hi = params.get("tonic.tutua_rest_iqr_hz")["TuTuA_2"]
        cell["rest_in_iqr"] = bool(lo <= cell["TuTuA_2"]["rest_hz"] <= hi)
        cell["falls_under_p1a"] = bool(cell["TuTuA_2"]["p_less"] < alpha)
        out[int(point)] = cell
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--root", default=str(ROOT / "runs" / "c2" / "ladder"))
    parser.add_argument("--out", default=str(ROOT / "results" / "vision" / "tutua_gate"))
    args = parser.parse_args()
    alpha = split_rules.load(ROOT / "experiments" / "ladder" / "split.yaml")["settings"]["alpha"]
    result = {}
    for state, name in FILES.items():
        path = Path(args.root) / name / "results.parquet"
        if not path.exists():
            print(f"{state}: {path} missing, skipped")
            continue
        result[state] = gate(pd.read_parquet(path), alpha)
    scored = result.get(SCORED, {}).get(1)
    iqr = params.get("tonic.tutua_rest_iqr_hz")["TuTuA_2"]
    result["gate"] = "PASS" if scored and scored["rest_in_iqr"] and scored["falls_under_p1a"] else "FAIL"
    lines = [f"# DEC-048 gate: resting TuTuA firing (C17)\n", f"Gate (dopamine state, point 1): **{result['gate']}** "
             f"(TuTuA_2 at rest within {iqr[0]}-{iqr[1]} Hz and lower under p1a_activation at "
             f"alpha {alpha}).\n"]
    for state in FILES:
        for point, c in result.get(state, {}).items():
            lines.append(f"- {state}, point {point}: TuTuA_2 {c['TuTuA_2']['rest_hz']:.2f} -> {c['TuTuA_2']['p1a_hz']:.2f}"
                         f" Hz (p {c['TuTuA_2']['p_less']:.3g}); TuTuA_1 {c['TuTuA_1']['rest_hz']:.2f} -> "
                         f"{c['TuTuA_1']['p1a_hz']:.2f} Hz (p {c['TuTuA_1']['p_greater']:.3g}); LC10a spikes "
                         f"{c['LC10a_spikes']['rest']:.1f} -> {c['LC10a_spikes']['p1a']:.1f}; P1 spikes "
                         f"{c['p1_spikes']['rest']:.1f} -> {c['p1_spikes']['p1a']:.1f}")
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "tutua_gate.json").write_text(json.dumps(result, indent=1))
    (out / "tutua_gate.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
