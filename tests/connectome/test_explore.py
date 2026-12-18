"""explore: population selectors translate to the same neuPrint filter (no network needed)."""
from flytrap.connectome.explore import _cypher_where


def test_type_list_and_regex_translate():
    where = _cypher_where({"type": ["MN9"], "type_regex": "^KC"})
    assert "n.type IN [\"MN9\"]" in where and "n.type =~ \"KC.*\"" in where
    assert where.startswith("(n.status = 'Traced' OR n.type IS NOT NULL)")


def test_unanchored_regex_becomes_a_search():
    assert "n.flywireType =~ \".*LB1.*\"" in _cypher_where({"flywireType_regex": "LB1"})


def test_entry_nerve_prefix_narrows_the_query():
    where = _cypher_where({"type": ["LgAG1"], "entry_nerve_prefix": "ProLN"})
    assert "n.entryNerve STARTS WITH \"ProLN\"" in where
