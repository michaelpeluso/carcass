"""The entry-nerve selector: foreleg sensory neurons are picked by the nerve they enter through."""
import pandas as pd

from flytrap.connectome import populations


def table():
    return pd.DataFrame({
        "idx": [0, 1, 2],
        "type": ["LgLG1b", "LgLG1b", "LgLG1a"],
        "class": [None] * 3, "superclass": ["vnc_sensory"] * 3, "flywireType": [None] * 3,
        "entryNerve": ["ProLN", "MesoLN", "ProLN"],
    })


def test_entry_nerve_prefix_keeps_only_matching_neurons():
    mask = populations.select(table(), {"type": ["LgLG1b"], "entry_nerve_prefix": "Pro"})
    assert mask.tolist() == [True, False, False]


def test_entry_nerve_prefix_alone_does_not_count_as_a_selector():
    import pytest
    with pytest.raises(ValueError, match="names no neurons"):
        populations.select(table(), {"entry_nerve_prefix": "Pro"})


def test_missing_entry_nerve_never_matches():
    t = table()
    t.loc[0, "entryNerve"] = None
    mask = populations.select(t, {"type": ["LgLG1b"], "entry_nerve_prefix": "Pro"})
    assert mask.tolist() == [False, False, False]


def test_antennal_nerve_prefix_does_not_take_other_nerves():
    # DEC-045's antenna population selects entry_nerve_prefix AN; ProAN (a leg nerve) and ADMN must not match
    t = pd.DataFrame({"idx": [0, 1, 2], "type": ["x"] * 3, "class": [None] * 3, "superclass": ["cb_sensory"] * 3,
                      "flywireType": [None] * 3, "entryNerve": ["AN", "ProAN", "ADMN"]})
    mask = populations.select(t, {"superclass": "cb_sensory", "entry_nerve_prefix": "AN"})
    assert mask.tolist() == [True, False, False]
