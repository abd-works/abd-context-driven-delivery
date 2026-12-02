"""DDD's formats: the bounded-context map, which reads and writes the Clean Engineering class models its code holds,
and the map a drawing of a domain model draws from the knowledge graph."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from harness.guidance.practice_formats import ObjectModel, PracticeFormats, RenderRequest

from cdd_guidance.practices.clean_engineering.model import CleanEngineeringModel
from cdd_guidance.practices.clean_engineering.reading.card_lines import CardPlaces
from cdd_guidance.practices.ddd.model.markdown.nodes import MarkdownBoundedContextMap
from cdd_guidance.practices.ddd.model.nodes import BoundedContextMap
from cdd_guidance.practices.ddd.reading.graph_domain_map import GraphDomainMap

# A model DDD's formats hold: the bounded-context map of a document format, or the class model of a code format.
DddFormatModel = BoundedContextMap | CleanEngineeringModel
# The levels a class's place names at least: its bounded context, then its aggregate.
_PLACE_LEVELS = 2


class DddFormats(PracticeFormats):
    """The formats DDD reads and writes. Its code formats are Clean Engineering class models, which the map writes
    itself into as their own classes; its document formats render the bounded-context map, which reads a class model
    back. A text the map reads as a plain class model is read by the Clean Engineering practice DDD extends
    (``PracticeFormats.parse``)."""

    def drawn_in(self, graph: Any, files: list[Path]) -> BoundedContextMap | None:
        """The map graph's DDD reading holds of the one domain model document among files, each class card carrying the
        place its building block's node gives it (*GraphDomainMap*); none for any other files."""
        loaded = graph.practices.loaded(type(self._practice))
        return GraphDomainMap(loaded.reading).drawn(files) if loaded is not None else None

    def unlinked_parts(self, model: BoundedContextMap) -> list[str]:
        """The class cards of model, drawn from the graph, that no building block is written at, so carry no place."""
        return [oclass.name for oclass in _cards_of(model) if oclass.node_place is None]

    def drawn_order(self, model: ObjectModel) -> str:
        """The place of each class card of model, the domain model document the order carries as its content, by the
        line its card starts on (*CardPlaces*)."""
        return CardPlaces.of(_cards_of(model)).text

    def drawn_from_order(self, text: str, request: RenderRequest) -> BoundedContextMap:
        """The domain model document request carries, read as the DDD reading reads it, each card at the place text
        holds for its line."""
        document = str(request.content)
        model = MarkdownBoundedContextMap().parse(document)
        CardPlaces.from_text(text).give(document, _cards_of(model))
        return model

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
        if isinstance(model, CleanEngineeringModel) and self._names_every_place(model):
            MarkdownBoundedContextMap().read_class_model(model).write_classes(target)
            return target
        return model

    def _names_every_place(self, model: CleanEngineeringModel) -> bool:
        """Whether model is code whose every class names the bounded context and aggregate it lives in, as the code
        DDD writes does: such code is written into another code format as one module for each aggregate, so each
        aggregate keeps its own file. Code that names no place stays the one module its file is."""
        classes = [oclass for oclass in model.every_class() if not oclass.name.startswith("_")]
        return bool(classes) and all(len(oclass.module_path) >= _PLACE_LEVELS for oclass in classes)


def _cards_of(model: BoundedContextMap) -> list:
    """Every class card of the map's aggregates, in the map's order."""
    return [oclass for aggregate in model.every_aggregate for oclass in aggregate.classes]
