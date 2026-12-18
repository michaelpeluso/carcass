"""The registered conditions. Each is the baseline plus one change, with its source.

- baseline: the wiring-alone model (DEC-002).
- lesion:<population>: the population's outgoing synapses removed (Shiu et al. 2024's silencing), each copying a
  loss-of-function study (scaffold C9).
- shuffled_wiring: connection weights permuted across all edges, keeping the weight distribution and every
  neuron's sign (Shiu et al. 2024's shuffled-weight control); the value is the shuffle seed.
- edge_gain:mal->p1: the inhibitory mAL-to-P1 synaptic weight scaled by the dopamine gain (scaffold C4, Zhang et
  al. 2018). All 98 mAL neurons are inhibitory in the built tables.
- sign_excitatory:f_cells_fore+vab3: female-pheromone neurons and vAB3 made excitatory (scaffold C5).
- sign_excitatory:f_cells_fore+an09b017: the same, with vAB3 read as the whole AN09B017 type (a-g, 14 cells) that
  Sturner et al. 2025 and Rubin et al. 2026 match to vAB3, not only MaleCNS's vAB3 synonym (e, f, g) (C5a, DEC-044).
- edge_gain_exc:cva_bypass: one gain on the excitatory AL-AST1 -> pIP-e, DC1 -> pIP-e and lvPN -> pC1x_c synapses,
  the cVA routes around P1 (ISS-011; DEC-034, DEC-035), fitted on CAL-OR67D-FEMALE-DA (DEC-039; the cVA fit items
  F1-F5 pass or can't tell at every gain); edge_gain:lc1->p1: one gain on the inhibitory LC1 -> P1 synapses, fitted
  on Clowney et al. 2015 Fig. 6H, used only if F5 fails (it passes, so unused).
- weight_scale: every recurrent edge weight rescaled from the baseline's MaleCNS weight (scaffold C6, DEC-007) to
  the given weight, e.g. Shiu et al.'s FlyWire 0.275 mV for DEC-007's comparison run; the Poisson input weight is
  unchanged, which is equivalent while the driven neurons fire at their requested rate (C6b): true within a few
  percent of the MN9 check's sugar neurons at both weights, not of driven neurons under strong inhibition (ISS-016).
- lesion:octopamine: octopamine loss (scaffold C12, DEC-025, Certel et al. 2007): every neuron whose consensus
  transmitter is octopamine silenced by the lesion rule (outgoing synapses removed). A crude copy: the model gives
  these neurons fast synapses signed by their vote (B1), so this removes those, not a modulator.
- transmitter_gain:gaba: the ethanol-like state (scaffold C13, DEC-025; a declared sweep, never scored as
  validation): the outgoing weights of every inhibitory neuron whose transmitter is GABA (MaleCNS consensus, else the
  per-neuron vote where the consensus is unclear or missing) scaled by one of the ledger's gain points
  (ethanol.gaba_gain_points). Never called intoxication.
- gap_junctions:antennal_lobe: ladder rung M1 (scaffold C11, DEC-021): the antennal lobe's electrical synapses
  added and the chemical eLN-to-uniglomerular-PN synapses they replace removed (connectome.gap_junctions). Value 0
  (default) solves the conductances to the passive coupling measurements, 1 to the top of each sweep.
"""
import numpy as np

from flytrap.conditions import Applied, Condition, register
from flytrap.connectome import gap_junctions, populations
from flytrap.core import params

LESION_TARGETS = ("p1", "mal", "or67d_orn", "gr32a_grn")     # DEC-002
NO_SILENCING = np.array([], dtype=np.int64)


def _baseline(neurons, edges, value):
    return Applied(neurons, edges, NO_SILENCING)


def _lesion(population):
    def transform(neurons, edges, value):
        idx = populations.indices(population)
        return Applied(neurons, edges, idx, {"silenced": population, "n_silenced": len(idx)})
    return transform


def _shuffled(neurons, edges, seed):
    if seed is None:
        raise ValueError("shuffled_wiring needs a seed as its value")
    rng = np.random.default_rng(seed)
    edges["weight"] = rng.permutation(edges["weight"].to_numpy())
    return Applied(neurons, edges, NO_SILENCING, {"shuffle_seed": seed})


def _edge_gain(pre, post):
    """Scales the inhibitory synapses from pre to post (C4a: the gain is on mAL-to-P1 inhibition)."""
    def transform(neurons, edges, gain):
        inhibitory = neurons.loc[neurons["sign"] < 0, "idx"]
        source = np.intersect1d(populations.indices(pre), inhibitory)
        mask = edges["pre_idx"].isin(source) & edges["post_idx"].isin(populations.indices(post))
        if not mask.any():
            raise ValueError(f"no inhibitory edge from {pre} to {post}; the gain would change nothing")
        edges["weight"] = edges["weight"].astype(float)
        edges.loc[mask, "weight"] = edges.loc[mask, "weight"] * gain
        return Applied(neurons, edges, NO_SILENCING, {"gain": gain, "edges_changed": int(mask.sum())})
    return transform


def _edge_gain_excitatory(pairs):
    """Scales the excitatory synapses of every (pre, post) population pair by one gain (DEC-034: a type-level change
    on steps no study measures, fitted toward documented fly results). Raises if a pair has no excitatory edge."""
    def transform(neurons, edges, gain):
        excitatory = neurons.loc[neurons["sign"] > 0, "idx"]
        edges["weight"] = edges["weight"].astype(float)
        changed = {}
        for pre, post in pairs:
            source = np.intersect1d(populations.indices(pre), excitatory)
            mask = edges["pre_idx"].isin(source) & edges["post_idx"].isin(populations.indices(post))
            if not mask.any():
                raise ValueError(f"no excitatory edge from {pre} to {post}; the gain would change nothing there")
            edges.loc[mask, "weight"] = edges.loc[mask, "weight"] * gain
            changed[f"{pre}->{post}"] = int(mask.sum())
        return Applied(neurons, edges, NO_SILENCING, {"gain": gain, "edges_changed": changed})
    return transform


