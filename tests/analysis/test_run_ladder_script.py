"""scripts/c2/run_ladder.py: gpu files batch by default (so a launch can't silently fall back to one tap at a time),
brian2 files never batch, and an explicit --batch wins."""
import importlib.util

import pytest

from flytrap.core.config import ROOT


def _script():
    spec = importlib.util.spec_from_file_location("run_ladder", ROOT / "scripts" / "c2" / "run_ladder.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


ladder = _script()


def test_gpu_files_batch_by_default():
    assert ladder.GPU_BATCH > 1
    assert ladder.batch_for({"engine": "gpu"}, None) == ladder.GPU_BATCH


def test_an_explicit_batch_wins_on_gpu():
    assert ladder.batch_for({"engine": "gpu"}, 1) == 1
    assert ladder.batch_for({"engine": "gpu"}, 64) == 64


def test_brian2_files_never_batch():
    assert ladder.batch_for({"engine": "brian2"}, None) == 1
    assert ladder.batch_for({"engine": "brian2"}, 32) == 1


def test_a_batch_below_one_is_refused():
    with pytest.raises(ValueError):
        ladder.batch_for({"engine": "gpu"}, 0)
