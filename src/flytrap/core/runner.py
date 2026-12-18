"""Frozen experiment files, the runner and run manifests (SYS-DESIGN-01).

An experiment is a YAML file naming its conditions, cue profiles, sweep points, seeds, engine and readout, and
optionally the ``modifications`` adopted at calibration (DEC-012): declared changes applied before every condition, so
each row is still "model + one change" and its ``model`` column says which model ran; and optionally a ``background``
(stimuli.ambient: ``none``, the default, or the resting receptor neurons, STIM-AMBIENT-01), which is input, not a brain
change, and leads the model label. Optionally ``scenes`` (stimuli.vision; DEC-027, DEC-046): a list of saved visual
scenes, each
``{name, gain_hz}``, run as a further loop beside the sweep points; input too, so rows gain ``scene`` and
``scene_gain_hz`` columns and the model label is unchanged. Each tap starts with ``courtship.pre_tap_ms`` of the cues at rest, then the window;
the readout sees both periods' spikes. Its SHA-256 is frozen in
experiments/FROZEN.yaml (keyed by the path relative to that folder) before its first run; a run refuses a file that
isn't frozen or has changed since, and hashes and parses the same bytes.

The calibration/test split (core.split, ISS-006) guards every run: any brain change (a condition other than the
controls, or any modification) needs the split frozen beside the experiments; conditions only the held-out test set
uses run only in the test experiments the split names, whose results are never overwritten. Every ledger value and
rate a run needs is resolved, and every condition applied once, before any network is built, so a bad condition
fails first. Each run writes results.parquet (one row per tap; ``condition`` is the name plus any value) and
manifest.json (digest, git HEAD and whether the tree was clean, the tables' fingerprints, engine settings,
conditions with their citations and logs, profile rates, the background's drives and sources, the pre-tap period,
every drive's measured against requested window rate per cell (ISS-016), every declared non-sensory drive, the readout
and the whole ledger's values). It refuses to overwrite earlier results unless told to.

``batch`` (gpu engine only) runs a cell's consecutive seeds several taps at a time. Each tap keeps its own seed's
random stream, so the rows equal those of ``batch=1``; a last chunk shorter than the batch still runs whole and its
extra taps are dropped. The manifest records the batch.

core imports nothing else in flytrap: the plug-in modules are loaded by name with importlib.
"""
import hashlib
import importlib
import json
import logging
import re
import subprocess
import time
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from flytrap.core import _yaml, params

_progress = logging.getLogger(__name__)   # progress: one line per finished cell (scripts may show it)
from flytrap.core import split as split_rules
from flytrap.core.config import ROOT

EXPERIMENTS = ROOT / "experiments"
FROZEN = EXPERIMENTS / "FROZEN.yaml"
KEYS = {"name", "conditions", "profiles", "sweep_points", "seeds", "engine", "readout"}
OPTIONAL = {"modifications", "background", "retest_of", "decision", "scenes"}
DECISION_ID = re.compile(r"DEC-\d{3}")
NO_BACKGROUND = "none"
WIRING = "wiring"                  # the model column of rows run without modifications
ENGINES = ("brian2", "gpu")
SWEEP_POINTS = (None, 0, 1)        # None: measured rates; 0 / 1: the low / high end of each sweep
PLUGINS = {"conditions": "flytrap.conditions", "cues": "flytrap.stimuli.cues", "tap": "flytrap.stimuli.tap",
           "ambient": "flytrap.stimuli.ambient", "vision": "flytrap.stimuli.vision",
           "readouts": "flytrap.readouts", "brain": "flytrap.engine.brain", "build": "flytrap.connectome.build"}


def label(condition: dict) -> str:
    """A condition's row label: its name, plus its value when it has one (e.g. edge_gain:mal->p1=0.5)."""
    value = condition.get("value")
    return condition["name"] if value is None else f"{condition['name']}={value}"


def _sweep_point_ok(point) -> bool:
    return point is None or (type(point) is int and point in SWEEP_POINTS)


