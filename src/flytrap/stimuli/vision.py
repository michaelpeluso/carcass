"""Visual scenes: the eye model's saved output as per-frame rates on the matching MaleCNS optic-lobe cells
(STIM-VISION-01; scaffolds C14, C15a, C15c; DEC-027, DEC-046).

scripts/vision/flyvis_scene.py runs flyvis offline and saves each scene's normalised activity above the empty scene,
per eye, frame, output type and column (data/vision/<scene>/). Here each cell placed by connectome.columns takes its
own type's activity at its own column: rate = gain x relu(activity) (C15a). Every scene drives the same cells, those
in the eye model's patch, so the empty scene is the same drive at 0 Hz and differs from a dot only in rate. The cells
are not sensory, so the drive is declared, citing the eye model (rule: stimulate only sensory neurons).

A scene whose manifest was made with other ledger values is refused (StaleScene): rerun the script.
"""
import hashlib
import json
from dataclasses import dataclass

import numpy as np

from flytrap.connectome import columns
from flytrap.core import params
from flytrap.core.config import DATA

FOLDER = DATA / "vision"
KEY = "vision"
CITATION = ("C15a; Lappalainen et al. 2024 (flyvis eye model, DEC-027): graded optic-lobe output as Poisson rates "
            "on the matching MaleCNS cells")
NONE = "none"
EMPTY = ("empty", "empty_front")      # the empty scene of each patch (C15d): no gain, the same cells at 0 Hz


def is_empty(name: str) -> bool:
    return name in EMPTY


class StaleScene(RuntimeError):
    """The saved scene doesn't match the current ledger or its own checksum; rerun scripts/vision/flyvis_scene.py."""


@dataclass(frozen=True)
class Scene:
    name: str
    gain_hz: float
    idx: np.ndarray           # driven MaleCNS cells
    activity: np.ndarray      # (frames, cells): relu(normalised activity above the empty scene)
    frame_ms: float
    digest: str               # SHA-256 of the saved activity

    @property
    def label(self) -> str:
        return self.name if is_empty(self.name) else f"{self.name}@{self.gain_hz:g}"

    def rates(self) -> np.ndarray:
        """(frames, cells) rates in Hz: gain x relu(activity)."""
        return self.gain_hz * self.activity

    def mean_rate_hz(self) -> float:
        return float(self.rates().mean()) if self.activity.size else 0.0


def _manifest(name: str) -> dict:
    path = FOLDER / name / "manifest.json"
    if not path.exists():
        raise StaleScene(f"scene {name!r} not saved ({path}); run scripts/vision/flyvis_scene.py")
    return json.loads(path.read_text())


def check(manifest: dict, raw: bytes) -> None:
    """StaleScene unless the scene was made from the current ledger values and its file is the one recorded."""
    changed = sorted(k for k, v in manifest["ledger"].items()
                     if json.dumps(params.get(k), sort_keys=True) != json.dumps(v, sort_keys=True))
    if changed:
        raise StaleScene(f"scene {manifest['scene']!r}: ledger changed since it was made ({', '.join(changed)})")
    if hashlib.sha256(raw).hexdigest() != manifest["activity_sha256"]:
        raise StaleScene(f"scene {manifest['scene']!r}: activity.npz differs from its manifest")


def cell_activity(saved: dict, cols) -> tuple[np.ndarray, np.ndarray]:
    """Driven cells and their (frames, cells) relu'd activity: each placed cell of a saved type, on a side, whose (u, v)
    is one of the saved columns."""
    types = [str(t) for t in saved["types"]]
    col_of = {(int(u), int(v)): j for j, (u, v) in enumerate(zip(saved["u"], saved["v"]))}
    idx, series = [], []
    for row in cols.itertuples(index=False):
        if row.side not in columns.SIDES or row.flyvis_type not in types or np.isnan(row.u):
            continue
        j = col_of.get((int(row.u), int(row.v)))
        if j is None:
            continue
        idx.append(row.idx)
        series.append(saved[columns.SIDES[row.side]][:, types.index(row.flyvis_type), j])
    activity = np.maximum(np.stack(series, axis=1), 0.0) if series else np.zeros((0, 0))
    return np.asarray(idx, dtype=np.int64), activity


def load(name: str, gain_hz: float | None = None, cols=None) -> Scene:
    """A saved scene at a gain (Hz per normalised unit; the empty scene needs none)."""
    manifest = _manifest(name)
    raw = (FOLDER / name / "activity.npz").read_bytes()
    check(manifest, raw)
    if not is_empty(name) and gain_hz is None:
        raise ValueError(f"scene {name!r} needs a gain_hz")
    import io
    with np.load(io.BytesIO(raw)) as f:
        saved = {k: f[k] for k in f.files}
    patch = manifest.get("patch", "centred")         # C15d: _front scenes were rendered on the frontal patch
    idx, activity = cell_activity(saved, columns.load(patch) if cols is None else cols)
    return Scene(name, float(gain_hz or 0.0), idx, activity, float(manifest["ledger"]["vision.frame_ms"]),
                 manifest["activity_sha256"])


def check_timing() -> None:
    """The scene timing this module implements: the empty scene before the tap, the scene in the window."""
    if params.get("vision.scene_timing") != {"pre_tap": "empty", "window": "dot"}:
        raise ValueError(f"vision.scene_timing is {params.get('vision.scene_timing')}; only empty -> scene is built")


def add(brain, scene: Scene) -> None:
    """Add the scene's declared drive (every driven cell at 0 Hz) to ``brain``, before its first trial."""
    brain.drive_declared(KEY, scene.idx, 0.0, CITATION)


def play(brain, scene: Scene, window_ms: float) -> None:
    """Run the window frame by frame: each frame's rates, then frame_ms."""
    n = len(scene.activity)
    if not np.isclose(n * scene.frame_ms, window_ms):
        raise ValueError(f"scene {scene.name!r} has {n} frames of {scene.frame_ms} ms; the window is {window_ms} ms")
    rates = scene.rates()
    for f in range(n):
        brain.set_rate(KEY, rates[f])
        brain.run(scene.frame_ms)
