"""What a state changes in the decision, and how simple the decision is (ANA-STATE-01, ANA-H1-01; DEC-025, DEC-026;
scaffold C16).

Signal detection (Green and Swets 1966, the method Bechtel et al. 1998 describe for separating sensitivity from bias):
a profile the fly courts (the signal, e.g. a virgin female) against one it shouldn't (the noise, e.g. a male) gives a
hit and a false-alarm rate per state. Sensitivity d' = z(H) - z(F) is discrimination; criterion c = -(z(H) + z(F)) / 2
is willingness (lower c, more yeses to everything). Everything is in z (probit) units (analysis.decision_scale), so a
uniform shift of willingness is the same number on every profile even where raw rates move by different amounts.
Rates are corrected in every cell before z (analysis.rate_correction: log-linear, Hautus 1995: +0.5 per yes count,
+1 per total), so 0 and 1 stay finite; a saturated cell then shows no change.

A change in d' or c "counts" only if it is at least analysis.smallest_change_z and its interval excludes 0; it is
"unchanged" if its interval lies inside +/- that margin (the equivalence bound); otherwise the data can't tell. The
interval is two-sided at 1 - 2 alpha (the equivalence convention), from bootstrap resamples of the taps in each cell.

Cue weights: a probit fit of the yes counts on the cue groups present in each combination (the 15 combinations of
DEC-013). A state changes willingness alone if only the intercept moves; it reweights cues (alcohol myopia's
prediction for inhibitory cues, DEC-026) if the state x cue interaction is needed (likelihood-ratio test) and the
per-cue changes show which. The simplicity test (ANA-H1-01) fits an additive probit and a pass/fail rule (Simon's
satisficing: yes needs every required cue and no vetoing cue) on some combinations and scores both on the held-out
ones by log-likelihood per tap.

Settings (alpha, bootstrap resamples and seed) come from the frozen split; which profiles are signal and noise, the
design of cues and the held-out combinations are the caller's, frozen with the outcome tables.
"""
import itertools

import numpy as np
import pandas as pd
from scipy import optimize, stats

from flytrap.core import params

LOG_LINEAR = (0.5, 1.0)          # Hautus 1995's rule: add 0.5 to each count and 1 to each total
_IMPLEMENTED = {"analysis.decision_scale": "probit", "analysis.rate_correction": "log_linear"}


def _check() -> None:
    for name, value in _IMPLEMENTED.items():
        if params.get(name) != value:
            raise ValueError(f"{name} = {params.get(name)!r}; only {value!r} is implemented")


def counts(rows: pd.DataFrame, cell: dict, sweep_point) -> tuple[int, int]:
    """Yes count and number of decided taps in one cell (taps already singing, yes NaN, leave the sample)."""
    from flytrap.analysis.agreement import select
    yes = select(rows, cell, sweep_point)["yes"].dropna()
    if yes.empty:
        raise ValueError(f"no taps with a decision in cell {cell} at sweep point {sweep_point}")
    return int(yes.sum()), int(yes.size)


def corrected(yes, n):
    _check()
    add, total = LOG_LINEAR
    return (np.asarray(yes, dtype=float) + add) / (np.asarray(n, dtype=float) + total)


def z_rate(yes, n):
    return stats.norm.ppf(corrected(yes, n))


def sdt(hit: tuple, false_alarm: tuple) -> dict:
    zh, zf = z_rate(*hit), z_rate(*false_alarm)
    return {"d": float(zh - zf), "c": float(-(zh + zf) / 2)}


def verdict(change: float, ci, margin: float) -> str:
    lo, hi = ci
    if -margin < lo and hi < margin:
        return "unchanged"
    if (lo > 0 or hi < 0) and abs(change) >= margin:
        return "changed"
    return "can't tell"


def _interval(samples: np.ndarray, alpha: float) -> list[float]:
    return [float(np.quantile(samples, alpha)), float(np.quantile(samples, 1 - alpha))]


def _resample(yes, n, rng, size):
    """Bootstrap of the taps in each cell: resampling n Bernoulli taps is a binomial draw at the cell's rate."""
    yes, n = np.atleast_1d(yes), np.atleast_1d(n)
    return rng.binomial(n, yes / n, size=(size, len(n)))


