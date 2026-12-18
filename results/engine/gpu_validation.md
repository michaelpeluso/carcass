# Engine validation: the batched (GPU) engine against the Brian2 reference

**Exact dynamics: PASS.** On a recurrent network with excitation, inhibition, the 1.8 ms delay and refractoriness, started from a deterministic kick, the GPU engine's spike raster is **identical** to Brian2's: 833/833 and 1,036/1,036 spikes, same neuron, same 0.1 ms step (`tests/engine/test_batched.py`). This test found one semantic subtlety, now matched: Brian2 drops synaptic input that arrives at a refractory neuron.

**Statistical comparison.** Both engines ran Shiu et al. 2024's taste drives (sugar/water and bitter GRN families,
10–200 Hz, and the labellar LB3/LB4 subtypes at 100 Hz), 30 trials per condition.

**Statistical gate as pre-set: NOT MET, and the gate was flawed.** The gate asked for per-neuron mean-rate correlation r ≥ 0.98 with Brian2 on each 30-trial condition. Brian2 can't meet that against itself: trials are bistable (network "ignition"), so two independent 15-trial halves of Brian2's own data correlate at only r = 0.91–0.99.

| Condition | Brian2 vs Brian2 (15/15 split) | GPU vs Brian2 (15/15) | Ignited trials, Brian2 / GPU | Fisher p |
|---|---|---|---|---|
| sugar/water 10 Hz | 0.940 | 0.967 | 14 / 8 | 0.18 |
| sugar/water 50 Hz | 0.907 | 0.954 | 8 / 11 | 0.58 |
| sugar/water 100 Hz | 0.948 | 0.937 | 8 / 3 | 0.18 |
| sugar/water 200 Hz | 0.990 | 0.988 | 7 / 4 | 0.51 |
| bitter 10 Hz | 0.995 | 0.996 | 0 / 0 | 1.00 |
| bitter 50 Hz | 0.982 | 0.991 | 24 / 24 | 1.00 |
| bitter 100 Hz | 0.982 | **0.915** | 19 / 12 | 0.12 |
| bitter 200 Hz | 0.987 | 0.991 | 29 / 29 | 1.00 |
| LB3a 100 Hz | 0.958 | **0.807** | 6 / 2 | 0.25 |
| LB3b 100 Hz | 0.915 | 0.908 | 8 / 5 | 0.53 |
| LB3c 100 Hz | 0.942 | 0.980 | 16 / 17 | 1.00 |
| LB3d 100 Hz | 0.921 | 0.943 | 9 / 10 | 1.00 |
| LB4b 100 Hz | 0.918 | 0.907 | 10 / 10 | 1.00 |

- In **11 of 13 conditions the GPU agrees with Brian2 as closely as Brian2 agrees with itself.**
- The two exceptions are the conditions where fewer GPU trials ignited. Neither is significant alone, and pooled ignition is 135/390 (GPU) vs 158/390 (Brian2), Fisher p = 0.10.
- Precision isn't the cause: rerunning in float64 on the GPU gave LB3a 5/30 and 1/30 ignitions, and bitter 100 Hz 11/30 and 13/30.

**Ignition-rate follow-up (2026-09-27): resolved, no engine difference detected.** Summary:

- **More data at the two outlier conditions:** 75 new Brian2 trials (independent seeds) and 150 GPU trials each.
- **Ignition criterion:** besides "any PAM spike", I also used "full ignition" (>100k spikes per trial). Totals are bimodal in both engines, with no trials between 80k and 100k.

| New independent seeds only | Brian2 full ignition | GPU full ignition | Fisher p |
|---|---|---|---|
| bitter 100 Hz | 16/75 (21%) | 26/150 (17%) | 0.47 |
| LB3a 100 Hz | 8/75 (11%) | 8/150 (5%) | 0.17 |
| Both (Mantel–Haenszel) | | | OR 1.5, p = 0.21 |

