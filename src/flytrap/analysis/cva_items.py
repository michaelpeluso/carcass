"""The cVA fit items F1-F5 (DEC-035; ledger cva_fit), scored by rules declared before any fit run.

Each scorer returns "pass", "fail" or "cant_tell". A yes-rate item scores only when its baseline rate lies inside
``band`` (cva_fit.saturation_band); outside it the model can't show the change. Tests are one-sided at ``alpha``.
"""
import numpy as np
from scipy import stats

CANT_TELL, PASS, FAIL = "cant_tell", "pass", "fail"


def _in_band(yes: int, n: int, band) -> bool:
    return band[0] <= yes / n <= band[1]


def score_falls(base_yes: int, base_n: int, case_yes: int, case_n: int, alpha: float, band) -> str:
    """Taisz-style "activation lowers courtship": the case's yes rate below the baseline's, one-sided Fisher."""
    if not _in_band(base_yes, base_n, band):
        return CANT_TELL
    table = [[case_yes, case_n - case_yes], [base_yes, base_n - base_yes]]
    p = stats.fisher_exact(table, alternative="less").pvalue
    return PASS if p < alpha and case_yes / case_n < base_yes / base_n else FAIL


def score_equivalent(base_yes: int, base_n: int, case_yes: int, case_n: int, alpha: float, margin: float,
                     band) -> str:
    """"Unchanged" (F4): two one-sided tests (normal approximation, unpooled) that the yes-rate difference lies within
    +/- ``margin``; passes only with positive evidence of no change (the split's rule for no-difference claims)."""
    if not _in_band(base_yes, base_n, band):
        return CANT_TELL
    p1, p0 = case_yes / case_n, base_yes / base_n
    d = p1 - p0
    se = np.sqrt(p1 * (1 - p1) / case_n + p0 * (1 - p0) / base_n)
    if se == 0:
        return PASS if abs(d) < margin else FAIL
    z = stats.norm.ppf(1 - alpha)
    return PASS if (d + margin) / se > z and (margin - d) / se > z else FAIL


def score_p1_6h(p1_none, p1_da1, p1_virgin, p1_virgin_da1, alpha: float, max_fraction: float) -> str:
    """Clowney 2015 Fig. 6H: DA1 drive alone adds at most ``max_fraction`` of the P1 a virgin female adds, and DA1
    drive lowers the virgin female's P1 (one-sided Mann-Whitney). P1 spikes per tap in each case."""
    none, da1, virgin, both = (np.asarray(x, dtype=float) for x in (p1_none, p1_da1, p1_virgin, p1_virgin_da1))
    virgin_gain = virgin.mean() - none.mean()
    if virgin_gain <= 0:
        return CANT_TELL
    little = da1.mean() - none.mean() <= max_fraction * virgin_gain
    lowers = stats.mannwhitneyu(both, virgin, alternative="less").pvalue < alpha
    return PASS if little and lowers else FAIL
