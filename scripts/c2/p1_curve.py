"""The P1 activation curve (scaffold C10b): song against P1 drive rate, beside Hoopfer et al. 2015's titration.

Hoopfer et al. 2015 photostimulated P1a at 1-50 Hz (Fig. 3A-D): little wing extension at 1-20 Hz, robust wing
extension from 30 Hz, rising to 50 Hz; P1 calcium rose linearly over 10-50 Hz (Fig. 3-S1). This script drives every
P1 neuron of the intact model (the wiring alone) at each of courtship.p1_titration_hz through the declared route,
with the p1_activation profile's citation, and reads the study's own readout (song_onset, scaffold C3) on each tap.

Definitions, fixed before the run (2026-10-26, with the split):
- Taps per rate: the frozen split's taps_per_cell; seeds start at SEED_START, apart from the experiment files'.
- Per rate: song yes rate with its exact (Clopper-Pearson) 95% interval, and mean song and P1 spike counts.
- Reported, not scored: the curve triggers no modification. The split's P1 items (CAL-P1-GRADED, CAL-P1-THRESHOLD)
  score the two ends from the calibration run; this curve shows where between them the model starts to sing.

    .venv/Scripts/python scripts/c2/p1_curve.py
"""
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from flytrap.connectome import build, populations  # noqa: E402
from flytrap.core import params, runner, split  # noqa: E402
from flytrap.core.config import RESULTS, ROOT  # noqa: E402
from flytrap.engine.backends import get_backend  # noqa: E402
from flytrap.engine.brain import make_brain  # noqa: E402
from flytrap.readouts import READOUTS  # noqa: E402
from flytrap.stimuli import cues, tap  # noqa: E402

OUT = RESULTS / "c2"
SEED_START = 3000      # after calibration (0), calibration_shuffled (1000) and h0_test (2000)
CI_LEVEL = 0.95
HOOPFER = "little wing extension at 1-20 Hz; robust from 30 Hz, rising to 50 Hz (Hoopfer et al. 2015, Fig. 3A-D)"


def _git(*args) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def measure(neurons, edges, rate: float, n: int, backend) -> dict:
    profile = cues.PROFILES.get("p1_activation")
    brain = make_brain(neurons, edges, engine="gpu", backend=backend)
    brain.drive_declared("p1", populations.indices("p1"), rate, profile.citation)
    readout = READOUTS.get("song_onset")
    rows = [readout.read(tap.tap_trial(brain, SEED_START + k)) for k in range(n)]
    yes = int(sum(r["yes"] for r in rows))
    ci = stats.binomtest(yes, n).proportion_ci(confidence_level=CI_LEVEL)
    song = np.array([r["song_dn_spikes"] for r in rows])
    p1 = np.array([r["p1_spikes"] for r in rows])
    return {"yes": yes, "n": n, "yes_rate": yes / n, "ci": [float(ci.low), float(ci.high)],
            "song_dn_spikes_mean": float(song.mean()), "song_dn_spikes_sd": float(song.std()),
            "p1_spikes_mean": float(p1.mean())}


def compute() -> dict:
    rules = runner.EXPERIMENTS / "split.yaml"
    runner.check_frozen(rules)
    n = split.load(rules)["settings"]["taps_per_cell"]
    neurons, edges = build.load()
    backend = get_backend()
    curve = {}
    for rate in params.get("courtship.p1_titration_hz"):
        t0 = time.perf_counter()
        curve[rate] = measure(neurons, edges, rate, n, backend)
        print(f"P1 {rate} Hz: {curve[rate]['yes']}/{n} yes, {time.perf_counter() - t0:.0f} s", flush=True)
    return {"curve": curve, "taps_per_rate": n, "seed_start": SEED_START,
            "w_syn_mV": params.get("malecns_calibration.w_syn_malecns"),
            "tap_window_ms": params.get("courtship.tap_window_ms"), "hoopfer": HOOPFER,
            "git": {"head": _git("rev-parse", "HEAD"), "clean": _git("status", "--porcelain") == ""}}


def report(result: dict) -> str:
    lines = ["# P1 activation curve (scaffold C10b)", "",
             f"Script `scripts/c2/p1_curve.py`. Every P1 neuron of the wiring alone driven at each rate (declared "
             f"route), {result['taps_per_rate']} taps of {result['tap_window_ms']} ms per rate, MaleCNS weight "
             f"{result['w_syn_mV']} mV, readout song_onset. Reported, not scored.", "",
             f"Fly reference: {result['hoopfer']}.", "",
             "| P1 drive (Hz) | Song yes | Yes rate (95% CI) | Song DN spikes, mean (SD) | P1 spikes, mean |",
             "|---|---|---|---|---|"]
    for rate, c in result["curve"].items():
        lines.append(f"| {rate} | {c['yes']}/{c['n']} | {c['yes_rate']:.3f} ({c['ci'][0]:.3f}-{c['ci'][1]:.3f}) | "
                     f"{c['song_dn_spikes_mean']:.1f} ({c['song_dn_spikes_sd']:.1f}) | {c['p1_spikes_mean']:.1f} |")
    lines += ["", f"Run at commit `{result['git']['head'][:7]}`"
              + ("" if result["git"]["clean"] else " with uncommitted changes") + "."]
    return "\n".join(lines) + "\n"


def main():
    result = compute()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "p1_curve.json").write_text(json.dumps(result, indent=1), encoding="utf-8")
    text = report(result)
    (OUT / "p1_curve.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
