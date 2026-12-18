"""analysis.decision: what a state changes (ANA-STATE-01, scaffold C16) and how simple the choice is (ANA-H1-01).

Synthetic yes counts with a known criterion shift, a known sensitivity shift and a known loss of one cue's weight are
each recovered; rates of 0 or 1 follow the ledger's correction; an empty cell raises; an additive and a pass/fail
(veto) rule are each preferred on held-out combinations when they generated the data.
"""
import itertools

import numpy as np
import pandas as pd
import pytest
from scipy.stats import norm

from flytrap.analysis import decision
from flytrap.core import params

SETTINGS = {"alpha": 0.05, "bootstrap_resamples": 400, "bootstrap_seed": 0}
N = 4000                     # taps per cell, large so the recovered values are tight


def cell(p, n=N):
    return int(round(p * n)), n


def sdt_cells(d, c):
    """Hit and false-alarm counts of an equal-variance observer with sensitivity d and criterion c."""
    return cell(norm.cdf(d / 2 - c)), cell(norm.cdf(-d / 2 - c))


def test_rates_of_zero_or_one_follow_the_log_linear_correction():
    assert decision.z_rate(0, 200) == pytest.approx(norm.ppf(0.5 / 201))
    assert decision.z_rate(200, 200) == pytest.approx(norm.ppf(200.5 / 201))
    assert np.isfinite(decision.sdt((200, 200), (0, 200))["d"])


def test_another_correction_or_scale_is_refused(monkeypatch):
    real = params.get
    monkeypatch.setattr(decision.params, "get",
                        lambda name: "one_over_2n" if name == "analysis.rate_correction" else real(name))
    with pytest.raises(ValueError, match="rate_correction"):
        decision.z_rate(1, 10)


def test_sdt_recovers_sensitivity_and_criterion():
    out = decision.sdt(*sdt_cells(1.5, 0.3))
    assert out["d"] == pytest.approx(1.5, abs=0.05) and out["c"] == pytest.approx(0.3, abs=0.05)


def test_a_criterion_shift_is_recovered_as_willingness_only():
    out = decision.sdt_change(sdt_cells(1.5, 0.4), sdt_cells(1.5, -0.4), SETTINGS)
    assert out["c"]["change"] == pytest.approx(-0.8, abs=0.05)
    assert out["c"]["verdict"] == "changed"
    assert out["d"]["verdict"] == "unchanged"


def test_a_sensitivity_shift_is_recovered_as_discrimination():
    out = decision.sdt_change(sdt_cells(2.0, 0.0), sdt_cells(1.0, 0.0), SETTINGS)
    assert out["d"]["change"] == pytest.approx(-1.0, abs=0.05)
    assert out["d"]["verdict"] == "changed" and out["c"]["verdict"] == "unchanged"


def test_the_verdict_uses_the_smallest_change_as_both_bar_and_equivalence_bound():
    margin = params.get("analysis.smallest_change_z")
    assert decision.verdict(0.6, [0.1, 1.1], margin) == "changed"
    assert decision.verdict(0.1, [-0.3, 0.4], margin) == "unchanged"
    assert decision.verdict(0.3, [-0.2, 0.8], margin) == "can't tell"
    assert decision.verdict(0.3, [0.1, 0.6], margin) == "can't tell"      # reliable, but below the bar


CUES = ["f", "m", "gr32a", "or67d"]
DESIGN = pd.DataFrame([dict(zip(CUES, bits)) for bits in itertools.product([0, 1], repeat=4) if any(bits)],
                      index=[f"combo{i}" for i in range(15)])
WEIGHTS = np.array([1.2, -0.8, -0.6, -0.5])


def additive_counts(intercept, weights, design=DESIGN, n=N):
    p = norm.cdf(intercept + design.to_numpy() @ weights)
    return np.round(p * n).astype(int), np.full(len(design), n)


def test_cue_weights_are_recovered():
    yes, n = additive_counts(-0.3, WEIGHTS)
    coef = decision.cue_weights(DESIGN, yes, n)
    assert coef["intercept"] == pytest.approx(-0.3, abs=0.05)
    assert coef[CUES].to_numpy() == pytest.approx(WEIGHTS, abs=0.05)


