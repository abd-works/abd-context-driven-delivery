"""GraphDomainMap. The bounded-context map a drawing of a domain model document draws, as the knowledge graph's DDD
reading holds it, each class card carrying the place its building block's node keeps of it in the document, which the
card links to. A card is tied to its node by the line it starts on, never by its name."""

from __future__ import annotations

import os
from pathlib import Path
from typing import TYPE_CHECKING

from harness.guidance.link_target import HeadingTargets, LinkTarget

from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from cdd_guidance.practices.clean_engineering.model.base_class_model import CleanEngineeringModel
from cdd_guidance.practices.clean_engineering.reading.graph_class_model import GraphClassModel
from cdd_guidance.practices.ddd.model.nodes import BoundedContextMap
from cdd_guidance.practices.ddd.reading.graph_reading import BLOCK_KINDS

if TYPE_CHECKING:
    from harness.graph.graph import Node

    from cdd_guidance.practices.ddd.reading.graph_reading import DddReading


class GraphDomainMap:
    """The map the DDD reading holds of one domain model document (``DddReading.domain_documents``), already read with
    the graph, each class card at the place of the building block whose node is written at the card's line: its
    heading in the document. A card no building block is written at, a class the document draws that is no block,
    carries no place. A drawing beside such a document draws the map the reading keeps of it (``DddReading.drawings``),
    each card tied to its building block by the identity it was drawn with."""

    def __init__(self, reading: DddReading) -> None:
        self._reading = reading
        self._root = Path(reading.in_graph.source_root).resolve()
        self._headings = HeadingTargets()

    def drawn(self, paths: list[Path]) -> BoundedContextMap | CleanEngineeringModel | None:
        """The map of the one domain model document at paths, each card carrying its place; else the classes the code
        files at paths declare, each at its building block's place (``_code_drawn``); none when the graph holds
        nothing of them."""
        relative = os.path.relpath(Path(paths[0]).resolve(), self._root).replace("\\", "/") if len(paths) == 1 else ""
        drawing = self._reading.drawings.of(relative) if relative else None
        if drawing is not None:
            return self._drawing_drawn(drawing)
        document = self._reading.domain_documents.of(relative) if relative else None
        if document is None:
            return self._code_drawn(paths)
        written = self._blocks_written_in(relative)
        for oclass in document.classes:
            node = written.get(oclass.line or 0)
            oclass.node_place = self._headings.at(self._root / relative, oclass.line) if node is not None else None
        return document.map

    def _drawing_drawn(self, drawing: BoundedContextMap | CleanEngineeringModel) -> BoundedContextMap | CleanEngineeringModel:
        """The map a drawing holds, as the reading keeps it (*DrawingsRead*), each class card at the place of the
        building block carrying the identity it was drawn with, whatever the drawing names it; a card no building block
        carries the identity of carries no place."""
        for oclass in cards_of(drawing):
            block = self._reading.in_graph.node_with_identity(oclass.identity) if oclass.identity else None
            oclass.node_place = self._place_of(block) if block is not None and block.type in BLOCK_KINDS else None
        return drawing

    def _code_drawn(self, paths: list[Path]) -> CleanEngineeringModel | None:
        """The classes the code at paths declares, as the Clean Engineering reading DDD extends draws them, each at the
        place of the building block written at its class's line in the code: its heading in the domain model that
        describes it, else that line of the code."""
        clean = self._reading.graph.practices.loaded(CleanEngineering)
        drawn = GraphClassModel(clean.reading).drawn(paths) if clean is not None else None
        if drawn is None:
            return None
        blocks = self._blocks_at()
        for oclass in drawn.every_class():
            code = oclass.node_place
            block = blocks.get((_posix(os.path.relpath(code.path, self._root)), code.line)) if code is not None else None
            oclass.node_place = self._place_of(block) if block is not None else None
        return drawn

    def _blocks_at(self) -> dict[tuple[str, int], Node]:
        """Each building block node by every place it is written at, its file named from the root and the line."""
        blocks = (node for node in self._reading.in_graph.nodes() if node.type in BLOCK_KINDS)
        return {(_posix(place.file), place.line): node for node in blocks for place in node.places.values()}

    def _place_of(self, block: Node) -> LinkTarget:
        """Where block is described: its heading in a domain model the reading reads, else its own line of code."""
        described = next((place for place in block.places.values() if self._reading.domain_documents.of(_posix(place.file)) is not None), None)
        if described is not None:
            return self._headings.at(self._root / described.file, described.line)
        return LinkTarget(self._root / block.source.file, "", block.source.start_line or 1)

    def _blocks_written_in(self, relative: str) -> dict[int, Node]:
        """Each building block node written in the document at relative, by the line it is written at there."""
        blocks = (node for node in self._reading.in_graph.nodes() if node.type in BLOCK_KINDS)
        return {place.line: node for node in blocks for place in node.places.values() if place.file.replace("\\", "/") == relative}


def cards_of(model: BoundedContextMap | CleanEngineeringModel) -> list:
    """Every class card of a map's aggregates, in the map's order, or every class of a class model."""
    if isinstance(model, BoundedContextMap):
        return [oclass for aggregate in model.every_aggregate for oclass in aggregate.classes]
    return model.every_class()


def _posix(file: str | None) -> str:
    return (file or "").replace("\\", "/")
