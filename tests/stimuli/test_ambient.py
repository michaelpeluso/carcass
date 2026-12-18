"""stimuli.ambient: the resting ORN background (STIM-AMBIENT-01, scaffold C8a, DEC-020)."""
import numpy as np
import pandas as pd
import pytest

from flytrap.core import params
from flytrap.stimuli import ambient

# Hallem-style table: DA1 and DM1 also have their own ledger rates, which come first; G9 has only Hallem's
HALLEM = pd.DataFrame([
    ("OrA", "DA1", "K1", "odour one", 99.0, 0.0),
    ("OrB", "DM1", "K1", "odour one", 50.0, 0.0),
    ("OrC", "G9", "K1", "odour one", 7.0, 0.0),
], columns=["receptor", "glomerulus", "odorant", "name", "spontaneous_hz", "evoked_delta_hz"])

NEURONS = pd.DataFrame({"idx": np.arange(6), "type": ["ORN_DA1", "ORN_DA1", "ORN_DM1", "ORN_G9", "ORN_X", "PN_DM1"],
                        "superclass": ["sensory"] * 5 + ["cb_intrinsic"]})


def test_rest_priority_takes_da1_first_then_wild_type_then_hallem():
    rates = ambient.resting_rates(hallem_table=HALLEM)
    assert rates["DA1"] == (params.get("ambient.da1_rate_hz"), "ambient.da1_rate_hz")
    assert rates["DM1"] == (params.get("ambient.wildtype_rest_hz")["DM1"], "ambient.wildtype_rest_hz")
    assert rates["G9"] == (7.0, "hallem2006")


def test_the_da1_high_background_uses_the_top_of_its_sweep():
    drives = {d.key: d for d in ambient.background("ambient_da1_high", NEURONS, hallem_table=HALLEM)}
    assert drives["ambient:ORN_DA1"].rate_hz == params.sweep("ambient.da1_rate_hz")[1]


def test_background_drives_each_covered_orn_type_and_leaves_the_rest_undriven():
    drives = ambient.background("ambient", NEURONS, hallem_table=HALLEM)
    got = {d.key: (list(d.idx), d.rate_hz, d.source) for d in drives}
    assert got == {"ambient:ORN_DA1": ([0, 1], params.get("ambient.da1_rate_hz"), "ambient.da1_rate_hz"),
                   "ambient:ORN_DM1": ([2], params.get("ambient.wildtype_rest_hz")["DM1"], "ambient.wildtype_rest_hz"),
                   "ambient:ORN_G9": ([3], 7.0, "hallem2006")}
    assert ambient.uncovered(NEURONS, hallem_table=HALLEM) == ["X"]


def test_no_background_drives_nothing_and_an_unknown_one_is_refused():
    assert ambient.background("none", NEURONS, hallem_table=HALLEM) == []
    with pytest.raises(KeyError, match="background"):
        ambient.background("loud", NEURONS, hallem_table=HALLEM)



TUTUA = pd.concat([NEURONS, pd.DataFrame({"idx": [6, 7, 8, 9], "type": ["TuTuA_1", "TuTuA_1", "TuTuA_2", "TuTuA_2"],
                                          "superclass": ["cb_intrinsic"] * 4})], ignore_index=True)


def test_ambient_tutua_adds_one_declared_drive_per_tutua_type():
    """C17, DEC-048: the ORN ambient plus the TuTuA cells at their measured resting rates, through the declared route."""
    drives = ambient.background("ambient_tutua", TUTUA, hallem_table=HALLEM)
    tonic = {d.key: d for d in drives if d.key.startswith("tonic:")}
    rates = params.get("tonic.tutua_rest_hz")
    assert {k: (list(d.idx), d.rate_hz) for k, d in tonic.items()} == {
        "tonic:TuTuA_1": ([6, 7], float(rates["TuTuA_1"])), "tonic:TuTuA_2": ([8, 9], float(rates["TuTuA_2"]))}
    assert all(d.declared and "C17" in d.source and "Schretter" in d.source for d in tonic.values())
    orn = [d for d in drives if not d.key.startswith("tonic:")]
    assert orn == ambient.background("ambient", TUTUA, hallem_table=HALLEM)
    assert not any(d.declared for d in orn)


def test_ambient_tutua_refuses_tables_without_tutua_cells():
    with pytest.raises(ValueError, match="no TuTuA_1 cells"):
        ambient.background("ambient_tutua", NEURONS, hallem_table=HALLEM)
