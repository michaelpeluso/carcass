"""The compute adapter's contract.

A Backend supplies the numeric operations a batched spiking network needs; the *model* (what is
integrated, in which order, with which constants) lives in the engine that calls them
(``flytrap.engine.batched``). Arrays are backend-native and opaque to callers: they are only
created, passed back in, and converted with ``to_numpy``.

Shapes: B = batch (independent trials run in parallel), N = neurons.
"""
from typing import Any, Protocol

import numpy as np

Array = Any


class Graph(Protocol):
    n: int              # number of neurons
    n_edges: int


class Backend(Protocol):
    name: str
    device: str

    # --- arrays -------------------------------------------------------------------------------
    def zeros(self, shape: tuple, kind: str = "float") -> Array: ...  # kind: float|int|index|bool
    def full(self, shape: tuple, value, kind: str = "float") -> Array: ...
    def asarray(self, x: np.ndarray, kind: str = "float") -> Array: ...
    def to_numpy(self, a: Array) -> np.ndarray: ...
    def synchronize(self) -> None: ...

    # --- structure ----------------------------------------------------------------------------
    def graph(self, pre: np.ndarray, post: np.ndarray, weight: np.ndarray, n: int) -> Graph:
        """Synapses grouped by presynaptic neuron (CSR), resident on the device."""

    # --- one time step, in the engine's order ---------------------------------------------------
    def rng(self, seed: int) -> Any: ...

    def lif_update(self, v: Array, x: Array, not_refractory: Array,
                   a: float, c: float, b: float, v_rest: float) -> None:
        """Exact linear update over one step, only where not_refractory:
        (v - v_rest) <- (v - v_rest)*a + x*c ;  x <- x*b."""

    def gap_graph(self, pre: np.ndarray, post: np.ndarray, k: np.ndarray, n: int) -> Any:
        """Electrical synapses resident on the device, grouped by postsynaptic cell for a fixed summation order."""

    def gap_current(self, v: Array, gap: Any, bias: Array | None) -> Array:
        """Electrical input I[:, post] = sum k (v[:, pre] - v[:, post]) over the gap rows, plus bias. The sum runs in
        the same order on every call (no atomics), so a run repeats exactly (DEC-019)."""

    def lif_update_gap(self, v: Array, x: Array, not_refractory: Array,
                       a: float, c: float, b: float, v_rest: float, i: Array) -> None:
        """lif_update with a constant input i over the step, in Brian2's generated form (term order kept):
        v <- i + x*c + v*a + v_rest + (-i - v_rest)*a ;  x <- x*b."""

    def refractory_state(self, step: int, lastspike: Array, rfc_steps: Array) -> Array:
        """not_refractory = (step - lastspike) >= rfc_steps."""

    def threshold(self, v: Array, v_th: float, not_refractory: Array,
                  lastspike: Array, step: int) -> Array:
        """spiked = (v > v_th) & not_refractory; sets lastspike and not_refractory for spikers."""

    def deliver(self, ring: Array, slot: int, x: Array, not_refractory: Array) -> None:
        """x += ring[slot] where not_refractory; ring[slot] = 0 (spikes whose delay has elapsed).
        Input to a refractory neuron is dropped, as in Brian2 (conditional write on variables
        marked 'unless refractory')."""

    def push(self, graph: Graph, spiked: Array, ring: Array, slot: int) -> None:
        """Event-driven: add each spiking neuron's outgoing weights into ring[slot]."""

    def draw_block(self, rngs: list, k: int, n_driven: int, out: Array) -> None:
        """One block of uniform draws per trial: out[b, :k] (out shape (B, K, n_driven)) from trial b's own
        generator rngs[b], so a trial's random numbers do not depend on the batch it runs in."""

    def poisson_kick(self, v: Array, idx: Array, p_spike: Array, w: float, draws: Array,
                     not_refractory: Array) -> None:
        """For driven neurons idx: v[:, idx] += w where draws < p_spike and not refractory; draws is one step's
        (B, n_driven) slice of the block from draw_block."""

    def reset(self, v: Array, x: Array, spiked: Array, v_reset: float) -> None:
        """v <- v_reset and x <- 0 for neurons that spiked this step."""

    def accumulate(self, counts: Array, spiked: Array) -> None:
        """counts += spiked."""
