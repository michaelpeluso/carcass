"""The cVA fit items F1-F5 (DEC-035; plan 2026-11-18, Tasks 7 and 9). Post-test-set (DEC-032).

Scored in the dopamine state (edge_gain:mal->p1 at dopamine.fitted_gain) on the M2 tables, plus any --condition.
DA1 projection neurons are driven through the declared route in the window only (Taisz et al. 2023 used light on
split lines; Clowney et al. 2015 iontophoresis). Rules (ledger cva_fit, declared before any fit run):
- F1 da1_lpn + virgin_female: yes falls (Taisz Fig. 1H-I).   F2 lvpn + virgin_female: falls (1H-I).
- F3 da1_lpn + male: falls (1L right).   F4 lvpn + male: unchanged, TOST within cva_fit.equivalence_margin (1L right).
- F5 Clowney Fig. 6H: da1_lpn + lvpn alone add <= cva_fit.p1_alone_max_fraction of the virgin's P1, and lower the
  virgin's P1.
Sweep point: 0 if the item's baseline yes rate is inside cva_fit.saturation_band, else 1, else cant_tell. F5 uses
F1's point.

    .venv/Scripts/python scripts/c2/cva_fit_items.py [--condition NAME=VALUE ...] [--tag TAG] [--sensitivity]
    .venv/Scripts/python scripts/c2/cva_fit_items.py --sweep bypass|lc1 [--condition ...]   (Task 9)
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cva_common  # noqa: E402
import rung  # noqa: E402
from flytrap.analysis import cva_items  # noqa: E402
from flytrap.conditions import CONDITIONS  # noqa: E402
from flytrap.connectome import build, populations  # noqa: E402
from flytrap.core import params  # noqa: E402
from flytrap.core.config import ROOT  # noqa: E402
from flytrap.engine.backends import get_backend  # noqa: E402
from flytrap.readouts import READOUTS  # noqa: E402
from flytrap.stimuli import cues  # noqa: E402

OUT = ROOT / "runs" / "c2" / "cva"
CITE = {"da1_lpn": "Taisz et al. 2023 Fig. 1H-I, 1L (DA1 lPN activation)",
        "lvpn": "Taisz et al. 2023 Fig. 1H-I, 1L (DA1 lvPN activation)",
        "da1_pns": "Clowney et al. 2015 Fig. 6H (DA1 glomerulus stimulation)"}
SWEEPS = {"bypass": ("edge_gain_exc:cva_bypass", "cva_fit.g_points"), "lc1": ("edge_gain:lc1->p1", "cva_fit.lc1_gain_points")}


def _apply(neurons, edges, gap, name: str, value):
    condition = CONDITIONS.get(name)
    applied = condition.apply(neurons, edges, condition.resolve(value))
    if applied.gap is not None:
        raise ValueError(f"{name} adds a gap table; not supported here")
    return applied.neurons, applied.edges, applied.log


def tables(conditions: list[tuple[str, float]]):
    neurons, edges, gap, logs = rung.tables("m2", *build.load())
    for name, value in [("edge_gain:mal->p1", params.get("dopamine.fitted_gain")), *conditions]:
        neurons, edges, log = _apply(neurons, edges, gap, name, value)
        logs.append({"name": name, "value": value, "log": log})
    return neurons, edges, gap, logs


class Cells:
    """Runs and caches one cell (profile, point, activated group) of cva_fit.seeds taps."""

    def __init__(self, neurons, edges, gap, backend, rate_hz: float):
        self.args, self.rate, self.cache = (neurons, edges, gap, backend), rate_hz, {}
        self.readout = READOUTS.get("song_initiation")

    def get(self, profile: str, point: int | None, group: str | None) -> dict:
        key = (profile, point, group)
        if key not in self.cache:
            p = cues.PROFILES.get(profile)
            rates = {pop: cues.rate_for(pop, point) for pop in p.populations}
            idx = (None if group is None else
                   np.concatenate([populations.indices("da1_lpn"), populations.indices("lvpn")]) if group == "da1_pns"
                   else populations.indices(group))
            declared = [] if group is None else [(f"activate:{group}", idx, self.rate, CITE[group])]
            window, pre = cva_common.run_taps(*self.args, p, rates, range(0, params.get("cva_fit.seeds")), declared)
            rows = [self.readout.read(window[k], pre[k]) for k in range(len(window))]
            yes = [r["yes"] for r in rows if not np.isnan(r["yes"])]
            self.cache[key] = {"yes": int(sum(yes)), "n": len(yes), "already_singing": len(rows) - len(yes),
                               "p1": [float(r["p1_spikes"]) for r in rows]}
        return self.cache[key]


def _point(cells: Cells, profile: str):
    band = params.get("cva_fit.saturation_band")
    for point in (0, 1):
        c = cells.get(profile, point, None)
        if c["n"] and band[0] <= c["yes"] / c["n"] <= band[1]:
            return point
    return None


def score(cells: Cells) -> dict:
    alpha, band = params.get("cva_fit.alpha"), params.get("cva_fit.saturation_band")
    out = {}
    for item, profile, group, kind in (("F1", "virgin_female", "da1_lpn", "falls"), ("F2", "virgin_female", "lvpn", "falls"),
                                       ("F3", "male", "da1_lpn", "falls"), ("F4", "male", "lvpn", "unchanged")):
        point = _point(cells, profile)
        if point is None:
            out[item] = {"result": cva_items.CANT_TELL, "point": None, "reason": "baseline saturated at both points",
                         "base_by_point": [[cells.get(profile, q, None)[k] for k in ("yes", "n")] for q in (0, 1)]}
            continue
        b, c = cells.get(profile, point, None), cells.get(profile, point, group)
        result = (cva_items.score_falls(b["yes"], b["n"], c["yes"], c["n"], alpha, band) if kind == "falls" else
                  cva_items.score_equivalent(b["yes"], b["n"], c["yes"], c["n"], alpha,
                                             params.get("cva_fit.equivalence_margin"), band))
        out[item] = {"result": result, "point": point, "base": [b["yes"], b["n"]], "case": [c["yes"], c["n"]],
                     "already_singing": [b["already_singing"], c["already_singing"]]}
    point = out["F1"]["point"]
    if point is None:
        out["F5"] = {"result": cva_items.CANT_TELL, "point": None, "reason": "F1 has no scoreable point"}
    else:
        p1 = {k: cells.get(*k)["p1"] for k in (("no_cue", None, None), ("no_cue", None, "da1_pns"),
                                               ("virgin_female", point, None), ("virgin_female", point, "da1_pns"))}
        v = list(p1.values())
        out["F5"] = {"result": cva_items.score_p1_6h(*v, alpha, params.get("cva_fit.p1_alone_max_fraction")),
                     "point": point, "p1_means": [float(np.mean(x)) for x in v]}
    return out


def run(conditions, rate_hz: float) -> dict:
    neurons, edges, gap, logs = tables(conditions)
    items = score(Cells(neurons, edges, gap, get_backend(), rate_hz))
    return {"conditions": logs, "activation_hz": rate_hz, "items": items,
            "all_pass": all(i["result"] == cva_items.PASS for i in items.values()), "git": cva_common.git_state()}


def report(r: dict, title: str) -> str:
    conds = ", ".join(f"{c.get('name', c.get('condition'))}={c.get('value')}" for c in r["conditions"])
    lines = [f"# {title} (post-test-set, DEC-032)", "", f"M2 tables + {conds}; DA1-PN drive {r['activation_hz']} Hz; "
             f"{params.get('cva_fit.seeds')} taps per cell.", "", "| item | result | point | base yes/n | case yes/n | "
             "already singing (base, case) | P1 means (none, DA1, virgin, virgin+DA1) |", "|---|---|---|---|---|---|---|"]
    for item, v in r["items"].items():
        lines.append(f"| {item} | {v['result']} | {v.get('point')} | {v.get('base', '-')} | {v.get('case', '-')} | "
                     f"{v.get('already_singing', v.get('base_by_point', '-'))} | {[round(x, 2) for x in v.get('p1_means', [])] or '-'} |")
    lines += ["", f"All pass: {r['all_pass']}. Run at `{r['git']['head'][:7]}`"
              + ("" if r["git"]["clean"] else " with uncommitted changes") + "."]
    return "\n".join(lines) + "\n"


def _write(r: dict, tag: str, title: str):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"fit_items{tag}.json").write_text(json.dumps(r, indent=1, default=float), encoding="utf-8")
    (OUT / f"fit_items{tag}.md").write_text(report(r, title), encoding="utf-8")
    print(report(r, title), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--condition", action="append", default=[], help="NAME=VALUE, applied after the dopamine state")
    ap.add_argument("--tag", default="")
    ap.add_argument("--sensitivity", action="store_true", help="DA1-PN drive at cva_fit.activation_sensitivity_hz")
    ap.add_argument("--sweep", choices=sorted(SWEEPS))
    a = ap.parse_args()
    conditions = [(c.split("=")[0], float(c.split("=")[1])) for c in a.condition]
    rate = params.get("cva_fit.activation_sensitivity_hz" if a.sensitivity else "cva_fit.activation_hz")
    tag = a.tag + ("_sensitivity" if a.sensitivity else "")
    if a.sweep is None:
        _write(run(conditions, rate), tag, "cVA fit items F1-F5")
        return
    name, points = SWEEPS[a.sweep]
    for value in params.get(points):
        _write(run(conditions + [(name, value)], rate), f"{tag}_{a.sweep}_{value}", f"cVA fit items, {name} = {value}")


if __name__ == "__main__":
    main()
