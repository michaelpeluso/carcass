"""Eye columns: each MaleCNS cell of a type the eye model outputs, placed in its eye's hex column (scaffold C15c;
DEC-027, DEC-046; STIM-VISION-01).

flyvis (Lappalainen et al. 2024) outputs 34 cell types on a hex lattice of columns (u, v). The matching MaleCNS
cells get the activity of their own type at their own column:

1. Hex column: MaleCNS's ``assignedOlHex1/2`` label where the cell has one (15 columnar types), else the
   synapse-weighted mean hex of its labelled partners on the same side, rounded (both directions of synapse count).
   Cells with no labelled partner stay unplaced, and are reported.
2. flyvis column: the grid map measured from T4/T5 input offsets in both connectomes, (hex1, hex2) = (-u, -u - v)
   plus the side's patch centre (ledger ``vision.patch_centre_hex``); the same map for both eyes, since MaleCNS's
   left-eye hex is already mirrored. Whether (u, v) lies in the eye model's patch is settled when a saved scene's
   columns are matched (stimuli.vision): this module imports no eye model.

TmY9 is MaleCNS's TmY9a and TmY9b; Tm28 has no MaleCNS counterpart. The table is cached beside the built tables and
refused when the build, the raw files or the ledger value it used have changed.

Two patches (C15d, DEC-048): ``centred`` (``vision.patch_centre_hex``, DEC-046's scenes) and ``frontal``
(``vision.patch_centre_hex_frontal``, the _front scenes), each with its own cached table.
"""
import hashlib
import json

import numpy as np
import pandas as pd

from flytrap.core import params
from flytrap.core.config import CONNECTOME, RAW
from flytrap.connectome.build import REPORT, StaleBuild, _pinned_md5
from flytrap.connectome.download import FILES

# flyvis's decoded output types (flyvis/connectome/fib25-fib19_v2.2.json), and their MaleCNS names where they differ
FLYVIS_OUTPUTS = ("T1", "T2", "T2a", "T3", "T4a", "T4b", "T4c", "T4d", "T5a", "T5b", "T5c", "T5d", "Tm1", "Tm2", "Tm3",
                  "Tm4", "Tm5Y", "Tm5a", "Tm5b", "Tm5c", "Tm9", "Tm16", "Tm20", "Tm28", "Tm30", "TmY3", "TmY4", "TmY5a",
                  "TmY9", "TmY10", "TmY13", "TmY14", "TmY15", "TmY18")
MALECNS_NAMES = {"TmY9": ("TmY9a", "TmY9b")}
CENTRE = "vision.patch_centre_hex"
CENTRES = {"centred": CENTRE, "frontal": "vision.patch_centre_hex_frontal"}     # patch name -> ledger centre
TABLE = CONNECTOME / "columns.parquet"
INPUTS = CONNECTOME / "columns.json"
SIDES = {"L": "left", "R": "right"}


def flyvis_type_of(malecns_types: pd.Series) -> pd.Series:
    """Each MaleCNS type's flyvis output type, or NaN if it isn't one."""
    names = {t: t for t in FLYVIS_OUTPUTS}
    names.update({m: f for f, ms in MALECNS_NAMES.items() for m in ms})
    return malecns_types.map(names)


def labelled(neurons: pd.DataFrame, annotations: pd.DataFrame) -> pd.DataFrame:
    """Every cell with a MaleCNS column label: idx, hex1, hex2."""
    ann = annotations.dropna(subset=["assignedOlHex1", "assignedOlHex2"])
    ann = ann[["bodyId", "assignedOlHex1", "assignedOlHex2"]].merge(neurons[["bodyId", "idx"]], on="bodyId")
    return pd.DataFrame({"idx": ann["idx"].to_numpy(np.int64), "hex1": ann["assignedOlHex1"].to_numpy(float),
                         "hex2": ann["assignedOlHex2"].to_numpy(float)})


def place(idx: np.ndarray, neurons: pd.DataFrame, edges: pd.DataFrame, labels: pd.DataFrame) -> pd.DataFrame:
    """Hex column of each cell in ``idx``: its own label, else the synapse-weighted mean of its labelled partners'
    on the same side (rounded); NaN with no labelled partner. Columns idx, hex1, hex2, placed_by, partner_synapses."""
    idx = np.asarray(idx, dtype=np.int64)
    side = neurons["somaSide"].to_numpy()
    own = labels.drop_duplicates("idx").set_index("idx")
    out = pd.DataFrame({"idx": idx, "hex1": np.nan, "hex2": np.nan, "placed_by": None, "partner_synapses": 0})
    has = np.isin(idx, own.index)
    out.loc[has, ["hex1", "hex2"]] = own.loc[idx[has], ["hex1", "hex2"]].to_numpy()
    out.loc[has, "placed_by"] = "label"
    rest = idx[~has]
    if len(rest):
        pre, post, w = (edges[c].to_numpy() for c in ("pre_idx", "post_idx", "weight"))
        lab = own.index.to_numpy()
        a = np.isin(pre, rest) & np.isin(post, lab)            # rest -> labelled
        b = np.isin(post, rest) & np.isin(pre, lab)            # labelled -> rest
        pairs = pd.DataFrame({"cell": np.concatenate([pre[a], post[b]]),
                              "partner": np.concatenate([post[a], pre[b]]),
                              "w": np.concatenate([w[a], w[b]]).astype(float)})
        pairs = pairs[side[pairs["cell"].to_numpy()] == side[pairs["partner"].to_numpy()]]
        pairs[["h1", "h2"]] = own.loc[pairs["partner"].to_numpy(), ["hex1", "hex2"]].to_numpy()
        pairs["w1"], pairs["w2"] = pairs["w"] * pairs["h1"], pairs["w"] * pairs["h2"]
        sums = pairs.groupby("cell")[["w", "w1", "w2"]].sum()
        out = out.set_index("idx")
        cells = sums.index.to_numpy()
        out.loc[cells, "hex1"] = np.round(sums["w1"] / sums["w"]).to_numpy()
        out.loc[cells, "hex2"] = np.round(sums["w2"] / sums["w"]).to_numpy()
        out.loc[cells, "placed_by"] = "partners"
        out.loc[cells, "partner_synapses"] = sums["w"].to_numpy().astype(int)
        out = out.reset_index()
    return out


