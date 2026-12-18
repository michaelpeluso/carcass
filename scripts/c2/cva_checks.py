"""Checks on the cVA-corrected model (plan 2026-11-18 Task 10; DEC-035). Post-test-set (DEC-032): none of these is a
fit target, and none was read before the correction was final.

Three models, each read from its own frozen runs (digests checked against experiments/ladder/FROZEN.yaml by
score_ladder.loader):
- frozen M2 (before C11b): results/c2/ladder/{calibration_m2, calibration_shuffled_m2, h2_lesions_m2_da};
- C11b (before the cVA correction): results/c2/ladder_c11b/{calibration_m2, calibration_shuffled_m2} (no H2 run);
- cVA-corrected: <after root>/{calibration_m2_cva, calibration_shuffled_m2_cva, h2_lesions_m2_da_cva}; --calibration,
  --shuffled, --da and --h2 name other files (DEC-039's twins with the fitted bypass gain) in their place.
For each:
1. C3a exactly as scripts/c2/score.py (a threshold k, if fitted, rescores that model's rows, the H2 file's too).
2. The calibration checks (split.yaml): CAL-OR67D-FEMALE, CAL-MATED, CAL-MALE, CAL-FEMALE-NOCUE, CAL-FEMALE-SHUFFLED;
   the other calibration items are listed too. A file not yet run is reported as not run.
3. CHK-ZHANG-6I (DEC-035, held out): lesion:p1 against baseline, virgin_female, in the fitted dopamine state (the H2
   file), yes rate, one-sided Fisher at cva_fit.alpha, per sweep point; a point scores only where the baseline's yes
   rate is inside cva_fit.saturation_band (analysis.cva_items.score_falls). Combined: pass if every scored point
   passes, fail if any scored point fails, cant_tell if no point scores.
4. RES-P1-LESION (split.yaml), descriptive only (ISS-021): the H2 files in the dopamine state have no no_cue cell,
   so ANA-H2-01's gate (the intact cue drives yes above no cue) can't be applied, and no cell is borrowed from
   another file. Song spikes against the file's own baseline at every sweep point, the one-sided Mann-Whitney p, and
   the lesioned/intact ratio against lesions.phenotype_fraction (Shiu et al. 2024); no pass or fail.
5. Discrimination in the dopamine state (DEC-037; post hoc): CAL-MALE-DA, CAL-MATED-DA and CAL-OR67D-FEMALE-DA
   (experiments/ladder/discrimination_da.yaml, pre-registered) on <after root>/calibration_m2_cva_da, scored by the
   band rule above (band_item) against virgin_female. The wiring-alone CAL-MALE, CAL-MATED and CAL-OR67D-FEMALE are
   still computed and labelled descriptive. A run not yet copied to the root is reported as not run.
6. Held-out lesion items (DEC-040; ISS-029), only when --retest / --retest-wiring name the retest runs (frozen
   files with retest_of h0_test_m2.yaml): TEST-OR67D-MALE, TEST-GR32A-MALE and TEST-GR32A-MATED by the split's own
   test rule (agreement.score_item: one-sided, no band), scored in the dopamine state at the sweep points where
   CAL-MALE-DA passes (section 5), and on the wiring alone at the points where the split's ceiling item (CAL-MALE)
   passes on the corrected calibration, reported as descriptive. A C3a threshold, if fitted, rescores them first.
7. Reserved items and H1 on the F1 model (DEC-042), only with --reserved: each item of split.yaml's reserved list by
   its own rule as scripts/c2/score_ladder.py applies it, in each state's own files (F1_RESERVED): the H2 items on
   the H2 file alone, gated by ANA-H2-01 on that file's no_cue cell; RES-OA-MALE on the octopamine file with the
   state's calibration (same seeds); RES-D-* on the downstream file alone; RES-DA-NO-INHIBITION on the g = 0 file
   with the wiring-alone calibration (it copies no-dopamine flies, Zhang et al. 2018 Table S1 rows 38 vs 36); H1
   (score_ladder.h1) on the state's cue-combination file. Scored in the fitted dopamine state, descriptive on the
   wiring alone (DEC-037's genotype rule), RES-DA-NO-INHIBITION the other way round. A C3a threshold, if fitted,
   rescores every file first.
8. P1a activation (DEC-043), only with --p1a: CAL-P1-GRADED and CAL-P1-THRESHOLD by their own split.yaml rules with
   p1a_activation in place of p1_activation (the P1a types Hoopfer et al. 2015 drove), on each state's P1a file
   (P1A_SETS); scored in the fitted dopamine state, descriptive on the wiring alone (DEC-037's genotype rule). The
   all-pC1 values on the wiring-alone calibration are listed beside them (the before record). Leak check: the P1a
   file's no_cue rows equal its state's calibration no_cue rows tap by tap (same seeds); any difference is reported.
9. Antenna removal and neural-level checks (DEC-045; post hoc), only with --antenna: Clowney et al. 2015 Fig. 5D-F
   (lesion:antenna raises P1 to mated females, leaves virgins similar) on each state's antenna file (ANTENNA_SETS),
   and the neural-level items (N2_ITEMS: Kallman et al. 2015 Fig. 2B; Clowney et al. 2015 Fig. 1G-I and 6G) on the
   state's calibration and cue-combination files, all on P1 spikes per tap. Directional items are scored at
   SCORED_POINTS; "no change" items are descriptive (difference and CI). Scored in the fitted dopamine state,
   descriptive on the wiring alone. Leak check: the antenna file's baseline rows equal the calibration's tap by tap.
CHK-ZHANG-6I copies von Philipsborn et al. 2011 Fig. 2C (DEC-036; ISS-022): Zhang Fig. 6I silences P1 during ongoing
courtship (termination), where the item reads song initiation per tap. The ID is kept as frozen in the results.
Every cell's taps, decided taps and already-singing fraction are listed (rule 5: every seed, none excluded).

    .venv/Scripts/python scripts/c2/cva_checks.py [--after-root runs/c2/ladder] [--out results/c2/cva_fb]
        [--calibration NAME] [--shuffled NAME] [--da NAME] [--h2 NAME] [--retest NAME] [--retest-wiring NAME]
        [--reserved] [--p1a] [--antenna]

--out names the report folder (default results/c2/cva, the before record of DEC-038).
"""
import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from flytrap.analysis import agreement, cva_items  # noqa: E402
from flytrap.core import params, runner, split  # noqa: E402
from flytrap.core.config import RESULTS, ROOT  # noqa: E402