def test_the_loss_of_one_cues_weight_is_recovered():
    base = additive_counts(-0.3, WEIGHTS)
    lost = WEIGHTS.copy()
    lost[1] = 0.0                                    # the male cue stops counting
    out = decision.state_effect(DESIGN, base, additive_counts(-0.3, lost), SETTINGS)
    assert out["weights"]["m"]["change"] == pytest.approx(0.8, abs=0.08)
    assert out["weights"]["m"]["ci"][0] > 0
    for cue in ("f", "gr32a", "or67d"):
        lo, hi = out["weights"][cue]["ci"]
        assert lo < 0 < hi or abs(out["weights"][cue]["change"]) < 0.08
    assert out["interaction_p"] < SETTINGS["alpha"]


def test_a_uniform_shift_is_not_read_as_reweighting():
    out = decision.state_effect(DESIGN, additive_counts(-0.3, WEIGHTS), additive_counts(0.4, WEIGHTS), SETTINGS)
    assert out["intercept"]["change"] == pytest.approx(0.7, abs=0.05)
    assert out["interaction_p"] > SETTINGS["alpha"]


def veto_counts(require, veto, p_yes=0.8, p_no=0.05, n=N):
    ok = DESIGN[list(require)].all(axis=1) & ~DESIGN[list(veto)].any(axis=1)
    return np.where(ok, round(p_yes * n), round(p_no * n)), np.full(len(DESIGN), n)


TRAIN, TEST = DESIGN.index[::2], DESIGN.index[1::2]


def test_additive_data_prefer_the_additive_rule_on_held_out_combinations():
    yes, n = additive_counts(-0.3, WEIGHTS)
    out = decision.additive_vs_veto(DESIGN, yes, n, TRAIN, TEST)
    assert out["additive"]["held_out_loglik"] > out["veto"]["held_out_loglik"]


def test_pass_fail_data_prefer_the_veto_rule_and_recover_it():
    yes, n = veto_counts(require=["f"], veto=["gr32a"])
    out = decision.additive_vs_veto(DESIGN, yes, n, TRAIN, TEST)
    assert out["veto"]["held_out_loglik"] > out["additive"]["held_out_loglik"]
    assert out["veto"]["require"] == ["f"] and out["veto"]["veto"] == ["gr32a"]


def test_an_empty_cell_raises():
    rows = pd.DataFrame({"model": ["wiring"], "condition": ["baseline"], "profile": ["male"], "sweep_point": [0],
                         "seed": [0], "yes": [1.0]})
    assert decision.counts(rows, {"condition": "baseline", "profile": "male"}, 0) == (1, 1)
    with pytest.raises(ValueError, match="no taps"):
        decision.counts(rows, {"condition": "baseline", "profile": "virgin_female"}, 0)


def test_taps_already_singing_leave_the_sample():
    rows = pd.DataFrame({"model": ["wiring"] * 3, "condition": ["baseline"] * 3, "profile": ["male"] * 3,
                         "sweep_point": [0] * 3, "seed": [0, 1, 2], "yes": [1.0, np.nan, 0.0]})
    assert decision.counts(rows, {"condition": "baseline", "profile": "male"}, 0) == (1, 2)


SET = {"alpha": 0.05, "bootstrap_resamples": 400, "bootstrap_seed": 0}


def test_an_additive_state_gives_no_dot_by_state_interaction():
    """ANA-VISION-01: arousal adds the same to dot and empty taps (willingness): the interval covers 0."""
    rng = np.random.default_rng(1)
    rest_e, rest_d = rng.poisson(2, 200), rng.poisson(6, 200)
    state_e, state_d = rng.poisson(12, 200), rng.poisson(16, 200)
    out = decision.dot_state_interaction(SET, state_d, state_e, rest_d, rest_e)
    assert out["ci"][0] < 0 < out["ci"][1] and not out["greater"]


def test_a_multiplicative_state_gives_a_positive_interaction():
    """Arousal multiplies the dot's response (a gain on the cue): the interval excludes 0 from above."""
    rng = np.random.default_rng(2)
    rest_e, rest_d = rng.poisson(2, 200), rng.poisson(6, 200)
    state_e, state_d = rng.poisson(2, 200), rng.poisson(18, 200)
    out = decision.dot_state_interaction(SET, state_d, state_e, rest_d, rest_e)
    assert out["greater"] and out["interaction"] == pytest.approx(12, abs=1.5)
    assert out["dot_effect_state"] > out["dot_effect_rest"]


def test_the_probit_interaction_ignores_undecided_taps():
    y = np.r_[np.ones(60), np.zeros(140), [np.nan] * 5]
    out = decision.dot_state_interaction(SET, y, y, y, y, scale="probit")
    assert out["interaction"] == 0
