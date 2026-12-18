"""The literature catalogue (ledger/literature.yaml): papers, and pinned data files verified by checksum.

``papers()`` is every paper the study draws on (citation, DOI, access, a summary in our own words and what uses
it); ``paper(key)`` looks one up and ``by_ref(n)`` resolves the ``[n]`` citations in code and ledger comments.

The data files themselves stay in docs/papers/ (the local library, git-ignored because of copyright), or in
data/ when the entry says ``root: data`` (downloaded datasets); the ledger records each file's paper, DOI, path
and SHA-256. Code reaches a file only through
``path(key)``, which checks the checksum, so a changed or replaced supplement cannot silently alter
results. A missing file raises ``MissingLiterature`` naming the paper to obtain; a changed one raises
``ChangedLiterature``. ``available`` only says the file is present; ``path`` is what verifies it.
"""
import hashlib
from functools import cache
from pathlib import Path

from flytrap.core import _yaml
from flytrap.core.config import DATA, LEDGER, PAPERS

REGISTRY = LEDGER / "literature.yaml"


class MissingLiterature(FileNotFoundError):
    """A registered literature file is not present in docs/papers/."""


class ChangedLiterature(ValueError):
    """A registered literature file is present but its SHA-256 differs from the pinned one."""


@cache
def catalogue() -> dict:
    return _yaml.load(REGISTRY)


def registry() -> dict:
    return catalogue()["files"]


def papers() -> dict:
    return catalogue()["papers"]


def paper(key: str) -> dict:
    if key not in papers():
        raise KeyError(f"{key!r} is not a paper in {REGISTRY.name}")
    return papers()[key]


def by_ref(n: int) -> str:
    """The key of the paper cited as [n]."""
    keys = [k for k, p in papers().items() if p.get("ref") == n]
    if not keys:
        raise KeyError(f"[{n}] has no paper in {REGISTRY.name}")
    return keys[0]


def entry(key: str) -> dict:
    files = registry()
    if key not in files:
        raise KeyError(f"{key!r} is not registered in {REGISTRY.name}")
    return files[key]


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def _location(e: dict) -> Path:
    """Where an entry's file lives: docs/papers/ by default, data/ for ``root: data``."""
    roots = {"papers": PAPERS, "data": DATA}
    root = e.get("root", "papers")
    if root not in roots:
        raise ValueError(f"root {root!r}; use one of {sorted(roots)}")
    return roots[root] / e["path"]


def available(key: str) -> bool:
    """True if the file is present (not yet checksum-verified; ``path`` does that)."""
    return _location(entry(key)).is_file()


def path(key: str) -> Path:
    """Local path of a registered file, after verifying its SHA-256."""
    e = entry(key)
    p = _location(e)
    if not p.is_file():
        source = papers().get(e["paper"], {}).get("citation", e["paper"])
        raise MissingLiterature(f"{key}: {p} not found. Obtain it from {e['doi']} "
                                f"({' '.join(source.split())}) and save it at that path.")
    found = _sha256(p)
    if found != e["sha256"]:
        raise ChangedLiterature(f"{key}: {p.name} checksum {found} != pinned {e['sha256']}")
    return p
