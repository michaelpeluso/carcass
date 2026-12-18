"""Score the calibration runs against the frozen split (ISS-006; DEC-012's rules, in the split's order).

For each model (the wiring alone; wiring + C5 when calibration_c5 has run), from the frozen experiments' results:
1. C3a: if baseline virgin_female and male both reach the split's saturation_yes_rate at both sweep points, one
   song-spike threshold k is fitted (readouts.calibrate_threshold) so baseline virgin_female, pooled over both points,
   gives readout.fallback_target_yes; every row of that model is rescored with k. Settled before anything else.
2. Every calibration item is scored on the rows as C3a leaves them (analysis.agreement).
3. C5: if CAL-FEMALE-NOCUE or CAL-FEMALE-SHUFFLED fails for the wiring alone, C5 is triggered (its twins run); if
   they still fail with C5, calibration stops and the H0 test runs for the wiring alone only.
4. Ceiling: the sweep points where each model's ceiling item (CAL-MALE) passes, the only points its H0 test is
   scored at.
Every item is reported, including those expected to fail. The test items are not scored here (task 7).

    .venv/Scripts/python scripts/c2/score.py
"""
import json
import subprocess
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from flytrap.analysis import agreement  # noqa: E402
from flytrap.core import params, runner, split  # noqa: E402
from flytrap.core.config import RESULTS, ROOT  # noqa: E402
from flytrap.readouts import calibrate_threshold  # noqa: E402

OUT = RESULTS / "c2" / "calibration"
WIRING_RUNS = ("calibration", "calibration_shuffled")
C5_RUNS = ("calibration_c5", "calibration_shuffled_c5")
FEMALE_ITEMS = ("CAL-FEMALE-NOCUE", "CAL-FEMALE-SHUFFLED")
VIRGIN, MALE = {"condition": "baseline", "profile": "virgin_female"}, {"condition": "baseline", "profile": "male"}
POINTS = [0, 1]


def c3a(rows: pd.DataFrame, settings: dict, target: float) -> dict:
    """C3a for one model's rows: whether it triggers, and k if so."""
    model = {"model": rows["model"].iloc[0]}
    virgin_cell, male_cell = {**VIRGIN, **model}, {**MALE, **model}
    virgin = agreement.saturated(rows, virgin_cell, POINTS, settings)
    male = agreement.saturated(rows, male_cell, POINTS, settings)
    out = {"virgin_female": virgin["rates"], "male": male["rates"],
           "triggered": virgin["saturated"] and male["saturated"], "k": None}
    if out["triggered"]:
        spikes = pd.concat([agreement.select(rows, virgin_cell, p) for p in POINTS])["song_dn_spikes"].to_numpy()
        out["k"] = calibrate_threshold(spikes, target)
        out["virgin_female_rate_at_k"] = float((spikes >= out["k"]).mean())
    return out


def _score(rows, item, settings, model) -> dict:
    """One item, or why it has no score when a cell has no tap with a yes/no (C3b). A cell with no rows still raises."""
    try:
        return agreement.score_item(rows, item, settings, model=model)
    except agreement.Undecided as e:
        return {"id": item["id"], "model": model, "scored": False, "passes": False, "undecided": str(e)}


def score_model(rows: pd.DataFrame, rules: dict, target: float) -> dict:
    """C3a, then every calibration item, then the ceiling, for one model's rows."""
    settings = rules["settings"]
    threshold = c3a(rows, settings, target)
    scored = agreement.apply_threshold(rows, threshold["k"]) if threshold["triggered"] else rows
    model = rows["model"].iloc[0]
    items = [_score(scored, item, settings, model) for item in rules["calibration"]]
    return {"model": model, "c3a": threshold, "items": items,
            "female_items_pass": all(s["passes"] for s in items if s["id"] in FEMALE_ITEMS),
            "ceiling_points": agreement.ceiling_points(items, settings), "cells": cells(scored)}


def cells(rows: pd.DataFrame) -> list[dict]:
    """Per condition family x profile x sweep point: taps, taps with a yes/no (decided_n; the rest were already
    singing, C3b), the yes rate among those, mean song and P1 spikes (shuffles pooled)."""
    family = rows["condition"].astype(str).str.split("=").str[0]
    columns = {"n": ("yes", "size"), "decided_n": ("yes", "count"), "yes_rate": ("yes", "mean"),
               "song_dn_spikes": ("song_dn_spikes", "mean"), "p1_spikes": ("p1_spikes", "mean")}
    if "already_singing" in rows:
        columns["already_singing"] = ("already_singing", "mean")
    table = (rows.assign(condition=family).groupby(["condition", "profile", "sweep_point"])
             .agg(**columns).reset_index())
    return table.to_dict("records")