LADDER = runner.EXPERIMENTS / "ladder"
OUT = RESULTS / "c2" / "cva"
CHECKS = ("CAL-OR67D-FEMALE", "CAL-MATED", "CAL-MALE", "CAL-FEMALE-NOCUE", "CAL-FEMALE-SHUFFLED")
DESCRIPTIVE = ("CAL-OR67D-FEMALE", "CAL-MATED", "CAL-MALE")     # scored in the dopamine state since DEC-037
DISCRIMINATION = "discrimination_da"
DA_CEILING = "CAL-MALE-DA"        # DEC-040: the held-out items' ceiling in the dopamine state
RETESTS = {"retest": None, "retest_wiring": None}     # DEC-040's runs; none by default (the before record)
NAMES = {"calibration": "calibration_m2_cva", "shuffled": "calibration_shuffled_m2_cva", "da": "calibration_m2_cva_da",
         "h2": "h2_lesions_m2_da_cva"}
F1_RESERVED = {     # DEC-042: each state's files for section 7; "reading" is how its items count
    "dopamine state": {"reading": "scored", "calibration": "calibration_m2_cva_da_fa", "h2": "h2_lesions_m2_da_cva_f1",
                       "octopamine": "octopamine_m2_cva_da_fa", "downstream": "downstream_m2_cva_da_fa",
                       "combos": "h1_combos_m2_cva_da_fa", "dopamine": None},
    "wiring alone": {"reading": "descriptive", "calibration": "calibration_m2_cva_fa", "h2": "h2_lesions_m2_cva_f1",
                     "octopamine": "octopamine_m2_cva_fa", "downstream": "downstream_m2_cva_fa",
                     "combos": "h1_combos_m2_cva_fa", "dopamine": "dopamine_m2_cva_fa"},
}
P1A_SETS = {       # DEC-043: each state's P1a check file and the calibration whose no_cue rows it must equal
    "dopamine state": {"reading": "scored", "p1a": "p1a_m2_cva_da_fa", "calibration": "calibration_m2_cva_da_fa"},
    "wiring alone": {"reading": "descriptive", "p1a": "p1a_m2_cva_fa", "calibration": "calibration_m2_cva_fa"},
}
P1A_ITEMS = ("CAL-P1-GRADED", "CAL-P1-THRESHOLD")
ANTENNA_SETS = {   # DEC-045: each state's antenna file, its calibration twin and its cue-combination file
    "dopamine state": {"reading": "scored", "antenna": "antenna_m2_cva_da_fa",
                       "calibration": "calibration_m2_cva_da_fa", "combos": "h1_combos_m2_cva_da_fa"},
    "wiring alone": {"reading": "descriptive", "antenna": "antenna_m2_cva_fa",
                     "calibration": "calibration_m2_cva_fa", "combos": "h1_combos_m2_cva_fa"},
}
ANTENNA_LEAK_PROFILES = ("no_cue", "virgin_female", "mated_female")
SCORED_POINTS = [1]       # DEC-045: scored where CAL-MALE-DA passes on the F1 calibration (DEC-040's rule); 0 reported
_P1 = {"measure": "p1_spikes", "sweep_points": [0, 1]}
# DEC-045's neural-level checks (post hoc, DEC-032), P1 spikes per tap. "directional": scored at SCORED_POINTS by
# agreement.score_item; "descriptive": the fly result is "no change", which a one-sided test can't score, so the
# difference and its 95% CI are reported (the direction field only feeds the p shown).
ANTENNA_ITEMS = [
    {"id": "CHK-CLOWNEY-5F-MATED", "kind": "directional", **_P1, "direction": "greater",
     "phenotype": "Removing the antennae raises P1's response to mated females",
     "source": "clowney2015 Fig. 5D-F (significantly increased in males lacking antennae)",
     "a": {"condition": "lesion:antenna", "profile": "mated_female"},
     "b": {"condition": "baseline", "profile": "mated_female"}},
    {"id": "CHK-CLOWNEY-5F-VIRGIN", "kind": "descriptive", **_P1, "direction": "greater",
     "phenotype": "Removing the antennae leaves P1's response to virgin females similar",
     "source": "clowney2015 Fig. 5D-F (similar in males with or without their antennae)",
     "a": {"condition": "lesion:antenna", "profile": "virgin_female"},
     "b": {"condition": "baseline", "profile": "virgin_female"}},
]
N2_ITEMS = [       # read from the state's calibration and cue-combination files (no new run)
    {"id": "CHK-KALLMAN-2F", "kind": "directional", **_P1, "direction": "greater",
     "phenotype": "F-cell drive alone raises P1", "source": "kallman2015 Fig. 2B (F cells activate P1)",
     "a": {"condition": "baseline", "profile": "virgin_female"}, "b": {"condition": "baseline", "profile": "no_cue"}},
    {"id": "CHK-KALLMAN-2M", "kind": "descriptive", **_P1, "direction": "greater",
     "phenotype": "M-cell drive alone gives no significant P1 response",
     "source": "kallman2015 Fig. 2B (no significant calcium response upon M cell activation)",
     "a": {"condition": "baseline", "profile": "combo:m_cells_fore"},
     "b": {"condition": "baseline", "profile": "no_cue"}},
    {"id": "CHK-CLOWNEY-1GI", "kind": "directional", **_P1, "direction": "less",
     "phenotype": "Contact with a male evokes less P1 activity than contact with a virgin female",
     "source": "clowney2015 Fig. 1G-I (little P1 activity on a male's abdomen)",
     "a": {"condition": "baseline", "profile": "male"}, "b": {"condition": "baseline", "profile": "virgin_female"}},
    {"id": "CHK-CLOWNEY-6G", "kind": "directional", **_P1, "direction": "less",
     "phenotype": "cVA on a virgin female lowers P1's response to her",
     "source": "clowney2015 Fig. 6G (strongly reduced when females were perfumed with cVA)",
     "a": {"condition": "baseline", "profile": "or67d_female"},
     "b": {"condition": "baseline", "profile": "virgin_female"}},
]
LEAK_COLUMNS = ["sweep_point", "seed", "yes", "song_dn_spikes", "p1_spikes"]
NO_DOPAMINE_ITEMS = ("RES-DA-NO-INHIBITION",)    # copies no-dopamine flies: scored on the wiring alone (DEC-042)
ZHANG_6I = {"id": "CHK-ZHANG-6I", "phenotype": "Silencing P1 makes males sing less often to virgin females",
            "source": "vonphilipsborn2011 Fig. 2C (DEC-035, held out; re-cited by DEC-036)",
            "a": {"condition": "lesion:p1", "profile": "virgin_female"},
            "b": {"condition": "baseline", "profile": "virgin_female"},
            "direction": "less", "measure": "yes_rate", "sweep_points": [0, 1]}


