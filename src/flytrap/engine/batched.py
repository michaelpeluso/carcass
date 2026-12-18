"""The batched engine, on a compute backend: the same LIF model as ``engine.reference`` (Brian2), batched over
independent trials and run on whatever Backend ``flytrap.engine.backends`` provides (the local GPU).

The model semantics are reproduced step for step from Brian2 (the reference implementation),
per 0.1 ms step, in Brian2's schedule order:
  groups:     not_refractory = (step - lastspike) >= refractory_steps
              exact linear update of v and x, only where not_refractory
  thresholds: spike = (v > v_threshold) & not_refractory ; Poisson inputs draw their spikes
  synapses:   delayed spikes arrive (x_post += w); Poisson spikes arrive (v_post += w_syn*f_poi, w_syn = W_SYN);
              both only where the target is not refractory (Brian2's conditional write on
              'unless refractory' variables drops input during refractoriness)
  resets:     v = v_reset, x = 0 for neurons that spiked this step
Electrical synapses (ENG-GAP-01), only with a gap table: in the groups slot, before the state update, the step's
input I_gap[post] = sum k (v[pre] - v[post]) is computed from the starting voltages (Brian2's summed variable) and
the update adds it as a constant input over the step. On the fused path the coupled cells are advanced together by
their own kernel, one CUDA block per trial (ISS-014; kernels.cu, gap_block).
Constants come only from ledger/params.yaml. No GPU library is imported here (the Backend holds
all arrays), so the engine runs unchanged on any backend.
"""
import math
import time

import numpy as np
import pandas as pd

from flytrap.core import params
from flytrap.engine.backends import Backend, get_backend
from flytrap.engine.reference import W_SYN, rate_array
from flytrap.connectome import populations

SPIKE_COLUMNS = ("step", "trial", "neuron")


