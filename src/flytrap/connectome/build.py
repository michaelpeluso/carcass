"""Build the model's neuron and edge tables from the pinned MaleCNS v1.0 bulk files.

Outputs in CONNECTOME:
  neurons.parquet  one row per included neuron; ``idx`` is its row in the model
  edges.parquet    pre_idx, post_idx, weight (synapse count) between included neurons
  build_report.json

Inclusion (scaffolds.yaml choices.neuron_inclusion): status == Traced OR type annotated.
Sign (scaffold B1, D1b; params signs.rule): from the MaleCNS consensus transmitter (cell-type pooled,
overridden by experimental ground truth; [2]'s recommended property) when it names an inhibitory
or excitatory transmitter. Otherwise, or with signs.rule = vote, D1 as in [1]: a neuron is
inhibitory iff more than half of its presynaptic sites have an inhibitory top prediction.
``sign_vote`` keeps D1's value and ``sign_source`` records which rule set each sign.
Scaffold B3: neurons whose MaleCNS *consensus* transmitter is in ``no_fast_transmission_nts`` are
flagged ``fast=False`` and carry no fast synaptic output in the engines. The consensus label is used,
not the per-synapse vote, because per-synapse predictions call every Kenyon cell dopaminergic
(~80% of KC sites), while KCs are cholinergic; the vote would disconnect the mushroom body.

The report records the ledger values the tables were built from (``inputs``). ``load`` refuses tables
built under different sign or inclusion values, so a ledger change can't silently leave old signs.
"""
import json

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.ipc as ipc

from flytrap.core import params
from flytrap.core.config import CONNECTOME, RAW
from flytrap.connectome.download import FILES, PROVENANCE, verify

NTS = ("acetylcholine", "dopamine", "gaba", "glutamate", "histamine", "octopamine", "serotonin")
NEURONS = CONNECTOME / "neurons.parquet"
EDGES = CONNECTOME / "edges.parquet"
REPORT = CONNECTOME / "build_report.json"
LEDGER_PREFIXES = ("signs.", "inclusion.")


class StaleBuild(RuntimeError):
    """The built tables don't match the current ledger; rebuild them."""


def ledger_inputs() -> dict:
    """The ledger values the build depends on: every signs.* and inclusion.* entry."""
    return {name: entry["value"] for name, entry in params.entries() if name.startswith(LEDGER_PREFIXES)}


def check_inputs(report: dict, raw_md5: dict | None = None) -> None:
    """Raise StaleBuild unless the report was built from the current ledger values and, when ``raw_md5`` (the
    current provenance checksums) is given, from the currently pinned raw files."""
    rebuild = "rebuild with `python -m flytrap.connectome.build`"
    recorded = report.get("inputs", {}).get("ledger")
    if recorded is None:
        raise StaleBuild(f"{REPORT.name} records no build inputs; {rebuild}")
    current = ledger_inputs()
    changed = sorted(k for k in set(recorded) | set(current) if recorded.get(k) != current.get(k))
    if changed:
        raise StaleBuild(f"ledger changed since the build ({', '.join(changed)}); {rebuild}")
    if raw_md5 is not None:
        built = report["inputs"].get("raw_md5", {})
        repinned = sorted(k for k in set(built) | set(raw_md5) if built.get(k) != raw_md5.get(k))
        if repinned:
            raise StaleBuild(f"raw files re-pinned since the build ({', '.join(repinned)}); {rebuild}")


def _pinned_md5() -> dict:
    return {k: v["md5"] for k, v in json.loads(PROVENANCE.read_text())["files"].items()}


ANNOTATION_COLS = ["bodyId", "type", "instance", "class", "superclass", "subclass", "status",
                   "somaSide", "rootSide", "flywireType", "receptorType", "entryNerve"]


def _batches(key: str):
    with pa.memory_map(str(RAW / FILES[key])) as src:
        reader = ipc.open_file(src)
        for i in range(reader.num_record_batches):
            yield reader.get_batch(i)


INCLUSION_RULE = "status == Traced OR type annotated"     # what included_neurons applies


def check_inclusion_rule() -> None:
    """The ledger's inclusion.neuron_rule documents the rule; refuse a value the code doesn't implement."""
    if params.get("inclusion.neuron_rule") != INCLUSION_RULE:
        raise ValueError(f"inclusion.neuron_rule is {params.get('inclusion.neuron_rule')!r}, but build.py implements "
                         f"{INCLUSION_RULE!r}; change the code and the ledger together")


