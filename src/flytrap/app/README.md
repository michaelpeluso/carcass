# app

## Purpose
The server side of the localhost dating app (DEC-047, DLV-APP-01/02, scaffold C7). It serves saved yes rates, the
soma layout for the 3D brain, live encounters run through `core.runner`'s plug-ins under declared,
ledger-valued conditions, plus the ledger and spec data for the info pages. The browser front end (`app/` at the repo
root) computes nothing about the model.

## Public API
`saved`:
- `wilson(k, n)`: 95% Wilson interval; n = 0 raises. Rows carry `n`, `k` (yes count) and `yes = k / n`.
- `saved_rates(root=results/c2/ladder_f1, vision=results/vision)`: one row per file x condition x profile x sweep
  point (x scene for the vision files): `file, state` ("dopamine" when the model carries `edge_gain:mal->p1=<dopamine.fitted_gain>`,
  else "wiring"), `model, condition, profile, point, scene, n, yes, ci_low, ci_high, p1_mean, song_mean, yes_seeds,
  no_seeds, singing_seeds`. Taps already singing (`yes` NaN, song_initiation, C3b) leave n and are listed in
  `singing_seeds`; a cell with none counted has `yes` and the interval None.

`layout`:
- `brain_layout()`: `idx` (model indices with a soma, 141k of 166.7k), `xyz` (flat float32, centred, unit radius),
  `group` (one of `GROUPS` or ""), `nt` (consensus transmitter), `side` (MaleCNS somaSide: "L", "R", "M" or ""),
  `groups` ({group: model indices}).
