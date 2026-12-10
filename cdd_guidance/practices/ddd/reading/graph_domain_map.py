"""GraphDomainMap. The bounded-context map a drawing of a domain model document draws, as the knowledge graph's DDD
reading holds it, each class card carrying the place its building block's node keeps of it in the document, which the
card links to. A card is tied to its node by the line it starts on, never by its name."""

from __future__ import annotations

import os
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING, Any

from harness.guidance.link_target import HeadingTargets, LinkTarget

from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from cdd_guidance.practices.clean_engineering.model.base_class_model import CleanEngineeringModel
from cdd_guidance.practices.clean_engineering.reading.graph_class_model import GraphClassModel
from cdd_guidance.practices.ddd.model.nodes import BoundedContextMap
from cdd_guidance.practices.ddd.reading.graph_reading import BLOCK_KINDS, heading_path
from harness.annotations.name import Name

# The kinds of node a DDD document writes as a section under its heading.
_SECTION_KINDS = ("BoundedContext", "Aggregate")

if TYPE_CHECKING:
    from harness.graph.graph import Node

    from cdd_guidance.practices.ddd.reading.graph_reading import DddReading


class GraphDomainMap:
    """The map the DDD reading holds of one domain model document (``DddReading.domain_documents``), already read with
    the graph, each class card at the place of the building block whose node is written at the card's line: its
    heading in the document. A card no building block is written at, a class the document draws that is no block,
    carries no place. A drawing beside such a document draws the map the reading keeps of it (``DddReading.drawings``),
    each card tied to the building block at its path in the document beside it."""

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
            return self._drawing_drawn(drawing, relative)
        document = self._reading.domain_documents.of(relative) if relative else None
        if document is None:
            return self._code_drawn(paths)
        written = self._blocks_written_in(relative)
        for oclass in document.classes:
            node = written.get(oclass.line or 0)
            oclass.node_place = self._headings.at(self._root / relative, oclass.line) if node is not None else None
            oclass.node_path = node.path if node is not None else ""
        self._sections_placed(document)
        return document.map

    def _sections_placed(self, document: Any) -> None:
        """Give each bounded context and aggregate of document's map the path of the node written at its heading there,
        which a drawing says the box it draws for it draws (*DrawnPaths*); none for a heading no node is written at."""
        sections = {
            (_posix(place.file), place.line): node
            for node in self._reading.in_graph.nodes() if node.type in _SECTION_KINDS
            for place in node.places.values()
        }
        headed = [*((context, document.context_lines(context.name)[0]) for context in document.map.every_context),
                  *((aggregate, document.aggregate_lines(aggregate.name)[0]) for aggregate in document.map.every_aggregate)]
        for section, line in headed:
            node = sections.get((document.relative, line))
            section.node_path = node.path if node is not None else ""

    def _drawing_drawn(self, drawing: BoundedContextMap | CleanEngineeringModel, relative: str) -> BoundedContextMap | CleanEngineeringModel:
        """The map a drawing at relative holds, as the reading keeps it (*DrawingsRead*), each class card at the place
        of the building block written at the card of the same path in the document beside the drawing; a card at a path
        the document does not hold, such as one renamed on the drawing alone, carries no place."""
        document_at = str(PurePosixPath(relative).with_suffix(".md"))
        document = self._reading.domain_documents.of(document_at)
        lines = _card_lines_by_path(document.map) if document is not None else {}
        written = self._blocks_written_in(document_at)
        for oclass, path in cards_by_path(drawing):
            block = written.get(lines.get(path, 0))
            oclass.node_place = self._place_of(block) if block is not None else None
            oclass.node_path = block.path if block is not None else ""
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
            oclass.node_path = block.path if block is not None else ""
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


def cards_by_path(model: BoundedContextMap | CleanEngineeringModel) -> list[tuple]:
    """Each class card of a map's aggregates with its path: the path of its aggregate's heading, then the kebab case of
    its name; a class model's classes, which no aggregate holds, at no path."""
    if not isinstance(model, BoundedContextMap):
        return [(oclass, ()) for oclass in model.every_class()]
    return [(oclass, (*heading_path(aggregate), Name(oclass.name).kebab)) for aggregate in model.every_aggregate for oclass in aggregate.classes]


def _card_lines_by_path(model: BoundedContextMap) -> dict[tuple[str, ...], int]:
    """The line each class card of a document's map starts on, by the card's path."""
    return {path: oclass.line for oclass, path in cards_by_path(model) if path and oclass.line}


def _posix(file: str | None) -> str:
    return (file or "").replace("\\", "/")
