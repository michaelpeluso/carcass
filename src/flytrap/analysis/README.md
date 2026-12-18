# analysis

## Purpose
Score saved run results against the frozen calibration/test split (`experiments/split.yaml`, ISS-006): DEC-002's
agreement rule (published direction, significance, ratio where published) with DEC-012's rules (the ceiling rule and
C3a's threshold fallback). It reads results tables only; it never builds or runs a network.

## Public API
`agreement`:
- `score_item(rows, item, settings, sweep_points=None, model="wiring")`: one split item at its sweep points (or a
  subset, for the ceiling rule), for one model (the rows' `model` column; e.g. wiring + C5 if adopted). Yes rates use a one-sided Fisher's exact test on yes counts and spike counts a one-sided Mann-Whitney
  U, with a bootstrap confidence interval of the difference and the ratio a / b. An item passes only if it holds at
  every scored point. A cell with no rows raises (a missing run is never a pass). Yes rates count only taps with a
  yes/no: taps already singing (`yes` NaN, readout song_initiation, C3b) leave the sample, and a cell with none raises
  `Undecided` (a `ValueError`; the scoring scripts report its items as undecided).
- `select(rows, cell, sweep_point)`: one cell's rows; a condition named without a value (e.g. `shuffled_wiring`)
  pools every value, so all shuffle seeds count together; the `model` column defaults to `wiring`.
- `ceiling_points(calibration_scores, settings)`: the sweep points where the split's `ceiling_item` passed.
- `saturated(rows, cell, sweep_points, settings)`: yes rates and whether they reach `saturation_yes_rate` (C3a); a
  cell with no rows raises, like a missing cell in `score_item`; a cell whose taps were all already singing has no
  rate (None) and is not saturated.
- `apply_threshold(rows, k)`: rows re-scored with a song-spike threshold k (C3a's fallback; k from
  `readouts.calibrate_threshold`, computed by the caller); taps already singing keep no yes/no.

Settings (alpha, bootstrap resamples and seed, saturation rate, ceiling item) come from the frozen split, not from
code.

`decision` (ANA-STATE-01, ANA-H1-01; scaffold C16), in z (probit) units with the log-linear correction in every cell
(`analysis.decision_scale`, `analysis.rate_correction`; other values are refused):
- `counts(rows, cell, sweep_point)`: yes count and decided taps of a cell (taps already singing leave; empty raises).
- `z_rate(yes, n)`, `sdt(hit, false_alarm)`: corrected z and sensitivity d' / criterion c.
- `sdt_change(base, state, settings)`: change in d' and c between two states, bootstrap interval (1 - 2 alpha), and a
  verdict against `analysis.smallest_change_z`: "changed", "unchanged" (inside the equivalence bound) or "can't tell".
- `cue_weights(design, yes, n)`: probit intercept and cue weights over cue combinations.
- `state_effect(design, base, state, settings)`: intercept change (willingness), each cue's weight change with an
  interval, and the likelihood-ratio test of state x cue interactions (reweighting against a uniform shift).
- `additive_vs_veto(design, yes, n, train, test)`: additive probit against a pass/fail rule (required and vetoing cue
  groups), each fitted on `train` and scored by held-out log-likelihood per tap.
- `dot_state_interaction(settings, state_dot, state_empty, rest_dot, rest_empty, scale="mean")` (ANA-VISION-01,
  DEC-046): the dot's effect under a state minus at rest, on per-tap counts (`mean`) or yes/no (`probit`), with a
  1 - 2 alpha bootstrap interval; `greater` = lower bound above 0 (a gain on the cue rather than willingness).
Signal and noise profiles, the cue design and the held-out combinations are the caller's, frozen with the outcome
tables.

`routes` (ISS-011 traces; DEC-035): `drive_by_type(neurons, edges, extra_spikes, target_idx)` sums weight x presynaptic
sign x extra spikes into a target by presynaptic type; `highest_under(rates, ceiling, floor=None)` is the DC1 rule
(highest drive whose measured value lies in [floor, ceiling]; "chosen", "all_under" or "none_under").

`cva_items` (DEC-035 fit items F1-F5): `score_falls` (one-sided Fisher), `score_equivalent` (TOST within a margin),
`score_p1_6h` (Clowney 6H: DA1 alone adds little P1 and lowers a virgin's P1, Mann-Whitney); each returns "pass",
"fail" or "cant_tell" (baseline outside the band). Thresholds come from the caller (ledger `cva_fit.*`, read by
`scripts/c2/cva_fit_items.py`).

## May import
`core` (and numpy, pandas, scipy).

## Ledger and scaffolds
`decision` reads `analysis.*` (scaffold C16). `agreement` reads none directly; `scripts/c2/score_ladder.py` reads
`lesions.phenotype_fraction` (C9) and `profiles.cue_groups`; C3a's target
(`readout.fallback_target_yes`) is used by the caller with `readouts`.

## Tests
`pytest tests/analysis` (synthetic results: direction, every-point rule, rank test, shuffle pooling, missing cells,
ceiling points, saturation and threshold; for `decision`, a known criterion shift, sensitivity shift, loss of one cue's
weight and uniform shift are recovered, and the rule that generated the data wins on held-out combinations; `routes` and
`cva_items` on small synthetic tables and counts); `tests/project/test_split_file.py` checks the split file against the
registries, the catalogue and the experiment files.

## Open issues
None (ISS-006 closed 2026-10-26 with the frozen split).
