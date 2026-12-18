"""Population selectors: compartment parsing and the sensory-role check."""
import pandas as pd
import pytest

from flytrap.connectome import populations


def test_compartment_parsed_from_instance():
    assert populations.compartment("MBON01(y5B'2a)_L") == "y5B'2a"
    assert populations.compartment("PPL106_R") is None


TASTE = {  # GRN populations by molecular identity (Tastekin et al. 2026)
    "sugar_grn": {"LB3b", "LB3c"},
    "sugar_grn_all": {"LB3b", "LB3c", "PhG1a", "PhG1b", "PhG1c", "LgLG3", "LgLG4", "WG2"},
    "water_grn": {"LB3a"},
    "salt_high_grn": {"LB3d"},
    "bitter_grn": {"LB1a", "LB1b", "LB1c", "LB1d"},
    "lb1e": {"LB1e"},
}


def test_taste_populations_name_the_published_types():
    spec = populations.spec()
    for name, types in TASTE.items():
        assert spec[name]["role"] == "sensory"
        assert set(spec[name]["type"]) == types, name


def test_broad_families_keep_their_old_definitions():
    """lb3_family and lb1_family keep the FlyWire family definitions the engine benchmarks use."""
    spec = populations.spec()
    assert spec["lb3_family"]["flywireType"] == ["LB3"]
    assert spec["lb1_family"]["flywireType_regex"] == "^LB1"


@pytest.fixture(scope="module")
def built_neurons():
    from flytrap.connectome.build import NEURONS
    if not NEURONS.exists():
        pytest.skip("connectome not built (data/ is local)")
    return pd.read_parquet(NEURONS)


def test_taste_populations_resolve_to_those_types_and_are_sensory(built_neurons):
    resolved = populations.resolve(built_neurons)
    for name, types in TASTE.items():
        rows = built_neurons.iloc[resolved[name]["idx"]]
        assert len(rows) > 0 and set(rows.type) == types, name
        assert rows.superclass.isin(populations.SENSORY_SUPERCLASSES).all(), name


def test_taste_types_agree_with_the_gustatory_connectome_table(built_neurons):
    """At least 95% of the paper's maleCNS GRNs of each class carry the same MaleCNS type."""
    from flytrap.core import literature
    if not literature.available("tastekin2026_grns"):
        pytest.skip("Tastekin et al. 2026 GRN table not in docs/papers (local only)")
    grns = pd.read_excel(literature.path("tastekin2026_grns"), sheet_name="GRNs")
    grns = grns[grns.Connectome == "maleCNS"]
    label = grns.Subtype.where(grns.Subtype.astype(str).str.strip() != "-", grns.Type).astype(str)
    ours = grns.Body_ID.map(built_neurons.set_index("bodyId").type)
    for t in set().union(*TASTE.values()):
        paper = label == t
        assert paper.any(), t
        assert (ours[paper] == t).mean() >= 0.95, t


def test_sensory_role_must_resolve_to_sensory_neurons(monkeypatch):
    neurons = pd.DataFrame({"idx": [0], "bodyId": [1], "type": ["L1"], "class": [None],
                            "superclass": ["ol_intrinsic"], "flywireType": [None],
                            "instance": ["L1_R"], "somaSide": ["R"], "rootSide": [None]})
    monkeypatch.setattr(populations, "spec", lambda: {"bad": {"role": "sensory", "type": ["L1"]}})
    with pytest.raises(ValueError, match="declared sensory"):
        populations.resolve(neurons)


# --- guards (2026-10-20 review) -------------------------------------------------------------------

def _neurons():
    return pd.DataFrame({"idx": [0, 1, 2, 3], "bodyId": [10, 11, 12, 13],
                         "type": ["MN9", "MN9", "ORN_DA1", "ORN_DA1"], "class": [None] * 4,
                         "superclass": ["vnc_motor", "vnc_motor", "cb_sensory", "cb_sensory"],
                         "flywireType": [None] * 4, "instance": ["MN9_L", "MN9_R", "ORN_DA1_L", "ORN_DA1"],
                         "somaSide": ["L", "R", None, None], "rootSide": [None, None, "unknown", None]})


def test_unknown_selector_key_is_refused():
    with pytest.raises(ValueError, match="unknown selector key 'types'"):
        populations.select(_neurons(), {"role": "motor", "types": ["MN9"]})


def test_population_resolving_to_no_neuron_is_refused(monkeypatch):
    monkeypatch.setattr(populations, "spec", lambda: {"typo": {"role": "motor", "type": ["MN99"]}})
    with pytest.raises(ValueError, match="typo resolves to no neuron"):
        populations.resolve(_neurons())


def test_unknown_side_falls_back_to_the_instance_suffix():
    sides = populations.side(_neurons())
    assert list(sides[:3]) == ["L", "R", "L"] and pd.isna(sides[3])


def test_side_filter_needs_no_neuron_table(monkeypatch):
    monkeypatch.setattr(populations, "spec", lambda: {"mn9": {"role": "motor", "type": ["MN9"]}})
    monkeypatch.setattr(populations, "_resolved", lambda: populations.resolve(_neurons()))
    assert list(populations.indices("mn9", "R")) == [1]


def test_unknown_population_lists_known_names(monkeypatch):
    monkeypatch.setattr(populations, "_resolved", lambda: {"mn9": {}, "orn": {}})
    with pytest.raises(KeyError, match="mn9"):
        populations.indices("nope")


def test_load_returns_copies(monkeypatch):
    monkeypatch.setattr(populations, "spec", lambda: {"mn9": {"role": "motor", "type": ["MN9"]}})
    cached = populations.resolve(_neurons())
    monkeypatch.setattr(populations, "_resolved", lambda: cached)
    populations.load()["mn9"]["idx"].append(99)
    assert populations.load()["mn9"]["idx"] == [0, 1]


def test_duplicate_population_name_is_refused(monkeypatch, tmp_path):
    spec = tmp_path / "populations.yaml"
    spec.write_text("populations:\n  mn9: {role: motor, type: [MN9]}\n  mn9: {role: motor, type: [MN8]}\n",
                    encoding="utf-8")
    monkeypatch.setattr(populations, "SPEC", spec)
    populations.spec.cache_clear()
    with pytest.raises(ValueError, match="duplicate key 'mn9'"):
        populations.spec()
    monkeypatch.undo()
    populations.spec.cache_clear()


def test_resolved_file_is_refreshed_when_the_neuron_table_changes(monkeypatch, tmp_path):
    spec = tmp_path / "populations.yaml"
    spec.write_text("populations:\n  mn9: {role: motor, type: [MN9]}\n", encoding="utf-8")
    table = tmp_path / "neurons.parquet"
    monkeypatch.setattr(populations, "SPEC", spec)
    monkeypatch.setattr(populations, "NEURONS", table)
    monkeypatch.setattr(populations, "RESOLVED", tmp_path / "populations.json")
    populations.spec.cache_clear()
    _neurons().to_parquet(table)
    assert populations.load()["mn9"]["n"] == 2
    _neurons().iloc[:1].to_parquet(table)            # a rebuild with one MN9 fewer
    assert populations.load()["mn9"]["n"] == 1
    monkeypatch.undo()
    populations.spec.cache_clear()
