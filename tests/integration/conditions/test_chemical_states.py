"""The chemical-state conditions on the real MaleCNS tables (DEC-025; scaffolds C12, C13)."""
import pytest

from flytrap.conditions import CONDITIONS
from flytrap.core import params


def test_octopamine_loss_silences_the_101_octopaminergic_neurons(tables):
    neurons, edges = tables
    out = CONDITIONS.get("lesion:octopamine").apply(neurons, edges)
    assert out.log["n_silenced"] == 101
    assert set(neurons.loc[neurons.idx.isin(out.silenced), "consensus_nt"]) == {"octopamine"}


@pytest.mark.parametrize("gain", [params.get("ethanol.gaba_gain_points")[0], params.get("ethanol.gaba_gain_points")[-1]])
def test_gaba_gain_scales_only_gabaergic_inhibition(tables, gain):
    neurons, edges = tables
    out = CONDITIONS.get("transmitter_gain:gaba").apply(neurons, edges, value=gain)
    changed = out.edges.weight != edges.weight
    pre = neurons.set_index("idx").loc[edges.pre_idx[changed]]
    assert (pre.sign < 0).all()
    assert set(pre.consensus_nt.fillna("missing")) <= {"gaba", "unclear", "missing"}
    assert out.log["n_neurons"] == 22344
    assert (out.edges.weight[changed] == edges.weight[changed] * gain).all()
