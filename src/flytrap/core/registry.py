"""Name-keyed plug-in registries: conditions, cue profiles and readouts register here.

Every registered item must carry a non-empty ``citation`` (a paper or a scaffold ID such as "C4"),
so nothing reaches an experiment without its source (project rule 2).
"""


class Registry:
    def __init__(self, kind: str):
        self.kind = kind
        self._items: dict = {}

    def register(self, name: str, item):
        if name in self._items:
            raise ValueError(f"{self.kind} {name!r} is already registered")
        if not str(getattr(item, "citation", "") or "").strip():
            raise ValueError(f"{self.kind} {name!r} has no citation; every plug-in names its source")
        self._items[name] = item
        return item

    def get(self, name: str):
        if name not in self._items:
            raise KeyError(f"no {self.kind} {name!r}; known: {sorted(self._items)}")
        return self._items[name]

    def names(self) -> list[str]:
        return list(self._items)
