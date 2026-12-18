"""Run frozen vision experiment files (experiments/ladder/; DEC-046) on the GPU, like scripts/c2/run_ladder.py, and keep
the held-out vision files to one run each.

The frozen split can't list a new test file, so this script holds the rule: a file named test_vision* is refused if
experiments/ladder/TEST_RUNS.yaml already records it, and is recorded there (digest, output folder, git HEAD) once its
results exist. Results go to runs/c2/ladder/<file>/ (gitignored); copy them to results/vision/ to keep.

    .venv/Scripts/python scripts/vision/run_vision.py reach_vision
    .venv/Scripts/python scripts/vision/run_vision.py calibration_vision_da calibration_vision
"""
import argparse
import logging
import sys
import time
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "c2"))

from flytrap.core import runner  # noqa: E402
from flytrap.engine.backends import get_backend  # noqa: E402
from run_ladder import GPU_BATCH, LADDER, OUT  # noqa: E402

TEST_PREFIX = "test_vision"
RUNS = LADDER / "TEST_RUNS.yaml"


def recorded() -> dict:
    return yaml.safe_load(RUNS.read_text(encoding="utf-8")) or {} if RUNS.exists() else {}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("files", nargs="+", help="experiment file names under experiments/ladder/, without .yaml")
    parser.add_argument("--batch", type=int, default=GPU_BATCH)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S", stream=sys.stdout,
                        force=True)
    backend = get_backend()
    for name in args.files:
        key = f"{name}.yaml"
        held_out = name.startswith(TEST_PREFIX)
        if held_out and key in recorded():
            raise SystemExit(f"{key} already ran (see {RUNS.name}); a held-out vision file runs once (DEC-046)")
        t0 = time.perf_counter()
        rows = runner.run(LADDER / key, OUT / name, frozen_file=LADDER / "FROZEN.yaml", backend=backend,
                          batch=args.batch)
        print(f"{name}: {len(rows)} rows in {time.perf_counter() - t0:.0f} s -> {OUT / name}", flush=True)
        if held_out:
            runs = recorded()
            runs[key] = {"digest": runner.digest(LADDER / key), "out_dir": (OUT / name).resolve().as_posix(),
                         "git": runner._git_state()["head"], "decision": "DEC-046"}
            RUNS.write_text(yaml.safe_dump(runs, sort_keys=True), encoding="utf-8")
        cols = [c for c in ("yes", "already_singing", "lc10a_left_spikes", "lc10a_right_spikes", "lc4_right_spikes",
                            "giant_fibre_spikes", "p1_spikes", "song_dn_spikes") if c in rows.columns]
        print(rows.groupby(["profile", "sweep_point", "scene"])[cols].mean().round(3).to_string(), flush=True)


if __name__ == "__main__":
    main()
