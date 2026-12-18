"""scripts/c2/decision_m2.py: the readers map each decision measure to its row of experiments/ladder/outcomes.md
(DEC-031), saturation, ignition and floor are read before any row, and a file that hasn't run is reported."""
import importlib.util

import pandas as pd

from flytrap.core.config import ROOT

spec = importlib.util.spec_from_file_location("decision_m2", ROOT / "scripts" / "c2" / "decision_m2.py")
dm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dm)

SETTINGS = {"alpha": 0.05, "bootstrap_resamples": 50, "bootstrap_seed": 0, "taps_per_cell": 40,
            "saturation_yes_rate": 0.9, "ceiling_item": "CAL-MALE"}
CUES = ["f_cells_fore", "m_cells_fore", "gr32a_grn", "or67d_orn"]


def change(dc=0.0, c_verdict="unchanged", dd=0.0, d_verdict="unchanged"):
    return {"c": {"change": dc, "ci": [dc - 0.1, dc + 0.1], "verdict": c_verdict},
            "d": {"change": dd, "ci": [dd - 0.1, dd + 0.1], "verdict": d_verdict}}


# --- dopamine and octopamine ---------------------------------------------------------------------------------------
def test_dopamine_rows():
    assert dm.read_dopamine(change(dc=-0.8, c_verdict="changed"), saturated=False)["row"] == "c_falls"
    assert dm.read_dopamine(change(dd=-0.9, d_verdict="changed"), saturated=False)["row"] == "d_falls"
    assert dm.read_dopamine(change(c_verdict="can't tell"), saturated=False)["row"] == "neither"
    assert dm.read_dopamine(change(dc=0.8, c_verdict="changed"), saturated=False)["row"] == "none"


def test_a_saturated_cell_reads_cant_tell_whatever_the_estimate():
    out = dm.read_dopamine(change(dc=-0.8, c_verdict="changed"), saturated=True)
    assert out["row"] == "saturated" and "can't tell" in out["reading"].lower()
    assert dm.read_octopamine(change(dd=-0.9, d_verdict="changed"), saturated=True, male_rises=True)["row"] == "saturated"
    assert dm.is_saturated([(5, 40), (40, 40)]) and dm.is_saturated([(0, 12), (3, 40)])
    assert not dm.is_saturated([(1, 40), (39, 40)])


def test_octopamine_rows():
    falls = change(dd=-0.9, d_verdict="changed")
    assert dm.read_octopamine(falls, saturated=False, male_rises=True)["row"] == "pass"
    assert dm.read_octopamine(change(), saturated=False, male_rises=False)["row"] == "wiring"
    assert dm.read_octopamine(change(), saturated=False, male_rises=True)["row"] == "none"


# --- ethanol -------------------------------------------------------------------------------------------------------
def cells(yes=20, n=40, singing=0.0, k=15):
    return pd.DataFrame({"yes": [yes] * k, "decided_n": [n] * k, "already_singing": [singing] * k})


def effect(p, intercept_ci, deltas):
    return {"interaction_p": p, "intercept": {"change": sum(intercept_ci) / 2, "ci": list(intercept_ci)},
            "weights": {c: {"change": d, "ci": [d - 0.1, d + 0.1]} for c, d in zip(CUES, deltas)}}


BASE_W = pd.Series([0.0, 1.0, -1.0, -1.0, -1.0], index=["intercept", *CUES])


def test_ignition_and_floor_are_read_before_saturation_and_fits():
    sat = cells(yes=0, n=2, singing=0.95)
    assert dm.read_ethanol(0.8, None, BASE_W, cells(), sat, SETTINGS)["row"] == "ignition"
    floor = cells(yes=1, n=40)
    assert dm.read_ethanol(1.6, effect(0.5, (-0.6, -0.2), [0] * 4), BASE_W, cells(), floor, SETTINGS)["row"] == "floor"
    assert dm.read_ethanol(0.8, None, BASE_W, cells(), cells(), SETTINGS)["row"] == "not_fitted"
    assert dm.read_ethanol(0.8, effect(0.5, (0.2, 0.6), [0] * 4), BASE_W, cells(yes=40), cells(),
                           SETTINGS)["row"] == "saturated"


