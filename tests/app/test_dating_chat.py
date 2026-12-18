"""flytrap.app.dating_chat, dating_text and the dating routes (plan Task 4), on the hand-made grid, without a chat
model and without the face files or a GPU."""
import base64
import re
from dataclasses import asdict

import pytest
from fastapi.testclient import TestClient

from flytrap.app import dating, dating_chat, dating_text as text, faces, live, server
from flytrap.app.dating import Change, Her, Him
from flytrap.app.dating_grid import KINDS
from flytrap.core import params

PLAIN = {"names": text.NAMES, "bios": [b for k in KINDS for b in text.BIOS[k]],
         "lines": [x for k in KINDS for yn in ("yes", "no") for x in text.LINES[k][yn]],
         "openers": [x for k in KINDS for x in text.OPENERS[k]], "endings": text.ENDINGS,
         "jokes": [x for r in text.WHY_REASONS for x in text.WHY_JOKES[r]], "reasons": list(text.WHY_REASONS.values()),
         "suggestions": [s["text"] for s in text.SUGGESTIONS], "feelings": list(text.FEELINGS.values())}


# --- the texts -------------------------------------------------------------------------------------------------------
def test_text_counts():
    assert len(text.NAMES) == params.get("app.date_seeds") == len(set(text.NAMES))
    for k in KINDS:
        assert len(text.BIOS[k]) >= 6 and len(text.OPENERS[k]) >= 6 and k in text.FEELINGS and k in text.LEVEL_ROWS
        assert all(len(text.LINES[k][yn]) >= 12 for yn in ("yes", "no"))
    assert len(text.ENDINGS) >= 6 and set(text.WHY_REASONS) == set(text.WHY_JOKES) == {"mood", "scent", "luck"}
    assert all(len(text.WHY_JOKES[r]) >= 3 for r in text.WHY_REASONS)
    tones = [s["tone"] for s in text.SUGGESTIONS]
    assert len(tones) >= 9 and all(tones.count(t) >= 3 for t in ("warm", "neutral", "cold"))


@pytest.mark.parametrize("group", PLAIN)
def test_plain_texts_carry_no_science_and_no_numbers(group):   # design 8
    for s in PLAIN[group]:
        assert not text.science_words(s), (group, s)
        assert not re.search(r"\d", s), (group, s)


def test_science_words_are_whole_words():
    assert text.science_words("my Dopamine is low") == ["dopamine"] and not text.science_words("maltese")
    assert text.science_words("a brain cell") == ["brain cell"]


def test_suggestion_changes_are_in_range():
    most_f, most_w = params.get("app.date_female_steps"), params.get("app.date_warmth_steps")
    for s in text.SUGGESTIONS:
        c = Change(**s["change"])
        assert abs(c.female) <= most_f and abs(c.warmth) <= most_w and c.scent in dating.SCENTS
        assert (c.warmth > 0) == (s["tone"] == "warm") or s["tone"] == "neutral"


def test_level_rows_name_a_source_or_say_none_matches():   # design 2a
    for k in KINDS:
        rows = " ".join(text.LEVEL_ROWS[k])
        assert "Zhang 2018" in rows or "no fly" in rows.lower(), k


# --- turns -----------------------------------------------------------------------------------------------------------
HIM = Him("typical", 0, "typical", taps=1, matched=True)


def test_open_he_texts_first_without_a_tap(grid):
    out = dating_chat.open_chat(HIM, Her(10))
    assert out["him"] == asdict(HIM) and out["line"] in text.OPENERS["typical"] and len(out["suggestions"]) == 3


def test_open_refuses_a_male_not_matched(grid):
    with pytest.raises(dating_chat.NotMatched):
        dating_chat.open_chat(Him("typical", 0, "typical", taps=1), Her(10))


def test_a_suggestion_moves_his_mood_without_a_read(grid):
    s = next(s for s in text.SUGGESTIONS if s["change"]["warmth"] < 0)
    out = dating_chat.turn(HIM, Her(10), [], s["text"], change=Change(**s["change"]))
    assert out["read"]["source"] == "suggestion"
    assert KINDS.index(out["him"]["motivation"]) > KINDS.index("typical")


def test_a_typed_reply_without_a_model_is_neutral(grid):
    out = dating_chat.turn(HIM, Her(10), [], "hey you")
    assert out["read"]["source"] == "none" and "neutral" in out["read"]["reason"]
    assert out["him"]["motivation"] == "typical" and out["her"] == asdict(Her(10))


