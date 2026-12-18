# Checks on the cVA-corrected model

**Post-test-set (DEC-032).** Script `scripts/c2/cva_checks.py`; plan 2026-11-18 Task 10, DEC-035. Calibration items as `scripts/c2/score.py` scores them (one-sided, alpha 0.05; an item passes only at every listed sweep point). Sweep point 0/1 = the low/high end of each cue's sweep. The checks named in the plan: CAL-OR67D-FEMALE, CAL-MATED, CAL-MALE, CAL-FEMALE-NOCUE, CAL-FEMALE-SHUFFLED; Zhang 6I and RES-P1-LESION are the held-out H2 checks. Every seed is counted; taps made while already singing carry no yes/no (C3b) and are listed.

## frozen M2 (before C11b)

Runs read from `results/c2/ladder`:

- `calibration_m2`: commit `61a9c07`, model `ambient+gap_junctions:antennal_lobe+sign_excitatory:f_cells_fore+vab3`
- `calibration_shuffled_m2`: commit `61a9c07`, model `ambient+gap_junctions:antennal_lobe+sign_excitatory:f_cells_fore+vab3`
- `h2_lesions_m2_da`: commit `26240c1` (uncommitted changes), model `ambient+gap_junctions:antennal_lobe+sign_excitatory:f_cells_fore+vab3+edge_gain:mal->p1=0.0`

C3a: not triggered (baseline virgin female {0: 0.3897058823529412, 1: 0.6691176470588235}, male {0: 0.5159235668789809, 1: 0.9490445859872612}).

| Item | Point | a | b | Ratio | p | Passes |
|---|---|---|---|---|---|---|
| CAL-FEMALE-NOCUE | 0 | 0.390 | 0.338 | 1.15 | 0.22 | no |
| CAL-FEMALE-NOCUE | 1 | 0.669 | 0.338 | 1.98 | 2.2e-08 | yes |
| CAL-FEMALE-SHUFFLED | 0 | 0.390 | 0.000 | - | 1.3e-24 | yes |
| CAL-FEMALE-SHUFFLED | 1 | 0.669 | 0.000 | - | 5.1e-48 | yes |
| CAL-MALE (descriptive since DEC-037) | 0 | 0.516 | 0.390 | 1.32 | 0.99 | no |
| CAL-MALE (descriptive since DEC-037) | 1 | 0.949 | 0.669 | 1.42 | 1 | no |
| CAL-MATED (descriptive since DEC-037) | 0 | 0.608 | 0.390 | 1.56 | 1 | no |
| CAL-MATED (descriptive since DEC-037) | 1 | 1.000 | 0.669 | 1.49 | 1 | no |
| CAL-OR67D-FEMALE (descriptive since DEC-037) | 0 | 0.595 | 0.390 | 1.53 | 1 | no |
| CAL-OR67D-FEMALE (descriptive since DEC-037) | 1 | 1.000 | 0.669 | 1.49 | 1 | no |
| CAL-P1-GRADED | 1 | 74.160 | 23.215 | 3.19 | 1.6e-67 | yes |
| CAL-P1-THRESHOLD | 1 | 1.000 | 1.000 | 1.00 | 1 | no |

Calibration cells (shuffles pooled):

| Condition | Profile | Point | Taps | Decided | Already singing | Yes rate | Song DN spikes | P1 spikes |
|---|---|---|---|---|---|---|---|---|
| baseline | male | 0 | 200 | 157 | 0.215 | 0.516 | 0.8 | 0.0 |
| baseline | male | 1 | 200 | 157 | 0.215 | 0.949 | 3.0 | 44.0 |
| baseline | mated_female | 0 | 200 | 148 | 0.260 | 0.608 | 1.0 | 2.3 |
| baseline | mated_female | 1 | 200 | 148 | 0.260 | 1.000 | 10.1 | 64.3 |
| baseline | no_cue | 0 | 200 | 145 | 0.275 | 0.338 | 0.4 | 0.0 |
| baseline | no_cue | 1 | 200 | 145 | 0.275 | 0.338 | 0.4 | 0.0 |
| baseline | or67d_female | 0 | 200 | 148 | 0.260 | 0.595 | 0.9 | 3.9 |
| baseline | or67d_female | 1 | 200 | 148 | 0.260 | 1.000 | 12.2 | 66.3 |
| baseline | p1_activation | 0 | 200 | 146 | 0.270 | 1.000 | 23.2 | 769.6 |
| baseline | p1_activation | 1 | 200 | 146 | 0.270 | 1.000 | 74.2 | 3964.2 |
| baseline | virgin_female | 0 | 200 | 136 | 0.320 | 0.390 | 0.4 | 4.3 |
| baseline | virgin_female | 1 | 200 | 136 | 0.320 | 0.669 | 1.5 | 52.0 |
| shuffled_wiring | virgin_female | 0 | 200 | 198 | 0.010 | 0.000 | 0.1 | 4.1 |
| shuffled_wiring | virgin_female | 1 | 200 | 198 | 0.010 | 0.000 | 0.1 | 4.5 |

