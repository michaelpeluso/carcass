"""flytrap.app.server: the localhost API, with live runs replaced by stand-ins (DEC-047)."""
import pytest
from fastapi.testclient import TestClient

from flytrap.app import live, server


@pytest.fixture
def client(monkeypatch):
    calls = []
    monkeypatch.setattr(live, "encounter", lambda state, cues, seed: calls.append((state, cues, seed)) or
                        {"yes": 1.0, "seed": seed})
    c = TestClient(server.create_app())
    c.calls = calls
    return c


def test_off_grid_level_rejected(client):
    r = client.post("/api/encounter", json={"state": {}, "cues": {"f_cells_fore": 55.5}, "seed": 0})
    assert r.status_code == 422 and "courtship.f_cell_rate_hz" in r.text and not client.calls


def test_encounter_passes_a_validated_state(client):
    r = client.post("/api/encounter", json={"state": {"dopamine_gain": 0.138}, "cues": {"f_cells_fore": 81.0},
                                            "seed": 3})
    assert r.status_code == 200 and r.json()["seed"] == 3
    assert client.calls == [(live.State(dopamine_gain=0.138), {"f_cells_fore": 81.0}, 3)]


def test_quick_rate_empties_cache(monkeypatch):
    order = []
    monkeypatch.setattr(live.CACHE, "clear", lambda: order.append("clear"))

    class FakeCache(live.BrainCache):
        def get(self, state, cues, batch=1):
            order.append(("build", batch))
            raise RuntimeError("stop after the build call")
    monkeypatch.setattr(live, "BrainCache", FakeCache)
    with pytest.raises(RuntimeError):
        live.quick_rate(live.State(), {"f_cells_fore": 81.0}, n=32)
    assert order == ["clear", ("build", 32)]


def test_read_endpoints(client):
    assert client.get("/api/status").json()["engine"] in ("ready", "building", "offline")
    assert any(r["name"] == "dopamine.fitted_gain" and r["fitted"] for r in client.get("/api/ledger").json())
    assert client.get("/api/knobs").json()["cues"]
    assert client.get("/api/scaffolds").status_code == 200
    assert client.get("/api/saved").status_code == 200


def test_eye_endpoint_serves_saved_scenes_only(client):
    r = client.get("/api/eye/dot_right")
    assert r.status_code == 200 and r.json()["scene"] == "dot_right" and len(r.json()["eyes"]["right"]) == 100
    assert client.get("/api/eye/sunset").status_code == 404
    assert client.get("/api/eye/..%2Fsaved").status_code == 404


def test_literature_has_doi_links(client):
    lit = client.get("/api/literature").json()
    assert lit["kallman2015"]["url"] == "https://doi.org/10.7554/eLife.11188"
    assert lit["kallman2015"]["short"] == "Kallman et al. 2015"
    assert lit["koganezawa2010"]["short"] == "Koganezawa et al. 2010"
    assert all(v["url"] is None for v in lit.values() if not v["doi"])


def test_literature_has_ieee_parts(client):
    """Every catalogue entry parses into IEEE parts; long author lists are cut to 'et al.' (IEEE: more than six)."""
    lit = client.get("/api/literature").json()
    assert all(v["ieee"] and v["ieee"]["authors"] and v["ieee"]["title"] for v in lit.values())
    assert lit["kallman2015"]["ieee"] == {"authors": "B. R. Kallman, H. Kim, and K. Scott",
                                          "title": "Excitation and inhibition onto central courtship neurons biases "
                                                   "Drosophila mate choice",
                                          "venue": "eLife", "details": ", vol. 4, Art. no. e11188, 2015."}
    assert lit["shiu2024"]["ieee"]["authors"] == "P. K. Shiu et al."
    assert lit["shiu2024"]["ieee"]["details"] == ", vol. 634, pp. 210–219, 2024."


# Group C (2026-12-05): every course reading the study cites is a catalogue entry, appended after the papers so
# no existing [n] moves, with the short name the app's CiteText matches and an IEEE title that is not split.
COURSE_READINGS = {
    "marr1982": ("Marr 1982", "Vision: A computational investigation into the human representation and processing of "
                              "visual information"),
    "simon1996": ("Simon 1996", "The sciences of the artificial"),
    "newell1982": ("Newell 1982", "The knowledge level"),
    "rogers2014": ("Rogers and McClelland 2014", "Parallel distributed processing at 25: Further explorations in the "
                                                  "microstructure of cognition"),
    "thagard2005": ("Thagard 2005", "Mind: Introduction to cognitive science"),
    "markman1999": ("Markman 1999", "Knowledge representation"),
    "langley2009": ("Langley et al. 2009", "Cognitive architectures: Research issues and challenges"),
    "brooks1991": ("Brooks 1991", "Intelligence without representation"),
    "lecun2015": ("LeCun et al. 2015", "Deep learning"),
}


def test_course_readings_are_catalogued(client):
    lit = client.get("/api/literature").json()
    for key, (short, title) in COURSE_READINGS.items():
        assert lit[key]["short"] == short, key
        assert lit[key]["ieee"]["title"] == title, key
    assert list(lit)[0] == "shiu2024"
    assert list(lit)[-9:] == list(COURSE_READINGS)
    assert lit["bechtel1998"]["short"] == "Bechtel et al. 1998"

def test_saved_by_file(client):
    every = client.get("/api/saved").json()
    file = every[0]["file"]
    rows = client.get("/api/saved", params={"file": file}).json()
    assert rows and all(r["file"] == file for r in rows)
    assert len(rows) == sum(r["file"] == file for r in every)
    assert client.get("/api/saved", params={"file": "nope"}).status_code == 404


def test_manifest_route(client, tmp_path, monkeypatch):
    monkeypatch.setattr(live, "RUNS", tmp_path)
    (tmp_path / "20261127-120000-000001-encounter.json").write_text('{"kind": "encounter"}', encoding="utf-8")
    (tmp_path.parent / "secret.json").write_text("{}", encoding="utf-8")
    assert client.get("/api/manifest/20261127-120000-000001-encounter.json").json() == {"kind": "encounter"}
    assert client.get("/api/manifest/..%2Fsecret.json").status_code == 404
    assert client.get("/api/manifest/missing.json").status_code == 404
    assert client.get("/api/manifest/notes.txt").status_code == 404


def test_neuron_route(client):
    from flytrap.app import layout
    p1 = layout.brain_layout()["groups"]["p1"][0]
    n = client.get(f"/api/neuron/{p1}").json()
    assert n["idx"] == p1 and n["type"].startswith("pC1_") and n["fruDsx"] is not None   # MaleCNS names P1 pC1_* (Rubin 2025)
    assert set(n) == {"idx", "bodyId", "type", "instance", "superclass", "somaSide", "consensus_nt", "fruDsx",
                      "dimorphism", "synonyms", "hemibrainType", "statusLabel"}
    member = set().union(*map(set, layout.brain_layout()["groups"].values()))
    other = next(i for i in layout.brain_layout()["idx"] if i not in member)
    assert client.get(f"/api/neuron/{other}").json()["superclass"] is not None
    assert client.get("/api/neuron/999999999").status_code == 404
