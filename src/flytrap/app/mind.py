"""The "Mind of the fly" page's payload (DEC-047): for each hypothesis H0-H5 (spec section 2.1, DEC-026), the saved
cells, the scored items and the decision measures the page draws, read from the result files. The browser computes
nothing (DLV-APP-01, ISS-031); the only numbers made here are the cell counting (saved.py's), the gain curve's rates and
95% Wilson intervals (saved.wilson), the fly's H4 song ratio, and each H1 rule's prediction for the held-out mixtures
from its saved fit; the ladder (bare wiring to the fitted dopamine state) is read from the frozen rungs' score files."""
import json
import math
from pathlib import Path

from flytrap.core import params
from flytrap.core.config import RESULTS, ROOT

from flytrap.app.saved import wilson

SUMMARIES: dict[str, Path] = {
    "checks_final": RESULTS / "c2" / "final" / "checks.json",
    "decision_f1_da": RESULTS / "c2" / "decision_f1" / "decision_f1_da.json",
    "decision_f1_wiring": RESULTS / "c2" / "decision_f1" / "decision_f1_wiring.json",
    "h4_fit_h4_sweep_m2": RESULTS / "c2" / "cva" / "h4_fit_h4_sweep_m2.json",
    "vision_test": RESULTS / "vision" / "test.json",
    "score_m0": RESULTS / "c2" / "ladder" / "score_m0.json",
    "score_m0a": RESULTS / "c2" / "ladder" / "score_m0a.json",
    "score_m1": RESULTS / "c2" / "ladder" / "score_m1.json",
    "score_m2": RESULTS / "c2" / "ladder" / "score_m2.json",
}

ITEM_KEYS = ("id", "phenotype", "source", "reading", "scored", "passes")
POINT_KEYS = ("a", "b", "p", "passes", "ratio", "ci")
H2_ITEMS = ("RES-P1-LESION", "RES-MAL-LESION-FEMALE", "RES-MAL-LESION-MALE")
DECISION_KEYS = ("dopamine", "octopamine", "ethanol", "synthesis")


def summary(key: str) -> dict:
    """One whitelisted summary file, parsed. Raises FileNotFoundError naming the file when it is absent."""
    path = SUMMARIES[key]
    if not path.exists():
        raise FileNotFoundError(str(path))
    return json.loads(path.read_text(encoding="utf-8"))


def item(d: dict) -> dict:
    """A scored item, slimmed to what the page reads."""
    out = {k: d[k] for k in ITEM_KEYS if k in d}
    if "passes" not in out and "outcome" in d:           # discrimination_da items: 'pass', 'fail' or 'cant_tell'
        out["passes"] = d["outcome"] == "pass" if d["outcome"] in ("pass", "fail") else d["outcome"]
    out["points"] = {p: {k: v[k] for k in POINT_KEYS if k in v} for p, v in d.get("points", {}).items()}
    return out


def _cells(rows: list[dict], *files: str, point: int | None = None) -> list[dict]:
    return [r for r in rows if r["file"] in files and (point is None or r["point"] == point)]


def _by_id(items: list[dict], ids) -> list[dict]:
    found = {i["id"]: i for i in items}
    return [item(found[i]) for i in ids]


def predict(fit: dict, combo: str) -> dict:
    """Both H1 rules' yes rate for one mixture ('combo:a+b'), as decision.additive_vs_veto scores them: additive is the
    probit of the intercept plus the weights of the cues present; pass/fail is p_pass when every required cue is
    present and no vetoing cue is, else p_fail."""
    cues = combo.removeprefix("combo:").split("+")
    w = fit["additive"]["weights"]
    z = w["intercept"] + sum(w[c] for c in cues)
    v = fit["veto"]
    passes = all(c in cues for c in v["require"]) and not any(c in cues for c in v["veto"])
    return {"additive": 0.5 * math.erfc(-z / math.sqrt(2)), "veto": v["p_pass"] if passes else v["p_fail"]}


def _fits(h1: dict) -> dict:
    """The H1 rule fits per sweep point, without the raw counts (the cells carry those), with each rule's prediction
    for every held-out mixture."""
    out = {}
    for p, d in h1["points"].items():
        fit = {k: v for k, v in d.items() if k != "counts"}
        fit["predicted"] = {t: predict(fit, t) for t in h1["test"]}
        out[p] = fit
    return out


def _fly() -> dict:
    """The fly's yes rates for H4 from the ledger (Zhang et al. 2018 Table S1), and their knockdown-to-none ratio."""
    fly = {"target": params.get("dopamine.fit_target_yes"), "knockdown": params.get("dopamine.knockdown_yes"),
           "no_dopamine": params.get("readout.fallback_target_yes")}
    fly["ratio"] = fly["knockdown"] / fly["no_dopamine"]
    return fly


LADDER_RUNGS = ("m0", "m0a", "m1", "m2")           # the frozen ladder before the cVA rebuild (DEC-016, DEC-032)


