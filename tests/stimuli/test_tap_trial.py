"""stimuli.cues and stimuli.tap: the cue profiles (scaffold C2b) and the 500 ms tap trial (C2)."""
import numpy as np
import pytest

from flytrap.connectome import populations
from flytrap.core import params
from flytrap.stimuli import cues, tap
from flytrap.stimuli.ambient import Drive


def test_profiles_match_ledger():
    for name in ("virgin_female", "mated_female", "male"):
        assert cues.PROFILES.get(name).populations == tuple(params.get(f"profiles.{name}"))
    assert cues.PROFILES.get("male").populations == ("m_cells_fore", "gr32a_grn", "or67d_orn")


def test_rate_for_f_cells_is_measured_value():
    assert cues.rate_for("f_cells_fore") == 60
    assert [cues.rate_for("f_cells_fore", i) for i in (0, 1)] == [38, 81]


def test_rate_for_m_cells_is_toda_measured_value():
    # DEC-041: M cells borrow Toda et al. 2012's ppk23 rate (Fig. 2G, mean +/- 1 SEM)
    assert cues.rate_for("m_cells_fore") == params.get("courtship.m_cell_rate_hz") == 60
    assert [cues.rate_for("m_cells_fore", i) for i in (0, 1)] == params.sweep("courtship.m_cell_rate_hz") == [38, 81]


def test_rate_for_gr32a_is_lacaille_sweep_and_requires_index():
    with pytest.raises(ValueError, match="no measured rate"):
        cues.rate_for("gr32a_grn")
    low, high = (cues.rate_for("gr32a_grn", i) for i in (0, 1))
    assert [low, high] == params.get("courtship.gr32a_rate_sweep_hz")
    assert 3 <= low < high <= 15                     # Lacaille 2007 Fig. 3E, 10^-12 to 10^-8 M, spikes per 2 s / 2
    assert [cues.rate_for("or67d_orn", i) for i in (0, 1)] == params.get("courtship.cva_rate_sweep_hz")


def test_contact_rate_sweep_is_gone():
    with pytest.raises(KeyError):
        params.get("courtship.contact_rate_sweep_hz")


@pytest.mark.parametrize("index", [True, -1, 2, 1.0])
def test_rate_for_refuses_a_sweep_index_other_than_0_or_1(index):
    with pytest.raises(ValueError, match="sweep_index"):
        cues.rate_for("gr32a_grn", index)


def test_rate_for_unknown_population_is_refused():
    with pytest.raises(KeyError, match="no cue rate"):
        cues.rate_for("mal")


def test_p1_activation_rate_is_the_c10_sweep():
    assert [cues.rate_for("p1", i) for i in (0, 1)] == params.get("courtship.p1_activation_sweep_hz")
    with pytest.raises(ValueError, match="sweep point"):
        cues.rate_for("p1")


def test_control_profiles_are_registered():
    no_cue, p1 = cues.PROFILES.get("no_cue"), cues.PROFILES.get("p1_activation")
    assert no_cue.populations == () and not no_cue.declared
    assert p1.populations == ("p1",) and p1.declared and "C10" in p1.citation


class FakeBrain:
    def __init__(self):
        self.calls, self.declared = [], []

    def drive_sensory(self, key, idx, rate_hz):
        self.calls.append(("drive", key, list(idx), rate_hz))

    def drive_declared(self, key, idx, rate_hz, citation):
        self.calls.append(("declared", key, list(idx), rate_hz, citation))

    def new_trial(self, seed):
        self.calls.append(("new_trial", seed))

    def run(self, duration_ms):
        self.calls.append(("run", duration_ms))
        self.runs = getattr(self, "runs", 0) + 1

    def set_rate(self, key, rate_hz):
        self.calls.append(("set_rate", key, rate_hz))

    def spike_counts(self):
        return np.array([1, 2, 3]) * getattr(self, "runs", 0)     # spikes since new_trial grow with every run


@pytest.fixture
def fake_populations(monkeypatch):
    fake = {"m_cells_fore": [0], "gr32a_grn": [1], "or67d_orn": [2], "p1": [3]}
    monkeypatch.setattr(populations, "_resolved",
                        lambda: {k: {"role": "sensory", "idx": v, "sides": [None]} for k, v in fake.items()})


