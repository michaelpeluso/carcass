"""flytrap.app.llm and the chat turn with a chat model (plan Task 6), with requests.post stubbed: no test reaches a
service. The hand-made grid comes from conftest.py."""
import json
import logging

import pytest
import requests

from flytrap.app import dating, dating_chat, dating_text as text, llm
from flytrap.app.dating import Change, Her, Him
from flytrap.core import params

KEY = "test-key-not-real-0123456789"


class Reply:
    def __init__(self, body: dict, status: int = 200, headers: dict | None = None):
        self.body, self.status_code, self.headers = body, status, headers or {}

    def json(self):
        return self.body

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"{self.status_code} error for url: https://example.test/?key={KEY}")


def answer(obj) -> Reply:
    """A chat-completions reply holding obj as JSON (or a raw string)."""
    content = obj if isinstance(obj, str) else json.dumps(obj)
    return Reply({"choices": [{"message": {"content": content}}]})


class Stub:
    """Stands in for requests.post: answers in order and keeps every call's prompt."""
    def __init__(self, *answers):
        self.answers, self.calls = list(answers), []

    def __call__(self, url, json=None, headers=None, timeout=None):
        self.calls.append({"url": url, "json": json, "headers": headers, "timeout": timeout})
        a = self.answers.pop(0)
        if isinstance(a, Exception):
            raise a
        return a

    def prompt(self, i=-1) -> str:
        return "\n".join(m["content"] for m in self.calls[i]["json"]["messages"])


