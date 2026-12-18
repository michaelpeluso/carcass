# The ambient background on M0a

Script `scripts/c2/background_check.py`. Wiring alone plus every ORN with a measured resting rate (stimuli.ambient; 2083 ORNs; 13 glomeruli undriven), torch:cuda:float64+fused, 32 trials (seed 5000). No cue profile's song is read.

## Settling from rest (100 ms bins over 2000 ms)

**ambient**

- network Hz: 1.140 1.399 1.399 1.395 1.404 1.398 1.398 1.401 1.397 1.390 1.392 1.392 1.407 1.401 1.408 1.399 1.400 1.400 1.401 1.406
- share of trials at the ignition criterion (1 Hz): 1.00 1.00 1.00 1.00 1.00 1.00 1.00 1.00 1.00 1.00 1.00 1.00 1.00 1.00 1.00 1.00 1.00 1.00 1.00 1.00
- song-neuron spikes per bin: 1.94 1.84 1.66 1.91 1.97 1.56 1.94 1.78 1.84 2.09 1.78 2.00 1.75 1.91 2.09 1.62 1.91 1.62 1.84 1.72
- share of trials with song in the bin: 0.91 0.88 0.88 0.84 0.91 0.81 0.94 0.84 0.94 0.94 0.84 0.88 0.81 0.91 0.94 0.84 0.94 0.88 0.88 0.84
- P1 spikes per bin: 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00
- olfactory uniglomerular PNs (273), mean Hz: 76.4 89.3 89.2 89.0 89.3 89.2 89.2 89.3 89.1 88.9 89.0 89.0 89.2 89.3 89.2 88.9 89.2 89.0 89.1 89.2 (measured spontaneous 4.6 +/- 4.2 Hz, Turner et al. 2008 Fig. 3F)
- driven ORNs outside their Poisson band: 5 below, 7 above, of 2083

**ambient_da1_high**

- network Hz: 1.151 1.397 1.403 1.404 1.412 1.405 1.410 1.412 1.407 1.408 1.409 1.404 1.408 1.403 1.412 1.409 1.405 1.416 1.404 1.412
- share of trials at the ignition criterion (1 Hz): 1.00 1.00 1.00 1.00 1.00 1.00 1.00 1.00 1.00 1.00 1.00 1.00 1.00 1.00 1.00 1.00 1.00 1.00 1.00 1.00
- song-neuron spikes per bin: 2.00 1.75 1.78 1.62 1.91 2.00 1.91 2.00 1.75 1.91 1.62 1.78 1.78 1.88 2.12 1.97 1.81 1.75 1.75 1.34
- share of trials with song in the bin: 0.91 0.91 0.88 0.81 0.91 0.94 0.88 0.88 0.81 0.88 0.84 0.88 0.84 0.91 0.97 0.88 0.84 0.91 0.81 0.72
- P1 spikes per bin: 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00 0.00
- olfactory uniglomerular PNs (273), mean Hz: 76.3 89.0 89.3 89.1 89.3 89.1 89.3 89.2 89.1 89.2 89.2 88.9 89.2 89.1 89.4 89.3 89.2 89.2 89.2 89.4 (measured spontaneous 4.6 +/- 4.2 Hz, Turner et al. 2008 Fig. 3F)
- driven ORNs outside their Poisson band: 5 below, 7 above, of 2083

## Central input onto driven sensory neurons (ISS-016; diagnostic)

Synapses onto the 2083 driven ORNs: 216,060 excitatory, 110,140 inhibitory. Window rates after 500 ms pre-tap, over 500 ms:

| Case | network Hz | driven ORNs Hz | uniglomerular PNs Hz | song spikes per 100 ms | Gr32a Hz |
|---|---|---|---|---|---|
| no cue, as modelled | 1.397 | 12.27 | 89.14 | 1.84 |  |
| no cue, no input onto ORNs | 1.399 | 12.15 | 89.14 | 1.88 |  |
| male, top of the sweeps, as modelled (rates only) | 2.036 | 31.67 | 101.11 | not read | 242.8 |
| male, top of the sweeps, no input onto ORNs or Gr32a (rates only) | 2.011 | 31.31 | 100.86 | not read | 197.3 |

git 6b15542, clean tree: True.
