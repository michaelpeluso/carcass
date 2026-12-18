"""conditions: baseline + exactly one change, as pure transforms of the neuron and edge tables."""
import numpy as np
import pandas as pd
import pytest

from flytrap.connectome import populations
from flytrap.core import params


@pytest.fixture
def tables(monkeypatch):
    # 0 F cell, 1 vAB3, 2 mAL, 3-4 P1, 5 song neuron
    neurons = pd.DataFrame({"idx": range(6), "sign": [-1, -1, -1, 1, 1, 1], "fast": [True] * 6})
    edges = pd.DataFrame({"pre_idx": [0, 1, 2, 2, 3, 4], "post_idx": [1, 3, 3, 4, 5, 5],
                          "weight": [3, 4, 5, 6, 7, 8]})
    fake = {"f_cells_fore": [0], "vab3": [1], "an09b017": [1, 5], "mal": [2], "p1": [3, 4], "or67d_orn": [0],
            "gr32a_grn": [0], "antenna": [0, 1]}
    monkeypatch.setattr(populations, "_resolved",
                        lambda: {k: {"role": "interneuron", "idx": v, "sides": [None] * len(v)} for k, v in fake.items()})
    return neurons, edges


def cond(name):
    from flytrap.conditions import CONDITIONS
    return CONDITIONS.get(name)


def test_baseline_is_identity(tables):
    neurons, edges = tables
    out = cond("baseline").apply(neurons, edges)
    pd.testing.assert_frame_equal(out.neurons, neurons)
    pd.testing.assert_frame_equal(out.edges, edges)
    assert out.silenced.size == 0


def test_lesion_silences_population(tables):
    out = cond("lesion:mal").apply(*tables)
    assert out.silenced.tolist() == [2]
    pd.testing.assert_frame_equal(out.edges, tables[1])


def test_four_lesions_are_registered():
    from flytrap.conditions import CONDITIONS
    assert {"lesion:p1", "lesion:mal", "lesion:or67d_orn", "lesion:gr32a_grn"} <= set(CONDITIONS.names())


def test_antenna_lesion_silences_the_antenna_population(tables):
    # DEC-045: antennaectomy silences every antennal-nerve sensory neuron (here cells 0 and 1); tables unchanged
    out = cond("lesion:antenna").apply(*tables)
    assert out.silenced.tolist() == [0, 1]
    assert out.log["silenced"] == "antenna"
    pd.testing.assert_frame_equal(out.edges, tables[1])


def test_apply_does_not_mutate_inputs(tables):
    neurons, edges = tables
    before_n, before_e = neurons.copy(), edges.copy()
    cond("edge_gain:mal->p1").apply(neurons, edges, value=0.5)
    cond("sign_excitatory:f_cells_fore+vab3").apply(neurons, edges)
    cond("shuffled_wiring").apply(neurons, edges, value=1)
    pd.testing.assert_frame_equal(neurons, before_n)
    pd.testing.assert_frame_equal(edges, before_e)


def test_shuffled_wiring_preserves_counts_weights_and_signs_and_is_seeded(tables):
    neurons, edges = tables
    a = cond("shuffled_wiring").apply(neurons, edges, value=1)
    b = cond("shuffled_wiring").apply(neurons, edges, value=1)
    c = cond("shuffled_wiring").apply(neurons, edges, value=2)
    assert len(a.edges) == len(edges)
    assert sorted(a.edges["weight"]) == sorted(edges["weight"])
    assert (a.edges[["pre_idx", "post_idx"]].to_numpy() == edges[["pre_idx", "post_idx"]].to_numpy()).all()
    pd.testing.assert_frame_equal(a.neurons, neurons)
    pd.testing.assert_frame_equal(a.edges, b.edges)
    assert not (a.edges["weight"].to_numpy() == c.edges["weight"].to_numpy()).all()
    assert not (a.edges["weight"].to_numpy() == edges["weight"].to_numpy()).all()


