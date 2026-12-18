"""The Rubin et al. 2026 downstream lines on the real tables (DEC-028): each resolves to its pC1/pC1x neurons only."""
from flytrap.connectome import populations
from flytrap.stimuli import cues


def test_each_line_drives_only_its_pc1_types(neurons):
    lines = [n for n in populations.spec() if n.startswith(cues.RUBIN_PREFIX)]
    assert len(lines) == 28
    for name in lines:
        idx = populations.indices(name, neurons=neurons)
        types = set(neurons.loc[neurons.idx.isin(idx), "type"])
        assert len(idx) > 0, name
        assert types == set(populations.spec()[name]["type"]), name
        assert all(t.startswith(("pC1_", "pC1x_")) for t in types), name
