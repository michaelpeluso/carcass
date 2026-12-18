"""Read the M2 state results against the frozen outcome tables (experiments/ladder/outcomes.md H4, H5 and the
synthesis; ANA-STATE-01; scaffold C16; DEC-031). Numbers come from analysis.decision; small pure "readers" map each
result to its outcomes.md row, so no reading is made by hand after the fact.

What is computed (M2 only, each sweep point separately, every seed; C3a's k rescored in if it was fitted):
- Dopamine (dopamine_m2 against calibration_m2) and octopamine loss (octopamine_m2 against calibration_m2):
  sensitivity d' and criterion c with virgin_female as signal and male as noise (decision.sdt_change). Octopamine also
  reads RES-OA-MALE's per-point result (yes to male rises).
- Ethanol-like state (ethanol_m2 against h1_combos_m2), each GABA gain other than 1: decision.state_effect over the
  15 combinations, and d' / c from the combinations that equal the natural profiles (combo:f_cells_fore is the virgin
  female, combo:m_cells_fore+gr32a_grn+or67d_orn the male; their cues are profiles.virgin_female and profiles.male).
- H4 (h4_sweep_m2): yes rate per gain; DEC-016's 44.2% fit (dopamine.fit_target_yes) is made only if the target lies
  between the yes rates of two neighbouring gains (linear interpolation between them), else the ends alone are used;
  RES-DA-NO-INHIBITION (dopamine_m2 against calibration_m2) read against the H4 rows, its ratio beside Zhang's
  (dopamine.knockdown_yes / readout.fallback_target_yes). The rung rows read score_m0..m2.json's calibration items.
- Synthesis: each state's (c, d', reweighting) per point.

Reader rules (DEC-031; written after the state runs, when cell counts had been seen but no d', c or weight change had
been computed; every number is a frozen split setting or a ledger value):
- Saturation (outcomes.md "Saturated cells", read literally): a reading is "can't tell" if any cell it uses has 0 or
  all of its decided taps saying yes: the four SDT cells, or all 30 combination cells of an ethanol reading. The
  fitted numbers are still reported.
- Ignition: a gain ignites at a point if, in every combination, the share of taps already singing before the tap is
  at least saturation_yes_rate. Floor (ignition with the signs reversed): every combination's yes rate is at most
  1 - saturation_yes_rate. Both are read before saturation.
- Ethanol rows (alpha from the split; signs reversed for gains above 1): a cue group's shrink is -sign(base weight)
  x its weight change (positive = toward 0). Disinhibition: interaction p >= alpha and the intercept interval excludes
  0 in the predicted direction (up below gain 1). Myopia: interaction p < alpha and the mean shrink of the groups
  inhibitory in flies (outcomes.md: M cells, Gr32a, Or67d) exceeds F's. Other: interaction p < alpha and F's weight
  changes most. Anything else: none of the rows.
- Dopamine rows: "c falls, d' unchanged"; "d' falls"; "neither changes" (no verdict "changed"); else none.
- Octopamine rows: pass if yes to male rises (RES-OA-MALE at the point) and d' falls; the second row if yes to male
  does not rise; else none.
- Synthesis: a state is readable at a point if any of its terms can be read, and moving if it moves one. Only moving
  states are compared (outcomes.md: "if they move different terms ... if they all move the same term"): "separable"
  if two moving states differ on whether they move a term both measured, else "one lever"; with one moving state,
  "can't tell: only <state> moves a term"; "no state moves any term" if two or more are readable and none moves;
  otherwise "can't tell". (Corrected after the first run, which compared a state that moved nothing; DEC-031.)

Run sets (DEC-042): --set m2 (default) reads frozen M2 as above. --set f1_da and --set f1_wiring read the F1 model's
runs (results/c2/ladder_f1/, DEC-041) in the fitted dopamine state and on the wiring alone: the same readers on that
state's files, against that state's calibration (calibration_m2_cva_da_fa / calibration_m2_cva_fa). C3a's k comes
from the wiring-alone calibration and its shuffled twin, as on M2. The g = 0 file (dopamine_m2_cva_fa) serves both
sets (g = 0 replaces either gain), so in f1_da it is read against the fitted state; RES-DA-NO-INHIBITION and the
other reserved items are scored by scripts/c2/cva_checks.py section 7, and H4 is not rerun (F1 leaves the virgin
unchanged; results/c2/cva/h4_fit_h4_sweep_m2.md). The rung rows are read only for m2.

    .venv/Scripts/python scripts/c2/decision_m2.py [--set m2|f1_da|f1_wiring]
"""
import argparse
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from flytrap.analysis import agreement, decision  # noqa: E402
from flytrap.core import params, runner, split  # noqa: E402
from flytrap.core.config import RESULTS  # noqa: E402