def test_shuffled_wiring_needs_a_seed(tables):
    with pytest.raises(ValueError, match="seed"):
        cond("shuffled_wiring").apply(*tables)


def test_edge_gain_scales_only_mal_to_p1_edges(tables):
    out = cond("edge_gain:mal->p1").apply(*tables, value=0.5)
    assert out.edges["weight"].tolist() == [3, 4, 2.5, 3.0, 7, 8]
    assert out.log["edges_changed"] == 2


def test_edge_gain_leaves_mal_edges_to_other_targets(tables):
    neurons, edges = tables
    with_other = pd.concat([edges, pd.DataFrame({"pre_idx": [2], "post_idx": [5], "weight": [9]})], ignore_index=True)
    out = cond("edge_gain:mal->p1").apply(neurons, with_other, value=0.5)
    assert out.edges["weight"].tolist() == [3, 4, 2.5, 3.0, 7, 8, 9]


def test_edge_gain_without_matching_edges_raises(tables):
    neurons, edges = tables
    no_mal = edges[edges["pre_idx"] != 2].reset_index(drop=True)
    with pytest.raises(ValueError, match="no inhibitory edge"):
        cond("edge_gain:mal->p1").apply(neurons, no_mal, value=0.5)


def test_edge_gain_skips_excitatory_presynaptic_neurons(tables):
    """C4a puts the gain on mAL-to-P1 inhibition only; an excitatory mAL neuron's synapses keep their weight."""
    neurons, edges = tables
    excitatory_mal = neurons.assign(sign=[-1, -1, 1, 1, 1, 1])
    with pytest.raises(ValueError, match="no inhibitory edge"):
        cond("edge_gain:mal->p1").apply(excitatory_mal, edges, value=0.5)


def test_edge_gain_null_ledger_value_raises_unset(tables):
    with pytest.raises(params.UnsetParameter):
        cond("edge_gain:mal->p1").apply(*tables)


def test_value_is_resolved_without_building(tables):
    with pytest.raises(params.UnsetParameter):
        cond("edge_gain:mal->p1").resolve(None)
    assert cond("edge_gain:mal->p1").resolve(0.5) == 0.5


def test_sign_override_sets_only_named_populations(tables):
    out = cond("sign_excitatory:f_cells_fore+vab3").apply(*tables)
    assert out.neurons["sign"].tolist() == [1, 1, -1, 1, 1, 1]


def test_an09b017_sign_override_covers_the_whole_type(tables):
    # DEC-044: the whole AN09B017 type (here cells 1 and 5) made excitatory with the F cells; edges untouched
    neurons, edges = tables
    neurons = neurons.assign(sign=[-1, -1, -1, 1, 1, -1])
    out = cond("sign_excitatory:f_cells_fore+an09b017").apply(neurons, edges)
    assert out.neurons["sign"].tolist() == [1, 1, -1, 1, 1, 1]
    assert out.log["n_neurons"] == 3
    pd.testing.assert_frame_equal(out.edges, edges)


def test_weight_scale_ratio_is_relative_to_the_baseline_weight(tables):
    out = cond("weight_scale").apply(*tables, value=0.2)
    ratio = 0.2 / params.get("malecns_calibration.w_syn_malecns")
    assert np.allclose(out.edges["weight"].to_numpy(), tables[1]["weight"].to_numpy() * ratio)


def test_weight_scale_needs_an_explicit_weight(tables):
    """The baseline already runs at the MaleCNS weight (DEC-007), so a default would change nothing."""
    with pytest.raises(ValueError, match="weight"):
        cond("weight_scale").apply(*tables)


def test_every_condition_has_a_citation_and_logs_itself(tables):
    from flytrap.conditions import CONDITIONS
    for name in CONDITIONS.names():
        c = CONDITIONS.get(name)
        assert c.citation.strip()
        if c.ledger_value is None and name not in ("shuffled_wiring", "weight_scale", "gap_junctions:antennal_lobe",
                                                  "lesion:octopamine", "transmitter_gain:gaba"):
            assert c.apply(*tables).log["condition"] == name


