"""Run frozen ladder experiment files (experiments/ladder/; DEC-016, DEC-028), one after another, on the GPU.

Each file is checked against experiments/ladder/FROZEN.yaml by the runner, and a test file runs once. Results and the
manifest go to runs/c2/ladder/<file>/ (gitignored, so a run leaves the tree clean for the next one); copy the folder
to results/c2/ladder/ for scripts/c2/score_ladder.py. Prints every cell's means and its number of decided taps.
Batching: a gpu file runs GPU_BATCH (32) taps of a cell together unless --batch says otherwise; the rows are those
of one tap at a time (each tap keeps its own seed's random stream; core.runner, DEC-023), only faster (2026-11-24:
0.39 s per tap at batch 32 alone against 2.9 s at batch 1 beside another run). A brian2 file always runs one tap at a
time. --batch 1 still works, with a warning, for timing comparisons. The batch used is printed and is in the manifest. Progress: the runner logs one timestamped line per finished
cell (cells done, elapsed, an estimate of the time left), so `tail` on the run's log shows where it is.

    .venv/Scripts/python scripts/c2/run_ladder.py calibration_m0 calibration_shuffled_m0
    .venv/Scripts/python scripts/c2/run_ladder.py --batch 64 h0_test_m2
"""
import argparse
import logging
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from flytrap.core import runner  # noqa: E402
from flytrap.core.config import ROOT  # noqa: E402
from flytrap.engine.backends import get_backend  # noqa: E402

LADDER = runner.EXPERIMENTS / "ladder"
OUT = ROOT / "runs" / "c2" / "ladder"
CELL = ["condition", "profile", "sweep_point"]
GPU_BATCH = 32      # taps per GPU launch by default: the batch the frozen F1 calibration runs used


def batch_for(spec: dict, requested: int | None) -> int:
    """The batch a file runs at: 1 on brian2 (no batching there), else the request or GPU_BATCH."""
    if spec["engine"] != "gpu":
        return 1
    if requested is not None and requested < 1:
        raise ValueError(f"--batch must be at least 1; got {requested}")
    return GPU_BATCH if requested is None else requested


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("files", nargs="+", help="experiment file names under experiments/ladder/, without .yaml")
    parser.add_argument("--batch", type=int, default=None,
                        help=f"taps simulated together on the gpu engine (default {GPU_BATCH}; rows don't depend on it)")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S", stream=sys.stdout,
                        force=True)                       # the runner's progress lines, flushed as they come
    backend = get_backend()
    for name in args.files:
        batch = batch_for(runner.load(LADDER / f"{name}.yaml"), args.batch)
        if batch == 1 and args.batch == 1:
            print(f"warning: {name} runs one tap at a time (--batch 1), several times slower than the default "
                  f"{GPU_BATCH}", flush=True)
        print(f"{name}: batch {batch}", flush=True)
        t0 = time.perf_counter()
        rows = runner.run(LADDER / f"{name}.yaml", OUT / name, frozen_file=LADDER / "FROZEN.yaml", backend=backend,
                          batch=batch)
        print(f"{name}: {len(rows)} rows in {time.perf_counter() - t0:.0f} s -> {OUT / name}", flush=True)
        columns = [c for c in ("yes", "already_singing", "song_dn_spikes", "p1_spikes") if c in rows.columns]
        table = rows.groupby(CELL)[columns].mean()
        table["decided_n"] = rows.groupby(CELL)["yes"].count()
        print(table.to_string(), flush=True)


if __name__ == "__main__":
    main()
