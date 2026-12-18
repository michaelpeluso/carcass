"""Step 0 of the cVA correction (plan 2026-11-18, Task 2): which cell types drive P1 and the pIP-e song types up
under cVA. Exploratory, post-test-set (DEC-032); reported, never scored.

Or67d female against virgin female at sweep point 1, seeds 0-63, M2 tables (C11b). Drive = weight x presynaptic
sign x extra spikes per tap (analysis.routes.drive_by_type).

    .venv/Scripts/python scripts/c2/cva_trace.py
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cva_common  # noqa: E402
import rung  # noqa: E402
from flytrap.analysis import routes  # noqa: E402
from flytrap.connectome import build, populations  # noqa: E402
from flytrap.core.config import ROOT  # noqa: E402
from flytrap.engine.backends import get_backend  # noqa: E402
from flytrap.stimuli import cues  # noqa: E402

OUT = ROOT / "runs" / "c2" / "cva"
SEEDS = range(0, 64)
POINT = 1
TOP = 20
TARGETS = ("p1", "pip_e_song")


def compute() -> dict:
    neurons, edges, gap, logs = rung.tables("m2", *build.load())
    backend = get_backend()
    mean = {}
    for name in ("or67d_female", "virgin_female"):
        profile = cues.PROFILES.get(name)
        rates = {pop: cues.rate_for(pop, POINT) for pop in profile.populations}
        window, _ = cva_common.run_taps(neurons, edges, gap, backend, profile, rates, SEEDS)
        mean[name] = window.mean(0)
    extra = mean["or67d_female"] - mean["virgin_female"]
    out = {"model": "m2", "modifications": logs, "seeds": [SEEDS.start, SEEDS.stop - 1], "sweep_point": POINT,
           "git": cva_common.git_state(), "targets": {}}
    for target in TARGETS:
        idx = populations.indices(target)
        table = routes.drive_by_type(neurons, edges, extra, idx).head(TOP)
        out["targets"][target] = {"spikes_per_tap": {k: float(mean[k][idx].sum()) for k in mean},
                                  "top": table.to_dict("records")}
    return out


def report(r: dict) -> str:
    lines = ["# What drives P1 and pIP-e up under cVA (step 0, exploratory, post-test-set DEC-032)", "",
             f"Or67d female minus virgin female, sweep point {r['sweep_point']}, seeds {r['seeds'][0]}-{r['seeds'][1]}, "
             "M2 (C11b). Drive = weight x presynaptic sign x extra spikes per tap.", ""]
    for target, t in r["targets"].items():
        s = t["spikes_per_tap"]
        lines += [f"## {target}: {s['virgin_female']:.1f} -> {s['or67d_female']:.1f} spikes per tap", "",
                  "| type | sign | drive |", "|---|---|---|"]
        lines += [f"| {row['type']} | {row['sign']:+d} | {row['drive']:.0f} |" for row in t["top"]]
        lines.append("")
    lines.append(f"Run at `{r['git']['head'][:7]}`" + ("" if r["git"]["clean"] else " with uncommitted changes") + ".")
    return "\n".join(lines) + "\n"


def main():
    r = compute()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "p1_input_trace.json").write_text(json.dumps(r, indent=1, default=float), encoding="utf-8")
    (OUT / "p1_input_trace.md").write_text(report(r), encoding="utf-8")
    print(report(r))


if __name__ == "__main__":
    main()
