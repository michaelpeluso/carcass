"""Which cell types carry the dot's suppression of song onto pIP10/pMP2 (DEC-046 follow-up). Descriptive, post-test-set
(DEC-032); reported, never scored.

Same model, profile, scene and seeds as the held-out file's virgin-female cells (test_vision_da and test_vision,
read but not run through the runner, so TEST_RUNS.yaml is untouched): virgin female at sweep point 1, dot_right at
the file's gain against the empty scene, seeds 0-199. Drive = weight x presynaptic sign x extra spikes per tap
(dot mean minus empty mean, over every tap; analysis.routes.drive_by_type), into the song neurons and then one hop
back into the strongest inhibitory types.

    .venv/Scripts/python scripts/vision/dot_trace.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts" / "c2"))
from flytrap.analysis import routes  # noqa: E402
from flytrap.connectome import populations  # noqa: E402
from flytrap.core import params, runner  # noqa: E402
from flytrap.engine.backends import get_backend  # noqa: E402
from run_ladder import GPU_BATCH, LADDER  # noqa: E402

OUT = ROOT / "runs" / "vision" / "dot_trace"   # copy to results/vision/dot_trace/ to keep
FILES = {"dopamine state (scored)": "test_vision_da", "wiring alone": "test_vision"}
PROFILE, POINT = "virgin_female", 1
TOP, HOP = 12, 4


def taps(spec, neurons, edges, backend, scene_name):
    """Window and pre-tap spikes per tap, per neuron, for the profile at POINT with one of the file's scenes."""
    resolved, modifications, profiles, rates, readout, background, pre_tap_ms, scenes = runner._plan(
        spec, neurons, edges)
    _, condition, value = resolved[0]
    cond_neurons, cond_edges, silenced, _, mod_logs, gap = runner._apply(modifications, condition, value, neurons,
                                                                         edges)
    scene = next(s for s in scenes if s.name == scene_name)
    tap, vision = runner._plugin("tap"), runner._plugin("vision")
    brain = runner._plugin("brain").make_brain(cond_neurons, cond_edges, silenced, engine="gpu", backend=backend,
                                               gap=gap, batch=GPU_BATCH)
    cues = tap.drive_profile(brain, profiles[PROFILE], rates[PROFILE][POINT], background)
    vision.add(brain, scene)
    seeds = range(spec["seeds"]["start"], spec["seeds"]["start"] + spec["seeds"]["n"])
    window, yes = [], []
    for first in range(seeds.start, seeds.stop, GPU_BATCH):
        counts, pre = tap.tap(brain, first, cues, pre_tap_ms, scene=scene)
        n = min(GPU_BATCH, seeds.stop - first)
        counts, pre = np.atleast_2d(counts)[:n], np.atleast_2d(pre)[:n]
        window.append(counts)
        yes += [readout.read(counts[b], pre[b])["yes"] for b in range(n)]
    return np.concatenate(window), np.array(yes, dtype=float), cond_neurons, cond_edges, mod_logs, scene.label


