"""connectome.columns on the real tables (C15c, DEC-046): every flyvis output type but Tm28 is placed on both sides,
and the placement keeps the eye's front-back axis (Dombrovski et al. 2023's LC4 gradient)."""
import numpy as np
import pytest
from scipy.stats import spearmanr

from flytrap.connectome import columns, populations


@pytest.fixture(scope="module")
def cols():
    try:
        return columns.load()
    except columns.StaleBuild as err:
        pytest.skip(str(err))


def test_every_output_type_but_tm28_is_placed_on_both_sides(cols):
    summary = columns.summary(cols)
    assert set(summary["flyvis_type"]) == set(columns.FLYVIS_OUTPUTS) - {"Tm28"}
    assert set(summary["side"]) == {"L", "R"}
    assert (summary.groupby(["flyvis_type", "side"]).size() == 1).all()
    assert cols["placed_by"].notna().mean() > 0.99


def test_lc4_front_position_tracks_its_synapses_onto_dnp02_and_dnp11(cols, tables):
    """Frontal LC4 cells synapse more onto DNp02, which drives backward takeoffs from frontal looms (Dombrovski
    et al. 2023); front = hex1 - hex2 (the grid map of C15c; Nern et al. 2025's hex axes). LC4 is placed from the placed columnar cells."""
    neurons, edges = tables
    seeds = cols.dropna(subset=["hex1"])[["idx", "hex1", "hex2"]]
    lc4 = populations.indices("lc4", neurons=neurons)
    placed = columns.place(lc4, neurons, edges, seeds).dropna(subset=["hex1"])
    side = neurons["somaSide"].to_numpy()[placed["idx"].to_numpy()]
    front = (placed["hex1"] - placed["hex2"]).to_numpy()
    for dn, sign in (("DNp02", 1), ("DNp11", -1)):     # DNp11 (forward takeoffs) gets the rear LC4 cells
        target = np.flatnonzero(populations.select(neurons, {"type": [dn]}))
        onto = edges[edges["post_idx"].isin(target) & edges["pre_idx"].isin(placed["idx"])]
        syn = onto.groupby("pre_idx")["weight"].sum().reindex(placed["idx"], fill_value=0).to_numpy()
        for s in ("L", "R"):
            m = side == s
            rho = spearmanr(front[m], syn[m]).statistic
            assert sign * rho > 0.5, f"{dn} {s}: rho {rho:.2f}"
