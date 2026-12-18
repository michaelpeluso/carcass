"""Phase 0.3: can each courtship cue reach P1 and the song neurons through the wiring?

Read-only analysis of the pinned connectome (no simulation). For each source group, input is propagated
through the column-normalised connectome: A[post, pre] = synapses(pre -> post) / all synapses onto post. The
k-hop "input fraction" of a target is the share of its input traceable to the source within k steps. A signed
version multiplies by each presynaptic neuron's baseline sign (scaffold B1). This is a wiring statistic, not
model activity.

Edges below Berg et al. 2026's noise threshold for the male CNS (fewer than 11 synapses, STAR Methods) are
analysed separately: all edges, and reliable edges only.

The null for each source is random groups of the same size drawn from sensory neurons of the same superclass
(seeded, 100 draws).

Cell groups follow scaffold C1 (ledger/scaffolds.yaml) and the courtship section of populations.yaml.

    .venv/Scripts/python scripts/c0/reachability.py
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy import sparse

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from flytrap.connectome import build  # noqa: E402
from flytrap.core.config import ROOT  # noqa: E402

OUT = ROOT / "results" / "c0"
HOPS = 3
NOISE_THRESHOLD = 11          # Berg et al. 2026, STAR Methods: male CNS edges < 11 synapses labelled noisy
N_NULL = 100
SEED = 0

P1_TYPES = ["pC1_1a", "pC1_1b", "pC1_2a", "pC1_2b", "pC1_2c", "pC1_2a/2b", "pC1_3a", "pC1_3b", "pC1_3c",
            "pC1_5a", "pC1_5b", "pC1_6a", "pC1_6b", "pC1_7a", "pC1_7b", "pC1_12a", "pC1_13a", "pC1_14a",
            "pC1_14b", "pC1_15a", "pC1_15b", "pC1_15c", "pC1_16a", "pC1_16b", "pC1_17a", "pC1_17b"]
SOURCES = {
    "F cells, foreleg (female cue)": (["LgLG1b", "LgLG5", "LgLG8"], "Pro"),
    "M cells, foreleg (male cue)": (["LgLG1a", "LgLG6", "LgLG7"], "Pro"),
    "Gr32a neurons, LgAG1 (male cue)": (["LgAG1"], None),
    "Or67d ORNs, ORN_DA1 (cVA)": (["ORN_DA1"], None),
}
TARGETS = {
    "P1 (pC1 fru+dsx+)": P1_TYPES,
    "pC1_13/14 (song pC1)": ["pC1_13a", "pC1_13b", "pC1_13c", "pC1_14a", "pC1_14b"],
    "song DNs (pIP10, pMP2)": ["pIP10", "pMP2"],
    "mAL (male-specific)": [f"mAL_m{s}" for s in ("1", "2a", "2b", "3a", "3b", "3c", "4", "5a", "5b", "5c", "6",
                                                   "7", "8", "9", "10", "11")],
    "PPN1": ["AN05B102a"],
    "vAB3": ["AN09B017e", "AN09B017f", "AN09B017g"],
}


def select(neurons, types, nerve=None):
    m = neurons["type"].isin(types)
    if nerve:
        m &= neurons["entryNerve"].astype(str).str.startswith(nerve)
    return neurons.index[m].to_numpy()


def norm_matrix(neurons, edges, min_weight):
    e = edges[edges["weight"] >= min_weight]
    n = len(neurons)
    w = sparse.csr_matrix((e["weight"].to_numpy(float), (e["post_idx"], e["pre_idx"])), shape=(n, n))
    total = np.asarray(w.sum(axis=1)).ravel()
    inv = np.divide(1.0, total, out=np.zeros_like(total), where=total > 0)
    return sparse.diags(inv) @ w          # A[post, pre]: fraction of post's input from pre


def propagate(a, a_signed, src, hops):
    v = np.zeros(a.shape[0])
    v[src] = 1.0
    vs = v.copy()
    out = []
    for _ in range(hops):
        v, vs = a @ v, a_signed @ vs
        out.append((v.copy(), vs.copy()))
    return out


def main():
    neurons, edges = build.load()           # verified: pinned raw files, current ledger, inclusion rule
    sign = neurons["sign"].to_numpy(float) * neurons["fast"].to_numpy(float)
    targets = {k: select(neurons, v) for k, v in TARGETS.items()}
    rng = np.random.default_rng(SEED)
    report = {"hops": HOPS, "noise_threshold": NOISE_THRESHOLD, "n_null": N_NULL, "results": {}}
    for label, min_w in (("all edges", 1), (f"edges >= {NOISE_THRESHOLD} synapses", NOISE_THRESHOLD)):
        a = norm_matrix(neurons, edges, min_w)
        a_signed = a @ sparse.diags(sign)
        res = {}
        for sname, (types, nerve) in SOURCES.items():
            src = select(neurons, types, nerve)
            sup = neurons.loc[src, "superclass"].mode().iloc[0]
            pool = neurons.index[neurons["superclass"] == sup].to_numpy()
            real = propagate(a, a_signed, src, HOPS)
            nulls = [propagate(a, a_signed, rng.choice(pool, size=len(src), replace=False), HOPS)
                     for _ in range(N_NULL)]
            rows = {}
            for tname, tidx in targets.items():
                per_hop = []
                for k in range(HOPS):
                    f = float(real[k][0][tidx].mean())
                    fs = float(real[k][1][tidx].mean())
                    null = np.array([n[k][0][tidx].mean() for n in nulls])
                    per_hop.append({"hop": k + 1, "input_fraction": f, "signed": fs,
                                    "null_mean": float(null.mean()),
                                    "percentile_vs_null": float((null < f).mean() * 100)})
                rows[tname] = per_hop
            res[sname] = {"n_source": int(len(src)), "null_pool": sup, "targets": rows}
        report["results"][label] = res
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "reachability.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    lines = ["# Phase 0.3 reachability (wiring statistic, not simulation)", "",
             f"Column-normalised input fraction from each cue group to each target, {HOPS} hops. Signed = weighted by "
             "baseline presynaptic signs (scaffold B1). Percentile = rank against "
             f"{N_NULL} random same-size groups from the same sensory superclass. Script: scripts/c0/reachability.py.", ""]
    for label, res in report["results"].items():
        lines += [f"## {label}", "", "| Source | Target | hop | input fraction | signed | null mean | percentile |",
                  "|---|---|---|---|---|---|---|"]
        for sname, r in res.items():
            for tname, hops in r["targets"].items():
                for h in hops:
                    lines.append(f"| {sname} (n={r['n_source']}) | {tname} | {h['hop']} | {h['input_fraction']:.2e} | "
                                 f"{h['signed']:+.2e} | {h['null_mean']:.2e} | {h['percentile_vs_null']:.0f} |")
        lines.append("")
    (OUT / "reachability.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
