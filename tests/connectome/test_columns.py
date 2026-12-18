"""connectome.columns: cells of flyvis output types placed in eye columns (C15c, DEC-046) on toy tables."""
import numpy as np
import pandas as pd
import pytest

from flytrap.connectome import columns
from flytrap.core import params


def toy():
    """Mi1 cells 0-2 labelled; T4a cell 3 (R) wired to Mi1 0 (3 synapses) and 1 (1 synapse), and to a left-side
    Mi1 (2) that must be ignored; TmY9b cell 4 with no labelled partner; Tm3 cell 5 labelled itself."""
    neurons = pd.DataFrame({"idx": np.arange(6), "bodyId": np.arange(6) + 10,
                            "type": ["Mi1", "Mi1", "Mi1", "T4a", "TmY9b", "Tm3"],
                            "somaSide": ["R", "R", "L", "R", "R", "L"]})
    annotations = pd.DataFrame({"bodyId": [10, 11, 12, 15], "assignedOlHex1": [10.0, 20.0, 5.0, 7.0],
                                "assignedOlHex2": [30.0, 10.0, 5.0, 8.0]})
    edges = pd.DataFrame({"pre_idx": [0, 3, 2], "post_idx": [3, 1, 3], "weight": [3, 1, 50]})
    return neurons, edges, annotations


def test_unlabelled_cells_take_the_weighted_mean_hex_of_same_side_labelled_partners():
    neurons, edges, annotations = toy()
    placed = columns.place(np.array([3, 4, 5]), neurons, edges, columns.labelled(neurons, annotations)).set_index("idx")
    assert placed.loc[3, ["hex1", "hex2"]].tolist() == [round((3 * 10 + 20) / 4), round((3 * 30 + 10) / 4)]
    assert placed.loc[3, "placed_by"] == "partners" and placed.loc[3, "partner_synapses"] == 4
    assert np.isnan(placed.loc[4, "hex1"]) and placed.loc[4, "placed_by"] is None
    assert placed.loc[5, ["hex1", "hex2"]].tolist() == [7.0, 8.0] and placed.loc[5, "placed_by"] == "label"


def test_malecns_types_map_to_flyvis_output_types():
    got = columns.flyvis_type_of(pd.Series(["TmY9a", "TmY9b", "T4a", "Mi1", "LC10a"]))
    assert got.iloc[:3].tolist() == ["TmY9", "TmY9", "T4a"] and got.iloc[3:].isna().all()
    assert len(columns.FLYVIS_OUTPUTS) == 34


def test_the_patch_centre_maps_to_flyvis_column_zero_and_the_grid_map_inverts():
    centre = params.get(columns.CENTRE)
    for side, name in columns.SIDES.items():
        c1, c2 = centre[name]
        u, v = columns.to_flyvis([c1], [c2], [side])
        assert (u[0], v[0]) == (0, 0)
        u0, v0 = 3, -2                                    # forward map: (hex1, hex2) = (-u, -u - v) + centre
        u, v = columns.to_flyvis([c1 - u0], [c2 - u0 - v0], [side])
        assert (u[0], v[0]) == (u0, v0)


def test_table_covers_only_flyvis_output_types():
    neurons, edges, annotations = toy()
    cols = columns.table(neurons, edges, annotations)
    assert cols["idx"].tolist() == [3, 4, 5]
    assert cols["flyvis_type"].tolist() == ["T4a", "TmY9", "Tm3"]
    assert cols["u"].isna().tolist() == [False, True, False]


def test_a_changed_input_makes_the_cache_stale(tmp_path, monkeypatch):
    monkeypatch.setattr(columns, "TABLE", tmp_path / "columns.parquet")
    monkeypatch.setattr(columns, "INPUTS", tmp_path / "columns.json")
    with pytest.raises(columns.StaleBuild, match="not built"):
        columns.load()
    pd.DataFrame({"idx": [1]}).to_parquet(columns.TABLE)
    monkeypatch.setattr(columns, "_inputs", lambda patch="centred": {"ledger": {"x": 1}})
    columns.INPUTS.write_text('{"ledger": {"x": 2}}')
    with pytest.raises(columns.StaleBuild, match="ledger"):
        columns.load()
    columns.INPUTS.write_text('{"ledger": {"x": 1}}')
    assert columns.load()["idx"].tolist() == [1]


def test_the_frontal_patch_has_its_own_centre_and_cache(monkeypatch):
    """C15d, DEC-048: the frontal scenes place cells around vision.patch_centre_hex_frontal, cached apart."""
    real = params.get
    frontal = {"left": [19, 18], "right": [19, 17]}
    monkeypatch.setattr(params, "get", lambda k: frontal if k == columns.CENTRES["frontal"] else real(k))
    for side, name in columns.SIDES.items():
        u, v = columns.to_flyvis([frontal[name][0]], [frontal[name][1]], [side], patch="frontal")
        assert (u[0], v[0]) == (0, 0)
    assert columns.paths("frontal")[0] != columns.paths("centred")[0]
    assert columns.paths("centred") == (columns.TABLE, columns.INPUTS)
