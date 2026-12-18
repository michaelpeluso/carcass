"""The ambient background: every olfactory receptor neuron with a measured resting rate fires at it (STIM-AMBIENT-01).

Scaffold C8a, DEC-020. Each glomerulus's ORNs take the first rate found in ``ambient.rest_priority``: the DA1 (Or67d)
rate of its own entry, then a wild-type recording of the native neuron (``ambient.wildtype_rest_hz``), then Hallem &
Carlson 2006's rate with the receptor in the empty ab3A neuron (``nose.orn_rates(None)``). Glomeruli with none stay
undriven; ``uncovered`` lists them. No fill rate enters the model.

Backgrounds by name, as an experiment file's ``background`` key names them: ``none`` (the wiring alone, M0),
``ambient`` (DA1 at its value), ``ambient_da1_high`` (DA1 at the top of its sweep, a sensitivity run) and
``ambient_tutua`` (``ambient`` plus the TuTuA cells at their measured resting rates, ``tonic.tutua_rest_hz``; scaffold
C17, DEC-048). The TuTuA drives are not sensory, so they are ``declared``: tap.drive_profile sends them through the
declared route (characterise) with their citation as the reason.
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd

from flytrap.core import params
from flytrap.stimuli import nose

ORN_PREFIX = "ORN_"
DA1 = "DA1"
HALLEM = "hallem2006"                     # the paper key rest_priority names for Hallem's rates
DA1_SWEEP_POINT = {"ambient": None, "ambient_da1_high": 1, "ambient_tutua": None}  # name -> DA1 sweep point
BACKGROUNDS = ("none", *DA1_SWEEP_POINT)
TONIC = {"ambient_tutua": "tonic.tutua_rest_hz"}       # background -> ledger entry of its declared resting drives
TONIC_CITATION = "C17 (DEC-048); Schretter et al. 2024 preprint Fig. S8b (resting TuTuA firing, male medians)"


@dataclass(frozen=True)
class Drive:
    key: str
    idx: tuple
    rate_hz: float
    source: str
    declared: bool = False      # True: not a sensory neuron, driven through characterise with ``source`` as reason


def resting_rates(da1_sweep_index: int | None = None, hallem_table: pd.DataFrame | None = None
                  ) -> dict[str, tuple[float, str]]:
    """Glomerulus -> (resting rate in Hz, the ledger entry or paper it comes from), in ambient.rest_priority order."""
    da1 = params.get("ambient.da1_rate_hz") if da1_sweep_index is None else \
        params.sweep("ambient.da1_rate_hz")[da1_sweep_index]
    sources = {"da1_rate_hz": {DA1: da1}, "wildtype_rest_hz": params.get("ambient.wildtype_rest_hz"),
               HALLEM: nose.orn_rates(None, hallem_table)}
    rates = {}
    for name in params.get("ambient.rest_priority"):
        if name not in sources:
            raise KeyError(f"ambient.rest_priority names {name!r}; known: {sorted(sources)}")
        label = name if name == HALLEM else f"ambient.{name}"
        for glomerulus, rate in sources[name].items():
            rates.setdefault(glomerulus, (float(rate), label))
    return rates


def _orn_types(neurons: pd.DataFrame) -> pd.Series:
    types = neurons["type"].fillna("").astype(str)
    return types[types.str.startswith(ORN_PREFIX)]


def background(name: str, neurons: pd.DataFrame, hallem_table: pd.DataFrame | None = None) -> list[Drive]:
    """One drive per ORN type with a resting rate (key ``ambient:<type>``); empty for ``none``."""
    if name not in BACKGROUNDS:
        raise KeyError(f"unknown background {name!r}; known: {list(BACKGROUNDS)}")
    if name == "none":
        return []
    rates = resting_rates(DA1_SWEEP_POINT[name], hallem_table)
    types = _orn_types(neurons)
    drives = []
    for orn_type in sorted(types.unique()):
        glomerulus = orn_type.removeprefix(ORN_PREFIX)
        if glomerulus in rates:
            rate, source = rates[glomerulus]
            idx = neurons.loc[types.index[types == orn_type], "idx"]
            drives.append(Drive(f"ambient:{orn_type}", tuple(int(i) for i in idx), rate, source))
    if name in TONIC:
        drives += _tonic(params.get(TONIC[name]), neurons)
    return drives


def _tonic(rates: dict, neurons: pd.DataFrame) -> list[Drive]:
    """One declared drive per cell type at its measured resting rate (key ``tonic:<type>``)."""
    types = neurons["type"].fillna("").astype(str)
    drives = []
    for cell_type, rate in rates.items():
        idx = neurons.loc[types == cell_type, "idx"]
        if idx.empty:
            raise ValueError(f"no {cell_type} cells in the tables; background needs them")
        drives.append(Drive(f"tonic:{cell_type}", tuple(int(i) for i in idx), float(rate), TONIC_CITATION,
                            declared=True))
    return drives


def uncovered(neurons: pd.DataFrame, hallem_table: pd.DataFrame | None = None) -> list[str]:
    """Glomeruli whose ORNs have no measured resting rate, so stay undriven."""
    rates = resting_rates(hallem_table=hallem_table)
    return sorted({t.removeprefix(ORN_PREFIX) for t in _orn_types(neurons)} - set(rates))


def rest_of(neurons_idx: np.ndarray, drives: list[Drive]) -> np.ndarray:
    """Each neuron's resting rate under the background (0 Hz where none)."""
    rest = {i: d.rate_hz for d in drives for i in d.idx}
    return np.array([rest.get(int(i), 0.0) for i in neurons_idx])
