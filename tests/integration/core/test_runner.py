"""core.runner with the plug-in modules: a frozen experiment runs every condition x profile x sweep point x seed
on a synthetic network and writes rows and a manifest; an unset ledger value fails before any network is built; the
frozen calibration/test split guards every brain change (ISS-006)."""
import json

import numpy as np
import pandas as pd
import pytest
import yaml
from brian2 import start_scope

from flytrap.connectome import populations
from flytrap.core import params, runner

EXPERIMENT = """name: synthetic
conditions: [{name: baseline}, {name: "lesion:mal"}]
profiles: [male, virgin_female]
sweep_points: [0, 1]
seeds: {start: 3, n: 2}
engine: brian2
readout: song_onset
"""


@pytest.fixture
def network(monkeypatch):
    # 0 F cell, 1 M cell, 2 Gr32a, 3 Or67d (sensory); 4 mAL, 5 P1, 6 song neuron, 7 premotor
    neurons = pd.DataFrame({
        "idx": range(8), "bodyId": range(100, 108), "type": list("ABCDEFGH"),
        "instance": [None] * 8, "somaSide": ["R"] * 8, "rootSide": [None] * 8,
        "superclass": ["vnc_sensory"] * 3 + ["cb_sensory"] + ["cb_intrinsic"] * 2 + ["descending_neuron", "vnc_intrinsic"],
        "sign": [1, 1, 1, 1, -1, 1, 1, 1], "fast": [True] * 8})
    edges = pd.DataFrame({"pre_idx": [0, 1, 2, 3, 4, 5, 6], "post_idx": [5, 5, 4, 5, 5, 6, 7],
                          "weight": [60, 60, 60, 60, 30, 60, 60]})
    fake = {"f_cells_fore": [0], "m_cells_fore": [1], "gr32a_grn": [2], "or67d_orn": [3],
            "mal": [4], "p1": [5], "song_dn": [6], "wing_premotor": [7]}
    monkeypatch.setattr(populations, "_resolved",
                        lambda: {k: {"role": "x", "idx": v, "sides": [None]} for k, v in fake.items()})
    start_scope()
    return neurons, edges


SPLIT = """name: split
settings: {alpha: 0.05, bootstrap_resamples: 100, bootstrap_seed: 0, taps_per_cell: 2, saturation_yes_rate: 0.9, ceiling_item: C1}
rules: [test only]
calibration:
  - {id: C1, phenotype: p, source: s, a: {condition: baseline, profile: virgin_female},
     b: {condition: baseline, profile: male}, direction: greater, measure: yes_rate, sweep_points: [1]}
test:
  experiments: [h0.yaml, h0_mod.yaml]
  items:
    - {id: T1, phenotype: p, source: s, a: {condition: "lesion:gr32a_grn", profile: male},
       b: {condition: baseline, profile: male}, direction: greater, measure: yes_rate, sweep_points: [1]}
reserved: []
"""


def frozen_experiment(tmp_path, text, name="e.yaml", split=SPLIT):
    path, frozen = tmp_path / name, tmp_path / "FROZEN.yaml"
    path.write_text(text)
    runner.freeze(path, frozen_file=frozen)
    if split is not None and not (tmp_path / "split.yaml").exists():
        (tmp_path / "split.yaml").write_text(split)
        runner_split = tmp_path / "split.yaml"
        table = runner._frozen(frozen)
        table["split.yaml"] = runner.digest(runner_split)
        frozen.write_text(__import__("yaml").safe_dump(table, sort_keys=True), encoding="utf-8")
    return path, frozen


def test_run_writes_rows_and_manifest(network, tmp_path):
    path, frozen = frozen_experiment(tmp_path, EXPERIMENT)
    out = tmp_path / "out"
    rows = runner.run(path, out, neurons=network[0], edges=network[1], frozen_file=frozen, target="numpy")
    assert len(rows) == 2 * 2 * 2 * 2
    assert set(rows.columns) >= {"condition", "profile", "sweep_point", "seed", "yes", "song_dn_spikes",
                                 "p1_spikes", "premotor_spikes"}
    assert sorted(rows["seed"].unique()) == [3, 4]
    assert pd.read_parquet(out / "results.parquet").shape == rows.shape
    manifest = json.loads((out / "manifest.json").read_text())
    assert manifest["digest"] == runner.digest(path)
    assert {c["name"]: c["citation"] for c in manifest["conditions"]}["lesion:mal"] == "C9; Shiu et al. 2024 (silencing)"
    assert manifest["ledger"]["courtship.tap_window_ms"] == params.get("courtship.tap_window_ms")
    assert manifest["profiles"]["male"]["rates"]["1"]["m_cells_fore"] == params.sweep("courtship.m_cell_rate_hz")[1]


