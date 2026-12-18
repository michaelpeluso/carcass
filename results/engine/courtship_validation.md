# Engine validation on the courtship drives (ISS-004)

Script `scripts/engine/courtship_validation.py`. Brian2 reference against the batched engine on the GPU, 30 taps of 500 ms per drive and engine, MaleCNS weight 0.159 mV. Gate (amended, `gpu_validation.md`): GPU-vs-Brian2 split-half r within Brian2's own 5th-95th percentile range, and ignited-trial fractions not different (Fisher p > 0.05).

| Drive | Brian2 vs Brian2 r (5th-95th) | GPU vs Brian2 r | Ignited B2 / GPU (p) | Yes B2 / GPU (p) | Song DN spikes B2 / GPU (p) | P1 spikes B2 / GPU (p) | Gate |
|---|---|---|---|---|---|---|---|
| virgin_female (F cells, measured rate) | -0.029 (-0.149-0.149) | 0.050 | 0 / 0 (1.00) | 0 / 0 (1.00) | 0.0 / 0.0 (1.00) | 0.0 / 0.0 (1.00) | pass |
| male (high end of sweeps) | 1.000 (0.999-1.000) | 1.000 | 30 / 30 (1.00) | 30 / 30 (1.00) | 19.6 / 19.2 (0.82) | 1.7 / 1.8 (0.76) | pass |
| P1 activation 10 Hz | 0.997 (0.995-0.998) | 0.997 | 0 / 0 (1.00) | 30 / 30 (1.00) | 24.6 / 24.3 (0.82) | 793.4 / 797.2 (0.36) | pass |
| P1 activation 50 Hz | 0.998 (0.997-0.999) | 0.998 | 0 / 0 (1.00) | 30 / 30 (1.00) | 79.9 / 78.3 (0.09) | 3986.6 / 3968.0 (0.33) | pass |

Run at commit `e9a9d2b`.
