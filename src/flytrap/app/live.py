"""Live encounters for the app (DEC-047): the F1 model plus declared conditions, run one tap at a time in
``app.frame_ms`` slices of the fused kernel so every neuron's spikes can be replayed frame by frame. A tap at a saved
seed equals the saved tap (one random stream per seed; benchmark 2026-11-27). Every run writes a manifest under
runs/app/ (DLV-APP-02). The engine, stimuli, conditions and readouts are reached through core.runner's plug-ins."""
import gc
import json
import threading
import time
from collections import OrderedDict
from dataclasses import asdict, dataclass, field, replace

import numpy as np
import pandas as pd

from flytrap.app import layout
from flytrap.app.saved import wilson
from flytrap.connectome import populations
from flytrap.core import params, runner
from flytrap.core.config import CONNECTOME, ROOT

F1_FILE = ROOT / "experiments" / "ladder" / "calibration_m2_cva_fa.yaml"   # the F1 model, wiring alone (DEC-045)
RUNS = ROOT / "runs" / "app"
LESIONS = ("p1", "mal", "antenna")
SCENES = ("empty", "dot_right", "dot_left", "loom")                       # rendered in data/vision/ (DEC-046)
MAX_CACHED = 4      # built brains kept on the GPU: the four named flies under one brain state (round 14; was 2)
TABLES_CACHED = 2   # brain states whose condition-applied tables stay in memory (~0.35 GB each; round 14)
READOUT = "song_initiation"
MANIFEST_LEDGER = ("app.frame_ms", "app.quickrate_taps", "courtship.pre_tap_ms", "courtship.tap_window_ms")
GPU_LOCK = threading.Lock()
BACKEND = None   # set by use_backend(); the app never selects a device (engine/backends rule)

Cues = dict[str, float]          # cue population -> drive above rest (Hz); an absent cue is off


@dataclass(frozen=True)
class State:
    """The male's state: None dopamine gain = wiring alone; gaba_gain None = no change."""
    dopamine_gain: float | None = None
    octopamine_lesion: bool = False
    gaba_gain: float | None = None
    lesions: tuple[str, ...] = field(default_factory=tuple)
    scene: str | None = None

    def __post_init__(self):
        bad = [x for x in self.lesions if x not in LESIONS]
        if bad:
            raise ValueError(f"unknown lesion(s) {bad}; known: {LESIONS}")
        if self.scene is not None and self.scene not in SCENES:
            raise ValueError(f"unknown scene {self.scene!r}; known: {SCENES}")
        object.__setattr__(self, "lesions", tuple(sorted(set(self.lesions))))


def use_backend(backend) -> None:
    """The engine backend live runs use, chosen by the caller (scripts/app/serve.py or a test)."""
    global BACKEND
    BACKEND = backend


def _cues_module():
    return runner._plugin("cues")


def profile_for(cues: Cues):
    """The registered profile of the cue groups that are on: no_cue, or the cue combination (H1's profiles)."""
    mod = _cues_module()
    on = [g for g in params.get("profiles.cue_groups") if g in cues]
    return mod.PROFILES.get("no_cue") if not on else mod.PROFILES.get(mod.combination_name(on))


def modifications(state: State) -> list:
    """(label, condition, resolved value) for the F1 file's modifications, then the state's conditions."""
    entries = list(runner.load(F1_FILE)["modifications"])
    if state.dopamine_gain is not None:
        entries.append({"name": "edge_gain:mal->p1", "value": state.dopamine_gain})
    if state.octopamine_lesion:
        entries.append({"name": "lesion:octopamine"})
    if state.gaba_gain is not None:
        entries.append({"name": "transmitter_gain:gaba", "value": state.gaba_gain})
    entries += [{"name": f"lesion:{x}"} for x in state.lesions]
    library = runner._plugin("conditions").CONDITIONS
    return [(runner.label(e), library.get(e["name"]), library.get(e["name"]).resolve(e.get("value")))
            for e in entries]