def test_uniform_shift_and_myopia_are_told_apart():
    uniform = effect(0.5, (0.2, 0.6), [0, 0, 0, 0])
    assert dm.read_ethanol(0.8, uniform, BASE_W, cells(), cells(), SETTINGS)["row"] == "disinhibition"
    assert dm.read_ethanol(1.25, uniform, BASE_W, cells(), cells(), SETTINGS)["row"] == "none"   # wrong direction
    myopia = effect(0.001, (0.0, 0.1), [0.0, 0.5, 0.5, 0.5])        # inhibitory weights move toward 0, F doesn't
    assert dm.read_ethanol(0.8, myopia, BASE_W, cells(), cells(), SETTINGS)["row"] == "myopia"
    reversed_ = effect(0.001, (0.0, 0.1), [0.0, -0.5, -0.5, -0.5])  # gain > 1: away from 0 is the myopia pattern
    assert dm.read_ethanol(1.25, reversed_, BASE_W, cells(), cells(), SETTINGS)["row"] == "myopia"
    f_most = effect(0.001, (0.0, 0.1), [-0.9, 0.1, 0.1, 0.1])
    assert dm.read_ethanol(0.8, f_most, BASE_W, cells(), cells(), SETTINGS)["row"] == "other"


# --- H4 ------------------------------------------------------------------------------------------------------------
def test_h4_fit_only_when_the_target_is_bracketed():
    below = [(0.0, 50, 136), (0.5, 52, 136), (1.0, 53, 136)]
    assert dm.h4_fit(below, 0.442) is None
    bracket = [(0.0, 60, 100), (0.2, 30, 100), (1.0, 10, 100)]
    fit = dm.h4_fit(bracket, 0.442)
    assert fit["between"] == [0.0, 0.2] and 0.0 < fit["g"] < 0.2


def test_h4_rows():
    fails = {"passes": False, "points": {0: {"passes": False, "ratio": 1.1}, 1: {"passes": True, "ratio": 1.5}}}
    assert dm.read_h4(fails, {0: True, 1: True}, 9.4)["row"] == "deny"
    assert dm.read_h4(fails, {0: False, 1: False}, 9.4)["row"] == "against"
    passes = {"passes": True, "points": {0: {"passes": True, "ratio": 8.0}}}
    out = dm.read_h4(passes, {0: False}, 9.4)
    assert out["row"] == "passes" and out["ratios"] == {0: 8.0} and out["fly_ratio"] == 9.4


def test_rung_reading_names_the_first_rung_each_item_passes_on():
    def score(passing):
        return {"calibration": {"items": [{"id": i, "passes": i in passing} for i in ("A", "B", "C")]}}
    out = dm.rung_reading({"m0": score({"A"}), "m1": score({"A", "B"}), "m2": score({"A", "B"})})
    assert out["first_pass"] == {"A": "m0", "B": "m1", "C": None}
    assert out["rows"] == ["first_later", "no_rung"]


# --- synthesis -----------------------------------------------------------------------------------------------------
def triple(c="unchanged", d="unchanged", w="not measured"):
    return {"c": c, "d": d, "reweighting": w}


def test_synthesis():
    lever = {"dopamine": {0: triple(c="falls")}, "octopamine": {0: triple(c="falls")}}
    assert dm.synthesis(lever)[0]["reading"] == "one lever"
    separable = {"dopamine": {0: triple(c="falls")}, "octopamine": {0: triple(d="falls")}}
    assert dm.synthesis(separable)[0]["reading"] == "separable"
    # a state that moves nothing shows no second component
    single = {"dopamine": {0: triple()}, "octopamine": {0: triple(d="falls")}}
    assert dm.synthesis(single)[0]["reading"] == "can't tell: only octopamine moves a term"
    one = {"dopamine": {0: triple(c="falls")}, "octopamine": {0: triple(c="can't tell", d="can't tell")}}
    assert dm.synthesis(one)[0]["reading"].startswith("can't tell")
    still = {"dopamine": {0: triple()}, "octopamine": {0: triple()}}
    assert dm.synthesis(still)[0]["reading"] == "no state moves any term"
    # reweighting is compared only where both states measured it
    mixed = {"dopamine": {0: triple(c="falls")}, "ethanol=0.8": {0: triple(c="falls", w="yes")}}
    assert dm.synthesis(mixed)[0]["reading"] == "one lever"


# --- end to end ----------------------------------------------------------------------------------------------------
def rows(yes: dict, model="ambient", n=40) -> pd.DataFrame:
    out = []
    for (condition, profile, point), k in yes.items():
        out += [{"model": model, "condition": condition, "profile": profile, "sweep_point": point, "seed": i,
                 "yes": float(i < k), "song_dn_spikes": float(i < k), "p1_spikes": 1.0, "already_singing": False}
                for i in range(n)]
    return pd.DataFrame(out)


