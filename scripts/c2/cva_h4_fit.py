"""H4's dopamine gain refitted on the corrected model (plan 2026-11-18, Task 5; DEC-016 rule; post-test-set, DEC-032).

Runs the frozen experiments/ladder/h4_sweep_m2.yaml (or the file given) on the current ledger into runs/c2/cva/, then
fits the gain where the virgin-female yes rate crosses dopamine.fit_target_yes (decision_m2.h4_fit: linear
interpolation between the bracketing gains; none -> "ends only", DEC-016). The fitted value enters the ledger as
dopamine.fitted_gain by ledger review.

    .venv/Scripts/python scripts/c2/cva_h4_fit.py [--file h4_sweep_m2]
"""
import argparse
import importlib.util
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cva_common  # noqa: E402
from flytrap.analysis import decision  # noqa: E402
from flytrap.core import params, runner  # noqa: E402
from flytrap.core.config import ROOT  # noqa: E402
from flytrap.engine.backends import get_backend  # noqa: E402

LADDER = runner.EXPERIMENTS / "ladder"
OUT = ROOT / "runs" / "c2" / "cva"
POINTS = (0, 1)


def _decision_m2():
    spec = importlib.util.spec_from_file_location("decision_m2", Path(__file__).with_name("decision_m2.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def compute(name: str) -> dict:
    rows = runner.run(LADDER / f"{name}.yaml", OUT / name, frozen_file=LADDER / "FROZEN.yaml", backend=get_backend(),
                      batch=cva_common.BATCH)
    model = rows["model"].iloc[0]
    fit = _decision_m2().h4_fit
    rates, fits = {}, {}
    for p in POINTS:
        rates[p] = [(g, *decision.counts(rows, {"model": model, "condition": f"edge_gain:mal->p1={g}",
                                                "profile": "virgin_female"}, p))
                    for g in params.get("dopamine.gain_points")]
        fits[p] = fit(rates[p], params.get("dopamine.fit_target_yes"))
    return {"file": name, "model": model, "rates": rates, "fit": fits, "target": params.get("dopamine.fit_target_yes"),
            "git": cva_common.git_state()}


def report(r: dict) -> str:
    lines = [f"# H4 gain refit on the corrected model ({r['file']}; post-test-set, DEC-032)", "",
             f"Virgin-female yes rate per gain; target {r['target']} (Zhang 2018 Table S1 row 1).", "",
             "| point | " + " | ".join(f"g = {g}" for g, *_ in r["rates"][0]) + " | fit |",
             "|---|" + "---|" * (len(r["rates"][0]) + 1)]
    for p in POINTS:
        f = r["fit"][p]
        cells = " | ".join(f"{y}/{n}" for _, y, n in r["rates"][p])
        lines.append(f"| {p} | {cells} | " + ("ends only" if f is None else f"g = {f['g']:.3f} ({f['between']})")
                     + " |")
    lines += ["", f"Run at `{r['git']['head'][:7]}`" + ("" if r["git"]["clean"] else " with uncommitted changes") + "."]
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", default="h4_sweep_m2")
    r = compute(ap.parse_args().file)
    (OUT / f"h4_fit_{r['file']}.json").write_text(json.dumps(r, indent=1, default=float), encoding="utf-8")
    (OUT / f"h4_fit_{r['file']}.md").write_text(report(r), encoding="utf-8")
    print(report(r))


if __name__ == "__main__":
    main()
