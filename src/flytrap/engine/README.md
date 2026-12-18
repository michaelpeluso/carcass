# engine

## Purpose
The fly model: Shiu et al. 2024's leaky integrate-and-fire network, run on MaleCNS. Two engines implement the same
model and must agree:
- `ReferenceEngine` (`reference.py`), on Brian2: the ground truth.
- `BatchedEngine` (`batched.py`): the same equations, step for step in Brian2's schedule order, batched over
  independent trials on a compute backend.

## Public API
Both engines: `stimulate(population, rate_hz, side=None)`, `stimulate_neurons(key, idx, rate_hz)` (sensory neurons
only), `characterise(idx, rate_hz, reason)` (any neuron, for declared characterisation and positive controls),
`set_rate`, `new_trial(seed)`, `run(duration_ms)`, `spike_counts()`, `rates_hz(idx=None)`. The batched engine adds
`set_voltage` and `spikes()`, and returns rates with shape (batch, n).

**Per-neuron rates (ENG-RATES-01, DEC-027):** every `rate_hz` above may be one rate for all of a drive's neurons or an
array with one rate per neuron (`reference.rate_array` checks the length), and `set_rate` may change it between runs,
e.g. every 5 ms frame of a visual scene. Frames that are not whole 18-step blocks draw the same numbers as one run.
`make_brain`'s `drives` and the declared-drive record keep an array's mean, so manifests stay small. Tests:
`tests/engine/test_batched.py` (an array equals the same scalar; each neuron's rate in both engines; frames in 5 ms
runs equal smaller chunks; fused equals fine-grained with frames).

**Electrical synapses (ENG-GAP-01, scaffold C11):** both engines take `gap=` (a table pre_idx, post_idx, k, each pair in
both directions, k = g / g_leak; conditions' `Applied.gap`). The membrane equation gains I_gap[post] = sum k (v[pre] -
v[post]): in Brian2 a summed variable, updated in the groups slot just before the state update (so from the step's
starting voltages); the batched engine copies that order and Brian2's generated update for a constant input,
v <- I + x*c + v*a + v_rest + (-I - v_rest)*a. Without a table the wiring-alone equations are unchanged. On the fused
path `gap_block` advances the coupled cells (one CUDA block per trial, voltages in shared memory, two barriers per
step) while `neuron_block` skips them: exact, because their chemical input still arrives after the delay (ISS-014,
closed). The gap sum runs in table order, with no atomics, so runs repeat exactly. `set_test_bias(mv)` (both engines,
gap table only) is a test hook: a constant input for the steady-state coupling check. Measured 2026-11-09 (real M1
network, ambient background, 1 s): 1.11 s per trial at batch 1 against 0.30 s for M0a, 0.30 s per trial at batch 32;
batch 1 is bound by FP64 throughput on the single block (RTX 3060, FP64 at 1/64 rate).

`brain.make_brain(neurons, edges, silenced=None, engine="brian2"|"gpu", seed=0, target="cython", backend=None, gap=None, batch=1)` returns a
`core.brain.Brain`: sensory drive, declared drive (through `characterise`, citation recorded), rate changes within a trial (`set_rate`, by the Brain's key), trials and flat spike
counts (with `batch=N`, gpu only, a trial started with seed s runs the taps of seeds s to s + N - 1 and the counts
have one row per tap; each tap equals the same seed run alone), and `engine_label` (`brian2/<target>` or
`batched/<backend name>`, the name giving device, precision and `+fused`; recorded in run manifests). A lesion is the engines' `silenced` argument. The reference
engine can't build a network in which every synapse is silenced (Brian2 rejects an empty synapse set).

`trials.run_protocol(neurons, edges, protocol, target=..., engine=..., backend=...)` runs a `Protocol` (rates ×
trials) and returns spike counts; `save`, `load`, `rates`.

Behaviours to respect:
- `rates_hz()` averages over the whole trial. For a decision window, difference spike counts.
- Brian2 drives must exist (at 0 Hz) before the first `new_trial`; later ones aren't in its snapshot.
- One drive per neuron: both engines refuse a drive that overlaps neurons already driven, so a background rate and a
  cue on the same neuron must be one drive at the combined rate (ISS-014). A refused `characterise` is not recorded.
- The fused path assumes no neuron depends on another within one synaptic delay, except the gap-coupled cells, which
  `gap_block` steps together; at most 1,024 coupled cells (one CUDA block).
- A driven neuron is not a pure spike source: each Poisson spike adds w_syn x f_poi (39.75 mV at 0.159 mV) and it has no
  refractory period, so central synapses onto it still change its rate (DP1m ORNs under local-neuron inhibition fire at
  a third to a half of the request; ISS-016).

## Backends (`backends/`)
The only place torch or cupy is imported (`tests/project/test_boundaries.py`). `get_backend(device=None,
dtype=None, fused=True)` picks CUDA if present, else CPU, in float64 by default (DEC-019): on CUDA, float32 atomic adds
sum synaptic input in a varying order, so an ignited run's spike counts differ between repeats of one seed (1-3 of
32 trials); float64 runs repeat exactly, fused and fine-grained paths agree spike for spike. Pass `dtype="float32"`
only for speed at large batches.

