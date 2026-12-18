"""experiments/split.yaml (ISS-006): every item names registered conditions and profiles and catalogued papers, and
the experiment files produce every cell the items compare."""
import re

import pytest

from flytrap.conditions import CONDITIONS
from flytrap.core import config, literature, runner, split
from flytrap.stimuli import cues

SPLIT = runner.EXPERIMENTS / "split.yaml"
CALIBRATION_FILES = ("calibration.yaml", "calibration_shuffled.yaml")
C5 = "sign_excitatory:f_cells_fore+vab3"   # scaffold C5, the one modification calibration may adopt (DEC-012)

pytestmark = pytest.mark.skipif(not SPLIT.exists(), reason="no split file yet")


def _cells(item):
    for side in ("a", "b"):
        cell = item[side]
        for point in ([cell["sweep_point"]] if "sweep_point" in cell else item["sweep_points"]):
            yield cell["condition"], cell["profile"], point


def _produced(files):
    out = set()
    for name in files:
        spec = runner.load(runner.EXPERIMENTS / name)
        for c in spec["conditions"]:
            for label in {c["name"], runner.label(c)}:
                out |= {(label, p, s) for p in spec["profiles"] for s in spec["sweep_points"]}
    return out


def test_the_split_loads_and_names_registered_things():
    s = split.load(SPLIT)
    for _, item in split.items(s):
        for condition, profile, _ in _cells(item):
            CONDITIONS.get(condition.split("=")[0])
            cues.PROFILES.get(profile)
        for key in re.findall(r"\b[a-z]+\d{4}\b", item["source"]):
            assert key in literature.papers(), f"{item['id']}: {key} is not catalogued"


def test_experiment_files_produce_every_calibration_and_test_cell():
    s = split.load(SPLIT)
    calibration = _produced(CALIBRATION_FILES)
    for item in s["calibration"]:
        missing = set(_cells(item)) - calibration
        assert not missing, f"{item['id']}: no calibration file produces {missing}"
    for name in s["test"]["experiments"]:
        test = _produced([name])
        for item in s["test"]["items"]:
            missing = set(_cells(item)) - test
            assert not missing, f"{item['id']}: {name} doesn't produce {missing}"


def test_each_c5_file_is_its_twin_plus_c5_only():
    """calibration_c5.yaml and h0_test_c5.yaml (run only if calibration adopts C5) differ from their wiring-alone twins
    only by the C5 modification (same seeds, so taps are paired), so nothing about them is chosen after calibration is
    seen."""
    for twin, c5 in (("calibration.yaml", "calibration_c5.yaml"),
                     ("calibration_shuffled.yaml", "calibration_shuffled_c5.yaml"), ("h0_test.yaml", "h0_test_c5.yaml")):
        a, b = (runner.load(runner.EXPERIMENTS / n) for n in (twin, c5))
        assert [runner.label(m) for m in b["modifications"]] == [C5] and not a["modifications"]
        for key in ("conditions", "profiles", "sweep_points", "seeds", "engine", "readout"):
            assert a[key] == b[key], f"{c5}: {key} differs from {twin}"


def test_calibration_files_use_no_held_out_condition():
    held = split.held_out_conditions(split.load(SPLIT))
    for name in CALIBRATION_FILES + ("calibration_c5.yaml", "calibration_shuffled_c5.yaml"):
        spec = runner.load(runner.EXPERIMENTS / name)
        used = {runner.label(c) for c in spec["conditions"] + spec["modifications"]}
        assert not used & held, f"{name} uses held-out conditions {used & held}"


# --- the ladder (DEC-016, DEC-022, DEC-028) --------------------------------------------------------------------------
LADDER = runner.EXPERIMENTS / "ladder"
NOT_EXPERIMENTS = ("split.yaml", "vision_items.yaml", "discrimination_da.yaml", "FROZEN.yaml", "PREREGISTERED.yaml",
                   "TEST_RUNS.yaml")
RUNGS = ("m0", "m0a", "m1", "m2")
GAP = "gap_junctions:antennal_lobe"


def _ladder(name):
    return runner.load(LADDER / name)


def _produced_in(folder, files):
    out = set()
    for name in files:
        spec = runner.load(folder / name)
        for c in spec["conditions"]:
            for label in {c["name"], runner.label(c)}:
                out |= {(label, p, s) for p in spec["profiles"] for s in spec["sweep_points"]}
    return out