def test_run_logs_one_progress_line_per_cell(network, tmp_path, caplog):
    path, frozen = frozen_experiment(tmp_path, EXPERIMENT)
    with caplog.at_level("INFO", logger="flytrap.core.runner"):
        runner.run(path, tmp_path / "out", neurons=network[0], edges=network[1], frozen_file=frozen, target="numpy")
    lines = [r.getMessage() for r in caplog.records if r.name == "flytrap.core.runner"]
    assert "8 cells x 2 taps, batch 1" in lines[0]
    assert [line.split("cell ")[1].split(" done")[0] for line in lines[1:]] == [f"{k}/8" for k in range(1, 9)]
    assert lines[-1].endswith("about 0 s left")


def test_run_refuses_an_edited_file(network, tmp_path):
    path, frozen = frozen_experiment(tmp_path, EXPERIMENT)
    path.write_text(EXPERIMENT.replace("n: 2", "n: 1"))
    with pytest.raises(RuntimeError, match="changed after freezing"):
        runner.run(path, tmp_path / "out", neurons=network[0], edges=network[1], frozen_file=frozen, target="numpy")


def test_unset_gain_fails_before_any_build(network, tmp_path, monkeypatch):
    import flytrap.engine.brain as engine_brain

    def spy(*args, **kwargs):
        raise AssertionError("a network was built before the ledger values were checked")
    monkeypatch.setattr(engine_brain, "make_brain", spy)
    text = EXPERIMENT.replace('{name: "lesion:mal"}', '{name: "edge_gain:mal->p1"}')
    path, frozen = frozen_experiment(tmp_path, text)
    with pytest.raises(params.UnsetParameter):
        runner.run(path, tmp_path / "out", neurons=network[0], edges=network[1], frozen_file=frozen, target="numpy")


def test_manifest_records_git_tables_engine_and_declared_drives(network, tmp_path):
    path, frozen = frozen_experiment(tmp_path, EXPERIMENT)
    out = tmp_path / "out"
    runner.run(path, out, neurons=network[0], edges=network[1], frozen_file=frozen, target="numpy")
    manifest = json.loads((out / "manifest.json").read_text())
    assert set(manifest["git"]) == {"head", "clean"}
    assert manifest["tables"]["edges"] == runner.fingerprint(network[1])
    assert manifest["tables"]["neurons"]["rows"] == 8
    assert manifest["engine"] == {"name": "brian2", "target": "numpy", "backend": None, "ran_on": ["brian2/numpy"],
                                  "batch": 1}
    assert manifest["declared_drives"] == []
    assert manifest["file"] == "e.yaml"


def test_run_refuses_to_overwrite_results(network, tmp_path):
    path, frozen = frozen_experiment(tmp_path, EXPERIMENT.replace("n: 2", "n: 1"))
    out = tmp_path / "out"
    kwargs = dict(neurons=network[0], edges=network[1], frozen_file=frozen, target="numpy")
    runner.run(path, out, **kwargs)
    with pytest.raises(FileExistsError):
        runner.run(path, out, **kwargs)
    start_scope()
    runner.run(path, out, overwrite=True, **kwargs)


def test_rows_tell_apart_conditions_that_differ_only_in_value(network, tmp_path):
    text = EXPERIMENT.replace('[{name: baseline}, {name: "lesion:mal"}]',
                              '[{name: "edge_gain:mal->p1", value: 0}, {name: "edge_gain:mal->p1", value: 1}]')
    path, frozen = frozen_experiment(tmp_path, text.replace("n: 2", "n: 1"))
    rows = runner.run(path, tmp_path / "out", neurons=network[0], edges=network[1], frozen_file=frozen,
                      target="numpy")
    assert sorted(rows["condition"].unique()) == ["edge_gain:mal->p1=0", "edge_gain:mal->p1=1"]


