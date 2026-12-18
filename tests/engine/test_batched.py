"""The GPU engine must reproduce the Brian2 reference (engine.reference.ReferenceEngine).

1. Exact: a small random network with excitatory and inhibitory synapses, the 1.8 ms delay and
   refractoriness, started from a deterministic kick (no noise), gives the identical spike raster
   in both engines (CPU float64 backend, so no precision differences).
2. Statistical: Poisson-driven neurons fire at the same rate in both engines.
"""
import numpy as np
import pandas as pd
import pytest
from brian2 import mV, start_scope

from flytrap.connectome import gap_junctions as gj
from flytrap.engine.backends import get_backend
from flytrap.connectome import populations
from flytrap.core import params
from flytrap.engine.batched import BatchedEngine
from flytrap.engine.reference import ReferenceEngine


def random_network(n=80, p=0.15, seed=3, w_range=(60, 200)):
    rng = np.random.default_rng(seed)
    sign = np.where(rng.random(n) < 0.25, -1, 1)
    neurons = pd.DataFrame({"idx": np.arange(n), "bodyId": np.arange(n) + 100,
                            "type": ["X"] * n, "instance": [None] * n, "somaSide": ["R"] * n,
                            "rootSide": [None] * n, "superclass": ["cb_sensory"] * n,
                            "sign": sign, "fast": [True] * n})
    pre, post = np.nonzero(rng.random((n, n)) < p)
    keep = pre != post
    edges = pd.DataFrame({"pre_idx": pre[keep], "post_idx": post[keep],
                          "weight": rng.integers(*w_range, keep.sum())})
    return neurons, edges


def brian2_raster(neurons, edges, v0, duration_ms):
    start_scope()
    m = ReferenceEngine(neurons, edges, target="numpy")
    m.group.v = v0 * mV
    m.run(duration_ms)
    steps = np.round(np.asarray(m.spikes.t / (0.1 * 1e-3))).astype(int)   # t in s, dt = 0.1 ms
    return set(zip(steps.tolist(), np.asarray(m.spikes.i).tolist()))


def test_exact_spike_raster_matches_brian2():
    neurons, edges = random_network()
    v0 = np.full(len(neurons), -52.0)
    v0[:12] = -40.0                       # a deterministic kick above threshold (-45 mV)
    ref = brian2_raster(neurons, edges, v0, 60.0)
    gpu = BatchedEngine(neurons, edges, backend=get_backend("cpu", "float64"), record_spikes=True)
    gpu.set_voltage(v0)
    gpu.run(60.0)
    got = {(int(s), int(n)) for s, _, n in gpu.spikes()}
    assert len(ref) > 50, "the test network should produce real activity"
    assert got == ref


def test_batched_engine_uses_the_malecns_weight():
    """The same weight as the reference engine, for recurrent synapses and Poisson input (DEC-007)."""
    neurons, edges = random_network(n=10)
    gpu = BatchedEngine(neurons, edges, backend=get_backend("cpu", "float64"))
    w_syn = params.get("malecns_calibration.w_syn_malecns")
    assert gpu.w_syn == w_syn
    assert gpu.w_poi == pytest.approx(w_syn * params.get("stimulation.f_poi"))


@pytest.fixture
def driven(monkeypatch):
    neurons, edges = random_network(n=40, p=0.05, seed=7, w_range=(20, 120))
    monkeypatch.setattr(populations, "_resolved", lambda: {"src": {"role": "sensory", "idx": [0, 1, 2]}})
    return neurons, edges


def test_poisson_drive_rate_matches_brian2(driven):
    neurons, edges = driven
    start_scope()
    ref = ReferenceEngine(neurons, edges, target="numpy", seed=1)
    ref.stimulate("src", 80.0)
    ref.run(2000.0)
    ref_rate = ref.rates_hz(np.array([0, 1, 2])).mean()
    gpu = BatchedEngine(neurons, edges, backend=get_backend("cpu", "float64"), batch=8)
    gpu.stimulate("src", 80.0)
    gpu.new_trial(seed=1)
    gpu.run(2000.0)
    gpu_rate = gpu.rates_hz(np.array([0, 1, 2])).mean()
    assert gpu_rate == pytest.approx(ref_rate, rel=0.1)
    assert gpu_rate == pytest.approx(80.0, rel=0.1)


