"""make_brain: the core.brain.Brain interface over either engine.

Lesions use the engines' own ``silenced`` argument (outgoing synapses removed, Shiu et al. 2024).
Declared drives go through ``characterise`` with the citation as the recorded reason.
Electrical synapses (a gap table from conditions' Applied.gap, ENG-GAP-01) go to either engine unchanged.
"""
import numpy as np
import pandas as pd

from flytrap.engine.batched import BatchedEngine
from flytrap.engine.reference import ReferenceEngine

ENGINES = ("brian2", "gpu")


class _Adapter:
    def __init__(self, engine, batched: bool, label: str, batch: int = 1):
        self._engine, self._batched, self.batch = engine, batched, batch
        self.engine_label = label           # what actually runs, for the manifest
        self.declared: list[dict] = []
        self._keys: dict[str, str] = {}     # Brain key -> engine key (characterise names its own drives)
        self.drives: dict[str, dict] = {}

    def drive_sensory(self, key: str, idx: np.ndarray, rate_hz) -> None:
        self._engine.stimulate_neurons(key, np.asarray(idx), rate_hz)
        self._keys[key] = key
        self.drives[key] = {"idx": np.asarray(idx), "rate_hz": float(np.mean(rate_hz))}

    def drive_declared(self, key: str, idx: np.ndarray, rate_hz, citation: str) -> None:
        idx = np.asarray(idx)
        self._keys[key] = self._engine.characterise(idx, rate_hz, reason=citation)
        self.drives[key] = {"idx": idx, "rate_hz": float(np.mean(rate_hz))}
        self.declared.append({"key": key, "n": len(idx), "rate_hz": float(np.mean(rate_hz)), "citation": citation})

    def new_trial(self, seed: int) -> None:
        self._engine.new_trial(seed)

    def set_rate(self, key: str, rate_hz) -> None:
        self._engine.set_rate(self._keys[key], rate_hz)
        self.drives[key]["rate_hz"] = float(np.mean(rate_hz))     # an array's mean keeps manifests small

    def run(self, duration_ms: float) -> None:
        self._engine.run(duration_ms)

    def spike_counts(self) -> np.ndarray:
        counts = np.asarray(self._engine.spike_counts())
        return counts[0] if self._batched and self.batch == 1 else counts


def make_brain(neurons: pd.DataFrame, edges: pd.DataFrame, silenced: np.ndarray | None = None,
               engine: str = "brian2", seed: int = 0, target: str | None = "cython", backend=None,
               gap: pd.DataFrame | None = None, batch: int = 1):
    """engine: "brian2" (ReferenceEngine; ``target`` is its codegen target) or "gpu" (BatchedEngine; ``backend`` from
    engine.backends.get_backend, chosen by the caller). ``gap``: electrical synapses. ``batch``: taps per trial call
    (gpu only): a trial started with seed s runs the taps of seeds s .. s + batch - 1, each with its own random
    stream, so every tap's spikes equal those of the same seed run alone."""
    if type(batch) is not int or batch < 1:
        raise ValueError(f"batch must be an integer >= 1; got {batch!r}")
    if engine == "brian2":
        if batch != 1:
            raise ValueError("the brian2 engine runs one tap per trial; batch > 1 needs engine 'gpu'")
        return _Adapter(ReferenceEngine(neurons, edges, seed=seed, target=target, silenced=silenced, gap=gap),
                        batched=False, label=f"brian2/{target}")
    if engine == "gpu":
        batched = BatchedEngine(neurons, edges, backend=backend, batch=batch, silenced=silenced, gap=gap)
        return _Adapter(batched, batched=True, label=f"batched/{batched.label}", batch=batch)
    raise ValueError(f"unknown engine {engine!r}; use one of {ENGINES}")