def _sibling(name: str):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


score_ladder = _sibling("score_ladder")
score = score_ladder.score


def models(after_root: Path, names: dict = NAMES) -> list[dict]:
    ladder = RESULTS / "c2" / "ladder"
    label = "cVA-corrected (DEC-035)" + ("" if names == NAMES else
                                          ", files " + ", ".join(names[k] for k in ("calibration", "shuffled", "da",
                                                                                    "h2")))
    return [{"label": "frozen M2 (before C11b)", "root": ladder,
             "calibration": ["calibration_m2", "calibration_shuffled_m2"], "h2": "h2_lesions_m2_da"},
            {"label": "C11b (before the cVA correction)", "root": RESULTS / "c2" / "ladder_c11b",
             "calibration": ["calibration_m2", "calibration_shuffled_m2"], "h2": None},
            {"label": label, "root": after_root,
             "calibration": [names["calibration"], names["shuffled"]], "h2": names["h2"]}]


def runs(root: Path, names) -> dict:
    """Per file: whether it ran, and the commit its manifest records."""
    out = {}
    for name in names:
        manifest = root / name / "manifest.json"
        if not manifest.exists():
            out[name] = {"ran": False}
            continue
        m = json.loads(manifest.read_text(encoding="utf-8"))
        out[name] = {"ran": True, "head": m["git"]["head"], "clean": m["git"]["clean"], "model": m["model"],
                     "pre_tap_rates_hz": m.get("pre_tap_rates_hz")}
    return out


def calibration(rows: pd.DataFrame, rules: dict, target: float) -> dict:
    """score.score_model, but a calibration file that hasn't run (e.g. the shuffled twin) leaves its items not run."""
    settings = rules["settings"]
    model = rows["model"].iloc[0]
    threshold = score.c3a(rows, settings, target)
    scored = agreement.apply_threshold(rows, threshold["k"]) if threshold["triggered"] else rows
    items = [score_ladder._try(scored, item, settings, model) for item in rules["calibration"]]
    return {"model": model, "c3a": threshold, "items": items, "cells": score.cells(scored)}


def band_item(rows: pd.DataFrame, item: dict, model: str, settings: dict) -> dict:
    """A yes-rate item scored by the band rule: a point scores only where b's yes rate (taps already singing dropped)
    is inside cva_fit.saturation_band (cva_items.score_falls, one-sided Fisher at cva_fit.alpha); pass if every
    scored point passes, fail if any fails, cant_tell if none scores."""
    if item["direction"] != "less" or item["measure"] != "yes_rate":
        raise ValueError(f"{item['id']}: the band rule scores only 'less' on yes_rate")
    alpha, band = params.get("cva_fit.alpha"), params.get("cva_fit.saturation_band")
    points = {}
    for p in item["sweep_points"]:
        a = agreement.select(rows, {"model": model, **item["a"]}, p)["yes"]
        b = agreement.select(rows, {"model": model, **item["b"]}, p)["yes"]
        try:
            r = agreement.compare(a, b, "less", "yes_rate", settings)
        except agreement.Undecided as e:
            points[p] = {"outcome": "undecided", "reason": str(e)}
            continue
        except ValueError as e:
            points[p] = {"outcome": "not_run", "reason": str(e)}
            continue
        a, b = a.dropna(), b.dropna()
        r["outcome"] = cva_items.score_falls(int(b.sum()), b.size, int(a.sum()), a.size, alpha, band)
        points[p] = r
    outcomes = [r["outcome"] for r in points.values() if r["outcome"] in (cva_items.PASS, cva_items.FAIL)]
    overall = (cva_items.CANT_TELL if not outcomes else
               cva_items.PASS if all(o == cva_items.PASS for o in outcomes) else cva_items.FAIL)
    if all(r["outcome"] == "not_run" for r in points.values()):
        overall = "not_run"
    return {**item, "model": model, "alpha": alpha, "band": band, "points": points, "outcome": overall}


def zhang_6i(rows: pd.DataFrame, model: str, settings: dict) -> dict:
    return band_item(rows, ZHANG_6I, model, settings)


def discrimination_da(root: Path, settings: dict, k: int | None = None, experiment: str | None = None) -> dict:
    """The DEC-037 items (discrimination_da.yaml, pre-registered) on the dopamine-state run, if it ran under root;
    a threshold k fitted on the same model's no-dopamine calibration (C3a), if any, rescores it first. experiment
    names another run than the item file's (DEC-039's twin); None reads the item file's own."""
    score_ladder.check_preregistered()
    spec = yaml.safe_load((LADDER / f"{DISCRIMINATION}.yaml").read_text(encoding="utf-8"))
    experiment = experiment or spec["experiment"]
    rows = score_ladder.loader(root)([experiment])
    if rows is None:
        return {"status": "not run"}
    rows = agreement.apply_threshold(rows, k) if k is not None else rows
    model = rows["model"].iloc[0]
    return {"model": model, "k_from_calibration": k, "experiment": experiment,
            "items": [band_item(rows, item, model, settings) for item in spec["items"]], "cells": score.cells(rows)}


def ledger_digest(manifest: Path) -> str | None:
    """sha256 of the ledger values a run's manifest records (sorted JSON), so a later change to a ledger profile
    (e.g. mated_female) shows against an unchanged file name."""
    if not manifest.exists():
        return None
    ledger = json.loads(manifest.read_text(encoding="utf-8")).get("ledger")
    return hashlib.sha256(json.dumps(ledger, sort_keys=True).encode()).hexdigest()