class _Tables:
    neurons = edges = nt = None

    @classmethod
    def load(cls):
        if cls.neurons is None:
            cls.neurons, cls.edges = runner._plugin("build").load()
            cls.nt = pd.read_parquet(CONNECTOME / "neurons.parquet", columns=["consensus_nt"])["consensus_nt"] \
                .fillna("unknown").to_numpy()
        return cls


_APPLIED: OrderedDict = OrderedDict()


def applied_tables(state: State):
    """(neurons, edges, silenced, gap) with the state's modifications applied, kept for the last TABLES_CACHED brain
    states (round 14). Applying them to the 25.6M-edge table took ~6.5 s of every ~11 s build, though the result
    depends only on the brain state, not on the fly or the scene; the tables are only read afterwards."""
    key = replace(state, scene=None)
    if key in _APPLIED:
        _APPLIED.move_to_end(key)
        return _APPLIED[key]
    while len(_APPLIED) >= TABLES_CACHED:
        _APPLIED.popitem(last=False)
    t = _Tables.load()
    neurons, edges, silenced, _, _, gap = runner._apply(
        modifications(state), runner._plugin("conditions").CONDITIONS.get("baseline"), None, t.neurons, t.edges)
    _APPLIED[key] = (neurons, edges, silenced, gap)
    return _APPLIED[key]


class BrainCache:
    """Built brains keyed by (state, cue groups on, batch), least recently used first out. A brain carries the drives
    of its cue groups, so a change of cue set or state builds a new one (~10 s); a change of rate does not."""

    def __init__(self, max_cached: int = MAX_CACHED):
        self.max_cached, self._brains = max_cached, OrderedDict()
        self.building = False

    def keys(self) -> list:
        return list(self._brains)

    def clear(self) -> None:
        self._brains.clear()
        gc.collect()

    def get(self, state: State, cues: Cues, batch: int = 1):
        """(brain, rest and pre-tap rate per cue key, scene or None)."""
        profile = profile_for(cues)
        key = (state, profile.name, batch)
        if key in self._brains:
            self._brains.move_to_end(key)
            return self._brains[key]
        while len(self._brains) >= self.max_cached:
            self._brains.popitem(last=False)
        gc.collect()
        self.building = True
        try:
            entry = self._build(state, profile, cues, batch)
        finally:
            self.building = False
        self._brains[key] = entry
        return entry

    @staticmethod
    def _build(state: State, profile, cues: Cues, batch: int):
        t = _Tables.load()
        neurons, edges, silenced, gap = applied_tables(state)
        if BACKEND is None:
            raise RuntimeError("no engine backend: call live.use_backend(get_backend()) first")
        brain = runner._plugin("brain").make_brain(neurons, edges, silenced, engine="gpu", backend=BACKEND, gap=gap,
                                                   batch=batch)
        background = runner._plugin("ambient").background("ambient", t.neurons)
        plan = runner._plugin("tap").drive_profile(brain, profile, {p: cues[p] for p in profile.populations},
                                                   background)
        rest_pre = {k: (pre, tap - cues[k]) for k, (pre, tap) in plan.items()}   # (pre-tap rate, resting rate)
        scene = None
        if state.scene is not None:
            vision = runner._plugin("vision")
            scene = vision.load(state.scene, params.get("vision.gain_hz"))
            vision.add(brain, scene)
        return brain, rest_pre, scene


CACHE = BrainCache()

_P1_INPUTS: dict = {}


def p1_inputs(state: State) -> tuple[np.ndarray, np.ndarray]:
    """(push, brake): for every neuron, its synapses onto P1 per P1 neuron if it is excitatory (push) or inhibitory
    (brake), after the state's conditions; 0 for silenced neurons. Spike counts times these give the excitation and
    inhibition reaching P1 in a tap (dating page meters, design section 4). Kept per brain state."""
    key = replace(state, scene=None)
    if key not in _P1_INPUTS:
        neurons, edges, silenced, _ = applied_tables(state)
        p1 = layout_groups()["p1"]
        sign = np.zeros(len(neurons))
        sign[neurons.idx.to_numpy()] = neurons.sign.to_numpy()
        if len(silenced):
            sign[np.asarray(silenced)] = 0
        onto = edges[edges.post_idx.isin(p1)]
        w = np.bincount(onto.pre_idx.to_numpy(), weights=onto.weight.to_numpy(), minlength=len(neurons)) * sign / len(p1)
        _P1_INPUTS[key] = (np.maximum(w, 0), np.maximum(-w, 0))
    return _P1_INPUTS[key]


