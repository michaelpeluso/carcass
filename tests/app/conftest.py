"""Shared fixtures for the app tests: a small hand-made dating grid (plan Tasks 3-4)."""
import numpy as np
import pytest

from flytrap.app import dating
from flytrap.app.dating_grid import KINDS, SITUATIONS, Grid
from flytrap.core import params

SEEDS = params.get("app.date_seeds")


def graded() -> Grid:
    """Chance rises with her step and falls with his motivation rung (mAL silenced sits high); taken and full male
    scent lower it. yes is 1 for the first round(chance * seeds) seeds of each cell, so every rate is exact."""
    g = Grid.empty(SEEDS)
    for k in range(len(KINDS)):
        rung = 0.5 if k == 5 else k
        for s in range(len(SITUATIONS)):
            for i in range(10):
                chance = max(0.0, 0.10 + 0.04 * i - 0.08 * rung - (0.0, 0.05, 0.25, 0.15)[s])
                yes = np.zeros(SEEDS, dtype=np.float32)
                yes[:round(chance * SEEDS)] = 1
                g.yes[k, s, i] = yes
                g.p1[k, s, i] = 30 + 3 * i - 2 * rung
                g.push[k, s, i] = 600 + 10 * i
                g.brake[k, s, i] = 350 + 30 * rung
                g.song[k, s, i] = yes * 40
    g.done[:] = True
    return g


@pytest.fixture(autouse=True)
def no_chat_model(monkeypatch):
    """No app test reaches the chat service: its key is unset unless a test sets it (tests/app/test_llm.py)."""
    monkeypatch.delenv("GROQ_API_KEY", raising=False)


@pytest.fixture
def grid(monkeypatch):
    g = graded()
    monkeypatch.setattr(dating, "_grid", lambda: g)
    return g
