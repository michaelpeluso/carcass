"""scripts/c2/score_ladder.py on synthetic rows: the ceiling gates the test items, the intact-response gate the H2
items, reserved items are scored on m2 only (the downstream items also on m0), and a cell that hasn't run is reported."""
import importlib.util
import itertools

import pandas as pd

from flytrap.core.config import ROOT

SETTINGS = {"alpha": 0.05, "bootstrap_resamples": 50, "bootstrap_seed": 0, "taps_per_cell": 40,
            "saturation_yes_rate": 0.9, "ceiling_item": "CAL-MALE"}
spec = importlib.util.spec_from_file_location("score_ladder", ROOT / "scripts" / "c2" / "score_ladder.py")
sl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sl)


def item(id_, a, b, direction, points=(0, 1)):
    return {"id": id_, "phenotype": "p", "source": "s", "a": {"condition": a[0], "profile": a[1]},
            "b": {"condition": b[0], "profile": b[1]}, "direction": direction, "measure": "yes_rate",
            "sweep_points": list(points)}


RULES = {"settings": SETTINGS,
         "calibration": [item("CAL-FEMALE-NOCUE", ("baseline", "virgin_female"), ("baseline", "no_cue"), "greater"),
                         item("CAL-FEMALE-SHUFFLED", ("baseline", "virgin_female"), ("shuffled_wiring", "virgin_female"),
                              "greater"),
                         item("CAL-MALE", ("baseline", "male"), ("baseline", "virgin_female"), "less")],
         "test": {"experiments": [], "items": [item("TEST-X", ("lesion:gr32a_grn", "male"), ("baseline", "male"),
                                                    "greater")]},
         "reserved": [item("RES-P1-LESION", ("lesion:p1", "virgin_female"), ("baseline", "virgin_female"), "less"),
                      item("RES-OA-MALE", ("lesion:octopamine", "male"), ("baseline", "male"), "greater"),
                      item("RES-D-ONE", ("baseline", "rubin:x"), ("baseline", "no_cue"), "greater", (1,))]}


def rows(yes: dict, model="ambient", n=40) -> pd.DataFrame:
    """yes: (condition, profile, point) -> number of yes taps out of n."""
    out = []
    for (condition, profile, point), k in yes.items():
        out += [{"model": model, "condition": condition, "profile": profile, "sweep_point": point, "seed": i,
                 "yes": float(i < k), "song_dn_spikes": float(i < k), "p1_spikes": 0.0} for i in range(n)]
    return pd.DataFrame(out)


def every(frame):
    """A loader that returns the same rows for any files."""
    return lambda files: frame


def calibration(male_point0=5):
    """Female 30/40 above no cue 2/40 at both points; male below female only at point 0 (the ceiling)."""
    base = {}
    for p in (0, 1):
        base[("baseline", "virgin_female", p)] = 30
        base[("baseline", "no_cue", p)] = 2
        base[("shuffled_wiring=0", "virgin_female", p)] = 2
        base[("baseline", "male", p)] = male_point0 if p == 0 else 30
    return base


def test_test_items_are_scored_only_at_the_ceiling_points_and_h0_only_on_m2():
    cal = rows(calibration())
    extra = rows({("lesion:gr32a_grn", "male", 0): 30, ("lesion:gr32a_grn", "male", 1): 39})
    for rung in ("m1", "m2"):
        out = sl.score_rows(rung, every(pd.concat([cal, extra])), RULES, 0.044)
        assert out["calibration"]["ceiling_points"] == [0]
        test = out["tests"][0]
        assert list(test["points"]) == [0] and test["passes"]
        assert out["h0_scored"] is (rung == "m2")


def test_h2_items_are_gated_on_the_intact_cue_driving_a_response():
    yes = calibration()
    yes[("baseline", "virgin_female", 1)] = 2          # at point 1 the female drives nothing above no cue
    cal = rows(yes)
    lesion = rows({("lesion:p1", "virgin_female", 0): 10, ("lesion:p1", "virgin_female", 1): 0})
    out = sl.score_rows("m2", every(pd.concat([cal, lesion])), RULES, 0.044)
    h2 = next(r for r in out["reserved"] if r["id"] == "RES-P1-LESION")
    assert h2["gated_points"] == [0] and list(h2["points"]) == [0]
    assert h2["shiu_phenotype"] == {0: True}           # 10/30 is at or below 80% of intact


def test_reserved_items_by_rung_and_unrun_cells_reported():
    cal = rows(calibration())
    m0 = sl.score_rows("m0", every(cal), RULES, 0.044)["reserved"]
    assert [r["id"] for r in m0] == ["RES-D-ONE"] and "not_run" in m0[0]
    assert sl.score_rows("m1", every(cal), RULES, 0.044)["reserved"] == []
    m2 = sl.score_rows("m2", every(cal), RULES, 0.044)["reserved"]
    oa = next(r for r in m2 if r["id"] == "RES-OA-MALE")
    assert oa["scored"] is False and "not_run" in oa