### CHK-ZHANG-6I (vonphilipsborn2011 Fig. 2C (DEC-035, held out; re-cited by DEC-036)): fail

lesion:p1 against baseline, virgin female, model `ambient+gap_junctions:antennal_lobe+sign_excitatory:f_cells_fore+vab3+edge_gain:mal->p1=0.0`; a point scores only where the baseline yes rate is in [0.1, 0.9]; one-sided Fisher at 0.05. Re-cited by DEC-036 (ISS-022): Fig. 2C silences seven brain fru classes including P1 (wider than lesion:p1) and is also RES-P1-LESION's source, so the two items are one piece of evidence.

| Point | lesion:p1 yes | baseline yes | n (a, b) | p | Outcome |
|---|---|---|---|---|---|
| 0 | 0.363 | 0.425 | 146, 146 | 0.17 | fail |
| 1 | 0.048 | 1.000 | 146, 146 | 9.1e-76 | cant_tell |

### RES-P1-LESION (vonphilipsborn2011 Fig. 2C): descriptive, not scored

Ungated (ISS-021): no no_cue cell in this file, so ANA-H2-01's gate can't be applied. Song DN spikes, lesion:p1 (a) against baseline (b), virgin female, one-sided Mann-Whitney; the p column is shown, not a pass.

| Item | Point | a | b | Ratio | p | p < alpha |
|---|---|---|---|---|---|---|
| RES-P1-LESION | 0 | 0.355 | 0.570 | 0.62 | 0.0075 | yes |
| RES-P1-LESION | 1 | 0.035 | 5.595 | 0.01 | 3e-75 | yes |

Ratio at or below Shiu et al. 2024's cutoff (0.8): point 0: yes, point 1: yes.

H2 cells:

| Condition | Profile | Point | Taps | Decided | Already singing | Yes rate | Song DN spikes | P1 spikes |
|---|---|---|---|---|---|---|---|---|
| baseline | male | 0 | 200 | 134 | 0.330 | 0.507 | 0.7 | 0.0 |
| baseline | male | 1 | 200 | 134 | 0.330 | 0.985 | 3.3 | 45.4 |
| baseline | mated_female | 0 | 200 | 138 | 0.310 | 0.667 | 1.1 | 2.7 |
| baseline | mated_female | 1 | 200 | 138 | 0.310 | 1.000 | 10.3 | 67.2 |
| baseline | virgin_female | 0 | 200 | 146 | 0.270 | 0.425 | 0.6 | 4.7 |
| baseline | virgin_female | 1 | 200 | 146 | 0.270 | 1.000 | 5.6 | 66.0 |
| lesion:gr32a_grn | male | 0 | 200 | 134 | 0.330 | 0.545 | 0.8 | 0.0 |
| lesion:gr32a_grn | male | 1 | 200 | 134 | 0.330 | 1.000 | 10.8 | 52.8 |
| lesion:gr32a_grn | mated_female | 0 | 200 | 138 | 0.310 | 0.667 | 1.1 | 2.7 |
| lesion:gr32a_grn | mated_female | 1 | 200 | 138 | 0.310 | 1.000 | 10.3 | 67.2 |
| lesion:gr32a_grn | virgin_female | 0 | 200 | 146 | 0.270 | 0.425 | 0.6 | 4.7 |
| lesion:gr32a_grn | virgin_female | 1 | 200 | 146 | 0.270 | 1.000 | 5.6 | 66.0 |
| lesion:mal | male | 0 | 200 | 134 | 0.330 | 0.507 | 0.7 | 0.0 |
| lesion:mal | male | 1 | 200 | 134 | 0.330 | 1.000 | 4.2 | 45.4 |
| lesion:mal | mated_female | 0 | 200 | 138 | 0.310 | 0.761 | 1.3 | 2.9 |
| lesion:mal | mated_female | 1 | 200 | 138 | 0.310 | 1.000 | 11.6 | 66.9 |
| lesion:mal | virgin_female | 0 | 200 | 146 | 0.270 | 0.534 | 0.7 | 4.8 |
| lesion:mal | virgin_female | 1 | 200 | 146 | 0.270 | 1.000 | 7.2 | 67.9 |
| lesion:or67d_orn | male | 0 | 200 | 153 | 0.235 | 0.307 | 0.3 | 0.0 |
| lesion:or67d_orn | male | 1 | 200 | 153 | 0.235 | 0.046 | 0.1 | 16.7 |
| lesion:or67d_orn | mated_female | 0 | 200 | 167 | 0.165 | 0.377 | 0.5 | 2.6 |
| lesion:or67d_orn | mated_female | 1 | 200 | 167 | 0.165 | 0.940 | 3.2 | 55.0 |
| lesion:or67d_orn | virgin_female | 0 | 200 | 147 | 0.265 | 0.442 | 0.6 | 4.5 |
| lesion:or67d_orn | virgin_female | 1 | 200 | 147 | 0.265 | 0.993 | 5.1 | 66.0 |
| lesion:p1 | male | 0 | 200 | 134 | 0.330 | 0.507 | 0.7 | 0.0 |
| lesion:p1 | male | 1 | 200 | 134 | 0.330 | 0.955 | 3.2 | 44.6 |
| lesion:p1 | mated_female | 0 | 200 | 138 | 0.310 | 0.594 | 0.9 | 2.3 |
| lesion:p1 | mated_female | 1 | 200 | 138 | 0.310 | 1.000 | 9.6 | 65.7 |
| lesion:p1 | virgin_female | 0 | 200 | 146 | 0.270 | 0.363 | 0.4 | 3.9 |
| lesion:p1 | virgin_female | 1 | 200 | 146 | 0.270 | 0.048 | 0.0 | 55.5 |

