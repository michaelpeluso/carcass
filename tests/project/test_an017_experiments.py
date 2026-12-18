"""DEC-044's check files: each copies its F1 calibration twin (profiles, seeds, sweep points, background, readout,
engine, conditions) with C5's vAB3 sign flip replaced by the AN09B017 one in the same place, and is frozen."""
import pytest

from flytrap.core import runner

LADDER = runner.EXPERIMENTS / "ladder"
TWINS = {"calibration_m2_cva_fa_an017": "calibration_m2_cva_fa",
         "calibration_m2_cva_da_fa_an017": "calibration_m2_cva_da_fa"}
OLD, NEW = "sign_excitatory:f_cells_fore+vab3", "sign_excitatory:f_cells_fore+an09b017"


@pytest.mark.parametrize("new, old", TWINS.items())
def test_an017_file_copies_its_calibration_twin(new, old):
    a, b = runner.load(LADDER / f"{new}.yaml"), runner.load(LADDER / f"{old}.yaml")
    for key in ("conditions", "profiles", "sweep_points", "seeds", "background", "readout", "engine"):
        assert a[key] == b[key], key
    swapped = [{**m, "name": NEW} if m["name"] == OLD else m for m in b["modifications"]]
    assert a["modifications"] == swapped and swapped != b["modifications"]
    assert a["name"] == new


@pytest.mark.parametrize("new", TWINS)
def test_an017_file_is_frozen(new):
    runner.check_frozen(LADDER / f"{new}.yaml", LADDER / "FROZEN.yaml")


def test_gain_zero_check_is_the_an017_model_at_dopamine_gain_zero():
    # DEC-044's refit feasibility check: the wiring-alone an017 modifications, mAL->P1 gain 0 as its one condition
    a = runner.load(LADDER / "h4_zero_m2_cva_fa_an017.yaml")
    b = runner.load(LADDER / "calibration_m2_cva_fa_an017.yaml")
    assert a["modifications"] == b["modifications"]
    assert a["conditions"] == [{"name": "edge_gain:mal->p1", "value": 0.0}]
    assert a["profiles"] == ["virgin_female"] and a["seeds"] == b["seeds"] and a["sweep_points"] == b["sweep_points"]
    runner.check_frozen(LADDER / "h4_zero_m2_cva_fa_an017.yaml", LADDER / "FROZEN.yaml")
