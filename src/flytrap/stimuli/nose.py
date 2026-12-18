"""The nose: an odorant -> firing rate of each glomerulus's olfactory receptor neurons (ORNs).

Rates come straight from Hallem & Carlson 2006 (via ``flytrap.stimuli.odours``), so there is no
gain parameter: an ORN population fires at its receptor's measured spontaneous rate plus the
measured odour-evoked change, floored at zero (a firing rate cannot be negative). Hallem's
changes are net of the unstimulated rate and of the diluent's own response, which the table does
not carry, so an odour's rate is understated by that response (ISS-014); spontaneous rates are unaffected.

Declared choices (scaffold C8, recorded in ledger/scaffolds.yaml):
  * Co-expression: DoOR maps Or33b to "DM5+DM3" (it is co-expressed with Or85a in DM5 ORNs and
    with Or47a in DM3 ORNs). A glomerulus fed by several receptors gets the spontaneous rate of
    the receptor mapped to it alone, plus the sum of all its receptors' evoked changes.
  * Coverage: glomeruli without a Hallem 2006 receptor are not driven (the engine's zero-baseline
    convention [1]); they are listed by ``uncovered_glomeruli``.
"""
import numpy as np
import pandas as pd

from flytrap.stimuli import odours


def _glomeruli(field: str) -> list[str]:
    return [g for g in str(field).split("+") if g]


def orn_rates(odorant: str | None, table: pd.DataFrame | None = None) -> dict[str, float]:
    """Per-glomerulus ORN rate (Hz) for an odorant (InChIKey or name); None = no odour
    (spontaneous rates only)."""
    t = odours.load() if table is None else table
    receptors = t.drop_duplicates("receptor").set_index("receptor")
    spont, evoked = {}, {}
    for receptor, row in receptors.iterrows():
        gloms = _glomeruli(row.glomerulus)
        for g in gloms:
            if len(gloms) == 1 or g not in spont:
                spont[g] = row.spontaneous_hz if len(gloms) == 1 else spont.get(g, row.spontaneous_hz)
            evoked.setdefault(g, 0.0)
    if odorant is not None:
        hits = t[(t.odorant == odorant) | (t.name == odorant)]
        if hits.empty:
            raise KeyError(f"odorant {odorant!r} is not in Hallem 2006")
        for _, row in hits.iterrows():
            for g in _glomeruli(row.glomerulus):
                evoked[g] += row.evoked_delta_hz
    return {g: max(spont[g] + evoked[g], 0.0) for g in spont}


def orn_types(rates: dict[str, float]) -> dict[str, float]:
    """Map glomerulus rates onto MaleCNS ORN cell types (ORN_<glomerulus>)."""
    return {f"ORN_{g}": r for g, r in rates.items()}


def uncovered_glomeruli(neurons: pd.DataFrame, table: pd.DataFrame | None = None) -> list[str]:
    covered = set(orn_rates(None, table))
    all_orn = neurons.loc[neurons.type.str.startswith("ORN_", na=False), "type"].unique()
    return sorted(g.removeprefix("ORN_") for g in all_orn if g.removeprefix("ORN_") not in covered)


def odorant_names(table: pd.DataFrame | None = None) -> np.ndarray:
    t = odours.load() if table is None else table
    return t.drop_duplicates("odorant")[["odorant", "name"]].to_numpy()