def test_bad_condition_fails_before_any_build(network, tmp_path, monkeypatch):
    """shuffled_wiring without a seed raises when applied; the runner applies every condition before building."""
    import flytrap.engine.brain as engine_brain
    monkeypatch.setattr(engine_brain, "make_brain", lambda *a, **k: (_ for _ in ()).throw(AssertionError("built")))
    path, frozen = frozen_experiment(tmp_path, EXPERIMENT.replace('{name: "lesion:mal"}', "{name: shuffled_wiring}"))
    with pytest.raises(ValueError, match="seed"):
        runner.run(path, tmp_path / "out", neurons=network[0], edges=network[1], frozen_file=frozen, target="numpy")


def test_missing_sweep_point_fails_before_any_build(network, tmp_path, monkeypatch):
    import flytrap.engine.brain as engine_brain
    monkeypatch.setattr(engine_brain, "make_brain", lambda *a, **k: (_ for _ in ()).throw(AssertionError("built")))
    path, frozen = frozen_experiment(tmp_path, EXPERIMENT.replace("sweep_points: [0, 1]", "sweep_points: [null]"))
    with pytest.raises(ValueError, match="sweep point"):
        runner.run(path, tmp_path / "out", neurons=network[0], edges=network[1], frozen_file=frozen, target="numpy")


def test_lesion_of_a_driven_population_is_logged(network, tmp_path):
    """A lesion of a population the profile drives (Or67d with the male profile) runs, and the manifest says
    what was silenced. That its output carries nothing is pinned in tests/engine/test_brain.py."""
    text = EXPERIMENT.replace('{name: "lesion:mal"}', '{name: "lesion:or67d_orn"}').replace(
        "profiles: [male, virgin_female]", "profiles: [male]")
    path, frozen = frozen_experiment(tmp_path, text)
    out = tmp_path / "out"
    rows = runner.run(path, out, neurons=network[0], edges=network[1], frozen_file=frozen, target="numpy")
    log = {c["name"]: c["log"] for c in json.loads((out / "manifest.json").read_text())["conditions"]}
    assert log["lesion:or67d_orn"]["silenced"] == "or67d_orn" and log["lesion:or67d_orn"]["n_silenced"] == 1
    assert np.isin(rows["condition"].unique(), ["baseline", "lesion:or67d_orn"]).all()


def test_a_brain_change_needs_the_split(network, tmp_path):
    path, frozen = frozen_experiment(tmp_path, EXPERIMENT, split=None)
    with pytest.raises(RuntimeError, match="freeze the calibration/test split"):
        runner.run(path, tmp_path / "out", neurons=network[0], edges=network[1], frozen_file=frozen, target="numpy")


def test_controls_run_without_the_split(network, tmp_path):
    text = EXPERIMENT.replace('{name: "lesion:mal"}', "{name: shuffled_wiring, value: 3}").replace("n: 2", "n: 1")
    path, frozen = frozen_experiment(tmp_path, text, split=None)
    rows = runner.run(path, tmp_path / "out", neurons=network[0], edges=network[1], frozen_file=frozen,
                      target="numpy")
    assert set(rows["model"]) == {runner.WIRING}


def test_an_edited_split_is_refused(network, tmp_path):
    path, frozen = frozen_experiment(tmp_path, EXPERIMENT)
    (tmp_path / "split.yaml").write_text(SPLIT.replace("0.05", "0.01"))
    with pytest.raises(RuntimeError, match="changed after freezing"):
        runner.run(path, tmp_path / "out", neurons=network[0], edges=network[1], frozen_file=frozen, target="numpy")


def test_held_out_conditions_run_only_in_the_test_experiment(network, tmp_path):
    text = EXPERIMENT.replace('{name: "lesion:mal"}', '{name: "lesion:gr32a_grn"}')
    path, frozen = frozen_experiment(tmp_path, text)
    with pytest.raises(RuntimeError, match="held-out test set"):
        runner.run(path, tmp_path / "out", neurons=network[0], edges=network[1], frozen_file=frozen, target="numpy")


@pytest.mark.parametrize("name", ["h0.yaml", "h0_mod.yaml"])
def test_each_named_test_experiment_runs_once(network, tmp_path, name):
    text = EXPERIMENT.replace('{name: "lesion:mal"}', '{name: "lesion:gr32a_grn"}').replace("n: 2", "n: 1")
    path, frozen = frozen_experiment(tmp_path, text, name=name)
    out = tmp_path / "out"
    kwargs = dict(neurons=network[0], edges=network[1], frozen_file=frozen, target="numpy")
    runner.run(path, out, **kwargs)
    assert json.loads((out / "manifest.json").read_text())["test_experiment"] is True
    assert name in yaml.safe_load(runner.held_out_runs_file(frozen).read_text())
    for again in (out, tmp_path / "elsewhere"):           # not into the same folder, nor into a new one
        start_scope()
        with pytest.raises(FileExistsError, match="runs once"):
            runner.run(path, again, overwrite=True, **kwargs)


