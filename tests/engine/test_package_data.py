"""The CUDA kernel source ships with the package, beside the backend that compiles it."""
import tomllib
from pathlib import Path

import flytrap

SRC = Path(flytrap.__file__).parent


def test_cuda_kernel_source_ships():
    assert (SRC / "engine" / "backends" / "kernels.cu").is_file()
    cfg = tomllib.loads((SRC.parents[1] / "pyproject.toml").read_text(encoding="utf-8"))
    assert "engine/backends/*.cu" in cfg["tool"]["setuptools"]["package-data"]["flytrap"]
