"""Download and pin the MaleCNS v1.0 bulk tables.

Files are fetched once into RAW, verified against the MD5 that Google Cloud
Storage publishes in the ``x-goog-hash`` header, and recorded in
``provenance.json``. A later checksum mismatch is an error, so the connectome
cannot drift under an experiment.
"""
import base64
import hashlib
import json
from datetime import datetime, timezone

import requests

from flytrap.core.config import CONNECTOME, RAW

BASE = "https://storage.googleapis.com/flyem-male-cns/v1.0/connectome-data/flat-connectome"
FILES = {
    "annotations": "body-annotations-male-cns-v1.0-minconf-0.5.feather",
    "neurotransmitters": "body-neurotransmitters-male-cns-v1.0.feather",
    "weights": "connectome-weights-male-cns-v1.0-minconf-0.5.feather",
    # Per-presynapse transmitter probabilities. Needed because [1]'s sign rule counts the
    # fraction of a neuron's presynaptic sites predicted inhibitory, and the per-body table
    # only reports the top transmitter.
    "tbar_nt": "tbar-neurotransmitters-male-cns-v1.0.feather",
}
PROVENANCE = CONNECTOME / "provenance.json"


def _published_md5(url: str) -> str:
    """MD5 (hex) from the GCS x-goog-hash header."""
    r = requests.head(url, timeout=60)
    r.raise_for_status()
    for part in r.headers.get("x-goog-hash", "").split(","):
        k, _, v = part.strip().partition("=")
        if k == "md5":
            return base64.b64decode(v).hex()
    raise RuntimeError(f"no md5 published for {url}")


def _md5(path) -> str:
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch(key: str) -> dict:
    name = FILES[key]
    url = f"{BASE}/{name}"
    dest = RAW / name
    RAW.mkdir(parents=True, exist_ok=True)
    expected = _published_md5(url)
    if not (dest.exists() and _md5(dest) == expected):
        tmp = dest.with_suffix(".part")
        with requests.get(url, stream=True, timeout=120) as r:
            r.raise_for_status()
            with open(tmp, "wb") as f:
                for chunk in r.iter_content(1 << 22):
                    f.write(chunk)
        actual = _md5(tmp)
        if actual != expected:
            tmp.unlink()
            raise RuntimeError(f"{name}: md5 {actual} != published {expected}")
        tmp.replace(dest)
    return {"file": name, "url": url, "md5": expected, "bytes": dest.stat().st_size}


def fetch_all() -> dict:
    record = {
        "dataset": "male-cns:v1.0",
        "license": "CC BY 4.0",
        "fetched_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "files": {k: fetch(k) for k in FILES},
    }
    PROVENANCE.write_text(json.dumps(record, indent=2))
    return record


VERIFIED = CONNECTOME / "verified.json"   # size + mtime of each file at its last full MD5 check


def _stamp(path) -> list[int]:
    st = path.stat()
    return [st.st_size, st.st_mtime_ns]


def verify(full: bool = False) -> None:
    """Fail if any pinned file is missing or has changed since download.

    A full MD5 check runs the first time, and again whenever a file's size or modification time
    differs from its last verified state (or when ``full`` is set); otherwise the stamps suffice.
    """
    record = json.loads(PROVENANCE.read_text())
    unpinned = sorted(set(FILES) - set(record["files"]))
    if unpinned:
        raise RuntimeError(f"{unpinned[0]} is not pinned in {PROVENANCE.name}; run download.fetch_all()")
    stamps = json.loads(VERIFIED.read_text()) if VERIFIED.exists() and not full else {}
    changed = False
    for info in record["files"].values():
        path = RAW / info["file"]
        if not path.exists():
            raise RuntimeError(f"{info['file']} is missing")
        if stamps.get(info["file"]) == _stamp(path):
            continue
        if _md5(path) != info["md5"]:
            raise RuntimeError(f"{info['file']} changed since it was pinned")
        stamps[info["file"]] = _stamp(path)
        changed = True
    if changed:
        VERIFIED.write_text(json.dumps(stamps, indent=2))


if __name__ == "__main__":
    print(json.dumps(fetch_all(), indent=2))