def _cuda_fused_available():
    try:
        import cupy  # noqa: F401
        import torch
        return torch.cuda.is_available()
    except ImportError:
        return False


needs_cuda = pytest.mark.skipif(not _cuda_fused_available(), reason="needs CUDA + CuPy")


@needs_cuda
def test_cuda_defaults_to_float64():
    """DEC-019: float32 atomics make ignited runs differ between repeats of one seed; float64 runs repeat exactly."""
    assert get_backend().name == "torch:cuda:float64+fused"
    assert get_backend("cuda", "float32").name == "torch:cuda:float32+fused"


@needs_cuda
def test_fused_kernels_match_brian2_exactly():
    neurons, edges = random_network()
    v0 = np.full(len(neurons), -52.0)
    v0[:12] = -40.0
    start_scope()
    ref = ReferenceEngine(neurons, edges, target="numpy")
    ref.group.v = v0 * mV
    ref.run(60.0)
    gpu = BatchedEngine(neurons, edges, backend=get_backend("cuda", "float64"))
    assert gpu.backend.fused is not None
    gpu.set_voltage(v0)
    gpu.run(60.0)
    assert ref.spike_counts().sum() > 500
    assert (gpu.spike_counts()[0] == ref.spike_counts()).all()


@needs_cuda
def test_fused_path_equals_fine_grained_path_with_poisson(driven):
    neurons, edges = driven
    counts = []
    for fused in (True, False):
        gpu = BatchedEngine(neurons, edges, backend=get_backend("cuda", "float64", fused=fused), batch=4)
        gpu.stimulate("src", 120.0)
        gpu.new_trial(seed=11)
        gpu.run(300.0)
        counts.append(gpu.spike_counts())
    assert counts[0].sum() > 0
    assert (counts[0] == counts[1]).all()


@needs_cuda
def test_fused_chunked_runs_are_exact():
    """The fused path advances in blocks of delay_steps (18) steps. Splitting a run into chunks of
    7 steps, which is not a multiple of the block, must give the identical state, and match Brian2."""
    neurons, edges = random_network()
    v0 = np.full(len(neurons), -52.0)
    v0[:12] = -40.0
    start_scope()
    ref = ReferenceEngine(neurons, edges, target="numpy")
    ref.group.v = v0 * mV
    ref.run(63.0)
    runs = []
    for chunk_ms in (63.0, 0.7):
        gpu = BatchedEngine(neurons, edges, backend=get_backend("cuda", "float64"))
        gpu.set_voltage(v0)
        for _ in range(round(63.0 / chunk_ms)):
            gpu.run(chunk_ms)
        assert gpu.step == 630
        runs.append(gpu)
    whole, chunked = runs
    be = whole.backend
    assert (whole.spike_counts() == chunked.spike_counts()).all()
    assert (be.to_numpy(whole.v) == be.to_numpy(chunked.v)).all()
    assert (be.to_numpy(whole.x) == be.to_numpy(chunked.x)).all()
    assert (whole.spike_counts()[0] == ref.spike_counts()).all()


@needs_cuda
def test_fused_path_equals_fine_grained_path_at_high_drive(driven):
    """Driven neurons have no refractory period (t_refractory_stimulated = 0), so at a high rate they
    spike several times within one 18-step block; the fused path must keep every one of those spikes."""
    neurons, edges = driven
    counts = []
    for fused in (True, False):
        gpu = BatchedEngine(neurons, edges, backend=get_backend("cuda", "float64", fused=fused), batch=4,
                       record_spikes=not fused)
        gpu.stimulate("src", 2000.0)
        gpu.new_trial(seed=5)
        gpu.run(100.0)
        counts.append(gpu.spike_counts())
    spikes = gpu.spikes()                                      # the fine-grained run's raster
    driven_rows = spikes[np.isin(spikes[:, 2], [0, 1, 2])]
    block = driven_rows[:, 0] // gpu.delay_steps
    _, per_block = np.unique(np.stack([block, driven_rows[:, 1], driven_rows[:, 2]]), axis=1,
                             return_counts=True)
    assert per_block.max() >= 2, "the test should produce repeated spikes within one block"
    assert (counts[0] == counts[1]).all()