def _script(name):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


sl = _script("score_ladder")
OUT = sl.OUT
SIGNAL, NOISE = "virgin_female", "male"           # DEC-028
INHIBITORY = ("m_cells_fore", "gr32a_grn", "or67d_orn")   # outcomes.md H5 ethanol: inhibitory in flies
EXCITATORY = "f_cells_fore"
POINTS = (0, 1)
RUNGS = ("m0", "m0a", "m1", "m2")
F1 = RESULTS / "c2" / "ladder_f1"
_F1_C3A = ["calibration_m2_cva_fa", "calibration_shuffled_m2_cva_fa"]
SETS = {   # run set -> its files (DEC-042); "base" is the state's calibration, "c3a" the files C3a's k is fitted on
    "m2": {"title": "M2", "root": OUT, "out": OUT / "decision_m2", "rungs": True,
           "c3a": ["calibration_m2", "calibration_shuffled_m2"], "base": "calibration_m2",
           "dopamine": "dopamine_m2", "octopamine": "octopamine_m2", "combos": "h1_combos_m2",
           "ethanol": "ethanol_m2", "h4": "h4_sweep_m2"},
    "f1_da": {"title": "the F1 model, fitted dopamine state (DEC-042)", "root": F1,
              "out": RESULTS / "c2" / "decision_f1" / "decision_f1_da", "rungs": False, "c3a": _F1_C3A,
              "base": "calibration_m2_cva_da_fa", "dopamine": "dopamine_m2_cva_fa",
              "octopamine": "octopamine_m2_cva_da_fa", "combos": "h1_combos_m2_cva_da_fa",
              "ethanol": "ethanol_m2_cva_da_fa", "h4": None},
    "f1_wiring": {"title": "the F1 model, wiring alone (DEC-042; descriptive)", "root": F1,
                  "out": RESULTS / "c2" / "decision_f1" / "decision_f1_wiring", "rungs": False, "c3a": _F1_C3A,
                  "base": "calibration_m2_cva_fa", "dopamine": "dopamine_m2_cva_fa",
                  "octopamine": "octopamine_m2_cva_fa", "combos": "h1_combos_m2_cva_fa",
                  "ethanol": "ethanol_m2_cva_fa", "h4": None},
}

# Rows of outcomes.md, quoted: key -> (result, reading for each account in the table's column order).
DOPAMINE_ROWS = {
    "c_falls": ("c falls, d' unchanged", "Supported: Zhang's motivational effect (pHCl)", "Against"),
    "d_falls": ("d' falls (males courted more)", "Mixed",
                "Supported, but against the fly: Zhang found no male-directed courtship"),
    "neither": ("Neither changes", "Can't tell, or deny if cells saturate", "Same"),
}
DOPAMINE_COLUMNS = ("Willingness (criterion)", "Discrimination (sensitivity)")
OCTOPAMINE_ROWS = {
    "pass": ("Yes to male rises, d' falls", "Supported (pass)"),
    "wiring": ("No change, or yes to male falls", "Expected from the wiring (supplement: octopamine is a modulator the "
               "model gives fast synapses, C12)"),
}
OCTOPAMINE_COLUMNS = ("Certel/Andrews (loss of discrimination: males courted)",)
ETHANOL_ROWS = {
    "disinhibition": ("Intercept rises, no state x cue interaction", "Supported", "Against"),
    "myopia": ("The inhibitory groups' weights move toward 0 more than F's (interaction significant)", "Against",
               "Supported (as a cue-weight pattern; Mocaiber et al. 2011)"),
    "other": ("Interaction significant, but F's weight changes most", "Against",
              "Against: a different reweighting, reported as found"),
    "ignition": ("The network ignites (yes to everything)", "Can't tell: the result is ignition (DEC-025)", "Same"),
    "floor": ("The network ignites, signs reversed (no to everything)", "Can't tell: the result is a floor", "Same"),
}
ETHANOL_COLUMNS = ("Disinhibition (one shift for every profile)", "Alcohol myopia (inhibitory cues lose weight)")
H4_ROWS = {
    "m0_passes": ("M0 passes the calibration items", "Supported", "Not needed for these items"),
    "first_later": ("Items first pass on M1 or M2", "Against: supplement (electrical synapses and receptor signs the "
                    "connectome can't record)", "Supported, naming the rung"),
    "no_rung": ("No rung passes", "Against", "Against both; the report names the items that fail on every rung"),
    "passes": ("g = 0 vs g = 1 passes with a ratio near Zhang's", "n/a",
               "The dopamine gain reproduces the fly's motivational effect"),
    "deny": ("g = 0 vs g = 1 fails", "n/a", "Deny: P1 stays silent (the gain has nothing to act on)"),
    "against": ("g = 0 vs g = 1 fails", "n/a", "Against C4's account (P1 fires, the gain acts, the item fails)"),
}
H4_COLUMNS = ("The wiring is enough", "A documented mechanism is needed")
SPECIAL = {
    "saturated": "Can't tell: a cell is saturated (outcomes.md, 'Saturated cells')",
    "not_fitted": "Can't tell: a combination has no decided tap, so the cue fit can't be made",
    "none": "None of the rows: reported as found",
}


