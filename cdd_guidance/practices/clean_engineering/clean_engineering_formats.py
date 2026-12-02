"""Clean Engineering's formats: the class model of each format, the module a render of code files is written as, and
the class model a drawing draws from the knowledge graph."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from typing import Any

from harness.guidance.practice_formats import ObjectModel, PracticeFormats, Rendered, RenderRequest
from harness.markdown.format import Format

from cdd_guidance.practices.clean_engineering.model.base_class_model import CleanEngineeringModel
from cdd_guidance.practices.clean_engineering.reading.card_lines import CardPlaces
from cdd_guidance.practices.clean_engineering.reading.graph_class_model import GraphClassModel

# What a render order hands a worker process of a class model drawn from the graph: the model itself, in JSON, when it
# was drawn from code; for one model document, the place of each class's card, by the line its card starts on, since the
# document, which the order carries as its content, is the model, and JSON keeps less of it than a drawing draws.
_MODEL, _PLACES = "model", "places"
_JSON = Format("json")


class CleanEngineeringFormats(PracticeFormats):
    """The formats Clean Engineering reads and writes. A code file names no module, since its folder does, so a render
    of the code files of one folder into another code format names the module they form after that folder: the code is
    written under that module's banner, which names the file the fidelity declares for the module
    (``{module}/{module}.py``). Code rendered from text names no folder and stays one text."""

    def render(self, request: RenderRequest) -> Rendered:
        return super().render(self._naming_the_folders_module(request))

    def drawn_in(self, graph: Any, files: list[Path]) -> CleanEngineeringModel | None:
        """The class model graph's Clean Engineering reading holds of files, each class carrying the place its node
        gives it (*GraphClassModel*); none when graph reads no Clean Engineering, or holds no class of the files."""
        loaded = graph.practices.loaded(type(self._practice))
        return GraphClassModel(loaded.reading).drawn(files) if loaded is not None else None

    def unlinked_parts(self, model: CleanEngineeringModel) -> list[str]:
        """The classes of model, drawn from the graph, that no class node is written at, so carry no place."""
        return [oclass.name for oclass in model.every_class() if oclass.node_place is None]

    def drawn_order(self, model: ObjectModel) -> str:
        """model as a worker process is handed it: the places of a model document's classes, by their cards' lines, for
        the model the reading holds of one document, which is that document read; else the model in JSON."""
        if isinstance(model, self._practice.model_document_format):
            return json.dumps({_PLACES: CardPlaces.of(model.every_class()).text})
        return json.dumps({_MODEL: self.adapter(_JSON).render(model)})

    def drawn_from_order(self, text: str, request: RenderRequest) -> CleanEngineeringModel:
        """The class model text hands a worker process: a model document read as the graph's reading reads it, its
        classes at their cards' lines, each at the place the order gives that line; else the model in JSON."""
        order = json.loads(text)
        if _MODEL in order:
            return self.parse(_JSON, order[_MODEL])
        document = str(request.content)
        model = self._practice.model_document_format().parse(document)
        CardPlaces.from_text(order[_PLACES]).give(document, model.every_class())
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