def test_batched_engine_stimulates_sensory_neurons_only(driven):
    neurons, edges = driven
    gpu = BatchedEngine(neurons, edges, backend=get_backend("cpu", "float64"))
    neurons.loc[5, "superclass"] = "cb_intrinsic"
    with pytest.raises(PermissionError):
        gpu.stimulate_neurons("bad", np.array([4, 5]), 50.0)


def test_exact_raster_matches_brian2_with_lesions_and_no_fast_output():
    """The two engine-side table rules, a lesion (silenced: outgoing synapses removed) and scaffold B3 (fast=False:
    no fast output), are implemented in each engine separately; the rasters must still be identical."""
    neurons, edges = random_network()
    neurons.loc[[3, 17, 40], "fast"] = False
    silenced = np.array([5, 22, 61])
    v0 = np.full(len(neurons), -52.0)
    v0[:12] = -40.0
    start_scope()
    ref = ReferenceEngine(neurons, edges, target="numpy", silenced=silenced)
    ref.group.v = v0 * mV
    ref.run(60.0)
    steps = np.round(np.asarray(ref.spikes.t / (0.1 * 1e-3))).astype(int)
    want = set(zip(steps.tolist(), np.asarray(ref.spikes.i).tolist()))
    gpu = BatchedEngine(neurons, edges, backend=get_backend("cpu", "float64"), silenced=silenced, record_spikes=True)
    gpu.set_voltage(v0)
    gpu.run(60.0)
    assert len(want) > 50
    assert {(int(s), int(n)) for s, _, n in gpu.spikes()} == want


@pytest.mark.parametrize("engine", ["brian2", "batched"])
def test_overlapping_drives_are_refused_and_not_recorded(driven, engine):
    """A neuron gets one drive; a second drive on it would add a second Poisson train in Brian2 but is refused by the
    batched engine, so both engines refuse it, and a refused characterise leaves no record."""
    neurons, edges = driven
    if engine == "brian2":
        start_scope()
        model = ReferenceEngine(neurons, edges, target="numpy")
    else:
        model = BatchedEngine(neurons, edges, backend=get_backend("cpu", "float64"))
    model.stimulate("src", 50.0)
    with pytest.raises(ValueError, match="overlaps"):
        model.stimulate_neurons("again", np.array([2, 3]), 50.0)
    with pytest.raises(ValueError, match="overlaps"):
        model.characterise(np.array([1]), 50.0, reason="test")
    assert model.characterisation == []


DEVICES = ["cpu", pytest.param("cuda", marks=needs_cuda)]


def _pulse(engine, seed):
    """A pulse protocol whose rate change falls mid-block (step 50, block length 18)."""
    engine.new_trial(seed)
    engine.run(5.0)
    engine.set_rate("src:None", 0.0)
    engine.run(7.0)
    engine.set_rate("src:None", 120.0)          # restored for the next new_trial
    return engine.spike_counts()


@pytest.mark.parametrize("device", DEVICES)
def test_a_trial_row_repeats_its_seed_alone_or_in_a_batch(driven, device):
    """Row b of new_trial(s) is the tap of seed s + b: the same spikes whether it runs alone or in a batch."""
    neurons, edges = driven
    batch = BatchedEngine(neurons, edges, backend=get_backend(device, "float64"), batch=4)
    batch.stimulate("src", 120.0)
    together = _pulse(batch, 10)
    assert together.sum() > 0
    for b in range(4):
        alone = BatchedEngine(neurons, edges, backend=get_backend(device, "float64"), batch=1)
        alone.stimulate("src", 120.0)
        assert (_pulse(alone, 10 + b)[0] == together[b]).all(), f"row {b}"


@needs_cuda
def test_fused_path_equals_fine_grained_path_with_a_pulse(driven):
    neurons, edges = driven
    counts = []
    for fused in (True, False):
        gpu = BatchedEngine(neurons, edges, backend=get_backend("cuda", "float64", fused=fused), batch=4)
        gpu.stimulate("src", 120.0)
        counts.append(_pulse(gpu, 10))
    assert counts[0].sum() > 0
    assert (counts[0] == counts[1]).all()


