# ISS-013 loop check

Script `scripts/c2/loop_check.py`. Wiring alone, MaleCNS weight 0.159 mV, torch:cuda:float32+fused, 32 trials per case (seed 4000). Each drive is on for 50 ms, then off until 500 ms. Over the last 200 ms, per trial: ignited = network mean at least 1 Hz (ignition criterion); sings = any song-neuron spike; any spike = any neuron. vPR1 = AN08B074/084 (10 neurons); excitatory ALLN = antennal-lobe local neurons with sign +1 (161). Silencing here is diagnostic, not a study condition.

| Case | song spikes in pulse | song spikes after offset (per 50 ms bin) | network Hz, last bin | ignited | sings | any spike | neurons active in tail |
|---|---|---|---|---|---|---|---|
| song_dn 50 Hz | 10.4 | 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 | 0.000 | 0.00 | 0.00 | 0.00 | 0 |
| song_dn 50 Hz, vPR1 silenced | 10.4 | 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 | 0.000 | 0.00 | 0.00 | 0.00 | 0 |
| song_dn 200 Hz | 38.5 | 0.1 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 | 0.000 | 0.00 | 0.00 | 0.00 | 0 |
| song_dn 200 Hz, vPR1 silenced | 38.5 | 0.1 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 | 0.000 | 0.00 | 0.00 | 0.00 | 0 |
| p1 10 Hz | 2.4 | 0.2 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 | 0.000 | 0.00 | 0.00 | 0.00 | 0 |
| p1 50 Hz | 9.7 | 0.9 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 | 0.001 | 0.00 | 0.00 | 0.09 | 29 |
| f_cells_fore 38 Hz | 0.0 | 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 | 0.000 | 0.00 | 0.00 | 0.00 | 0 |
| f_cells_fore 81 Hz | 0.0 | 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 | 0.000 | 0.00 | 0.00 | 0.00 | 0 |
| m_cells_fore 10 Hz | 0.0 | 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 | 0.000 | 0.00 | 0.00 | 0.00 | 0 |
| m_cells_fore 200 Hz | 0.0 | 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 | 0.000 | 0.00 | 0.00 | 0.00 | 0 |
| gr32a_grn 10 Hz | 0.0 | 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 | 0.000 | 0.00 | 0.00 | 0.00 | 0 |
| gr32a_grn 200 Hz | 0.0 | 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 | 0.000 | 0.00 | 0.00 | 0.00 | 0 |
| or67d_orn 10 Hz | 1.5 | 1.1 0.1 1.3 0.5 0.7 1.0 0.8 0.9 0.8 | 1.189 | 1.00 | 1.00 | 1.00 | 5523 |
| or67d_orn 200 Hz | 4.2 | 0.0 0.3 1.3 0.7 1.0 0.6 0.9 0.7 0.7 | 1.202 | 1.00 | 0.91 | 1.00 | 5551 |
| or67d_orn 10 Hz, excitatory ALLN silenced | 0.0 | 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 | 0.001 | 0.00 | 0.00 | 0.50 | 12 |
| or67d_orn 200 Hz, excitatory ALLN silenced | 4.8 | 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 | 0.002 | 0.00 | 0.00 | 0.06 | 196 |

## Each ORN type alone (10 Hz pulse)

36 of 53 ORN types ignite the network in at least one trial; 13 in every trial.

| ORN type | neurons | ignited | network Hz, tail |
|---|---|---|---|
| ORN_DA1 | 204 | 1.00 | 1.190 |
| ORN_DC1 | 32 | 1.00 | 1.191 |
| ORN_DM1 | 74 | 1.00 | 1.197 |
| ORN_DM3 | 63 | 1.00 | 1.194 |
| ORN_DM4 | 32 | 1.00 | 1.194 |
| ORN_DP1l | 33 | 1.00 | 1.188 |
| ORN_DP1m | 31 | 1.00 | 1.193 |
| ORN_VA1d | 132 | 1.00 | 1.189 |
| ORN_VA2 | 83 | 1.00 | 1.189 |
| ORN_VA6 | 63 | 1.00 | 1.192 |
| ORN_VL1 | 82 | 1.00 | 1.190 |
| ORN_VL2a | 98 | 1.00 | 1.192 |
| ORN_VL2p | 45 | 1.00 | 1.190 |
| ORN_DL5 | 43 | 0.97 | 1.149 |
| ORN_VA1v | 130 | 0.97 | 1.152 |
| ORN_DL1 | 83 | 0.94 | 1.114 |
| ORN_VC1 | 29 | 0.88 | 1.038 |
| ORN_VC2 | 32 | 0.88 | 1.040 |
| ORN_VM6v | 34 | 0.88 | 1.043 |
| ORN_DC3 | 35 | 0.84 | 1.007 |
| ORN_DL2v | 23 | 0.84 | 1.005 |
| ORN_VM5d | 84 | 0.81 | 0.967 |
| ORN_DM2 | 54 | 0.69 | 0.819 |
| ORN_VM5v | 34 | 0.59 | 0.708 |
| ORN_DM6 | 58 | 0.56 | 0.667 |
| ORN_DL2d | 15 | 0.53 | 0.631 |
| ORN_VA3 | 30 | 0.50 | 0.594 |
| ORN_VA7l | 29 | 0.38 | 0.445 |
| ORN_VA5 | 16 | 0.28 | 0.333 |
| ORN_VM1 | 33 | 0.16 | 0.185 |
| ORN_D | 28 | 0.09 | 0.113 |
| ORN_VA4 | 34 | 0.06 | 0.074 |
| ORN_VC5 | 31 | 0.06 | 0.074 |
| ORN_VM3 | 43 | 0.06 | 0.074 |
| ORN_V | 55 | 0.03 | 0.037 |
| ORN_VM4 | 78 | 0.03 | 0.037 |
| ORN_DA2 | 48 | 0.00 | 0.000 |
| ORN_DA3 | 34 | 0.00 | 0.000 |
| ORN_DA4l | 33 | 0.00 | 0.000 |
| ORN_DA4m | 35 | 0.00 | 0.000 |
| ORN_DC2 | 22 | 0.00 | 0.000 |
| ORN_DC4 | 23 | 0.00 | 0.000 |
| ORN_DL3 | 103 | 0.00 | 0.000 |
| ORN_DL4 | 62 | 0.00 | 0.000 |
| ORN_DM5 | 35 | 0.00 | 0.000 |
| ORN_VA7m | 24 | 0.00 | 0.000 |
| ORN_VC3 | 34 | 0.00 | 0.000 |
| ORN_VC4 | 38 | 0.00 | 0.000 |
| ORN_VM2 | 41 | 0.00 | 0.000 |
| ORN_VM6l | 14 | 0.00 | 0.000 |
| ORN_VM6m | 25 | 0.00 | 0.000 |
| ORN_VM7d | 36 | 0.00 | 0.000 |
| ORN_VM7v | 25 | 0.00 | 0.000 |

pC1_14a and vPR1 spikes per bin are in the JSON.

git 76037c5, clean tree: True.