def _ladder(rows: list[dict]) -> list[dict]:
    """Song per partner at the high cue rate on each rung, from the bare wiring to the fitted dopamine state: the frozen
    rungs from their score files, the rebuilt corrected baseline and its dopamine twin from the saved rows. A rung whose
    taps all start while singing (M0a) has yes None and its share of such taps in 'singing'."""
    out = []
    for rung in LADDER_RUNGS:
        d = summary(f"score_{rung}")
        cells = next(v for k, v in d["cells"].items() if k.startswith(f"calibration_{rung}"))
        out.append({"rung": rung, "model": d["model"], "file": f"score_{rung}", "cells": [
            {"profile": c["profile"], "n": c["decided_n"], "yes": None if not c["decided_n"] else c["yes_rate"],
             "singing": c["already_singing"]}
            for c in cells if c["condition"] == "baseline" and c["sweep_point"] == 1]})
    for rung, file in (("corrected", "calibration_m2_cva_fa"), ("dopamine", "calibration_m2_cva_da_fa")):
        cells = _cells(rows, file, point=1)
        out.append({"rung": rung, "model": cells[0]["model"], "file": file, "cells": [
            {"profile": c["profile"], "n": c["n"], "k": c["k"], "yes": c["yes"]} for c in cells if c["condition"] == "baseline"]})
    return out


def mind_payload(rows: list[dict]) -> dict:
    """The page's data, keyed h0..h5 in number order, then the summary files used. rows: saved.saved_rates()."""
    checks = summary("checks_final")
    da, wiring = summary("decision_f1_da"), summary("decision_f1_wiring")
    sweep, vision = summary("h4_fit_h4_sweep_m2"), summary("vision_test")
    reserved_da, reserved_wiring = checks["reserved_f1"]["dopamine state"], checks["reserved_f1"]["wiring alone"]
    h1 = reserved_da["h1"]
    page = {
        "h0": {"cells": _cells(rows, "calibration_m2_cva_da_fa", "calibration_m2_cva_fa", point=1),
               "test_cells": _cells(rows, "h0_test_m2_cva_da_f1", point=1),
               "calibration_items": [item(i) for i in checks["discrimination_da"]["items"]],
               "held_out": [item(i) for i in checks["held_out"]["retest"]["tests"]]},
        "h1": {"cells": _cells(rows, "h1_combos_m2_cva_da_fa"), "train": h1["train"], "test": h1["test"],
               "points": _fits(h1), "wiring_points": _fits(reserved_wiring["h1"])},
        "h2": {"cells": _cells(rows, "h2_lesions_m2_da_cva_f1", "p1a_m2_cva_da_fa", "antenna_m2_cva_da_fa"),
               "items": _by_id(reserved_da["items"], H2_ITEMS),
               "wiring_items": _by_id(reserved_wiring["items"], H2_ITEMS),
               "neural": [item(i) for i in checks["antenna"]["dopamine state"]["items"]
                          + checks["antenna"]["dopamine state"]["n2"]],
               "p1a": [item(i) for i in checks["p1a"]["dopamine state"]["items"]]},
        "h3": {"tested": False},
        "h4": {"sweep": {"model": sweep["model"],
                         "point_1": [[g, k, n, k / n, *wilson(k, n)] for g, k, n in sweep["rates"]["1"]]}, "fit": sweep["fit"]["1"],
               "sweep_has_cva_bypass": "cva_bypass" in sweep["model"],
               "fly": _fly(),
               "item": _by_id(reserved_wiring["items"], ["RES-DA-NO-INHIBITION"])[0]},
        "h5": {"dopamine_state": {k: da[k] for k in DECISION_KEYS}, "wiring": {k: wiring[k] for k in DECISION_KEYS},
               "smallest_change_z": params.get("analysis.smallest_change_z"),
               "fitted_gain": params.get("dopamine.fitted_gain"),
               "oa_item": _by_id(reserved_da["items"], ["RES-OA-MALE"])[0],
               "vision": vision["dopamine state (scored)"]},
        "ladder": _ladder(rows),
        "files": {k: p.relative_to(ROOT).as_posix() for k, p in SUMMARIES.items()},
    }
    page["tally"] = _tally(page)
    shuffled = [r for r in rows if r["file"] == "calibration_shuffled_m2_cva_fa" and r["point"] == 1]
    page["tally"]["shuffled"] = {"k": sum(r["k"] for r in shuffled), "n": sum(r["n"] for r in shuffled)}
    pc1 = [i for i in reserved_da["items"] if i["id"].startswith("RES-D-PC1")]
    page["tally"]["pc1"] = {"pass": sum(i["passes"] is True for i in pc1), "n": len(pc1)}
    return page


def _tally(page: dict) -> dict:
    """Every count and difference the page prints, so the browser only reads them (DLV-APP-01)."""
    cal, held = page["h0"]["calibration_items"], page["h0"]["held_out"]
    failed = [i["id"] for i in held if i["passes"] is False]
    h1, fit = page["h1"], page["h1"]["points"]["1"]
    pts = page["h4"]["item"]["points"]
    return {
        "h0": {"calibration_pass": sum(i["passes"] is True for i in cal), "calibration_n": len(cal),
               "held_out_fail": len(failed),
               "held_out_pass": sum(i["passes"] is True for i in held), "held_out_n": len(held), "held_out_fail_ids": failed},
        "h1": {"gap_point_1": abs(fit["additive"]["held_out_loglik"] - fit["veto"]["held_out_loglik"]),
               "zero_yes_low_n": sum(c["point"] == 0 and c["profile"] in h1["test"] and c["yes"] == 0
                                     for c in h1["cells"])},
        "h4": {"points_passing": [k for k, p in pts.items() if p.get("passes") is True],
               "points_failing": [k for k, p in pts.items() if p.get("passes") is False]},
    }
