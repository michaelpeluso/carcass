# core

## Purpose
The hub. It holds what every other module needs and depends on nothing else in flytrap: project paths, the parameter
ledger and the literature registry, the `Brain` protocol, the plug-in registry, the experiment runner, run manifests
and the calibration/test split, so that modules connect only through core.

## Public API
- `config`: `ROOT`, `DATA` (override with `FLYTRAP_DATA`; a relative path is taken from the repo, see `data_dir`),
  `CONNECTOME`, `RAW`, `LEDGER`, `RESULTS`, `PAPERS`, and the neuPrint settings read from `.env`.
- `params.get("group.name")`: the value of a ledger entry, as a copy (changing it never changes the ledger). Raises
  `UnsetParameter` when the value is `null` (not yet chosen) and `KeyError` for an unknown name.
- `params.sweep("group.name")`: the declared `[lo, hi]` sweep, readable even while the value is `null`.
- `params.entry`, `params.entries`, `params.scaffolds`, `params.scaffold_ids`: full records, also copies.
- `literature.path(key)`: the local path of a registered file, after checking its SHA-256. Files live in
  `docs/papers/` (paper supplements), or in `data/` when the entry has `root: data` (downloaded datasets, e.g. Shiu
  et al.'s FlyWire tables). `MissingLiterature` names the paper to obtain; `ChangedLiterature` means the file was altered.
  `available(key)` only says the file is present. Also `registry`, `entry`.
- `literature.papers()`, `paper(key)`, `by_ref(n)`: the paper catalogue in `ledger/literature.yaml` (citation, DOI,
  access, a summary in our own words, what uses it); `by_ref` resolves the `[n]` citations in code and ledger comments.
- `reload()`: re-read the ledger files (they are cached for the life of the process).
- `registry.Registry(kind)`: `register(name, item)` (refuses a taken name or an item without a `citation`),
  `get(name)` (a `KeyError` lists the known names), `names()`.
- `brain.Brain`: the protocol every engine adapter meets: `drive_sensory`, `drive_declared(..., citation)` (recorded in
  `declared`), `new_trial(seed)`, `set_rate(key, hz)` (within a trial; a new trial restores the first trial's rates),
  `run(ms)`, `spike_counts()`, `batch` (taps per trial call; above 1 the counts have one row per tap, row b being
  seed + b) and `engine_label` (what actually runs, e.g.
  `batched/torch:cuda:float64+fused`). Built by `engine.brain.make_brain`. Rates may be one per neuron of a drive
  (ENG-RATES-01); `drives` records an array's mean.
- `runner`: experiment files in `experiments/` (keys `name`, `conditions`, `profiles`, `sweep_points` (null, 0 or
  1), `seeds` {start, n}, `engine` (brian2 or gpu), `readout`; optional `modifications`, the changes adopted at
  calibration, applied before every condition: rows get a `model` column, `wiring` when there are none; optional
  `background`, `none` (default) or a `stimuli.ambient` background such as `ambient`, which is input, not a brain
  change, and leads the model label, e.g. `ambient+sign_excitatory:f_cells_fore+vab3`) A modification's or condition's gap table (electrical synapses, e.g.
  `gap_junctions:antennal_lobe`, rung M1) is passed to `make_brain`; more than one is refused. Every tap starts with
  `courtship.pre_tap_ms` of the cues at rest, or at their pre-tap rate (stimuli.tap.tap; DEC-035); the readout sees the window's and the pre-tap
  period's spikes. Optional `scenes` (DEC-046): a list of `{name, gain_hz}` saved visual scenes
  (`stimuli.vision`, loaded through the `vision` plug-in), run as a loop beside the sweep points; rows gain
  `scene` and `scene_gain_hz`, the manifest a `scenes` list (digest, cells, mean rate, citation) and the vision
  drive's mean requested rate in `measured_rates`; a malformed list is refused when the file is parsed.
  - `guard(spec, path)`: the split's rules. Any brain change (a condition other than baseline, shuffled_wiring and
    weight_scale, or any modification) needs `experiments/split.yaml` frozen beside the experiments; conditions only
    the held-out test set uses run only in the test experiments the split names (the wiring alone, and one per
    modification calibration may adopt). Each test experiment runs once, even one made only of controls: a finished run is recorded in
    `experiments/TEST_RUNS.yaml` (digest, output folder, git HEAD), and a second run is refused whatever its folder.
    A post-test-set retest (ISS-029, DEC-040) declares `retest_of` (a split test experiment) and `decision` (the DEC
    allowing it, e.g. `DEC-040`; the two come together) in its frozen file. It may use held-out conditions only if
    its target is a split test experiment that has already run and itself uses each of them. It is then a test
    experiment, runs once, and its manifest records both fields.
  - `load(path)` validates the keys and refuses duplicate profiles, duplicate conditions (same name and value),
    non-integer sweep points or seeds.
  - `freeze(path)` records the file's SHA-256 in `experiments/FROZEN.yaml`, once per file, keyed by the path
    relative to `experiments/`. It validates the file first: `split.yaml` with `core.split`, anything else as an
    experiment.
  - `check_frozen(path)` refuses an unfrozen or changed file; `run` hashes and parses the same bytes.
  - `run(path, out_dir, ..., overwrite=False, batch=1)` resolves every ledger value and rate and applies every condition once
    before building, runs every condition × profile × sweep point × seed (`batch` taps at a time on the gpu engine;
    the rows don't depend on it, and the manifest records it), and writes `results.parquet` (the
    `condition` column is the name plus any value, e.g. `edge_gain:mal->p1=0.5`) and `manifest.json` (digest, git
    HEAD and a clean-tree flag, the tables' fingerprints, engine settings with `ran_on` (the engine labels of the
    brains actually built; `target` only for Brian2), conditions, rates, the background (drives with rates and
    sources, uncovered glomeruli), `pre_tap_ms`, `pre_tap_rates_hz` (cues that fire before contact, DEC-035), `measured_rates` (each drive's requested against measured window
    rate per cell, ISS-016), declared drives, readout, ledger). It refuses to overwrite earlier results unless `overwrite=True`.
    Progress goes to the `flytrap.core.runner` logger at INFO: a start line (cells, taps, batch) and one line per
    finished cell with the time elapsed and an estimate of the time left (`scripts/c2/run_ladder.py` prints them
    with timestamps; that script also defaults gpu files to batch 32).
  - The plug-in modules are loaded by name with importlib, so core imports nothing else in flytrap.
- `split`: the calibration/test split file (`load`, `items`, `held_out_conditions`; `CONTROLS`). Three groups of
  phenotype items (calibration, test with its experiment, reserved), the scoring settings and the rules fixed before
  any modification (DEC-012). Scored by `analysis.agreement`.

All three ledger files are parsed strictly: a duplicated key anywhere is an error, never a silent override.

## May import
Nothing in flytrap.

## Ledger and scaffolds
Reads all of `ledger/params.yaml`, `ledger/scaffolds.yaml` and `ledger/literature.yaml`. Every model number comes
through `params.get`. A number that isn't in the ledger goes through the `ledger-review` skill before it is used.

## Tests
`pytest tests/core` (paths, parameter access, literature registry). The ledger's own content checks (non-empty
provenance, sweeps that contain their value, complete scaffold records, no bare numbers in model code) are in
`tests/project/test_ledger.py`.

## Open issues
None.