def _row(table: dict, key: str, **extra) -> dict:
    if key in table:
        result, *accounts = table[key]
        return {"row": key, "result": result, "accounts": accounts, **extra}
    return {"row": key, "result": SPECIAL[key], "accounts": [], "reading": SPECIAL[key], **extra}


def is_saturated(cells) -> bool:
    """Any cell (yes, decided n) at 0 or at all of its taps."""
    return any(y == 0 or y == n for y, n in cells)


def _moved(entry: dict, sign: int) -> bool:
    return entry["verdict"] == "changed" and np.sign(entry["change"]) == sign


# --- readers -------------------------------------------------------------------------------------------------------
def read_dopamine(change: dict, saturated: bool) -> dict:
    if saturated:
        return _row(DOPAMINE_ROWS, "saturated")
    if _moved(change["c"], -1) and change["d"]["verdict"] == "unchanged":
        return _row(DOPAMINE_ROWS, "c_falls")
    if _moved(change["d"], -1):
        return _row(DOPAMINE_ROWS, "d_falls")
    if change["c"]["verdict"] != "changed" and change["d"]["verdict"] != "changed":
        return _row(DOPAMINE_ROWS, "neither")
    return _row(DOPAMINE_ROWS, "none")


def read_octopamine(change: dict, saturated: bool, male_rises: bool) -> dict:
    if saturated:
        return _row(OCTOPAMINE_ROWS, "saturated")
    if male_rises and _moved(change["d"], -1):
        return _row(OCTOPAMINE_ROWS, "pass")
    if not male_rises:
        return _row(OCTOPAMINE_ROWS, "wiring")
    return _row(OCTOPAMINE_ROWS, "none")


def read_ethanol(gain: float, effect: dict | None, base_weights: pd.Series, base_cells: pd.DataFrame,
                 state_cells: pd.DataFrame, settings: dict) -> dict:
    """base_cells / state_cells: one row per combination with yes, decided_n and already_singing (share of taps)."""
    sat = settings["saturation_yes_rate"]
    if (state_cells["already_singing"] >= sat).all():
        return _row(ETHANOL_ROWS, "ignition")
    decided = state_cells[state_cells["decided_n"] > 0]
    if len(decided) == len(state_cells) and (decided["yes"] / decided["decided_n"] <= 1 - sat).all():
        return _row(ETHANOL_ROWS, "floor")
    if effect is None:
        return _row(ETHANOL_ROWS, "not_fitted")
    cells = list(zip(base_cells["yes"], base_cells["decided_n"])) + list(zip(state_cells["yes"],
                                                                             state_cells["decided_n"]))
    if is_saturated(cells):
        return _row(ETHANOL_ROWS, "saturated")
    direction = 1 if gain < 1 else -1
    weights = effect["weights"]
    shrink = {g: -np.sign(base_weights[g]) * weights[g]["change"] * direction for g in weights}
    extra = {"shrink": {g: float(v) for g, v in shrink.items()}}
    if effect["interaction_p"] >= settings["alpha"]:
        lo, hi = effect["intercept"]["ci"]
        moved = lo > 0 if direction > 0 else hi < 0
        return _row(ETHANOL_ROWS, "disinhibition" if moved else "none", **extra)
    if np.mean([shrink[g] for g in INHIBITORY]) > shrink[EXCITATORY]:
        return _row(ETHANOL_ROWS, "myopia", **extra)
    largest = max(weights, key=lambda g: abs(weights[g]["change"]))
    return _row(ETHANOL_ROWS, "other" if largest == EXCITATORY else "none", **extra)