@pytest.fixture
def model(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", KEY)

    def use(*answers):
        stub = Stub(*answers)
        monkeypatch.setattr(llm.requests, "post", stub)
        return stub
    monkeypatch.setattr(llm, "_RESTING", {})
    return use


READ = {"female_change": 1, "male_scent": "off", "taken": False, "warmth": 1, "flirt": 2, "humour": 1, "effort": 2,
        "quote": "you're funny", "reason": "she laughs at his joke"}
REPLIES = [{"tone": "warm", "text": "go on then", "female_change": 0, "male_scent": "off", "taken": False, "warmth": 1},
           {"tone": "neutral", "text": "sure, whatever", "female_change": 0, "male_scent": "off", "taken": False, "warmth": 0},
           {"tone": "cold", "text": "bye", "female_change": 0, "male_scent": "off", "taken": False, "warmth": -1}]


def written(keenness=50, line="ha fair, what are you up to", feeling="mildly curious"):
    return {"feeling": feeling, "keenness": keenness, "line": line, "replies": REPLIES}


HIM = Him("typical", 3, "typical", 2, True)
HER = Her(5, "off", False)
HISTORY = [{"who": "him", "text": "hey you", "feeling": "curious"}, {"who": "her", "text": "hey", "feeling": ""}]


# --- settings and transport -----------------------------------------------------------------------------------------
def test_unavailable_without_key(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    assert not llm.available()
    with pytest.raises(llm.LlmUnavailable):
        llm.ask("hi", {"type": "object"})


def test_request_and_reply(model):
    stub = model(answer({"a": 1}))
    assert llm.ask("hello", {"type": "object"}) == {"a": 1}
    call = stub.calls[0]
    assert call["url"] == llm.URL and KEY not in call["url"] and call["timeout"] == llm.TIMEOUT_S
    assert call["headers"]["Authorization"] == f"Bearer {KEY}" and call["headers"]["User-Agent"]
    assert call["json"]["model"] == llm.MODELS[0] and call["json"]["response_format"]["type"] == "json_schema"


def limited(wait="30") -> Reply:
    return Reply({}, 429, {"retry-after": wait})


def test_a_model_at_its_limit_rests_and_the_next_takes_over(model, monkeypatch):
    clock = [1000.0]
    monkeypatch.setattr(llm.time, "time", lambda: clock[0])
    stub = model(limited("30"), answer({"a": 1}), answer({"a": 2}), answer({"a": 3}))
    assert llm.ask("hi", {"type": "object"}) == {"a": 1}
    assert [c["json"]["model"] for c in stub.calls] == list(llm.MODELS[:2])
    assert llm.ask("hi", {"type": "object"}) == {"a": 2}          # the first is still resting
    assert stub.calls[-1]["json"]["model"] == llm.MODELS[1]
    clock[0] += 31
    assert llm.ask("hi", {"type": "object"}) == {"a": 3}          # rested: back to the first
    assert stub.calls[-1]["json"]["model"] == llm.MODELS[0]


def test_busy_model_hands_on_but_a_timeout_does_not(model):
    stub = model(Reply({}, 503), answer({"a": 1}))
    assert llm.ask("hi", {"type": "object"}) == {"a": 1} and len(stub.calls) == 2
    stub = model(requests.Timeout("slow"))
    with pytest.raises(llm.LlmUnavailable):
        llm.ask("hi", {"type": "object"})
    assert len(stub.calls) == 1


def test_every_model_at_its_limit_is_unavailable(model):
    model(*[limited()] * len(llm.MODELS))
    with pytest.raises(llm.LlmUnavailable):
        llm.ask("hi", {"type": "object"})


def test_fenced_json_is_read(model):
    model(answer('```json\n{"a": 2}\n```'))
    assert llm.ask("hello", {"type": "object"}) == {"a": 2}


@pytest.mark.parametrize("bad", [Reply({}, 401), requests.Timeout("slow"), requests.ConnectionError("down"),
                                 answer("not json {"), Reply({"choices": []})])
def test_every_failure_is_unavailable_and_hides_the_key(model, bad, caplog):
    model(bad)
    with caplog.at_level(logging.DEBUG), pytest.raises(llm.LlmUnavailable) as e:
        llm.ask("hello", {"type": "object"})
    assert KEY not in str(e.value) and KEY not in caplog.text


# --- reading her reply ------------------------------------------------------------------------------------------------
def test_read_reply_clamps_and_keeps_style_apart(model):
    model(answer(READ | {"female_change": 9, "warmth": -7, "flirt": 8, "male_scent": "lots", "quote": "not in it"}))
    change, style = llm.read_reply(HISTORY, "haha you're funny")
    assert change == Change(params.get("app.date_female_steps"), "off", False, -params.get("app.date_warmth_steps"))
    assert style["flirt"] == 3 and style["quote"] == ""          # a quote must come from her message
    assert set(style) == {"flirt", "humour", "effort", "quote", "reason"}


def test_read_prompt_holds_the_whole_chat(model):
    stub = model(answer(READ))
    llm.read_reply(HISTORY, "haha you're funny")
    p = stub.prompt()
    assert "hey you" in p and "haha you're funny" in p and "<chat>" in p


# --- writing his line -------------------------------------------------------------------------------------------------
def meters_now(him=HIM, her=HER):
    return dating.meters(him, her)


def test_write_prompt_holds_the_answer_and_no_score(model, grid):
    stub = model(answer(written()))
    out = llm.write_turn(HIM, HER, True, meters_now(), None, None, HISTORY)
    p = stub.prompt()
    assert "into her right now" in p and "hey you" in p
    assert "score" not in p.lower() and "rating" not in p.lower() and "step" not in p.lower()
    stub = model(answer(written()))
    llm.write_turn(HIM, HER, False, meters_now(), None, None, HISTORY)
    assert "not right now" in stub.prompt()
    assert out["line"] == "ha fair, what are you up to" and len(out["replies"]) == 3


def test_write_prompt_reflects_her_lead(model, grid):
    stub = model(answer(written()))
    llm.write_turn(HIM, HER, True, meters_now(), None, {"flirt": 3, "humour": 0, "effort": 1}, HISTORY)
    p = stub.prompt()
    assert "never go further than she has" in p and "flirt" in p.lower()


def test_science_word_retried_then_replaced(model, grid):
    stub = model(*[answer(written(line="my dopamine says yes"))] * llm.TRIES)
    with pytest.raises(llm.LlmRejected):
        llm.write_turn(HIM, HER, True, meters_now(), None, None, HISTORY)
    assert len(stub.calls) == llm.TRIES == 3
    model(answer(written(line="my dopamine says yes")), answer(written(line="ok tell me more")))
    assert llm.write_turn(HIM, HER, True, meters_now(), None, None, HISTORY)["line"] == "ok tell me more"


def test_a_line_he_already_sent_is_retried(model, grid):
    stub = model(answer(written(line="Hey you")), answer(written(line="so what now")))
    assert llm.write_turn(HIM, HER, True, meters_now(), None, None, HISTORY)["line"] == "so what now"
    assert len(stub.calls) == 2


def test_keenness_on_the_wrong_side_retried(model, grid):
    low = Him("lowest", 3, "lowest", 2, True)
    m = dating.meters(low, Her(1, "full", True))
    assert (m["chance"]["scaled"] + dating.motivation_scaled("lowest")) / 2 <= llm.COLD_BELOW
    stub = model(*[answer(written(keenness=90))] * llm.TRIES)
    with pytest.raises(llm.LlmRejected):
        llm.write_turn(low, Her(1, "full", True), False, m, None, None, HISTORY)
    assert len(stub.calls) == llm.TRIES


def test_bio_only_for_his_opener_and_first_reply(model, grid):
    bio = text.BIOS[HIM.kind][HIM.seed % len(text.BIOS[HIM.kind])]
    stub = model(answer(written()), answer(written()), answer(written()))
    llm.write_turn(HIM, HER, True, meters_now(), None, None, [])
    llm.write_turn(HIM, HER, True, meters_now(), None, None, HISTORY)
    later = HISTORY + [{"who": "him", "text": "so anyway", "feeling": ""}, {"who": "her", "text": "ok", "feeling": ""}]
    llm.write_turn(HIM, HER, True, meters_now(), None, None, later)
    assert bio in stub.prompt(0) and bio in stub.prompt(1) and bio not in stub.prompt(2)


def test_her_options_state_no_facts_about_her(model, grid):
    stub = model(answer(written()))
    llm.write_turn(HIM, HER, True, meters_now(), None, None, HISTORY)
    assert "never state facts about her" in stub.prompt().lower()


def test_writer_gets_this_taps_brain_and_what_he_smells(model, grid):
    stub = model(answer(written()))
    her = Her(5, "full", True)
    llm.write_turn(HIM, her, False, dating.meters(HIM, her), None, None, HISTORY)
    p = stub.prompt().lower()
    assert "just now" in p and "song" in p and "other men" in p and "partner" in p
    assert "what would change his mind" in p


def test_reader_keeps_ordinary_chat_at_zero(model):
    stub = model(answer(READ))
    llm.read_reply(HISTORY, "what do you do all day")
    assert "ordinary chat is 0" in stub.prompt().lower()


def test_replies_are_clamped_changes(model, grid):
    bad = [r | {"female_change": 7, "warmth": 9, "male_scent": "?"} for r in REPLIES]
    model(answer(written() | {"replies": bad}))
    out = llm.write_turn(HIM, HER, True, meters_now(), None, None, HISTORY)
    for r in out["replies"]:
        assert abs(r["change"]["female"]) <= params.get("app.date_female_steps")
        assert abs(r["change"]["warmth"]) <= params.get("app.date_warmth_steps") and r["change"]["scent"] == "off"


# --- the chat turn with a model ---------------------------------------------------------------------------------------
def test_turn_with_model_reads_then_writes(model, grid):
    stub = model(answer(READ), answer(written()))
    out = dating_chat.turn(HIM, HER, HISTORY, "haha you're funny")
    assert out["source"] == "model" and out["read"]["source"] == "model" and out["read"]["quote"] == "you're funny"
    assert out["her"]["step"] == HER.step + 1 and out["line"] == "ha fair, what are you up to"
    assert [s["tone"] for s in out["suggestions"]] == ["warm", "neutral", "cold"]
    assert "his readings" in stub.prompt(1).lower()


def test_style_never_changes_him_or_her(model, grid):
    model(answer(READ | {"female_change": 0, "warmth": 0, "flirt": 3, "humour": 3, "effort": 3}), answer(written()))
    out = dating_chat.turn(HIM, HER, HISTORY, "lol")
    assert out["her"]["step"] == HER.step and out["him"]["motivation"] == HIM.motivation


def test_failed_read_reads_neutral_and_failed_write_is_written(model, grid):
    model(Reply({}, 401), Reply({}, 401))
    out = dating_chat.turn(HIM, HER, HISTORY, "hello?")
    assert out["source"] == "written" and out["read"]["source"] == "none"
    assert out["her"]["step"] == HER.step and out["line"] in [x for yn in ("yes", "no") for x in text.LINES["typical"][yn]]


def test_an_empty_answer_reads_neutral_and_is_written(model, grid):
    """A reasoning model cut off mid-answer sends content null: a written turn, not a server error (review 12-17)."""
    empty = Reply({"choices": [{"message": {"content": None}}]})
    model(empty, empty, empty, empty)
    out = dating_chat.turn(HIM, HER, HISTORY, "hello?")
    assert out["source"] == "written" and out["read"]["source"] == "none"


def test_mood_follows_the_read_when_only_the_write_fails(model, grid):
    model(answer(READ | {"warmth": 2}), Reply({}, 401))
    out = dating_chat.turn(HIM, HER, HISTORY, "you're great")
    assert out["source"] == "written" and out["read"]["source"] == "model"
    assert out["him"]["motivation"] == "highest"


def test_suggestion_skips_the_read(model, grid):
    stub = model(answer(written()))
    dating_chat.turn(HIM, HER, HISTORY, "convince me", Change(0, "off", False, 0))
    assert len(stub.calls) == 1


def test_open_chat_with_model(model, grid):
    model(answer(written(line="so what's your deal")))
    out = dating_chat.open_chat(HIM, HER)
    assert out["line"] == "so what's your deal" and out["source"] == "model"
