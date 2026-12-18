"""Parameter registry.

Every model constant lives in ``ledger/params.yaml`` with a citation or a scaffold ID. Code reads
constants only through :func:`get`, which fails on unknown names and on ``value: null`` (a
parameter that has not been chosen yet). Nothing here supplies a default. Values are returned as
copies, so a caller can't change the ledger for the rest of the process.
"""
import copy
from functools import cache

from flytrap.core import _yaml
from flytrap.core.config import LEDGER

PARAMS_FILE = LEDGER / "params.yaml"
SCAFFOLDS_FILE = LEDGER / "scaffolds.yaml"


class UnsetParameter(LookupError):
    """Raised when code asks for a parameter whose value has not been chosen."""


@cache
def _tree() -> dict:
    return _yaml.load(PARAMS_FILE)


def entries(tree: dict | None = None, prefix: str = ""):
    """Yield (dotted_name, entry) for every parameter entry (a mapping with a ``value`` key).
    Entries are copies."""
    tree = _tree() if tree is None else tree
    for key, node in tree.items():
        name = f"{prefix}{key}"
        if isinstance(node, dict) and "value" in node:
            yield name, copy.deepcopy(node)
        elif isinstance(node, dict):
            yield from entries(node, name + ".")


def _node(name: str) -> dict:
    node = _tree()
    for part in name.split("."):
        if not isinstance(node, dict) or part not in node:
            raise KeyError(f"no parameter {name!r} in {PARAMS_FILE.name}")
        node = node[part]
    if not (isinstance(node, dict) and "value" in node):
        raise KeyError(f"{name!r} is a group, not a parameter")
    return node


def entry(name: str) -> dict:
    """The full ledger record of a parameter (value, unit, source, scaffold, sweep, note), as a copy."""
    return copy.deepcopy(_node(name))


def get(name: str):
    """Value of a parameter by dotted name, e.g. ``get("lif.v_threshold")``."""
    value = _node(name)["value"]
    if value is None:
        raise UnsetParameter(f"{name} has no value yet; choose one via /ledger-review")
    return copy.deepcopy(value)


def sweep(name: str) -> list:
    """The declared sweep range ``[lo, hi]`` of a parameter. Readable even while its value is unset."""
    node = _node(name)
    if "sweep" not in node:
        raise LookupError(f"{name} declares no sweep in {PARAMS_FILE.name}")
    return copy.deepcopy(node["sweep"])


@cache
def _scaffolds() -> dict:
    return {str(k): v for k, v in _yaml.load(SCAFFOLDS_FILE)["scaffolds"].items()}


def scaffolds() -> dict:
    """Every declared scaffold, keyed by its ID as a string, as a copy."""
    return copy.deepcopy(_scaffolds())


def scaffold_ids() -> frozenset[str]:
    return frozenset(_scaffolds())


def clear_cache() -> None:
    _tree.cache_clear()
    _scaffolds.cache_clear()