def included_neurons() -> pd.DataFrame:
    check_inclusion_rule()
    ann = pd.read_feather(RAW / FILES["annotations"], columns=ANNOTATION_COLS)
    keep = (ann["status"] == "Traced") | ann["type"].notna()
    out = ann[keep].sort_values("bodyId").reset_index(drop=True)
    out.insert(0, "idx", np.arange(len(out), dtype=np.int32))
    return out


def transmitter_counts(body_index: pd.Index) -> np.ndarray:
    """Per included neuron, count presynaptic sites by top transmitter prediction."""
    min_conf = params.get("signs.min_synapse_confidence")
    prob_cols = [f"nt_{nt}_prob" for nt in NTS]
    counts = np.zeros(len(body_index) * len(NTS), dtype=np.int64)
    for batch in _batches("tbar_nt"):
        conf = batch.column("conf").to_numpy(zero_copy_only=False)
        body = batch.column("body").to_numpy()
        idx = body_index.get_indexer(body)
        ok = (conf >= min_conf) & (idx >= 0)
        if not ok.any():
            continue
        probs = np.column_stack([batch.column(c).to_numpy(zero_copy_only=False)[ok]
                                 for c in prob_cols])
        top = probs.argmax(axis=1)
        counts += np.bincount(idx[ok] * len(NTS) + top, minlength=counts.size)
    return counts.reshape(len(body_index), len(NTS))


