"""Reference path properties - ordered, de-duplicated paths to external JS artifacts."""

from __future__ import annotations

from typing import Iterable, List


class ReferencePaths(List[str]):
    """Paths pointing at story or object-model JS (references only - not the modules): a list, so the map's node saves
    them on the knowledge graph as it saves any other list of text, each path added once."""

    def __init__(self, paths: Iterable[str] = ()) -> None:
        super().__init__()
        self.replace(paths)

    def add(self, path: str) -> None:
        normalized = (path or "").strip()
        if normalized and normalized not in self:
            self.append(normalized)

    def replace(self, paths: Iterable[str]) -> None:
        given = list(paths)
        self.clear()
        for path in given:
            self.add(path)

    def as_list(self) -> List[str]:
        return list(self)
