# ISS-013 loop check

Script `scripts/c2/loop_check.py`. Rung M2's tables without its background (C11 gap junctions, eLN set alln_ground_truth_acetylcholine, then C5; gap pairs {'eln_pn': 12592, 'eln_eln': 1081, 'pn_pn': 859}, k eln_pn 0.001085, eln_eln 0.032441, pn_pn 0.007995, 175,798 chemical synapses removed; 71 neurons made excitatory), MaleCNS weight 0.159 mV, torch:cuda:float64+fused, 32 trials per case (seed 4000). Each drive is on for 50 ms, then off until 500 ms. Over the last 200 ms, per trial: ignited = network mean at least 1 Hz (ignition criterion); sings = any song-neuron spike; any spike = any neuron. vPR1 = AN08B074/084 (10 neurons); excitatory ALLN = antennal-lobe local neurons with sign +1 (161). Silencing here is diagnostic, not a study condition.

| Case | song spikes in pulse | song spikes after offset (per 50 ms bin) | network Hz, last bin | ignited | sings | any spike | neurons active in tail |
|---|---|---|---|---|---|---|---|
| song_dn 50 Hz | 10.2 | 0.1 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 | 0.000 | 0.00 | 0.00 | 0.00 | 0 |
| song_dn 50 Hz, vPR1 silenced | 10.2 | 0.1 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 | 0.000 | 0.00 | 0.00 | 0.00 | 0 |
| song_dn 200 Hz | 39.0 | 0.1 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 | 0.000 | 0.00 | 0.00 | 0.00 | 0 |
| song_dn 200 Hz, vPR1 silenced | 39.0 | 0.1 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 | 0.000 | 0.00 | 0.00 | 0.00 | 0 |
| p1 10 Hz | 2.5 | 0.2 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 | 0.000 | 0.00 | 0.00 | 0.00 | 0 |
| p1 50 Hz | 9.3 | 0.7 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 | 0.000 | 0.00 | 0.00 | 0.03 | 29 |
| f_cells_fore 38 Hz | 0.0 | 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 | 0.000 | 0.00 | 0.00 | 0.00 | 0 |
| f_cells_fore 81 Hz | 0.0 | 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 | 0.000 | 0.00 | 0.00 | 0.00 | 0 |
| m_cells_fore 10 Hz | 0.0 | 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 | 0.000 | 0.00 | 0.00 | 0.00 | 0 |
| m_cells_fore 200 Hz | 0.0 | 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 | 0.000 | 0.00 | 0.00 | 0.00 | 0 |
| gr32a_grn 10 Hz | 0.0 | 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 | 0.000 | 0.00 | 0.00 | 0.00 | 0 |
| gr32a_grn 200 Hz | 0.0 | 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 | 0.000 | 0.00 | 0.00 | 0.00 | 0 |
| or67d_orn 10 Hz | 0.0 | 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 | 0.454 | 0.00 | 0.00 | 1.00 | 2107 |
| or67d_orn 200 Hz | 4.9 | 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 | 0.463 | 0.00 | 0.00 | 1.00 | 2097 |
| or67d_orn 10 Hz, excitatory ALLN silenced | 0.0 | 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 | 0.001 | 0.00 | 0.00 | 0.56 | 12 |
| or67d_orn 200 Hz, excitatory ALLN silenced | 4.8 | 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 | 0.000 | 0.00 | 0.00 | 0.00 | 0 |

## Each ORN type alone (10 Hz pulse)

0 of 53 ORN types ignite the network in at least one trial; 0 in every trial.

| ORN type | neurons | ignited | network Hz, tail |
|---|---|---|---|
| ORN_D | 28 | 0.00 | 0.099 |
| ORN_DA1 | 204 | 0.00 | 0.435 |
| ORN_DA2 | 48 | 0.00 | 0.000 |
| ORN_DA3 | 34 | 0.00 | 0.000 |
| ORN_DA4l | 33 | 0.00 | 0.000 |
| ORN_DA4m | 35 | 0.00 | 0.000 |
| ORN_DC1 | 32 | 0.00 | 0.454 |
| ORN_DC2 | 22 | 0.00 | 0.000 |
| ORN_DC3 | 35 | 0.00 | 0.336 |
| ORN_DC4 | 23 | 0.00 | 0.000 |
| ORN_DL1 | 83 | 0.00 | 0.042 |
| ORN_DL2d | 15 | 0.00 | 0.000 |
| ORN_DL2v | 23 | 0.00 | 0.056 |
| ORN_DL3 | 103 | 0.00 | 0.000 |
| ORN_DL4 | 62 | 0.00 | 0.000 |
| ORN_DL5 | 43 | 0.00 | 0.151 |
| ORN_DM1 | 74 | 0.00 | 0.435 |
| ORN_DM2 | 54 | 0.00 | 0.014 |
| ORN_DM3 | 63 | 0.00 | 0.000 |
| ORN_DM4 | 32 | 0.00 | 0.228 |
| ORN_DM5 | 35 | 0.00 | 0.000 |
| ORN_DM6 | 58 | 0.00 | 0.000 |
| ORN_DP1l | 33 | 0.00 | 0.454 |
| ORN_DP1m | 31 | 0.00 | 0.453 |
| ORN_V | 55 | 0.00 | 0.000 |
| ORN_VA1d | 132 | 0.00 | 0.453 |
| ORN_VA1v | 130 | 0.00 | 0.391 |
| ORN_VA2 | 83 | 0.00 | 0.455 |
| ORN_VA3 | 30 | 0.00 | 0.184 |
| ORN_VA4 | 34 | 0.00 | 0.028 |
| ORN_VA5 | 16 | 0.00 | 0.015 |
| ORN_VA6 | 63 | 0.00 | 0.450 |
| ORN_VA7l | 29 | 0.00 | 0.126 |
| ORN_VA7m | 24 | 0.00 | 0.000 |
| ORN_VC1 | 29 | 0.00 | 0.264 |
| ORN_VC2 | 32 | 0.00 | 0.367 |
| ORN_VC3 | 34 | 0.00 | 0.000 |
| ORN_VC4 | 38 | 0.00 | 0.000 |
| ORN_VC5 | 31 | 0.00 | 0.000 |
| ORN_VL1 | 82 | 0.00 | 0.098 |
| ORN_VL2a | 98 | 0.00 | 0.453 |
| ORN_VL2p | 45 | 0.00 | 0.456 |
| ORN_VM1 | 33 | 0.00 | 0.000 |
| ORN_VM2 | 41 | 0.00 | 0.000 |
| ORN_VM3 | 43 | 0.00 | 0.000 |
| ORN_VM4 | 78 | 0.00 | 0.014 |
| ORN_VM5d | 84 | 0.00 | 0.000 |
| ORN_VM5v | 34 | 0.00 | 0.000 |
| ORN_VM6l | 14 | 0.00 | 0.000 |
| ORN_VM6m | 25 | 0.00 | 0.000 |
| ORN_VM6v | 34 | 0.00 | 0.196 |
| ORN_VM7d | 36 | 0.00 | 0.000 |
| ORN_VM7v | 25 | 0.00 | 0.000 |

pC1_14a and vPR1 spikes per bin are in the JSON.

git 3c72d90, clean tree: False.
