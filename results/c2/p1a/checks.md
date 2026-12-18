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

## cVA-corrected (DEC-035), files calibration_m2_cva_fa, calibration_shuffled_m2_cva_fa, calibration_m2_cva_da_fa, h2_lesions_m2_da_cva

Runs read from `results/c2/ladder_f1`:

- `calibration_m2_cva_fa`: commit `b828f8b`, model `ambient+gap_junctions:antennal_lobe+sign_excitatory:f_cells_fore+vab3+edge_gain_exc:cva_bypass=0.5`, pre-tap {'or67d_orn': 9} Hz
- `calibration_shuffled_m2_cva_fa`: commit `bfb2f72`, model `ambient+gap_junctions:antennal_lobe+sign_excitatory:f_cells_fore+vab3+edge_gain_exc:cva_bypass=0.5`
- `h2_lesions_m2_da_cva`: not run

C3a: not triggered (baseline virgin female {0: 0.020512820512820513, 1: 0.05128205128205128}, male {0: 0.0, 1: 0.0707070707070707}).

| Item | Point | a | b | Ratio | p | Passes |
|---|---|---|---|---|---|---|
| CAL-FEMALE-NOCUE | 0 | 0.021 | 0.005 | 4.06 | 0.18 | no |
| CAL-FEMALE-NOCUE | 1 | 0.051 | 0.005 | 10.15 | 0.005 | yes |
| CAL-FEMALE-SHUFFLED | 0 | 0.021 | 0.000 | - | 0.058 | no |
| CAL-FEMALE-SHUFFLED | 1 | 0.051 | 0.000 | - | 0.00076 | yes |
| CAL-MALE (descriptive since DEC-037) | 0 | 0.000 | 0.021 | 0.00 | 0.06 | no |
| CAL-MALE (descriptive since DEC-037) | 1 | 0.071 | 0.051 | 1.38 | 0.84 | no |
| CAL-MATED (descriptive since DEC-037) | 0 | 0.015 | 0.021 | 0.74 | 0.49 | no |
| CAL-MATED (descriptive since DEC-037) | 1 | 0.035 | 0.051 | 0.69 | 0.3 | no |
| CAL-OR67D-FEMALE (descriptive since DEC-037) | 0 | 0.010 | 0.021 | 0.49 | 0.33 | no |
| CAL-OR67D-FEMALE (descriptive since DEC-037) | 1 | 0.025 | 0.051 | 0.49 | 0.14 | no |
| CAL-P1-GRADED | 1 | 72.795 | 22.425 | 3.25 | 1.5e-67 | yes |
| CAL-P1-THRESHOLD | 1 | 1.000 | 1.000 | 1.00 | 1 | no |

Calibration cells (shuffles pooled):

| Condition | Profile | Point | Taps | Decided | Already singing | Yes rate | Song DN spikes | P1 spikes |
|---|---|---|---|---|---|---|---|---|
| baseline | male | 0 | 200 | 198 | 0.010 | 0.000 | 0.0 | 0.0 |
| baseline | male | 1 | 200 | 198 | 0.010 | 0.071 | 0.1 | 0.3 |
| baseline | mated_female | 0 | 200 | 198 | 0.010 | 0.015 | 0.0 | 1.7 |
| baseline | mated_female | 1 | 200 | 198 | 0.010 | 0.035 | 0.0 | 26.9 |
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

H2 file: not run.

## Discrimination in the dopamine state (DEC-037)

Post-test-set (DEC-032) and post hoc (DEC-037): the male item's pass in this state was seen first, in the H2 file's cells. CAL-MALE, CAL-MATED and CAL-OR67D-FEMALE copy wild-type flies, so they are scored here as the -DA items (experiments/ladder/discrimination_da.yaml, pre-registered); the tables above report them descriptively for the wiring alone. A point scores only where the virgin female's yes rate is in the band; one-sided Fisher; taps already singing are dropped from both cells.

