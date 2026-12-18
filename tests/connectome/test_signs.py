"""Sign rule D1b (scaffold B1): MaleCNS consensus transmitter first, D1's per-neuron vote otherwise."""
import numpy as np
import pandas as pd
import pytest

from flytrap.core import params
from flytrap.connectome.build import NTS, assign_signs


def counts(**by_nt):
    """One row of presynaptic-site counts per neuron, e.g. counts(gaba=[50, 49], acetylcholine=[50, 51])."""
    n = len(next(iter(by_nt.values())))
    out = np.zeros((n, len(NTS)), dtype=np.int64)
    for nt, values in by_nt.items():
        out[:, NTS.index(nt)] = values
    return out


def with_rule(monkeypatch, rule):
    original = params.get
    monkeypatch.setattr(params, "get", lambda name: rule if name == "signs.rule" else original(name))


def test_consensus_makes_a_split_type_consistent():
    """MBON05's case: two glutamatergic neurons straddle the 50% vote line."""
    c = counts(glutamate=[51, 49], acetylcholine=[49, 51])
    df = assign_signs(c, pd.Series(["glutamate", "glutamate"]))
    assert list(df.sign_vote) == [-1, 1]
    assert list(df.sign) == [-1, -1]
    assert list(df.sign_source) == ["consensus", "consensus"]


def test_consensus_acetylcholine_overrides_an_inhibitory_vote():
    df = assign_signs(counts(gaba=[80], acetylcholine=[20]), pd.Series(["acetylcholine"]))
    assert df.sign_vote[0] == -1 and df.sign[0] == 1


@pytest.mark.parametrize("label", ["unclear", "octopamine", "serotonin", "dopamine", None])
def test_other_consensus_labels_keep_the_vote(label):
    df = assign_signs(counts(gaba=[80], acetylcholine=[20]), pd.Series([label]))
    assert df.sign[0] == df.sign_vote[0] == -1 and df.sign_source[0] == "vote"


def test_neurons_without_presynaptic_sites_stay_unsigned():
    df = assign_signs(counts(gaba=[0]), pd.Series(["gaba"]))
    assert df.sign[0] == 0


def test_vote_rule_reproduces_d1(monkeypatch):
    with_rule(monkeypatch, "vote")
    c = counts(glutamate=[51, 49, 10], acetylcholine=[49, 51, 90])
    df = assign_signs(c, pd.Series(["glutamate", "glutamate", "gaba"]))
    assert (df.sign == df.sign_vote).all() and (df.sign_source == "vote").all()
    assert list(df.sign) == [-1, 1, 1]
