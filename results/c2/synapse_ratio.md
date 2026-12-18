# The FlyWire/MaleCNS synapse-count ratio (ISS-008, DEC-007, scaffold C6c)

Read-only analysis; script `scripts/c2/synapse_ratio.py`. Shiu et al. 2024's FlyWire v783 table against the built MaleCNS edges, over Berg et al. 2026's type-matched isomorphic edges (central-brain superclasses, weights split by source side, neck-to-neck edges dropped as a stand-in for the VNC exclusion). 8,627 isomorphic FlyWire types; 42,228 MaleCNS neurons.

| Selection | Edges | Total ratio | Median edge ratio | PCA slope after MAD cut (not used) |
|---|---|---|---|---|
| berg selection | 1,288,504 | 0.579 | 0.667 | 0.201 |
| edges at least 5 synapses in both | 457,636 | 0.587 | 0.667 | 0.332 |
| brain intrinsic only | 988,873 | 0.586 | 0.667 | 0.229 |

**Factor 0.579** (total ratio, Berg selection): w_syn_malecns = 0.275 x 0.579 = 0.159 mV.

The PCA slope varies from selection to selection because most edges carry 1-3 synapses; the total ratio is stable across selections, so it is the statistic used (DEC-007).

**Shiu's calibration table.** On 8,692,325 edges between 106,220 neurons present in both v630 (the table W_syn was calibrated on) and v783, 99.9% of weights are identical and the total ratio v630/v783 is 1.0003, so the factor holds for the calibration table.

Run at commit `972b215`.