**Random streams (DEC-023):** row b of `new_trial(s)` has its own generator seeded s + b, and each trial's uniform draws
come in blocks of 18 steps (one synaptic delay), aligned to steps since `new_trial` and drawn once per block
(`BatchedEngine.draws_for`, `Backend.draw_block`). So a seed's tap gives the same spikes alone or in a batch, split
into runs anywhere, on either GPU path; `trials` gives rate r's rows seeds `seed + r * n_trials + k`, as the Brian2
path does. Measured 2026-11-05 (real network, float64, fused, 500 ms tap): 144 ms per tap at batch 1 on an igniting
male profile at 10 Hz (was about 250 ms with one draw call per step), 142 ms at batch 40; 102 vs 97 ms on F cells at
60 Hz. Batching taps thus gains about 5%, so the runner keeps one tap per brain. The `Backend` protocol
(`base.py`) supplies the per-step numeric operations; `torch_backend.py` implements it; `cuda_fused.py` +
`kernels.cu` advance 18 steps (one synaptic delay) per launch, compiled at first use by CuPy/NVRTC.

**Measured** (`results/engine/gpu_validation.md`, `gpu_bench.json`): identical spike rasters to Brian2 (833/833,
1,036/1,036); 0.070 s per simulated trial-second at batch 120 on the laptop RTX 3060 (Brian2: 17–60 s on one core). Batch ≈120 fits 6 GB. Trial-level
"ignition" is bistable in both engines, so agreement is judged against Brian2's own split-half agreement.

**Adding a backend** (e.g. GaTech ICE-PACE, where Brian2CUDA or a Linux CUDA build would fit): implement `Backend`,
return it from `get_backend`, and pass `tests/engine/test_batched.py`. The model code doesn't change. Building one needs
a DEC first.

## May import
`core`, `connectome`.

## Ledger and scaffolds
`lif.*` (Shiu et al. 2024 Methods), `stimulation.*`, `characterisation.*`; scaffold B2 (weight = synapse count ×
W_syn) and C6: both engines take W_syn from `malecns_calibration.w_syn_malecns` (`reference.W_SYN`; 0.159 mV,
DEC-007, DEC-011), for recurrent synapses and the Poisson input alike, and record it as `w_syn`. `lif.w_syn` is
Shiu's FlyWire value, the base of that number; the engines don't read it.

## Tests
`pytest tests/engine`: the reference matches the analytic LIF rate; the batched engine matches the reference exactly
(CPU) and on CUDA when present, also with lesions and no-fast-output neurons; a trial row repeats its seed alone or
in a batch, and a driven run split into chunks or interrupted by a rate change mid-block equals the whole run on both
GPU paths; GPU protocol rows use disjoint seeds (`test_trials.py`); both refuse overlapping drives; the kernel source
ships with the package. With gap junctions: the batched raster equals Brian2's (CPU) and the fused spike counts equal
Brian2's (CUDA); the fused and fine-grained paths agree; a chunked run equals the whole run; the steady-state coupling
after a current step equals the linear solve in every engine. On the real M1 network,
`tests/integration/conditions/test_gap_junctions.py` (slow) checks each class's mean coupling against its target.

## Open issues
ISS-014 (closed 2026-11-09): the fused path steps gap-coupled cells with `gap_block`. ISS-015: the GPU-vs-Brian2
comparison has only covered saturated outcomes, and its pass rule ignores the song readout. ISS-004 (closed): `results/engine/courtship_validation.md` repeats the statistical comparison on the study's
own drives at the MaleCNS weight (scripts/engine/courtship_validation.py); the exact raster test runs in
`tests/engine/test_batched.py`.
