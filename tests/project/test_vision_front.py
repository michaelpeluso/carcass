"""DEC-048 scripts (descriptive, post-test-set): the frontal scenes and the wide-field bar (scripts/vision/flyvis_scene.py,
C15d), and later the LPLC2-quiet item and the three-item gain fit (scripts/vision/score_vision.py)."""
import importlib.util

import numpy as np
import pandas as pd
import pytest

from flytrap.core import params
from flytrap.core.config import ROOT


def _script(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / "vision" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def scene():
    return _script("flyvis_scene")


def _values(scene):
    return {k: params.get(k) for k in scene.LEDGER + ("vision.bar",)}


def test_bar_frames_move_at_the_ledger_speed(scene):
    values = _values(scene)
    size, centre = 403, {"left": 80.0, "right": 80.0}
    movie = scene.frames("bar_right", values, centre, size)["right"]
    dark = movie < values["vision.background_intensity"]
    assert dark[0].all(axis=0).any() and (dark[0].any(axis=0) == dark[0].all(axis=0)).all()   # full height
    ppd = scene.PX_PER_COLUMN / values["vision.column_spacing_deg"]
    bar = values["vision.bar"]
    assert dark[0].all(axis=0).sum() == pytest.approx(bar["width_deg"] * ppd, abs=2)
    first, last = np.flatnonzero(dark[0].all(axis=0)), np.flatnonzero(dark[-1].all(axis=0))
    shift = bar["speed_deg_s"] * (len(movie) - 1) * values["vision.frame_ms"] / 1000 * ppd
    assert first.mean() - last.mean() == pytest.approx(shift, abs=1.5)             # progressive: x falls
    centre_x = size / 2 + (centre["right"] - values["vision.loom"]["azimuth_deg"]) * ppd
    assert first.mean() == pytest.approx(centre_x, abs=1.5)                         # starts on the loom's azimuth


def test_front_scenes_have_their_own_folders(scene):
    assert scene.scene_folder("dot_right", "frontal").name == "dot_right_front"
    assert scene.scene_folder("dot_right", "centred").name == "dot_right"


def test_frontal_centre_gives_every_front_column_its_neighbours(scene):
    # labelled equatorial columns reach v = 17 on the right and 15 on the left; the patch radius is 15
    cols = pd.DataFrame({"placed_by": "label", "side": ["R", "R", "L", "L"], "u": [-8.0, 4.0, -7.0, 4.0],
                         "v": [17.0, -8.0, 15.0, -8.0]})
    centre = {"left": [19, 19], "right": [19, 20]}
    got = scene.frontal_centre(cols, centre, radius=15)
    # a pure azimuth shift keeps u + v/2 (elevation): v falls by 2k as hex1 rises by k and hex2 falls by k; the least
    # k that puts the front column at most one inside the edge (v <= 14): right k = 2 (v 13), left k = 1 (v 13)
    assert got == {"right": [21, 18], "left": [20, 18]}
    for side, name in (("R", "right"), ("L", "left")):
        k = got[name][0] - centre[name][0]
        assert got[name][1] - centre[name][1] == -k