- `calibration_m2_cva_da_fa`: commit `b828f8b`, model `ambient+gap_junctions:antennal_lobe+sign_excitatory:f_cells_fore+vab3+edge_gain:mal->p1=0.138+edge_gain_exc:cva_bypass=0.5`, pre-tap {'or67d_orn': 9} Hz, ledger digest `448a7471f7ff`

### CAL-MALE-DA (kurtovic2007 Fig. 2a-b (CI ~80% vs ~10%); clowney2015 Fig. 1G-I (male contact barely excites P1)): pass

male against virgin_female, model `ambient+gap_junctions:antennal_lobe+sign_excitatory:f_cells_fore+vab3+edge_gain:mal->p1=0.138+edge_gain_exc:cva_bypass=0.5`; band [0.1, 0.9], alpha 0.05.

| Point | male yes | virgin_female yes | n (a, b) | p | Outcome |
|---|---|---|---|---|---|
| 0 | 0.000 | 0.021 | 198, 195 | 0.06 | cant_tell |
| 1 | 0.066 | 0.462 | 198, 195 | 2e-20 | pass |

### CAL-MATED-DA (zhang2018 Table S1 rows 46-47 (wild type, 46.6% vs 6.4% per tap, n = 48 and 51); kurtovic2007 Fig. 3): pass

mated_female against virgin_female, model `ambient+gap_junctions:antennal_lobe+sign_excitatory:f_cells_fore+vab3+edge_gain:mal->p1=0.138+edge_gain_exc:cva_bypass=0.5`; band [0.1, 0.9], alpha 0.05.

| Point | mated_female yes | virgin_female yes | n (a, b) | p | Outcome |
|---|---|---|---|---|---|
| 0 | 0.015 | 0.021 | 198, 195 | 0.49 | cant_tell |
| 1 | 0.126 | 0.462 | 198, 195 | 1e-13 | pass |

### CAL-OR67D-FEMALE-DA (kurtovic2007 Fig. 4c (DEC-022)): pass

or67d_female against virgin_female, model `ambient+gap_junctions:antennal_lobe+sign_excitatory:f_cells_fore+vab3+edge_gain:mal->p1=0.138+edge_gain_exc:cva_bypass=0.5`; band [0.1, 0.9], alpha 0.05.

| Point | or67d_female yes | virgin_female yes | n (a, b) | p | Outcome |
|---|---|---|---|---|---|
| 0 | 0.020 | 0.021 | 199, 195 | 0.63 | cant_tell |
| 1 | 0.276 | 0.462 | 199, 195 | 0.0001 | pass |

Dopamine-state cells:

| Condition | Profile | Point | Taps | Decided | Already singing | Yes rate | Song DN spikes | P1 spikes |
|---|---|---|---|---|---|---|---|---|
| baseline | male | 0 | 200 | 198 | 0.010 | 0.000 | 0.0 | 0.0 |
| baseline | male | 1 | 200 | 198 | 0.010 | 0.066 | 0.1 | 0.4 |
| baseline | mated_female | 0 | 200 | 198 | 0.010 | 0.015 | 0.0 | 1.9 |
| baseline | mated_female | 1 | 200 | 198 | 0.010 | 0.126 | 0.1 | 30.5 |
| baseline | no_cue | 0 | 200 | 198 | 0.010 | 0.005 | 0.0 | 0.0 |
| baseline | no_cue | 1 | 200 | 198 | 0.010 | 0.005 | 0.0 | 0.0 |
| baseline | or67d_female | 0 | 200 | 199 | 0.005 | 0.020 | 0.0 | 3.6 |
| baseline | or67d_female | 1 | 200 | 199 | 0.005 | 0.276 | 0.4 | 51.7 |
| baseline | virgin_female | 0 | 200 | 195 | 0.025 | 0.021 | 0.0 | 3.8 |
| baseline | virgin_female | 1 | 200 | 195 | 0.025 | 0.462 | 0.9 | 61.3 |

## P1a activation (DEC-043)

Post-test-set (DEC-032). CAL-P1-GRADED and CAL-P1-THRESHOLD by their own split.yaml rules, with p1a_activation (pC1_4a, 4b, 12b; Hoopfer et al. 2015's P1a split, Rubin et al. 2026) in place of p1_activation (all 148 pC1 cells); scored in the fitted dopamine state, descriptive on the wiring alone (DEC-037's genotype rule). Before = all pC1 on the state's calibration file.

