"""scripts/c2/fa_bypass_fit.py: the F-A fit of the cVA bypass gain on CAL-OR67D-FEMALE-DA (DEC-039), on synthetic
results, and the frozen fit file's design."""
import importlib.util

import pandas as pd
import yaml

from flytrap.core import params, runner
from flytrap.core.config import ROOT

LADDER = runner.EXPERIMENTS / "ladder"
SETTINGS = {"alpha": 0.05, "bootstrap_resamples": 50, "bootstrap_seed": 0, "taps_per_cell": 200,
            "saturation_yes_rate": 0.9, "ceiling_item": "CAL-MALE"}
NAME = "edge_gain_exc:cva_bypass"


def _script():
    spec = importlib.util.spec_from_file_location("fa_bypass_fit", ROOT / "scripts" / "c2" / "fa_bypass_fit.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


fit = _script()


def cell(condition, profile, point, yes, n=200, nan=0, model="m") -> list[dict]:
    taps = [1.0] * yes + [0.0] * (n - nan - yes) + [float("nan")] * nan
    return [{"model": model, "condition": condition, "profile": profile, "sweep_point": point, "seed": i, "yes": y,
             "already_singing": float(pd.isna(y)), "song_dn_spikes": 0.0, "p1_spikes": 0.0}
            for i, y in enumerate(taps)]


def sweep(or67d: dict, virgin: dict | None = None) -> pd.DataFrame:
    """One fit run: per g, virgin and or67d_female at points 0 (both at the floor) and 1."""
    virgin = virgin or {}
    rows = []
    for g in params.get("cva_fit.g_points"):
        label = f"{NAME}={g}"
        rows += cell(label, "virgin_female", 0, 4) + cell(label, "or67d_female", 0, 4)
        rows += cell(label, "virgin_female", 1, virgin.get(g, 92)) + cell(label, "or67d_female", 1, or67d[g])
    return pd.DataFrame(rows)


def test_fit_file_sweeps_the_ledger_grid_in_the_dopamine_state():
    spec = yaml.safe_load((LADDER / "fa_bypass_fit_da.yaml").read_text(encoding="utf-8"))
    assert [c["value"] for c in spec["conditions"]] == params.get("cva_fit.g_points")
    assert {c["name"] for c in spec["conditions"]} == {NAME}
    da = yaml.safe_load((LADDER / "calibration_m2_cva_da.yaml").read_text(encoding="utf-8"))
    assert spec["modifications"] == da["modifications"]
    assert (spec["profiles"], spec["sweep_points"], spec["seeds"]) == (["virgin_female", "or67d_female"], [0, 1],
                                                                       {"start": 0, "n": 200})


def test_item_for_copies_the_preregistered_item():
    item = fit.item_for(0.5)
    assert item["id"] == "CAL-OR67D-FEMALE-DA" and item["direction"] == "less"
    assert item["a"] == {"condition": f"{NAME}=0.5", "profile": "or67d_female"}
    assert item["b"] == {"condition": f"{NAME}=0.5", "profile": "virgin_female"}


def test_chooses_the_largest_passing_gain():
    rows = sweep({1.0: 180, 0.75: 180, 0.5: 20, 0.25: 20, 0.0: 20})
    r = fit.score_fit(rows, SETTINGS)
    assert r["chosen"] == 0.5
    assert [r["per_g"][g]["outcome"] for g in params.get("cva_fit.g_points")] == ["fail", "fail", "pass", "pass",
                                                                                 "pass"]


def test_no_passing_gain_chooses_nothing():
    r = fit.score_fit(sweep({g: 150 for g in params.get("cva_fit.g_points")}), SETTINGS)
    assert r["chosen"] is None


def test_virgin_out_of_band_is_not_chosen():
    rows = sweep({1.0: 180, 0.75: 5, 0.5: 20, 0.25: 20, 0.0: 20}, virgin={0.75: 10})
    r = fit.score_fit(rows, SETTINGS)
    assert r["per_g"][0.75]["outcome"] == "cant_tell" and r["chosen"] == 0.5


def test_per_g_reports_every_cell():
    r = fit.score_fit(sweep({g: 20 for g in params.get("cva_fit.g_points")}), SETTINGS)
    cells = r["per_g"][1.0]["cells"]
    assert {(c["profile"], c["sweep_point"]) for c in cells} == {(p, q) for p in ("virgin_female", "or67d_female")
                                                                 for q in (0, 1)}
    assert all(c["taps"] == 200 for c in cells)


def test_matches_before_detects_a_changed_tap():
    rows = sweep({g: 20 for g in params.get("cva_fit.g_points")})
    before = rows[rows["condition"] == f"{NAME}=1.0"].assign(condition="baseline")
    assert fit.matches_before(rows, before)
    flipped = before.copy()
    flipped.loc[flipped.index[0], "yes"] = 1.0 - flipped.loc[flipped.index[0], "yes"]
    assert not fit.matches_before(rows, flipped)