def h4_fit(rates, target: float) -> dict | None:
    """rates: (gain, yes, decided n) per gain. The gain where the yes rate crosses target, by linear interpolation
    between the two neighbouring gains that bracket it; None if no pair does (DEC-016: ends only)."""
    points = sorted((g, y / n) for g, y, n in rates)
    for (g0, r0), (g1, r1) in zip(points, points[1:]):
        if r0 != r1 and min(r0, r1) <= target <= max(r0, r1):
            return {"between": [g0, g1], "g": g0 + (target - r0) * (g1 - g0) / (r1 - r0)}
    return None


def read_h4(item: dict, p1_silent: dict, fly_ratio: float) -> dict:
    """RES-DA-NO-INHIBITION's score against the H4 rows; p1_silent: point -> P1 never fires in the g = 0 cell."""
    points = {int(p): r for p, r in item["points"].items()}
    ratios = {p: r["ratio"] for p, r in points.items()}
    extra = {"ratios": ratios, "fly_ratio": fly_ratio,
             "per_point": {p: "passes" if r["passes"] else ("deny" if p1_silent.get(p) else "against")
                           for p, r in points.items()}}
    if item["passes"]:
        return _row(H4_ROWS, "passes", note="'near' is not defined beforehand; the ratios are reported", **extra)
    failing = [p for p, r in points.items() if not r["passes"]]
    return _row(H4_ROWS, "deny" if failing and all(p1_silent.get(p) for p in failing) else "against", **extra)


def rung_reading(scores: dict) -> dict:
    """The first rung on which each calibration item passes, and the H4 rung rows that applies."""
    ran = [r for r in RUNGS if r in scores]
    ids = [i["id"] for i in scores[ran[0]]["calibration"]["items"]] if ran else []
    first = {}
    for item_id in ids:
        first[item_id] = next((r for r in ran if any(i["id"] == item_id and i["passes"]
                                                      for i in scores[r]["calibration"]["items"])), None)
    rows = []
    if first and all(r == "m0" for r in first.values()):
        rows.append("m0_passes")
    if any(r not in (None, "m0") for r in first.values()):
        rows.append("first_later")
    if any(r is None for r in first.values()):
        rows.append("no_rung")
    return {"first_pass": first, "rows": rows, "readings": [_row(H4_ROWS, k) for k in rows]}


def _term(entry: dict | None) -> str:
    if entry is None:
        return "can't tell"
    if entry["verdict"] == "changed":
        return "falls" if entry["change"] < 0 else "rises"
    return entry["verdict"]


UNREAD = ("can't tell", "not measured")


def synthesis(states: dict) -> dict:
    """states: state -> point -> {"c", "d", "reweighting"} (falls/rises/unchanged/can't tell; yes/no/not measured)."""
    out = {}
    for point in sorted({p for by_point in states.values() for p in by_point}):
        triples = {s: by_point[point] for s, by_point in states.items() if point in by_point}
        readable = {s: t for s, t in triples.items() if any(v not in UNREAD for v in t.values())}

        def moves(v):
            return v in ("falls", "rises", "yes")

        moving = {s: t for s, t in readable.items() if any(moves(v) for v in t.values())}
        reading = "can't tell"
        if len(moving) >= 2:
            names = list(moving)
            differ = any(moves(moving[a][k]) != moves(moving[b][k])
                         for i, a in enumerate(names) for b in names[i + 1:] for k in ("c", "d", "reweighting")
                         if moving[a][k] not in UNREAD and moving[b][k] not in UNREAD)
            reading = "separable" if differ else "one lever"
        elif len(moving) == 1:
            reading = f"can't tell: only {next(iter(moving))} moves a term"
        elif len(readable) >= 2:
            reading = "no state moves any term"
        out[point] = {"states": triples, "readable": sorted(readable), "moving": sorted(moving), "reading": reading}
    return out


# --- computing -----------------------------------------------------------------------------------------------------
def combo_of(profile: str) -> str:
    chosen = params.get(f"profiles.{profile}")
    return "combo:" + "+".join(g for g in params.get("profiles.cue_groups") if g in chosen)