def test_modifications_apply_before_each_condition_and_label_the_model(network, tmp_path):
    text = EXPERIMENT.replace("n: 2", "n: 1").replace('{name: "lesion:mal"}', '{name: "lesion:p1"}').replace(
        "readout: song_onset", 'readout: song_onset\nmodifications: [{name: "lesion:mal"}]')
    path, frozen = frozen_experiment(tmp_path, text)
    out = tmp_path / "out"
    rows = runner.run(path, out, neurons=network[0], edges=network[1], frozen_file=frozen, target="numpy")
    assert set(rows["model"]) == {"lesion:mal"}
    manifest = json.loads((out / "manifest.json").read_text())
    assert manifest["model"] == "lesion:mal"
    assert [m["name"] for m in manifest["modifications"]] == ["lesion:mal"]
    assert all(c["modification_logs"][0]["silenced"] == "mal" for c in manifest["conditions"])


def test_lesions_from_modification_and_condition_accumulate(network):
    from flytrap.conditions import CONDITIONS
    mods = [("lesion:mal", CONDITIONS.get("lesion:mal"), None)]
    _, _, silenced, _, logs, _ = runner._apply(mods, CONDITIONS.get("lesion:p1"), None, network[0], network[1])
    assert sorted(silenced.tolist()) == [4, 5] and logs[0]["silenced"] == "mal"


def test_modified_tables_are_the_ones_the_condition_receives(network):
    from flytrap.conditions import CONDITIONS
    mods = [("edge_gain:mal->p1", CONDITIONS.get("edge_gain:mal->p1"), 0.5)]
    neurons, edges, *_ = runner._apply(mods, CONDITIONS.get("baseline"), None, network[0], network[1])
    assert edges.loc[(edges.pre_idx == 4) & (edges.post_idx == 5), "weight"].tolist() == [15.0]
    assert network[1].loc[(network[1].pre_idx == 4) & (network[1].post_idx == 5), "weight"].tolist() == [30]


def test_a_named_test_experiment_of_controls_only_still_runs_once(tmp_path):
    text = EXPERIMENT.replace('{name: "lesion:mal"}', '{name: shuffled_wiring, value: 1}')
    path, frozen = frozen_experiment(tmp_path, text, name="h0.yaml")
    assert runner.guard(runner.load(path), path, frozen) is True
    other, _ = frozen_experiment(tmp_path, text, name="other.yaml")
    assert runner.guard(runner.load(other), other, frozen) is False


def test_a_gpu_manifest_names_the_backend_not_a_brian2_target(network, tmp_path):
    from flytrap.engine.backends import get_backend
    path, frozen = frozen_experiment(tmp_path, EXPERIMENT.replace("engine: brian2", "engine: gpu"))
    out = tmp_path / "out"
    runner.run(path, out, neurons=network[0], edges=network[1], frozen_file=frozen, backend=get_backend("cpu"))
    engine = json.loads((out / "manifest.json").read_text())["engine"]
    assert engine == {"name": "gpu", "target": None, "backend": "TorchBackend", "ran_on": ["batched/torch:cpu:float64"],
                      "batch": 1}


@pytest.mark.parametrize("background", ["none", "ambient"])
def test_batched_taps_give_the_same_rows_and_measured_rates_as_single_taps(network, tmp_path, background):
    """Seven seeds in batches of three (the last chunk is short): every row and every measured rate equals the
    one-tap-at-a-time run, with and without a pre-tap period."""
    from flytrap.engine.backends import get_backend
    neurons, edges = _with_an_orn(network) if background == "ambient" else network
    edges = edges.assign(weight=edges["weight"] * 40)          # strong enough for the song neuron to fire
    text = (EXPERIMENT.replace("engine: brian2", "engine: gpu").replace("n: 2}", "n: 7}")
            .replace("profiles: [male, virgin_female]", "profiles: [male]")
            .replace("sweep_points: [0, 1]", "sweep_points: [1]")
            .replace("readout: song_onset", "readout: song_initiation") + f"background: {background}\n")
    path, frozen = frozen_experiment(tmp_path, text)
    tables, manifests = [], []
    for batch in (1, 3):
        out = tmp_path / f"out{batch}"
        tables.append(runner.run(path, out, neurons=neurons, edges=edges, frozen_file=frozen,
                                 backend=get_backend("cpu"), batch=batch))
        manifests.append(json.loads((out / "manifest.json").read_text()))
    assert len(tables[0]) == 2 * 7 and tables[0]["song_dn_spikes"].sum() > 0
    assert tables[0]["song_dn_spikes"].nunique() > 1               # taps differ, so a row mix-up would show
    pd.testing.assert_frame_equal(tables[0], tables[1])
    assert manifests[0]["measured_rates"] == manifests[1]["measured_rates"]
    assert [m["engine"]["batch"] for m in manifests] == [1, 3]


