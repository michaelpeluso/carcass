# Calibration scores (split.yaml, frozen)

Script `scripts/c2/score.py`. One-sided tests at alpha 0.05 (Fisher exact on yes counts, Mann-Whitney U on spike counts); an item passes only at every listed sweep point. Sweep point 0/1 = the low/high end of each cue's sweep. Rules applied in the split's order: C3a per model, C5, ceiling.

## Model: wiring

C3a: baseline virgin female yes rate 0: 0.000, 1: 0.000; male 0: 1.000, 1: 1.000; not triggered (primary yes rule kept).

| Item | Point | a | b | Ratio | p | Passes |
|---|---|---|---|---|---|---|
| CAL-FEMALE-NOCUE | 0 | 0.000 | 0.000 | - | 1 | no |
| CAL-FEMALE-NOCUE | 1 | 0.000 | 0.000 | - | 1 | no |
| CAL-FEMALE-SHUFFLED | 0 | 0.000 | 0.000 | - | 1 | no |
| CAL-FEMALE-SHUFFLED | 1 | 0.000 | 0.000 | - | 1 | no |
| CAL-MALE | 0 | 1.000 | 0.000 | - | 1 | no |
| CAL-MALE | 1 | 1.000 | 0.000 | - | 1 | no |
| CAL-MATED | 0 | 1.000 | 0.000 | - | 1 | no |
| CAL-MATED | 1 | 1.000 | 0.000 | - | 1 | no |
| CAL-P1-GRADED | 1 | 79.710 | 24.560 | 3.25 | 1.6e-67 | yes |
| CAL-P1-THRESHOLD | 1 | 1.000 | 1.000 | 1.00 | 1 | no |

Ceiling (CAL-MALE) passes at sweep points: none.

Cells (shuffles pooled):

| Condition | Profile | Point | Taps | Yes rate | Song DN spikes | P1 spikes |
|---|---|---|---|---|---|---|
| baseline | male | 0 | 200 | 1.000 | 10.1 | 0.0 |
| baseline | male | 1 | 200 | 1.000 | 19.8 | 2.0 |
| baseline | mated_female | 0 | 200 | 1.000 | 10.0 | 0.0 |
| baseline | mated_female | 1 | 200 | 1.000 | 30.6 | 5.2 |
| baseline | no_cue | 0 | 200 | 0.000 | 0.0 | 0.0 |
| baseline | no_cue | 1 | 200 | 0.000 | 0.0 | 0.0 |
| baseline | p1_activation | 0 | 200 | 1.000 | 24.6 | 787.9 |
| baseline | p1_activation | 1 | 200 | 1.000 | 79.7 | 3996.6 |
| baseline | virgin_female | 0 | 200 | 0.000 | 0.0 | 0.0 |
| baseline | virgin_female | 1 | 200 | 0.000 | 0.0 | 0.0 |
| shuffled_wiring | virgin_female | 0 | 200 | 0.000 | 0.0 | 0.0 |
| shuffled_wiring | virgin_female | 1 | 200 | 0.000 | 0.0 | 0.0 |

## Model: sign_excitatory:f_cells_fore+vab3

C3a: baseline virgin female yes rate 0: 0.000, 1: 0.000; male 0: 1.000, 1: 1.000; not triggered (primary yes rule kept).

| Item | Point | a | b | Ratio | p | Passes |
|---|---|---|---|---|---|---|
| CAL-FEMALE-NOCUE | 0 | 0.000 | 0.000 | - | 1 | no |
| CAL-FEMALE-NOCUE | 1 | 0.000 | 0.000 | - | 1 | no |
| CAL-FEMALE-SHUFFLED | 0 | 0.000 | 0.000 | - | 1 | no |
| CAL-FEMALE-SHUFFLED | 1 | 0.000 | 0.000 | - | 1 | no |
| CAL-MALE | 0 | 1.000 | 0.000 | - | 1 | no |
| CAL-MALE | 1 | 1.000 | 0.000 | - | 1 | no |
| CAL-MATED | 0 | 1.000 | 0.000 | - | 1 | no |
| CAL-MATED | 1 | 1.000 | 0.000 | - | 1 | no |
| CAL-P1-GRADED | 1 | 79.710 | 24.560 | 3.25 | 1.6e-67 | yes |
| CAL-P1-THRESHOLD | 1 | 1.000 | 1.000 | 1.00 | 1 | no |

Ceiling (CAL-MALE) passes at sweep points: none.

Cells (shuffles pooled):

| Condition | Profile | Point | Taps | Yes rate | Song DN spikes | P1 spikes |
|---|---|---|---|---|---|---|
| baseline | male | 0 | 200 | 1.000 | 10.1 | 0.0 |
| baseline | male | 1 | 200 | 1.000 | 8.5 | 47.7 |
| baseline | mated_female | 0 | 200 | 1.000 | 9.5 | 2.1 |
| baseline | mated_female | 1 | 200 | 1.000 | 16.0 | 67.0 |
| baseline | no_cue | 0 | 200 | 0.000 | 0.0 | 0.0 |
| baseline | no_cue | 1 | 200 | 0.000 | 0.0 | 0.0 |
| baseline | p1_activation | 0 | 200 | 1.000 | 24.6 | 787.9 |
| baseline | p1_activation | 1 | 200 | 1.000 | 79.7 | 3996.6 |
| baseline | virgin_female | 0 | 200 | 0.000 | 0.0 | 3.2 |
| baseline | virgin_female | 1 | 200 | 0.000 | 0.0 | 45.5 |
| shuffled_wiring | virgin_female | 0 | 200 | 0.000 | 0.0 | 0.1 |
| shuffled_wiring | virgin_female | 1 | 200 | 0.000 | 0.0 | 0.6 |

## C5 rule

C5 triggered: yes. female items fail with C5 too: calibration stops; the H0 test runs for the wiring alone.

Scored at commit `e8180a9`.