def p1_lesion(h2: pd.DataFrame, rules: dict) -> dict:
    """RES-P1-LESION on the H2 file against its own baseline, at every sweep point, descriptive only (ISS-021: the
    file has no no_cue cell, so ANA-H2-01's gate can't be applied and the item is not scored as a pass or fail)."""
    item = next(i for i in rules["reserved"] if i["id"] == "RES-P1-LESION")
    model = h2["model"].iloc[0]
    out = score_ladder._try(h2, item, rules["settings"], model)
    out.pop("passes", None)
    out["descriptive"] = "ungated (ISS-021): no no_cue cell in this file, so ANA-H2-01's gate can't be applied"
    cutoff = params.get("lesions.phenotype_fraction")
    out["shiu_ratio_at_or_below_cutoff"] = {p: r["ratio"] is not None and r["ratio"] <= cutoff
                                            for p, r in out.get("points", {}).items()}
    out["phenotype_fraction"] = cutoff
    return out


def check_model(m: dict, rules: dict, target: float) -> dict:
    load = score_ladder.loader(m["root"])
    names = m["calibration"] + ([m["h2"]] if m["h2"] else [])
    root = m["root"].relative_to(ROOT) if m["root"].is_relative_to(ROOT) else m["root"]
    out = {"label": m["label"], "root": root.as_posix(), "runs": runs(m["root"], names)}
    cal = load(m["calibration"])
    if cal is None:
        return {**out, "status": "calibration not run"}
    out["calibration"] = calibration(cal, rules, target)
    if m["h2"]:
        h2 = load([m["h2"]])
        if h2 is None:
            out["h2"] = {"status": "not run"}
        else:
            k = out["calibration"]["c3a"]["k"]
            h2 = agreement.apply_threshold(h2, k) if k is not None else h2
            model = h2["model"].iloc[0]
            out["h2"] = {"model": model, "k_from_calibration": k, "zhang_6i": zhang_6i(h2, model, rules["settings"]),
                         "res_p1_lesion": p1_lesion(h2, rules), "cells": score.cells(h2)}
    return out


def held_out(after_root: Path, rules: dict, da: dict, wiring_calibration: dict | None, retests: dict,
             k: int | None = None) -> dict:
    """Section 6 (DEC-040): the split's test items on each named retest run, at its state's ceiling points."""
    settings = rules["settings"]
    male = next((i for i in da.get("items", []) if i["id"] == DA_CEILING), None)
    ceilings = {"retest": (DA_CEILING, [] if male is None else
                           [p for p, r in male["points"].items() if r["outcome"] == cva_items.PASS]),
                "retest_wiring": (settings["ceiling_item"], [] if wiring_calibration is None else
                                  agreement.ceiling_points(wiring_calibration["items"], settings))}
    out = {}
    for key, (ceiling_item, points) in ceilings.items():
        name = retests.get(key)
        if not name:
            continue
        entry = {"experiment": name, "reading": "scored" if key == "retest" else "descriptive",
                 "ceiling_item": ceiling_item, "ceiling_points": points, "runs": runs(after_root, [name])}
        rows = score_ladder.loader(after_root)([name])
        if rows is None:
            out[key] = {**entry, "status": "not run"}
            continue
        rows = agreement.apply_threshold(rows, k) if k is not None else rows
        model = rows["model"].iloc[0]
        out[key] = {**entry, "model": model, "k_from_calibration": k, "cells": score.cells(rows),
                    "tests": [score_ladder._try(rows, item, settings, model, points)
                              for item in rules["test"]["items"]]}
    return out


def _reserved_files(item_id: str, f: dict) -> list | None:
    """The files a reserved item reads in one state (section 7), or None if it isn't read there."""
    if item_id in score_ladder.H2_ITEMS:
        return [f["h2"]]
    if item_id.startswith("RES-OA-"):
        return [f["octopamine"], f["calibration"]]
    if item_id.startswith("RES-D-"):
        return [f["downstream"]]
    if item_id.startswith("RES-DA-"):
        return [f["dopamine"], f["calibration"]] if f["dopamine"] else None
    return None


def reserved_f1(after_root: Path, rules: dict, k: int | None = None, sets: dict = F1_RESERVED) -> dict:
    """Section 7 (DEC-042): split.yaml's reserved items and H1, per state, each by score_ladder's own rule."""
    settings, load, out = rules["settings"], score_ladder.loader(after_root), {}

    def rows_of(files):
        rows = load(files)
        return agreement.apply_threshold(rows, k) if rows is not None and k is not None else rows

    for state, f in sets.items():
        names = [f[key] for key in ("calibration", "h2", "octopamine", "downstream", "combos", "dopamine") if f[key]]
        items = []
        for item in rules["reserved"]:
            files = _reserved_files(item["id"], f)
            if files is None:
                continue
            rows = rows_of(files)
            model = None if rows is None else rows["model"].iloc[0]
            reading = f["reading"] if item["id"] not in NO_DOPAMINE_ITEMS else (
                "scored" if f["reading"] == "descriptive" else "descriptive")
            if item["id"] in score_ladder.H2_ITEMS and rows is not None:
                gate = score_ladder._gate(rows, item, settings, model)
                scored = score_ladder._try(rows, item, settings, model, gate)
                scored["gated_points"] = gate
                if item["direction"] == "less" and scored.get("points"):
                    cutoff = params.get("lesions.phenotype_fraction")
                    scored["shiu_phenotype"] = {p: r["ratio"] is not None and r["ratio"] <= cutoff
                                                for p, r in scored["points"].items()}
            else:
                scored = score_ladder._try(rows, item, settings, model)
            items.append({**scored, "files": files, "reading": reading})
        combos = rows_of([f["combos"]])
        h1 = ({"status": "not run"} if combos is None else
              score_ladder.h1(combos, combos["model"].iloc[0], sorted(combos["sweep_point"].unique())))
        out[state] = {"reading": f["reading"], "runs": runs(after_root, names), "items": items,
                      "h1": {**h1, "file": f["combos"]}}
    return out


def p1a_items(rules: dict) -> list[dict]:
    """The split's P1 activation items with p1a_activation in place of p1_activation; every other field kept."""
    def swap(side):
        return {**side, "profile": "p1a_activation"} if side.get("profile") == "p1_activation" else side
    return [{**i, "a": swap(i["a"]), "b": swap(i["b"])} for i in rules["calibration"] if i["id"] in P1A_ITEMS]


