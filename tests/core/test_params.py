"""core.params: values can't be changed through the API, duplicates are refused, sweeps are readable."""
import pytest

from flytrap import core
from flytrap.core import params


@pytest.fixture
def ledger(monkeypatch, tmp_path):
    """Point params at a temporary ledger; returns a writer."""
    path = tmp_path / "params.yaml"
    monkeypatch.setattr(params, "PARAMS_FILE", path)
    core.reload()
    yield lambda text: (path.write_text(text, encoding="utf-8"), core.reload())
    monkeypatch.undo()
    core.reload()


def test_returned_values_are_copies():
    names = params.get("signs.inhibitory_nts")
    names.append("acetylcholine")
    params.entry("signs.inhibitory_nts")["value"].append("serotonin")
    assert params.get("signs.inhibitory_nts") == ["gaba", "glutamate", "histamine"]


def test_duplicate_key_is_refused(ledger):
    ledger("lif:\n  dt: {value: 0.1, source: x}\n  dt: {value: 1.0, source: x}\n")
    with pytest.raises(ValueError, match="duplicate key 'dt'"):
        params.get("lif.dt")


def test_sweep_is_readable_while_value_is_unset(ledger):
    ledger("dopamine:\n  gain: {value: null, scaffold: C4, sweep: [0, 1]}\n")
    with pytest.raises(params.UnsetParameter):
        params.get("dopamine.gain")
    assert params.sweep("dopamine.gain") == [0, 1]


def test_missing_sweep_is_an_error(ledger):
    ledger("lif:\n  dt: {value: 0.1, source: x}\n")
    with pytest.raises(LookupError, match="no sweep"):
        params.sweep("lif.dt")


def test_reload_picks_up_an_edited_ledger(ledger):
    ledger("lif:\n  dt: {value: 0.1, source: x}\n")
    assert params.get("lif.dt") == 0.1
    ledger("lif:\n  dt: {value: 0.2, source: x}\n")
    assert params.get("lif.dt") == 0.2


def test_scaffold_ids_are_strings():
    assert all(isinstance(s, str) for s in params.scaffold_ids())