def _sign_excitatory(names):
    def transform(neurons, edges, value):
        idx = np.concatenate([populations.indices(n) for n in names])
        neurons.loc[neurons["idx"].isin(idx), "sign"] = 1
        return Applied(neurons, edges, NO_SILENCING, {"made_excitatory": list(names), "n_neurons": len(idx)})
    return transform


def _weight_scale(neurons, edges, w_syn):
    if w_syn is None:
        raise ValueError("weight_scale needs a weight (mV) as its value; the baseline already uses the MaleCNS weight")
    factor = w_syn / params.get("malecns_calibration.w_syn_malecns")
    edges["weight"] = edges["weight"] * factor
    return Applied(neurons, edges, NO_SILENCING, {"w_syn": w_syn, "factor": factor})


def _gap_junctions(neurons, edges, value):
    value = 0 if value is None else value
    pairs = gap_junctions.pairs(neurons, edges)
    k = gap_junctions.solve(pairs, gap_junctions.targets(value))
    removed = edges[pairs.removed]
    log = {"value": value, "k": k, "pairs": {c: len(pairs.of(c)) for c in gap_junctions.CLASSES},
           "synapses_removed": int(removed["weight"].sum()), "connections_removed": len(removed)}
    return Applied(neurons, edges[~pairs.removed].reset_index(drop=True), NO_SILENCING, log,
                   gap=gap_junctions.table(pairs, k))


def _transmitter(neurons):
    """Each neuron's transmitter: the MaleCNS consensus, else the per-neuron vote where the consensus is unclear or
    missing (as scaffold B1 reads them). An octopaminergic neuron stays octopaminergic though its sign comes from the
    vote."""
    known = neurons["consensus_nt"].notna() & (neurons["consensus_nt"] != "unclear")
    return neurons["consensus_nt"].where(known, neurons["nt_vote"])


def _octopamine_loss(neurons, edges, value):
    idx = neurons.loc[neurons["consensus_nt"] == "octopamine", "idx"].to_numpy()
    return Applied(neurons, edges, idx, {"silenced": "consensus transmitter octopamine", "n_silenced": len(idx)})


def _gaba_gain(neurons, edges, gain):
    points = params.get("ethanol.gaba_gain_points")
    if gain not in points:
        raise ValueError(f"the GABA gain must be one of ethanol.gaba_gain_points {points}; got {gain!r}")
    gaba = neurons.loc[(neurons["sign"] < 0) & (_transmitter(neurons) == "gaba"), "idx"]
    mask = edges["pre_idx"].isin(gaba)
    edges["weight"] = edges["weight"].astype(float)
    edges.loc[mask, "weight"] = edges.loc[mask, "weight"] * gain
    return Applied(neurons, edges, NO_SILENCING, {"gain": gain, "n_neurons": len(gaba),
                                                  "edges_changed": int(mask.sum()),
                                                  "synapses_scaled": int(edges.loc[mask, "weight"].sum() / gain)})


register(Condition("baseline", "DEC-002", _baseline))
for _pop in LESION_TARGETS:
    register(Condition(f"lesion:{_pop}", "C9; Shiu et al. 2024 (silencing)", _lesion(_pop)))
register(Condition("lesion:antenna", "C9b; DEC-045; Clowney et al. 2015 Fig. 5D-F (antennaectomy); "
                   "Shiu et al. 2024 (silencing)", _lesion("antenna")))
register(Condition("shuffled_wiring", "Shiu et al. 2024 (shuffled weights)", _shuffled))
register(Condition("edge_gain:mal->p1", "C4; Zhang et al. 2018", _edge_gain("mal", "p1"),
                   ledger_value="dopamine.inhibition_gain"))
register(Condition("edge_gain_exc:cva_bypass", "DEC-034; Taisz et al. 2023 Fig. 1H-I, 1L; Clowney et al. 2015 Fig. 6H "
                   "(fitted toward behaviour, not measured)",
                   _edge_gain_excitatory([("al_ast1", "pip_e_song"), ("dc1_cva", "pip_e_song"), ("lvpn", "pc1x_c")]),
                   ledger_value="cva_fit.bypass_gain"))
register(Condition("edge_gain:lc1->p1", "DEC-034; Clowney et al. 2015 Fig. 6H (fitted, not measured)",
                   _edge_gain("lc1", "p1"), ledger_value="cva_fit.lc1_gain"))
register(Condition("sign_excitatory:f_cells_fore+vab3", "C5; Kallman et al. 2015; Clowney et al. 2015",
                   _sign_excitatory(("f_cells_fore", "vab3"))))
register(Condition("sign_excitatory:f_cells_fore+an09b017",
                   "C5a; DEC-044; Kallman et al. 2015; Clowney et al. 2015; Sturner et al. 2025; Rubin et al. 2026",
                   _sign_excitatory(("f_cells_fore", "an09b017"))))
register(Condition("weight_scale", "C6; DEC-007; Shiu et al. 2024 (calibration)", _weight_scale))
register(Condition("lesion:octopamine", "C12; Certel et al. 2007", _octopamine_loss))
register(Condition("transmitter_gain:gaba", "C13; DEC-025; Lee et al. 2008 (behaviour compared, not copied)",
                   _gaba_gain))
register(Condition("gap_junctions:antennal_lobe", "C11; Yaksi & Wilson 2010; Huang et al. 2010", _gap_junctions))