def assign_signs(counts: np.ndarray, consensus_nt: pd.Series) -> pd.DataFrame:
    inhibitory = [NTS.index(nt) for nt in params.get("signs.inhibitory_nts")]
    threshold = params.get("signs.inhibitory_fraction_threshold")
    n_sites = counts.sum(axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        frac_inh = np.where(n_sites > 0, counts[:, inhibitory].sum(axis=1) / n_sites, np.nan)
    vote = counts.argmax(axis=1)
    sign_vote = np.where(n_sites == 0, 0, np.where(frac_inh > threshold, -1, 1)).astype(np.int8)
    consensus = consensus_nt.to_numpy()
    sign, source = sign_vote.copy(), np.full(len(sign_vote), "vote", dtype=object)
    if params.get("signs.rule") == "consensus_first":
        cons_inh = np.isin(consensus, params.get("signs.inhibitory_nts"))
        cons_exc = np.isin(consensus, params.get("signs.consensus_excitatory_nts"))
        use = (cons_inh | cons_exc) & (n_sites > 0)
        sign[use] = np.where(cons_inh[use], -1, 1)
        source[use] = "consensus"
    df = pd.DataFrame(counts, columns=[f"nt_{nt}" for nt in NTS])
    df["n_pre_sites"] = n_sites
    df["frac_inhibitory"] = frac_inh
    df["nt_vote"] = np.where(n_sites > 0, np.array(NTS, dtype=object)[vote], None)
    df["sign"] = sign
    df["sign_vote"] = sign_vote
    df["sign_source"] = source
    df["consensus_nt"] = consensus
    df["fast"] = ~df["consensus_nt"].isin(params.get("signs.no_fast_transmission_nts")).to_numpy()
    return df


def sign_changes(neurons: pd.DataFrame) -> dict:
    """How the active sign rule differs from D1's per-neuron vote (for build_report.json)."""
    active = neurons["fast"] & (neurons["sign_vote"] != 0)
    changed = active & (neurons["sign"] != neurons["sign_vote"])

    def mixed(col):
        d = neurons.loc[active & neurons["type"].notna(), ["type", col]]
        per_type = d.groupby("type")[col].nunique()
        return {"types": int((per_type > 1).sum()),
                "neurons": int(d["type"].isin(per_type[per_type > 1].index).sum())}

    return {"sign_changes_vs_vote": int(changed.sum()),
            "sign_changes_by_class": neurons.loc[changed, "class"].value_counts().head(20).to_dict(),
            "sign_changes_by_type": neurons.loc[changed, "type"].value_counts().head(30).to_dict(),
            "mixed_sign_types_vote": mixed("sign_vote"), "mixed_sign_types_active_rule": mixed("sign")}


def build_edges(body_index: pd.Index, candidate_index: pd.Index) -> tuple[pd.DataFrame, dict]:
    pre_parts, post_parts, w_parts = [], [], []
    totals = {"weight_all": 0, "weight_candidates": 0, "weight_kept": 0,
              "edges_all": 0, "edges_kept": 0}
    for batch in _batches("weights"):
        pre = batch.column("body_pre").to_numpy()
        post = batch.column("body_post").to_numpy()
        w = batch.column("weight").to_numpy()
        pi, qi = body_index.get_indexer(pre), body_index.get_indexer(post)
        cand = (candidate_index.get_indexer(pre) >= 0) & (candidate_index.get_indexer(post) >= 0)
        keep = (pi >= 0) & (qi >= 0)
        totals["weight_all"] += int(w.sum())
        totals["weight_candidates"] += int(w[cand].sum())
        totals["weight_kept"] += int(w[keep].sum())
        totals["edges_all"] += len(w)
        totals["edges_kept"] += int(keep.sum())
        pre_parts.append(pi[keep].astype(np.int32))
        post_parts.append(qi[keep].astype(np.int32))
        w_parts.append(w[keep].astype(np.int32))
    edges = pd.DataFrame({"pre_idx": np.concatenate(pre_parts),
                          "post_idx": np.concatenate(post_parts),
                          "weight": np.concatenate(w_parts)})
    return edges, totals


def build() -> dict:
    verify()
    neurons = included_neurons()
    body_index = pd.Index(neurons["bodyId"].to_numpy())
    consensus = pd.read_feather(RAW / FILES["neurotransmitters"], columns=["body", "consensus_nt"])
    consensus_nt = neurons["bodyId"].map(consensus.set_index("body")["consensus_nt"])
    signs = assign_signs(transmitter_counts(body_index), consensus_nt)
    neurons = pd.concat([neurons, signs], axis=1)

    ann = pd.read_feather(RAW / FILES["annotations"], columns=["bodyId", "status"])
    candidates = pd.Index(ann.loc[~ann["status"].isin(["Glia", "Unimportant"]), "bodyId"])
    edges, totals = build_edges(body_index, candidates)
    CONNECTOME.mkdir(parents=True, exist_ok=True)
    neurons.to_parquet(NEURONS, index=False)
    edges.to_parquet(EDGES, index=False)

    report = {
        "inputs": {"ledger": ledger_inputs(), "raw_md5": _pinned_md5()},
        "n_neurons": len(neurons),
        "n_self_edges": int((edges["pre_idx"] == edges["post_idx"]).sum()),
        "n_by_status": neurons["status"].value_counts(dropna=False).to_dict(),
        "n_typed_without_traced_status": int((neurons["status"] != "Traced").sum()),
        **totals,
        "frac_weight_kept_of_candidates": totals["weight_kept"] / totals["weight_candidates"],
        "frac_weight_kept_of_all": totals["weight_kept"] / totals["weight_all"],
        "sign_counts": {str(k): int(v) for k, v in neurons["sign"].value_counts().items()},
        "no_fast_neurons": int((~neurons["fast"]).sum()),
        "no_fast_types": neurons.loc[~neurons["fast"], "type"].value_counts().head(15).to_dict(),
        "kc_nt_vote": neurons.loc[neurons["type"].str.startswith("KC", na=False), "nt_vote"]
                        .value_counts().to_dict(),
        "nt_vote_counts": neurons["nt_vote"].value_counts(dropna=False).to_dict(),
        "sign_by_consensus_nt": (neurons.groupby(["consensus_nt", "sign"], dropna=False).size()
                                 .unstack(fill_value=0).to_dict(orient="index")),
        "sign_rule": params.get("signs.rule"),
        "sign_source_counts": neurons["sign_source"].value_counts().to_dict(),
        **sign_changes(neurons),
    }
    REPORT.write_text(json.dumps(report, indent=2, default=str))
    return report


def load() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load the built tables, after verifying the pinned raw files and that the build used the current ledger."""
    verify()
    check_inputs(json.loads(REPORT.read_text()), raw_md5=_pinned_md5())
    return pd.read_parquet(NEURONS), pd.read_parquet(EDGES)


if __name__ == "__main__":
    print(json.dumps(build(), indent=2, default=str))