- `neuron(idx)`: one model neuron's MaleCNS annotations for the inspect card: `idx, bodyId, type, instance,
  superclass, somaSide, consensus_nt` (neurons.parquet) and `fruDsx, dimorphism, synonyms, hemibrainType,
  statusLabel` (the annotations feather), nulls kept; None if idx is not a model neuron. The table is read once.
- `stage_points(max_sites, seed=0)`: `cells` ((N, 3) every placed soma) and `groups` ({group: (k, 3)}) for the eight
  courtship groups, in `brain_layout`'s frame. The central groups use their somas; the sensory groups, which have no
  soma in the CNS, use their T-bar output sites (`output_sites`, streamed from `TBAR` with pyarrow, at most
  `max_sites` per group). Used by `scripts/app/make_stage_images.py` for the Circuit and Home stage images.
- `GROUPS`: F cells, M cells, Gr32a GRNs, Or67d ORNs, vAB3, mAL, P1, song DNs (pIP10/pMP2), LC10a, LPLC2.

`live` (needs `use_backend(get_backend())` from the caller; the app never picks a device):
- `State(dopamine_gain=None, octopamine_lesion=False, gaba_gain=None, lesions=(), scene=None)`: None gain = wiring
  alone; lesions from `LESIONS` (p1, mal, antenna); scene from `SCENES` (the four rendered DEC-046 scenes).
- `Cues`: {cue population: Hz above rest}; an absent cue is off. `profile_for(cues)`: `no_cue` or the cue combination.
- `modifications(state)`: the F1 file's modifications (`experiments/ladder/calibration_m2_cva_fa.yaml`), then the
  state's conditions.
- `BrainCache` / `CACHE`: brains keyed by (state, cue set, batch), `MAX_CACHED` = 4 (the four named flies under one
  state); a new state or cue set builds a brain, a new rate does not. `applied_tables(state)`: the tables with the
  state's modifications applied, kept for the last `TABLES_CACHED` = 2 brain states (they depend on the state only, not
  the fly or scene), so a new fly builds in ~3.5 s instead of ~11 s; a new brain state still takes ~11 s. Identical
  spikes either way (checked against fresh builds; the slow saved-seed tests pass).
- `run_frames(brain, seed, plan, pre_ms, window_ms, frame_ms, scene=None)`: `tap.tap` in slices; identical counts.
- `encounter(state, cues, seed)`: frames (non-zero per-neuron counts), group and transmitter series (one integer
  product with a one-hot transmitter table), `yes` (None if
  already singing), `song_onset_ms` (from contact), P1 and song spikes, manifest path. A saved seed reproduces the
  saved tap exactly (tested on four seeds). About 1.9 s once the brain is built.
- `quick_rate(state, cues, n=app.quickrate_taps)`: one batch, Wilson interval; empties the cache first.
- `GPU_LOCK`: one GPU job at a time. Every run writes `runs/app/<time>-<kind>.json` (DLV-APP-02).
- `p1_inputs(state)`: (push, brake) per neuron, its synapses onto P1 per P1 neuron if excitatory or inhibitory after
  the state's conditions, 0 if silenced; spike counts times these give the excitation and inhibition reaching P1.

`dating_grid` (the dating page's saved grid, scaffold C18): `KINDS` (five dopamine gains from `app.date_motivation_gains`,
  plus mAL silenced at `dopamine.fitted_gain`), `SITUATIONS` (none, low or full male scent, taken = cVA plus low male
  scent), `state_of(kind)`, `cues_of(situation, step)` (`app.date_female_hz`), `Grid` (`yes, p1, push, brake, song` of
  shape kind x situation x step x seed, `yes` NaN where already singing; `done` per cell), `load(path, partial=False)`
  (FileNotFoundError if absent or unfinished), `run_cell`, `g3(grid)` (gate G3 trends), `cell_rows(grid)`. Made by
  `scripts/app/run_dating_grid.py` (saves after every cell, resumes; `--report` writes `results/app/dating_grid.md`).

`dating` (the dating page's rules, design section 3a, scaffolds C18, C19; reads only the saved grid): `Her(step, scent,
  taken)`, `Him(kind, seed, motivation, taps, matched)`, `Change(female, scent, taken, warmth)`; `situation(her)`;
  `apply(him, her, change)` (her step by up to `app.date_female_steps`, his rung by up to `app.date_warmth_steps`; her
  signals carry over); `tap(him, her)` (seed (seed + taps) mod `app.date_seeds` at his current cell, skipping seeds
  already singing); `ends(him, yes)` (a no at the lowest rung); `next_round`, `crowd(step, draw)` (`app.date_crowd`),
  `why_not` (mood, scent or luck), `meters` (push, brake, arousal, chance, each 0-100 of the grid's cell means),
  `table()` (every cell as `meters` and `why_not` read it, keyed `kind|situation|step`; `HERS` gives each situation's
  scent and taken), `motivation_scaled(kind)`, `this_tap(him, her)` (his brain on the tap he just made: P1, push, brake
  and song spikes, each ranked 0-100 among every saved tap, and whether he sang; the chat writer reads it).

`dating_text` (the dating page's texts, design sections 2a and 8): the fiction (`NAMES` by seed, `BIOS`, `OPENERS`,
  `LINES[motivation][yes|no]`, `ENDINGS`), the plain card lines (`WHY_REASONS`, `WHY_JOKES`), `SUGGESTIONS` with their
  `Change`, `FEELINGS` (the writer's memory, never shown) and `LEVEL_ROWS` (detail rows: his dopamine setting and the
  fly it matches, Zhang 2018 Table S1, or that none does) with `FLY_RATES` (the same rows, short). Plain texts carry no
  numbers and no `SCIENCE_WORDS`.

`dating_chat` (one chat turn): `turn(him, her, history, reply, change=None)` (read, apply, one tap, his line; a no at
  the lowest rung ends the chat and returns him to the crowd), `open_chat(him, her)` (he texts first, no tap),
  `profile(him)` (name and bio, sent with every male),
  `him_of`/`her_of` (checked page state), `check_reply`; `NotMatched`. With a chat model (`llm`) a typed reply is read
  and his line and her three suggestions are written; without one, or when a call fails, a typed reply reads as neutral
  and his line is a written one. The goodbye is always written.

`llm` (the chat model, design section 6): Groq, picked by blind trial; its three chat models in a fixed priority
  (`MODELS`: gpt-oss-120b, gpt-oss-20b, qwen3.8-27b), a model at its daily limit or busy resting for the wait Groq names;
  `available()`, `ask(prompt, schema)` (one JSON call, 60 s; `LlmUnavailable` on no key, a timeout, an HTTP error or bad JSON, never
  holding the key),
  `read_reply(history, reply) -> (Change, style)` (the change capped by the ledger; flirt, humour and effort shape his
  wording only; the quote must come from her message), `write_turn(him, her, yes, meters, previous, style, history)`
  (this tap's brain from `dating.this_tap`, his state scaled 0-100, what he smells on her, and when he said no what
  would change his mind; a line with science words, a line he already sent, or keenness
  on the wrong side of his readings is tried again, up to `TRIES` calls, then `LlmRejected`). He mirrors how explicit
  she is and never goes further. Key in `.env` (`GROQ_API_KEY`); her photo, score and name are never sent.
  Check: `scripts/app/check_llm.py` (gates G4, G5; `results/app/llm_check.md`): both failed and the chat was kept as
  built (DEC-061).

`knobs`: `knobs()` (state knobs and cue levels, each naming its ledger entry and citation; dopamine levels =
`app.cue_levels` steps over `dopamine.inhibition_gain`'s sweep plus `dopamine.fitted_gain`; GABA = the ethanol gain
points but 1.0); `validate(state, cues) -> (State, Cues)`, refusing unknown knobs and off-grid values with the entry.

`info`: `ledger_rows()` (with `fitted`), `scaffold_cards()`, `issue_rows()`, `literature_rows()` ({key: `short`
("Kallman et al. 2015"), `citation`, `ieee` ({authors, title, venue, details} from `ieee_citation()`, DEC-052), `doi`,
`url` (https://doi.org/<doi> or None), `used_for`}).

`circuit`: `reachability()` ({hops, n_null, noise_threshold, rows}: one row per edge set x cue group x target at the
last saved hop of `results/c0/reachability.json`; read only).

`mind`: `SUMMARIES` (the whitelisted summary files: `checks_final`, `decision_f1_da`, `decision_f1_wiring`,
`h4_fit_h4_sweep_m2`, `vision_test`, and the frozen ladder's `score_m0`, `score_m0a`, `score_m1`, `score_m2`), `summary(key)` (parsed; `FileNotFoundError` naming the file), `item(d)` (a scored
item slimmed to id, phenotype, source, reading, scored, passes, points), `mind_payload(rows)` (the "Mind of the fly"
page's data, keys `h0`..`h5` in number order, `ladder` (song per partner at the high cue rate on each rung, bare wiring to the dopamine state, DEC-053), then `files`; cells are `saved_rates()` rows; fly reference rates from the
ledger and their song ratio; the H4 sweep rows `[g, k, n, rate, lo, hi]` with Wilson intervals; each H1 fit's
`predicted` yes rate per held-out mixture for both rules, from `predict(fit, combo)`; and `tally`, every count and
difference the page prints: items passing, the H1 log-likelihood gap, zero-yes held-out mixtures, the H4 points by
outcome). The browser computes none of these (ISS-031, DLV-APP-01).

`faces` (the dating page's face scorer; needs the files from `scripts/app/fetch_face_models.py` in `data/faces/`):
- `score(photos, layer)`: a list of one person's photos (bytes) to `{percentile, step, n_ref, layer}`, from their mean
  raw score; `layer` "women" or "men"; `step` is the tenth (1-10) of the rated faces it falls in. Raises `FaceError`
  with `.reason` "unreadable", "none", "many" or "small" and `.photo`, the index of the photo at fault.
- `raw_score(img_rgb, layer)`, `pick_face(boxes)`, `crop(img, box, eyes)`, `ready()` (model files present), `reference()`
  (sorted scores of 205 women and 195 men, `results/app/face_reference.json`).
- YuNet finds the face, CLIP ViT-B/32 describes it, a linear layer fitted on human ratings (MEBeauty, CC BY-NC 4.0,
  non-commercial) scores it. It predicts average opinion in two datasets, not attractiveness: correlation with human
  ratings 0.79 for women and 0.62 for men on SCUT-FBP5500, which has Asian and Caucasian faces only. Photos stay in memory.
  Untagged sideways photos are turned upright. A second face half as wide as the largest (a friend, a printed T-shirt)
  gives "many". A photo always gets the same score (about 0.3 s on the CPU), but one person's photos can land several
  steps apart, more so with the men's layer, so the page averages three.
  Check: `scripts/app/check_faces.py`.

`server`: `create_app()` (FastAPI; `/api/status, layout, saved, knobs, ledger, scaffolds, literature`,
`/api/saved?file=<file>` (that file's rows; 404 if none), `/api/manifest/<name>` (a run manifest in runs/app/, name
`*.json` only, no paths), `/api/neuron/<idx>` (404 if not a model neuron), `/api/mind` (the Mind page payload; 503 naming a missing result file), `/api/reachability` (the Circuit map's table; 503 if the file is missing), `/api/summary` (keys and paths) and `/api/summary/<key>` (one summary file; 404 unless whitelisted), `POST /api/encounter, quickrate`; the dating page: `GET /api/dating/status`, `GET /api/dating/table` (every cell, level rows, fly rates, her scent in Hz,
the why-not wording), `POST /api/dating/{score,crowd,round,open,reply,brain}` (422 bad input or face error with its reason and photo, 413 a photo over 20 MB, 409 a chat with a male not matched, 503 naming the script for a missing grid or face files, or the engine for `brain`); `/api/eye/{scene}` serves `results/app/eye/<scene>.json` from
`scripts/app/export_eye.py`, the four DEC-046 scenes only; bad knob values -> 422); `serve(backend)` on 127.0.0.1:8765. Start it with
`.venv/Scripts/python scripts/app/serve.py` (the script picks the backend).
The front end no longer reads `/api/scaffolds`: the Limitations page's reader text is `app/src/limitations.ts`, kept in step with the records by `app/src/limitations.test.ts` (DEC-057).

## Imports
core, connectome, tools (tests/project/test_boundaries.py). The engine, stimuli, conditions and readouts are reached
only through `core.runner` plug-ins.

## Ledger entries
`app.cue_levels` (knobs), `app.frame_ms` and `app.quickrate_taps` (live), `app.date_female_hz`, `app.date_motivation_gains`, `app.date_crowd` and `app.date_seeds` (dating_grid, dating); `app.date_warmth_steps` and `app.date_female_steps` (dating); read, not set: `dopamine.fit_target_yes`, `dopamine.knockdown_yes`, `readout.fallback_target_yes` and `analysis.smallest_change_z` (mind), `dopamine.inhibition_gain`
(sweep) and `dopamine.fitted_gain`, `ethanol.gaba_gain_points`, `vision.gain_hz`, `profiles.cue_groups`, the cue rate
entries named by `stimuli.cues.RATE_ENTRY`, `courtship.pre_tap_ms` and `tap_window_ms`.

## Tests
`tests/app/` (`pytest tests/app`); GPU tests are marked `slow`. `test_llm.py` stubs `requests.post`; `conftest.py` unsets
`GROQ_API_KEY` so no test reaches the chat service. `test_mind.py` checks the Mind payload on the real result files.