class BatchedEngine:
    def __init__(self, neurons: pd.DataFrame, edges: pd.DataFrame, backend: Backend | None = None,
                 batch: int = 1, silenced: np.ndarray | None = None, record_spikes: bool = False,
                 gap: pd.DataFrame | None = None):
        t0 = time.perf_counter()
        self.backend = backend if backend is not None else get_backend()
        self.neurons, self.n, self.batch = neurons, len(neurons), batch
        self.record_spikes = record_spikes
        self.characterisation: list[dict] = []

        self.dt = params.get("lif.dt")                                   # ms
        tm, ts = params.get("lif.tau_membrane"), params.get("lif.tau_syn")
        self.a = math.exp(-self.dt / tm)
        self.b = math.exp(-self.dt / ts)
        # exact solution of dv/dt = (x - (v - v_rest))/tm, dx/dt = -x/ts over one step
        self.c = ts / (ts - tm) * (self.b - self.a) if ts != tm else self.dt / tm * self.a
        self.v_rest, self.v_reset = params.get("lif.v_rest"), params.get("lif.v_reset")
        self.v_th = params.get("lif.v_threshold")
        self.delay_steps = round(params.get("lif.t_delay") / self.dt)
        self.ring_len = self.delay_steps + 1
        self.w_syn = params.get(W_SYN)                                 # mV per synapse (scaffold C6, DEC-007)
        self.w_poi = self.w_syn * params.get("stimulation.f_poi")
        self._rfc = np.full(self.n, round(params.get("lif.t_refractory") / self.dt), dtype=np.int32)
        self._rfc_stim = round(params.get("stimulation.t_refractory_stimulated") / self.dt)

        sign = neurons["sign"].to_numpy().astype(float) * neurons["fast"].to_numpy()
        if silenced is not None:                       # lesion: silence outgoing synapses only
            sign[np.asarray(silenced)] = 0.0
        pre, post = edges["pre_idx"].to_numpy(), edges["post_idx"].to_numpy()
        w = edges["weight"].to_numpy() * sign[pre] * self.w_syn
        keep = w != 0
        self.n_synapses = int(keep.sum())
        self.graph = self.backend.graph(pre[keep], post[keep], w[keep], self.n)
        self.n_gap = 0 if gap is None else len(gap)
        self.gap = None if gap is None else self.backend.gap_graph(
            gap["pre_idx"].to_numpy(np.int64), gap["post_idx"].to_numpy(np.int64), gap["k"].to_numpy(float), self.n)
        self._bias = None
        self.label = self.backend.name                      # what runs, for the manifest
        self._drives: dict[str, dict] = {}
        self.new_trial(seed=0)
        self.build_seconds = time.perf_counter() - t0

    # --- input (same guards as engine.reference.ReferenceEngine) ---------------------------------------------
    def _drive(self, key: str, idx: np.ndarray, rate_hz):
        if key in self._drives:
            raise ValueError(f"{key!r} is already driven; use set_rate() to change its rate")
        idx = np.asarray(idx, dtype=np.int64)
        taken = np.concatenate([d["idx"] for d in self._drives.values()]) if self._drives else []
        if np.intersect1d(idx, taken).size:
            raise ValueError(f"{key!r} overlaps neurons that are already driven")
        self._rfc[idx] = self._rfc_stim
        self._rfc_dev = self.backend.asarray(self._rfc, kind="int")
        self._drives[key] = {"idx": idx, "rate": rate_array(rate_hz, len(idx), key)}

    def stimulate(self, population: str, rate_hz: float, side: str | None = None) -> np.ndarray:
        role = populations.role(population)
        if role != "sensory":
            raise PermissionError(f"{population} has role {role!r}; only sensory neurons may be "
                                  "stimulated. Use characterise() for a declared drive of other neurons.")
        idx = populations.indices(population, side, self.neurons)
        self._drive(f"{population}:{side}", idx, rate_hz)
        return idx

    def stimulate_neurons(self, key: str, idx: np.ndarray, rate_hz) -> None:
        idx = np.asarray(idx, dtype=np.int64)
        superclass = self.neurons["superclass"].to_numpy()[idx]
        if not np.isin(superclass, list(populations.SENSORY_SUPERCLASSES)).all():
            raise PermissionError(f"{key}: only sensory neurons may be stimulated; use characterise() for others")
        self._drive(key, idx, rate_hz)

    def characterise(self, idx: np.ndarray, rate_hz, reason: str) -> str:
        key = f"characterise:{len(self.characterisation)}"
        self._drive(key, idx, rate_hz)
        self.characterisation.append({"n": len(idx), "rate_hz": float(np.mean(rate_hz)), "reason": reason})
        return key

    def set_rate(self, key: str, rate_hz) -> None:
        """A scalar, or one rate per neuron of the drive (ENG-RATES-01)."""
        drive = self._drives[key]
        drive["rate"] = rate_array(rate_hz, len(drive["idx"]), key)

    # --- state --------------------------------------------------------------------------------
    def new_trial(self, seed: int) -> None:
        """Fresh initial state for all B trials of the batch. Row b gets its own random stream, seeded seed + b, so a
        seed's trial gives the same spikes alone or in a batch."""
        be, shape = self.backend, (self.batch, self.n)
        self.v = be.full(shape, self.v_rest)
        self.x = be.zeros(shape)
        never = -int(self._rfc.max()) - 1                 # "spiked long ago": not refractory
        self.lastspike = be.full(shape, never, kind="int")
        self.ring = be.zeros((self.ring_len,) + shape)
        self.counts = be.zeros(shape, kind="int")
        self._rfc_dev = be.asarray(self._rfc, kind="int")
        self._rngs = [be.rng(seed + b) for b in range(self.batch)]
        self._draws, self._drawn_block = None, -1
        self.step = 0
        self.t_run_ms = 0.0
        self.spike_log: list[np.ndarray] = []

    def set_test_bias(self, bias_mv: np.ndarray) -> None:
        """Test hook: a constant input (mV, as a steady-state shift) per neuron, added to I_gap; needs a gap table."""
        if self.gap is None:
            raise ValueError("set_test_bias needs a gap table")
        self._bias = self.backend.asarray(np.broadcast_to(bias_mv, (self.batch, self.n)).copy())

    def set_voltage(self, v_mv: np.ndarray) -> None:
        """Test hook: set every trial's membrane potential (mV)."""
        self.v = self.backend.asarray(np.broadcast_to(v_mv, (self.batch, self.n)).copy())

    def draws_for(self, step: int, n_driven: int):
        """The uniform draws of every trial for the block holding ``step``: (B, K, n_driven), K = delay_steps. Blocks are
        aligned to steps since new_trial, not to run calls, so a run split anywhere draws the same numbers as a whole
        one; each block is drawn once, from every trial's own stream."""
        be, block, k = self.backend, step // self.delay_steps, self.delay_steps
        if self._draws is None or self._draws.shape[-1] != n_driven:
            self._draws, self._drawn_block = be.zeros((self.batch, k, n_driven)), -1
        if block != self._drawn_block:
            be.draw_block(self._rngs, k, n_driven, self._draws)
            self._drawn_block = block
        return self._draws

    # --- run and read out ---------------------------------------------------------------------
    def run(self, duration_ms: float) -> float:
        be = self.backend
        n_steps = round(duration_ms / self.dt)
        idx = np.concatenate([d["idx"] for d in self._drives.values()]) if self._drives else \
            np.zeros(0, dtype=np.int64)
        p = np.concatenate([np.broadcast_to(d["rate"], len(d["idx"])) * self.dt / 1000
                            for d in self._drives.values()]) if self._drives else np.zeros(0)
        t0 = time.perf_counter()
        if getattr(be, "fused", None) is not None and not self.record_spikes:
            slot = np.full(self.n, -1, dtype=np.int32)
            slot[idx] = np.arange(len(idx), dtype=np.int32)
            be.fused.run(self, n_steps, be.asarray(slot, kind="int"),
                         be.asarray(p if len(p) else np.zeros(1)), len(idx))
            be.synchronize()
            self.t_run_ms += duration_ms
            return time.perf_counter() - t0
        if self._drives:
            drive_idx, drive_p = be.asarray(idx, kind="index"), be.asarray(p)
        for _ in range(n_steps):
            s = self.step
            not_refr = be.refractory_state(s, self.lastspike, self._rfc_dev)            # groups
            if self.gap is None:
                be.lif_update(self.v, self.x, not_refr, self.a, self.c, self.b, self.v_rest)
            else:
                i_gap = be.gap_current(self.v, self.gap, self._bias)
                be.lif_update_gap(self.v, self.x, not_refr, self.a, self.c, self.b, self.v_rest, i_gap)
            spiked = be.threshold(self.v, self.v_th, not_refr, self.lastspike, s)       # thresholds
            be.deliver(self.ring, s % self.ring_len, self.x, not_refr)                   # synapses
            be.push(self.graph, spiked, self.ring, (s + self.delay_steps) % self.ring_len)
            if self._drives:
                draws = self.draws_for(s, len(idx))[:, s % self.delay_steps]
                be.poisson_kick(self.v, drive_idx, drive_p, self.w_poi, draws, not_refr)
            be.reset(self.v, self.x, spiked, self.v_reset)                               # resets
            be.accumulate(self.counts, spiked)
            if self.record_spikes:
                b_i, n_i = np.nonzero(be.to_numpy(spiked))
                self.spike_log.append(np.stack([np.full_like(n_i, s), b_i, n_i], axis=1))
            self.step += 1
        be.synchronize()
        self.t_run_ms += duration_ms
        return time.perf_counter() - t0

    def spike_counts(self) -> np.ndarray:
        """Spike counts, shape (batch, n_neurons)."""
        return self.backend.to_numpy(self.counts)

    def rates_hz(self, idx: np.ndarray | None = None) -> np.ndarray:
        rates = self.spike_counts() / (self.t_run_ms / 1000)
        return rates if idx is None else rates[:, np.asarray(idx)]

    def spikes(self) -> np.ndarray:
        """Recorded spikes as rows (step, trial, neuron); needs record_spikes=True."""
        empty = np.zeros((0, len(SPIKE_COLUMNS)), dtype=int)
        return np.concatenate(self.spike_log) if self.spike_log else empty
