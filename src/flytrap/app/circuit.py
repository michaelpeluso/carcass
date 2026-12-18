"""The Circuit map page's reachability table (DEC-047): for each pheromone cue group and each courtship target, the
3-hop input fraction, its signed value and its percentile against 100 random same-size sensory groups, as Phase 0.3
saved them (scripts/c0/reachability.py, results/c0/reachability.json). Read only; nothing is recomputed here."""
import json

from flytrap.core.config import RESULTS

REACHABILITY = RESULTS / "c0" / "reachability.json"


def reachability() -> dict:
    """{hops, n_null, noise_threshold, rows}: one row per edge set x source x target, at the last hop saved."""
    raw = json.loads(REACHABILITY.read_text(encoding="utf-8"))
    rows = []
    for edges, sources in raw["results"].items():
        for source, entry in sources.items():
            for target, hops in entry["targets"].items():
                last = hops[-1]
                rows.append({"edges": edges, "source": source, "n_source": entry["n_source"], "target": target,
                             "hop": last["hop"], "input_fraction": last["input_fraction"], "signed": last["signed"],
                             "null_mean": last["null_mean"], "percentile": last["percentile_vs_null"]})
    return {"hops": raw["hops"], "n_null": raw["n_null"], "noise_threshold": raw["noise_threshold"], "rows": rows}