@pytest.fixture
def lobe(monkeypatch):
    """A toy antennal lobe (as in tests/connectome/test_gap_junctions.py), its eLNs (8, 9) given directly; they are
    also its only cholinergic local neurons."""
    from flytrap.connectome import gap_junctions
    monkeypatch.setattr(gap_junctions, "eln_indices", lambda neurons, gt=None: np.array([8, 9]))
    monkeypatch.setattr(gap_junctions, "cholinergic_allns", lambda neurons, gt=None: np.array([8, 9]))
    types = ["ORN_DA1", "ORN_DA1", "DA1_lPN", "DA1_lPN", "ORN_VA1", "VA1_vPN", "ORN_VM6l", "VM6_adPN", "lLN1", "lLN2"]
    neurons = pd.DataFrame({"idx": range(10), "bodyId": np.arange(10) + 100, "type": types,
                            "class": ["ALRN"] * 2 + ["ALPN"] * 2 + ["ALRN", "ALPN", "ALRN", "ALPN", "ALLN", "ALLN"]})
    edges = pd.DataFrame([(0, 8, 3), (9, 5, 4), (8, 2, 7), (2, 8, 2), (8, 9, 5), (6, 7, 9), (9, 3, 1)],
                         columns=["pre_idx", "post_idx", "weight"])
    return neurons, edges


def test_gap_junctions_replace_the_chemical_eln_to_pn_synapses(lobe):
    neurons, edges = lobe
    out = cond("gap_junctions:antennal_lobe").apply(neurons, edges)
    kept = set(zip(out.edges.pre_idx, out.edges.post_idx))
    assert (8, 2) not in kept and (9, 5) not in kept and (9, 3) not in kept     # eLN -> uPN chemical: removed
    assert {(2, 8), (8, 9), (0, 8), (6, 7)} <= kept                            # the rest stays
    assert out.silenced.size == 0
    assert set(out.gap.cls) == {"eln_pn", "eln_eln", "pn_pn"}
    assert out.log["value"] == 0 and out.log["synapses_removed"] == 4 + 7 + 1
    assert out.log["condition"] == "gap_junctions:antennal_lobe"


def test_gap_junction_strength_follows_the_value(lobe):
    from flytrap.connectome import gap_junctions as gj
    passive = cond("gap_junctions:antennal_lobe").apply(*lobe)
    top = cond("gap_junctions:antennal_lobe").apply(*lobe, value=1)
    assert passive.log["k"] == pytest.approx(gj.solve(gj.pairs(*lobe, eln=np.array([8, 9])), gj.targets(0)))
    assert all(top.log["k"][c] > passive.log["k"][c] for c in gj.CLASSES)
    with pytest.raises(ValueError):
        cond("gap_junctions:antennal_lobe").apply(*lobe, value=0.5)


def test_other_conditions_carry_no_gap_table(tables):
    assert cond("baseline").apply(*tables).gap is None


@pytest.fixture
def transmitters():
    """0 octopamine (excitatory by vote), 1 octopamine (inhibitory by vote), 2 GABA (consensus), 3 GABA by vote,
    4 glutamate, 5 acetylcholine, 6 GABA by vote but excitatory (inhibitory share below the cut)."""
    neurons = pd.DataFrame({
        "idx": range(7), "sign": [1, -1, -1, -1, -1, 1, 1], "fast": [True] * 7,
        "consensus_nt": ["octopamine", "octopamine", "gaba", "unclear", "glutamate", "acetylcholine", "unclear"],
        "sign_source": ["vote", "vote", "consensus", "vote", "consensus", "consensus", "vote"],
        "nt_vote": ["acetylcholine", "gaba", "gaba", "gaba", "glutamate", "acetylcholine", "gaba"]})
    edges = pd.DataFrame({"pre_idx": [0, 1, 2, 3, 4, 5, 6], "post_idx": [5, 5, 5, 5, 5, 0, 5],
                          "weight": [10, 20, 30, 40, 50, 60, 70]})
    return neurons, edges