## C11b (before the cVA correction)

Runs read from `results/c2/ladder_c11b`:

- `calibration_m2`: commit `3e6b2c2`, model `ambient+gap_junctions:antennal_lobe+sign_excitatory:f_cells_fore+vab3`
- `calibration_shuffled_m2`: commit `3e6b2c2`, model `ambient+gap_junctions:antennal_lobe+sign_excitatory:f_cells_fore+vab3`

C3a: not triggered (baseline virgin female {0: 0.020512820512820513, 1: 0.05128205128205128}, male {0: 0.020100502512562814, 1: 0.9949748743718593}).

| Item | Point | a | b | Ratio | p | Passes |
|---|---|---|---|---|---|---|
| CAL-FEMALE-NOCUE | 0 | 0.021 | 0.005 | 4.06 | 0.18 | no |
| CAL-FEMALE-NOCUE | 1 | 0.051 | 0.005 | 10.15 | 0.005 | yes |
| CAL-FEMALE-SHUFFLED | 0 | 0.021 | 0.000 | - | 0.058 | no |
| CAL-FEMALE-SHUFFLED | 1 | 0.051 | 0.000 | - | 0.00076 | yes |
| CAL-MALE (descriptive since DEC-037) | 0 | 0.020 | 0.021 | 0.98 | 0.63 | no |
| CAL-MALE (descriptive since DEC-037) | 1 | 0.995 | 0.051 | 19.40 | 1 | no |
| CAL-MATED (descriptive since DEC-037) | 0 | 0.025 | 0.021 | 1.23 | 0.74 | no |
| CAL-MATED (descriptive since DEC-037) | 1 | 1.000 | 0.051 | 19.50 | 1 | no |
| CAL-OR67D-FEMALE (descriptive since DEC-037) | 0 | 0.010 | 0.021 | 0.50 | 0.34 | no |
| CAL-OR67D-FEMALE (descriptive since DEC-037) | 1 | 1.000 | 0.051 | 19.50 | 1 | no |
| CAL-P1-GRADED | 1 | 72.910 | 22.450 | 3.25 | 1.5e-67 | yes |
| CAL-P1-THRESHOLD | 1 | 1.000 | 1.000 | 1.00 | 1 | no |

Calibration cells (shuffles pooled):