def test_brian2_refuses_a_batch(network, tmp_path):
    path, frozen = frozen_experiment(tmp_path, EXPERIMENT)
    with pytest.raises(ValueError, match="batch"):
        runner.run(path, tmp_path / "out", neurons=network[0], edges=network[1], frozen_file=frozen, target="numpy",
                   batch=2)


def _with_an_orn(network):
    neurons, edges = network
    return neurons.assign(type=["A", "B", "C", "ORN_DA1", "E", "F", "G", "H"]), edges


def test_an_ambient_background_runs_under_every_profile_after_a_pre_tap_period(network, tmp_path):
    """STIM-AMBIENT-01, DEC-020: the experiment's background drives the resting ORNs on every profile; a cue adds to
    its neurons' resting rate; the manifest logs the background, the pre-tap period and measured against requested
    rates per drive (ISS-016)."""
    neurons, edges = _with_an_orn(network)
    text = EXPERIMENT.replace("readout: song_onset", "readout: song_initiation\nbackground: ambient")
    path, frozen = frozen_experiment(tmp_path, text)
    out = tmp_path / "out"
    rows = runner.run(path, out, neurons=neurons, edges=edges, frozen_file=frozen, target="numpy")
    assert rows["model"].unique().tolist() == ["ambient"]
    assert {"already_singing", "pre_song_dn_spikes"} <= set(rows.columns)
    manifest = json.loads((out / "manifest.json").read_text())
    rest = params.get("ambient.da1_rate_hz")
    assert manifest["background"]["name"] == "ambient"
    assert manifest["background"]["drives"] == [{"key": "ambient:ORN_DA1", "n": 1, "rate_hz": rest,
                                                 "source": "ambient.da1_rate_hz"}]
    assert manifest["pre_tap_ms"] == params.get("courtship.pre_tap_ms")
    measured = {(r["condition"], r["profile"], r["sweep_point"], r["key"]): r for r in manifest["measured_rates"]}
    or67d = measured[("baseline", "male", 1, "or67d_orn")]
    assert or67d["n"] == 1 and or67d["requested_hz"] == rest + params.get("courtship.cva_rate_sweep_hz")[1]
    assert or67d["measured_hz"] >= 0
    assert measured[("baseline", "virgin_female", 1, "ambient:ORN_DA1")]["requested_hz"] == rest


def test_manifest_lists_declared_background_drives(network, tmp_path):
    """C17, DEC-048 (rule 1): the TuTuA resting drive is logged with its citation, as a background and as a declared
    drive."""
    neurons, edges = network
    neurons = neurons.assign(type=["A", "B", "C", "ORN_DA1", "TuTuA_1", "TuTuA_2", "G", "H"])
    text = EXPERIMENT.replace("readout: song_onset", "readout: song_initiation" + chr(10) + "background: ambient_tutua")
    path, frozen = frozen_experiment(tmp_path, text)
    out = tmp_path / "out"
    runner.run(path, out, neurons=neurons, edges=edges, frozen_file=frozen, target="numpy")
    manifest = json.loads((out / "manifest.json").read_text())
    drives = {d["key"]: d for d in manifest["background"]["drives"]}
    assert drives["tonic:TuTuA_2"]["rate_hz"] == params.get("tonic.tutua_rest_hz")["TuTuA_2"]
    assert "Schretter" in drives["tonic:TuTuA_2"]["source"]
    assert any(d["key"] == "tonic:TuTuA_2" and "Schretter" in d["citation"] for d in manifest["declared_drives"])


