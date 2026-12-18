// Fused kernels for the batched LIF network (flytrap's batched engine on the GPU).
//
// Compiled at first use by NVRTC through CuPy (see cuda_fused.py), once per real type:
//   -DFLYTRAP_T=float   production (speed)
//   -DFLYTRAP_T=double  exactness tests against the Brian2 reference
// and with --fmad=false, so float64 results stay bit-identical to Brian2.
//
// One launch sequence advances a block of K time steps: neuron_block, then propagate, then advance.
// No host synchronisation. The semantics mirror Brian2's schedule and must stay identical to the
// fine-grained path in engine/batched.py; both are tested against Brian2 (tests/engine/test_batched.py).
//
// Why K steps per launch is exact (temporal blocking)
//   Every synapse has the same delay D = delay_steps (1.8 ms = 18 steps). A spike at step t reaches
//   its targets at step t + D, so everything that arrives during steps s .. s+D-1 was fired at steps
//   <= s-1 and is already in the ring when the launch at step s starts. Over the next K <= D steps a
//   neuron depends only on its own state, the ring and its Poisson draws, never on another neuron
//   of this block. neuron_block therefore keeps v, x and lastspike in registers for all K steps and
//   touches memory once: the per-step traffic per (trial, neuron) drops from 32 B (v, x read+write,
//   lastspike, ring slot, rfc and drive_slot re-fetched for every trial) to ~5 B at K = 18.
//   Launches are aligned to blocks of k_full = D steps since the trial began, because each trial's
//   Poisson draws come in such blocks (rnd, (B, k_full, n_driven)): a run starting k0 steps into a
//   block first launches the K = k_full - k0 steps that finish it, so K <= D still holds.
//
// Ring slots: L = D + 1 slots, step t lives in slot t % L. Before the launch at step s:
//   pending                  steps s   .. s+D-1    (spikes from s-D .. s-1)
//   neuron_block reads/clears steps s   .. s+K-1
//   propagate writes         steps s+D .. s+D+K-1  (spikes from s .. s+K-1)
//   What propagate writes and what is still pending (s+K .. s+D-1) are D consecutive steps, so they
//   never share a slot, and stream order (neuron_block finishes before propagate starts) is the only
//   barrier needed.
//
// Electrical synapses (ISS-014, ENG-GAP-01). A gap junction couples two cells' voltages within the step, so the
// argument above fails for the coupled cells (the antennal lobe's 320 in rung M1), but only for them: their
// chemical input still arrives after the delay. neuron_block skips them (gap_slot >= 0) and gap_block advances
// them instead, one CUDA block per trial, all K steps, with the block's voltages in shared memory and two barriers
// per step. Each step: I[m] = sum over m's gap rows (in table order, as Brian2's summed variable sums them) of
// k * (v[pre] - v[m]) from the step's starting voltages, then Brian2's update for a constant input over the step,
// v <- I + x*c + v*a + v_rest + (-I - v_rest)*a, and the same threshold, delivery, Poisson and reset as neuron_block.
//
// Spike list: one entry per spike of the launch, (k << SPIKE_K_SHIFT) | i, where k is the step within
// the launch (from *step_ptr) and i = trial * N + neuron. The host checks D < 32 and B * N < 2^27.

#ifndef FLYTRAP_T
#define FLYTRAP_T float
#endif
typedef FLYTRAP_T T;

#define SPIKE_K_SHIFT 27
#define SPIKE_I_MASK ((1u << SPIKE_K_SHIFT) - 1)

