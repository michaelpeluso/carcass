"""Cue profiles: the 15 cue combinations (DEC-013, DEC-028) and the Rubin 2026 downstream drives (DEC-028)."""
import itertools

import pytest

from flytrap.connectome import populations
from flytrap.core import params
from flytrap.stimuli import cues


def test_every_non_empty_combination_of_the_four_cue_groups_is_a_profile():
    groups = params.get("profiles.cue_groups")
    combos = [c for r in range(1, len(groups) + 1) for c in itertools.combinations(groups, r)]
    assert len(combos) == 15
    for combo in combos:
        profile = cues.PROFILES.get(cues.combination_name(combo))
        assert profile.populations == combo and not profile.declared


def test_the_natural_profiles_are_combinations():
    for name in ("virgin_female", "mated_female", "male", "or67d_female"):
        natural = cues.PROFILES.get(name).populations
        combo = cues.PROFILES.get(cues.combination_name(natural))
        assert set(combo.populations) == set(natural)


def test_combination_names_follow_the_ledger_order():
    groups = params.get("profiles.cue_groups")
    assert cues.combination_name(reversed(groups[:2])) == "combo:" + "+".join(groups[:2])


def test_each_rubin_line_population_has_a_declared_profile_at_the_p1_rates():
    lines = [n for n in populations.spec() if n.startswith(cues.RUBIN_PREFIX)]
    assert len(lines) == 28
    low, high = params.get("courtship.p1_activation_sweep_hz")
    for name in lines:
        profile = cues.PROFILES.get(cues.rubin_name(name))
        assert profile.declared and profile.populations == (name,)
        assert "C10" in profile.citation and "Rubin" in profile.citation
        assert (cues.rate_for(name, 0), cues.rate_for(name, 1)) == (low, high)
    with pytest.raises(ValueError):
        cues.rate_for(lines[0])


def test_mated_female_carries_the_gr32a_cue():
    # DEC-038 (ISS-023): Miyamoto & Amrein 2008 Fig. 2c, Gr32a is required to tell mated from virgin females
    assert cues.PROFILES.get("mated_female").populations == ("f_cells_fore", "m_cells_fore", "gr32a_grn",
                                                             "or67d_orn")


def test_p1a_activation_drives_the_p1a_types_at_the_p1_rates():
    """DEC-043: Hoopfer et al. 2015's P1a split = pC1_4a, 4b, 12b (Rubin et al. 2026), at C10's rates."""
    assert set(populations.spec()["p1a"]["type"]) == {"pC1_4a", "pC1_4b", "pC1_12b"}
    profile = cues.PROFILES.get("p1a_activation")
    assert profile.declared and profile.populations == ("p1a",)
    assert "C10" in profile.citation and "Hoopfer" in profile.citation and "Rubin" in profile.citation
    assert [cues.rate_for("p1a", i) for i in (0, 1)] == params.get("courtship.p1_activation_sweep_hz")
    assert cues.PROFILES.get("p1_activation").populations == ("p1",)     # the all-pC1 record stays