def sdt_change(base: tuple, state: tuple, settings: dict) -> dict:
    """Change in d' and c from a base state to another; base and state are ((hit yes, n), (false-alarm yes, n))."""
    margin = params.get("analysis.smallest_change_z")
    rng = np.random.default_rng(settings["bootstrap_seed"])
    r = settings["bootstrap_resamples"]
    point = {k: sdt(*state)[k] - sdt(*base)[k] for k in ("d", "c")}
    draws = {k: np.empty(r) for k in point}
    cells = [base[0], base[1], state[0], state[1]]
    samples = [_resample(y, n, rng, r)[:, 0] for y, n in cells]
    zs = [z_rate(s, n) for s, (_, n) in zip(samples, cells)]
    draws["d"] = (zs[2] - zs[3]) - (zs[0] - zs[1])
    draws["c"] = -(zs[2] + zs[3]) / 2 + (zs[0] + zs[1]) / 2
    out = {}
    for k in point:
        ci = _interval(draws[k], settings["alpha"])
        out[k] = {"change": float(point[k]), "ci": ci, "verdict": verdict(point[k], ci, margin)}
    out["base"], out["state"] = sdt(*base), sdt(*state)
    return out


# --- probit fits on the cue combinations ---------------------------------------------------------------------------
def _negloglik(beta, x, yes, n):
    eta = x @ beta
    return -(yes * stats.norm.logcdf(eta) + (n - yes) * stats.norm.logcdf(-eta)).sum()


def _grad(beta, x, yes, n):
    eta = x @ beta
    pdf = stats.norm.pdf(eta)
    ratio_yes = pdf / np.clip(stats.norm.cdf(eta), 1e-300, None)
    ratio_no = pdf / np.clip(stats.norm.cdf(-eta), 1e-300, None)
    return -x.T @ (yes * ratio_yes - (n - yes) * ratio_no)


def _fit(x, yes, n):
    """Probit maximum likelihood on corrected counts (every cell, as the ledger's correction says)."""
    add, total = LOG_LINEAR
    _check()
    y, m = np.asarray(yes, float) + add, np.asarray(n, float) + total
    res = optimize.minimize(_negloglik, np.zeros(x.shape[1]), args=(x, y, m), jac=_grad, method="BFGS",
                            options={"gtol": 1e-10, "maxiter": 1000})
    return res.x, res.fun


def _x(design: pd.DataFrame) -> np.ndarray:
    return np.column_stack([np.ones(len(design)), design.to_numpy(dtype=float)])


def cue_weights(design: pd.DataFrame, yes, n) -> pd.Series:
    """Probit intercept and one weight per cue group (design: one row per combination, 0/1 per cue)."""
    beta, _ = _fit(_x(design), yes, n)
    return pd.Series(beta, index=["intercept", *design.columns])


def state_effect(design: pd.DataFrame, base: tuple, state: tuple, settings: dict) -> dict:
    """How a state changes the cue fit: the intercept change (willingness), each cue's weight change with a bootstrap
    interval, and the likelihood-ratio test of state x cue interactions (cue reweighting against a uniform shift)."""
    x = _x(design)
    k = x.shape[1]
    stacked = np.vstack([x, x])
    shift = np.r_[np.zeros(len(x)), np.ones(len(x))]
    uniform = np.column_stack([stacked, shift])
    full = np.column_stack([stacked, shift[:, None] * stacked])

    def fits(by, bn, sy, sn):
        yes, n = np.r_[by, sy], np.r_[bn, sn]
        return _fit(uniform, yes, n), _fit(full, yes, n)

    (_, nll_u), (beta, nll_f) = fits(*base, *state)
    lr = 2 * (nll_u - nll_f)
    p = float(stats.chi2.sf(lr, k - 1))
    rng = np.random.default_rng(settings["bootstrap_seed"])
    r = settings["bootstrap_resamples"]
    bs, ss = _resample(*base, rng, r), _resample(*state, rng, r)
    deltas = np.array([_fit(full, np.r_[bs[i], ss[i]], np.r_[base[1], state[1]])[0][k:] for i in range(r)])
    names = ["intercept", *design.columns]
    out = {"interaction_lr": float(lr), "interaction_p": p, "weights": {}}
    for j, name in enumerate(names):
        entry = {"change": float(beta[k + j]), "ci": _interval(deltas[:, j], settings["alpha"])}
        if name == "intercept":
            out["intercept"] = entry
        else:
            out["weights"][name] = entry
    return out


