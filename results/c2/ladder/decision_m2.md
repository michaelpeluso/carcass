# Decision measures on M2, read against experiments/ladder/outcomes.md (DEC-031)

Written by scripts/c2/decision_m2.py. Each row quotes the outcomes.md row the reader chose. Saturated, ignited and floored cells read "can't tell" whatever the estimate; their numbers are descriptive.

## H4: is the network enough?

- Items first pass on M1 or M2: The wiring is enough: Against: supplement (electrical synapses and receptor signs the connectome can't record); A documented mechanism is needed: Supported, naming the rung
- No rung passes: The wiring is enough: Against; A documented mechanism is needed: Against both; the report names the items that fail on every rung
- First rung each calibration item passes on: {'CAL-FEMALE-NOCUE': None, 'CAL-FEMALE-SHUFFLED': 'm1', 'CAL-MALE': None, 'CAL-MATED': None, 'CAL-OR67D-FEMALE': None, 'CAL-P1-GRADED': 'm0', 'CAL-P1-THRESHOLD': None}

| point | g = 0.0 | g = 0.2 | g = 0.4 | g = 0.6 | g = 0.8 | g = 1.0 | fit |
|---|---|---|---|---|---|---|---|
| 0 | 57/136 (0.42) | 57/136 (0.42) | 52/136 (0.38) | 52/136 (0.38) | 54/136 (0.40) | 53/136 (0.39) | no fit: ends only |
| 1 | 136/136 (1.00) | 136/136 (1.00) | 128/136 (0.94) | 125/136 (0.92) | 111/136 (0.82) | 91/136 (0.67) | no fit: ends only |

- RES-DA-NO-INHIBITION: g = 0 vs g = 1 fails: The wiring is enough: n/a; A documented mechanism is needed: Against C4's account (P1 fires, the gain acts, the item fails). Per point: {0: 'against', 1: 'passes'}; ratios {0: 1.0754716981132075, 1: 1.4945054945054945} against the fly's 9.4; P1 silent at g = 0: {0: False, 1: False}

## H5: what does a state change?

### Dopamine (edge_gain:mal->p1=0.0)

| point | change in c [90% CI] | change in d' [90% CI] | saturated | row | reading |
|---|---|---|---|---|---|
| 0 | -0.04 [-0.21, 0.13] unchanged | 0.08 [-0.27, 0.42] unchanged | False | Neither changes | Willingness (criterion): Can't tell, or deny if cells saturate; Discrimination (sensitivity): Same |
| 1 | -1.15 [-1.37, -0.93] changed | 2.19 [1.74, 2.62] changed | True | Can't tell: a cell is saturated (outcomes.md, 'Saturated cells') | Can't tell: a cell is saturated (outcomes.md, 'Saturated cells') |

### Octopamine (lesion:octopamine)

| point | change in c [90% CI] | change in d' [90% CI] | saturated | row | reading |
|---|---|---|---|---|---|
| 0 | 0.21 [0.04, 0.38] unchanged | -0.64 [-0.99, -0.30] changed | False | No change, or yes to male falls | Certel/Andrews (loss of discrimination: males courted): Expected from the wiring (supplement: octopamine is a modulator the model gives fast synapses, C12) |
| 1 | -0.60 [-0.76, -0.39] changed | -1.05 [-1.39, -0.65] changed | True | Can't tell: a cell is saturated (outcomes.md, 'Saturated cells') | Can't tell: a cell is saturated (outcomes.md, 'Saturated cells') |

### Ethanol-like state

| gain | point | interaction p | intercept change [90% CI] | row | reading |
|---|---|---|---|---|---|
| 0.625 | 0 | - | - | The network ignites (yes to everything) | Disinhibition (one shift for every profile): Can't tell: the result is ignition (DEC-025); Alcohol myopia (inhibitory cues lose weight): Same |
| 0.625 | 1 | - | - | The network ignites (yes to everything) | Disinhibition (one shift for every profile): Can't tell: the result is ignition (DEC-025); Alcohol myopia (inhibitory cues lose weight): Same |
| 0.8 | 0 | 0.122 | 0.72 [0.27, 1.19] | The network ignites (yes to everything) | Disinhibition (one shift for every profile): Can't tell: the result is ignition (DEC-025); Alcohol myopia (inhibitory cues lose weight): Same |
| 0.8 | 1 | 0.012 | 0.07 [-0.35, 0.49] | The network ignites (yes to everything) | Disinhibition (one shift for every profile): Can't tell: the result is ignition (DEC-025); Alcohol myopia (inhibitory cues lose weight): Same |
| 1.25 | 0 | 0.077 | -2.12 [-2.45, -1.84] | The network ignites, signs reversed (no to everything) | Disinhibition (one shift for every profile): Can't tell: the result is a floor; Alcohol myopia (inhibitory cues lose weight): Same |
| 1.25 | 1 | 0.000 | -1.81 [-2.05, -1.59] | Can't tell: a cell is saturated (outcomes.md, 'Saturated cells') | Can't tell: a cell is saturated (outcomes.md, 'Saturated cells') |
| 1.6 | 0 | 0.200 | -2.31 [-2.42, -2.19] | The network ignites, signs reversed (no to everything) | Disinhibition (one shift for every profile): Can't tell: the result is a floor; Alcohol myopia (inhibitory cues lose weight): Same |
| 1.6 | 1 | 0.000 | -2.82 [-3.02, -2.64] | Can't tell: a cell is saturated (outcomes.md, 'Saturated cells') | Can't tell: a cell is saturated (outcomes.md, 'Saturated cells') |

## Synthesis: a decision profile

| point | state | change in c | change in d' | reweighting |
|---|---|---|---|---|
| 0 | dopamine | unchanged | unchanged | not measured |
| 0 | octopamine | unchanged | falls | not measured |
| 0 | ethanol=0.625 | can't tell | can't tell | can't tell |
| 0 | ethanol=0.8 | can't tell | can't tell | can't tell |
| 0 | ethanol=1.25 | can't tell | can't tell | can't tell |
| 0 | ethanol=1.6 | can't tell | can't tell | can't tell |
| 0 | **reading** | can't tell: only octopamine moves a term (readable: dopamine, octopamine) | | |
| 1 | dopamine | can't tell | can't tell | not measured |
| 1 | octopamine | can't tell | can't tell | not measured |
| 1 | ethanol=0.625 | can't tell | can't tell | can't tell |
| 1 | ethanol=0.8 | can't tell | can't tell | can't tell |
| 1 | ethanol=1.25 | can't tell | can't tell | can't tell |
| 1 | ethanol=1.6 | can't tell | can't tell | can't tell |
| 1 | **reading** | can't tell (readable: none) | | |