def decide(wiring: dict, c5: dict | None) -> dict:
    """The C5 rule and what the H0 test runs as."""
    if wiring["female_items_pass"]:
        return {"c5_triggered": False, "h0_models": ["wiring"], "note": "female items pass without C5"}
    if c5 is None:
        return {"c5_triggered": True, "h0_models": None, "note": "run calibration_c5 and calibration_shuffled_c5"}
    if c5["female_items_pass"]:
        return {"c5_triggered": True, "h0_models": ["wiring", c5["model"]], "note": "C5 adopted"}
    return {"c5_triggered": True, "h0_models": ["wiring"],
            "note": "female items fail with C5 too: calibration stops; the H0 test runs for the wiring alone"}


def load_runs(names, root: Path) -> pd.DataFrame | None:
    """Concatenate the named runs' results; None if none has run. Each run's frozen digest is checked first."""
    tables = []
    for name in names:
        folder = root / name
        if not (folder / "results.parquet").exists():
            continue
        manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
        if manifest["digest"] != runner.frozen_digest(runner.EXPERIMENTS / f"{name}.yaml"):
            raise RuntimeError(f"{name}: results are not from the frozen file")
        tables.append(pd.read_parquet(folder / "results.parquet"))
    if tables and len(tables) != len(names):
        raise RuntimeError(f"{names}: some runs are missing; score a model only when all its runs exist")
    return pd.concat(tables, ignore_index=True) if tables else None


def compute(root: Path = OUT) -> dict:
    rules_file = runner.EXPERIMENTS / "split.yaml"
    runner.check_frozen(rules_file)
    rules = split.load(rules_file)
    target = params.get("readout.fallback_target_yes")
    wiring = score_model(load_runs(WIRING_RUNS, root), rules, target)
    c5_rows = load_runs(C5_RUNS, root)
    c5 = None if c5_rows is None else score_model(c5_rows, rules, target)
    return {"settings": rules["settings"], "fallback_target_yes": target,
            "models": [m for m in (wiring, c5) if m is not None], "decision": decide(wiring, c5),
            "git": {"head": _git("rev-parse", "HEAD"), "clean": _git("status", "--porcelain") == ""}}


def _git(*args) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def _fmt(x, digits=3) -> str:
    return "-" if x is None else f"{x:.{digits}f}"


def report(result: dict) -> str:
    s = result["settings"]
    lines = ["# Calibration scores (split.yaml, frozen)", "",
             f"Script `scripts/c2/score.py`. One-sided tests at alpha {s['alpha']} (Fisher exact on yes counts, "
             f"Mann-Whitney U on spike counts); an item passes only at every listed sweep point. Sweep point 0/1 = "
             f"the low/high end of each cue's sweep. Rules applied in the split's order: C3a per model, C5, ceiling.",
             ""]
    for m in result["models"]:
        t = m["c3a"]
        rates = lambda r: ", ".join(f"{p}: {v:.3f}" for p, v in r.items())  # noqa: E731
        lines += [f"## Model: {m['model']}", "",
                  f"C3a: baseline virgin female yes rate {rates(t['virgin_female'])}; male {rates(t['male'])}; "
                  + (f"both saturate (>= {s['saturation_yes_rate']}), so k = {t['k']} song spikes (virgin female "
                     f"pooled at k: {t['virgin_female_rate_at_k']:.3f}; target {result['fallback_target_yes']})."
                     if t["triggered"] else "not triggered (primary yes rule kept)."), "",
                  "| Item | Point | a | b | Ratio | p | Passes |", "|---|---|---|---|---|---|---|"]
        for item in m["items"]:
            for p, r in item["points"].items():
                lines.append(f"| {item['id']} | {p} | {_fmt(r['a'])} | {_fmt(r['b'])} | {_fmt(r['ratio'], 2)} | "
                             f"{r['p']:.2g} | {'yes' if r['passes'] else 'no'} |")
        lines += ["", f"Ceiling ({s['ceiling_item']}) passes at sweep points: {m['ceiling_points'] or 'none'}.", "",
                  "Cells (shuffles pooled):", "",
                  "| Condition | Profile | Point | Taps | Yes rate | Song DN spikes | P1 spikes |",
                  "|---|---|---|---|---|---|---|"]
        lines += [f"| {c['condition']} | {c['profile']} | {c['sweep_point']} | {c['n']} | {c['yes_rate']:.3f} | "
                  f"{c['song_dn_spikes']:.1f} | {c['p1_spikes']:.1f} |" for c in m["cells"]]
        lines.append("")
    d = result["decision"]
    lines += ["## C5 rule", "", f"C5 triggered: {'yes' if d['c5_triggered'] else 'no'}. {d['note']}.", "",
              f"Scored at commit `{result['git']['head'][:7]}`"
              + ("" if result["git"]["clean"] else " with uncommitted changes") + "."]
    return "\n".join(lines) + "\n"


def main():
    result = compute()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "score.json").write_text(json.dumps(result, indent=1, default=str), encoding="utf-8")
    text = report(result)
    (OUT / "score.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