def paths(patch: str = "centred") -> tuple:
    """The cached table and its inputs record for a patch."""
    if patch == "centred":
        return TABLE, INPUTS
    return CONNECTOME / f"columns_{patch}.parquet", CONNECTOME / f"columns_{patch}.json"


def to_flyvis(hex1, hex2, side, patch: str = "centred") -> tuple[np.ndarray, np.ndarray]:
    """flyvis (u, v) of MaleCNS hex columns: the inverse of (hex1, hex2) = (-u, -u - v) + the side's patch centre."""
    centre = params.get(CENTRES[patch])
    if centre is None:
        raise params.UnsetParameter(f"{CENTRES[patch]} is null; set it before building the {patch} table")
    c = np.array([centre[SIDES[s]] if s in SIDES else [np.nan, np.nan] for s in np.asarray(side)], dtype=float)
    u = c[:, 0] - np.asarray(hex1, float)
    v = -u - (np.asarray(hex2, float) - c[:, 1])
    return u, v


def table(neurons: pd.DataFrame, edges: pd.DataFrame, annotations: pd.DataFrame, patch: str = "centred"
          ) -> pd.DataFrame:
    """Every cell of a flyvis output type: idx, malecns_type, flyvis_type, side, hex1, hex2, placed_by,
    partner_synapses, u, v (NaN where unplaced)."""
    ftype = flyvis_type_of(neurons["type"])
    cells = neurons[ftype.notna()]
    placed = place(cells["idx"].to_numpy(), neurons, edges, labelled(neurons, annotations))
    placed = placed.merge(pd.DataFrame({"idx": cells["idx"].to_numpy(np.int64), "malecns_type": cells["type"].to_numpy(),
                                        "flyvis_type": ftype[ftype.notna()].to_numpy(),
                                        "side": cells["somaSide"].to_numpy()}), on="idx")
    placed["u"], placed["v"] = to_flyvis(placed["hex1"], placed["hex2"], placed["side"], patch)
    return placed[["idx", "malecns_type", "flyvis_type", "side", "hex1", "hex2", "placed_by", "partner_synapses",
                   "u", "v"]].sort_values("idx").reset_index(drop=True)


def _inputs(patch: str = "centred") -> dict:
    return {"ledger": {CENTRES[patch]: params.get(CENTRES[patch])}, "raw_md5": _pinned_md5(),
            "build_report_sha256": hashlib.sha256(REPORT.read_bytes()).hexdigest()}


def summary(cols: pd.DataFrame) -> pd.DataFrame:
    """Cells per flyvis type and side: all, placed by label, by partners, unplaced."""
    g = cols.assign(label=cols["placed_by"].eq("label"), partners=cols["placed_by"].eq("partners"),
                    unplaced=cols["placed_by"].isna())
    return g.groupby(["flyvis_type", "side"])[["label", "partners", "unplaced"]].sum().assign(
        cells=lambda d: d.sum(axis=1)).reset_index()


def build(patch: str = "centred") -> pd.DataFrame:
    """Build and cache a patch's table from the built neurons and edges and the raw annotations."""
    from flytrap.connectome import build as built
    neurons, edges = built.load()
    annotations = pd.read_feather(RAW / FILES["annotations"],
                                  columns=["bodyId", "assignedOlHex1", "assignedOlHex2"])
    cols = table(neurons, edges, annotations, patch)
    path, inputs = paths(patch)
    cols.to_parquet(path)
    inputs.write_text(json.dumps(_inputs(patch), indent=1, default=str))
    return cols


def load(patch: str = "centred") -> pd.DataFrame:
    """A patch's cached table; StaleBuild if the build, the raw files or its centre changed since it was made."""
    path, inputs = paths(patch)
    rebuild = f"rebuild with `python -m flytrap.connectome.columns {patch}`"
    if not path.exists() or not inputs.exists():
        raise StaleBuild(f"{path.name} not built; {rebuild}")
    recorded, current = json.loads(inputs.read_text()), json.loads(json.dumps(_inputs(patch), default=str))
    changed = sorted(k for k in set(recorded) | set(current) if recorded.get(k) != current.get(k))
    if changed:
        raise StaleBuild(f"{', '.join(changed)} changed since {path.name} was built; {rebuild}")
    return pd.read_parquet(path)


if __name__ == "__main__":
    import sys
    print(summary(build(sys.argv[1] if len(sys.argv) > 1 else "centred")).to_string())
