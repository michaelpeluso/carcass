# stimuli

## Purpose
What the fly is shown, expressed only as drive on its sensory neurons: the nose (general odours from Hallem &
Carlson 2006), the ambient background of resting receptor neurons (scaffold C8a) and the courtship cues, profiles and
tap trial (scaffolds C1, C2).

## Public API
- `nose.orn_rates(odorant)`: per-glomerulus ORN rate (Hz) for an odorant (InChIKey or name); `None` means no odour.
  Odour rates are understated by the diluent's own response, which Hallem subtracted and the table lacks (ISS-014);
  the spontaneous rates (`None`) are unaffected.
- `nose.orn_types(rates)`: glomerulus rates mapped onto MaleCNS `ORN_<glomerulus>` types.
- `nose.uncovered_glomeruli(neurons)`, `nose.odorant_names()`.
- `ambient.background(name, neurons)`: the resting-ORN drives (`Drive(key, idx, rate_hz, source, declared=False)`,
  key `ambient:<ORN type>`) for a background name: `none`, `ambient`, `ambient_da1_high` (DA1 at the top of its
  sweep) or `ambient_tutua` (`ambient` plus one declared drive per TuTuA type, key `tonic:<type>`, at
  `tonic.tutua_rest_hz`; scaffold C17, DEC-048, STIM-TONIC-01). `tap.drive_profile` sends declared drives through
  `drive_declared` (characterise) with their source as the reason.
  Rates follow `ambient.rest_priority` (`ambient.resting_rates`): DA1's own entry, then wild-type recordings, then
  Hallem 2006 (`nose.orn_rates(None)`); `ambient.uncovered(neurons)` lists the glomeruli left undriven (13 on the real
  nose, 552 ORNs). The nose itself is not used by any run; an odour run would add Hallem's evoked change to these
  resting rates (DEC-020's cue rule).
- `cues.PROFILES`: registry of `Profile(name, populations, citation)` from the ledger's `profiles.*` (virgin_female,
  mated_female, male, or67d_female).
- `cues.rate_for(population, sweep_index=None)`: drive rate in Hz. F cells and M cells have a measured rate (Toda
  et al. 2012; M cells borrow the F-cell class's rate, DEC-041); Gr32a (Lacaille et al. 2007) and Or67d neurons only
  a sweep, so `sweep_index` 0 or 1 (low or high end) is required for them.
- Control profiles (registered in code, no ledger numbers): `no_cue` drives nothing (zero basal firing); and
  `p1_activation` drives P1 at `courtship.p1_activation_sweep_hz` through the declared route, citing scaffold C10
  (`Profile.declared`; `rate_for("p1", i)`), every pC1 cell; `p1a_activation` drives only the P1a types (population
  `p1a`, C10c, DEC-043) at the same rates (`rate_for("p1a", i)`); tests in `tests/stimuli/test_cues.py` and
  `tests/integration/stimuli/test_p1a.py`.
- `tap.drive_profile(brain, profile, rates, background=None)`: add the background's and the profile's drives to a
  `core.brain.Brain` (once per brain): sensory populations through `drive_sensory`, a declared profile through
  `drive_declared` with its citation. One drive per neuron: a cue's rate adds to its neurons' resting rate
  (`ambient.cue_combination`), the background keeps the rest; returns each cue key's (pre-tap, tap) rate:
  pre-tap = rest + `cues.pre_tap_rate_for(population)` where the ledger's `courtship.pre_tap_rate_hz` lists the cue
  (Or67d, 9 Hz: cVA from 3 mm, DEC-035), else rest.
- `vision.load(name, gain_hz=None, cols=None)` (STIM-VISION-01, DEC-046): a saved eye-model scene
  (`data/vision/<scene>/`, written by `scripts/vision/flyvis_scene.py`) as a `Scene`: the driven cells (every cell
  `connectome.columns` places in the eye model's patch, the same for every scene), their relu'd activity per frame,
  `rates()` = gain x activity, `label`, `mean_rate_hz()`. Refused (`StaleScene`) if made with other ledger values or
  edited. `vision.add(brain, scene)` adds the declared drive (key `vision`, cells at 0 Hz); `vision.play` runs the
  window frame by frame. The empty scene is the same cells at 0 Hz.
- `tap.tap(brain, seed, cues=None, pre_tap_ms=0, scene=None)`: with a scene, the pre-tap period is the empty scene
  and the window plays the scene (`vision.scene_timing`).
- `tap.tap_trial(brain, seed, cues=None, pre_tap_ms=0)`: one tap: a fresh trial, an optional pre-tap period with the
  cues at their pre-tap rates (`Brain.set_rate`, ISS-017), then `courtship.tap_window_ms` at the tap rates; returns the window's
  spikes per neuron (one row per tap on a brain with `batch` above 1, row b being seed + b).
- `odours.build()`, `odours.load()`: fetch, checksum and cache the Hallem table from DoOR.data at a pinned commit
  (`data/odours/`).

## May import
`core`, `connectome`.

## Ledger and scaffolds
Model numbers through `core.params`; `odours.py` is data download and is exempt from the literal check. Courtship cues
use the `courtship.*` and `profiles.*` groups (scaffolds C1, C2); the background the `ambient.*` group (C8a) and `tonic.*` (C17). Visual
scenes read `vision.frame_ms` and `vision.scene_timing`, and refuse a scene whose manifest's `vision.*` values differ
from the ledger (C14, C15; the scene's other values are applied offline by `scripts/vision/flyvis_scene.py`).

## Notes for the courtship study
Hallem has no cVA. Courtship cues drive their populations directly: cVA through Or67d/DA1 ORNs, contact pheromones
through ppk23/ppk25 and Gr32a neurons. Contact pheromones bypass the antennal lobe; cVA doesn't (ISS-001).
Scaffold C8 records what Hallem's receptor panel leaves out.

## Tests
`pytest tests/stimuli`; `tests/integration/stimuli` checks the background on the real nose.

## Open issues
- ISS-001: the model's antennal lobe broadcasts every odour, so cVA may not reach its targets distinctly.
- ISS-016: driven sensory neurons don't fire exactly at the requested rate when central synapses act on them.
- ISS-017: under an ambient background a tap needs a settled pre-tap period (and `Brain.set_rate`).
- ISS-018: a brief drive of most ORN types, cVA included, switches the antennal lobe into a self-sustained state
  (results/c2/loop_check.md).
