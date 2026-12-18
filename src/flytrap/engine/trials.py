"""Multi-trial characterisation: one network build, many rates x trials.

A protocol drives one population (sensory via ``stimulate``, or any neurons via ``characterise``)
at each rate for ``n_trials`` independent trials. Between trials the network is restored to its
initial state and reseeded, so trials are independent draws of the Poisson input. Per-neuron
spike counts for every trial are kept, because later analyses (input attribution, the GPU
engine's validation against this reference) need neuron-level data, not just summaries.
"""
from dataclasses import dataclass, field

import numpy as np

from flytrap.core import params
from flytrap.core.config import DATA
from flytrap.engine.reference import ReferenceEngine

RUNS = DATA / "runs"


@dataclass
class Protocol:
    name: str
    population: str | None = None        # sensory population for stimulate()
    side: str | None = None
    characterise_idx: np.ndarray | None = None   # or: arbitrary neurons (characterisation only)
    reason: str = ""
    rates_hz: list[float] = field(default_factory=lambda: params.get("characterisation.taste_rates_hz"))
    n_trials: int = field(default_factory=lambda: params.get("characterisation.n_trials"))
    trial_ms: float = field(default_factory=lambda: params.get("characterisation.trial_ms"))
    seed: int = 0


def run_protocol(neurons, edges, protocol: Protocol, target: str = "cython",
                 engine: str = "brian2", backend=None) -> dict:
    """Run every rate x trial; return counts[rate_index, trial, neuron] (uint16) and metadata.

    engine="brian2": the reference, one trial at a time. engine="gpu": the GPU engine runs all
    trials of a rate as one batch (independent random streams per trial)."""
    if engine == "gpu":
        return _run_protocol_gpu(neurons, edges, protocol, backend)
    first_rate = protocol.rates_hz[0]
    model = ReferenceEngine(neurons, edges, seed=protocol.seed, target=target)
    if protocol.population is not None:
        stim_idx = model.stimulate(protocol.population, first_rate, side=protocol.side)
        key = f"{protocol.population}:{protocol.side}"
    else:
        stim_idx = np.asarray(protocol.characterise_idx)
        key = model.characterise(stim_idx, first_rate, reason=protocol.reason)

    counts = np.zeros((len(protocol.rates_hz), protocol.n_trials, model.n), dtype=np.uint16)
    for r, rate in enumerate(protocol.rates_hz):
        for k in range(protocol.n_trials):
            model.new_trial(seed=protocol.seed + r * protocol.n_trials + k)
            model.set_rate(key, rate)
            model.run(protocol.trial_ms)
            counts[r, k] = model.spike_counts()
    return {
        "name": protocol.name,
        "rates_hz": np.asarray(protocol.rates_hz, dtype=float),
        "trial_ms": protocol.trial_ms,
        "stim_idx": np.asarray(stim_idx),
        "counts": counts,
        "characterisation": bool(model.characterisation),
    }


def _run_protocol_gpu(neurons, edges, protocol: Protocol, backend) -> dict:
    from flytrap.engine.batched import BatchedEngine        # local: keeps torch out of Brian2 runs

    first_rate = protocol.rates_hz[0]
    model = BatchedEngine(neurons, edges, backend=backend, batch=protocol.n_trials)
    if protocol.population is not None:
        stim_idx = model.stimulate(protocol.population, first_rate, side=protocol.side)
        key = f"{protocol.population}:{protocol.side}"
    else:
        stim_idx = np.asarray(protocol.characterise_idx)
        key = model.characterise(stim_idx, first_rate, reason=protocol.reason)
    counts = np.zeros((len(protocol.rates_hz), protocol.n_trials, model.n), dtype=np.uint16)
    for r, rate in enumerate(protocol.rates_hz):
        model.new_trial(seed=protocol.seed + r * protocol.n_trials)    # rows: the Brian2 path's seeds
        model.set_rate(key, rate)
        model.run(protocol.trial_ms)
        counts[r] = model.spike_counts()
    return {"name": protocol.name, "rates_hz": np.asarray(protocol.rates_hz, dtype=float),
            "trial_ms": protocol.trial_ms, "stim_idx": np.asarray(stim_idx), "counts": counts,
            "characterisation": bool(model.characterisation)}


def save(result: dict, subdir: str) -> str:
    out = RUNS / subdir
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{result['name']}.npz"
    np.savez_compressed(path, **{k: v for k, v in result.items() if k != "name"},
                        name=np.array(result["name"]))
    return str(path)


def load(path) -> dict:
    with np.load(path, allow_pickle=False) as z:
        return {k: z[k] for k in z.files}


def rates(result: dict, idx=None) -> np.ndarray:
    """Firing rates in Hz, shape (n_rates, n_trials, n_selected)."""
    counts = result["counts"] if idx is None else result["counts"][..., np.asarray(idx)]
    return counts / (float(result["trial_ms"]) / 1000)
