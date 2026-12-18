# F-A: the cVA bypass gain fitted on CAL-OR67D-FEMALE-DA (DEC-039; post hoc, post-test-set)

Run fa_bypass_fit_da (model ambient+gap_junctions:antennal_lobe+sign_excitatory:f_cells_fore+vab3+edge_gain:mal->p1=0.138). Fit target, declared before the run: CAL-OR67D-FEMALE-DA; the chosen gain is the largest g whose item passes (band rule, one-sided Fisher). The item is a fit target from here on, not validation.

g = 1.0 rows equal the before model (calibration_m2_cva_da): True.

| g | outcome | point | virgin yes (n) | Or67d female yes (n) | p | P1 virgin / Or67d | already singing (virgin, Or67d) |
|---|---|---|---|---|---|---|---|
| 1.0 | cant_tell | 0 | 0.021 (195) | 0.016 (193) | 0.51 | 3.8 / 3.6 | 5, 7 |
| 1.0 | fail | 1 | 0.462 (195) | 0.933 (193) | 1 | 61.3 / 51.4 | 5, 7 |
| 1.0 | **fail** | all | | | | | |
| 0.75 | cant_tell | 0 | 0.021 (195) | 0.020 (199) | 0.63 | 3.8 / 3.6 | 5, 1 |
| 0.75 | fail | 1 | 0.462 (195) | 0.683 (199) | 1 | 61.3 / 51.1 | 5, 1 |
| 0.75 | **fail** | all | | | | | |
| 0.5 | cant_tell | 0 | 0.021 (195) | 0.020 (199) | 0.63 | 3.8 / 3.6 | 5, 1 |
| 0.5 | pass | 1 | 0.462 (195) | 0.276 (199) | 0.0001 | 61.3 / 51.7 | 5, 1 |
| 0.5 | **pass** | all | | | | | |
| 0.25 | cant_tell | 0 | 0.021 (195) | 0.020 (199) | 0.63 | 3.8 / 3.6 | 5, 1 |
| 0.25 | pass | 1 | 0.462 (195) | 0.186 (199) | 3.2e-09 | 61.3 / 51.7 | 5, 1 |
| 0.25 | **pass** | all | | | | | |
| 0.0 | cant_tell | 0 | 0.021 (195) | 0.020 (199) | 0.63 | 3.8 / 3.6 | 5, 1 |
| 0.0 | pass | 1 | 0.462 (195) | 0.186 (199) | 3.2e-09 | 61.3 / 51.7 | 5, 1 |
| 0.0 | **pass** | all | | | | | |

Chosen gain: 0.5.

Scored at commit `56cb78f`.
