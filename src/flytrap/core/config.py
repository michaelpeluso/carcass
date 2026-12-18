"""Project paths and environment loading."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[3]
load_dotenv(ROOT / ".env")


def data_dir(override: str | None) -> Path:
    """The data folder: the repo's gitignored data/, or FLYTRAP_DATA (a relative path is taken from the repo)."""
    if not override:
        return ROOT / "data"
    path = Path(override)
    return path if path.is_absolute() else ROOT / path


DATA = data_dir(os.environ.get("FLYTRAP_DATA"))
CONNECTOME = DATA / "connectome" / "malecns-v1.0"
RAW = CONNECTOME / "raw"

LEDGER = ROOT / "ledger"
RESULTS = ROOT / "results"
PAPERS = ROOT / "docs" / "papers"      # the local literature library (git-ignored); see core.literature

NEUPRINT_SERVER = os.environ.get("NEUPRINT_SERVER", "neuprint.janelia.org")
NEUPRINT_DATASET = os.environ.get("NEUPRINT_DATASET", "male-cns:v1.0")
NEUPRINT_TOKEN = os.environ.get("NEUPRINT_APPLICATION_CREDENTIALS") or None
