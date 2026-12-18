"""The reference engine: Shiu et al. [1]'s leaky integrate-and-fire model on MaleCNS connectivity, in Brian2.

Equations, constants and stimulation follow [1] (Methods and published model.py):
    dv/dt = (x - (v - v_rest)) / tau_membrane    (unless refractory)
    dx/dt = -x / tau_syn                         (unless refractory)
    spike when v > v_threshold; then v = v_reset, x = 0
    presynaptic spike -> x_post += w, after t_delay, with w = w_syn * synapse_count * sign_pre
A stimulated neuron is driven by an independent Poisson train whose every spike fires it
(weight w_syn * f_poi), with its refractory period set to t_refractory_stimulated.

Sensory-only stimulation is enforced here: ``stimulate`` accepts only populations whose role is ``sensory``.
``characterise`` drives any neurons for a declared characterisation or a cited condition; each use and its reason
is recorded in ``self.characterisation``.
Scaffold B3: neurons with ``fast == False`` (curated dopaminergic neurons) have no output synapses.

Electrical synapses (ENG-GAP-01, scaffold C11), only when a gap table is given, so the wiring-alone equations stay
as they are: dv/dt = (x - (v - v_rest) + I_gap + I_bias) / tau_membrane, with I_gap a summed variable,
I_gap[post] = sum k (v[pre] - v[post]) over the table's directed rows (k = g / g_leak). Brian2 updates a summed
variable in the groups slot just before the target's state update (SummedVariableUpdater, order target.order - 1),
so I_gap uses the step's starting voltages. I_bias is a test hook only (``set_test_bias``), zero otherwise.
"""
import time

import numpy as np
import pandas as pd
from brian2 import (Hz, Network, NeuronGroup, PoissonGroup, SpikeMonitor, Synapses, defaultclock,
                    mV, ms, prefs, seed as brian_seed)

from flytrap.core import params
from flytrap.connectome import populations

# The weight per synapse: Shiu et al.'s single free parameter, carried over to MaleCNS by the synapse-count ratio
# (scaffold C6, DEC-007). One value for recurrent synapses and Poisson input, as in Shiu's model.py.
W_SYN = "malecns_calibration.w_syn_malecns"


def rate_array(rate_hz, n: int, key: str):
    """A drive's rate: one value for every neuron (returned as a float), or one per neuron (ENG-RATES-01)."""
    if np.ndim(rate_hz) == 0:
        return float(rate_hz)
    rate = np.asarray(rate_hz, dtype=float)
    if rate.shape != (n,):
        raise ValueError(f"{key}: give one rate per neuron ({n}), or one rate for all; got shape {rate.shape}")
    return rate.copy()

EQUATIONS = """
dv/dt = (x - (v - v_rest)) / tau_membrane : volt (unless refractory)
dx/dt = -x / tau_syn : volt (unless refractory)
rfc : second
"""
EQUATIONS_GAP = """
dv/dt = (x - (v - v_rest) + I_gap + I_bias) / tau_membrane : volt (unless refractory)
dx/dt = -x / tau_syn : volt (unless refractory)
I_gap : volt
I_bias : volt
rfc : second
"""


def _q(name, unit):
    return params.get(name) * unit


