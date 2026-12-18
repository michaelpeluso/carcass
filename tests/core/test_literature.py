"""The literature catalogue: complete paper entries, every [n] resolvable, pinned data checksums, clear failures."""
import hashlib
import re
import subprocess

import pytest

from flytrap.core import literature
from flytrap.core.config import PAPERS, ROOT


def test_registry_entries_are_complete():
    for key, e in literature.registry().items():
        for field in ("paper", "doi", "path", "sha256", "provides"):
            assert e.get(field), f"{key}: missing {field}"
        assert len(e["sha256"]) == 64 and set(e["sha256"]) <= set("0123456789abcdef"), key
        assert e["paper"] in literature.papers(), f"{key}: paper {e['paper']!r} is not in the catalogue"


def test_paper_entries_are_complete():
    for key, p in literature.papers().items():
        for field in ("citation", "access", "summary", "used_for"):
            assert p.get(field), f"{key}: missing {field}"
        assert "doi" in p and "file" in p, f"{key}: doi and file must be present (null allowed)"


def test_refs_are_unique_and_resolve():
    refs = [p["ref"] for p in literature.papers().values() if "ref" in p]
    assert len(refs) == len(set(refs))
    assert literature.by_ref(1) == "shiu2024"
    with pytest.raises(KeyError):
        literature.by_ref(999)


def test_every_numbered_citation_in_code_and_ledger_has_a_paper():
    files = subprocess.run(["git", "ls-files", "src", "ledger", "scripts"], cwd=ROOT, capture_output=True,
                           text=True, check=True).stdout.split()
    cited = set()
    for name in files:
        if name.endswith((".py", ".yaml", ".md")):
            text = (ROOT / name).read_text(encoding="utf-8")
            cited |= {int(n) for n in re.findall(r"(?<![\w\])])\[(\d{1,2})\](?![\w(])", text)}   # not x[0]
    for n in sorted(cited):
        literature.by_ref(n)


@pytest.mark.skipif(not PAPERS.exists(), reason="docs/papers/ is a local library (git-ignored)")
def test_every_held_paper_file_exists():
    missing = [f"{k}: {p['file']}" for k, p in literature.papers().items() if p["file"] and not (PAPERS / p["file"]).is_file()]
    assert not missing, missing


@pytest.fixture
def fake_registry(monkeypatch, tmp_path):
    content = b"supplementary table"
    entry = {"paper": "demo_paper", "doi": "10.0/x", "path": "paper/table.xlsx",
             "sha256": hashlib.sha256(content).hexdigest(), "provides": "a table"}
    monkeypatch.setattr(literature, "registry", lambda: {"demo": entry})
    monkeypatch.setattr(literature, "PAPERS", tmp_path)
    return tmp_path, content


def test_missing_file_names_the_paper(fake_registry):
    assert not literature.available("demo")
    with pytest.raises(literature.MissingLiterature, match=r"10\.0/x"):
        literature.path("demo")


def test_changed_file_is_refused(fake_registry):
    root, _ = fake_registry
    (root / "paper").mkdir()
    (root / "paper" / "table.xlsx").write_bytes(b"edited table")
    with pytest.raises(literature.ChangedLiterature, match="checksum"):
        literature.path("demo")


def test_pinned_file_is_returned(fake_registry):
    root, content = fake_registry
    (root / "paper").mkdir()
    (root / "paper" / "table.xlsx").write_bytes(content)
    assert literature.path("demo") == root / "paper" / "table.xlsx"


def test_data_root_resolves_under_the_data_folder(fake_registry, monkeypatch, tmp_path):
    _, content = fake_registry
    data = tmp_path / "data"
    (data / "paper").mkdir(parents=True)
    (data / "paper" / "table.xlsx").write_bytes(content)
    entry = {**literature.registry()["demo"], "root": "data"}
    monkeypatch.setattr(literature, "registry", lambda: {"demo": entry})
    monkeypatch.setattr(literature, "DATA", data)
    assert literature.available("demo")
    assert literature.path("demo") == data / "paper" / "table.xlsx"


def test_unknown_root_is_refused(fake_registry, monkeypatch):
    entry = {**literature.registry()["demo"], "root": "elsewhere"}
    monkeypatch.setattr(literature, "registry", lambda: {"demo": entry})
    with pytest.raises(ValueError, match="root"):
        literature.path("demo")


def test_unregistered_key_fails():
    with pytest.raises(KeyError):
        literature.entry("not-a-registered-file")


def test_duplicate_registry_key_is_refused(monkeypatch, tmp_path):
    reg = tmp_path / "literature.yaml"
    reg.write_text("files:\n  a: {path: x}\n  a: {path: y}\n", encoding="utf-8")
    monkeypatch.setattr(literature, "REGISTRY", reg)
    literature.catalogue.cache_clear()
    with pytest.raises(ValueError, match="duplicate key 'a'"):
        literature.registry()
    monkeypatch.undo()
    literature.catalogue.cache_clear()
