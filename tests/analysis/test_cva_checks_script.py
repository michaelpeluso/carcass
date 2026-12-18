"""scripts/c2/cva_checks.py: the band scorer for any item (CHK-ZHANG-6I and the DEC-037 discrimination items), on
synthetic results."""
import importlib.util
import json

import pandas as pd
import pytest

from flytrap.core import runner
from flytrap.core.config import ROOT

SETTINGS = {"alpha": 0.05, "bootstrap_resamples": 50, "bootstrap_seed": 0, "taps_per_cell": 200,
            "saturation_yes_rate": 0.9, "ceiling_item": "CAL-MALE"}
MALE = {"id": "CAL-MALE-DA", "phenotype": "p", "source": "s",
        "a": {"condition": "baseline", "profile": "male"}, "b": {"condition": "baseline", "profile": "virgin_female"},
        "direction": "less", "measure": "yes_rate", "sweep_points": [0, 1]}
MATED = {**MALE, "id": "CAL-MATED-DA", "a": {"condition": "baseline", "profile": "mated_female"}}


def _script():
    spec = importlib.util.spec_from_file_location("cva_checks", ROOT / "scripts" / "c2" / "cva_checks.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


checks = _script()


def cell(condition, profile, point, yes, n=200, nan=0, model="m") -> list[dict]:
    """One cell: ``yes`` singing taps, ``nan`` taps already singing (no yes/no), the rest silent."""
    taps = [1.0] * yes + [0.0] * (n - nan - yes) + [float("nan")] * nan
    return [{"model": model, "condition": condition, "profile": profile, "sweep_point": point, "seed": i, "yes": y,
             "song_dn_spikes": 0.0, "p1_spikes": 0.0} for i, y in enumerate(taps)]


def table(*cells) -> pd.DataFrame:
    return pd.DataFrame([row for c in cells for row in c])


def test_band_item_passes_when_virgin_in_band_and_male_lower():
    rows = table(cell("baseline", "virgin_female", 0, 4), cell("baseline", "male", 0, 2),
                 cell("baseline", "virgin_female", 1, 90), cell("baseline", "male", 1, 16))
    r = checks.band_item(rows, MALE, "m", SETTINGS)
    assert r["points"][0]["outcome"] == "cant_tell" and r["points"][1]["outcome"] == "pass"
    assert r["outcome"] == "pass" and r["id"] == "CAL-MALE-DA" and r["band"] == [0.1, 0.9]


def test_band_item_cant_tell_when_virgin_at_floor():
    rows = table(cell("baseline", "virgin_female", 0, 4), cell("baseline", "male", 0, 1),
                 cell("baseline", "virgin_female", 1, 10), cell("baseline", "male", 1, 2))
    assert checks.band_item(rows, MALE, "m", SETTINGS)["outcome"] == "cant_tell"


def test_band_item_fails_when_mated_equals_virgin():
    rows = table(cell("baseline", "virgin_female", 0, 4), cell("baseline", "mated_female", 0, 4),
                 cell("baseline", "virgin_female", 1, 90), cell("baseline", "mated_female", 1, 92))
    r = checks.band_item(rows, MATED, "m", SETTINGS)
    assert r["points"][1]["outcome"] == "fail" and r["outcome"] == "fail"


def test_band_item_drops_already_singing_taps():
    rows = table(cell("baseline", "virgin_female", 1, 90, nan=20), cell("baseline", "male", 1, 16, nan=20))
    r = checks.band_item(rows, {**MALE, "sweep_points": [1]}, "m", SETTINGS)
    assert r["points"][1]["n_a"] == 180 and r["points"][1]["n_b"] == 180
    assert r["points"][1]["b"] == pytest.approx(90 / 180)


def test_band_item_band_edges_are_inside():
    rows = table(cell("baseline", "virgin_female", 1, 20), cell("baseline", "male", 1, 20))
    r = checks.band_item(rows, {**MALE, "sweep_points": [1]}, "m", SETTINGS)
    assert r["points"][1]["outcome"] == "fail"                     # scored at 0.1 (equal rates), not cant_tell


def test_zhang_6i_unchanged_by_refactor():
    # pinned from zhang_6i before the refactor (2026-11-22): point 0 below the band, point 1 a pass
    rows = table(cell("lesion:p1", "virgin_female", 0, 1), cell("baseline", "virgin_female", 0, 6),
                 cell("lesion:p1", "virgin_female", 1, 0, nan=5), cell("baseline", "virgin_female", 1, 88, nan=10))
    r = checks.zhang_6i(rows, "m", SETTINGS)
    assert r["id"] == "CHK-ZHANG-6I" and r["outcome"] == "pass" and r["model"] == "m"
    assert set(r) == {"id", "phenotype", "source", "a", "b", "direction", "measure", "sweep_points", "model",
                      "alpha", "band", "points", "outcome"}
    p0, p1 = r["points"][0], r["points"][1]
    assert (p0["outcome"], p0["n_a"], p0["n_b"]) == ("cant_tell", 200, 200)
    assert (p1["outcome"], p1["n_a"], p1["n_b"]) == ("pass", 195, 190)
    assert (p0["p"], p1["p"]) == (pytest.approx(0.060855315599843585), pytest.approx(1.4819697546249487e-33))
    assert p1["ci"] == pytest.approx([-0.5303947368421053, -0.41578947368421054])


def test_discrimination_da_not_run(tmp_path):
    assert checks.discrimination_da(tmp_path, SETTINGS) == {"status": "not run"}


def test_discrimination_da_scores_the_preregistered_items(tmp_path):
    name = "calibration_m2_cva_da"
    rows = table(*[cell("baseline", p, point, y, model="m2_da")
                   for point, rates in ((0, {"virgin_female": 4, "male": 2, "mated_female": 4, "or67d_female": 4}),
                                        (1, {"virgin_female": 90, "male": 16, "mated_female": 92,
                                             "or67d_female": 140}))
                   for p, y in rates.items()])
    folder = tmp_path / name
    folder.mkdir()
    rows.to_parquet(folder / "results.parquet")
    digest = runner.frozen_digest(runner.EXPERIMENTS / "ladder" / f"{name}.yaml",
                                  runner.EXPERIMENTS / "ladder" / "FROZEN.yaml")
    (folder / "manifest.json").write_text(json.dumps({"digest": digest}), encoding="utf-8")
    r = checks.discrimination_da(tmp_path, SETTINGS)
    assert r["model"] == "m2_da"
    assert {i["id"]: i["outcome"] for i in r["items"]} == {"CAL-MALE-DA": "pass", "CAL-MATED-DA": "fail",
                                                           "CAL-OR67D-FEMALE-DA": "fail"}
    assert len(r["cells"]) == 8


@pytest.mark.parametrize("change", [{"direction": "greater"}, {"measure": "song_dn_spikes"}])
def test_band_item_refuses_items_the_band_rule_cannot_score(change):
    # score_falls tests "a below b" on yes rates only; any other item would be scored as if it were that
    rows = table(cell("baseline", "virgin_female", 1, 90), cell("baseline", "male", 1, 16))
    with pytest.raises(ValueError, match="band rule"):
        checks.band_item(rows, {**MALE, **change, "sweep_points": [1]}, "m", SETTINGS)


def test_main_writes_the_report_where_asked(tmp_path):
    # DEC-038: the F-B report goes to its own folder, and results/c2/cva stays the before record
    before = (checks.OUT / "checks.md").read_bytes()
    checks.main(["--after-root", str(tmp_path / "none"), "--out", str(tmp_path / "out")])
    assert (tmp_path / "out" / "checks.md").exists() and (tmp_path / "out" / "checks.json").exists()
    assert (checks.OUT / "checks.md").read_bytes() == before


def test_main_defaults_to_the_cva_folder():
    assert checks.parser().get_default("out") == checks.OUT


def test_default_names_are_the_before_files():
    # DEC-039: the F-A twins are scored by name; with no options the script scores the before files
    assert checks.NAMES == {"calibration": "calibration_m2_cva", "shuffled": "calibration_shuffled_m2_cva",
                            "da": "calibration_m2_cva_da", "h2": "h2_lesions_m2_da_cva"}
    a = checks.parser().parse_args([])
    assert (a.calibration, a.shuffled, a.da, a.h2) == tuple(checks.NAMES.values())


def test_models_read_the_names_given(tmp_path):
    names = {"calibration": "c_x", "shuffled": "s_x", "da": "d_x", "h2": "h_x"}
    last = checks.models(tmp_path, names)[-1]
    assert last["root"] == tmp_path and last["calibration"] == ["c_x", "s_x"] and last["h2"] == "h_x"
    assert checks.models(tmp_path)[-1]["calibration"] == ["calibration_m2_cva", "calibration_shuffled_m2_cva"]


def test_discrimination_da_reads_the_experiment_given(tmp_path):
    seen = []
    real = checks.score_ladder.loader
    checks.score_ladder.loader = lambda root: (lambda names: seen.append(list(names)))
    try:
        assert checks.discrimination_da(tmp_path, SETTINGS, experiment="d_x") == {"status": "not run"}
        checks.discrimination_da(tmp_path, SETTINGS)
    finally:
        checks.score_ladder.loader = real
    assert seen == [["d_x"], ["calibration_m2_cva_da"]]


@pytest.mark.parametrize("orig", ["calibration_m2_cva", "calibration_m2_cva_da", "calibration_shuffled_m2_cva"])
def test_twins_differ_only_by_the_fitted_bypass(orig):
    # DEC-039: each F-A twin is its frozen original plus the fitted bypass gain, nothing else
    import yaml
    from flytrap.core import params
    load = lambda name: yaml.safe_load((runner.EXPERIMENTS / "ladder" / f"{name}.yaml").read_text(encoding="utf-8"))
    o, t = load(orig), load(f"{orig}_fa")
    assert t["name"] == f"{orig}_fa"
    assert t["modifications"] == o["modifications"] + [{"name": "edge_gain_exc:cva_bypass",
                                                         "value": params.get("cva_fit.bypass_gain")}]
    assert {k: v for k, v in t.items() if k not in ("name", "modifications")} == \
           {k: v for k, v in o.items() if k not in ("name", "modifications")}


# Section 6 (DEC-040; ISS-029): the held-out lesion items on the retest runs, at each state's own ceiling.
TEST_ITEM = {"id": "TEST-OR67D-MALE", "phenotype": "p", "source": "s",
             "a": {"condition": "lesion:or67d_orn", "profile": "male"}, "b": {"condition": "baseline", "profile": "male"},
             "direction": "greater", "measure": "yes_rate", "sweep_points": [0, 1]}
RULES = {"settings": SETTINGS, "test": {"items": [TEST_ITEM]}}
DA = {"items": [{"id": "CAL-MALE-DA", "points": {0: {"outcome": "cant_tell"}, 1: {"outcome": "pass"}}}]}
WIRING = {"items": [{"id": "CAL-MALE", "points": {0: {"passes": True}, 1: {"passes": False}}}]}
RETESTS = {"retest": "r_da", "retest_wiring": "r_w"}


def test_held_out_ceilings_come_from_cal_male_da_and_from_cal_male(tmp_path):
    out = checks.held_out(tmp_path, RULES, DA, WIRING, RETESTS)
    assert (out["retest"]["ceiling_item"], out["retest"]["ceiling_points"]) == ("CAL-MALE-DA", [1])
    assert (out["retest_wiring"]["ceiling_item"], out["retest_wiring"]["ceiling_points"]) == ("CAL-MALE", [0])
    assert (out["retest"]["reading"], out["retest_wiring"]["reading"]) == ("scored", "descriptive")
    assert out["retest"]["status"] == "not run" and out["retest_wiring"]["status"] == "not run"


def test_held_out_is_omitted_unless_a_retest_is_named(tmp_path):
    assert checks.held_out(tmp_path, RULES, DA, WIRING, checks.RETESTS) == {}
    assert checks.parser().parse_args([]).retest is None


def test_held_out_scores_the_split_rule_only_at_the_ceiling_points(tmp_path, monkeypatch):
    rows = table(cell("baseline", "male", 0, 2), cell("lesion:or67d_orn", "male", 0, 60),
                 cell("baseline", "male", 1, 2), cell("lesion:or67d_orn", "male", 1, 60))
    monkeypatch.setattr(checks.score_ladder, "loader", lambda root: lambda files: rows)
    monkeypatch.setattr(checks, "runs", lambda root, names: {n: {"ran": False} for n in names})
    out = checks.held_out(tmp_path, RULES, DA, WIRING, {"retest": "r_da"})
    item = out["retest"]["tests"][0]
    assert list(item["points"]) == [1] and item["passes"]          # point 0 is outside CAL-MALE-DA's ceiling
    text = checks._held_out(out)
    assert any("TEST-OR67D-MALE | 1 |" in line for line in text) and "descriptive" not in out["retest"]["reading"]


# Section 7 (DEC-042): reserved items and H1 on the F1 runs, each state's own files.
H2_ITEM = {"id": "RES-MAL-LESION-FEMALE", "phenotype": "p", "source": "s",
           "a": {"condition": "lesion:mal", "profile": "virgin_female"},
           "b": {"condition": "baseline", "profile": "virgin_female"},
           "direction": "greater", "measure": "yes_rate", "sweep_points": [0, 1]}
DA_ITEM = {**H2_ITEM, "id": "RES-DA-NO-INHIBITION", "a": {"condition": "edge_gain:mal->p1=0.0",
                                                          "profile": "virgin_female"}}
OA_ITEM = {**H2_ITEM, "id": "RES-OA-MALE", "a": {"condition": "lesion:octopamine", "profile": "male"},
           "b": {"condition": "baseline", "profile": "male"}}
RESERVED_RULES = {"settings": SETTINGS, "reserved": [H2_ITEM, DA_ITEM, OA_ITEM]}


def test_reserved_f1_reads_each_items_own_files_and_gates_h2_on_its_own_no_cue(tmp_path, monkeypatch):
    h2 = table(*(c for p in (0, 1) for c in (cell("baseline", "no_cue", p, 1), cell("baseline", "virgin_female", p,
               40 if p else 2), cell("lesion:mal", "virgin_female", p, 120))))
    files = {"h2_da": h2, "h2_w": h2, "cal_w": table(cell("baseline", "virgin_female", 1, 10)),
             "g0": table(cell("edge_gain:mal->p1=0.0", "virgin_female", 1, 80))}
    seen = []

    def loader(root):
        def load(names):
            seen.append(list(names))
            found = [files[n] for n in names if n in files]
            return pd.concat(found, ignore_index=True) if found else None
        return load

    monkeypatch.setattr(checks.score_ladder, "loader", loader)
    monkeypatch.setattr(checks, "runs", lambda root, names: {n: {"ran": False} for n in names})
    sets = {"dopamine state": {"reading": "scored", "calibration": "cal_da", "h2": "h2_da", "octopamine": "oa_da",
                               "downstream": "d_da", "combos": "c_da", "dopamine": None},
            "wiring alone": {"reading": "descriptive", "calibration": "cal_w", "h2": "h2_w", "octopamine": "oa_w",
                             "downstream": "d_w", "combos": "c_w", "dopamine": "g0"}}
    out = checks.reserved_f1(tmp_path, RESERVED_RULES, None, sets)
    da = {i["id"]: i for i in out["dopamine state"]["items"]}
    wiring = {i["id"]: i for i in out["wiring alone"]["items"]}
    assert "RES-DA-NO-INHIBITION" not in da                          # only on the wiring alone, scored there
    assert wiring["RES-DA-NO-INHIBITION"]["reading"] == "scored" and wiring["RES-DA-NO-INHIBITION"]["files"] == ["g0", "cal_w"]
    assert da["RES-MAL-LESION-FEMALE"]["files"] == ["h2_da"] and da["RES-MAL-LESION-FEMALE"]["reading"] == "scored"
    assert da["RES-MAL-LESION-FEMALE"]["gated_points"] == [1]       # point 0's intact virgin is not above no cue
    assert list(da["RES-MAL-LESION-FEMALE"]["points"]) == [1] and da["RES-MAL-LESION-FEMALE"]["passes"]
    assert wiring["RES-MAL-LESION-FEMALE"]["reading"] == "descriptive"
    assert da["RES-OA-MALE"]["files"] == ["oa_da", "cal_da"] and da["RES-OA-MALE"].get("not_run")
    assert out["dopamine state"]["h1"] == {"status": "not run", "file": "c_da"}
    text = "\n".join(checks._reserved(out))
    assert "RES-MAL-LESION-FEMALE (scored; gated points [1]) | 1 |" in text and "RES-OA-MALE (scored) |" in text


def test_reserved_section_is_off_unless_asked():
    assert checks.parser().parse_args([]).reserved is False
    assert checks._reserved({}) == []


def test_f1_reserved_names_frozen_files():
    frozen = set(checks.score_ladder.FROZEN.read_text(encoding="utf-8").replace(".yaml:", " ").split())
    for state, f in checks.F1_RESERVED.items():
        for key in ("calibration", "h2", "octopamine", "downstream", "combos", "dopamine"):
            assert f[key] is None or f[key] in frozen, (state, f[key])


# Section 8 (DEC-043): CAL-P1-GRADED and CAL-P1-THRESHOLD on p1a_activation, each state's P1a file.
P1_ITEM = {"id": "CAL-P1-THRESHOLD", "phenotype": "p", "source": "s",
           "a": {"condition": "baseline", "profile": "p1_activation", "sweep_point": 1},
           "b": {"condition": "baseline", "profile": "p1_activation", "sweep_point": 0},
           "direction": "greater", "measure": "yes_rate", "sweep_points": [1]}
P1_RULES = {"settings": SETTINGS, "calibration": [MALE, P1_ITEM, {**P1_ITEM, "id": "CAL-P1-GRADED",
                                                                   "measure": "song_dn_spikes"}]}


def test_p1a_items_swap_only_the_profile():
    items = {i["id"]: i for i in checks.p1a_items(P1_RULES)}
    assert set(items) == {"CAL-P1-GRADED", "CAL-P1-THRESHOLD"}
    t = items["CAL-P1-THRESHOLD"]
    assert t["a"] == {**P1_ITEM["a"], "profile": "p1a_activation"} and t["b"] == {**P1_ITEM["b"], "profile": "p1a_activation"}
    assert {k: v for k, v in t.items() if k not in ("a", "b")} == {k: v for k, v in P1_ITEM.items() if k not in ("a", "b")}
    assert P1_ITEM["a"]["profile"] == "p1_activation"                # the split's own item is not changed


def _p1a_files(leak=False):
    no_cue = [cell("baseline", "no_cue", p, 1) for p in (0, 1)]
    p1a = table(*no_cue, cell("baseline", "p1a_activation", 0, 20), cell("baseline", "p1a_activation", 1, 150))
    cal_no_cue = table(*([cell("baseline", "no_cue", 0, 2), no_cue[1]] if leak else no_cue),
                       cell("baseline", "p1_activation", 0, 200), cell("baseline", "p1_activation", 1, 200))
    return {"p1a_da": p1a, "p1a_w": p1a, "cal_da": cal_no_cue, "cal_w": cal_no_cue}


def _p1a_run(tmp_path, monkeypatch, files):
    def loader(root):
        def load(names):
            found = [files[n] for n in names if n in files]
            return pd.concat(found, ignore_index=True) if found else None
        return load
    monkeypatch.setattr(checks.score_ladder, "loader", loader)
    monkeypatch.setattr(checks, "runs", lambda root, names: {n: {"ran": False} for n in names})
    sets = {"dopamine state": {"reading": "scored", "p1a": "p1a_da", "calibration": "cal_da"},
            "wiring alone": {"reading": "descriptive", "p1a": "p1a_w", "calibration": "cal_w"}}
    return checks.p1a_f1(tmp_path, P1_RULES, None, sets)


def test_p1a_f1_scores_each_state_and_checks_no_cue_against_the_calibration(tmp_path, monkeypatch):
    out = _p1a_run(tmp_path, monkeypatch, _p1a_files())
    da = {i["id"]: i for i in out["dopamine state"]["items"]}
    assert da["CAL-P1-THRESHOLD"]["passes"] and da["CAL-P1-THRESHOLD"]["reading"] == "scored"
    assert out["wiring alone"]["items"][0]["reading"] == "descriptive"
    before = {i["id"]: i for i in out["wiring alone"]["before"]}
    assert not before["CAL-P1-THRESHOLD"]["passes"]                  # all pC1: 200/200 at both rates
    assert out["dopamine state"]["leak"] == {"compared": 400, "differ": 0}
    text = "\n".join(checks._p1a(out))
    assert "CAL-P1-THRESHOLD (scored) | 1 |" in text and "no leak" in text


def test_p1a_f1_reports_a_leak(tmp_path, monkeypatch):
    out = _p1a_run(tmp_path, monkeypatch, _p1a_files(leak=True))
    assert out["dopamine state"]["leak"]["differ"] > 0
    assert "LEAK" in "\n".join(checks._p1a(out))


def test_p1a_section_is_off_unless_asked():
    assert checks.parser().parse_args([]).p1a is False
    assert checks._p1a({}) == []


def test_p1a_sets_name_frozen_files():
    frozen = set(checks.score_ladder.FROZEN.read_text(encoding="utf-8").replace(".yaml:", " ").split())
    for state, f in checks.P1A_SETS.items():
        assert f["p1a"] in frozen and f["calibration"] in frozen, state


# Section 9 (DEC-045): Clowney et al. 2015 Fig. 5D-F on the antenna file, and the neural-level items, on P1 spikes.
def p1_cell(condition, profile, point, spikes, n=200, model="m") -> list[dict]:
    """One cell whose taps carry P1 spike counts ``spikes`` (cycled over the taps)."""
    return [{"model": model, "condition": condition, "profile": profile, "sweep_point": point, "seed": i, "yes": 0.0,
             "song_dn_spikes": 0.0, "p1_spikes": float(spikes[i % len(spikes)])} for i in range(n)]


def _antenna_files(leak=False):
    base = [p1_cell("baseline", prof, p, s) for prof, s in (("no_cue", [0]), ("virgin_female", [50, 60]),
                                                            ("mated_female", [20, 30])) for p in (0, 1)]
    antenna = table(*base, *[p1_cell("lesion:antenna", "virgin_female", p, [50, 61]) for p in (0, 1)],
                    *[p1_cell("lesion:antenna", "mated_female", p, [40, 50]) for p in (0, 1)])
    cal_cells = list(base)
    if leak:
        cal_cells[2] = p1_cell("baseline", "virgin_female", 0, [51, 60])
    cal = table(*cal_cells, *[p1_cell("baseline", "male", p, [1, 2]) for p in (0, 1)],
                *[p1_cell("baseline", "or67d_female", p, [40, 45]) for p in (0, 1)])
    combos = table(*[p1_cell("baseline", "combo:m_cells_fore", p, [0, 1]) for p in (0, 1)])
    return {"ant_da": antenna, "ant_w": antenna, "cal_da": cal, "cal_w": cal, "h1_da": combos, "h1_w": combos}


def _antenna_run(tmp_path, monkeypatch, files):
    def loader(root):
        def load(names):
            found = [files[n] for n in names if n in files]
            return pd.concat(found, ignore_index=True) if found else None
        return load
    monkeypatch.setattr(checks.score_ladder, "loader", loader)
    monkeypatch.setattr(checks, "runs", lambda root, names: {n: {"ran": False} for n in names})
    sets = {"dopamine state": {"reading": "scored", "antenna": "ant_da", "calibration": "cal_da", "combos": "h1_da"},
            "wiring alone": {"reading": "descriptive", "antenna": "ant_w", "calibration": "cal_w", "combos": "h1_w"}}
    return checks.antenna_f1(tmp_path, {"settings": SETTINGS}, None, sets)


def test_antenna_f1_scores_clowney_5f_and_the_neural_items(tmp_path, monkeypatch):
    out = _antenna_run(tmp_path, monkeypatch, _antenna_files())
    da = out["dopamine state"]
    items = {i["id"]: i for i in da["items"] + da["n2"]}
    assert items["CHK-CLOWNEY-5F-MATED"]["passes"] is True and items["CHK-CLOWNEY-5F-MATED"]["scored_points"] == [1]
    assert items["CHK-CLOWNEY-5F-VIRGIN"]["passes"] is None                  # descriptive: no pass
    assert set(items["CHK-CLOWNEY-5F-VIRGIN"]["points"]) == {0, 1}
    assert items["CHK-KALLMAN-2F"]["passes"] and items["CHK-CLOWNEY-1GI"]["passes"]
    assert items["CHK-CLOWNEY-6G"]["passes"] and items["CHK-KALLMAN-2M"]["passes"] is None
    assert da["leak"] == {"compared": 1200, "differ": 0}
    text = "\n".join(checks._antenna(out))
    assert "no leak" in text and "| CHK-CLOWNEY-5F-MATED | directional | 1 |" in text
    assert "reported (point not scored)" in text and "reported (no pass)" in text
    assert "yes (descriptive)" in text                                       # the wiring-alone rows


def test_antenna_f1_reports_a_leak(tmp_path, monkeypatch):
    out = _antenna_run(tmp_path, monkeypatch, _antenna_files(leak=True))
    assert out["dopamine state"]["leak"]["differ"] > 0
    assert "LEAK" in "\n".join(checks._antenna(out))


def test_antenna_f1_reports_files_not_run(tmp_path, monkeypatch):
    files = {k: v for k, v in _antenna_files().items() if not k.startswith("ant_")}
    out = _antenna_run(tmp_path, monkeypatch, files)
    assert out["dopamine state"]["leak"] == "not run"
    assert all(not i["passes"] for i in out["dopamine state"]["items"] if i["kind"] == "directional")
    assert "not scored" in "\n".join(checks._antenna(out))


def test_antenna_section_is_off_unless_asked():
    assert checks.parser().parse_args([]).antenna is False
    assert checks.parser().parse_args(["--antenna"]).antenna is True
    assert checks._antenna({}) == []


def test_antenna_sets_name_frozen_files():
    frozen = set(checks.score_ladder.FROZEN.read_text(encoding="utf-8").replace(".yaml:", " ").split())
    for state, f in checks.ANTENNA_SETS.items():
        assert {f["antenna"], f["calibration"], f["combos"]} <= frozen, state