def test_every_reply_spends_one_tap(grid):
    out = dating_chat.turn(HIM, Her(10), [], "hey you")
    assert out["him"]["taps"] == HIM.taps + 1 and isinstance(out["yes"], bool)
    assert set(out["meters"]) >= {"push", "brake", "arousal", "chance"} and out["source"] == "written"


def test_a_no_at_the_bottom_ends_and_he_can_rematch(grid):
    him = Him("lowest", 5, "lowest", taps=1, matched=True)
    out = dating_chat.turn(him, Her(1), [], "whatever")        # lowest rung, step 1: chance 0
    assert out["ended"] and not out["him"]["matched"] and out["line"] in text.ENDINGS
    back = Him(**out["him"])
    (h, yes), = dating.next_round([replace_mood(back, "highest")], Her(10))
    assert yes and h.matched


def replace_mood(him: Him, motivation: str) -> Him:
    return Him(him.kind, him.seed, motivation, him.taps, him.matched)


def test_written_lines_do_not_repeat_while_unused_ones_remain(grid):
    pool = text.LINES["typical"]
    history = [{"who": "him", "text": t} for t in pool["yes"][:-1] + pool["no"][:-1]]
    out = dating_chat.turn(HIM, Her(10), history, "hey you")
    assert out["line"] not in {h["text"] for h in history}


def test_reply_length_is_checked():
    with pytest.raises(ValueError):
        dating_chat.check_reply("  ")
    with pytest.raises(ValueError):
        dating_chat.check_reply("x" * (dating_chat.MAX_REPLY + 1))


# --- routes ----------------------------------------------------------------------------------------------------------
@pytest.fixture
def client(grid, monkeypatch):
    monkeypatch.setattr(faces, "ready", lambda: True)
    return TestClient(server.create_app())


def _b64(data: bytes = b"photo") -> str:
    return base64.b64encode(data).decode()


def test_status(client):
    assert client.get("/api/dating/status").json() == {"grid": True, "faces": True, "llm": False}


def test_missing_files_name_the_script(client, monkeypatch):
    def no_grid():
        raise FileNotFoundError("no grid")
    monkeypatch.setattr(dating, "_grid", no_grid)
    r = client.post("/api/dating/crowd", json={"step": 5, "draw": 1})
    assert r.status_code == 503 and "run_dating_grid.py" in r.text
    monkeypatch.setattr(faces, "ready", lambda: False)
    r = client.post("/api/dating/score", json={"layer": "women", "photos": [_b64()] * 3})
    assert r.status_code == 503 and "fetch_face_models.py" in r.text


def test_score_needs_three_photos_and_reports_face_errors(client, monkeypatch):
    def bad(photos, layer):
        e = faces.FaceError("many")
        e.photo = 1
        raise e
    monkeypatch.setattr(faces, "score", bad)
    assert client.post("/api/dating/score", json={"layer": "women", "photos": [_b64()] * 2}).status_code == 422
    r = client.post("/api/dating/score", json={"layer": "women", "photos": [_b64()] * 3})
    assert r.status_code == 422 and r.json()["detail"] == {"reason": "many", "photo": 1}


