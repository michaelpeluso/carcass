"""Rules 4 and 2: every parameter has provenance; every scaffold it cites exists."""
import ast
from pathlib import Path

import pytest

from flytrap.core import params

MODEL_PACKAGES = ["engine", "stimuli", "conditions", "readouts"]
NOT_MODEL = ("backends", "odours.py")   # device code (kernel sizes) and data download (timeouts)
SRC = Path(params.__file__).resolve().parents[1]


def _model_files(pkg):
    root = SRC / pkg
    if not root.exists():
        return []
    return [p for p in root.rglob("*.py") if not set(p.relative_to(root).parts) & set(NOT_MODEL)]


def _text(entry, field):
    return str(entry.get(field) or "").strip()


def test_every_parameter_has_provenance():
    for name, entry in params.entries():
        fields = ("source", "note") if name.startswith("exploratory.") else ("source", "scaffold")
        assert any(_text(entry, f) for f in fields), f"{name}: needs a non-empty {' or '.join(fields)}"


def test_sweeps_are_ranges_that_contain_the_value():
    for name, entry in params.entries():
        if "sweep" not in entry:
            continue
        lo_hi = entry["sweep"]
        assert isinstance(lo_hi, list) and len(lo_hi) == 2, f"{name}: sweep must be [lo, hi]"
        assert all(isinstance(x, (int, float)) for x in lo_hi) and lo_hi[0] < lo_hi[1], f"{name}: {lo_hi}"
        if isinstance(entry["value"], (int, float)):
            assert lo_hi[0] <= entry["value"] <= lo_hi[1], f"{name}: value outside its sweep"


def test_every_scaffold_declares_its_fields():
    scaffolds = params.scaffolds()
    for sid, s in scaffolds.items():
        for field in ("name", "covered", "missing", "replace"):
            assert _text(s, field), f"scaffold {sid}: missing {field}"


def test_cited_scaffolds_exist():
    for name, entry in params.entries():
        if "scaffold" in entry:
            assert str(entry["scaffold"]) in params.scaffold_ids(), f"{name} cites unknown scaffold"


def test_unset_parameter_fails_loudly(monkeypatch):
    monkeypatch.setattr(params, "_tree", lambda: {"x": {"value": None, "scaffold": "4"}})
    with pytest.raises(params.UnsetParameter):
        params.get("x")


def test_model_packages_never_read_exploratory_params():
    for pkg in MODEL_PACKAGES:
        for path in _model_files(pkg):
            assert "exploratory" not in path.read_text(encoding="utf-8"), path


def test_no_bare_numeric_constants_in_model_packages():
    allowed = {0, 1, 1000}   # zero, identity, ms -> s
    for pkg in MODEL_PACKAGES:
        for path in _model_files(pkg):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) \
                        and not isinstance(node.value, bool):
                    assert node.value in allowed, f"{path.name}:{node.lineno} literal {node.value}"


def test_every_source_names_a_catalogued_paper():
    from flytrap.core import literature
    for name, entry in params.entries():
        for key in str(entry.get("source", "")).replace(" ", "").split(","):
            if key:
                assert key in literature.papers(), f"{name}: source {key!r} is not a paper key in literature.yaml"
