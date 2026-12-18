"""Start the Carcass app's server on localhost (DEC-047). It picks the engine backend, which the app module may not.

    .venv/Scripts/python scripts/app/serve.py
then, in app/: npm run dev
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from flytrap.app import server  # noqa: E402
from flytrap.engine.backends import get_backend  # noqa: E402

if __name__ == "__main__":
    server.serve(get_backend())
