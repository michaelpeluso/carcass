"""analysis.routes: which cell types drive a target population, from spikes and the wiring (ISS-011 traces)."""
import numpy as np
import pandas as pd

from flytrap.analysis import routes


def _tables():
    neurons = pd.DataFrame({"idx": [0, 1, 2, 3], "type": ["A", "B", "T", "U"], "sign": [1, -1, 1, 1]})
    edges = pd.DataFrame({"pre_idx": [0, 1, 0], "post_idx": [2, 2, 3], "weight": [2, 3, 7]})
    return neurons, edges


def test_drive_by_type_signs_and_sums():
    neurons, edges = _tables()
    out = routes.drive_by_type(neurons, edges, np.array([5.0, 1.0, 0.0, 0.0]), np.array([2]))
    assert list(out["type"]) == ["A", "B"]
    assert list(out["drive"]) == [10.0, -3.0]
    assert list(out["sign"]) == [1, -1]


def test_drive_by_type_ignores_other_targets():
    neurons, edges = _tables()
    out = routes.drive_by_type(neurons, edges, np.array([5.0, 1.0, 0.0, 0.0]), np.array([3]))
    assert list(out["type"]) == ["A"] and list(out["drive"]) == [35.0]


def test_highest_under_picks_highest():
    out = routes.highest_under({10: 5.0, 20: 30.0, 40: 36.0, 60: 50.0}, 36.0)
    assert out == {"rate": 40, "outcome": "chosen"}


def test_highest_under_none():
    assert routes.highest_under({10: 40.0, 20: 80.0}, 36.0) == {"rate": None, "outcome": "none_under"}


def test_highest_under_all():
    assert routes.highest_under({10: 1.0, 200: 30.0}, 36.0) == {"rate": 200, "outcome": "all_under"}


def test_highest_under_floor_excludes_silent_rates():
    """DEC-035: a rate counts only if DC1 responds (max cell >= floor, Kohl 2013's 4 Hz) and stays <= the ceiling."""
    out = routes.highest_under({40: 0.1, 50: 20.0, 55: 40.0}, 36.0, floor=4.0)
    assert out == {"rate": 50, "outcome": "chosen"}


def test_highest_under_floor_none_in_range():
    assert routes.highest_under({40: 0.1, 60: 58.0}, 36.0, floor=4.0) == {"rate": None, "outcome": "none_under"}
