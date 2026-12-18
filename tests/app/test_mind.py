"""flytrap.app.mind: the "Mind of the fly" page's payload, read from the saved result files (DEC-047)."""
import pytest
from fastapi.testclient import TestClient

from flytrap.app import mind, saved, server
from flytrap.core import params


@pytest.fixture(scope="module")
def payload():
    return mind.mind_payload(saved.saved_rates())


def test_sections_in_number_order(payload):
    assert list(payload)[:6] == ["h0", "h1", "h2", "h3", "h4", "h5"]


def test_h0_held_out_items_and_cells(payload):
    assert {i["id"] for i in payload["h0"]["held_out"]} == {"TEST-OR67D-MALE", "TEST-GR32A-MALE", "TEST-GR32A-MATED"}
    virgin = [c for c in payload["h0"]["cells"] if c["profile"] == "virgin_female" and c["state"] == "dopamine"]
    assert len(virgin) == 1 and virgin[0]["n"] > 0 and virgin[0]["ci_low"] <= virgin[0]["yes"] <= virgin[0]["ci_high"]


def test_h1_split_is_ten_and_five(payload):
    assert len(payload["h1"]["train"]) == 10 and len(payload["h1"]["test"]) == 5
    assert {"additive", "veto"} <= set(payload["h1"]["points"]["1"])


def test_h4_fly_rates_come_from_the_ledger(payload):
    fly = {k: v for k, v in payload["h4"]["fly"].items() if k != "ratio"}
    assert fly == {"target": params.get("dopamine.fit_target_yes"), "knockdown": params.get("dopamine.knockdown_yes"),
                   "no_dopamine": params.get("readout.fallback_target_yes")}
    assert payload["h4"]["sweep_has_cva_bypass"] is False      # the sweep predates the cVA bypass (design doc)


def test_h3_not_tested(payload):
    assert payload["h3"] == {"tested": False}


def test_items_are_slimmed_to_what_the_page_reads(payload):
    for it in payload["h2"]["items"] + payload["h0"]["held_out"]:
        assert set(it) <= {"id", "phenotype", "source", "reading", "scored", "passes", "points"}
        assert it["id"] and it["phenotype"] and it["source"]


def test_missing_summary_names_the_file(monkeypatch, tmp_path):
    monkeypatch.setitem(mind.SUMMARIES, "vision_test", tmp_path / "gone.json")
    with pytest.raises(FileNotFoundError, match="gone.json"):
        mind.mind_payload(saved.saved_rates())


def test_summary_route_whitelist():
    c = TestClient(server.create_app())
    assert c.get("/api/summary/decision_f1_da").status_code == 200
    assert c.get("/api/summary/..%2Fledger").status_code == 404
    assert c.get("/api/summary/nope").status_code == 404
    assert set(c.get("/api/summary").json()) == set(mind.SUMMARIES)


def test_mind_route_reports_a_missing_file(monkeypatch, tmp_path):
    monkeypatch.setitem(mind.SUMMARIES, "vision_test", tmp_path / "gone.json")
    server._mind.cache_clear()
    try:
        r = TestClient(server.create_app()).get("/api/mind")
        assert r.status_code == 503 and "gone.json" in r.text
    finally:
        server._mind.cache_clear()


def test_h2_neural_checks_include_the_imaging_items(payload):
    ids = {i["id"] for i in payload["h2"]["neural"]}
    assert {"CHK-KALLMAN-2F", "CHK-CLOWNEY-1GI", "CHK-CLOWNEY-6G", "CHK-CLOWNEY-5F-MATED"} <= ids


def test_items_scored_by_outcome_carry_passes(payload):
    """discrimination_da items record 'outcome' ('pass', 'fail', 'cant_tell') instead of 'passes' (checks.md: all three pass)."""
    cal = {i["id"]: i["passes"] for i in payload["h0"]["calibration_items"]}
    assert cal == {"CAL-MALE-DA": True, "CAL-MATED-DA": True, "CAL-OR67D-FEMALE-DA": True}


def test_wiring_alone_and_octopamine_results_are_carried(payload):
    """Rule 5: every result for the wiring alone as well as with the mechanism; RES-OA-MALE's outcome is shown."""
    assert {"additive", "veto"} <= set(payload["h1"]["wiring_points"]["1"])
    assert {i["id"] for i in payload["h2"]["wiring_items"]} >= {"RES-P1-LESION", "RES-MAL-LESION-FEMALE"}
    assert "1" in payload["h5"]["wiring"]["synthesis"]
    assert payload["h5"]["oa_item"]["id"] == "RES-OA-MALE"
    assert payload["h5"]["fitted_gain"] == params.get("dopamine.fitted_gain")


def _held_out_loglik(pred, counts, test):
    """The analysis's held-out score (decision._loglik_per_tap), from predictions and the saved counts."""
    import math
    ll = sum(counts[t]["yes"] * math.log(pred[t]) + (counts[t]["decided_n"] - counts[t]["yes"]) * math.log1p(-pred[t])
             for t in test)
    return ll / sum(counts[t]["decided_n"] for t in test)


