"""The nose: Hallem rates -> per-glomerulus ORN rates, with the declared co-expression rule."""
import pandas as pd
import pytest

from flytrap.stimuli import nose

TABLE = pd.DataFrame([
    # receptor, glomerulus, odorant, name, spontaneous, evoked change
    ("OrA", "G1", "K1", "odour one", 10.0, 50.0),
    ("OrB", "G2", "K1", "odour one", 5.0, -20.0),       # inhibited below zero -> floored
    ("OrC", "G1+G2", "K1", "odour one", 25.0, 7.0),     # co-expressed in both glomeruli
], columns=["receptor", "glomerulus", "odorant", "name", "spontaneous_hz", "evoked_delta_hz"])


def test_spontaneous_uses_the_single_glomerulus_receptor():
    assert nose.orn_rates(None, TABLE) == {"G1": 10.0, "G2": 5.0}


def test_odour_adds_all_receptors_and_floors_at_zero():
    rates = nose.orn_rates("odour one", TABLE)
    assert rates["G1"] == pytest.approx(10.0 + 50.0 + 7.0)
    assert rates["G2"] == 0.0            # 5 - 20 + 7 = -8 -> 0


def test_unknown_odorant_fails_loudly():
    with pytest.raises(KeyError):
        nose.orn_rates("not an odour", TABLE)


def test_uncovered_glomeruli_are_listed_and_not_driven():
    neurons = pd.DataFrame({"type": ["ORN_G1", "ORN_G2", "ORN_G3", "ORN_G3", "PN_G1", None]})
    assert nose.uncovered_glomeruli(neurons, TABLE) == ["G3"]
    assert set(nose.orn_types(nose.orn_rates(None, TABLE))) == {"ORN_G1", "ORN_G2"}
