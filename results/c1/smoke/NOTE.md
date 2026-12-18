# Phase 1 smoke run (2026-10-21): plumbing check, before recalibration

`experiments/smoke_baseline.yaml` (frozen; digest in `experiments/FROZEN.yaml`), run by `scripts/c1/smoke.py` on the
real MaleCNS model with the batched engine on the GPU. Four taps in 14 s.

| Profile (sweep point 1) | Seed | Song DN spikes | P1 spikes | Premotor spikes | Yes |
|---|---|---|---|---|---|
| virgin_female (F cells at 81 Hz) | 0 | 0 | 0 | 0 | no |
| virgin_female | 1 | 0 | 0 | 0 | no |
| male (M cells, Gr32a, Or67d at 200 Hz) | 0 | 12 | 92 | 173 | yes |
| male | 1 | 15 | 88 | 225 | yes |

**What it shows.** The runner works end to end on the full connectome: frozen file, condition, profile drive, tap
window, readout, results and manifest.

**First look at ISS-003, not a result.** With the baseline signs, the female profile leaves P1 and the song neurons
silent and the male profile drives both. Real flies do the opposite (Clowney et al. 2015; Kurtovic et al. 2007).
This is what the glutamatergic F cells and vAB3 (inhibitory in the model) predicted.

**Caveats:**
- The synaptic weight is Shiu et al.'s FlyWire 0.275 mV. Since DEC-011 (2026-10-25) the engines run at the
  MaleCNS weight, 0.159 mV, so a rerun of this frozen file today gives different spike counts; this table stays
  as the record of the run at 0.275 mV.
- There are only two seeds.
- The profiles are at different rates (81 Hz versus 200 Hz, the top of each sweep).
- No conclusion is drawn here. The calibration set in Phase 2 (DEC-005; not the held-out H0 test set) decides
  whether the declared sign correction (C5) is needed.
- Re-run on 2026-10-21 after the Phase 1 review, from a clean tree, so the manifest carries the new fields (clean
  flag, table fingerprints, engine settings). The spike counts are unchanged.