// One thread per (trial, neuron), K steps. 2D grid: x = neuron, y = trial, so no integer division.
extern "C" __global__ void neuron_block(
    T* __restrict__ v, T* __restrict__ x, int* __restrict__ lastspike, const int* __restrict__ rfc,
    T* __restrict__ ring, int* __restrict__ counts, unsigned* __restrict__ spike_list,
    int* __restrict__ spike_count, const int* __restrict__ step_ptr,
    const int* __restrict__ drive_slot, const T* __restrict__ drive_p, const T* __restrict__ rnd,
    int n_driven, int K, int k0, int k_full, int B, int N, int ring_len,
    T a, T c, T b, T v_rest, T v_th, T v_reset, T w_poi, const int* __restrict__ gap_slot)
{
    int n = blockIdx.x * blockDim.x + threadIdx.x;
    if (n >= N) return;
    if (gap_slot[n] >= 0) return;              // gap-coupled: advanced by gap_block
    int bb = blockIdx.y;
    long long BN = (long long)B * N;
    long long i = (long long)bb * N + n;
    int step0 = *step_ptr;

    // per-neuron constants, once per block instead of once per step
    int rf = rfc[n];
    int ds = drive_slot[n];
    T p = ds >= 0 ? drive_p[ds] : (T)0;

    // this trial's state, in registers for the whole block
    T vv = v[i], xx = x[i];
    int ls = lastspike[i];
    int n_spikes = 0;
    int slot = step0 % ring_len;

    for (int k = 0; k < K; k++) {
        int step = step0 + k;

        // groups: refractory state, then the exact linear update (only if not refractory)
        bool nr = (step - ls) >= rf;
        if (nr) {
            T u = vv - v_rest;
            vv = u * a + xx * c + v_rest;
            xx = xx * b;
        }

        // thresholds
        bool sp = nr && (vv > v_th);
        bool nr_after = nr && !sp;

        // synapses: delayed spikes arrive (dropped if the target is refractory, as in Brian2)
        T* r = ring + (long long)slot * BN + i;
        T arriving = *r;
        if (arriving != (T)0) {                // the ring is mostly zero: skip redundant writes
            if (nr_after) xx += arriving;
            *r = (T)0;
        }

        // synapses: Poisson input to driven (sensory) neurons, also dropped if refractory.
        // rnd is (B, k_full, n_driven): each trial's block of draws; this launch starts k0 steps into the block
        if (ds >= 0 && nr_after && rnd[((long long)bb * k_full + k0 + k) * n_driven + ds] < p) vv += w_poi;

        // resets, and the spike (with its step in the block) listed for propagate()
        if (sp) {
            vv = v_reset;
            xx = (T)0;
            ls = step;
            n_spikes += 1;
            int e = atomicAdd(spike_count, 1);
            spike_list[e] = ((unsigned)k << SPIKE_K_SHIFT) | (unsigned)i;
        }
        slot = (slot + 1 == ring_len) ? 0 : slot + 1;
    }

    v[i] = vv;
    x[i] = xx;
    if (n_spikes) {                            // spikes are rare: skip redundant writes
        lastspike[i] = ls;
        counts[i] += n_spikes;
    }
}

