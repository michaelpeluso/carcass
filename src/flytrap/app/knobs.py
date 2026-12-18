"""The app's knobs (DEC-047): every value a viewer can choose is a documented ledger value or a level inside a
documented sweep (rule 4; app.cue_levels). validate() turns a request into a live.State and live.Cues or refuses it,
naming the ledger entry."""
import numpy as np

from flytrap.app import live
from flytrap.core import params, runner

CUE_LABELS = {"f_cells_fore": "Female pheromone (F cells, 7,11-HD)", "m_cells_fore": "Male pheromone (M cells, 7-T)",
              "gr32a_grn": "Bitter male mark (Gr32a taste cells)", "or67d_orn": "cVA (Or67d smell neurons)"}


def _levels(lo: float, hi: float) -> list[float]:
    return [round(float(v), 4) for v in np.linspace(lo, hi, params.get("app.cue_levels"))]


def knobs() -> dict:
    cues_mod = runner._plugin("cues")
    gain_lo, gain_hi = params.sweep("dopamine.inhibition_gain")
    fitted = params.get("dopamine.fitted_gain")
    dopamine = sorted(set(_levels(gain_lo, gain_hi)) | {fitted})
    gaba = [g for g in params.get("ethanol.gaba_gain_points") if g != 1.0]
    state = [
        {"id": "dopamine_gain", "label": "Dopamine (gain on mAL->P1 inhibition)", "ledger": "dopamine.inhibition_gain",
         "citation": "zhang2018", "values": [None] + dopamine, "fitted": fitted,
         "none_label": "wiring alone (no dopamine mechanism)"},
        {"id": "octopamine_lesion", "label": "Octopamine loss", "ledger": None, "citation": "certel2007",
         "values": [False, True]},
        {"id": "gaba_gain", "label": "GABA gain (ethanol-like)", "ledger": "ethanol.gaba_gain_points",
         "citation": "roberto2003", "values": [None] + gaba, "none_label": "sober (gain 1)"},
        {"id": "lesions", "label": "Lesions", "ledger": None, "values": list(live.LESIONS), "multi": True},
        {"id": "scene", "label": "What he sees", "ledger": "vision.gain_hz", "citation": "hindmarshsten2021",
         "values": [None] + list(live.SCENES), "none_label": "no visual scene (as the pheromone runs)"},
    ]
    cues = [{"id": pop, "label": CUE_LABELS[pop], "ledger": cues_mod.RATE_ENTRY[pop], "unit": "Hz above rest",
             "levels": _levels(cues_mod.rate_for(pop, 0), cues_mod.rate_for(pop, 1))}
            for pop in params.get("profiles.cue_groups")]
    return {"state": state, "cues": cues, "quickrate_taps": params.get("app.quickrate_taps")}


def _on_grid(value, allowed, entry: str):
    for a in allowed:
        if a is None or value is None or isinstance(a, bool) or isinstance(value, bool) or isinstance(a, str):
            if a == value and type(a) is type(value):
                return a
        elif isinstance(value, (int, float)) and np.isclose(float(value), float(a), rtol=0, atol=1e-6):
            return a
    raise ValueError(f"{value!r} is not an allowed value of {entry}; allowed: {allowed}")


def validate(state: dict, cues: dict) -> tuple["live.State", "live.Cues"]:
    spec = knobs()
    by_id = {k["id"]: k for k in spec["state"]}
    unknown = set(state) - set(by_id)
    if unknown:
        raise ValueError(f"unknown state knob(s) {sorted(unknown)}; known: {sorted(by_id)}")
    kw = {}
    for key, value in state.items():
        k = by_id[key]
        entry = k["ledger"] or k["id"]
        if k.get("multi"):
            kw[key] = tuple(_on_grid(v, k["values"], entry) for v in value)
        else:
            kw[key] = _on_grid(value, k["values"], entry)
    cue_spec = {k["id"]: k for k in spec["cues"]}
    unknown = set(cues) - set(cue_spec)
    if unknown:
        raise ValueError(f"unknown cue(s) {sorted(unknown)}; known: {sorted(cue_spec)}")
    chosen = {pop: float(_on_grid(v, cue_spec[pop]["levels"], cue_spec[pop]["ledger"])) for pop, v in cues.items()}
    return live.State(**kw), chosen
