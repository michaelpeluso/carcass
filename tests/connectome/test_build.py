"""build: the tables record the ledger values they were built from, and a changed ledger is caught."""
import pytest

from flytrap.connectome import build


def test_inputs_cover_the_sign_and_inclusion_ledger():
    names = build.ledger_inputs()
    assert "signs.rule" in names and "inclusion.neuron_rule" in names
    assert all(n.startswith(("signs.", "inclusion.")) for n in names)


def test_matching_inputs_pass():
    build.check_inputs({"inputs": {"ledger": build.ledger_inputs()}})


def test_changed_ledger_is_refused():
    recorded = build.ledger_inputs()
    recorded["signs.rule"] = "vote"
    with pytest.raises(build.StaleBuild, match="signs.rule"):
        build.check_inputs({"inputs": {"ledger": recorded}})


def test_report_without_inputs_is_refused():
    with pytest.raises(build.StaleBuild, match="rebuild"):
        build.check_inputs({"n_neurons": 1})


def test_changed_raw_files_are_refused():
    """A re-pinned raw file (new provenance md5) makes tables built from the old file stale."""
    ledger = build.ledger_inputs()
    report = {"inputs": {"ledger": ledger, "raw_md5": {"weights": "old"}}}
    with pytest.raises(build.StaleBuild, match="weights"):
        build.check_inputs(report, raw_md5={"weights": "new"})
    build.check_inputs(report, raw_md5={"weights": "old"})


def test_inclusion_rule_in_the_ledger_is_the_one_implemented(monkeypatch):
    """inclusion.neuron_rule must name the rule included_neurons applies; a different ledger value is refused."""
    from flytrap.core import params
    original = params.get
    monkeypatch.setattr(params, "get", lambda name: "status == Traced" if name == "inclusion.neuron_rule"
                        else original(name))
    with pytest.raises(ValueError, match="inclusion.neuron_rule"):
        build.check_inclusion_rule()