def test_drive_profile_drives_each_population_once(fake_populations):
    brain = FakeBrain()
    rates = {"m_cells_fore": 10.0, "gr32a_grn": 20.0, "or67d_orn": 30.0}
    tap.drive_profile(brain, cues.PROFILES.get("male"), rates)
    assert brain.calls == [("drive", "m_cells_fore", [0], 10.0), ("drive", "gr32a_grn", [1], 20.0),
                           ("drive", "or67d_orn", [2], 30.0)]


def test_sensory_profiles_never_use_the_declared_route(fake_populations):
    brain = FakeBrain()
    tap.drive_profile(brain, cues.PROFILES.get("male"), {"m_cells_fore": 1.0, "gr32a_grn": 1.0, "or67d_orn": 1.0})
    assert all(call[0] == "drive" for call in brain.calls)


def test_declared_profile_drives_through_the_declared_route_with_its_citation(fake_populations):
    brain = FakeBrain()
    profile = cues.PROFILES.get("p1_activation")
    tap.drive_profile(brain, profile, {"p1": 50.0})
    assert brain.calls == [("declared", "p1", [3], 50.0, profile.citation)]


def test_no_cue_profile_drives_nothing(fake_populations):
    brain = FakeBrain()
    tap.drive_profile(brain, cues.PROFILES.get("no_cue"), {})
    assert brain.calls == []


def test_drive_profile_needs_every_rate(fake_populations):
    with pytest.raises(KeyError, match="gr32a_grn"):
        tap.drive_profile(FakeBrain(), cues.PROFILES.get("male"), {"m_cells_fore": 10.0, "or67d_orn": 30.0})


def test_tap_trial_runs_window_and_returns_counts():
    brain = FakeBrain()
    counts = tap.tap_trial(brain, seed=7)
    assert brain.calls == [("new_trial", 7), ("run", params.get("courtship.tap_window_ms"))]
    assert counts.tolist() == [1, 2, 3]


def test_the_ledger_has_the_or67d_female_profile():
    """DEC-022: F cells + Or67d ORNs, for CAL-OR67D-FEMALE."""
    assert cues.PROFILES.get("or67d_female").populations == ("f_cells_fore", "or67d_orn")


BACKGROUND = [Drive("ambient:ORN_DA1", (2,), 1.0, "ambient.da1_rate_hz"),
              Drive("ambient:ORN_DM1", (5, 6), 9.0, "ambient.wildtype_rest_hz")]


def test_a_cue_adds_to_the_resting_rate_of_its_own_neurons(fake_populations):
    """DEC-020: one drive per neuron, at rest + cue; the background keeps the neurons no cue reaches."""
    brain = FakeBrain()
    rates = {"m_cells_fore": 10.0, "gr32a_grn": 20.0, "or67d_orn": 30.0}
    plan = tap.drive_profile(brain, cues.PROFILES.get("male"), rates, BACKGROUND)
    assert brain.calls == [("drive", "ambient:ORN_DM1", [5, 6], 9.0), ("drive", "m_cells_fore", [0], 10.0),
                           ("drive", "gr32a_grn", [1], 20.0), ("drive", "or67d_orn", [2], 31.0)]
    pre = 1.0 + params.get("courtship.pre_tap_rate_hz")["or67d_orn"]         # DEC-035: cVA starts before contact
    assert plan == {"m_cells_fore": (0.0, 10.0), "gr32a_grn": (0.0, 20.0), "or67d_orn": (pre, 31.0)}


def test_no_cue_with_a_background_drives_only_the_background(fake_populations):
    brain = FakeBrain()
    assert tap.drive_profile(brain, cues.PROFILES.get("no_cue"), {}, BACKGROUND) == {}
    assert brain.calls == [("drive", "ambient:ORN_DA1", [2], 1.0), ("drive", "ambient:ORN_DM1", [5, 6], 9.0)]


