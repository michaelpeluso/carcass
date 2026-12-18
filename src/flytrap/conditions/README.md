# conditions

## Purpose
The experimental conditions: the wiring-alone baseline, or the baseline plus exactly one declared change (DEC-002).
A condition is a pure transform of the neuron and edge tables, applied before an engine is built, so the validated
engines never change and every comparison is "baseline + one change".

## Public API
- `CONDITIONS`: the registry (`core.registry.Registry`). `CONDITIONS.get(name)` returns a `Condition`.
- `Condition(name, citation, transform, ledger_value=None)`:
  - `resolve(value=None)` returns the value it will use. With no value it reads `ledger_value` from the ledger,
    raising `UnsetParameter` while that entry is null, so a run fails before any network is built.
  - `apply(neurons, edges, value=None) -> Applied(neurons, edges, silenced, log, gap=None)` never changes its inputs;
    `log` records the condition, its citation and what changed; `gap` is a table of electrical synapses for the
    engines (only `gap_junctions:antennal_lobe` sets it; the runner allows one per model).
- `register(condition)`: add a condition (a citation is required).

| Name | Change | Source | Value |
|---|---|---|---|
| `baseline` | none | DEC-002 | — |
| `lesion:p1`, `lesion:mal`, `lesion:or67d_orn`, `lesion:gr32a_grn` | the population's outgoing synapses removed (`silenced`) | C9; Shiu et al. 2024 | — |
| `lesion:antenna` | every antennal-nerve sensory neuron's outgoing synapses removed (3,315; antennaectomy) | C9b; DEC-045; Clowney et al. 2015 Fig. 5D-F | — |
| `shuffled_wiring` | weights permuted across all edges; pairs and signs kept | Shiu et al. 2024 | shuffle seed (required) |
| `edge_gain:mal->p1` | inhibitory mAL-to-P1 weights × gain | C4; Zhang et al. 2018 | gain, else `dopamine.inhibition_gain` |
| `sign_excitatory:f_cells_fore+vab3` | those neurons made excitatory | C5; Kallman et al. 2015; Clowney et al. 2015 | — |
| `sign_excitatory:f_cells_fore+an09b017` | the same, with vAB3 read as the whole AN09B017 type (a-g, 14 cells) | C5a; DEC-044; Stürner et al. 2025; Rubin et al. 2026 | — |
| `weight_scale` | all weights × w / `malecns_calibration.w_syn_malecns` | C6; DEC-007 | w in mV (required; e.g. 0.275, Shiu's FlyWire value) |
| `lesion:octopamine` | every neuron whose consensus transmitter is octopamine silenced (101) | C12; Certel et al. 2007 | — |
| `transmitter_gain:gaba` | outgoing weights of GABAergic inhibitory neurons × gain (22,344) | C13; DEC-025 | gain, one of `ethanol.gaba_gain_points` (required) |
| `gap_junctions:antennal_lobe` | rung M1: antennal-lobe gap junctions added (`connectome.gap_junctions`), chemical eLN-to-uniglomerular-PN synapses removed | C11; Yaksi & Wilson 2010; Huang et al. 2010 | 0 (default) passive coupling targets, 1 the top of each sweep |

An edge gain whose populations share no edge raises `ValueError`, since it would change nothing.

## May import
`core`, `connectome`.

## Ledger and scaffolds
`dopamine.inhibition_gain` (C4), `malecns_calibration.w_syn_malecns` (C6, the baseline weight `weight_scale`
rescales from), `gap_junctions.*` (C11, through `connectome.gap_junctions`), `ethanol.gaba_gain_points` (C13). Scaffolds C4, C5, C6,
C11, C12, C13.

## Tests
`pytest tests/conditions` (synthetic tables: identity, no mutation, shuffle invariants and seeding, gain scope,
unset ledger values, sign override, scale ratio, citations, the gap-junction swap on a toy lobe).
`tests/integration/conditions` runs the gap-junction condition on the real tables (C11a's counts, the solve, and the
engine's coupling on the full network, slow).

## Open issues
ISS-003 (C5 is applied only if calibration fails on the female cue).
