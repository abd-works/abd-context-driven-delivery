"""GraphDomainMap. The bounded-context map a drawing of a domain model document draws, as the knowledge graph's DDD
reading holds it, each class card carrying the place its building block's node keeps of it in the document, which the
card links to. A card is tied to its node by the line it starts on, never by its name."""

from __future__ import annotations

import os
from pathlib import Path
from typing import TYPE_CHECKING

from harness.guidance.link_target import HeadingTargets

from cdd_guidance.practices.ddd.reading.graph_reading import BLOCK_KINDS

if TYPE_CHECKING:
    from harness.graph.graph import Node

    from cdd_guidance.practices.ddd.model.nodes import BoundedContextMap
    from cdd_guidance.practices.ddd.reading.graph_reading import DddReading


class GraphDomainMap:
    """The map the DDD reading holds of one domain model document (``DddReading.domain_documents``), already read with
    the graph, each class card at the place of the building block whose node is written at the card's line: its
    heading in the document. A card no building block is written at, a class the document draws that is no block,
    carries no place."""

    def __init__(self, reading: DddReading) -> None:
        self._reading = reading
        self._root = Path(reading.in_graph.source_root).resolve()
        self._headings = HeadingTargets()

    def drawn(self, paths: list[Path]) -> BoundedContextMap | None:
        """The map of the one domain model document at paths, each card carrying its place; none for any other files."""
        if len(paths) != 1:
            return None
        relative = os.path.relpath(Path(paths[0]).resolve(), self._root).replace("\\", "/")
        document = self._reading.domain_documents.of(relative)
        if document is None:
            return None
        written = self._blocks_written_in(relative)
        for oclass in document.classes:
            node = written.get(oclass.line or 0)
            oclass.node_place = self._headings.at(self._root / relative, oclass.line) if node is not None else None
        return document.map

    def _blocks_written_in(self, relative: str) -> dict[int, Node]:
        """Each building block node written in the document at relative, by the line it is written at there."""
        blocks = (node for node in self._reading.in_graph.nodes() if node.type in BLOCK_KINDS)
        return {place.line: node for node in blocks for place in node.places.values() if place.file.replace("\\", "/") == relative}
