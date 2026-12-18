"""Shiu's MN9 check at the MaleCNS weight (scaffold C6, DEC-007, DEC-011): reported, not tuned.

Shiu et al. 2024 [1] chose W_syn "such that activation of sugar GRNs at 100Hz resulted in roughly 80% of maximal
MN9 firing". This script runs that measurement on MaleCNS at the baseline weight (malecns_calibration.w_syn_malecns)
and at Shiu's FlyWire 0.275 mV (the weight_scale condition), and compares both with Shiu's own published MN9 curve.
Nothing here changes the weight: DEC-007 says the result is reported whatever it shows.

Definitions (ledger review 2026-10-25):
- Drive: one side's sugar GRNs, as in Shiu (Methods): `shiu_sugar` (the MaleCNS types of Shiu's 21 GRNs) and, as a
  sensitivity row, `sugar_grn` (the sweet types LB3b-c, Tastekin et al. 2026). Rates characterisation.mn9_rates_hz
  (Shiu's grid, Supplementary Table 1A); characterisation.n_trials trials of characterisation.trial_ms each.
- MN9: the one contralateral to the drive (the one Shiu reports), and the ipsilateral one; mean rate over trials.
- "Maximal MN9 firing": the highest mean MN9 rate over the rate grid. The fraction is MN9 at 100 Hz / that maximum,
  set beside characterisation.mn9_calibration_fraction and beside the same fraction from Shiu's Supplementary
  Table 1A (his model's MN9_r, contralateral to his left-side drive, and MN9_l).
- Ignition: a trial whose whole-network mean rate exceeds characterisation.ignition_mean_rate_hz (Huang et al.
  2019's criterion for seizure-like activity, borrowed from a different kind of model). Every trial's total spike
  count is saved, so any other threshold can be read off; the nerve-cord share of spikes is reported per trial, and
  the number of active neurons (mean rate > 0) against Shiu's.

Two designs are run (ISS-009). The design fixed first drove the left GRNs, as Shiu did, and read the right MN9. After
its first run, MN9_R turned out to be barely reconstructed in MaleCNS (statusLabel "RT Hard to trace", 556 input
synapses against MN9_L's 6,012), so it cannot report the pathway at any weight. The primary design is therefore the
mirror image, the same geometry as Shiu's: right GRNs, contralateral MN9_L. It was chosen after both results had
been seen; the pre-stated design is reported beside it.

    .venv/Scripts/python scripts/c2/mn9_check.py
"""
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from flytrap.conditions import CONDITIONS  # noqa: E402
from flytrap.connectome import build, populations  # noqa: E402
from flytrap.core import literature, params  # noqa: E402
from flytrap.core.config import RESULTS, ROOT  # noqa: E402
from flytrap.engine.backends import get_backend  # noqa: E402
from flytrap.engine.trials import Protocol, run_protocol  # noqa: E402

OUT = RESULTS / "c2"
DRIVES = ("shiu_sugar", "sugar_grn")
DESIGNS = {   # name: (side driven, contralateral MN9, ipsilateral MN9)
    "primary: right GRNs, contralateral MN9_L": ("R", "L", "R"),
    "pre-stated: left GRNs, contralateral MN9_R": ("L", "R", "L"),
}
COMPARISON_W_SYN = params.get("lif.w_syn")  # Shiu's FlyWire weight, DEC-007's comparison run
REFERENCE_RATE = params.get("characterisation.mn9_reference_rate_hz")   # Hz: Shiu's "sugar GRNs at 100Hz"
SHIU_SHEET = "Supplemental Table 1A Sugar Fir"
SHOWN_RATES = tuple(params.get("characterisation.taste_rates_hz"))   # the rows shown in the table


def _git(*args) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def fraction(curve: dict) -> dict:
    """MN9 at the reference rate over its highest rate on the grid."""
    peak_rate = max(curve, key=curve.get)
    return {"at_reference_hz": curve[REFERENCE_RATE], "max_hz": curve[peak_rate], "max_at_rate": peak_rate,
            "fraction": curve[REFERENCE_RATE] / curve[peak_rate] if curve[peak_rate] > 0 else None}


