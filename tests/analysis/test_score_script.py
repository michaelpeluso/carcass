"""scripts/c2/score.py: the split's rules in order (C3a per model, then C5, then the ceiling), on synthetic results."""
import importlib.util

import pandas as pd
import pytest

from flytrap.core.config import ROOT

SETTINGS = {"alpha": 0.05, "bootstrap_resamples": 50, "bootstrap_seed": 0, "taps_per_cell": 40,
            "saturation_yes_rate": 0.9, "ceiling_item": "CAL-MALE"}


def _script():
    spec = importlib.util.spec_from_file_location("score", ROOT / "scripts" / "c2" / "score.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


score = _script()


def item(id_, a, b, direction):
    return {"id": id_, "phenotype": "p", "source": "s", "a": {"condition": a[0], "profile": a[1]},
            "b": {"condition": b[0], "profile": b[1]}, "direction": direction, "measure": "yes_rate",
            "sweep_points": [0, 1]}


RULES = {"settings": SETTINGS, "calibration": [
    item("CAL-FEMALE-NOCUE", ("baseline", "virgin_female"), ("baseline", "no_cue"), "greater"),
    item("CAL-FEMALE-SHUFFLED", ("baseline", "virgin_female"), ("shuffled_wiring", "virgin_female"), "greater"),
    item("CAL-MALE", ("baseline", "male"), ("baseline", "virgin_female"), "less")]}


def rows(spikes: dict, model="wiring", n=40) -> pd.DataFrame:
    """spikes: (condition, profile) -> song spikes per tap, the same at both sweep points; yes = spikes >= 1."""
    out = []
    for (condition, profile), per_tap in spikes.items():
        for point in (0, 1):
            out += [{"model": model, "condition": condition, "profile": profile, "sweep_point": point, "seed": i,
                     "yes": float(per_tap(i) >= 1), "song_dn_spikes": per_tap(i), "p1_spikes": 0}
                    for i in range(n)]
    return pd.DataFrame(out)


SILENT = lambda i: 0  # noqa: E731


def test_c3a_fits_k_when_both_saturate_and_rescores_before_the_items():
    # every tap sings, so the primary rule saturates; male sings less, which only the threshold k can show
    r = rows({("baseline", "virgin_female"): lambda i: 10 + i, ("baseline", "male"): lambda i: 1,
              ("baseline", "no_cue"): SILENT, ("shuffled_wiring=0", "virgin_female"): SILENT})
    m = score.score_model(r, RULES, target=0.3)
    assert m["c3a"]["triggered"] and m["c3a"]["k"] > 1
    assert m["c3a"]["virgin_female_rate_at_k"] <= 0.3
    male = next(s for s in m["items"] if s["id"] == "CAL-MALE")
    assert male["passes"] and m["ceiling_points"] == [0, 1]       # passes only because k was applied first


def test_c3a_reads_each_models_own_rows():
    r = rows({("baseline", "virgin_female"): lambda i: 10 + i, ("baseline", "male"): lambda i: 1,
              ("baseline", "no_cue"): SILENT, ("shuffled_wiring=0", "virgin_female"): SILENT}, model="c5")
    m = score.score_model(r, RULES, target=0.3)
    assert m["c3a"]["virgin_female"] == {0: 1.0, 1: 1.0} and m["c3a"]["triggered"]


def test_c3a_is_not_triggered_unless_male_saturates_too():
    r = rows({("baseline", "virgin_female"): lambda i: 5, ("baseline", "male"): lambda i: i % 2,
              ("baseline", "no_cue"): SILENT, ("shuffled_wiring=0", "virgin_female"): SILENT})
    m = score.score_model(r, RULES, target=0.1)
    assert not m["c3a"]["triggered"] and m["c3a"]["k"] is None
    assert m["female_items_pass"]


def test_failing_female_items_trigger_c5_and_c5_decides_the_h0_models():
    silent = rows({("baseline", "virgin_female"): SILENT, ("baseline", "male"): SILENT,
                   ("baseline", "no_cue"): SILENT, ("shuffled_wiring=0", "virgin_female"): SILENT})
    wiring = score.score_model(silent, RULES, target=0.1)
    assert not wiring["female_items_pass"] and wiring["ceiling_points"] == []
    assert score.decide(wiring, None) == {"c5_triggered": True, "h0_models": None,
                                          "note": "run calibration_c5 and calibration_shuffled_c5"}
    sings = rows({("baseline", "virgin_female"): lambda i: i % 2, ("baseline", "male"): SILENT,
                  ("baseline", "no_cue"): SILENT, ("shuffled_wiring=0", "virgin_female"): SILENT}, model="c5")
    c5 = score.score_model(sings, RULES, target=0.1)
    assert score.decide(wiring, c5)["h0_models"] == ["wiring", "c5"]
    assert score.decide(wiring, score.score_model(silent.assign(model="c5"), RULES, 0.1))["h0_models"] == ["wiring"]


def test_shuffles_are_pooled_in_the_cell_table():
    r = pd.concat([rows({("shuffled_wiring=0", "virgin_female"): SILENT}, n=2),
                   rows({("shuffled_wiring=1", "virgin_female"): SILENT}, n=2)])
    (cell0, cell1) = score.cells(r)
    assert cell0["condition"] == "shuffled_wiring" and cell0["n"] == 4


def test_runs_must_come_from_the_frozen_file(tmp_path):
    folder = tmp_path / "calibration"
    folder.mkdir()
    rows({("baseline", "no_cue"): SILENT}).to_parquet(folder / "results.parquet")
    (folder / "manifest.json").write_text('{"digest": "not the frozen one"}')
    with pytest.raises(RuntimeError, match="frozen"):
        score.load_runs(["calibration"], tmp_path)
    assert score.load_runs(["calibration_c5"], tmp_path) is None
