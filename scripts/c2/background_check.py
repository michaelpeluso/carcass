"""The ambient background on M0a (wiring + resting receptor neurons): how fast the network settles, whether it sings
with no partner, and whether driven sensory neurons fire at their requested rates (ISS-016, ISS-017, DEC-024).

Characterisation of the no-partner state only: no cue profile's song is read, so no calibration outcome is seen.
Definitions, fixed before the run (2026-11-05):
- Batched engine on the local backend, one batch of TRIALS trials per case, seed SEED; every ORN with a measured
  resting rate driven at it (stimuli.ambient, backgrounds ``ambient`` and ``ambient_da1_high``), nothing else.
- Settling: from rest, spikes in BIN_MS bins over SETTLE_MS; per bin the network mean rate, the share of trials at
  the ignition criterion (characterisation.ignition_mean_rate_hz), song-neuron and P1 spikes, and the uniglomerular
  PNs' mean rate (Turner et al. 2008 measured PN spontaneous firing at 4.6 +/- 4.2 Hz, Fig. 3F).
- Driven rates: each driven neuron's spikes over SETTLE_MS, pooled over trials, against the 0.05%-99.95% Poisson
  band of its requested rate (about 2 of 2,083 neurons expected outside by chance).
- Central input onto driven neurons (diagnostic, not a study condition): the same background with every synapse
  onto the driven ORNs removed; and the male profile at the top of its sweeps (rates only) with every synapse onto
  the ORNs and Gr32a neurons removed, both after courtship.pre_tap_ms and over courtship.tap_window_ms.

- ``--model m2`` (DEC-032 review): the same checks on the frozen rung M2's tables (C11 gap junctions + C5, via
  scripts/c2/rung.py), written to background_check_m2_<eLN set>.{json,md}; the default, m0a, keeps the original
  files. Also reported: the mean rate of the ORNs no background drives (uncovered glomeruli).

    .venv/Scripts/python scripts/c2/background_check.py [--model m0a|m2]
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from scipy.stats import poisson

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from flytrap.connectome import build, populations  # noqa: E402
from flytrap.core import params  # noqa: E402
from flytrap.core.config import RESULTS, ROOT  # noqa: E402
from flytrap.engine.backends import get_backend  # noqa: E402
from flytrap.engine.batched import BatchedEngine  # noqa: E402
from flytrap.stimuli import ambient, cues, tap  # noqa: E402

import rung  # noqa: E402  (scripts/c2/rung.py)

OUT = RESULTS / "c2"
SEED = 5000            # apart from the experiment files (0, 1000, 2000), p1_curve (3000) and loop_check (4000)
TRIALS = 32
BIN_MS, SETTLE_MS = 100.0, 2000.0
BAND = 0.0005          # each tail of the Poisson band
PN_PATTERN = r"^([A-Z0-9a-z]+)_[a-z]+PN$"   # uniglomerular PNs (<glomerulus>_<lineage>PN, scaffold C11a)


def _git(*args) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()


class _Brain:
    """The core.brain.Brain calls stimuli.tap makes, over one batched engine (all TRIALS trials at once)."""

    def __init__(self, engine):
        self.engine = engine

    def drive_sensory(self, key, idx, rate_hz):
        self.engine.stimulate_neurons(key, idx, rate_hz)

    def new_trial(self, seed):
        self.engine.new_trial(seed)

    def set_rate(self, key, rate_hz):
        self.engine.set_rate(key, rate_hz)

    def run(self, ms):
        self.engine.run(ms)

    def spike_counts(self):
        return self.engine.spike_counts()


def settle(neurons, edges, backend, background: str, upn: np.ndarray, gap=None) -> dict:
    drives = ambient.background(background, neurons)
    eng = BatchedEngine(neurons, edges, backend=backend, batch=TRIALS, gap=gap)
    for d in drives:
        eng.stimulate_neurons(d.key, np.asarray(d.idx), d.rate_hz)
    eng.new_trial(SEED)
    prev, bins = eng.spike_counts().copy(), []
    for _ in range(round(SETTLE_MS / BIN_MS)):
        eng.run(BIN_MS)
        now = eng.spike_counts()
        bins.append(now - prev)
        prev = now.copy()
    bins = np.stack(bins)                                       # (bin, trial, neuron)
    hz = lambda idx: bins[:, :, idx].sum(2).mean(1) / len(idx) / (BIN_MS / 1000)   # noqa: E731
    network = bins.sum(2) / len(neurons) / (BIN_MS / 1000)
    song, p1 = populations.indices("song_dn"), populations.indices("p1")
    total = bins.sum(0)
    driven = np.concatenate([np.asarray(d.idx) for d in drives]) if drives else np.array([], dtype=np.int64)
    undriven = np.setdiff1d(populations.indices("orn"), driven)
    off_band = []
    for d in drives:
        idx = np.asarray(d.idx)
        lam = d.rate_hz * SETTLE_MS / 1000 * TRIALS
        c = total[:, idx].sum(0)
        below, above = int((c < poisson.ppf(BAND, lam)).sum()), int((c > poisson.ppf(1 - BAND, lam)).sum())
        if below or above:
            off_band.append({"key": d.key, "n": len(idx), "requested_hz": d.rate_hz, "below": below, "above": above,
                             "measured_hz": float(c.mean() / TRIALS / (SETTLE_MS / 1000))})
    return {"n_driven": int(sum(len(d.idx) for d in drives)), "network_hz": network.mean(1).tolist(),
            "ignited": (network >= params.get("characterisation.ignition_mean_rate_hz")).mean(1).tolist(),
            "song_spikes": bins[:, :, song].sum(2).mean(1).tolist(),
            "song_any": (bins[:, :, song].sum(2) > 0).mean(1).tolist(),
            "p1_spikes": bins[:, :, p1].sum(2).mean(1).tolist(), "upn_hz": hz(upn).tolist(),
            "n_undriven_orn": len(undriven), "undriven_orn_hz": hz(undriven).tolist() if len(undriven) else None,
            "off_band": off_band, "below": sum(o["below"] for o in off_band),
            "above": sum(o["above"] for o in off_band)}


def tap_rates(neurons, edges, backend, profile: str, point, upn: np.ndarray, watch: str | None, gap=None) -> dict:
    """One tap (pre-tap period, then the window) of TRIALS trials; window rates of the network, the driven ORNs, the
    uniglomerular PNs and ``watch``; song only for the no-cue profile."""
    drives = ambient.background("ambient", neurons)
    orn = np.concatenate([np.asarray(d.idx) for d in drives])
    brain = _Brain(BatchedEngine(neurons, edges, backend=backend, batch=TRIALS, gap=gap))
    p = cues.PROFILES.get(profile)
    plan = tap.drive_profile(brain, p, {pop: cues.rate_for(pop, point) for pop in p.populations}, drives)
    window, _ = tap.tap(brain, SEED, plan, params.get("courtship.pre_tap_ms"))
    s = params.get("courtship.tap_window_ms") / 1000
    hz = lambda idx: float(window[:, idx].sum(1).mean() / len(idx) / s)   # noqa: E731
    out = {"network_hz": float(window.sum(1).mean() / len(neurons) / s), "orn_hz": hz(orn), "upn_hz": hz(upn)}
    if watch is None:
        out["song_spikes_per_100ms"] = float(window[:, populations.indices("song_dn")].sum(1).mean() / s / 10)
    else:
        out[f"{watch}_hz"] = hz(populations.indices(watch))
    return out


def olfactory_upns(neurons) -> np.ndarray:
    """C11a's olfactory uniglomerular PNs: the type names one glomerulus that has ORNs (VM6 = ORN_VM6l/m/v)."""
    types = neurons["type"].fillna("").astype(str)
    glomeruli = {t.removeprefix("ORN_") for t in types[types.str.startswith("ORN_")]} | {"VM6"}
    named = types.str.extract(PN_PATTERN, expand=False)
    return neurons.loc[named.isin(glomeruli), "idx"].to_numpy()