class ReferenceEngine:
    def __init__(self, neurons: pd.DataFrame, edges: pd.DataFrame, seed: int = 0,
                 target: str | None = "cython", silenced: np.ndarray | None = None,
                 gap: pd.DataFrame | None = None):
        """Build the network. ``target`` is a Brian2 runtime codegen target; pass None when a
        standalone device has already been selected by the caller. ``gap``: electrical synapses (pre_idx, post_idx,
        k; each pair in both directions), e.g. from conditions' Applied.gap."""
        if target is not None:
            prefs.codegen.target = target
        defaultclock.dt = _q("lif.dt", ms)
        brian_seed(seed)
        t0 = time.perf_counter()
        self.neurons = neurons
        self.n = len(neurons)
        self.characterisation: list[dict] = []
        ns = {
            "v_rest": _q("lif.v_rest", mV), "tau_membrane": _q("lif.tau_membrane", ms),
            "tau_syn": _q("lif.tau_syn", ms), "v_threshold": _q("lif.v_threshold", mV),
            "v_reset": _q("lif.v_reset", mV),
        }
        self.group = NeuronGroup(
            self.n, EQUATIONS if gap is None else EQUATIONS_GAP, namespace=ns, method="linear",
            threshold="v > v_threshold", reset="v = v_reset; x = 0*mV", refractory="rfc",
        )
        self.group.v = _q("lif.v_rest", mV)
        self.group.x = 0 * mV
        # kept as a full array and assigned whole: cpp_standalone cannot set via index arrays
        self._rfc_ms = np.full(self.n, params.get("lif.t_refractory"))
        self.group.rfc = self._rfc_ms * ms

        sign = neurons["sign"].to_numpy().astype(float) * neurons["fast"].to_numpy()
        if silenced is not None:            # lesion: silence outgoing synapses only
            sign[np.asarray(silenced)] = 0.0
        w = edges["weight"].to_numpy() * sign[edges["pre_idx"].to_numpy()]
        keep = w != 0
        self.n_synapses = int(keep.sum())
        self.synapses = Synapses(self.group, self.group, "w : volt", on_pre="x_post += w",
                                 delay=_q("lif.t_delay", ms))
        self.synapses.connect(i=edges["pre_idx"].to_numpy()[keep],
                              j=edges["post_idx"].to_numpy()[keep])
        self.w_syn = params.get(W_SYN)                  # mV per synapse (scaffold C6, DEC-007)
        self.synapses.w = w[keep] * self.w_syn * mV
        self.spikes = SpikeMonitor(self.group)
        self.net = Network(self.group, self.synapses, self.spikes)
        self.n_gap = 0 if gap is None else len(gap)
        if gap is not None:
            self.gap = Synapses(self.group, self.group, "k : 1\nI_gap_post = k * (v_pre - v_post) : volt (summed)")
            self.gap.connect(i=gap["pre_idx"].to_numpy(), j=gap["post_idx"].to_numpy())
            self.gap.k = gap["k"].to_numpy()
            self.net.add(self.gap)
        self._sources: dict[str, PoissonGroup] = {}
        self._driven: set[int] = set()
        self._stored = False
        self.t_run_ms = 0.0
        self.build_seconds = time.perf_counter() - t0

    # --- input -----------------------------------------------------------------------------
    def _drive(self, key: str, idx: np.ndarray, rate_hz):
        if key in self._sources:
            raise ValueError(f"{key!r} is already driven; use set_rate() to change its rate")
        idx = np.asarray(idx, dtype=np.int64)
        if np.intersect1d(idx, list(self._driven)).size:          # one Poisson train per neuron, as in BatchedEngine
            raise ValueError(f"{key!r} overlaps neurons that are already driven")
        self._driven.update(idx.tolist())
        self._rfc_ms[idx] = params.get("stimulation.t_refractory_stimulated")
        self.group.rfc = self._rfc_ms * ms
        source = PoissonGroup(len(idx), rates=rate_array(rate_hz, len(idx), key) * Hz)
        drive = Synapses(source, self.group, on_pre="v_post += w_poi",
                         namespace={"w_poi": self.w_syn * mV * params.get("stimulation.f_poi")})
        drive.connect(i=np.arange(len(idx)), j=idx)
        self.net.add(source, drive)
        self._sources[key] = source

    def stimulate(self, population: str, rate_hz: float, side: str | None = None) -> np.ndarray:
        """Drive a sensory population at ``rate_hz`` (sensory neurons only)."""
        role = populations.role(population)
        if role != "sensory":
            raise PermissionError(f"{population} has role {role!r}; only sensory neurons may be "
                                  "stimulated. Use characterise() for a declared drive "
                                  "of other neurons.")
        idx = populations.indices(population, side, self.neurons)
        self._drive(f"{population}:{side}", idx, rate_hz)
        return idx

    def stimulate_neurons(self, key: str, idx: np.ndarray, rate_hz) -> None:
        """Drive specific neurons, e.g. one glomerulus's ORNs at their own rate. The sensory check is
        per neuron: every target must belong to a sensory superclass in MaleCNS."""
        idx = np.asarray(idx, dtype=np.int64)
        superclass = self.neurons["superclass"].to_numpy()[idx]
        if not np.isin(superclass, list(populations.SENSORY_SUPERCLASSES)).all():
            raise PermissionError(f"{key}: only sensory neurons may be stimulated; use characterise() for others")
        self._drive(key, idx, rate_hz)

    def characterise(self, idx: np.ndarray, rate_hz, reason: str) -> str:
        """Drive any neurons, for a declared characterisation or a cited condition; the reason is recorded.
        Returns the drive key for ``set_rate``."""
        key = f"characterise:{len(self.characterisation)}"
        self._drive(key, idx, rate_hz)
        self.characterisation.append({"n": len(idx), "rate_hz": float(np.mean(rate_hz)), "reason": reason})
        return key

    def set_rate(self, key: str, rate_hz) -> None:
        """Change the rate of an existing drive (key: '<population>:<side>' or a characterise key): a scalar, or
        one rate per neuron (ENG-RATES-01)."""
        source = self._sources[key]
        source.rates = rate_array(rate_hz, len(source), key) * Hz

    def new_trial(self, seed: int) -> None:
        """Return the network to its initial state and reseed, for the next independent trial.
        Call after all drives are added; set rates afterwards (restore also restores rates)."""
        if not self._stored:
            self.net.store("initial")
            self._stored = True
        self.net.restore("initial")
        brian_seed(seed)
        self.t_run_ms = 0.0

    # --- run and read out ------------------------------------------------------------------
    def set_test_bias(self, bias_mv: np.ndarray) -> None:
        """Test hook: a constant input (mV, as a steady-state shift) per neuron; needs a gap table."""
        self.group.I_bias = np.asarray(bias_mv, dtype=float) * mV

    def run(self, duration_ms: float) -> float:
        t0 = time.perf_counter()
        self.net.run(duration_ms * ms)
        self.t_run_ms += duration_ms
        return time.perf_counter() - t0

    def spike_counts(self) -> np.ndarray:
        return np.bincount(np.asarray(self.spikes.i), minlength=self.n)

    def rates_hz(self, idx: np.ndarray | None = None) -> np.ndarray:
        rates = self.spike_counts() / (self.t_run_ms / 1000.0)
        return rates if idx is None else rates[np.asarray(idx)]
