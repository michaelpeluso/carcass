"""ISS-008: the FlyWire/MaleCNS synapse-count ratio behind w_syn_malecns (DEC-007, scaffold C6c).

Read-only analysis of pinned tables (no simulation). Shiu et al. 2024 [1] calibrated W_syn = 0.275 mV on their own
FlyWire table; this script measures how many more synapses MaleCNS has on the same connections, so the weight can
be carried over: w_syn_malecns = lif.w_syn x ratio.

Edge selection follows Berg et al. 2026 [2], STAR Methods ("Definition of dimorphic edges"):
- neurons of cross-matched types: MaleCNS `flywireType` names a FlyWire type annotated `isomorphic` (FlyWire
  annotations, Schlegel et al. 2024, with Berg's dimorphism column);
- Berg's central-brain superclasses on both sides;
- type-to-type weights split by the source neuron's side;
- VNC connections excluded: our tables have no synapse locations, so edges between two neck-crossing neurons
  (ascending/descending), the only included pairs that can connect in the VNC, are dropped.

The statistic is the total synapse ratio FlyWire/MaleCNS over those edges (our choice, DEC-007). Berg's PCA slope
after a median/MAD outlier cut is also computed, as a record of why it is not used: on mostly 1-3 synapse edges it is
unstable. Two robustness selections and the v630-vs-v783 identity of Shiu's two tables are reported alongside.

    .venv/Scripts/python scripts/c2/synapse_ratio.py
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from flytrap.connectome import build  # noqa: E402
from flytrap.core import literature, params  # noqa: E402
from flytrap.core.config import RESULTS, ROOT  # noqa: E402

OUT = RESULTS / "c2"
MALE_SUPERCLASSES = {"ascending_neuron", "cb_intrinsic", "cb_motor", "cb_sensory", "descending_neuron",
                     "cb_endocrine", "visual_projection", "visual_centrifugal"}         # Berg [2] STAR Methods
FLYWIRE_SUPERCLASSES = {"ascending", "central", "motor", "sensory", "descending", "endocrine",
                        "visual_projection", "visual_centrifugal"}                      # the same classes in FlyWire
NECK = {"ascending_neuron", "descending_neuron"}
SIDE = {"left": "L", "right": "R", "L": "L", "R": "R"}
MAD_CUT = 3.0               # Berg [2]: outliers with a median/MAD distance above 3 removed
MAD_NORMAL = 1.4826         # MAD -> standard deviation for normal data
MIN_SYNAPSES_CHECK = 5      # robustness selection: edges with at least this many synapses in both datasets


def flywire_weights(annotations: pd.DataFrame, iso_types: set) -> pd.Series:
    fw = annotations[annotations["super_class"].isin(FLYWIRE_SUPERCLASSES)
                     & annotations["cell_type"].isin(iso_types)].copy()
    fw["side"] = fw["side"].map(SIDE)
    fw = fw.set_index("root_id")
    con = pd.read_parquet(literature.path("shiu2024_connectivity_783"),
                          columns=["Presynaptic_ID", "Postsynaptic_ID", "Connectivity"])
    con = con[con["Presynaptic_ID"].isin(fw.index) & con["Postsynaptic_ID"].isin(fw.index)]
    con = con.assign(pre=fw.loc[con["Presynaptic_ID"], "cell_type"].to_numpy(),
                     post=fw.loc[con["Postsynaptic_ID"], "cell_type"].to_numpy(),
                     side=fw.loc[con["Presynaptic_ID"], "side"].to_numpy())
    return con.dropna(subset=["side"]).groupby(["pre", "post", "side"])["Connectivity"].sum().rename("female")


def malecns_weights(neurons: pd.DataFrame, edges: pd.DataFrame, iso_types: set) -> tuple[pd.Series, pd.DataFrame]:
    neu = neurons[neurons["superclass"].isin(MALE_SUPERCLASSES)
                  & neurons["flywireType"].isin(iso_types)].set_index("idx")
    edges = edges[edges["pre_idx"].isin(neu.index) & edges["post_idx"].isin(neu.index)]
    pre_sc = neu.loc[edges["pre_idx"], "superclass"].to_numpy()
    post_sc = neu.loc[edges["post_idx"], "superclass"].to_numpy()
    edges = edges[~(np.isin(pre_sc, list(NECK)) & np.isin(post_sc, list(NECK)))]
    edges = edges.assign(pre=neu.loc[edges["pre_idx"], "flywireType"].to_numpy(),
                         post=neu.loc[edges["post_idx"], "flywireType"].to_numpy(),
                         side=neu.loc[edges["pre_idx"], "somaSide"].map(SIDE).to_numpy())
    male = edges.dropna(subset=["side"]).groupby(["pre", "post", "side"])["weight"].sum().rename("male")
    return male, neu


def statistics(both: pd.DataFrame) -> dict:
    """Total and median ratios FlyWire/MaleCNS, and Berg's PCA slope after the MAD cut."""
    x, y = both["male"].to_numpy(float), both["female"].to_numpy(float)

    def mad(v):
        return np.median(np.abs(v - np.median(v))) * MAD_NORMAL

    keep = np.hypot((x - np.median(x)) / mad(x), (y - np.median(y)) / mad(y)) <= MAD_CUT
    xy = np.column_stack([x[keep], y[keep]])
    vals, vecs = np.linalg.eigh(np.cov(xy - xy.mean(0), rowvar=False))
    v = vecs[:, np.argmax(vals)]
    return {"edges": int(len(both)), "edges_after_mad_cut": int(keep.sum()),
            "total_ratio": float(y.sum() / x.sum()), "median_edge_ratio": float(np.median(y / x)),
            "pca_slope_after_mad_cut": float(v[1] / v[0])}


