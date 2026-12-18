"""download.verify: every file the build reads must be pinned."""
import json

import pytest

from flytrap.connectome import download


def test_unpinned_file_is_refused(monkeypatch, tmp_path):
    prov = tmp_path / "provenance.json"
    pinned = {k: {"file": v, "md5": "0"} for k, v in download.FILES.items() if k != "tbar_nt"}
    prov.write_text(json.dumps({"files": pinned}))
    monkeypatch.setattr(download, "PROVENANCE", prov)
    with pytest.raises(RuntimeError, match="tbar_nt is not pinned"):
        download.verify()
