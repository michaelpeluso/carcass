"""core + connectome: every named population resolves on the real table, and the cached file agrees."""
import numpy as np

from flytrap.connectome import populations


def test_every_population_resolves_and_the_cache_agrees(neurons):
    fresh = populations.resolve(neurons)         # raises on an empty, unknown or mislabelled population
    cached = populations.load()
    assert set(cached) == set(populations.spec())
    assert all(cached[name]["idx"] == fresh[name]["idx"] for name in fresh)


def test_side_filters_split_each_population(neurons):
    for name in populations.spec():
        everyone = populations.indices(name)
        left, right = populations.indices(name, "L"), populations.indices(name, "R")
        assert not set(left) & set(right), name
        assert set(left) | set(right) <= set(everyone), name
        assert np.isin(left, everyone).all() and np.isin(right, everyone).all()
