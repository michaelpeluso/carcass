"""F-A: the cVA bypass gain fitted on CAL-OR67D-FEMALE-DA (DEC-039; DEC-034). Post hoc and post-test-set (DEC-032).

Reads the frozen fit run experiments/ladder/fa_bypass_fit_da.yaml (edge_gain_exc:cva_bypass at each cva_fit.g_points
value, in the fitted dopamine state; digest checked by score_ladder.loader) and scores, per gain, the pre-registered
CAL-OR67D-FEMALE-DA item (discrimination_da.yaml) with its own band rule (cva_checks.band_item: a point scores only
where the virgin's yes rate is inside cva_fit.saturation_band; one-sided Fisher at cva_fit.alpha; pass if every scored
point passes). Declared before the run (DEC-039): the chosen gain is the largest g_points value whose item passes; if
none passes, nothing is chosen and the gain stays unset. From DEC-039 on the item is a fit target, not validation.
The g = 1.0 cells must equal the before model's rows (results/c2/ladder_fb/calibration_m2_cva_da, same seeds).
Every cell's taps, decided taps and already-singing count are reported (rule 5).

    .venv/Scripts/python scripts/c2/fa_bypass_fit.py [--root runs/c2/ladder] [--before results/c2/ladder_fb]
        [--out results/c2/cva_fa]
"""
import argparse
import importlib.util
import json
import sys
from pathlib import Path

import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from flytrap.core import params, runner, split  # noqa: E402
from flytrap.core.config import RESULTS, ROOT  # noqa: E402

LADDER = runner.EXPERIMENTS / "ladder"
FILE = "fa_bypass_fit_da"
BEFORE = "calibration_m2_cva_da"
CONDITION = "edge_gain_exc:cva_bypass"
ITEM = "CAL-OR67D-FEMALE-DA"
PROFILES = ("virgin_female", "or67d_female")
COMPARED = ("yes", "already_singing", "song_dn_spikes", "p1_spikes")
OUT = RESULTS / "c2" / "cva_fa"


def _sibling(name: str):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


cva_checks = _sibling("cva_checks")
score_ladder = cva_checks.score_ladder


def label(g: float) -> str:
    return f"{CONDITION}={g}"


def item_for(g: float) -> dict:
    """The pre-registered CAL-OR67D-FEMALE-DA item, with both cells under the bypass gain g."""
    spec = yaml.safe_load((LADDER / "discrimination_da.yaml").read_text(encoding="utf-8"))
    item = next(i for i in spec["items"] if i["id"] == ITEM)
    return {**item, "a": {**item["a"], "condition": label(g)}, "b": {**item["b"], "condition": label(g)}}


def _cells(rows: pd.DataFrame) -> list[dict]:
    out = []
    for (profile, point), c in rows.groupby(["profile", "sweep_point"]):
        out.append({"profile": profile, "sweep_point": int(point), "taps": len(c), "decided_n": int(c["yes"].count()),
                    "already_singing": int(c["yes"].isna().sum()), "yes_rate": float(c["yes"].mean()),
                    "p1_spikes": float(c["p1_spikes"].mean()), "song_dn_spikes": float(c["song_dn_spikes"].mean())})
    return out


def score_fit(rows: pd.DataFrame, settings: dict) -> dict:
    model = rows["model"].iloc[0]
    per_g = {}
    for g in params.get("cva_fit.g_points"):
        r = cva_checks.band_item(rows, item_for(g), model, settings)
        r["cells"] = _cells(rows[rows["condition"] == label(g)])
        per_g[g] = r
    passing = [g for g, r in per_g.items() if r["outcome"] == "pass"]
    return {"item": ITEM, "model": model, "per_g": per_g, "chosen": max(passing) if passing else None}


def matches_before(rows: pd.DataFrame, before: pd.DataFrame) -> bool:
    """The g = 1.0 rows equal the before model's baseline rows (virgin and Or67d female), tap by tap."""
    key = ["profile", "sweep_point", "seed"]
    a = rows[rows["condition"] == label(1.0)]
    b = before[(before["condition"] == "baseline") & before["profile"].isin(PROFILES)]
    a, b = (t.sort_values(key).reset_index(drop=True)[key + list(COMPARED)] for t in (a, b))
    return len(a) == len(b) and a.equals(b)


def report(r: dict) -> str:
    lines = [f"# F-A: the cVA bypass gain fitted on {ITEM} (DEC-039; post hoc, post-test-set)", "",
             f"Run {FILE} (model {r['model']}). Fit target, declared before the run: {ITEM}; the chosen gain is the "
             "largest g whose item passes (band rule, one-sided Fisher). The item is a fit target from here on, not "
             "validation.", "", f"g = 1.0 rows equal the before model ({BEFORE}): {r['matches_before']}.", "",
             "| g | outcome | point | virgin yes (n) | Or67d female yes (n) | p | P1 virgin / Or67d | already singing "
             "(virgin, Or67d) |", "|---|---|---|---|---|---|---|---|"]
    for g, item in r["per_g"].items():
        cells = {(c["profile"], c["sweep_point"]): c for c in item["cells"]}
        for point, res in item["points"].items():
            v, o = cells[("virgin_female", point)], cells[("or67d_female", point)]
            p = res.get("p")
            lines.append(f"| {g} | {res['outcome']} | {point} | {v['yes_rate']:.3f} ({v['decided_n']}) | "
                         f"{o['yes_rate']:.3f} ({o['decided_n']}) | {'-' if p is None else f'{p:.2g}'} | "
                         f"{v['p1_spikes']:.1f} / {o['p1_spikes']:.1f} | {v['already_singing']}, "
                         f"{o['already_singing']} |")
        lines.append(f"| {g} | **{item['outcome']}** | all | | | | | |")
    chosen = r["chosen"]
    lines += ["", f"Chosen gain: {chosen}." if chosen is not None else
              "Chosen gain: none (no g passes); the gain stays unset and the route is traced (DEC-039 stop rule).",
              "", f"Scored at commit `{r['git']['head'][:7]}`" + ("" if r["git"]["clean"] else " with uncommitted changes")
              + "."]
    return "\n".join(lines) + "\n"


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--root", type=Path, default=ROOT / "runs" / "c2" / "ladder", help="folder holding the fit run")
    p.add_argument("--before", type=Path, default=RESULTS / "c2" / "ladder_fb", help="folder holding the before run")
    p.add_argument("--out", type=Path, default=OUT, help="folder for fit.json and fit.md")
    return p


def main(argv: list[str] | None = None) -> None:
    args = parser().parse_args(argv)
    score_ladder.check_preregistered()
    rows = score_ladder.loader(args.root.resolve())([FILE])
    if rows is None:
        raise SystemExit(f"{FILE} has not run under {args.root}")
    before = score_ladder.loader(args.before.resolve())([BEFORE])
    settings = split.load(LADDER / "split.yaml")["settings"]
    result = score_fit(rows, settings)
    result["matches_before"] = bool(before is not None and matches_before(rows, before))
    result["git"] = {"head": cva_checks.score._git("rev-parse", "HEAD"),
                     "clean": cva_checks.score._git("status", "--porcelain") == ""}
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "fit.json").write_text(json.dumps(result, indent=1, default=str), encoding="utf-8")
    text = report(result)
    (args.out / "fit.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
