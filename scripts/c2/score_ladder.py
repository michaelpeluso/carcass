"""Score the ladder against its frozen split (experiments/ladder/split.yaml; DEC-016, DEC-022, DEC-028), one rung at a
time. Fixed before any ladder run, so the reading of the test and reserved items is pre-registered (rule 5).

For a rung r, from results/c2/ladder/<file>/ (each run's digest checked against experiments/ladder/FROZEN.yaml, and
the pre-registered documents against PREREGISTERED.yaml). Each group of items reads only its own files (ITEM_FILES),
and a tap that appears twice in a group is refused, so no cell is pooled across files:
1. C3a, every calibration item and the ceiling (CAL-MALE) on calibration_<r> + calibration_shuffled_<r>, as
   scripts/c2/score.py does for one model. C3a's threshold, if fitted, rescores every row of the rung.
2. Test items on h0_test_<r> alone (its own baseline, seeds 2000-2199), at the rung's ceiling points. They score H0
   only on m2 (DEC-016); lower rungs are reported. On m2, h2_lesions_m2_da (the g = 0 state) is scored the same way
   at its own ceiling, from its own baseline (DEC-012: the ceiling is per model).
3. Reserved items on m2 (the downstream RES-D items also on m0):
   - H2 lesion items (RES-P1-LESION, RES-MAL-LESION-*): the lesion file with calibration_<r>'s baseline (same seeds),
     only at sweep points where the intact cue drives a response (its yes rate above no cue's, one-sided Fisher at
     alpha; ANA-H2-01). For items expecting less (RES-P1-LESION, on the song neurons' spike count), the
     lesioned/intact ratio is reported against Shiu et al. 2024's silencing cutoff (lesions.phenotype_fraction, C9).
   - RES-DA-NO-INHIBITION: dopamine_m2 (g = 0) against calibration_m2's baseline; h4_sweep_m2 is never scored here.
   - RES-OA-MALE: octopamine_m2 against calibration_m2's baseline.
   - RES-D-*: downstream_<r> alone (its own no-cue cells).
4. H1 on m2 (ANA-H1-01; outcomes.md "H1"): h1_combos_m2 alone. At each sweep point the additive and pass/fail rules
   are fitted on the one- and two-cue combinations and scored on the three- and four-cue ones by held-out
   log-likelihood per tap (analysis.decision.additive_vs_veto); every combination's yes count and decided n is listed.
Items whose runs don't exist yet are reported as not run; nothing is guessed. A cell whose taps were all already
singing has no yes/no (C3b): its items are reported as undecided, and "cells" lists decided_n and already_singing for
every cell of every group of files the rung read.

    .venv/Scripts/python scripts/c2/score_ladder.py m2
"""
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from flytrap.analysis import agreement, decision  # noqa: E402
from flytrap.core import params, runner, split  # noqa: E402
from flytrap.core.config import RESULTS  # noqa: E402

LADDER = runner.EXPERIMENTS / "ladder"
FROZEN = LADDER / "FROZEN.yaml"
PREREGISTERED = LADDER / "PREREGISTERED.yaml"
OUT = RESULTS / "c2" / "ladder"
H2_ITEMS = ("RES-P1-LESION", "RES-MAL-LESION-FEMALE", "RES-MAL-LESION-MALE")
RUNGS = ("m0", "m0a", "m1", "m2")
ITEM_FILES = {              # item group -> the files (for rung r) it reads, and nothing else
    "calibration": lambda r: [f"calibration_{r}", f"calibration_shuffled_{r}"],
    "test": lambda r: [f"h0_test_{r}"],
    "test_dopamine": lambda r: ["h2_lesions_m2_da"] if r == "m2" else [],
    "RES-P1-": lambda r: [f"h2_lesions_{r}", f"calibration_{r}"],
    "RES-MAL-": lambda r: [f"h2_lesions_{r}", f"calibration_{r}"],
    "RES-DA-": lambda r: [f"dopamine_{r}", f"calibration_{r}"],
    "RES-OA-": lambda r: [f"octopamine_{r}", f"calibration_{r}"],
    "RES-D-": lambda r: [f"downstream_{r}"],
    "h1": lambda r: ["h1_combos_m2"] if r == "m2" else [],
}
H1_TRAIN_CUES = (1, 2)      # outcomes.md "H1": fit on the one- and two-cue combinations, score on the rest
RESERVED_RUNGS = {"m0": ("RES-D-",), "m2": ("RES-P1-", "RES-MAL-", "RES-DA-", "RES-OA-", "RES-D-")}
KEY = ["model", "condition", "profile", "sweep_point", "seed"]