def _leak(p1a: pd.DataFrame | None, cal: pd.DataFrame | None) -> dict | str:
    """no_cue rows of the P1a file against the calibration's, tap by tap."""
    if p1a is None or cal is None:
        return "not run"
    a, b = (t[t["profile"] == "no_cue"][LEAK_COLUMNS].sort_values(["sweep_point", "seed"]).reset_index(drop=True)
            for t in (p1a, cal))
    if len(a) != len(b) or not (a[["sweep_point", "seed"]] == b[["sweep_point", "seed"]]).all().all():
        return {"compared": len(a), "differ": max(len(a), len(b)), "note": "different no_cue taps"}
    same = ((a == b) | (a.isna() & b.isna())).all(axis=1)
    return {"compared": len(a), "differ": int((~same).sum())}


def p1a_f1(after_root: Path, rules: dict, k: int | None = None, sets: dict = P1A_SETS) -> dict:
    """Section 8 (DEC-043): the P1 activation items on p1a_activation, per state, with the leak check."""
    settings, load, out = rules["settings"], score_ladder.loader(after_root), {}
    items = p1a_items(rules)
    originals = [i for i in rules["calibration"] if i["id"] in P1A_ITEMS]
    for state, f in sets.items():
        rows, cal = load([f["p1a"]]), load([f["calibration"]])
        rows, cal = ((agreement.apply_threshold(t, k) if t is not None and k is not None else t) for t in (rows, cal))
        model = None if rows is None else rows["model"].iloc[0]
        cal_model = None if cal is None else cal["model"].iloc[0]
        out[state] = {"reading": f["reading"], "runs": runs(after_root, [f["p1a"], f["calibration"]]),
                      "items": [{**score_ladder._try(rows, i, settings, model), "reading": f["reading"]} for i in items],
                      "before": [score_ladder._try(cal, i, settings, cal_model) for i in originals],
                      "leak": _leak(rows, cal), "cells": [] if rows is None else score.cells(rows)}
    return out


def neural_item(rows: pd.DataFrame | None, item: dict, settings: dict, model: str | None) -> dict:
    """One DEC-045 item: every sweep point compared; a directional item passes on SCORED_POINTS only, a descriptive
    one has no pass (difference and CI reported)."""
    out = {**score_ladder._try(rows, item, settings, model), "kind": item["kind"], "phenotype": item["phenotype"],
           "source": item["source"]}
    points = out.get("points", {})
    if item["kind"] == "descriptive":
        out["passes"] = None
    else:
        scored = [p for p in SCORED_POINTS if p in points]
        out["scored_points"] = scored
        out["passes"] = bool(scored) and all(points[p]["passes"] for p in scored)
    return out


def _leak_cells(rows: pd.DataFrame | None, cal: pd.DataFrame | None, profiles) -> dict | str:
    """Baseline rows of a check file against its calibration twin's, tap by tap, on the named profiles."""
    if rows is None or cal is None:
        return "not run"
    keys = ["profile", "sweep_point", "seed"]
    a, b = (t[(t["condition"].astype(str) == "baseline") & t["profile"].isin(profiles)][["profile"] + LEAK_COLUMNS]
            .sort_values(keys).reset_index(drop=True) for t in (rows, cal))
    if len(a) != len(b) or not (a[keys] == b[keys]).all().all():
        return {"compared": len(a), "differ": max(len(a), len(b)), "note": "different baseline taps"}
    same = ((a == b) | (a.isna() & b.isna())).all(axis=1)
    return {"compared": len(a), "differ": int((~same).sum())}


def antenna_f1(after_root: Path, rules: dict, k: int | None = None, sets: dict = ANTENNA_SETS) -> dict:
    """Section 9 (DEC-045): Clowney et al. 2015 Fig. 5D-F on each state's antenna file, with the leak check, and the
    neural-level items on the state's calibration and cue-combination files."""
    settings, load, out = rules["settings"], score_ladder.loader(after_root), {}
    for state, f in sets.items():
        rows, cal, n2 = load([f["antenna"]]), load([f["calibration"]]), load([f["calibration"], f["combos"]])
        rows, cal, n2 = ((agreement.apply_threshold(t, k) if t is not None and k is not None else t)
                         for t in (rows, cal, n2))
        model = None if rows is None else rows["model"].iloc[0]
        n2_model = None if n2 is None else n2["model"].iloc[0]
        out[state] = {"reading": f["reading"], "runs": runs(after_root, [f["antenna"], f["calibration"], f["combos"]]),
                      "items": [neural_item(rows, i, settings, model) for i in ANTENNA_ITEMS],
                      "n2": [neural_item(n2, i, settings, n2_model) for i in N2_ITEMS],
                      "leak": _leak_cells(rows, cal, ANTENNA_LEAK_PROFILES),
                      "cells": [] if rows is None else score.cells(rows)}
    return out


def compute(after_root: Path, names: dict = NAMES, retests: dict = RETESTS, reserved: dict | None = None,
            p1a: dict | None = None, antenna: dict | None = None) -> dict:
    runner.check_frozen(LADDER / "split.yaml", score_ladder.FROZEN)
    score_ladder.check_preregistered()
    rules = split.load(LADDER / "split.yaml")
    target = params.get("readout.fallback_target_yes")
    checked = [check_model(m, rules, target) for m in models(after_root, names)]
    cva = checked[-1].get("calibration")
    k = cva["c3a"]["k"] if cva and cva["c3a"]["triggered"] else None
    da = discrimination_da(after_root, rules["settings"], k, names["da"])
    da["runs"] = runs(after_root, [names["da"]])
    da["ledger_digest"] = ledger_digest(after_root / names["da"] / "manifest.json")
    tests = held_out(after_root, rules, da, cva, retests, k)
    f1 = reserved_f1(after_root, rules, k, reserved) if reserved else {}
    p1a_out = p1a_f1(after_root, rules, k, p1a) if p1a else {}
    antenna_out = antenna_f1(after_root, rules, k, antenna) if antenna else {}
    return {"status": "post-test-set (DEC-032)", "settings": rules["settings"], "checks": list(CHECKS),
            "models": checked, "discrimination_da": da, "held_out": tests, "reserved_f1": f1, "p1a": p1a_out,
            "antenna": antenna_out,
            "git": {"head": score._git("rev-parse", "HEAD"), "clean": score._git("status", "--porcelain") == ""}}