def test_ladder_items_name_registered_things_and_catalogued_papers():
    s = split.load(LADDER / "split.yaml")
    for _, item in split.items(s):
        for condition, profile, _ in _cells(item):
            CONDITIONS.get(condition.split("=")[0])
            cues.PROFILES.get(profile)
        for key in re.findall(r"\b[a-z]+\d{4}\b", item["source"]):
            assert key in literature.papers(), f"{item['id']}: {key} is not catalogued"


def test_every_rung_produces_every_calibration_and_test_cell():
    s = split.load(LADDER / "split.yaml")
    for rung in RUNGS:
        calibration = _produced_in(LADDER, [f"calibration_{rung}.yaml", f"calibration_shuffled_{rung}.yaml"])
        for item in s["calibration"]:
            missing = set(_cells(item)) - calibration
            assert not missing, f"{rung} {item['id']}: no calibration file produces {missing}"
    for name in s["test"]["experiments"]:
        produced = _produced_in(LADDER, [name])
        for item in s["test"]["items"]:
            assert not set(_cells(item)) - produced, f"{item['id']}: {name} doesn't produce it"


def test_every_reserved_item_is_produced_on_m2():
    s = split.load(LADDER / "split.yaml")
    m2 = [p.name for p in LADDER.glob("*_m2*.yaml") if not p.name.startswith(("h0_test", "h2_lesions_m2_da"))]
    produced = _produced_in(LADDER, m2)
    for item in s["reserved"]:
        assert not set(_cells(item)) - produced, f"{item['id']}: no M2 file produces {set(_cells(item)) - produced}"


def test_each_rung_is_the_rung_below_plus_one_change():
    specs = {r: _ladder(f"calibration_{r}.yaml") for r in RUNGS}
    mods = {r: [runner.label(m) for m in specs[r]["modifications"]] for r in RUNGS}
    assert specs["m0"]["background"] == "none" and not mods["m0"]
    assert specs["m0a"]["background"] == "ambient" and not mods["m0a"]
    assert mods["m1"] == [GAP] and mods["m2"] == [GAP, C5]
    assert all(specs[r]["background"] == "ambient" for r in ("m1", "m2"))


def test_rung_twins_share_seeds_profiles_and_readout():
    for rung in RUNGS:
        cal, h0 = _ladder(f"calibration_{rung}.yaml"), _ladder(f"h0_test_{rung}.yaml")
        assert cal["seeds"] == {"start": 0, "n": 200} and h0["seeds"] == {"start": 2000, "n": 200}
        assert cal["modifications"] == h0["modifications"] and cal["background"] == h0["background"]
    base = _ladder("calibration_m2.yaml")
    corrected = {"_m2_cva_fa.yaml": _ladder("calibration_m2_cva_fa.yaml"),       # twins on the corrected model
                 "_m2_cva_da_fa.yaml": _ladder("calibration_m2_cva_da_fa.yaml"),  # (DEC-039, DEC-041)
                 "_m2_cva_fa_an017.yaml": _ladder("calibration_m2_cva_fa_an017.yaml")}  # DEC-044's model
    for path in LADDER.glob("*_m2*.yaml"):
        spec = runner.load(path)
        if path.name.startswith(("h0_test", "h2_lesions_m2_da", "h2_lesions_m2_cva", "calibration_shuffled",
                                 "calibration_m2_")):
            continue
        twin = next((cal for end, cal in corrected.items() if path.name.endswith(end)), base)
        assert "_cva" not in path.name or twin is not base, path.name
        assert spec["seeds"] == twin["seeds"] and spec["modifications"] == twin["modifications"], path.name
        assert spec["readout"] == "song_initiation" and spec["background"] == "ambient", path.name


@pytest.mark.parametrize("wiring_name, da_name", [("h2_lesions_m2_cva_fa", "h2_lesions_m2_da_cva_fa"),
                                                  ("h0_test_m2_cva_fa", "h0_test_m2_cva_da_fa"),
                                                  ("downstream_m2_cva_fa", "downstream_m2_cva_da_fa"),
                                                  ("h2_lesions_m2_cva_f1", "h2_lesions_m2_da_cva_f1"),
                                                  ("h0_test_m2_cva_f1", "h0_test_m2_cva_da_f1"),
                                                  ("octopamine_m2_cva_fa", "octopamine_m2_cva_da_fa"),
                                                  ("h1_combos_m2_cva_fa", "h1_combos_m2_cva_da_fa"),
                                                  ("ethanol_m2_cva_fa", "ethanol_m2_cva_da_fa")])