@pytest.mark.parametrize("device", DEVICES)
def test_a_driven_run_split_into_chunks_equals_the_whole_run(driven, device):
    neurons, edges = driven
    runs = []
    for chunk_ms in (63.0, 0.7):
        gpu = BatchedEngine(neurons, edges, backend=get_backend(device, "float64"), batch=2)
        gpu.stimulate("src", 120.0)
        gpu.new_trial(seed=3)
        for _ in range(round(63.0 / chunk_ms)):
            gpu.run(chunk_ms)
        runs.append(gpu)
    whole, chunked = runs
    be = whole.backend
    assert whole.spike_counts().sum() > 0
    assert (whole.spike_counts() == chunked.spike_counts()).all()
    assert (be.to_numpy(whole.v) == be.to_numpy(chunked.v)).all()
    assert (be.to_numpy(whole.x) == be.to_numpy(chunked.x)).all()


# --- electrical synapses (ENG-GAP-01, ISS-014) ---------------------------------------------------------------
"""Electrical synapses in both engines (ENG-GAP-01, ISS-014).

A gap table (pre_idx, post_idx, k; each pair in both directions) adds I_gap[post] = sum k (v[pre] - v[post]) to the
membrane equation, dv/dt = (x - (v - v_rest) + I_gap) / tau_m. In Brian2 it is a summed variable, updated in the
groups slot just before the state update, so it uses the step's starting voltages; the batched engine copies that.
1. Exact: with gap junctions, the batched raster equals Brian2's spike for spike (float64), and differs from the
   raster without them.
2. A run split into chunks equals the whole run; the fused path is not used with a gap table.
3. Steady state: a subthreshold current step into one cell gives the coupling coefficients of the linear solve, in
   both engines.
"""


def gap_table(n_pairs=30, n=40, seed=5, k=(0.05, 0.3)):
    rng = np.random.default_rng(seed)
    pairs = set()
    while len(pairs) < n_pairs:
        a, b = sorted(rng.choice(n, 2, replace=False).tolist())
        pairs.add((a, b))
    a, b = np.array(sorted(pairs)).T
    kk = rng.uniform(*k, len(a))
    return pd.DataFrame({"pre_idx": np.concatenate([a, b]), "post_idx": np.concatenate([b, a]),
                         "k": np.concatenate([kk, kk])})


def brian2_raster_gap(neurons, edges, v0, duration_ms, gap):
    start_scope()
    m = ReferenceEngine(neurons, edges, target="numpy", gap=gap)
    m.group.v = v0 * mV
    m.run(duration_ms)
    steps = np.round(np.asarray(m.spikes.t / (0.1 * 1e-3))).astype(int)
    return set(zip(steps.tolist(), np.asarray(m.spikes.i).tolist()))


def batched_raster_gap(neurons, edges, v0, duration_ms, gap):
    gpu = BatchedEngine(neurons, edges, backend=get_backend("cpu", "float64"), record_spikes=True, gap=gap)
    gpu.set_voltage(v0)
    gpu.run(duration_ms)
    return {(int(s), int(n)) for s, _, n in gpu.spikes()}


def test_exact_spike_raster_matches_brian2_with_gap_junctions():
    neurons, edges = random_network()
    v0 = np.full(len(neurons), -52.0)
    v0[:12] = -40.0
    gap = gap_table()
    ref = brian2_raster_gap(neurons, edges, v0, 60.0, gap)
    assert len(ref) > 50
    assert batched_raster_gap(neurons, edges, v0, 60.0, gap) == ref
    assert batched_raster_gap(neurons, edges, v0, 60.0, None) != ref, "the gap junctions should change the raster"


@pytest.mark.parametrize("device", DEVICES)
def test_a_gap_coupled_run_split_into_chunks_equals_the_whole_run(driven, device):
    neurons, edges = driven
    runs = []
    for chunk_ms in (63.0, 0.7):
        gpu = BatchedEngine(neurons, edges, backend=get_backend(device, "float64"), batch=2, gap=gap_table())
        gpu.stimulate("src", 120.0)
        gpu.new_trial(seed=3)
        for _ in range(round(63.0 / chunk_ms)):
            gpu.run(chunk_ms)
        runs.append(gpu)
    whole, chunked = runs
    assert whole.spike_counts().sum() > 0
    assert (whole.spike_counts() == chunked.spike_counts()).all()
    assert (whole.backend.to_numpy(whole.v) == chunked.backend.to_numpy(chunked.v)).all()