# --- additive against pass/fail (ANA-H1-01) -----------------------------------------------------------------------
def _loglik_per_tap(p, yes, n):
    p = np.asarray(p, float)
    return float((yes * np.log(p) + (n - yes) * np.log1p(-p)).sum() / np.sum(n))


def additive_vs_veto(design: pd.DataFrame, yes, n, train, test) -> dict:
    """Fit both rules on the ``train`` combinations (index labels of design) and score them on ``test``.

    Additive: probit of the summed cue weights. Pass/fail: yes needs every cue in ``require`` and none in ``veto``
    (disjoint sets of cue groups, searched over all 3^k assignments by training likelihood); one yes rate when the rule
    passes and one when it fails, each from the pooled corrected training counts."""
    yes, n = pd.Series(np.asarray(yes), index=design.index), pd.Series(np.asarray(n), index=design.index)
    tr, te = design.loc[train], design.loc[test]
    beta, _ = _fit(_x(tr), yes[train], n[train])
    additive = {"weights": dict(zip(["intercept", *design.columns], beta.tolist())),
                "held_out_loglik": _loglik_per_tap(stats.norm.cdf(_x(te) @ beta), yes[test], n[test])}
    best = None
    cues = list(design.columns)
    for roles in itertools.product(("free", "require", "veto"), repeat=len(cues)):
        require = [c for c, r in zip(cues, roles) if r == "require"]
        veto = [c for c, r in zip(cues, roles) if r == "veto"]

        def passes(d):
            return d[require].all(axis=1) & ~d[veto].any(axis=1)

        ok = passes(tr)
        rates = {flag: corrected(yes[train][ok == flag].sum(), n[train][ok == flag].sum()) for flag in (True, False)}
        p_train = np.where(ok, rates[True], rates[False])
        ll = _loglik_per_tap(p_train, yes[train], n[train])
        size = len(require) + len(veto)
        if best is None or ll > best[0] + 1e-12 or (abs(ll - best[0]) <= 1e-12 and size < best[1]):
            best = (ll, size, require, veto, rates, passes)
    _, _, require, veto, rates, passes = best
    p_test = np.where(passes(te), rates[True], rates[False])
    veto_out = {"require": require, "veto": veto, "p_pass": float(rates[True]), "p_fail": float(rates[False]),
                "held_out_loglik": _loglik_per_tap(p_test, yes[test], n[test])}
    return {"additive": additive, "veto": veto_out}


def dot_state_interaction(settings: dict, state_dot, state_empty, rest_dot, rest_empty, scale: str = "mean") -> dict:
    """ANA-VISION-01 (DEC-027, DEC-046): the dot's effect under a state minus its effect at rest, on per-tap values
    (spike counts with scale "mean"; yes/no with scale "probit", rates corrected as above). A gain on the cue (the
    state amplifies the dot, Hindmarsh Sten et al. 2021) gives an interaction above 0; willingness alone (the same
    shift with and without the dot) gives 0. Interval: 1 - 2 alpha from bootstrap resamples of the taps in each of the
    four cells, so "lower > 0" is the one-sided test at alpha. NaN taps (already singing) leave the sample."""
    cells = [np.asarray(c, dtype=float) for c in (state_dot, state_empty, rest_dot, rest_empty)]
    cells = [c[~np.isnan(c)] for c in cells]
    if any(c.size == 0 for c in cells):
        raise ValueError("every cell needs at least one tap")
    if scale == "mean":
        def stat(cs):
            return (cs[0].mean() - cs[1].mean()) - (cs[2].mean() - cs[3].mean())
    elif scale == "probit":
        def stat(cs):
            z = [z_rate(c.sum(), c.size) for c in cs]
            return (z[0] - z[1]) - (z[2] - z[3])
    else:
        raise ValueError(f"scale must be 'mean' or 'probit'; got {scale!r}")
    rng = np.random.default_rng(settings["bootstrap_seed"])
    boot = np.array([stat([rng.choice(c, c.size) for c in cells]) for _ in range(settings["bootstrap_resamples"])])
    lo, hi = np.quantile(boot, [settings["alpha"], 1 - settings["alpha"]])
    return {"interaction": float(stat(cells)), "ci": [float(lo), float(hi)], "greater": bool(lo > 0),
            "dot_effect_state": float(stat([cells[0], cells[1], cells[1], cells[1]])),
            "dot_effect_rest": float(stat([cells[2], cells[3], cells[3], cells[3]])), "scale": scale}
