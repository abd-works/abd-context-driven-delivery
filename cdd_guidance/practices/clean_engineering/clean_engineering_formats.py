"""Clean Engineering's formats: the class model of each format, the module a render of code files is written as, and
the class model a drawing draws from the knowledge graph."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from typing import Any

from harness.guidance.link_target import LinkTarget
from harness.guidance.practice_formats import ObjectModel, PracticeFormats, Rendered, RenderRequest
from harness.markdown.format import Format

from cdd_guidance.practices.clean_engineering.model.base_class_model import MODEL_DOCUMENT_ENDING, CleanEngineeringModel
from cdd_guidance.practices.clean_engineering.model.markdown.markdown_class_model import calls_without_card
from cdd_guidance.practices.clean_engineering.reading.card_lines import CardPlaces, PathPlaces
from cdd_guidance.practices.clean_engineering.reading.graph_class_model import classes_by_path
from cdd_guidance.practices.clean_engineering.reading.graph_class_model import GraphClassModel

# What a render order hands a worker process of a class model drawn from the graph: the model itself, in JSON, when it
# was drawn from code; for one model document or module cards, the place of each class's card, by the line its card
# starts on, and of each module, in the order the document holds them, since the document, which the order carries as its
# content, is the model, and JSON keeps less of it than a drawing draws; for a drawing, which the order carries as its
# content too, the place of each class by its path (*PathPlaces*).
_MODEL, _PLACES, _MODULES, _PATHS = "model", "places", "modules", "paths"
_JSON = Format("json")
_MARKDOWN = Format("markdown")
# What a model document written from the knowledge graph reports of the calls it wrote in words.
CALLS_WITHOUT_CARD = "Calls written in words, since no model document describes the class each is made on: {calls}."


class CleanEngineeringFormats(PracticeFormats):
    """The formats Clean Engineering reads and writes. A code file names no module, since its folder does, so a render
    of the code files of one folder into another code format names the module they form after that folder: the code is
    written under that module's banner, which names the file the fidelity declares for the module
    (``{module}/{module}.py``). Code rendered from text names no folder and stays one text."""

    def render(self, request: RenderRequest) -> Rendered:
        """What request renders to; a model document written from the model the knowledge graph drew also reports each
        call it wrote in words, since no model document describes the class it is made on (``CALLS_WITHOUT_CARD``)."""
        rendered = super().render(self._naming_the_folders_module(request))
        if request.format != _MARKDOWN or not isinstance(request.drawn, CleanEngineeringModel):
            return rendered
        calls = calls_without_card(request.drawn)
        if not calls:
            return rendered
        said = " ".join(part for part in (rendered.unlinked, CALLS_WITHOUT_CARD.format(calls=", ".join(calls))) if part)
        return Rendered(rendered.format, rendered.content, rendered.layout_kept, said, rendered.unjoined, rendered.rewritten)

    def drawn_in(self, graph: Any, files: list[Path]) -> CleanEngineeringModel | None:
        """The class model graph's Clean Engineering reading holds of files, each class and module carrying the place its
        node gives it (*GraphClassModel*); none when graph reads no Clean Engineering, or holds nothing of the files."""
        loaded = graph.practices.loaded(type(self._practice))
        return GraphClassModel(loaded.reading).drawn(files) if loaded is not None else None

    def drawn_apart(self, drawn: CleanEngineeringModel) -> CleanEngineeringFormats | None:
        """These formats, with adapters of their own, for drawn, a copy of the model the graph holds (*GraphClassModel*),
        which no edit of the graph changes, so a class diagram far behind its model is rendered while the next edit is
        made (card 31d9b81ec20e); none for the model the reading keeps of a drawing, which a read of the drawing changes."""
        return None if self.read_from_drawing(drawn) else self.with_adapters_of_their_own()

    graph_holds_code = True
    graph_reads_drawings = True
    draws_over_drawing = True

    def graph_holds_whole_model(self, files: list[Path]) -> bool:
        """Whether files are one model document, whose whole model the reading keeps as it read it
        (``ModelDocuments.model_of``), or a drawing beside one, whose model the reading keeps as it read it
        (``GraphReading.drawings``), or code, whose classes the reading keeps with what each is for, its members, their
        signatures, and what each operation does and calls (*GraphClassModel*)."""
        one = len(files) == 1 and (files[0].name.endswith(MODEL_DOCUMENT_ENDING) or self._practice.reading.keeps_drawing(files[0]))
        return one or super().graph_holds_whole_model(files)

    def unlinked_parts(self, model: CleanEngineeringModel) -> list[str]:
        """The parts of model, drawn from the graph, that no node is at, so carry no place: the modules of a modules
        view, else the classes."""
        parts = model.modules if model.is_modules_view else model.every_class()
        return [part.name for part in parts if part.node_place is None]

    def drawn_order(self, model: ObjectModel) -> str:
        """model as a worker process is handed it: the places of a model document's classes, by their cards' lines, and
        of its modules, in order, for the model the reading holds of one document or of module cards, which is that text
        read; the place of each class by its path for the model the reading keeps of a drawing, which that drawing
        read; else the model in JSON."""
        if self.read_from_drawing(model):
            return json.dumps({_PATHS: PathPlaces.of(classes_by_path(model)).text})
        if isinstance(model, self._practice.model_document_format):
            modules = [module.node_place.record() if module.node_place is not None else None for module in model.modules]
            return json.dumps({_PLACES: CardPlaces.of(model.every_class()).text, _MODULES: modules})
        return json.dumps({_MODEL: self.adapter(_JSON).render(model)})

    def drawn_from_order(self, text: str, request: RenderRequest) -> CleanEngineeringModel:
        """The class model text hands a worker process: a model document read as the graph's reading reads it, its
        classes at their cards' lines, each at the place the order gives that line, and each module at the place the order
        gives the module in its position; a drawing read in its own format, each class at the place the order gives its
        path; else the model in JSON."""
        order = json.loads(text)
        if _MODEL in order:
            return self.parse(_JSON, order[_MODEL])
        if _PATHS in order:
            drawing = self.parse(request.source_format, str(request.content))
            PathPlaces.from_text(order[_PATHS]).give(classes_by_path(drawing))
            return drawing
        document = str(request.content)
        model = self._practice.model_document_format().parse(document)
        CardPlaces.from_text(order[_PLACES]).give(document, model.every_class())
        for module, place in zip(model.modules, order[_MODULES]):
            module.node_place = LinkTarget.from_record(place) if place else None
        return model

    def _naming_the_folders_module(self, request: RenderRequest) -> RenderRequest:
        """request with the code it converts read into its class model and each module no file names called after the
        folder the files are in; request itself when it converts no code files of this practice's own fidelity."""
        source = request.source_format or self._practice.format
        own = request.fidelity is not None and request.fidelity.practice_guidance is self._practice
        if not (own and request.folder and request.format.is_code and source.is_code and isinstance(request.content, str) and request.content.strip()):
            return request
        model = self.parse(source, request.content)
        for module in model.modules:
            module.name = module.name or Path(request.folder).name
        return replace(request, content=model)