def _plan(rest_pre: dict, cues: Cues) -> dict:
    """Each cue key's (pre-tap, tap) rate for these cue rates, from the rest and pre-tap rates fixed at build."""
    return {k: (pre, rest + cues[k]) for k, (pre, rest) in rest_pre.items()}


def run_frames(brain, seed: int, plan: dict, pre_ms: float, window_ms: float, frame_ms: float, scene=None
               ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """tap.tap in frame_ms slices: (frames (F, batch, n), pre-tap counts, window counts). Slicing a run does not
    change it; the window plays frame_ms / vision.frame_ms scene frames per slice."""
    vision = runner._plugin("vision") if scene is not None else None

    def counts():
        return np.atleast_2d(np.array(brain.spike_counts(), copy=True))

    brain.new_trial(seed)
    if scene is not None:
        vision.check_timing()
        brain.set_rate(vision.KEY, 0.0)
    for key, (pre, _) in plan.items():
        brain.set_rate(key, pre)
    frames, last = [], 0
    for _ in range(round(pre_ms / frame_ms)):
        brain.run(frame_ms)
        c = counts()
        frames.append(c - last)
        last = c
    before = last if not isinstance(last, int) else counts()
    for key, (_, tap_hz) in plan.items():
        brain.set_rate(key, tap_hz)
    rates = scene.rates() if scene is not None else None
    per = round(frame_ms / scene.frame_ms) if scene is not None else 0
    f = 0
    for _ in range(round(window_ms / frame_ms)):
        if scene is None:
            brain.run(frame_ms)
        else:
            for _ in range(per):
                brain.set_rate(vision.KEY, rates[f])
                brain.run(scene.frame_ms)
                f += 1
        c = counts()
        frames.append(c - last)
        last = c
    return np.stack(frames).astype(np.int32), before, last - before


def _manifest(kind: str, state: State, cues: Cues, seeds: list[int], engine: str, summary: dict) -> str:
    RUNS.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S") + f"-{time.perf_counter_ns() % 1_000_000:06d}"
    path = RUNS / f"{stamp}-{kind}.json"
    ledger = {name: params.get(name) for name in MANIFEST_LEDGER}
    if state.scene is not None:
        ledger["vision.gain_hz"] = params.get("vision.gain_hz")
    if state.dopamine_gain is not None:
        ledger["dopamine.fitted_gain"] = params.get("dopamine.fitted_gain")
    body = {"kind": kind, "decision": "DEC-047", "model_file": F1_FILE.relative_to(ROOT).as_posix(),
            "conditions": [m[0] for m in modifications(state)], "ledger": ledger,
            "state": asdict(state), "cues": cues, "seeds": seeds, "readout": READOUT,
            "engine": engine, "git": runner._git_state(), "summary": summary,
            "time": time.strftime("%Y-%m-%dT%H:%M:%S")}
    path.write_text(json.dumps(body, indent=1), encoding="utf-8")
    return str(path)


def _group_series(frames: np.ndarray) -> dict:
    return {g: frames[:, np.asarray(idx, dtype=np.int64)].sum(axis=1).astype(int).tolist()
            for g, idx in layout_groups().items()}


_GROUPS: dict | None = None


def layout_groups() -> dict:
    global _GROUPS
    if _GROUPS is None:
        _GROUPS = {g: np.asarray(populations.indices(g)) for g in layout.GROUPS}
    return _GROUPS


_NT_ONEHOT: tuple | None = None


def _transmitter_series(frames: np.ndarray) -> dict:
    """Spikes per frame summed by each neuron's consensus transmitter. One integer matrix product with a one-hot
    table (round 14) in place of a boolean column copy per transmitter; the same integer sums."""
    global _NT_ONEHOT
    if _NT_ONEHOT is None:
        nt = _Tables.load().nt
        names, codes = np.unique(nt, return_inverse=True)
        onehot = np.zeros((len(nt), len(names)), dtype=np.int64)
        onehot[np.arange(len(nt)), codes] = 1
        _NT_ONEHOT = (names, onehot)
    names, onehot = _NT_ONEHOT
    sums = frames.astype(np.int64) @ onehot
    return {str(t): sums[:, i].astype(int).tolist() for i, t in enumerate(names)}


def encounter(state: State, cues: Cues, seed: int) -> dict:
    """One tap at ``seed``: frames of per-neuron counts (non-zero only), group and transmitter series, the readout."""
    pre_ms, window_ms = params.get("courtship.pre_tap_ms"), params.get("courtship.tap_window_ms")
    frame_ms = params.get("app.frame_ms")
    with GPU_LOCK:
        brain, rest_pre, scene = CACHE.get(state, cues, batch=1)
        frames, before, window = run_frames(brain, seed, _plan(rest_pre, cues), pre_ms, window_ms, frame_ms, scene)
    frames, before, window = frames[:, 0, :], before[0], window[0]
    read = runner._plugin("readouts").READOUTS.get(READOUT).read(window, before)
    yes = None if np.isnan(read["yes"]) else float(read["yes"])
    n_pre = round(pre_ms / frame_ms)
    song = frames[n_pre:, np.asarray(layout_groups()["song_dn"], dtype=np.int64)].sum(axis=1)
    onset = int(np.argmax(song > 0)) * frame_ms if song.any() else None
    f_idx, n_idx = np.nonzero(frames)
    out = {"frames": {"frame": f_idx.tolist(), "neuron": n_idx.tolist(), "count": frames[f_idx, n_idx].tolist()},
           "frame_ms": frame_ms, "pre_frames": n_pre, "n_frames": len(frames),
           "groups": _group_series(frames),
           "transmitters": _transmitter_series(frames),
           "yes": yes, "already_singing": bool(read["already_singing"]), "song_onset_ms": onset,
           "p1_spikes": int(read["p1_spikes"]), "song_spikes": int(read["song_dn_spikes"]),
           "window_spikes": int(window.sum()), "seed": seed}
    out["manifest"] = _manifest("encounter", state, cues, [seed], brain.engine_label,
                                {k: out[k] for k in ("yes", "already_singing", "song_onset_ms", "p1_spikes",
                                                     "song_spikes", "window_spikes")})
    return out


def quick_rate(state: State, cues: Cues, n: int | None = None, first_seed: int = 0) -> dict:
    """A live yes rate over n taps (one GPU batch); the cache is emptied first so a batch-n brain fits."""
    n = n or params.get("app.quickrate_taps")
    pre_ms, window_ms = params.get("courtship.pre_tap_ms"), params.get("courtship.tap_window_ms")
    with GPU_LOCK:
        CACHE.clear()
        builder = BrainCache(max_cached=1)
        brain, rest_pre, scene = builder.get(state, cues, batch=n)
        tap = runner._plugin("tap")
        window, before = tap.tap(brain, first_seed, _plan(rest_pre, cues), pre_ms, scene=scene)
        readout = runner._plugin("readouts").READOUTS.get(READOUT)
        reads = [readout.read(window[b], before[b]) for b in range(n)]
        label = brain.engine_label
        builder.clear()
        del brain
    decided = [r["yes"] for r in reads if not np.isnan(r["yes"])]
    k, m = int(sum(decided)), len(decided)
    lo, hi = wilson(k, m) if m else (None, None)
    out = {"n": m, "yes": k / m if m else None, "ci_low": lo, "ci_high": hi, "already_singing": n - m,
           "seeds": [first_seed, first_seed + n - 1]}
    out["manifest"] = _manifest("quickrate", state, cues, list(range(first_seed, first_seed + n)), label, dict(out))
    return out