def _sdt(rows, model, condition, profiles, point, base_rows=None, base_condition="baseline", base_model=None):
    """((hit, false alarm) of the base, of the state), or None if a cell has no decided tap. base_model names the
    base's model label where it differs from the state's (the g = 0 file against the fitted state, DEC-042)."""
    base_rows = rows if base_rows is None else base_rows
    base_model = model if base_model is None else base_model
    try:
        base = tuple(decision.counts(base_rows, {"model": base_model, "condition": base_condition, "profile": p},
                                     point)
                     for p in profiles)
        state = tuple(decision.counts(rows, {"model": model, "condition": condition, "profile": p}, point)
                      for p in profiles)
    except ValueError:
        return None
    return base, state


def _sdt_entry(cells, settings) -> dict:
    if cells is None:
        return {"sdt": None, "saturated": None}
    base, state = cells
    return {"sdt": decision.sdt_change(base, state, settings), "saturated": is_saturated([*base, *state]),
            "cells": {"base": base, "state": state}}


def _combo_cells(rows, model, condition, design, point) -> pd.DataFrame:
    out = []
    for profile in design.index:
        cell = agreement.select(rows, {"model": model, "condition": condition, "profile": profile}, point)
        yes = cell["yes"].dropna()
        singing = cell["already_singing"].mean() if "already_singing" in cell else 0.0
        out.append({"profile": profile, "yes": int(yes.sum()), "decided_n": int(yes.size),
                    "already_singing": float(singing)})
    return pd.DataFrame(out).set_index("profile")


def _triple(entry: dict | None, reading_row: str, reweighting: str) -> dict:
    blocked = reading_row in ("saturated", "ignition", "floor", "not_fitted")
    if entry is None or entry["sdt"] is None or entry["saturated"] or blocked:
        c = d = "can't tell"
    else:
        c, d = _term(entry["sdt"]["c"]), _term(entry["sdt"]["d"])
    return {"c": c, "d": d, "reweighting": reweighting}


