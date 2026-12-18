"""flytrap.app.dating: the dating page's rules (plan Task 3, design section 3a), on small hand-made grids."""
from collections import Counter

import numpy as np
import pytest

from flytrap.app import dating
from flytrap.app.dating import Change, Her, Him, apply, crowd, ends, meters, motivation_scaled, next_round, situation, \
    tap, why_not
from flytrap.app.dating_grid import KINDS, Grid
from flytrap.core import params

SEEDS = params.get("app.date_seeds")
WARM, COLD = Change(0, "off", False, 1), Change(0, "off", False, -2)


@pytest.fixture
def grid_with_nan_seed(grid):
    grid.yes[KINDS.index("typical"), 0, 0, 7] = np.nan          # seed 7 already singing: typical, no scent, step 1
    return grid


@pytest.fixture
def flat_grid(monkeypatch):
    g = Grid.empty(SEEDS)
    g.yes[:] = (np.arange(SEEDS) % 4 == 0)                       # 25% everywhere: no change of mood or scent helps
    for f in ("p1", "push", "brake", "song"):
        getattr(g, f)[:] = 1
    g.done[:] = True
    monkeypatch.setattr(dating, "_grid", lambda: g)
    return g


def test_situation():
    assert situation(Her(5)) == "none" and situation(Her(5, "low")) == "low_male"
    assert situation(Her(5, "low", True)) == situation(Her(5, "off", True)) == "taken"


def test_full_male_scent_outranks_taken():
    assert situation(Her(5, "full", True)) == "full_male"


def test_step_is_clamped():
    assert apply(Him("typical", 3, "typical"), Her(9), Change(3, "off", False, 0))[1].step == 10
    assert apply(Him("typical", 3, "typical"), Her(2), Change(-3, "off", False, 0))[1].step == 1


def test_one_reply_moves_her_at_most_the_ledger_steps():
    most = params.get("app.date_female_steps")
    assert apply(Him("typical", 3, "typical"), Her(1), Change(most + 4, "off", False, 0))[1].step == 1 + most


def test_signals_carry_over():
    her = apply(Him("typical", 3, "typical"), Her(5, "low", True), Change(1, "off", False, 0))[1]
    assert her == Her(6, "low", True)
    assert apply(Him("typical", 3, "typical"), Her(5, "low"), Change(0, "full", False, 0))[1].scent == "full"


def test_cold_lowers_one_rung_per_point():
    assert apply(Him("typical", 3, "typical"), Her(5), Change(0, "off", False, -1))[0].motivation == "middling"
    assert apply(Him("typical", 3, "typical"), Her(5), Change(0, "off", False, -2))[0].motivation == "low"
    assert apply(Him("low", 3, "low"), Her(5), Change(0, "off", False, 2))[0].motivation == "typical"


def test_motivation_is_clamped():
    assert apply(Him("low", 3, "low"), Her(5), Change(0, "off", False, -2))[0].motivation == "lowest"
    assert apply(Him("highest", 3, "typical"), Her(5), Change(0, "off", False, 2))[0].motivation == "highest"
    most = params.get("app.date_warmth_steps")
    assert apply(Him("low", 3, "lowest"), Her(5), Change(0, "off", False, most + 3))[0].motivation == \
        KINDS[KINDS.index("lowest") - most]


def test_no_at_the_bottom_ends():
    assert ends(Him("low", 3, "lowest"), yes=False) and not ends(Him("low", 3, "lowest"), yes=True)
    assert not ends(Him("low", 3, "low"), yes=False)


def test_warm_never_ends():   # applied before the tap, so he is off the lowest when it lands
    assert not any(ends(apply(Him("low", 3, m), Her(1, "full"), WARM)[0], yes=False) for m in KINDS[:5])


def test_mal_silenced_never_ends():   # dopamine acts through mAL; silencing mAL removed tap-induced endings
    h, _ = apply(Him("mal_silenced", 3, "mal_silenced"), Her(5), COLD)
    assert h.motivation == "mal_silenced" and not ends(h, yes=False)


def test_taps_walk_the_saved_seeds(grid_with_nan_seed):   # seed 7 already singing in that cell
    h2, _ = tap(Him("typical", 5, "typical", taps=2), Her(1))
    assert h2.taps == 4                                    # 7 skipped, 8 used


