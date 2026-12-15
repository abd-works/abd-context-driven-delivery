"""DDD's formats: the bounded-context map, which reads and writes the Clean Engineering class models its code holds,
and the map a drawing of a domain model draws from the knowledge graph."""

from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING

from harness.guidance.practice_formats import ObjectModel, PracticeFormats, Rendered, RenderRequest

from cdd_guidance.practices.clean_engineering.model import CleanEngineeringModel
from cdd_guidance.practices.clean_engineering.model.json.json_class_model import JsonCleanEngineeringModel
from cdd_guidance.practices.clean_engineering.reading.card_lines import CardPlaces
from cdd_guidance.practices.ddd.model.markdown.nodes import MarkdownBoundedContextMap
from cdd_guidance.practices.ddd.model.nodes import BoundedContextMap
from cdd_guidance.practices.ddd.reading.graph_domain_map import GraphDomainMap, cards_of

if TYPE_CHECKING:
    from harness.graph.graph import Graph

# A model DDD's formats hold: the bounded-context map of a document format, or the class model of a code format.
DddFormatModel = BoundedContextMap | CleanEngineeringModel
# What a render order hands a worker process of a model drawn from the graph: a class model of code itself, the places
# of a domain model document's cards by their lines.
_MODEL, _PLACES = "model", "places"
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
    # Its drawings are Clean Engineering class diagrams, drawn again over the drawing as it is.
    draws_over_drawing = True

    def render(self, request: RenderRequest) -> Rendered:
        """What request renders to. An aggregate view that made a frame taller for a card it takes in places every cell
        of the drawing itself, so a save leaves each where the render put it (``Rendered.layout_kept``)."""
        rendered = super().render(request)
        if not getattr(self.adapter(request.format), "has_moved_frames", False):
            return rendered
        return Rendered(rendered.format, rendered.content, True, rendered.unlinked, rendered.unjoined, rendered.rewritten, rendered.put_back)

    def graph_holds_whole_model(self, files: list[Path]) -> bool:
        """Whether files are one domain model document, whose whole map the reading keeps as it read it
        (``DomainDocuments.of``), or code, whose classes the Clean Engineering reading DDD extends keeps whole
        (*GraphDomainMap* ``_code_drawn``). A drawing beside such a document is a render format the graph holds nothing
        of (CDR 0006): a render of it reads the drawing."""
        one = len(files) == 1 and self._practice.reading.reads_model_document(files[0])
        return one or super().graph_holds_whole_model(files)

    def unlinked_parts(self, model: DddFormatModel) -> list[str]:
        """The class cards of model, drawn from the graph, that no building block is at, so carry no place."""
        return [oclass.name for oclass in cards_of(model) if oclass.node_place is None]

    def drawn_order(self, model: ObjectModel) -> str:
        """model as a worker process is handed it: for a domain model document, which the order carries as its content,
        the place of each class card by the line its card starts on (*CardPlaces*); for code, the class model in
        Clean Engineering's JSON, which keeps each class's place."""
        if isinstance(model, BoundedContextMap):
            return json.dumps({_PLACES: CardPlaces.of(cards_of(model)).text})
        return json.dumps({_MODEL: JsonCleanEngineeringModel().render(model)})

    def drawn_from_order(self, text: str, request: RenderRequest) -> DddFormatModel:
        """The model text hands a worker process: the domain model document request carries, read as the DDD reading
        reads it, each card at the place text holds for its line; else the class model of code."""
        order = json.loads(text)
        if _MODEL in order:
            return JsonCleanEngineeringModel().parse(order[_MODEL])
        document = str(request.content)
        model = MarkdownBoundedContextMap().parse(document)
        CardPlaces.from_text(order[_PLACES]).give(document, cards_of(model))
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

