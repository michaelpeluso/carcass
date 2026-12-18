# Accuracy check of the app (2026-11-29)

Every number, claim and point the localhost app shows (Dashboard, Mind of the fly, Sources), checked against the
saved results and the cited papers. Nothing in the model changed; only text and attributions were corrected.

## Numbers against the results

| What | How checked | Result |
|---|---|---|
| The Mind page's text (verdicts, rivals, captions, departures, decision profile) | `scripts/app/accuracy_check.py`: each number recomputed from the result tables (`results/c2/ladder_f1/*/results.parquet`) and summary files (`results/c2/final/checks.json`, `results/c2/decision_f1/*.json`, `results/c2/cva/h4_fit_h4_sweep_m2.json`, `results/vision/test.json`) and the ledger, without the app's code | 45 of 45 match (table below) |
| Every cell the Mind figures draw (`/api/mind`: H0, H1, H2 cells) | k, n, 95% Wilson interval, mean P1 and song spikes recomputed from the parquet tables | 90 of 90 match; 200 seeds per cell |
| The scored items' values (held-out pairs, neural checks, H4 and H2 items) | a, b against the parquet tables (spot checks) | match (e.g. TEST-OR67D-MALE 0.0102 vs 0.0969; RES-P1-LESION song spikes 0 vs 0.695; P1 to virgins 61.29 spikes per tap) |
| The H1 rules' held-out predictions (`/api/mind`) | the analysis's saved held-out log-likelihoods rebuilt from them (`tests/app/test_mind.py`) | exact, both rules, both states, both sweep points |
| Every saved rate the Dashboard reads (`/api/saved`) | k, n and the seeds that said yes, recomputed from the parquet tables | 814 of 814 rows match |
| Live meetings (four named profiles, fitted dopamine state, top cue levels) | `POST /api/encounter` at seeds 0-5 against the saved taps of `calibration_m2_cva_da_fa`, sweep point 1 | 24 of 24 identical: yes, P1 spikes and song spikes (Vera seed 0: yes, 63 P1 spikes, song at +70 ms) |
| Fly numbers | Zhang et al. 2018 Table S1 rows 1, 19-20, 36, 38, 46-47 against the ledger and the pages | 44.2%; 32.1% vs 48.3%; 4.4%; 41.2% (so 9.4x); 46.6% vs 6.4% (n = 48, 51): all match |

## Claims against the papers

- The 34 claims in `app/src/sources.ts` (CLAIMS): 30 re-read in the library PDFs (text extracted with pdftotext) and
  4 in their open full texts (Klapoetke 2017, Roberto 2003, Schretter 2025, Kohl 2013; PubMed Central). Each help
  line, role sentence, glossary entry, profile bio and Mind-page sentence that states a fact about flies was checked
  the same way, and each model fact against the ledger (cue rates, readout threshold, P1a types, interval levels).
- Corrected (2026-11-29):
  1. vAB3 is the name Clowney et al. 2015 use (Figs. 2-3: foreleg female-pheromone cells drive vAB3, which excites
     P1 and drives mAL). The claim, the vAB3 role sentence and the flow-chart help cited Kallman et al. 2015, whose
     F-cell-driven nerve-cord class is PPN1. Now cited to Clowney, with Kallman's PPN1 named.
  2. "cVA alone does not excite P1": Clowney et al. 2015 show it for smells in general (Fig. 5A-C: no P1 response
     to an approaching fly until foreleg contact, with DA1 active), not for cVA alone; the claim cited Fig. 6.
     Now "smells alone, cVA included, do not excite P1", citing Fig. 5A-C.
  3. The Dashboard's moving-dot warning said "in real flies a moving female raises courtship (Hindmarsh Sten et al.
     2021)", which that paper does not show. Now: blind and sighted males start courting alike (Ribeiro et al. 2018,
     Fig. S1I; the result TEST-VIS-INIT copies) and an aroused male chases a moving target (Hindmarsh Sten et al.
     2021).
- Confirmed with caveats kept in the wording: TuTuA_2 inhibiting LC10a is a connectome prediction (Schretter et
  al. 2025 list it among connections not tested); ethanol's evoked-IPSC increase is in rat (Roberto et al. 2003; the
  mean mIPSC amplitude was unchanged over six cells though it rose in four); about half of male aSP-f neurons fire to
  cVA (Kohl et al. 2013 Fig. 1M, 20 of 37).

