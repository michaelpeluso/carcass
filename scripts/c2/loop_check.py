"""ISS-013 loop check: does activity outlast a brief drive, and if so, where does it live?

ISS-013 asks whether the closed excitatory loop song neurons -> AN08B074 (vPR1) -> pC1_14a -> song neurons turns
any song-neuron activity into self-sustained firing. This script turns a drive on for a brief pulse, off for the rest
of the tap window, and records what is still firing after it ends. Diagnostic only: the silencing here is not a
condition of the study and enters no experiment file.

Definitions, fixed before the run (2026-11-03):
- Wiring alone (MaleCNS weight), batched engine on the local backend, one batch of TRIALS trials per case, seed SEED.
- Each case: drive on for PULSE_MS, then rate 0 until courtship.tap_window_ms; spikes read in BIN_MS bins after
  offset. In the last TAIL_MS of the window a trial is "ignited" when the network mean rate is at least
  characterisation.ignition_mean_rate_hz (scaffold C6), and "sings" when the song neurons fire at all; any spike
  anywhere is reported too.
- Cases: the song neurons characterised (reason ISS-013) at the top of the P1 activation range and of the cue
  sweeps (the highest cue sweep top; results written before DEC-041 used the old 200 Hz contact top, recorded in
  their JSON), intact and with AN08B074/084 silenced; P1 characterised at both ends of its activation range; each cue
  population alone at both ends of its rate range (ledger); the cVA population with the antennal lobe's excitatory
  local neurons (class ALLN, sign +1) silenced, to test where a persisting state lives; and each ORN type alone at
  the low end of the cVA range, to test whether a persisting state is specific to one glomerulus (in that scan every
  ORN is a driven neuron at rate 0 outside its own pulse, so all ORNs have the driven refractory period, 0 ms).

- ``--model m2`` (DEC-032 review): the same cases on the frozen rung M2's tables (C11 gap junctions + C5, via
  scripts/c2/rung.py; no background, as on M0, so the pulse alone is tested), written to
  loop_check_m2_<eLN set>.{json,md}; the default, m0, keeps the original files.

    .venv/Scripts/python scripts/c2/loop_check.py [--model m0|m2]
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from flytrap.connectome import build, populations  # noqa: E402
from flytrap.core import params  # noqa: E402
from flytrap.core.config import RESULTS, ROOT  # noqa: E402
from flytrap.engine.backends import get_backend  # noqa: E402
from flytrap.engine.batched import BatchedEngine  # noqa: E402
from flytrap.stimuli import cues  # noqa: E402

import rung  # noqa: E402  (scripts/c2/rung.py)

OUT = RESULTS / "c2"
SEED = 4000            # apart from the experiment files (0, 1000, 2000) and p1_curve (3000)
TRIALS = 32
PULSE_MS, BIN_MS, TAIL_MS = 50.0, 50.0, 200.0
REASON = "ISS-013 loop check (diagnostic)"
LOOP_TYPES = ("AN08B074", "AN08B084")
CUE_POPS = ("f_cells_fore", "m_cells_fore", "gr32a_grn", "or67d_orn")


def _git(*args) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def _groups(neurons) -> dict:
    types = neurons["type"].astype(str).to_numpy()
    return {"song_dn": populations.indices("song_dn"), "pC1_14a": np.flatnonzero(types == "pC1_14a"),
            "vPR1": np.flatnonzero(np.isin(types, LOOP_TYPES)), "p1": populations.indices("p1")}


def _ignited(tail, n: int) -> float:
    """Fraction of trials whose network mean rate over the tail reaches the ignition criterion."""
    hz = tail.sum(1) / n / (TAIL_MS / 1000)
    return float((hz >= params.get("characterisation.ignition_mean_rate_hz")).mean())


def pulse(neurons, edges, backend, drive, rate: float, silenced=None, gap=None) -> dict:
    """drive(engine) adds the drive at rate 0 and returns its key; the pulse raises it to rate, then back to 0."""
    eng = BatchedEngine(neurons, edges, backend=backend, batch=TRIALS, silenced=silenced, gap=gap)
    key = drive(eng)
    eng.new_trial(SEED)
    eng.set_rate(key, rate)
    eng.run(PULSE_MS)
    groups = _groups(neurons)
    during = eng.spike_counts().copy()
    eng.set_rate(key, 0.0)
    window = params.get("courtship.tap_window_ms")
    bins, prev = [], during
    for _ in range(round((window - PULSE_MS) / BIN_MS)):
        eng.run(BIN_MS)
        now = eng.spike_counts()
        bins.append(now - prev)
        prev = now.copy()
    tail = sum(bins[-round(TAIL_MS / BIN_MS):])
    n = len(neurons)
    return {
        "rate_hz": rate, "n_silenced": 0 if silenced is None else len(silenced),
        "during": {g: float(during[:, idx].sum(1).mean()) for g, idx in groups.items()},
        "after_bins": {g: [float(b[:, idx].sum(1).mean()) for b in bins] for g, idx in groups.items()},
        "network_hz_bins": [float(b.sum(1).mean() / n / (BIN_MS / 1000)) for b in bins],
        "ignited": _ignited(tail, n),
        "any_spike": float((tail.sum(1) > 0).mean()),
        "sings": float((tail[:, groups["song_dn"]].sum(1) > 0).mean()),
        "tail_active_neurons": int((tail.sum(0) > 0).sum()),
    }


def orn_scan(neurons, edges, backend, rate: float, gap=None) -> dict:
    """Each ORN type alone: the same pulse, one engine with every type a separate drive at rate 0."""
    orn = populations.indices("orn")
    types = neurons["type"].astype(str).to_numpy()
    eng = BatchedEngine(neurons, edges, backend=backend, batch=TRIALS, gap=gap)
    names = sorted(set(types[orn]))
    for t in names:
        eng.stimulate_neurons(t, orn[types[orn] == t], 0.0)
    window, scan = params.get("courtship.tap_window_ms"), {}
    for t in names:
        eng.new_trial(SEED)
        eng.set_rate(t, rate)
        eng.run(PULSE_MS)
        eng.set_rate(t, 0.0)
        eng.run(window - PULSE_MS - TAIL_MS)
        before = eng.spike_counts().copy()
        eng.run(TAIL_MS)
        tail = eng.spike_counts() - before
        scan[t] = {"n": int((types[orn] == t).sum()), "ignited": _ignited(tail, len(neurons)),
                   "tail_network_hz": float(tail.sum(1).mean() / len(neurons) / (TAIL_MS / 1000))}
    return scan


def compute(model: str = "m0") -> dict:
    neurons, edges, gap, mod_logs = rung.tables(model, *build.load())
    backend = get_backend()
    groups = _groups(neurons)
    eln = neurons.index[(neurons["class"] == "ALLN") & (neurons["sign"] > 0)].to_numpy()
    p1_rates = params.get("courtship.p1_activation_sweep_hz")
    strong = [p1_rates[1], max(cues.rate_for(p, 1) for p in CUE_POPS)]

    def char(idx):
        return lambda eng: eng.characterise(idx, 0.0, reason=REASON)

    def cue(pop):
        def add(eng):
            eng.stimulate_neurons(pop, populations.indices(pop), 0.0)
            return pop
        return add

    cases = {}
    for r in strong:
        cases[f"song_dn {r:g} Hz"] = pulse(neurons, edges, backend, char(groups["song_dn"]), r, gap=gap)
        cases[f"song_dn {r:g} Hz, vPR1 silenced"] = pulse(neurons, edges, backend, char(groups["song_dn"]), r,
                                                          silenced=groups["vPR1"], gap=gap)
    for r in p1_rates:
        cases[f"p1 {r:g} Hz"] = pulse(neurons, edges, backend, char(groups["p1"]), r, gap=gap)
    for pop in CUE_POPS:
        for i in (0, 1):
            r = cues.rate_for(pop, i)
            cases[f"{pop} {r:g} Hz"] = pulse(neurons, edges, backend, cue(pop), r, gap=gap)
    for i in (0, 1):
        r = cues.rate_for("or67d_orn", i)
        cases[f"or67d_orn {r:g} Hz, excitatory ALLN silenced"] = pulse(neurons, edges, backend, cue("or67d_orn"), r,
                                                                       silenced=eln, gap=gap)
    for label, c in cases.items():
        print(f"{label}: ignited {c['ignited']:.2f}, sings {c['sings']:.2f}", flush=True)
    scan = orn_scan(neurons, edges, backend, cues.rate_for("or67d_orn", 0), gap)
    return {"cases": cases, "orn_scan": scan, "orn_scan_rate_hz": cues.rate_for("or67d_orn", 0),
            "ignition_hz": params.get("characterisation.ignition_mean_rate_hz"), "trials": TRIALS, "seed": SEED,
            "pulse_ms": PULSE_MS, "bin_ms": BIN_MS, "tail_ms": TAIL_MS,
            "tap_window_ms": params.get("courtship.tap_window_ms"),
            "w_syn_mV": params.get("malecns_calibration.w_syn_malecns"), "backend": backend.name,
            "n_vpr1": len(groups["vPR1"]), "n_excitatory_alln": len(eln),
            "model": model, "modifications": mod_logs, "eln_set": params.get("gap_junctions.eln_set"),
            "git": {"head": _git("rev-parse", "HEAD"), "clean": _git("status", "--porcelain") == ""}}


def _tables(result: dict) -> str:
    if result.get("model", "m0") != "m2":
        return "Wiring alone"
    parts = []
    for log in result["modifications"]:
        if "k" in log:
            k = ", ".join(f"{c} {v:.6f}" for c, v in log["k"].items())
            parts.append(f"gap pairs {log['pairs']}, k {k}, {log['synapses_removed']:,} chemical synapses removed")
        elif "made_excitatory" in log:
            parts.append(f"{log['n_neurons']} neurons made excitatory")
    return (f"Rung M2's tables without its background (C11 gap junctions, eLN set {result['eln_set']}, then C5; "
            + "; ".join(parts) + ")")


def report(result: dict) -> str:
    lines = ["# ISS-013 loop check", "",
             f"Script `scripts/c2/loop_check.py`. "
             f"{_tables(result)}, MaleCNS weight {result['w_syn_mV']} mV, "
             f"{result['backend']}, {result['trials']} trials per case (seed {result['seed']}). Each drive is on for "
             f"{result['pulse_ms']:g} ms, then off until {result['tap_window_ms']:g} ms. Over the last "
             f"{result['tail_ms']:g} ms, per trial: ignited = network mean at least {result['ignition_hz']:g} Hz "
             f"(ignition criterion); sings = any song-neuron spike; any spike = any neuron. vPR1 = AN08B074/084 "
             f"({result['n_vpr1']} neurons); excitatory ALLN = antennal-lobe local neurons with sign +1 "
             f"({result['n_excitatory_alln']}). Silencing here is diagnostic, not a study condition.", "",
             "| Case | song spikes in pulse | song spikes after offset (per 50 ms bin) | network Hz, last bin | "
             "ignited | sings | any spike | neurons active in tail |", "|---|---|---|---|---|---|---|---|"]
    for label, c in result["cases"].items():
        after = " ".join(f"{x:.1f}" for x in c["after_bins"]["song_dn"])
        lines.append(f"| {label} | {c['during']['song_dn']:.1f} | {after} | {c['network_hz_bins'][-1]:.3f} | "
                     f"{c['ignited']:.2f} | {c['sings']:.2f} | {c['any_spike']:.2f} | {c['tail_active_neurons']} |")
    scan = result["orn_scan"]
    hit = {t: s for t, s in scan.items() if s["ignited"] > 0}
    lines += ["", f"## Each ORN type alone ({result['orn_scan_rate_hz']:g} Hz pulse)", "",
              f"{len(hit)} of {len(scan)} ORN types ignite the network in at least one trial; "
              f"{sum(s['ignited'] == 1 for s in scan.values())} in every trial.", "",
              "| ORN type | neurons | ignited | network Hz, tail |", "|---|---|---|---|"]
    for t, s in sorted(scan.items(), key=lambda kv: (-kv[1]["ignited"], kv[0])):
        lines.append(f"| {t} | {s['n']} | {s['ignited']:.2f} | {s['tail_network_hz']:.3f} |")
    lines += ["", "pC1_14a and vPR1 spikes per bin are in the JSON.", "",
              f"git {result['git']['head'][:7]}, clean tree: {result['git']['clean']}."]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", choices=("m0", "m2"), default="m0")
    model = parser.parse_args().model
    result = compute(model)
    name = "loop_check" + rung.suffix(model, "m0")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.json").write_text(json.dumps(result, indent=2))
    (OUT / f"{name}.md").write_text(report(result))
    print(f"wrote {OUT / f'{name}.md'}")
