"""Resolve named populations (populations.yaml) against the built neuron table.

A selector that names an unknown key, or a population that resolves to no neuron, is an error:
either would otherwise turn a typo into a silent whole-brain or empty drive. The resolved file is
cached on disk and refreshed whenever populations.yaml or the neuron table changes.
"""
import copy
import hashlib
import json
import os
import re
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd

from flytrap.core import load_yaml
from flytrap.core.config import CONNECTOME

SPEC = Path(__file__).with_name("populations.yaml")
NEURONS = CONNECTOME / "neurons.parquet"
RESOLVED = CONNECTOME / "populations.json"
ROLES = {"sensory", "interneuron", "dan", "motor", "descending"}
SENSORY_SUPERCLASSES = {"cb_sensory", "ol_sensory", "vnc_sensory", "sensory_ascending",
                        "sensory_descending"}
EXACT = (("type", "type"), ("class", "class"), ("superclass", "superclass"), ("flywireType", "flywireType"))
REGEX = (("type_regex", "type"), ("flywireType_regex", "flywireType"))
SELECTOR_KEYS = {k for k, _ in EXACT + REGEX}
# Narrows a selection but never makes one on its own (e.g. foreleg neurons: entry_nerve_prefix: ProLN).
NARROWING_KEYS = {"entry_nerve_prefix"}
OTHER_KEYS = {"role", "source", "note"}
_COMPARTMENT = re.compile(r"\(([^)]*)\)")


@cache
def spec() -> dict:
    return load_yaml(SPEC)["populations"]


def select(neurons: pd.DataFrame, sel: dict) -> np.ndarray:
    unknown = set(sel) - SELECTOR_KEYS - NARROWING_KEYS - OTHER_KEYS
    if unknown:
        raise ValueError(f"unknown selector key {sorted(unknown)[0]!r}; "
                         f"use {sorted(SELECTOR_KEYS | NARROWING_KEYS)} plus {sorted(OTHER_KEYS)}")
    if not set(sel) & SELECTOR_KEYS:
        raise ValueError(f"selector {sel} names no neurons; give at least one of {sorted(SELECTOR_KEYS)}")
    mask = np.ones(len(neurons), dtype=bool)
    for key, col in EXACT:
        if key in sel:
            allowed = sel[key] if isinstance(sel[key], list) else [sel[key]]
            mask &= neurons[col].isin(allowed).to_numpy()
    for key, col in REGEX:
        if key in sel:
            mask &= neurons[col].str.contains(sel[key], regex=True, na=False).to_numpy()
    if "entry_nerve_prefix" in sel:
        nerve = neurons["entryNerve"].astype("string")
        mask &= nerve.str.startswith(sel["entry_nerve_prefix"]).fillna(False).to_numpy(dtype=bool)
    return mask


def side(neurons: pd.DataFrame) -> pd.Series:
    """Body side: soma side, else root side, else the instance's _L/_R suffix. "unknown" counts as missing."""
    suffix = neurons["instance"].str.extract(r"_([LR])$")[0]
    soma = neurons["somaSide"].replace("unknown", np.nan)
    root = neurons["rootSide"].replace("unknown", np.nan)
    return soma.fillna(root).fillna(suffix)


def compartment(instance: str | None) -> str | None:
    """Mushroom-body compartment encoded in an instance, e.g. MBON01(y5B'2a)_L -> y5B'2a."""
    if not isinstance(instance, str):
        return None
    m = _COMPARTMENT.search(instance)
    return m.group(1) if m else None


def resolve(neurons: pd.DataFrame) -> dict:
    out = {}
    for name, sel in spec().items():
        role = sel["role"]
        if role not in ROLES:
            raise ValueError(f"{name}: unknown role {role!r}")
        try:
            rows = neurons[select(neurons, sel)]
        except ValueError as err:
            raise ValueError(f"{name}: {err}") from None
        if rows.empty:
            raise ValueError(f"{name} resolves to no neuron; check its selector in {SPEC.name}")
        if role == "sensory":
            bad = set(rows["superclass"].dropna()) - SENSORY_SUPERCLASSES
            if bad or rows["superclass"].isna().any():
                raise ValueError(f"{name} is declared sensory but resolves to {bad or 'unlabelled'}")
        sides = side(rows)
        out[name] = {
            "role": role,
            "n": len(rows),
            "idx": rows["idx"].tolist(),
            "sides": [s if isinstance(s, str) else None for s in sides],
            "bodyIds": rows["bodyId"].tolist(),
            "by_side": sides.value_counts(dropna=False).to_dict(),
            "types": rows["type"].value_counts().to_dict(),
        }
    return out


def _source_stamp() -> dict:
    """What the resolved file depends on: the selector file's content and the neuron table's identity."""
    st = NEURONS.stat()
    return {"spec_sha256": hashlib.sha256(SPEC.read_bytes()).hexdigest(),
            "neurons": [st.st_size, st.st_mtime_ns]}


def write(neurons: pd.DataFrame) -> dict:
    resolved = resolve(neurons)
    tmp = RESOLVED.with_suffix(".tmp")
    tmp.write_text(json.dumps({"source": _source_stamp(), "populations": resolved}, default=str))
    os.replace(tmp, RESOLVED)          # atomic: a reader never sees a half-written file
    return resolved


def _resolved() -> dict:
    """Resolved populations, re-resolved whenever populations.yaml or the neuron table has changed."""
    stamp = _source_stamp()
    if RESOLVED.exists():
        stored = json.loads(RESOLVED.read_text())
        if stored.get("source") == stamp:
            return stored["populations"]
    spec.cache_clear()
    return write(pd.read_parquet(NEURONS))


def load() -> dict:
    """All resolved populations, as a copy (changing it never changes what others see)."""
    return copy.deepcopy(_resolved())


def _entry(name: str) -> dict:
    resolved = _resolved()
    if name not in resolved:
        raise KeyError(f"no population {name!r}; known: {sorted(resolved)}")
    return resolved[name]


def role(name: str) -> str:
    return _entry(name)["role"]


def indices(name: str, side_filter: str | None = None, neurons: pd.DataFrame | None = None):
    """Model indices of a population, optionally restricted to one side ('L' or 'R').
    ``neurons`` is accepted for compatibility and no longer needed."""
    entry = _entry(name)
    idx = np.asarray(entry["idx"], dtype=np.int64)
    if side_filter is None:
        return idx
    return idx[np.asarray(entry["sides"], dtype=object) == side_filter]