def test_each_item_group_reads_only_its_own_files():
    """No cell is pooled across files: the test items read the test file's own baseline, RES-DA reads dopamine_m2 with
    calibration_m2's baseline (not h4_sweep_m2), RES-D reads the downstream file alone (its own no-cue)."""
    groups = sl.ITEM_FILES
    assert groups["test"]("m2") == ["h0_test_m2"]
    assert groups["RES-DA-"]("m2") == ["dopamine_m2", "calibration_m2"]
    assert groups["RES-OA-"]("m2") == ["octopamine_m2", "calibration_m2"]
    assert groups["RES-D-"]("m0") == ["downstream_m0"]
    assert set(groups["RES-P1-"]("m2")) == set(groups["RES-MAL-"]("m2")) == {"h2_lesions_m2", "calibration_m2"}


def test_a_tap_present_in_two_files_is_refused():
    cal = rows(calibration())
    try:
        sl.no_duplicates(pd.concat([cal, cal]))
    except ValueError as e:
        assert "more than once" in str(e)
    else:
        raise AssertionError("duplicated taps were pooled")


def test_a_second_model_on_the_rung_gets_its_own_ceiling():
    cal = rows(calibration())
    state = rows({("baseline", "male", 0): 30, ("baseline", "male", 1): 2, ("baseline", "virgin_female", 0): 30,
                  ("baseline", "virgin_female", 1): 30, ("lesion:gr32a_grn", "male", 1): 30}, model="state")
    assert sl.ceiling_for(state, RULES, "state") == [1]


def test_a_rung_whose_taps_were_all_already_singing_is_reported_not_crashed():
    """M0a: every tap finds the model singing, so no cell has a yes/no (C3b). Items are undecided, C3a doesn't
    trigger, the ceiling is empty, and every cell lists its decided taps."""
    cal = rows(calibration()).assign(already_singing=1.0)
    cal["yes"] = float("nan")
    out = sl.score_rows("m0a", every(cal), RULES, 0.044)
    assert out["calibration"]["c3a"]["triggered"] is False
    assert all("undecided" in i and not i["scored"] and not i["passes"] for i in out["calibration"]["items"])
    assert out["calibration"]["ceiling_points"] == []
    cells = out["cells"]["calibration_m0a+calibration_shuffled_m0a"]
    assert all(c["decided_n"] == 0 and c["n"] == 40 and c["already_singing"] == 1.0 for c in cells)


def test_cells_are_listed_for_every_group_of_files_read():
    cal = rows(calibration())
    out = sl.score_rows("m2", every(cal), RULES, 0.044)
    assert {"calibration_m2+calibration_shuffled_m2", "h0_test_m2", "h2_lesions_m2+calibration_m2"} <= set(out["cells"])
    assert all("decided_n" in c for group in out["cells"].values() for c in group)


def test_h1_fits_the_small_combinations_and_scores_the_large_ones():
    """A pass/fail world (yes needs the female cue and no Gr32a cue): pass/fail predicts the held-out mixtures
    better, and the one- and two-cue combinations are the training set."""
    cues = ["f_cells_fore", "m_cells_fore", "gr32a_grn", "or67d_orn"]
    combos = [c for r in range(1, 5) for c in itertools.combinations(cues, r)]
    yes = {("baseline", "combo:" + "+".join(c), p): (38 if "f_cells_fore" in c and "gr32a_grn" not in c else 2) for c in combos for p in (0, 1)}
    out = sl.h1(rows(yes), "ambient", [0, 1])
    assert len(out["train"]) == 10 and len(out["test"]) == 5
    assert all(len(p.split("+")) >= 3 for p in out["test"])
    for point in (0, 1):
        r = out["points"][point]
        assert r["scored"] and r["better"] == "veto"
        assert r["veto"]["require"] == ["f_cells_fore"] and r["veto"]["veto"] == ["gr32a_grn"]
        assert r["counts"]["combo:gr32a_grn"] == {"yes": 2, "decided_n": 40}


def test_h1_keys_its_points_by_plain_int_so_the_score_file_can_be_written():
    """score_rows passes the run's sweep points as numpy integers; json refuses those as dict keys."""
    import json

    import numpy as np
    frame = rows({("baseline", "combo:f_cells_fore", 0): 5, ("baseline", "combo:m_cells_fore", 0): 5})
    out = sl.h1(frame, "ambient", [np.int64(0)])
    assert list(out["points"]) == [0] and type(next(iter(out["points"]))) is int
    json.dumps(out, default=str)


def test_h1_reports_a_point_where_a_combination_has_no_decided_tap():
    frame = rows({("baseline", "combo:f_cells_fore", 0): 5, ("baseline", "combo:m_cells_fore", 0): 5})
    frame.loc[frame["profile"] == "combo:m_cells_fore", "yes"] = float("nan")
    out = sl.h1(frame, "ambient", [0])
    assert out["points"][0]["scored"] is False and "no taps" in out["points"][0]["reason"]
