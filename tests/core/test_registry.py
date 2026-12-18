"""core.registry: plug-ins register by name, each with a citation; unknown names fail loudly."""
from dataclasses import dataclass

import pytest

from flytrap.core.registry import Registry


@dataclass(frozen=True)
class Item:
    name: str
    citation: str = ""


def test_registry_requires_citation():
    reg = Registry("condition")
    with pytest.raises(ValueError, match="citation"):
        reg.register("bare", Item("bare"))
    with pytest.raises(ValueError, match="citation"):
        reg.register("none", object())


def test_registry_refuses_a_taken_name():
    reg = Registry("condition")
    reg.register("a", Item("a", "C4"))
    with pytest.raises(ValueError, match="already"):
        reg.register("a", Item("a", "C5"))


def test_registry_unknown_name_lists_known():
    reg = Registry("readout")
    reg.register("song_onset", Item("song_onset", "C3"))
    reg.register("other", Item("other", "C3"))
    with pytest.raises(KeyError) as err:
        reg.get("nope")
    assert "song_onset" in str(err.value) and "other" in str(err.value) and "readout" in str(err.value)


def test_registry_get_and_names():
    reg = Registry("profile")
    item = reg.register("male", Item("male", "C2"))
    assert reg.get("male") is item
    assert reg.names() == ["male"]