def _f(x, digits=3) -> str:
    return "-" if x is None else f"{x:.{digits}f}"


def _cells(cells: list[dict]) -> list[str]:
    lines = ["| Condition | Profile | Point | Taps | Decided | Already singing | Yes rate | Song DN spikes | P1 spikes |",
             "|---|---|---|---|---|---|---|---|---|"]
    return lines + [f"| {c['condition']} | {c['profile']} | {c['sweep_point']} | {c['n']} | {c['decided_n']} | "
                    f"{_f(c.get('already_singing'))} | {_f(c['yes_rate'])} | {c['song_dn_spikes']:.1f} | "
                    f"{c['p1_spikes']:.1f} |" for c in cells]


def _item_rows(item: dict) -> list[str]:
    label = item["id"] + (" (descriptive since DEC-037)" if item["id"] in DESCRIPTIVE else "")
    if not item.get("points"):
        why = item.get("not_run") or item.get("undecided") or "no sweep point scored"
        return [f"| {label} | - | - | - | - | - | not scored ({why}) |"]
    return [f"| {label} | {p} | {_f(r['a'])} | {_f(r['b'])} | {_f(r['ratio'], 2)} | {r['p']:.2g} | "
            f"{'yes' if r['passes'] else 'no'} |" for p, r in item["points"].items()]


def _band_rows(item: dict, a: str, b: str) -> list[str]:
    lines = [f"| Point | {a} | {b} | n (a, b) | p | Outcome |", "|---|---|---|---|---|---|"]
    for p, r in item["points"].items():
        lines.append(f"| {p} | {_f(r.get('a'))} | {_f(r.get('b'))} | {r.get('n_a', '-')}, {r.get('n_b', '-')} | "
                     + (f"{r['p']:.2g}" if "p" in r else "-") + f" | {r['outcome']} |")
    return lines


def _discrimination(da: dict) -> list[str]:
    lines = ["## Discrimination in the dopamine state (DEC-037)", "",
             "Post-test-set (DEC-032) and post hoc (DEC-037): the male item's pass in this state was seen first, in "
             "the H2 file's cells. CAL-MALE, CAL-MATED and CAL-OR67D-FEMALE copy wild-type flies, so they are scored "
             "here as the -DA items (experiments/ladder/discrimination_da.yaml, pre-registered); the tables above "
             "report them descriptively for the wiring alone. A point scores only where the virgin female's yes rate "
             "is in the band; one-sided Fisher; taps already singing are dropped from both cells.", ""]
    for name, r in da["runs"].items():
        lines.append(f"- `{name}`: " + ("not run" if not r["ran"] else
                     f"commit `{r['head'][:7]}`{'' if r['clean'] else ' (uncommitted changes)'}, model `{r['model']}`"
                     + (f", pre-tap {r['pre_tap_rates_hz']} Hz" if r["pre_tap_rates_hz"] else "")
                     + (f", ledger digest `{da['ledger_digest'][:12]}`" if da.get("ledger_digest") else "")))
    lines.append("")
    if "items" not in da:
        return lines + [f"Dopamine-state run: {da['status']}.", ""]
    if da["k_from_calibration"] is not None:
        lines += [f"Rescored with the calibration's C3a threshold k = {da['k_from_calibration']}.", ""]
    for item in da["items"]:
        lines += [f"### {item['id']} ({item['source']}): {item['outcome']}", "",
                  f"{item['a']['profile']} against {item['b']['profile']}, model `{item['model']}`; band "
                  f"{item['band']}, alpha {item['alpha']}.", ""]
        lines += _band_rows(item, f"{item['a']['profile']} yes", f"{item['b']['profile']} yes") + [""]
    return lines + ["Dopamine-state cells:", ""] + _cells(da["cells"]) + [""]


def _held_out(tests: dict) -> list[str]:
    if not tests:
        return []
    lines = ["## Held-out lesion items on the corrected model (DEC-040)", "",
             "Post-test-set (DEC-032): these items were first scored on frozen M2 (h0_test_m2, h2_lesions_m2_da). The "
             "flies they copy are Or67d and Gr32a mutants with wild-type dopamine, so they are scored in the fitted "
             "dopamine state at the points where CAL-MALE-DA passes; the wiring alone is reported descriptively at "
             "the points where CAL-MALE passes. The split's test rule: one-sided Fisher, no band.", ""]
    for key in ("retest", "retest_wiring"):
        if key not in tests:
            continue
        t = tests[key]
        lines += [f"### `{t['experiment']}` ({t['reading']}; ceiling {t['ceiling_item']} at points "
                  f"{t['ceiling_points'] or 'none'})", ""]
        for name, r in t["runs"].items():
            lines.append(f"- `{name}`: " + ("not run" if not r["ran"] else
                         f"commit `{r['head'][:7]}`{'' if r['clean'] else ' (uncommitted changes)'}, "
                         f"model `{r['model']}`"))
        lines.append("")
        if "tests" not in t:
            lines += [f"Retest run: {t['status']}.", ""]
            continue
        lines += ["| Item | Point | a | b | Ratio | p | Passes |", "|---|---|---|---|---|---|---|"]
        for item in t["tests"]:
            lines += _item_rows(item)
        lines += ["", "Cells:", ""] + _cells(t["cells"]) + [""]
    return lines


