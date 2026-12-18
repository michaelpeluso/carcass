"""Strict YAML loading for the ledger: a duplicated key is an error, never a silent override."""
from pathlib import Path

import yaml


class _UniqueKeyLoader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        seen = set()
        for key_node, _ in node.value:
            key = self.construct_object(key_node, deep=deep)
            if key in seen:
                raise ValueError(f"duplicate key {key!r} at line {key_node.start_mark.line + 1}")
            seen.add(key)
        return super().construct_mapping(node, deep=deep)


def loads(text: str, name: str):
    """Parse YAML text (``name`` labels errors), refusing duplicate keys at any depth."""
    try:
        return yaml.load(text, Loader=_UniqueKeyLoader)
    except ValueError as err:
        raise ValueError(f"{name}: {err}") from None


def load(path: Path):
    """Parse a YAML file, refusing duplicate keys at any depth."""
    return loads(path.read_text(encoding="utf-8"), path.name)
