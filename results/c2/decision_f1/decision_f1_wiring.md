# Decision measures on the F1 model, wiring alone (DEC-042; descriptive), read against experiments/ladder/outcomes.md (DEC-031)

Written by scripts/c2/decision_m2.py. Each row quotes the outcomes.md row the reader chose. Saturated, ignited and floored cells read "can't tell" whatever the estimate; their numbers are descriptive.

## H4: is the network enough?

- First rung each calibration item passes on: {}
- H4 sweep: not rerun on this set (DEC-042)

## H5: what does a state change?

### Dopamine (edge_gain:mal->p1=0.0)

| point | change in c [90% CI] | change in d' [90% CI] | saturated | row | reading |
|---|---|---|---|---|---|
| 0 | 0.05 [-0.20, 0.33] unchanged | -0.10 [-0.65, 0.40] can't tell | True | Can't tell: a cell is saturated (outcomes.md, 'Saturated cells') | Can't tell: a cell is saturated (outcomes.md, 'Saturated cells') |
| 1 | -0.87 [-1.09, -0.66] changed | 1.81 [1.40, 2.26] changed | False | None of the rows: reported as found | None of the rows: reported as found |

### Octopamine (lesion:octopamine)

| point | change in c [90% CI] | change in d' [90% CI] | saturated | row | reading |
|---|---|---|---|---|---|
| 0 | -0.06 [-0.35, 0.33] unchanged | -1.00 [-1.60, -0.25] changed | True | Can't tell: a cell is saturated (outcomes.md, 'Saturated cells') | Can't tell: a cell is saturated (outcomes.md, 'Saturated cells') |
| 1 | 0.05 [-0.19, 0.30] unchanged | -0.37 [-0.88, 0.12] can't tell | False | No change, or yes to male falls | Certel/Andrews (loss of discrimination: males courted): Expected from the wiring (supplement: octopamine is a modulator the model gives fast synapses, C12) |

### Ethanol-like state

| gain | point | interaction p | intercept change [90% CI] | row | reading |
|---|---|---|---|---|---|
| 0.625 | 0 | 0.530 | -0.28 [-0.70, 0.14] | The network ignites, signs reversed (no to everything) | Disinhibition (one shift for every profile): Can't tell: the result is a floor; Alcohol myopia (inhibitory cues lose weight): Same |
| 0.625 | 1 | 0.347 | -0.42 [-0.79, -0.10] | The network ignites, signs reversed (no to everything) | Disinhibition (one shift for every profile): Can't tell: the result is a floor; Alcohol myopia (inhibitory cues lose weight): Same |
| 0.8 | 0 | 0.510 | 0.97 [0.71, 1.27] | Can't tell: a cell is saturated (outcomes.md, 'Saturated cells') | Can't tell: a cell is saturated (outcomes.md, 'Saturated cells') |
| 0.8 | 1 | 0.003 | 0.76 [0.56, 0.98] | Can't tell: a cell is saturated (outcomes.md, 'Saturated cells') | Can't tell: a cell is saturated (outcomes.md, 'Saturated cells') |
| 1.25 | 0 | 0.908 | -0.64 [-0.87, -0.35] | The network ignites, signs reversed (no to everything) | Disinhibition (one shift for every profile): Can't tell: the result is a floor; Alcohol myopia (inhibitory cues lose weight): Same |
| 1.25 | 1 | 0.555 | -1.23 [-1.48, -0.99] | The network ignites, signs reversed (no to everything) | Disinhibition (one shift for every profile): Can't tell: the result is a floor; Alcohol myopia (inhibitory cues lose weight): Same |
| 1.6 | 0 | 0.975 | -0.54 [-0.75, -0.27] | The network ignites, signs reversed (no to everything) | Disinhibition (one shift for every profile): Can't tell: the result is a floor; Alcohol myopia (inhibitory cues lose weight): Same |
| 1.6 | 1 | 0.840 | -1.10 [-1.25, -0.94] | The network ignites, signs reversed (no to everything) | Disinhibition (one shift for every profile): Can't tell: the result is a floor; Alcohol myopia (inhibitory cues lose weight): Same |

## Synthesis: a decision profile

| point | state | change in c | change in d' | reweighting |
|---|---|---|---|---|
| 0 | dopamine | can't tell | can't tell | not measured |
| 0 | octopamine | can't tell | can't tell | not measured |
| 0 | ethanol=0.625 | can't tell | can't tell | can't tell |
| 0 | ethanol=0.8 | can't tell | can't tell | can't tell |
| 0 | ethanol=1.25 | can't tell | can't tell | can't tell |
| 0 | ethanol=1.6 | can't tell | can't tell | can't tell |
| 0 | **reading** | can't tell (readable: none) | | |
| 1 | dopamine | falls | rises | not measured |
| 1 | octopamine | unchanged | can't tell | not measured |
| 1 | ethanol=0.625 | can't tell | can't tell | can't tell |
| 1 | ethanol=0.8 | can't tell | can't tell | can't tell |
| 1 | ethanol=1.25 | can't tell | can't tell | can't tell |
| 1 | ethanol=1.6 | can't tell | can't tell | can't tell |
| 1 | **reading** | can't tell: only dopamine moves a term (readable: dopamine, octopamine) | | |
