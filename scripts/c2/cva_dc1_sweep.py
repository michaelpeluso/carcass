"""Step 0b of the cVA correction (plan 2026-11-18, Task 3; DEC-035): calibrate the Or67d drive on DC1's measured
firing. Post-test-set (DEC-032).

Kohl et al. 2013 recorded male aSP-f (= DC1) neurons to cVA: 8/20 responded, range 4-36 Hz. Rule (
2026-11-18, declared before the run): at each rate of courtship.cva_dc1_grid_hz, drive Or67d alone (as Kohl
recorded) on the M2 tables, 64 taps; take each dc1_cva cell's mean window rate and the max over cells; choose the
highest rate whose max is <= courtship.cva_dc1_ceiling_hz and >= courtship.cva_dc1_floor_hz (DC1 responds;
2026-11-18, after the first grid found DC1 silent to 40 Hz and 58 Hz at 60) (analysis.routes.highest_under). "none_under", or a chosen
rate at or below the low end of courtship.cva_rate_sweep_hz, stops: report, don't pick. The Or67d female profile
runs at the same rates for the record (AL-AST1, pIP-e, P1, song), never for the choice.

    .venv/Scripts/python scripts/c2/cva_dc1_sweep.py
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
from flytrap.core import params  # noqa: E402
from flytrap.core.config import ROOT  # noqa: E402
from flytrap.engine.backends import get_backend  # noqa: E402
from flytrap.readouts import READOUTS  # noqa: E402
from flytrap.stimuli import cues  # noqa: E402

OUT = ROOT / "runs" / "c2" / "cva"
SEEDS = range(0, 64)
WATCH = ("dc1_cva", "al_ast1", "pip_e_song", "lc1", "p1", "pc1x_c")
CUE_ALONE = cues.Profile("or67d_only", ("or67d_orn",), "Kohl et al. 2013 (cVA alone)")


def measure(neurons, edges, gap, backend, profile, rate: float) -> dict:
    rates = {pop: (rate if pop == "or67d_orn" else cues.rate_for(pop)) for pop in profile.populations}
    window, pre = cva_common.run_taps(neurons, edges, gap, backend, profile, rates, SEEDS)
    s = params.get("courtship.tap_window_ms") / 1000
    dc1 = window[:, populations.indices("dc1_cva")].mean(0) / s          # each cell's mean rate over the taps
    readout = READOUTS.get("song_initiation")
    rows = [readout.read(window[k], pre[k]) for k in range(len(window))]
    yes = [r["yes"] for r in rows if not np.isnan(r["yes"])]
    return {"dc1_cell_max_hz": float(dc1.max()), "dc1_cell_mean_hz": float(dc1.mean()),
            "dc1_cells_over_ceiling": int((dc1 > params.get("courtship.cva_dc1_ceiling_hz")).sum()),
            **{f"{w}_hz": float(cva_common.window_hz(window, populations.indices(w)).mean()) for w in WATCH},
            "yes_rate": float(np.mean(yes)) if yes else None, "decided": len(yes),
            "already_singing": int(sum(r["already_singing"] for r in rows))}


def compute() -> dict:
    neurons, edges, gap, logs = rung.tables("m2", *build.load())
    backend = get_backend()
    grid = params.get("courtship.cva_dc1_grid_hz")
    female = cues.PROFILES.get("or67d_female")
    table = {"or67d_only": {}, "or67d_female": {}}
    for rate in grid:
        table["or67d_only"][rate] = measure(neurons, edges, gap, backend, CUE_ALONE, rate)
        table["or67d_female"][rate] = measure(neurons, edges, gap, backend, female, rate)
        print(f"{rate} Hz: DC1 max {table['or67d_only'][rate]['dc1_cell_max_hz']:.1f} Hz", flush=True)
    ceiling = params.get("courtship.cva_dc1_ceiling_hz")
    floor = params.get("courtship.cva_dc1_floor_hz")
    choice = routes.highest_under({r: v["dc1_cell_max_hz"] for r, v in table["or67d_only"].items()}, ceiling, floor)
    low = params.get("courtship.cva_rate_sweep_hz")[0]
    if choice["rate"] is not None and choice["rate"] <= low:
        choice = {**choice, "outcome": "at_or_below_low_end"}
    return {"model": "m2", "modifications": logs, "seeds": [SEEDS.start, SEEDS.stop - 1], "grid_hz": grid,
            "ceiling_hz": ceiling, "floor_hz": floor, "f_cell_rate_hz": cues.rate_for("f_cells_fore"), "table": table, "choice": choice,
            "git": cva_common.git_state()}


def report(r: dict) -> str:
    c = r["choice"]
    lines = ["# DC1 sweep: the Or67d drive calibrated on DC1's measured rate (DEC-035 step 0b; post-test-set, DEC-032)",
             "", f"Rule: highest Or67d rate at which every cVA-fed DC1 cell (LH008m, LH002m) fires <= {r['ceiling_hz']} Hz and at least one fires >= {r['floor_hz']} Hz "
             f"on average over taps (Kohl et al. 2013: responding male aSP-f 4-36 Hz). Seeds {r['seeds'][0]}-"
             f"{r['seeds'][1]}, M2 (C11b). **Outcome: {c['outcome']}, rate {c['rate']} Hz.**", ""]
    for name, rows in r["table"].items():
        lines += [f"## {name}" + (f" (F cells at {r['f_cell_rate_hz']} Hz)" if name == "or67d_female" else ""), "",
                  "| Or67d (Hz) | DC1 cell max | DC1 mean | cells > ceiling | AL-AST1 | pIP-e | LC1 | P1 | pC1x_c | "
                  "yes rate (decided) | already singing |", "|---|---|---|---|---|---|---|---|---|---|---|"]
        for rate, v in rows.items():
            yes = "-" if v["yes_rate"] is None else f"{v['yes_rate']:.2f}"
            lines.append(f"| {rate} | {v['dc1_cell_max_hz']:.1f} | {v['dc1_cell_mean_hz']:.1f} | "
                         f"{v['dc1_cells_over_ceiling']} | {v['al_ast1_hz']:.1f} | {v['pip_e_song_hz']:.1f} | "
                         f"{v['lc1_hz']:.1f} | {v['p1_hz']:.2f} | {v['pc1x_c_hz']:.1f} | {yes} ({v['decided']}) | "
                         f"{v['already_singing']} |")
        lines.append("")
    lines.append(f"Run at `{r['git']['head'][:7]}`" + ("" if r["git"]["clean"] else " with uncommitted changes") + ".")
    return "\n".join(lines) + "\n"


def main():
    r = compute()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "dc1_sweep.json").write_text(json.dumps(r, indent=1, default=float), encoding="utf-8")
    (OUT / "dc1_sweep.md").write_text(report(r), encoding="utf-8")
    print(report(r))


if __name__ == "__main__":
    main()
