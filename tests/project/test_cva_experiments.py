"""The cVA-corrected ladder files (plan 2026-11-18, Task 10; DEC-035): each copies its M2 file, keeps its seeds and
profiles, is frozen, and the dopamine-state file takes its gain from the ledger (dopamine.fitted_gain)."""
import pytest

from flytrap.core import params, runner

LADDER = runner.EXPERIMENTS / "ladder"
TWINS = {"calibration_m2_cva": "calibration_m2", "calibration_shuffled_m2_cva": "calibration_shuffled_m2",
         "h2_lesions_m2_da_cva": "h2_lesions_m2_da"}


@pytest.mark.parametrize("new, old", TWINS.items())
def test_cva_file_copies_its_m2_twin(new, old):
    a, b = runner.load(LADDER / f"{new}.yaml"), runner.load(LADDER / f"{old}.yaml")
    for key in ("profiles", "sweep_points", "seeds", "background", "readout"):
        assert a[key] == b[key], key
    held = {"lesion:or67d_orn", "lesion:gr32a_grn"}  # held out (split.yaml); only h2_lesions_m2_da may run them
    assert a["conditions"] == [c for c in b["conditions"] if c["name"] not in held]
    assert a["name"] == new


@pytest.mark.parametrize("new", TWINS)
def test_cva_file_is_frozen(new):
    runner.check_frozen(LADDER / f"{new}.yaml", LADDER / "FROZEN.yaml")


def test_dopamine_state_uses_the_fitted_gain():
    mods = runner.load(LADDER / "h2_lesions_m2_da_cva.yaml")["modifications"]
    gain = [m for m in mods if m["name"] == "edge_gain:mal->p1"]
    assert len(gain) == 1 and gain[0]["value"] == params.get("dopamine.fitted_gain")
