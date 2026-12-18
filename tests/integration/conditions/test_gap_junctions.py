"""M1's antennal-lobe gap junctions on the real MaleCNS tables (scaffold C11a, ENG-GAP-01).

Lasting rules, not snapshots: the pair rule gives C11a's recorded counts, only eLN-to-uniglomerular-PN chemical
synapses are removed, the solve meets the ledger's targets at both values, and the engine's steady-state coupling
on the full network equals the targets (Yaksi & Wilson 2010's current-step protocol).
"""
import numpy as np
import pytest

from flytrap.conditions import CONDITIONS
from flytrap.connectome import gap_junctions as gj

V_REST = -52.0
BIAS_MV = 3.0


@pytest.fixture(scope="module")
def m1(tables):
    return CONDITIONS.get("gap_junctions:antennal_lobe").apply(*tables)


def test_pairs_match_c11a_and_every_cholinergic_alln_loses_its_pn_synapses(tables, m1):
    """Coupling on C11a's 47 eLNs; chemical removal from every cholinergic ALLN (C11b, DEC-032's review)."""
    neurons, edges = tables
    assert m1.log["pairs"] == {"eln_pn": 12592, "eln_eln": 1081, "pn_pn": 859}
    eln, upn = gj.eln_indices(neurons), gj.uniglomerular_pns(neurons).index
    cholinergic = gj.cholinergic_allns(neurons)
    assert len(eln) == 47 and len(upn) == 273
    assert set(eln) < set(cholinergic)                                          # the experimental eLNs are among them
    assert (neurons.set_index("idx").loc[cholinergic, "class"] == "ALLN").all()
    assert not (m1.edges.pre_idx.isin(cholinergic) & m1.edges.post_idx.isin(upn)).any()
    removed = edges.pre_idx.isin(cholinergic) & edges.post_idx.isin(upn)
    assert m1.log["connections_removed"] == removed.sum() and len(m1.edges) == len(edges) - removed.sum()
    assert m1.log["synapses_removed"] == edges.loc[removed, "weight"].sum()
    assert (m1.edges.pre_idx.isin(upn) & m1.edges.post_idx.isin(eln)).any()      # PN -> eLN chemical stays


@pytest.mark.parametrize("value", [0, 1])
def test_the_solve_meets_the_ledger_targets(tables, value):
    p = gj.pairs(*tables)
    k = gj.solve(p, gj.targets(value))
    m, pos = gj.steady_state(k, p)
    assert gj.coupling(m, pos) == pytest.approx(gj.targets(value), rel=1e-9)


def test_passive_conductances_match_the_c11a_check(m1):
    assert m1.log["k"] == pytest.approx({"eln_pn": 0.001085, "eln_eln": 0.032441, "pn_pn": 0.007995}, rel=1e-3)


@pytest.mark.slow
def test_engine_steady_state_coupling_equals_the_targets_on_the_full_network(tables, m1):
    """Inject a subthreshold step into each coupled cell in turn (one trial per cell) and record every other cell."""
    from flytrap.engine.backends import get_backend
    from flytrap.engine.batched import BatchedEngine

    neurons = m1.neurons
    gap = m1.gap
    first = {"eln_pn": gap.loc[gap.cls == "eln_pn"], "eln_eln": gap.loc[gap.cls == "eln_eln"],
             "pn_pn": gap.loc[gap.cls == "pn_pn"]}
    eln = set(gj.eln_indices(neurons).tolist())
    first["eln_pn"] = first["eln_pn"][first["eln_pn"].pre_idx.isin(eln)]      # Yaksi injected the eLN
    cells = np.unique(gap.pre_idx.to_numpy())
    dv = {}
    batch = 64
    backend = get_backend()
    engine = BatchedEngine(neurons, m1.edges, backend=backend, batch=batch, gap=gap)
    for start in range(0, len(cells), batch):
        chunk = cells[start:start + batch]
        bias = np.zeros((batch, len(neurons)))
        bias[np.arange(len(chunk)), chunk] = BIAS_MV
        engine.new_trial(0)
        engine.set_test_bias(bias)
        engine.run(300.0)
        v = backend.to_numpy(engine.v) - V_REST
        assert engine.spike_counts().sum() == 0, "the step must stay subthreshold everywhere"
        for row, cell in enumerate(chunk):
            dv[cell] = v[row]
    for cls, target in gj.targets(0).items():
        rows = first[cls]
        cc = np.array([dv[a][b] / dv[a][a] for a, b in zip(rows.pre_idx, rows.post_idx)])
        assert cc.mean() == pytest.approx(target, rel=1e-3), cls