@pytest.mark.parametrize("fits", ["points", "wiring_points"])
def test_h1_predictions_reproduce_the_saved_held_out_scores(payload, fits):
    """ISS-031: the server, not the browser, predicts each held-out mixture; the predictions give back the analysis's
    own held-out log-likelihood for both rules at every sweep point."""
    import json
    from scipy import stats
    checks = json.loads(mind.SUMMARIES["checks_final"].read_text(encoding="utf-8"))
    state = "dopamine state" if fits == "points" else "wiring alone"
    saved_h1 = checks["reserved_f1"][state]["h1"]
    test = payload["h1"]["test"]
    for point, fit in payload["h1"][fits].items():
        pred = fit["predicted"]
        assert set(pred) == set(test)
        w = fit["additive"]["weights"]
        for t in test:
            cues = t.removeprefix("combo:").split("+")
            assert pred[t]["additive"] == pytest.approx(stats.norm.cdf(w["intercept"] + sum(w[c] for c in cues)), abs=1e-12)
            rule = all(c in cues for c in fit["veto"]["require"]) and not any(c in cues for c in fit["veto"]["veto"])
            assert pred[t]["veto"] == (fit["veto"]["p_pass"] if rule else fit["veto"]["p_fail"])
        counts = saved_h1["points"][point]["counts"]
        for rule in ("additive", "veto"):
            got = _held_out_loglik({t: pred[t][rule] for t in test}, counts, test)
            assert got == pytest.approx(fit[rule]["held_out_loglik"], abs=1e-9)


def test_h4_sweep_rows_carry_the_rate_and_wilson_interval(payload):
    """ISS-031: the gain curve's rates and 95% band come from the server (saved.wilson), not the browser."""
    rows = payload["h4"]["sweep"]["point_1"]
    assert rows
    for g, k, n, rate, lo, hi in rows:
        assert rate == k / n and (lo, hi) == saved.wilson(k, n)


def test_h4_fly_song_ratio_comes_from_the_server(payload):
    fly = payload["h4"]["fly"]
    assert fly["ratio"] == fly["knockdown"] / fly["no_dopamine"]


def test_cells_carry_their_yes_count(payload):
    """ISS-031: tooltips show k/n from the saved count, not a count rebuilt from the rate."""
    cells = payload["h0"]["cells"] + payload["h1"]["cells"] + payload["h2"]["cells"]
    assert cells
    for c in cells:
        assert isinstance(c["k"], int) and c["k"] == len(c["yes_seeds"])
        assert c["yes"] == (c["k"] / c["n"] if c["n"] else None)


def test_tally_carries_every_count_the_page_shows(payload):
    """DLV-APP-01: the page prints these counts and the H1 gap; the server computes them, the browser only reads them."""
    t, h0, h1 = payload["tally"], payload["h0"], payload["h1"]
    cal, held = h0["calibration_items"], h0["held_out"]
    assert t["h0"]["calibration_pass"] == sum(i["passes"] is True for i in cal)
    assert t["h0"]["calibration_n"] == len(cal) and t["h0"]["held_out_n"] == len(held)
    assert t["h0"]["held_out_fail_ids"] == [i["id"] for i in held if i["passes"] is False]
    assert t["h0"]["held_out_fail"] == len(t["h0"]["held_out_fail_ids"])
    assert t["h0"]["held_out_pass"] == sum(i["passes"] is True for i in held)
    fit = h1["points"]["1"]
    assert t["h1"]["gap_point_1"] == pytest.approx(abs(fit["additive"]["held_out_loglik"] - fit["veto"]["held_out_loglik"]))
    assert t["h1"]["zero_yes_low_n"] == sum(c["point"] == 0 and c["profile"] in h1["test"] and c["yes"] == 0
                                            for c in h1["cells"])
    pts = payload["h4"]["item"]["points"]
    assert sorted(t["h4"]["points_passing"] + t["h4"]["points_failing"]) == sorted(
        k for k, p in pts.items() if p.get("passes") is not None)
    assert all(pts[k]["passes"] is True for k in t["h4"]["points_passing"])


def test_ladder_runs_from_bare_wiring_to_dopamine(payload):
    """The bare wiring gets the choice backwards; the corrected baseline has no preference; dopamine gives one (DEC-053)."""
    rungs = {r["rung"]: {c["profile"]: c["yes"] for c in r["cells"]} for r in payload["ladder"]}
    assert list(rungs) == ["m0", "m0a", "m1", "m2", "corrected", "dopamine"]
    assert rungs["m0"]["virgin_female"] == 0 and rungs["m0"]["male"] == 1
    assert all(v is None for v in rungs["m0a"].values())            # every tap starts while singing
    assert rungs["dopamine"]["virgin_female"] > rungs["corrected"]["virgin_female"]
    assert rungs["dopamine"]["male"] < rungs["dopamine"]["virgin_female"]


def test_shuffled_wiring_is_counted_at_the_high_cue_rate(payload):
    assert payload["tally"]["shuffled"] == {"k": 0, "n": 200}
