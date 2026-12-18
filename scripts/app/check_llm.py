"""Checks the dating page's chat model (flytrap.app.llm); gates G4 and G5 of the dating page.

`g4` reads each of the 30 replies in scripts/app/llm_check_replies.yaml three times, after they are labelled
warm, neutral or cold (by an AI assistant, not a person), and compares the sign of the reader's warmth with the label. A case matches when at least two of
its three signs equal the label's; it is the same when all three signs agree. Pass: 24 match and 27 are the same.
`g5` takes 12 cells of the saved grid, 6 whose mean of scaled chance and motivation is at or below llm.COLD_BELOW and 6
at or above llm.KEEN_ABOVE (evenly spaced along each side), makes one tap in each and asks the writer 5 times. Each
answer's own keenness is scored, before the app's retries (llm._wrong_side). Pass: none on the wrong side.
Answers are cached in runs/app/llm_check/, so a run stopped by the free tier's daily limit resumes where it stopped.
`report` writes results/app/llm_check.md from the caches.

    .venv/Scripts/python scripts/app/check_llm.py g4                                # models in priority
    .venv/Scripts/python scripts/app/check_llm.py g4 --model openai/gpt-oss-120b     # one model alone
    .venv/Scripts/python scripts/app/check_llm.py g5
    .venv/Scripts/python scripts/app/check_llm.py report       # -> results/app/llm_check.md
"""
import argparse
import json
from pathlib import Path

import numpy as np
import yaml

from flytrap.app import dating, llm
from flytrap.core.config import ROOT

CASES = ROOT / "scripts" / "app" / "llm_check_replies.yaml"
CACHE = ROOT / "runs" / "app" / "llm_check"
REPORT = ROOT / "results" / "app" / "llm_check.md"
SIGNS = {"warm": 1, "neutral": 0, "cold": -1}
G4_READS, G4_MATCH, G4_SAME = 3, 24, 27            # reads per reply; replies that must match; replies whose reads agree
G5_PER_SIDE, G5_TRIES = 6, 5                       # cells on each side of the rule; writes per cell
G5_CHAT = [{"who": "him", "text": "hey, how's your day been"}, {"who": "her", "text": "not bad. you?"}]
_LAST = {"model": ""}


