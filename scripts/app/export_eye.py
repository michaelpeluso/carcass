"""What the male sees in each DEC-046 scene, for the app's eye window (DEC-047). Descriptive, no model run.

Each scene's monitor frames come from scripts/vision/flyvis_scene.py (its `frames`, `patch_centre_azimuth` and ledger
values; no new geometry), sampled by flyvis's own HexEye (721 ommatidia, 13 px per column), as the eye model saw them.
The motion overlay is the saved eye-model output (data/vision/<scene>/activity.npz): T4a-d plus T5a-d per column,
normalised and above the empty scene, as stimuli.vision reads it.

    .venv/Scripts/python scripts/app/export_eye.py      # -> results/app/eye/<scene>.json
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts" / "vision"))
import flyvis_scene  # noqa: E402

OUT = ROOT / "results" / "app" / "eye"
N_OMMATIDIA = 721
MOTION_TYPES = flyvis_scene.T4 + flyvis_scene.T5
_EYE = None


def _eye():
    global _EYE
    if _EYE is None:
        flyvis = flyvis_scene._flyvis()
        import torch
        from flyvis.datasets.rendering.eye import HexEye, hex_center_coordinates
        eye = HexEye(N_OMMATIDIA, ppo=flyvis_scene.PX_PER_COLUMN, device=flyvis.device, dtype=torch.float32)
        x, y, _ = hex_center_coordinates(N_OMMATIDIA, eye.monitor_width_px, eye.monitor_height_px)
        _EYE = (eye, np.asarray(x, dtype=float), np.asarray(y, dtype=float), torch, flyvis.device)
    return _EYE


def scene_view(scene: str) -> dict:
    """Per eye, each frame's intensity at each ommatidium; ommatidium centres in monitor pixels; the motion overlay."""
    eye, x, y, torch, device = _eye()
    values = flyvis_scene.ledger()
    rendered = flyvis_scene.frames(scene, values, flyvis_scene.patch_centre_azimuth(values), eye.monitor_width_px)
    eyes = {}
    for side, movie in rendered.items():
        with torch.no_grad():
            hexals = eye(torch.as_tensor(movie, device=device)).reshape(movie.shape[0], -1).cpu().numpy()
        eyes[side] = np.round(hexals, 3).tolist()
    motion = None
    saved = flyvis_scene.OUT / scene / "activity.npz"
    if saved.exists():
        with np.load(saved) as f:
            types = [str(t) for t in f["types"]]
            pick = [types.index(t) for t in MOTION_TYPES]
            motion = {"u": f["u"].astype(int).tolist(), "v": f["v"].astype(int).tolist(), "types": list(MOTION_TYPES),
                      **{side: np.round(np.clip(f[side][:, pick, :], 0, None).sum(axis=1), 3).tolist()
                         for side in ("left", "right")}}
    return {"scene": scene, "frame_ms": values["vision.frame_ms"], "background": values["vision.background_intensity"],
            "x": np.round(x, 2).tolist(), "y": np.round(y, 2).tolist(), "width_px": eye.monitor_width_px,
            "eyes": eyes, "motion": motion}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for scene in flyvis_scene.SCENES:
        view = scene_view(scene)
        (OUT / f"{scene}.json").write_text(json.dumps(view), encoding="utf-8")
        print(scene, "->", OUT / f"{scene}.json", len(view["eyes"]["right"]), "frames")


if __name__ == "__main__":
    main()
