"""The dating page's saved grid (become-the-female design, sections 2-4): every kind of male x situation x her scent
step x seed, one tap each, under the F1 model and declared conditions only (live.State). Taps are run once by
scripts/app/run_dating_grid.py and never altered or interpolated; the page's signals snap to the grid's steps.
Scaffold C18; ledger app.date_*."""
import json
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from flytrap.app import live
from flytrap.app.saved import wilson
from flytrap.core import params, runner
from flytrap.core.config import RESULTS

KINDS = ("highest", "typical", "middling", "low", "lowest", "mal_silenced")
SITUATIONS = ("none", "low_male", "full_male", "taken")
FIELDS = ("yes", "p1", "push", "brake", "song")      # per tap: answer (NaN = already singing), P1 and song spikes,
FILE = RESULTS / "app" / "dating_grid"               # excitation and inhibition reaching P1 (live.p1_inputs)
SCRIPT = "scripts/app/run_dating_grid.py"
F, M, O = "f_cells_fore", "m_cells_fore", "or67d_orn"
LEDGER = ("app.date_female_hz", "app.date_motivation_gains", "app.date_crowd", "app.date_seeds",
          "dopamine.fitted_gain", "courtship.m_cell_rate_hz", "courtship.cva_rate_sweep_hz",
          "courtship.pre_tap_ms", "courtship.tap_window_ms")


def state_of(kind: str) -> live.State:
    """His brain state: a dopamine gain on mAL->P1 (Zhang 2018, C4), or mAL silenced at the fitted gain."""
    if kind not in KINDS:
        raise ValueError(f"unknown kind {kind!r}; known: {KINDS}")
    if kind == "mal_silenced":
        return live.State(dopamine_gain=params.get("dopamine.fitted_gain"), lesions=("mal",))
    return live.State(dopamine_gain=params.get("app.date_motivation_gains")[KINDS.index(kind)])


def cues_of(situation: str, step: int) -> live.Cues:
    """Her cues: F-cells at the step's rate, plus male scent at the bottom or top of its sweep, plus cVA when taken."""
    hz = params.get("app.date_female_hz")
    if situation not in SITUATIONS:
        raise ValueError(f"unknown situation {situation!r}; known: {SITUATIONS}")
    if not 1 <= step <= len(hz):
        raise ValueError(f"step {step} outside 1-{len(hz)}")
    low, high = params.sweep("courtship.m_cell_rate_hz")
    cues = {F: float(hz[step - 1])}
    if situation in ("low_male", "taken"):
        cues[M] = float(low)
    if situation == "full_male":
        cues[M] = float(high)
    if situation == "taken":
        cues[O] = float(params.get("courtship.cva_rate_sweep_hz")[1])
    return cues


@dataclass
class Grid:
    """Arrays of shape (kind, situation, step, seed); ``done`` (kind, situation, step) marks cells run."""
    yes: np.ndarray
    p1: np.ndarray
    push: np.ndarray
    brake: np.ndarray
    song: np.ndarray
    done: np.ndarray

    @classmethod
    def empty(cls, n_seeds: int, n_steps: int | None = None) -> "Grid":
        n_steps = n_steps or len(params.get("app.date_female_hz"))
        shape = (len(KINDS), len(SITUATIONS), n_steps, n_seeds)
        return cls(*(np.full(shape, np.nan, dtype=np.float32) for _ in FIELDS),
                   done=np.zeros(shape[:3], dtype=bool))

    def save(self, path: Path, meta: dict) -> None:
        """``path``.npz (the arrays) and ``path``.json (what made them); written whole each time, so a stop
        mid-run leaves the last finished cell."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(path.name + ".tmp.npz")
        np.savez_compressed(tmp, **{k: getattr(self, k) for k in (*FIELDS, "done")})
        tmp.replace(path.with_suffix(".npz"))
        path.with_suffix(".json").write_text(json.dumps(meta, indent=1), encoding="utf-8")


def load(path: Path = FILE, partial: bool = False) -> Grid:
    """The saved grid. Raises FileNotFoundError if it is absent or, unless ``partial``, unfinished."""
    npz = Path(path).with_suffix(".npz")
    if not npz.exists():
        raise FileNotFoundError(f"no dating grid at {npz}: run {SCRIPT}")
    with np.load(npz) as z:
        grid = Grid(*(z[k] for k in (*FIELDS, "done")))
    if not partial and not grid.done.all():
        raise FileNotFoundError(f"dating grid unfinished ({int(grid.done.sum())} of {grid.done.size} cells): "
                                f"run {SCRIPT}")
    return grid


def meta(seeds: int, batch: int, started: str) -> dict:
    """What made the grid: ledger values, each kind's conditions, the cues, seeds, git state and times."""
    hz = params.get("app.date_female_hz")
    return {"decision": "DEC-047", "scaffold": "C18", "model_file": live.F1_FILE.relative_to(live.ROOT).as_posix(),
            "readout": live.READOUT,
            "ledger": {k: {f: params.entry(k)[f] for f in ("value", "sweep") if f in params.entry(k)} for k in LEDGER},
            "kinds": {k: [m[0] for m in live.modifications(state_of(k))] for k in KINDS},
            "situations": {s: cues_of(s, len(hz)) for s in SITUATIONS}, "seeds": [0, seeds - 1], "batch": batch,
            "git": runner._git_state(), "started": started, "saved": time.strftime("%Y-%m-%dT%H:%M:%S")}


