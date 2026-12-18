# The ambient background on M2

Script `scripts/c2/background_check.py`. Rung M2's tables (C11 gap junctions, eLN set alln_ground_truth_acetylcholine, then C5; gap pairs {'eln_pn': 12592, 'eln_eln': 1081, 'pn_pn': 859}, k eln_pn 0.001085, eln_eln 0.032441, pn_pn 0.007995, 96,215 chemical synapses removed; 71 neurons made excitatory) plus every ORN with a measured resting rate (stimuli.ambient; 2083 ORNs; 13 glomeruli undriven), torch:cuda:float64+fused, 32 trials (seed 5000). No cue profile's song is read.

## Settling from rest (100 ms bins over 2000 ms)

**ambient**

- network Hz: 0.611 0.739 0.736 0.738 0.745 0.739 0.745 0.745 0.744 0.747 0.747 0.745 0.746 0.748 0.752 0.746 0.748 0.748 0.747 0.751
- share of trials at the ignition criterion (1 Hz): 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00
- song-neuron spikes per bin: 0.06 0.12 0.00 0.09 0.09 0.00 0.09 0.06 0.03 0.06 0.06 0.03 0.06 0.06 0.03 0.09 0.06 0.09 0.12 0.19
- share of trials with song in the bin: 0.06 0.09 0.00 0.09 0.09 0.00 0.06 0.06 0.03 0.06 0.06 0.03 0.06 0.06 0.03 0.09 0.06 0.09 0.12 0.16
- P1 spikes per bin: 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00
- olfactory uniglomerular PNs (273), mean Hz: 16.0 17.4 17.4 17.2 17.3 17.3 17.3 17.4 17.2 17.4 17.3 17.2 17.3 17.4 17.4 17.3 17.2 17.4 17.2 17.4 (measured spontaneous 4.6 +/- 4.2 Hz, Turner et al. 2008 Fig. 3F)
- ORNs no background drives (552), mean Hz: 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0
- driven ORNs outside their Poisson band: 3 below, 4 above, of 2083

**ambient_da1_high**

- network Hz: 0.612 0.743 0.741 0.740 0.744 0.744 0.747 0.745 0.746 0.749 0.750 0.751 0.748 0.749 0.749 0.753 0.753 0.756 0.755 0.752
- share of trials at the ignition criterion (1 Hz): 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00
- song-neuron spikes per bin: 0.22 0.00 0.09 0.09 0.03 0.19 0.06 0.12 0.03 0.03 0.09 0.12 0.12 0.09 0.16 0.06 0.19 0.09 0.12 0.09
- share of trials with song in the bin: 0.16 0.00 0.09 0.09 0.03 0.19 0.06 0.12 0.03 0.03 0.06 0.09 0.12 0.09 0.12 0.06 0.19 0.06 0.09 0.09
- P1 spikes per bin: 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00
- olfactory uniglomerular PNs (273), mean Hz: 15.8 17.3 17.3 17.2 17.2 17.2 17.4 17.2 17.3 17.2 17.3 17.1 17.2 17.3 17.4 17.1 17.2 17.4 17.3 17.3 (measured spontaneous 4.6 +/- 4.2 Hz, Turner et al. 2008 Fig. 3F)
- ORNs no background drives (552), mean Hz: 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0
- driven ORNs outside their Poisson band: 3 below, 4 above, of 2083

## Central input onto driven sensory neurons (ISS-016; diagnostic)

Synapses onto the 2083 driven ORNs: 216,060 excitatory, 110,140 inhibitory. Window rates after 500 ms pre-tap, over 500 ms:

| Case | network Hz | driven ORNs Hz | uniglomerular PNs Hz | song spikes per 100 ms | Gr32a Hz |
|---|---|---|---|---|---|
| no cue, as modelled | 0.744 | 12.21 | 17.32 | 0.05 |  |
| no cue, no input onto ORNs | 0.743 | 12.15 | 17.20 | 0.06 |  |
| male, top of the sweeps, as modelled (rates only) | 1.344 | 31.58 | 24.08 | not read | 242.8 |
| male, top of the sweeps, no input onto ORNs or Gr32a (rates only) | 1.323 | 31.31 | 23.90 | not read | 197.3 |

git a8c39f6, clean tree: True.
