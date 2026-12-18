"""The antennal lobe's electrical synapses, which the connectome cannot record (scaffold C11, DEC-021, ENG-GAP-01).

Who couples (C11a, ``gap_junctions.pair_rule``):
- eLNs: the antennal-lobe local neurons MaleCNS labels cholinergic by experimental ground truth
  (``gap_junctions.eln_set``; Berg et al. 2026), read from the pinned per-body transmitter table;
- uniglomerular PNs: olfactory PNs whose type names one glomerulus that has receptor neurons
  (``<glomerulus>_<lineage>PN``; VM6 for ORN_VM6l/m/v);
- an eLN that makes or receives any synapse with a glomerulus's receptor neurons or uniglomerular PNs is coupled to
  every uniglomerular PN of that glomerulus; eLN pairs that share a glomerulus are coupled; uniglomerular PNs of one
  glomerulus are coupled.

How strongly: one symmetric ohmic conductance per class, k = g / g_leak (dimensionless), solved so that the coupled
network's mean pair coupling coefficient under Yaksi & Wilson 2010's protocol (steady-state voltage ratio after a
current step into one cell) equals the ledger's target. In a passive leaky cell with gap junctions the steady state
is (I + sum_c k_c L_c) dV = dI, with L_c the class's graph Laplacian, so the coefficient for a step into a and a
recording in b is M[b, a] / M[a, a] with M the inverse. eLN-PN is measured from the eLN to the PN, as Yaksi
injected; eLN-eLN and PN-PN pairs are averaged over both directions.

Which chemical synapses go (``gap_junctions.chemical_removed``): every chemical synapse onto a uniglomerular PN
from an eLN (``eln_to_uniglomerular_pn``, as frozen in the ladder's M1 and M2), or from every cholinergic ALLN
(``cholinergic_alln_to_uniglomerular_pn``, DEC-032's review): ground-truth acetylcholine, else the MaleCNS consensus,
else the per-neuron vote where the consensus is unclear or missing, as scaffold B1 reads them. Yaksi & Wilson 2010
found no chemical eLN-to-PN excitation, and a cell whose cholinergic label is wrong shouldn't excite PNs either; the
coupling stays on the eLN set, whose cells are experimentally cholinergic.
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd

from flytrap.connectome.download import FILES
from flytrap.core import params
from flytrap.core.config import RAW

CLASSES = ("eln_pn", "eln_eln", "pn_pn")
TARGETS = {"eln_pn": "gap_junctions.cc_eln_pn", "eln_eln": "gap_junctions.cc_eln_eln",
           "pn_pn": "gap_junctions.cc_pn_pn"}
PN_PATTERN = r"^([A-Za-z0-9]+)_[a-z]+PN$"
IMPLEMENTED = {"gap_junctions.eln_set": ["alln_ground_truth_acetylcholine"],
               "gap_junctions.pair_rule": ["glomerulus_overlap"],
               "gap_junctions.chemical_removed": [["eln_to_uniglomerular_pn"],
                                                  ["cholinergic_alln_to_uniglomerular_pn"]]}
REMOVE_ALL_CHOLINERGIC = ["cholinergic_alln_to_uniglomerular_pn"]
ACETYLCHOLINE = "acetylcholine"


@dataclass(frozen=True)
class Pairs:
    """Coupled pairs per class as (n, 2) arrays of neuron indices; eln_pn rows are (eLN, PN)."""
    eln_pn: np.ndarray
    eln_eln: np.ndarray
    pn_pn: np.ndarray
    removed: np.ndarray        # boolean mask over the edge table: chemical synapses replaced by the junctions

    def of(self, cls: str) -> np.ndarray:
        return getattr(self, cls)


def check_rules() -> None:
    """Refuse a ledger rule this module doesn't implement."""
    for name, values in IMPLEMENTED.items():
        if params.get(name) not in values:
            raise ValueError(f"{name} = {params.get(name)!r}; implemented: {values!r}")


