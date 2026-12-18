"""Pinned odour-response data: Hallem & Carlson 2006 via DoOR.data.

Files are fetched from the DoOR.data repository at a fixed commit (immutable), checksummed
(SHA-256 recorded on first fetch, verified after), and parsed into one table:

    receptor, glomerulus, odorant (InChIKey), name, spontaneous_hz, evoked_delta_hz

Hallem & Carlson 2006 (Cell 125:143) recorded single-sensillum responses of 24 odorant
receptors to ~110 odorants at 10^-2 dilution, in spikes/s. DoOR stores each receptor's
spontaneous firing rate in the row keyed "SFR" and the odour-evoked change in the other rows.
"""
import hashlib
import io
import json
from datetime import datetime, timezone

import pandas as pd
import requests

from flytrap.core.config import DATA

DOOR_COMMIT = "db323a496577c4b4a72b5c2fcd1859e07521ffb5"   # ropensci/DoOR.data, 2026-07-17
DOOR_BASE = f"https://raw.githubusercontent.com/ropensci/DoOR.data/{DOOR_COMMIT}/data"
DATASET = "Hallem.2006.EN"
ODOURS = DATA / "odours"
PROVENANCE = ODOURS / "provenance.json"
TABLE = ODOURS / "hallem2006.parquet"


def _get(name: str) -> bytes:
    path = ODOURS / "raw" / name
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        r = requests.get(f"{DOOR_BASE}/{name}", timeout=60)
        r.raise_for_status()
        path.write_bytes(r.content)
    return path.read_bytes()


def _read_csv(raw: bytes) -> pd.DataFrame:
    return pd.read_csv(io.BytesIO(raw), sep=";", na_values=["NA"], keep_default_na=False, index_col=0)


def build() -> pd.DataFrame:
    """Fetch (if needed), verify and parse Hallem 2006 into the long table; cache as parquet."""
    raws = {"door_mappings.csv": _get("door_mappings.csv")}
    mappings = _read_csv(raws["door_mappings.csv"])
    receptors = [r for r in mappings.receptor.dropna().unique() if r and r != "?"]
    rows = []
    for receptor in receptors:
        name = f"{receptor}.csv"
        try:
            raws[name] = _get(name)
        except requests.HTTPError:
            continue                          # receptor without a data file in DoOR
        d = _read_csv(raws[name])
        if DATASET not in d.columns or d[DATASET].notna().sum() == 0:
            continue
        sfr = d.loc[d.InChIKey == "SFR", DATASET]
        spontaneous = float(sfr.iloc[0]) if len(sfr) and pd.notna(sfr.iloc[0]) else None
        glom = mappings.loc[mappings.receptor == receptor, "glomerulus"].iloc[0]
        for _, r in d[(d.InChIKey != "SFR") & d[DATASET].notna()].iterrows():
            rows.append({"receptor": receptor, "glomerulus": glom, "odorant": r.InChIKey,
                         "name": r.Name, "spontaneous_hz": spontaneous,
                         "evoked_delta_hz": float(r[DATASET])})
    table = pd.DataFrame(rows)
    _check_provenance(raws)
    table.to_parquet(TABLE, index=False)
    return table


def _check_provenance(raws: dict) -> None:
    digests = {k: hashlib.sha256(v).hexdigest() for k, v in raws.items()}
    if PROVENANCE.exists():
        pinned = json.loads(PROVENANCE.read_text())["sha256"]
        changed = [k for k in pinned if k in digests and digests[k] != pinned[k]]
        if changed:
            raise RuntimeError(f"pinned odour files changed: {changed}")
        return
    PROVENANCE.write_text(json.dumps({
        "source": "ropensci/DoOR.data", "commit": DOOR_COMMIT, "dataset": DATASET,
        "reference": "Hallem EA, Carlson JR (2006) Coding of odors by a receptor repertoire. "
                     "Cell 125:143-160. doi:10.1016/j.cell.2006.01.050",
        "fetched_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "sha256": digests}, indent=2))


def load() -> pd.DataFrame:
    return pd.read_parquet(TABLE) if TABLE.exists() else build()
