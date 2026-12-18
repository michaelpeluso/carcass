"""ISS-008: the tracked script reproduces DEC-007's synapse-count ratio from the pinned tables."""
import importlib.util

import pytest

from flytrap.core import literature
from flytrap.core.config import ROOT

pytestmark = pytest.mark.slow


def _script():
    spec = importlib.util.spec_from_file_location("synapse_ratio", ROOT / "scripts" / "c2" / "synapse_ratio.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.skipif(not all(literature.available(k) for k in
                            ("shiu2024_connectivity_783", "shiu2024_connectivity_630", "flywire_annotations")),
                    reason="the FlyWire tables in data/flywire/ are local downloads")
def test_the_ratio_is_dec_007s_and_holds_for_the_calibration_table():
    result = _script().compute()
    assert round(result["factor"], 3) == 0.579
    assert round(result["w_syn_malecns_mV"], 3) == 0.159
    assert result["shiu_tables"]["identical_weight_fraction"] > 0.99