def _parse(raw: bytes, name: str) -> dict:
    spec = _yaml.loads(raw.decode("utf-8"), name)
    missing, unknown = KEYS - set(spec), set(spec) - KEYS - OPTIONAL
    if missing or unknown:
        raise ValueError(f"{name}: missing {sorted(missing)}, unknown {sorted(unknown)}")
    if ("retest_of" in spec) != ("decision" in spec):
        raise ValueError(f"{name}: retest_of and decision come together (a retest names the decision that allows it)")
    if "decision" in spec and not (isinstance(spec["decision"], str) and DECISION_ID.fullmatch(spec["decision"])):
        raise ValueError(f"{name}: decision must be a DEC ID such as DEC-040; got {spec['decision']!r}")
    if "retest_of" in spec and not isinstance(spec["retest_of"], str):
        raise ValueError(f"{name}: retest_of names one test experiment file; got {spec['retest_of']!r}")
    spec.setdefault("background", NO_BACKGROUND)
    mods = spec.setdefault("modifications", [])
    if not isinstance(mods, list) or not all(isinstance(m, dict) and "name" in m for m in mods):
        raise ValueError(f"{name}: modifications must be a list of conditions ({{name, value}})")
    mod_labels = [label(m) for m in mods]
    if len(set(mod_labels)) != len(mod_labels):
        raise ValueError(f"duplicate modifications: {mod_labels}")
    if spec["engine"] not in ENGINES:
        raise ValueError(f"engine {spec['engine']!r}; use one of {ENGINES}")
    points = spec["sweep_points"]
    if not points or not all(map(_sweep_point_ok, points)) or len(set(points)) != len(points):
        raise ValueError(f"sweep_points must be a non-empty list of distinct values from {SWEEP_POINTS}; got {points}")
    if len(set(spec["profiles"])) != len(spec["profiles"]):
        raise ValueError(f"duplicate profiles: {spec['profiles']}")
    labels = [label(c) for c in spec["conditions"]]
    if len(set(labels)) != len(labels):
        raise ValueError(f"duplicate conditions (same name and value): {labels}")
    scenes = spec.get("scenes")
    if scenes is not None:
        if not isinstance(scenes, list) or not scenes or not all(isinstance(s, dict) and "name" in s and
                                                                 set(s) <= {"name", "gain_hz"} for s in scenes):
            raise ValueError(f"{name}: scenes must be a non-empty list of {{name, gain_hz}}")
        keys = [(s["name"], s.get("gain_hz")) for s in scenes]
        if len(set(keys)) != len(keys):
            raise ValueError(f"{name}: duplicate scenes {keys}")
    seeds = spec["seeds"]
    if set(seeds) != {"start", "n"} or not all(type(v) is int for v in seeds.values()) or seeds["n"] < 1:
        raise ValueError(f"seeds needs integer start and n >= 1; got {seeds}")
    return spec


def load(path) -> dict:
    return _parse(Path(path).read_bytes(), Path(path).name)


