"""flytrap.app.live: live encounters in frames (DEC-047). GPU tests are slow: pytest -m slow tests/app."""
import json

import numpy as np
import pandas as pd
import pytest

from flytrap.app import live
from flytrap.core import params
from flytrap.core.config import RESULTS


def test_all_cues_off_is_no_cue():
    assert live.profile_for({}).name == "no_cue"
    assert live.profile_for({"f_cells_fore": 60.0}).name == "combo:f_cells_fore"
    assert live.profile_for({"or67d_orn": 10.0, "f_cells_fore": 60.0}).name == "combo:f_cells_fore+or67d_orn"


def test_modifications_from_f1_file():
    names = [m[0] for m in live.modifications(live.State(dopamine_gain=0.138, lesions=("p1",)))]
    assert names[:3] == ["gap_junctions:antennal_lobe", "sign_excitatory:f_cells_fore+vab3",
                         "edge_gain_exc:cva_bypass=0.5"]
    assert "edge_gain:mal->p1=0.138" in names and "lesion:p1" in names


def test_wiring_alone_adds_nothing():
    assert len(live.modifications(live.State())) == 3


def test_state_refuses_unknown_lesion_and_scene():
    with pytest.raises(ValueError):
        live.State(lesions=("pc2",))
    with pytest.raises(ValueError):
        live.State(scene="sunset")


@pytest.fixture
def gpu(tmp_path, monkeypatch):
    from flytrap.engine.backends import get_backend
    monkeypatch.setattr(live, "RUNS", tmp_path)
    live.use_backend(get_backend())


def _saved(file, profile, point, seed):
    t = pd.read_parquet(RESULTS / "c2" / "ladder_f1" / file / "results.parquet")
    return t[(t.profile == profile) & (t.sweep_point == point) & (t.seed == seed)].iloc[0]


@pytest.mark.slow
def test_encounter_reproduces_saved_taps(gpu):
    from flytrap.stimuli import cues
    rate = cues.rate_for("f_cells_fore", 1)
    for seed in range(4):
        out = live.encounter(live.State(dopamine_gain=0.138), {"f_cells_fore": rate}, seed)
        row = _saved("calibration_m2_cva_da_fa", "virgin_female", 1, seed)
        assert out["p1_spikes"] == row.p1_spikes and out["song_spikes"] == row.song_dn_spikes
        assert (out["yes"] is None) == bool(np.isnan(row.yes)) and (out["yes"] is None or out["yes"] == row.yes)


@pytest.mark.slow
def test_encounter_frames_add_up_and_log(gpu):
    out = live.encounter(live.State(dopamine_gain=0.138), {"f_cells_fore": 81.0}, 0)
    n_frames = (params.get("courtship.pre_tap_ms") + params.get("courtship.tap_window_ms")) / params.get("app.frame_ms")
    assert max(out["frames"]["frame"]) < n_frames and len(out["groups"]["p1"]) == n_frames
    window = int(sum(c for f, c in zip(out["frames"]["frame"], out["frames"]["count"]) if f >= n_frames / 2))
    assert window == out["window_spikes"]
    manifest = json.loads(open(out["manifest"]).read())
    assert manifest["state"]["dopamine_gain"] == 0.138 and manifest["seeds"] == [0] and "git" in manifest


@pytest.mark.slow
def test_quick_rate_equals_saved_seeds(gpu):
    out = live.quick_rate(live.State(dopamine_gain=0.138), {"f_cells_fore": 81.0}, n=32)
    t = pd.read_parquet(RESULTS / "c2" / "ladder_f1" / "calibration_m2_cva_da_fa" / "results.parquet")
    cell = t[(t.profile == "virgin_female") & (t.sweep_point == 1) & (t.seed < 32)]
    assert out["n"] == cell.yes.notna().sum() and out["yes"] == pytest.approx(cell.yes.mean())
    assert out["ci_low"] < out["yes"] < out["ci_high"] and live.CACHE.keys() == []


@pytest.mark.slow
def test_vision_encounter_reproduces_saved_taps(gpu):
    t = pd.read_parquet(RESULTS / "vision" / "test_vision_da" / "results.parquet")
    cell = t[(t.profile == "virgin_female") & (t.sweep_point == 1) & (t.scene.str.startswith("dot_right"))]
    for seed in range(3):
        out = live.encounter(live.State(dopamine_gain=0.138, scene="dot_right"), {"f_cells_fore": 81.0}, seed)
        row = cell[cell.seed == seed].iloc[0]
        assert out["p1_spikes"] == row.p1_spikes and out["song_spikes"] == row.song_dn_spikes
        assert sum(out["groups"]["lc10a"]) > 0


def test_manifest_names_conditions_and_ledger_values(tmp_path, monkeypatch):
    monkeypatch.setattr(live, "RUNS", tmp_path)
    state = live.State(dopamine_gain=0.138, lesions=("p1",), scene="dot_right")
    path = live._manifest("encounter", state, {"f_cells_fore": 81.0}, [0], "test-engine", {})
    m = json.loads(open(path).read())
    assert "edge_gain:mal->p1=0.138" in m["conditions"] and "lesion:p1" in m["conditions"]
    assert m["ledger"]["app.frame_ms"] == params.get("app.frame_ms")
    assert m["ledger"]["vision.gain_hz"] == params.get("vision.gain_hz")
    assert "\\" not in m["model_file"]
