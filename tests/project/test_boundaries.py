"""Architecture boundaries: the module import table (README, "Modules") and GPU libraries behind engine/backends."""
import ast
from pathlib import Path

SRC = Path(__file__).resolve().parents[2] / "src" / "flytrap"
GPU_LIBS = {"torch", "cupy"}
ALLOWED = set((SRC / "engine" / "backends").rglob("*.py"))

# Which flytrap packages each package may import (besides itself). core is the hub and imports none.
ALLOWED_IMPORTS = {
    "core": set(),
    "connectome": {"core"},
    "engine": {"core", "connectome"},
    "stimuli": {"core", "connectome"},
    "conditions": {"core", "connectome"},
    "readouts": {"core", "connectome"},
    "analysis": {"core"},
    "tools": {"core"},
    "app": {"core", "connectome", "tools"},   # DEC-047: reaches the engine only through core.runner plug-ins
}


def _imported_roots(path: Path) -> set[str]:
    roots = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            roots |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            roots.add(node.module.split(".")[0])
    return roots


def _flytrap_packages_imported(path: Path) -> set[str]:
    """The flytrap packages a file imports: `import flytrap.x`, `from flytrap.x... import`, `from flytrap import x`."""
    pkgs = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            pkgs |= {a.name.split(".")[1] for a in node.names
                     if a.name.startswith("flytrap.")}
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            parts = node.module.split(".")
            if parts[0] != "flytrap":
                continue
            pkgs |= {parts[1]} if len(parts) > 1 else {a.name for a in node.names}
    return pkgs


def _packages() -> set[str]:
    return {p.name for p in SRC.iterdir() if p.is_dir() and any(p.glob("*.py"))}


def test_gpu_libraries_only_imported_by_adapters():
    offenders = [(p.relative_to(SRC), sorted(_imported_roots(p) & GPU_LIBS))
                 for p in SRC.rglob("*.py") if p not in ALLOWED and _imported_roots(p) & GPU_LIBS]
    assert not offenders, f"GPU libraries imported outside the adapters: {offenders}"


def test_every_package_is_in_the_table():
    assert _packages() <= set(ALLOWED_IMPORTS), _packages() - set(ALLOWED_IMPORTS)


def test_modules_import_only_their_row():
    offenders = []
    for pkg in _packages() & set(ALLOWED_IMPORTS):
        for path in (SRC / pkg).rglob("*.py"):
            bad = _flytrap_packages_imported(path) - {pkg} - ALLOWED_IMPORTS[pkg]
            if bad:
                offenders.append((str(path.relative_to(SRC)), sorted(bad)))
    assert not offenders, f"imports outside the module table: {offenders}"