@needs_cuda
def test_fused_gap_kernels_match_brian2_exactly():
    """ISS-014: the fused path advances coupled cells together, one CUDA block per trial, step by step."""
    neurons, edges = random_network()
    v0 = np.full(len(neurons), -52.0)
    v0[:12] = -40.0
    gap = gap_table()
    start_scope()
    ref = ReferenceEngine(neurons, edges, target="numpy", gap=gap)
    ref.group.v = v0 * mV
    ref.run(60.0)
    gpu = BatchedEngine(neurons, edges, backend=get_backend("cuda", "float64"), gap=gap)
    assert "fused" in gpu.label
    gpu.set_voltage(v0)
    gpu.run(60.0)
    assert ref.spike_counts().sum() > 500
    assert (gpu.spike_counts()[0] == ref.spike_counts()).all()


@needs_cuda
def test_fused_gap_path_equals_fine_grained_path_with_poisson(driven):
    neurons, edges = driven
    counts, volts = [], []
    for fused in (True, False):
        gpu = BatchedEngine(neurons, edges, backend=get_backend("cuda", "float64", fused=fused), batch=4,
                            gap=gap_table())
        gpu.stimulate("src", 120.0)
        gpu.new_trial(seed=11)
        gpu.run(100.0)
        counts.append(gpu.spike_counts())
        volts.append(gpu.backend.to_numpy(gpu.v))
    assert counts[0].sum() > 0
    assert (counts[0] == counts[1]).all()
    assert volts[0] == pytest.approx(volts[1], abs=1e-9)


def lobe_pairs():
    """Two eLNs (0, 1), four PNs (2-5) in two glomeruli; every class present."""
    return gj.Pairs(eln_pn=np.array([[0, 2], [0, 3], [1, 4], [1, 5], [1, 2]]), eln_eln=np.array([[0, 1]]),
                    pn_pn=np.array([[2, 3], [4, 5]]), removed=np.zeros(0, bool))


K = {"eln_pn": 0.05, "eln_eln": 0.2, "pn_pn": 0.1}
BIAS_MV = 3.0                    # subthreshold: rest -52 mV + 3 mV stays below -45 mV


def steady_dv(engine_name, inject):
    neurons, _ = random_network(n=7)
    neurons["sign"] = 1
    edges = pd.DataFrame({"pre_idx": [6], "post_idx": [0], "weight": [1]})      # neuron 6 stays at rest
    bias = np.zeros(7)
    gap = gj.table(lobe_pairs(), K)
    bias[inject] = BIAS_MV
    if engine_name == "brian2":
        start_scope()
        m = ReferenceEngine(neurons, edges, target="numpy", gap=gap)
        m.set_test_bias(bias)
        m.run(400.0)
        v = np.asarray(m.group.v / mV)
    else:
        device = "cuda" if engine_name == "fused" else "cpu"
        m = BatchedEngine(neurons, edges, backend=get_backend(device, "float64"), gap=gap)
        m.set_test_bias(bias)
        m.run(400.0)
        v = m.backend.to_numpy(m.v)[0]
    return (v - (-52.0))[:6]


@pytest.mark.parametrize("engine_name", ["brian2", "batched", pytest.param("fused", marks=needs_cuda)])
def test_the_steady_state_coupling_equals_the_linear_solve(engine_name):
    m, pos = gj.steady_state(K, lobe_pairs())
    for inject in range(6):
        dv = steady_dv(engine_name, inject)
        assert dv / dv[inject] == pytest.approx(m[:, inject] / m[inject, inject], rel=1e-6, abs=1e-12)


# --- per-neuron rates, changed every frame (ENG-RATES-01, DEC-027) ----------------------------------------------
def _frames(n_frames=12, n=3, seed=0):
    """Per-frame rate arrays for the three driven neurons, some frames zero (a dot entering and leaving)."""
    rates = np.random.default_rng(seed).uniform(0, 300, (n_frames, n))
    rates[:3] = 0.0
    return rates


def _play(engine, key, frames, frame_ms, sub_ms=None):
    """Set each frame's rates, then run the frame (whole, or split into ``sub_ms`` pieces)."""
    for rates in frames:
        engine.set_rate(key, rates)
        if sub_ms is None:
            engine.run(frame_ms)
        else:
            for _ in range(round(frame_ms / sub_ms)):
                engine.run(sub_ms)
    return engine.spike_counts()


