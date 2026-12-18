"""experiments/ladder/PREREGISTERED.yaml pins the pre-registered documents that runner.freeze can't (it freezes
experiment files and the split): the outcome tables, the vision items and the discrimination items (DEC-026, DEC-028,
DEC-037). Any later edit fails here unless the digest is changed too, which shows in git."""
import hashlib

import pytest
import yaml

from flytrap.core import runner

PRE = runner.EXPERIMENTS / "ladder" / "PREREGISTERED.yaml"
DOCUMENTS = ("outcomes.md", "vision_items.yaml", "discrimination_da.yaml")

pytestmark = pytest.mark.skipif(not PRE.exists(), reason="not pre-registered yet")


def test_each_preregistered_document_is_unchanged():
    pinned = yaml.safe_load(PRE.read_text(encoding="utf-8"))
    assert set(pinned) == set(DOCUMENTS)
    for name, digest in pinned.items():
        assert hashlib.sha256((PRE.parent / name).read_bytes()).hexdigest() == digest, f"{name} changed after freezing"
