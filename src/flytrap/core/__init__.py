"""The hub: project paths, the parameter ledger and the literature registry. Imports nothing else in flytrap."""
from flytrap.core import literature, params
from flytrap.core._yaml import load as load_yaml   # strict: duplicate keys are errors


def reload() -> None:
    """Re-read the ledger files on next use (the readers cache them for the life of the process)."""
    params.clear_cache()
    literature.catalogue.cache_clear()
