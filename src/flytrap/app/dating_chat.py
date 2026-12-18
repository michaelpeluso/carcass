"""One chat turn on the dating page (design 3a, 6): read her reply, apply the change, he taps once at the new setting,
then his line. With a chat model set up (``llm``, plan Task 6) it reads a typed reply and writes his line and her three
suggestions; without one, or when a call fails, a typed reply reads as neutral and his line is a written one. A
suggestion carries its own change and skips the read. The page sends his and her state with every request."""
from dataclasses import asdict, replace

from flytrap.app import dating, dating_text as text, llm
from flytrap.app.dating import Change, Her, Him
from flytrap.app.dating_grid import KINDS
from flytrap.core import params

MAX_REPLY = 500                          # characters in one reply
MAX_PHOTO_BYTES = 20 * 1024 * 1024       # one photo, decoded
NEUTRAL = Change(0, "off", False, 0)


class NotMatched(Exception):
    """A chat was asked of a male who has not said yes."""


def check_reply(reply: str) -> str:
    reply = (reply or "").strip()
    if not reply:
        raise ValueError("the reply is empty")
    if len(reply) > MAX_REPLY:
        raise ValueError(f"the reply is over {MAX_REPLY} characters")
    return reply


def him_of(d: dict) -> Him:
    """His state as the page sends it, checked: known kind and motivation, a mAL-silenced male stays one, a saved seed."""
    him = Him(str(d["kind"]), int(d["seed"]), str(d["motivation"]), int(d.get("taps", 0)), bool(d.get("matched", False)))
    if him.kind not in KINDS or him.motivation not in KINDS:
        raise ValueError(f"unknown kind or motivation; known: {KINDS}")
    if (him.kind == "mal_silenced") != (him.motivation == "mal_silenced"):
        raise ValueError("only a mAL-silenced male has the mAL-silenced setting")
    if not 0 <= him.seed < params.get("app.date_seeds") or him.taps < 0:
        raise ValueError("seed or taps out of range")
    return him


def her_of(d: dict) -> Her:
    her = Her(int(d["step"]), str(d.get("scent", "off")), bool(d.get("taken", False)))
    if not 1 <= her.step <= len(params.get("app.date_female_hz")):
        raise ValueError(f"step {her.step} out of range")
    dating.situation(her)                                      # checks the scent
    return her


def _pick(pool: list[str], used: set[str], key: int) -> str:
    """A line not used yet in this chat, chosen by his seed and taps so the same chat gives the same lines."""
    fresh = [x for x in pool if x not in used] or pool
    return fresh[key % len(fresh)]


def _suggestions(him: Him) -> list[dict]:
    """One warm, one neutral, one cold, changing with each tap."""
    key = him.seed + him.taps
    out = []
    for tone in ("warm", "neutral", "cold"):
        pool = [s for s in text.SUGGESTIONS if s["tone"] == tone]
        out.append(pool[key % len(pool)])
    return out


def profile(him: Him) -> dict:
    """His name and bio, by his first seed and who he started as (the bio stays when his mood moves)."""
    bios = text.BIOS[him.kind]
    return {"name": text.NAMES[him.seed], "bio": bios[him.seed % len(bios)]}


def _said(history: list[dict]) -> set[str]:
    return {h.get("text", "") for h in history if h.get("who") == "him"}


def _write(him: Him, her: Her, yes: bool, meters: dict, previous: dict | None, style: dict | None,
           history: list[dict]) -> dict | None:
    """His line from the chat model, or None when there is none or it gave nothing usable."""
    if not llm.available():
        return None
    try:
        return llm.write_turn(him, her, yes, meters, previous, style, history)
    except llm.LlmUnavailable:
        return None


def open_chat(him: Him, her: Her) -> dict:
    """He texts first; opening spends no tap (his yes already did)."""
    if not him.matched:
        raise NotMatched(f"{text.NAMES[him.seed]} has not said yes")
    meters = dating.meters(him, her)
    out = {"him": asdict(him), **profile(him), "her": asdict(her), "meters": meters}
    w = _write(him, her, True, meters, None, None, [])
    if w:
        return out | {"feeling": w["feeling"], "keenness": w["keenness"], "line": w["line"],
                      "suggestions": w["replies"] or _suggestions(him), "source": "model"}
    return out | {"feeling": text.FEELINGS[him.motivation], "line": _pick(text.OPENERS[him.kind], set(), him.seed),
                  "suggestions": _suggestions(him), "source": "written"}


def turn(him: Him, her: Her, history: list[dict], reply: str, change: Change | None = None) -> dict:
    """Her reply -> the change -> one tap -> his line. A no at the lowest rung ends the chat: he goes back to the crowd
    (matched false) and can match again in a later round."""
    if not him.matched:
        raise NotMatched(f"{text.NAMES[him.seed]} has not said yes")
    check_reply(reply)
    previous, style = dating.meters(him, her), None
    if change is not None:
        read = {"source": "suggestion"}
    elif not llm.available():
        change, read = NEUTRAL, {"source": "none", "reason": "no chat model set up: read as neutral"}
    else:
        try:
            change, style = llm.read_reply(history, reply)
            read = {"source": "model", **style}
        except llm.LlmUnavailable:
            change, read = NEUTRAL, {"source": "none", "reason": "the chat model did not answer: read as neutral"}
    him, her = dating.apply(him, her, change)
    him, yes = dating.tap(him, her)
    ended = dating.ends(him, yes)
    meters = dating.meters(him, her)
    out = {**profile(him), "her": asdict(her), "yes": yes, "ended": ended, "meters": meters, "read": read}
    if ended:                                               # the goodbye is always a written line
        him = replace(him, matched=False)
        line = _pick(text.ENDINGS, _said(history), him.seed + him.taps)
        return out | {"him": asdict(him), "feeling": text.FEELINGS[him.motivation], "line": line,
                      "suggestions": _suggestions(him), "source": "written"}
    w = _write(him, her, yes, meters, previous, style, [*history, {"who": "her", "text": reply}])
    if w:
        return out | {"him": asdict(him), "feeling": w["feeling"], "keenness": w["keenness"], "line": w["line"],
                      "suggestions": w["replies"] or _suggestions(him), "source": "model"}
    line = _pick(text.LINES[him.motivation]["yes" if yes else "no"], _said(history), him.seed + him.taps)
    return out | {"him": asdict(him), "feeling": text.FEELINGS[him.motivation], "line": line,
                  "suggestions": _suggestions(him), "source": "written"}
