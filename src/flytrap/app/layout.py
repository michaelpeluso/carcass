"""Soma positions and courtship groups for the app's 3D brain (DEC-047). Positions are MaleCNS v1.0 somaLocation
from the pinned raw annotations, joined to the model's neurons on bodyId, centred and scaled to unit radius.
``neuron(idx)`` gives one neuron's MaleCNS annotations for the click-to-inspect card. ``stage_points`` gives the
courtship groups in the same frame for the app's stage images; sensory neurons have no cell body in the CNS, so they
are placed at their presynaptic (T-bar) output sites."""
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.ipc as ipc

from flytrap.connectome import populations
from flytrap.core.config import CONNECTOME, RAW

ANNOTATIONS = RAW / "body-annotations-male-cns-v1.0-minconf-0.5.feather"
TBAR = RAW / "tbar-neurotransmitters-male-cns-v1.0.feather"
GROUPS = ("f_cells_fore", "m_cells_fore", "gr32a_grn", "or67d_orn", "vab3", "mal", "p1", "song_dn", "lc10a", "lplc2")


def _soma_frame() -> tuple[pd.DataFrame, np.ndarray, float]:
    """Model neurons with a soma (sorted by idx), and the centre and scale that put the somas within unit radius."""
    neurons = pd.read_parquet(CONNECTOME / "neurons.parquet", columns=["idx", "bodyId", "consensus_nt", "somaSide"])
    soma = pd.read_feather(ANNOTATIONS, columns=["bodyId", "somaLocation"]).dropna(subset=["somaLocation"])
    placed = neurons.merge(soma, on="bodyId", how="inner").sort_values("idx")
    raw = np.stack(placed["somaLocation"].to_numpy()).astype(np.float64)
    mean = raw.mean(axis=0)
    return placed, mean, float(np.abs(raw - mean).max())


def _xyz(placed: pd.DataFrame) -> np.ndarray:
    return np.stack(placed["somaLocation"].to_numpy()).astype(np.float64)


def brain_layout() -> dict:
    placed, mean, scale = _soma_frame()
    xyz = (_xyz(placed) - mean) / scale
    idx = placed["idx"].to_numpy()
    groups = {g: np.asarray(populations.indices(g)).astype(int).tolist() for g in GROUPS}
    label = pd.Series("", index=idx, dtype=object)
    for g in GROUPS:                       # later groups win where two overlap (none expected among these)
        label[label.index.intersection(groups[g])] = g
    return {"idx": idx.astype(int).tolist(), "xyz": xyz.astype(np.float32).ravel().tolist(),
            "group": label.tolist(), "nt": placed["consensus_nt"].fillna("").tolist(), "side": placed["somaSide"].fillna("").tolist(),
            "groups": groups}


def output_sites(tbar: Path, bodies: dict[str, set[int]], max_sites: int, seed: int = 0) -> dict[str, np.ndarray]:
    """Each group's presynaptic sites (x, y, z in raw nm), streamed batch by batch from the T-bar table; a group with
    more than ``max_sites`` is subsampled without replacement, one with none gets an empty (0, 3) array."""
    wanted = pa.array(sorted(set().union(*bodies.values())), type=pa.int64())
    chunks = []
    with pa.memory_map(str(tbar)) as src:
        reader = ipc.open_file(src)
        for i in range(reader.num_record_batches):
            batch = reader.get_batch(i).select(["body", "x", "y", "z"])
            keep = pc.is_in(batch.column("body"), value_set=wanted)
            if pc.any(keep).as_py():
                chunks.append(batch.filter(keep).to_pandas())
    sites = pd.concat(chunks) if chunks else pd.DataFrame(columns=["body", "x", "y", "z"])
    rng = np.random.default_rng(seed)
    out = {}
    for g, ids in bodies.items():
        p = sites.loc[sites["body"].isin(ids), ["x", "y", "z"]].to_numpy(np.float64).reshape(-1, 3)
        out[g] = p[np.sort(rng.choice(len(p), max_sites, replace=False))] if len(p) > max_sites else p
    return out


SENSORY = ("f_cells_fore", "m_cells_fore", "gr32a_grn", "or67d_orn")
CENTRAL = ("vab3", "mal", "p1", "song_dn")


def stage_points(max_sites: int, seed: int = 0) -> dict:
    """Every placed soma and the eight courtship groups' points, in brain_layout's frame (centred, unit radius):
    cell bodies for the central groups, T-bar output sites for the sensory ones."""
    placed, mean, scale = _soma_frame()
    xyz = (_xyz(placed) - mean) / scale
    row = pd.Series(np.arange(len(placed)), index=placed["idx"].to_numpy())
    groups = {g: xyz[row.reindex(populations.indices(g)).dropna().astype(int).to_numpy()] for g in CENTRAL}
    body = pd.read_parquet(CONNECTOME / "neurons.parquet", columns=["idx", "bodyId"]).set_index("idx")["bodyId"]
    ids = {g: set(body.loc[populations.indices(g)].astype(int)) for g in SENSORY}
    for g, p in output_sites(TBAR, ids, max_sites, seed).items():
        groups[g] = (p - mean) / scale
    return {"cells": xyz, "groups": groups}


NEURON_FIELDS = ("bodyId", "type", "instance", "superclass", "somaSide", "consensus_nt")
ANNOTATION_FIELDS = ("fruDsx", "dimorphism", "synonyms", "hemibrainType", "statusLabel")


@cache
def _annotated() -> pd.DataFrame:
    neurons = pd.read_parquet(CONNECTOME / "neurons.parquet", columns=["idx", *NEURON_FIELDS])
    notes = pd.read_feather(ANNOTATIONS, columns=["bodyId", *ANNOTATION_FIELDS])
    return neurons.merge(notes, on="bodyId", how="left").set_index("idx")


def neuron(idx: int) -> dict | None:
    """One model neuron's MaleCNS annotations (nulls kept), or None if idx is not a model neuron."""
    table = _annotated()
    if idx not in table.index:
        return None
    row = table.loc[idx]
    clean = lambda v: None if v is None or (isinstance(v, float) and np.isnan(v)) or v == "" else v   # noqa: E731
    out = {"idx": int(idx), **{f: clean(row[f]) for f in (*NEURON_FIELDS, *ANNOTATION_FIELDS)}}
    out["bodyId"] = int(out["bodyId"])
    return out
