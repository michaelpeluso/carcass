"""Reference engine: the LIF equations match the analytic firing rate, and only sensory neurons can be stimulated."""
import numpy as np
import pandas as pd
import pytest
from brian2 import NeuronGroup, SpikeMonitor, mV, ms, prefs, run, start_scope

from flytrap.core import params
from flytrap.connectome import populations
from flytrap.engine import reference


def test_single_neuron_matches_analytic_rate():
    """Hold the synaptic drive constant; the membrane equation, threshold, reset and refractory
    period from ledger/params.yaml must reproduce the textbook LIF rate."""
    start_scope()
    prefs.codegen.target = "numpy"
    p = {k: params.get(f"lif.{k}") for k in
         ("v_rest", "v_reset", "v_threshold", "tau_membrane", "t_refractory")}
    drive = 10.0  # mV above rest, test input
    eqs = reference.EQUATIONS.replace("dx/dt = -x / tau_syn : volt (unless refractory)", "x : volt")
    g = NeuronGroup(1, eqs, threshold="v > v_threshold", reset="v = v_reset",
                    refractory="rfc", method="exact",
                    namespace={"v_rest": p["v_rest"] * mV, "tau_membrane": p["tau_membrane"] * ms,
                               "v_threshold": p["v_threshold"] * mV, "v_reset": p["v_reset"] * mV})
    g.v, g.x, g.rfc = p["v_rest"] * mV, drive * mV, p["t_refractory"] * ms
    mon = SpikeMonitor(g)
    run(2000 * ms)
    v_inf = p["v_rest"] + drive
    isi = p["t_refractory"] + p["tau_membrane"] * np.log(
        (v_inf - p["v_reset"]) / (v_inf - p["v_threshold"]))
    assert mon.num_spikes / 2.0 == pytest.approx(1000.0 / isi, rel=0.02)


@pytest.fixture
def tiny(monkeypatch):
    neurons = pd.DataFrame({"idx": [0, 1, 2], "bodyId": [10, 11, 12], "type": ["GRN", "X", "MN"],
                            "instance": [None] * 3, "somaSide": ["R"] * 3, "rootSide": [None] * 3,
                            "superclass": ["cb_sensory", "cb_intrinsic", "vnc_motor"],
                            "sign": [1, 1, 1], "fast": [True, True, True]})
    edges = pd.DataFrame({"pre_idx": [0, 1], "post_idx": [1, 2], "weight": [200, 200]})
    fake = {"grn": {"role": "sensory", "idx": [0]}, "inter": {"role": "interneuron", "idx": [1]}}
    monkeypatch.setattr(populations, "_resolved", lambda: fake)
    start_scope()
    return reference.ReferenceEngine(neurons, edges, target="numpy")


def test_synapses_and_input_use_the_malecns_weight(tiny):
    """One weight for recurrent synapses and Poisson input, as in Shiu et al.'s code (DEC-007, scaffold C6)."""
    w_syn = params.get("malecns_calibration.w_syn_malecns")
    assert tiny.w_syn == w_syn
    assert np.allclose(tiny.synapses.w[:] / mV, 200 * w_syn)
    tiny.stimulate("grn", 10.0)
    drive = [o for o in tiny.net.objects if getattr(o, "namespace", None) and "w_poi" in o.namespace][0]
    assert float(drive.namespace["w_poi"] / mV) == pytest.approx(w_syn * params.get("stimulation.f_poi"))


def test_stimulating_a_non_sensory_population_is_refused(tiny):
    with pytest.raises(PermissionError):
        tiny.stimulate("inter", 100.0)


def test_sensory_drive_propagates(tiny):
    tiny.stimulate("grn", 100.0)
    tiny.run(200.0)
    rates = tiny.rates_hz()
    assert rates[0] > 50 and rates[1] > 0 and rates[2] > 0


def test_stimulate_neurons_checks_each_neuron_is_sensory(tiny):
    tiny.stimulate_neurons("ok", np.array([0]), 50.0)
    with pytest.raises(PermissionError):
        tiny.stimulate_neurons("bad", np.array([0, 1]), 50.0)


def test_characterise_is_recorded(tiny):
    tiny.characterise(np.array([1]), 50.0, reason="test")
    assert tiny.characterisation == [{"n": 1, "rate_hz": 50.0, "reason": "test"}]


def test_trials_are_reproducible_independent_and_rate_settable(tiny):
    tiny.stimulate("grn", 100.0)

    def trial(seed, rate):
        tiny.new_trial(seed)
        tiny.set_rate("grn:None", rate)
        tiny.run(200.0)
        return tiny.spike_counts().copy()

    a, b, c = trial(1, 100.0), trial(1, 100.0), trial(2, 100.0)
    assert (a == b).all()                      # same seed -> identical trial
    assert not (a == c).all()                  # new seed -> new Poisson draw
    assert trial(3, 0.0)[0] == 0               # rate set after restore takes effect
    assert trial(4, 200.0)[0] > a[0] * 1.3     # higher rate -> more input spikes
