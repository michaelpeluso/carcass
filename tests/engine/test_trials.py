"""engine.trials: the GPU protocol gives every trial of every rate its own random stream."""
import numpy as np
import pandas as pd

from flytrap.connectome import populations
from flytrap.engine import trials
from flytrap.engine.backends import get_backend


class RecordingBackend:
    """The CPU backend, recording the seed of every random stream it creates."""

    def __init__(self):
        self._backend = get_backend("cpu", "float64")
        self.seeds = []

    def rng(self, seed):
        self.seeds.append(int(seed))
        return self._backend.rng(seed)

    def __getattr__(self, name):
        return getattr(self._backend, name)


def test_gpu_protocol_rows_use_disjoint_seeds(monkeypatch):
    n = 6
    neurons = pd.DataFrame({"idx": np.arange(n), "bodyId": np.arange(n) + 100, "type": ["X"] * n,
                            "superclass": ["cb_sensory"] * n, "sign": [1] * n, "fast": [True] * n})
    edges = pd.DataFrame({"pre_idx": [0, 1], "post_idx": [3, 4], "weight": [50, 50]})
    monkeypatch.setattr(populations, "_resolved", lambda: {"src": {"role": "sensory", "idx": [0, 1]}})
    backend = RecordingBackend()
    protocol = trials.Protocol("p", population="src", rates_hz=[10.0, 20.0, 30.0], n_trials=4, trial_ms=2.0, seed=5)
    trials.run_protocol(neurons, edges, protocol, engine="gpu", backend=backend)
    used = backend.seeds[-12:]
    assert used == [5 + r * 4 + k for r in range(3) for k in range(4)]
    assert len(set(used)) == 12
