"""Integration tests run modules together on the real ledger and the real built connectome.

The only precondition lives here: the built tables (data/ is local). Without them every
integration test is skipped. Each chain folder is named after the top module of its chain.
"""
import pytest

from flytrap.connectome import build


@pytest.fixture(scope="session")
def tables():
    """(neurons, edges) from build.load(), which also checks the pinned files and the build's ledger inputs."""
    if not build.NEURONS.exists():
        pytest.skip("connectome not built (data/ is local)")
    return build.load()


@pytest.fixture(scope="session")
def neurons(tables):
    return tables[0]
