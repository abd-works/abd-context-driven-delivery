"""DDD's formats: the bounded-context map, which reads and writes the Clean Engineering class models its code holds,
and the map a drawing of a domain model draws from the knowledge graph."""

from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING

from harness.guidance.practice_formats import ObjectModel, PracticeFormats, RenderRequest

from cdd_guidance.practices.clean_engineering.model import CleanEngineeringModel
from cdd_guidance.practices.clean_engineering.model.json.json_class_model import JsonCleanEngineeringModel
from cdd_guidance.practices.clean_engineering.reading.card_lines import CardPlaces, PathPlaces
from cdd_guidance.practices.ddd.model.markdown.nodes import MarkdownBoundedContextMap
from cdd_guidance.practices.ddd.model.nodes import BoundedContextMap
from cdd_guidance.practices.ddd.reading.graph_domain_map import GraphDomainMap, cards_by_path, cards_of

if TYPE_CHECKING:
    from harness.graph.graph import Graph

# A model DDD's formats hold: the bounded-context map of a document format, or the class model of a code format.
DddFormatModel = BoundedContextMap | CleanEngineeringModel
# What a render order hands a worker process of a model drawn from the graph: a class model of code itself, the places
# of a domain model document's cards by their lines, or the places of a drawing's cards by their paths.
_MODEL, _PLACES, _PATHS = "model", "places", "paths"
# The levels a class's place names at least: its bounded context, then its aggregate.
_PLACE_LEVELS = 2


class DddFormats(PracticeFormats):
    """The formats DDD reads and writes. Its code formats are Clean Engineering class models, which the map writes
    itself into as their own classes; its document formats render the bounded-context map, which reads a class model
    back. A text the map reads as a plain class model is read by the Clean Engineering practice DDD extends
    (``PracticeFormats.parse``)."""

    def drawn_in(self, graph: Graph, files: list[Path]) -> DddFormatModel | None:
        """The map graph's DDD reading holds of the one domain model document among files, else the classes the
        building blocks of code files hold, each class card carrying the place its building block's node gives it
        (*GraphDomainMap*); none when graph holds nothing of the files."""
        loaded = graph.practices.loaded(type(self._practice))
        return GraphDomainMap(loaded.reading).drawn(files) if loaded is not None else None

    graph_holds_code = True
    graph_reads_drawings = True

    def graph_holds_whole_model(self, files: list[Path]) -> bool:
        """Whether files are one domain model document, whose whole map the reading keeps as it read it
        (``DomainDocuments.of``), or one drawing beside a document that describes the domain, whose map the reading
        keeps as it read it (``DddReading.drawings``), or code, whose classes the Clean Engineering reading DDD extends
        keeps whole (*GraphDomainMap* ``_code_drawn``)."""
        reading = self._practice.reading
        one = len(files) == 1 and (reading.reads_model_document(files[0]) or reading.keeps_drawing(files[0]))
        return one or super().graph_holds_whole_model(files)

    def unlinked_parts(self, model: DddFormatModel) -> list[str]:
        """The class cards of model, drawn from the graph, that no building block is at, so carry no place."""
        return [oclass.name for oclass in cards_of(model) if oclass.node_place is None]

    def drawn_order(self, model: ObjectModel) -> str:
        """model as a worker process is handed it (*DomainModelOrder*)."""
        return DomainModelOrder(self).text_of(model)

    def drawn_from_order(self, text: str, request: RenderRequest) -> DddFormatModel:
        """The model text hands a worker process (*DomainModelOrder*)."""
        return DomainModelOrder(self).model_of(text, request)

    def model_for(self, target: DddFormatModel, model: DddFormatModel) -> DddFormatModel:
        """The code formats are Clean Engineering class models, which the map writes itself into as their own classes,
        so they render themselves; the DDD formats render the bounded-context map, which reads a class model back. Code
        whose classes name their places is written into another code format through the map, a module for each
        aggregate."""
        if isinstance(model, BoundedContextMap):
            if isinstance(target, CleanEngineeringModel) and not isinstance(target, BoundedContextMap):
                model.write_classes(target)
                return target
            return model
        if isinstance(target, BoundedContextMap) and isinstance(model, CleanEngineeringModel):
            return MarkdownBoundedContextMap().read_class_model(model)
        if isinstance(model, CleanEngineeringModel) and _names_every_place(model):
            MarkdownBoundedContextMap().read_class_model(model).write_classes(target)
            return target
        return model


class DomainModelOrder:
    """The order a worker process is handed to render a domain model drawn from the graph, written by the formats
    that read it back: the model's text in the order, and the model read from that text with the content the render
    request carries."""

    def __init__(self, formats: DddFormats) -> None:
        self._formats = formats

    def text_of(self, model: ObjectModel) -> str:
        """model as a worker process is handed it: for a domain model document, which the order carries as its content,
        the place of each class card by the line its card starts on (*CardPlaces*); for code, the class model in
        Clean Engineering's JSON, which keeps each class's place; for a drawing, which the order carries as its content
        too, the place of each class card by its path (*PathPlaces*)."""
        if self._formats.read_from_drawing(model):
            return json.dumps({_PATHS: PathPlaces.of(_cards_at_paths(model)).text})
        if isinstance(model, BoundedContextMap):
            return json.dumps({_PLACES: CardPlaces.of(cards_of(model)).text})
        return json.dumps({_MODEL: JsonCleanEngineeringModel().render(model)})

    def model_of(self, text: str, request: RenderRequest) -> DddFormatModel:
        """The model text hands a worker process: the domain model document request carries, read as the DDD reading
        reads it, each card at the place text holds for its line; a drawing request carries, read in its own format,
        each card at the place text holds for its path; else the class model of code."""
        order = json.loads(text)
        if _MODEL in order:
            return JsonCleanEngineeringModel().parse(order[_MODEL])
        if _PATHS in order:
            drawing = self._formats.parse(request.source_format, str(request.content))
            PathPlaces.from_text(order[_PATHS]).give(_cards_at_paths(drawing))
            return drawing
        document = str(request.content)
        model = MarkdownBoundedContextMap().parse(document)
        CardPlaces.from_text(order[_PLACES]).give(document, cards_of(model))
        return model


def _names_every_place(model: CleanEngineeringModel) -> bool:
    """Whether model is code whose every class names the bounded context and aggregate it lives in, as the code
    DDD writes does: such code is written into another code format as one module for each aggregate, so each
    aggregate keeps its own file. Code that names no place stays the one module its file is."""
    classes = [oclass for oclass in model.every_class() if not oclass.name.startswith("_")]
    return bool(classes) and all(len(oclass.module_path) >= _PLACE_LEVELS for oclass in classes)


def _cards_at_paths(model: DddFormatModel) -> list[tuple]:
    """Each class card of model with its path written with slashes (``cards_by_path``)."""
    return [(oclass, "/".join(path)) for oclass, path in cards_by_path(model)]
