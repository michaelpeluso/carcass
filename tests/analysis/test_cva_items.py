"""analysis.cva_items: the cVA fit items F1-F5 (DEC-035), scored by rules declared before any fit run."""
from flytrap.analysis import cva_items

BAND = (0.1, 0.9)


def test_falls_pass():
    assert cva_items.score_falls(100, 200, 60, 200, 0.05, BAND) == "pass"


def test_falls_fail_when_it_rises():
    assert cva_items.score_falls(100, 200, 140, 200, 0.05, BAND) == "fail"


def test_falls_fail_when_not_significant():
    assert cva_items.score_falls(100, 200, 95, 200, 0.05, BAND) == "fail"


def test_falls_cant_tell_when_saturated():
    assert cva_items.score_falls(199, 200, 50, 200, 0.05, BAND) == "cant_tell"


def test_equivalent_pass_on_equal_rates():
    assert cva_items.score_equivalent(100, 200, 102, 200, 0.05, 0.10, BAND) == "pass"


def test_equivalent_fails_on_big_diff():
    assert cva_items.score_equivalent(100, 200, 160, 200, 0.05, 0.10, BAND) == "fail"


def test_equivalent_fails_without_power():
    """Equal rates on 20 taps can't show a difference within 0.10: TOST needs positive evidence."""
    assert cva_items.score_equivalent(10, 20, 10, 20, 0.05, 0.10, BAND) == "fail"


def test_equivalent_cant_tell_when_saturated():
    assert cva_items.score_equivalent(5, 200, 5, 200, 0.05, 0.10, BAND) == "cant_tell"


def test_p1_6h_pass():
    none, da1, virgin = [0.0] * 50, [1.0] * 50, [20.0] * 50
    assert cva_items.score_p1_6h(none, da1, virgin, [10.0] * 50, 0.05, 0.25) == "pass"


def test_p1_6h_fails_when_da1_alone_drives_p1():
    none, da1, virgin = [0.0] * 50, [10.0] * 50, [20.0] * 50
    assert cva_items.score_p1_6h(none, da1, virgin, [10.0] * 50, 0.05, 0.25) == "fail"


def test_p1_6h_fails_when_da1_does_not_lower_virgin_p1():
    none, da1, virgin = [0.0] * 50, [1.0] * 50, [20.0] * 50
    assert cva_items.score_p1_6h(none, da1, virgin, [25.0] * 50, 0.05, 0.25) == "fail"


def test_p1_6h_cant_tell_when_virgin_drives_no_p1():
    flat = [0.0] * 50
    assert cva_items.score_p1_6h(flat, flat, flat, flat, 0.05, 0.25) == "cant_tell"
