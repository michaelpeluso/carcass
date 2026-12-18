"""flytrap.app.dating_grid: the dating page's saved grid (plan Task 2). Tests that load the connectome tables are slow."""
import numpy as np
import pytest

from flytrap.app import dating_grid as dg
from flytrap.app import live
from flytrap.connectome import populations
from flytrap.core import params


def test_female_steps_stay_in_the_documented_sweep():
    hz = params.get("app.date_female_hz")
    lo, hi = params.sweep("courtship.f_cell_rate_hz")
    assert len(hz) == 10 and hz == sorted(hz) and lo <= hz[0] and hz[-1] == hi


def test_states():
    assert params.get("app.date_motivation_gains")[1] == params.get("dopamine.fitted_gain")
    assert dg.state_of("typical") == live.State(dopamine_gain=params.get("dopamine.fitted_gain"))
    assert dg.state_of("mal_silenced").lesions == ("mal",)
    assert dg.state_of("mal_silenced").dopamine_gain == params.get("dopamine.fitted_gain")
    assert [dg.state_of(k).dopamine_gain for k in dg.KINDS[:5]] == params.get("app.date_motivation_gains")
    with pytest.raises(ValueError):
        dg.state_of("shy")


def test_crowd_names_every_kind():
    assert len(params.get("app.date_crowd")) == len(dg.KINDS) and sum(params.get("app.date_crowd")) == 24


def test_taken_is_cva_plus_low_male_scent():
    c = dg.cues_of("taken", 10)
    assert c == {"f_cells_fore": 81.0, "m_cells_fore": 38.0, "or67d_orn": 52.5}


def test_cues_of_each_situation():
    assert dg.cues_of("none", 1) == {"f_cells_fore": 66.7}
    assert dg.cues_of("low_male", 1)["m_cells_fore"] == 38.0
    assert dg.cues_of("full_male", 1)["m_cells_fore"] == 81.0
    with pytest.raises(ValueError):
        dg.cues_of("none", 11)
    with pytest.raises(ValueError):
        dg.cues_of("married", 1)


@pytest.mark.slow
def test_p1_inputs_drop_silenced_cells():
    _, brake = live.p1_inputs(dg.state_of("mal_silenced"))
    assert brake[populations.indices("mal")].sum() == 0


@pytest.mark.slow
def test_motivation_scales_mal_brake():
    mal = populations.indices("mal")
    b = [live.p1_inputs(dg.state_of(k))[1][mal].sum() for k in ("highest", "typical", "lowest")]
    assert b[0] == 0 < b[1] < b[2]


def _grid(done=True) -> dg.Grid:
    shape = (len(dg.KINDS), len(dg.SITUATIONS), 10, 4)
    rng = np.random.default_rng(0)
    g = dg.Grid.empty(n_seeds=4)
    for name in dg.FIELDS:
        getattr(g, name)[...] = rng.random(shape).astype(np.float32)
    g.yes[...] = (g.yes > 0.5).astype(np.float32)
    g.done[...] = done
    return g


def test_save_and_load_round_trip(tmp_path):
    g = _grid()
    g.yes[0, 0, 0, 0] = np.nan                       # already singing
    g.save(tmp_path / "grid", meta={"note": "test"})
    back = dg.load(tmp_path / "grid")
    assert back.yes.shape == (6, 4, 10, 4) and np.isnan(back.yes[0, 0, 0, 0])
    assert np.array_equal(np.nan_to_num(back.yes, nan=-1), np.nan_to_num(g.yes, nan=-1))


def test_load_refuses_a_missing_or_unfinished_grid(tmp_path):
    with pytest.raises(FileNotFoundError):
        dg.load(tmp_path / "nothing")
    g = _grid(done=False)
    g.save(tmp_path / "half", meta={})
    with pytest.raises(FileNotFoundError):
        dg.load(tmp_path / "half")
    assert dg.load(tmp_path / "half", partial=True).done.sum() == 0


def test_g3_reads_the_trends():
    g = _grid()
    steps = np.arange(10, dtype=np.float32)[None, None, :, None]
    motiv = np.arange(len(dg.KINDS), dtype=np.float32)[:, None, None, None]
    sit = np.array([0, 1, 2, 2], dtype=np.float32)[None, :, None, None]
    g.p1[...] = 50 + steps - motiv - sit
    g.yes[...] = np.clip(0.4 + 0.03 * steps - 0.05 * motiv - 0.1 * sit, 0, 1) > 0.5
    g.brake[...] = 100 + motiv
    checks = {c["check"]: c["passed"] for c in dg.g3(g)}
    assert checks and all(checks.values())
    g.brake[...] = 100 - motiv                         # brake falling as motivation falls: the wrong way
    assert not {c["check"]: c["passed"] for c in dg.g3(g)}["brake rises from highest to lowest"]