| Condition | Profile | Point | Taps | Decided | Already singing | Yes rate | Song DN spikes | P1 spikes |
|---|---|---|---|---|---|---|---|---|
| baseline | male | 0 | 200 | 199 | 0.005 | 0.020 | 0.0 | 0.0 |
| baseline | male | 1 | 200 | 199 | 0.005 | 0.995 | 4.2 | 41.3 |
| baseline | mated_female | 0 | 200 | 198 | 0.010 | 0.025 | 0.0 | 1.8 |
| baseline | mated_female | 1 | 200 | 198 | 0.010 | 1.000 | 11.5 | 61.3 |
| baseline | no_cue | 0 | 200 | 198 | 0.010 | 0.005 | 0.0 | 0.0 |
| baseline | no_cue | 1 | 200 | 198 | 0.010 | 0.005 | 0.0 | 0.0 |
| baseline | or67d_female | 0 | 200 | 196 | 0.020 | 0.010 | 0.0 | 3.3 |
| baseline | or67d_female | 1 | 200 | 196 | 0.020 | 1.000 | 13.2 | 66.0 |
| baseline | p1_activation | 0 | 200 | 199 | 0.005 | 1.000 | 22.4 | 774.8 |
| baseline | p1_activation | 1 | 200 | 199 | 0.005 | 1.000 | 72.9 | 3965.0 |
| baseline | virgin_female | 0 | 200 | 195 | 0.025 | 0.021 | 0.0 | 3.4 |
| baseline | virgin_female | 1 | 200 | 195 | 0.025 | 0.051 | 0.1 | 48.7 |
| shuffled_wiring | virgin_female | 0 | 200 | 200 | 0.000 | 0.000 | 0.0 | 2.6 |
| shuffled_wiring | virgin_female | 1 | 200 | 200 | 0.000 | 0.000 | 0.0 | 3.1 |

## cVA-corrected (DEC-035), files calibration_m2_cva_fa, calibration_shuffled_m2_cva_fa, calibration_m2_cva_da_fa, h2_lesions_m2_da_cva_fa

Runs read from `results/c2/ladder_fa`:

- `calibration_m2_cva_fa`: commit `bfb2f72`, model `ambient+gap_junctions:antennal_lobe+sign_excitatory:f_cells_fore+vab3+edge_gain_exc:cva_bypass=0.5`, pre-tap {'or67d_orn': 9} Hz
- `calibration_shuffled_m2_cva_fa`: commit `bfb2f72`, model `ambient+gap_junctions:antennal_lobe+sign_excitatory:f_cells_fore+vab3+edge_gain_exc:cva_bypass=0.5`
- `h2_lesions_m2_da_cva_fa`: commit `332fd0b`, model `ambient+gap_junctions:antennal_lobe+sign_excitatory:f_cells_fore+vab3+edge_gain:mal->p1=0.138+edge_gain_exc:cva_bypass=0.5`, pre-tap {'or67d_orn': 9} Hz

C3a: not triggered (baseline virgin female {0: 0.020512820512820513, 1: 0.05128205128205128}, male {0: 0.010101010101010102, 1: 0.005050505050505051}).

| Item | Point | a | b | Ratio | p | Passes |
|---|---|---|---|---|---|---|
| CAL-FEMALE-NOCUE | 0 | 0.021 | 0.005 | 4.06 | 0.18 | no |
| CAL-FEMALE-NOCUE | 1 | 0.051 | 0.005 | 10.15 | 0.005 | yes |
| CAL-FEMALE-SHUFFLED | 0 | 0.021 | 0.000 | - | 0.058 | no |
| CAL-FEMALE-SHUFFLED | 1 | 0.051 | 0.000 | - | 0.00076 | yes |
| CAL-MALE (descriptive since DEC-037) | 0 | 0.010 | 0.021 | 0.49 | 0.34 | no |
| CAL-MALE (descriptive since DEC-037) | 1 | 0.005 | 0.051 | 0.10 | 0.005 | yes |
| CAL-MATED (descriptive since DEC-037) | 0 | 0.020 | 0.021 | 0.98 | 0.63 | no |
| CAL-MATED (descriptive since DEC-037) | 1 | 0.005 | 0.051 | 0.10 | 0.005 | yes |
| CAL-OR67D-FEMALE (descriptive since DEC-037) | 0 | 0.010 | 0.021 | 0.49 | 0.33 | no |
| CAL-OR67D-FEMALE (descriptive since DEC-037) | 1 | 0.025 | 0.051 | 0.49 | 0.14 | no |
| CAL-P1-GRADED | 1 | 72.795 | 22.425 | 3.25 | 1.5e-67 | yes |
| CAL-P1-THRESHOLD | 1 | 1.000 | 1.000 | 1.00 | 1 | no |

