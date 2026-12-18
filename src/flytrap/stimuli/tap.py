"""The tap trial (scaffold C2): contact drive of a profile's sensory populations for the decision window.

Drives are added once per brain (the engines refuse a second drive with the same key, and every drive must exist
before the first trial); each seed is then one independent tap of ``courtship.tap_window_ms``.

Under an ambient background (``stimuli.ambient``, STIM-AMBIENT-01) a neuron still gets one drive: a cue's rate is added
to the resting rate of the same neurons (``ambient.cue_combination``, DEC-020), and the background keeps the neurons no
cue reaches. A tap may start with a pre-tap period in which the cues' neurons fire at rest (ISS-017), or at rest plus
their pre-tap rate (cVA from 3 mm, DEC-035); only the window's spikes are returned.
"""
import numpy as np

from flytrap.connectome import populations
from flytrap.core import params
from flytrap.stimuli import ambient, cues, vision

COMBINATIONS = ("add",)


def drive_profile(brain, profile, rates: dict[str, float], background: list | None = None
                  ) -> dict[str, tuple[float, float]]:
    """Add the background's and the profile's drives to ``brain`` (a core.brain.Brain); return each cue key's (pre-tap,
    tap) rate: pre-tap = rest, plus the cue's pre-tap rate if it has one (cues.pre_tap_rate_for; DEC-035). Sensory
    profiles use the sensory-only route; a declared profile (a positive control) uses drive_declared with its
    citation."""
    background = background or []
    if background and params.get("ambient.cue_combination") not in COMBINATIONS:
        raise ValueError(f"ambient.cue_combination must be one of {COMBINATIONS}")
    targets = {}
    for population in profile.populations:
        if population not in rates:
            raise KeyError(f"no rate given for {population!r} of profile {profile.name!r}")
        targets[population] = np.asarray(populations.indices(population))
    cued = set(np.concatenate(list(targets.values())).tolist()) if targets else set()
    for drive in background:                           # the background keeps the neurons no cue reaches
        rest_idx = [i for i in drive.idx if i not in cued]
        if rest_idx and drive.declared:            # a non-sensory resting drive (C17): characterise, cited
            brain.drive_declared(drive.key, np.asarray(rest_idx), drive.rate_hz, drive.source)
        elif rest_idx:
            brain.drive_sensory(drive.key, np.asarray(rest_idx), drive.rate_hz)
    plan = {}
    for population, idx in targets.items():
        rest = np.unique(ambient.rest_of(idx, background))
        if len(rest) > 1:
            raise ValueError(f"{population} spans neurons with different resting rates {rest.tolist()}; "
                             "a cue drive needs one resting rate")
        rest_hz = float(rest[0]) if len(rest) else 0.0
        tap_hz = rest_hz + rates[population]
        if profile.declared:
            brain.drive_declared(population, idx, tap_hz, profile.citation)
        else:
            brain.drive_sensory(population, idx, tap_hz)
        pre_tap = cues.pre_tap_rate_for(population)
        plan[population] = (rest_hz + (pre_tap or 0.0), tap_hz)
    return plan


def tap(brain, seed: int, cues: dict[str, tuple[float, float]] | None = None, pre_tap_ms: float = 0, scene=None
        ) -> tuple[np.ndarray, np.ndarray | None]:
    """One tap: a fresh trial with ``seed``; if ``pre_tap_ms``, the cues' neurons first fire at their pre-tap rate for
    that long; then the cues at their tap rates for the decision window. Returns the window's and the pre-tap period's spikes per
    neuron (None without a pre-tap period). On a brain with batch > 1 the call runs the taps of ``seed`` ..
    ``seed + batch - 1`` and both arrays have one row per tap. With a ``scene`` (stimuli.vision, already added to the
    brain), the pre-tap period is the empty scene (its cells at 0 Hz) and the window plays the scene frame by frame
    (vision.scene_timing)."""
    cues = cues or {}
    brain.new_trial(seed)
    before = None
    if scene is not None:
        vision.check_timing()
        brain.set_rate(vision.KEY, 0.0)
    if pre_tap_ms:
        for key, (rest_hz, _) in cues.items():
            brain.set_rate(key, rest_hz)
        brain.run(pre_tap_ms)
        before = np.array(brain.spike_counts(), copy=True)
    for key, (_, tap_hz) in cues.items():
        brain.set_rate(key, tap_hz)
    if scene is None:
        brain.run(params.get("courtship.tap_window_ms"))
    else:
        vision.play(brain, scene, params.get("courtship.tap_window_ms"))
    window = brain.spike_counts()
    return (window if before is None else window - before), before


def tap_trial(brain, seed: int, cues: dict[str, tuple[float, float]] | None = None, pre_tap_ms: float = 0,
              scene=None) -> np.ndarray:
    """``tap`` returning the window's spikes per neuron only."""
    return tap(brain, seed, cues, pre_tap_ms, scene)[0]
