"""The code files whose measures a read that ran no rule left to the next run of the rules: only a rule reads a code
measure, so a refresh that runs none, such as the one that opens a saved graph after a deploy changed many files, or
any while the person has Rules off, takes none (card 9b39e3b56078)."""

from __future__ import annotations

import os
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from cdd_guidance.practices.clean_engineering.reading.graph_reading import GraphReading

# The fact on the practice's root that names each file left waiting, from the practice's source root, so a graph saved
# and opened again after a restart still takes them at its next run of the rules.
MEASURES_WAITING = "code_measures_waiting"


class MeasuresWaiting:
    """The files of one reading whose code measures wait for the next run of its rules, kept as a fact on the
    practice's root (``MEASURES_WAITING``)."""

    def __init__(self, reading: GraphReading) -> None:
        self._reading = reading

    def leave(self, files: list[Path]) -> None:
        """Leave files to the next run of the rules, with those left before."""
        if not files:
            return
        root = self._source_root
        named = {os.path.relpath(file, root).replace("\\", "/") for file in files}
        self._keep(self._named | named)

    def take(self) -> None:
        """Take the measures of each file left waiting that is still there, as a run of the rules is about to read them,
        and leave none waiting."""
        named = self._named
        if not named:
            return
        root = self._source_root
        self._keep(set())
        self._reading.keep_code_measures([path for name in sorted(named) if (path := root / name).is_file()])

    def holds(self, file: str) -> bool:
        """Whether the measures of file, by its path from the practice's source root, wait for the next run of the
        rules."""
        return file in self._named

    @property
    def _source_root(self) -> Path:
        return Path(self._reading.in_graph.source_root)

    @property
    def _named(self) -> set[str]:
        root = self._reading.in_graph.root
        return set(root.get_fact(MEASURES_WAITING)) if root.has_fact(MEASURES_WAITING) else set()

    def _keep(self, named: set[str]) -> None:
        root = self._reading.in_graph.root
        if named:
            root.set_fact(MEASURES_WAITING, sorted(named))
        elif root.has_fact(MEASURES_WAITING):
            root.forget_fact(MEASURES_WAITING)
