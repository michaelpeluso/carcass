"""ISS-004: the batched (GPU) engine against the Brian2 reference on the study's own drives, at the MaleCNS weight.

results/engine/gpu_validation.md compared the engines on Shiu et al. 2024's taste drives. This repeats the comparison
on the courtship drives, each a 500 ms tap (courtship.tap_window_ms), characterisation.n_trials taps per engine:
- the virgin-female profile, F cells at their measured rate (Toda et al. 2012);
- the male profile at the high end of its sweeps (an addition to ISS-004's list: the profile that drove song in the
  Phase 1 smoke run);
- P1 activation (scaffold C10) at both ends of courtship.p1_activation_sweep_hz, through the declared-drive route.

The gate is the amended one approved for gpu_validation.md (2026-09-27): per drive, the split-half correlation of
per-neuron mean rates, GPU against Brian2, must fall within Brian2's own split-half range (5th to 95th percentile over
random splits), and the fraction of ignited trials must not differ (Fisher's exact p > 0.05). Ignition here is
Huang et al. 2019's whole-network mean above characterisation.ignition_mean_rate_hz, scaled to the tap window. The
study's own readout is compared too: song yes-rates (scaffold C3) by Fisher's exact test, and song and P1 spike counts
by Mann-Whitney U.

    .venv/Scripts/python scripts/engine/courtship_validation.py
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
from flytrap.core import params  # noqa: E402
from flytrap.core.config import RESULTS, ROOT  # noqa: E402
from flytrap.engine.backends import get_backend  # noqa: E402
from flytrap.engine.brain import make_brain  # noqa: E402
from flytrap.readouts import READOUTS  # noqa: E402
from flytrap.stimuli import cues, tap  # noqa: E402

OUT = RESULTS / "engine"
N_SPLITS = 50                   # random split-halves per drive, as in gpu_validation.md's amended gate
PERCENTILES = (5, 95)           # Brian2's own split-half range (gpu_validation.md)
ALPHA = 0.05                    # gpu_validation.md: ignition fractions must not differ at p > 0.05
SEED_STRIDE = 1000              # Brian2 and GPU trials use disjoint seeds (gpu_validation.md's protocol note)
P1_CITATION = "C10; von Philipsborn et al. 2011; Hoopfer et al. 2015 (P1 activation positive control)"


def drives() -> dict:
    """name -> function that adds the drive to a fresh brain."""
    p1_low, p1_high = params.get("courtship.p1_activation_sweep_hz")

    def profile(name, point):
        prof = cues.PROFILES.get(name)
        rates = {pop: cues.rate_for(pop, point) for pop in prof.populations}
        return lambda brain: tap.drive_profile(brain, prof, rates)

    def p1(rate):
        return lambda brain: brain.drive_declared("p1", populations.indices("p1"), rate, P1_CITATION)

    return {"virgin_female (F cells, measured rate)": profile("virgin_female", None),
            "male (high end of sweeps)": profile("male", 1),
            f"P1 activation {p1_low} Hz": p1(p1_low), f"P1 activation {p1_high} Hz": p1(p1_high)}


def run_engine(engine: str, neurons, edges, add_drive, seed0: int, backend) -> np.ndarray:
    brain = make_brain(neurons, edges, engine=engine, backend=backend)
    add_drive(brain)
    n = params.get("characterisation.n_trials")
    return np.stack([tap.tap_trial(brain, seed0 + k) for k in range(n)])          # (trial, neuron)


def split_half_r(a: np.ndarray, b: np.ndarray | None, rng) -> np.ndarray:
    """Correlations of per-neuron mean counts between random half-sets: within a (b None) or a-half against b-half."""
    n, out = len(a), []
    for _ in range(N_SPLITS):
        order = rng.permutation(n)
        first, second = order[: n // 2], order[n // 2:]
        x = a[first].mean(0)
        y = a[second].mean(0) if b is None else b[rng.permutation(len(b))[: n // 2]].mean(0)
        keep = (x > 0) | (y > 0)
        out.append(np.corrcoef(x[keep], y[keep])[0, 1])
    return np.array(out)


def compare(ref: np.ndarray, gpu: np.ndarray, n_neurons: int) -> dict:
    rng = np.random.default_rng(0)
    within, across = split_half_r(ref, None, rng), split_half_r(gpu, ref, rng)
    lo, hi = np.percentile(within, PERCENTILES)
    window_s = params.get("courtship.tap_window_ms") / 1000
    threshold = params.get("characterisation.ignition_mean_rate_hz") * n_neurons * window_s
    ign = [int((x.sum(1) > threshold).sum()) for x in (ref, gpu)]
    n = len(ref)
    p_ign = stats.fisher_exact([[ign[0], n - ign[0]], [ign[1], n - ign[1]]])[1]
    readout = READOUTS.get("song_onset")
    rows = {name: [readout.read(t) for t in x] for name, x in (("brian2", ref), ("gpu", gpu))}
    yes = [int(sum(r["yes"] for r in rows[k])) for k in ("brian2", "gpu")]
    p_yes = stats.fisher_exact([[yes[0], n - yes[0]], [yes[1], n - yes[1]]])[1]

    def mwu(key):
        a, b = [np.array([r[key] for r in rows[k]]) for k in ("brian2", "gpu")]
        p = 1.0 if (a == b[0]).all() and (b == b[0]).all() else float(stats.mannwhitneyu(a, b).pvalue)
        return {"brian2_mean": float(a.mean()), "gpu_mean": float(b.mean()), "p": p}

    r_ok = bool(np.median(across) >= lo)
    return {"within_brian2_r": {"median": float(np.median(within)), "p5": float(lo), "p95": float(hi)},
            "gpu_vs_brian2_r": {"median": float(np.median(across)), "p5": float(np.percentile(across, PERCENTILES[0])),
                                "p95": float(np.percentile(across, PERCENTILES[1]))},
            "ignited": {"brian2": ign[0], "gpu": ign[1], "fisher_p": float(p_ign)},
            "yes": {"brian2": yes[0], "gpu": yes[1], "fisher_p": float(p_yes)},
            "song_dn_spikes": mwu("song_dn_spikes"), "p1_spikes": mwu("p1_spikes"),
            "n_active": int(((ref.sum(0) > 0) | (gpu.sum(0) > 0)).sum()),
            "pass": r_ok and p_ign > ALPHA}


def _git(*args) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def compute() -> dict:
    neurons, edges = build.load()
    backend = get_backend()
    out = {}
    for i, (name, add) in enumerate(drives().items()):
        t0 = time.perf_counter()
        ref = run_engine("brian2", neurons, edges, add, i * SEED_STRIDE, None)
        gpu = run_engine("gpu", neurons, edges, add, i * SEED_STRIDE + SEED_STRIDE // 2, backend)
        out[name] = compare(ref, gpu, len(neurons))
        print(f"{name}: {time.perf_counter() - t0:.0f} s, pass={out[name]['pass']}", flush=True)
    return {"drives": out, "n_trials": params.get("characterisation.n_trials"),
            "w_syn_mV": params.get("malecns_calibration.w_syn_malecns"),
            "tap_window_ms": params.get("courtship.tap_window_ms"),
            "git": {"head": _git("rev-parse", "HEAD"), "clean": _git("status", "--porcelain") == ""}}


def report(result: dict) -> str:
    lines = ["# Engine validation on the courtship drives (ISS-004)", "",
             f"Script `scripts/engine/courtship_validation.py`. Brian2 reference against the batched engine on the GPU, "
             f"{result['n_trials']} taps of {result['tap_window_ms']} ms per drive and engine, MaleCNS weight "
             f"{result['w_syn_mV']} mV. Gate (amended, `gpu_validation.md`): GPU-vs-Brian2 split-half r within "
             "Brian2's own 5th-95th percentile range, and ignited-trial fractions not different (Fisher p > 0.05).", "",
             "| Drive | Brian2 vs Brian2 r (5th-95th) | GPU vs Brian2 r | Ignited B2 / GPU (p) | Yes B2 / GPU (p) | "
             "Song DN spikes B2 / GPU (p) | P1 spikes B2 / GPU (p) | Gate |", "|---|---|---|---|---|---|---|---|"]
    for name, d in result["drives"].items():
        w, a = d["within_brian2_r"], d["gpu_vs_brian2_r"]
        s, p = d["song_dn_spikes"], d["p1_spikes"]
        lines.append(f"| {name} | {w['median']:.3f} ({w['p5']:.3f}-{w['p95']:.3f}) | {a['median']:.3f} | "
                     f"{d['ignited']['brian2']} / {d['ignited']['gpu']} ({d['ignited']['fisher_p']:.2f}) | "
                     f"{d['yes']['brian2']} / {d['yes']['gpu']} ({d['yes']['fisher_p']:.2f}) | "
                     f"{s['brian2_mean']:.1f} / {s['gpu_mean']:.1f} ({s['p']:.2f}) | "
                     f"{p['brian2_mean']:.1f} / {p['gpu_mean']:.1f} ({p['p']:.2f}) | "
                     f"{'pass' if d['pass'] else 'FAIL'} |")
    lines += ["", f"Run at commit `{result['git']['head'][:7]}`"
              + ("" if result["git"]["clean"] else " with uncommitted changes") + "."]
    return "\n".join(lines) + "\n"


def main():
    result = compute()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "courtship_validation.json").write_text(json.dumps(result, indent=1), encoding="utf-8")
    text = report(result)
    (OUT / "courtship_validation.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
