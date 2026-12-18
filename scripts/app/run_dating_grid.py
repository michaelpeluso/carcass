"""Runs the dating page's saved grid (flytrap.app.dating_grid; plan Task 2, gate G3): 6 kinds of male x 4 situations x
10 scent steps x app.date_seeds taps, on the local GPU. Saves after every cell and resumes from the last one, refusing
to mix ledger values. Run it alone on the GPU (batch 32), from a clean tree.

    .venv/Scripts/python scripts/app/run_dating_grid.py                                   # the full grid, ~3 h
    .venv/Scripts/python scripts/app/run_dating_grid.py --kinds typical --situations none --steps 1,10 \\
        --out runs/app/dating_grid_trial                                                   # a short trial
    .venv/Scripts/python scripts/app/run_dating_grid.py --report                          # -> results/app/dating_grid.md
"""
import argparse
import json
import sys
import time

import numpy as np
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from flytrap.app import dating_grid as dg  # noqa: E402
from flytrap.app import live  # noqa: E402
from flytrap.core import params  # noqa: E402


def _names(text, known):
    if not text:
        return list(known)
    names = [x.strip() for x in text.split(",")]
    bad = [x for x in names if x not in known]
    if bad:
        sys.exit(f"unknown {bad}; known: {known}")
    return names


def run(args) -> None:
    from flytrap.engine.backends import get_backend
    live.use_backend(get_backend())
    out, n_seeds = Path(args.out), args.seeds or params.get("app.date_seeds")
    n_steps = len(params.get("app.date_female_hz"))
    steps = [int(x) for x in args.steps.split(",")] if args.steps else list(range(1, n_steps + 1))
    kinds, situations = _names(args.kinds, dg.KINDS), _names(args.situations, dg.SITUATIONS)
    started = time.strftime("%Y-%m-%dT%H:%M:%S")
    try:
        grid = dg.load(out, partial=True)
        old = json.loads(out.with_suffix(".json").read_text(encoding="utf-8"))
        now = dg.meta(n_seeds, args.batch, started)
        if grid.yes.shape[3] != n_seeds or old["ledger"] != now["ledger"] or old["kinds"] != now["kinds"]:
            sys.exit(f"{out}.npz was made with other seeds, ledger values or conditions; move it away to start again")
        started = old["started"]
        print(f"resuming: {int(grid.done.sum())} of {grid.done.size} cells done", flush=True)
    except FileNotFoundError:
        grid = dg.Grid.empty(n_seeds, n_steps)
    cache = live.BrainCache(max_cached=1)
    t0 = time.time()
    for kind in kinds:
        k = dg.KINDS.index(kind)
        for situation in situations:
            s = dg.SITUATIONS.index(situation)
            todo = [st for st in steps if not grid.done[k, s, st - 1]]
            for step in todo:
                cell = dg.run_cell(kind, situation, [step], n_seeds, args.batch, cache)[step]
                for name in dg.FIELDS:
                    getattr(grid, name)[k, s, step - 1] = cell[name]
                grid.done[k, s, step - 1] = True
                grid.save(out, dg.meta(n_seeds, args.batch, started))
                decided = cell["yes"][~np.isnan(cell["yes"])]
                print(f"{kind:12s} {situation:9s} step {step:2d}: yes {decided.mean():.2f} (n {len(decided)}), "
                      f"P1 {cell['p1'].mean():.0f}, push {cell['push'].mean():.0f}, brake {cell['brake'].mean():.0f}"
                      f"  [{(time.time() - t0) / 60:.1f} min]", flush=True)
            cache.clear()
    print(f"done: {int(grid.done.sum())} of {grid.done.size} cells in {out}.npz", flush=True)


def report(args) -> None:
    out = Path(args.out)
    grid = dg.load(out, partial=True)
    meta = json.loads(out.with_suffix(".json").read_text(encoding="utf-8"))
    checks = dg.g3(grid) if grid.done.all() else []
    hz = params.get("app.date_female_hz")
    lines = ["# Dating page: saved grid", "",
             f"Made by `scripts/app/run_dating_grid.py` (plan Task 2, scaffold C18); git {meta['git']}; started "
             f"{meta['started']}, last saved {meta['saved']}. {int(grid.done.sum())} of {grid.done.size} cells; "
             f"seeds {meta['seeds'][0]}-{meta['seeds'][1]} per cell. Yes rates over decided taps (already singing "
             "left out) with Wilson 95% ranges; push and brake are excitation and inhibition reaching P1 per P1 "
             "neuron; P1 is P1 spikes in the tap window.", ""]
    if checks:
        passed = all(c["passed"] for c in checks)
        lines += [f"## Gate G3: {'PASS' if passed else 'FAIL'}", "",
                  "| Check | Passed | Values | Neighbours going the other way |", "|---|---|---|---|"]
        lines += [f"| {c['check']} | {'yes' if c['passed'] else 'NO'} | {c['values']} | "
                  f"{', '.join(c['reversals']) or 'none'} |" for c in checks]
        lines.append("")
    else:
        lines += ["## Gate G3: not judged (grid unfinished)", ""]
    lines += ["## Every cell", "", "| Kind | Situation | Step (Hz) | n | Singing | Yes | 95% range | Push | Brake | P1 |",
              "|---|---|---|---|---|---|---|---|---|---|"]
    for r in dg.cell_rows(grid):
        if r["done"]:
            lines.append(f"| {r['kind']} | {r['situation']} | {r['step']} ({hz[r['step'] - 1]}) | {r['n']} | "
                         f"{r['singing']} | {r['yes']:.2f} | {r['lo']:.2f}-{r['hi']:.2f} | {r['push']:.0f} | "
                         f"{r['brake']:.0f} | {r['p1']:.0f} |")
    out.with_suffix(".md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {out.with_suffix('.md')}")
    for c in checks:
        print(f"{'PASS' if c['passed'] else 'FAIL'}  {c['check']}: {c['values']}"
              + (f"  (reversals {c['reversals']})" if c["reversals"] else ""))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--steps", help="1-based scent steps, comma-separated (default all)")
    ap.add_argument("--kinds", help=f"comma-separated, of {dg.KINDS}")
    ap.add_argument("--situations", help=f"comma-separated, of {dg.SITUATIONS}")
    ap.add_argument("--seeds", type=int, help="taps per cell (default app.date_seeds)")
    ap.add_argument("--batch", type=int, default=32, help="taps run together on the GPU")
    ap.add_argument("--out", default=str(dg.FILE), help="file stem for .npz/.json/.md")
    ap.add_argument("--report", action="store_true", help="write the .md report and judge G3")
    a = ap.parse_args()
    report(a) if a.report else run(a)
