"""DEC-043's check files: each copies its F1 calibration twin (modifications, seeds, sweep points, background,
readout, engine) but drives only no_cue and p1a_activation, and is frozen before its first run."""
import pytest

from flytrap.core import runner

LADDER = runner.EXPERIMENTS / "ladder"
TWINS = {"p1a_m2_cva_fa": "calibration_m2_cva_fa", "p1a_m2_cva_da_fa": "calibration_m2_cva_da_fa"}


@pytest.mark.parametrize("new, old", TWINS.items())
def test_p1a_file_copies_its_calibration_twin(new, old):
    a, b = runner.load(LADDER / f"{new}.yaml"), runner.load(LADDER / f"{old}.yaml")
    for key in ("conditions", "modifications", "sweep_points", "seeds", "background", "readout", "engine"):
        assert a[key] == b[key], key
    assert a["profiles"] == ["no_cue", "p1a_activation"]
    assert "no_cue" in b["profiles"]          # the leak check compares the two files' no_cue rows
    assert a["name"] == new


@pytest.mark.parametrize("new", TWINS)
def test_p1a_file_is_frozen(new):
    runner.check_frozen(LADDER / f"{new}.yaml", LADDER / "FROZEN.yaml")
