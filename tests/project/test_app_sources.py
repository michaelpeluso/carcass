"""app/src/sources.ts cites only what the project lists (DEC-047; 2026-11-27: every technical item links its
source): every paper key is in ledger/literature.yaml with a DOI, every ledger name is in params.yaml, every saved
result file exists, and every claim says where it was checked."""
import re

from flytrap.app import mind
from flytrap.core import literature, params
from flytrap.core.config import RESULTS, ROOT

SOURCES = (ROOT / "app" / "src" / "sources.ts").read_text(encoding="utf-8")


def test_paper_keys_are_catalogued_with_a_doi():
    papers = literature.papers()
    for key in set(re.findall(r"paper: '([^']+)'", SOURCES)):
        assert key in papers, f"{key} is not in literature.yaml"
        assert papers[key].get("doi"), f"{key} has no DOI"


def test_ledger_names_exist():
    names = {name for name, _ in params.entries()}
    for name in set(re.findall(r"ledger: '([^']+)'", SOURCES)):
        assert name in names, f"{name} is not in params.yaml"


def test_result_files_exist():
    """A result ref names a saved ladder or vision folder, or one of the Mind page's summary files (mind.SUMMARIES)."""
    roots = (RESULTS / "c2" / "ladder_f1", RESULTS / "vision")
    for file in set(re.findall(r"result: '([^']+)'", SOURCES)):
        if file in mind.SUMMARIES:
            assert mind.SUMMARIES[file].exists(), file
        else:
            assert any((root / file / "results.parquet").exists() for root in roots), file


def test_every_claim_says_where_it_was_checked():
    claims = re.search(r"export const CLAIMS: Claim\[\] = \[(.*?)\n\]", SOURCES, re.S).group(1)
    entries = re.findall(r"\{ id: '([^']+)'.*?where: '([^']*)', checked: '([^']*)'", claims, re.S)
    assert entries
    for cid, where, checked in entries:
        assert where.strip(), f"{cid} has no where"
        assert checked == "not checked" or re.match(r"\d{4}-\d{2}-\d{2}$", checked), cid


def test_claim_ids_are_unique():
    claims = re.search(r"export const CLAIMS: Claim\[\] = \[(.*?)\n\]", SOURCES, re.S).group(1)
    ids = re.findall(r"\{ id: '([^']+)'", claims)
    assert len(ids) == len(set(ids)), sorted({i for i in ids if ids.count(i) > 1})