def trace(name: str, backend) -> dict:
    spec = runner.load(LADDER / f"{name}.yaml")
    neurons, edges = runner._plugin("build").load()
    out = {}
    for scene_name in ("empty", "dot_right"):
        w, yes, cn, ce, logs, label = taps(spec, neurons, edges, backend, scene_name)
        out[scene_name] = {"window": w, "yes": yes, "label": label}
    extra = out["dot_right"]["window"].mean(0) - out["empty"]["window"].mean(0)
    song = populations.indices("song_dn")
    first = routes.drive_by_type(cn, ce, extra, song)
    hops = {}
    for row in first[first["drive"] < 0].head(HOP).to_dict("records"):
        idx = cn.loc[cn["type"] == row["type"], "idx"].to_numpy()
        hops[row["type"]] = {"extra_spikes": float(extra[idx].sum()),
                             "top": routes.drive_by_type(cn, ce, extra, idx).head(TOP).to_dict("records")}
    # Two hops back along the main route: into the strongest excitatory driver of the strongest inhibitory type.
    top_inhibitor = next(iter(hops))
    driver = next(r["type"] for r in hops[top_inhibitor]["top"] if r["drive"] > 0)
    idx = cn.loc[cn["type"] == driver, "idx"].to_numpy()
    second = {"via": top_inhibitor, "type": driver, "extra_spikes": float(extra[idx].sum()),
              "top": routes.drive_by_type(cn, ce, extra, idx).head(TOP).to_dict("records")}
    per_type = pd.Series(extra[cn["idx"].to_numpy()], index=cn["type"].to_numpy()).groupby(level=0).sum()
    changed = per_type.reindex(per_type.abs().sort_values(ascending=False).index).head(TOP)
    rate = lambda y: float(np.nanmean(y))  # noqa: E731  (yes rate over decided taps)
    return {"file": name, "modifications": logs, "profile": PROFILE, "sweep_point": POINT,
            "scenes": {k: v["label"] for k, v in out.items()},
            "yes_rate": {k: rate(v["yes"]) for k, v in out.items()},
            "song_spikes": {k: float(v["window"][:, song].sum(1).mean()) for k, v in out.items()},
            "p1_spikes": {k: float(v["window"][:, populations.indices("p1")].sum(1).mean()) for k, v in out.items()},
            "into_song": first.head(TOP).to_dict("records"), "hops": hops, "second_hop": second,
            "most_changed": [{"type": t, "extra_spikes": float(v)} for t, v in changed.items()]}


def table(rows) -> list[str]:
    lines = ["| type | sign | drive |", "|---|---|---|"]
    return lines + [f"| {r['type']} | {r['sign']:+d} | {r['drive']:.1f} |" for r in rows]


def report(results: dict, git: dict) -> str:
    lines = ["# What carries the dot's suppression of song (DEC-046 follow-up; descriptive, post-test-set DEC-032)", "",
             f"Virgin female, sweep point {POINT}, dot_right against empty, seeds 0-199, the held-out file's model and "
             "scene (not run through the runner; TEST_RUNS.yaml untouched). Drive = weight x presynaptic sign x extra "
             "spikes per tap (dot minus empty, every tap).", ""]
    for label, r in results.items():
        y, s, p = r["yes_rate"], r["song_spikes"], r["p1_spikes"]
        lines += [f"## {label} ({r['file']})", "",
                  f"Yes rate {y['empty']:.3f} -> {y['dot_right']:.3f}; song-neuron spikes per tap "
                  f"{s['empty']:.2f} -> {s['dot_right']:.2f}; P1 spikes {p['empty']:.1f} -> {p['dot_right']:.1f}.", "",
                  "### Into pIP10/pMP2, by presynaptic type", ""] + table(r["into_song"]) + [""]
        for t, h in r["hops"].items():
            lines += [f"### One hop back: into {t} (extra spikes {h['extra_spikes']:+.1f} per tap)", ""]
            lines += table(h["top"]) + [""]
        h = r["second_hop"]
        lines += [f"### Two hops back: into {h['type']}, {h['via']}'s strongest excitatory driver (extra spikes "
                  f"{h['extra_spikes']:+.1f} per tap)", ""] + table(h["top"]) + [""]
        lines += ["### Types whose spikes changed most (summed per tap)", "", "| type | extra spikes |", "|---|---|"]
        lines += [f"| {m['type']} | {m['extra_spikes']:+.1f} |" for m in r["most_changed"]] + [""]
    lines.append(f"Run at `{git['head'][:7]}`" + ("" if git["clean"] else " with uncommitted changes") + ".")
    return "\n".join(lines) + "\n"


def main():
    git = runner._git_state()
    backend = get_backend()
    results = {label: trace(name, backend) for label, name in FILES.items()}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "dot_trace.json").write_text(json.dumps({"git": git, "results": results}, indent=1, default=float),
                                        encoding="utf-8")
    text = report(results, git)
    (OUT / "dot_trace.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