- **Why the first comparison looked different:** the original Brian2 bitter run (14/30 = 47%) also differs from Brian2's *own* new seeds (p = 0.016). These two conditions were followed up because they were the most extreme of 13, so their first values were expected to regress toward the mean. That's a selection effect, not an engine effect.
- **Non-ignited trials agree** in total activity in every comparison (Mann–Whitney p = 0.17–0.72).
- **Amended gate, recomputed on the new seeds** (37-trial halves, 50 random splits, median [5th–95th percentile]):
  - bitter 100 Hz: Brian2 vs Brian2 r = 0.983 [0.913–0.999]; GPU vs Brian2 0.991 [0.944–1.000]. **Pass.**
  - LB3a 100 Hz: Brian2 vs Brian2 0.977 [0.888–0.999]; GPU vs Brian2 0.934 [0.752–0.984]. **Pass** (within Brian2's range), but with a lower median. That's consistent with the GPU's slightly lower ignition point estimate, because r is dominated by how many ignited trials fall in each half.
  - Both conditions therefore now pass the amended gate. That makes all 13 of 13.
- **Limit:** at this sample size, a modest difference (odds ratio up to ~2) can't be excluded. Both point estimates lean towards the GPU igniting slightly less.
- **Ruled out along the way:**
  - *Brian2 trial carry-over.* Trials run with the same seed in different processes, after different trial histories, are **bit-identical** (14/14 in both conditions), so `store`/`restore` resets everything.
  - *Codegen target.* cython and numpy give identical rasters.
  - *Precision.* float64 GPU runs agree with float32.
  - *Spike-buffer overflow in large batches.* The fused kernel's spike list holds B × N entries. *(Since 2026-09-28 it holds the worst case for an 18-step block: B · Σ ceil(18 / max(rfc, 1)), which is at least B × N.)*
  - *Weight construction from the real tables.* Both engines apply sign × fast × count × w_syn and the same lesion handling.
- **Protocol note:** Brian2 trial seeds are `protocol.seed + r·n_trials + k`. The LB3 subtype protocols used seeds 300, 301, …, so adjacent subtypes share 29 of 30 trial seeds, applied to different stimulated neurons. Within-subtype statistics are unaffected. Comparisons *between* subtypes are not strictly independent draws, and future protocols should space seeds by at least `n_rates × n_trials`.

**Amended gate — approved on 2026-09-27; the original is kept on record above:** per condition, the GPU-vs-Brian2 split-half r must fall within the range of Brian2's own split-half r (noise ceiling), and ignition fractions must not differ (Fisher p > 0.05, per condition and pooled). By that gate, 11/13 conditions pass outright; LB3a and bitter 100 Hz pass the ignition test but sit below the noise ceiling on r. *Superseded by the follow-up above: with 75 new independent Brian2 trials, both pass, so 13/13.*

## Speed (RTX 3060 Laptop, 6 GB)

The table below is for the fine-grained path, measured before the fused kernels existed.

| | Brian2 (CPU) | GPU engine, fine-grained path |
|---|---|---|
| One trial (1 s simulated) | 17–60 s | 20.7 s (no batching) |
| 30 trials | 4 processes ≈ 9–30 min | 47 s (one batch) |
| All 390 taste trials | ≈ 40 min wall on 4 cores | 10 min 16 s |
| GPU memory, 30-trial batch | — | 1.2 GB |

**With the fused CUDA kernels** (`engine/backends/kernels.cu`, now the default on CUDA): **0.19 s per simulated trial-second at batch 120**. A 111-condition odour panel (30 trials each) took 20 min on the GPU, while sharing it with other runs. See src/flytrap/engine/README.md.

### Temporal blocking (2026-09-28)

The fused kernels now advance 18 steps per launch (`delay_steps`). Every synapse has the same 1.8 ms delay, so nothing a neuron receives during the next 18 steps depends on spikes fired within them. How and why are in `engine/backends/kernels.cu`.

**Setup:** `lb1_family` (right, 27 bitter GRNs) at 100 Hz, 1 s simulated, seed 42 (24/120 trials fully ignite), laptop on AC. Old and new kernels ran on identical state in one session, with per-kernel CUDA events.

| Batch | Old: ms per step | New: ms per step | Speed-up | New: s per trial-second |
|---|---|---|---|---|
| 1 | 0.154 | 0.065 | 2.4× | 0.65 |
| 30 | 0.646 | 0.227 | 2.8× | 0.076 |
| 120 | 2.426 | 0.842 | 2.9× | 0.070 |

- **Engine path, no events** (`scripts/engine/gpu_bench.py`, `results/engine/gpu_bench.json`): 0.047 / 0.224 / 0.836 ms per step at batch 1 / 30 / 120.
- **Neuron kernel at batch 120: 2,021 → 435 µs per step.**
  - Memory traffic fell from about 32 B to about 6 B per (trial, neuron) per step. v, x and `lastspike` stay in registers for the block, and `rfc` and `drive_slot` are read once per block, where before they were re-fetched from DRAM for every trial.
  - At 435 µs per step that is about 97% of the 315 GB/s this card reaches on a plain copy.
- **`propagate` at batch 120: 398 → 383 µs per step**, now about 45% of the time.
  - It performs about 1.3 G random float atomics per second into the 1.5 GB delay ring.
  - A microbenchmark of random atomics outside L2 reaches 1.1 G/s on this GPU, so it too is at the hardware limit.
- **Batch 1 is bound by launch overhead.**
  - The GPU is busy only about 10% of the time. Each launch costs about 18 µs of host time under the Windows display driver (WDDM), and a block needs 21 launches (18 `torch.rand` + 3 kernels).
- **Equivalence with the old kernels** (real connectome, same seed):
  - float64: identical spike counts. v and x differ by ≤ 6e-14 mV, the same size as old-vs-old runs (float64 atomics sum the ring in a nondeterministic order).
  - float32, batch 120: 24/120 full ignitions in all four runs (old ×2, new ×2); per-neuron rate r = 1.0000; total spikes within 0.01%.
  - The test suite checks exact equality with Brian2, chunked runs (7-step chunks equal one run), and repeated in-block spikes of driven neurons (`rfc = 0`).
- **Power state matters.** On battery the GPU is capped at 30 W with an 810 MHz memory clock, and everything above runs about 10× slower. `scripts/engine/gpu_bench.py` logs the state with each result.
