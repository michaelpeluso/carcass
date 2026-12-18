"""scripts/app/export_eye.py: what the male sees in each DEC-046 scene, sampled by flyvis's hexagonal eye (DEC-047)."""
import importlib.util

import numpy as np
import pytest

from flytrap.core import params
from flytrap.core.config import ROOT

# find_spec, not import: flyvis must first be imported by flyvis_scene, which pins its data folder
if importlib.util.find_spec("flyvis") is None:
    pytest.skip("flyvis is not installed", allow_module_level=True)
pytestmark = pytest.mark.slow   # HexEye builds its pixel masks: about 90 s


@pytest.fixture(scope="module")
def eye():
    spec = importlib.util.spec_from_file_location("export_eye", ROOT / "scripts" / "app" / "export_eye.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def dot(eye):
    return eye.scene_view("dot_right")


def test_eye_export_frames_match_window(dot):
    n = round(params.get("courtship.tap_window_ms") / params.get("vision.frame_ms"))
    for side in ("left", "right"):
        frames = np.asarray(dot["eyes"][side])
        assert frames.shape == (n, len(dot["x"])) and len(dot["x"]) == len(dot["y"]) == 721


def test_dot_right_is_seen_by_the_right_eye_and_moves(dot):
    right = np.asarray(dot["eyes"]["right"])
    bg = params.get("vision.background_intensity")
    seen = [np.flatnonzero(np.abs(f - bg) > 1e-3) for f in right]
    hit = [s for s in seen if len(s)]
    assert hit, "the right eye never sees the dot"
    first, last = hit[0], hit[-1]
    assert not np.array_equal(first, last), "the dot does not move across the right eye"


def test_empty_scene_is_blank(eye):
    view = eye.scene_view("empty")
    bg = params.get("vision.background_intensity")
    assert np.allclose(np.asarray(view["eyes"]["left"]), bg) and np.allclose(np.asarray(view["eyes"]["right"]), bg)
