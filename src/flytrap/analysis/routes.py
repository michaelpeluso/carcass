"""Which cell types drive a target population: synaptic weight x presynaptic sign x extra presynaptic spikes, summed by
presynaptic type (the ISS-011 route traces). Reads tables and spike counts only; never runs a network."""
import numpy as np
import pandas as pd


def drive_by_type(neurons: pd.DataFrame, edges: pd.DataFrame, extra_spikes: np.ndarray,
                  target_idx: np.ndarray) -> pd.DataFrame:
    """Per presynaptic type, the summed drive into ``target_idx``: weight x pre sign x the pre neuron's extra spikes
    (case mean minus control mean, indexed by ``idx``). Columns type, sign, drive; sorted by |drive|, largest first."""
    into = edges[edges["post_idx"].isin(target_idx)]
    pre = neurons.set_index("idx").loc[into["pre_idx"], ["type", "sign"]].reset_index(drop=True)
    drive = into["weight"].to_numpy(dtype=float) * pre["sign"].to_numpy() * np.asarray(extra_spikes)[into["pre_idx"]]
    table = pre.assign(drive=drive).groupby(["type", "sign"], as_index=False)["drive"].sum()
    return table.reindex(table["drive"].abs().sort_values(ascending=False).index).reset_index(drop=True)


def highest_under(rates: dict, ceiling: float, floor: float | None = None) -> dict:
    """The highest drive rate whose measured value is <= ``ceiling`` and, if given, >= ``floor`` (the DC1 rule of
    DEC-035: per grid rate, the max over cells of each cell's mean rate; floor = DC1 responds). Outcome "chosen",
    "all_under" (every rate is; the top one is returned) or "none_under" (no rate is; rate None, so the caller stops
    rather than picking an end)."""
    under = [r for r, v in rates.items() if v <= ceiling and (floor is None or v >= floor)]
    if not under:
        return {"rate": None, "outcome": "none_under"}
    return {"rate": max(under), "outcome": "all_under" if len(under) == len(rates) else "chosen"}