def _reserved(f1: dict) -> list[str]:
    if not f1:
        return []
    lines = ["## Reserved items and H1 on the F1 model (DEC-042)", "",
             "Post-test-set (DEC-032). Each item by its own split.yaml rule as score_ladder applies it, in each state's "
             "own files; scored in the fitted dopamine state and descriptive on the wiring alone (DEC-037's genotype "
             "rule), except RES-DA-NO-INHIBITION, which copies no-dopamine flies and is scored on the wiring alone. "
             "H2 items are gated by ANA-H2-01 on the H2 file's own no_cue cell (ISS-021).", ""]
    for state, s in f1.items():
        lines += [f"### {state} (items {s['reading']})", ""]
        for name, r in s["runs"].items():
            lines.append(f"- `{name}`: " + ("not run" if not r["ran"] else
                         f"commit `{r['head'][:7]}`{'' if r['clean'] else ' (uncommitted changes)'}, model `{r['model']}`"))
        lines += ["", "| Item | Point | a | b | Ratio | p | Passes |", "|---|---|---|---|---|---|---|"]
        for item in s["items"]:
            rows = _item_rows(item)
            tag = f" ({item['reading']}" + (f"; gated points {item['gated_points']}" if "gated_points" in item else "") + ")"
            lines += [r.replace(f"| {item['id']} |", f"| {item['id']}{tag} |", 1) for r in rows]
        h1 = s["h1"]
        lines += ["", f"H1 (`{h1['file']}`, {s['reading']}): " + (h1["status"] if "status" in h1 else
                  f"fitted on {len(h1['train'])} one- and two-cue combinations, scored on {len(h1['test'])}."), ""]
        if "points" in h1:
            lines += ["| Point | Additive held-out log-lik | Veto held-out log-lik | Better |", "|---|---|---|---|"]
            for p, r in h1["points"].items():
                lines.append(f"| {p} | - | - | not scored ({r['reason']}) |" if not r["scored"] else
                             f"| {p} | {_f(r['additive']['held_out_loglik'], 2)} | "
                             f"{_f(r['veto']['held_out_loglik'], 2)} | {r['better']} |")
            lines.append("")
    return lines


def _p1a(p1a: dict) -> list[str]:
    if not p1a:
        return []
    lines = ["## P1a activation (DEC-043)", "",
             "Post-test-set (DEC-032). CAL-P1-GRADED and CAL-P1-THRESHOLD by their own split.yaml rules, with "
             "p1a_activation (pC1_4a, 4b, 12b; Hoopfer et al. 2015's P1a split, Rubin et al. 2026) in place of "
             "p1_activation (all 148 pC1 cells); scored in the fitted dopamine state, descriptive on the wiring alone "
             "(DEC-037's genotype rule). Before = all pC1 on the state's calibration file.", ""]
    for state, s in p1a.items():
        lines += [f"### {state} (items {s['reading']})", ""]
        for name, r in s["runs"].items():
            lines.append(f"- `{name}`: " + ("not run" if not r["ran"] else
                         f"commit `{r['head'][:7]}`{'' if r['clean'] else ' (uncommitted changes)'}, model `{r['model']}`"))
        leak = s["leak"]
        if isinstance(leak, str):
            said = leak
        elif leak["differ"] == 0:
            said = f"no leak ({leak['compared']} taps equal)"
        else:
            said = (f"LEAK: {leak['differ']} of {leak['compared']} taps differ"
                    + (f"; {leak['note']}" if "note" in leak else "") + " (DEC-043: stop and report)")
        lines += ["", "Leak check (no_cue against the calibration, tap by tap): " + said, "",
                  "| Item | Point | a | b | Ratio | p | Passes |", "|---|---|---|---|---|---|---|"]
        for item in s["items"]:
            lines += [r.replace(f"| {item['id']} |", f"| {item['id']} ({item['reading']}) |", 1) for r in _item_rows(item)]
        for item in s["before"]:
            lines += [r.replace(f"| {item['id']} |", f"| {item['id']} (before: all pC1) |", 1) for r in _item_rows(item)]
        lines += ["", "P1a cells:", ""] + _cells(s["cells"]) + [""]
    return lines


def _neural_rows(item: dict, reading: str) -> list[str]:
    if not item.get("points"):
        why = item.get("not_run") or item.get("undecided") or "no sweep point compared"
        return [f"| {item['id']} | {item['kind']} | - | - | - | - | - | - | not scored ({why}) |"]
    rows = []
    for p, r in item["points"].items():
        if item["kind"] == "descriptive":
            verdict = "reported (no pass)"
        elif p in item["scored_points"]:
            verdict = ("yes" if r["passes"] else "no") + ("" if reading == "scored" else " (descriptive)")
        else:
            verdict = "reported (point not scored)"
        rows.append(f"| {item['id']} | {item['kind']} | {p} | {_f(r['a'], 1)} | {_f(r['b'], 1)} | "
                    f"{_f(r['difference'], 1)} [{_f(r['ci'][0], 1)}, {_f(r['ci'][1], 1)}] | {item['direction']} | "
                    f"{r['p']:.2g} | {verdict} |")
    return rows


def _antenna(antenna: dict) -> list[str]:
    if not antenna:
        return []
    lines = ["## Antenna removal and neural-level checks (DEC-045)", "",
             "Post hoc (DEC-032), labelled checks, not validation; P1 spikes per tap (Mann-Whitney, one-sided, "
             "alpha as split.yaml). Directional items are scored at sweep point "
             f"{', '.join(map(str, SCORED_POINTS))} (where CAL-MALE-DA passes, DEC-040's rule); point 0 is "
             "reported. Descriptive items copy a 'no change' result, which a one-sided test can't score: the "
             "difference a - b and its 95% bootstrap CI are reported, no pass. Scored in the fitted dopamine state, "
             "descriptive on the wiring alone (DEC-037's genotype rule). The calibration P1 values were seen during "
             "the fix day (2026-11-24) before these items were written.", ""]
    head = ["| Item | Kind | Point | a | b | a - b [95% CI] | Direction | p | Passes |",
            "|---|---|---|---|---|---|---|---|---|"]
    for state, s in antenna.items():
        lines += [f"### {state} (items {s['reading']})", ""]
        for name, r in s["runs"].items():
            lines.append(f"- `{name}`: " + ("not run" if not r["ran"] else
                         f"commit `{r['head'][:7]}`{'' if r['clean'] else ' (uncommitted changes)'}, model `{r['model']}`"))
        leak = s["leak"]
        if isinstance(leak, str):
            said = leak
        elif leak["differ"] == 0:
            said = f"no leak ({leak['compared']} taps equal)"
        else:
            said = (f"LEAK: {leak['differ']} of {leak['compared']} taps differ"
                    + (f"; {leak['note']}" if "note" in leak else "") + " (DEC-045: stop and report)")
        lines += ["", "Leak check (baseline no_cue, virgin and mated rows against the calibration, tap by tap): "
                  + said, "", "Clowney et al. 2015 Fig. 5D-F (lesion:antenna against baseline):", ""] + head
        for item in s["items"]:
            lines += _neural_rows(item, s["reading"])
        lines += ["", "Neural-level items on the calibration and cue-combination files:", ""] + head
        for item in s["n2"]:
            lines += _neural_rows(item, s["reading"])
        lines += ["", "Antenna cells:", ""] + _cells(s["cells"]) + [""]
    return lines