def ground_truth_nt(neurons: pd.DataFrame) -> pd.Series:
    """Experimental ground-truth transmitter per neuron (lower case, '' where none), from the pinned raw table."""
    table = pd.read_feather(RAW / FILES["neurotransmitters"], columns=["body", "ground_truth"])
    gt = neurons["bodyId"].map(table.set_index("body")["ground_truth"])
    return gt.fillna("").astype(str).str.lower()


def eln_indices(neurons: pd.DataFrame, gt: pd.Series | None = None) -> np.ndarray:
    gt = ground_truth_nt(neurons) if gt is None else gt
    return neurons.loc[(neurons["class"] == "ALLN") & (gt == "acetylcholine"), "idx"].to_numpy()


def cholinergic_allns(neurons: pd.DataFrame, gt: pd.Series | None = None) -> np.ndarray:
    """Antennal-lobe local neurons whose transmitter is acetylcholine: ground truth where MaleCNS has it, else the
    consensus, else the per-neuron vote where the consensus is unclear or missing."""
    gt = ground_truth_nt(neurons) if gt is None else gt.set_axis(neurons.index)
    known = neurons["consensus_nt"].notna() & (neurons["consensus_nt"] != "unclear")
    predicted = neurons["consensus_nt"].where(known, neurons["nt_vote"])
    transmitter = gt.where(gt != "", predicted)
    return neurons.loc[(neurons["class"] == "ALLN") & (transmitter == ACETYLCHOLINE), "idx"].to_numpy()


def glomerulus_of_orns(neurons: pd.DataFrame) -> pd.Series:
    """Glomerulus of each olfactory receptor neuron, indexed by neuron index (VM6l/m/v -> VM6)."""
    types = neurons["type"].fillna("").astype(str)
    orn = types.str.startswith("ORN_")
    glom = types[orn].str.removeprefix("ORN_").where(~types[orn].str.startswith("ORN_VM6"), "VM6")
    return pd.Series(glom.to_numpy(), index=neurons.loc[orn, "idx"].to_numpy())


def uniglomerular_pns(neurons: pd.DataFrame) -> pd.Series:
    """Glomerulus of each olfactory uniglomerular PN, indexed by neuron index."""
    glomeruli = set(glomerulus_of_orns(neurons))
    named = neurons["type"].fillna("").astype(str).str.extract(PN_PATTERN, expand=False)
    keep = named.isin(glomeruli)
    return pd.Series(named[keep].to_numpy(), index=neurons.loc[keep, "idx"].to_numpy())


def pairs(neurons: pd.DataFrame, edges: pd.DataFrame, eln: np.ndarray | None = None,
          cholinergic: np.ndarray | None = None) -> Pairs:
    """``eln``, ``cholinergic``: the coupled eLNs and the cholinergic ALLNs (default: read from the tables)."""
    check_rules()
    eln = eln_indices(neurons) if eln is None else np.asarray(eln)
    if params.get("gap_junctions.chemical_removed") == REMOVE_ALL_CHOLINERGIC:
        source = cholinergic_allns(neurons) if cholinergic is None else np.asarray(cholinergic)
    else:
        source = eln
    upn = uniglomerular_pns(neurons)
    member = pd.concat([glomerulus_of_orns(neurons), upn])           # neuron index -> glomerulus
    pre, post = edges["pre_idx"].to_numpy(), edges["post_idx"].to_numpy()
    is_eln, is_member = np.isin(pre, eln), np.isin(post, member.index)
    out_ = np.isin(post, eln) & np.isin(pre, member.index)
    lns = np.concatenate([pre[is_eln & is_member], post[out_]])
    partners = np.concatenate([post[is_eln & is_member], pre[out_]])
    reach = pd.DataFrame({"ln": lns, "glom": member.loc[partners].to_numpy()}).drop_duplicates()
    pns = pd.DataFrame({"pn": upn.index, "glom": upn.to_numpy()})
    ep = reach.merge(pns, on="glom")[["ln", "pn"]].drop_duplicates().sort_values(["ln", "pn"]).to_numpy()
    shared = reach.merge(reach, on="glom")
    ee = shared.loc[shared["ln_x"] < shared["ln_y"], ["ln_x", "ln_y"]].drop_duplicates()
    sister = pns.merge(pns, on="glom")
    pp = sister.loc[sister["pn_x"] < sister["pn_y"], ["pn_x", "pn_y"]]
    removed = np.isin(pre, source) & np.isin(post, upn.index)
    return Pairs(eln_pn=ep.astype(np.int64), eln_eln=ee.sort_values(["ln_x", "ln_y"]).to_numpy().astype(np.int64),
                 pn_pn=pp.sort_values(["pn_x", "pn_y"]).to_numpy().astype(np.int64), removed=removed)


