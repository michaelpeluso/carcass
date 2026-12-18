"""readouts: the song-onset yes/no rule (scaffold C3) and its calibrated fallback."""
import numpy as np
import pytest

from flytrap.connectome import populations
from flytrap.readouts import READOUTS, calibrate_threshold


@pytest.fixture(autouse=True)
def fake_populations(monkeypatch):
    fake = {"song_dn": [0, 1], "p1": [2, 3], "wing_premotor": [4]}
    monkeypatch.setattr(populations, "_resolved",
                        lambda: {k: {"role": "interneuron", "idx": v, "sides": [None] * len(v)} for k, v in fake.items()})


def test_song_onset_yes_at_one_spike():
    out = READOUTS.get("song_onset").read(np.array([1, 0, 0, 0, 0]))
    assert out["yes"] == 1.0 and out["song_dn_spikes"] == 1


def test_song_onset_no_without_spikes():
    assert READOUTS.get("song_onset").read(np.array([0, 0, 9, 9, 9]))["yes"] == 0.0


def test_counts_include_p1_and_premotor():
    out = READOUTS.get("song_onset").read(np.array([2, 3, 4, 5, 6]))
    assert (out["song_dn_spikes"], out["p1_spikes"], out["premotor_spikes"]) == (5, 9, 6)


def test_song_onset_has_a_citation():
    assert "C3" in READOUTS.get("song_onset").citation


def test_calibrate_threshold_hits_target():
    assert calibrate_threshold(np.array([0, 0, 1, 2, 3, 5, 8, 9, 10, 12]), 0.442) == 6


def test_calibrate_threshold_all_zero_returns_one():
    assert calibrate_threshold(np.zeros(10, dtype=int), 0.442) == 1


def test_calibrate_threshold_zero_target_stops_past_the_maximum():
    assert calibrate_threshold(np.array([0, 3, 7]), 0.0) == 8


@pytest.mark.parametrize("spikes, target", [([], 0.442), ([1, 2], -0.1), ([1, 2], 1.5), ([1, 2], float("nan"))])
def test_calibrate_threshold_refuses_bad_inputs(spikes, target):
    with pytest.raises(ValueError):
        calibrate_threshold(np.array(spikes), target)


def test_song_initiation_counts_a_tap_only_if_the_song_neurons_were_silent_before_it():
    """C3b (Zhang et al. 2018): a tap's yes/no is an initiation by a male not yet courting; a tap made while the song
    neurons already fire is 'already singing' and carries no yes/no."""
    read = READOUTS.get("song_initiation").read
    quiet = read(np.array([1, 0, 0, 0, 0]), pre_counts=np.array([0, 0, 5, 5, 5]))
    assert quiet["yes"] == 1.0 and quiet["already_singing"] == 0.0 and quiet["pre_song_dn_spikes"] == 0
    assert read(np.array([0, 0, 0, 0, 0]), pre_counts=np.zeros(5, int))["yes"] == 0.0
    singing = read(np.array([3, 0, 0, 0, 0]), pre_counts=np.array([0, 2, 0, 0, 0]))
    assert np.isnan(singing["yes"]) and singing["already_singing"] == 1.0 and singing["pre_song_dn_spikes"] == 2
    assert singing["song_dn_spikes"] == 3


def test_song_initiation_without_a_pre_tap_period_counts_every_tap():
    out = READOUTS.get("song_initiation").read(np.array([1, 0, 0, 0, 0]))
    assert out["yes"] == 1.0 and out["already_singing"] == 0.0


def test_song_onset_ignores_the_pre_tap_period():
    assert READOUTS.get("song_onset").read(np.array([1, 0, 0, 0, 0]), pre_counts=np.array([9, 0, 0, 0, 0]))["yes"] == 1.0


def test_song_initiation_vision_adds_lc10a_lc4_lplc2_per_side_and_the_giant_fibre(monkeypatch):
    fake = {"song_dn": ([0], [None]), "p1": ([1], [None]), "wing_premotor": ([2], [None]),
            "lc10a": ([3, 4], ["L", "R"]), "lc4": ([5, 6], ["L", "R"]), "lplc2": ([7, 8], ["L", "R"]),
            "giant_fibre": ([9], ["L"]), "tutua_1": ([9], ["L"]), "tutua_2": ([9], ["L"])}
    monkeypatch.setattr(populations, "_resolved",
                        lambda: {k: {"role": "x", "idx": i, "sides": s} for k, (i, s) in fake.items()})
    counts = np.arange(10)
    out = READOUTS.get("song_initiation_vision").read(counts, np.zeros(10, dtype=int))
    base = READOUTS.get("song_initiation").read(counts, np.zeros(10, dtype=int))
    assert {k: out[k] for k in base} == base
    assert (out["lc10a_left_spikes"], out["lc10a_right_spikes"]) == (3, 4)
    assert (out["lc4_left_spikes"], out["lplc2_right_spikes"], out["giant_fibre_spikes"]) == (5, 8, 9)


def test_song_initiation_vision_records_tutua_per_side(monkeypatch):
    fake = {"song_dn": ([0], [None]), "p1": ([1], [None]), "wing_premotor": ([2], [None]),
            "lc10a": ([3], ["L"]), "lc4": ([3], ["L"]), "lplc2": ([3], ["L"]), "giant_fibre": ([3], ["L"]),
            "tutua_1": ([4, 5], ["L", "R"]), "tutua_2": ([6, 7], ["L", "R"])}
    monkeypatch.setattr(populations, "_resolved",
                        lambda: {k: {"role": "x", "idx": i, "sides": s} for k, (i, s) in fake.items()})
    out = READOUTS.get("song_initiation_vision").read(np.arange(8), np.zeros(8, dtype=int))
    assert (out["tutua_1_left_spikes"], out["tutua_1_right_spikes"]) == (4, 5)
    assert (out["tutua_2_left_spikes"], out["tutua_2_right_spikes"]) == (6, 7)
