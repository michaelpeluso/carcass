"""scripts/app/check_llm.py: gates G4 (the reader against the labels) and G5 (the writer's keenness against his
readings), on stubbed chat-model answers. No network."""
import importlib.util
import json

import pytest

from flytrap.app import dating, llm
from flytrap.core.config import ROOT


def _script():
    spec = importlib.util.spec_from_file_location("check_llm", ROOT / "scripts" / "app" / "check_llm.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


CASE = {"id": 1, "chat": [["him", "hey"], ["her", "hi"], ["him", "so?"]], "reply": "prove it", "label": "warm"}


def _write(tmp_path, cases):
    import yaml
    p = tmp_path / "cases.yaml"
    p.write_text(yaml.safe_dump(cases))
    return p


def test_cases_load_with_history_in_the_app_shape(tmp_path):
    s = _script()
    (case,) = s.load_cases(_write(tmp_path, [CASE]))
    assert case["history"] == [{"who": "him", "text": "hey"}, {"who": "her", "text": "hi"}, {"who": "him", "text": "so?"}]
    assert case["sign"] == 1


@pytest.mark.parametrize("label", [None, "", "hot"])
def test_an_unlabelled_or_unknown_label_refuses_to_run(tmp_path, label):
    s = _script()
    with pytest.raises(SystemExit, match="label"):
        s.load_cases(_write(tmp_path, [CASE | {"label": label}]))


def test_the_real_cases_file_holds_30_with_10_needing_the_chat():
    s = _script()
    import yaml
    raw = yaml.safe_load(s.CASES.read_text(encoding="utf-8"))
    assert len(raw) == 30 and len({c["id"] for c in raw}) == 30
    assert sum(len(c["chat"]) > 1 for c in raw) == 10


def test_g4_majority_sign_matches_and_repeats_agree():
    s = _script()
    cases = [{"id": i, "sign": sign} for i, sign in enumerate([1, 0, -1, 1])]
    reads = {0: [2, 1, 1], 1: [0, 1, 0], 2: [-1, 1, 0], 3: [1, 1, 1]}
    v = s.g4_verdict(cases, reads, match_needed=3, same_needed=3)
    assert v["matched"] == [0, 1, 3]          # case 2: no majority sign, so no match
    assert v["same"] == [0, 3]                # all three signs equal
    assert v["matched_n"] == 3 and v["same_n"] == 2
    assert v["passed"] is False and v["only_repeats_failed"] is True


def test_g4_runs_three_reads_per_case_and_resumes_from_its_cache(tmp_path, monkeypatch):
    s = _script()
    calls = []

    def read(history, reply):
        calls.append(reply)
        return dating.Change(0, "off", False, 1), {"flirt": 0, "humour": 0, "effort": 0, "quote": "", "reason": "r"}

    monkeypatch.setattr(llm, "read_reply", read)
    cache = tmp_path / "g4.json"
    cases = s.load_cases(_write(tmp_path, [CASE, CASE | {"id": 2, "reply": "no"}]))
    json.dump({"1": [{"warmth": 1, "model": "m"}]}, cache.open("w"))
    reads = s.run_g4(cases, cache)
    assert calls == ["prove it", "prove it", "no", "no", "no"]
    assert reads == {1: [1, 1, 1], 2: [1, 1, 1]}
    assert len(json.loads(cache.read_text())["2"]) == 3


def test_g4_stops_and_keeps_what_it_has_when_every_model_rests(tmp_path, monkeypatch):
    s = _script()

    def read(history, reply):
        raise llm.LlmUnavailable("every chat model is at its limit or busy")

    monkeypatch.setattr(llm, "read_reply", read)
    cache = tmp_path / "g4.json"
    with pytest.raises(SystemExit, match="rerun"):
        s.run_g4(s.load_cases(_write(tmp_path, [CASE])), cache)


def test_g5_picks_12_cells_six_on_each_side_of_the_rule():
    s = _script()
    sets = s.g5_sets()
    assert len(sets) == 12 and len({x["cell"] for x in sets}) == 12
    assert sum(x["side"] == "cold" for x in sets) == 6 and sum(x["side"] == "keen" for x in sets) == 6
    for x in sets:
        assert (x["mean"] <= llm.COLD_BELOW) if x["side"] == "cold" else (x["mean"] >= llm.KEEN_ABOVE)


def test_g5_scores_the_raw_keenness_not_the_retried_one(tmp_path, monkeypatch):
    s = _script()
    monkeypatch.setattr(llm, "ask", lambda prompt, schema: {"feeling": "f", "keenness": 90, "line": "hey",
                                                             "replies": []})
    sets = s.g5_sets()
    rows = s.run_g5(sets[:1], tmp_path / "g5.json", tries=2)
    wrong = rows[0]["side"] == "cold"         # 90 is too keen for a cold-side set, fine for a keen-side one
    assert [r["wrong"] for r in rows[0]["writes"]] == [wrong, wrong]
    assert s.g5_verdict(rows)["passed"] is (not wrong)


def test_one_model_runs_get_their_own_cache_and_only_that_model(monkeypatch):
    s = _script()
    assert s.cache_for("g4", None).name == "g4.json"
    assert s.cache_for("g4", "openai/gpt-oss-120b").name == "g4-gpt-oss-120b.json"
    monkeypatch.setattr(llm, "MODELS", llm.MODELS)
    s.only(llm.MODELS[0])
    assert llm.MODELS == (llm.MODELS[0],)
    with pytest.raises(SystemExit, match="unknown model"):
        s.only("nope/never")