Calibration cells (shuffles pooled):

| Condition | Profile | Point | Taps | Decided | Already singing | Yes rate | Song DN spikes | P1 spikes |
|---|---|---|---|---|---|---|---|---|
| baseline | male | 0 | 200 | 198 | 0.010 | 0.010 | 0.0 | 0.0 |
| baseline | male | 1 | 200 | 198 | 0.010 | 0.005 | 0.0 | 14.7 |
| baseline | mated_female | 0 | 200 | 198 | 0.010 | 0.020 | 0.0 | 1.9 |
| baseline | mated_female | 1 | 200 | 198 | 0.010 | 0.005 | 0.0 | 30.0 |
| baseline | no_cue | 0 | 200 | 198 | 0.010 | 0.005 | 0.0 | 0.0 |
| baseline | no_cue | 1 | 200 | 198 | 0.010 | 0.005 | 0.0 | 0.0 |
| baseline | or67d_female | 0 | 200 | 199 | 0.005 | 0.010 | 0.0 | 3.2 |
| baseline | or67d_female | 1 | 200 | 199 | 0.005 | 0.025 | 0.0 | 40.6 |
| baseline | p1_activation | 0 | 200 | 199 | 0.005 | 1.000 | 22.4 | 774.8 |
| baseline | p1_activation | 1 | 200 | 199 | 0.005 | 1.000 | 72.8 | 3964.9 |
| baseline | virgin_female | 0 | 200 | 195 | 0.025 | 0.021 | 0.0 | 3.4 |
| baseline | virgin_female | 1 | 200 | 195 | 0.025 | 0.051 | 0.1 | 48.6 |
| shuffled_wiring | virgin_female | 0 | 200 | 200 | 0.000 | 0.000 | 0.0 | 2.6 |
| shuffled_wiring | virgin_female | 1 | 200 | 200 | 0.000 | 0.000 | 0.0 | 3.2 |

### CHK-ZHANG-6I (vonphilipsborn2011 Fig. 2C (DEC-035, held out; re-cited by DEC-036)): pass

lesion:p1 against baseline, virgin female, model `ambient+gap_junctions:antennal_lobe+sign_excitatory:f_cells_fore+vab3+edge_gain:mal->p1=0.138+edge_gain_exc:cva_bypass=0.5`; a point scores only where the baseline yes rate is in [0.1, 0.9]; one-sided Fisher at 0.05. Re-cited by DEC-036 (ISS-022): Fig. 2C silences seven brain fru classes including P1 (wider than lesion:p1) and is also RES-P1-LESION's source, so the two items are one piece of evidence.

| Point | lesion:p1 yes | baseline yes | n (a, b) | p | Outcome |
|---|---|---|---|---|---|
| 0 | 0.000 | 0.025 | 197, 197 | 0.03 | cant_tell |
| 1 | 0.000 | 0.442 | 197, 197 | 2.9e-32 | pass |

### RES-P1-LESION (vonphilipsborn2011 Fig. 2C): descriptive, not scored

Ungated (ISS-021): no no_cue cell in this file, so ANA-H2-01's gate can't be applied. Song DN spikes, lesion:p1 (a) against baseline (b), virgin female, one-sided Mann-Whitney; the p column is shown, not a pass.

| Item | Point | a | b | Ratio | p | p < alpha |
|---|---|---|---|---|---|---|
| RES-P1-LESION | 0 | 0.000 | 0.025 | 0.00 | 0.012 | yes |
| RES-P1-LESION | 1 | 0.000 | 0.695 | 0.00 | 1.5e-26 | yes |

Ratio at or below Shiu et al. 2024's cutoff (0.8): point 0: yes, point 1: yes.

H2 cells:

