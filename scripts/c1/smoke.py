"""Phase 1 plumbing check: run the frozen smoke experiment on the real MaleCNS model with the batched engine.

No scientific claim: the synaptic weight isn't yet recalibrated on MaleCNS (scaffold C6, Phase 2).

    .venv/Scripts/python scripts/c1/smoke.py
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from flytrap.core import runner  # noqa: E402
from flytrap.core.config import RESULTS  # noqa: E402
from flytrap.engine.backends import get_backend  # noqa: E402

EXPERIMENT = runner.EXPERIMENTS / "smoke_baseline.yaml"
OUT = RESULTS / "c1" / "smoke"


def main():
    t0 = time.perf_counter()
    rows = runner.run(EXPERIMENT, OUT, backend=get_backend(), overwrite=True)    # a re-runnable check
    print(rows.to_string(index=False))
    print(f"{len(rows)} rows in {time.perf_counter() - t0:.0f} s -> {OUT}")


if __name__ == "__main__":
    main()
