"""stimuli.vision: saved eye-model scenes as per-frame rates on placed cells (STIM-VISION-01; C15a, C15c; DEC-046)."""
import hashlib
import io
import json

import numpy as np
import pandas as pd
import pytest

from flytrap.core import params
from flytrap.stimuli import tap, vision

FRAMES = round(params.get("courtship.tap_window_ms") / params.get("vision.frame_ms"))


def save(folder, name, scale=1.0, ledger=None):
    """A two-type, three-column scene; activity rises with the frame, column 2 is negative (rectified away)."""
    act = np.zeros((FRAMES, 2, 3), dtype=np.float32)
    act[:, 0, 0] = scale * np.arange(FRAMES) / FRAMES
    act[:, 1, 1] = scale * 0.5
    act[:, :, 2] = -1.0
    buf = io.BytesIO()
    np.savez_compressed(buf, left=act, right=2 * act, u=np.array([0, 1, -1]), v=np.array([0, 0, 1]),
                        types=np.array(["T4a", "Tm3"]))
    raw = buf.getvalue()
    (folder / name).mkdir(parents=True)
    (folder / name / "activity.npz").write_bytes(raw)
    values = ledger or {k: params.get(k) for k in ("vision.frame_ms", "vision.dot_diameter_deg")}
    (folder / name / "manifest.json").write_text(json.dumps({"scene": name, "ledger": values,
                                                             "activity_sha256": hashlib.sha256(raw).hexdigest()}))


COLS = pd.DataFrame({"idx": [10, 11, 12, 13, 14], "flyvis_type": ["T4a", "Tm3", "T4a", "T4a", "Tm3"],
                     "side": ["L", "L", "R", "L", "L"], "u": [0.0, 1.0, 0.0, 5.0, np.nan],
                     "v": [0.0, 0.0, 0.0, 5.0, np.nan]})


@pytest.fixture
def folder(tmp_path, monkeypatch):
    monkeypatch.setattr(vision, "FOLDER", tmp_path)
    save(tmp_path, "dot_right")
    save(tmp_path, "empty", scale=0.0)
    return tmp_path


def test_each_placed_cell_takes_its_own_type_column_and_eye(folder):
    scene = vision.load("dot_right", 10.0, cols=COLS)
    assert scene.idx.tolist() == [10, 11, 12]                       # 13 is outside the patch, 14 unplaced
    assert scene.activity.shape == (FRAMES, 3)
    assert scene.activity[-1, 0] == pytest.approx((FRAMES - 1) / FRAMES)  # left T4a column (0, 0)
    assert scene.activity[0, 1] == pytest.approx(0.5)                     # left Tm3 column (1, 0)
    assert scene.activity[-1, 2] == pytest.approx(2 * (FRAMES - 1) / FRAMES)  # the right eye's copy
    assert (scene.rates() == 10.0 * scene.activity).all()
    assert scene.label == "dot_right@10"


def test_activity_is_rectified_and_the_empty_scene_drives_the_same_cells_at_zero(folder):
    save(folder, "neg", scale=-1.0)
    assert (vision.load("neg", 50.0, cols=COLS).activity == 0).all()
    empty = vision.load("empty", cols=COLS)
    assert empty.idx.tolist() == vision.load("dot_right", 1.0, cols=COLS).idx.tolist()
    assert empty.mean_rate_hz() == 0 and empty.label == "empty"


def test_a_scene_made_with_other_ledger_values_or_edited_is_refused(folder):
    save(folder, "old", ledger={"vision.frame_ms": 10})
    with pytest.raises(vision.StaleScene, match="vision.frame_ms"):
        vision.load("old", 1.0, cols=COLS)
    (folder / "dot_right" / "activity.npz").write_bytes(b"edited")
    with pytest.raises(vision.StaleScene, match="differs"):
        vision.load("dot_right", 1.0, cols=COLS)
    with pytest.raises(vision.StaleScene, match="not saved"):
        vision.load("missing", 1.0, cols=COLS)


def test_a_scene_other_than_empty_needs_a_gain(folder):
    with pytest.raises(ValueError, match="gain_hz"):
        vision.load("dot_right", cols=COLS)


class FakeBrain:
    def __init__(self):
        self.calls = []

    def drive_declared(self, key, idx, rate_hz, citation):
        self.calls.append(("declared", key, list(idx), rate_hz, citation))

    def new_trial(self, seed):
        self.calls.append(("new_trial", seed))

    def set_rate(self, key, rate_hz):
        self.calls.append(("set_rate", key, np.asarray(rate_hz).tolist()))

    def run(self, ms):
        self.calls.append(("run", ms))

    def spike_counts(self):
        return np.zeros(3)


def test_a_tap_with_a_scene_runs_the_empty_pre_tap_then_every_frame(folder):
    scene = vision.load("dot_right", 10.0, cols=COLS)
    brain = FakeBrain()
    vision.add(brain, scene)
    tap.tap(brain, 5, {}, pre_tap_ms=500, scene=scene)
    assert brain.calls[0] == ("declared", "vision", [10, 11, 12], 0.0, vision.CITATION)
    assert brain.calls[1:4] == [("new_trial", 5), ("set_rate", "vision", 0.0), ("run", 500)]
    frames = brain.calls[4:]
    assert len(frames) == 2 * FRAMES
    assert frames[0] == ("set_rate", "vision", scene.rates()[0].tolist())
    assert frames[1] == ("run", params.get("vision.frame_ms"))
    assert frames[-2] == ("set_rate", "vision", scene.rates()[-1].tolist())


def test_a_scene_that_does_not_fill_the_window_is_refused(folder):
    scene = vision.load("dot_right", 1.0, cols=COLS)
    with pytest.raises(ValueError, match="window"):
        vision.play(FakeBrain(), scene, 2 * params.get("courtship.tap_window_ms"))


def test_a_frontal_scene_places_cells_with_the_frontal_columns(folder, monkeypatch):
    """C15d, DEC-048: a scene rendered on the frontal patch says so in its manifest and loads the frontal table."""
    import json
    from flytrap.connectome import columns
    manifest = json.loads((folder / "dot_right" / "manifest.json").read_text())
    (folder / "dot_right" / "manifest.json").write_text(json.dumps({**manifest, "patch": "frontal"}))
    asked = []
    monkeypatch.setattr(columns, "load", lambda patch="centred": asked.append(patch) or COLS)
    vision.load("dot_right", 10.0)
    vision.load("empty")
    assert asked == ["frontal", "centred"]