def test_score_refuses_a_photo_over_the_limit(client):
    big = "A" * (dating_chat.MAX_PHOTO_BYTES * 4 // 3 + 8)
    assert client.post("/api/dating/score", json={"layer": "women", "photos": [big, _b64(), _b64()]}).status_code == 413


def test_crowd_and_round(client):
    crowd = client.post("/api/dating/crowd", json={"step": 10, "draw": 1}).json()["males"]
    assert len(crowd) == 24 and all(("why_not" in m) == (not m["him"]["matched"]) for m in crowd)
    males = [m["him"] for m in crowd]
    out = client.post("/api/dating/round", json={"males": males, "her": {"step": 10}}).json()["males"]
    assert len(out) == sum(not m["matched"] for m in males)
    assert all(m["him"]["taps"] > 1 for m in out)


def test_open_and_reply_refuse_a_male_not_matched(client):
    him = asdict(Him("typical", 0, "typical", taps=1))
    assert client.post("/api/dating/open", json={"him": him, "her": {"step": 10}}).status_code == 409
    r = client.post("/api/dating/reply", json={"him": him, "her": {"step": 10}, "history": [], "reply": "hi"})
    assert r.status_code == 409


def test_reply_route(client):
    body = {"him": asdict(HIM), "her": {"step": 10}, "history": [], "reply": "hi"}
    r = client.post("/api/dating/reply", json=body)
    assert r.status_code == 200 and r.json()["him"]["taps"] == 2
    assert client.post("/api/dating/reply", json={**body, "reply": " "}).status_code == 422
    assert client.post("/api/dating/reply", json={**body, "him": {**body["him"], "kind": "shy"}}).status_code == 422


def test_brain_route_replays_his_last_tap(client, monkeypatch):
    calls = []
    monkeypatch.setattr(live, "BACKEND", object())
    monkeypatch.setattr(live, "encounter", lambda state, cues, seed: calls.append((state, cues, seed)) or {"seed": seed})
    him = asdict(Him("low", 126, "middling", taps=3, matched=True))
    assert client.post("/api/dating/brain", json={"him": him, "her": {"step": 2, "scent": "low"}}).json()["seed"] == 0
    from flytrap.app import dating_grid as dg
    assert calls == [(dg.state_of("middling"), dg.cues_of("low_male", 2), 0)]   # (126 + 3 - 1) mod 128


# --- design B (plan Task 5, revised 2026-12-16): the page reads every rate from the table, names from the routes --------
def test_profile_gives_his_name_and_bio():
    p = dating_chat.profile(Him("low", 7, "middling"))
    assert p == {"name": text.NAMES[7], "bio": text.BIOS["low"][7 % len(text.BIOS["low"])]}   # bio by who he started as


def test_table_holds_every_cell_as_meters_and_why_not_read_it(grid):
    t = dating.table()
    assert len(t) == len(KINDS) * len(dating.HERS) * 10
    for kind in KINDS:
        for sit, (scent, taken) in dating.HERS.items():
            for step in (1, 6, 10):
                him, her = Him(kind, 0, kind), Her(step, scent, taken)
                assert dating.situation(her) == sit
                cell, m = t[f"{kind}|{sit}|{step}"], dating.meters(him, her)
                assert {k: cell[k] for k in (*dating.METERS, "chance", "chance_range")} == \
                    {k: m[k] for k in (*dating.METERS, "chance", "chance_range")}
                assert cell["why_not"] == dating.why_not(him, her)


def test_fly_rates_come_from_their_level_rows():   # design 2a: one source for the fly beside each level
    assert set(text.FLY_RATES) == set(KINDS)
    for k, rate in text.FLY_RATES.items():
        if rate is None:
            assert "no fly" in text.LEVEL_ROWS[k][1].lower(), k
        else:
            assert all(n in text.LEVEL_ROWS[k][1] for n in re.findall(r"\d+(?:\.\d+)?", rate)), k


def test_table_route(client):
    r = client.get("/api/dating/table")
    assert r.status_code == 200
    body = r.json()
    assert len(body["cells"]) == len(KINDS) * len(dating.HERS) * 10
    assert set(body["levels"]) == set(KINDS) and set(body["fly"]) == set(KINDS)
    assert body["female_hz"] == list(params.get("app.date_female_hz")) and body["seeds"] == params.get("app.date_seeds")
    assert body["why"] == {r: {"title": text.WHY_REASONS[r], "jokes": text.WHY_JOKES[r]} for r in text.WHY_REASONS}


def test_table_route_names_the_script_when_the_grid_is_missing(client, monkeypatch):
    def no_grid():
        raise FileNotFoundError("no grid")
    monkeypatch.setattr(dating, "_grid", no_grid)
    r = client.get("/api/dating/table")
    assert r.status_code == 503 and "run_dating_grid.py" in r.text


def test_every_male_the_routes_return_carries_his_name_and_bio(client):
    crowd = client.post("/api/dating/crowd", json={"step": 10, "draw": 1}).json()["males"]
    assert all(m["name"] == text.NAMES[m["him"]["seed"]] and m["bio"] for m in crowd)
    males = [m["him"] for m in crowd]
    out = client.post("/api/dating/round", json={"males": males, "her": {"step": 10}}).json()["males"]
    assert all(m["name"] == text.NAMES[m["him"]["seed"]] for m in out)
    body = {"him": asdict(HIM), "her": {"step": 10}, "history": [], "reply": "hi"}
    for route in ("open", "reply"):
        r = client.post(f"/api/dating/{route}", json=body).json()
        assert (r["name"], r["bio"]) == (text.NAMES[HIM.seed], dating_chat.profile(HIM)["bio"])
