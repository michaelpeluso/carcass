"""Run the pretrained eye model (flyvis, Lappalainen et al. 2024) offline on the study's scenes and save its output
as data (DEC-027, DEC-046; scaffolds C14, C15; STIM-VISION-01). The only torch user outside engine/backends/.

    .venv/Scripts/python scripts/vision/flyvis_scene.py --check     # DSI test on models 000-009 -> data/vision/dsi.json
    .venv/Scripts/python scripts/vision/flyvis_scene.py             # every scene -> data/vision/<scene>/
    .venv/Scripts/python scripts/vision/flyvis_scene.py --frontal-centre       # the frontal centres (C15d) to set
    .venv/Scripts/python scripts/vision/flyvis_scene.py --patch frontal --scenes dot_right dot_left loom bar_right
                                                                    # -> data/vision/<scene>_front/ (DEC-048)

Frontal patch (C15d, DEC-048): each eye's centre moved forward (vision.patch_centre_hex_frontal, from frontal_centre)
so every frontmost labelled equatorial column keeps its six neighbours inside flyvis's patch; scenes rendered on it
carry a _front suffix and "patch": "frontal" in their manifest, and stimuli.vision places cells with that patch's
columns table. bar_right: Klapoetke et al. 2017 Fig. 2f condition ii, a full-height dark bar (vision.bar).

The check (C14b, C14d): each model's moving-edge DSI per type (flyvis's own moving_edge_responses and
direction_selectivity_index), and how many of T4a-d (ON edges) and T5a-d (OFF edges) exceed the 99th percentile of
the DSIs of the types with symmetric inputs (Lappalainen et al.'s null; both polarities, all checked models). No model
passed all eight (2026-11-26), so the rule is vision.model_rule = best_model_only: model 000, the best by task error
and the most direction-selective (C14d, DEC-046); the check is reported, not used to select.

Each scene (C14c): the 500 ms tap window (courtship.tap_window_ms) in frames of vision.frame_ms, rendered for each eye
on flyvis's own HexEye monitor (31 columns across, 180 degrees, 13 px per 5.8-degree column; +x anterior, +y ventral
in hex terms, so elevation up is -y). Column azimuths: the eye's frontmost equatorial MaleCNS column sits at
vision.frontal_edge_azimuth_deg, vision.column_spacing_deg per column (DEC-046). Each model starts from flyvis's 1 s
grey steady state. Activity of the 34 output types per column is divided by the model's Sintel RMS norm (shipped
with flyvis, responses_norm.h5, checked against each checkpoint's SHA-256; never recomputed, so nothing downloads),
averaged over the models used (model 000, C14d), and the empty scene's frames are subtracted. stimuli.vision applies relu and the
gain (C15a).
"""
import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
os.environ.setdefault("FLYVIS_ROOT_DIR", str(ROOT / "data" / "flyvis"))

from flytrap.connectome import columns          # noqa: E402
from flytrap.core import params                 # noqa: E402
from flytrap.stimuli.vision import FOLDER as OUT  # noqa: E402  (data/vision, read by stimuli.vision)

SCENES = ("empty", "dot_right", "dot_left", "loom", "bar_right")
PATCHES = {"centred": "", "frontal": "_front"}             # patch -> scene folder suffix (C15d)
FRONTAL_LEDGER = ("vision.patch_centre_hex_frontal", "vision.bar")
PATCH_RADIUS = 15                                          # HexEye(721): 3 r (r + 1) + 1 = 721 columns, r = 15
PX_PER_COLUMN = 13                               # flyvis's BoxEye kernel (C14c)
# Copied from Lappalainen et al. 2024 Methods (part of the method, not model values): networks start from the steady
# state "after 1s of grey-screen stimulation" (moving edges), and a type counts as direction selective above the 99%
# quantile of the symmetric-input types' DSIs (their d_thresh 0.357)
SETTLE_S = 1.0
NULL_QUANTILE = 99
T4 = ("T4a", "T4b", "T4c", "T4d")
T5 = ("T5a", "T5b", "T5c", "T5d")
LEDGER = ("vision.frame_ms", "vision.normalisation", "vision.baseline", "vision.models_best_n", "vision.model_rule",
          "vision.dot_diameter_deg", "vision.dot_intensity", "vision.background_intensity", "vision.dot_speed_deg_s",
          "vision.dot_path", "vision.dot_elevation_deg", "vision.column_spacing_deg",
          "vision.frontal_edge_azimuth_deg", "vision.loom", "vision.patch_centre_hex", "courtship.tap_window_ms")