def test_a_cue_population_spanning_different_resting_rates_is_refused(monkeypatch):
    monkeypatch.setattr(populations, "_resolved", lambda: {"or67d_orn": {"role": "sensory", "idx": [2, 3]}})
    mixed = [Drive("ambient:ORN_DA1", (2,), 1.0, "a"), Drive("ambient:ORN_X", (3,), 9.0, "b")]
    profile = cues.Profile("or67d_only", ("or67d_orn",), "test")
    with pytest.raises(ValueError, match="resting rate"):
        tap.drive_profile(FakeBrain(), profile, {"or67d_orn": 30.0}, mixed)


def test_tap_trial_holds_cues_at_rest_before_the_tap_and_counts_the_window_only():
    brain = FakeBrain()
    plan = {"or67d_orn": (1.0, 31.0)}
    window = params.get("courtship.tap_window_ms")
    counts = tap.tap_trial(brain, seed=7, cues=plan, pre_tap_ms=300.0)
    assert brain.calls == [("new_trial", 7), ("set_rate", "or67d_orn", 1.0), ("run", 300.0),
                           ("set_rate", "or67d_orn", 31.0), ("run", window)]
    assert counts.tolist() == [1, 2, 3]          # two runs' spikes minus the pre-tap run's



def test_pre_tap_rate_for_or67d_is_the_ledger_value():
    assert cues.pre_tap_rate_for("or67d_orn") == params.get("courtship.pre_tap_rate_hz")["or67d_orn"]


def test_pre_tap_rate_absent_is_none():
    assert cues.pre_tap_rate_for("m_cells_fore") is None


def test_pre_tap_drive_only_for_listed_cues(fake_populations):
    """DEC-035: a cue with a pre-tap rate fires at rest + that rate before contact; the others stay at rest."""
    plan = tap.drive_profile(FakeBrain(), cues.PROFILES.get("male"),
                             {"m_cells_fore": 10.0, "gr32a_grn": 20.0, "or67d_orn": 30.0})
    assert plan["m_cells_fore"][0] == 0.0 and plan["gr32a_grn"][0] == 0.0
    assert plan["or67d_orn"][0] == params.get("courtship.pre_tap_rate_hz")["or67d_orn"]


def test_pre_tap_rate_ignored_when_the_profile_lacks_the_cue(fake_populations):
    brain = FakeBrain()
    plan = tap.drive_profile(brain, cues.Profile("m_only", ("m_cells_fore",), "test"), {"m_cells_fore": 10.0})
    assert plan == {"m_cells_fore": (0.0, 10.0)}
    assert [c[1] for c in brain.calls] == ["m_cells_fore"]


def test_tap_returns_the_pre_tap_spikes():
    """Taps already singing before contact are read from these counts (song_initiation), not dropped."""
    window, before = tap.tap(FakeBrain(), seed=1, cues={"or67d_orn": (10.0, 31.0)}, pre_tap_ms=300.0)
    assert before is not None and before.tolist() == [1, 2, 3]


TONIC = BACKGROUND + [Drive("tonic:TuTuA_2", (7,), 5.0, "C17; Schretter et al. 2024 Fig. S8b", declared=True)]


def test_a_declared_background_drive_uses_the_declared_route_with_its_source(fake_populations):
    """C17, DEC-048: the TuTuA resting drive is not sensory, so it goes through characterise with its citation."""
    brain = FakeBrain()
    tap.drive_profile(brain, cues.PROFILES.get("no_cue"), {}, TONIC)
    assert ("declared", "tonic:TuTuA_2", [7], 5.0, "C17; Schretter et al. 2024 Fig. S8b") in brain.calls
    assert all(c[0] == "drive" for c in brain.calls if c[1].startswith("ambient:"))


def test_tutua_background_survives_a_cue_profile(monkeypatch):
    fake = {"p1a": [3]}
    monkeypatch.setattr(populations, "_resolved",
                        lambda: {k: {"role": "interneuron", "idx": v, "sides": [None]} for k, v in fake.items()})
    brain = FakeBrain()
    tap.drive_profile(brain, cues.PROFILES.get("p1a_activation"), {"p1a": 10.0}, TONIC)
    declared = {c[1]: c[3] for c in brain.calls if c[0] == "declared"}
    assert declared == {"tonic:TuTuA_2": 5.0, "p1a": 10.0}
