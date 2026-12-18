# Pre-registered outcome tables (DEC-026, DEC-028)

Written and frozen before any ladder run. Each experiment is a test between named rival accounts of the decision. Each
table says, before the data exist, what every result would mean for each account, mixed results included. Results are
read against these tables, not explained after. Pinned in `PREREGISTERED.yaml`.

**What the claims are about.** The model, not the fly (rule 5). Claims are at Marr's algorithm level (Marr 1982 Ch. 1):
what is computed between the cues and the song neurons. Neurons are how it is tested. No shared mechanism with humans is
claimed. The model has no attention mechanism, so a "myopia" result is a pattern of cue weights, not a claim about
attention (DEC-026).

**How a result is read** (scaffold C16; `analysis.decision`; settings from `split.yaml`):
- **Units:** z (probit), with the log-linear correction in every cell.
- **What counts as a change:** a change in sensitivity d' or criterion c counts if its 90% bootstrap interval excludes
  0 and its size is at least 0.5 z (`analysis.smallest_change_z`). It is "unchanged" if the interval lies inside +/-
  0.5. Otherwise the data can't tell.
- **Signal and noise:** virgin female is the signal and male the noise (DEC-028).
- **Reported separately:** each sweep point (0 = low, 1 = high cue rates) and each model state; every seed.
- **Saturated cells:** a cell at 0/200 or 200/200 caps d' near 5.6 and shows no change. Where cells saturate, the
  table reads "can't tell", whatever the point estimate.

**Responses to a result that goes against an account** (Thagard 2005, Ch. 8, p. 141): deny the result (an artefact
of the model, e.g. saturation); expand the account (add a mechanism within it); supplement it (add a factor outside
it, e.g. neuromodulation the wiring lacks); abandon it. Each row names the response the study would make.

**Primary model:** M2, the final model (DEC-016). Lower rungs are descriptive, so the report can say which rung first
shows each behaviour.

---

## H1: how simple is the decision? (Simon 1996 pp. 29-30; Rogers & McClelland 2014 section 2.2)
Run: `h1_combos_m2` (15 cue combinations, both sweep ends). Fit on the 10 one- and two-cue combinations, score on the
5 three- and four-cue ones by held-out log-likelihood per tap (`additive_vs_veto`). Each sweep point is fitted
separately.

| Result | Additive (graded constraint satisfaction) | Pass/fail on each dimension (satisficing) |
|---|---|---|
| Additive predicts the held-out mixtures better at both points | Supported: the decision sums cue weights | Against: expand (e.g. a soft veto), or abandon for this task |
| Pass/fail predicts better at both points, recovering a veto set | Against: supplement (an override the sum lacks) | Supported: the decision checks dimensions and stops |
| They differ by sweep point | Mixed: the rule depends on cue strength; report which rule wins where | Same |
| Held-out cells saturated, or the rules tie | Can't tell; deny the test, not either account | Same |

**Stated beforehand:** the four natural profiles are among the combinations. On M0 the male profile already sings at
100% (ISS-011), which a pass/fail rule with Gr32a or Or67d as a veto could not produce. The model's actual inputs
decide this, not the prior.

## H2: how centralised is the decision? (Brooks 1991 against a decision module; Langley, Laird & Rogers 2009)
Runs: `h2_lesions_m2` and `h0_test_m2` (P1, mAL, Or67d and Gr32a losses), and `h2_lesions_m2_da` (all four, in the
dopamine state). A lesion is scored only where its cue drives a response in the intact state (ANA-H2-01). A loss
counts at 80% of intact or below (C9).

| Result | Parallel activity producers (Brooks) | One decision module (P1 as the hub) |
|---|---|---|
| P1 loss removes song to every cue that drove it | Against: expand (the producers converge on P1) | Supported |
| Some cue still drives song without P1 | Supported: a parallel route | Against: supplement (a second module) or abandon |
| P1 loss changes nothing because P1 never fires | Can't tell: P1 isn't the route in the model; report the route instead (ISS-011) | Same |

**Stated beforehand:** on M0 the male cues reach song without P1 (DC1 -> pIP-e -> pIP10/pMP2; ISS-011). If that route
survives to M2, the parallel account is the wiring's prediction for male cues. That would be a published route where
the fly's behaviour differs (cVA suppresses courtship).

## H3: is the decision more than the cue? (Thagard 2005; Zhang et al. 2018 Fig. 5)
The tap-history protocol (independent taps against evidence accumulated over taps) is not built. Its file and outcome
table are frozen before its own run, and the report discloses that. Persistence after P1 activation (Hoopfer 2015) is
read from `downstream_m2` (lines with post-stimulus song marks) descriptively. It is cut first (DEC-016).

