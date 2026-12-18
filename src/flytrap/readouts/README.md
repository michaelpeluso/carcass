# readouts

## Purpose
Turn spike counts from documented output neurons into the yes/no courtship decision (scaffold C3).

## Public API
- `READOUTS`: the registry. `READOUTS.get("song_onset").read(counts, pre_counts=None)` returns `{"yes",
  "song_dn_spikes", "p1_spikes", "premotor_spikes"}` from the window's spikes (the pre-tap period's are ignored):
  - "yes" when pIP10 + pMP2 fire at least `readout.yes_min_spikes` (1) in the tap window: Shiu et al. 2024's rule
    that an output firing above 0 Hz is the behaviour.
  - P1 (all 44 male-specific pC1 types) and wing premotor spikes are recorded on every trial.
- `READOUTS.get("song_initiation")` (C3b, DEC-024): the same rule for a tap by a male not yet singing, as Zhang et al.
  2018 score initiation. A tap counts only if pIP10 + pMP2 fired fewer than `readout.yes_min_spikes` in the pre-tap
  period; otherwise `yes` is NaN and `already_singing` 1. Rows add `already_singing` and `pre_song_dn_spikes`; without a
  pre-tap period every tap counts.
- `READOUTS.get("song_initiation_vision")` (OUT-LC10A-01, DEC-046): `song_initiation`'s fields plus
  `lc10a_left_spikes`, `lc10a_right_spikes`, the same for `lc4`, `lplc2`, `tutua_1` and `tutua_2` (C17, DEC-048),
  and `giant_fibre_spikes`.
- `calibrate_threshold(song_spikes, target)`: the declared fallback (C3a). It returns the smallest spike-count
  threshold k ≥ 1 whose yes rate is at most `target`. The target is `readout.fallback_target_yes` (4.4%: Zhang et al.
  2018 Table S1 row 36, males without dopamine signalling to P1, the baseline's counterpart, DEC-012), applied to
  the virgin-female profile on the calibration set, and used only if the primary rule saturates. It refuses an empty input or a target outside [0, 1].
- `Readout(name, citation, reader)`: add one with `READOUTS.register`.

## May import
`core`, `connectome`.

## Ledger and scaffolds
`readout.yes_min_spikes`, `readout.fallback_target_yes`; scaffold C3 (C3a, C3b).

## Tests
`pytest tests/readouts`.

## Open issues
- ISS-017 (closed, DEC-024): under the ambient background song is tonic on M0a, so song_initiation reports those taps
  as already singing instead of yes (results/c2/background_check.md).
- ISS-018: the yes to cVA-bearing profiles is a persistent antennal-lobe state (most odours start it), not a
  graded response.

Song misses courtship by abdominal vibration (Steinfath et al. 2025); this is a stated limitation of C3.