### dopamine state (items scored)

- `p1a_m2_cva_da_fa`: commit `e52befa`, model `ambient+gap_junctions:antennal_lobe+sign_excitatory:f_cells_fore+vab3+edge_gain:mal->p1=0.138+edge_gain_exc:cva_bypass=0.5`
- `calibration_m2_cva_da_fa`: commit `b828f8b`, model `ambient+gap_junctions:antennal_lobe+sign_excitatory:f_cells_fore+vab3+edge_gain:mal->p1=0.138+edge_gain_exc:cva_bypass=0.5`

Leak check (no_cue against the calibration, tap by tap): no leak (400 taps equal)

| Item | Point | a | b | Ratio | p | Passes |
|---|---|---|---|---|---|---|
| CAL-P1-GRADED (scored) | 1 | 2.215 | 0.035 | 63.29 | 1e-60 | yes |
| CAL-P1-THRESHOLD (scored) | 1 | 0.874 | 0.035 | 24.86 | 1.7e-74 | yes |
| CAL-P1-GRADED (before: all pC1) | - | - | - | - | - | not scored (a cell has no rows; was it run?) |
| CAL-P1-THRESHOLD (before: all pC1) | - | - | - | - | - | not scored (a cell has no rows; was it run?) |

P1a cells:

| Condition | Profile | Point | Taps | Decided | Already singing | Yes rate | Song DN spikes | P1 spikes |
|---|---|---|---|---|---|---|---|---|
| baseline | no_cue | 0 | 200 | 198 | 0.010 | 0.005 | 0.0 | 0.0 |
| baseline | no_cue | 1 | 200 | 198 | 0.010 | 0.005 | 0.0 | 0.0 |
| baseline | p1a_activation | 0 | 200 | 199 | 0.005 | 0.035 | 0.0 | 60.0 |
| baseline | p1a_activation | 1 | 200 | 199 | 0.005 | 0.874 | 2.2 | 344.3 |

### wiring alone (items descriptive)

- `p1a_m2_cva_fa`: commit `e52befa`, model `ambient+gap_junctions:antennal_lobe+sign_excitatory:f_cells_fore+vab3+edge_gain_exc:cva_bypass=0.5`
- `calibration_m2_cva_fa`: commit `b828f8b`, model `ambient+gap_junctions:antennal_lobe+sign_excitatory:f_cells_fore+vab3+edge_gain_exc:cva_bypass=0.5`

Leak check (no_cue against the calibration, tap by tap): no leak (400 taps equal)

| Item | Point | a | b | Ratio | p | Passes |
|---|---|---|---|---|---|---|
| CAL-P1-GRADED (descriptive) | 1 | 2.190 | 0.035 | 62.57 | 3.5e-61 | yes |
| CAL-P1-THRESHOLD (descriptive) | 1 | 0.879 | 0.035 | 25.00 | 2.1e-75 | yes |
| CAL-P1-GRADED (before: all pC1) | 1 | 72.795 | 22.425 | 3.25 | 1.5e-67 | yes |
| CAL-P1-THRESHOLD (before: all pC1) | 1 | 1.000 | 1.000 | 1.00 | 1 | no |

P1a cells:

| Condition | Profile | Point | Taps | Decided | Already singing | Yes rate | Song DN spikes | P1 spikes |
|---|---|---|---|---|---|---|---|---|
| baseline | no_cue | 0 | 200 | 198 | 0.010 | 0.005 | 0.0 | 0.0 |
| baseline | no_cue | 1 | 200 | 198 | 0.010 | 0.005 | 0.0 | 0.0 |
| baseline | p1a_activation | 0 | 200 | 199 | 0.005 | 0.035 | 0.0 | 60.0 |
| baseline | p1a_activation | 1 | 200 | 199 | 0.005 | 0.879 | 2.2 | 344.2 |

Scored at commit `2ffdd21` with uncommitted changes.