def compute(load, rules: dict, scores: dict, files: dict = SETS["m2"]) -> dict:
    """``load(files)`` returns those files' rows (or None); ``scores``: rung -> score_<rung>.json (may be empty);
    ``files``: a run set of SETS (default frozen M2)."""
    settings = rules["settings"]
    cal = load(list(files["c3a"]))
    if cal is None:
        return {"status": "calibration not run", "set": files["title"]}
    k = sl.score.c3a(cal, settings, params.get("readout.fallback_target_yes"))["k"]

    def rows_of(*names):
        if any(n is None for n in names):
            return None
        rows = sl.no_duplicates(load(list(names)))
        return agreement.apply_threshold(rows, k) if rows is not None and k is not None else rows

    reserved = {i["id"]: i for i in rules["reserved"]}
    base = rows_of(files["base"])
    if base is None:
        return {"status": "calibration not run", "set": files["title"]}
    model = base["model"].iloc[0]
    out = {"model": model, "c3a_k": k, "settings": settings, "set": files["title"]}
    synth = {}

    for name, item_id, reader in (("dopamine", "RES-DA-NO-INHIBITION", "dopamine"),
                                  ("octopamine", "RES-OA-MALE", "octopamine")):
        state = rows_of(files[name])
        if state is None:
            out[name] = {"status": "not run"}
            continue
        item = reserved[item_id]
        condition = item["a"]["condition"]
        state_model = state["model"].iloc[0]
        both = pd.concat([state, base], ignore_index=True)
        scored = agreement.score_item(both, item, settings, model=model) if reader == "octopamine" else None
        section = {"condition": condition, "points": {}, "model": state_model}
        for p in POINTS:
            entry = _sdt_entry(_sdt(state, state_model, condition, (SIGNAL, NOISE), p, base_rows=base,
                                    base_model=model), settings)
            if entry["sdt"] is None:
                entry["reading"] = _row({}, "not_fitted")
            elif reader == "dopamine":
                entry["reading"] = read_dopamine(entry["sdt"], entry["saturated"])
            else:
                rises = bool({int(q): r for q, r in scored["points"].items()}[p]["passes"])
                entry["male_rises"] = rises
                entry["reading"] = read_octopamine(entry["sdt"], entry["saturated"], rises)
            section["points"][p] = entry
            synth.setdefault(name, {})[p] = _triple(entry, entry["reading"]["row"], "not measured")
        if scored is not None:
            section["item"] = scored
        out[name] = section

    combos, ethanol = rows_of(files["combos"]), rows_of(files["ethanol"])
    if combos is None or ethanol is None:
        out["ethanol"] = {"status": "not run"}
    else:
        design = sl.design(combos)
        out["ethanol"] = {"gains": {}}
        for gain in params.get("ethanol.gaba_gain_points"):
            if gain == 1:
                continue
            condition = f"transmitter_gain:gaba={gain}"
            gain_out = {}
            for p in POINTS:
                bc = _combo_cells(combos, model, "baseline", design, p)
                sc = _combo_cells(ethanol, model, condition, design, p)
                effect = weights = None
                if (bc["decided_n"] > 0).all() and (sc["decided_n"] > 0).all():
                    by, bn = bc["yes"].to_numpy(), bc["decided_n"].to_numpy()
                    effect = decision.state_effect(design, (by, bn), (sc["yes"].to_numpy(),
                                                                      sc["decided_n"].to_numpy()), settings)
                    weights = decision.cue_weights(design, by, bn)
                reading = read_ethanol(gain, effect, weights, bc, sc, settings)
                sdt_entry = _sdt_entry(_sdt(ethanol, model, condition, (combo_of(SIGNAL), combo_of(NOISE)), p,
                                            base_rows=combos), settings)
                blocked = reading["row"] in ("saturated", "ignition", "floor", "not_fitted")
                rew = "can't tell" if blocked else ("yes" if effect["interaction_p"] < settings["alpha"] else "no")
                gain_out[p] = {"reading": reading, "effect": effect,
                               "base_weights": None if weights is None else weights.to_dict(),
                               "sdt": sdt_entry, "cells": {"base": bc.to_dict("index"), "state": sc.to_dict("index")}}
                synth.setdefault(f"ethanol={gain}", {})[p] = _triple(sdt_entry, reading["row"], rew)
            out["ethanol"]["gains"][gain] = gain_out

    sweep, da = rows_of(files["h4"]), rows_of(files["dopamine"])
    if files["h4"] is None:
        out["h4"] = {"status": "not rerun on this set (DEC-042)"}
    elif sweep is None or da is None:
        out["h4"] = {"status": "not run"}
    else:
        item = reserved["RES-DA-NO-INHIBITION"]
        scored = agreement.score_item(pd.concat([da, base], ignore_index=True), item, settings, model=model)
        silent, rates, fits = {}, {}, {}
        for p in POINTS:
            cell = agreement.select(da, {"model": model, **item["a"]}, p)
            silent[p] = bool(cell["p1_spikes"].mean() == 0)
            rates[p] = [(g, *decision.counts(sweep, {"model": model, "condition": f"edge_gain:mal->p1={g}",
                                                     "profile": SIGNAL}, p))
                        for g in params.get("dopamine.gain_points")]
            fits[p] = h4_fit(rates[p], params.get("dopamine.fit_target_yes"))
        fly = params.get("dopamine.knockdown_yes") / params.get("readout.fallback_target_yes")
        out["h4"] = {"rates": rates, "fit": fits, "fit_target": params.get("dopamine.fit_target_yes"),
                     "p1_silent": silent, "item": scored, "reading": read_h4(scored, silent, fly)}
    out["rungs"] = rung_reading(scores)
    out["synthesis"] = synthesis(synth)
    return out


# --- report --------------------------------------------------------------------------------------------------------
def _f(x, digits=2):
    return "-" if x is None else f"{x:.{digits}f}"


def _sdt_cols(entry):
    if not entry or entry.get("sdt") is None:
        return "-", "-"
    s = entry["sdt"]
    return tuple(f"{_f(s[k]['change'])} [{_f(s[k]['ci'][0])}, {_f(s[k]['ci'][1])}] {s[k]['verdict']}" for k in "cd")


def _accounts(reading, columns):
    if reading["accounts"]:
        return "; ".join(f"{c}: {a}" for c, a in zip(columns, reading["accounts"]))
    return reading["reading"]