def _sign(x: int) -> int:
    return (x > 0) - (x < 0)


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def _save(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")


# --- G4: the reader ---------------------------------------------------------------------------------------------------
def load_cases(path: Path = CASES) -> list[dict]:
    """The labelled replies, each with its chat as the app holds it; refuses while any label is missing."""
    out = []
    for c in yaml.safe_load(path.read_text(encoding="utf-8")):
        label = c.get("label")
        if label not in SIGNS:
            raise SystemExit(f"case {c['id']}: label {label!r} - give every reply a label (warm, neutral or cold) first")
        out.append({"id": c["id"], "reply": c["reply"], "label": label, "sign": SIGNS[label],
                    "history": [{"who": who, "text": words} for who, words in c["chat"]]})
    return out


def run_g4(cases: list[dict], cache: Path) -> dict[int, list[int]]:
    """G4_READS reads of every case, cached after each answer; the warmths by case id."""
    done = _load(cache)
    for c in cases:
        rows = done.setdefault(str(c["id"]), [])
        while len(rows) < G4_READS:
            try:
                change, style = llm.read_reply(c["history"], c["reply"])
            except llm.LlmUnavailable as e:
                _save(cache, done)
                raise SystemExit(f"stopped at case {c['id']}: {e}; rerun later to resume") from None
            rows.append({"warmth": change.warmth, "female": change.female, "scent": change.scent,
                         "taken": change.taken, "model": _LAST["model"], **style})
            _save(cache, done)
    return {c["id"]: [r["warmth"] for r in done[str(c["id"])][:G4_READS]] for c in cases}


def g4_verdict(cases: list[dict], reads: dict[int, list[int]], match_needed: int = G4_MATCH,
               same_needed: int = G4_SAME) -> dict:
    matched, same = [], []
    for c in cases:
        signs = [_sign(w) for w in reads[c["id"]]]
        if signs.count(c["sign"]) * 2 > len(signs):
            matched.append(c["id"])
        if len(set(signs)) == 1:
            same.append(c["id"])
    ok_match, ok_same = len(matched) >= match_needed, len(same) >= same_needed
    return {"matched": matched, "same": same, "matched_n": len(matched), "same_n": len(same),
            "passed": ok_match and ok_same, "only_repeats_failed": ok_match and not ok_same}


# --- G5: the writer ---------------------------------------------------------------------------------------------------
def g5_sets() -> list[dict]:
    """G5_PER_SIDE cells on each side of the rule, evenly spaced from the least to the most extreme."""
    sides = {"cold": [], "keen": []}
    for key, row in dating.table().items():
        kind = key.split("|")[0]
        mean = (row["chance"]["scaled"] + dating.motivation_scaled(kind)) / 2
        if mean <= llm.COLD_BELOW:
            sides["cold"].append((-mean, key))
        elif mean >= llm.KEEN_ABOVE:
            sides["keen"].append((mean, key))
    out = []
    for side, cells in sides.items():
        cells.sort()
        for i in np.linspace(0, len(cells) - 1, G5_PER_SIDE).round().astype(int):
            out.append({"cell": cells[i][1], "side": side, "mean": abs(cells[i][0])})
    return out


def _state(cell: str, seed: int) -> tuple[dating.Him, dating.Her, bool]:
    kind, sit, step = cell.split("|")
    scent, taken = dating.HERS[sit]
    her = dating.Her(int(step), scent, taken)
    him, yes = dating.tap(dating.Him(kind, seed, kind, 0, True), her)
    return him, her, yes


def run_g5(sets: list[dict], cache: Path, tries: int = G5_TRIES) -> list[dict]:
    """tries writes per set (one tap each, seed = 10 x its place), each answer's raw keenness scored; cached."""
    done = _load(cache)
    out = []
    for n, s in enumerate(sets):
        him, her, yes = _state(s["cell"], 10 * n)
        meters = dating.meters(him, her)
        prompt = llm._writer_prompt(him, her, yes, meters, None, None, G5_CHAT)
        rows = done.setdefault(s["cell"], [])
        while len(rows) < tries:
            try:
                a = llm.ask(prompt, llm.WRITE_SCHEMA)
            except llm.LlmUnavailable as e:
                _save(cache, done)
                raise SystemExit(f"stopped at {s['cell']}: {e}; rerun later to resume") from None
            keen = llm._clamp(a.get("keenness"), 0, 100)
            rows.append({"keenness": keen, "wrong": llm._wrong_side(him, meters, keen), "feeling": a.get("feeling", ""),
                         "line": a.get("line", ""), "model": _LAST["model"]})
            _save(cache, done)
        out.append(s | {"seed": 10 * n, "yes": yes, "chance": meters["chance"]["scaled"],
                        "motivation": dating.motivation_scaled(him.motivation), "writes": rows[:tries]})
    return out


def g5_verdict(rows: list[dict]) -> dict:
    wrong = [(r["cell"], w["keenness"]) for r in rows for w in r["writes"] if w["wrong"]]
    return {"wrong": wrong, "writes": sum(len(r["writes"]) for r in rows), "passed": not wrong}


# --- running and reporting --------------------------------------------------------------------------------------------
def _record_models() -> None:
    """Note which of llm.MODELS answered each call (the cache keeps it)."""
    call = llm._call

    def recorded(model, *args):
        out = call(model, *args)
        _LAST["model"] = model
        return out
    llm._call = recorded


ALL_MODELS = llm.MODELS


def cache_for(what: str, model: str | None) -> Path:
    """The cache of one gate's answers: one file for the models in priority, one per model run alone."""
    return CACHE / (f"{what}.json" if model is None else f"{what}-{model.split('/')[-1]}.json")


def only(model: str) -> None:
    """Run with this one model of llm.MODELS: no other answers."""
    if model not in ALL_MODELS:
        raise SystemExit(f"unknown model {model!r}; known: {', '.join(ALL_MODELS)}")
    llm.MODELS = (model,)


def _g4_md(cases: list[dict], title: str, rows: dict) -> list[str]:
    g4 = {c["id"]: [r["warmth"] for r in rows[str(c["id"])][:G4_READS]] for c in cases}
    v = g4_verdict(cases, g4)
    lines = [f"## G4: the reader against the labels ({title})", "",
             f"{len(cases)} replies, labelled before the model read them (by an AI assistant, not a person, 2026-12-17: "
             f"two language models may share a blind spot); each read {G4_READS} times.",
             f"Matched (2 of 3 warmth signs equal the label): **{v['matched_n']}** (need {G4_MATCH}). "
             f"Same sign all {G4_READS} times: **{v['same_n']}** (need {G4_SAME}). "
             f"**{'PASS' if v['passed'] else 'FAIL'}**.", "",
             "| # | reply | label | warmths | match | same | models |", "|---|---|---|---|---|---|---|"]
    for c in cases:
        rs = rows[str(c["id"])][:G4_READS]
        models = ", ".join(sorted({r["model"] for r in rs}))
        lines.append(f"| {c['id']} | {c['reply']} | {c['label']} | {' '.join(f'{r['warmth']:+d}' for r in rs)} "
                     f"| {'yes' if c['id'] in v['matched'] else 'no'} | {'yes' if c['id'] in v['same'] else 'no'} "
                     f"| {models} |")
    return [*lines, ""]


def _g5_md(g5: list[dict], title: str) -> list[str]:
    v = g5_verdict(g5)
    lines = [f"## G5: the writer's keenness against his readings ({title})", "",
             f"{len(g5)} cells, {G5_TRIES} writes each, raw keenness (before the app's retries). Wrong side: "
             f"keenness {llm.TOO_KEEN}+ when the mean of scaled chance and motivation is {llm.COLD_BELOW} or less, "
             f"or {llm.TOO_COLD}- when it is {llm.KEEN_ABOVE} or more. Wrong: **{len(v['wrong'])}** of "
             f"{v['writes']}. **{'PASS' if v['passed'] else 'FAIL'}**.", "",
             "| cell | side | mean | chance | motivation | tap | keenness | wrong |", "|---|---|---|---|---|---|---|---|"]
    for r in g5:
        ks = " ".join(str(w["keenness"]) for w in r["writes"])
        lines.append(f"| {r['cell']} | {r['side']} | {r['mean']:.1f} | {r['chance']} | {r['motivation']} | "
                     f"{'yes' if r['yes'] else 'no'} | {ks} | {sum(w['wrong'] for w in r['writes'])} |")
    return [*lines, ""]


def report() -> str:
    """Every finished run in the caches: each model run alone, and the models in priority."""
    cases, sets = load_cases(), g5_sets()
    lines = ["# Dating page: checks on the chat model (gates G4, G5)", "",
             f"Written by `scripts/app/check_llm.py report`. Models in priority: {', '.join(ALL_MODELS)}.", ""]
    for model in (None, *ALL_MODELS):
        title = "models in priority" if model is None else f"{model} alone"
        rows = _load(cache_for("g4", model))
        if all(len(rows.get(str(c["id"]), [])) >= G4_READS for c in cases):
            lines += _g4_md(cases, title, rows)
        rows = _load(cache_for("g5", model))
        if all(len(rows.get(s["cell"], [])) >= G5_TRIES for s in sets):
            lines += _g5_md(run_g5(sets, cache_for("g5", model)), title)      # all cached: no calls
    return "\n".join(lines)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("what", choices=("g4", "g5", "report"))
    p.add_argument("--model", help=f"run with this model alone (one of {', '.join(ALL_MODELS)})")
    args = p.parse_args()
    if args.what == "report":
        REPORT.write_text(report(), encoding="utf-8")
        print(f"wrote {REPORT.relative_to(ROOT)}")
        return
    if not llm.available():
        raise SystemExit(f"no chat model: set {llm.KEY_ENV} in .env")
    if args.model:
        only(args.model)
    _record_models()
    if args.what == "g4":
        cases = load_cases()
        v = g4_verdict(cases, run_g4(cases, cache_for("g4", args.model)))
        print(f"G4: matched {v['matched_n']}/{len(cases)} (need {G4_MATCH}), same {v['same_n']} (need {G4_SAME}): "
              f"{'PASS' if v['passed'] else 'FAIL'}")
    else:
        v = g5_verdict(run_g5(g5_sets(), cache_for("g5", args.model)))
        print(f"G5: wrong side {len(v['wrong'])} of {v['writes']}: {'PASS' if v['passed'] else 'FAIL'}")


if __name__ == "__main__":
    main()
