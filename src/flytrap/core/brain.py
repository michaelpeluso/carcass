"""The Brain interface: what an experiment needs from a simulated fly, whichever engine runs it.

engine.brain.make_brain builds one over the reference (Brian2) or batched engine.
"""
from typing import Protocol, runtime_checkable

import numpy as np


@runtime_checkable
class Brain(Protocol):
    declared: list[dict]    # every non-sensory drive, with the citation that allows it
    drives: dict[str, dict]  # every drive by key: {"idx": neurons, "rate_hz": its current rate}
    engine_label: str       # what actually runs (engine, target or backend device and precision), for the manifest
    batch: int              # taps per trial call: row b of a trial started with seed s is the tap of seed s + b

    def drive_sensory(self, key: str, idx: np.ndarray, rate_hz) -> None:
        """Poisson drive of sensory neurons only; anything else raises PermissionError. ``rate_hz`` is one rate for every
        neuron or one per neuron (ENG-RATES-01); ``drives`` records its mean."""

    def drive_declared(self, key: str, idx: np.ndarray, rate_hz, citation: str) -> None:
        """Drive any neurons as a declared condition (e.g. a positive control); recorded in ``declared``."""

    def new_trial(self, seed: int) -> None:
        """Fresh initial state and random streams (seed, seed + 1, ... for the batch's rows). Add every drive before
        the first trial."""

    def set_rate(self, key: str, rate_hz) -> None:
        """Change a drive's rate within the trial (e.g. a cue raised after the pre-tap period). A new trial restores the
        rates the drives had when the first trial began, so set them after every new_trial."""

    def run(self, duration_ms: float) -> None: ...

    def spike_counts(self) -> np.ndarray:
        """Spikes per neuron since the last new_trial: shape (n_neurons,) at batch 1, (batch, n_neurons) above."""
