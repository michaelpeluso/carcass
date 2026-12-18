# connectome

## Purpose
Turns the pinned MaleCNS v1.0 bulk tables into the model's neuron and edge tables, with a transmitter sign for every
neuron, and resolves named populations (`populations.yaml`) to neuron indices. The model reads the connectome only
from here. neuPrint (`explore.py`) is for exploration and spot-checks only.

## Public API
- `download.fetch_all()`, `download.verify(full)`: fetch the bulk tables and pin them by checksum. `verify` fails if
  any file the build reads is missing, unpinned or changed. Run: `python -m flytrap.connectome.download`.
- `build.build()`, `build.load()`: build or load `neurons` and `edges`. The build report records the ledger values it
  used (`inputs`: ledger values and raw-file checksums); `load` raises `StaleBuild` if any `signs.*` or `inclusion.*`
  value has changed since, or a raw file was re-pinned, so a ledger edit or a new download can't silently leave old
  tables. The build refuses an `inclusion.neuron_rule` other than the one it implements. Run: `python -m flytrap.connectome.build` (about 35 s).
- `populations.indices(name, side_filter=None)`: model indices of a named population, optionally one side
  (`"L"`/`"R"`). `populations.role(name)`; `load()` returns all of them as a copy. An unknown name raises `KeyError`
  listing the known ones. Also `resolve`, `side`, `compartment`.
- `populations.yaml`: named selectors (`type`, `type_regex`, `class`, `superclass`, `flywireType`,
  `flywireType_regex`; `entry_nerve_prefix` narrows a selection, e.g. foreleg neurons by `ProLN`), each with a
  `role`. The courtship groups (scaffold C1) are at the end of the file; `shiu_sugar` (the MaleCNS types of Shiu et al.'s
  21 sugar GRNs) drives the MN9 check of scaffold C6. The cVA-route groups (`al_ast1`, `dc1_cva`, `lc1`, `da1_lpn`,
  `lvpn`, `pip_e_song`, `pc1x_c`; ISS-011) follow `pc1x`, each named by its MaleCNS synonym. `p1a` (pC1_4a, 4b, 12b; Rubin et al. 2026's P1a group, Hoopfer et al. 2015's split line; DEC-043) follows `p1`. `an09b017` (the whole AN09B017 type, a-g, which Stürner et al. 2025 and Rubin et al. 2026 match to vAB3; DEC-044) follows `vab3`, which keeps MaleCNS's synonym (e, f, g). `antenna` (every central-brain sensory neuron entering through the antennal nerve, 3,315 cells; Clowney et al. 2015's antennaectomy, DEC-045) follows `or67d_orn`. An unknown selector key, a population that resolves to no neuron, or a
  duplicated name is an error. Only `role: sensory` populations may be driven by stimuli; the engines enforce it. The
  resolved file (`data/connectome/malecns-v1.0/populations.json`) is refreshed whenever the YAML or the neuron table
  changes.

- `gap_junctions`: the antennal lobe's electrical synapses, which EM can't record (scaffold C11a, ENG-GAP-01).
- `columns`: each cell of the eye model's 34 output types placed in its eye column (scaffold C15c, DEC-046,
  STIM-VISION-01): `assignedOlHex1/2` where labelled, else the synapse-weighted hex of same-side labelled partners;
  then flyvis (u, v) from `vision.patch_centre_hex`. `python -m flytrap.connectome.columns` builds
  `columns.parquet`; `load()` refuses it when the build, raw files or patch centre changed. A second patch,
  `frontal` (`vision.patch_centre_hex_frontal`, C15d, DEC-048), has its own table (`columns_frontal.parquet`;
  `python -m flytrap.connectome.columns frontal`, `load("frontal")`, `paths(patch)`). Tests:
  `tests/connectome/test_columns.py`, `tests/integration/connectome/test_columns.py` (all types but Tm28 on both
  sides; LC4's front position tracks its DNp02 (+) and DNp11 (-) synapses, Dombrovski et al. 2023).
  `pairs(neurons, edges)` applies the pair rule (47 eLNs by ground-truth transmitter from the pinned per-body table,
  273 olfactory uniglomerular PNs; 12,592 eLN-PN, 1,081 eLN-eLN, 859 sister PN-PN pairs) and marks the chemical
  synapses onto uniglomerular PNs it removes: from the eLNs (C11a, 96,215 synapses) or, under the ledger's
  `chemical_removed` rule since DEC-033 (C11b), from every cholinergic ALLN (`cholinergic_allns`: ground truth, else
  consensus, else vote; 163 neurons); `solve(pairs, targets(value))`
  finds one conductance per class (k = g / g_leak) whose mean steady-state coupling coefficient equals the ledger's
  target (Newton on log k, the network's linear steady state); `table(pairs, k)` is the engines' gap table. A ledger
  rule other than the implemented one is refused.

## May import
`core`.

## Ledger and scaffolds
- `signs.*` (scaffold B1): MaleCNS `consensusNt` first, otherwise the per-neuron vote of Shiu et al. 2024; GABA,
  glutamate and histamine inhibitory.
- `signs.no_fast_transmission_nts` (scaffold B3): dopamine-releasing neurons get no fast output (392 neurons, not only
  DANs).
- `inclusion.neuron_rule`.
- `gap_junctions.*` (scaffold C11): the eLN set, pair rule, removed synapses and the three target coefficients with
  their sweeps.

The evidence behind these rules is in scaffolds B1 and B3 (`ledger/scaffolds.yaml`). `[n]` citations are the `ref` of a
paper in `ledger/literature.yaml`.

## Tests
`pytest tests/connectome` (population selectors, the sensory-role check, the sign rule, the gap-junction pair rule
and solve on a toy lobe). Tests that need the built
tables skip when `data/connectome/` is absent.

## Data notes
- **Side.** A neuron's side is its soma side, else its root side, else its instance's `_L`/`_R` suffix; "unknown"
  counts as missing. 409 of 2,635 ORNs have no side (including 48 of the 204 `ORN_DA1`, the cVA input), and the sided
  ones are uneven (L 883, R 1,343), so a one-sided olfactory drive misses some ORNs (ISS-005). 392 neurons are midline
  (`M`).
- The edge table keeps 101 self-connections (`n_self_edges` in the build report), as in the source data.

## Open issues
- ISS-005: one-sided olfactory drives miss the ORNs with no recorded side.
- ISS-002: courtship cell types still need mapping to MaleCNS annotations.
- ISS-003: the female-pheromone F cells and vAB3 are glutamatergic, so the sign rule makes them inhibitory
  (conditional fix, scaffold C5).