| Condition | Profile | Point | Taps | Decided | Already singing | Yes rate | Song DN spikes | P1 spikes |
|---|---|---|---|---|---|---|---|---|
| baseline | male | 0 | 200 | 196 | 0.020 | 0.015 | 0.0 | 0.0 |
| baseline | male | 1 | 200 | 196 | 0.020 | 0.010 | 0.0 | 16.1 |
| baseline | mated_female | 0 | 200 | 198 | 0.010 | 0.010 | 0.0 | 1.8 |
| baseline | mated_female | 1 | 200 | 198 | 0.010 | 0.000 | 0.0 | 32.0 |
| baseline | virgin_female | 0 | 200 | 197 | 0.015 | 0.025 | 0.0 | 3.5 |
| baseline | virgin_female | 1 | 200 | 197 | 0.015 | 0.442 | 0.7 | 61.0 |
| lesion:mal | male | 0 | 200 | 196 | 0.020 | 0.015 | 0.0 | 0.0 |
| lesion:mal | male | 1 | 200 | 196 | 0.020 | 0.010 | 0.0 | 16.7 |
| lesion:mal | mated_female | 0 | 200 | 198 | 0.010 | 0.025 | 0.0 | 1.9 |
| lesion:mal | mated_female | 1 | 200 | 198 | 0.010 | 0.000 | 0.0 | 33.2 |
| lesion:mal | virgin_female | 0 | 200 | 197 | 0.015 | 0.010 | 0.0 | 4.1 |
| lesion:mal | virgin_female | 1 | 200 | 197 | 0.015 | 0.868 | 2.5 | 65.1 |
| lesion:p1 | male | 0 | 200 | 196 | 0.020 | 0.015 | 0.0 | 0.0 |
| lesion:p1 | male | 1 | 200 | 196 | 0.020 | 0.010 | 0.0 | 15.6 |
| lesion:p1 | mated_female | 0 | 200 | 198 | 0.010 | 0.000 | 0.0 | 1.7 |
| lesion:p1 | mated_female | 1 | 200 | 198 | 0.010 | 0.000 | 0.0 | 30.9 |
| lesion:p1 | virgin_female | 0 | 200 | 197 | 0.015 | 0.000 | 0.0 | 3.0 |
| lesion:p1 | virgin_female | 1 | 200 | 197 | 0.015 | 0.000 | 0.0 | 51.7 |

## Discrimination in the dopamine state (DEC-037)

Post-test-set (DEC-032) and post hoc (DEC-037): the male item's pass in this state was seen first, in the H2 file's cells. CAL-MALE, CAL-MATED and CAL-OR67D-FEMALE copy wild-type flies, so they are scored here as the -DA items (experiments/ladder/discrimination_da.yaml, pre-registered); the tables above report them descriptively for the wiring alone. A point scores only where the virgin female's yes rate is in the band; one-sided Fisher; taps already singing are dropped from both cells.

- `calibration_m2_cva_da_fa`: commit `bfb2f72`, model `ambient+gap_junctions:antennal_lobe+sign_excitatory:f_cells_fore+vab3+edge_gain:mal->p1=0.138+edge_gain_exc:cva_bypass=0.5`, pre-tap {'or67d_orn': 9} Hz, ledger digest `94b2ee1dca71`

### CAL-MALE-DA (kurtovic2007 Fig. 2a-b (CI ~80% vs ~10%); clowney2015 Fig. 1G-I (male contact barely excites P1)): pass

male against virgin_female, model `ambient+gap_junctions:antennal_lobe+sign_excitatory:f_cells_fore+vab3+edge_gain:mal->p1=0.138+edge_gain_exc:cva_bypass=0.5`; band [0.1, 0.9], alpha 0.05.

| Point | male yes | virgin_female yes | n (a, b) | p | Outcome |
|---|---|---|---|---|---|
| 0 | 0.010 | 0.021 | 198, 195 | 0.34 | cant_tell |
| 1 | 0.005 | 0.462 | 198, 195 | 2.9e-32 | pass |

### CAL-MATED-DA (zhang2018 Table S1 rows 46-47 (wild type, 46.6% vs 6.4% per tap, n = 48 and 51); kurtovic2007 Fig. 3): pass

mated_female against virgin_female, model `ambient+gap_junctions:antennal_lobe+sign_excitatory:f_cells_fore+vab3+edge_gain:mal->p1=0.138+edge_gain_exc:cva_bypass=0.5`; band [0.1, 0.9], alpha 0.05.

| Point | mated_female yes | virgin_female yes | n (a, b) | p | Outcome |
|---|---|---|---|---|---|
| 0 | 0.025 | 0.021 | 198, 195 | 0.74 | cant_tell |
| 1 | 0.005 | 0.462 | 198, 195 | 2.9e-32 | pass |

### CAL-OR67D-FEMALE-DA (kurtovic2007 Fig. 4c (DEC-022)): pass

or67d_female against virgin_female, model `ambient+gap_junctions:antennal_lobe+sign_excitatory:f_cells_fore+vab3+edge_gain:mal->p1=0.138+edge_gain_exc:cva_bypass=0.5`; band [0.1, 0.9], alpha 0.05.

