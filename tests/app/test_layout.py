"""flytrap.app.layout: soma positions and courtship groups for the 3D brain (DEC-047)."""
import pytest

from flytrap.app import layout


@pytest.fixture(scope="module")
def lay():
    return layout.brain_layout()


def test_layout_has_positions_for_most_neurons(lay):
    assert len(lay["idx"]) > 140_000 and len(lay["xyz"]) == 3 * len(lay["idx"])
    assert max(abs(v) for v in lay["xyz"]) <= 1.0001


def test_layout_names_every_group(lay):
    assert set(lay["groups"]) == set(layout.GROUPS)
    assert all(lay["groups"][g] for g in ("p1", "song_dn", "mal", "f_cells_fore"))
    assert len(lay["group"]) == len(lay["nt"]) == len(lay["idx"])


def test_layout_side(lay):
    assert len(lay["side"]) == len(lay["idx"]) and set(lay["side"]) <= {"L", "R", "M", ""}
    assert {"L", "R"} <= set(lay["side"])


def test_brain_layout_unchanged_by_refactor(lay):
    assert len(lay["idx"]) == 140027 and lay["idx"][:3] == [0, 1, 2]
    assert lay["xyz"][:6] == pytest.approx([-0.11842013895511627, -0.10569529235363007, -0.02662607468664646,
                                            0.01834910362958908, -0.23085638880729675, -0.11833146959543228])


def _tbar_file(path):
    import pyarrow as pa
    schema = pa.schema([("body", pa.int64()), ("x", pa.float32()), ("y", pa.float32()), ("z", pa.float32())])
    rows = [(1, i, 0, 0) for i in range(5)] + [(2, 10 + i, 0, 0) for i in range(3)] + [(9, 20 + i, 0, 0) for i in range(2)]
    with pa.ipc.new_file(str(path), schema) as w:
        for part in (rows[:6], rows[6:]):
            w.write_batch(pa.record_batch([pa.array([r[k] for r in part], type=f.type) for k, f in enumerate(schema)],
                                          schema=schema))


def test_output_sites_filters_caps_and_handles_empty(tmp_path):
    path = tmp_path / "tbar.feather"
    _tbar_file(path)
    got = layout.output_sites(path, {"a": {1}, "b": {2, 9}, "c": {7}}, max_sites=4)
    assert got["a"].shape == (4, 3) and got["b"].shape == (4, 3) and got["c"].shape == (0, 3)
    assert set(got["a"][:, 0]) <= {0.0, 1.0, 2.0, 3.0, 4.0}
    assert set(got["b"][:, 0]) <= {10.0, 11.0, 12.0, 20.0, 21.0}
    again = layout.output_sites(path, {"a": {1}, "b": {2, 9}, "c": {7}}, max_sites=4)
    assert all((got[g] == again[g]).all() for g in got)


@pytest.mark.slow
def test_stage_points_sensory_from_tbars():
    pts = layout.stage_points(max_sites=6000)
    assert set(pts["groups"]) == {"f_cells_fore", "m_cells_fore", "gr32a_grn", "or67d_orn", "vab3", "mal", "p1",
                                  "song_dn"}
    for g in ("f_cells_fore", "m_cells_fore", "gr32a_grn", "or67d_orn"):
        assert 0 < len(pts["groups"][g]) <= 6000
    assert all(abs(p).max() <= 1.5 for p in pts["groups"].values())
    assert pts["cells"].shape[1] == 3 and abs(pts["cells"]).max() <= 1.0001