def test_wiring_alone_lesion_twin_matches_its_dopamine_twin(wiring_name, da_name):
    # each wiring-alone file is its dopamine twin without the dopamine gain: same seeds, cells and readout
    wiring, da = _ladder(f"{wiring_name}.yaml"), _ladder(f"{da_name}.yaml")
    dopamine = [m for m in da["modifications"] if m["name"] == "edge_gain:mal->p1"]
    assert len(dopamine) == 1
    assert wiring["modifications"] == [m for m in da["modifications"] if m not in dopamine]
    for key in ("conditions", "profiles", "sweep_points", "seeds", "background", "engine", "readout"):
        assert wiring[key] == da[key], key
    assert (wiring.get("retest_of"), wiring.get("decision")) == (da.get("retest_of"), da.get("decision"))


def test_retests_repeat_their_target_and_name_a_decision():
    # ISS-029, DEC-040: a retest keeps its target's conditions, profiles, sweep points and seeds (same taps)
    retests = [p for p in LADDER.glob("*.yaml") if p.name not in NOT_EXPERIMENTS and "retest_of" in runner.load(p)]
    assert {p.name for p in retests} >= {"h0_test_m2_cva_da_fa.yaml", "h0_test_m2_cva_fa.yaml"}
    for path in retests:
        spec = runner.load(path)
        target = _ladder(spec["retest_of"])
        assert re.fullmatch(r"DEC-\d{3}", spec["decision"]), path.name
        for key in ("conditions", "profiles", "sweep_points", "seeds", "readout"):
            assert spec[key] == target[key], (path.name, key)


def test_ladder_calibration_files_use_no_held_out_condition():
    held = split.held_out_conditions(split.load(LADDER / "split.yaml"))
    tests = set(split.load(LADDER / "split.yaml")["test"]["experiments"])
    for path in LADDER.glob("*.yaml"):
        if path.name in tests or path.name in NOT_EXPERIMENTS:
            continue
        spec = runner.load(path)
        if "retest_of" in spec:                    # a declared retest of a test that ran (ISS-029, DEC-040)
            assert runner.guard(spec, path, LADDER / "FROZEN.yaml") is True, path.name
            continue
        used = {runner.label(c) for c in spec["conditions"] + spec["modifications"]}
        assert not used & held, f"{path.name} uses held-out conditions {used & held}"


@pytest.mark.parametrize("f1_name, fa_name, added", [("h2_lesions_m2_da_cva_f1", "h2_lesions_m2_da_cva_fa", ["no_cue"]),
                                                     ("h2_lesions_m2_cva_f1", "h2_lesions_m2_cva_fa", ["no_cue"]),
                                                     ("h0_test_m2_cva_da_f1", "h0_test_m2_cva_da_fa", []),
                                                     ("h0_test_m2_cva_f1", "h0_test_m2_cva_fa", [])])
def test_f1_reruns_repeat_their_pre_f1_twin(f1_name, fa_name, added):
    # DEC-042: the F1 reruns keep the pre-F1 files' taps (regression check), the H2 files adding only no_cue (ISS-021)
    f1, fa = _ladder(f"{f1_name}.yaml"), _ladder(f"{fa_name}.yaml")
    assert f1["profiles"] == added + fa["profiles"]
    for key in ("conditions", "modifications", "sweep_points", "seeds", "background", "engine", "readout", "retest_of"):
        assert f1.get(key) == fa.get(key), key
    assert f1.get("decision") == ("DEC-042" if fa.get("retest_of") else None)


@pytest.mark.parametrize("name, frozen_m2", [("dopamine_m2_cva_fa", "dopamine_m2"),
                                             ("octopamine_m2_cva_da_fa", "octopamine_m2"),
                                             ("h1_combos_m2_cva_da_fa", "h1_combos_m2"),
                                             ("ethanol_m2_cva_da_fa", "ethanol_m2"),
                                             ("downstream_m2_cva_da_fa", "downstream_m2")])
def test_state_files_on_the_corrected_model_keep_frozen_m2_cells(name, frozen_m2):
    # DEC-042: the decision measures on the F1 model run the frozen M2 files' cells, only the modifications differ
    spec, m2 = _ladder(f"{name}.yaml"), _ladder(f"{frozen_m2}.yaml")
    for key in ("conditions", "profiles", "sweep_points", "seeds", "background", "engine", "readout"):
        assert spec[key] == m2[key], key