def test_tap_reads_his_current_mood_and_her_cell(grid):
    # seed 0 says yes wherever the cell's chance is above zero; the lowest rung at step 1 has none
    assert tap(Him("typical", 0, "typical"), Her(10))[1] is True
    assert tap(Him("typical", 0, "lowest"), Her(1))[1] is False


def test_taps_wrap(grid):
    assert tap(Him("typical", 127, "typical", taps=1), Her(1))[0].taps == 2   # seed 0


def test_a_cell_always_singing_counts_as_yes(grid):
    grid.yes[KINDS.index("typical"), 0, 0] = np.nan
    assert tap(Him("typical", 3, "typical"), Her(1)) == (Him("typical", 3, "typical", taps=SEEDS), True)


def test_next_round_skips_matched(grid):
    ms = [Him("typical", 1, "typical", 1, matched=True), Him("low", 2, "low", 1)]
    assert [h.seed for h, _ in next_round(ms, Her(5))] == [2]


def test_next_round_matches_on_yes(grid):
    (h, yes), = next_round([Him("highest", 0, "highest", 1)], Her(10))
    assert yes and h.matched and h.taps == 2


def test_crowd(grid):
    c = crowd(10, draw=1)
    assert len(c) == 24 == len({m.seed for m in c}) and c == crowd(10, draw=1) and c != crowd(10, draw=2)
    assert Counter(m.kind for m in c) == dict(zip(KINDS, params.get("app.date_crowd"))) and all(m.taps == 1 for m in c)
    assert all(m.motivation == m.kind for m in c)
    assert [m.kind for m in c] != sorted((m.kind for m in c), key=KINDS.index)   # shuffled
    assert all(m.matched == tap(Him(m.kind, m.seed, m.kind), Her(10))[1] for m in c)


def test_why_not_luck_when_nothing_clears_the_range(flat_grid):
    assert why_not(Him("typical", 3, "typical"), Her(5))["reason"] == "luck"


def test_why_not_mood_and_scent(grid):
    assert why_not(Him("lowest", 3, "lowest"), Her(5))["reason"] == "mood"      # 2 rungs x 8 points > 3 steps x 4
    w = why_not(Him("mal_silenced", 3, "mal_silenced"), Her(3))                  # warmth cannot move him
    assert w["reason"] == "scent" and w["chance_if"]["mood"] == w["chance"] < w["chance_if"]["scent"]


def test_meters(grid):
    m = meters(Him("typical", 0, "typical", taps=1), Her(10))
    assert set(m) == {"push", "brake", "arousal", "chance", "chance_range", "singing"}
    assert all(0 <= m[k]["scaled"] <= 100 for k in ("push", "brake", "arousal", "chance"))
    assert m["push"]["scaled"] == 100 and m["chance_range"][0] <= m["chance"]["value"] <= m["chance_range"][1]
    assert m["singing"] is True and meters(Him("typical", 0, "lowest", taps=1), Her(1))["singing"] is False


def test_motivation_scaled():
    assert [motivation_scaled(m) for m in KINDS] == [100, 75, 50, 25, 0, 75]


def test_this_tap_reads_the_seed_he_just_used(grid):
    him, her = Him("typical", 5, "typical", 0, True), Her(6, "off", False)
    him, yes = dating.tap(him, her)
    t = dating.this_tap(him, her)
    seed = (him.seed + him.taps - 1) % params.get("app.date_seeds")
    cell = dating._cell(him, her)
    assert t["sang"] == bool(grid.song[cell][seed] > 0) == meters(him, her)["singing"]
    assert t["p1"]["value"] == float(grid.p1[cell][seed]) and t["brake"]["value"] == float(grid.brake[cell][seed])
    for name in ("p1", "push", "brake", "song"):
        assert 0 <= t[name]["rank"] <= 100


def test_this_tap_ranks_against_every_saved_tap(grid):
    hot = dating.this_tap(Him("highest", 0, "highest", 1, True), Her(10, "off", False))
    cold = dating.this_tap(Him("lowest", 0, "lowest", 1, True), Her(1, "full", False))
    assert hot["p1"]["rank"] > cold["p1"]["rank"] and hot["brake"]["rank"] < cold["brake"]["rank"]


def test_this_tap_needs_a_tap(grid):
    with pytest.raises(ValueError):
        dating.this_tap(Him("typical", 5, "typical", 0, True), Her(6, "off", False))
