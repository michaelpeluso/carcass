"""analysis.agreement: items are scored by direction with the source studies' tests, on synthetic results."""
import numpy as np
import pandas as pd
import pytest

from flytrap.analysis import agreement

SETTINGS = {"alpha": 0.05, "bootstrap_resamples": 200, "bootstrap_seed": 0, "taps_per_cell": 50,
            "saturation_yes_rate": 0.9, "ceiling_item": "C1"}


def rows(cells: dict) -> pd.DataFrame:
    """cells: (condition, profile, sweep_point) -> list of (yes, song spikes)."""
    out = []
    for (condition, profile, point), taps in cells.items():
        out += [{"model": "wiring", "condition": condition, "profile": profile, "sweep_point": point, "seed": i,
                 "yes": float(y), "song_dn_spikes": s, "p1_spikes": 0, "premotor_spikes": 0}
                for i, (y, s) in enumerate(taps)]
    return pd.DataFrame(out)


def item(direction="greater", measure="yes_rate", points=(1,), a=("baseline", "virgin_female"),
         b=("baseline", "no_cue"), id_="C1"):
    return {"id": id_, "phenotype": "p", "source": "s", "a": {"condition": a[0], "profile": a[1]},
            "b": {"condition": b[0], "profile": b[1]}, "direction": direction, "measure": measure,
            "sweep_points": list(points)}


def test_a_clear_difference_passes_in_its_direction_only():
    r = rows({("baseline", "virgin_female", 1): [(1, 5)] * 20 + [(0, 0)] * 30,
              ("baseline", "no_cue", 1): [(0, 0)] * 50})
    up = agreement.score_item(r, item("greater"), SETTINGS)
    down = agreement.score_item(r, item("less"), SETTINGS)
    assert up["passes"] and not down["passes"]
    assert up["points"][1]["a"] == pytest.approx(0.4) and up["points"][1]["ratio"] is None   # b rate 0


def test_the_same_item_scores_each_model_from_its_own_rows():
    wiring = rows({("baseline", "virgin_female", 1): [(0, 0)] * 50, ("baseline", "no_cue", 1): [(0, 0)] * 50})
    c5 = wiring.assign(model="c5")
    c5.loc[c5["profile"] == "virgin_female", "yes"] = 1.0
    both = pd.concat([wiring, c5])
    assert not agreement.score_item(both, item(), SETTINGS)["passes"]
    assert agreement.score_item(both, item(), SETTINGS, model="c5")["passes"]


def test_an_item_must_hold_at_every_sweep_point():
    r = rows({("baseline", "virgin_female", 0): [(0, 0)] * 50, ("baseline", "no_cue", 0): [(0, 0)] * 50,
              ("baseline", "virgin_female", 1): [(1, 5)] * 25 + [(0, 0)] * 25, ("baseline", "no_cue", 1): [(0, 0)] * 50})
    scored = agreement.score_item(r, item(points=(0, 1)), SETTINGS)
    assert scored["points"][1]["passes"] and not scored["points"][0]["passes"] and not scored["passes"]


def test_spike_measures_use_a_rank_test():
    r = rows({("baseline", "p1_activation", 1): [(1, s) for s in range(40, 90)],
              ("baseline", "p1_activation", 0): [(1, s) for s in range(10, 60)]})
    it = item(measure="song_dn_spikes", a=("baseline", "p1_activation"), b=("baseline", "p1_activation"))
    it["a"]["sweep_point"], it["b"]["sweep_point"] = 1, 0
    scored = agreement.score_item(r, it, SETTINGS)
    assert scored["passes"] and scored["points"][1]["ratio"] == pytest.approx(64.5 / 34.5)


def test_shuffled_wiring_pools_every_shuffle_seed():
    r = rows({("shuffled_wiring=0", "virgin_female", 1): [(0, 0)] * 10,
              ("shuffled_wiring=1", "virgin_female", 1): [(0, 0)] * 15})
    assert len(agreement.select(r, {"condition": "shuffled_wiring", "profile": "virgin_female"}, 1)) == 25


