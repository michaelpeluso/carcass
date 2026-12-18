# The ambient background on M2

Script `scripts/c2/background_check.py`. Rung M2's tables (C11 gap junctions, eLN set alln_ground_truth_acetylcholine, then C5; gap pairs {'eln_pn': 12592, 'eln_eln': 1081, 'pn_pn': 859}, k eln_pn 0.001085, eln_eln 0.032441, pn_pn 0.007995, 175,798 chemical synapses removed; 71 neurons made excitatory) plus every ORN with a measured resting rate (stimuli.ambient; 2083 ORNs; 13 glomeruli undriven), torch:cuda:float64+fused, 32 trials (seed 5000). No cue profile's song is read.

## Settling from rest (100 ms bins over 2000 ms)

**ambient**

- network Hz: 0.476 0.609 0.609 0.608 0.608 0.606 0.609 0.610 0.609 0.607 0.608 0.608 0.606 0.609 0.609 0.609 0.611 0.610 0.611 0.613
- share of trials at the ignition criterion (1 Hz): 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00
- song-neuron spikes per bin: 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.06 0.00 0.00 0.00 0.00 0.00 0.03 0.00 0.00 0.00 0.00 0.00
- share of trials with song in the bin: 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.06 0.00 0.00 0.00 0.00 0.00 0.03 0.00 0.00 0.00 0.00 0.00
- P1 spikes per bin: 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00
- olfactory uniglomerular PNs (273), mean Hz: 3.1 1.9 1.9 1.9 1.9 1.9 1.9 1.9 1.9 1.9 1.9 1.9 1.8 1.9 1.9 1.8 1.9 1.9 1.9 1.9 (measured spontaneous 4.6 +/- 4.2 Hz, Turner et al. 2008 Fig. 3F)
- ORNs no background drives (552), mean Hz: 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0
- driven ORNs outside their Poisson band: 2 below, 4 above, of 2083

**ambient_da1_high**

- network Hz: 0.473 0.611 0.608 0.609 0.610 0.609 0.612 0.609 0.611 0.611 0.609 0.609 0.610 0.610 0.612 0.613 0.612 0.613 0.611 0.613
- share of trials at the ignition criterion (1 Hz): 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00
- song-neuron spikes per bin: 0.00 0.00 0.00 0.03 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00
- share of trials with song in the bin: 0.00 0.00 0.00 0.03 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00
- P1 spikes per bin: 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00
- olfactory uniglomerular PNs (273), mean Hz: 3.1 1.9 1.9 1.9 1.9 1.8 1.9 1.9 1.9 1.9 1.9 1.9 1.8 1.9 1.9 1.8 1.8 1.9 1.8 1.9 (measured spontaneous 4.6 +/- 4.2 Hz, Turner et al. 2008 Fig. 3F)
- ORNs no background drives (552), mean Hz: 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0
- driven ORNs outside their Poisson band: 3 below, 4 above, of 2083

## Central input onto driven sensory neurons (ISS-016; diagnostic)

Synapses onto the 2083 driven ORNs: 216,060 excitatory, 110,140 inhibitory. Window rates after 500 ms pre-tap, over 500 ms:

| Case | network Hz | driven ORNs Hz | uniglomerular PNs Hz | song spikes per 100 ms | Gr32a Hz |
|---|---|---|---|---|---|
| no cue, as modelled | 0.608 | 12.17 | 1.90 | 0.01 |  |
| no cue, no input onto ORNs | 0.612 | 12.15 | 1.90 | 0.01 |  |
| male, top of the sweeps, as modelled (rates only) | 1.214 | 31.53 | 10.31 | not read | 242.9 |
| male, top of the sweeps, no input onto ORNs or Gr32a (rates only) | 1.193 | 31.31 | 10.21 | not read | 197.3 |

git 3c72d90, clean tree: True.