// One block per trial, one thread per coupled cell m (nodes[m]); rows_pre/rows_k are (D, M), so the threads of a
// warp read consecutive addresses: the local index of each gap row's presynaptic cell and its k, padded with -1;
// deg[m] is cell m's number of rows. bias (B, N) is the engines' test hook (has_bias).
extern "C" __global__ void gap_block(
    T* __restrict__ v, T* __restrict__ x, int* __restrict__ lastspike, const int* __restrict__ rfc,
    T* __restrict__ ring, int* __restrict__ counts, unsigned* __restrict__ spike_list,
    int* __restrict__ spike_count, const int* __restrict__ step_ptr,
    const int* __restrict__ drive_slot, const T* __restrict__ drive_p, const T* __restrict__ rnd,
    int n_driven, int K, int k0, int k_full, int B, int N, int ring_len,
    T a, T c, T b, T v_rest, T v_th, T v_reset, T w_poi,
    const int* __restrict__ nodes, const int* __restrict__ rows_pre, const T* __restrict__ rows_k,
    int M, int D, const int* __restrict__ deg, const T* __restrict__ bias, int has_bias)
{
    extern __shared__ unsigned char smem[];
    T* vs = (T*)smem;
    int m = threadIdx.x;
    int bb = blockIdx.x;
    bool active = m < M;
    long long BN = (long long)B * N;
    int step0 = *step_ptr;
    int n = active ? nodes[m] : 0;
    long long i = (long long)bb * N + n;
    T vv = 0, xx = 0, bi = 0, p = 0;
    int ls = 0, rf = 0, ds = -1, dm = 0;
    if (active) {
        dm = deg[m];
        vv = v[i]; xx = x[i]; ls = lastspike[i]; rf = rfc[n]; ds = drive_slot[n];
        p = ds >= 0 ? drive_p[ds] : (T)0;
        bi = has_bias ? bias[i] : (T)0;
    }
    int n_spikes = 0;
    int slot = step0 % ring_len;

    for (int k = 0; k < K; k++) {
        int step = step0 + k;
        if (active) vs[m] = vv;
        __syncthreads();
        T I = 0;
        if (active) {
            T vm = vs[m];
            #pragma unroll 8
            for (int d = 0; d < dm; d++)
                I += __ldg(&rows_k[d * M + m]) * (vs[__ldg(&rows_pre[d * M + m])] - vm);
        }
        __syncthreads();                           // every read of this step's voltages is done
        if (active) {
            bool nr = (step - ls) >= rf;
            if (nr) {
                T ii = I + bi;
                vv = ii + xx * c + vv * a + v_rest + (-ii - v_rest) * a;
                xx = xx * b;
            }
            bool sp = nr && (vv > v_th);
            bool nr_after = nr && !sp;
            T* r = ring + (long long)slot * BN + i;
            T arriving = *r;
            if (arriving != (T)0) {
                if (nr_after) xx += arriving;
                *r = (T)0;
            }
            if (ds >= 0 && nr_after && rnd[((long long)bb * k_full + k0 + k) * n_driven + ds] < p) vv += w_poi;
            if (sp) {
                vv = v_reset;
                xx = (T)0;
                ls = step;
                n_spikes += 1;
                int e = atomicAdd(spike_count, 1);
                spike_list[e] = ((unsigned)k << SPIKE_K_SHIFT) | (unsigned)i;
            }
        }
        slot = (slot + 1 == ring_len) ? 0 : slot + 1;
    }
    if (active) {
        v[i] = vv;
        x[i] = xx;
        if (n_spikes) {
            lastspike[i] = ls;
            counts[i] += n_spikes;
        }
    }
}

// One warp per spike: lanes stride over the spiking neuron's outgoing synapses and atomically add
// their weights into the ring slot that arrives delay_steps after the spike. Grid-stride over the
// block's spikes.
extern "C" __global__ void propagate(
    const unsigned* __restrict__ spike_list, const int* __restrict__ spike_count,
    const long long* __restrict__ indptr, const int* __restrict__ post,
    const T* __restrict__ weight, T* __restrict__ ring, const int* __restrict__ step_ptr,
    int B, int N, int ring_len, int delay_steps)
{
    int lane = threadIdx.x & 31;
    long long warp = ((long long)blockIdx.x * blockDim.x + threadIdx.x) >> 5;
    long long n_warps = ((long long)gridDim.x * blockDim.x) >> 5;
    int count = *spike_count;
    int step0 = *step_ptr;
    long long BN = (long long)B * N;
    for (long long s = warp; s < count; s += n_warps) {
        unsigned e = spike_list[s];
        int k = e >> SPIKE_K_SHIFT;
        int i = e & SPIKE_I_MASK;
        int n = i % N;
        int slot = (step0 + k + delay_steps) % ring_len;
        T* dst = ring + (long long)slot * BN + (i - n);      // the spiking trial's row of that slot
        long long end = indptr[n + 1];
        for (long long j = indptr[n] + lane; j < end; j += 32)
            atomicAdd(&dst[post[j]], weight[j]);
    }
}

// Advance the device-side step counter by the block and clear the spike list for the next one.
extern "C" __global__ void advance(int* step_ptr, int* spike_count, int K)
{
    *step_ptr += K;
    *spike_count = 0;
}
