"""flytrap.app.knobs and info: knob values from the ledger only, and the pages' ledger/spec data (DEC-047)."""
import pytest

from flytrap.app import info, knobs, live
from flytrap.core import params


def _cue(cue_id):
    return {k["id"]: k for k in knobs.knobs()["cues"]}[cue_id]


def test_levels_include_sweep_ends():
    lv = _cue("gr32a_grn")["levels"]
    assert lv[0] == 3.75 and lv[-1] == 14.75 and len(lv) == params.get("app.cue_levels")
    assert _cue("f_cells_fore")["ledger"] == "courtship.f_cell_rate_hz"


def test_dopamine_levels_include_the_fitted_gain_and_wiring_alone():
    dop = {k["id"]: k for k in knobs.knobs()["state"]}["dopamine_gain"]
    assert None in dop["values"] and 0.138 in dop["values"] and 0.0 in dop["values"] and 1.0 in dop["values"]


def test_gaba_values_come_from_the_ethanol_ledger():
    gaba = {k["id"]: k for k in knobs.knobs()["state"]}["gaba_gain"]
    assert gaba["values"] == [None] + [g for g in params.get("ethanol.gaba_gain_points") if g != 1.0]


def test_validate_builds_state_and_cues():
    state, cues = knobs.validate({"dopamine_gain": 0.138, "lesions": ["p1"], "scene": "dot_right"},
                                 {"f_cells_fore": 81.0})
    assert state == live.State(dopamine_gain=0.138, lesions=("p1",), scene="dot_right") and cues == {"f_cells_fore": 81.0}


def test_off_grid_cue_level_rejected():
    with pytest.raises(ValueError, match="courtship.f_cell_rate_hz"):
        knobs.validate({}, {"f_cells_fore": 55.5})


def test_unknown_knob_rejected():
    with pytest.raises(ValueError, match="unknown"):
        knobs.validate({"serotonin": 2}, {})
    with pytest.raises(ValueError, match="unknown"):
        knobs.validate({}, {"p1": 10.0})


def test_ledger_rows_flag_fitted_values():
    rows = {r["name"]: r for r in info.ledger_rows()}
    assert rows["dopamine.fitted_gain"]["fitted"] and not rows["courtship.tap_window_ms"]["fitted"]


def test_scaffold_cards_and_issues():
    cards = {c["id"]: c for c in info.scaffold_cards()}
    assert "C7" in cards and cards["C7"]["name"] == "The dating-app presentation"


def test_knobs_carry_the_quick_rate_size():
    assert knobs.knobs()["quickrate_taps"] == params.get("app.quickrate_taps")
