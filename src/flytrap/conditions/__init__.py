"""Experimental conditions: the baseline, or the baseline plus exactly one declared change (DEC-002).

A condition is a pure transform of the neuron and edge tables, applied before an engine is built, so the
validated engines never change. Every condition registers in CONDITIONS with its citation (a paper or a
scaffold ID); one whose value is a ledger entry reads it in ``resolve`` before anything is built.
"""
from dataclasses import dataclass, field
from typing import Callable

import numpy as np
import pandas as pd

from flytrap.core import params
from flytrap.core.registry import Registry

CONDITIONS = Registry("condition")


@dataclass(frozen=True)
class Applied:
    neurons: pd.DataFrame
    edges: pd.DataFrame
    silenced: np.ndarray
    log: dict = field(default_factory=dict)
    gap: pd.DataFrame | None = None     # electrical synapses for the engines (pre_idx, post_idx, k), or none


@dataclass(frozen=True)
class Condition:
    name: str
    citation: str
    transform: Callable[[pd.DataFrame, pd.DataFrame, object], Applied]
    ledger_value: str | None = None     # ledger entry used when no value is given

    def resolve(self, value=None):
        """The value this condition will use; reads the ledger (UnsetParameter if still null) when none is given."""
        if value is None and self.ledger_value is not None:
            return params.get(self.ledger_value)
        return value

    def apply(self, neurons: pd.DataFrame, edges: pd.DataFrame, value=None) -> Applied:
        applied = self.transform(neurons.copy(), edges.copy(), self.resolve(value))
        applied.log.update({"condition": self.name, "citation": self.citation})
        return applied


def register(condition: Condition) -> Condition:
    return CONDITIONS.register(condition.name, condition)


from flytrap.conditions import library  # noqa: E402,F401  (registers the conditions)