| Point | or67d_female yes | virgin_female yes | n (a, b) | p | Outcome |
|---|---|---|---|---|---|
| 0 | 0.020 | 0.021 | 199, 195 | 0.63 | cant_tell |
| 1 | 0.276 | 0.462 | 199, 195 | 0.0001 | pass |

Dopamine-state cells:

| Condition | Profile | Point | Taps | Decided | Already singing | Yes rate | Song DN spikes | P1 spikes |
|---|---|---|---|---|---|---|---|---|
| baseline | male | 0 | 200 | 198 | 0.010 | 0.010 | 0.0 | 0.0 |
| baseline | male | 1 | 200 | 198 | 0.010 | 0.005 | 0.0 | 16.1 |
| baseline | mated_female | 0 | 200 | 198 | 0.010 | 0.025 | 0.0 | 2.1 |
| baseline | mated_female | 1 | 200 | 198 | 0.010 | 0.005 | 0.0 | 32.1 |
| baseline | no_cue | 0 | 200 | 198 | 0.010 | 0.005 | 0.0 | 0.0 |
| baseline | no_cue | 1 | 200 | 198 | 0.010 | 0.005 | 0.0 | 0.0 |
| baseline | or67d_female | 0 | 200 | 199 | 0.005 | 0.020 | 0.0 | 3.6 |
| baseline | or67d_female | 1 | 200 | 199 | 0.005 | 0.276 | 0.4 | 51.7 |
| baseline | virgin_female | 0 | 200 | 195 | 0.025 | 0.021 | 0.0 | 3.8 |
| baseline | virgin_female | 1 | 200 | 195 | 0.025 | 0.462 | 0.9 | 61.3 |

## Held-out lesion items on the corrected model (DEC-040)

Post-test-set (DEC-032): these items were first scored on frozen M2 (h0_test_m2, h2_lesions_m2_da). The flies they copy are Or67d and Gr32a mutants with wild-type dopamine, so they are scored in the fitted dopamine state at the points where CAL-MALE-DA passes; the wiring alone is reported descriptively at the points where CAL-MALE passes. The split's test rule: one-sided Fisher, no band.

### `h0_test_m2_cva_da_fa` (scored; ceiling CAL-MALE-DA at points [1])

- `h0_test_m2_cva_da_fa`: commit `e2b346a`, model `ambient+gap_junctions:antennal_lobe+sign_excitatory:f_cells_fore+vab3+edge_gain:mal->p1=0.138+edge_gain_exc:cva_bypass=0.5`

| Item | Point | a | b | Ratio | p | Passes |
|---|---|---|---|---|---|---|
| TEST-OR67D-MALE | 1 | 0.000 | 0.010 | 0.00 | 1 | no |
| TEST-GR32A-MALE | 1 | 0.138 | 0.010 | 13.50 | 3.5e-07 | yes |
| TEST-GR32A-MATED | 1 | 0.141 | 0.000 | - | 1.3e-09 | yes |

Cells:

| Condition | Profile | Point | Taps | Decided | Already singing | Yes rate | Song DN spikes | P1 spikes |
|---|---|---|---|---|---|---|---|---|
| baseline | male | 0 | 200 | 196 | 0.020 | 0.015 | 0.0 | 0.0 |
| baseline | male | 1 | 200 | 196 | 0.020 | 0.010 | 0.0 | 16.1 |
| baseline | mated_female | 0 | 200 | 198 | 0.010 | 0.010 | 0.0 | 1.8 |
| baseline | mated_female | 1 | 200 | 198 | 0.010 | 0.000 | 0.0 | 32.0 |
| baseline | virgin_female | 0 | 200 | 197 | 0.015 | 0.025 | 0.0 | 3.5 |
| baseline | virgin_female | 1 | 200 | 197 | 0.015 | 0.442 | 0.7 | 61.0 |
| lesion:gr32a_grn | male | 0 | 200 | 196 | 0.020 | 0.015 | 0.0 | 0.0 |
| lesion:gr32a_grn | male | 1 | 200 | 196 | 0.020 | 0.138 | 0.1 | 18.9 |
| lesion:gr32a_grn | mated_female | 0 | 200 | 198 | 0.010 | 0.005 | 0.0 | 1.5 |
| lesion:gr32a_grn | mated_female | 1 | 200 | 198 | 0.010 | 0.141 | 0.2 | 36.5 |
| lesion:gr32a_grn | virgin_female | 0 | 200 | 197 | 0.015 | 0.025 | 0.0 | 3.5 |
| lesion:gr32a_grn | virgin_female | 1 | 200 | 197 | 0.015 | 0.442 | 0.7 | 61.0 |
| lesion:or67d_orn | male | 0 | 200 | 197 | 0.015 | 0.000 | 0.0 | 0.0 |
| lesion:or67d_orn | male | 1 | 200 | 197 | 0.015 | 0.000 | 0.0 | 17.4 |
| lesion:or67d_orn | mated_female | 0 | 200 | 197 | 0.015 | 0.010 | 0.0 | 1.9 |
| lesion:or67d_orn | mated_female | 1 | 200 | 197 | 0.015 | 0.000 | 0.0 | 36.1 |
| lesion:or67d_orn | virgin_female | 0 | 200 | 199 | 0.005 | 0.015 | 0.0 | 3.6 |
| lesion:or67d_orn | virgin_female | 1 | 200 | 199 | 0.005 | 0.442 | 0.8 | 60.8 |

