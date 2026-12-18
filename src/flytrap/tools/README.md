# tools

## Purpose
Repository tooling, not model code.

## Public API
- `python -m flytrap.tools.codebase_map`: writes `docs/CODEBASE.md` (a tree with one line per file).

It runs after every commit through `.githooks/post-commit` (enable with
`git config core.hooksPath .githooks`). Their output is in the git-ignored `docs/`.

## May import
`core`.

## Tests
`pytest tests/project`.
