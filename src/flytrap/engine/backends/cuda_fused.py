"""Fused CUDA step for the batched LIF network: loads kernels.cu and compiles it at first use
(CuPy RawModule / NVRTC). The kernels themselves are documented in kernels.cu.

The network advances in blocks of K = delay_steps time steps (18 at dt = 0.1 ms): every synapse has
the same delay, so nothing a neuron receives during the next K steps depends on spikes fired within
them. Launches are aligned to blocks of K steps since new_trial (a run starting mid-block first finishes that
block), because each trial's uniform draws come in blocks of K (BatchedEngine.draws_for). One block = three
kernels, no host synchronisation:
  neuron_block  one thread per (trial, neuron) for K steps, state in registers: refractory state,
                exact linear update, threshold, delayed-spike delivery, Poisson kick, reset, spike
                count, and compaction of the block's spikes into a list (atomic counter). Brian2's
                schedule order, step by step; memory is read and written once per block.
  propagate     one warp per spike: lanes stride over the spiking neuron's outgoing synapses and
                atomically add their weights into the delay-ring slot of that spike's step.
  gap_block     (only with electrical synapses) one CUDA block per trial over the gap-coupled cells, which
                neuron_block skips: K steps with the cells' voltages in shared memory, a barrier after each
                step's voltages are written and after they are read (ISS-014; see kernels.cu).
  advance       step counter += K, spike list cleared.
The step counter lives in device memory, so a block can be captured as a CUDA graph. FMA
contraction is disabled so float64 runs stay bit-identical to the reference
(tests/engine/test_batched.py). The Poisson draws are the engine's block of draws, the same random numbers
as the fine-grained path.

Semantics must stay identical to the fine-grained path in engine/batched.py; both are tested
against Brian2.
"""
from pathlib import Path

import cupy as cp
import numpy as np
import torch

_SRC = Path(__file__).with_name("kernels.cu").read_text(encoding="utf-8")   # CUDA C source

_BLOCK = 256
_PROP_BLOCKS = 256                     # 2,048 warps; grid-stride over the block's spikes
_SPIKE_K_SHIFT = 27                    # spike-list entry = (step in block << 27) | trial * N + neuron
_modules = {}


def _module(dtype: torch.dtype):
    key = str(dtype)
    if key not in _modules:
        ctype = {"torch.float32": "float", "torch.float64": "double"}[key]
        _modules[key] = cp.RawModule(code=_SRC, options=("--fmad=false", f"-DFLYTRAP_T={ctype}"))
    return _modules[key]


def _cp(t):
    return cp.from_dlpack(t.detach())


def spike_capacity(batch: int, rfc_steps: np.ndarray, k: int) -> int:
    """Most spikes one block of k steps can produce: a neuron with refractory period r >= 1 spikes at
    most ceil(k / r) times in k steps; r = 0 (driven neurons) is bounded as r = 1."""
    return batch * int(np.ceil(k / np.maximum(rfc_steps, 1)).sum())


def _gap_arrays(eng):
    """Device arrays for gap_block, built once per engine: gap_slot (N,), nodes (M,), rows_pre and rows_k (D, M)."""
    gap = eng.gap
    if getattr(gap, "fused", None) is None:
        nodes = gap.nodes.cpu().numpy()
        rows = gap.rows.cpu().numpy()
        pre, k = gap.pre.cpu().numpy(), gap.k.cpu().numpy()
        n_rows = len(pre)
        pad = rows == n_rows
        rows_pre = np.searchsorted(nodes, pre[np.where(pad, 0, rows)]).astype(np.int32)
        rows_pre[pad] = -1
        rows_k = np.where(pad, 0.0, k[np.where(pad, 0, rows)])
        slot = np.full(eng.n, -1, dtype=np.int32)
        slot[nodes] = np.arange(len(nodes), dtype=np.int32)
        if len(nodes) > 1024:
            raise ValueError(f"{len(nodes)} gap-coupled cells exceed one CUDA block (1024 threads)")
        dev = eng.backend.device
        gap.fused = {"slot": torch.as_tensor(slot, device=dev),
                     "nodes": torch.as_tensor(nodes.astype(np.int32), device=dev),
                     "rows_pre": torch.as_tensor(np.ascontiguousarray(rows_pre.T), device=dev),     # (D, M)
                     "rows_k": torch.as_tensor(np.ascontiguousarray(rows_k.T), dtype=eng.backend.float, device=dev),
                     "deg": torch.as_tensor((~pad).sum(1).astype(np.int32), device=dev),
                     "M": len(nodes), "D": rows.shape[1]}
    return gap.fused


