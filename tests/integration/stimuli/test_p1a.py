"""The P1a population on the real tables (DEC-043): 12 pC1 cells of three types, six per side, all inside p1."""
from flytrap.connectome import populations


def test_p1a_is_twelve_pc1_cells_six_per_side(neurons):
    idx = populations.indices("p1a", neurons=neurons)
    cells = neurons.loc[neurons.idx.isin(idx)]
    assert len(cells) == 12
    assert cells.groupby("type").size().to_dict() == {"pC1_12b": 4, "pC1_4a": 6, "pC1_4b": 2}
    assert cells["somaSide"].value_counts().to_dict() == {"L": 6, "R": 6}
    assert set(idx) <= set(populations.indices("p1", neurons=neurons))