def test_a_missing_cell_is_an_error_not_a_pass():
    r = rows({("baseline", "virgin_female", 1): [(1, 1)] * 5})
    with pytest.raises(ValueError, match="no rows"):
        agreement.score_item(r, item(), SETTINGS)


def test_ceiling_points_follow_the_ceiling_item():
    scores = [{"id": "C1", "points": {0: {"passes": True}, 1: {"passes": False}}}]
    assert agreement.ceiling_points(scores, SETTINGS) == [0]
    r = rows({("baseline", "virgin_female", 0): [(1, 1)] * 5})
    restricted = agreement.score_item(r, item(points=(0, 1), b=("baseline", "virgin_female")), SETTINGS,
                                      sweep_points=[])
    assert not restricted["scored"] and not restricted["passes"]


def test_saturation_and_threshold():
    r = rows({("baseline", "virgin_female", 1): [(1, s) for s in (1, 2, 3, 10)]})
    cell = {"condition": "baseline", "profile": "virgin_female"}
    assert agreement.saturated(r, cell, [1], SETTINGS)["saturated"]
    rescored = agreement.apply_threshold(r, 3)
    assert rescored["yes"].tolist() == [0.0, 0.0, 1.0, 1.0] and r["yes"].tolist() == [1.0] * 4
    assert not agreement.saturated(rescored, cell, [1], SETTINGS)["saturated"]


def test_saturation_of_a_missing_cell_is_an_error_not_unsaturated():
    """C3a's trigger: a cell that was never run must not read as "not saturated" (which would skip the fallback)."""
    r = rows({("baseline", "virgin_female", 1): [(1, 5)] * 4})
    with pytest.raises(ValueError, match="no rows"):
        agreement.saturated(r, {"condition": "baseline", "profile": "male"}, [1], SETTINGS)
    with pytest.raises(ValueError, match="no rows"):
        agreement.saturated(r, {"condition": "baseline", "profile": "virgin_female"}, [0, 1], SETTINGS)


def test_a_yes_rate_counts_only_taps_that_carry_a_yes_or_no():
    """Taps made while the model already sings (song_initiation, C3b) have no yes/no and leave the rate's sample."""
    a = np.array([1.0, 1.0, np.nan, np.nan, 0.0])
    b = np.array([0.0, 0.0, 0.0, np.nan])
    settings = {"alpha": 0.05, "bootstrap_resamples": 50, "bootstrap_seed": 0}
    out = agreement.compare(a, b, "greater", "yes_rate", settings)
    assert (out["n_a"], out["n_b"]) == (3, 3)
    assert out["a"] == pytest.approx(2 / 3) and out["b"] == 0.0


def test_a_cell_whose_taps_all_lack_a_yes_or_no_is_an_error():
    settings = {"alpha": 0.05, "bootstrap_resamples": 50, "bootstrap_seed": 0}
    with pytest.raises(ValueError, match="no tap"):
        agreement.compare(np.array([np.nan, np.nan]), np.array([0.0]), "greater", "yes_rate", settings)


def test_the_c3a_threshold_leaves_taps_without_a_yes_or_no_without_one():
    table = pd.DataFrame({"song_dn_spikes": [0, 4, 9], "yes": [0.0, 1.0, np.nan], "already_singing": [0.0, 0.0, 1.0]})
    out = agreement.apply_threshold(table, 5)
    assert out["yes"].iloc[:2].tolist() == [0.0, 0.0] and np.isnan(out["yes"].iloc[2])


def test_an_all_undecided_cell_has_no_rate_and_is_not_saturated():
    frame = rows({("baseline", "virgin_female", 0): [(np.nan, 5)] * 4})
    out = agreement.saturated(frame, {"condition": "baseline", "profile": "virgin_female"}, [0], SETTINGS)
    assert out == {"rates": {0: None}, "saturated": False}
    with pytest.raises(agreement.Undecided):
        agreement.compare([np.nan, np.nan], [1.0, 0.0], "greater", "yes_rate", SETTINGS)