## Settled after the pass (2026-11-29)

- A real LPLC2 does not answer a small moving dark object (8.8 deg at 22 deg/s): it was not among the five
  responding types in Städele et al. 2020, Fig. 1D (open full text PMC7343589). The model's dot is 28 deg at
  75 deg/s, so this bounds it in part; the dot's LPLC2 route to lower song is reported as a model error (spec
  DEC-046 amendment; Verdict note; claim `stadele-lplc2`).
- The display arithmetic left in the browser (items passing, e.g. "3 of 3", and the H1 log-likelihood gap 0.004)
  now comes from `GET /api/mind` as `tally`; DLV-APP-01 is done.

## Not checked

- Nothing left from this pass.

## The Mind page's numbers, recomputed

| check | number | shown | recomputed |
|---|---|---|---|
| OK | H0 dopamine virgin_female (90/195) | 46% | 46% |
| OK | H0 dopamine mated_female (25/198) | 13% | 13% |
| OK | H0 dopamine male (13/198) | 6.6% | 6.6% |
| OK | H0 dopamine no_cue (1/198) | 0.5% | 0.5% |
| OK | H0 calibration items passing | 3/3 | 3/3 |
| OK | H0 held-out passing | 0/3 | 0/3 |
| OK | H1 held-out mixtures with no yes at low rate | 2 | 2 |
| OK | H1 loglik gap | 0.004 | 0.004 |
| OK | H1 Gr32a weight | -0.04 | -0.04 |
| OK | H1 Or67d weight | 0.04 | 0.04 |
| OK | H1 veto require/veto | f_cells_fore/m_cells_fore | f_cells_fore/m_cells_fore |
| OK | H1 wiring additive loglik | -0.18 | -0.18 |
| OK | H1 wiring veto loglik | -0.17 | -0.17 |
| OK | H1 better rule (dopamine, point 1) | additive | additive |
| OK | H2 baseline virgin_female (87/197) | 44% | 44% |
| OK | H2 lesion:p1 virgin_female (0/197) | 0.0% | 0.0% |
| OK | H2 lesion:mal virgin_female (171/197) | 87% | 87% |
| OK | H2 baseline male (19/196) | 9.7% | 9.7% |
| OK | H2 lesion:mal male (19/196) | 9.7% | 9.7% |
| OK | H2 lesion:p1 male (17/196) | 8.7% | 8.7% |
| OK | H2 baseline no_cue (2/196) | 1.0% | 1.0% |
| OK | H2 P1 activation (174/199) | 87% | 87% |
| OK | H2 wiring RES-P1-LESION point 1 | pass | pass |
| OK | H2 wiring RES-MAL-LESION-FEMALE point 1 | pass | pass |
| OK | H2 wiring RES-MAL-LESION-MALE point 1 | fail | fail |
| OK | H2 RES-MAL-LESION-MALE (dopamine) | fail | fail |
| OK | H4 wiring virgin_female (10/195) | 5.1% | 5.1% |
| OK | H4 wiring male (14/198) | 7.1% | 7.1% |
| OK | H4 model ratio point 1 | 11.0 | 11.0 |
| OK | H4 item point 0 | fail | fail |
| OK | H4 item point 1 | pass | pass |
| OK | H4 item overall | not passed | not passed |
| OK | H4 fly no-dopamine (ledger) | 4.4% | 4.4% |
| OK | H4 fly ratio | 9.4 | 9.4 |
| OK | H4 sweep model has no cva bypass | True | True |
| OK | H5 dopamine c / d | unchanged/can't tell | unchanged/can't tell |
| OK | H5 octopamine c / d | unchanged/unchanged | unchanged/unchanged |
| OK | H5 wiring dopamine c / d change | -0.87/+1.81 | -0.87/+1.81 |
| OK | H5 RES-OA-MALE | not passed | not passed |
| OK | H5 smallest change z (ledger) | 0.5 | 0.5 |
| OK | H5 TEST-VIS-GAIN | fail | fail |
| OK | H5 TEST-VIS-INIT change z point 1 | -0.9 | -0.9 |
| OK | H5 synthesis reading dopamine pt1 | no state moves any term | no state moves any term |
| OK | H5 synthesis reading dopamine pt0 | can't tell | can't tell |
| OK | H5 synthesis reading wiring pt1 | can't tell: only dopamine moves a term | can't tell: only dopamine moves a term |
45 OK of 45
