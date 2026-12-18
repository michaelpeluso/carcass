"""DEC-045's antenna files: each copies its F1 calibration twin (modifications, seeds, sweep points, background,
readout, engine), adds lesion:antenna beside baseline on no_cue, virgin and mated females, and is frozen before its
first run."""
import pytest

from flytrap.core import runner

LADDER = runner.EXPERIMENTS / "ladder"
TWINS = {"antenna_m2_cva_fa": "calibration_m2_cva_fa", "antenna_m2_cva_da_fa": "calibration_m2_cva_da_fa"}


@pytest.mark.parametrize("new, old", TWINS.items())
def test_antenna_file_copies_its_calibration_twin(new, old):
    a, b = runner.load(LADDER / f"{new}.yaml"), runner.load(LADDER / f"{old}.yaml")
    for key in ("modifications", "sweep_points", "seeds", "background", "readout", "engine"):
        assert a[key] == b[key], key
    assert a["conditions"] == [{"name": "baseline"}, {"name": "lesion:antenna"}]
    assert a["profiles"] == ["no_cue", "virgin_female", "mated_female"]
    assert set(a["profiles"]) <= set(b["profiles"])       # the leak check compares the baseline rows
    assert a["name"] == new


@pytest.mark.parametrize("new", TWINS)
def test_antenna_file_is_frozen(new):
    runner.check_frozen(LADDER / f"{new}.yaml", LADDER / "FROZEN.yaml")
