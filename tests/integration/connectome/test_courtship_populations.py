"""core + connectome: the courtship cell groups (scaffold C1) resolve to the mapped MaleCNS counts.

Counts are the scaffold C1 mapping (Tastekin et al. 2026; Rubin et al. 2025; Berg et al. 2026).
"""
from flytrap.connectome import populations

EXPECTED = {
    "f_cells_fore": 65, "m_cells_fore": 71, "gr32a_grn": 10, "or67d_orn": 204,
    "vab3": 6, "an09b017": 14, "ppn1": 2, "mal": 98, "p1": 148, "pc1x": 8, "song_dn": 4,
    "wing_premotor": 33,            # 22 TN1a + 2 dPR1 + 9 vPR9
}
SENSORY = {"f_cells_fore", "m_cells_fore", "gr32a_grn", "or67d_orn"}


def test_courtship_groups_resolve_to_mapped_counts(neurons):
    resolved = populations.resolve(neurons)
    assert {name: resolved[name]["n"] for name in EXPECTED} == EXPECTED


def test_courtship_input_groups_are_sensory(neurons):
    resolved = populations.resolve(neurons)
    assert {n for n in EXPECTED if resolved[n]["role"] == "sensory"} == SENSORY


def test_p1_excludes_pc1x(neurons):
    types = populations.resolve(neurons)["p1"]["types"]
    assert types and not any(t.startswith("pC1x") for t in types)


def test_leg_cues_enter_through_the_foreleg_nerve(neurons):
    """Taps use the foreleg (Zhang et al. 2018), so every leg pheromone cue drives foreleg neurons only (scaffold C1)."""
    resolved = populations.resolve(neurons)
    for name in ("f_cells_fore", "m_cells_fore", "gr32a_grn"):
        nerves = neurons.loc[resolved[name]["idx"], "entryNerve"]
        assert nerves.astype(str).str.startswith("ProLN").all(), name


CVA_ROUTE = {"al_ast1": 3, "dc1_cva": 20, "lc1": 25, "da1_lpn": 13, "lvpn": 7, "pip_e_song": 13, "pc1x_c": 2}


def test_cva_route_populations(neurons):
    """The cell types on the cVA routes (ISS-011; Ruta 2010 DC1/LC1, Taisz 2023 lPN/lvPN, Cachero 2010 pIP-e) resolve
    to their MaleCNS counts and signs: LC1 inhibitory, every other group excitatory."""
    resolved = populations.resolve(neurons)
    assert {name: resolved[name]["n"] for name in CVA_ROUTE} == CVA_ROUTE
    for name in CVA_ROUTE:
        signs = set(neurons.loc[resolved[name]["idx"], "sign"])
        assert signs == ({-1} if name == "lc1" else {1}), name


def test_an09b017_is_the_whole_type_and_contains_vab3(neurons):
    """DEC-044: AN09B017a-g, two cells each (one per side), all glutamatergic; MaleCNS's vAB3 (e, f, g) inside it."""
    idx = populations.indices("an09b017", neurons=neurons)
    cells = neurons.loc[neurons.idx.isin(idx)]
    assert cells.groupby("type").size().to_dict() == {f"AN09B017{s}": 2 for s in "abcdefg"}
    assert set(cells["consensus_nt"]) == {"glutamate"}
    assert set(populations.indices("vab3", neurons=neurons)) <= set(idx)


def test_antenna_is_every_antennal_nerve_sensory_neuron(neurons):
    """DEC-045 (Clowney et al. 2015 Fig. 5D-F, antennaectomy): every central-brain sensory neuron entering through the
    antennal nerve, the cVA ORNs among them; the palp ORNs (maxillary-labial nerve) are kept."""
    idx = populations.indices("antenna", neurons=neurons)
    cells = neurons.loc[neurons.idx.isin(idx)]
    expected = neurons[(neurons.entryNerve == "AN") & (neurons.superclass == "cb_sensory")]
    assert set(idx) == set(expected.idx) and len(idx) == 3315
    assert set(populations.indices("or67d_orn", neurons=neurons)) <= set(idx)
    palp = neurons[neurons.type.astype(str).str.startswith("ORN_") & (neurons.entryNerve == "MxLbN")]
    assert len(palp) > 0 and not set(palp.idx) & set(idx)
    assert set(cells["entryNerve"]) == {"AN"}


def test_tutua_populations_have_one_glutamatergic_cell_per_side(neurons):
    """The TuTuA switch (Schretter et al. 2025; C17, DEC-048): one TuTuA_1 and one TuTuA_2 per side, inhibitory."""
    resolved = populations.resolve(neurons)
    for name in ("tutua_1", "tutua_2"):
        idx = resolved[name]["idx"]
        assert sorted(resolved[name]["sides"]) == ["L", "R"], name
        assert set(neurons.loc[idx, "sign"]) == {-1}, name