EXPECTED = {"vision.normalisation": "sintel_rms", "vision.baseline": "empty_scene_relu",
            "vision.model_rule": "best_model_only"}
# Lappalainen et al. 2024 Methods: the 19 cell types with asymmetric, multicolumnar inputs; every other type has
# symmetric inputs and forms the null distribution of the DSI (their 99% quantile: 0.357)
ASYMMETRIC = {"T4a", "T4b", "T4c", "T4d", "T5a", "T5b", "T5c", "T5d", "TmY3", "TmY4", "TmY5a", "TmY18", "T2", "T2a",
              "T3", "Tm3", "Tm4", "TmY14", "TmY15"}


def _flyvis():
    """Import flyvis with its root pinned to data/flyvis and datamate's Windows h5 bug patched (an earlier archived
    adapter's fix: datamate 1.0.0 deletes an open h5 file, which Windows refuses)."""
    import datamate.directory
    import datamate.io
    import h5py

    def _write_h5(path, val):
        val = np.asarray(val)
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.is_dir():
            path.rmdir()
        with h5py.File(path, libver="latest", mode="w") as f:
            f["data"] = val
            f.swmr_mode = True

    datamate.io._write_h5 = _write_h5
    datamate.directory._write_h5 = _write_h5
    import flyvis
    if flyvis.root_dir.resolve() != (ROOT / "data" / "flyvis").resolve():
        raise RuntimeError(f"flyvis root is {flyvis.root_dir}")
    return flyvis


def scene_folder(scene: str, patch: str = "centred") -> Path:
    return OUT / f"{scene}{PATCHES[patch]}"


