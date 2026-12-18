"""core with its callers: every ledger name the code reads literally exists in the real ledger."""
import ast
from pathlib import Path

from flytrap.core import params

SRC = Path(params.__file__).resolve().parents[1]


def _literal_calls(func: str):
    for path in SRC.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == func
                    and isinstance(node.func.value, ast.Name) and node.func.value.id == "params"
                    and node.args and isinstance(node.args[0], ast.Constant)):
                yield f"{path.relative_to(SRC)}:{node.lineno}", node.args[0].value


def test_every_get_names_a_ledger_entry():
    known = {name for name, _ in params.entries()}
    missing = [(where, name) for where, name in _literal_calls("get") if name not in known]
    assert not missing, missing


def test_every_sweep_names_an_entry_with_a_sweep():
    swept = {name for name, e in params.entries() if "sweep" in e}
    missing = [(where, name) for where, name in _literal_calls("sweep") if name not in swept]
    assert not missing, missing