def test_an_unknown_background_fails_before_any_build(network, tmp_path):
    path, frozen = frozen_experiment(tmp_path, EXPERIMENT + "background: loud\n")
    with pytest.raises(KeyError, match="background"):
        runner.run(path, tmp_path / "out", neurons=network[0], edges=network[1], frozen_file=frozen, target="numpy")


def test_rows_without_a_background_keep_the_wiring_label(network, tmp_path):
    path, frozen = frozen_experiment(tmp_path, EXPERIMENT + "background: none\n")
    rows = runner.run(path, tmp_path / "out", neurons=network[0], edges=network[1], frozen_file=frozen, target="numpy")
    assert rows["model"].unique().tolist() == ["wiring"]


def _gap_mod(rows):
    from types import SimpleNamespace
    from flytrap.conditions import Applied
    gap = pd.DataFrame({"pre_idx": [0, 1], "post_idx": [1, 0], "k": [0.1, 0.1]}).iloc[:rows]
    return SimpleNamespace(apply=lambda n, e, v: Applied(n, e, np.array([], dtype=np.int64), {}, gap=gap))


def test_a_gap_table_from_a_modification_reaches_the_brain(network, tmp_path, monkeypatch):
    """The electrical synapses of the gap_junctions condition (M1) are passed to the engine, not dropped."""
    import flytrap.engine.brain as engine_brain
    from flytrap.conditions import CONDITIONS
    _, _, _, _, _, gap = runner._apply([("gj", _gap_mod(2), None)], CONDITIONS.get("baseline"), None, *network)
    assert len(gap) == 2
    seen = {}

    def spy(*args, **kwargs):
        seen.update(kwargs)
        raise RuntimeError("stop")
    monkeypatch.setattr(engine_brain, "make_brain", spy)
    real = runner._apply
    monkeypatch.setattr(runner, "_apply", lambda mods, *a: real([("gj", _gap_mod(2), None)], *a))
    path, frozen = frozen_experiment(tmp_path, EXPERIMENT)
    with pytest.raises(RuntimeError, match="stop"):
        runner.run(path, tmp_path / "out", neurons=network[0], edges=network[1], frozen_file=frozen, target="numpy")
    assert len(seen["gap"]) == 2


def test_two_gap_tables_are_refused(network):
    from flytrap.conditions import CONDITIONS
    with pytest.raises(ValueError, match="gap"):
        runner._apply([("a", _gap_mod(2), None), ("b", _gap_mod(1), None)], CONDITIONS.get("baseline"), None,
                      *network)


# A post-test-set retest (ISS-029, DEC-040): a frozen file that declares which already-run test experiment it
# repeats, and the decision that allows it, may use that file's held-out conditions; it then runs once too.
HELD = EXPERIMENT.replace('{name: "lesion:mal"}', '{name: "lesion:gr32a_grn"}').replace("n: 2", "n: 1")
RETEST = HELD + "retest_of: h0.yaml\ndecision: DEC-040\n"


def _ran(frozen, name="h0.yaml"):
    runs = runner.held_out_runs_file(frozen)
    table = yaml.safe_load(runs.read_text()) if runs.exists() else {}
    table[name] = {"digest": "x", "out_dir": "x", "git": "x"}
    runs.write_text(yaml.safe_dump(table))


def test_a_retest_of_a_run_test_experiment_counts_as_a_test(tmp_path):
    frozen_experiment(tmp_path, HELD, name="h0.yaml")
    path, frozen = frozen_experiment(tmp_path, RETEST, name="retest.yaml")
    _ran(frozen)
    assert runner.guard(runner.load(path), path, frozen) is True


@pytest.mark.parametrize("change, match", [
    (lambda t: t, "has not run"),                                                   # h0.yaml not run yet
    (lambda t: t.replace("retest_of: h0.yaml", "retest_of: other.yaml"), "not a test experiment"),
])
def test_a_retest_is_refused_unless_its_target_is_a_test_that_ran(tmp_path, change, match):
    frozen_experiment(tmp_path, HELD, name="h0.yaml")
    path, frozen = frozen_experiment(tmp_path, change(RETEST), name="retest.yaml")
    with pytest.raises(RuntimeError, match=match):
        runner.guard(runner.load(path), path, frozen)