def run_cell(kind: str, situation: str, steps: list[int], n_seeds: int, batch: int, cache: live.BrainCache
             ) -> dict[int, dict[str, np.ndarray]]:
    """Taps of seeds 0 .. n_seeds - 1 for one kind and situation at each 1-based step: {step: {field: (n_seeds,)}}.
    One brain per kind and situation (rates change without a rebuild); ``batch`` taps run together."""
    if n_seeds % batch:
        raise ValueError(f"{n_seeds} seeds is not a multiple of batch {batch}")
    state = state_of(kind)
    push_w, brake_w = live.p1_inputs(state)
    tap, readout = runner._plugin("tap"), runner._plugin("readouts").READOUTS.get(live.READOUT)
    pre_ms = params.get("courtship.pre_tap_ms")
    out = {}
    for step in steps:
        cues = cues_of(situation, step)
        with live.GPU_LOCK:
            brain, rest_pre, _ = cache.get(state, cues, batch=batch)
            rows = {k: [] for k in FIELDS}
            for first in range(0, n_seeds, batch):
                window, before = tap.tap(brain, first, live._plan(rest_pre, cues), pre_ms)
                window, before = np.asarray(window, dtype=float), np.asarray(before, dtype=float)
                reads = [readout.read(window[b], before[b]) for b in range(batch)]
                rows["yes"] += [r["yes"] for r in reads]
                rows["p1"] += [r["p1_spikes"] for r in reads]
                rows["song"] += [r["song_dn_spikes"] for r in reads]
                rows["push"] += list(window @ push_w)
                rows["brake"] += list(window @ brake_w)
        out[step] = {k: np.asarray(v, dtype=np.float32) for k, v in rows.items()}
    return out


def _mean(a: np.ndarray, axes: tuple) -> np.ndarray:
    return np.nanmean(a, axis=axes)


def g3(grid: Grid) -> list[dict]:
    """Gate G3 (plan Task 2): each trend averaged over the other settings, comparing its two ends; ``reversals``
    names neighbouring steps that go the other way. Motivation trends use the five dopamine kinds (not mAL silenced)."""
    by_step = lambda a: _mean(a, (0, 1, 3))                          # noqa: E731
    by_kind = lambda a: _mean(a[:5], (1, 2, 3))                      # noqa: E731
    by_sit = lambda a: _mean(a, (0, 2, 3))                           # noqa: E731

    def trend(name, series, labels, rising):
        s = np.asarray(series, dtype=float)
        ok = s[-1] > s[0] if rising else s[-1] < s[0]
        back = [f"{labels[i]}->{labels[i + 1]}" for i in range(len(s) - 1)
                if (s[i + 1] < s[i] if rising else s[i + 1] > s[i])]
        return {"check": name, "passed": bool(ok), "values": [round(float(v), 3) for v in s], "reversals": back}

    steps = [str(i + 1) for i in range(grid.yes.shape[2])]
    sit = by_sit(grid.yes)
    return [trend("arousal rises from step 1 to 10", by_step(grid.p1), steps, True),
            trend("chance rises from step 1 to 10", by_step(grid.yes), steps, True),
            trend("arousal falls from highest to lowest", by_kind(grid.p1), KINDS[:5], False),
            trend("chance falls from highest to lowest", by_kind(grid.yes), KINDS[:5], False),
            trend("brake rises from highest to lowest", by_kind(grid.brake), KINDS[:5], True),
            {"check": "full male scent lowers chance", "passed": bool(sit[2] < sit[0]),
             "values": [round(float(sit[0]), 3), round(float(sit[2]), 3)], "reversals": []},
            {"check": "taken lowers chance", "passed": bool(sit[3] < sit[0]),
             "values": [round(float(sit[0]), 3), round(float(sit[3]), 3)], "reversals": []}]


def cell_rows(grid: Grid) -> list[dict]:
    """Every cell's yes rate with its 95% range (decided taps only) and mean push, brake and P1 spikes."""
    rows = []
    for k, kind in enumerate(KINDS):
        for s, sit in enumerate(SITUATIONS):
            for i in range(grid.yes.shape[2]):
                y = grid.yes[k, s, i]
                decided = y[~np.isnan(y)]
                n, hits = len(decided), int(decided.sum())
                lo, hi = wilson(hits, n) if n else (np.nan, np.nan)
                rows.append({"kind": kind, "situation": sit, "step": i + 1, "n": n, "singing": int(np.isnan(y).sum()),
                             "yes": hits / n if n else np.nan, "lo": lo, "hi": hi,
                             "push": float(np.mean(grid.push[k, s, i])), "brake": float(np.mean(grid.brake[k, s, i])),
                             "p1": float(np.mean(grid.p1[k, s, i])), "done": bool(grid.done[k, s, i])})
    return rows
