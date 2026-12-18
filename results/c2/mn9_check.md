# Shiu's MN9 check on MaleCNS (scaffold C6, DEC-007, DEC-011): reported, not tuned

Script `scripts/c2/mn9_check.py` (definitions in its docstring). One side's sugar GRNs, Shiu's rate grid (10-200 Hz), 30 trials of 1 s on the batched engine. Shiu's reference is his FlyWire model (Supplementary Table 1A; left-side drive, contralateral MN9_r). Shiu's stated target fraction: 0.8. Ignition: whole-network mean above 1 Hz (Huang et al. 2019, borrowed).

**Why two designs (ISS-009).** The design fixed first drove the left GRNs and read MN9_R. MN9_R is barely reconstructed in MaleCNS ("RT Hard to trace"; 556 input synapses against MN9_L's 6,012), found after that design's first run. The primary design mirrors it: right GRNs, contralateral MN9_L, Shiu's geometry. It was chosen after both results had been seen. Neither design changes the weight (DEC-007).

## primary: right GRNs, contralateral MN9_L

| Run | Driven | Contra fraction | Contra MN9 at 100 Hz | Contra max (at Hz) | Ipsi fraction |
|---|---|---|---|---|---|
| Shiu 2024, FlyWire, 0.275 mV | 21 | 0.70 | 65.7 | 93.2 (200) | 0.79 |
| 0.159 mV (baseline), shiu_sugar | 36 | 0.60 | 60.3 | 100.2 (200) | n/a |
| 0.159 mV (baseline), sugar_grn | 17 | 0.19 | 9.7 | 51.2 (200) | n/a |
| 0.275 mV (weight_scale), shiu_sugar | 36 | 0.77 | 107.3 | 138.7 (200) | 0.56 |
| 0.275 mV (weight_scale), sugar_grn | 17 | 0.61 | 65.0 | 107.4 (200) | 0.05 |

Contralateral MN9 rate (Hz) by sugar rate:

| Sugar Hz | Shiu | 0.159 mV (baseline), shiu_sugar | 0.159 mV (baseline), sugar_grn | 0.275 mV (weight_scale), shiu_sugar | 0.275 mV (weight_scale), sugar_grn |
|---|---|---|---|---|---|
| 10 | 0.0 | 0.0 | 0.0 | 12.7 | 11.2 |
| 20 | 0.0 | 0.3 | 0.0 | 23.0 | 18.1 |
| 30 | 0.3 | 2.6 | 0.3 | 38.4 | 21.7 |
| 40 | 4.8 | 7.8 | 1.0 | 47.4 | 34.3 |
| 50 | 19.4 | 15.6 | 1.6 | 58.4 | 34.6 |
| 60 | 36.4 | 27.4 | 2.2 | 69.8 | 38.0 |
| 70 | 50.0 | 36.6 | 4.1 | 81.5 | 47.0 |
| 80 | 58.1 | 44.1 | 4.9 | 88.2 | 50.1 |
| 90 | 62.1 | 53.3 | 6.9 | 99.1 | 56.2 |
| 100 | 65.7 | 60.3 | 9.7 | 107.3 | 65.0 |
| 110 | 70.9 | 65.4 | 14.5 | 109.7 | 71.1 |
| 120 | 75.0 | 71.7 | 19.3 | 116.1 | 74.7 |
| 130 | 78.9 | 78.6 | 24.9 | 121.6 | 79.6 |
| 140 | 80.9 | 84.1 | 29.6 | 124.2 | 85.4 |
| 150 | 83.7 | 86.1 | 31.6 | 130.7 | 89.3 |
| 160 | 84.6 | 91.0 | 36.9 | 130.2 | 92.2 |
| 170 | 88.5 | 92.6 | 40.1 | 133.3 | 97.0 |
| 180 | 89.2 | 95.2 | 44.3 | 135.4 | 100.8 |
| 190 | 91.9 | 98.3 | 48.5 | 137.3 | 104.0 |
| 200 | 93.2 | 100.2 | 51.2 | 138.7 | 107.4 |

Ignition (more than 167,111 spikes per trial) and spread:

| Run | Sugar Hz | Ignited / 30 | Spikes per trial: min / median / max | Nerve-cord share, median | Active neurons (Shiu) |
|---|---|---|---|---|---|
| 0.159 mV (baseline), shiu_sugar | 10 | 0 | 347 / 393 / 458 | 0.00 | 61 (45) |
| 0.159 mV (baseline), shiu_sugar | 50 | 0 | 3,291 / 3,680 / 4,176 | 0.02 | 356 (356) |
| 0.159 mV (baseline), shiu_sugar | 100 | 0 | 8,038 / 8,844 / 9,658 | 0.04 | 654 (410) |
| 0.159 mV (baseline), shiu_sugar | 200 | 0 | 18,082 / 19,135 / 19,944 | 0.06 | 812 (455) |
| 0.159 mV (baseline), sugar_grn | 10 | 0 | 145 / 174 / 201 | 0.00 | 27 (45) |
| 0.159 mV (baseline), sugar_grn | 50 | 0 | 1,562 / 2,009 / 2,269 | 0.06 | 157 (356) |
| 0.159 mV (baseline), sugar_grn | 100 | 0 | 4,169 / 4,661 / 4,990 | 0.06 | 229 (410) |
| 0.159 mV (baseline), sugar_grn | 200 | 0 | 8,229 / 9,186 / 10,985 | 0.05 | 599 (455) |
| 0.275 mV (weight_scale), shiu_sugar | 10 | 9 | 4,528 / 45,135 / 442,356 | 0.23 | 18,419 (45) |
| 0.275 mV (weight_scale), shiu_sugar | 50 | 8 | 38,354 / 77,986 / 490,013 | 0.21 | 18,479 (356) |
| 0.275 mV (weight_scale), shiu_sugar | 100 | 10 | 71,602 / 100,748 / 452,141 | 0.29 | 17,669 (410) |
| 0.275 mV (weight_scale), shiu_sugar | 200 | 10 | 80,860 / 108,578 / 448,168 | 0.19 | 17,025 (455) |
| 0.275 mV (weight_scale), sugar_grn | 10 | 12 | 197 / 40,164 / 402,616 | 0.20 | 18,183 (45) |
| 0.275 mV (weight_scale), sugar_grn | 50 | 15 | 50,046 / 204,323 / 477,568 | 0.14 | 18,628 (356) |
| 0.275 mV (weight_scale), sugar_grn | 100 | 13 | 49,302 / 85,833 / 491,090 | 0.21 | 18,616 (410) |
| 0.275 mV (weight_scale), sugar_grn | 200 | 10 | 64,361 / 97,117 / 516,003 | 0.32 | 17,340 (455) |

## pre-stated: left GRNs, contralateral MN9_R

| Run | Driven | Contra fraction | Contra MN9 at 100 Hz | Contra max (at Hz) | Ipsi fraction |
|---|---|---|---|---|---|
| Shiu 2024, FlyWire, 0.275 mV | 21 | 0.70 | 65.7 | 93.2 (200) | 0.79 |
| 0.159 mV (baseline), shiu_sugar | 32 | n/a | 0.0 | 0.0 (10) | 0.03 |
| 0.159 mV (baseline), sugar_grn | 17 | n/a | 0.0 | 0.0 (10) | 0.00 |
| 0.275 mV (weight_scale), shiu_sugar | 32 | 0.43 | 8.2 | 19.1 (200) | 0.70 |
| 0.275 mV (weight_scale), sugar_grn | 17 | 0.23 | 2.6 | 11.5 (200) | 0.59 |

Contralateral MN9 rate (Hz) by sugar rate:

| Sugar Hz | Shiu | 0.159 mV (baseline), shiu_sugar | 0.159 mV (baseline), sugar_grn | 0.275 mV (weight_scale), shiu_sugar | 0.275 mV (weight_scale), sugar_grn |
|---|---|---|---|---|---|
| 10 | 0.0 | 0.0 | 0.0 | 0.1 | 0.0 |
| 20 | 0.0 | 0.0 | 0.0 | 0.2 | 0.0 |
| 30 | 0.3 | 0.0 | 0.0 | 0.6 | 0.0 |
| 40 | 4.8 | 0.0 | 0.0 | 1.0 | 0.0 |
| 50 | 19.4 | 0.0 | 0.0 | 2.7 | 0.2 |
| 60 | 36.4 | 0.0 | 0.0 | 3.5 | 0.4 |
| 70 | 50.0 | 0.0 | 0.0 | 5.0 | 0.6 |
| 80 | 58.1 | 0.0 | 0.0 | 7.2 | 1.1 |
| 90 | 62.1 | 0.0 | 0.0 | 7.7 | 1.7 |
| 100 | 65.7 | 0.0 | 0.0 | 8.2 | 2.6 |
| 110 | 70.9 | 0.0 | 0.0 | 10.5 | 3.2 |
| 120 | 75.0 | 0.0 | 0.0 | 11.6 | 4.7 |
| 130 | 78.9 | 0.0 | 0.0 | 11.9 | 5.7 |
| 140 | 80.9 | 0.0 | 0.0 | 13.1 | 7.1 |
| 150 | 83.7 | 0.0 | 0.0 | 13.2 | 6.6 |
| 160 | 84.6 | 0.0 | 0.0 | 14.1 | 7.9 |
| 170 | 88.5 | 0.0 | 0.0 | 15.0 | 8.2 |
| 180 | 89.2 | 0.0 | 0.0 | 17.1 | 9.7 |
| 190 | 91.9 | 0.0 | 0.0 | 17.0 | 10.3 |
| 200 | 93.2 | 0.0 | 0.0 | 19.1 | 11.5 |

Ignition (more than 167,111 spikes per trial) and spread:

| Run | Sugar Hz | Ignited / 30 | Spikes per trial: min / median / max | Nerve-cord share, median | Active neurons (Shiu) |
|---|---|---|---|---|---|
| 0.159 mV (baseline), shiu_sugar | 10 | 0 | 285 / 341 / 373 | 0.00 | 40 (45) |
| 0.159 mV (baseline), shiu_sugar | 50 | 0 | 2,555 / 2,889 / 3,338 | 0.06 | 427 (356) |
| 0.159 mV (baseline), shiu_sugar | 100 | 0 | 5,494 / 5,678 / 6,080 | 0.01 | 529 (410) |
| 0.159 mV (baseline), shiu_sugar | 200 | 0 | 12,841 / 14,093 / 15,599 | 0.05 | 740 (455) |
| 0.159 mV (baseline), sugar_grn | 10 | 0 | 146 / 174 / 202 | 0.00 | 23 (45) |
| 0.159 mV (baseline), sugar_grn | 50 | 0 | 1,170 / 1,291 / 1,353 | 0.01 | 116 (356) |
| 0.159 mV (baseline), sugar_grn | 100 | 0 | 2,809 / 2,992 / 3,476 | 0.02 | 175 (410) |
| 0.159 mV (baseline), sugar_grn | 200 | 0 | 6,177 / 6,675 / 6,953 | 0.03 | 372 (455) |
| 0.275 mV (weight_scale), shiu_sugar | 10 | 4 | 339 / 11,749 / 418,291 | 0.22 | 16,954 (45) |
| 0.275 mV (weight_scale), shiu_sugar | 50 | 7 | 25,754 / 68,989 / 467,021 | 0.33 | 18,139 (356) |
| 0.275 mV (weight_scale), shiu_sugar | 100 | 12 | 59,491 / 98,015 / 478,430 | 0.31 | 17,799 (410) |
| 0.275 mV (weight_scale), shiu_sugar | 200 | 6 | 68,070 / 98,789 / 420,039 | 0.30 | 17,344 (455) |
| 0.275 mV (weight_scale), sugar_grn | 10 | 0 | 164 / 245 / 10,101 | 0.03 | 5,617 (45) |
| 0.275 mV (weight_scale), sugar_grn | 50 | 6 | 32,797 / 67,270 / 448,965 | 0.23 | 18,318 (356) |
| 0.275 mV (weight_scale), sugar_grn | 100 | 13 | 51,894 / 90,774 / 507,497 | 0.20 | 18,198 (410) |
| 0.275 mV (weight_scale), sugar_grn | 200 | 4 | 59,837 / 95,090 / 497,520 | 0.37 | 17,275 (455) |

Every trial's total spike count and nerve-cord share are in `mn9_check.json`, so any other ignition threshold can be read off without a rerun.

Run at commit `25c3201`.
