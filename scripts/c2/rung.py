"""A ladder rung's tables for the diagnostic scripts (background_check, loop_check): the wiring alone, or the frozen
rung's modifications applied in order, as core.runner applies them before every condition.

``m2`` reads the modifications of experiments/ladder/calibration_m2.yaml (C11 gap junctions, then C5), so the
diagnostics run on exactly the tables the ladder ran on. A label of the ledger's C11 eLN set and chemical-removal
rule goes into the output names (eln47: C11 as frozen; eln47_chem163: DEC-033), so runs before and after a change
sit side by side.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from flytrap.conditions import CONDITIONS  # noqa: E402
from flytrap.core import params, runner  # noqa: E402
from flytrap.core.config import ROOT  # noqa: E402

RUNG_FILES = {"m2": ROOT / "experiments" / "ladder" / "calibration_m2.yaml"}
ELN_LABEL = {"alln_ground_truth_acetylcholine": "eln47"}
REMOVAL_LABEL = {("eln_to_uniglomerular_pn",): "", ("cholinergic_alln_to_uniglomerular_pn",): "_chem163"}


def tables(model: str, neurons, edges):
    """(neurons, edges, gap table or None, modification logs) for ``model``; models without a rung file are the
    wiring alone."""
    if model not in RUNG_FILES:
        return neurons, edges, None, []
    gap, logs = None, []
    for entry in runner.load(RUNG_FILES[model])["modifications"]:
        condition = CONDITIONS.get(entry["name"])
        applied = condition.apply(neurons, edges, condition.resolve(entry.get("value")))
        neurons, edges = applied.neurons, applied.edges
        logs.append(applied.log)
        if applied.gap is not None:
            if gap is not None:
                raise ValueError("more than one modification adds a gap table")
            gap = applied.gap
    return neurons, edges, gap, logs


def suffix(model: str, default: str) -> str:
    """'' for the script's original model, else _<model>_<eLN set label>."""
    if model == default:
        return ""
    removal = REMOVAL_LABEL[tuple(params.get("gap_junctions.chemical_removed"))]
    return f"_{model}_{ELN_LABEL[params.get('gap_junctions.eln_set')]}{removal}"
