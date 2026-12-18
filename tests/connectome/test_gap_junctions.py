"""The antennal-lobe gap-junction pair rule and conductance solve (scaffold C11a), on a toy lobe."""
import numpy as np
import pandas as pd
import pytest

from flytrap.connectome import gap_junctions as gj
from flytrap.core import params

#            0         1          2          3          4         5         6           7          8      9
TYPES = ["ORN_DA1", "ORN_DA1", "DA1_lPN", "DA1_lPN", "ORN_VA1", "VA1_vPN", "ORN_VM6l", "VM6_adPN", "lLN1", "lLN2"]
CLASS = ["ALRN"] * 2 + ["ALPN"] * 2 + ["ALRN", "ALPN", "ALRN", "ALPN", "ALLN", "ALLN"]
ELN = np.array([8, 9])
NT = [None] * 8 + ["acetylcholine"] * 2           # the two local neurons are cholinergic (C11's removal rule reads it)


def lobe(extra=()):
    neurons = pd.DataFrame({"idx": np.arange(10), "bodyId": np.arange(10) + 100, "type": TYPES, "class": CLASS,
                            "consensus_nt": NT, "nt_vote": NT})
    rows = [(0, 8, 3),      # DA1 ORN -> eLN 8: eLN 8 reaches DA1
            (9, 5, 4),      # eLN 9 -> VA1 PN: eLN 9 reaches VA1 (chemical eLN -> uPN, removed)
            (8, 2, 7),      # eLN 8 -> DA1 PN (removed)
            (2, 8, 2),      # PN -> eLN: kept
            (8, 9, 5),      # eLN -> eLN: kept
            (6, 7, 9),      # VM6 ORN -> VM6 PN: no eLN involved
            *extra]
    edges = pd.DataFrame(rows, columns=["pre_idx", "post_idx", "weight"])
    return neurons, edges


def test_orn_glomeruli_fold_vm6_subtypes():
    neurons, _ = lobe()
    assert gj.glomerulus_of_orns(neurons).to_dict() == {0: "DA1", 1: "DA1", 4: "VA1", 6: "VM6"}
    assert gj.uniglomerular_pns(neurons).to_dict() == {2: "DA1", 3: "DA1", 5: "VA1", 7: "VM6"}


def test_an_eln_couples_to_every_pn_of_each_glomerulus_it_touches():
    neurons, edges = lobe()
    p = gj.pairs(neurons, edges, eln=ELN)
    assert p.eln_pn.tolist() == [[8, 2], [8, 3], [9, 5]]
    assert p.eln_eln.tolist() == []                    # no shared glomerulus yet
    assert p.pn_pn.tolist() == [[2, 3]]                # sister PNs of DA1 (VA1 and VM6 have one PN)


def test_elns_sharing_a_glomerulus_are_coupled():
    neurons, edges = lobe(extra=[(9, 3, 1)])           # eLN 9 now also reaches DA1
    p = gj.pairs(neurons, edges, eln=ELN)
    assert p.eln_eln.tolist() == [[8, 9]]
    assert [9, 2] in p.eln_pn.tolist() and [9, 3] in p.eln_pn.tolist()


def ledger(monkeypatch, **values):
    real = params.get
    names = {f"gap_junctions.{k}": v for k, v in values.items()}
    monkeypatch.setattr(gj.params, "get", lambda name: names[name] if name in names else real(name))


def test_only_chemical_eln_to_uniglomerular_pn_synapses_are_removed(monkeypatch):
    ledger(monkeypatch, chemical_removed=["eln_to_uniglomerular_pn"])
    neurons, edges = lobe()
    p = gj.pairs(neurons, edges, eln=ELN)
    removed = edges[p.removed][["pre_idx", "post_idx"]].values.tolist()
    assert removed == [[9, 5], [8, 2]]


