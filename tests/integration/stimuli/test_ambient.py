"""core + connectome + stimuli: the ambient background on the real nose (STIM-AMBIENT-01, scaffold C8a)."""
from flytrap.stimuli import ambient


def test_the_real_nose_leaves_the_thirteen_unrecorded_glomeruli_undriven(neurons):
    """C8a: 40 of 53 glomeruli have a measured resting rate; the 13 others (552 ORNs) stay undriven."""
    drives = ambient.background("ambient", neurons)
    assert len(ambient.uncovered(neurons)) == 13
    orn = neurons["type"].fillna("").str.startswith("ORN_")
    assert orn.sum() - sum(len(d.idx) for d in drives) == 552
