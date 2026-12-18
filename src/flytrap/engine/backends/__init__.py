"""The compute adapter: the only package that imports torch (or cupy).

    backend = get_backend()            # CUDA if available, else CPU; no env vars, no config

Simulation code receives a Backend and never selects a device or touches GPU libraries
(enforced by tests/project/test_boundaries.py). See engine/README.md.
"""
from flytrap.engine.backends.base import Backend, Graph


def get_backend(device: str | None = None, dtype: str | None = None,
                fused: bool = True) -> Backend:
    """device: None (auto), "cuda" or "cpu". dtype defaults to float64 everywhere (DEC-019): on CUDA,
    float32 atomic adds sum synaptic input in a varying order, so an ignited run differs between
    repeats of one seed; float64 runs repeat exactly and match Brian2's precision. On CUDA the fused
    kernels (cuda_fused.py, via CuPy/NVRTC) are used when available; fused=False forces the
    fine-grained path."""
    import torch

    from flytrap.engine.backends.torch_backend import TorchBackend

    if device is None:
        device = "cuda" if torch.cuda.is_available() else "cpu"
    if dtype is None:
        dtype = "float64"
    backend = TorchBackend(device, dtype)
    if fused and device.startswith("cuda"):
        try:
            from flytrap.engine.backends.cuda_fused import FusedRunner
            backend.fused = FusedRunner()
            backend.name += "+fused"
        except ImportError:
            pass                    # CuPy not installed: fine-grained path
    return backend


__all__ = ["Backend", "Graph", "get_backend"]