def compute(model: str = "m0a") -> dict:
    neurons, edges, gap, mod_logs = rung.tables(model, *build.load())
    backend = get_backend()
    upn = olfactory_upns(neurons)
    orn = np.concatenate([np.asarray(d.idx) for d in ambient.background("ambient", neurons)])
    gr32a = populations.indices("gr32a_grn")
    sign = neurons["sign"].to_numpy() * neurons["fast"].to_numpy()
    onto = edges[edges["post_idx"].isin(orn)]
    s = sign[onto["pre_idx"].to_numpy()]
    no_input = edges[~edges["post_idx"].isin(orn)]
    no_input_gr = edges[~edges["post_idx"].isin(np.concatenate([orn, gr32a]))]
    result = {
        "settle": {b: settle(neurons, edges, backend, b, upn, gap) for b in ("ambient", "ambient_da1_high")},
        "input": {"excitatory_synapses": int(onto["weight"][s > 0].sum()),
                  "inhibitory_synapses": int(onto["weight"][s < 0].sum()), "n_orn": len(orn)},
        "no_cue": {"as_modelled": tap_rates(neurons, edges, backend, "no_cue", None, upn, None, gap),
                   "no_input_onto_orns": tap_rates(neurons, no_input, backend, "no_cue", None, upn, None, gap)},
        "male_high": {"as_modelled": tap_rates(neurons, edges, backend, "male", 1, upn, "gr32a_grn", gap),
                      "no_input_onto_orns_gr32a": tap_rates(neurons, no_input_gr, backend, "male", 1, upn,
                                                            "gr32a_grn", gap)},
        "model": model, "modifications": mod_logs, "eln_set": params.get("gap_junctions.eln_set"),
        "n_upn": len(upn), "uncovered": ambient.uncovered(neurons), "trials": TRIALS, "seed": SEED,
        "bin_ms": BIN_MS, "settle_ms": SETTLE_MS, "pre_tap_ms": params.get("courtship.pre_tap_ms"),
        "tap_window_ms": params.get("courtship.tap_window_ms"),
        "ignition_hz": params.get("characterisation.ignition_mean_rate_hz"), "backend": backend.name,
        "git": {"head": _git("rev-parse", "HEAD"), "clean": _git("status", "--porcelain") == ""}}
    return result


