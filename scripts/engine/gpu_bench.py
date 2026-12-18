"""Speed of the batched engine (fused CUDA kernels) on the real connectome.

  python scripts/engine/gpu_bench.py                          # batch 1, 30, 120 -> results/engine/gpu_bench.json
  python scripts/engine/gpu_bench.py --batch 120 --sim-ms 1000

Workload: lb1_family (right, 27 bitter GRNs, FlyWire family LB1) at 100 Hz, seed 42, where
about a fifth of trials ignite. One warm-up run per batch size (kernel compile, clocks), then a timed
run from a fresh trial.

The power state is logged with every result. On battery the laptop caps the GPU at 30 W and the
memory clock at 810 MHz, about 10x slower, so compare numbers only within one power state.
Per-kernel times: nsys profile -t cuda python scripts/engine/gpu_bench.py, then nsys stats.
"""
import argparse
import json
import subprocess
import threading
import time

from flytrap.engine.backends import get_backend
from flytrap.core.config import RESULTS, ROOT
from flytrap.connectome import build, populations
from flytrap.engine.batched import BatchedEngine

OUT = RESULTS / "engine" / "gpu_bench.json"
FULL_IGNITION = 1e5         # spikes per trial-second (scripts/engine/ignition_check.py)


def _cmd(*args) -> str:
    return subprocess.run(args, capture_output=True, text=True).stdout.strip()


def power_state() -> dict:
    fields = ["pstate", "clocks.sm", "clocks.mem", "power.draw"]
    values = _cmd("nvidia-smi", f"--query-gpu={','.join(fields)}", "--format=csv,noheader,nounits")
    state = dict(zip(fields, (v.strip() for v in values.split(","))))
    battery = _cmd("powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_Battery).BatteryStatus")
    state["on_ac"] = battery != "1"                       # Win32_Battery: 1 = discharging
    return state


def bench(neurons, edges, backend, batch: int, sim_ms: float) -> dict:
    model = BatchedEngine(neurons, edges, backend=backend, batch=batch)
    model.stimulate("lb1_family", 100.0, side="R")
    model.new_trial(seed=42)
    model.run(100.0)                                      # warm-up
    model.new_trial(seed=42)
    sampled = {}
    timer = threading.Timer(0.3, lambda: sampled.update(power_state()))   # power state mid-run
    timer.start()
    seconds = model.run(sim_ms)
    timer.join()
    totals = model.spike_counts().sum(axis=1) / (sim_ms / 1000)
    steps = round(sim_ms / model.dt)
    return {"batch": batch, "sim_ms": sim_ms, "steps": steps, "wall_s": round(seconds, 3),
            "ms_per_step": round(seconds / steps * 1e3, 4),
            "s_per_trial_second": round(seconds / (sim_ms / 1000) / batch, 4),
            "spikes": int(totals.sum() * sim_ms / 1000),
            "full_ignition": int((totals > FULL_IGNITION).sum()), "gpu": sampled}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch", type=int, nargs="+", default=[1, 30, 120])
    ap.add_argument("--sim-ms", type=float, default=1000.0)
    args = ap.parse_args()
    neurons, edges = build.load()
    populations.load()
    # the float32 path its committed result measured (the default is float64 since DEC-019)
    backend = get_backend(dtype="float32")
    commit = _cmd("git", "-C", str(ROOT), "rev-parse", "--short", "HEAD")
    dirty = bool(_cmd("git", "-C", str(ROOT), "status", "--porcelain", "--", "src"))
    results = []
    print("| batch | ms / step | s / trial-second | full ignition | GPU mem clock (MHz) | on AC |")
    print("|---|---|---|---|---|---|")
    for batch in args.batch:
        r = bench(neurons, edges, backend, batch, args.sim_ms)
        r.update(backend=backend.name, commit=commit + ("+dirty" if dirty else ""),
                 date=time.strftime("%Y-%m-%d %H:%M"))
        results.append(r)
        print(f"| {batch} | {r['ms_per_step']:.3f} | {r['s_per_trial_second']:.3f} | "
              f"{r['full_ignition']}/{batch} | {r['gpu'].get('clocks.mem')} | {r['gpu'].get('on_ac')} |",
              flush=True)
    OUT.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print("saved", OUT)


if __name__ == "__main__":
    main()