def test_octopamine_loss_silences_every_octopaminergic_neuron(transmitters):
    out = cond("lesion:octopamine").apply(*transmitters)
    assert out.silenced.tolist() == [0, 1]
    assert out.log["n_silenced"] == 2 and out.log["silenced"] == "consensus transmitter octopamine"
    pd.testing.assert_frame_equal(out.edges, transmitters[1])


def test_gaba_gain_scales_only_gabaergic_inhibition(transmitters):
    gain = params.get("ethanol.gaba_gain_points")[0]
    out = cond("transmitter_gain:gaba").apply(*transmitters, value=gain)
    assert out.edges["weight"].tolist() == [10, 20, 30 * gain, 40 * gain, 50, 60, 70]
    assert out.log["gain"] == gain and out.log["n_neurons"] == 2 and out.log["synapses_scaled"] == 70


def test_gaba_gain_accepts_only_the_ledger_points(transmitters):
    with pytest.raises(ValueError, match="ethanol.gaba_gain_points"):
        cond("transmitter_gain:gaba").apply(*transmitters, value=0.5)
    with pytest.raises(ValueError):
        cond("transmitter_gain:gaba").apply(*transmitters)


@pytest.fixture
def cva_tables(monkeypatch):
    # 0 AL-AST1 (+), 1 DC1 (+), 2 lvPN (+), 3 pIP-e (+), 4 pC1x_c (+), 5 LC1 (-), 6 P1 (+), 7 other (+)
    neurons = pd.DataFrame({"idx": range(8), "sign": [1, 1, 1, 1, 1, -1, 1, 1], "fast": [True] * 8})
    edges = pd.DataFrame({"pre_idx": [0, 1, 2, 5, 0, 7], "post_idx": [3, 3, 4, 6, 7, 3],
                          "weight": [10, 20, 30, 40, 50, 60]})
    fake = {"al_ast1": [0], "dc1_cva": [1], "lvpn": [2], "pip_e_song": [3], "pc1x_c": [4], "lc1": [5], "p1": [6]}
    monkeypatch.setattr(populations, "_resolved",
                        lambda: {k: {"role": "interneuron", "idx": v, "sides": [None] * len(v)} for k, v in fake.items()})
    return neurons, edges


def test_edge_gain_exc_scales_only_listed_pairs(cva_tables):
    out = cond("edge_gain_exc:cva_bypass").apply(*cva_tables, value=0.5)
    assert out.edges["weight"].tolist() == [5, 10, 15, 40, 50, 60]
    assert out.log["gain"] == 0.5


def test_edge_gain_exc_skips_inhibitory_presynaptic_neurons(cva_tables):
    neurons, edges = cva_tables
    neurons = neurons.assign(sign=[1, -1, 1, 1, 1, -1, 1, 1])        # DC1 made inhibitory: its edge is left alone
    edges = pd.concat([edges, pd.DataFrame({"pre_idx": [0], "post_idx": [3], "weight": [2]})], ignore_index=True)
    with pytest.raises(ValueError, match="dc1_cva"):
        cond("edge_gain_exc:cva_bypass").apply(neurons, edges, value=0.5)


def test_edge_gain_exc_raises_on_a_pair_without_edges(cva_tables):
    neurons, edges = cva_tables
    with pytest.raises(ValueError, match="lvpn"):
        cond("edge_gain_exc:cva_bypass").apply(neurons, edges[edges["pre_idx"] != 2], value=0.5)


def test_lc1_gain_scales_lc1_to_p1(cva_tables):
    out = cond("edge_gain:lc1->p1").apply(*cva_tables, value=2.0)
    assert out.edges["weight"].tolist() == [10, 20, 30, 80, 50, 60]
