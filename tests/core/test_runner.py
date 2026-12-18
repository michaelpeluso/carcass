"""core.runner: experiment files are validated, hashed and frozen before any run."""
import pytest

from flytrap.core import runner

GOOD = """name: t
conditions: [{name: baseline}]
profiles: [male]
sweep_points: [1]
seeds: {start: 0, n: 2}
engine: brian2
readout: song_onset
"""


@pytest.fixture
def exp(tmp_path):
    path = tmp_path / "t.yaml"
    path.write_text(GOOD)
    return path


def test_load_returns_the_experiment(exp):
    spec = runner.load(exp)
    assert spec["profiles"] == ["male"] and spec["seeds"] == {"start": 0, "n": 2}


def test_load_refuses_missing_or_unknown_keys(tmp_path):
    missing = tmp_path / "m.yaml"
    missing.write_text(GOOD.replace("readout: song_onset\n", ""))
    with pytest.raises(ValueError, match="readout"):
        runner.load(missing)
    extra = tmp_path / "x.yaml"
    extra.write_text(GOOD + "colour: red\n")
    with pytest.raises(ValueError, match="colour"):
        runner.load(extra)


def test_load_refuses_bad_sweep_points_and_engine(tmp_path):
    for old, new in (("sweep_points: [1]", "sweep_points: [2]"), ("sweep_points: [1]", "sweep_points: [true]"),
                     ("sweep_points: [1]", "sweep_points: [1, 1]"), ("engine: brian2", "engine: tpu")):
        path = tmp_path / "b.yaml"
        path.write_text(GOOD.replace(old, new))
        with pytest.raises(ValueError):
            runner.load(path)


@pytest.mark.parametrize("old, new, match", [
    ("profiles: [male]", "profiles: [male, male]", "duplicate profiles"),
    ("[{name: baseline}]", "[{name: g, value: 1}, {name: g, value: 1}]", "duplicate conditions"),
    ("n: 2", "n: 0", "seeds"),
    ("start: 0", "start: 0.5", "seeds"),
])
def test_load_refuses_duplicates_and_bad_seeds(tmp_path, old, new, match):
    path = tmp_path / "d.yaml"
    path.write_text(GOOD.replace(old, new))
    with pytest.raises(ValueError, match=match):
        runner.load(path)


def test_condition_label_carries_the_value():
    assert runner.label({"name": "baseline"}) == "baseline"
    assert runner.label({"name": "edge_gain:mal->p1", "value": 0.5}) == "edge_gain:mal->p1=0.5"


def test_frozen_files_are_keyed_by_relative_path(tmp_path):
    frozen = tmp_path / "FROZEN.yaml"
    top, nested = tmp_path / "t.yaml", tmp_path / "sub" / "t.yaml"
    nested.parent.mkdir()
    top.write_text(GOOD)
    nested.write_text(GOOD.replace("n: 2", "n: 3"))
    runner.freeze(top, frozen_file=frozen)
    runner.freeze(nested, frozen_file=frozen)
    assert runner.frozen_digest(nested, frozen_file=frozen) == runner.digest(nested)
    assert runner.frozen_digest(top, frozen_file=frozen) == runner.digest(top)


def test_digest_changes_with_any_edit(exp):
    before = runner.digest(exp)
    exp.write_text(GOOD.replace("n: 2", "n: 3"))
    assert runner.digest(exp) != before


def test_freeze_records_the_digest_and_does_not_overwrite(exp, tmp_path):
    frozen = tmp_path / "FROZEN.yaml"
    runner.freeze(exp, frozen_file=frozen)
    assert runner.frozen_digest(exp, frozen_file=frozen) == runner.digest(exp)
    with pytest.raises(ValueError, match="already frozen"):
        runner.freeze(exp, frozen_file=frozen)


SPLIT = """name: split
settings: {alpha: 0.05, bootstrap_resamples: 100, bootstrap_seed: 0, taps_per_cell: 2, saturation_yes_rate: 0.9, ceiling_item: C1}
rules: [test only]
calibration:
  - {id: C1, phenotype: p, source: s, a: {condition: baseline, profile: virgin_female},
     b: {condition: baseline, profile: male}, direction: greater, measure: yes_rate, sweep_points: [1]}
test: {experiments: [h0.yaml], items: []}
reserved: []
"""


def test_freeze_checks_the_split_as_a_split(tmp_path):
    frozen, split = tmp_path / "FROZEN.yaml", tmp_path / "split.yaml"
    split.write_text(SPLIT.replace("ceiling_item: C1", "ceiling_item: C9"))
    with pytest.raises(ValueError, match="ceiling_item"):
        runner.freeze(split, frozen_file=frozen)
    split.write_text(SPLIT)
    runner.freeze(split, frozen_file=frozen)
    assert runner.frozen_digest(split, frozen_file=frozen) == runner.digest(split)


def test_check_frozen_refuses_unfrozen_or_edited_file(exp, tmp_path):
    frozen = tmp_path / "FROZEN.yaml"
    with pytest.raises(RuntimeError, match="not frozen"):
        runner.check_frozen(exp, frozen_file=frozen)
    runner.freeze(exp, frozen_file=frozen)
    runner.check_frozen(exp, frozen_file=frozen)
    exp.write_text(GOOD.replace("n: 2", "n: 3"))
    with pytest.raises(RuntimeError, match="changed after freezing"):
        runner.check_frozen(exp, frozen_file=frozen)
