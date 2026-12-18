"""Shared tap runner for the cVA correction scripts (plan 2026-11-18): the M2 tables (scripts/c2/rung.py), the ambient
background, a profile at given cue rates, optional declared drives in the window only, and every tap's spikes.

Mirrors core.runner.run's tap loop (drive_profile, then tap.tap with courtship.pre_tap_ms), so the scripts measure
the same taps the experiments score.
"""
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from flytrap.core import params  # noqa: E402
from flytrap.core.config import ROOT  # noqa: E402
from flytrap.engine.brain import make_brain  # noqa: E402
from flytrap.stimuli import ambient, tap  # noqa: E402

BATCH = 32


def git_state() -> dict:
    run = lambda *a: subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True).stdout.strip()  # noqa
    return {"head": run("rev-parse", "HEAD"), "clean": run("status", "--porcelain") == ""}


def run_taps(neurons, edges, gap, backend, profile, rates: dict, seeds: range,
             declared: list[tuple[str, np.ndarray, float, str]] = (), silenced=None):
    """Window and pre-tap spikes per tap (rows: seeds in order). ``declared``: (key, idx, rate_hz, citation) drives
    that fire during the window only (rate 0 during the pre-tap)."""
    brain = make_brain(neurons, edges, silenced, engine="gpu", backend=backend, gap=gap, batch=BATCH)
    background = ambient.background("ambient", neurons)
    cues = tap.drive_profile(brain, profile, rates, background)
    for key, idx, rate, citation in declared:
        brain.drive_declared(key, np.asarray(idx), rate, citation)
        cues[key] = (0.0, rate)
    windows, pres = [], []
    for first in range(seeds.start, seeds.stop, BATCH):
        w, p = tap.tap(brain, first, cues, params.get("courtship.pre_tap_ms"))
        n = min(BATCH, seeds.stop - first)
        windows.append(np.atleast_2d(w)[:n])
        pres.append(np.atleast_2d(p)[:n])
    return np.concatenate(windows), np.concatenate(pres)


def window_hz(window: np.ndarray, idx) -> np.ndarray:
    """Each tap's mean rate (Hz) over the neurons ``idx`` in the decision window."""
    return window[:, np.asarray(idx)].mean(1) / (params.get("courtship.tap_window_ms") / 1000)
