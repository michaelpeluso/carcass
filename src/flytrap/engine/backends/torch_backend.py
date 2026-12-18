"""PyTorch implementation of the compute Backend (CUDA or CPU)."""
import numpy as np
import torch


class TorchGraph:
    def __init__(self, indptr, post, weight, n):
        self.indptr, self.post, self.weight = indptr, post, weight
        self.degree = indptr[1:] - indptr[:-1]
        self.n, self.n_edges = n, int(post.numel())


class TorchGap:
    """Gap rows grouped by postsynaptic cell: rows[m, d] is the d-th row into cell nodes[m], padded with a row of k = 0
    (index n_rows) so every cell sums the same number of terms in a fixed order."""
    def __init__(self, pre, post, k, nodes, rows):
        self.pre, self.post, self.k, self.nodes, self.rows = pre, post, k, nodes, rows
        self.fused = None          # device arrays for the fused gap kernel, built at its first run (cuda_fused.py)


class TorchBackend:
    def __init__(self, device: str, dtype: str = "float32"):
        self.device = device
        self.name = f"torch:{device}:{dtype}"
        self.float = getattr(torch, dtype)
        self._kinds = {"float": self.float, "int": torch.int32, "index": torch.int64,
                       "bool": torch.bool}
        self.fused = None          # set by get_backend() to a FusedRunner on CUDA (cuda_fused.py)

    # --- arrays -------------------------------------------------------------------------------
    def zeros(self, shape, kind="float"):
        return torch.zeros(shape, dtype=self._kinds[kind], device=self.device)

    def full(self, shape, value, kind="float"):
        return torch.full(shape, value, dtype=self._kinds[kind], device=self.device)

    def asarray(self, x, kind="float"):
        return torch.as_tensor(np.asarray(x), dtype=self._kinds[kind], device=self.device)

    def to_numpy(self, a):
        return a.detach().cpu().numpy()

    def synchronize(self):
        if self.device.startswith("cuda"):
            torch.cuda.synchronize()

    # --- structure ----------------------------------------------------------------------------
    def graph(self, pre, post, weight, n):
        order = np.argsort(pre, kind="stable")
        pre, post, weight = pre[order], post[order], weight[order]
        indptr = np.zeros(n + 1, dtype=np.int64)
        np.cumsum(np.bincount(pre, minlength=n), out=indptr[1:])
        # post as int32 (N < 2^31): half the index bytes; push() still indexes in int64
        return TorchGraph(torch.as_tensor(indptr, device=self.device),
                          torch.as_tensor(post, dtype=torch.int32, device=self.device),
                          torch.as_tensor(weight, dtype=self.float, device=self.device), n)

    # --- one time step ------------------------------------------------------------------------
    def rng(self, seed):
        g = torch.Generator(device=self.device)
        g.manual_seed(int(seed))
        return g

    def lif_update(self, v, x, not_refractory, a, c, b, v_rest):
        u = v - v_rest
        v_new = u * a + x * c + v_rest
        x_new = x * b
        torch.where(not_refractory, v_new, v, out=v)
        torch.where(not_refractory, x_new, x, out=x)

    def gap_graph(self, pre, post, k, n):
        order = np.argsort(post, kind="stable")
        nodes, start, deg = np.unique(post[order], return_index=True, return_counts=True)
        rows = np.full((len(nodes), deg.max()), len(post), dtype=np.int64)        # padding -> the zero term
        for m in range(len(nodes)):
            rows[m, :deg[m]] = order[start[m]:start[m] + deg[m]]
        return TorchGap(*(torch.as_tensor(np.array(a), device=self.device) for a in (pre, post)),
                        torch.as_tensor(np.array(k), dtype=self.float, device=self.device),
                        torch.as_tensor(nodes, device=self.device), torch.as_tensor(rows, device=self.device))

    def gap_current(self, v, gap, bias):
        terms = gap.k * (v[:, gap.pre] - v[:, gap.post])                            # (B, rows)
        terms = torch.cat([terms, torch.zeros_like(terms[:, :1])], dim=1)           # the padding term
        i = torch.zeros_like(v)
        i[:, gap.nodes] = terms[:, gap.rows].sum(dim=2)
        return i if bias is None else i + bias

    def lif_update_gap(self, v, x, not_refractory, a, c, b, v_rest, i):
        v_new = i + x * c + v * a + v_rest + (-i - v_rest) * a
        x_new = x * b
        torch.where(not_refractory, v_new, v, out=v)
        torch.where(not_refractory, x_new, x, out=x)

    def refractory_state(self, step, lastspike, rfc_steps):
        return (step - lastspike) >= rfc_steps

    def threshold(self, v, v_th, not_refractory, lastspike, step):
        spiked = (v > v_th) & not_refractory
        lastspike.masked_fill_(spiked, step)
        not_refractory &= ~spiked
        return spiked

    def deliver(self, ring, slot, x, not_refractory):
        x += torch.where(not_refractory, ring[slot], torch.zeros((), dtype=x.dtype, device=x.device))
        ring[slot].zero_()

    def push(self, graph, spiked, ring, slot):
        b_idx, n_idx = spiked.nonzero(as_tuple=True)
        if n_idx.numel() == 0:
            return
        counts = graph.degree[n_idx]
        total = int(counts.sum())
        if total == 0:
            return
        # edge-parallel: one entry per outgoing synapse of every spiking neuron (load-balanced)
        starts = graph.indptr[n_idx]
        offsets = torch.cumsum(counts, 0) - counts
        within = torch.arange(total, device=self.device) - torch.repeat_interleave(offsets, counts)
        edge = torch.repeat_interleave(starts, counts) + within
        batch = torch.repeat_interleave(b_idx, counts)
        flat = ring[slot].view(-1)
        flat.index_add_(0, batch * graph.n + graph.post[edge], graph.weight[edge])

    def draw_block(self, rngs, k, n_driven, out):
        for b, rng in enumerate(rngs):
            torch.rand((k, n_driven), generator=rng, device=self.device, dtype=self.float, out=out[b, :k])

    def poisson_kick(self, v, idx, p_spike, w, draws, not_refractory):
        kick = (draws < p_spike) & not_refractory[:, idx]
        v[:, idx] += kick.to(self.float) * w

    def reset(self, v, x, spiked, v_reset):
        v.masked_fill_(spiked, v_reset)
        x.masked_fill_(spiked, 0.0)

    def accumulate(self, counts, spiked):
        counts += spiked