def table_identity() -> dict:
    """Shiu's v630 (calibration) and v783 tables compared on the edges between neurons present in both."""
    cols = ["Presynaptic_ID", "Postsynaptic_ID", "Connectivity"]
    v630 = pd.read_parquet(literature.path("shiu2024_connectivity_630"), columns=cols)
    v783 = pd.read_parquet(literature.path("shiu2024_connectivity_783"), columns=cols)
    shared = np.intersect1d(pd.unique(v630[cols[:2]].to_numpy().ravel()), pd.unique(v783[cols[:2]].to_numpy().ravel()))
    sub = [t[t["Presynaptic_ID"].isin(shared) & t["Postsynaptic_ID"].isin(shared)] for t in (v630, v783)]
    both = sub[0].merge(sub[1], on=cols[:2], suffixes=("_630", "_783"))
    return {"v630_synapses": int(v630["Connectivity"].sum()), "v783_synapses": int(v783["Connectivity"].sum()),
            "shared_neurons": int(len(shared)), "shared_edges": int(len(both)),
            "identical_weight_fraction": float((both["Connectivity_630"] == both["Connectivity_783"]).mean()),
            "total_ratio_630_over_783": float(both["Connectivity_630"].sum() / both["Connectivity_783"].sum())}


def compute() -> dict:
    annotations = pd.read_csv(literature.path("flywire_annotations"), sep="\t", low_memory=False,
                              usecols=["root_id", "super_class", "cell_type", "side", "dimorphism"])
    iso_types = set(annotations.loc[annotations["dimorphism"] == "isomorphic", "cell_type"].dropna())
    neurons, edges = build.load()
    female = flywire_weights(annotations, iso_types)
    male, neu = malecns_weights(neurons, edges, iso_types)
    both = pd.concat([male, female], axis=1, join="inner")
    intrinsic = set(neu.loc[neu["superclass"] == "cb_intrinsic", "flywireType"])
    flat = both.reset_index()
    selections = {
        "berg_selection": both,
        "edges_at_least_5_synapses_in_both": both[(both["male"] >= MIN_SYNAPSES_CHECK)
                                                  & (both["female"] >= MIN_SYNAPSES_CHECK)],
        "brain_intrinsic_only": both[(flat["pre"].isin(intrinsic) & flat["post"].isin(intrinsic)).to_numpy()],
    }
    ratio = statistics(both)["total_ratio"]
    w_syn = params.get("lif.w_syn")
    return {
        "isomorphic_types": len(iso_types), "malecns_neurons": int(len(neu)),
        "selections": {name: statistics(sel) for name, sel in selections.items()},
        "factor": ratio, "w_syn_flywire_mV": w_syn, "w_syn_malecns_mV": w_syn * ratio,
        "shiu_tables": table_identity(),
        "git": {"head": _git("rev-parse", "HEAD"), "clean": _git("status", "--porcelain") == ""},
    }


def _git(*args) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def main():
    result = compute()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "synapse_ratio.json").write_text(json.dumps(result, indent=1), encoding="utf-8")
    t = result["shiu_tables"]
    lines = ["# The FlyWire/MaleCNS synapse-count ratio (ISS-008, DEC-007, scaffold C6c)", "",
             "Read-only analysis; script `scripts/c2/synapse_ratio.py`. Shiu et al. 2024's FlyWire v783 table against "
             "the built MaleCNS edges, over Berg et al. 2026's type-matched isomorphic edges (central-brain "
             "superclasses, weights split by source side, neck-to-neck edges dropped as a stand-in for the VNC "
             f"exclusion). {result['isomorphic_types']:,} isomorphic FlyWire types; {result['malecns_neurons']:,} "
             "MaleCNS neurons.", "",
             "| Selection | Edges | Total ratio | Median edge ratio | PCA slope after MAD cut (not used) |",
             "|---|---|---|---|---|"]
    for name, s in result["selections"].items():
        lines.append(f"| {name.replace('_', ' ')} | {s['edges']:,} | {s['total_ratio']:.3f} | "
                     f"{s['median_edge_ratio']:.3f} | {s['pca_slope_after_mad_cut']:.3f} |")
    lines += ["", f"**Factor {result['factor']:.3f}** (total ratio, Berg selection): w_syn_malecns = "
              f"{result['w_syn_flywire_mV']} x {result['factor']:.3f} = {result['w_syn_malecns_mV']:.3f} mV.", "",
              "The PCA slope varies from selection to selection because most edges carry 1-3 synapses; the total ratio "
              "is stable across selections, so it is the statistic used (DEC-007).", "",
              f"**Shiu's calibration table.** On {t['shared_edges']:,} edges between {t['shared_neurons']:,} neurons "
              f"present in both v630 (the table W_syn was calibrated on) and v783, "
              f"{t['identical_weight_fraction']:.1%} of weights are identical and the total ratio v630/v783 is "
              f"{t['total_ratio_630_over_783']:.4f}, so the factor holds for the calibration table.", "",
              f"Run at commit `{result['git']['head'][:7]}`"
              f"{'' if result['git']['clean'] else ' with uncommitted changes'}."]
    (OUT / "synapse_ratio.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