def shiu_reference(rates: list) -> dict:
    """Shiu's model (FlyWire, W_syn 0.275 mV, left-side drive): MN9 curves and spread from Supplementary Table 1A."""
    table = pd.read_excel(literature.path("shiu2024_supplementary_tables"), sheet_name=SHIU_SHEET)
    names = table["Neuron Name"].astype(str)
    columns = {r: f"sugarR_{r}Hz" for r in rates}
    curve = {side: {r: float(table.loc[names == f"MN9_{side}", c].iloc[0]) for r, c in columns.items()}
             for side in ("r", "l")}
    return {"mn9": {"contra": curve["r"], "ipsi": curve["l"]},
            "fraction": {"contra": fraction(curve["r"]), "ipsi": fraction(curve["l"])},
            "active_neurons": {r: int((table[c] > 0).sum()) for r, c in columns.items()},
            "total_spikes_per_s": {r: float(table[c].sum()) for r, c in columns.items()}}


def readout_status(neurons: pd.DataFrame, edges: pd.DataFrame) -> dict:
    """Input synapses of each MN9: the reason for the primary design."""
    out = {}
    for side in ("L", "R"):
        idx = populations.indices("mn9", side)[0]
        out[f"MN9_{side}"] = {"input_synapses": int(edges.loc[edges["post_idx"] == idx, "weight"].sum()),
                              "input_partners": int((edges["post_idx"] == idx).sum())}
    return out


def measure(neurons, edges, drive: str, design: tuple, backend) -> dict:
    side, contra, ipsi = design
    rates = params.get("characterisation.mn9_rates_hz")
    protocol = Protocol(name=drive, population=drive, side=side, rates_hz=rates)
    result = run_protocol(neurons, edges, protocol, engine="gpu", backend=backend)
    counts, seconds = result["counts"], float(result["trial_ms"]) / 1000
    mn9 = {"contra": populations.indices("mn9", contra)[0], "ipsi": populations.indices("mn9", ipsi)[0]}
    vnc = neurons["superclass"].fillna("").str.startswith("vnc_").to_numpy()
    totals = counts.sum(axis=2, dtype=np.int64)                                 # (rate, trial)
    threshold = params.get("characterisation.ignition_mean_rate_hz") * len(neurons) * seconds
    out = {"n_driven": int(len(result["stim_idx"])), "rates_hz": rates, "per_rate": {}}
    for i, r in enumerate(rates):
        curve = {k: counts[i, :, idx] / seconds for k, idx in mn9.items()}
        out["per_rate"][r] = {
            "mn9_contra_hz": float(curve["contra"].mean()), "mn9_contra_sd": float(curve["contra"].std()),
            "mn9_ipsi_hz": float(curve["ipsi"].mean()), "mn9_ipsi_sd": float(curve["ipsi"].std()),
            "total_spikes": totals[i].tolist(), "ignited": int((totals[i] > threshold).sum()),
            "vnc_share": (counts[i][:, vnc].sum(axis=1) / np.maximum(totals[i], 1)).round(4).tolist(),
            "active_neurons": int((counts[i].mean(axis=0) > 0).sum()),
        }
    out["fraction"] = {k: fraction({r: v[f"mn9_{k}_hz"] for r, v in out["per_rate"].items()})
                       for k in ("contra", "ipsi")}
    return out


def compute() -> dict:
    neurons, edges = build.load()
    backend = get_backend()
    scaled = CONDITIONS.get("weight_scale").apply(neurons, edges, COMPARISON_W_SYN)
    weights = {f"{params.get('malecns_calibration.w_syn_malecns')} mV (baseline)": (neurons, edges),
               f"{COMPARISON_W_SYN} mV (weight_scale)": (scaled.neurons, scaled.edges)}
    designs = {}
    for design, sides in DESIGNS.items():
        runs = []
        for weight, (n, e) in weights.items():
            for drive in DRIVES:
                t0 = time.perf_counter()
                runs.append({"weight": weight, "drive": drive, **measure(n, e, drive, sides, backend)})
                print(f"{design} | {weight} | {drive}: {time.perf_counter() - t0:.0f} s", flush=True)
        designs[design] = runs
    rates = params.get("characterisation.mn9_rates_hz")
    return {"designs": designs, "shiu": shiu_reference(rates), "readout_status": readout_status(neurons, edges),
            "n_neurons": len(neurons), "target_fraction": params.get("characterisation.mn9_calibration_fraction"),
            "ignition_threshold_spikes": params.get("characterisation.ignition_mean_rate_hz") * len(neurons)
            * params.get("characterisation.trial_ms") / 1000,
            "git": {"head": _git("rev-parse", "HEAD"), "clean": _git("status", "--porcelain") == ""}}


def _fmt(x) -> str:
    return "n/a" if x is None else f"{x:.2f}"