def _score_module():
    spec = importlib.util.spec_from_file_location("score", Path(__file__).with_name("score.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


score = _score_module()


def no_duplicates(rows: pd.DataFrame) -> pd.DataFrame:
    """Refuse a group in which one tap (model, condition, profile, sweep point, seed) appears more than once."""
    if rows is not None and rows.duplicated(KEY).any():
        raise ValueError("a tap appears more than once in one item group; cells must not be pooled across files")
    return rows


def loader(root: Path, frozen: Path = FROZEN):
    """files -> the named runs that exist, concatenated; each must come from its frozen file."""
    def load(names):
        tables = []
        for name in names:
            folder = root / name
            if not (folder / "results.parquet").exists():
                continue
            manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
            if manifest["digest"] != runner.frozen_digest(frozen.parent / f"{name}.yaml", frozen):
                raise RuntimeError(f"{name}: results are not from the frozen file")
            tables.append(pd.read_parquet(folder / "results.parquet"))
        return no_duplicates(pd.concat(tables, ignore_index=True)) if tables else None
    return load


def _gate(rows, item, settings, model) -> list:
    """Sweep points where the item's intact cue drives a response above no cue (ANA-H2-01)."""
    intact = {"model": model, **item["b"]}
    nothing = {"model": model, "condition": "baseline", "profile": "no_cue"}
    points = []
    for p in item["sweep_points"]:
        try:
            r = agreement.compare(agreement.select(rows, intact, p)["yes"], agreement.select(rows, nothing, p)["yes"],
                                  "greater", "yes_rate", settings)
        except ValueError:
            continue
        if r["passes"]:
            points.append(p)
    return points


def _try(rows, item, settings, model, points=None) -> dict:
    if rows is None:
        return {"id": item["id"], "model": model, "scored": False, "passes": False, "not_run": "no run"}
    try:
        return agreement.score_item(rows, item, settings, sweep_points=points, model=model)
    except agreement.Undecided as e:           # a cell whose taps were all already singing (C3b)
        return {"id": item["id"], "model": model, "scored": False, "passes": False, "undecided": str(e)}
    except ValueError as e:                    # a cell that hasn't run
        return {"id": item["id"], "model": model, "scored": False, "passes": False, "not_run": str(e)}


def ceiling_for(rows: pd.DataFrame, rules: dict, model: str) -> list:
    """The ceiling item scored on one model's own rows: the sweep points the model's test items are scored at."""
    item = next(i for i in rules["calibration"] if i["id"] == rules["settings"]["ceiling_item"])
    return agreement.ceiling_points([_try(rows, item, rules["settings"], model)], rules["settings"])


def _group(item_id: str) -> str:
    return next(prefix for prefix in ITEM_FILES if prefix.startswith("RES-") and item_id.startswith(prefix))


def design(rows: pd.DataFrame) -> pd.DataFrame:
    """The cue design of the combo:<cue>+<cue> profiles that ran: one row per combination, 0/1 per cue group."""
    cues = params.get("profiles.cue_groups")
    profiles = sorted(p for p in rows["profile"].unique() if str(p).startswith("combo:"))
    present = {p: p.split(":", 1)[1].split("+") for p in profiles}
    return pd.DataFrame([[int(c in present[p]) for c in cues] for p in profiles], index=profiles, columns=cues)


def h1(rows: pd.DataFrame, model: str, sweep_points) -> dict:
    """ANA-H1-01 as pre-registered: per sweep point, both rules fitted on the one- and two-cue combinations and scored
    on the others. The combinations and their cues are read from the combo:<cue>+<cue> profiles that ran."""
    design_ = design(rows)
    profiles = list(design_.index)
    train = [p for p in profiles if design_.loc[p].sum() in H1_TRAIN_CUES]
    test = [p for p in profiles if p not in train]
    out = {"train": train, "test": test, "points": {}}
    for point in map(int, sweep_points):      # plain int: json refuses numpy integers as keys
        try:
            yes, n = zip(*(decision.counts(rows, {"model": model, "condition": "baseline", "profile": p}, point)
                           for p in profiles))
        except ValueError as e:                # a combination with no decided tap: the point can't be fitted
            out["points"][point] = {"scored": False, "reason": str(e)}
            continue
        fit = decision.additive_vs_veto(design_, yes, n, train, test)
        a, v = fit["additive"]["held_out_loglik"], fit["veto"]["held_out_loglik"]
        out["points"][point] = {"scored": True, **fit, "better": "additive" if a > v else "veto" if v > a else "tie",
                                "counts": {p: {"yes": y, "decided_n": m} for p, y, m in zip(profiles, yes, n)}}
    return out


def score_rows(rung: str, load, rules: dict, target: float) -> dict:
    """Steps 1-3 of the module docstring; ``load(files)`` returns those files' rows (or None)."""
    settings = rules["settings"]
    cal = load(ITEM_FILES["calibration"](rung))
    if cal is None or not cal["condition"].astype(str).str.startswith("shuffled_wiring").any():
        return {"rung": rung, "status": "calibration not run"}
    calibration = score.score_model(cal, rules, target)
    model, k = calibration["model"], calibration["c3a"]["k"]

    cells = {"+".join(ITEM_FILES["calibration"](rung)): calibration["cells"]}

    def rescored(files):
        rows = no_duplicates(load(files))
        if rows is not None and k is not None:
            rows = agreement.apply_threshold(rows, k)
        if rows is not None:
            cells["+".join(files)] = score.cells(rows)
        return rows

    out = {"rung": rung, "model": model, "calibration": calibration, "h0_scored": rung == "m2"}
    test_rows = rescored(ITEM_FILES["test"](rung))
    out["tests"] = [_try(test_rows, item, settings, model, calibration["ceiling_points"])
                    for item in rules["test"]["items"]]
    if ITEM_FILES["test_dopamine"](rung):
        da = rescored(ITEM_FILES["test_dopamine"](rung))
        if da is None:
            out["tests_dopamine"] = {"status": "not run"}
        else:
            da_model = da["model"].iloc[0]
            ceiling = ceiling_for(da, rules, da_model)
            out["tests_dopamine"] = {"model": da_model, "ceiling_points": ceiling,
                                     "tests": [_try(da, item, settings, da_model, ceiling)
                                               for item in rules["test"]["items"]],
                                     "h2": [_try(da, item, settings, da_model, _gate(da, item, settings, da_model))
                                            for item in rules["reserved"] if item["id"] in H2_ITEMS]}
    reserved = []
    for item in rules["reserved"]:
        if not item["id"].startswith(RESERVED_RUNGS.get(rung, ())):
            continue
        rows = rescored(ITEM_FILES[_group(item["id"])](rung))
        if item["id"] in H2_ITEMS and rows is not None:
            gate = _gate(rows, item, settings, model)
            scored = _try(rows, item, settings, model, gate)
            scored["gated_points"] = gate
            if item["direction"] == "less" and scored.get("points"):
                scored["shiu_phenotype"] = {p: r["ratio"] is not None and r["ratio"] <= params.get("lesions.phenotype_fraction")
                                            for p, r in scored["points"].items()}
            reserved.append(scored)
        else:
            reserved.append(_try(rows, item, settings, model))
    out["reserved"] = reserved
    if ITEM_FILES["h1"](rung):
        combos = rescored(ITEM_FILES["h1"](rung))
        out["h1"] = {"status": "not run"} if combos is None else h1(combos, combos["model"].iloc[0],
                                                                    sorted(combos["sweep_point"].unique()))
    out["cells"] = cells
    return out


def check_preregistered() -> None:
    pinned = yaml.safe_load(PREREGISTERED.read_text(encoding="utf-8"))
    for name, digest in pinned.items():
        if hashlib.sha256((LADDER / name).read_bytes()).hexdigest() != digest:
            raise RuntimeError(f"{name} changed after it was pre-registered")


def main():
    rung = sys.argv[1]
    if rung not in RUNGS:
        raise SystemExit(f"rung is one of {list(RUNGS)}")
    runner.check_frozen(LADDER / "split.yaml", FROZEN)
    check_preregistered()
    rules = split.load(LADDER / "split.yaml")
    result = score_rows(rung, loader(OUT), rules, params.get("readout.fallback_target_yes"))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"score_{rung}.json").write_text(json.dumps(result, indent=1, default=str), encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k not in ("cells", "calibration")}, indent=1,
                     default=str)[:4000])


if __name__ == "__main__":
    main()