def _local(p: Pairs):
    nodes = np.unique(np.concatenate([p.of(c).ravel() for c in CLASSES]))
    pos = {c: np.searchsorted(nodes, p.of(c)) for c in CLASSES}
    return nodes, pos


def steady_state(k: dict, p: Pairs) -> tuple[np.ndarray, dict]:
    """M = (I + sum_c k_c L_c)^-1 over the coupled cells, and each pair's local positions."""
    nodes, pos = _local(p)
    a = np.eye(len(nodes))
    for c in CLASSES:
        i, j = pos[c][:, 0], pos[c][:, 1]
        np.add.at(a, (i, i), k[c])
        np.add.at(a, (j, j), k[c])
        np.add.at(a, (i, j), -k[c])
        np.add.at(a, (j, i), -k[c])
    return np.linalg.inv(a), pos


def coupling(m: np.ndarray, pos: dict) -> dict:
    """Mean pair coupling coefficient per class (step into the first cell, record the second)."""
    d = np.diag(m)
    out = {}
    for c in CLASSES:
        i, j = pos[c][:, 0], pos[c][:, 1]
        forward = m[j, i] / d[i]
        out[c] = float(forward.mean()) if c == "eln_pn" else float(np.concatenate([forward, m[i, j] / d[j]]).mean())
    return out


def targets(value: int) -> dict:
    """The ledger's target coefficients: value 0 the passive measurements, 1 the top of each sweep."""
    if value not in (0, 1):
        raise ValueError("gap-junction value is 0 (passive targets) or 1 (top of the sweep)")
    return {c: (params.get(n) if value == 0 else params.sweep(n)[1]) for c, n in TARGETS.items()}


def solve(p: Pairs, target: dict, tol: float = 1e-12, max_iter: int = 50) -> dict:
    """Conductances k per class whose mean coupling coefficients equal ``target`` (Newton, finite-difference
    Jacobian on log k so every k stays positive)."""
    def f(logk):
        m, pos = steady_state(dict(zip(CLASSES, np.exp(logk))), p)
        cc = coupling(m, pos)
        return np.array([cc[c] / target[c] - 1 for c in CLASSES])

    logk = np.log([target[c] / 2 for c in CLASSES])       # a pair alone: cc = k / (1 + k) ~ k
    for _ in range(max_iter):
        r = f(logk)
        if np.max(np.abs(r)) < tol:
            return dict(zip(CLASSES, np.exp(logk).tolist()))
        h = 1e-6
        jac = np.column_stack([(f(logk + h * e) - r) / h for e in np.eye(len(CLASSES))])
        logk = logk - np.linalg.solve(jac, r)
    raise RuntimeError(f"gap-junction solve did not converge (residual {np.max(np.abs(r)):.2e})")


def table(p: Pairs, k: dict) -> pd.DataFrame:
    """The gap table the engines take: each pair as two directed rows, I_gap[post] += k * (v[pre] - v[post])."""
    parts = []
    for c in CLASSES:
        a, b = p.of(c)[:, 0], p.of(c)[:, 1]
        parts.append(pd.DataFrame({"pre_idx": np.concatenate([a, b]), "post_idx": np.concatenate([b, a]),
                                   "k": k[c], "cls": c}))
    return pd.concat(parts, ignore_index=True)
