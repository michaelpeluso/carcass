"""The calibration/test split (DEC-001 rule 3, ISS-006): which known phenotypes calibrate the model, which are held out.

experiments/split.yaml names three groups of phenotype items: ``calibration`` (may justify a declared modification),
``test`` (the held-out H0 set, run once in each experiment the split names: the wiring alone, and one per
modification calibration may adopt) and ``reserved`` (scored later, for H2 and H4, never used to calibrate). It also
fixes the scoring settings and the rules decided before any modification (DEC-012). The file is frozen in
experiments/FROZEN.yaml like an experiment; core.runner refuses any brain change until it is, and refuses test-set
conditions outside the named test experiments.

An item compares two cells of a results table, ``a`` and ``b`` (each a condition label and a profile, optionally a
sweep point, and optionally a model when modifications were adopted), in a stated direction, on a stated measure.
"""
from pathlib import Path

from flytrap.core import _yaml

KEYS = {"name", "settings", "rules", "calibration", "test", "reserved"}
SETTINGS = {"alpha", "bootstrap_resamples", "bootstrap_seed", "taps_per_cell", "saturation_yes_rate", "ceiling_item"}
ITEM_KEYS = {"id", "phenotype", "source", "a", "b", "direction", "measure", "sweep_points"}
CELL_KEYS = {"condition", "profile", "sweep_point", "model"}
DIRECTIONS = ("greater", "less")
MEASURES = ("yes_rate", "song_dn_spikes", "p1_spikes")   # yes_rate: the "yes" column; a bare yes is a YAML boolean
# Conditions that change nothing in the brain: allowed before the split is frozen.
CONTROLS = ("baseline", "shuffled_wiring", "weight_scale")


def _check_item(item: dict, where: str) -> None:
    missing, unknown = ITEM_KEYS - set(item), set(item) - ITEM_KEYS
    if missing or unknown:
        raise ValueError(f"{where}: missing {sorted(missing)}, unknown {sorted(unknown)}")
    if item["direction"] not in DIRECTIONS:
        raise ValueError(f"{where}: direction {item['direction']!r}; use one of {DIRECTIONS}")
    if item["measure"] not in MEASURES:
        raise ValueError(f"{where}: measure {item['measure']!r}; use one of {MEASURES}")
    for side in ("a", "b"):
        cell = item[side]
        if not {"condition", "profile"} <= set(cell) or set(cell) - CELL_KEYS:
            raise ValueError(f"{where}.{side}: needs condition and profile, may add {sorted(CELL_KEYS)}")
    if not item["sweep_points"]:
        raise ValueError(f"{where}: sweep_points must name at least one point")


def loads(text: str, name: str = "split.yaml") -> dict:
    split = _yaml.loads(text, name)
    missing, unknown = KEYS - set(split), set(split) - KEYS
    if missing or unknown:
        raise ValueError(f"{name}: missing {sorted(missing)}, unknown {sorted(unknown)}")
    if set(split["settings"]) != SETTINGS:
        raise ValueError(f"{name}: settings must be exactly {sorted(SETTINGS)}")
    experiments = split["test"].get("experiments")
    if not isinstance(experiments, list) or not experiments or not all(experiments) or "items" not in split["test"]:
        raise ValueError(f"{name}: test needs a list of experiment files and items")
    ids = []
    for group, items in (("calibration", split["calibration"]), ("test", split["test"]["items"]),
                         ("reserved", split["reserved"])):
        for item in items:
            _check_item(item, f"{name}:{group}:{item.get('id', '?')}")
            ids.append(item["id"])
    if len(set(ids)) != len(ids):
        raise ValueError(f"{name}: item ids must be unique")
    if split["settings"]["ceiling_item"] not in [i["id"] for i in split["calibration"]]:
        raise ValueError(f"{name}: settings.ceiling_item must name a calibration item (DEC-012's ceiling rule)")
    return split


def load(path) -> dict:
    return loads(Path(path).read_text(encoding="utf-8"), Path(path).name)


def items(split: dict) -> list[tuple[str, dict]]:
    """Every item with its group, in file order."""
    return ([("calibration", i) for i in split["calibration"]] + [("test", i) for i in split["test"]["items"]]
            + [("reserved", i) for i in split["reserved"]])


def held_out_conditions(split: dict) -> set[str]:
    """Condition labels that only the held-out test set may use (those not already used to calibrate)."""
    used = {cell["condition"] for item in split["test"]["items"] for cell in (item["a"], item["b"])}
    calibrating = {cell["condition"] for item in split["calibration"] for cell in (item["a"], item["b"])}
    return used - calibrating