def report(result: dict) -> str:
    s = result["settings"]
    lines = ["# Checks on the cVA-corrected model", "",
             f"**Post-test-set (DEC-032).** Script `scripts/c2/cva_checks.py`; plan 2026-11-18 Task 10, DEC-035. "
             f"Calibration items as `scripts/c2/score.py` scores them (one-sided, alpha {s['alpha']}; an item passes "
             f"only at every listed sweep point). Sweep point 0/1 = the low/high end of each cue's sweep. The checks "
             f"named in the plan: {', '.join(result['checks'])}; Zhang 6I and RES-P1-LESION are the held-out H2 "
             f"checks. Every seed is counted; taps made while already singing carry no yes/no (C3b) and are listed.",
             ""]
    for m in result["models"]:
        lines += [f"## {m['label']}", "", f"Runs read from `{m['root']}`:", ""]
        for name, r in m["runs"].items():
            lines.append(f"- `{name}`: " + ("not run" if not r["ran"] else
                         f"commit `{r['head'][:7]}`{'' if r['clean'] else ' (uncommitted changes)'}, model "
                         f"`{r['model']}`" + (f", pre-tap {r['pre_tap_rates_hz']} Hz" if r["pre_tap_rates_hz"] else "")))
        lines.append("")
        if "calibration" not in m:
            lines += [m["status"] + ".", ""]
            continue
        c = m["calibration"]
        t = c["c3a"]
        lines += [f"C3a: {'k = ' + str(t['k']) + ' song spikes' if t['triggered'] else 'not triggered'} "
                  f"(baseline virgin female {t['virgin_female']}, male {t['male']}).", "",
                  "| Item | Point | a | b | Ratio | p | Passes |", "|---|---|---|---|---|---|---|"]
        for item in sorted(c["items"], key=lambda i: i["id"] not in CHECKS):
            lines += _item_rows(item)
        lines += ["", "Calibration cells (shuffles pooled):", ""] + _cells(c["cells"]) + [""]
        h2 = m.get("h2")
        if h2 is None:
            continue
        if "zhang_6i" not in h2:
            lines += [f"H2 file: {h2['status']}.", ""]
            continue
        z = h2["zhang_6i"]
        lines += [f"### {z['id']} ({z['source']}): {z['outcome']}", "",
                  f"lesion:p1 against baseline, virgin female, model `{z['model']}`; a point scores only where the "
                  f"baseline yes rate is in {z['band']}; one-sided Fisher at {z['alpha']}. Re-cited by DEC-036 "
                  f"(ISS-022): Fig. 2C silences seven brain fru classes including P1 (wider than lesion:p1) and is "
                  f"also RES-P1-LESION's source, so the two items are one piece of evidence.", ""]
        lines += _band_rows(z, "lesion:p1 yes", "baseline yes")
        q = h2["res_p1_lesion"]
        lines += ["", f"### RES-P1-LESION ({q.get('source', 'split.yaml')}): descriptive, not scored", "",
                  f"{q['descriptive'][0].upper()}{q['descriptive'][1:]}. Song DN spikes, lesion:p1 (a) against "
                  f"baseline (b), virgin female, one-sided Mann-Whitney; the p column is shown, not a pass.", "",
                  "| Item | Point | a | b | Ratio | p | p < alpha |", "|---|---|---|---|---|---|---|"] + _item_rows(q)
        if q["shiu_ratio_at_or_below_cutoff"]:
            lines += ["", f"Ratio at or below Shiu et al. 2024's cutoff ({q['phenotype_fraction']}): "
                      + ", ".join(f"point {p}: {'yes' if v else 'no'}"
                                  for p, v in q["shiu_ratio_at_or_below_cutoff"].items()) + "."]
        lines += ["", "H2 cells:", ""] + _cells(h2["cells"]) + [""]
    lines += _discrimination(result["discrimination_da"])
    lines += _held_out(result.get("held_out", {}))
    lines += _reserved(result.get("reserved_f1", {}))
    lines += _p1a(result.get("p1a", {}))
    lines += _antenna(result.get("antenna", {}))
    g = result["git"]
    lines += [f"Scored at commit `{g['head'][:7]}`" + ("" if g["clean"] else " with uncommitted changes") + "."]
    return "\n".join(lines) + "\n"


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--after-root", type=Path, default=RESULTS / "c2" / "ladder_cva",
                   help="folder holding the cVA-corrected runs (default results/c2/ladder_cva)")
    p.add_argument("--out", type=Path, default=OUT,
                   help="folder for checks.json and checks.md (default results/c2/cva)")
    for key, name in NAMES.items():
        p.add_argument(f"--{key}", default=name, help=f"run folder name in the after root (default {name})")
    for key in RETESTS:
        p.add_argument(f"--{key.replace('_', '-')}", dest=key, default=None,
                       help="DEC-040 retest run folder in the after root (default none: section 6 omitted)")
    p.add_argument("--reserved", action="store_true",
                   help="add section 7: reserved items and H1 on the F1 runs (DEC-042) in the after root")
    p.add_argument("--p1a", action="store_true",
                   help="add section 8: the P1 activation items on p1a_activation (DEC-043) in the after root")
    p.add_argument("--antenna", action="store_true",
                   help="add section 9: antenna removal and the neural-level checks (DEC-045) in the after root")
    return p


def main(argv: list[str] | None = None) -> None:
    args = parser().parse_args(argv)
    result = compute(args.after_root.resolve(), {key: getattr(args, key) for key in NAMES},
                     {key: getattr(args, key) for key in RETESTS}, F1_RESERVED if args.reserved else None,
                     P1A_SETS if args.p1a else None, ANTENNA_SETS if args.antenna else None)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "checks.json").write_text(json.dumps(result, indent=1, default=str), encoding="utf-8")
    text = report(result)
    (args.out / "checks.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
