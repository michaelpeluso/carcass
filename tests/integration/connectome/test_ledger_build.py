"""core + connectome: the built tables agree with the real ledger, and a ledger change is caught."""
import json

import numpy as np
import pytest

from flytrap import core
from flytrap.connectome import build
from flytrap.core import params


def test_built_tables_match_the_current_ledger(tables):
    neurons, edges = tables                      # build.load() ran its stale-build check
    assert len(neurons) and len(edges)


def test_changed_sign_ledger_makes_the_build_stale(tables, monkeypatch, tmp_path):
    ledger = tmp_path / "params.yaml"
    text = params.PARAMS_FILE.read_text(encoding="utf-8")
    assert "value: consensus_first" in text
    ledger.write_text(text.replace("value: consensus_first", "value: vote", 1), encoding="utf-8")
    monkeypatch.setattr(params, "PARAMS_FILE", ledger)
    core.reload()
    try:
        with pytest.raises(build.StaleBuild, match="signs.rule"):
            build.check_inputs(json.loads(build.REPORT.read_text()))
    finally:
        monkeypatch.undo()
        core.reload()


def test_signs_follow_the_ledger_rules(neurons):
    signed = neurons["n_pre_sites"] > 0
    no_fast = neurons["consensus_nt"].isin(params.get("signs.no_fast_transmission_nts"))
    assert (neurons["fast"] == ~no_fast).all()
    assert (neurons.loc[~signed, "sign"] == 0).all()
    if params.get("signs.rule") == "consensus_first":
        inh = signed & neurons["consensus_nt"].isin(params.get("signs.inhibitory_nts"))
        exc = signed & neurons["consensus_nt"].isin(params.get("signs.consensus_excitatory_nts"))
        assert (neurons.loc[inh, "sign"] == -1).all() and (neurons.loc[exc, "sign"] == 1).all()
        rest = signed & ~inh & ~exc
        assert (neurons.loc[rest, "sign"] == neurons.loc[rest, "sign_vote"]).all()


def test_edges_point_at_real_neurons(tables):
    neurons, edges = tables
    assert (neurons["idx"].to_numpy() == np.arange(len(neurons))).all()
    for col in ("pre_idx", "post_idx"):
        assert edges[col].min() >= 0 and edges[col].max() < len(neurons)
    assert (edges["weight"] > 0).all()


def test_edges_run_from_pre_to_post(tables):
    """Direction check: sensory neurons drive their relay and P1 drives the song neurons far more than the reverse
    (MaleCNS counts: M cells -> vAB3 1,349 vs 126; P1 -> pIP10/pMP2 3,306 vs 35). A pre/post swap fails here."""
    from flytrap.connectome import populations
    _, edges = tables

    def w(a, b):
        sel = edges.pre_idx.isin(populations.indices(a)) & edges.post_idx.isin(populations.indices(b))
        return int(edges.loc[sel, "weight"].sum())

    assert w("m_cells_fore", "vab3") > 5 * w("vab3", "m_cells_fore")
    assert w("p1", "song_dn") > 20 * w("song_dn", "p1")
