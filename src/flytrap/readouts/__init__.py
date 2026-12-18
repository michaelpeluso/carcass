"""Readouts: documented output neurons -> the yes/no courtship decision (scaffold C3).

song_onset: "yes" when the song descending neurons (pIP10, pMP2) fire at least ``readout.yes_min_spikes`` in the
tap window, Shiu et al. 2024's rule that an output firing above 0 Hz is the behaviour. P1 and wing premotor spikes
are recorded with every trial. calibrate_threshold is the declared fallback if that rule saturates.

song_initiation_vision (OUT-LC10A-01): song_initiation's fields plus LC10a, LC4, LPLC2, TuTuA_1 and TuTuA_2 (C17, DEC-048)
spikes per side and the
giant fibre's, for visual runs (DEC-027).

song_initiation (C3b): the same rule for a tap by a male not yet courting, as Zhang et al. 2018 score a tap-induced
initiation. A tap counts only if the song neurons fired fewer than ``readout.yes_min_spikes`` in the pre-tap period;
a tap made while they already fire is ``already_singing`` and its ``yes`` is NaN, so yes rates count only the taps
that could initiate. Without a pre-tap period every tap counts, and the rule is song_onset's.
"""
from dataclasses import dataclass
from typing import Callable

import numpy as np

from flytrap.connectome import populations
from flytrap.core import params
from flytrap.core.registry import Registry

READOUTS = Registry("readout")


@dataclass(frozen=True)
class Readout:
    name: str
    citation: str
    reader: Callable[[np.ndarray, np.ndarray | None], dict]

    def read(self, counts: np.ndarray, pre_counts: np.ndarray | None = None) -> dict:
        """counts: spikes per neuron in the tap window; pre_counts: in the pre-tap period, if the tap had one."""
        return self.reader(np.asarray(counts), None if pre_counts is None else np.asarray(pre_counts))


def _spikes(counts: np.ndarray, population: str) -> int:
    return int(counts[populations.indices(population)].sum())


def _song_onset(counts: np.ndarray, pre_counts: np.ndarray | None = None) -> dict:
    song = _spikes(counts, "song_dn")
    return {"yes": float(song >= params.get("readout.yes_min_spikes")), "song_dn_spikes": song,
            "p1_spikes": _spikes(counts, "p1"), "premotor_spikes": _spikes(counts, "wing_premotor")}


def _song_initiation(counts: np.ndarray, pre_counts: np.ndarray | None = None) -> dict:
    out = _song_onset(counts)
    pre_song = 0 if pre_counts is None else _spikes(pre_counts, "song_dn")
    singing = pre_song >= params.get("readout.yes_min_spikes")
    if singing:
        out["yes"] = float("nan")
    return {**out, "already_singing": float(singing), "pre_song_dn_spikes": pre_song}


def _song_initiation_vision(counts: np.ndarray, pre_counts: np.ndarray | None = None) -> dict:
    out = _song_initiation(counts, pre_counts)
    for population in ("lc10a", "lc4", "lplc2", "tutua_1", "tutua_2"):
        for side, name in (("L", "left"), ("R", "right")):
            out[f"{population}_{name}_spikes"] = int(counts[populations.indices(population, side)].sum())
    out["giant_fibre_spikes"] = _spikes(counts, "giant_fibre")
    return out


def calibrate_threshold(song_spikes: np.ndarray, target: float) -> int:
    """The smallest spike-count threshold k (at least 1) whose yes rate, mean(song_spikes >= k), is at most target."""
    song_spikes = np.asarray(song_spikes)
    if song_spikes.size == 0:
        raise ValueError("no trials to calibrate on")
    if not 0 <= target <= 1:
        raise ValueError(f"target is a yes rate in [0, 1]; got {target}")
    k = 1
    while (song_spikes >= k).mean() > target:      # ends by max + 1, where the yes rate is 0
        k += 1
    return k


READOUTS.register("song_onset", Readout("song_onset", "C3; Shiu et al. 2024", _song_onset))
READOUTS.register("song_initiation", Readout("song_initiation", "C3b; Zhang et al. 2018 (initiation by a male not yet "
                                             "courting); Shiu et al. 2024", _song_initiation))
READOUTS.register("song_initiation_vision", Readout(
    "song_initiation_vision", "C3b; OUT-LC10A-01 (DEC-027): song_initiation plus LC10a (Ribeiro et al. 2018), LC4 and "
    "LPLC2 per side and the giant fibre (Ache et al. 2019); TuTuA_1/TuTuA_2 per side (Schretter et al. 2025; DEC-048)", _song_initiation_vision))