def _design_section(name: str, runs: list, shiu: dict, threshold: float) -> list:
    lines = [f"## {name}", "",
             "| Run | Driven | Contra fraction | Contra MN9 at 100 Hz | Contra max (at Hz) | Ipsi fraction |",
             "|---|---|---|---|---|---|",
             f"| Shiu 2024, FlyWire, 0.275 mV | 21 | {_fmt(shiu['fraction']['contra']['fraction'])} | "
             f"{shiu['fraction']['contra']['at_reference_hz']:.1f} | {shiu['fraction']['contra']['max_hz']:.1f} "
             f"({shiu['fraction']['contra']['max_at_rate']}) | {_fmt(shiu['fraction']['ipsi']['fraction'])} |"]
    for run in runs:
        c, i = run["fraction"]["contra"], run["fraction"]["ipsi"]
        lines.append(f"| {run['weight']}, {run['drive']} | {run['n_driven']} | {_fmt(c['fraction'])} | "
                     f"{c['at_reference_hz']:.1f} | {c['max_hz']:.1f} ({c['max_at_rate']}) | {_fmt(i['fraction'])} |")
    lines += ["", "Contralateral MN9 rate (Hz) by sugar rate:", "",
              "| Sugar Hz | Shiu | " + " | ".join(f"{r['weight']}, {r['drive']}" for r in runs) + " |",
              "|---|---|" + "---|" * len(runs)]
    for hz in runs[0]["rates_hz"]:
        lines.append(f"| {hz} | {shiu['mn9']['contra'][hz]:.1f} | " +
                     " | ".join(f"{r['per_rate'][hz]['mn9_contra_hz']:.1f}" for r in runs) + " |")
    lines += ["", f"Ignition (more than {threshold:,.0f} spikes per trial) and spread:", "",
              "| Run | Sugar Hz | Ignited / 30 | Spikes per trial: min / median / max | Nerve-cord share, median | "
              "Active neurons (Shiu) |", "|---|---|---|---|---|---|"]
    for run in runs:
        for hz in SHOWN_RATES:
            p, t = run["per_rate"][hz], np.array(run["per_rate"][hz]["total_spikes"])
            lines.append(f"| {run['weight']}, {run['drive']} | {hz} | {p['ignited']} | {t.min():,} / "
                         f"{int(np.median(t)):,} / {t.max():,} | {np.median(p['vnc_share']):.2f} | "
                         f"{p['active_neurons']:,} ({shiu['active_neurons'][hz]}) |")
    return lines + [""]


def report(result: dict) -> str:
    status = result["readout_status"]
    lines = ["# Shiu's MN9 check on MaleCNS (scaffold C6, DEC-007, DEC-011): reported, not tuned", "",
             "Script `scripts/c2/mn9_check.py` (definitions in its docstring). One side's sugar GRNs, Shiu's rate grid "
             "(10-200 Hz), 30 trials of 1 s on the batched engine. Shiu's reference is his FlyWire model "
             "(Supplementary Table 1A; left-side drive, contralateral MN9_r). Shiu's stated target fraction: "
             f"{result['target_fraction']}. Ignition: whole-network mean above 1 Hz (Huang et al. 2019, borrowed).", "",
             "**Why two designs (ISS-009).** The design fixed first drove the left GRNs and read MN9_R. MN9_R is barely "
             f"reconstructed in MaleCNS (\"RT Hard to trace\"; {status['MN9_R']['input_synapses']:,} input synapses "
             f"against MN9_L's {status['MN9_L']['input_synapses']:,}), found after that design's first run. The "
             "primary design mirrors it: right GRNs, contralateral MN9_L, Shiu's geometry. It was chosen after both "
             "results had been seen. Neither design changes the weight (DEC-007).", ""]
    for name, runs in result["designs"].items():
        lines += _design_section(name, runs, result["shiu"], result["ignition_threshold_spikes"])
    lines += ["Every trial's total spike count and nerve-cord share are in `mn9_check.json`, so any other ignition "
              "threshold can be read off without a rerun.", "",
              f"Run at commit `{result['git']['head'][:7]}`" + ("" if result["git"]["clean"]
                                                                 else " with uncommitted changes") + "."]
    return "\n".join(lines) + "\n"


def main():
    result = compute()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "mn9_check.json").write_text(json.dumps(result, indent=1, default=str), encoding="utf-8")
    text = report(result)
    (OUT / "mn9_check.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
