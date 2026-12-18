"""Write docs/CODEBASE.md: a map of the repository for quick orientation.

  .venv/Scripts/python -m flytrap.tools.codebase_map

Run automatically after every commit by .githooks/post-commit (enabled with
`git config core.hooksPath .githooks`). The map covers every file git would track (committed or new,
not ignored), each with its line count and one-line purpose (the module docstring, first heading or
first comment), plus the public classes and functions of each Python module. It then lists the
git-ignored docs/ tree (plans, research notes, papers) by name. docs/ is git-ignored, so
regenerating the map never changes a tracked file.
"""
import ast
import subprocess
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from flytrap.core.config import ROOT

OUT = ROOT / "docs" / "CODEBASE.md"
MAX_NAMES = 14


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout


def summary(path: Path) -> tuple[str, list[str]]:
    """One-line purpose, and public top-level names for Python files."""
    try:
        text = path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return "(binary)", []
    if path.suffix == ".py":
        try:
            tree = ast.parse(text)
        except SyntaxError:
            return "(does not parse)", []
        doc = (ast.get_docstring(tree) or "").strip().splitlines()
        names = [n.name for n in tree.body
                 if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and not n.name.startswith("_")]
        return (doc[0] if doc else ""), names
    if text.startswith("---\n"):                        # skip YAML front matter (skills, notes)
        end = text.find("\n---", 4)
        text = text[end + 4:] if end > 0 else text
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith(("#!", "---", "#ifndef", "#define", "typedef")):
            continue
        if path.suffix == ".md":
            return s.lstrip("#").strip(), []
        for mark in ("#", "//", "::", "REM"):
            if s.startswith(mark):
                return s[len(mark):].strip(), []
        return "", []
    return "", []


def tracked_section() -> list[str]:
    files = sorted(set(git("ls-files", "--cached", "--others", "--exclude-standard").split("\n")) - {""})
    files = [f for f in files if (ROOT / f).is_file()]
    by_dir = defaultdict(list)
    for f in files:
        by_dir[str(Path(f).parent).replace("\\", "/")].append(f)
    lines = []
    for d in sorted(by_dir, key=lambda x: (x != ".", x)):
        lines += ["", f"### `{d}/`" if d != "." else "### (repo root)", ""]
        for f in by_dir[d]:
            p = ROOT / f
            purpose, names = summary(p)
            n = sum(1 for _ in p.open("rb")) if purpose != "(binary)" else 0
            line = f"- `{Path(f).name}` ({n} lines)" + (f": {purpose}" if purpose else "")
            if names:
                shown = ", ".join(names[:MAX_NAMES]) + (", ..." if len(names) > MAX_NAMES else "")
                line += f"  \n  *defines:* {shown}"
            lines.append(line)
    return lines


def docs_section() -> list[str]:
    docs = ROOT / "docs"
    if not docs.is_dir():
        return []
    lines = ["", "## docs/ (git-ignored: plans, notes, papers)", ""]
    for sub in sorted(p for p in docs.iterdir() if p.is_dir()):
        lines.append(f"- **{sub.name}/**")
        for item in sorted(sub.iterdir(), key=lambda p: p.name.lower()):
            if item.is_dir():
                inner = sorted(x.name for x in item.iterdir())
                lines.append(f"  - {item.name}/  [{', '.join(inner)}]")
            elif item.suffix == ".md":
                lines.append(f"  - {item.name}: {summary(item)[0]}")
            else:
                lines.append(f"  - {item.name}")
    return lines


def main() -> None:
    head = git("log", "-1", "--format=%h %s").strip() or "(no commits)"
    body = ["# Codebase map", "",
            f"*Generated {datetime.now():%Y-%m-%d %H:%M} after commit `{head}` by flytrap.tools.codebase_map. "
            "Do not edit by hand.*", "", "## Repository (tracked and new files)"]
    body += tracked_section() + docs_section()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(body) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
