"""The ledger keeps its format and stays in step with the code.

params.yaml: one entry per line, every `{` in one column, fields in a fixed order with a short `desc`. Every ledger
name the code asks for exists, and every entry is read by code (or says it is documentation only).
"""
import re
from pathlib import Path

import yaml

from flytrap.core import params

ROOT = Path(__file__).resolve().parents[2]
LEDGER = ROOT / "ledger" / "params.yaml"
FIELDS = ("value", "sweep", "unit", "desc", "scaffold", "source", "note")
UNREAD_OK = ("documentation only", "read from Phase 2")   # notes that excuse an unread entry
ENTRY = re.compile(r"^  ([a-z0-9_]+):( +)\{(.*)\}$")
GROUP = re.compile(r"^[a-z0-9_]+:( +#.*)?$")


def _code_text() -> str:
    files = [*ROOT.glob("src/**/*.py"), *ROOT.glob("scripts/**/*.py")]
    return "\n".join(p.read_text(encoding="utf-8") for p in files)


def test_each_entry_is_one_aligned_line():
    columns = set()
    for n, line in enumerate(LEDGER.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        if line.startswith("  "):
            m = ENTRY.match(line)
            assert m, f"params.yaml:{n}: an entry must be one line '  key:  {{...}}'"
            columns.add(line.index("{"))
        else:
            assert GROUP.match(line), f"params.yaml:{n}: group header must be 'name:  # comment'"
    assert len(columns) == 1, f"every entry's '{{' must share one column; found columns {sorted(columns)}"


def test_fields_are_known_ordered_and_described():
    tree = yaml.safe_load(LEDGER.read_text(encoding="utf-8"))
    for group, entries in tree.items():
        for key, entry in entries.items():
            name, keys = f"{group}.{key}", list(entry)
            assert set(keys) <= set(FIELDS), f"{name}: unknown fields {set(keys) - set(FIELDS)}"
            assert keys == sorted(keys, key=FIELDS.index), f"{name}: field order must be {FIELDS}"
            desc = str(entry.get("desc") or "").strip()
            assert desc and len(desc.split()) <= 7, f"{name}: needs a short desc (at most 7 words)"


def test_every_ledger_name_the_code_asks_for_exists():
    code = _code_text()
    asked = set(re.findall(r"params\.(?:get|sweep|entry)\(\"([a-z0-9_]+\.[a-z0-9_]+)\"\)", code))
    asked |= set(re.findall(r"ledger_value=\"([a-z0-9_]+\.[a-z0-9_]+)\"", code))
    known = {name for name, _ in params.entries()}
    missing = sorted(asked - known - {"group.name"})   # group.name: the docstring example in core.params
    assert not missing, f"code reads ledger names with no entry: {missing}"


def test_every_entry_is_read_by_code_or_marked_documentation_only():
    code = _code_text()
    # groups read whole: by constructed names (f"profiles.{name}") or by prefix ("inclusion.")
    built = set(re.findall(r"f\"([a-z0-9_]+)\.\{", code)) | set(re.findall(r"\"([a-z0-9_]+)\.\"", code))
    unused = [name for name, entry in params.entries()
              if name not in code and name.split(".")[0] not in built and entry.get("note") not in UNREAD_OK]
    assert not unused, f"ledger entries no code reads (remove them, or set note to one of {UNREAD_OK}): {unused}"


FITTED = "fitted, not measured"
FITTED_ENTRIES = {"lif.w_syn", "courtship.cva_rate_sweep_hz", "dopamine.fitted_gain", "cva_fit.bypass_gain", "vision.gain_hz",
                  "malecns_calibration.w_syn_malecns"}


def test_fitted_values_are_labelled_at_the_start_of_their_note():
    # 2026-11-22: every number fitted toward fly results rather than measured is findable in the ledger
    tagged = {name for name, entry in params.entries() if FITTED in str(entry.get("note", ""))}
    assert FITTED_ENTRIES <= tagged, f"untagged fitted values: {sorted(FITTED_ENTRIES - tagged)}"
    for name, entry in params.entries():
        if name in tagged:
            assert str(entry["note"]).startswith(FITTED), f"{name}: the label must open the note"