class FusedRunner:
    """Runs the engine's state forward with the fused kernels, on torch's current CUDA stream."""

    def run(self, eng, n_steps: int, drive_slot, drive_p, n_driven: int) -> None:
        be = eng.backend
        mod = _module(be.float)
        k_block, k_prop, k_adv, k_gap = (mod.get_function(n) for n in ("neuron_block", "propagate", "advance",
                                                                        "gap_block"))
        B, N, K = eng.batch, eng.n, eng.delay_steps
        if not 1 <= K < 1 << (32 - _SPIKE_K_SHIFT):
            raise ValueError(f"delay_steps = {K} does not fit the spike-list encoding (1..31)")
        if B * N >= 1 << _SPIKE_K_SHIFT:
            raise ValueError(f"batch {B} x {N} neurons does not fit the spike-list encoding "
                             f"(B * N < 2^{_SPIKE_K_SHIFT})")
        f = be.float
        consts = [cp.float64(v) if f == torch.float64 else cp.float32(v)
                  for v in (eng.a, eng.c, eng.b, eng.v_rest, eng.v_th, eng.v_reset, eng.w_poi)]
        step_dev = torch.tensor([eng.step], dtype=torch.int32, device=be.device)
        count_dev = torch.zeros(1, dtype=torch.int32, device=be.device)
        spike_list = torch.empty(spike_capacity(B, eng._rfc, K), dtype=torch.int32, device=be.device)
        # the engine's block of draws (B, K, n_driven), refilled in place at each block start (BatchedEngine.draws_for)
        rnd = eng.draws_for(eng.step, n_driven) if n_driven else torch.zeros((B, K, 1), dtype=f, device=be.device)
        g = eng.graph
        grid = ((N + _BLOCK - 1) // _BLOCK, B)
        head = (_cp(eng.v), _cp(eng.x), _cp(eng.lastspike), _cp(eng._rfc_dev), _cp(eng.ring),
                _cp(eng.counts), _cp(spike_list), _cp(count_dev), _cp(step_dev),
                _cp(drive_slot), _cp(drive_p), _cp(rnd), cp.int32(n_driven))
        tail = (cp.int32(B), cp.int32(N), cp.int32(eng.ring_len), *consts)
        if eng.gap is None:
            gap_slot = torch.full((N,), -1, dtype=torch.int32, device=be.device)
        else:
            ga = _gap_arrays(eng)
            gap_slot = ga["slot"]
            bias = eng._bias if eng._bias is not None else torch.zeros(1, dtype=f, device=be.device)
            gap_tail = (_cp(ga["nodes"]), _cp(ga["rows_pre"]), _cp(ga["rows_k"]), cp.int32(ga["M"]),
                        cp.int32(ga["D"]), _cp(ga["deg"]), _cp(bias), cp.int32(eng._bias is not None))
            gap_threads = (ga["M"] + 31) // 32 * 32
            gap_shared = ga["M"] * (8 if f == torch.float64 else 4)
        args_prop = (_cp(spike_list), _cp(count_dev), _cp(g.indptr), _cp(g.post), _cp(g.weight),
                     _cp(eng.ring), _cp(step_dev), cp.int32(B), cp.int32(N),
                     cp.int32(eng.ring_len), cp.int32(eng.delay_steps))
        stream = cp.cuda.Stream.from_external(torch.cuda.current_stream())
        with stream:
            done = 0
            while done < n_steps:                  # launches end at block boundaries, where the draws are refilled
                step = eng.step + done
                k0 = step % K
                k = min(K - k0, n_steps - done)
                if n_driven:
                    eng.draws_for(step, n_driven)
                k_block(grid, (_BLOCK,), head + (cp.int32(k), cp.int32(k0), cp.int32(K)) + tail + (_cp(gap_slot),))
                if eng.gap is not None:
                    k_gap((B,), (gap_threads,), head + (cp.int32(k), cp.int32(k0), cp.int32(K)) + tail + gap_tail,
                          shared_mem=gap_shared)
                k_prop((_PROP_BLOCKS,), (_BLOCK,), args_prop)
                k_adv((1,), (1,), (_cp(step_dev), _cp(count_dev), cp.int32(k)))
                done += k
        eng.step += n_steps