def digest(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _frozen(frozen_file: Path) -> dict:
    return (_yaml.load(frozen_file) or {}) if frozen_file.exists() else {}


def _key(path, frozen_file: Path) -> str:
    """The file's path relative to the folder holding the frozen list, so same-named files in subfolders differ."""
    path = Path(path).resolve()
    try:
        return path.relative_to(Path(frozen_file).resolve().parent).as_posix()
    except ValueError:
        return path.as_posix()


def frozen_digest(path, frozen_file: Path = FROZEN) -> str | None:
    return _frozen(Path(frozen_file)).get(_key(path, frozen_file))


def freeze(path, frozen_file: Path = FROZEN) -> None:
    """Record the experiment's (or the split's) digest. A file is frozen once; a changed design is a new file."""
    frozen_file = Path(frozen_file)
    is_split = Path(path).resolve() == split_file(frozen_file).resolve()
    split_rules.load(path) if is_split else load(path)
    table = _frozen(frozen_file)
    key = _key(path, frozen_file)
    if key in table:
        raise ValueError(f"{key} is already frozen; save a changed design under a new name")
    table[key] = digest(path)
    frozen_file.parent.mkdir(parents=True, exist_ok=True)
    frozen_file.write_text(yaml.safe_dump(table, sort_keys=True), encoding="utf-8")


def check_frozen(path, frozen_file: Path = FROZEN, raw: bytes | None = None) -> str:
    """Refuse an unfrozen or changed file; return the digest of the bytes checked (read from ``path`` if not given)."""
    raw = Path(path).read_bytes() if raw is None else raw
    recorded, actual = frozen_digest(path, frozen_file), hashlib.sha256(raw).hexdigest()
    if recorded is None:
        raise RuntimeError(f"{_key(path, frozen_file)} is not frozen; freeze it before its first run")
    if recorded != actual:
        raise RuntimeError(f"{_key(path, frozen_file)} changed after freezing")
    return actual


def split_file(frozen_file: Path = FROZEN) -> Path:
    """The split lives beside the frozen list it is frozen in."""
    return Path(frozen_file).parent / "split.yaml"


def held_out_runs_file(frozen_file: Path = FROZEN) -> Path:
    """The record of held-out test runs (file -> digest, output folder, git HEAD), beside the frozen list."""
    return Path(frozen_file).parent / "TEST_RUNS.yaml"


def _retest(spec: dict, path, frozen_file: Path, split: dict, held: list) -> bool:
    """A post-test-set retest (ISS-029): its frozen file names the test experiment it repeats (``retest_of``) and the
    decision that allows it; the target must be one of the split's test experiments, must already have run, and must
    itself use every held-out condition the retest uses. A retest is then a test experiment: it runs once."""
    key, target = _key(path, frozen_file), spec["retest_of"]
    if target not in split["test"]["experiments"]:
        raise RuntimeError(f"{key}: retest_of {target} is not a test experiment of the split")
    if target not in _frozen(held_out_runs_file(frozen_file)):
        raise RuntimeError(f"{key}: {target} has not run; a retest repeats a test that ran")
    target_path = Path(frozen_file).parent / target
    check_frozen(target_path, frozen_file)
    missing = sorted(set(held) - {label(c) for c in load(target_path)["conditions"]})
    if missing:
        raise RuntimeError(f"{key}: held-out {missing} not in {target}; a retest uses only its target's conditions")
    return True


def guard(spec: dict, path, frozen_file: Path = FROZEN) -> bool:
    """Refuse a run the split doesn't allow; return whether this is one of the held-out test experiments."""
    entries = spec["conditions"] + spec.get("modifications", [])
    changes = sorted({e["name"] for e in entries} - set(split_rules.CONTROLS))
    rules = split_file(frozen_file)
    if not changes:                    # controls run before the split exists; a named test file still runs once
        return rules.exists() and _key(path, frozen_file) in split_rules.load(rules)["test"]["experiments"]
    if not rules.exists():
        raise RuntimeError(f"{changes} change the brain; freeze the calibration/test split ({rules.name}) first")
    check_frozen(rules, frozen_file)
    split = split_rules.load(rules)
    is_test = _key(path, frozen_file) in split["test"]["experiments"]
    held = sorted({label(e) for e in entries} & split_rules.held_out_conditions(split))
    if "retest_of" in spec:
        is_test = _retest(spec, path, frozen_file, split, held)
    if held and not is_test:
        raise RuntimeError(f"{held} belong to the held-out test set; they run only in {split['test']['experiments']}")
    return is_test


def model_label(spec: dict) -> str:
    background = [] if spec["background"] == NO_BACKGROUND else [spec["background"]]
    return "+".join(background + [label(m) for m in spec["modifications"]]) or WIRING


def _apply(modifications: list, condition, value, neurons, edges):
    """Apply the adopted modifications in order, then the condition; lesions accumulate. At most one of them may add
    electrical synapses (a gap table, ENG-GAP-01), which is passed to the engine."""
    silenced, logs, gaps = [], [], []
    for _, mod, mod_value in modifications:
        applied = mod.apply(neurons, edges, mod_value)
        neurons, edges = applied.neurons, applied.edges
        silenced.append(applied.silenced)
        logs.append(applied.log)
        gaps.append(getattr(applied, "gap", None))
    applied = condition.apply(neurons, edges, value)
    silenced.append(applied.silenced)
    gaps = [g for g in gaps + [getattr(applied, "gap", None)] if g is not None]
    if len(gaps) > 1:
        raise ValueError("more than one modification adds a gap table; only one set of electrical synapses is allowed")
    return (applied.neurons, applied.edges, np.unique(np.concatenate(silenced)).astype(np.int64), applied.log, logs,
            gaps[0] if gaps else None)


def _plugin(key: str):
    return importlib.import_module(PLUGINS[key])


def _git(*args) -> str | None:
    try:
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def _git_state() -> dict:
    """HEAD and whether the working tree was clean; a dirty run used files that aren't in that commit."""
    status = _git("status", "--porcelain")
    return {"head": _git("rev-parse", "HEAD"), "clean": None if status is None else status == ""}


def fingerprint(table: pd.DataFrame) -> dict:
    """Rows, columns and a SHA-256 of the contents, so the manifest names the tables that ran."""
    hashed = pd.util.hash_pandas_object(table, index=False).to_numpy()
    return {"rows": len(table), "columns": list(table.columns), "sha256": hashlib.sha256(hashed.tobytes()).hexdigest()}


def _plan(spec: dict, neurons: pd.DataFrame, edges: pd.DataFrame):
    """Everything the run needs, resolved before any network exists: ledger values, rates, plug-ins, and each
    condition applied once to the tables (the copy discarded) so a bad condition fails before the first build."""
    library = _plugin("conditions").CONDITIONS
    resolved, modifications = [], []
    for entry in spec["modifications"]:
        mod = library.get(entry["name"])
        modifications.append((label(entry), mod, mod.resolve(entry.get("value"))))
    for entry in spec["conditions"]:
        condition = library.get(entry["name"])
        resolved.append((label(entry), condition, condition.resolve(entry.get("value"))))
    cues = _plugin("cues")
    profiles = {name: cues.PROFILES.get(name) for name in spec["profiles"]}
    rates = {name: {point: {pop: cues.rate_for(pop, point) for pop in profile.populations}
                    for point in spec["sweep_points"]}
             for name, profile in profiles.items()}
    readout = _plugin("readouts").READOUTS.get(spec["readout"])
    background = _plugin("ambient").background(spec["background"], neurons)
    pre_tap_ms = params.get("courtship.pre_tap_ms")
    scenes = [_plugin("vision").load(s["name"], s.get("gain_hz")) for s in spec["scenes"]] if "scenes" in spec         else [None]
    for _, condition, value in resolved:
        _apply(modifications, condition, value, neurons, edges)
    return resolved, modifications, profiles, rates, readout, background, pre_tap_ms, scenes


def _measured(brain, window_spikes: dict, n_taps: int, window_ms: float, requested: dict | None = None
              ) -> list[dict]:
    """Each drive's requested window rate against the rate its neurons fired at, over the cell's taps (ISS-016).
    ``requested`` overrides a drive's requested rate (a scene's mean over its frames)."""
    requested = requested or {}
    return [{"key": key, "n": len(d["idx"]), "requested_hz": requested.get(key, d["rate_hz"]),
             "measured_hz": window_spikes[key] / (len(d["idx"]) * n_taps * window_ms / 1000)}
            for key, d in brain.drives.items()]


def run(path, out_dir, neurons: pd.DataFrame | None = None, edges: pd.DataFrame | None = None,
        frozen_file: Path = FROZEN, target: str | None = "cython", backend=None, overwrite: bool = False,
        batch: int = 1) -> pd.DataFrame:
    """Run every condition x profile x sweep point x seed of a frozen experiment; write results and a manifest.
    ``batch``: taps simulated together (gpu engine only); the rows don't depend on it."""
    git = _git_state()                 # before this run writes anything
    raw = Path(path).read_bytes()
    file_digest = check_frozen(path, frozen_file, raw)
    spec = _parse(raw, Path(path).name)
    is_test = guard(spec, path, frozen_file)
    key, runs_file = _key(path, frozen_file), held_out_runs_file(frozen_file)
    if is_test and key in _frozen(runs_file):
        raise FileExistsError(f"{key} already ran (see {runs_file.name}); the held-out test runs once")
    out_dir = Path(out_dir)
    if (out_dir / "results.parquet").exists() and (is_test or not overwrite):
        raise FileExistsError(f"{out_dir} already holds results; " + ("the held-out test runs once" if is_test else
                              "pass overwrite=True or choose another folder"))
    if neurons is None or edges is None:
        neurons, edges = _plugin("build").load()
    resolved, modifications, profiles, rates, readout, background, pre_tap_ms, scenes = _plan(spec, neurons, edges)
    model = model_label(spec)
    vision = _plugin("vision")
    tap, make_brain = _plugin("tap"), _plugin("brain").make_brain
    seeds = range(spec["seeds"]["start"], spec["seeds"]["start"] + spec["seeds"]["n"])
    window_ms = params.get("courtship.tap_window_ms")
    rows, condition_logs, declared, ran_on, measured = [], [], [], set(), []
    n_cells = len(resolved) * len(profiles) * len(spec["sweep_points"]) * len(scenes)
    done, t0 = 0, time.monotonic()
    _progress.info("%s: %d cells x %d taps, batch %d", spec["name"], n_cells, len(seeds), batch)
    for row_label, condition, value in resolved:
        cond_neurons, cond_edges, silenced, log, mod_logs, gap = _apply(modifications, condition, value, neurons,
                                                                        edges)
        condition_logs.append({"label": row_label, "name": condition.name, "citation": condition.citation,
                               "value": value, "log": log, "modification_logs": mod_logs})
        for name, profile in profiles.items():
            for point, scene in ((pt, sc) for pt in spec["sweep_points"] for sc in scenes):
                brain = make_brain(cond_neurons, cond_edges, silenced, engine=spec["engine"],
                                   target=target, backend=backend, gap=gap, batch=batch)
                ran_on.add(brain.engine_label)
                cues = tap.drive_profile(brain, profile, rates[name][point], background)
                if scene is not None:
                    vision.add(brain, scene)
                on_screen = {} if scene is None else {"scene": scene.label, "scene_gain_hz": scene.gain_hz}
                declared += [{"condition": row_label, "profile": name, "sweep_point": point, **on_screen, **d}
                             for d in brain.declared]
                window_spikes = dict.fromkeys(brain.drives, 0)
                for first in range(seeds.start, seeds.stop, batch):
                    counts, pre_counts = tap.tap(brain, first, cues, pre_tap_ms, scene=scene)
                    counts = np.atleast_2d(counts)             # one row per tap of the chunk
                    pre_counts = None if pre_counts is None else np.atleast_2d(pre_counts)
                    for b, seed in enumerate(range(first, min(first + batch, seeds.stop))):
                        for drive_key, d in brain.drives.items():
                            window_spikes[drive_key] += int(counts[b, d["idx"]].sum())
                        rows.append({"model": model, "condition": row_label, "profile": name, "sweep_point": point,
                                     **on_screen, "seed": seed,
                                     **readout.read(counts[b], None if pre_counts is None else pre_counts[b])})
                requested = {} if scene is None else {vision.KEY: scene.mean_rate_hz()}
                measured += [{"condition": row_label, "profile": name, "sweep_point": point, **on_screen, **m}
                             for m in _measured(brain, window_spikes, len(seeds), window_ms, requested)]
                done += 1
                elapsed = time.monotonic() - t0
                _progress.info("%s: cell %d/%d done (%s, %s, point %s), %.0f s elapsed, about %.0f s left",
                               spec["name"], done, n_cells, row_label, name, point, elapsed,
                               elapsed / done * (n_cells - done))
    table = pd.DataFrame(rows)
    out_dir.mkdir(parents=True, exist_ok=True)
    table.to_parquet(out_dir / "results.parquet")
    manifest = {
        "experiment": spec["name"], "file": _key(path, frozen_file), "digest": file_digest, "git": git,
        "tables": {"neurons": fingerprint(neurons), "edges": fingerprint(edges)},
        "engine": {"name": spec["engine"], "target": target if spec["engine"] == "brian2" else None,
                   "backend": None if backend is None else type(backend).__name__, "ran_on": sorted(ran_on),
                   "batch": batch},
        "seeds": spec["seeds"], "sweep_points": spec["sweep_points"], "test_experiment": is_test,
        "retest_of": spec.get("retest_of"), "decision": spec.get("decision"),
        "model": model, "modifications": [{"label": lbl, "name": mod.name, "citation": mod.citation, "value": val}
                                          for lbl, mod, val in modifications],
        "conditions": condition_logs,
        "profiles": {name: {"populations": list(p.populations), "citation": p.citation,
                            "rates": {str(point): r for point, r in rates[name].items()}}
                     for name, p in profiles.items()},
        "background": {"name": spec["background"],
                       "drives": [{"key": d.key, "n": len(d.idx), "rate_hz": d.rate_hz, "source": d.source}
                                  for d in background],
                       "uncovered": [] if spec["background"] == NO_BACKGROUND else
                       _plugin("ambient").uncovered(neurons)},
        "pre_tap_ms": pre_tap_ms, "pre_tap_rates_hz": {pop: _plugin("cues").pre_tap_rate_for(pop) for name in profiles
                      for pop in profiles[name].populations if _plugin("cues").pre_tap_rate_for(pop)},
        "measured_rates": measured,
        "declared_drives": declared,
        "readout": {"name": readout.name, "citation": readout.citation},
        "scenes": [] if scenes == [None] else [{"label": s.label, "name": s.name, "gain_hz": s.gain_hz,
                                                "digest": s.digest, "n_cells": len(s.idx),
                                                "mean_rate_hz": s.mean_rate_hz(), "citation": vision.CITATION}
                                               for s in scenes],
        "ledger": {name: entry.get("value") for name, entry in params.entries()},
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=1, default=str), encoding="utf-8")
    if is_test:                        # recorded only once results exist, so a crashed run can be started again
        runs = _frozen(runs_file)
        runs[key] = {"digest": file_digest, "out_dir": out_dir.resolve().as_posix(), "git": git["head"]}
        runs_file.write_text(yaml.safe_dump(runs, sort_keys=True), encoding="utf-8")
    return table
