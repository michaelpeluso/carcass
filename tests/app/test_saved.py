"""flytrap.app.saved: the saved yes rates the app shows, with Wilson intervals (DEC-047, C7)."""
import pytest

from flytrap.app import saved


def test_wilson_known_values():
    lo, hi = saved.wilson(0, 200)
    assert lo == 0 and 0.018 < hi < 0.019
    lo, hi = saved.wilson(92, 200)
    assert lo < 0.46 < hi


def test_wilson_refuses_empty_cell():
    with pytest.raises(ValueError):
        saved.wilson(0, 0)


@pytest.fixture(scope="module")
def rows():
    return {(r["file"], r["condition"], r["profile"], r["point"], r["scene"]): r for r in saved.saved_rates()}


def test_saved_rates_match_known_cells(rows):
    assert round(rows[("calibration_m2_cva_da_fa", "baseline", "virgin_female", 1, None)]["yes"], 3) == 0.462
    assert round(rows[("calibration_m2_cva_fa", "baseline", "virgin_female", 1, None)]["yes"], 3) == 0.051
    assert rows[("h2_lesions_m2_da_cva_f1", "lesion:p1", "virgin_female", 1, None)]["yes"] == 0.0
    assert round(rows[("h2_lesions_m2_da_cva_f1", "lesion:mal", "virgin_female", 1, None)]["yes"], 3) == 0.868


def test_saved_row_carries_its_seeds_and_state(rows):
    r = rows[("calibration_m2_cva_da_fa", "baseline", "virgin_female", 1, None)]
    assert len(r["yes_seeds"]) + len(r["no_seeds"]) == r["n"] and r["state"] == "dopamine"
    assert r["n"] + len(r["singing_seeds"]) == 200 and len(r["singing_seeds"]) == 5   # C3b: already singing, not counted
    assert rows[("calibration_m2_cva_fa", "baseline", "virgin_female", 1, None)]["state"] == "wiring"


def test_vision_rows_name_their_scene(rows):
    scenes = {k[4] for k in rows if k[0].startswith("test_vision")}
    assert {"empty", "dot_right"} <= scenes


def test_cell_with_every_tap_already_singing_has_no_rate():
    import pandas as pd
    table = pd.DataFrame({"model": "m", "condition": "baseline", "profile": "p", "sweep_point": 0, "seed": [0, 1],
                          "yes": [float("nan")] * 2, "p1_spikes": 0, "song_dn_spikes": 3})
    (row,) = saved._rows("f", table)
    assert row["n"] == 0 and row["yes"] is None and row["ci_low"] is None and row["singing_seeds"] == [0, 1]


def test_dopamine_mark_comes_from_the_ledger():
    from flytrap.core import params
    assert saved.dopamine_mark() == f"edge_gain:mal->p1={params.get('dopamine.fitted_gain')}"