def markdown(out: dict) -> str:
    lines = [f"# Decision measures on {out.get('set', 'M2')}, read against experiments/ladder/outcomes.md (DEC-031)",
             "",
             "Written by scripts/c2/decision_m2.py. Each row quotes the outcomes.md row the reader chose. Saturated, "
             "ignited and floored cells read \"can't tell\" whatever the estimate; their numbers are descriptive.", ""]
    lines += ["## H4: is the network enough?", ""]
    for r in out.get("rungs", {}).get("readings", []):
        lines.append(f"- {r['result']}: {_accounts(r, H4_COLUMNS)}")
    if out.get("rungs"):
        lines.append(f"- First rung each calibration item passes on: {out['rungs']['first_pass']}")
    h4 = out.get("h4", {})
    if "reading" in h4:
        lines += ["", "| point | " + " | ".join(f"g = {g}" for g, *_ in h4["rates"][0]) + " | fit |",
                  "|---|" + "---|" * (len(h4["rates"][0]) + 1)]
        for p, rates in h4["rates"].items():
            fit = h4["fit"][p]
            fit_text = "no fit: ends only" if fit is None else f"g = {_f(fit['g'])} ({fit['between']})"
            lines.append(f"| {p} | " + " | ".join(f"{y}/{n} ({_f(y / n)})" for _, y, n in rates) + f" | {fit_text} |")
        r = h4["reading"]
        lines += ["", f"- RES-DA-NO-INHIBITION: {r['result']}: {_accounts(r, H4_COLUMNS)}. Per point: "
                  f"{r['per_point']}; ratios {r['ratios']} against the fly's {_f(r['fly_ratio'], 1)}; "
                  f"P1 silent at g = 0: {h4['p1_silent']}"]
    else:
        lines.append(f"- H4 sweep: {h4.get('status', '-')}")
    lines += ["", "## H5: what does a state change?", ""]
    for name, columns in (("dopamine", DOPAMINE_COLUMNS), ("octopamine", OCTOPAMINE_COLUMNS)):
        section = out.get(name, {})
        lines += [f"### {name.capitalize()} ({section.get('condition', section.get('status', '-'))})", "",
                  "| point | change in c [90% CI] | change in d' [90% CI] | saturated | row | reading |",
                  "|---|---|---|---|---|---|"]
        for p, entry in section.get("points", {}).items():
            c, d = _sdt_cols(entry)
            r = entry["reading"]
            lines.append(f"| {p} | {c} | {d} | {entry.get('saturated')} | {r['result']} | {_accounts(r, columns)} |")
        lines.append("")
    eth = out.get("ethanol", {})
    lines += ["### Ethanol-like state", "", "| gain | point | interaction p | intercept change [90% CI] | row | reading |",
              "|---|---|---|---|---|---|"]
    for gain, by_point in eth.get("gains", {}).items():
        for p, g in by_point.items():
            e = g["effect"]
            ip = "-" if e is None else _f(e["interaction_p"], 3)
            ic = "-" if e is None else f"{_f(e['intercept']['change'])} [{_f(e['intercept']['ci'][0])}, " \
                                       f"{_f(e['intercept']['ci'][1])}]"
            r = g["reading"]
            lines.append(f"| {gain} | {p} | {ip} | {ic} | {r['result']} | {_accounts(r, ETHANOL_COLUMNS)} |")
    if "status" in eth:
        lines.append(f"| - | - | - | - | {eth['status']} | - |")
    lines += ["", "## Synthesis: a decision profile", "", "| point | state | change in c | change in d' | reweighting |",
              "|---|---|---|---|---|"]
    for p, s in out.get("synthesis", {}).items():
        for state, t in s["states"].items():
            lines.append(f"| {p} | {state} | {t['c']} | {t['d']} | {t['reweighting']} |")
        lines.append(f"| {p} | **reading** | {s['reading']} (readable: {', '.join(s['readable']) or 'none'}) | | |")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--set", dest="run_set", choices=list(SETS), default="m2", help="run set (default m2)")
    files = SETS[ap.parse_args(argv).run_set]
    runner.check_frozen(sl.LADDER / "split.yaml", sl.FROZEN)
    sl.check_preregistered()
    rules = split.load(sl.LADDER / "split.yaml")
    scores = {r: json.loads((OUT / f"score_{r}.json").read_text(encoding="utf-8"))
              for r in RUNGS if files["rungs"] and (OUT / f"score_{r}.json").exists()}
    out = compute(sl.loader(files["root"]), rules, scores, files)
    files["out"].parent.mkdir(parents=True, exist_ok=True)
    files["out"].with_suffix(".json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    files["out"].with_suffix(".md").write_text(markdown(out), encoding="utf-8")
    print(markdown(out))


if __name__ == "__main__":
    main()
