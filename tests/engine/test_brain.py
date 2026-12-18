"""engine.brain.make_brain: one Brain interface over the reference and batched engines."""
import numpy as np
import pandas as pd
import pytest
from brian2 import start_scope

from flytrap.core.brain import Brain
from flytrap.engine.brain import make_brain


def tiny():
    neurons = pd.DataFrame({"idx": [0, 1, 2], "bodyId": [10, 11, 12], "type": ["S1", "S2", "X"],
                            "instance": [None] * 3, "somaSide": ["R"] * 3, "rootSide": [None] * 3,
                            "superclass": ["cb_sensory", "cb_sensory", "cb_intrinsic"],
                            "sign": [1, 1, 1], "fast": [True, True, True]})
    edges = pd.DataFrame({"pre_idx": [0, 1], "post_idx": [2, 2], "weight": [50, 50]})
    return neurons, edges


def build(engine, silenced=None):
    neurons, edges = tiny()
    if engine == "brian2":
        start_scope()
        return make_brain(neurons, edges, silenced, engine="brian2", target="numpy")
    from flytrap.engine.backends import get_backend
    return make_brain(neurons, edges, silenced, engine="gpu", backend=get_backend(device="cpu"))


@pytest.mark.parametrize("engine", ["brian2", "gpu"])
def test_brain_runs_tiny_network(engine):
    brain = build(engine)
    assert isinstance(brain, Brain)
    brain.drive_sensory("s", np.array([0, 1]), 200.0)
    brain.new_trial(0)
    brain.run(100.0)
    counts = brain.spike_counts()
    assert counts.shape == (3,) and counts[2] > 0


@pytest.mark.parametrize("engine", ["brian2", "gpu"])
def test_brain_rejects_sensory_drive_of_interneuron(engine):
    brain = build(engine)
    with pytest.raises(PermissionError):
        brain.drive_sensory("bad", np.array([2]), 100.0)


@pytest.mark.parametrize("engine", ["brian2", "gpu"])
def test_declared_drive_records_its_citation(engine):
    brain = build(engine)
    brain.drive_declared("p1_control", np.array([2]), 50.0, citation="Zhang et al. 2018 Table S1")
    assert brain.declared == [{"key": "p1_control", "n": 1, "rate_hz": 50.0,
                               "citation": "Zhang et al. 2018 Table S1"}]


@pytest.mark.parametrize("engine", ["brian2", "gpu"])
def test_silenced_neurons_send_nothing(engine):
    # Neuron 1's synapse stays: the reference engine can't build a network with no synapse at all.
    brain = build(engine, silenced=np.array([0]))
    brain.drive_sensory("s", np.array([0]), 200.0)
    brain.new_trial(0)
    brain.run(100.0)
    counts = brain.spike_counts()
    assert counts[0] > 0 and counts[2] == 0


def test_unknown_engine_is_refused():
    neurons, edges = tiny()
    with pytest.raises(ValueError, match="engine"):
        make_brain(neurons, edges, None, engine="nope")


def test_brain_names_the_engine_it_runs_on():
    """The manifest records what actually ran: engine, codegen target or backend device and precision."""
    assert build("brian2").engine_label == "brian2/numpy"
    assert build("gpu").engine_label == "batched/torch:cpu:float64"


@pytest.mark.parametrize("engine", ["brian2", "gpu"])
@pytest.mark.parametrize("declared", [False, True])
def test_set_rate_changes_a_drive_within_a_trial(engine, declared):
    """The tap's pre-tap period (ISS-017): a drive held at one rate, then raised within the same trial."""
    brain = build(engine)
    if declared:
        brain.drive_declared("d", np.array([0]), 0.0, citation="test")
    else:
        brain.drive_sensory("d", np.array([0]), 0.0)
    brain.new_trial(0)
    brain.set_rate("d", 0.0)
    brain.run(50.0)
    assert brain.spike_counts()[0] == 0
    brain.set_rate("d", 400.0)
    brain.run(50.0)
    assert brain.spike_counts()[0] > 0


@pytest.mark.parametrize("engine", ["brian2", "gpu"])
def test_make_brain_passes_a_gap_table_to_the_engine(engine):
    neurons, edges = tiny()
    gap = pd.DataFrame({"pre_idx": [0, 1], "post_idx": [1, 0], "k": [0.1, 0.1]})
    if engine == "brian2":
        start_scope()
        brain = make_brain(neurons, edges, None, engine="brian2", target="numpy", gap=gap)
    else:
        from flytrap.engine.backends import get_backend
        brain = make_brain(neurons, edges, None, engine="gpu", backend=get_backend(device="cpu"), gap=gap)
    assert brain._engine.n_gap == 2


def test_a_batched_brain_gives_each_seed_the_tap_it_has_alone():
    from flytrap.engine.backends import get_backend
    neurons, edges = tiny()
    backend = get_backend(device="cpu")

    def taps(batch, seed):
        brain = make_brain(neurons, edges, engine="gpu", backend=backend, batch=batch)
        brain.drive_sensory("s", np.array([0, 1]), 200.0)
        brain.new_trial(seed)
        brain.run(100.0)
        return brain.spike_counts()

    together = taps(3, 7)
    assert together.shape == (3, 3) and together.sum() > 0
    for b in range(3):
        assert (taps(1, 7 + b) == together[b]).all(), f"row {b}"


def test_batch_needs_the_gpu_engine_and_a_positive_integer():
    neurons, edges = tiny()
    with pytest.raises(ValueError, match="batch"):
        make_brain(neurons, edges, engine="brian2", target="numpy", batch=2)
    with pytest.raises(ValueError, match="batch"):
        make_brain(neurons, edges, engine="gpu", batch=0)