### `h0_test_m2_cva_fa` (descriptive; ceiling CAL-MALE at points [1])

- `h0_test_m2_cva_fa`: commit `e2b346a` (uncommitted changes), model `ambient+gap_junctions:antennal_lobe+sign_excitatory:f_cells_fore+vab3+edge_gain_exc:cva_bypass=0.5`

| Item | Point | a | b | Ratio | p | Passes |
|---|---|---|---|---|---|---|
| TEST-OR67D-MALE | 1 | 0.000 | 0.010 | 0.00 | 1 | no |
| TEST-GR32A-MALE | 1 | 0.122 | 0.010 | 12.00 | 2.8e-06 | yes |
| TEST-GR32A-MATED | 1 | 0.015 | 0.000 | - | 0.12 | no |

Cells:

| Condition | Profile | Point | Taps | Decided | Already singing | Yes rate | Song DN spikes | P1 spikes |
|---|---|---|---|---|---|---|---|---|
| baseline | male | 0 | 200 | 196 | 0.020 | 0.015 | 0.0 | 0.0 |
| baseline | male | 1 | 200 | 196 | 0.020 | 0.010 | 0.0 | 14.7 |
| baseline | mated_female | 0 | 200 | 198 | 0.010 | 0.005 | 0.0 | 1.7 |
| baseline | mated_female | 1 | 200 | 198 | 0.010 | 0.000 | 0.0 | 29.7 |
| baseline | virgin_female | 0 | 200 | 197 | 0.015 | 0.010 | 0.0 | 3.1 |
| baseline | virgin_female | 1 | 200 | 197 | 0.015 | 0.056 | 0.1 | 48.2 |
| lesion:gr32a_grn | male | 0 | 200 | 196 | 0.020 | 0.015 | 0.0 | 0.0 |
| lesion:gr32a_grn | male | 1 | 200 | 196 | 0.020 | 0.122 | 0.1 | 17.8 |
| lesion:gr32a_grn | mated_female | 0 | 200 | 198 | 0.010 | 0.005 | 0.0 | 1.4 |
| lesion:gr32a_grn | mated_female | 1 | 200 | 198 | 0.010 | 0.015 | 0.0 | 32.0 |
| lesion:gr32a_grn | virgin_female | 0 | 200 | 197 | 0.015 | 0.010 | 0.0 | 3.1 |
| lesion:gr32a_grn | virgin_female | 1 | 200 | 197 | 0.015 | 0.056 | 0.1 | 48.2 |
| lesion:or67d_orn | male | 0 | 200 | 197 | 0.015 | 0.000 | 0.0 | 0.0 |
| lesion:or67d_orn | male | 1 | 200 | 197 | 0.015 | 0.000 | 0.0 | 16.3 |
| lesion:or67d_orn | mated_female | 0 | 200 | 197 | 0.015 | 0.005 | 0.0 | 1.7 |
| lesion:or67d_orn | mated_female | 1 | 200 | 197 | 0.015 | 0.000 | 0.0 | 31.4 |
| lesion:or67d_orn | virgin_female | 0 | 200 | 199 | 0.005 | 0.005 | 0.0 | 3.3 |
| lesion:or67d_orn | virgin_female | 1 | 200 | 199 | 0.005 | 0.040 | 0.0 | 48.2 |

Scored at commit `e2b346a` with uncommitted changes.
