"""neuPrint helpers for exploration and spot-checks only. The model never reads from here."""
import json
import re

from neuprint import Client

from flytrap.core.config import NEUPRINT_DATASET, NEUPRINT_SERVER, NEUPRINT_TOKEN

# Same inclusion rule as build.py, in Cypher.
INCLUDED = "(n.status = 'Traced' OR n.type IS NOT NULL)"


def client() -> Client:
    if not NEUPRINT_TOKEN:
        raise RuntimeError("NEUPRINT_APPLICATION_CREDENTIALS is not set (see .env.example)")
    return Client(NEUPRINT_SERVER, dataset=NEUPRINT_DATASET, token=NEUPRINT_TOKEN)


def _cypher_where(sel: dict) -> str:
    parts = [INCLUDED]
    for key, prop in (("type", "type"), ("class", "class"), ("superclass", "superclass"),
                      ("flywireType", "flywireType")):
        if key in sel:
            vals = sel[key] if isinstance(sel[key], list) else [sel[key]]
            parts.append(f"n.{prop} IN {json.dumps(vals)}")
    for key, prop in (("type_regex", "type"), ("flywireType_regex", "flywireType")):
        if key in sel:
            # pandas str.contains is a search; Cypher =~ is a full match
            pattern = sel[key] if sel[key].startswith("^") else ".*" + sel[key]
            pattern = pattern if pattern.endswith("$") else pattern + ".*"
            parts.append(f"n.{prop} =~ {json.dumps(re.sub(r'^\^', '', pattern))}")
    if "entry_nerve_prefix" in sel:
        parts.append(f"n.entryNerve STARTS WITH {json.dumps(sel['entry_nerve_prefix'])}")
    return " AND ".join(parts)


def count(c: Client, sel: dict) -> int:
    q = f"MATCH (n:Neuron) WHERE {_cypher_where(sel)} RETURN count(n) AS n"
    return int(c.fetch_custom(q)["n"].iloc[0])