@pytest.mark.parametrize("device", DEVICES)
def test_an_array_rate_equals_the_same_scalar_rate(driven, device):
    neurons, edges = driven
    counts = []
    for rate in (120.0, np.full(3, 120.0)):
        gpu = BatchedEngine(neurons, edges, backend=get_backend(device, "float64"), batch=2)
        gpu.stimulate_neurons("src", np.array([0, 1, 2]), rate)
        gpu.new_trial(seed=4)
        gpu.run(100.0)
        counts.append(gpu.spike_counts())
    assert counts[0].sum() > 0
    assert (counts[0] == counts[1]).all()


def test_each_neuron_fires_at_its_own_rate_in_both_engines(driven):
    """Driven neurons also get recurrent input, so each fires near (not exactly at) its rate; the engines agree."""
    neurons, edges = driven
    want = np.array([20.0, 80.0, 240.0])
    start_scope()
    ref = ReferenceEngine(neurons, edges, target="numpy", seed=2)
    ref.stimulate_neurons("src", np.array([0, 1, 2]), want)
    ref.run(3000.0)
    gpu = BatchedEngine(neurons, edges, backend=get_backend("cpu", "float64"), batch=8)
    gpu.stimulate_neurons("src", np.array([0, 1, 2]), want)
    gpu.new_trial(seed=2)
    gpu.run(3000.0)
    ref_rate, gpu_rate = ref.rates_hz(np.array([0, 1, 2])), gpu.rates_hz(np.array([0, 1, 2])).mean(axis=0)
    assert gpu_rate == pytest.approx(ref_rate, rel=0.15)
    assert (np.diff(gpu_rate) > 0).all() and gpu_rate[2] == pytest.approx(240.0, rel=0.15)


def test_a_rate_array_of_the_wrong_length_is_refused(driven):
    neurons, edges = driven
    gpu = BatchedEngine(neurons, edges, backend=get_backend("cpu", "float64"))
    with pytest.raises(ValueError, match="one rate per neuron"):
        gpu.stimulate_neurons("src", np.array([0, 1, 2]), np.array([1.0, 2.0]))
    gpu.stimulate_neurons("src", np.array([0, 1, 2]), 10.0)
    with pytest.raises(ValueError, match="one rate per neuron"):
        gpu.set_rate("src", np.array([1.0, 2.0, 3.0, 4.0]))
    start_scope()
    ref = ReferenceEngine(neurons, edges, target="numpy")
    with pytest.raises(ValueError, match="one rate per neuron"):
        ref.stimulate_neurons("src", np.array([0, 1, 2]), np.array([1.0, 2.0]))


@pytest.mark.parametrize("device", DEVICES)
def test_frames_played_in_5_ms_runs_equal_the_same_frames_in_smaller_chunks(driven, device):
    """5 ms frames (50 steps) are not whole 18-step blocks; splitting each frame into 0.5 ms runs gives the same
    spikes and state."""
    neurons, edges = driven
    frames, runs = _frames(), []
    for sub_ms in (None, 0.5):
        gpu = BatchedEngine(neurons, edges, backend=get_backend(device, "float64"), batch=2)
        gpu.stimulate_neurons("src", np.array([0, 1, 2]), 0.0)
        gpu.new_trial(seed=6)
        _play(gpu, "src", frames, 5.0, sub_ms)
        runs.append(gpu)
    whole, chunked = runs
    assert whole.spike_counts().sum() > 0
    assert (whole.spike_counts() == chunked.spike_counts()).all()
    assert (whole.backend.to_numpy(whole.v) == chunked.backend.to_numpy(chunked.v)).all()


@needs_cuda
def test_fused_path_equals_fine_grained_path_with_frames(driven):
    neurons, edges = driven
    counts = []
    for fused in (True, False):
        gpu = BatchedEngine(neurons, edges, backend=get_backend("cuda", "float64", fused=fused), batch=4)
        gpu.stimulate_neurons("src", np.array([0, 1, 2]), 0.0)
        gpu.new_trial(seed=8)
        counts.append(_play(gpu, "src", _frames(), 5.0))
    assert counts[0].sum() > 0
    assert (counts[0] == counts[1]).all()