def item(id_, a, b):
    return {"id": id_, "phenotype": "p", "source": "s", "a": {"condition": a[0], "profile": a[1]},
            "b": {"condition": b[0], "profile": b[1]}, "direction": "greater", "measure": "yes_rate",
            "sweep_points": [0, 1]}


RULES = {"settings": SETTINGS,
         "calibration": [item("CAL-FEMALE-NOCUE", ("baseline", "virgin_female"), ("baseline", "no_cue")),
                         item("CAL-MALE", ("baseline", "virgin_female"), ("baseline", "male"))],
         "test": {"experiments": [], "items": []},
         "reserved": [item("RES-DA-NO-INHIBITION", ("edge_gain:mal->p1=0.0", "virgin_female"),
                           ("baseline", "virgin_female")),
                      item("RES-OA-MALE", ("lesion:octopamine", "male"), ("baseline", "male"))]}


def test_compute_reads_dopamine_and_reports_unrun_files():
    cal = {}
    for p in (0, 1):
        cal |= {("baseline", "virgin_female", p): 20, ("baseline", "no_cue", p): 2, ("baseline", "male", p): 10,
                ("shuffled_wiring=0", "virgin_female", p): 2}
    da = {("edge_gain:mal->p1=0.0", "virgin_female", p): 34 for p in (0, 1)}
    da |= {("edge_gain:mal->p1=0.0", "male", p): 24 for p in (0, 1)}
    files = {"calibration_m2": rows(cal), "dopamine_m2": rows(da)}

    def load(names):
        found = [files[n] for n in names if n in files]
        return pd.concat(found, ignore_index=True) if found else None

    out = dm.compute(load, RULES, scores={})
    assert out["dopamine"]["points"][0]["sdt"]["base"] == dm.decision.sdt((20, 40), (10, 40))
    assert out["dopamine"]["points"][0]["reading"]["row"] in {*dm.DOPAMINE_ROWS, *dm.SPECIAL}
    assert out["dopamine"]["points"][0]["sdt"]["c"]["change"] < 0          # more yeses to both profiles
    for section in ("octopamine", "ethanol", "h4"):
        assert out[section] == {"status": "not run"}
    assert set(out["synthesis"]) == {0, 1}
    assert "## H5" in dm.markdown(out)


def test_f1_dopamine_set_reads_each_state_against_its_own_calibration():
    # DEC-042: in f1_da the g = 0 file (wiring-alone label) is read against the fitted state's cells (its own label)
    wiring, da = {}, {}
    for p in (0, 1):
        wiring |= {("baseline", "virgin_female", p): 2, ("baseline", "no_cue", p): 1, ("baseline", "male", p): 1,
                   ("shuffled_wiring=0", "virgin_female", p): 1}
        da |= {("baseline", "virgin_female", p): 18, ("baseline", "male", p): 3}
    g0 = {("edge_gain:mal->p1=0.0", "virgin_female", p): 30 for p in (0, 1)}
    g0 |= {("edge_gain:mal->p1=0.0", "male", p): 6 for p in (0, 1)}
    files = {"calibration_m2_cva_fa": rows(wiring, model="wiring"),
             "calibration_m2_cva_da_fa": rows(da, model="fitted"), "dopamine_m2_cva_fa": rows(g0, model="wiring")}

    def load(names):
        found = [files[n] for n in names if n in files]
        return pd.concat(found, ignore_index=True) if found else None

    fitted = dm.compute(load, RULES, scores={}, files=dm.SETS["f1_da"])
    assert fitted["model"] == "fitted" and fitted["dopamine"]["model"] == "wiring"
    assert fitted["dopamine"]["points"][0]["sdt"]["base"] == dm.decision.sdt((18, 40), (3, 40))
    alone = dm.compute(load, RULES, scores={}, files=dm.SETS["f1_wiring"])
    assert alone["dopamine"]["points"][0]["sdt"]["base"] == dm.decision.sdt((2, 40), (1, 40))
    for out in (fitted, alone):
        assert out["h4"] == {"status": "not rerun on this set (DEC-042)"}
        assert out["octopamine"] == {"status": "not run"} and out["ethanol"] == {"status": "not run"}
    assert "fitted dopamine state" in dm.markdown(fitted)


def test_run_sets_name_frozen_files():
    frozen = set(dm.sl.FROZEN.read_text(encoding="utf-8").replace(".yaml:", " ").split())
    for name, files in dm.SETS.items():
        for key in ("c3a", "base", "dopamine", "octopamine", "combos", "ethanol", "h4"):
            for f in ([files[key]] if isinstance(files[key], str) else files[key] or []):
                assert f in frozen, (name, f)
