# Decision measures on the F1 model, fitted dopamine state (DEC-042), read against experiments/ladder/outcomes.md (DEC-031)

Written by scripts/c2/decision_m2.py. Each row quotes the outcomes.md row the reader chose. Saturated, ignited and floored cells read "can't tell" whatever the estimate; their numbers are descriptive.

## H4: is the network enough?

- First rung each calibration item passes on: {}
- H4 sweep: not rerun on this set (DEC-042)

## H5: what does a state change?

### Dopamine (edge_gain:mal->p1=0.0)

| point | change in c [90% CI] | change in d' [90% CI] | saturated | row | reading |
|---|---|---|---|---|---|
| 0 | 0.05 [-0.20, 0.33] unchanged | -0.10 [-0.65, 0.40] can't tell | True | Can't tell: a cell is saturated (outcomes.md, 'Saturated cells') | Can't tell: a cell is saturated (outcomes.md, 'Saturated cells') |
| 1 | -0.13 [-0.32, 0.06] unchanged | 0.26 [-0.13, 0.64] can't tell | False | Neither changes | Willingness (criterion): Can't tell, or deny if cells saturate; Discrimination (sensitivity): Same |

### Octopamine (lesion:octopamine)

| point | change in c [90% CI] | change in d' [90% CI] | saturated | row | reading |
|---|---|---|---|---|---|
| 0 | -0.06 [-0.35, 0.33] unchanged | -1.00 [-1.60, -0.25] changed | True | Can't tell: a cell is saturated (outcomes.md, 'Saturated cells') | Can't tell: a cell is saturated (outcomes.md, 'Saturated cells') |
| 1 | -0.15 [-0.34, 0.02] unchanged | -0.03 [-0.41, 0.33] unchanged | False | No change, or yes to male falls | Certel/Andrews (loss of discrimination: males courted): Expected from the wiring (supplement: octopamine is a modulator the model gives fast synapses, C12) |

### Ethanol-like state

| gain | point | interaction p | intercept change [90% CI] | row | reading |
|---|---|---|---|---|---|
| 0.625 | 0 | 0.463 | -0.16 [-0.61, 0.27] | The network ignites, signs reversed (no to everything) | Disinhibition (one shift for every profile): Can't tell: the result is a floor; Alcohol myopia (inhibitory cues lose weight): Same |
| 0.625 | 1 | 0.004 | -0.73 [-1.05, -0.44] | The network ignites, signs reversed (no to everything) | Disinhibition (one shift for every profile): Can't tell: the result is a floor; Alcohol myopia (inhibitory cues lose weight): Same |
| 0.8 | 0 | 0.275 | 1.00 [0.75, 1.29] | Can't tell: a cell is saturated (outcomes.md, 'Saturated cells') | Can't tell: a cell is saturated (outcomes.md, 'Saturated cells') |
| 0.8 | 1 | 0.000 | 0.78 [0.62, 0.94] | Can't tell: a cell is saturated (outcomes.md, 'Saturated cells') | Can't tell: a cell is saturated (outcomes.md, 'Saturated cells') |
| 1.25 | 0 | 0.820 | -0.65 [-0.88, -0.38] | The network ignites, signs reversed (no to everything) | Disinhibition (one shift for every profile): Can't tell: the result is a floor; Alcohol myopia (inhibitory cues lose weight): Same |
| 1.25 | 1 | 0.044 | -1.48 [-1.74, -1.24] | The network ignites, signs reversed (no to everything) | Disinhibition (one shift for every profile): Can't tell: the result is a floor; Alcohol myopia (inhibitory cues lose weight): Same |
| 1.6 | 0 | 0.907 | -0.56 [-0.76, -0.30] | The network ignites, signs reversed (no to everything) | Disinhibition (one shift for every profile): Can't tell: the result is a floor; Alcohol myopia (inhibitory cues lose weight): Same |
| 1.6 | 1 | 0.001 | -1.54 [-1.65, -1.41] | The network ignites, signs reversed (no to everything) | Disinhibition (one shift for every profile): Can't tell: the result is a floor; Alcohol myopia (inhibitory cues lose weight): Same |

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
| 1 | dopamine | unchanged | can't tell | not measured |
| 1 | octopamine | unchanged | unchanged | not measured |
| 1 | ethanol=0.625 | can't tell | can't tell | can't tell |
| 1 | ethanol=0.8 | can't tell | can't tell | can't tell |
| 1 | ethanol=1.25 | can't tell | can't tell | can't tell |
| 1 | ethanol=1.6 | can't tell | can't tell | can't tell |
| 1 | **reading** | no state moves any term (readable: dopamine, octopamine) | | |