## H4: is the network enough? (Thagard 2005 p. 157)
Runs: every rung's calibration; `h4_sweep_m2`. RES-DA-NO-INHIBITION compares g = 0 against g = 1 (Zhang Table S1:
41.2% against 4.4%, rows 38 and 36). The 44.2% fit follows DEC-016's rule.

| Result | The wiring is enough | A documented mechanism is needed |
|---|---|---|
| M0 passes the calibration items | Supported | Not needed for these items |
| Items first pass on M1 or M2 | Against: supplement (electrical synapses and receptor signs the connectome can't record) | Supported, naming the rung |
| No rung passes | Against | Against both; the report names the items that fail on every rung (e.g. CAL-MALE, ISS-011) |
| g = 0 vs g = 1 passes with a ratio near Zhang's | n/a | The dopamine gain reproduces the fly's motivational effect |
| g = 0 vs g = 1 fails | n/a | Deny if P1 stays silent (the gain has nothing to act on), else against C4's account |

## H5: what does a state change? (willingness, discrimination or cue weights; DEC-025, DEC-026)

### Dopamine (g = 0; `dopamine_m2` against `calibration_m2`)
| Result (virgin female vs male) | Willingness (criterion) | Discrimination (sensitivity) |
|---|---|---|
| c falls, d' unchanged | Supported: Zhang's motivational effect (pHCl) | Against |
| d' falls (males courted more) | Mixed | Supported, but against the fly: Zhang found no male-directed courtship |
| Neither changes | Can't tell, or deny if cells saturate | Same |

**Stated beforehand:** the model's gain scales all mAL-to-P1 inhibition, including the Rdl-like part that keeps males
from courting males in flies (Zhang Fig. 4). So a fall in d' is the wiring's prediction. The response would be to
supplement (receptor-specific inhibition), not abandon.

### Octopamine loss (`octopamine_m2`; RES-OA-MALE)
| Result | Certel/Andrews (loss of discrimination: males courted) |
|---|---|
| Yes to male rises, d' falls | Supported (pass) |
| No change, or yes to male falls | Expected from the wiring: the octopamine input to P1 is all excitatory and 0.5% of P1's, and the model's Gr32a (foreleg) has no octopamine route, where Andrews et al. 2014 traced mouth Gr32a. Supplement: octopamine is a modulator the model gives fast synapses (C12) |

### Ethanol-like state (`ethanol_m2` against `h1_combos_m2`; descriptive, C13)
For each GABA gain, `state_effect` over the 15 combinations gives an intercept change and each cue group's weight
change. Inhibitory cue groups, in flies: M cells, Gr32a and Or67d (Kurtovic 2007, Miyamoto 2008). The excitatory
group is F cells.

| Result at a gain below 1 | Disinhibition (one shift for every profile) | Alcohol myopia (inhibitory cues lose weight) |
|---|---|---|
| Intercept rises, no state x cue interaction | Supported | Against |
| The inhibitory groups' weights move toward 0 more than F's (interaction significant) | Against | Supported (as a cue-weight pattern; Mocaiber et al. 2011) |
| Interaction significant, but F's weight changes most | Against | Against: a different reweighting, reported as found |
| The network ignites (yes to everything) | Can't tell: the result is ignition (DEC-025) | Same |

Gains above 1 are read the same way, with the signs reversed. Comparison with Lee et al. 2008 Fig. 6A is descriptive:
male- and female-directed courtship rose by about the same amount in z, 1.0-1.5. Lee's courtship also needs dopamine
and vision, which this state doesn't include.

## Synthesis: a decision profile (Thagard 2005 pp. 158-159)
Each state's triple (change in c, change in d', reweighting yes/no) at each sweep point:

| State | Change in c | Change in d' | Reweighting | Reading |
|---|---|---|---|---|
| Dopamine | | | | |
| Octopamine loss | | | | |
| Ethanol-like, each gain | | | | |

The states are read as symptoms of one decision process. If they move different terms, the process has separable
willingness, discrimination and cue-weight components. If they all move the same term, the model's decision has one
lever. Either is a result.

## Downstream test (Rubin et al. 2026 Fig. S5D; `downstream_m0`, `downstream_m2`)
The 15 positive items are scored (RES-D-*). The 12 lines with no song mark are reported as the model's false-alarm
count. Read for H2 and H4: which pC1 types the wiring alone (M0) routes to song, and whether M2 changes it.
