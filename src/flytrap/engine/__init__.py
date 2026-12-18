"""The fly model: Shiu et al. 2024's LIF network on MaleCNS.

ReferenceEngine (Brian2) is the ground truth; BatchedEngine runs the same model on a compute backend
(engine/backends, the only place torch or cupy is imported) and must match it.
"""
from flytrap.engine.batched import BatchedEngine
from flytrap.engine.reference import ReferenceEngine

__all__ = ["BatchedEngine", "ReferenceEngine"]