def frontal_centre(cols, centre: dict, radius: int = PATCH_RADIUS) -> dict:
    """Each eye's centre moved forward along the equator by the least amount that puts its frontmost labelled
    equatorial column one column inside the patch edge, so the column keeps its six neighbours. A pure azimuth shift
    keeps u + v/2 (the row, so elevation): with (hex1, hex2) = (-u, -u - v) + centre, raising hex1 by k and lowering
    hex2 by k lowers every v by 2k and leaves u + v/2 unchanged."""
    lab = cols[(cols["placed_by"] == "label") & ((cols["u"] + cols["v"] / 2).abs() <= 0.5)]
    out = {}
    for side, name in columns.SIDES.items():
        excess = int(lab.loc[lab["side"] == side, "v"].max()) - (radius - 1)
        k = max(0, -(-excess // 2))                                              # ceil(excess / 2)
        out[name] = [int(centre[name][0]) + k, int(centre[name][1]) - k]
    return out


def ledger(patch: str = "centred") -> dict:
    names = LEDGER + (FRONTAL_LEDGER if patch == "frontal" else ())
    values = {name: params.get(name) for name in names}
    for name, want in EXPECTED.items():
        if values[name] != want:
            raise ValueError(f"{name} is {values[name]!r}; this script implements {want!r} only")
    return values


def model_names(values) -> list[str]:
    return [f"flow/0000/{i:03d}" for i in range(values["vision.models_best_n"])]


# --- the DSI check ---------------------------------------------------------------------------------------------
def check(values, rescore: bool = False) -> dict:
    """The DSI table; ``rescore`` reuses the saved DSIs and only recomputes the null and the counts."""
    flyvis = _flyvis()
    from flyvis.analysis.moving_bar_responses import direction_selectivity_index
    from flyvis.analysis.stimulus_responses import moving_edge_responses
    dsis = json.loads((OUT / "dsi.json").read_text())["dsi"] if rescore else {}
    for name in [] if rescore else model_names(values):
        view = flyvis.NetworkView(flyvis.results_dir / name)
        d = direction_selectivity_index(moving_edge_responses(view))       # (neuron = type, intensity: 0 OFF, 1 ON)
        types = [str(t) for t in d["cell_type"].values]
        dsis[name] = {t: [float(x) for x in d.values[i]] for i, t in enumerate(types)}
        print(name, "T4", [round(dsis[name][t][1], 2) for t in T4], "T5", [round(dsis[name][t][0], 2) for t in T5],
              flush=True)
    null = [x for m in dsis.values() for t, pair in m.items() if t not in ASYMMETRIC for x in pair]
    threshold = float(np.percentile(null, NULL_QUANTILE))
    above = {m: sum(d[t][1] > threshold for t in T4) + sum(d[t][0] > threshold for t in T5) for m, d in dsis.items()}
    passed = [m for m, n in above.items() if n == len(T4 + T5)]
    result = {"threshold_99": threshold, "types_above": above, "passed": passed,
              "failed": [m for m in dsis if m not in passed], "used": [model_names(values)[0]],
              "rule": "count of T4 ON and T5 OFF DSIs above the 99th percentile of the symmetric-input types' DSIs "
                      "(Lappalainen et al. 2024's null; both polarities, all checked models); reported, the model used "
                      "is vision.model_rule = best_model_only", "dsi": dsis, "flyvis_version": flyvis.__version__}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "dsi.json").write_text(json.dumps(result, indent=1))
    print(f"threshold {threshold:.3f}; T4/T5 types above it per model {above}; all eight: {passed}")
    return result


# --- geometry and rendering ------------------------------------------------------------------------------------
def patch_centre_azimuth(values, patch: str = "centred") -> dict:
    """Azimuth of each eye's patch centre: the frontmost labelled equatorial column (largest v with |u + v/2| <= 0.5)
    sits at the frontal edge, one column spacing per unit of v (HexEye: x = v columns)."""
    cols = columns.load(patch)
    lab = cols[(cols["placed_by"] == "label") & ((cols["u"] + cols["v"] / 2).abs() <= 0.5)]
    out = {}
    for side, name in columns.SIDES.items():
        v_front = float(lab.loc[lab["side"] == side, "v"].max())
        out[name] = values["vision.frontal_edge_azimuth_deg"] + v_front * values["vision.column_spacing_deg"]
    return out


def _disc(image, x, y, radius, intensity):
    h, w = image.shape
    yy, xx = np.ogrid[:h, :w]
    image[(xx - x) ** 2 + (yy - y) ** 2 <= radius ** 2] = intensity


def frames(scene: str, values, centre_az: dict, size_px: int) -> dict:
    """Greyscale monitor frames per eye, (F, H, W), for the tap window. Azimuth is per eye, positive away from the
    midline on that eye's side; a target on the right is at -azimuth for the left eye."""
    n = round(values["courtship.tap_window_ms"] / values["vision.frame_ms"])
    t_s = np.arange(n) * values["vision.frame_ms"] / 1000
    px_per_deg = PX_PER_COLUMN / values["vision.column_spacing_deg"]
    bg = values["vision.background_intensity"]
    out = {name: np.full((n, size_px, size_px), bg, dtype=np.float32) for name in columns.SIDES.values()}
    if scene == "empty":
        return out
    if scene in ("dot_right", "dot_left"):
        path = values["vision.dot_path"]
        if path["direction"] != "progressive":
            raise ValueError("only a progressive sweep is implemented")
        own = "right" if scene == "dot_right" else "left"
        az = path["start_azimuth_deg"] + values["vision.dot_speed_deg_s"] * t_s
        diameter = np.full(n, values["vision.dot_diameter_deg"], dtype=float)
        elev, intensity = values["vision.dot_elevation_deg"], values["vision.dot_intensity"]
    elif scene == "bar_right":                     # Klapoetke et al. 2017 Fig. 2f ii: one dark bar, full height
        bar, own = values["vision.bar"], "right"
        if bar["direction"] != "progressive" or bar["start"] != "loom_azimuth_minus_half_width":
            raise ValueError("only a progressive bar starting on the loom's azimuth is implemented")
        left_edge = values["vision.loom"]["azimuth_deg"] - bar["width_deg"] / 2 + bar["speed_deg_s"] * t_s
        for name in out:
            sign = 1 if name == own else -1
            for f in range(n):
                lo_az, hi_az = sign * left_edge[f], sign * (left_edge[f] + bar["width_deg"])
                xa = size_px / 2 + (centre_az[name] - lo_az) * px_per_deg
                xb = size_px / 2 + (centre_az[name] - hi_az) * px_per_deg
                x0, x1 = sorted((xa, xb))
                cols_px = np.arange(size_px)
                out[name][f][:, (cols_px >= x0) & (cols_px < x1)] = values["vision.dot_intensity"]
        return out
    elif scene == "loom":                          # Ache et al. 2019: theta(t) = 2 atan(r/v / |t|), from start to end
        loom, own = values["vision.loom"], "right"
        r_v = loom["r_over_v_ms"] / 1000
        t_start = -r_v / np.tan(np.radians(loom["start_deg"]) / 2)
        t_end = -r_v / np.tan(np.radians(loom["end_deg"]) / 2)
        tt = np.minimum(t_start + t_s, t_end)
        diameter = np.degrees(2 * np.arctan(r_v / np.abs(tt)))
        az = np.full(n, loom["azimuth_deg"], dtype=float)
        elev, intensity = loom["elevation_deg"], values["vision.dot_intensity"]
    else:
        raise ValueError(f"unknown scene {scene!r}; use one of {SCENES}")
    for name in out:
        eye_az = az if name == own else -az
        x = size_px / 2 + (centre_az[name] - eye_az) * px_per_deg
        y = size_px / 2 - elev * px_per_deg
        for f in range(n):
            _disc(out[name][f], x[f], y, diameter[f] / 2 * px_per_deg, intensity)
    return out


# --- simulation ------------------------------------------------------------------------------------------------
def simulate(scenes, values, dsi: dict, patch: str = "centred") -> None:
    flyvis = _flyvis()
    import torch
    from flyvis.analysis.response_norms import PRECOMPUTED_FILE, checkpoint_hash, read_response_norms
    from flyvis.datasets.rendering.eye import HexEye
    norms = read_response_norms(PRECOMPUTED_FILE, "flow/0000")
    norm_types = [str(t) for t in norms.cell_types]
    models = dsi["used"]
    eye = HexEye(721, ppo=PX_PER_COLUMN, device=flyvis.device, dtype=torch.float32)
    centre_az = patch_centre_azimuth(values, patch)
    dt = values["vision.frame_ms"] / 1000
    rendered = {s: frames(s, values, centre_az, eye.monitor_width_px) for s in ("empty",) + tuple(scenes)}
    inputs = {s: torch.stack([eye(torch.as_tensor(r[name], device=flyvis.device))
                              for name in columns.SIDES.values()])[:, :, None, :]              # (eye, F, 1, hexals)
              for s, r in rendered.items()}
    acts, ids, meta = {s: [] for s in inputs}, [], None
    for name in models:
        view = flyvis.NetworkView(flyvis.results_dir / name)
        cp = Path(str(view.network(checkpoint="best", lazy=True).checkpoint))
        if not norms.covers([name], [cp.name], [checkpoint_hash(cp)]):
            raise RuntimeError(f"{name}: the shipped norms don't match its checkpoint; refusing to recompute them")
        net = view.init_network(checkpoint="best")
        nodes = net.connectome.nodes
        ntype = np.asarray(nodes.type[:]).astype(str)
        u, v = np.asarray(nodes.u[:]), np.asarray(nodes.v[:])
        if meta is None:
            first = ntype == columns.FLYVIS_OUTPUTS[0]
            meta = {"u": u[first], "v": v[first]}
        sel = []
        for t in columns.FLYVIS_OUTPUTS:
            idx = np.flatnonzero(ntype == t)
            if not (np.array_equal(u[idx], meta["u"]) and np.array_equal(v[idx], meta["v"])):
                raise RuntimeError(f"{t}: column order differs from {columns.FLYVIS_OUTPUTS[0]}'s")
            sel.append(idx)
        sel = np.stack(sel)                                                              # (types, columns)
        scale = np.array([norms.norm[norms.model_names.index(name), norm_types.index(t)]
                          for t in columns.FLYVIS_OUTPUTS])
        for s, movie in inputs.items():
            with torch.no_grad():
                state = net.steady_state(SETTLE_S, dt, movie.shape[0])
                a = net.simulate(movie, dt, initial_state=state).cpu().numpy()          # (eye, F, nodes)
            acts[s].append(a[:, :, sel] / scale[None, None, :, None])
        ids.append({"model": name, "checkpoint": cp.name, "sha256": checkpoint_hash(cp)})
        print(name, "done", flush=True)
    mean = {s: np.mean(a, axis=0) for s, a in acts.items()}
    for s in ("empty",) + tuple(scenes):          # empty: all zeros, the same cells driven at 0 Hz
        folder = scene_folder(s, patch)
        folder.mkdir(parents=True, exist_ok=True)
        activity = (mean[s] - mean["empty"]).astype(np.float32)                         # (eye, F, types, columns)
        np.savez_compressed(folder / "activity.npz", left=activity[0], right=activity[1], u=meta["u"],
                            v=meta["v"], types=np.array(columns.FLYVIS_OUTPUTS))
        manifest = {"scene": folder.name, "patch": patch, "ledger": values, "models": ids, "dsi_threshold": dsi["threshold_99"],
                    "dsi_types_above": dsi["types_above"], "flyvis_version": flyvis.__version__, "px_per_column":
                    PX_PER_COLUMN, "patch_centre_azimuth_deg": centre_az, "frames": int(activity.shape[1]),
                    "max_activity": float(activity.max()), "activity_sha256":
                    hashlib.sha256((folder / "activity.npz").read_bytes()).hexdigest()}
        (folder / "manifest.json").write_text(json.dumps(manifest, indent=1, default=str))
        print(s, "saved; max normalised activity above empty", round(float(activity.max()), 3))


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--check", action="store_true", help="run the DSI check only")
    parser.add_argument("--rescore", action="store_true", help="with --check: reuse the saved DSIs")
    parser.add_argument("--scenes", nargs="+", default=[s for s in SCENES if s not in ("empty", "bar_right")],
                        choices=[s for s in SCENES if s != "empty"])
    parser.add_argument("--patch", choices=list(PATCHES), default="centred")
    parser.add_argument("--frontal-centre", action="store_true",
                        help="print the frontal centres (C15d) computed from the centred table, then stop")
    args = parser.parse_args()
    if args.frontal_centre:
        print(json.dumps(frontal_centre(columns.load("centred"), params.get(columns.CENTRE))))
        return
    values = ledger(args.patch)
    if args.check:
        check(values, rescore=args.rescore)
        return
    dsi_file = OUT / "dsi.json"
    if not dsi_file.exists():
        raise SystemExit("run --check first (the model rule needs the DSI test)")
    simulate(args.scenes, values, json.loads(dsi_file.read_text()), args.patch)


if __name__ == "__main__":
    main()
