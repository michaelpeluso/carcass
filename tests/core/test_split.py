"""core.split: the calibration/test split file is validated strictly, and only test-only conditions are held out."""
import pytest

from flytrap.core import split

GOOD = """name: split
settings: {alpha: 0.05, bootstrap_resamples: 100, bootstrap_seed: 0, taps_per_cell: 10, saturation_yes_rate: 0.9, ceiling_item: C1}
rules: [r]
calibration:
  - {id: C1, phenotype: p, source: s, a: {condition: baseline, profile: virgin_female},
     b: {condition: baseline, profile: no_cue}, direction: greater, measure: yes_rate, sweep_points: [0, 1]}
test:
  experiments: [h0.yaml]
  items:
    - {id: T1, phenotype: p, source: s, a: {condition: "lesion:or67d_orn", profile: male},
       b: {condition: baseline, profile: male}, direction: greater, measure: yes_rate, sweep_points: [1]}
reserved:
  - {id: R1, phenotype: p, source: s, a: {condition: "lesion:p1", profile: virgin_female},
     b: {condition: baseline, profile: virgin_female}, direction: less, measure: song_dn_spikes, sweep_points: [1]}
"""


def test_a_good_split_loads():
    s = split.loads(GOOD)
    assert [(g, i["id"]) for g, i in split.items(s)] == [("calibration", "C1"), ("test", "T1"), ("reserved", "R1")]


def test_only_conditions_unique_to_the_test_set_are_held_out():
    assert split.held_out_conditions(split.loads(GOOD)) == {"lesion:or67d_orn"}


@pytest.mark.parametrize("bad, match", [
    ("direction: greater, measure: yes_rate, sweep_points: [0, 1]",
     None),
    ("direction: up, measure: yes_rate, sweep_points: [0, 1]", "direction"),
    ("direction: greater, measure: yes, sweep_points: [0, 1]", "measure"),
    ("direction: greater, measure: yes_rate, sweep_points: []", "sweep_points"),
])
def test_items_are_checked(bad, match):
    text = GOOD.replace("direction: greater, measure: yes_rate, sweep_points: [0, 1]", bad)
    if match is None:
        split.loads(text)
    else:
        with pytest.raises(ValueError, match=match):
            split.loads(text)


def test_settings_and_ids_are_checked():
    with pytest.raises(ValueError, match="settings"):
        split.loads(GOOD.replace(", saturation_yes_rate: 0.9", ""))
    with pytest.raises(ValueError, match="unique"):
        split.loads(GOOD.replace("id: R1", "id: C1"))
    for bad in ("experiments: []", "experiments: h0.yaml", "experiments: ['']"):
        with pytest.raises(ValueError, match="experiment"):
            split.loads(GOOD.replace("experiments: [h0.yaml]", bad))