def test_a_retest_may_use_only_its_targets_held_out_conditions(tmp_path):
    controls = EXPERIMENT.replace('{name: "lesion:mal"}', '{name: shuffled_wiring, value: 1}')
    frozen_experiment(tmp_path, controls, name="h0.yaml")             # the target never used lesion:gr32a_grn
    path, frozen = frozen_experiment(tmp_path, RETEST, name="retest.yaml")
    _ran(frozen)
    with pytest.raises(RuntimeError, match="not in h0.yaml"):
        runner.guard(runner.load(path), path, frozen)


@pytest.mark.parametrize("text, match", [
    (HELD + "retest_of: h0.yaml\n", "decision"),
    (HELD + "retest_of: h0.yaml\ndecision: because\n", "decision"),
    (HELD + "decision: DEC-040\n", "retest_of"),
])
def test_retest_fields_come_together_and_name_a_decision(text, match):
    with pytest.raises(ValueError, match=match):
        runner._parse(text.encode(), "r.yaml")


def test_a_retest_runs_once_and_its_manifest_names_target_and_decision(network, tmp_path):
    frozen_experiment(tmp_path, HELD, name="h0.yaml")
    path, frozen = frozen_experiment(tmp_path, RETEST, name="retest.yaml")
    _ran(frozen)
    out = tmp_path / "out"
    kwargs = dict(neurons=network[0], edges=network[1], frozen_file=frozen, target="numpy")
    runner.run(path, out, **kwargs)
    manifest = json.loads((out / "manifest.json").read_text())
    assert manifest["test_experiment"] is True
    assert (manifest["retest_of"], manifest["decision"]) == ("h0.yaml", "DEC-040")
    assert "retest.yaml" in yaml.safe_load(runner.held_out_runs_file(frozen).read_text())
    start_scope()
    with pytest.raises(FileExistsError, match="runs once"):
        runner.run(path, tmp_path / "elsewhere", overwrite=True, **kwargs)


def test_scenes_run_as_a_loop_beside_the_sweep_points_and_are_recorded(network, tmp_path, monkeypatch):
    """DEC-046: a scenes list adds scene and scene_gain_hz columns, drives the scene's cells through the declared
    route, and records each scene and its mean requested rate; the model label is unchanged."""
    from flytrap.engine.backends import get_backend
    from flytrap.stimuli import vision
    n_frames = round(params.get("courtship.tap_window_ms") / params.get("vision.frame_ms"))
    act = np.linspace(0, 1, n_frames)[:, None]

    def fake_load(name, gain_hz=None, cols=None):
        a = np.zeros_like(act) if name == "empty" else act
        return vision.Scene(name, float(gain_hz or 0), np.array([4]), a, params.get("vision.frame_ms"), "d-" + name)

    monkeypatch.setattr(vision, "load", fake_load)
    text = (EXPERIMENT.replace("engine: brian2", "engine: gpu").replace("profiles: [male, virgin_female]",
                                                                         "profiles: [male]")
            .replace("conditions: [{name: baseline}, {name: \"lesion:mal\"}]", "conditions: [{name: baseline}]")
            .replace("sweep_points: [0, 1]", "sweep_points: [1]")
            + "scenes: [{name: empty}, {name: dot_right, gain_hz: 200}]\n")
    path, frozen = frozen_experiment(tmp_path, text)
    out = tmp_path / "out"
    rows = runner.run(path, out, neurons=network[0], edges=network[1], frozen_file=frozen,
                      backend=get_backend("cpu"))
    assert rows["scene"].tolist() == ["empty"] * 2 + ["dot_right@200"] * 2
    assert rows["scene_gain_hz"].tolist() == [0.0, 0.0, 200.0, 200.0]
    assert set(rows["model"]) == {"wiring"}
    manifest = json.loads((out / "manifest.json").read_text())
    assert [s["label"] for s in manifest["scenes"]] == ["empty", "dot_right@200"]
    assert manifest["scenes"][1]["mean_rate_hz"] == pytest.approx(100.0)
    vis = [m for m in manifest["measured_rates"] if m["key"] == "vision"]
    assert [m["requested_hz"] for m in vis] == [0.0, pytest.approx(100.0)]
    assert vis[1]["measured_hz"] > vis[0]["measured_hz"]
    assert {d["citation"] for d in manifest["declared_drives"]} == {vision.CITATION}


def test_a_bad_scenes_key_is_refused_when_the_file_is_frozen(tmp_path):
    with pytest.raises(ValueError, match="scenes"):
        frozen_experiment(tmp_path, EXPERIMENT + "scenes: [{gain_hz: 3}]\n")