def test_every_cholinergic_alln_loses_its_chemical_synapses_onto_uniglomerular_pns(monkeypatch):
    """C11 under DEC-032: the removal covers every cholinergic ALLN; the coupling stays on the eLN set."""
    ledger(monkeypatch, chemical_removed=["cholinergic_alln_to_uniglomerular_pn"])
    neurons, edges = lobe(extra=[(10, 3, 6), (10, 8, 2)])       # LN 10: cholinergic, not an eLN
    neurons = pd.concat([neurons, pd.DataFrame({"idx": [10], "bodyId": [110], "type": ["v2LN4"],
                                                "class": ["ALLN"], "consensus_nt": ["acetylcholine"],
                                                "nt_vote": ["acetylcholine"]})], ignore_index=True)
    p = gj.pairs(neurons, edges, eln=ELN, cholinergic=np.array([8, 9, 10]))
    removed = edges[p.removed][["pre_idx", "post_idx"]].values.tolist()
    assert removed == [[9, 5], [8, 2], [10, 3]]                 # LN 10 -> eLN 8 is kept (not onto a PN)
    assert 10 not in np.concatenate([p.of(c).ravel() for c in gj.CLASSES])


def test_cholinergic_allns_read_ground_truth_then_consensus_then_vote():
    neurons = pd.DataFrame({"idx": np.arange(7), "class": ["ALLN"] * 6 + ["ALPN"],
                            "consensus_nt": ["gaba", "acetylcholine", "unclear", None, "acetylcholine",
                                             "octopamine", "acetylcholine"],
                            "nt_vote": ["acetylcholine", "gaba", "acetylcholine", "acetylcholine", "acetylcholine",
                                        "acetylcholine", "acetylcholine"]})
    gt = pd.Series(["acetylcholine", "", "", "", "gaba", "", ""])
    # 0 ground truth wins over consensus; 1 consensus wins over the vote; 2, 3 the vote where the consensus is
    # unclear or missing; 4 ground-truth GABA is out; 5 octopamine is out; 6 is not a local neuron
    assert gj.cholinergic_allns(neurons, gt).tolist() == [0, 1, 2, 3]


def test_an_unimplemented_removal_rule_is_refused(monkeypatch):
    ledger(monkeypatch, chemical_removed=["something_else"])
    neurons, edges = lobe()
    with pytest.raises(ValueError, match="chemical_removed"):
        gj.pairs(neurons, edges, eln=ELN, cholinergic=ELN)


def toy_pairs():
    neurons, edges = lobe(extra=[(9, 3, 1)])
    return gj.pairs(neurons, edges, eln=ELN)


def test_a_lone_pair_couples_as_k_over_one_plus_k():
    p = gj.Pairs(eln_pn=np.array([[0, 1]]), eln_eln=np.array([[2, 3]]), pn_pn=np.array([[4, 5]]),
                 removed=np.zeros(0, bool))
    m, pos = gj.steady_state({"eln_pn": 0.1, "eln_eln": 0.2, "pn_pn": 0.3}, p)
    cc = gj.coupling(m, pos)
    assert cc == pytest.approx({"eln_pn": 0.1 / 1.1, "eln_eln": 0.2 / 1.2, "pn_pn": 0.3 / 1.3})


def test_the_solve_meets_every_target():
    p = toy_pairs()
    target = {"eln_pn": 0.0022, "eln_eln": 0.025, "pn_pn": 0.0076}
    k = gj.solve(p, target)
    m, pos = gj.steady_state(k, p)
    assert gj.coupling(m, pos) == pytest.approx(target, rel=1e-9)
    assert all(v > 0 for v in k.values())


def test_targets_come_from_the_ledger():
    assert gj.targets(0) == {c: params.get(n) for c, n in gj.TARGETS.items()}
    assert gj.targets(1) == {c: params.sweep(n)[1] for c, n in gj.TARGETS.items()}
    with pytest.raises(ValueError):
        gj.targets(2)


def test_the_table_holds_each_pair_in_both_directions():
    p = toy_pairs()
    t = gj.table(p, {"eln_pn": 0.001, "eln_eln": 0.03, "pn_pn": 0.008})
    n_pairs = sum(len(p.of(c)) for c in gj.CLASSES)
    assert len(t) == 2 * n_pairs
    forward = set(zip(t.pre_idx, t.post_idx, t.k))
    assert all((b, a, k) in forward for a, b, k in forward)
    assert set(t.loc[t.cls == "pn_pn", "k"]) == {0.008}


def test_an_unimplemented_rule_is_refused(monkeypatch):
    real = params.get
    monkeypatch.setattr(gj.params, "get",
                        lambda name: "something_else" if name == "gap_junctions.pair_rule" else real(name))
    neurons, edges = lobe()
    with pytest.raises(ValueError, match="pair_rule"):
        gj.pairs(neurons, edges, eln=ELN)
