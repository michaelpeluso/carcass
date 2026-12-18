"""flytrap.app.circuit: the Circuit map page's reachability table, read from results/c0/reachability.json (Phase 0.3)."""
import json

from fastapi.testclient import TestClient

from flytrap.app import circuit, server
from flytrap.core.config import RESULTS


def test_rows_are_the_last_hop_of_every_source_target_pair():
    raw = json.loads((RESULTS / "c0" / "reachability.json").read_text())
    out = circuit.reachability()
    assert out["hops"] == raw["hops"] and out["n_null"] == raw["n_null"]
    expected = sum(len(s["targets"]) for edges in raw["results"].values() for s in edges.values())
    assert len(out["rows"]) == expected
    for row in out["rows"]:
        last = raw["results"][row["edges"]][row["source"]]["targets"][row["target"]][-1]
        assert row["hop"] == raw["hops"] == last["hop"]
        assert row["input_fraction"] == last["input_fraction"] and row["percentile"] == last["percentile_vs_null"]


def test_route_serves_it():
    client = TestClient(server.create_app())
    body = client.get("/api/reachability").json()
    assert {"edges", "source", "target", "input_fraction", "signed", "percentile"} <= set(body["rows"][0])