def _mods(logs: list) -> str:
    out = []
    for log in logs:
        if "k" in log:
            k = ", ".join(f"{c} {v:.6f}" for c, v in log["k"].items())
            out.append(f"gap pairs {log['pairs']}, k {k}, {log['synapses_removed']:,} chemical synapses removed")
        elif "made_excitatory" in log:
            out.append(f"{log['n_neurons']} neurons made excitatory")
    return "; ".join(out)


def report(r: dict) -> str:
    fmt = lambda xs, d=2: " ".join(f"{x:.{d}f}" for x in xs)   # noqa: E731
    m2 = r.get("model", "m0a") == "m2"
    tables = (f"Rung M2's tables (C11 gap junctions, eLN set {r['eln_set']}, then C5; {_mods(r['modifications'])}) "
              if m2 else "Wiring alone ")
    lines = [f"# The ambient background on {'M2' if m2 else 'M0a'}", "",
             f"Script `scripts/c2/background_check.py`. {tables}plus every ORN with a measured resting rate "
             f"(stimuli.ambient; {r['settle']['ambient']['n_driven']} ORNs; {len(r['uncovered'])} glomeruli "
             f"undriven), {r['backend']}, {r['trials']} trials (seed {r['seed']}). No cue profile's song is read.", "",
             f"## Settling from rest ({r['bin_ms']:g} ms bins over {r['settle_ms']:g} ms)", ""]
    for name, s in r["settle"].items():
        lines += [f"**{name}**", "",
                  f"- network Hz: {fmt(s['network_hz'], 3)}",
                  f"- share of trials at the ignition criterion ({r['ignition_hz']:g} Hz): {fmt(s['ignited'])}",
                  f"- song-neuron spikes per bin: {fmt(s['song_spikes'])}",
                  f"- share of trials with song in the bin: {fmt(s['song_any'])}",
                  f"- P1 spikes per bin: {fmt(s['p1_spikes'])}",
                  f"- olfactory uniglomerular PNs ({r['n_upn']}), mean Hz: {fmt(s['upn_hz'], 1)} (measured spontaneous "
                  f"4.6 +/- 4.2 Hz, Turner et al. 2008 Fig. 3F)",
                  *([f"- ORNs no background drives ({s['n_undriven_orn']}), mean Hz: {fmt(s['undriven_orn_hz'], 1)}"]
                    if s.get("undriven_orn_hz") else []),
                  f"- driven ORNs outside their Poisson band: {s['below']} below, {s['above']} above, of "
                  f"{s['n_driven']}", ""]
    i = r["input"]
    lines += ["## Central input onto driven sensory neurons (ISS-016; diagnostic)", "",
              f"Synapses onto the {i['n_orn']} driven ORNs: {i['excitatory_synapses']:,} excitatory, "
              f"{i['inhibitory_synapses']:,} inhibitory. Window rates after {r['pre_tap_ms']:g} ms pre-tap, over "
              f"{r['tap_window_ms']:g} ms:", "",
              "| Case | network Hz | driven ORNs Hz | uniglomerular PNs Hz | song spikes per 100 ms | Gr32a Hz |",
              "|---|---|---|---|---|---|"]
    for case, label in ((r["no_cue"]["as_modelled"], "no cue, as modelled"),
                        (r["no_cue"]["no_input_onto_orns"], "no cue, no input onto ORNs"),
                        (r["male_high"]["as_modelled"], "male, top of the sweeps, as modelled (rates only)"),
                        (r["male_high"]["no_input_onto_orns_gr32a"], "male, top of the sweeps, no input onto ORNs "
                                                                     "or Gr32a (rates only)")):
        song = f"{case['song_spikes_per_100ms']:.2f}" if "song_spikes_per_100ms" in case else "not read"
        gr = f"{case['gr32a_grn_hz']:.1f}" if "gr32a_grn_hz" in case else ""
        lines.append(f"| {label} | {case['network_hz']:.3f} | {case['orn_hz']:.2f} | {case['upn_hz']:.2f} | "
                     f"{song} | {gr} |")
    lines += ["", f"git {r['git']['head'][:7]}, clean tree: {r['git']['clean']}."]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", choices=("m0a", "m2"), default="m0a")
    model = parser.parse_args().model
    result = compute(model)
    name = "background_check" + rung.suffix(model, "m0a")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.json").write_text(json.dumps(result, indent=2))
    (OUT / f"{name}.md").write_text(report(result))
    print(f"wrote {OUT / f'{name}.md'}")
